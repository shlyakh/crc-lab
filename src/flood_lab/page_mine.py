"""Data of the "my building" page (site/flood/mine/): flood class per building, citywide.

``python -m flood_lab.page_mine`` (``just flood-mine``) reads the citywide building elevation table
and PLUTO (``sources.citywide``; ``--fetch`` asks the API first), the four NYC Stormwater Flood
Maps (``sources.nyc_flood_maps``) and FAST's riverine curve assignment, and writes under
``site/flood/data/mine/``:

- ``b/<prefix>.json``: one record per building that has a mapped depth class or future high tides
  within ``NEAR_M`` of its point in some scenario, or lies in the Brooklyn study area, keyed by BIN
  and split by the BIN's first ``PREFIX`` digits (fields in ``compact``);
- ``curves.json``: FAST's Specific Occupancy ID to curve table and the curves it names, in metres
  above first floor and damage ratios, with the loss rules the page applies;
- ``coastal/<save point>.json``: still-water levels on a grid of return periods at each NACCS save
  point a building uses (``page_mine_coastal``, rules MC-1 to MC-5);
- ``meta.json``: scenarios, class meanings, the rule, counts and the files read.

Rules (each also stated on the page):

- M-1 Point: a building is the point of the city's table (latitude, longitude), not its footprint.
- M-2 Worst class within ``NEAR_M``: a scenario's class is the highest depth code (1 or 2) of any
  polygon within ``NEAR_M`` of the point, else 0 (no flooding mapped). Code 3 (future high tides)
  never becomes a class; a building within ``NEAR_M`` of a code-3 polygon is flagged instead.
- M-3 Keys: a BIN that is empty or a placeholder (``is_million_bin``) is never written; such a
  building is found by location on the page.
- M-4 Curve inputs, from PLUTO by the table's BBL with the Brooklyn rules of ``assets.exposures``:
  occupancy A-2/A-3 (``pluto_occupancy``); storeys A-4 (``round_storeys`` of NumFloors, the lot's
  tallest building, flagged when the lot has several buildings); basement A-5 (``pluto_basement``
  where it gives Y or N, else the city's subgrade flag). An input that is not known stays empty
  and the page asks for it.

Nothing here turns a class into a depth or a loss: the page does that with the curves.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from lab_common.io import write_text_atomic

from . import cache, paths
from . import page_mine_coastal as coastal
from .assets import buildings, exposures
from .curves import hazus
from .curves.readers import FOOT_M
from .page_analyse import OCCUPANCY
from .sources import chs_city, citywide, fema_zones, nyc_flood_maps

OUT = paths.SITE / "data" / "mine"
#: M-2 [P]: radius around the point within which a polygon counts, metres
NEAR_M = 10.0
LUT = "hazus-flood-functions/fast/Building_DDF_Riverine_LUT_Hazus4p0.csv"
#: MC-4: FAST's coastal A-zone table (C10, decision D4)
LUT_COASTAL = "hazus-flood-functions/fast/Building_DDF_CoastalA_LUT_Hazus4p0.csv"
LIBRARY = "hazus-flood-functions/fast/flBldgStructDmgFn.csv"
STUDY_AREA = paths.SITE / "data" / "study_area.geojson"
PREFIX = 4
SCENARIO_ORDER = ("limited-current", "moderate-current", "moderate-2050", "extreme-2080")
#: depth on the ground of each class, metres: low end and high end (None: open-ended)
CLASS_DEPTH_M = {1: (4 * 0.0254, 12 * 0.0254), 2: (12 * 0.0254, None)}


def classes_near(
    points: np.ndarray, polygons: gpd.GeoDataFrame, near_ft: float
) -> tuple[np.ndarray, np.ndarray]:
    """M-2 for points and polygons in one projected CRS in feet: (class 0/1/2, tidal flag)."""
    parts = polygons.explode(index_parts=False).reset_index(drop=True)
    tree = shapely.STRtree(parts.geometry.values)
    i, j = tree.query(points, predicate="dwithin", distance=near_ft)
    codes = parts["code"].to_numpy()[j]
    depth = np.zeros(len(points), dtype=np.int8)
    wet = np.isin(codes, nyc_flood_maps.DEPTH_CODES)
    np.maximum.at(depth, i[wet], codes[wet].astype(np.int8))
    tidal = np.zeros(len(points), dtype=bool)
    tidal[i[codes == nyc_flood_maps.TIDAL_CODE]] = True
    return depth, tidal


def curve_inputs(bbl: str, subgrade: str, pluto: pd.DataFrame) -> dict[str, Any]:
    """M-4: occupancy, storeys and basement with where each came from; "" or None if not known."""
    out: dict[str, Any] = {
        "occ": "",
        "occ_src": "",
        "st": None,
        "st_src": "",
        "bs": "",
        "bs_src": "",
    }
    lot = pluto.loc[bbl] if bbl and bbl in pluto.index else None
    if lot is not None:
        cls = lot["bldgclass"]
        units = None if pd.isna(lot["unitsres"]) else float(lot["unitsres"])
        try:
            occ, reason = exposures.pluto_occupancy(cls, units)
        except KeyError:
            occ, reason = "", ""
        if occ:
            out["occ"], out["occ_src"] = occ, f"PLUTO building class {cls} ({reason})"
        floors = None if pd.isna(lot["numfloors"]) else float(lot["numfloors"])
        storeys = exposures.round_storeys(floors)
        if storeys is not None:
            several = not pd.isna(lot["numbldgs"]) and lot["numbldgs"] > 1
            out["st"] = storeys
            out["st_src"] = (
                "PLUTO floors of the lot's tallest building" if several else "PLUTO floors"
            )
        single = not pd.isna(lot["numbldgs"]) and lot["numbldgs"] == 1
        pb = exposures.pluto_basement(lot["bsmtcode"], cls, single)
        if pb:
            out["bs"], out["bs_src"] = pb, f"PLUTO basement code {lot['bsmtcode']}"
    if not out["bs"] and subgrade in ("Y", "N"):
        out["bs"], out["bs_src"] = subgrade, "city subgrade flag"
    return out


def compact(
    depth: list[int], tidal: list[int], b: pd.Series, inputs: dict[str, Any], in_study: bool
) -> dict[str, Any]:
    """One building as written: ``c`` class per scenario; ``t`` future high tides per scenario
    (only when any); ``bbl``, ``zg``, ``zf`` (feet), ``sg`` the city's row; ``occ``, ``st``, ``bs``
    the curve inputs (M-4) with their sources as codes: ``cls`` the PLUTO class the occupancy came
    from, ``stl`` 1 when the floors are the lot's tallest building's, ``bsp`` the PLUTO
    basement code the flag came from (absent: the city's subgrade flag); ``sa`` 1 inside the
    study area."""
    rec: dict[str, Any] = {"c": depth}
    if any(tidal):
        rec["t"] = tidal
    rec["bbl"] = b["bbl"]
    for key, column in (("zg", "z_grade"), ("zf", "z_floor")):
        if not pd.isna(b[column]):
            rec[key] = round(float(b[column]), 3)
    if b["subgrade"]:
        rec["sg"] = b["subgrade"]
    if inputs["occ"]:
        rec["occ"] = inputs["occ"]
        rec["cls"] = inputs["occ_src"].split()[3]
    if inputs["st"] is not None:
        rec["st"] = inputs["st"]
        if "tallest" in inputs["st_src"]:
            rec["stl"] = 1
    if inputs["bs"]:
        rec["bs"] = inputs["bs"]
        if inputs["bs_src"].startswith("PLUTO"):
            rec["bsp"] = inputs["bs_src"].split()[-1]
    if in_study:
        rec["sa"] = 1
    return rec


def curves_file(root: Path) -> dict[str, Any]:
    """FAST's riverine and coastal A-zone assignments and the structure curves they name, metres
    and ratios."""
    library = hazus.read_library(root / LIBRARY)

    def table(path: str) -> dict[str, int]:
        lut = hazus.read_assignment(root / path)
        return {
            str(r.SpecificOccupId): int(r.DDF_ID)
            for r in lut.drop_duplicates("SpecificOccupId", keep="first").itertuples()
        }

    assign, assign_coastal = table(LUT), table(LUT_COASTAL)
    curves = {}
    for ddf in sorted(set(assign.values()) | set(assign_coastal.values())):
        c = library[ddf]
        curves[str(ddf)] = {
            "occupancy": c.occupancy,
            "description": c.description,
            "source": c.source,
            "depth_m": [round(d * FOOT_M, 6) for d in c.depth_ft],
            "ratio": [round(p / 100.0, 6) for p in c.percent],
        }
    return {
        "datum": "metres above first floor",
        "assignment": "FEMA FAST Building DDF lookup tables (Hazus 4.0), riverine for rain and "
        "coastal A-zone for storm tide (else the rain curve), first row per ID",
        "files": [LUT, LUT_COASTAL, LIBRARY],
        "rules": {
            "BD-1/BD-6": "a building whose ground is dry has no loss",
            "BD-2": "the curve is read at depth on the ground less first-floor height",
            "BD-3": "below the lowest point: the lowest point's value with a basement, 0 without, "
            "not available when the basement is not known",
            "BD-4": "above the highest point: not available; a curve is never extrapolated",
        },
        "class_depth_m": {str(k): list(v) for k, v in CLASS_DEPTH_M.items()},
        "occupancy": OCCUPANCY,
        "lut": assign,
        "lut_coastal": assign_coastal,
        "curves": curves,
    }


def build(root: Path) -> dict[str, Any]:
    bes, bes_query = citywide.read_bes(root)
    pluto, pluto_query = citywide.read_pluto(root)
    rows = len(bes)
    bes["bin"] = bes["bin"].map(buildings.normal_bin)
    keyed = bes[(bes["bin"] != "") & ~bes["bin"].map(buildings.is_million_bin)]
    keyed = keyed.dropna(subset=["latitude", "longitude"])
    duplicates = int(keyed["bin"].duplicated().sum())
    keyed = keyed.drop_duplicates("bin", keep="first").reset_index(drop=True)
    lonlat = gpd.GeoSeries(gpd.points_from_xy(keyed["longitude"], keyed["latitude"]), crs=4326)
    points = lonlat.to_crs(nyc_flood_maps.SOURCE_CRS).values
    near_ft = NEAR_M / FOOT_M

    depth = np.zeros((len(keyed), len(SCENARIO_ORDER)), dtype=np.int8)
    tidal = np.zeros((len(keyed), len(SCENARIO_ORDER)), dtype=bool)
    for k, sid in enumerate(SCENARIO_ORDER):
        scenario = nyc_flood_maps.SCENARIOS[sid]
        polygons = nyc_flood_maps.read_polygons(nyc_flood_maps.source_path(scenario, root))
        depth[:, k], tidal[:, k] = classes_near(points, polygons, near_ft)

    area = gpd.read_file(STUDY_AREA).to_crs(4326).geometry.union_all()
    in_study = shapely.contains_xy(area, keyed["longitude"], keyed["latitude"])
    arrays, sp_files, coastal_meta = coastal.build_city(root, lonlat, NEAR_M)
    written = (depth > 0).any(axis=1) | tidal.any(axis=1) | in_study | (arrays["area"] > 0)

    shards: dict[str, dict[str, Any]] = {}
    for n in np.flatnonzero(written):
        b = keyed.iloc[n]
        inputs = curve_inputs(b["bbl"], b["subgrade"], pluto)
        rec = compact(
            depth[n].tolist(), tidal[n].astype(int).tolist(), b, inputs, bool(in_study[n])
        )
        if arrays["area"][n] > 0:
            rec["fz"] = int(arrays["area"][n])
            rec["fzz"] = arrays["zone"][n]
            if arrays["bfe"][n] is not None:
                rec["bfe"] = arrays["bfe"][n]
            rec["sp"] = arrays["sp"][n]
            rec["spd"] = round(float(arrays["dist_m"][n]))
        shards.setdefault(b["bin"][:PREFIX], {})[b["bin"]] = rec

    if OUT.exists():
        for old in [*(OUT / "b").glob("*.json"), *(OUT / "coastal").glob("*.json")]:
            old.unlink()
    for sp, doc in sp_files.items():
        write_text_atomic(
            OUT / "coastal" / f"{sp}.json", json.dumps(doc, separators=(",", ":")) + "\n"
        )
    for prefix, recs in sorted(shards.items()):
        text = json.dumps(dict(sorted(recs.items())), separators=(",", ":"))
        write_text_atomic(OUT / "b" / f"{prefix}.json", text + "\n")
    write_text_atomic(OUT / "curves.json", json.dumps(curves_file(root), indent=1) + "\n")

    counts = {
        "rows_read": rows,
        "keyed_buildings": len(keyed),
        "dropped_no_bin_or_placeholder_or_no_point": rows - len(keyed) - duplicates,
        "duplicate_bins_dropped": duplicates,
        "written": int(written.sum()),
        "in_study_area": int(in_study.sum()),
        "by_scenario": {
            sid: {
                "class_1": int((depth[:, k] == 1).sum()),
                "class_2": int((depth[:, k] == 2).sum()),
                "future_high_tides": int(tidal[:, k].sum()),
            }
            for k, sid in enumerate(SCENARIO_ORDER)
        },
    }
    meta = {
        "scenarios": [
            {"id": sid, "title": nyc_flood_maps.SCENARIOS[sid].title} for sid in SCENARIO_ORDER
        ],
        "labels": {str(k): v for k, v in nyc_flood_maps.LABELS.items()},
        "near_m": NEAR_M,
        "prefix": PREFIX,
        "shards": sorted(shards),
        "counts": counts,
        "coastal": coastal_meta,
        "sources": {
            "bsin-59hv": {
                "rows": bes_query["rows"],
                "fetched_at": bes_query["files"][0]["fetched_at"],
                "sha256": [f["sha256"] for f in bes_query["files"]],
            },
            "64uk-42ks": {
                "rows": pluto_query["rows"],
                "fetched_at": pluto_query["files"][0]["fetched_at"],
                "sha256": [f["sha256"] for f in pluto_query["files"]],
            },
            "9i7c-xyvv": {"zip_sha256": nyc_flood_maps.ZIP_SHA256},
        },
    }
    write_text_atomic(OUT / "meta.json", json.dumps(meta, indent=1) + "\n")
    return meta


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="ask the API for both tables first")
    args = parser.parse_args(argv)
    root = cache.root()
    if args.fetch:
        citywide.fetch_bes(root)
        citywide.fetch_pluto(root)
        fema_zones.fetch(root)
        chs_city.fetch(root)
    meta = build(root)
    print(json.dumps(meta["counts"], indent=1))


if __name__ == "__main__":
    main()
