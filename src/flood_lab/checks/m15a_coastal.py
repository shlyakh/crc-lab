"""M15a check: present-day coastal flooding of Mozambique from published maps (screening).

    uv run --extra flood python -m flood_lab.checks.m15a_coastal [--fetch] [--page-only]

Mozambique stage M15a (docs/flood/work-items/mozambique-coastal-screening.md). It is not M15 of
the plan (the Beira model), which stays as it is.

1. Hazard, whole coast: WRI Aqueduct Floods coastal maps, "historical, no subsidence", nine
   return periods, brought onto M2's JRC pixel grid (``mozambique.coastal``, statement there);
   land only (inside COD-AB ADM0, JRC permanent water left out); area by depth class.
2. Exposure as M2: people (GHSL 2025), buildings (Open Buildings v3, M2's table) and cropland
   (WorldCover 2021) on that land, national and by province.
3. Sea against river at 100 years: sea only, river only (JRC, ``spurious_masked``) and both.
4. Two maps at Beira: Aqueduct, Deltares 1 km and Deltares 90 m (MERIT-DEM, sea level 2018) on
   Deltares' 90 m grid: areas, depth distribution, critical success index between each pair.
5. Plausibility, not validation: what the files say about water level, against the two Idai
   high-water marks of the checked research note (E5).

Writes ``site/flood/tests/records/m15a.json``, the report ``docs/flood/reports/MZ15a-coastal-
screening.md``, the page data ``site/mozambique/coastal/coastal.json`` and its ``coastal_*.png``
images (generated from the record and the run). Nothing is typed: what could not be computed is
listed under ``not_obtained``.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import net, paths
from flood_lab.checks.m2_exposure import _relative, peak_rss_mb, read_mask
from flood_lab.mozambique import coastal as co
from flood_lab.mozambique import coastal_sources as cs
from flood_lab.mozambique import exposure as ex
from flood_lab.mozambique import exposure_sources as srcs
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.reference import jrc_maps

RECORD_ID = "m15a"
REPORT = paths.DOCS / "reports" / "MZ15a-coastal-screening.md"
# A folder of its own: page_mozambique removes every file in site/mozambique/data/ it did not write.
OUT = paths.ROOT / "site" / "mozambique" / "coastal"
PAGE_FILE = "coastal.json"
M2_RECORD = paths.RECORDS / "m2.json"
HEADLINE_PERIOD = 100
#: the Beira box (west, south, east, north): Beira, the Púnguè and Búzi mouths; proposed in the
#: work item (about 34.3 to 35.3 E, 20.4 to 19.4 S) and taken as proposed
BEIRA = (34.3, -20.4, 35.3, -19.4)
#: Deltares 1 km read with this margin round the box so that every 90 m cell finds its 1 km cell
KM_MARGIN = 0.05
#: the box of the probe of 20 Dec 2026 (scratch probe2.py), and what it read: a regression check
PROBE_BOX = (34.6, -20.1, 35.2, -19.5)
PROBE = {"90m": {"wet_cells": 91556, "max_m": 10.18}, "1km": {"wet_cells": 589, "max_m": 6.74}}
STRIP_CELLS = 24
SUM_TOLERANCE = 0.005
M2_TOLERANCE = 1e-6
#: a JRC pixel centre must lie further than this from an Aqueduct cell edge (in JRC pixels) for
#: the assignment of statement rule 2 to be independent of rounding
EDGE_MIN_PIXELS = 1e-4
#: E5 of docs/research/mozambique-coastal-checked.md [S]: Nederhoff 2024 p. 9
IDAI_MARKS = {
    "estuary_m_amsl": 3.6,
    "open_coast_m_amsl": 2.9,
    "source": "Nederhoff 2024 p. 9, via docs/research/mozambique-coastal-checked.md E5 [S]: "
    "observed Idai high-water marks near Beira, 3.6 m in the estuary and 2.9 m above mean sea "
    "level on the open coast",
}
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
CLASS_NOTE = (
    "Depth classes of the sea (under 0.5 m, 0.5 to 1 m, 1 to 2 m, over 2 m) are placeholders of "
    "this study [P], not from a source."
)
LIMITS = (
    "Screening: global maps of about 1 km (Aqueduct) checked against 90 m and 1 km maps of "
    "another publisher at Beira; not detailed flood inundation mapping.",
    "No flood defences in either map.",
    "Sea and rivers are separate maps from different models; they are compared here, never "
    "added into one probability.",
    "Static (bathtub-type) flooding of land connected to the sea, with the water level lowered "
    "over land (attenuation); no waves, rain or river flow.",
    "Aqueduct's baseline is tide and surge of 1979 to 2014 on MERIT terrain without subsidence; "
    "Deltares' is sea level of 2018 with tide and surge of 1979 to 2018 (GTSM, ERA5).",
    "A whole JRC pixel (about 90 m) counts as flooded when the coarse cell containing its centre "
    "gives a depth; at about 1 km this overstates small wet patches and understates none.",
)
TOKENS = ("--sea-1", "--sea-2", "--sea-3", "--sea-4", "--sea-5")


# ---------------------------------------------------------------------------- set-up
def setup() -> dict[str, Any]:
    from flood_lab.mozambique import boundary as boundary_mod
    from flood_lab.mozambique import jrc_files
    from flood_lab.page_mozambique import CELL, TILES, Mosaic

    found = boundary_mod.load(live=False)
    root = jrc_files.folder()
    mosaic = Mosaic(root, TILES)
    spurious = {
        t: jrc_maps.Tiff(root / "Spurious_Depths" / f"{t}_spurious_depth_areas.tif") for t in TILES
    }
    grid, c0, r0 = ex.grid_for(mosaic, found.adm0.bounds, CELL)
    return {
        "boundary": found,
        "mosaic": mosaic,
        "spurious": spurious,
        "grid": grid,
        "c0": c0,
        "r0": r0,
        "tiles": TILES,
        "jrc_root": root,
    }


def _input(path: Path, url: str) -> Input:
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url)


def read_aqueduct(window_box: tuple[float, ...]) -> dict[str, Any]:
    """Every period's Mozambique window through GDAL, and again through the lab's LZW reader."""
    path100 = cs.aqueduct_path(HEADLINE_PERIOD)
    profile = cs.aqueduct_profile(path100)
    window = co.window_of(profile["transform"], window_box)
    raw, depth, second = [], [], {}
    for p in cs.AQUEDUCT_PERIODS:
        path = cs.aqueduct_path(p)
        prof = cs.aqueduct_profile(path)
        if prof["transform"] != profile["transform"] or prof["nodata"] != profile["nodata"]:
            raise ValueError(f"{path.name}: grid or nodata differs from the 100-year file")
        a = cs.read_window_rasterio(path, window)
        raw.append(a)
        depth.append(co.sea_depth(a, prof["nodata"]))
        with cs.LzwStrips(path) as tiff:
            b = tiff.read(window)
        same = (a == b) | (np.isnan(a) & np.isnan(b))
        second[str(p)] = {
            "cells": int(a.size),
            "differing_cells": int((~same).sum()),
            "max_abs_difference": float(np.nanmax(np.abs(a - b))),
        }
    return {
        "profile": profile,
        "window": list(window),
        "grid": co.grid_of_window(profile["transform"], window),
        "depth": np.stack(depth),
        "nodata_cells": int((raw[0] == profile["nodata"]).sum()),
        "zero_cells": int((raw[0] == 0).sum()),
        "second_reader": second,
    }


# ---------------------------------------------------------------------------- country run
def tally(
    ctx: dict[str, Any],
    aq: dict[str, Any],
    layers: dict[str, np.ndarray | None],
    regions: list[Any],
) -> dict[str, Any]:
    grid: ex.Grid = ctx["grid"]
    coarse: co.CoarseGrid = aq["grid"]
    mosaic = ctx["mosaic"]
    region = ex.rasterize_regions(grid, regions)
    adm0 = ex.rasterize_regions(grid, [ctx["boundary"].adm0]).astype(bool)
    lon = co.centres(grid.west, grid.dx, grid.width)
    lat_all = co.centres(grid.north, grid.dy, grid.height, sign=-1)
    cols = coarse.col_of(lon)
    rows_all = coarse.row_of(lat_all)
    edge = {
        "columns": co.edge_distance(lon, coarse.west, coarse.dx) * coarse.dx / grid.dx,
        "rows": co.edge_distance(lat_all, coarse.north, -coarse.dy) * coarse.dy / grid.dy,
    }
    per_cell = {
        "columns": np.bincount(cols[(cols >= 0) & (cols < coarse.width)]),
        "rows": np.bincount(rows_all[(rows_all >= 0) & (rows_all < coarse.height)]),
    }
    t = co.SeaTally(len(regions), cs.AQUEDUCT_PERIODS, HEADLINE_PERIOD)
    k_river = jrc_maps.PERIODS.index(HEADLINE_PERIOD)
    flags = np.zeros((len(cs.AQUEDUCT_PERIODS), coarse.height, coarse.width), dtype=bool)
    overlap_cells = np.zeros((3, coarse.height, coarse.width), dtype=bool)  # sea, river, both
    step = STRIP_CELLS * grid.cell
    c0, r0 = ctx["c0"], ctx["r0"]
    for top in range(0, grid.height, step):
        bottom = min(grid.height, top + step)
        rows = rows_all[top:bottom]
        depths, water = mosaic.read(c0, r0 + top, c0 + grid.width, r0 + bottom)
        spur = read_mask(mosaic, ctx["spurious"], c0, r0 + top, c0 + grid.width, r0 + bottom)
        river = ~np.isnan(depths[k_river]) & ~spur
        del depths
        north_edges = grid.north - np.arange(top, bottom) * grid.dy
        area = np.broadcast_to(
            ex.row_area_km2(north_edges, grid.dy, grid.dx)[:, None], (bottom - top, grid.width)
        ).astype(np.float64)
        metrics = [area]
        for name in ("people", "buildings", "cropland_ha"):
            held = layers.get(name)
            metrics.append(
                held[top:bottom].astype(np.float64)
                if held is not None
                else np.zeros((bottom - top, grid.width))
            )
        sea = co.sample(aq["depth"], rows, cols)
        counted = t.add(sea, river, water, region[top:bottom], adm0[top:bottom], metrics)
        flags |= co.cell_flags(counted, rows, cols, flags.shape[1:])
        land = adm0[top:bottom] & ~water
        s100 = counted[t.k100]
        r100 = river & land
        overlap_cells |= co.cell_flags(
            np.stack([s100 & ~r100, r100 & ~s100, s100 & r100]), rows, cols, flags.shape[1:]
        )
        del sea, counted, water, spur, river, metrics
    return {
        "tally": t,
        "flags": flags,
        "overlap_cells": overlap_cells,
        "edge_distance_pixels": edge,
        "fine_per_coarse": {k: sorted({int(x) for x in v if x}) for k, v in per_cell.items()},
    }


# ---------------------------------------------------------------------------- Beira
def beira(ctx: dict[str, Any], aq: dict[str, Any]) -> dict[str, Any]:
    """The three maps on Deltares' 90 m grid in the box (statement rule 7)."""
    found = ctx["boundary"]
    mosaic = ctx["mosaic"]
    fine = cs.load_deltares_window(cs.deltares_path("90m"))
    inun, lat = co.north_up(fine["inun"], fine["lat"])
    g90 = co.grid_of_centres(lat, fine["lon"])
    b90 = co.sea_depth(inun, -9999.0)
    pad = (BEIRA[0] - KM_MARGIN, BEIRA[1] - KM_MARGIN, BEIRA[2] + KM_MARGIN, BEIRA[3] + KM_MARGIN)
    km = cs.load_deltares_1km(cs.deltares_path("1km"), pad)
    kin, klat = co.north_up(km["inun"], km["lat"])
    gkm = co.grid_of_centres(klat, km["lon"])
    bkm_native = co.sea_depth(kin, -9999.0)
    lon90 = co.centres(g90.west, g90.dx, g90.width)
    lat90 = co.centres(g90.north, g90.dy, g90.height, sign=-1)
    a_on = co.sample(
        aq["depth"][cs.AQUEDUCT_PERIODS.index(HEADLINE_PERIOD)],
        aq["grid"].row_of(lat90),
        aq["grid"].col_of(lon90),
    )
    k_on = co.sample(bkm_native, gkm.row_of(lat90), gkm.col_of(lon90))
    egrid = ex.Grid(
        west=g90.west,
        north=g90.north,
        dx=g90.dx,
        dy=g90.dy,
        height=g90.height,
        width=g90.width,
        cell=1,
    )
    adm0 = ex.rasterize_regions(egrid, [found.adm0]).astype(bool)
    jc = np.floor((lon90 - mosaic.left) / mosaic.dx).astype(np.int64)
    jr = np.floor((mosaic.top - lat90) / mosaic.dy).astype(np.int64)
    _, water_win = mosaic.read(int(jc.min()), int(jr.min()), int(jc.max()) + 1, int(jr.max()) + 1)
    water = water_win[(jr - jr.min())[:, None], (jc - jc.min())[None, :]]
    land = adm0 & ~water
    area = co.pixel_areas(g90)
    maps = {"aqueduct_1km": a_on, "deltares_1km": k_on, "deltares_90m": b90}
    on_grid = {k: co.depth_summary(v, land, area) for k, v in maps.items()}
    wet = {k: land & ~np.isnan(v) for k, v in maps.items()}
    names = list(maps)
    pairs = {
        f"{a}|{b}": co.csi(wet[a], wet[b], area)
        for i, a in enumerate(names)
        for b in names[i + 1 :]
    }
    # native cells in the box (sea and land alike)
    awin = co.window_of(aq["profile"]["transform"], BEIRA)
    a0 = aq["window"]
    a_box = aq["depth"][
        cs.AQUEDUCT_PERIODS.index(HEADLINE_PERIOD),
        awin[1] - a0[1] : awin[3] - a0[1],
        awin[0] - a0[0] : awin[2] - a0[0],
    ]
    klon = co.centres(gkm.west, gkm.dx, gkm.width)
    klat_c = co.centres(gkm.north, gkm.dy, gkm.height, sign=-1)
    kr = (klat_c >= BEIRA[1]) & (klat_c <= BEIRA[3])
    kc = (klon >= BEIRA[0]) & (klon <= BEIRA[2])
    k_box = bkm_native[np.ix_(kr, kc)]
    native = {
        "aqueduct_1km": co.native_summary(a_box),
        "deltares_1km": co.native_summary(k_box),
        "deltares_90m": co.native_summary(b90),
    }

    # the probe of 20 Dec, in its own box
    def probe(depth: np.ndarray, plat: np.ndarray, plon: np.ndarray) -> dict[str, Any]:
        rr = (plat >= PROBE_BOX[1]) & (plat <= PROBE_BOX[3])
        cc = (plon >= PROBE_BOX[0]) & (plon <= PROBE_BOX[2])
        sub = depth[np.ix_(rr, cc)]
        return {"wet_cells": int((~np.isnan(sub)).sum()), "max_m": float(np.nanmax(sub))}

    probes = {"90m": probe(b90, lat90, lon90), "1km": probe(bkm_native, klat_c, klon)}
    # display: Aqueduct and Deltares 1 km on their own cells, Deltares 90 m on its own
    a_grid = co.grid_of_window(aq["profile"]["transform"], awin)
    k_rows, k_cols = np.nonzero(kr)[0], np.nonzero(kc)[0]
    k_grid = co.CoarseGrid(
        west=gkm.west + k_cols[0] * gkm.dx,
        north=gkm.north - k_rows[0] * gkm.dy,
        dx=gkm.dx,
        dy=gkm.dy,
        height=len(k_rows),
        width=len(k_cols),
    )
    a_flags = co.cell_flags(
        wet["aqueduct_1km"],
        a_grid.row_of(lat90),
        a_grid.col_of(lon90),
        (a_grid.height, a_grid.width),
    )
    k_flags = co.cell_flags(
        wet["deltares_1km"],
        k_grid.row_of(lat90),
        k_grid.col_of(lon90),
        (k_grid.height, k_grid.width),
    )
    return {
        "box": list(BEIRA),
        "common_grid": {
            "west": g90.west,
            "north": g90.north,
            "dx": g90.dx,
            "dy": g90.dy,
            "rows": g90.height,
            "cols": g90.width,
        },
        "deltares_1km_grid": {"dx": gkm.dx, "dy": gkm.dy, "west": gkm.west, "north": gkm.north},
        "land_cells": int(land.sum()),
        "land_km2": float(np.broadcast_to(area, land.shape)[land].sum()),
        "on_common_grid": on_grid,
        "csi": pairs,
        "native": native,
        "probe": probes,
        "edge_distance_cells": {
            "aqueduct_columns": co.edge_distance(lon90, aq["grid"].west, aq["grid"].dx),
            "deltares_1km_columns": co.edge_distance(lon90, gkm.west, gkm.dx),
        },
        "attributes": {
            "deltares_90m": fine["ledger"]["attrs"],
            "deltares_90m_global": fine["ledger"]["global_attrs"],
            "deltares_1km": km["attrs"],
            "deltares_1km_global": km["global_attrs"],
            "aqueduct_tags": aq["profile"]["tags"],
        },
        "_images": {
            "aqueduct_1km": (a_grid, co.display_index(a_box, a_flags)),
            "deltares_1km": (k_grid, co.display_index(k_box, k_flags)),
            "deltares_90m": (g90, co.display_index(b90, land)),
        },
        "_ledgers": {"90m": fine["ledger"], "1km": km["ledger"]},
    }


