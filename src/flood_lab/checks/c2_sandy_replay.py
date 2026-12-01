"""C2 visual test: the Sandy replay against the gauge, the high-water marks and the MOTF depth grid
(coastal FR-3, FR-4, FR-9; verdict rules of requirements section 9; plan C2).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c2_sandy_replay

Offline, from the cache. Reads the replay run ``coastal/runs/sandy_replay`` (SFINCS, the F3 base
model, boundary = NOAA's 6-minute Battery levels, no rain, no drainage), the USGS STN answers for
event 24, the MOTF depth grid window, the 1 m lidar and the model terrain. Nothing is fitted or
tuned here. Writes ``site/flood/data/coastal/sandy_hwm.csv`` (the Kings County marks), figures
under ``docs/flood/figures/c2/`` and the record ``site/flood/tests/records/c2.json``.

Without the run's ``zsmax.tif`` nothing is written.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import sys
import textwrap
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.checks import f3_model
from flood_lab.coastal import boundary, sites
from flood_lab.coastal import sandy_replay as sr
from flood_lab.domain import GRID, SQUARE
from flood_lab.hazard import at_assets
from flood_lab.hazard.calibration import START_LEVEL_M
from flood_lab.records import Check, Input, Parameter, Record, verdict_caption

RECORD_ID = "c2"
REL = "docs/flood/figures/c2"
OUT = paths.FIGURES / "c2"
CSV_OUT = paths.SITE / "data" / "coastal" / "sandy_hwm.csv"
RUN = Path("coastal") / "runs" / "sandy_replay"
GAUGE = Path("coastal") / "noaa" / "wl6_8518750_20121027_20121031.json"
STN = Path("coastal") / "usgs_stn"
MOTF = Path("coastal") / "motf" / "motf_sandy_depth_square.tif"
PROVENANCE = Path("coastal") / "provenance_sandy.json"
LIDAR = Path("terrain") / "dem_1m.tif"
MODEL = Path("f3") / "model"
DATUMS = Path(sr.__file__).resolve().parent / "data" / "datums_8518750.json"
SUBSTATIONS = paths.SITE / "data" / "substations.geojson"
COUNTY = "Kings County"
#: the four substations of the study, in the order the coastal tables use
FOUR = {
    "S-339711332": "Farragut",
    "S-383102724": "Hudson Avenue",
    "S-383110539": "Plymouth",
    "S-250386730": "Water Street",
}
#: NOAA's feet product (water_level, MLLW, ft) gives the Sandy peak reading as 14.055 ft;
#: the requirement's verified figure is 14.06 ft MLLW = 11.29 ft NAVD88 (section 3)
PEAK_FT_MLLW = 14.055
VERIFIED_FT_NAVD88 = 11.29
BOUNDARY_TOL_FT = 0.01
BOUNDARY_TOL_M = 0.01
#: shoreline bands for the false-alarm count, metres from a cell holding water from the start
SHORE_BANDS_M = (25.0, 50.0)
#: the map shows this far west of the square, so the DUMBO marks are on it, m (figure only)
MAP_WEST_M = 400.0
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
INK, INK2, GRID_GREY = "#1f2937", "#4b5563", "#e5e7eb"
BLUE, ORANGE, RED, PURPLE, AQUA = "#2a78d6", "#eb6834", "#c0392b", "#8a5cd6", "#1baf7a"
RIVER = "#d6e4f0"


def verdict_word(passed: bool | None) -> str:
    return "not judged" if passed is None else ("pass" if passed else "fail")


# --- reading -------------------------------------------------------------------------------------


def _read(path: Path):
    import rasterio

    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.nodata


def _write_csv_atomic(path: Path, rows: list[dict[str, Any]]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for r in rows:
        writer.writerow({k: "" if v is None else v for k, v in r.items()})
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(buffer.getvalue(), encoding="utf-8")
    os.replace(tmp, path)


def read_bzs(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Seconds and the first boundary point's level from a ``bzsfile`` (all points carry one
    series here; checked)."""
    rows = np.array([[float(x) for x in ln.split()] for ln in path.read_text().splitlines() if ln])
    if not np.allclose(rows[:, 1:], rows[:, 1:2]):
        raise ValueError(f"{path}: the boundary points carry different series")
    return rows[:, 0], rows[:, 1]


def motf_on_points(motf, transform, nodata, xs: np.ndarray, ys: np.ndarray):
    """MOTF depth in metres at UTM points (nearest pixel); NaN where MOTF has no value; and
    whether each point lies inside the MOTF window. Nodata inside the window is not flooded."""
    from pyproj import Transformer

    lon, lat = Transformer.from_crs("EPSG:32618", "EPSG:4269", always_xy=True).transform(xs, ys)
    feet, covered = sr.sample_nearest(
        motf, transform.c, transform.f, transform.a, -transform.e, lon, lat, nodata=nodata
    )
    return feet * sr.FT_M, covered


