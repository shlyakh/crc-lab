"""Restate checks of records that cannot be re-run, from numbers already in each record.

    python -m flood_lab.restate          # rewrite the records listed in RESTATEMENTS
    python -m flood_lab.restate --check  # exit 1 when a listed record is not restated yet

On 2026-12-01 every judged check was asked to state a numeric value and a limit, and every
unjudged check its reason (``gallery.condition_faults``). Records written with crc-sdk 1.0.0, and
the FP10 re-run whose record holds its own run time, are not re-run for that: a re-run would change
their software versions or timings. For them this module restates check fields only (``value``,
``threshold``, ``unit``, ``note``), from what the same record already holds: a count of the items of
a list in the value, a mapping with its text entries moved to the note, a date difference in days,
or a limit taken from the rule the check script applies. No number is typed here. Every other field
stays as written, ``created_at`` included; a line in ``notes`` says which checks were restated, on
which day, and from where. Running it twice changes nothing.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from lab_common.io import write_json_atomic

from . import paths

DAY = "2026-12-01"
MARK = f"Checks restated on {DAY} (flood_lab.restate)"

Fields = dict[str, Any]
Restate = Callable[[dict[str, Any], dict[str, Any]], Fields]


def _numeric_only(
    value: dict[str, Any], text_keys: tuple[str, ...] = ()
) -> tuple[dict[str, Any], list[str]]:
    """The entries of a mapping that are numbers, lists of names as their count (the names to
    the note), and the other entries, and those of ``text_keys``, as text for the note."""
    kept, moved = {}, []
    for key, v in value.items():
        if key in text_keys:
            moved.append(f"{key} {v}")
        elif isinstance(v, bool):
            moved.append(f"{key} {'yes' if v else 'no'}")
        elif isinstance(v, int | float):
            kept[key] = v
        elif isinstance(v, list) and all(isinstance(x, int | float) for x in v) and v:
            kept[key] = v
        elif isinstance(v, list):
            kept[key] = len(v)
            if v:
                moved.append(f"{key}: {', '.join(map(str, v))}")
        else:
            moved.append(f"{key} {v}")
    return kept, moved


def _join(*parts: str) -> str:
    return "; ".join(p for p in parts if p)


def compared_table(check: dict, record: dict) -> Fields:
    """A second reader's table comparison: counts kept, per-column rules moved to the note."""
    v = check["value"]
    columns = v.get("columns", {})
    value = {
        k: v[k]
        for k in (
            "differences",
            "rows_a",
            "rows_b",
            "only_in_a",
            "only_in_b",
            "repeated_keys_a",
            "repeated_keys_b",
        )
        if k in v
    }
    value["differing, by column"] = {c: columns[c]["differ"] for c in sorted(columns)}
    rules = ", ".join(f"{c} {columns[c]['rule']}" for c in sorted(columns))
    examples = [
        f"{c}: {columns[c]['first']}" for c in sorted(columns) if columns[c].get("first")
    ] + [f"{k}: {v[k]}" for k in ("first_only_in_a", "first_only_in_b") if v.get(k)]
    return {
        "value": value,
        "threshold": "0 differences",
        "unit": "rows",
        "note": _join(check.get("note", ""), f"rule per column: {rules}", *examples),
    }


def read_back(check: dict, record: dict) -> Fields:
    """A read-back through CRC: the limit is the script's rule (every count of a difference 0,
    as many rows back as in)."""
    return {
        "threshold": "0 differing in every count; rows back equal rows in",
        "unit": "rows",
    }


def fault_caught(check: dict, record: dict) -> Fields:
    """A deliberate fault: the script's rule is that the comparison reports a difference."""
    return {"threshold": "more than 0 (the comparison reports the fault)", "unit": "cells"}


def f0_area_maps(check: dict, record: dict) -> Fields:
    areas = record["tables"]["areas"]
    pairs = [
        (a["drawn_inside"][k], a["counted_by_f0_area"][k]) for a in areas for k in a["drawn_inside"]
    ]
    return {
        "value": sum(1 for drawn, counted in pairs if drawn != counted),
        "threshold": 0,
        "unit": f"counts differing, of {len(pairs)}",
        "note": _join(
            check.get("note", ""),
            "counted from tables.areas (drawn_inside against counted_by_f0_area)",
        ),
    }