# ---------------------------------------------------------------------------- images
def write_images(
    out: Path,
    country: tuple[co.CoarseGrid, np.ndarray],
    boxes: dict[str, tuple[co.CoarseGrid, np.ndarray]],
    tokens_path: Path | None = None,
) -> list[dict[str, Any]]:
    """``coastal_*.png`` on the conventions of ``layers.json`` (indexed PNG, rows repeated so they
    are evenly spaced in Web Mercator, bounds and corner coordinates)."""
    from flood_lab.page_mozambique import TOKENS as TOKENS_CSS
    from flood_lab.page_mozambique import _corners, _image, rgb, row_repeats, token_colours

    colours = token_colours((tokens_path or TOKENS_CSS).read_text(encoding="utf-8"), TOKENS)
    palette = [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t in TOKENS]
    out.mkdir(parents=True, exist_ok=True)
    listed = []

    def put(name: str, grid: co.CoarseGrid, index: np.ndarray, **meta: Any) -> None:
        repeats = row_repeats(grid.north, grid.dy, grid.height)
        data = _image(index, repeats, palette)
        path = out / name
        tmp = path.with_suffix(".png.tmp")
        tmp.write_bytes(data)
        tmp.replace(path)
        bounds = [round(v, 9) for v in grid.bounds]
        counts = np.bincount(index.ravel(), minlength=len(palette))
        listed.append(
            {
                "file": name,
                **meta,
                "bounds": bounds,
                "coordinates": _corners(bounds),
                "grid": {
                    "rows": grid.height,
                    "cols": grid.width,
                    "row_deg": grid.dy,
                    "col_deg": grid.dx,
                    "row_repeats": "".join(str(r) for r in repeats),
                },
                "cells_by_class": [int(c) for c in counts[1:]],
                "bytes": len(data),
                "sha256": net.sha256(path),
            }
        )

    cgrid, cindex = country
    for k, p in enumerate(cs.AQUEDUCT_PERIODS):
        put(
            f"coastal_country_rp{p}.png",
            cgrid,
            cindex[k],
            view="country",
            map="aqueduct_1km",
            return_period=p,
        )
    for name, (grid, index) in boxes.items():
        put(
            f"coastal_beira_{name}_rp{HEADLINE_PERIOD}.png",
            grid,
            index,
            view="beira",
            map=name,
            return_period=HEADLINE_PERIOD,
        )
    return listed