def extent(cache: Path, zsmax: np.ndarray, motf_src) -> dict[str, Any]:
    """Model and MOTF wet/dry on the model's 5 m cells, with the masks the figure needs."""
    from scipy import ndimage

    zb, _, _ = _read(cache / MODEL / "zb_5m.tif")
    bld, _, _ = _read(cache / MODEL / "buildings_1m.tif")
    off, k = int(round(at_assets.TERRAIN_MARGIN_M)), int(round(GRID.cell))
    bld = bld[off : off + GRID.height * k, off : off + GRID.width * k].astype(bool)
    roofed = sr.roof_share(bld, k) >= at_assets.MAX_ROOF_SHARE
    standing = zb < START_LEVEL_M
    rows, cols = np.mgrid[0 : GRID.height, 0 : GRID.width]
    xs = GRID.west + (cols + 0.5) * GRID.cell
    ys = GRID.north - (rows + 0.5) * GRID.cell
    motf_m, covered = motf_on_points(*motf_src, xs.ravel(), ys.ravel())
    motf_m, covered = motf_m.reshape(zb.shape), covered.reshape(zb.shape)
    depth = sr.cell_depth(zsmax, zb)
    model_wet = depth >= sr.WET_M
    motf_wet = np.nan_to_num(motf_m, nan=0.0) >= sr.WET_M
    read = covered & ~roofed & ~standing
    scores = sr.extent_scores(model_wet, motf_wet, read)
    # distance of each cell from the nearest cell holding water from the start (the river, slips)
    shore = ndimage.distance_transform_edt(~standing) * GRID.cell
    fa = model_wet & ~motf_wet & read
    bands = {}
    lo = 0.0
    for hi in (*SHORE_BANDS_M, math.inf):
        sel = (shore > lo) & (shore <= hi)
        key = f"{lo:g}_to_{hi:g}m" if math.isfinite(hi) else f"beyond_{lo:g}m"
        bands[key] = {
            "false_alarm_cells": int((fa & sel).sum()),
            "false_alarm_m2": int((fa & sel).sum() * GRID.cell**2),
            "motf_wet_cells": int((motf_wet & read & sel).sum()),
            "model_wet_cells": int((model_wet & read & sel).sum()),
        }
        lo = hi
    # the largest connected patch of misses (MOTF wet, model dry): where, how low, ever wet
    miss = motf_wet & ~model_wet & read
    labels, count = ndimage.label(miss)
    patch: dict[str, Any] = {"cells": 0}
    if count:
        sizes = ndimage.sum(miss, labels, range(1, count + 1))
        r, c = np.nonzero(labels == int(np.argmax(sizes)) + 1)
        patch = {
            "cells": int(r.size),
            "share_of_misses": round(r.size / max(int(miss.sum()), 1), 4),
            "centre_km_east": round(float((c.mean() + 0.5) * GRID.cell / 1000), 2),
            "centre_km_north": round(float(GRID.height - r.mean() - 0.5) * GRID.cell / 1000, 2),
            "zb_median_m": round(float(np.median(zb[r, c])), 2),
            "cells_ever_wet_in_model": int(np.isfinite(zsmax[r, c]).sum()),
        }
        rest = scores["motf_wet"] - patch["cells"]
        patch["hit_rate_without_it"] = round(scores["hits"] / rest, 4) if rest else None
    return {
        "largest_miss_patch": patch,
        "scores": scores,
        "shore_bands": bands,
        "depth": depth,
        "model_wet": model_wet,
        "motf_wet": motf_wet,
        "read": read,
        "standing": standing,
        "covered": covered,
        "zb": zb,
    }


def substation_rows(cache: Path, run: Path, motf_src) -> list[dict[str, Any]]:
    """Model level, depth above site ground, lead depth and MOTF depth at the four sites."""
    depth, _, ground = at_assets.masked_depth(run, cache)
    levels = sites.levels_at_sites(depth, ground, paths.SITE)
    grounds = sites.read_sites(cache, paths.SITE)
    outlines = sites.outlines(paths.SITE, depth.shape)
    out = []
    for loc, short in FOUR.items():
        inside = outlines[loc][1]
        r, c = np.nonzero(inside)
        xs, ys = GRID.west + c + 0.5, GRID.north - r - 0.5
        m, cov = motf_on_points(*motf_src, xs, ys)
        motf_m = np.full(inside.shape, np.nan)
        covered = np.zeros(inside.shape, bool)
        motf_m[r, c], covered[r, c] = m, cov
        stats = sr.motf_in_outline(motf_m, covered, inside)
        lv, g = levels[loc], grounds[loc]
        wet_levels = (depth + ground)[inside & np.isfinite(depth) & (depth > 0)]
        out.append(
            {
                "LocNumber": loc,
                "site": short,
                "ground_m": g["ground_m"],
                "ground_lowest_m": g["ground_lowest_m"],
                "model_level_m": None if lv["level_m"] is None else round(lv["level_m"], 3),
                "model_level_max_m": round(float(np.max(wet_levels)), 3)
                if wet_levels.size
                else None,
                "depth_above_ground_m": sr.depth_above_ground(lv["level_m"], g["ground_m"]),
                "lead_depth_25m2_m": lv["lead_depth_25m2_m"],
                "max_depth_m": lv["max_depth_m"],
                "wet_m2": lv["wet_m2"],
                "motf_pixels_1m": stats["pixels"],
                "motf_median_m": stats["median_m"],
                "motf_max_m": stats["max_m"],
                "motf_share_wet": stats["share_wet"],
            }
        )
    return out


def pierhead_statement(bands: dict[str, dict[str, int]]) -> str:
    """Whether the model floods the shoreline band well beyond MOTF, from the counts."""
    near = bands[f"0_to_{SHORE_BANDS_M[0]:g}m"]
    ratio = near["model_wet_cells"] / near["motf_wet_cells"] if near["motf_wet_cells"] else None
    if ratio is None:
        return "MOTF shows no wet land cell along the shoreline; no comparison."
    return (
        f"Along the shoreline (within {SHORE_BANDS_M[0]:g} m of the river and slips) the model "
        f"wets {near['model_wet_cells']} land cells where MOTF wets {near['motf_wet_cells']} "
        f"(ratio {ratio:.2f}); "
        + (
            "no flooding along the pierhead far beyond MOTF is visible."
            if ratio <= 1.1
            else "the model floods the pierhead beyond MOTF."
        )
    )


