"""M8 check, steps 1 to 3: the SFINCS model of the lower Limpopo at Chókwè and a timed run.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.m8_sfincs_build plane
    uv run --extra flood python -m flood_lab.checks.m8_sfincs_build build --cell 200
    uv run --extra flood python -m flood_lab.checks.m8_sfincs_build run --cell 200 --label t1
    uv run --extra flood --with matplotlib python -m flood_lab.checks.m8_sfincs_build record

Mozambique stage M8 (docs/flood/mozambique_implementation_plan.md; requirements FR-15, FR-17,
section 7). Steps 4 onward (the 2013 run and tuning) wait for the owner and are not here.

1. Tests first (``tests/flood/test_m8_sfincs.py``, offline) and one solver test here: a tilted
   plane with a known uniform-flow depth, whose water balance must close within 1%.
2. Build (``mozambique/sfincs_builder.py`` in HydroMT-SFINCS's own environment): a regular grid
   in UTM 36S over the M5 domain polygon (default domain; Xai-Xai not included, the owner's M5
   decision), sub-grid tables from the M5 corrected GLO-30 terrain (not FABDEM), the channel
   burned along the M5 centreline with a depth inside the logged range of the channel-geometry
   note, roughness from ESA WorldCover through HydroMT-SFINCS's own table, the M5 line weirs with
   a crest per vertex, discharge points at Combomune and below Massingir (M7's points snapped to
   the M5 centreline) and an outflow boundary at the downstream cut.
3. Timing: a synthetic flood wave (``sfincs_setup.synthetic_hydrograph``), labelled synthetic and
   not any real flood, drives the model; the grid is fixed so one event run takes under 20
   minutes (FR-15). Outputs: maximum depth and hours above 0.1, 0.5 and 1.0 m on the sub-grid
   pixels, and maximum velocity per cell (FR-17).

Every solver run is logged in ``$FLOOD_CACHE/mozambique/m8/runs.jsonl`` with its parameters and
whether its output is used (the run cap of requirements section 10 counts used runs only).
The whole check runs inside ``holdout.tuning_guard()``; the builder checks its inputs against the
hold-out roots and logs every file it opens; the solver container sees only its run folder.

Writes ``site/flood/tests/records/m8a.json``, figures under ``docs/flood/figures/m8/`` and the
report ``docs/flood/reports/MZ8a-sfincs-build-and-timing.md`` (generated from the record).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import cache, paths
from flood_lab.hazard import run_sfincs as rs
from flood_lab.mozambique import domain as dm
from flood_lab.mozambique import sfincs_setup as ss
from flood_lab.mozambique.holdout import guard_roots, tuning_guard

RECORD_ID = "m8a"
REPORT = paths.DOCS / "reports" / "MZ8a-sfincs-build-and-timing.md"
FIGURES = paths.DOCS / "figures" / "m8"
TABLES = paths.ROOT / "site" / "flood" / "data" / "mozambique"
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
EPSG = 32736  # UTM zone 36 south, as the M6 grids (mozambique.extents.UTM)
BUILDER_ENV = (
    "uv",
    "run",
    "--no-project",
    "--python",
    "3.12",
    "--with",
    "hydromt-sfincs==2.0.0",
    "--with",
    "rasterio<1.5.2; sys_platform == 'darwin'",
    "--with",
    "scipy",
    "python",
)
BUILDER = paths.ROOT / "src" / "flood_lab" / "mozambique" / "sfincs_builder.py"

# --- model choices: each is a parameter of the record with its tag (``parameters``) -------------
SUBGRID_PIXEL_M = 25.0  # sub-grid pixel; GLO-30 is about 28 by 31 m here
NR_LEVELS = 10  # HydroMT-SFINCS default
CHANNEL_DEPTH_M = 6.5  # midpoint of the logged range below
CHANNEL_DEPTH_RANGE_M = (4.0, 9.0)
BED_FLOOR_M = 0.0  # the hard check of the channel-geometry note: bed above 0 m everywhere
MANNING_CHANNEL = 0.03
MANNING_CHANNEL_RANGE = (0.014, 0.043)
MANNING_FALLBACK = 0.04  # HydroMT-SFINCS default manning_land, where WorldCover has no class
LULC_TABLE = "esa_worldcover_mapping.csv"  # shipped with HydroMT-SFINCS 2.0.0
WEIR_PAR1 = 0.6  # HydroMT-SFINCS default weir discharge coefficient
CREST_HALF_M = 45.0  # M5 crest_half_m
SRC_INSET_M = 1000.0  # inflow points this far down the centreline from the domain edge
OUTFLOW_BACK_M = 1500.0  # the outflow cut lies this far above the last centreline node
OUTFLOW_HALF_M = 25_000.0  # half length of the outflow cut and of the cross-section
OUTFLOW_FAR_M = 30_000.0  # depth of the outflow polygon beyond the cut
DIRECTION_BASE_M = 25_000.0  # valley direction at the cut: from the node this far up to the end
CROSS_SECTION_BACK_M = 3 * 200.0  # cross-section this far above the outflow cut
DTMAPOUT_S = 3600.0
DTHISOUT_S = 600.0
# synthetic wave, labelled synthetic
EVENT_DAYS = 20.0
PEAK_DAY = 6.0
WAVE_SHAPE = 3.0
LIMPOPO_PEAK = 10_000.0
ELEFANTES_PEAK = 5_000.0
LIMPOPO_BASE = 133.0  # M5 GEOGLOWS mean flow at Combomune
ELEFANTES_BASE = 91.5  # M5 GEOGLOWS mean flow below Massingir
WAVE_STEP_S = 3600.0
TREF = datetime(2001, 1, 1)  # synthetic clock: not a date of any flood
# tilted plane (solver test)
PLANE = {
    "width_m": 2000.0,
    "length_m": 20_000.0,
    "cell_m": 100.0,
    "slope": 5.0e-4,
    "manning": 0.03,
    "q_total_m3s": 200.0,
    "sources": 20,
    "hours": 36.0,
    "judge_from_m": 5000.0,
    "judge_to_m": 15_000.0,
    "tolerance": 0.05,
}


def m8_cache() -> Path:
    return cache.root() / "mozambique" / "m8"


def run_log() -> Path:
    return m8_cache() / "runs.jsonl"


def holdout_roots() -> list[Path]:
    return [Path(r) for r in guard_roots()]


# ---------------------------------------------------------------------------- shared helpers
def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _write_gdf(gdf: Any, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.geojson")
    if tmp.exists():
        tmp.unlink()
    gdf.to_file(tmp, driver="GeoJSON")
    os.replace(tmp, path)
    return str(path)


def _write_tif(path: Path, data: np.ndarray, transform: Any, nodata: float | None = None) -> None:
    import rasterio

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + ".tmp.tif")
    with rasterio.open(
        tmp,
        "w",
        driver="GTiff",
        height=data.shape[0],
        width=data.shape[1],
        count=1,
        dtype=data.dtype,
        crs=f"EPSG:{EPSG}",
        transform=transform,
        compress="deflate",
        tiled=True,
        nodata=nodata,
    ) as dst:
        dst.write(data, 1)
    os.replace(tmp, path)


def _tstr(t: datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M:%S")


def run_builder(spec: dict, folder: Path) -> dict:
    """Write the spec and run the builder in its own environment."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    spec = {**spec, "root": str(folder), "holdout_roots": [str(r) for r in holdout_roots()]}
    spec_path = folder.parent / f"{folder.name}.spec.json"
    _write_json(spec_path, spec)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    out = subprocess.run(
        [*BUILDER_ENV, str(BUILDER), str(spec_path)],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(folder.parent),
        check=False,
    )
    (folder.parent / f"{folder.name}.build.log").write_text(out.stdout + out.stderr)
    if out.returncode != 0:
        raise RuntimeError(f"builder failed ({out.returncode}): {out.stderr[-3000:]}")
    return json.loads((folder / "build.json").read_text())