def runs_completed(check: dict, record: dict) -> Fields:
    done, total = (int(x) for x in str(check["value"]).split(" of "))
    return {"value": done, "threshold": total, "unit": "runs"}


def before_ida(check: dict, record: dict) -> Fields:
    end, ida = date.fromisoformat(check["value"]), date.fromisoformat(check["threshold"])
    return {
        "value": (ida - end).days,
        "threshold": "more than 0",
        "unit": "days before Ida",
        "note": _join(check.get("note", ""), f"last lidar flight day {end}, Ida {ida}"),
    }


def lead_asset(check: dict, record: dict) -> Fields:
    value, moved = _numeric_only(check["value"])
    value = {("sites meeting" if k == "sites_meeting" else k): x for k, x in value.items()}
    return {"value": value, "note": _join(check.get("note", ""), *moved)}


def non_decreasing(check: dict, record: dict) -> Fields:
    return {"threshold": "non-decreasing", "unit": "m"}


def numeric_mapping(threshold: str, unit: str = "", text_keys: tuple[str, ...] = ()) -> Restate:
    def restate(check: dict, record: dict) -> Fields:
        value, moved = _numeric_only(check["value"], text_keys)
        out: Fields = {"value": value, "note": _join(check.get("note", ""), *moved)}
        if threshold:
            out["threshold"] = threshold
        if unit:
            out["unit"] = unit
        return out

    return restate


def faults_caught(check: dict, record: dict) -> Fields:
    v = check["value"]
    return {
        "value": {"faults planted": len(v), "caught": sum(1 for o in v.values() if o == "differs")},
        "threshold": "caught equals planted",
        "note": _join(check.get("note", ""), "; ".join(f"{k}: {o}" for k, o in v.items())),
    }


def reported(why: str) -> Restate:
    def restate(check: dict, record: dict) -> Fields:
        return {"note": _join(check.get("note", ""), why)}

    return restate


def hardware(check: dict, record: dict) -> Fields:
    v = check["value"]
    devices = list(v.get("device", []))
    return {
        "value": {"devices": len(devices), "training seconds": v.get("seconds", {})},
        "threshold": "a device and training seconds for every member",
        "note": _join(check.get("note", ""), "device: " + ", ".join(map(str, devices))),
    }


REPORTED = "Reported, not judged: the rule gives the figures and sets no limit."