def miss_statement(patch: dict[str, Any], sc: dict[str, Any]) -> str:
    if not patch.get("cells"):
        return "No cell is MOTF wet and model dry."
    return (
        f"Largest patch of misses (MOTF wet, model dry): {patch['cells']} cells "
        f"({patch['share_of_misses']:.0%} of all misses), centred {patch['centre_km_east']} km "
        f"east and {patch['centre_km_north']} km north of the square's south-west corner; ground "
        f"(zb) median {patch['zb_median_m']} m, below the peak; {patch['cells_ever_wet_in_model']} "
        "of its cells ever wet in the model. Low ground the replay never reaches from the East "
        "River boundary within the square: water that came from beyond the square's edge (only "
        "the river edge is an open boundary) is not in the model. Hit rate without this patch "
        f"{patch['hit_rate_without_it']} (stated, not used for the verdict; the verdict uses "
        f"{sc['hit_rate']})."
    )


# --- figures -------------------------------------------------------------------------------------


def _png(figure, name: str) -> str:
    plt = f3_model._plt()
    buffer = io.BytesIO()
    figure.savefig(
        buffer, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(figure)
    return f"{REL}/{name}"


def footer_lines(retrieved: str, verdict: list[str]) -> list[str]:
    """``verdict``: the stage verdict with its deciding conditions (``records.verdict_caption``)."""
    sources = (
        "Sources: NOAA CO-OPS 8518750 (The Battery) verified 6-minute water level; USGS STN event "
        f'"2012 Sandy" (event 24), retrieved {retrieved}; FEMA MOTF Hurricane Sandy final depth '
        "grid, 14 Feb 2013 (3 m); USGS 3DEP 1 m lidar. Model: SFINCS 2.5.0, 5 m cells, F3 base."
    )
    return [
        *textwrap.wrap(sources, 175),
        *verdict,
        "Screening grade; still water; waves excluded.",
        *textwrap.wrap(DISCLAIMER, 175),
    ]


def _footer(figure, lines: list[str]) -> None:
    figure.text(0.01, 0.008, "\n".join(lines), fontsize=7.2, color=INK2, va="bottom", ha="left")


def _style(axis) -> None:
    axis.grid(color=GRID_GREY, lw=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)


#: zoom panel of the map: DUMBO to Vinegar Hill, km from the square's south-west corner
ZOOM = (-0.36, 0.78, 1.62, 2.22)
#: label positions of the substations in the zoom panel, km (figure only)
SITE_LABELS = {
    "S-339711332": (0.05, 2.15),
    "S-383110539": (0.12, 1.73),
    "S-383102724": (0.6, 2.08),
    "S-250386730": (0.6, 1.70),
}


def _draw_base(axis, ext: dict[str, Any], plt):
    from matplotlib.colors import BoundaryNorm, ListedColormap

    w, s_, e, n = SQUARE
    km = 1000.0
    box = [0.0, (e - w) / km, 0.0, (n - s_) / km]
    river = np.where(ext["standing"], 1.0, np.nan)
    axis.imshow(river, extent=box, cmap=ListedColormap([RIVER]), interpolation="nearest")
    depth = np.where(ext["model_wet"] & ~ext["standing"], ext["depth"], np.nan)
    levels = [0.05, 0.3, 0.6, 1.0, 1.5, 2.0, 3.0]
    cmap = plt.get_cmap("YlGnBu", len(levels) - 1)
    cmap.set_over("#081d58")
    norm = BoundaryNorm(levels, cmap.N)
    im = axis.imshow(depth, extent=box, cmap=cmap, norm=norm, interpolation="nearest")
    xc = (np.arange(GRID.width) + 0.5) * GRID.cell / km
    yc = (n - s_ - (np.arange(GRID.height) + 0.5) * GRID.cell) / km
    motf = np.where(ext["covered"], ext["motf_wet"] & ~ext["standing"], False).astype(float)
    axis.contour(xc, yc, motf, levels=[0.5], colors=[ORANGE], linewidths=1.0)
    axis.plot([0, box[1], box[1], 0, 0], [0, 0, box[3], box[3], 0], color=INK, lw=1.0, ls="--")
    return im


def _draw_sites(axis, gdf, labels: bool) -> None:
    w, s_ = SQUARE[0], SQUARE[1]
    km = 1000.0
    for loc, short in FOUR.items():
        geoms = gdf[gdf["LocNumber"] == loc].geometry
        for g in geoms:
            line = g.exterior if g.geom_type == "Polygon" else g
            gx, gy = line.xy
            axis.plot((np.array(gx) - w) / km, (np.array(gy) - s_) / km, color=PURPLE, lw=1.8)
        if labels:
            c = geoms.union_all().centroid
            axis.annotate(
                short,
                ((c.x - w) / km, (c.y - s_) / km),
                xytext=SITE_LABELS[loc],
                textcoords="data",
                fontsize=9.5,
                color=PURPLE,
                fontweight="bold",
                ha="center",
                arrowprops={"arrowstyle": "-", "color": PURPLE, "lw": 0.8},
                bbox={"fc": "white", "ec": PURPLE, "alpha": 0.9, "pad": 2},
            )


def _draw_marks(axis, marks, errors, zoom: bool) -> None:
    w, s_ = SQUARE[0], SQUARE[1]
    km = 1000.0
    err = {r["id"]: r for r in errors}
    for m in marks:
        if m["id"] not in err:
            continue
        r = err[m["id"]]
        mx, my = (m["utm_x"] - w) / km, (m["utm_y"] - s_) / km
        axis.scatter(mx, my, s=90, marker="v", color=RED, edgecolor="white", zorder=5)
        if zoom:
            continue
        text = (
            f"{m['planning_name'].replace('HWM-NY-', '')} (id {m['id']}): mark "
            f"{m['elev_ft']:.1f} ft / {m['elev_m']:.2f} m NAVD88\n"
            + (
                f"model {r['model_m']:.2f} m; residual {r['error_m']:+.2f} m"
                if r["error_m"] is not None
                else f"model: {r['model_read_from']}"
            )
        )
        axis.annotate(
            text,
            (mx, my),
            xytext=(-260, -34),
            textcoords="offset points",
            fontsize=8.5,
            color=INK,
            arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8},
            bbox={"fc": "white", "ec": RED, "pad": 3},
        )
    groups: dict[tuple[float, float], list[dict]] = {}
    for m in marks:
        if m["planning_name"] and not m["in_square"] and m["outside_square_m"] < 1000:
            groups.setdefault((m["utm_x"], m["utm_y"]), []).append(m)
    for i, (xy, group) in enumerate(sorted(groups.items())):
        mx, my = (xy[0] - w) / km, (xy[1] - s_) / km
        axis.scatter(mx, my, s=80, marker="v", color="white", edgecolor=RED, lw=1.5, zorder=5)
        if not zoom:
            continue
        names = "\n".join(
            f"{g['planning_name'].replace('HWM-NY-', '')}: {g['elev_ft']:.1f} ft "
            f"({g['elev_ft'] * sr.FT_M:.2f} m)"
            for g in group
        )
        axis.annotate(
            f"{names}\n{group[0]['outside_square_m']:.0f} m west:\noutside the model",
            (mx, my),
            xytext=(-0.33, 2.08) if i == 0 else (-0.33, 1.7),
            textcoords="data",
            fontsize=8.5,
            color=RED,
            arrowprops={"arrowstyle": "-", "color": RED, "lw": 0.8},
            bbox={"fc": "white", "ec": RED, "alpha": 0.9, "pad": 2},
        )