def _progress(log: Path) -> float | None:
    """The last "n% complete" the solver printed."""
    import re

    found = re.findall(r"(\d+)% complete", log.read_text(errors="replace")) if log.exists() else []
    return float(found[-1]) if found else None


def solve(
    folder: Path,
    label: str,
    purpose: str,
    params: dict,
    used: bool,
    timeout: float = ss.TIME_LIMIT_S * 2,
) -> dict:
    """One solver run (Docker), logged with its parameters."""
    roots = holdout_roots()
    mount = [folder]
    if ss.outside_roots(mount, roots):
        raise PermissionError(f"FR-16: run folder under a hold-out root: {folder}")
    rec = rs.run(folder, label, timeout=timeout)
    ok = rec["exit_code"] == 0 and rec["parsed"].get("finished") and not rec["timed_out"]
    ok = ok and not rec["parsed"].get("stopped_with_error")
    entry = {
        "label": label,
        "folder": str(folder),
        "purpose": purpose,
        "parameters": params,
        "output_used": bool(used and ok),
        "finished": bool(ok),
        "started_at": rec["started_at"],
        "wall_time_s": rec["wall_time_s"],
        "exit_code": rec["exit_code"],
        "timed_out": rec["timed_out"],
        "progress_percent": _progress(folder / f"run_{label}.log"),
        "image": rec["image"],
        "image_digest": rec["image_digest"],
        "docker_mount": rec["command"][rec["command"].index("-v") + 1],
        "parsed": rec["parsed"],
    }
    ss.append_run_log(run_log(), entry)
    if not ok:
        raise RuntimeError(f"solver run {label} did not finish; see {folder}/run_{label}.log")
    return entry