# ---------------------------------------------------------------------------- the record
def _load(root: Path, name: str, grid: ex.Grid, dtype: str) -> srcs.Aggregate | None:
    return srcs.Aggregate(root, name, grid, dtype) if (root / f"{name}.npz").exists() else None


def _rows(t: co.SeaTally, i: int | None) -> dict[str, Any]:
    out = {}
    for k, p in enumerate(t.periods):
        block = t.national[k] if i is None else t.flooded[i, k]  # class, metric
        out[str(p)] = {
            "total": dict(zip(co.METRICS, map(float, block.sum(axis=0)), strict=True)),
            "by_class": {
                c: dict(zip(co.METRICS, map(float, block[b]), strict=True))
                for b, c in enumerate(co.SEA_LABELS)
            },
        }
    return out


def build(args: argparse.Namespace) -> tuple[Record, dict[str, Any]]:
    started = time.perf_counter()
    notes: list[str] = [DISCLAIMER]
    not_obtained: list[dict[str, str]] = []
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []

    ctx = setup()
    grid: ex.Grid = ctx["grid"]
    found = ctx["boundary"]
    province_names = list(found.adm1)
    inputs.append(_input(Path(found.source["file"]["path"]), found.source["file"]["url"]))
    for p in cs.AQUEDUCT_PERIODS:
        path = cs.aqueduct_path(p)
        held = net.held(path)
        if held is None:
            raise SystemExit(f"{path.name} not held: run with --fetch first")
        inputs.append(_input(path, held["url"]))
    for tile in ctx["tiles"]:
        name = jrc_maps.depth_name(tile, HEADLINE_PERIOD)
        inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))
        for folder_name, suffix in (
            ("Permanent_WaterBodies", "permanent_water"),
            ("Spurious_Depths", "spurious_depth_areas"),
        ):
            name = f"{folder_name}/{tile}_{suffix}.tif"
            inputs.append(_input(ctx["jrc_root"] / name, f"{jrc_maps.BASE}/{name}"))
    km_path = cs.deltares_path("1km")
    fine_path = cs.deltares_path("90m")
    for path, url in ((km_path, cs.deltares_url("1km")), (fine_path, cs.deltares_url("90m"))):
        if path.exists():
            inputs.append(_input(path, url))
        else:
            not_obtained.append({"what": path.name, "why": "not held in the cache; run --fetch"})

    # Aqueduct ---------------------------------------------------------------------------------
    aq = read_aqueduct(found.adm0.bounds)
    coarse: co.CoarseGrid = aq["grid"]
    numbers["aqueduct"] = {
        "profile": aq["profile"],
        "window": aq["window"],
        "window_grid": {
            "west": coarse.west,
            "north": coarse.north,
            "dx": coarse.dx,
            "dy": coarse.dy,
            "rows": coarse.height,
            "cols": coarse.width,
        },
        "nodata_cells_rp100": aq["nodata_cells"],
        "zero_cells_rp100": aq["zero_cells"],
        "wet_cells_in_window": {
            str(p): int((~np.isnan(aq["depth"][k])).sum())
            for k, p in enumerate(cs.AQUEDUCT_PERIODS)
        },
        "second_reader": aq["second_reader"],
    }
    worst = max(v["differing_cells"] for v in aq["second_reader"].values())
    checks.append(
        Check(
            "second_reader",
            "the Mozambique window of every Aqueduct file read by GDAL equals the "
            "lab's own LZW reading (``coastal_sources.LzwStrips``), cell by cell",
            worst == 0,
            value=worst,
            threshold=0,
            unit="differing cells (worst period)",
        )
    )

    # exposure layers --------------------------------------------------------------------------
    root = srcs.folder()
    aggs = {
        "people": _load(root, "ghsl", grid, "float32"),
        "buildings": _load(root, "buildings", grid, "uint16"),
        "cropland_ha": _load(root, "worldcover", grid, "float32"),
    }
    for name, agg in aggs.items():
        if agg is None:
            not_obtained.append({"what": f"{name} (M2 aggregate)", "why": "not in the cache"})
    layers = {k: (v.values if v else None) for k, v in aggs.items()}
    for name, file in (
        ("ghsl", "ghsl.npz"),
        ("buildings", "buildings.npz"),
        ("worldcover", "worldcover.npz"),
    ):
        if (root / file).exists():
            inputs.append(_input(root / file, f"M2 aggregate ({name}); see the M2 record"))
    regions = [found.adm1[n] for n in province_names]
    run = tally(ctx, aq, layers, regions)
    t: co.SeaTally = run["tally"]
    del layers, aggs
    numbers["peak_rss_mb"] = peak_rss_mb()
    numbers["grid"] = {
        "west": grid.west,
        "north": grid.north,
        "dx": grid.dx,
        "dy": grid.dy,
        "pixels": [grid.height, grid.width],
    }
    numbers["alignment"] = {
        "rule": "JRC pixel centre in Aqueduct cell; a centre on an edge goes east or south",
        "nearest_centre_to_an_edge_jrc_pixels": run["edge_distance_pixels"],
        "jrc_pixels_per_aqueduct_cell": run["fine_per_coarse"],
    }
    edge = min(run["edge_distance_pixels"].values())
    checks.append(
        Check(
            "alignment",
            "every JRC pixel centre lies further than 1e-4 of a pixel from an Aqueduct "
            "cell edge, so the cell it takes (statement rule 2) does not depend on rounding",
            edge > EDGE_MIN_PIXELS,
            value=edge,
            threshold=EDGE_MIN_PIXELS,
            unit="JRC pixels",
        )
    )

    # tables -----------------------------------------------------------------------------------
    tables["national"] = _rows(t, None)
    tables["by_province"] = {n: _rows(t, i + 1) for i, n in enumerate(province_names)}
    tables["outside_provinces"] = _rows(t, 0)
    tables["totals_by_province"] = {
        n: dict(zip(co.METRICS, map(float, t.totals[i + 1]), strict=True))
        for i, n in enumerate(province_names)
    }
    tables["totals_national"] = dict(zip(co.METRICS, map(float, t.national_totals), strict=True))

    def overlap_row(block: np.ndarray) -> dict[str, Any]:
        return {
            c: dict(zip(co.METRICS, map(float, block[j]), strict=True))
            for j, c in enumerate(co.CATEGORIES)
        }

    tables["sea_vs_river_rp100"] = {
        "national": overlap_row(t.overlap_national),
        "by_province": {n: overlap_row(t.overlap[i + 1]) for i, n in enumerate(province_names)},
        "outside_provinces": overlap_row(t.overlap[0]),
        "cells_1km": {c: int(run["overlap_cells"][j].sum()) for j, c in enumerate(co.CATEGORIES)},
    }
    numbers["sea_left_out_km2"] = {
        "in_permanent_water": dict(
            zip(map(str, t.periods), map(float, t.sea_in_permanent_water_km2), strict=True)
        ),
        "outside_adm0": dict(
            zip(map(str, t.periods), map(float, t.sea_outside_adm0_km2), strict=True)
        ),
    }
    numbers["max_depth_on_land_m"] = dict(
        zip(map(str, t.periods), map(float, t.max_depth), strict=True)
    )
    numbers["display_cells"] = {str(p): int(run["flags"][k].sum()) for k, p in enumerate(t.periods)}

    # checks on the tally ----------------------------------------------------------------------
    diffs = {}
    for m, metric in enumerate(co.METRICS):
        prov = t.flooded[1:, :, :, m].sum(axis=0)
        nat = t.national[:, :, m]
        diffs[metric] = max(
            (
                co.relative_difference(float(a), float(b))
                for a, b in zip(prov.ravel(), nat.ravel(), strict=True)
                if b >= 1.0
            ),
            default=0.0,
        )
    checks.append(
        Check(
            "provinces_sum_to_national",
            "the provinces' sums (ADM1 raster) equal the national figure "
            "(separate ADM0 raster) within 0.5% for every period, class and metric (entries of at "
            "least one unit)",
            max(diffs.values()) <= SUM_TOLERANCE,
            value=diffs,
            threshold=SUM_TOLERANCE,
            unit="relative difference",
        )
    )
    sea100 = t.national[t.k100].sum(axis=0)
    from_overlap = t.overlap_national[0] + t.overlap_national[2]
    gap = max(
        co.relative_difference(float(a), float(b))
        for a, b in zip(from_overlap, sea100, strict=True)
        if b
    )
    checks.append(
        Check(
            "overlap_matches_hazard",
            "sea only plus both, at 100 years, equals the sea's 100-year "
            "national figure, for every metric",
            gap <= 1e-9,
            value=gap,
            threshold=1e-9,
            unit="relative difference",
        )
    )
    area = [float(t.national[k, :, 0].sum()) for k in range(len(t.periods))]
    rises = all(b >= a for a, b in zip(area, area[1:], strict=False))
    checks.append(
        Check(
            "area_rises_with_return_period",
            "the sea-flooded land area does not fall as the return "
            "period grows (a property of the maps, reported)",
            rises,
            value=dict(zip(map(str, t.periods), area, strict=True)),
            threshold="non-decreasing",
            unit="km²",
        )
    )
    if M2_RECORD.exists():
        m2 = json.loads(M2_RECORD.read_text(encoding="utf-8"))
        theirs_total = m2["numbers"]["totals_national_adm0"]
        theirs_river = m2["tables"]["national_by_period"][str(HEADLINE_PERIOD)]["spurious_masked"]
        ours_river = t.overlap_national[1] + t.overlap_national[2]
        rel = {}
        for m, metric in enumerate(co.METRICS[1:], start=1):
            rel[f"total_{metric}"] = co.relative_difference(
                float(t.national_totals[m]), float(theirs_total[metric])
            )
            rel[f"river_{metric}"] = co.relative_difference(
                float(ours_river[m]), float(theirs_river[metric])
            )
        numbers["against_m2"] = rel
        checks.append(
            Check(
                "river_matches_m2",
                "national totals and the 100-year river exposure (spurious-masked, "
                "permanent water out) equal M2's record",
                max(rel.values()) <= M2_TOLERANCE,
                value=rel,
                threshold=M2_TOLERANCE,
                unit="relative difference",
            )
        )
    else:
        checks.append(Check("river_matches_m2", "as named", None, note="no M2 record"))

    # Beira ------------------------------------------------------------------------------------
    images_box: dict[str, Any] = {}
    if km_path.exists() and fine_path.exists():
        b = beira(ctx, aq)
        images_box = b.pop("_images")
        ledgers = b.pop("_ledgers")
        numbers["deltares"] = {
            "90m": {
                k: ledgers["90m"][k]
                for k in (
                    "url",
                    "bytes",
                    "etag",
                    "last_modified",
                    "retrieved_at",
                    "bytes_read",
                    "requests",
                    "index",
                    "shape",
                    "chunks",
                )
            },
            "1km": {
                k: ledgers["1km"][k]
                for k in ("url", "bytes", "sha256", "etag", "last_modified", "retrieved_at")
            },
        }
        tables["beira"] = b
        diffs_probe = {
            f"{r}_{k}": co.relative_difference(b["probe"][r][k], PROBE[r][k])
            for r in PROBE
            for k in PROBE[r]
        }
        checks.append(
            Check(
                "deltares_probe",
                "the stored Deltares windows give the wet cells and maximum depth "
                f"of the probe of 20 Dec 2026 in its box {list(PROBE_BOX)} (another reader, "
                "h5py over fsspec; maxima as printed there, to 0.01 m)",
                max(diffs_probe.values()) <= 0.001,
                value=diffs_probe,
                threshold=0.001,
                unit="relative difference",
            )
        )
        edges_b = b["edge_distance_cells"]
        notes.append(
            "Beira common grid: Deltares 90 m cell centres lie on Aqueduct cell edges (nearest "
            f"{edges_b['aqueduct_columns']:.2e} of a cell) and close to the Deltares 1 km edges "
            f"({edges_b['deltares_1km_columns']:.2e}); statement rule 2's tie rule decides them."
        )
    else:
        checks.append(Check("deltares_probe", "as named", None, note="Deltares windows not held"))
        not_obtained.append({"what": "Beira comparison", "why": "Deltares windows not held"})

    # water level (item 5) ---------------------------------------------------------------------
    level: dict[str, Any] = {"marks": IDAI_MARKS}
    if "beira" in tables:
        g = tables["beira"]["on_common_grid"]
        level["depth_range_m"] = {
            k: {
                x: v.get(x) for x in ("depth_median_m", "depth_p90_m", "depth_p99_m", "depth_max_m")
            }
            for k, v in g.items()
        }
        attrs = tables["beira"]["attributes"]
        level["deltares_variable"] = {
            k: attrs["deltares_90m"].get(k, "")
            for k in ("standard_name", "long_name", "units", "comment")
        }
        level["aqueduct_tags"] = attrs["aqueduct_tags"]
    level["derived"] = False
    level["why"] = (
        "Neither file gives a water level above mean sea level. Aqueduct's GeoTIFF carries depth "
        "only (its only tag is AREA_OR_POINT). Deltares' variable inun is named "
        "'water_surface_height_above_reference_datum' with the reference given as the MERIT "
        "terrain file, i.e. height above the ground, which is a depth. A water level would need "
        "the MERIT terrain under each cell, which this stage did not read; so no level is "
        "derived and the high-water marks are not compared with any depth."
    )
    tables["water_level_check"] = level
    checks.append(
        Check(
            "water_level",
            "still-water level near Beira at 100 years compared with the two Idai "
            "high-water marks (E5)",
            None,
            note="not derived: the files give depth, not level; see tables.water_level_check",
        )
    )

    # images -----------------------------------------------------------------------------------
    cindex = np.stack(
        [co.display_index(aq["depth"][k], run["flags"][k]) for k in range(len(cs.AQUEDUCT_PERIODS))]
    )
    numbers["images"] = write_images(args.out, (coarse, cindex), images_box)
    checks.append(
        Check(
            "images_written",
            "one country image per return period and the Beira images written",
            len(numbers["images"]) == len(cs.AQUEDUCT_PERIODS) + len(images_box),
            value=len(numbers["images"]),
            threshold=len(cs.AQUEDUCT_PERIODS) + 3,
            unit="images",
        )
    )

    parameters = [
        Parameter(
            "return_periods_aqueduct",
            list(cs.AQUEDUCT_PERIODS),
            "S",
            "the publisher's files (inuncoast_historical_nosub_hist_rp*)",
        ),
        Parameter(
            "sea_depth_classes_m",
            list(co.SEA_EDGES),
            "P",
            "placeholders of this study (work item, What to compute 1)",
        ),
        Parameter(
            "display_edge_5m",
            co.DISPLAY_EDGES[-1],
            "P",
            "the Beira check of the work item (share of cells over 5 m)",
        ),
        Parameter("wet_rule", "depth over 0 m, finite, not nodata", "I", "a choice of this stage"),
        Parameter(
            "alignment_rule",
            "JRC pixel centre in coarse cell; ties east and south",
            "I",
            "statement rule 2",
        ),
        Parameter(
            "permanent_water",
            "JRC Permanent_WaterBodies, excluded",
            "S",
            "the M1 and M2 rule (work item)",
        ),
        Parameter("river_variant", "spurious_masked, 100 years", "S", "work item item 3; M2"),
        Parameter("beira_box", list(BEIRA), "I", "proposed in the work item, taken as proposed"),
        Parameter(
            "deltares_variant",
            "MERIT-DEM, sea level 2018, 100 years, masked",
            "S",
            "work item, Data table",
        ),
        Parameter("sum_tolerance", SUM_TOLERANCE, "I", "edge pixels of two rasterizations"),
    ]
    notes += [
        CLASS_NOTE,
        "Aqueduct coastal map read whole from the cache (global GeoTIFF) and cut to the window "
        "covering ADM0; its land and sea are told apart only by the COD-AB outline and the JRC "
        "permanent-water mask.",
        "The sea and river maps are compared pixel by pixel on the JRC grid; they are separate "
        "models and are never added into one probability.",
        "Deltares 90 m: only the Beira window was read, with HTTP range requests; the whole "
        "file's size, ETag and Last-Modified are recorded, its checksum is not (1.1 GB not "
        "downloaded).",
        "Licences: Aqueduct CC BY (WRI Data Explorer, version not stated; checked note D5 [S]); "
        "cite Ward et al. 2020, Aqueduct Floods Methodology, WRI. Deltares Global Flood Maps "
        "CDLA-Permissive-1.0 (Planetary Computer STAC collection deltares-floods, read in this "
        "stage).",
        *LIMITS,
    ]
    numbers["not_obtained"] = not_obtained
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    ctx["mosaic"].close()
    record = Record(
        id=RECORD_ID,
        stage="M15a",
        title="Mozambique: present-day coastal flooding from published maps (screening)",
        inputs=inputs,
        parameters=parameters,
        numbers=numbers,
        tables=tables,
        checks=checks,
        notes=notes,
    )
    return record, numbers