def figure_map(
    ext: dict[str, Any],
    marks: list[dict[str, Any]],
    errors: list[dict[str, Any]],
    footer: list[str],
) -> str:
    import geopandas as gpd
    from matplotlib.patches import Rectangle

    plt = f3_model._plt()
    figure, (axis, zoom) = plt.subplots(
        1, 2, figsize=(17, 9.0), gridspec_kw={"width_ratios": [1.0, 1.0]}
    )
    figure.subplots_adjust(left=0.05, right=0.93, top=0.9, bottom=0.15, wspace=0.12)
    gdf = gpd.read_file(SUBSTATIONS).to_crs("EPSG:32618")
    w, s_, e, n = SQUARE
    for ax, is_zoom in ((axis, False), (zoom, True)):
        im = _draw_base(ax, ext, plt)
        _draw_sites(ax, gdf, labels=is_zoom)
        _draw_marks(ax, marks, errors, zoom=is_zoom)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=8)
        ax.set_xlabel(f"km east of the square's west edge (UTM 18N x = {w:.0f} m)", fontsize=9)
    axis.set_xlim(-MAP_WEST_M / 1000.0, (e - w) / 1000.0 + 0.05)
    axis.set_ylim(-0.05, (n - s_) / 1000.0 + 0.05)
    axis.set_ylabel(f"km north of its south edge (y = {s_:.0f} m)", fontsize=9)
    x0, x1, y0, y1 = ZOOM
    axis.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=INK2, lw=1.0))
    axis.text(x0 + 0.02, y0 - 0.1, "right panel", fontsize=8, color=INK2)
    zoom.set_xlim(x0, x1)
    zoom.set_ylim(y0, y1)
    zoom.set_title("DUMBO to Vinegar Hill: the four substations and the DUMBO marks", fontsize=9.5)
    axis.set_title("The square (model domain)", fontsize=9.5)
    axis.plot([], [], color=ORANGE, lw=1.2, label="FEMA MOTF wet extent (≥ 0.05 m), land")
    axis.plot([], [], color=INK, lw=1.0, ls="--", label="Model domain (the square)")
    axis.plot([], [], color=PURPLE, lw=1.8, label="Substation outline (OpenStreetMap)")
    axis.scatter([], [], s=70, marker="v", color=RED, label="USGS mark inside (model − mark)")
    axis.scatter(
        [], [], s=60, marker="v", color="white", edgecolor=RED, label="USGS mark outside the model"
    )
    axis.legend(loc="lower right", fontsize=8, framealpha=0.95)
    cax = figure.add_axes([0.945, 0.35, 0.012, 0.45])
    bar = figure.colorbar(im, cax=cax, extend="max")
    bar.set_label("Modelled peak depth, m (peak level less the cell's lowest level)", fontsize=8.5)
    bar.ax.tick_params(labelsize=8)
    sc = ext["scores"]
    figure.suptitle(
        "Sandy replay (Battery levels, 29–30 Oct 2012): modelled peak depth against FEMA MOTF. "
        f"Extent on land cells read by both: hit rate {sc['hit_rate']:.0%}, false-alarm share "
        f"{sc['false_alarm_share']:.0%}, CSI {sc['csi']:.2f}.\nRiver and slips (water from the "
        "start) in pale blue; cells mostly under roofs are not read.",
        fontsize=10.5,
    )
    _footer(figure, footer)
    return _png(figure, "replay_map.png")