def balance_from_outputs(folder: Path, inflow_m3: float, upstream: np.ndarray) -> dict:
    """Water balance of a run: inflow from the forcing, outflow through the cross-section,
    storage from ``subgrid_volume`` on the cells upstream of the cross-section."""
    import xarray as xr

    his = xr.open_dataset(folder / "sfincs_his.nc")
    q = his["crosssection_discharge"].values.reshape(len(his["time"]), -1)[:, 0]
    t = (his["time"].values - his["time"].values[0]) / np.timedelta64(1, "s")
    out = float(np.trapezoid(q, t))
    his.close()
    mp = xr.open_dataset(folder / "sfincs_map.nc")
    vol = mp["subgrid_volume"]
    first = np.nan_to_num(vol.isel(time=0).values)
    last = np.nan_to_num(vol.isel(time=-1).values)
    mp.close()
    stored = float(np.sum(last[upstream]) - np.sum(first[upstream]))
    b = ss.water_balance(inflow_m3, abs(out), stored)
    b["outflow_sign"] = 1.0 if out >= 0 else -1.0
    return b


# ---------------------------------------------------------------------------- 1. tilted plane
def plane_folder() -> Path:
    return m8_cache() / "plane"


def prepare_plane() -> dict:
    import geopandas as gpd
    import pandas as pd
    from rasterio.transform import from_origin
    from shapely.geometry import LineString, Point, box

    p = PLANE
    work = plane_folder()
    inputs = m8_cache() / "plane_inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    x0, y0 = 500_000.0, 7_300_000.0
    px = SUBGRID_PIXEL_M
    nx, ny = int(p["width_m"] / px), int(p["length_m"] / px)
    yc = y0 + p["length_m"] - (np.arange(ny) + 0.5) * px  # rows from north
    z = (p["slope"] * (yc - y0)).astype("float32")[:, None].repeat(nx, axis=1)
    dem = inputs / "plane_dem.tif"
    _write_tif(dem, z, from_origin(x0, y0 + p["length_m"], px, px))
    c = p["cell_m"]
    crs = f"EPSG:{EPSG}"
    outflow = gpd.GeoDataFrame(geometry=[box(x0 - 1, y0 - 1, x0 + p["width_m"] + 1, y0 + c - 1)])
    outflow = outflow.set_crs(crs)
    xs = x0 + (np.arange(p["sources"]) + 0.5) * p["width_m"] / p["sources"]
    ysrc = y0 + p["length_m"] - 1.5 * c
    src = gpd.GeoDataFrame(
        {
            "index": list(range(1, p["sources"] + 1)),
            "name": [f"src{i:02d}" for i in range(1, p["sources"] + 1)],
        },
        geometry=[Point(x, ysrc) for x in xs],
        crs=crs,
    )
    t0 = TREF
    t1 = t0 + timedelta(hours=p["hours"])
    q = p["q_total_m3s"] / p["sources"]
    dis = pd.DataFrame({i: [q, q] for i in src["index"]}, index=pd.to_datetime([t0, t1]))
    dis.index.name = "time"
    line = LineString([(x0 - 50, y0 + c), (x0 + p["width_m"] + 50, y0 + c)])
    crs_gdf = gpd.GeoDataFrame({"name": ["outflow"]}, geometry=[line], crs=crs)
    spec = {
        "kind": "plane",
        "grid": {
            "x0": x0,
            "y0": y0,
            "dx": c,
            "nmax": int(p["length_m"] / c),
            "mmax": int(p["width_m"] / c),
            "epsg": EPSG,
        },
        "elevation": str(dem),
        "outflow": _write_gdf(outflow, inputs / "outflow.geojson"),
        "src": _write_gdf(src, inputs / "src.geojson"),
        "dis": str(_csv(dis, inputs / "dis.csv")),
        "crs": _write_gdf(crs_gdf, inputs / "crs.geojson"),
        "subgrid": {
            "nr_levels": NR_LEVELS,
            "nr_subgrid_pixels": int(c / px),
            "manning_land": p["manning"],
        },
        "config": {
            "tref": _tstr(t0),
            "tstop": _tstr(t1),
            "dtmapout": DTMAPOUT_S,
            "dthisout": 60.0,
            "dtmaxout": p["hours"] * 3600.0,
            "coriolis": 0,
            "storezvolume": 1,
            "storevelmax": 1,
        },
    }
    return run_builder(spec, work) | {"spec": spec}


def _csv(df: Any, path: Path) -> Path:
    tmp = path.with_name(path.name + ".tmp")
    df.to_csv(tmp)
    os.replace(tmp, path)
    return path


def analyse_plane(folder: Path) -> dict:
    import xarray as xr

    p = PLANE
    mp = xr.open_dataset(folder / "sfincs_map.nc")
    zs = mp["zs"].isel(time=-1).values  # (n, m), rows from south
    msk = mp["msk"].values
    c = p["cell_m"]
    n = zs.shape[0]
    yc = (np.arange(n) + 0.5) * c  # from the south edge
    zc = p["slope"] * yc
    depth = zs - zc[:, None]
    rows = (yc >= p["judge_from_m"]) & (yc <= p["judge_to_m"])
    h_model = float(np.nanmean(depth[rows]))
    h_known = ss.normal_depth(p["q_total_m3s"] / p["width_m"], p["manning"], p["slope"])
    times = (mp["time"].values - mp["time"].values[0]) / np.timedelta64(1, "s")
    mp.close()
    upstream = msk == 1
    inflow = p["q_total_m3s"] * float(times[-1])
    bal = balance_from_outputs(folder, inflow, upstream)
    return {
        "normal_depth_known_m": h_known,
        "depth_model_m": h_model,
        "relative_error": (h_model - h_known) / h_known,
        "rows_judged": int(rows.sum()),
        "balance": bal,
    }