# ---------------------------------------------------------------------------- page data
def _r(x: float | None, digits: int = 0) -> float | int | None:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    return int(round(x)) if digits == 0 else round(float(x), digits)


def _metrics(v: dict[str, float]) -> dict[str, Any]:
    return {
        "area_km2": _r(v["area_km2"], 1),
        "people": _r(v["people"]),
        "buildings": _r(v["buildings"]),
        "cropland_ha": _r(v["cropland_ha"]),
    }


def page_data(doc: dict[str, Any]) -> dict[str, Any]:
    """``coastal.json``: every figure read from the record ``doc``, rounded for display."""
    numbers, tables = doc["numbers"], doc["tables"]
    periods = sorted(int(p) for p in tables["national"])
    legend = {
        "title": "Sea flood depth",
        "unit": "m",
        "edges": list(co.DISPLAY_EDGES),
        "classes": [
            {"index": k + 1, "label": lab, "token": tok}
            for k, (lab, tok) in enumerate(zip(co.DISPLAY_LABELS, TOKENS, strict=True))
        ],
        "note": CLASS_NOTE + " The fifth class (over 5 m) marks depths not plausible for a "
        "storm surge, for the Beira comparison.",
    }
    national = [
        {
            "return_period": p,
            **_metrics(tables["national"][str(p)]["total"]),
            "by_class": {
                c: _metrics(tables["national"][str(p)]["by_class"][c]) for c in co.SEA_LABELS
            },
        }
        for p in periods
    ]
    provinces = [
        {"province": n, "by_period": {str(p): _metrics(rows[str(p)]["total"]) for p in periods}}
        for n, rows in tables["by_province"].items()
    ]
    svr = tables["sea_vs_river_rp100"]
    out: dict[str, Any] = {
        "id": "coastal",
        "stage": "M15a",
        "label": "screening",
        "title": "Coastal flooding today, from published maps",
        "disclaimer": DISCLAIMER,
        "record": "site/flood/tests/records/m15a.json",
        "report": "docs/flood/reports/MZ15a-coastal-screening.md",
        "created_at": doc["created_at"],
        "passed": doc["passed"],
        "return_periods": periods,
        "units": {
            "area_km2": "km² of land",
            "people": "people (GHSL 2025)",
            "buildings": "building footprints (Open Buildings v3)",
            "cropland_ha": "hectares of cropland (WorldCover 2021, class 40)",
        },
        "depth_classes": {
            "edges_m": list(co.SEA_EDGES),
            "labels": list(co.SEA_LABELS),
            "placeholder": True,
            "note": CLASS_NOTE,
        },
        "legend": legend,
        "national": national,
        "provinces": provinces,
        "sea_vs_river_rp100": {
            "categories": {
                "sea_only": "flooded by the sea only (Aqueduct)",
                "river_only": "flooded by rivers only (JRC, spurious depths masked)",
                "both": "flooded in both maps",
            },
            "national": {c: _metrics(v) for c, v in svr["national"].items()},
            "provinces": [
                {"province": n, **{c: _metrics(v) for c, v in row.items()}}
                for n, row in svr["by_province"].items()
            ],
            "how": "Both maps on the JRC grid of about 90 m: each JRC pixel takes the Aqueduct "
            "cell containing its centre. Land inside COD-AB ADM0, JRC permanent water "
            "left out. The two maps come from different models: compared, not added "
            "into one probability.",
        },
    }
    b = tables.get("beira")
    if b:
        names = {
            "aqueduct_1km": "A. Aqueduct, about 1 km",
            "deltares_1km": "B. Deltares, 1 km",
            "deltares_90m": "B. Deltares, 90 m",
        }
        g = b["on_common_grid"]
        out["beira"] = {
            "box": b["box"],
            "return_period": HEADLINE_PERIOD,
            "maps": [
                {
                    "id": k,
                    "title": names[k],
                    "wet_land_km2": _r(v["wet_land_km2"], 1),
                    "share_over_5m": _r(v["share_over_5m"], 3),
                    "depth_m": {
                        x.replace("depth_", "").replace("_m", ""): _r(v.get(x), 2)
                        for x in ("depth_median_m", "depth_p90_m", "depth_p99_m", "depth_max_m")
                    },
                    "km2_by_class": {c: _r(v["km2_by_class"][c], 1) for c in co.DISPLAY_LABELS},
                    "native": {
                        x: _r(y, 3) if isinstance(y, float) else y
                        for x, y in b["native"][k].items()
                    },
                }
                for k, v in g.items()
            ],
            "csi": [
                {
                    "pair": k.split("|"),
                    "csi": _r(v["csi"], 3),
                    "both_km2": _r(v["both"], 1),
                    "first_only_km2": _r(v["first_only"], 1),
                    "second_only_km2": _r(v["second_only"], 1),
                }
                for k, v in b["csi"].items()
            ],
            "how": "The three maps on Deltares' 90 m grid in the box; Aqueduct and Deltares 1 km "
            "take their value at each 90 m cell centre. Land only (COD-AB ADM0, JRC "
            "permanent water out). Critical success index: area flooded in both over the "
            "area flooded in either.",
        }
    lv = tables["water_level_check"]
    out["water_level_check"] = {
        "derived": lv["derived"],
        "why": lv["why"],
        "idai_marks_m_amsl": {
            "estuary": IDAI_MARKS["estuary_m_amsl"],
            "open_coast": IDAI_MARKS["open_coast_m_amsl"],
            "source": IDAI_MARKS["source"],
        },
        "depth_range_m": {
            k: {x: _r(y, 2) for x, y in v.items()} for k, v in lv.get("depth_range_m", {}).items()
        },
        "note": "Depth (water above the ground) and water level (water above mean sea level) "
        "are different things; the marks are levels.",
    }
    out["images"] = [
        {k: v for k, v in img.items() if k not in ("sha256", "cells_by_class")}
        | {"legend": "legend", "kind": "image"}
        for img in numbers["images"]
    ]
    out["sources"] = [
        {
            "id": "wri-aqueduct-floods-coastal",
            "title": "Aqueduct Floods hazard maps, coastal, historical baseline, no subsidence",
            "provider": "World Resources Institute",
            "licence": "CC BY (version not stated)",
            "cite": "Ward et al. 2020, Aqueduct Floods Methodology, WRI",
            "url": cs.AQUEDUCT_BASE + "/",
            "use": "main map, whole coast",
        },
        {
            "id": "deltares-global-flood-maps",
            "title": "Deltares Global Flood Maps v2021.06, MERIT-DEM, sea level 2018",
            "provider": "Deltares (Microsoft Planetary Computer)",
            "licence": "CDLA-Permissive-1.0",
            "cite": "Deltares report 11206409-003-ZWS-0003 (2021)",
            "url": cs.DELTARES_BASE + "/",
            "use": "second opinion at Beira",
        },
        {
            "id": "jrc-flood-maps",
            "title": "JRC global river flood hazard maps (M1, M2)",
            "use": "river map and permanent-water mask",
        },
        {
            "id": "m2-exposure",
            "title": "M2 exposure: GHSL 2025, Open Buildings v3, WorldCover 2021",
            "use": "people, buildings, cropland",
        },
        {"id": "cod-ab-moz", "title": "COD-AB Mozambique", "use": "country and provinces"},
    ]
    out["limits"] = list(LIMITS)
    out["how_computed"] = [
        "Sea map (Aqueduct, 30 arc seconds) brought onto M2's JRC grid (3 arc seconds): each JRC "
        "pixel takes the Aqueduct cell containing its centre; ties go east and south.",
        "Flooded land: Aqueduct depth over 0 m, centre inside COD-AB ADM0, not JRC permanent "
        "water; the whole pixel's people, buildings and cropland count.",
        "Provinces: pixel centre in polygon; the national figure from a separate ADM0 raster.",
        "Images: an Aqueduct cell is drawn when at least one of its JRC pixels counts, in the "
        "class of its depth; rows repeated to be evenly spaced in Web Mercator (layers.json "
        "conventions).",
        "Code: flood_lab.mozambique.coastal (statement), coastal_sources, "
        "flood_lab.checks.m15a_coastal.",
    ]
    return out


