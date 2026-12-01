"""Per-building overrides for the coastal building stages (decision D10, owner, 1 Dec 2026).

``data/building_overrides.csv`` holds one row per building and field that a primary source
corrects: the first-floor height in metres above ground or the number of storeys. Every row names
its source (title, publisher, date), its URL, the date it was read and who entered it. C10 (and
C12, which rebuilds C10's buildings) applies the file after reading the exposures; the rain study
and ``exposures.csv`` are not touched.

Rules: a row without a source title, publisher, date or URL is refused; an unknown building id or
field is refused; a unit other than the field's is refused; a building and field given twice is
refused. Nothing is added to the file from press reports, from memory or from the questions file.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pandas as pd

from flood_lab import paths

OVERRIDES = Path(__file__).resolve().parent / "data" / "building_overrides.csv"
COLUMNS = (
    "building_id",
    "field",
    "value",
    "unit",
    "source_title",
    "source_publisher",
    "source_date",
    "url",
    "date_read",
    "entered_by",
    "note",
)
#: field -> (unit, what it is); the field names are the exposures' columns
FIELDS = {
    "ffh_m": ("m", "first-floor height above ground"),
    "storeys": ("storeys", "number of storeys"),
}
REQUIRED = ("source_title", "source_publisher", "source_date", "url")


class OverrideError(ValueError):
    """A row of the override file that is refused."""


def read(path: Path = OVERRIDES) -> pd.DataFrame:
    """The override rows, every rule checked except the building ids (``apply`` checks those)."""
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if tuple(frame.columns) != COLUMNS:
        raise OverrideError(f"{path.name}: columns must be {list(COLUMNS)}")
    seen = set()
    for i, r in frame.iterrows():
        where = f"{path.name} row {i + 2}"
        missing = [c for c in REQUIRED if not str(r[c]).strip()]
        if missing:
            raise OverrideError(f"{where}: no {', '.join(missing)}; an override needs its source")
        if r["field"] not in FIELDS:
            raise OverrideError(f"{where}: unknown field {r['field']!r} (known: {list(FIELDS)})")
        if r["unit"] != FIELDS[r["field"]][0]:
            raise OverrideError(
                f"{where}: unit {r['unit']!r}; {r['field']} is in {FIELDS[r['field']][0]}"
            )
        try:
            v = float(r["value"])
        except ValueError:
            raise OverrideError(f"{where}: value {r['value']!r} is not a number") from None
        if not math.isfinite(v) or v < 0 or (r["field"] == "storeys" and v <= 0):
            raise OverrideError(f"{where}: value {r['value']!r} out of range for {r['field']}")
        key = (r["building_id"], r["field"])
        if key in seen:
            raise OverrideError(f"{where}: {key[0]} {key[1]} given twice")
        seen.add(key)
    return frame


def apply(buildings: pd.DataFrame, overrides: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """A copy of ``buildings`` (exposures rows, ``LocNumber``) with the overrides applied, and one
    entry per override applied: building, field, old value, new value, unit and source."""
    out = buildings.copy()
    index = {loc: j for j, loc in enumerate(out["LocNumber"])}
    applied: list[dict[str, Any]] = []
    for _, r in overrides.iterrows():
        if r["building_id"] not in index:
            raise OverrideError(f"unknown building id {r['building_id']!r}")
        if r["field"] not in FIELDS or r["field"] not in out.columns:
            raise OverrideError(f"unknown field {r['field']!r}")
        j = index[r["building_id"]]
        col = out.columns.get_loc(r["field"])
        old = out.iat[j, col]
        new = float(r["value"])
        out.iat[j, col] = new
        applied.append(
            {
                "building_id": r["building_id"],
                "field": r["field"],
                "old_value": None if pd.isna(old) else float(old),
                "new_value": new,
                "unit": r["unit"],
                "source": f"{r['source_title']}, {r['source_publisher']}, {r['source_date']}",
                "url": r["url"],
                "date_read": r["date_read"],
                "entered_by": r["entered_by"],
                "note": r["note"],
            }
        )
    return out, applied


def load(buildings: pd.DataFrame, path: Path = OVERRIDES) -> tuple[pd.DataFrame, list[dict]]:
    return apply(buildings, read(path))


def summary(applied: list[dict], path: Path = OVERRIDES) -> dict[str, Any]:
    return {
        "file": str(path.relative_to(paths.ROOT)) if path.is_relative_to(paths.ROOT) else str(path),
        "applied": applied,
        "count": len(applied),
        "sentence": f"{len(applied)} override{'' if len(applied) == 1 else 's'} applied",
        "rule": "decision D10 (owner, 1 Dec 2026): per-building first-floor height (m above "
        "ground) and storeys from a primary source, each row with its source and URL; applied "
        "after reading the exposures; the rain study and exposures.csv are not touched",
    }


def per_building(applied: list[dict]) -> dict[str, str]:
    """building id -> 'field old -> new unit (source)', joined by '; '."""
    out: dict[str, list[str]] = {}
    for a in applied:
        out.setdefault(a["building_id"], []).append(
            f"{a['field']} {a['old_value']:g} -> {a['new_value']:g} {a['unit']} ({a['source']}; "
            f"{a['url']})"
            if a["old_value"] is not None
            else f"{a['field']} none -> {a['new_value']:g} {a['unit']} ({a['source']}; {a['url']})"
        )
    return {k: "; ".join(v) for k, v in out.items()}