# ---------------------------------------------------------------------------- 2. study model
def lonlat_to_utm(lon: Any, lat: Any) -> tuple[np.ndarray, np.ndarray]:
    from pyproj import Transformer

    t = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = t.transform(np.asarray(lon, dtype=float), np.asarray(lat, dtype=float))
    return np.asarray(x), np.asarray(y)


def m5_paths() -> dict[str, Path]:
    out = cache.root() / "mozambique" / "m5" / "out"
    wc = cache.root() / "mozambique" / "m5" / "worldcover"
    return {
        "terrain": out / "m5_terrain_corrected.tif",
        "structures": out / "m5_structures.geojson",
        "domain": TABLES / "m5_domain.geojson",
        "channel": TABLES / "m5_channel_nodes.csv",
        "worldcover": sorted(wc.glob("ESA_WorldCover_10m_2021_v200_*_Map.tif")),
    }


def study_input_paths() -> list[Path]:
    """Every file the study build reads, and the folders it writes (for the FR-16 test)."""
    mp = m5_paths()
    return [
        mp["terrain"],
        mp["structures"],
        mp["domain"],
        mp["channel"],
        *mp["worldcover"],
        m8_cache(),
        run_log(),
    ]


def channel_table() -> dict[str, dict[str, np.ndarray]]:
    rows = list(csv.DictReader(m5_paths()["channel"].open(encoding="utf-8")))
    out: dict[str, dict[str, np.ndarray]] = {}
    for river in ("limpopo", "elefantes"):
        r = [x for x in rows if x["river"] == river]
        out[river] = {
            k: np.array([float(x[k]) for x in r])
            for k in ("lon", "lat", "chainage_m", "width_m", "bankfull_surface_m")
        }
    return out


def channel_lines() -> tuple[Any, dict]:
    """Centreline segments with width, bed and roughness for HydroMT's river burn."""
    import geopandas as gpd
    from shapely.geometry import LineString

    tab = channel_table()
    rows = []
    summary = {}
    lim = tab["limpopo"]
    lim_bed = ss.channel_bed(
        lim["bankfull_surface_m"], CHANNEL_DEPTH_M, BED_FLOOR_M, CHANNEL_DEPTH_RANGE_M[0]
    )
    beds = {"limpopo": lim_bed}
    ele = tab["elefantes"]
    ele_bed = ss.channel_bed(
        ele["bankfull_surface_m"], CHANNEL_DEPTH_M, BED_FLOOR_M, CHANNEL_DEPTH_RANGE_M[0]
    )
    # the Elefantes ends at the main stem: its last bed may not lie below the main stem there
    x, y = lonlat_to_utm(lim["lon"], lim["lat"])
    ex_, ey = lonlat_to_utm(ele["lon"][-1:], ele["lat"][-1:])
    k = int(np.argmin(np.hypot(x - ex_[0], y - ey[0])))
    beds["elefantes"] = ss.join_bed(float(lim_bed[k]), ele_bed)
    for river, t in tab.items():
        x, y = lonlat_to_utm(t["lon"], t["lat"])
        bed = beds[river]
        for i in range(len(x) - 1):
            rows.append(
                {
                    "river": river,
                    "rivwth": float(0.5 * (t["width_m"][i] + t["width_m"][i + 1])),
                    "rivbed": float(0.5 * (bed[i] + bed[i + 1])),
                    "manning": MANNING_CHANNEL,
                    "geometry": LineString([(x[i], y[i]), (x[i + 1], y[i + 1])]),
                }
            )
        summary[river] = {
            "nodes": len(x),
            "bed_first_m": round(float(bed[0]), 2),
            "bed_last_m": round(float(bed[-1]), 2),
            "bed_min_m": round(float(bed.min()), 2),
            "nodes_depth_cut_by_floor": int(
                np.sum(t["bankfull_surface_m"] - CHANNEL_DEPTH_M < BED_FLOOR_M)
            ),
            "width_median_m": float(np.median(t["width_m"])),
        }
    gdf = gpd.GeoDataFrame(rows, crs=f"EPSG:{EPSG}")
    return gdf, summary