def figure_boundary(
    bzs_s: np.ndarray,
    bzs_m: np.ndarray,
    t0: datetime,
    times: list[datetime],
    levels: np.ndarray,
    footer: list[str],
) -> str:
    plt = f3_model._plt()
    import matplotlib.dates as mdates

    figure, axis = plt.subplots(figsize=(11.5, 6.6))
    figure.subplots_adjust(left=0.08, right=0.97, top=0.9, bottom=0.27)
    end = t0 + timedelta(seconds=float(bzs_s[-1]))
    sel = [
        i for i, t in enumerate(times) if t0 - timedelta(hours=2) <= t <= end + timedelta(hours=1)
    ]
    axis.plot(
        [times[i] for i in sel],
        levels[sel],
        color=INK2,
        lw=3.2,
        alpha=0.45,
        label="Gauge: NOAA 8518750 The Battery, verified 6-minute, m NAVD88",
    )
    bt = [t0 + timedelta(seconds=float(x)) for x in bzs_s]
    axis.plot(bt, bzs_m, color=BLUE, lw=1.5, label="Model boundary as written to sfincs.bzs")
    ramp_end = t0 + timedelta(hours=boundary.RAMP_H)
    axis.axvspan(t0, ramp_end, color=GRID_GREY, alpha=0.7, lw=0)
    axis.text(
        t0 + timedelta(minutes=8),
        float(np.max(bzs_m)) * 0.92,
        f"{boundary.RAMP_H:g} h ramp from\n{boundary.START_LEVEL_M:g} m (model start level)",
        fontsize=8.5,
        color=INK,
        va="top",
    )
    i = int(np.argmax(bzs_m))
    peak = float(bzs_m[i])
    axis.scatter([bt[i]], [peak], color=RED, zorder=5, s=40)
    axis.annotate(
        f"Peak {peak:.3f} m = {peak / sr.FT_M:.2f} ft NAVD88\n{bt[i]:%d %b %Y %H:%M} GMT",
        (bt[i], peak),
        xytext=(-200, -10),
        textcoords="offset points",
        fontsize=9,
        color=INK,
        arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8},
        bbox={"fc": "white", "ec": RED, "pad": 3},
    )
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %H:%M"))
    axis.set_ylabel("Still-water level, m NAVD88", fontsize=9)
    axis.set_xlabel("GMT", fontsize=9)
    axis.tick_params(labelsize=8)
    axis.legend(loc="upper left", fontsize=8.5, framealpha=0.95)
    _style(axis)
    axis.set_title(
        "Sandy replay boundary: the observed storm tide at The Battery, applied at all eight "
        "river boundary points\n(one gauge, no lag; window 8 h before to 2 h after the peak)",
        fontsize=10,
    )
    _footer(figure, footer)
    return _png(figure, "boundary.png")


def figure_substations(rows: list[dict[str, Any]], footer: list[str]) -> str:
    plt = f3_model._plt()
    figure, axis = plt.subplots(figsize=(11.5, 6.6))
    figure.subplots_adjust(left=0.15, right=0.97, top=0.9, bottom=0.27)
    series = (
        ("depth_above_ground_m", "Model: level less site ground (5th pct)", "o", BLUE),
        ("lead_depth_25m2_m", "Model: lead depth (exceeded on 25 m²)", "s", AQUA),
        ("motf_median_m", "MOTF: median of wet pixels", "D", ORANGE),
        ("motf_max_m", "MOTF: maximum", "^", RED),
    )
    ys = np.arange(len(rows))[::-1]
    for j, (key, label, marker, colour) in enumerate(series):
        dy = (1.5 - j) * 0.16
        for y, r in zip(ys, rows, strict=True):
            if r[key] is not None:
                axis.scatter(r[key], y + dy, marker=marker, color=colour, s=46, zorder=3)
        axis.scatter([], [], marker=marker, color=colour, s=46, label=label)
    for y, r in zip(ys, rows, strict=True):
        share = r["motf_share_wet"]
        text = (
            "MOTF: no pixel wet inside the outline"
            if r["motf_median_m"] is None
            else f"MOTF wet on {share:.0%} of the outline"
        )
        axis.text(0.03, y - 0.38, text, fontsize=8, color=ORANGE, va="center")
    axis.set_yticks(ys)
    axis.set_yticklabels(
        [
            f"{r['site']}\nlevel {r['model_level_m']:.2f} m"
            if r["model_level_m"] is not None
            else f"{r['site']}\nmodel dry"
            for r in rows
        ],
        fontsize=9,
    )
    axis.set_xlabel("Depth, m", fontsize=9)
    axis.set_xlim(left=-0.05)
    axis.set_ylim(-0.6, len(rows) - 0.5)
    axis.tick_params(labelsize=8)
    axis.legend(loc="center right", fontsize=8, framealpha=0.95)
    _style(axis)
    axis.set_title(
        "Sandy at the four substations: modelled depth against FEMA MOTF depth inside each outline",
        fontsize=10,
    )
    _footer(figure, footer)
    return _png(figure, "substations.png")


# --- the check -----------------------------------------------------------------------------------