#: record id -> check name -> restatement, and where its numbers come from
RESTATEMENTS: dict[str, dict[str, tuple[Restate, str]]] = {
    "f0-area-maps": {
        "the points drawn inside each area equal the counts of the scoring": (
            f0_area_maps,
            "tables.areas",
        ),
    },
    "f0-solver-timing": {"runs_completed": (runs_completed, "the value's text")},
    "f1-terrain": {"terrain predates Ida": (before_ida, "the value and limit dates")},
    "f2-primer": {"FloodNet in CRC": (read_back, "the script's rule")},
    "f3-model": {"lead-asset rule": (lead_asset, "the value's list")},
    "f3-sites": {
        "depth rises with the design storm at Hudson Avenue Substation": (
            non_decreasing,
            "the script's rule",
        ),
        "depth rises with the design storm at Farragut Substation": (
            non_decreasing,
            "the script's rule",
        ),
    },
    "f4": {
        "every finished batch run has a record and a water balance within 1%": (
            numeric_mapping(""),
            "the value's lists",
        ),
        "depth non-decreasing in every cell after the clean-up": (
            lambda c, r: {
                "threshold": "every cell non-decreasing after the clean-up",
                "unit": "cells",
            },
            "the script's rule",
        ),
        "grid route read back equal (Dataset.from_raster)": (
            numeric_mapping("0 cells differing; cells delivered equal cells written"),
            "the value",
        ),
        "point route read back equal (Dataset.from_quantiles)": (
            numeric_mapping("0 assets differing; assets delivered equal assets written"),
            "the value",
        ),
        "point route reads the catalogue's depth (CH-23)": (
            lambda c, r: {"threshold": "0 assets differing (1e-9 m)"},
            "the script's rule",
        ),
    },
    "f5": {
        "second reader: USGS high-water marks": (
            numeric_mapping("0 differences"),
            "the value (outcome 'confirmed' means 0 differences)",
        ),
        "second reader: MRMS rain of the Ida replay window": (
            numeric_mapping("0 differences", text_keys=("window",)),
            "the value (outcome 'confirmed' means 0 differences)",
        ),
        "deliberate faults are caught": (faults_caught, "the value's outcomes"),
        "FV1: model against the high-water marks (reported, not judged)": (
            reported(REPORTED),
            "the check's name",
        ),
        "FV2: model against the FloodNet sensors (reported, not judged)": (
            reported(REPORTED),
            "the check's name",
        ),
    },
    "f9": {
        "held-out block reported with FE5's statement": (
            lambda c, r: {"threshold": "reported whatever the value, with FE5's statement"},
            "the check's rule",
        ),
        "hardware and time recorded (FE6)": (hardware, "the value"),
    },
    "second-reader-floodnet-flood-events": {
        "events table": (compared_table, "the value"),
        "CRC observations read back equal": (read_back, "the script's rule"),
    },
    "second-reader-floodnet-sensors": {
        "2021-09-01: sensors in service and whether each recorded": (compared_table, "the value"),
        "2023-09-29: sensors in service and whether each recorded": (compared_table, "the value"),
    },
    "second-reader-groundsource": {"dated places": (compared_table, "the value")},
    "second-reader-nyc-stormwater-flood-maps": {
        **{
            f"{s}: fault, {f}": (fault_caught, "the script's rule")
            for s in ("limited-current", "moderate-current", "moderate-2050", "extreme-2080")
            for f in (
                "polygons shifted by two metres",
                "polygons shifted by one cell",
                "the class-2 row dropped",
            )
        },
        **{
            f"{s}: CRC layer reads back equal": (read_back, "the script's rule")
            for s in ("limited-current", "moderate-current", "moderate-2050", "extreme-2080")
        },
    },
}


def restated(document: dict[str, Any]) -> dict[str, Any]:
    """The record with its listed checks restated; unchanged when already restated or unlisted."""
    plan = RESTATEMENTS.get(document["id"])
    if not plan or any(n.startswith(MARK) for n in document["notes"]):
        return document
    out = copy.deepcopy(document)
    by_name = {c["name"]: c for c in out["checks"]}
    missing = sorted(set(plan) - set(by_name))
    if missing:
        raise ValueError(f"{document['id']}: no check named {', '.join(missing)}")
    sources = []
    for name, (restate, source) in plan.items():
        check = by_name[name]
        fields = restate(check, document)
        unknown = set(fields) - {"value", "threshold", "unit", "note"}
        if unknown:
            raise ValueError(f"{document['id']}: {name}: may not restate {sorted(unknown)}")
        check.update(fields)
        sources.append(f"'{name}' from {source}")
    out["notes"].append(
        f"{MARK}: value, threshold, unit or note of {len(plan)} check(s) restated from this "
        f"record, not re-run (the re-run would change its software versions or timings): "
        + "; ".join(sources)
        + ". Verdicts and every other field as written."
    )
    return out


def _write(path: Path, document: dict[str, Any]) -> None:
    write_json_atomic(path, document, indent=1, separators=(",", ": "), sort_keys=True, default=str)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--records", type=Path, default=paths.RECORDS)
    ap.add_argument("--check", action="store_true", help="only report records not restated")
    args = ap.parse_args(argv)
    pending = []
    for record_id in sorted(RESTATEMENTS):
        path = args.records / f"{record_id}.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        new = restated(document)
        if new is document:
            continue
        pending.append(record_id)
        if not args.check:
            _write(path, new)
            print(f"restated {path.name}")
    if args.check and pending:
        print("not restated: " + ", ".join(pending))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
