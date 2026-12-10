"""Citywide tables for the "my building" page: the city's building elevation table and PLUTO.

Transformation statement:

1. Both tables come from NYC Open Data through the Socrata API, without a login, as CSV, in pages
   of ``PAGE`` rows ordered by their key (``bin`` for ``bsin-59hv``, ``bbl`` for ``64uk-42ks``),
   with only the columns in ``BES_COLUMNS`` and ``PLUTO_COLUMNS``. Every page is kept as returned
   beside ``query.json`` (each address asked, the time, the size and sha256 of each file) and the
   dataset's metadata. Nothing is changed in the files.
2. ``read_bes`` and ``read_pluto`` join the pages into one frame; numbers stay as the table gives
   them, text stays text. A building elevation value of 0 means "no measurement" (data card
   ``nyc-building-elevation-subgrade``); ``read_bes`` keeps it and the page reads it as missing.

The data cards of both datasets describe the tables; this module only fetches more of them.
"""

from __future__ import annotations

import io
import json
import urllib.parse
from pathlib import Path
from typing import Any

import pandas as pd

from .nyc_pluto import _get, _now, _write, normal_bbl

PAGE = 200_000
BES = "bsin-59hv"
PLUTO = "64uk-42ks"
BES_FOLDER = "nyc-building-elevation-subgrade/citywide"
PLUTO_FOLDER = "nyc-pluto/citywide"
BES_COLUMNS = ("bin", "bbl", "latitude", "longitude", "z_grade", "z_floor", "subgrade")
PLUTO_COLUMNS = ("bbl", "bldgclass", "numbldgs", "numfloors", "unitsres", "bsmtcode", "version")
#: citywide W4 (WR-5): gross floor area of the lot's buildings, ft2, fetched on its own (amendment
#: of 10 Dec 2026) so that the table above stays as the page read it
PLUTO_AREA_FOLDER = "nyc-pluto/citywide-area"
PLUTO_AREA_COLUMNS = ("bbl", "bldgarea", "numbldgs", "version")


def _url(dataset: str, columns: tuple[str, ...], key: str, offset: int) -> str:
    params = {
        "$select": ",".join(columns),
        "$order": key,
        "$limit": str(PAGE),
        "$offset": str(offset),
    }
    return f"https://data.cityofnewyork.us/resource/{dataset}.csv?" + urllib.parse.urlencode(params)


def _fetch(root: Path, dataset: str, folder: str, columns: tuple[str, ...], key: str) -> dict:
    """Statement step 1 for one dataset: pages until one comes back short."""
    out = Path(root) / folder
    files: list[dict[str, Any]] = []
    offset = 0
    while True:
        url = _url(dataset, columns, key, offset)
        data = _get(url)
        rows = len(pd.read_csv(io.BytesIO(data), dtype=str))
        name = f"page_{len(files) + 1:02d}.csv"
        files.append(
            {
                "file": name,
                "url": url,
                "rows": rows,
                "bytes": len(data),
                "sha256": _write(out / name, data),
                "fetched_at": _now(),
            }
        )
        if rows < PAGE:
            break
        offset += PAGE
    meta_url = f"https://data.cityofnewyork.us/api/views/{dataset}.json"
    meta = _get(meta_url)
    record = {
        "dataset": dataset,
        "columns": list(columns),
        "rows": sum(f["rows"] for f in files),
        "files": files,
        "metadata": {
            "file": f"meta_{dataset}.json",
            "url": meta_url,
            "bytes": len(meta),
            "sha256": _write(out / f"meta_{dataset}.json", meta),
            "fetched_at": _now(),
        },
    }
    _write(out / "query.json", json.dumps(record, indent=1).encode("utf-8"))
    return record


def fetch_bes(root: Path) -> dict:
    return _fetch(root, BES, BES_FOLDER, BES_COLUMNS, "bin")


def fetch_pluto(root: Path) -> dict:
    return _fetch(root, PLUTO, PLUTO_FOLDER, PLUTO_COLUMNS, "bbl")


def fetch_pluto_area(root: Path) -> dict:
    return _fetch(root, PLUTO, PLUTO_AREA_FOLDER, PLUTO_AREA_COLUMNS, "bbl")


def read_pluto_area(root: Path) -> tuple[pd.DataFrame, dict]:
    """One row per lot keyed by ten-digit ``bbl``: ``bldgarea`` (ft2) and ``numbldgs``, numbers."""
    table, record = _read(root, PLUTO_AREA_FOLDER)
    table["bbl"] = table["bbl"].map(normal_bbl)
    for column in ("bldgarea", "numbldgs"):
        table[column] = pd.to_numeric(table[column], errors="coerce")
    return table.drop_duplicates("bbl").set_index("bbl"), record


def _read(root: Path, folder: str) -> tuple[pd.DataFrame, dict]:
    path = Path(root) / folder
    record = json.loads((path / "query.json").read_text(encoding="utf-8"))
    pages = [pd.read_csv(path / f["file"], dtype=str) for f in record["files"]]
    return pd.concat(pages, ignore_index=True), record


def read_bes(root: Path) -> tuple[pd.DataFrame, dict]:
    """Statement step 2: one row per building; ``bin`` text, coordinates and elevations numbers."""
    table, record = _read(root, BES_FOLDER)
    for column in ("latitude", "longitude", "z_grade", "z_floor"):
        table[column] = pd.to_numeric(table[column], errors="coerce")
    table["bin"] = table["bin"].str.strip()
    table["bbl"] = table["bbl"].map(normal_bbl)
    table["subgrade"] = table["subgrade"].fillna("").str.strip()
    return table, record


def read_pluto(root: Path) -> tuple[pd.DataFrame, dict]:
    """Statement step 2: one row per lot keyed by ten-digit ``bbl``."""
    table, record = _read(root, PLUTO_FOLDER)
    table["bbl"] = table["bbl"].map(normal_bbl)
    for column in ("numbldgs", "numfloors", "unitsres"):
        table[column] = pd.to_numeric(table[column], errors="coerce")
    for column in ("bldgclass", "bsmtcode"):
        table[column] = table[column].fillna("").str.strip()
    return table.drop_duplicates("bbl").set_index("bbl"), record