def main() -> int:
    cache = paths.CACHE
    run = cache / RUN
    need = [
        run / "zsmax.tif",
        run / "sfincs.bzs",
        run / "spec.json",
        cache / GAUGE,
        cache / STN / "filteredhwms_sandy_NY.json",
        cache / STN / "hwms_sandy_raw.json",
        cache / MOTF,
        cache / LIDAR,
    ]
    missing = [p for p in need if not p.exists()]
    if missing:
        print("missing " + ", ".join(map(str, missing)) + "; nothing written", file=sys.stderr)
        return 1
    spec = json.loads((run / "spec.json").read_text())
    retrieved = (cache / STN / "retrieved_utc.txt").read_text().strip()

    # marks
    planning = sr.planning_marks()
    filtered = json.loads((cache / STN / "filteredhwms_sandy_NY.json").read_text())
    raw = json.loads((cache / STN / "hwms_sandy_raw.json").read_text())
    marks = sr.county_marks(filtered, raw, COUNTY, planning)
    comparison = sr.compare_planning(planning, marks)
    _write_csv_atomic(CSV_OUT, marks)

    zsmax, _, _ = _read(run / "zsmax.tif")
    zsmax = np.where(np.isfinite(zsmax), zsmax, np.nan).astype(float)
    errors = sr.mark_errors(marks, zsmax)
    v = sr.verdict(errors)

    # ground at KIN-504
    k504 = next(m for m in marks if m["planning_name"] == "HWM-NY-KIN-504")
    dem, t, nodata = _read(cache / LIDAR)
    ground = sr.ground_at(dem, t.c, t.f, t.a, k504["utm_x"], k504["utm_y"], nodata=nodata)
    del dem

    # boundary
    bzs_s, bzs_m = read_bzs(run / "sfincs.bzs")
    peak_m = boundary.bzs_peak((run / "sfincs.bzs").read_text())
    times, levels = boundary.read_gauge(cache / GAUGE)
    gauge_peak_m = float(levels.max())
    gauge_peak_t = times[int(np.argmax(levels))]
    t0 = datetime.strptime(spec["tref"], "%Y%m%d %H%M%S")
    datums = {d["name"]: d["value"] for d in json.loads(DATUMS.read_text())["datums"]}
    navd_below_mllw_ft = round(datums["NAVD88"] - datums["MLLW"], 3)
    target_ft = round(PEAK_FT_MLLW - navd_below_mllw_ft, 3)
    peak_ft = peak_m / sr.FT_M

    # extent and substations
    motf_src = _read(cache / MOTF)
    ext = extent(cache, zsmax, motf_src)
    sc = ext["scores"]
    subs = substation_rows(cache, run, motf_src)

    # checks
    checks = [
        Check(
            "Boundary peak in ft NAVD88 (FR-3, FR-4)",
            f"peak of sfincs.bzs in ft NAVD88 within {BOUNDARY_TOL_FT} ft of NOAA's feet reading "
            f"{PEAK_FT_MLLW} ft MLLW less {navd_below_mllw_ft} ft (NAVD88 below MLLW)",
            bool(abs(peak_ft - target_ft) <= BOUNDARY_TOL_FT + 1e-9),
            round(peak_ft, 4),
            f"{target_ft} ± {BOUNDARY_TOL_FT}",
            unit="ft NAVD88",
            figures=("boundary.png",),
            note=(
                f"{peak_m:.3f} m = {peak_ft:.4f} ft; difference {peak_ft - target_ft:+.4f} ft. "
                f"Against the rounded verified figure {VERIFIED_FT_NAVD88} ft NAVD88 (14.06 ft "
                f"MLLW) the difference is {peak_ft - VERIFIED_FT_NAVD88:+.4f} ft: the metric "
                "product's 3.438 m and the feet product's 14.055 ft differ by the rounding of "
                "each to its unit."
            ),
        ),
        Check(
            "Boundary peak equals the gauge peak",
            f"abs(peak in sfincs.bzs − peak of the gauge record) ≤ {BOUNDARY_TOL_M} m",
            bool(abs(peak_m - gauge_peak_m) <= BOUNDARY_TOL_M + 1e-9),
            round(peak_m, 3),
            f"{gauge_peak_m:.3f} ± {BOUNDARY_TOL_M}",
            unit="m NAVD88",
            figures=("boundary.png",),
            note=f"gauge peak {gauge_peak_m:.3f} m NAVD88 at {gauge_peak_t:%Y-%m-%d %H:%M} GMT",
        ),
        Check(
            "Ground at KIN-504 (section 9)",
            f"lidar ground at the mark's 1 m pixel within ±{sr.GROUND_TOL_M} m of "
            f"{sr.GROUND_KIN504_M} m NAVD88",
            None
            if ground["pixel_m"] is None
            else bool(abs(ground["pixel_m"] - sr.GROUND_KIN504_M) <= sr.GROUND_TOL_M + 1e-9),
            ground["pixel_m"],
            f"{sr.GROUND_KIN504_M:.2f} ± {sr.GROUND_TOL_M:.2f}",
            unit="m NAVD88",
            figures=("replay_map.png",),
            note=(
                f"USGS 3DEP 1 m lidar (terrain/dem_1m.tif) at mark id {k504['id']} (KIN-504 by "
                f"position; {k504['outside_square_m']:.0f} m west of the model domain). Within "
                f"3 m: median {ground['within_3m']['median_m']} m, range "
                f"{ground['within_3m']['min_m']} to {ground['within_3m']['max_m']} m; within "
                f"10 m: median {ground['within_10m']['median_m']} m, range "
                f"{ground['within_10m']['min_m']} to {ground['within_10m']['max_m']} m. The mark's "
                "position is good to a few metres; the rule as written reads the pixel. "
                "The planning ground (6.9 ft) is not in the STN database (height above ground "
                "is empty for every Kings County mark)."
            ),
        ),
    ]
    for r, pm in zip(errors, v["per_mark"], strict=True):
        name = r["planning_name"].replace("HWM-NY-", "") or "no planning name"
        checks.append(
            Check(
                f"Mark id {r['id']} ({name} by position): level error",
                f"abs(model − mark) ≤ {sr.MARK_TOL_M} m (section 9, fewer than {sr.MIN_MARKS} "
                "marks inside the domain)",
                pm["passed"],
                r["error_m"],
                f"absolute value at most {sr.MARK_TOL_M}",
                unit="m",
                figures=("replay_map.png",),
                note=(
                    f"mark {r['mark_ft']} ft = {r['mark_m']:.3f} m NAVD88; model "
                    f"{r['model_m']} m, read from {r['model_read_from']}"
                ),
            )
        )
    small = v["rule"] == "small sample"
    checks.append(
        Check(
            "Bias and RMSE at the marks (section 9)",
            f"abs(bias) ≤ {sr.BIAS_TOL_M} m and RMSE ≤ {sr.RMSE_TOL_M} m, with at least "
            f"{sr.MIN_MARKS} verified marks inside the model domain",
            None if small else bool(v["bias_passed"] and v["rmse_passed"]),
            {
                "marks inside the domain": v["marks_inside"],
                "bias (m)": v["bias_m"],
                "RMSE (m)": v["rmse_m"],
            },
            {
                "marks inside the domain": f"at least {sr.MIN_MARKS}",
                "bias (m)": f"absolute value at most {sr.BIAS_TOL_M}",
                "RMSE (m)": f"at most {sr.RMSE_TOL_M}",
            },
            figures=("replay_map.png",),
            note=(
                f"not judged: {v['marks_inside']} mark(s) inside the domain, fewer than "
                f"{sr.MIN_MARKS}; each is judged on its own above"
                if small
                else ""
            ),
        )
    )
    checks.append(
        Check(
            "Extent hit rate against FEMA MOTF (section 9)",
            f"cells wet in both / cells MOTF wet ≥ {sr.HIT_RATE_MIN:.0%}, land cells read by "
            f"both, wet at {sr.WET_M} m",
            None if sc["hit_rate"] is None else bool(sc["hit_rate"] >= sr.HIT_RATE_MIN),
            sc["hit_rate"],
            f"at least {sr.HIT_RATE_MIN}",
            unit="share of MOTF-wet cells",
            figures=("replay_map.png",),
            note=(
                f"{sc['hits']} hits, {sc['misses']} misses, {sc['false_alarms']} false alarms "
                f"over {sc['cells_read']} cells; false-alarm share {sc['false_alarm_share']}, "
                f"critical success index {sc['csi']}"
            ),
        )
    )
    differences = [f"{c['planning_name']}: " + "; ".join(c["findings"]) for c in comparison]
    checks.append(
        Check(
            "Marks agree with requirements section 12.2",
            "every planning mark found in the STN database under its name, at its position, "
            "with the same in-square flag",
            sr.planning_agrees(comparison),
            {
                f"with a finding (of {len(comparison)} planning marks)": sum(
                    1 for c in comparison if c["findings"]
                ),
                "name not in the database": sum(1 for c in comparison if not c["name_confirmed"]),
                "said to be in the square but outside it": sum(
                    1
                    for c in comparison
                    if c["planning_in_square"] == "yes" and c["database_in_square"] is False
                ),
            },
            {
                f"with a finding (of {len(comparison)} planning marks)": 0,
                "name not in the database": 0,
                "said to be in the square but outside it": 0,
            },
            unit="marks",
            note=" | ".join(differences),
        )
    )

    record = Record(id=RECORD_ID, stage="C2", title="Sandy replay: boundary, marks, extent")
    record.checks = checks
    footer = footer_lines(retrieved[:10], verdict_caption(checks, width=175, label="Stage verdict"))
    record.figures = [
        figure_map(ext, marks, errors, footer),
        figure_boundary(bzs_s, bzs_m, t0, times, levels, footer),
        figure_substations(subs, footer),
    ]

    root = paths.ROOT
    inputs = [
        (run / "zsmax.tif", ""),
        (run / "sfincs.bzs", ""),
        (run / "spec.json", ""),
        (run / "run_run.json", ""),
        (cache / GAUGE, "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"),
        (cache / STN / "filteredhwms_sandy_NY.json", "https://api.waterdata.usgs.gov/stnservices"),
        (cache / STN / "hwms_sandy_raw.json", "https://api.waterdata.usgs.gov/stnservices"),
        (cache / STN / "events.json", "https://api.waterdata.usgs.gov/stnservices"),
        (cache / MOTF, ""),
        (cache / PROVENANCE, ""),
        (cache / LIDAR, ""),
        (cache / MODEL / "dem_model_1m.tif", ""),
        (cache / MODEL / "zb_5m.tif", ""),
        (cache / MODEL / "buildings_1m.tif", ""),
        (SUBSTATIONS, ""),
        (sr.PLANNING, ""),
        (DATUMS, ""),
    ]
    provenance = {p["file"]: p for p in json.loads((cache / PROVENANCE).read_text()) if "file" in p}

    def url_of(p: Path, url: str) -> str:
        if url or not p.is_relative_to(cache / "coastal"):
            return url
        return provenance.get(str(p.relative_to(cache / "coastal")), {}).get("url", "")

    record.inputs = [Input.of(p, root=root, url=url_of(p, url)) for p, url in inputs if p.exists()]
    record.parameters = [
        Parameter(
            "verdict thresholds",
            {
                "mark_abs_error_m": sr.MARK_TOL_M,
                "bias_m": sr.BIAS_TOL_M,
                "rmse_m": sr.RMSE_TOL_M,
                "min_marks": sr.MIN_MARKS,
                "hit_rate": sr.HIT_RATE_MIN,
                "ground_kin504_m": sr.GROUND_KIN504_M,
                "ground_tol_m": sr.GROUND_TOL_M,
            },
            "S",
            "coastal requirements section 9",
        ),
        Parameter(
            "NAVD88 below MLLW at The Battery, ft",
            navd_below_mllw_ft,
            "S",
            "NOAA datums 8518750, epoch 1983-2001 (coastal/data/datums_8518750.json); "
            "requirements section 3",
        ),
        Parameter(
            "Sandy peak, NOAA feet product, ft MLLW",
            PEAK_FT_MLLW,
            "S",
            "NOAA CO-OPS 8518750 water_level, ft MLLW, 2012-10-30 01:24 GMT (read by the owner's "
            "coordinator; the cache holds the metric product)",
        ),
        Parameter(
            "planning marks (section 12.2)",
            str(sr.PLANNING.name),
            "P",
            "copied from requirements section 12.2",
        ),
        Parameter("planning-name match: distance, m", sr.MATCH_M, "P"),
        Parameter("planning-name match: elevation, ft", sr.MATCH_FT, "P"),
        Parameter("nearest wet cell searched within, m", sr.NEAR_M, "P"),
        Parameter("wet depth for the extent, m", sr.WET_M, "P", "domain.WET_M"),
        Parameter(
            "MOTF on the model grid",
            "nearest pixel to each 5 m cell centre (NAD83 lon/lat via pyproj); feet × 0.3048; "
            "nodata inside the window = not flooded",
            "P",
        ),
        Parameter(
            "cells mostly under roofs not read (share)",
            at_assets.MAX_ROOF_SHARE,
            "P",
            "at_assets.MAX_ROOF_SHARE",
        ),
        Parameter(
            "water from the start: zb below, m NAVD88",
            START_LEVEL_M,
            "P",
            "calibration.START_LEVEL_M",
        ),
        Parameter(
            "boundary window, h before / after the peak", [boundary.BEFORE_H, boundary.AFTER_H], "P"
        ),
        Parameter("boundary ramp from the start level, h", boundary.RAMP_H, "P"),
        Parameter("one gauge, no lag", "The Battery applied at all eight boundary points", "P"),
        Parameter(
            "river bathymetry",
            "lidar's flattened water surface (−1.62 m); CUDEM fetched, not merged (run time)",
            "P",
        ),
        Parameter("bulkhead line burned into the grid", False, "P", ""),
        Parameter(
            "site ground: percentile of open ground",
            sites.GROUND_PERCENTILE,
            "P",
            "coastal.sites.GROUND_PERCENTILE",
        ),
    ]
    run_info = json.loads((run / "run_run.json").read_text())
    pier = ext["shore_bands"]
    record.numbers = {
        "boundary": {
            "peak_m_navd88": round(peak_m, 3),
            "peak_ft_navd88": round(peak_ft, 4),
            "target_ft_navd88_from_feet_product": target_ft,
            "verified_ft_navd88": VERIFIED_FT_NAVD88,
            "gauge_peak_m_navd88": round(gauge_peak_m, 3),
            "gauge_peak_gmt": f"{gauge_peak_t:%Y-%m-%d %H:%M}",
            "window_start_gmt": spec["coastal"]["window_start_gmt"],
            "hours": spec["coastal"]["hours"],
            "ramp_h": spec["coastal"]["ramp_h"],
        },
        "run": {
            "wall_time_s": run_info.get("wall_time_s"),
            "exit_code": run_info.get("exit_code"),
            "solver": "SFINCS 2.5.0",
        },
        "marks": {
            "kings_county": len(marks),
            "inside_the_square": sum(m["in_square"] for m in marks),
            "labels": sorted({m["label"] for m in marks}),
            "height_above_ground_reported": sum(
                m["height_above_ground_ft"] is not None for m in marks
            ),
            "approval_reported": sum(m["approval"] is not None for m in marks),
            "verdict_rule": v["rule"],
            "bias_m": v["bias_m"],
            "rmse_m": v["rmse_m"],
        },
        "ground_kin504": ground,
        "extent": {**sc, "shore_bands": pier, "largest_miss_patch": ext["largest_miss_patch"]},
        "csv": str(CSV_OUT.relative_to(root)),
    }
    record.tables = {
        "marks_inside": errors,
        "planning_vs_database": comparison,
        "substations": subs,
        "kings_county_marks": [
            {k: m[k] for k in ("id", "planning_name", "elev_ft", "in_square", "outside_square_m")}
            for m in marks
        ],
    }
    near = pier[f"0_to_{SHORE_BANDS_M[0]:g}m"]
    record.notes = [
        "Screening grade; still water; waves excluded. " + DISCLAIMER,
        "One gauge, no lag: The Battery's 6-minute record is applied at all eight river boundary "
        "points at the time it was observed; The Battery is about 3 km from the square's river "
        "edge. Window: 10 hours, 8 h before the observed peak to 2 h after, the first 2 h a "
        "straight ramp from 0 m (the model's start level). No rain, no drainage.",
        "Bare-earth lidar does not show bulkheads, pier decks and the Navy Yard dry docks "
        "correctly (the plan's known pitfall). No bulkhead line was burned into the grid for this "
        f"run. False alarms (model wet, MOTF dry) within {SHORE_BANDS_M[0]:g} m of water standing "
        f"from the start: {near['false_alarm_cells']} cells ({near['false_alarm_m2']} m²) of "
        f"{sc['false_alarms']} in all; see numbers.extent.shore_bands. " + pierhead_statement(pier),
        miss_statement(ext["largest_miss_patch"], sc),
        "Water level at a site is model_level_m as coastal.sites.levels_at_sites gives it; "
        "model_level_max_m is the highest wet pixel in the same outline, because one cell can "
        "stand above the rest. Depth above site ground uses model_level_m.",
        "River bathymetry is the lidar's flattened water surface (−1.62 m NAVD88). CUDEM was "
        "fetched but not merged (run time). Assumption [P]: over 4 km the channel's depth changes "
        "the timing of the peak by minutes, not the peak level.",
        "Marks: the STN database carries no names for the Kings County marks (every label is "
        "'no_label'), no height above ground and no approval; elevations are rounded to 0.1 ft. "
        "The names of section 12.2 are matched by position and elevation, not confirmed. Three "
        "of the four planning marks said to be in the square (KIN-504, KIN-604, KIN-605) lie "
        "west of it, outside the model domain; KIN-510, 'just north; check', is inside. KIN-724 "
        "is far outside and not used.",
        "MOTF depth is the final field-verified grid of 14 Feb 2013 (3 m, feet, NAD83 "
        "geographic), read at each 5 m cell centre (nearest pixel). It includes water bodies; "
        "cells holding water from the start and cells mostly under roofs are not read in either "
        "map.",
    ]
    path = record.write(paths.RECORDS)
    print(
        json.dumps(
            {
                "record": str(path),
                "passed": record.passed,
                "checks": [(c.name, c.value, c.passed) for c in checks],
                "extent": sc,
                "shore_bands": pier,
                "substations": subs,
                "marks": errors,
                "ground": ground,
            },
            indent=1,
            default=str,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