def inflow_points() -> tuple[Any, dict]:
    """M7's two inflow points, snapped to the M5 centreline (its first node) and moved
    ``SRC_INSET_M`` down it so they fall in active cells."""
    import geopandas as gpd
    from shapely.geometry import Point

    tab = channel_table()
    rows, info = [], {}
    for idx, (river, place) in enumerate(
        (("limpopo", "Combomune"), ("elefantes", "Massingir Dam")), start=1
    ):
        t = tab[river]
        i = int(np.searchsorted(t["chainage_m"], SRC_INSET_M))
        x, y = lonlat_to_utm(t["lon"][i : i + 1], t["lat"][i : i + 1])
        rows.append({"index": idx, "name": river, "geometry": Point(float(x[0]), float(y[0]))})
        pt = dm.point(place)
        info[river] = {
            "m7_point": place,
            "m7_lon": pt.lon,
            "m7_lat": pt.lat,
            "node_lon": float(t["lon"][i]),
            "node_lat": float(t["lat"][i]),
            "chainage_m": float(t["chainage_m"][i]),
        }
    return gpd.GeoDataFrame(rows, crs=f"EPSG:{EPSG}"), info


def waves() -> dict[str, ss.Wave]:
    return {
        "limpopo": ss.Wave("limpopo", LIMPOPO_BASE, LIMPOPO_PEAK, PEAK_DAY * 86400.0, WAVE_SHAPE),
        "elefantes": ss.Wave(
            "elefantes", ELEFANTES_BASE, ELEFANTES_PEAK, PEAK_DAY * 86400.0, WAVE_SHAPE
        ),
    }


def forcing(days: float) -> tuple[Any, float]:
    import pandas as pd

    t = np.arange(0.0, days * 86400.0 + 1.0, WAVE_STEP_S)
    w = waves()
    df = pd.DataFrame(
        {
            1: ss.synthetic_hydrograph(t, w["limpopo"]),
            2: ss.synthetic_hydrograph(t, w["elefantes"]),
        },
        index=pd.to_datetime([TREF + timedelta(seconds=float(s)) for s in t]),
    )
    df.index.name = "time"
    vol = ss.volume_linear(t, df[1].values) + ss.volume_linear(t, df[2].values)
    return df, vol


def downstream_cut() -> dict:
    """The outflow cut: a line at right angles to the valley (the direction from the centreline
    node ``DIRECTION_BASE_M`` up to the last node; the last 5 km meander northeast) placed
    ``OUTFLOW_BACK_M`` above the last node; the cross-section lies ``CROSS_SECTION_BACK_M``
    above it."""
    t = channel_table()["limpopo"]
    x, y = lonlat_to_utm(t["lon"], t["lat"])
    end = np.array([x[-1], y[-1]])
    j = int(np.searchsorted(t["chainage_m"], t["chainage_m"][-1] - DIRECTION_BASE_M))
    d = end - np.array([x[j], y[j]])
    d /= np.hypot(*d)
    nrm = np.array([-d[1], d[0]])
    cut = end - d * OUTFLOW_BACK_M
    xs = cut - d * CROSS_SECTION_BACK_M
    return {"dir": d, "normal": nrm, "cut": cut, "xs": xs}


def outflow_geoms(cut: dict) -> tuple[Any, Any]:
    from shapely.geometry import LineString, Polygon

    d, n, c, s = cut["dir"], cut["normal"], cut["cut"], cut["xs"]
    h = OUTFLOW_HALF_M
    far = OUTFLOW_FAR_M
    poly = Polygon([c + n * h, c - n * h, c - n * h + d * far, c + n * h + d * far])
    # cross-section drawn so its left normal points downstream (SFINCS: positive to the left)
    line = LineString([s - n * h, s + n * h])
    return poly, line


def crest_sampler(terrain: Path) -> tuple[Any, Any]:
    """``sample_max(x, y, r)`` on the terrain (lon/lat raster read once) for UTM points."""
    import rasterio
    from pyproj import Transformer

    src = rasterio.open(terrain)
    z = src.read(1)
    inv = ~src.transform
    to_ll = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    # pixel size in metres at the domain's latitude
    lat0 = -24.2
    py = abs(src.transform.e) * 111_320.0
    px = abs(src.transform.a) * 111_320.0 * math.cos(math.radians(lat0))

    def sample_max(x: float, y: float, r: float) -> float:
        lon, lat = to_ll.transform(x, y)
        col, row = inv * (lon, lat)
        rr, rc = int(math.ceil(r / py)), int(math.ceil(r / px))
        r0, c0 = int(row), int(col)
        a = z[max(r0 - rr, 0) : r0 + rr + 1, max(c0 - rc, 0) : c0 + rc + 1]
        if a.size == 0 or not np.isfinite(a).any():
            return float("nan")
        return float(np.nanmax(a))

    return sample_max, src


