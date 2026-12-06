"""FEMA flood hazard zones for the whole city: the preliminary map (Prelim_NFHL, layer 21).

Transformation statement:

1. The layer is asked with the query the coastal stage C9 used for the study square
   (``hazards.fema.gov/arcgis/rest/services/PrelimPending/Prelim_NFHL/MapServer/21/query``,
   envelope in EPSG:4326, intersects, GeoJSON in EPSG:4326), over ``CITY_BBOX``, with only the
   fields in ``FIELDS`` and only the features of the two areas of step 3 (``WHERE``, asked of the
   server: the minimal-hazard zone X polygons are very large and the service fails on them in
   bulk), in pages of ``PAGE`` features ordered by ``OBJECTID`` until a page comes back short.
   Every page is kept as returned beside ``query.json`` (each address, the time, the size and
   sha256 of each file) and the layer's metadata.
2. ``read`` joins the pages into one frame in EPSG:4326, one row per feature, fields as given.
3. ``areas`` gives the two areas the coastal stage C9 uses (``coastal.floodplain``): the 1% annual
   chance area (``SFHA_TF`` = "T": zones A, AE, AO, VE) and the 0.2% area (those plus zone X with
   subtype "0.2 PCT ANNUAL CHANCE FLOOD HAZARD"). "OPEN WATER" is in neither.

The preliminary map is the one New York City uses for its building code (the 2015 preliminary
FIRMs); the effective map is older. Nothing here is typed from either map.
"""

from __future__ import annotations

import json
import urllib.parse
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from .nyc_pluto import _get, _now, _write

LAYER = "https://hazards.fema.gov/arcgis/rest/services/PrelimPending/Prelim_NFHL/MapServer/21"
FOLDER = "coastal/floodplain/city"
#: west, south, east, north: the five boroughs with a margin
CITY_BBOX = (-74.27, 40.48, -73.68, 40.93)
PAGE = 200
FIELDS = ("OBJECTID", "FLD_ZONE", "ZONE_SUBTY", "SFHA_TF", "STATIC_BFE", "V_DATUM", "DFIRM_ID")
X500 = "0.2 PCT ANNUAL CHANCE FLOOD HAZARD"
WHERE = f"SFHA_TF='T' OR ZONE_SUBTY='{X500}'"


def query_url(offset: int) -> str:
    params = {
        "where": WHERE,
        "geometry": ",".join(str(v) for v in CITY_BBOX),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": ",".join(FIELDS),
        "outSR": "4326",
        "orderByFields": "OBJECTID",
        "resultOffset": str(offset),
        "resultRecordCount": str(PAGE),
        "f": "geojson",
    }
    return f"{LAYER}/query?" + urllib.parse.urlencode(params)


def fetch(root: Path) -> dict[str, Any]:
    """Statement step 1, over the network."""
    out = Path(root) / FOLDER
    files: list[dict[str, Any]] = []
    offset = 0
    while True:
        url = query_url(offset)
        data = _get(url)
        doc = json.loads(data)
        if "features" not in doc:
            raise OSError(f"{url}: no features in the answer: {str(doc)[:300]}")
        n = len(doc["features"])
        name = f"page_{len(files) + 1:03d}.geojson"
        files.append(
            {
                "file": name,
                "url": url,
                "features": n,
                "bytes": len(data),
                "sha256": _write(out / name, data),
                "fetched_at": _now(),
            }
        )
        if n < PAGE and not doc.get("exceededTransferLimit"):
            break
        offset += n
    meta = _get(f"{LAYER}?f=json")
    record = {
        "layer": LAYER,
        "bbox": list(CITY_BBOX),
        "where": WHERE,
        "fields": list(FIELDS),
        "features": sum(f["features"] for f in files),
        "files": files,
        "metadata": {
            "file": "layer21.json",
            "url": f"{LAYER}?f=json",
            "bytes": len(meta),
            "sha256": _write(out / "layer21.json", meta),
            "fetched_at": _now(),
        },
    }
    _write(out / "query.json", json.dumps(record, indent=1).encode("utf-8"))
    return record


def read(root: Path) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Statement step 2."""
    folder = Path(root) / FOLDER
    record = json.loads((folder / "query.json").read_text(encoding="utf-8"))
    pages = [gpd.read_file(folder / f["file"]) for f in record["files"] if f["features"]]
    frame = gpd.GeoDataFrame(pd.concat(pages, ignore_index=True), crs="EPSG:4326")
    frame = frame.drop_duplicates("OBJECTID").reset_index(drop=True)
    return frame, record


def areas(zones: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Statement step 3: ``area`` "1pct" or "0.2pct" per feature; others dropped."""
    one = zones["SFHA_TF"].astype(str).str.upper().eq("T")
    x500 = zones["FLD_ZONE"].astype(str).eq("X") & zones["ZONE_SUBTY"].astype(str).eq(X500)
    out = zones[one | x500].copy()
    out["area"] = ["1pct" if t else "0.2pct" for t in one[one | x500]]
    return out
