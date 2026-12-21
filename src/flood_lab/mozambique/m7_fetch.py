"""Downloads of Mozambique stage M7, each held whole in the cache with a sidecar (``net.fetch``).

Layout under ``$FLOOD_CACHE/mozambique/m7/``:

- ``glofas_v4/``: GloFAS v4.0 daily river discharge through the Open-Meteo Flood API, which
  re-serves the GloFAS files without an account (CC BY 4.0 on its API data; GloFAS credited).
  ``cells_<point>.json`` is the answer for a 7 by 7 block of 0.05° cells around a point over
  water year 2000, from which the cell with the largest mean flow is taken (the API snaps a
  coordinate to the nearest cell, and the nearest cell is often off the main stem);
  ``consolidated_<lat>_<lon>.json`` is that cell's whole ``consolidated_v4`` series (the
  reanalysis as Open-Meteo serves it: 1 Jan 1997 to 31 May 2025 on 17 Dec 2026).
- ``holdout_2026/glofas_v4/``: the ``forecast_v4`` series of the same cells from 1 Dec 2025 to
  28 Feb 2026 (day-one operational forecasts; the reanalysis copy does not reach 2026).
- ``grrr/``: Google Runoff Reanalysis & Reforecast (GRRR), read from Google's public bucket
  ``gs://flood-forecasting/hydrologic_predictions/model_id_8583a5c2_v0/`` over HTTPS without an
  account: the consolidated zarr metadata, the outlet-location arrays (to find basins near a
  point), the sorted ``gauge_id`` chunks needed to find a basin's row, and the ``streamflow``
  chunks (128 basins by 11,680 days, blosc-lz4) holding that row. Read chunk by chunk here with
  ``numcodecs``, so no cloud filesystem package is needed.

GEOGLOWS v2 daily series are those of stage M5 (``m5_fetch.daily``), not fetched again.
GloFAS v5.0 is not fetched: the Early Warning Data Store needs an account (``EWDS_STATUS``).
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, net
from flood_lab.mozambique import holdout

OPEN_METEO = "https://flood-api.open-meteo.com/v1/flood"
GRRR = (
    "https://storage.googleapis.com/flood-forecasting/hydrologic_predictions/model_id_8583a5c2_v0"
)
GRRR_GS = "gs://flood-forecasting/hydrologic_predictions/model_id_8583a5c2_v0/"
EWDS_STATUS = (
    "not fetched: the Early Warning Data Store (ewds.climate.copernicus.eu) needs an account and "
    "an API key in ~/.cdsapirc; none is on this machine (checked 17 Dec 2026, as in M0)"
)
#: cells either side of the snapped cell searched for the main stem (0.05° GloFAS grid)
CELL_HALF_WIDTH = 3
CELL_STEP = 0.05
#: the year whose mean flow ranks the candidate cells (a wet year; any full year would do)
CELL_RANK_YEAR = 2000
#: GRRR basins within this distance of a point are candidates; the largest mean flow wins
GRRR_RADIUS_KM = 30.0
GRRR_ROWS_PER_CHUNK = 128
GRRR_DAYS_PER_CHUNK = 11680


def folder() -> Path:
    return cache.root() / "mozambique" / "m7"


def holdout_folder() -> Path:
    return folder() / holdout.HOLDOUT_DIR


def _json(url: str, path: Path, *, live: bool) -> Any:
    net.fetch(url, path, live=live, timeout=300)
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------- GloFAS v4.0
def _om_url(lats: list[float], lons: list[float], model: str, start: str, end: str) -> str:
    return (
        f"{OPEN_METEO}?latitude={','.join(f'{x:.4f}' for x in lats)}"
        f"&longitude={','.join(f'{x:.4f}' for x in lons)}&daily=river_discharge"
        f"&start_date={start}&end_date={end}&models={model}"
    )


def glofas_cells(
    name: str, lon: float, lat: float, *, live: bool, east_of: float | None = None
) -> list[dict[str, Any]]:
    """Candidate cells around a point ranked by mean flow in ``CELL_RANK_YEAR`` (largest first).

    ``east_of`` keeps only cells whose centre lies east of that longitude (below a dam that
    drains east)."""
    lats, lons = [], []
    for i in range(-CELL_HALF_WIDTH, CELL_HALF_WIDTH + 1):
        for j in range(-CELL_HALF_WIDTH, CELL_HALF_WIDTH + 1):
            lats.append(lat + CELL_STEP * i)
            lons.append(lon + CELL_STEP * j)
    y = CELL_RANK_YEAR
    url = _om_url(lats, lons, "consolidated_v4", f"{y}-01-01", f"{y}-12-31")
    doc = _json(url, folder() / "glofas_v4" / f"cells_{name}.json", live=live)
    seen: dict[tuple[float, float], dict[str, Any]] = {}
    for answer in doc if isinstance(doc, list) else [doc]:
        key = (round(answer["latitude"], 4), round(answer["longitude"], 4))
        if key in seen or (east_of is not None and key[1] <= east_of):
            continue
        q = [v for v in answer["daily"]["river_discharge"] if v is not None]
        if not q:
            continue
        seen[key] = {
            "lat": key[0],
            "lon": key[1],
            "mean_m3s": float(np.mean(q)),
            "km_from_point": _km(lat, lon, key[0], key[1]),
        }
    return sorted(seen.values(), key=lambda c: -c["mean_m3s"])


def _km(lat0: float, lon0: float, lat1: float, lon1: float) -> float:
    dx = (lon1 - lon0) * math.cos(math.radians((lat0 + lat1) / 2)) * 111.32
    dy = (lat1 - lat0) * 110.57
    return round(math.hypot(dx, dy), 2)


def glofas_series(
    lat: float, lon: float, model: str, start: str, end: str, *, live: bool, held_out: bool
) -> tuple[Path, list[date], list[float | None]]:
    base = holdout_folder() if held_out else folder()
    path = base / "glofas_v4" / f"{model}_{lat:.4f}_{lon:.4f}_{start}_{end}.json"
    doc = _json(_om_url([lat], [lon], model, start, end), path, live=live)
    days = [date.fromisoformat(t) for t in doc["daily"]["time"]]
    return path, days, list(doc["daily"]["river_discharge"])


# ---------------------------------------------------------------------------- GRRR
def _grrr_path(key: str) -> Path:
    return folder() / "grrr" / key.replace("/", "__")


def _grrr_bytes(key: str, *, live: bool) -> bytes:
    path = _grrr_path(key)
    net.fetch(f"{GRRR}/{key}", path, live=live, timeout=600)
    return path.read_bytes()


def _decode(raw: bytes, meta: dict[str, Any]) -> np.ndarray:
    from numcodecs import Blosc, VLenUTF8

    if meta.get("compressor", {}).get("id") != "blosc":
        raise ValueError(f"unexpected compressor {meta.get('compressor')}")
    data = Blosc().decode(raw)
    if meta.get("filters"):
        if [f["id"] for f in meta["filters"]] != ["vlen-utf8"]:
            raise ValueError(f"unexpected filters {meta['filters']}")
        return np.asarray(VLenUTF8().decode(data))
    return np.frombuffer(data, dtype=np.dtype(meta["dtype"]))


def _meta(store: str, *, live: bool) -> dict[str, Any]:
    return json.loads(_grrr_bytes(f"{store}/.zmetadata", live=live))["metadata"]


def _array(store: str, var: str, meta: dict[str, Any], *, live: bool) -> np.ndarray:
    m = meta[f"{var}/.zarray"]
    n, c = m["shape"][0], m["chunks"][0]
    parts = [_decode(_grrr_bytes(f"{store}/{var}/{i}", live=live), m) for i in range(-(-n // c))]
    return np.concatenate(parts)[:n]


def grrr_outlets(*, live: bool) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    store = "hybas_outlet_locations_UNOFFICIAL.zarr"
    meta = _meta(store, live=live)
    return (
        _array(store, "latitude", meta, live=live),
        _array(store, "longitude", meta, live=live),
        meta,
    )


def grrr_near(lat: float, lon: float, *, live: bool) -> list[tuple[int, float]]:
    """Outlet rows within ``GRRR_RADIUS_KM`` of a point, nearest first, with distances."""
    la, lo, _ = grrr_outlets(live=live)
    d = np.hypot((lo - lon) * math.cos(math.radians(lat)) * 111.32, (la - lat) * 110.57)
    rows = np.where(d <= GRRR_RADIUS_KM)[0]
    return [(int(i), round(float(d[i]), 2)) for i in rows[np.argsort(d[rows])]]


def grrr_outlet_ids(rows: list[int], *, live: bool) -> dict[int, tuple[str, float, float]]:
    store = "hybas_outlet_locations_UNOFFICIAL.zarr"
    meta = _meta(store, live=live)
    la, lo, _ = grrr_outlets(live=live)
    c = meta["gauge_id/.zarray"]["chunks"][0]
    out = {}
    for chunk in sorted({r // c for r in rows}):
        ids = _decode(_grrr_bytes(f"{store}/gauge_id/{chunk}", live=live), meta["gauge_id/.zarray"])
        for r in rows:
            if r // c == chunk:
                out[r] = (str(ids[r % c]), float(la[r]), float(lo[r]))
    return out


def grrr_row(hybas: str, *, live: bool) -> int | None:
    """The row of ``hybas`` in the reanalysis (``gauge_id`` is sorted: binary search on chunks)."""
    store = "reanalysis/streamflow.zarr"
    meta = _meta(store, live=live)
    m = meta["gauge_id/.zarray"]
    n, c = m["shape"][0], m["chunks"][0]
    lo, hi = 0, -(-n // c) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        ids = _decode(_grrr_bytes(f"{store}/gauge_id/{mid}", live=live), m)
        if hybas < ids[0]:
            hi = mid - 1
        elif hybas > ids[-1]:
            lo = mid + 1
        else:
            where = np.where(ids == hybas)[0]
            return mid * c + int(where[0]) if len(where) else None
    return None


def grrr_days(*, live: bool) -> list[date]:
    store = "reanalysis/streamflow.zarr"
    meta = _meta(store, live=live)
    attrs = meta["time/.zattrs"]
    if attrs.get("units") != "days since 1980-01-01 00:00:00":
        raise ValueError(f"unexpected time units {attrs.get('units')!r}")
    t = _array(store, "time", meta, live=live)
    origin = date(1980, 1, 1).toordinal()
    return [date.fromordinal(origin + int(x)) for x in t]


def grrr_flow(row: int, *, live: bool) -> np.ndarray:
    store = "reanalysis/streamflow.zarr"
    meta = _meta(store, live=live)
    m = meta["streamflow/.zarray"]
    rows_c, days_c = m["chunks"]
    if (rows_c, days_c) != (GRRR_ROWS_PER_CHUNK, GRRR_DAYS_PER_CHUNK):
        raise ValueError(f"unexpected streamflow chunks {m['chunks']}")
    n_days = m["shape"][1]
    parts = []
    for tc in range(-(-n_days // days_c)):
        a = _decode(_grrr_bytes(f"{store}/streamflow/{row // rows_c}.{tc}", live=live), m)
        parts.append(a.reshape(rows_c, days_c)[row % rows_c])
    return np.concatenate(parts)[:n_days].astype(float)


GRRR_PERIODS = ("2", "5", "7", "10", "15", "20", "25", "50", "100", "200")


def grrr_return_periods(rows: list[int], *, live: bool) -> dict[int, dict[str, Any]]:
    """GRRR's published return-period flows at reanalysis ``rows``, with the store's own
    ``gauge_id`` at the same row (the caller checks it matches: the two stores share an order
    only if their ids agree)."""
    store = "return_periods.zarr"
    meta = _meta(store, live=live)
    out: dict[int, dict[str, Any]] = {r: {} for r in rows}
    for var in ("gauge_id", *(f"return_period_{t}" for t in GRRR_PERIODS)):
        m = meta[f"{var}/.zarray"]
        c = m["chunks"][0]
        for chunk in sorted({r // c for r in rows}):
            a = _decode(_grrr_bytes(f"{store}/{var}/{chunk}", live=live), m)
            for r in rows:
                if r // c == chunk:
                    v = a[r % c]
                    key = "gauge_id" if var == "gauge_id" else var.rsplit("_", 1)[1]
                    out[r][key] = str(v) if var == "gauge_id" else float(v)
    return out


def grrr_files() -> list[Path]:
    """Every GRRR file held (for the record's inputs)."""
    base = folder() / "grrr"
    return sorted(p for p in base.glob("*") if p.is_file() and not p.name.endswith(".json"))