def weir_lines(cell_m: float) -> tuple[Any, dict]:
    import geopandas as gpd
    from shapely.geometry import LineString

    s = gpd.read_file(m5_paths()["structures"])
    keep = s[s["decision"].str.startswith("line weir")].copy()
    keep = keep.explode(index_parts=False).to_crs(EPSG)
    sample_max, src = crest_sampler(m5_paths()["terrain"])
    rows = []
    rises = []
    for _, r in keep.iterrows():
        xy = np.asarray(r.geometry.coords)[:, :2]
        pts = ss.densify(xy, cell_m / 2.0)
        z = ss.crest_per_vertex(pts, sample_max, CREST_HALF_M)
        rises.append(float(z.max() - z.min()))
        rows.append(
            {
                "name": str(r["id"]),
                "kind": r["kind"],
                "crest_m5_m": float(r["crest_m"]),
                "elevation_json": json.dumps([round(float(v), 3) for v in z]),
                "crest_min_m": float(z.min()),
                "crest_max_m": float(z.max()),
                "par1": WEIR_PAR1,
                "geometry": LineString(pts),
            }
        )
    src.close()
    gdf = gpd.GeoDataFrame(rows, crs=f"EPSG:{EPSG}")
    return gdf, {
        "lines": len(gdf),
        "vertices": int(sum(len(g.coords) for g in gdf.geometry)),
        "crest_range_along_line_m_median": float(np.median(rises)) if rises else 0.0,
        "crest_range_along_line_m_max": float(np.max(rises)) if rises else 0.0,
    }