# ---------------------------------------------------------------------------- the report
def _f(x: float | None, digits: int = 0) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    return f"{x:,.{digits}f}"


def report(doc: dict[str, Any]) -> str:
    """The MZ15a report, every number read from the record ``doc``."""
    from flood_lab.records import condition_line

    numbers, tables = doc["numbers"], doc["tables"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    lines = [
        "# MZ15a. Coastal flooding of Mozambique today, from published maps (screening)",
        "",
        "Generated by `python -m flood_lab.checks.m15a_coastal` from the record "
        f"`site/flood/tests/records/m15a.json` (written {doc['created_at']}); every number below "
        f"is read from it. Verdict: **{verdict}**.",
        "",
        DISCLAIMER,
        "",
        "Screening, not M15 of the plan (the Beira model, which waits for M7 to M10). Main map: "
        "WRI Aqueduct Floods, coastal, historical baseline, no subsidence (about 1 km). Second "
        "opinion at Beira: Deltares Global Flood Maps (MERIT-DEM, sea level 2018), 1 km and 90 m. "
        "Work item: `docs/flood/work-items/mozambique-coastal-screening.md`.",
        "",
        f"{CLASS_NOTE}",
        "",
        "## Checks",
        "",
        *[
            f"- {condition_line(c)}"
            + (f". {c['note'].strip()}" if c.get("note") and c["passed"] is not None else "")
            for c in doc["checks"]
        ],
        "",
        "## 1 and 2. Land flooded by the sea, people, buildings and cropland on it (national)",
        "",
        "Land inside COD-AB ADM0, JRC permanent water left out.",
        "",
        "| Return period (years) | Land (km²) | People | Buildings | Cropland (ha) |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for p in sorted(tables["national"], key=int):
        a = tables["national"][p]["total"]
        lines.append(
            f"| {p} | {_f(a['area_km2'], 1)} | {_f(a['people'])} | "
            f"{_f(a['buildings'])} | {_f(a['cropland_ha'])} |"
        )
    k = str(HEADLINE_PERIOD)
    lines += [
        "",
        f"By depth class at {k} years (classes are placeholders [P]):",
        "",
        "| Class | Land (km²) | People | Buildings | Cropland (ha) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for c in co.SEA_LABELS:
        a = tables["national"][k]["by_class"][c]
        lines.append(
            f"| {c} | {_f(a['area_km2'], 1)} | {_f(a['people'])} | "
            f"{_f(a['buildings'])} | {_f(a['cropland_ha'])} |"
        )
    lines += [
        "",
        f"By province at {k} years:",
        "",
        "| Province | Land (km²) | People | Buildings | Cropland (ha) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for n, rows in tables["by_province"].items():
        a = rows[k]["total"]
        lines.append(
            f"| {n} | {_f(a['area_km2'], 1)} | {_f(a['people'])} | "
            f"{_f(a['buildings'])} | {_f(a['cropland_ha'])} |"
        )
    for metric, label, digits in (
        ("area_km2", "Land (km²)", 1),
        ("people", "People", 0),
        ("cropland_ha", "Cropland (ha)", 0),
    ):
        ps = sorted(tables["national"], key=int)
        lines += [
            "",
            f"By province and return period: {label}",
            "",
            "| Province | " + " | ".join(ps) + " |",
            "| --- |" + " ---: |" * len(ps),
        ]
        for n, rows in tables["by_province"].items():
            lines.append(
                f"| {n} | " + " | ".join(_f(rows[p]["total"][metric], digits) for p in ps) + " |"
            )
    left = numbers["sea_left_out_km2"]
    lines += [
        "",
        f"Left out at {k} years: {_f(left['in_permanent_water'][k], 1)} km² of sea-"
        f"flooded cells in JRC permanent water inside ADM0, and "
        f"{_f(left['outside_adm0'][k], 1)} km² outside ADM0. Deepest sea depth on counted "
        f"land: {_f(numbers['max_depth_on_land_m'][k], 2)} m.",
    ]
    svr = tables["sea_vs_river_rp100"]
    lines += [
        "",
        f"## 3. Sea against river at {k} years",
        "",
        "Both maps on the JRC grid of about 90 m: each JRC pixel takes the Aqueduct cell "
        "containing its centre (statement rule 2 in `flood_lab.mozambique.coastal`). River: "
        "JRC 100-year map with the spurious-depth mask applied (M2's `spurious_masked`). "
        "Land only, as above. Compared, not added: the two maps come from different "
        "models.",
        "",
        "| Where | Flooded by | Land (km²) | People | Buildings | Cropland (ha) |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for where, row in [("Mozambique (ADM0)", svr["national"]), *svr["by_province"].items()]:
        for c, a in row.items():
            lines.append(
                f"| {where} | {c.replace('_', ' ')} | {_f(a['area_km2'], 1)} | "
                f"{_f(a['people'])} | {_f(a['buildings'])} | {_f(a['cropland_ha'])} |"
            )
    b = tables.get("beira")
    if b:
        lines += [
            "",
            "## 4. Two maps at Beira, 100 years",
            "",
            f"Box {b['box']} (west, south, east, north): Beira and the Púnguè and Búzi "
            "mouths. Common grid: Deltares' 90 m grid "
            f"({b['common_grid']['rows']} x {b['common_grid']['cols']} cells); Aqueduct and "
            "Deltares 1 km take their value at each 90 m cell centre. Land only: "
            f"{_f(b['land_km2'], 1)} km² of land in the box.",
            "",
            "| Map | Wet land (km²) | Share over 5 m | Median (m) | 90th pct (m) | 99th pct "
            "(m) | Max (m) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for name, v in b["on_common_grid"].items():
            lines.append(
                f"| {name} | {_f(v['wet_land_km2'], 1)} | {_f(v['share_over_5m'], 3)} | "
                f"{_f(v.get('depth_median_m'), 2)} | {_f(v.get('depth_p90_m'), 2)} | "
                f"{_f(v.get('depth_p99_m'), 2)} | {_f(v.get('depth_max_m'), 2)} |"
            )
        lines += [
            "",
            "Wet land by depth class (km²):",
            "",
            "| Map | " + " | ".join(co.DISPLAY_LABELS) + " |",
            "| --- |" + " ---: |" * len(co.DISPLAY_LABELS),
        ]
        for name, v in b["on_common_grid"].items():
            lines.append(
                f"| {name} | "
                + " | ".join(_f(v["km2_by_class"][c], 1) for c in co.DISPLAY_LABELS)
                + " |"
            )
        lines += [
            "",
            "Overlap (critical success index, by area, land only):",
            "",
            "| Pair | CSI | Both (km²) | First only (km²) | Second only (km²) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for pair, v in b["csi"].items():
            lines.append(
                f"| {pair.replace('|', ' / ')} | {_f(v['csi'], 3)} | {_f(v['both'], 1)} "
                f"| {_f(v['first_only'], 1)} | {_f(v['second_only'], 1)} |"
            )
        lines += [
            "",
            "On each map's own cells in the box (land and sea alike):",
            "",
            "| Map | Wet cells | Cells over 5 m | Share over 5 m | Max (m) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for name, v in b["native"].items():
            lines.append(
                f"| {name} | {_f(v['wet_cells'])} | {_f(v['cells_over_5m'])} | "
                f"{_f(v['share_over_5m'], 3)} | {_f(v['depth_max_m'], 2)} |"
            )
    lv = tables["water_level_check"]
    lines += [
        "",
        "## 5. Plausibility check (not a validation)",
        "",
        f"- Marks: {IDAI_MARKS['source']}.",
        f"- Water level derived: {'yes' if lv['derived'] else 'no'}. {lv['why']}",
    ]
    if lv.get("deltares_variable"):
        dv = lv["deltares_variable"]
        lines.append(
            f"- Deltares `inun` attributes as read: standard_name `{dv['standard_name']}`, "
            f"long_name `{dv['long_name']}`, units `{dv['units']}`, comment "
            f"`{dv['comment']}`."
        )
    for name, v in lv.get("depth_range_m", {}).items():
        lines.append(
            f"- {name}, depth on wet land in the box: median "
            f"{_f(v['depth_median_m'], 2)} m, 99th percentile {_f(v['depth_p99_m'], 2)} m, "
            f"max {_f(v['depth_max_m'], 2)} m."
        )
    lines.append(
        "- Depth (water above the ground) and water level (above mean sea level) are "
        "different things; nothing is tuned."
    )
    al = numbers["alignment"]
    lines += [
        "",
        "## Grids and reading",
        "",
        f"- Alignment: {al['rule']}. Nearest JRC pixel centre to an Aqueduct edge: "
        f"{_f(al['nearest_centre_to_an_edge_jrc_pixels']['columns'], 4)} pixel (columns), "
        f"{_f(al['nearest_centre_to_an_edge_jrc_pixels']['rows'], 4)} pixel (rows). JRC "
        f"pixels per Aqueduct cell: columns {al['jrc_pixels_per_aqueduct_cell']['columns']}, "
        f"rows {al['jrc_pixels_per_aqueduct_cell']['rows']}.",
        f"- Aqueduct window: {numbers['aqueduct']['window_grid']['rows']} x "
        f"{numbers['aqueduct']['window_grid']['cols']} cells; wet cells at {k} years "
        f"(land and sea): {_f(numbers['aqueduct']['wet_cells_in_window'][k])}.",
        f"- Peak memory {numbers['peak_rss_mb']} MB; run time {numbers['seconds']} s.",
    ]
    dl = numbers.get("deltares")
    if dl:
        lines.append(
            f"- Deltares 90 m: {_f(dl['90m']['bytes_read'] / 1e6, 1)} MB read in "
            f"{dl['90m']['requests']} range requests of a {_f(dl['90m']['bytes'] / 1e9, 2)}"
            f" GB file (ETag {dl['90m']['etag']}). Deltares 1 km: whole file, sha256 "
            f"{dl['1km']['sha256'][:12]}…. Deltares 1 km cells are "
            f"{tables['beira']['deltares_1km_grid']['dx']:.6f} degrees (read from the file's "
            "coordinates), "
            + ("not " if abs(tables["beira"]["deltares_1km_grid"]["dx"] - 1 / 120) > 1e-9 else "")
            + "30 arc seconds."
        )
    lines += ["", "## Images", ""]
    lines += [
        f"- `{i['file']}`: {i['view']}, {i['map']}, {i['return_period']} years, bounds "
        f"{i['bounds']}, {i['grid']['rows']} x {i['grid']['cols']} cells."
        for i in numbers["images"]
    ]
    lines += ["", "## Not obtained", ""]
    lines += [f"- {x['what']}: {x['why']}" for x in numbers.get("not_obtained", [])] or ["- none"]
    lines += ["", "## Notes", "", *[f"- {n}" for n in doc["notes"][1:]], ""]
    return "\n".join(lines)


def write_page(doc: dict[str, Any], out: Path) -> Path:
    from lab_common.io import write_json_atomic

    path = out / PAGE_FILE
    write_json_atomic(path, page_data(doc), indent=1, ensure_ascii=False)
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="fetch the coastal maps first")
    parser.add_argument(
        "--page-only",
        action="store_true",
        help="rewrite coastal.json and the report from the record",
    )
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    if args.fetch:
        cs.fetch_aqueduct(live=True)
        cs.fetch_deltares(BEIRA)
    path = args.records / f"{RECORD_ID}.json"
    if not args.page_only:
        record, _ = build(args)
        path = record.write(args.records)
    doc = json.loads(path.read_text(encoding="utf-8"))
    write_page(doc, args.out)
    if args.records == paths.RECORDS:
        from lab_common.io import write_text_atomic

        write_text_atomic(REPORT, report(doc))
    print(
        json.dumps(
            {
                "record": str(path),
                "passed": doc["passed"],
                "checks": {c["name"]: c["passed"] for c in doc["checks"]},
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