def worldcover_mosaic(bounds_ll: tuple[float, float, float, float]) -> Path:
    import rasterio
    from rasterio.merge import merge

    out = m8_cache() / "inputs" / "worldcover_domain.tif"
    if out.exists():
        return out
    srcs = [rasterio.open(p) for p in m5_paths()["worldcover"]]
    w, s, e, n = bounds_ll
    data, transform = merge(srcs, bounds=(w - 0.01, s - 0.01, e + 0.01, n + 0.01))
    profile = srcs[0].profile
    for x in srcs:
        x.close()
    profile.update(
        height=data.shape[1],
        width=data.shape[2],
        transform=transform,
        compress="deflate",
        tiled=True,
        driver="GTiff",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name("worldcover_domain.tmp.tif")
    with rasterio.open(tmp, "w", **profile) as dst:
        dst.write(data)
    os.replace(tmp, out)
    return out


def grid_for(cell_m: float) -> dict:
    import geopandas as gpd

    dom = gpd.read_file(m5_paths()["domain"]).to_crs(EPSG)
    w, s, e, n = dom.total_bounds
    x0 = math.floor(w / cell_m) * cell_m - cell_m
    y0 = math.floor(s / cell_m) * cell_m - cell_m
    mmax = int(math.ceil((e - x0) / cell_m)) + 1
    nmax = int(math.ceil((n - y0) / cell_m)) + 1
    return {"x0": x0, "y0": y0, "dx": cell_m, "nmax": nmax, "mmax": mmax, "epsg": EPSG}


def study_folder(cell_m: float) -> Path:
    return m8_cache() / f"model_{int(cell_m)}m"


def prepare_study(cell_m: float) -> dict:
    import geopandas as gpd
    from shapely.geometry import Point

    inputs = m8_cache() / "inputs" / f"{int(cell_m)}m"
    inputs.mkdir(parents=True, exist_ok=True)
    mp = m5_paths()
    rivers, channel_summary = channel_lines()
    src, src_info = inflow_points()
    weirs, weir_summary = weir_lines(cell_m)
    cut = downstream_cut()
    poly, line = outflow_geoms(cut)
    crs = f"EPSG:{EPSG}"
    obs_rows = []
    for name in ("Combomune", "Macarretane barrage", "Chókwè", "Guijá"):
        pt = dm.point(name)
        x, y = lonlat_to_utm([pt.lon], [pt.lat])
        ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
        obs_rows.append(
            {"name": ascii_name.replace(" ", "_"), "geometry": Point(float(x[0]), float(y[0]))}
        )
    dom = gpd.read_file(mp["domain"])
    wc = worldcover_mosaic(tuple(dom.total_bounds))
    days = EVENT_DAYS
    df, _ = forcing(days)
    spec = {
        "kind": "study",
        "grid": grid_for(cell_m),
        "elevation": str(mp["terrain"]),
        "domain": str(mp["domain"]),
        "outflow": _write_gdf(
            gpd.GeoDataFrame(geometry=[poly], crs=crs), inputs / "outflow.geojson"
        ),
        "rivers": _write_gdf(rivers, inputs / "rivers.geojson"),
        "lulc": str(wc),
        "lulc_table": LULC_TABLE,
        "weirs": _write_gdf(weirs, inputs / "weirs.geojson"),
        "src": _write_gdf(src, inputs / "src.geojson"),
        "dis": str(_csv(df, inputs / "dis.csv")),
        "crs": _write_gdf(
            gpd.GeoDataFrame({"name": ["downstream"]}, geometry=[line], crs=crs),
            inputs / "crs.geojson",
        ),
        "obs": _write_gdf(gpd.GeoDataFrame(obs_rows, crs=crs), inputs / "obs.geojson"),
        "subgrid": {
            "nr_levels": NR_LEVELS,
            "nr_subgrid_pixels": int(round(cell_m / SUBGRID_PIXEL_M)),
            "manning_land": MANNING_FALLBACK,
        },
        "config": {
            "tref": _tstr(TREF),
            "tstop": _tstr(TREF + timedelta(days=days)),
            "dtmapout": DTMAPOUT_S,
            "dthisout": DTHISOUT_S,
            "dtmaxout": days * 86400.0,
            "storezvolume": 1,
            "storevelmax": 1,
        },
    }
    built = run_builder(spec, study_folder(cell_m))
    summary = {
        "cell_m": cell_m,
        "spec": spec,
        "built": built,
        "channel": channel_summary,
        "inflow_points": src_info,
        "weirs": weir_summary,
        "cut": {k: [float(v) for v in cut[k]] for k in cut},
    }
    _write_json(study_folder(cell_m).parent / f"model_{int(cell_m)}m.summary.json", summary)
    return summary


# ---------------------------------------------------------------------------- 3. timing run
def set_event_days(folder: Path, days: float) -> None:
    """Shorten (or keep) a run folder's simulated time; the forcing file covers the event."""
    inp = folder / "sfincs.inp"
    lines = inp.read_text().splitlines()
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if key == "tstop":
            line = f"{'tstop':<20} = {(TREF + timedelta(days=days)).strftime('%Y%m%d %H%M%S')}"
        elif key == "dtmaxout":
            line = f"{'dtmaxout':<20} = {days * 86400.0:.1f}"
        out.append(line)
    tmp = inp.with_name("sfincs.inp.tmp")
    tmp.write_text("\n".join(out) + "\n")
    os.replace(tmp, inp)


def run_folder(cell_m: float, label: str, days: float) -> Path:
    """A run folder: the built model's files hard-linked, ``sfincs.inp`` copied and set."""
    base = study_folder(cell_m)
    out = m8_cache() / "runs" / label
    if out.exists():
        raise FileExistsError(f"{out} exists; a run folder is never overwritten")
    out.mkdir(parents=True)
    for p in base.iterdir():
        if p.is_file() and p.name.startswith("sfincs") and p.suffix != ".inp":
            os.link(p, out / p.name)
    shutil.copy2(base / "sfincs.inp", out / "sfincs.inp")
    set_event_days(out, days)
    return out


def upstream_cells(folder: Path, cut: dict) -> np.ndarray:
    """Interior cells of the control volume: all but those between the cross-section and the
    outflow boundary (the band the cross-section spans, as far as the outflow polygon reaches)."""
    import xarray as xr

    mp = xr.open_dataset(folder / "sfincs_map.nc")
    x = mp["x"].values
    y = mp["y"].values
    msk = mp["msk"].values
    mp.close()
    d = np.asarray(cut["dir"])
    n = np.asarray(cut["normal"])
    s = np.asarray(cut["xs"])
    side = (x - s[0]) * d[0] + (y - s[1]) * d[1]
    lat = (x - s[0]) * n[0] + (y - s[1]) * n[1]
    reach = CROSS_SECTION_BACK_M + OUTFLOW_FAR_M
    downstream = (side > 0) & (side < reach) & (np.abs(lat) < OUTFLOW_HALF_M)
    return (msk == 1) & ~downstream


def outputs(folder: Path, cell_m: float, days: float) -> dict:
    """Depth, duration above 0.1, 0.5 and 1.0 m and maximum velocity (FR-17)."""
    import rasterio
    import xarray as xr

    dep = folder.parent.parent / study_folder(cell_m).name / "subgrid" / "dep_subgrid.tif"
    with rasterio.open(dep) as src:
        z = src.read(1).astype("float32")
        transform = src.transform
        nodata = src.nodata
    if nodata is not None:
        z[z == nodata] = np.nan
    if transform.e < 0:
        z = z[::-1]  # rows from the south, as the map file
    factor = int(round(cell_m / SUBGRID_PIXEL_M))
    mp = xr.open_dataset(folder / "sfincs_map.nc")
    msk = mp["msk"].values
    active = np.repeat(np.repeat(msk > 0, factor, 0), factor, 1)[: z.shape[0], : z.shape[1]]
    times = (mp["time"].values - mp["time"].values[0]) / np.timedelta64(1, "s")
    steps = np.diff(times)
    if not np.allclose(steps, DTMAPOUT_S):
        raise ValueError(f"map times not every {DTMAPOUT_S} s")
    dur = ss.Duration(z.shape, DTMAPOUT_S)
    for i in range(len(times)):
        zs = mp["zs"].isel(time=i).values
        dur.add(np.where(active, ss.pixel_depth(np.nan_to_num(zs, nan=-1e9), z, factor), 0.0))
    vmax = mp["vmax"].max("timemax").values if "vmax" in mp else None
    zsmax = mp["zsmax"].max("timemax").values
    mp.close()
    out_dir = m8_cache() / "outputs" / folder.name
    files = {}

    def put(name: str, arr: np.ndarray, t: Any) -> None:
        # arrays run from the south; written north-up
        a = np.where(np.isfinite(arr), arr, np.nan).astype("float32")[::-1]
        p = out_dir / f"{name}.tif"
        _write_tif(p, a, t, nodata=float("nan"))
        files[name] = str(p)

    from rasterio.transform import from_origin

    g = grid_for(cell_m)
    tpix = from_origin(
        g["x0"], g["y0"] + z.shape[0] * SUBGRID_PIXEL_M, SUBGRID_PIXEL_M, SUBGRID_PIXEL_M
    )
    shown = np.where(active, dur.max_depth, np.nan)
    put("depth_max_m", shown, tpix)
    for thr in ss.DURATION_THRESHOLDS_M:
        put(f"hours_above_{thr:g}m", np.where(active, dur.hours(thr), np.nan), tpix)
    tcell = from_origin(g["x0"], g["y0"] + g["nmax"] * cell_m, cell_m, cell_m)
    if vmax is not None:
        put("velocity_max_ms", np.where(msk > 0, vmax, np.nan), tcell)
    event_h = dur.event_s / 3600.0
    longest = {f"{t:g}": float(np.nanmax(dur.hours(t))) for t in ss.DURATION_THRESHOLDS_M}
    wet = {
        f"{t:g}": float((dur.max_depth > t).sum() * SUBGRID_PIXEL_M**2 / 1e6)
        for t in ss.DURATION_THRESHOLDS_M
    }
    return {
        "files": files,
        "maps": dur.maps,
        "event_hours": event_h,
        "event_hours_set": days * 24.0,
        "longest_hours": longest,
        "area_km2_deeper_than": wet,
        "depth_max_m": float(np.nanmax(shown)),
        "velocity_max_ms": float(np.nanmax(np.where(msk > 0, vmax, np.nan)))
        if vmax is not None
        else None,
        "zsmax_finite_cells": int(np.isfinite(zsmax).sum()),
        "bytes": {k: os.path.getsize(v) for k, v in files.items()},
    }


def do_run(
    cell_m: float,
    label: str,
    days: float,
    used: bool,
    purpose: str,
    timeout: float = ss.TIME_LIMIT_S * 2,
) -> dict:
    folder = run_folder(cell_m, label, days)
    params = {
        "cell_m": cell_m,
        "event_days": days,
        "subgrid_pixel_m": SUBGRID_PIXEL_M,
        "channel_depth_m": CHANNEL_DEPTH_M,
        "manning_channel": MANNING_CHANNEL,
        "forcing": "synthetic wave",
        "limpopo_peak_m3s": LIMPOPO_PEAK,
        "elefantes_peak_m3s": ELEFANTES_PEAK,
        "peak_day": PEAK_DAY,
    }
    params["timeout_s"] = timeout
    entry = solve(folder, label, purpose, params, used, timeout)
    return {"entry": entry, "folder": str(folder)}


def analyse_run(cell_m: float, label: str, days: float) -> dict:
    folder = m8_cache() / "runs" / label
    summary = json.loads((m8_cache() / f"model_{int(cell_m)}m.summary.json").read_text())
    cut = {k: np.array(v) for k, v in summary["cut"].items()}
    _, inflow = forcing(days)
    up = upstream_cells(folder, cut)
    bal = balance_from_outputs(folder, inflow, up)
    res = {"balance": bal, "outputs": outputs(folder, cell_m, days)}
    _write_json(folder / "analysis.json", res)
    return res


# ---------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plane")
    b = sub.add_parser("build")
    b.add_argument("--cell", type=float, required=True)
    r = sub.add_parser("run")
    r.add_argument("--cell", type=float, required=True)
    r.add_argument("--label", required=True)
    r.add_argument("--days", type=float, default=EVENT_DAYS)
    r.add_argument("--used", action="store_true")
    r.add_argument("--purpose", default="timing")
    r.add_argument("--timeout", type=float, default=ss.TIME_LIMIT_S * 2)
    a = sub.add_parser("analyse")
    a.add_argument("--cell", type=float, required=True)
    a.add_argument("--label", required=True)
    a.add_argument("--days", type=float, default=EVENT_DAYS)
    sub.add_parser("record")
    args = ap.parse_args(argv)
    with tuning_guard():
        if args.cmd == "plane":
            built = prepare_plane()
            entry = solve(plane_folder(), "plane", "solver test: tilted plane", PLANE, True)
            res = {"built": built, "run": entry, "analysis": analyse_plane(plane_folder())}
            _write_json(m8_cache() / "plane_result.json", res)
            print(json.dumps(res["analysis"], indent=1))
        elif args.cmd == "build":
            s = prepare_study(args.cell)
            print(json.dumps({k: s[k] for k in ("cell_m", "channel", "weirs")}, indent=1))
            print(json.dumps(s["built"]["mask_counts"]), s["built"]["wall_s"])
        elif args.cmd == "run":
            res = do_run(args.cell, args.label, args.days, args.used, args.purpose, args.timeout)
            print(json.dumps(res["entry"], indent=1, default=str))
        elif args.cmd == "analyse":
            res = analyse_run(args.cell, args.label, args.days)
            print(json.dumps(res, indent=1, default=str))
        elif args.cmd == "record":
            from flood_lab.checks import m8_sfincs_report as rep

            rep.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
