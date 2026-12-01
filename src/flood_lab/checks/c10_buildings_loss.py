"""C10: coastal damage curves for buildings and the coastal year-loss table, with checks.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c10_buildings_loss

Reads C9's transfer functions (``site/flood/data/coastal/buildings/transfer_functions.csv``), the
rain study's exposures, curves and results, FAST's lookup tables and the two curve libraries in
the cache, and writes into ``site/flood/data/coastal/buildings/``

* ``coastal_year_losses.csv``: one row per synthetic year and hazard source;
* ``coastal_building_eal.csv``: one row per building wet on some rung or left out;
* ``curve_changes.csv``: buildings and value whose curve changes between rain and coastal;
* ``c10_metadata.json``: columns, rules and the disclaimer of the three files;

the figures ``docs/flood/figures/c10/*.png`` and the record ``c10.json``. Re-run after
``just flood-c9`` has used further rungs (``just flood-c10``).
"""

from __future__ import annotations

import io
import json
import math
import os
import textwrap
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.coastal import building_overrides as bo
from flood_lab.coastal import buildings as cb
from flood_lab.coastal import buildings_loss as bl
from flood_lab.coastal import loss
from flood_lab.records import Check, Input, Parameter, Record
from lab_common.io import write_json_atomic, write_text_atomic

FIGURES = paths.FIGURES / "c10"
OUT_DIR = paths.SITE / "data" / "coastal" / "buildings"
TRANSFER = OUT_DIR / "transfer_functions.csv"
YEAR_TABLE = OUT_DIR / "coastal_year_losses.csv"
BUILDING_EAL = OUT_DIR / "coastal_building_eal.csv"
CURVE_CHANGES = OUT_DIR / "curve_changes.csv"
METADATA = OUT_DIR / "c10_metadata.json"
RAIN_BUILDINGS = paths.SITE / "data" / "f6" / "buildings.csv"
RAIN_YEARS = paths.SITE / "data" / "f6" / "annual_losses.csv"
RAIN_METRICS = paths.SITE / "data" / "f6" / "metrics.json"
RAIN_PAGE = paths.SITE / "data" / "page.json"
FAST = Path("hazus-flood-functions") / "fast"
SPHERE = Path("hazus-flood-functions") / "sphere" / "flBldgDmgFn.csv"
LUT_A = FAST / "Building_DDF_CoastalA_LUT_Hazus4p0.csv"
LUT_V = FAST / "Building_DDF_CoastalV_LUT_Hazus4p0.csv"
LUT_R = FAST / "Building_DDF_Riverine_LUT_Hazus4p0.csv"
FAST_LIB = FAST / "flBldgStructDmgFn.csv"
MANUAL = Path("hazus-flood-functions") / "fema_rsl_hazus-7-fltm_06272025_0.pdf"
#: the five hazard sources of the buildings' loss: the three central readings in the order of the
#: range the district figure is given as (decision D9: from the gauge record alone, through D6's
#: "central, gauge below 10 years", to the CHS mean; no reading is a headline), then low and high
SOURCES = (bl.RECORD_SOURCE, bl.GAUGE_SOURCE, "central", "low", "high")
LABELS = {
    bl.RECORD_SOURCE: bl.record_label(*bl.record_years()),
    bl.GAUGE_SOURCE: bl.GAUGE_LABEL,
    "central": "central (CHS mean)",
    "low": "low (FEMA K-49, gauge below 10 years)",
    "high": "high (CHS 95% limit)",
}
#: the central readings, shown side by side; the district figure is their range (decision D9)
CENTRAL = (bl.RECORD_SOURCE, bl.GAUGE_SOURCE, "central")
#: buildings listed as the largest contributors
TOP_N = 10
WORST_N = 5
#: return periods of the plan's drawn-level check, years
CHECK_Y = (10, 50, 100, 500)
#: return periods reported for loss
REPORT_Y = (10, 100, 1000)
#: plan C10: table against CRC integration, share of the total [P]
CRC_RTOL = 0.01
#: plan C10 stop: share of value without a curve
NO_CURVE_STOP = 0.05
#: loss falling as the level rises: tolerance, USD
FALL_TOL_USD = 1e-6
LEVEL_STEP_M = 0.01
#: the read-only probe's clip of return periods for the gauge record (Q53), years
PROBE_CLIP_Y = (1.01, 1e4)
ALL_RUNGS = 11
SALT_LABEL = bl.SALT_LABEL
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
COLOURS = {
    bl.RECORD_SOURCE: "#8e44ad",
    bl.GAUGE_SOURCE: "#e67e22",
    "low": "#9ecae1",
    "central": "#1f5fbf",
    "high": "#08306b",
    "rain": "#777777",
}
STYLES = {
    bl.RECORD_SOURCE: "-",
    bl.GAUGE_SOURCE: "-",
    "low": ":",
    "central": "-",
    "high": "--",
    "rain": "-.",
}
GAUGE_NOTE = (
    "The district's coastal figure for buildings is a range across the three central readings, "
    "from the gauge record alone (a GEV fitted to The Battery's annual maxima) through 'central, "
    "gauge below 10 years' (NOAA's exceedance levels below 10 years, the CHS mean above) to the "
    "CHS mean; no reading is a headline (decision D9, owner, 1 Dec 2026). The spread is the "
    "disagreement between The Battery's gauge record and the CHS surge model, which the page "
    "already states as a limitation for the substations; none of the readings is a refinement of "
    "another."
)


def range_sentence(eal: dict[str, float], what: str = "coastal") -> str:
    """The district figure as a range across the central readings, generated from the numbers:
    lowest to highest, each end named by its source, the readings between named too."""
    order = sorted(CENTRAL, key=lambda s: (eal[s], CENTRAL.index(s)))
    lo, hi, mid = order[0], order[-1], order[1:-1]
    text = (
        f"The district's {what} expected annual loss for buildings lies between "
        f"{eal[lo] / 1e6:,.2f} million USD a year ({LABELS[lo]}) and {eal[hi] / 1e6:,.2f} million "
        f"USD a year ({LABELS[hi]}) across the {len(CENTRAL)} central readings"
    )
    if mid:
        text += "; " + "; ".join(f"{LABELS[s]} gives {eal[s] / 1e6:,.2f} million" for s in mid)
    return text + ". No reading is a headline (decision D9)."


def word(v: bool | None) -> str:
    return "not judged" if v is None else ("pass" if v else "fail")


def _f(v: float | None, d: int = 6) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    return f"{float(v):.{d}g}" if isinstance(v, float) else str(v)


def _csv(frame: pd.DataFrame, exact: tuple[str, ...] = ()) -> str:
    """CSV text, floats at six significant figures except the ``exact`` columns, written at full
    precision (the shortest text that reads back to the same float; decision D8)."""
    if exact:
        frame = frame.copy()
        for col in exact:
            frame[col] = [repr(float(v)) if math.isfinite(v) else "" for v in frame[col]]
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, lineterminator="\n", float_format="%.6g")
    return buffer.getvalue()


# --- inputs --------------------------------------------------------------------------------------


def rain_year_ids() -> tuple[list[str], list[str]]:
    """The rain study's synthetic years in catalogue order (rank), each run repeated by its
    weight, as C6 expands them: year ids "label/i" and their run (event) ids."""
    rain = pd.read_csv(RAIN_YEARS).sort_values("rank")
    w = rain["weight_years"].to_numpy(float)
    ex = loss.expand_years(rain["event_id"].tolist(), w, np.zeros(len(w)))
    return ex["ids"], [i.rsplit("/", 1)[0] for i in ex["ids"]]


def rain_district() -> dict[str, Any]:
    """The rain study's district building figures, read from its outputs."""
    metrics = json.loads(RAIN_METRICS.read_text())
    main = metrics["results"]["main"]
    rain = pd.read_csv(RAIN_YEARS)
    w = rain["weight_years"].to_numpy(float)
    v = rain["main__buildings"].to_numpy(float)
    from flood_lab.risk import metrics as mx

    m = float(w.sum())
    return {
        "eal_usd": float(main["buildings_eal"]),
        "eal_from_year_table_usd": float(np.sum(v * w) / m),
        "in_sums": int(main["buildings_in_sums"]),
        "value_in_sums_usd": float(main["buildings_value_in_sums"]),
        "one_in_t_usd": {str(t): mx.tools_level(v, w / m, t) for t in REPORT_Y},
        "values": v,
        "weights": w / m,
    }


# --- the largest contributors, read from the data -------------------------------------------------

#: the three largest contributors before D7 (deepest pixel; owner's list of 1 Dec 2026)
OLD_TOP = ("B-3426946", "B-3425676", "B-3062358")
PLUTO = Path("nyc-pluto")
#: window around a footprint on the review figure, m
REVIEW_WINDOW_M = 70


def _pluto_lots(cache: Path, bbls: set[str]) -> dict[str, dict]:
    """MapPLUTO lots in the cache (``nyc-pluto/lots_*.json``) for the given BBLs."""
    out = {}
    for path in sorted((cache / PLUTO).glob("lots_*.json")):
        for lot in json.loads(path.read_text()):
            key = str(int(float(lot["bbl"])))
            if key in bbls:
                out[key] = lot
    return out


def _masks(cache: Path):
    """Cells holding water from the start (the rain route's 'standing' mask) on the 1 m pixels,
    the distance of every pixel to them (m), and the ground of the pixels."""
    from scipy import ndimage

    from flood_lab.domain import GRID
    from flood_lab.hazard import at_assets as aa
    from flood_lab.hazard.calibration import START_LEVEL_M

    zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
    dem, _ = aa._read(cache / "f3" / "model" / "dem_model_1m.tif")
    k = int(round(GRID.cell))
    water = np.repeat(np.repeat(zb < START_LEVEL_M, k, axis=0), k, axis=1)
    dist = ndimage.distance_transform_edt(~water)
    return water, dist, aa.pixel_ground(dem, zb)


def review_rows(
    locs_review, blds, table, footprints, cache, eal_by_src, years_by_src, two_year_level_m
):
    """One row per reviewed building: exposure attributes and how they were derived, the lot's
    MapPLUTO attributes, the footprint's, C9's band ground and the water mask, and the flags of
    ``building_review``."""
    from flood_lab.coastal import building_review as br
    from flood_lab.hazard import at_assets as aa

    water, dist, ground = _masks(cache)
    ex = blds.set_index("LocNumber")
    tf = table.set_index("LocNumber")
    fp = footprints.set_index("doitt_id")
    bbls = {
        str(int(float(ex.at[x, "lot_bbl"])))
        for x in locs_review
        if x in ex.index and pd.notna(ex.at[x, "lot_bbl"])
    }
    lots = _pluto_lots(cache, bbls)
    rows, shapes = [], {}
    for loc in locs_review:
        e = ex.loc[loc]
        doitt = str(tf.at[loc, "doitt_id"])
        geom = fp.loc[doitt].geometry
        foot = aa._rasterize([geom], water.shape)
        band = aa._rasterize([geom.buffer(aa.BAND_M).difference(geom)], water.shape)
        bbl = str(int(float(e["lot_bbl"]))) if pd.notna(e["lot_bbl"]) else ""
        lot = lots.get(bbl, {})
        row = {
            "LocNumber": loc,
            "occupancy": str(e["occupancy"]),
            "occupancy_source": str(e["occupancy_source"]),
            "route": str(e["route"]),
            "lot_bbl": bbl,
            "lot_footprints": int(e["lot_footprints"]) if pd.notna(e["lot_footprints"]) else None,
            "pluto_address": lot.get("address"),
            "pluto_bldgclass": lot.get("bldgclass"),
            "pluto_landuse": lot.get("landuse"),
            "pluto_yearbuilt": int(float(lot["yearbuilt"])) if lot.get("yearbuilt") else None,
            "pluto_numbldgs": int(float(lot["numbldgs"])) if lot.get("numbldgs") else None,
            "pluto_numfloors": float(lot["numfloors"]) if lot.get("numfloors") else None,
            "pluto_bldgarea_ft2": float(lot["bldgarea"]) if lot.get("bldgarea") else None,
            "pluto_lotarea_ft2": float(lot["lotarea"]) if lot.get("lotarea") else None,
            "footprint_area_m2": round(float(geom.area), 1),
            "footprint_height_roof_ft": float(fp.at[doitt, "height_roof"])
            if pd.notna(fp.at[doitt, "height_roof"])
            else None,
            "footprint_construction_year": fp.at[doitt, "construction_year"],
            "storeys": float(e["storeys"]),
            "storeys_source": str(e["storeys_source"]),
            "basement": str(e["basement"]),
            "ffh_m": float(e["ffh_m"]),
            "value_usd": float(e["value_mid_usd_2026"]),
            "value_source": str(e["value_source"]),
            "value_substitute": bool(e["value_substitute"]),
            "footprint_share_on_water_cells": round(float(water[foot].mean()), 4)
            if foot.any()
            else None,
            "band_share_on_water_cells": round(float(water[band].mean()), 4)
            if band.any()
            else None,
            "distance_to_water_m": round(float(dist[foot].min()), 1) if foot.any() else None,
            "band_ground_median_m": float(tf.at[loc, "band_ground_median_d5_m"]),
            "band_ground_lowest_m": float(tf.at[loc, "band_ground_lowest_d5_m"]),
            "wetting_level_m": float(tf.at[loc, "wetting_level_m"])
            if pd.notna(tf.at[loc, "wetting_level_m"])
            else None,
            "wetting_level_deepest_d5_m": float(tf.at[loc, "wetting_level_deepest_d5_m"])
            if pd.notna(tf.at[loc, "wetting_level_deepest_d5_m"])
            else None,
            **{f"eal_{s}_usd": eal_by_src[s].get(loc, 0.0) for s in eal_by_src},
            **{f"years_wet_{s}": years_by_src[s].get(loc, 0) for s in years_by_src},
        }
        row["reading"] = br.reading(row)
        row["flags"] = br.flags(row, two_year_level_m=two_year_level_m)
        rows.append(row)
        shapes[loc] = geom
    return rows, shapes, (water, ground)


# --- main ----------------------------------------------------------------------------------------


def main() -> int:  # noqa: C901, PLR0915
    from flood_lab.checks import c6_loss
    from flood_lab.coastal.hazard import hazard_band
    from flood_lab.curves import hazus
    from flood_lab.risk import crc_adapter
    from flood_lab.risk import event_loss as el

    before = c6_loss.digest()
    cache = paths.CACHE

    # --- buildings and C9's transfer functions ---
    exposures = el.read_exposures()
    blds_exposures = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
    # decision D10: per-building overrides from primary sources, applied after the exposures
    blds, overrides_applied = bo.load(blds_exposures)
    overrides = bo.summary(overrides_applied)
    override_text = bo.per_building(overrides_applied)
    table = pd.read_csv(TRANSFER, dtype={"doitt_id": str}, low_memory=False)
    ladder_all = cb.load(TRANSFER)
    row_of = {loc: i for i, loc in enumerate(ladder_all.ids)}
    n = len(blds)
    locs = blds["LocNumber"].tolist()
    pos = np.array([row_of.get(x, -1) for x in locs])
    have = pos >= 0
    read_all = ladder_all.read()
    read = have & np.array([bool(read_all[p]) if p >= 0 else False for p in pos])
    wl_all = ladder_all.wetting_levels()
    wl = np.array([wl_all[p] if p >= 0 else np.nan for p in pos])
    mono_all = ladder_all.monotone()
    rungs = [float(p) for p in ladder_all.peaks]

    # --- curves ---
    lut_a = hazus.read_assignment(cache / LUT_A)
    lut_v = hazus.read_assignment(cache / LUT_V)
    lut_r = hazus.read_assignment(cache / LUT_R)
    fast = hazus.read_library(cache / FAST_LIB)
    sphere = hazus.read_sphere_library(cache / SPHERE)
    yaml_curves = crc_adapter.load()

    rain_ids = blds["curve_id"].tolist()
    riverine_again, _ = bl.coastal_assignment(
        blds_exposures.assign(curve_id=[""] * n), lut_r, label=bl.TABLE_RIVERINE
    )
    riverine_differ = int(sum(a != b for a, b in zip(riverine_again, rain_ids, strict=True)))
    coast_ids, coast_table = bl.coastal_assignment(blds, lut_a)
    v_ids, v_table = bl.coastal_assignment(blds, lut_v, label=bl.TABLE_COASTAL_V)

    named_a = sorted({bl.curve_id(i) for i in lut_a["DDF_ID"].dropna()})
    named_v = sorted({bl.curve_id(i) for i in lut_v["DDF_ID"].dropna()})
    missing = [c for c in named_a if int(c.rsplit("_", 1)[1]) not in sphere]
    missing_v = [c for c in named_v if int(c.rsplit("_", 1)[1]) not in sphere]
    in_fast = [c for c in named_a + named_v if int(c.rsplit("_", 1)[1]) in fast]
    library_differ = sorted(
        {
            c
            for c in in_fast
            if int(c.rsplit("_", 1)[1]) in sphere
            and (
                sphere[int(c.rsplit("_", 1)[1])].depth_ft,
                sphere[int(c.rsplit("_", 1)[1])].percent,
            )
            != (fast[int(c.rsplit("_", 1)[1])].depth_ft, fast[int(c.rsplit("_", 1)[1])].percent)
        }
    )
    lut_differ = hazus.lut_library_mismatches(lut_a, fast) + hazus.lut_library_mismatches(
        lut_v, fast
    )
    if missing:
        raise SystemExit(f"c10 stop (plan C10): coastal functions missing from SPHERE: {missing}")
    points = bl.curve_points(rain_ids + coast_ids + v_ids, yaml_curves, sphere)
    yaml_have = {c["id"]: c["points"] for c in yaml_curves["building_curves"]}
    rebuilt = bl.sphere_points(sorted(set(yaml_have) & set(points)), sphere)
    yaml_differ = sorted(
        c for c, p in rebuilt.items() if not np.allclose(p, yaml_have[c], rtol=0, atol=1e-12)
    )
    new_curves = sorted(set(coast_ids) - set(yaml_have) - {""})

    # --- who is in the sums ---
    value = blds["value_mid_usd_2026"].to_numpy(float)
    ffh = blds["ffh_m"].to_numpy(float)
    flags = blds["basement"].to_numpy(dtype=object)
    reason = [""] * n
    for j in range(n):
        if not have[j]:
            reason[j] = el.NOT_IN_HAZARD
        elif not read[j]:
            reason[j] = el.NOT_READ
        else:
            reason[j] = bl.failure_reason(
                mono_all[pos[j]], wl[j], coast_ids[j], ffh[j], flags[j], points, cb.DRY_M
            )
    reason_arr = np.array(reason, dtype=object)
    in_sums = (reason_arr == "") & np.array([bool(c) for c in coast_ids]) & np.isfinite(value)
    wet_any = np.isfinite(wl)
    left = {
        r: {
            "buildings": int((reason_arr == r).sum()),
            "value_usd": float(np.nansum(value[reason_arr == r])),
        }
        for r in (el.NOT_IN_HAZARD, el.NOT_READ, el.NO_CURVE, el.BD_FAILED)
    }
    no_curve_dry = int((~in_sums & (reason_arr == "")).sum())
    rain_b = pd.read_csv(RAIN_BUILDINGS, dtype={"failure": str, "curve_id": str}, low_memory=False)
    rain_b["failure"] = rain_b["failure"].fillna("")
    rain_b["curve_id"] = rain_b["curve_id"].fillna("")
    rain_sums = set(
        rain_b.loc[
            (rain_b["failure"] == "")
            & (rain_b["curve_id"] != "")
            & np.isfinite(rain_b["value_mid_usd_2026"]),
            "LocNumber",
        ]
    )
    idx = {loc: j for j, loc in enumerate(locs)}
    unexplained = sorted(
        loc for loc in rain_sums if not in_sums[idx[loc]] and reason[idx[loc]] == ""
    )
    rain_to_left = {
        r: int(sum(1 for loc in rain_sums if reason[idx[loc]] == r))
        for r in left
        if any(reason[idx[loc]] == r for loc in rain_sums)
    }

    # value with no curve
    no_curve = np.array([not c for c in coast_ids])
    finite_v = np.isfinite(value)
    share_no_curve_all = float(value[no_curve & finite_v].sum() / value[finite_v].sum())
    wet_v = wet_any & finite_v
    share_no_curve_wet = float(value[no_curve & wet_v].sum() / value[wet_v].sum())

    # --- the buildings with a loss ---
    sel = in_sums & wet_any
    sel_idx = np.nonzero(sel)[0]
    lad = cb.BuildingLadder.from_rungs(
        ladder_all.peaks, ladder_all.depths[pos[sel_idx]], [locs[j] for j in sel_idx]
    )

    def bset(ids):
        return bl.Buildings.of(
            lad,
            ffh_m=ffh[sel_idx],
            basement=flags[sel_idx],
            curve_ids=[ids[j] for j in sel_idx],
            value=value[sel_idx],
        )

    b = bset(coast_ids)
    wl_b = lad.wetting_levels()
    ladder_dp_all = cb.load(TRANSFER, prefix=cb.PREFIX_DEEPEST)
    wl_dp_all = ladder_dp_all.wetting_levels()
    row_dp = {loc: i for i, loc in enumerate(ladder_dp_all.ids)}
    wl_dp = np.array([wl_dp_all[row_dp[x]] if x in row_dp else np.nan for x in locs])
    b_rain_curves = bset(rain_ids)
    b_v = bset(v_ids)
    is_coastal_curve = np.array([coast_table[j] == bl.TABLE_COASTAL for j in sel_idx])
    is_res = np.array([str(blds["occupancy"].iat[j]).startswith("RES") for j in sel_idx])

    # --- years ---
    band = hazard_band()
    curves, gauge_used = bl.building_curves(band)
    record_info = gauge_used.pop("record")
    fs = bl.foreshore_level(band)
    u, perm = bl.draws()
    rain_ids_y, rain_runs_y = rain_year_ids()
    if len(rain_ids_y) != bl.YEARS:
        raise ValueError(f"{len(rain_ids_y)} rain years, not {bl.YEARS}")
    top = lad.top_m
    low_rung = lad.wet_at_lowest()
    rows, per_source, eal_b, crc_check, levels_check = [], {}, {}, {}, {}
    ratios = {}
    years_wet_b = {}
    for src in SOURCES:
        cv = curves[src]
        yt = bl.year_table(b, cv, points, u)
        lv = yt["levels"]
        loss_m = yt["loss"]
        ratios[src] = yt["ratio"]
        total = loss_m.sum(axis=0)
        eal = float(total.mean())
        eal_b[src] = loss_m.mean(axis=1)
        years_wet_b[src] = bl.years_wet(b.depths(lv["level"]))
        often = years_wet_b[src] > bl.YEARS / 2
        above = lv["level"] > top + 1e-9
        beyond, below = lv["beyond_end"], lv["below_start"]
        lc = loss_m[is_coastal_curve].sum(axis=0)
        wet_n = (b.depths(lv["level"]) > 0).sum(axis=0)
        for i in range(bl.YEARS):
            held = []
            if beyond[i]:
                held.append("beyond the curve's end: held at its last level")
            if below[i]:
                held.append("before the curve's first return period: held at its first level")
            if above[i]:
                held.append(f"above the top rung ({top:g} m): depths held at the top rung")
            rows.append(
                {
                    "year": i + 1,
                    "hazard_source": src,
                    "u": u[i],
                    "return_period_y": lv["return_period_y"][i],
                    "level_m": lv["level"][i],
                    "held": "; ".join(held),
                    "buildings_wet": int(wet_n[i]),
                    "loss_usd": total[i],
                    "loss_coastal_a_curves_usd": lc[i],
                    "loss_riverine_curves_usd": total[i] - lc[i],
                    "rain_year_id": rain_ids_y[perm[i]],
                    "rain_event_id": rain_runs_y[perm[i]],
                }
            )
        crc = bl.crc_eal(b, cv, points, cap_y=band.cap_y)
        crc_total = float(crc["eal"].sum())
        se = loss.stratified_se(total)
        at_t = {}
        for t in REPORT_Y:
            if t <= cv.return_period_y[-1]:
                z = float(cv.level(t))
                at_t[str(t)] = {
                    "level_m": z,
                    "held_at_top_rung": bool(z > top + 1e-9),
                    "loss_usd": float(b.losses([z], points).sum()),
                }
            else:
                at_t[str(t)] = {"level_m": None, "loss_usd": None, "note": "beyond the curve"}
        per_source[src] = {
            "curve": cv.name,
            "curve_end_y": float(cv.return_period_y[-1]),
            "eal_usd": eal,
            "eal_se_stratified_usd": se,
            "eal_coastal_a_curves_usd": float(lc.mean()),
            "eal_riverine_curves_usd": float(eal - lc.mean()),
            "eal_crc_integration_usd": crc_total,
            "crc_relative_difference": (eal - crc_total) / crc_total if crc_total else None,
            "crc_flagged_buildings": crc["flagged"],
            "crc_wetting_level_at_curve_start_buildings": crc["floored"],
            "years_beyond_curve_end": int(beyond.sum()),
            "share_of_eal_from_years_beyond_curve_end": float(total[beyond].sum() / total.sum())
            if total.sum()
            else 0.0,
            "years_before_curve_start": int(below.sum()),
            "share_of_eal_from_years_before_curve_start": float(total[below].sum() / total.sum())
            if total.sum()
            else 0.0,
            "years_above_top_rung": int(above.sum()),
            "eal_from_years_above_top_rung_usd": float(total[above].sum() / bl.YEARS),
            "share_of_eal_from_years_above_top_rung": float(total[above].sum() / total.sum())
            if total.sum()
            else 0.0,
            "years_with_loss": int((total > 0).sum()),
            "buildings_wet_in_more_than_half_the_years": int(often.sum()),
            "share_of_eal_from_buildings_wet_in_more_than_half_the_years": float(
                eal_b[src][often].sum() / eal
            )
            if eal
            else 0.0,
            "buildings_wet_in_at_least_one_year": int((years_wet_b[src] > 0).sum()),
            "buildings_wet_below_lowest_rung": int(low_rung.sum()),
            "share_of_eal_from_buildings_wet_below_lowest_rung": float(
                eal_b[src][low_rung].sum() / eal
            )
            if eal
            else 0.0,
            "one_in_t_usd": {str(t): bl.one_in(total, t) for t in REPORT_Y},
            "loss_at_t_year_level": at_t,
            "eal_with_rain_curves_usd": float(
                bl.year_table(b_rain_curves, cv, points, u)["loss"].sum(axis=0).mean()
            ),
            "res_eal_a_zone_usd": float(loss_m[is_res].sum(axis=0).mean()),
            "res_eal_v_zone_usd": float(
                bl.year_table(b_v, cv, points, u)["loss"][is_res].sum(axis=0).mean()
            ),
            "salt": {
                f"{f:g}": float((bl.salt(yt["ratio"], f) * b.value[:, None]).sum(axis=0).mean())
                for f in bl.SALT_FACTORS
            },
        }
        crc_check[src] = per_source[src]["crc_relative_difference"]
        levels_check[src] = {
            str(t): {
                "drawn_m": bl.empirical_level(lv["level"], t),
                "curve_m": float(cv.level(t)) if t <= cv.return_period_y[-1] else None,
            }
            for t in (1.01, 2, 5, *CHECK_Y)
            if t >= cv.return_period_y[0]
        }
        per_source[src]["_total"] = total

    # --- the drawn levels against the CHS 95% limit ---
    gaps, half = [], []
    for t in CHECK_Y:  # the plan's check, on the central (CHS mean) curve
        c = levels_check["central"][str(t)]
        h = float(band.high.level(t)) - c["curve_m"]
        half.append(h)
        gaps.append(abs(c["drawn_m"] - c["curve_m"]))
        levels_check["central"][str(t)]["cl95_m"] = float(band.high.level(t))
    worst = max(gaps)
    inside = all(g <= h for g, h in zip(gaps, half, strict=True))
    other_gaps = {
        s: max(
            abs(levels_check[s][str(t)]["drawn_m"] - levels_check[s][str(t)]["curve_m"])
            for t in CHECK_Y
            if levels_check[s][str(t)]["curve_m"]
        )
        for s in SOURCES
    }

    # --- the gauge record alone (D9): tabulation against the fit, and the probe's convention ---
    from flood_lab.coastal import parametric as pm

    gev = pm.GevFit(
        record_info["gev"]["scipy_c"],
        record_info["gev"]["loc_m"],
        record_info["gev"]["scale_m"],
        record_info["gev"]["n"],
    )
    rec_cv = curves[bl.RECORD_SOURCE]
    t_drawn = 1.0 / (1.0 - np.asarray(u, float))
    t_in = np.clip(t_drawn, rec_cv.return_period_y[0], rec_cv.return_period_y[-1])
    probe_levels = np.asarray(gev.level(np.clip(t_drawn, PROBE_CLIP_Y[0], PROBE_CLIP_Y[1])), float)
    record_detail = {
        **record_info,
        "label": LABELS[bl.RECORD_SOURCE],
        "range": f"{rec_cv.return_period_y[0]:g} to {rec_cv.return_period_y[-1]:,.0f} years: the "
        "first return period of the gauge-based sources (NOAA's first exceedance point, as the low "
        "source and 'central, gauge below 10 years'), the last of the central curve (the band's "
        "cap); a year more frequent than the first is held at the first level, one rarer than "
        "the last at the last level, as for every source (year_levels)",
        "years_before_first_return_period": int((t_drawn < rec_cv.return_period_y[0]).sum()),
        "years_beyond_last_return_period": int((t_drawn > rec_cv.return_period_y[-1]).sum()),
        "tabulation_largest_gap_at_drawn_years_m": float(
            np.max(np.abs(rec_cv.level(t_in) - np.asarray(gev.level(t_in), float)))
        ),
        "levels_m": {str(t): float(gev.level(t)) for t in (1.01, 2, 5, 10, 25, 100, 500, 1000)},
        "probe_convention": {
            "clip_y": list(PROBE_CLIP_Y),
            "eal_usd": float(b.losses(probe_levels, points).sum(axis=0).mean()),
            "note": "the read-only probe tools/probes/c10_navy_yard_lot.py read the fit itself "
            f"with return periods clipped to {PROBE_CLIP_Y[0]:g} to {PROBE_CLIP_Y[1]:,.0f} years; "
            "recomputed here as a sanity check only. The difference to C10's figure comes from "
            "the drawn years rarer than C10's last return period (held at the 1,000-year level "
            "here, read up to 10,000 years by the probe) and from the tabulation",
        },
    }

    # --- monotone and zero below the wetting level, on a level grid ---
    grid = np.round(np.arange(0.0, top + 1.0 + 1e-9, LEVEL_STEP_M), 4)
    lg = b.losses(grid, points)
    falls = int((np.diff(lg, axis=1) < -FALL_TOL_USD).any(axis=1).sum())
    below_wl = grid[None, :] < wl_b[:, None]
    nonzero_below = int(((lg > 0) & below_wl).any(axis=1).sum())
    again = bl.year_table(b, curves[bl.GAUGE_SOURCE], points, u)["loss"]
    first = bl.year_table(b, curves[bl.GAUGE_SOURCE], points, u)["loss"]
    repro = int((again != first).any(axis=1).sum())

    # --- Sandy ---
    sandy_rows = pos[in_sums]
    sandy_depth = table["sandy_replay_m"].to_numpy(float)[sandy_rows]
    motf_depth = table["motf_sandy_m"].to_numpy(float)[sandy_rows]
    b_all = bl.Buildings(
        lad,  # ladder unused by ratios_at
        ffh[in_sums],
        flags[in_sums],
        [coast_ids[j] for j in np.nonzero(in_sums)[0]],
        value[in_sums],
    )

    def event(depth):
        d = np.where(np.isfinite(depth) & (depth >= cb.DRY_M), depth, 0.0)
        r = b_all.ratios_at(d[:, None], points)[:, 0]
        failed = np.isnan(r)
        compared = np.isfinite(depth)
        return {
            "loss_usd": float(np.nansum(r * b_all.value)),
            "buildings_wet": int((d > 0).sum()),
            "buildings_failed_bd_rule": int(failed.sum()),
            "value_failed_bd_rule_usd": float(b_all.value[failed].sum()),
            "buildings_without_a_depth": int((~compared).sum()),
        }

    sandy = {
        "replay": event(sandy_depth),
        "replay_deepest_d5": event(table["sandy_replay_deepest_d5_m"].to_numpy(float)[sandy_rows]),
        "replay_rule_d1": event(table["sandy_replay_rule_d1_m"].to_numpy(float)[sandy_rows]),
        "motf": event(motf_depth),
        "replay_salt": {},
        "note": "replay and MOTF depths at the buildings by D7 (C9: level less the band's median "
        "ground); replay_deepest_d5 by the deepest pixel with the foreshore cut and "
        "replay_rule_d1 by rule D-1 "
        "alone, for comparison",
    }
    d_s = np.where(np.isfinite(sandy_depth) & (sandy_depth >= cb.DRY_M), sandy_depth, 0.0)
    r_s = b_all.ratios_at(d_s[:, None], points)[:, 0]
    for f in bl.SALT_FACTORS:
        sandy["replay_salt"][f"{f:g}"] = float(np.nansum(bl.salt(r_s, f) * b_all.value))
    sandy["public_figure"] = (
        "none: no public loss figure for the district's buildings in Sandy is held in the facts "
        "files (src/flood_lab/facts, src/flood_lab/coastal/data); none was fetched "
        "(plan C10 step 8)"
    )

    # --- top contributors (the central readings, D6 and D9) ---
    occ_all = blds["occupancy"].fillna("").astype(str).to_numpy()
    contributors, top_tables = {}, {}
    for src in CENTRAL:
        ec = eal_b[src]
        full = np.zeros(int(in_sums.sum()))
        order_in = {j: k for k, j in enumerate(np.nonzero(in_sums)[0])}
        for k, j in enumerate(sel_idx):
            full[order_in[j]] = ec[k]
        contributors[src] = {
            "of_buildings_in_sums": {
                "top_1pct": bl.top_share(full, 0.01),
                "top_10pct": bl.top_share(full, 0.10),
            },
            "of_buildings_with_loss": {
                "top_1pct": bl.top_share(ec[ec > 0], 0.01),
                "top_10pct": bl.top_share(ec[ec > 0], 0.10),
            },
        }
        total_src = float(ec.sum())
        top_tables[src] = [
            {
                "LocNumber": locs[sel_idx[k]],
                "occupancy": occ_all[sel_idx[k]],
                "wetting_level_m": round(float(wl_b[k]), 3),
                "wetting_level_deepest_d5_m": round(float(wl_dp[sel_idx[k]]), 3)
                if np.isfinite(wl_dp[sel_idx[k]])
                else None,
                "value_usd": float(value[sel_idx[k]]),
                "eal_usd": float(ec[k]),
                "share_of_eal": float(ec[k] / total_src) if total_src else 0.0,
                "years_wet": int(years_wet_b[src][k]),
                "curve_id": b.curve_ids[k],
                "ffh_m": float(ffh[sel_idx[k]]),
                "basement": str(flags[sel_idx[k]]),
            }
            for k in np.argsort(-ec, kind="stable")[:TOP_N]
            if ec[k] > 0
        ]

    # --- the depth rule: D7 (headline) against the deepest pixel (D5) and rule D-1 ---
    def by_rule(lad_all: cb.BuildingLadder) -> dict[str, Any]:
        """District loss per source with another depth rule, the same curves, years and BD
        rules; buildings in the sums by the same tests as the headline."""
        row = {loc: i for i, loc in enumerate(lad_all.ids)}
        p = np.array([row.get(x, -1) for x in locs])
        rd, wlv_all, mono = lad_all.read(), lad_all.wetting_levels(), lad_all.monotone()
        keep = [
            j
            for j in range(n)
            if p[j] >= 0
            and rd[p[j]]
            and np.isfinite(wlv_all[p[j]])
            and coast_ids[j]
            and np.isfinite(value[j])
            and not bl.failure_reason(
                mono[p[j]], wlv_all[p[j]], coast_ids[j], ffh[j], flags[j], points, cb.DRY_M
            )
        ]
        idx = np.array(keep, dtype=int)
        lv_ = cb.BuildingLadder.from_rungs(
            lad_all.peaks, lad_all.depths[p[idx]], [locs[j] for j in idx], onset=lad_all.onset
        )
        bv = bl.Buildings.of(
            lv_,
            ffh_m=ffh[idx],
            basement=flags[idx],
            curve_ids=[coast_ids[j] for j in idx],
            value=value[idx],
        )
        wlv = lv_.wetting_levels()
        out: dict[str, Any] = {
            "buildings_with_a_loss_on_some_rung": int(idx.size),
            "wet_at_lowest_rung": int(lv_.wet_at_lowest().sum()),
            "wetting_level_below_foreshore": int((wlv < fs["level_m"]).sum()),
            "by_source": {},
        }
        for src in SOURCES:
            e = bl.year_table(bv, curves[src], points, u)["loss"].mean(axis=1)
            tot = float(e.sum())
            out["by_source"][src] = {
                "eal_usd": tot,
                "worst": [
                    {
                        "LocNumber": locs[idx[k]],
                        "wetting_level_m": round(float(wlv[k]), 3),
                        "eal_usd": float(e[k]),
                        "share_of_eal": float(e[k] / tot) if tot else 0.0,
                    }
                    for k in np.argsort(-e, kind="stable")[:WORST_N]
                ],
            }
        return out

    rule_d1 = by_rule(cb.load(TRANSFER, prefix=cb.PREFIX_D1))
    rule_dp = by_rule(ladder_dp_all)
    rule_lin = by_rule(cb.load(TRANSFER, onset="linear"))
    rule_d7 = by_rule(ladder_all)
    d7_same = all(
        math.isclose(rule_d7["by_source"][s]["eal_usd"], per_source[s]["eal_usd"], rel_tol=1e-9)
        for s in SOURCES
    )
    if not d7_same:
        raise ValueError("by_rule does not reproduce the headline on D7's own ladder")
    depth_rules = {
        "note": "district coastal building expected annual loss by depth rule: D7 (level less "
        "the wall band's median ground) is the rule; the deepest band pixel with the foreshore "
        "cut (D5, the rule before D7) and rule D-1 alone (the rain study's) are comparisons, on "
        "the same eleven rungs, curves and years",
        "d7": {s: per_source[s]["eal_usd"] for s in SOURCES},
        "deepest_d5": {s: rule_dp["by_source"][s]["eal_usd"] for s in SOURCES},
        "rule_d1": {s: rule_d1["by_source"][s]["eal_usd"] for s in SOURCES},
        "d7_linear_onset": {s: rule_lin["by_source"][s]["eal_usd"] for s in SOURCES},
        "linear_onset_note": "D7 with the plan's first onset rule (depth interpolated linearly "
        "from the last dry rung to the first wet one), before Q48's one-for-one onset",
        "steep_onset_buildings": int(lad.steep_onset().sum()),
        "buildings_with_a_loss_on_some_rung": {
            "d7": int(sel.sum()),
            "deepest_d5": rule_dp["buildings_with_a_loss_on_some_rung"],
            "rule_d1": rule_d1["buildings_with_a_loss_on_some_rung"],
        },
        "wet_at_lowest_rung": {
            "d7": int(low_rung.sum()),
            "deepest_d5": rule_dp["wet_at_lowest_rung"],
            "rule_d1": rule_d1["wet_at_lowest_rung"],
        },
        "worst": {
            "d7": {s: rule_d7["by_source"][s]["worst"] for s in SOURCES},
            "d7_linear_onset": {s: rule_lin["by_source"][s]["worst"] for s in SOURCES},
            "deepest_d5": {s: rule_dp["by_source"][s]["worst"] for s in SOURCES},
            "rule_d1": {s: rule_d1["by_source"][s]["worst"] for s in SOURCES},
        },
    }

    # --- the largest contributors and the old top three, read from the data ---
    review_locs = []
    for src in CENTRAL:
        for r in top_tables[src]:
            if r["LocNumber"] not in review_locs:
                review_locs.append(r["LocNumber"])
    review_locs += [x for x in OLD_TOP if x not in review_locs]
    sel_locs = [locs[j] for j in sel_idx]
    eal_by_src = {s: dict(zip(sel_locs, eal_b[s].tolist(), strict=True)) for s in CENTRAL}
    years_by_src = {
        s: dict(zip(sel_locs, years_wet_b[s].astype(int).tolist(), strict=True)) for s in CENTRAL
    }
    two_year = float(curves[bl.GAUGE_SOURCE].level(2.0))
    from flood_lab.risk import event_loss as el_

    review, review_shapes, review_masks = review_rows(
        review_locs,
        blds,
        table,
        el_.study_footprints(cache),
        cache,
        eal_by_src,
        years_by_src,
        two_year,
    )
    for r in review:
        r["in_top_ten_of"] = [
            s for s in CENTRAL if any(t["LocNumber"] == r["LocNumber"] for t in top_tables[s])
        ]
        r["old_top_three"] = r["LocNumber"] in OLD_TOP

    # --- sanity: wetting levels against the foreshore level ---
    below_fs = [locs[sel_idx[k]] for k in np.nonzero(wl_b < fs["level_m"])[0]]

    # --- curve changes ---
    changed = np.array([a != c for a, c in zip(rain_ids, coast_ids, strict=True)])
    occ = blds["occupancy"].fillna("").astype(str).to_numpy()
    ch = pd.DataFrame(
        {
            "occupancy": occ,
            "rain_curve_id": rain_ids,
            "coastal_curve_id": coast_ids,
            "value": value,
            "wet": wet_any,
            "changed": changed,
            "in_sums": in_sums,
        }
    )
    changes = (
        ch[ch["changed"]]
        .groupby(["occupancy", "rain_curve_id", "coastal_curve_id"], as_index=False)
        .agg(
            buildings=("value", "size"),
            value_usd=("value", "sum"),
            buildings_wet_on_some_rung=("wet", "sum"),
            value_wet_on_some_rung_usd=("value", lambda s: float(s[ch.loc[s.index, "wet"]].sum())),
        )
    )
    by_occ = (
        ch.groupby("occupancy", as_index=False)
        .agg(
            buildings=("value", "size"),
            changed=("changed", "sum"),
            value_usd=("value", "sum"),
            value_changed_usd=("value", lambda s: float(s[ch.loc[s.index, "changed"]].sum())),
        )
        .query("changed > 0")
    )
    change_summary = {
        "buildings": int(changed.sum()),
        "value_usd": float(np.nansum(value[changed])),
        "buildings_wet_on_some_rung": int((changed & wet_any).sum()),
        "value_wet_on_some_rung_usd": float(np.nansum(value[changed & wet_any])),
        "by_occupancy": {
            r.occupancy: {
                "buildings": int(r.changed),
                "of": int(r.buildings),
                "value_usd": float(r.value_changed_usd),
            }
            for r in by_occ.itertuples()
        },
        "new_curves_not_in_curves_yaml": new_curves,
    }

    # --- rain, for the side-by-side ---
    rain = rain_district()
    page = json.loads(RAIN_PAGE.read_text())["assets"]["buildings"]
    page_eal = float(page["mechanisms"]["eal_total_usd"])

    # --- write the tables ---
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    year_frame = pd.DataFrame(rows)
    write_text_atomic(YEAR_TABLE, _csv(year_frame, exact=("level_m",)))
    eal_frame = pd.DataFrame(
        {
            "LocNumber": locs,
            "occupancy": occ,
            "rain_curve_id": rain_ids,
            "coastal_curve_id": coast_ids,
            "coastal_curve_table": coast_table,
            "value_mid_usd_2026": value,
            "wetting_level_m": wl,
            "in_coastal_sums": in_sums,
            "left_out_reason": reason,
        }
    )
    for src in SOURCES:
        col = np.zeros(n)
        col[sel_idx] = eal_b[src]
        eal_frame[f"eal_{src}_usd"] = np.where(in_sums, col, np.nan)
    rain_eal = rain_b.set_index("LocNumber")["eal_event_table"]
    eal_frame["rain_eal_usd"] = [rain_eal.get(x, np.nan) for x in locs]
    eal_frame["overrides"] = [override_text.get(x, "") for x in locs]
    keep_rows = wet_any | (reason_arr != "") | eal_frame["overrides"].ne("").to_numpy()
    write_text_atomic(BUILDING_EAL, _csv(eal_frame[keep_rows]))
    write_text_atomic(CURVE_CHANGES, _csv(changes))

    # --- checks ---
    after_digest = None  # filled below
    rungs_used = len(rungs)
    worst_crc = max(abs(v) for v in crc_check.values() if v is not None)
    checks = [
        Check(
            "rungs used (count of 11)",
            "C9's transfer functions use all eleven rungs (nine of Scope A and the two of D2); "
            "with fewer, levels above the top rung run are held there and counted",
            True if rungs_used == ALL_RUNGS else None,
            rungs_used,
            ALL_RUNGS,
            unit="rungs",
            note=(
                f"unit: rungs; used {', '.join(f'{p:g}' for p in rungs)} m NAVD88. Not judged "
                "until `just flood-c9` has read the 6.0 and 6.5 m rungs; then `just flood-c10`"
                if rungs_used < ALL_RUNGS
                else f"unit: rungs; used {', '.join(f'{p:g}' for p in rungs)} m NAVD88"
            ),
        ),
        Check(
            "drawn return levels inside the CHS 95% limit",
            "the drawn years' T-year level (Hazen plotting position) on the central curve differs "
            "from the curve by less than the CHS 95% limit's distance from the mean at 10, 50, 100 "
            "and 500 years (plan C10)",
            inside,
            round(worst, 4),
            round(min(half), 4),
            unit="m",
            note=(
                "unit: m (largest gap; limit the smallest half-width, CHS 95% limit less mean); "
                "largest gap on each source: "
                + ", ".join(f"{s} {g:.4f} m" for s, g in other_gaps.items())
            ),
        ),
        Check(
            "table against CRC integration",
            "expected annual loss of the year table equals the sum over buildings of the "
            "expectation of each building's depth-frequency curve (cf.QuantileCurve, completed) "
            "through its curve, within 1% of the total, for each hazard source (plan C10)",
            worst_crc <= CRC_RTOL,
            round(worst_crc, 5),
            CRC_RTOL,
            proposed=True,
            unit="share of the total (USD per USD)",
            note="unit: share of the total; per source: "
            + ", ".join(f"{s} {v:+.5f}" for s, v in crc_check.items()),
        ),
        Check(
            "every building of the rain sums is in the coastal sums or a named group",
            "buildings in the rain study's sums that are neither in the coastal sums nor in a "
            "named 'left out' group (plan C10)",
            not unexplained,
            len(unexplained),
            0,
            unit="buildings",
            note=(
                f"unit: buildings; rain sums {len(rain_sums)}, coastal sums {int(in_sums.sum())}; "
                "rain-sum buildings left out of the coastal sums by reason: "
                f"{rain_to_left or 'none'}"
            ),
        ),
        Check(
            "no building in the sums wets below the foreshore level",
            "buildings in the coastal sums whose wetting level lies below the foreshore level "
            "(NOAA's 1.01-year level at The Battery at 2026 sea level; decisions D5 and D7)",
            not below_fs,
            len(below_fs),
            0,
            unit="buildings",
            note=(
                f"unit: buildings, of {len(lad.ids)} with a loss on some rung; foreshore level "
                f"{fs['level_m']:.3f} m NAVD88; by rule D-1 alone "
                f"{rule_d1['wetting_level_below_foreshore']}; deepest pixel with the cut "
                f"{rule_dp['wetting_level_below_foreshore']}; listed: {below_fs or 'none'}"
            ),
        ),
        Check(
            "coastal functions present in the curve library",
            "functions the coastal A table names that SPHERE's flBldgDmgFn.csv lacks (plan C10 "
            "stop)",
            not missing,
            len(missing),
            0,
            unit="functions",
            note=(
                f"unit: functions, of {len(named_a)} named; the coastal V table (step 7) lacks "
                f"{len(missing_v)} of {len(named_v)}"
            ),
        ),
        Check(
            "SPHERE and FEMA's library agree",
            "functions the coastal A and V tables name, present in both SPHERE's flBldgDmgFn.csv "
            "and FEMA's flBldgStructDmgFn.csv, whose 1 ft values differ; and table rows whose "
            "values differ from FEMA's library",
            not library_differ and not lut_differ,
            len(library_differ) + len(lut_differ),
            0,
            unit="functions or rows",
            note=f"unit: functions or rows; compared {len(set(in_fast))} functions",
        ),
        Check(
            "rain curves reproduced by FAST's riverine rule",
            "buildings whose curve_id in exposures.csv differs from FAST's riverine assignment "
            "re-run here (the rain study's rule C-2, which the coastal rule extends)",
            riverine_differ == 0,
            riverine_differ,
            0,
            unit="buildings",
            note=f"unit: buildings, of {n}; curves.yaml points equal SPHERE's for "
            f"{len(rebuilt) - len(yaml_differ)} of {len(rebuilt)} shared curves",
        ),
        Check(
            "value without a curve",
            "share of the replacement value of the district's buildings that has no structure "
            "curve (plan C10 stop above 5%)",
            share_no_curve_all <= NO_CURVE_STOP,
            round(share_no_curve_all, 5),
            NO_CURVE_STOP,
            unit="share of value",
            note=(
                "unit: share of value (all buildings with a value); judged on the district's "
                "value as decided on 1 Dec 2026 (coastal_questions.md Q36). Left out as "
                f"'{el.NO_CURVE}': {left[el.NO_CURVE]['buildings']} buildings, "
                f"{left[el.NO_CURVE]['value_usd'] / 1e6:,.1f} million USD"
            ),
        ),
        Check(
            "value without a curve among buildings the water reaches",
            "share of the replacement value of the buildings wet on some rung that has no "
            "structure curve, beside the plan's 5%",
            None,
            round(share_no_curve_wet, 5),
            NO_CURVE_STOP,
            proposed=True,
            unit="share of value",
            note=(
                "unit: share of value (buildings wet on some rung). Not judged: the plan's stop "
                "names the share of value, judged on the district's (check above; decided on 1 Dec "
                "2026, coastal_questions.md Q36); this narrower share is above 5% and is shown, "
                "not judged. The buildings are left out by the rain study's named reason, as "
                "rain does"
                if share_no_curve_wet > NO_CURVE_STOP
                else "unit: share of value (buildings wet on some rung). Not judged: the plan's "
                "stop is judged on the district's value (check above); shown for reference"
            ),
        ),
        Check(
            "loss does not fall as the level rises",
            f"buildings whose loss falls by more than {FALL_TOL_USD} USD between levels "
            f"{LEVEL_STEP_M} m apart from 0 m to the top rung + 1 m (plan C10 test)",
            falls == 0,
            falls,
            0,
            unit="buildings",
            note=f"unit: buildings, of {len(lad.ids)} with a loss",
        ),
        Check(
            "loss is 0 below the wetting level",
            "buildings with a loss at a level below their wetting level (plan C10 test)",
            nonzero_below == 0,
            nonzero_below,
            0,
            unit="buildings",
            note=f"unit: buildings; grid step {LEVEL_STEP_M} m",
        ),
        Check(
            "table reproducible",
            "the central year table computed twice is identical at every building and year",
            repro == 0,
            repro,
            0,
            unit="buildings",
            note="unit: buildings that differ",
        ),
        Check(
            "levels above the top rung (held, counted)",
            "drawn years whose level lies above the top rung run; their depths are held at the "
            "top rung (plan C9 step 4)",
            None,
            {s: per_source[s]["years_above_top_rung"] for s in SOURCES},
            0,
            unit="years of 1,000",
            note=(
                f"unit: years of 1,000. Not judged: a count, not a rule; levels above the top rung "
                f"({top:g} m) are held there; share of each source's expected annual loss from "
                "them: "
                + ", ".join(
                    f"{s} {per_source[s]['share_of_eal_from_years_above_top_rung']:.4f}"
                    for s in SOURCES
                )
                + ". On the top rungs the solver's water stands above the boundary peak in places "
                "(coastal_questions.md Q31, Q42, Q47); not corrected"
            ),
        ),
        Check(
            "rain building figure on the page equals the rain study's",
            "the page's rain building expected annual loss against site/flood/data/f6/"
            "metrics.json (rain results must not change)",
            abs(page_eal - rain["eal_usd"]) <= 0.1,
            round(abs(page_eal - rain["eal_usd"]), 4),
            0.1,
            unit="USD",
            note="unit: USD (the page rounds to 0.1 USD)",
        ),
    ]
    after = c6_loss.digest()
    changed_files = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    after_digest = len(after)
    checks.append(
        Check(
            "rain results on disk unchanged",
            "SHA-256 of every file under site/flood/data/f6, f7, f11 before and after this check "
            "(plan: rain results must not change)",
            not changed_files and bool(before),
            len(changed_files),
            0,
            unit="files changed",
            note=f"unit: files changed, of {after_digest}; changed: {changed_files or 'none'}",
        )
    )
    passed = Record(id="c10", stage="C10", title="", checks=checks).passed

    # --- numbers ---
    for src in SOURCES:
        per_source[src].pop("_total", None)
    totals = {
        s: np.array([r["loss_usd"] for r in rows if r["hazard_source"] == s]) for s in SOURCES
    }
    numbers = {
        "overrides": overrides,
        "rungs_used": rungs,
        "rungs_used_of": f"{rungs_used} of {ALL_RUNGS} rungs",
        "years": bl.YEARS,
        "seed": bl.SEED,
        "sampling": loss.SAMPLING,
        "buildings": {
            "in_exposures": n,
            "in_coastal_sums": int(in_sums.sum()),
            "with_a_loss_on_some_rung": int(sel.sum()),
            "value_in_coastal_sums_usd": float(value[in_sums].sum()),
            "left_out_by_reason": left,
            "no_curve_and_dry_on_every_rung": no_curve_dry,
            "rain_sums": len(rain_sums),
            "rain_sums_left_out_here_by_reason": rain_to_left,
        },
        "curves": {
            "coastal_a_table_occupancies": sorted(lut_a["Occupancy"].unique().tolist()),
            "coastal_v_table_occupancies": sorted(lut_v["Occupancy"].unique().tolist()),
            "riverine_table_occupancies": len(lut_r["Occupancy"].unique()),
            "functions_named_by_coastal_a": named_a,
            "missing_from_sphere": missing,
            "read_from_fema_library": [],
            "sphere_fema_differ": library_differ,
            "assigned_from": {
                t: int(sum(1 for x in coast_table if x == t))
                for t in (bl.TABLE_COASTAL, bl.TABLE_RIVERINE)
            },
            "changed_between_rain_and_coastal": change_summary,
            "share_of_value_without_curve": {
                "wet_on_some_rung": share_no_curve_wet,
                "all": share_no_curve_all,
            },
        },
        "central_range": {
            "sources": list(CENTRAL),
            "eal_usd": {s: per_source[s]["eal_usd"] for s in CENTRAL},
            "lowest": min(CENTRAL, key=lambda s: per_source[s]["eal_usd"]),
            "highest": max(CENTRAL, key=lambda s: per_source[s]["eal_usd"]),
            "sentence": range_sentence({s: per_source[s]["eal_usd"] for s in SOURCES}),
            "rule": "decision D9 (owner, 1 Dec 2026): the district's coastal figure for "
            "buildings is the range across the central readings, not one headline",
        },
        "hazard_sources": {
            "order": list(SOURCES),
            "labels": LABELS,
            "ordering_note": GAUGE_NOTE,
            "central_gauge_below_10_years": {
                "rule": "decision D6 (buildings only): NOAA's gauge exceedance levels at The "
                "Battery below 10 years (hazard_band().low_noaa_used, the low source's series) "
                "joined to the CHS mean from 10 years up, both read with the band's sea-level "
                "shift; hazard_band() itself is unchanged",
                "gauge_points_used": gauge_used,
                "shift_m": float(band.shift_m),
                "curve": curves[bl.GAUGE_SOURCE].describe(),
            },
            "gauge_record_alone": record_detail,
            "levels_m": {
                str(t): {
                    s: (None if not curves[s].covers_return_period(t) else curves[s].level(t))
                    for s in SOURCES
                }
                for t in (1.01, 2, 5, 8, 10, 100, 1000)
            },
        },
        "foreshore": {
            **fs,
            "buildings_in_sums_wetting_below": below_fs,
            "rule": "decision D5: band pixels with ground below this level are not read (C9)",
        },
        "by_source": per_source,
        "depth_rules": depth_rules,
        "drawn_levels": levels_check,
        "top_contributors": contributors,
        "top_ten": top_tables,
        "review_of_largest_contributors": {
            "note": "the ten largest contributors under D7 for each central source and the three "
            "largest before D7, read from the repository and cache only (exposures.csv, "
            "MapPLUTO lots, NYC footprints, C9's band ground and the water-from-the-start mask); "
            "nothing excluded; flags by flood_lab.coastal.building_review",
            "two_year_level_m": two_year,
            "buildings": review,
        },
        "sandy": sandy,
        "salt_water_sensitivity": {
            "label": SALT_LABEL,
            "rule": "coastal damage ratios divided by the factor, capped at 1 (requirements 12.7)",
            "eal_usd": {s: per_source[s]["salt"] for s in SOURCES},
        },
        "v_zone_comparison": {
            "label": "upper comparison for the residential share; not a result (plan C10 step 7)",
            "res_eal_usd": {
                s: {
                    "a_zone": per_source[s]["res_eal_a_zone_usd"],
                    "v_zone": per_source[s]["res_eal_v_zone_usd"],
                }
                for s in SOURCES
            },
        },
        "rain_side_by_side": {
            "rain_buildings_eal_usd": rain["eal_usd"],
            "rain_buildings_eal_from_year_table_usd": rain["eal_from_year_table_usd"],
            "rain_one_in_t_usd": rain["one_in_t_usd"],
            "rain_in_sums": rain["in_sums"],
            "coastal_eal_usd": {s: per_source[s]["eal_usd"] for s in SOURCES},
            "coastal_one_in_t_usd": {s: per_source[s]["one_in_t_usd"] for s in SOURCES},
            "coastal_over_rain_eal": {
                s: per_source[s]["eal_usd"] / rain["eal_usd"] for s in SOURCES
            }
            if rain["eal_usd"]
            else None,
            "note": "sanity comparison only; C11 adds the two year by year",
        },
        "monotone": {"buildings_falling": falls, "nonzero_below_wetting_level": nonzero_below},
    }
    figs = figures(
        totals, rain, eal_frame, in_sums, table, by_occ, curves, per_source, rungs, word(passed), fs
    )
    meta = {
        "disclaimer": DISCLAIMER,
        "generated_by": "python -m flood_lab.checks.c10_buildings_loss",
        "files": {
            YEAR_TABLE.name: {
                "rows": "one per synthetic year (1..1000) and hazard source (gauge_record: the "
                "gauge record alone (D9, buildings only); central_gauge: 'central, gauge below 10 "
                "years' (D6, buildings only); central, low, high)",
                "columns": {
                    "u": "the year's stratified uniform draw (C6's, seed 20261130)",
                    "return_period_y": "1 / (1 - u)",
                    "level_m": "annual-maximum still-water level used, m NAVD88 "
                    "(held as 'held' says); written at full precision (decision D8), so the "
                    "table's levels reproduce its losses",
                    "buildings_wet": "buildings with at least 0.05 m at the walls",
                    "loss_usd": "district coastal building loss, 2026 USD, buildings in the "
                    "coastal sums",
                    "loss_coastal_a_curves_usd": "part from buildings whose curve comes from "
                    "FAST's coastal A table",
                    "loss_riverine_curves_usd": "part from buildings that keep the riverine curve",
                    "rain_year_id": "the rain year this coastal year is paired with "
                    "(C6's permutation); "
                    "run id / repeat, as C6 expands the F4 catalogue",
                    "rain_event_id": "its run in site/flood/data/f6/annual_losses.csv (event_id)",
                },
            },
            BUILDING_EAL.name: {
                "rows": "buildings wet on some rung or left out; every other building in the "
                "coastal sums has coastal expected annual loss 0",
                "columns": "eal_<source>_usd: coastal expected annual loss of the 1,000 years; "
                "rain_eal_usd: the rain study's (f6/buildings.csv eal_event_table); overrides: "
                "the overrides applied to the building (decision D10; field, old and new value, "
                "source and URL), empty where none",
            },
            CURVE_CHANGES.name: {
                "rows": "occupancy x rain curve x coastal curve, for buildings whose curve changes",
            },
        },
        "transfer_functions": f"{rungs_used} of {ALL_RUNGS} rungs; depth at a building by "
        "decision D7 (still-water level at the building less its wall band's median ground)",
        "hazard_sources": GAUGE_NOTE,
    }
    write_json_atomic(METADATA, meta, indent=1, sort_keys=True)
    figs.append(review_figure(review, review_shapes, review_masks, word(passed)))

    notes = [
        "District figure (decision D9): "
        + range_sentence({s: per_source[s]["eal_usd"] for s in SOURCES})
        + " "
        + GAUGE_NOTE,
        f"Gauge record alone (decision D9): {record_detail['rule']}; GEV shape xi "
        f"{record_detail['gev']['xi']:.3f}, 10-year level {record_detail['levels_m']['10']:.2f} m, "
        f"100-year {record_detail['levels_m']['100']:.2f} m NAVD88. Range "
        f"{record_detail['range']}; {record_detail['years_before_first_return_period']} drawn "
        f"years lie before its first return period and "
        f"{record_detail['years_beyond_last_return_period']} beyond its last. Tabulated on "
        f"{record_detail['nodes']} nodes; largest gap to the fit at the drawn years "
        f"{record_detail['tabulation_largest_gap_at_drawn_years_m']:.1e} m. Sanity check: with "
        "the read-only probe's convention (return periods clipped to 1.01 to 10,000 years) the "
        f"district figure would be {record_detail['probe_convention']['eal_usd'] / 1e6:,.2f} "
        "million USD a year; " + record_detail["probe_convention"]["note"].split("; ", 1)[1] + ".",
        "Depth at a building (decision D7, owner, 1 Dec 2026) [P]: the still-water level at the "
        "building (highest peak level of the wet wall-band pixels) less the median ground of "
        "its wall band, floored at 0, over the rain route's readable band pixels with the "
        f"foreshore cut of D5 ({fs['level_m']:.3f} m NAVD88); defined in c9.json "
        "(numbers.depth_rule). This is not the rain study's rule (D-1, deepest band pixel): rain "
        "and coastal building depths are not the same measure, and the page must say so (C13). "
        "District expected annual loss by depth rule, per source (D7 / deepest pixel with the "
        "cut, D5 / rule D-1 alone), USD: "
        + "; ".join(
            f"{LABELS[s]} {depth_rules['d7'][s]:,.0f} / {depth_rules['deepest_d5'][s]:,.0f} / "
            f"{depth_rules['rule_d1'][s]:,.0f}"
            for s in SOURCES
        )
        + ". Onset (Q48): between the last dry and the first wet rung depth rises one for one "
        "with the level from the dry threshold to the first wet rung's depth; "
        f"{depth_rules['steep_onset_buildings']} buildings with a loss keep the linear rule there "
        "(one for one would wet the dry rung). With the plan's first, linear onset D7 gives, USD: "
        + "; ".join(f"{LABELS[s]} {depth_rules['d7_linear_onset'][s]:,.0f}" for s in SOURCES)
        + ".",
        "Hazard sources (decision D6): the band's three as C1 built them (hazard_band() "
        "unchanged; C5, C6 and the page do not move) and, for buildings only, 'central, gauge "
        "below 10 years': NOAA's gauge exceedance levels below 10 years (the low source's "
        "series, shifted to 2026 the same way) joined to the CHS mean from 10 years up. "
        + GAUGE_NOTE,
        "Coastal building loss per synthetic year (D3): one annual-maximum still-water level per "
        "year from C6's stratified draws (same seed, same pairing with the rain years), through "
        "each building's C9 transfer function, the rain study's dry threshold and BD rules, and "
        "its Hazus structure curve as FAST assigns it for coastal A zones (D4). Every building "
        "sees the same level in a year.",
        "Curves: FAST's coastal A table holds residential occupancies only (RES1 to RES6, read "
        "from the file); other occupancies keep their riverine curve, as the Hazus 7.0 Flood "
        "Technical Manual's notes to Tables 5-3 and 5-4 say (pages 5-7 to 5-9 of the copy in the "
        "cache). FAST's own switching code (hazpy UDF.py) is not in the cache and was not read. "
        f"Every function the coastal A table names is in SPHERE's library; {len(new_curves)} of "
        "them are not among the rain study's curves and are read from SPHERE as curves.build "
        "reads the others. The coastal A table gives RES1 of two or three storeys the riverine "
        "FIA functions (107 to 110, 112), RES1 one storey and split level without basement "
        "BCAR 658, RES1 one storey with basement the V-zone FIA function 114, RES3A/B of one or "
        "two storeys without basement BCAR 659/660, and RES3 to RES6 otherwise their riverine "
        "functions.",
        "Years rarer than a hazard curve's last return period are held at its last level (the "
        "low source ends at 500 years, the others at 1,000); the share of loss from them is "
        "printed. Years more "
        "frequent than its first return period are held at its first level, as built (an upper "
        "bound for those years; the low source, 'central, gauge below 10 years' and the gauge "
        "record alone start at 1.01 years); decided on 1 Dec 2026 (coastal_questions.md Q39).",
        f"Transfer functions from {rungs_used} of {ALL_RUNGS} rungs: a level above the top rung "
        f"({top:g} m) is held there. Years and loss affected, per source: "
        + "; ".join(
            f"{s} {per_source[s]['years_above_top_rung']} years, "
            f"{per_source[s]['share_of_eal_from_years_above_top_rung']:.1%} of its expected "
            "annual loss"
            for s in SOURCES
        )
        + ". On the top rung run the solver's water stands above the boundary peak in places "
        "(C9, coastal_questions.md Q31); top-rung depths carry that rise, not corrected.",
        "Buildings still wet at the lowest rung under D7 (C9's one-for-one rule below it, Q30): "
        f"{int(low_rung.sum())}; share of each source's expected annual loss from them: "
        + ", ".join(
            f"{LABELS[s]} {per_source[s]['share_of_eal_from_buildings_wet_below_lowest_rung']:.1%}"
            for s in SOURCES
        )
        + ". Buildings wet in more than half of the synthetic years, and their share: "
        + ", ".join(
            f"{LABELS[s]} {per_source[s]['buildings_wet_in_more_than_half_the_years']} "
            f"({per_source[s]['share_of_eal_from_buildings_wet_in_more_than_half_the_years']:.1%})"
            for s in SOURCES
        )
        + ".",
        f"Salt water, sensitivity only: coastal damage ratios divided by "
        f"{', '.join(f'{f:g}' for f in bl.SALT_FACTORS)}, capped at 1, {SALT_LABEL}.",
        "V-zone table (step 7): an upper comparison for the residential share, not a result.",
        "Sandy (step 8): loss by the same curves at the replay's wall depths and at FEMA's "
        "Sandy depth grid (MOTF) read the same way; no public loss figure for the district is "
        "held in the facts files and none was fetched.",
        "The solver's water stands above the boundary peak over part of the land on the top "
        "rungs (C9, Q31, Q42); depths there carry that rise. A stated limitation, not corrected.",
        "Rain and coastal are not added here (C11); the side-by-side table is a sanity "
        "comparison only.",
        f"Per-building overrides (decision D10): {overrides['sentence']} from "
        f"{overrides['file']}"
        + (
            ": "
            + "; ".join(
                f"{a['building_id']} {a['field']} {a['old_value']} -> {a['new_value']} "
                f"{a['unit']} ({a['source']})"
                for a in overrides_applied
            )
            if overrides_applied
            else "; no primary source for any building has been read yet"
        )
        + ". The rain study and exposures.csv are not touched.",
        "Still water only; waves excluded. Screening grade.",
        DISCLAIMER,
    ]
    params = [
        Parameter("synthetic years", bl.YEARS, "I", "C6's FR-8 years"),
        Parameter("seed", bl.SEED, "I", "requirements 6 item 9 (C6)"),
        Parameter("dry threshold, m", cb.DRY_M, "P"),
        Parameter("table against CRC tolerance, share", CRC_RTOL, "P"),
        Parameter("salt-water factors", list(bl.SALT_FACTORS), "P"),
        Parameter("value without curve stop, share", NO_CURVE_STOP, "I", "plan C10"),
        Parameter(
            "foreshore level, m NAVD88",
            round(fs["level_m"], 4),
            "P",
            "decision D5: NOAA 8518750 1.01-year level (hazard_band().low_noaa_used) + shift",
        ),
        Parameter(
            "gauge levels used below, years",
            bl.GAUGE_BELOW_Y,
            "P",
            "decision D6: 'central, gauge below 10 years' (buildings only)",
        ),
    ]
    inputs = [
        Input.of(TRANSFER, root=paths.ROOT),
        Input.of(el.EXPOSURES, root=paths.ROOT),
        Input.of(bo.OVERRIDES, root=paths.ROOT),
        Input.of(crc_adapter.CURVES, root=paths.ROOT),
        Input.of(RAIN_BUILDINGS, root=paths.ROOT),
        Input.of(RAIN_YEARS, root=paths.ROOT),
        Input.of(RAIN_METRICS, root=paths.ROOT),
    ] + [Input.of(cache / p, root=paths.ROOT) for p in (LUT_A, LUT_V, LUT_R, FAST_LIB, SPHERE)]
    rows_table = [
        [
            s,
            LABELS[s],
            per_source[s]["eal_usd"],
            depth_rules["d7_linear_onset"][s],
            depth_rules["deepest_d5"][s],
            depth_rules["rule_d1"][s],
            per_source[s]["eal_crc_integration_usd"],
            per_source[s]["share_of_eal_from_years_beyond_curve_end"],
            per_source[s]["share_of_eal_from_years_above_top_rung"],
            *[per_source[s]["one_in_t_usd"][str(t)] for t in REPORT_Y],
        ]
        for s in SOURCES
    ]
    Record(
        id="c10",
        stage="C10",
        title="Coastal damage curves and the coastal year-loss table for buildings",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables={
            "district": {
                "columns": [
                    "hazard_source",
                    "label",
                    "eal_usd",
                    "eal_d7_linear_onset_usd",
                    "eal_deepest_pixel_d5_usd",
                    "eal_rule_d1_alone_usd",
                    "eal_crc_usd",
                    "share_beyond_curve_end",
                    "share_above_top_rung",
                    *[f"one_in_{t}_usd" for t in REPORT_Y],
                ],
                "rows": rows_table,
            },
            "coastal_and_rain": {
                "columns": ["measure", "rain", *SOURCES],
                "rows": [
                    ["eal_usd", rain["eal_usd"], *[per_source[s]["eal_usd"] for s in SOURCES]],
                    *[
                        [
                            f"one_in_{t}_usd",
                            rain["one_in_t_usd"][str(t)],
                            *[per_source[s]["one_in_t_usd"][str(t)] for s in SOURCES],
                        ]
                        for t in REPORT_Y
                    ],
                    [
                        "sandy_replay_loss_usd",
                        None,
                        *[sandy["replay"]["loss_usd"] for _ in SOURCES],
                    ],
                ],
                "note": "sanity comparison only; the Sandy row is one event at the replay's "
                "depths, the same for every source",
            },
            "years_wet": {
                "columns": [
                    "hazard_source",
                    "buildings_wet_in_more_than_half_the_years",
                    "share_of_eal",
                    "buildings_wet_at_lowest_rung",
                    "share_of_eal_wet_at_lowest_rung",
                ],
                "rows": [
                    [
                        s,
                        per_source[s]["buildings_wet_in_more_than_half_the_years"],
                        per_source[s][
                            "share_of_eal_from_buildings_wet_in_more_than_half_the_years"
                        ],
                        per_source[s]["buildings_wet_below_lowest_rung"],
                        per_source[s]["share_of_eal_from_buildings_wet_below_lowest_rung"],
                    ]
                    for s in SOURCES
                ],
            },
            "review_of_largest_contributors": {
                "columns": [
                    "LocNumber",
                    "eal_gauge_record_usd",
                    "eal_central_gauge_usd",
                    "eal_central_usd",
                    "wetting_level_m",
                    "occupancy",
                    "value_usd",
                    "band_ground_median_m",
                    "distance_to_water_m",
                    "reading",
                    "flags",
                ],
                "rows": [
                    [
                        r["LocNumber"],
                        r.get(f"eal_{bl.RECORD_SOURCE}_usd"),
                        r.get(f"eal_{bl.GAUGE_SOURCE}_usd"),
                        r.get("eal_central_usd"),
                        r["wetting_level_m"],
                        r["occupancy"],
                        r["value_usd"],
                        r["band_ground_median_m"],
                        r["distance_to_water_m"],
                        r["reading"],
                        "; ".join(r["flags"]) or "none",
                    ]
                    for r in review
                ],
            },
            **{
                f"top_ten_{src}": {
                    "columns": list(top_tables[src][0]) if top_tables[src] else [],
                    "rows": [list(r.values()) for r in top_tables[src]],
                }
                for src in CENTRAL
            },
            "salt_water": {
                "columns": [
                    "hazard_source",
                    *[f"eal_ratio_div_{f:g}_usd" for f in bl.SALT_FACTORS],
                ],
                "rows": [
                    [s, *[per_source[s]["salt"][f"{f:g}"] for f in bl.SALT_FACTORS]]
                    for s in SOURCES
                ],
            },
        },
        checks=checks,
        figures=figs,
        notes=notes,
    ).write(paths.RECORDS)
    print(
        json.dumps(
            {
                "c10": word(passed),
                "eal": {s: round(per_source[s]["eal_usd"]) for s in SOURCES},
                "eal_deepest_d5": {s: round(v) for s, v in depth_rules["deepest_d5"].items()},
                "eal_linear_onset": {
                    s: round(v) for s, v in depth_rules["d7_linear_onset"].items()
                },
                "eal_rule_d1": {s: round(v) for s, v in depth_rules["rule_d1"].items()},
                "crc": crc_check,
                "falls": falls,
            }
        )
    )
    return 0


# --- figures -------------------------------------------------------------------------------------


def review_figure(rows, shapes, masks, verdict) -> str:
    """The reviewed footprints over the model terrain, water cells shaded, one panel each."""
    plt = _plt()
    from matplotlib import colors

    from flood_lab.domain import GRID

    water, ground = masks
    n = len(rows)
    cols = 5
    nrow = int(math.ceil(n / cols))
    fig, axes = plt.subplots(nrow, cols, figsize=(15, 3.6 * nrow + 1.4))
    axes = np.atleast_1d(axes).ravel()
    norm = colors.Normalize(vmin=0.0, vmax=6.0)
    w = REVIEW_WINDOW_M
    im = None
    for ax, r in zip(axes, rows, strict=False):
        geom = shapes[r["LocNumber"]]
        cx, cy = geom.centroid.x, geom.centroid.y
        x0, x1 = geom.bounds[0] - w, geom.bounds[2] + w
        y0, y1 = geom.bounds[1] - w, geom.bounds[3] + w
        half = max(x1 - x0, y1 - y0) / 2
        x0, x1, y0, y1 = cx - half, cx + half, cy - half, cy + half
        c0 = int(max(0, np.floor(x0 - GRID.west)))
        c1 = int(min(ground.shape[1], np.ceil(x1 - GRID.west)))
        r0 = int(max(0, np.floor(GRID.north - y1)))
        r1 = int(min(ground.shape[0], np.ceil(GRID.north - y0)))
        ext = (GRID.west + c0, GRID.west + c1, GRID.north - r1, GRID.north - r0)
        im = ax.imshow(ground[r0:r1, c0:c1], cmap="terrain", norm=norm, extent=ext)
        wat = np.where(water[r0:r1, c0:c1], 1.0, np.nan)
        ax.imshow(wat, cmap=colors.ListedColormap(["#1f5fbf"]), alpha=0.55, extent=ext)
        gs = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
        for g in gs:
            xs, ys = g.exterior.xy
            ax.plot(xs, ys, color="#c0392b", lw=1.4)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_xticks([])
        ax.set_yticks([])
        e = r.get(f"eal_{bl.GAUGE_SOURCE}_usd") or 0.0
        flag = f"{len(r['flags'])} flag(s)" if r["flags"] else "no flag"
        ax.set_title(
            f"{r['LocNumber']} {r['occupancy']}, lot class {r.get('pluto_bldgclass') or '?'}\n"
            f"${e / 1e6:,.2f} M a year ({bl.GAUGE_LABEL})\n"
            f"band median ground {r['band_ground_median_m']:.2f} m; {flag}",
            fontsize=7.5,
        )
    for ax in axes[n:]:
        ax.set_axis_off()
    if im is not None:
        bar = fig.colorbar(im, cax=fig.add_axes((0.93, 0.3, 0.012, 0.45)))
        bar.set_label("Model ground, m NAVD88", fontsize=8)
    fig.suptitle(
        "Largest coastal contributors under D7 and the old top three: footprints (red) over the "
        "model terrain; blue: cells holding water from the start",
        fontsize=10.5,
    )
    bottom = _footer(
        fig,
        [
            "Sources: F3 model terrain (USGS 3DEP 1 m lidar, CH-21 floor) and 5 m bed level (water "
            "from the start: zb below 0 m); NYC building footprints; MapPLUTO building class; "
            "losses from C10 ('central, gauge below 10 years'). Each panel spans the footprint "
            f"plus {REVIEW_WINDOW_M} m. Flags and readings: "
            "numbers.review_of_largest_contributors.",
            f"Verdict C10: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER,
        ],
    )
    fig.subplots_adjust(
        left=0.01, right=0.91, top=0.92, bottom=bottom + 0.01, hspace=0.42, wspace=0.12
    )
    return _save_fig(fig, "largest_contributors.png")


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _save_fig(fig, name: str) -> str:
    FIGURES.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=140, metadata={"Software": None}, facecolor="white")
    path = FIGURES / name
    part = path.with_name(path.name + ".part")
    part.write_bytes(buffer.getvalue())
    os.replace(part, path)
    _plt().close(fig)
    return str(path.relative_to(paths.ROOT))


def _footer(fig, lines: list[str], size: float = 6.5) -> float:
    import textwrap

    width = int(fig.get_figwidth() * 125 / size)
    wrapped = [w for line in lines for w in textwrap.wrap(line, width)]
    fig.text(0.01, 0.005, "\n".join(wrapped), fontsize=size, va="bottom")
    return 0.02 + len(wrapped) * size * 1.3 / 72 / fig.get_figheight()


def figures(  # noqa: C901, PLR0915
    totals, rain, eal_frame, in_sums, table, by_occ, curves, per_source, rungs, verdict, fs
):
    plt = _plt()
    from matplotlib import colors

    out = []
    rung_line = (
        f"Transfer functions from {len(rungs)} of {ALL_RUNGS} ladder rungs ({rungs[0]:g} to "
        f"{rungs[-1]:g} m); levels above the top rung are held there."
    )
    tail = f"Verdict C10: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER
    source = (
        "Sources: C9 transfer functions (SFINCS ladder; depth at a building = level less the "
        "wall band's median ground, D7); "
        "hazard_band() (CHS 13850 mean and 95% limit; FEMA preliminary K-49 with NOAA below 10 "
        "years) and, for buildings only, 'central, gauge below 10 years' (NOAA 8518750 below 10 "
        "years, CHS mean above; D6), shifted to 2026, and the gauge record alone (GEV on The "
        "Battery's annual maxima moved to 2026 along the gauge's own trend, C8's fit; D9); Hazus "
        "structure curves "
        "(SPHERE copy) as "
        "FAST assigns them for coastal A zones; replacement values of exposures.csv (2026 USD)."
    )

    # 1. exceedance curve
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    n = bl.YEARS
    for s in SOURCES:
        v = np.sort(totals[s])[::-1]
        t = n / np.arange(1, n + 1)
        pos = v > 0
        ax.plot(
            t[pos],
            v[pos] / 1e6,
            color=COLOURS[s],
            ls=STYLES[s],
            lw=1.4 if s in (bl.GAUGE_SOURCE, bl.RECORD_SOURCE) else 2,
            zorder=3 if s in (bl.GAUGE_SOURCE, bl.RECORD_SOURCE) else 2,
            label=f"coastal, {LABELS[s]} (expected annual loss "
            f"${per_source[s]['eal_usd'] / 1e6:,.2f} M)",
        )
    rv, rw = rain["values"], rain["weights"]
    order = np.argsort(-rv)
    cum = np.cumsum(rw[order])
    pos = rv[order] > 0
    ax.step(
        1.0 / cum[pos],
        rv[order][pos] / 1e6,
        where="post",
        color=COLOURS["rain"],
        ls=STYLES["rain"],
        lw=1.2,
        label=f"rain, F6 (for comparison; expected annual loss ${rain['eal_usd'] / 1e6:,.2f} M)",
    )
    ax.set_xscale("log")
    ax.set_xlabel("Return period, years (year of rank k of 1,000 synthetic years at 1,000 / k)")
    ax.set_ylabel("District building loss in the year, USD million (2026)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title("Coastal building loss of the district: exceedance by hazard source", fontsize=11)
    bottom = _footer(fig, [source, rung_line, GAUGE_NOTE, tail])
    fig.tight_layout(rect=(0, bottom, 1, 1))
    out.append(_save_fig(fig, "exceedance.png"))

    # 2. map of expected annual loss per building (central)
    from flood_lab.risk import event_loss as el

    footprints = el.study_footprints(paths.CACHE)
    fp = footprints.set_index("doitt_id")
    doitt = table.set_index("LocNumber")["doitt_id"].astype(str)
    frame = eal_frame.copy()
    frame["doitt_id"] = [doitt.get(x, "") for x in frame["LocNumber"]]
    frame = frame[frame["doitt_id"].isin(fp.index)]
    import geopandas as gpd

    geo = gpd.GeoDataFrame(frame, geometry=fp.loc[frame["doitt_id"]].geometry.values, crs=fp.crs)
    fig, axes = plt.subplots(1, len(CENTRAL), figsize=(7.5 * len(CENTRAL), 8.6))
    why = geo["left_out_reason"].fillna("")
    left = why.isin([el.NO_CURVE, el.BD_FAILED])
    unread = why == el.NOT_READ
    cols = [f"eal_{src}_usd" for src in CENTRAL]
    allpos = np.concatenate([geo[c].fillna(0).to_numpy() for c in cols])
    allpos = allpos[allpos > 0]
    lo = max(1.0, float(allpos.min())) if allpos.size else 1.0
    hi = float(allpos.max()) if allpos.size else 10.0
    norm = colors.LogNorm(vmin=lo, vmax=hi)
    for ax, src, col in zip(axes, CENTRAL, cols, strict=True):
        fp.plot(ax=ax, color="#e6e6e6", linewidth=0)
        pos = geo[col].fillna(0) > 0
        geo[pos].plot(ax=ax, column=col, cmap="Blues", norm=norm, linewidth=0)
        geo[left].plot(ax=ax, color="#c0392b", linewidth=0)
        geo[unread].plot(ax=ax, color="#555555", linewidth=0)
        ax.set_axis_off()
        ax.set_title(
            "\n".join(
                textwrap.wrap(
                    f"{LABELS[src]}: ${per_source[src]['eal_usd'] / 1e6:,.2f} M a year", 60
                )
            ),
            fontsize=10,
        )
    sm = plt.cm.ScalarMappable(cmap="Blues", norm=norm)
    bar = fig.colorbar(sm, cax=fig.add_axes((0.9, 0.3, 0.015, 0.5)))
    bar.set_label("Coastal expected annual loss, USD (log scale)")
    from matplotlib.patches import Patch

    axes[0].legend(
        handles=[
            Patch(
                color="#e6e6e6", label="no coastal loss (dry to the top rung, or not in the sums)"
            ),
            Patch(color="#c0392b", label="wet on some rung and left out (no curve or a BD rule)"),
            Patch(color="#555555", label="not read (no readable pixel in the wall band)"),
        ],
        loc="lower left",
        fontsize=8,
    )
    fig.suptitle(
        "Coastal expected annual loss of each building: the central readings side by side (the "
        "district figure is their range, D9)",
        fontsize=11,
    )
    bottom = _footer(fig, [source, rung_line, GAUGE_NOTE, tail])
    fig.subplots_adjust(left=0.01, right=0.89, top=0.9, bottom=bottom + 0.01, wspace=0.02)
    out.append(_save_fig(fig, "eal_map.png"))

    # 3. curve changes by occupancy
    if len(by_occ):
        occ = by_occ.sort_values("value_changed_usd")
        fig, ax = plt.subplots(figsize=(9, 0.5 * len(occ) + 2.6))
        y = np.arange(len(occ))
        ax.barh(y, occ["value_changed_usd"] / 1e6, color="#1f5fbf", height=0.6)
        for yi, r in zip(y, occ.itertuples(), strict=True):
            ax.text(
                r.value_changed_usd / 1e6,
                yi,
                f"  {int(r.changed):,} of {int(r.buildings):,} buildings",
                va="center",
                fontsize=8,
            )
        ax.set_yticks(y, occ["occupancy"])
        ax.set_xlabel("Replacement value whose curve changes, USD million (2026)")
        ax.set_xlim(0, float(occ["value_changed_usd"].max()) / 1e6 * 1.45)
        ax.grid(alpha=0.3, axis="x")
        ax.set_title(
            "Buildings whose curve changes between rain (riverine) and coastal A", fontsize=11
        )
        bottom = _footer(
            fig,
            [
                "FAST's default assignment with its coastal A table (Hazus 4.0 lookup tables, "
                "FAST commit 8e285a9) against its riverine table; only residential occupancies "
                "have coastal rows.",
                tail,
            ],
        )
        fig.tight_layout(rect=(0, bottom, 1, 1))
        out.append(_save_fig(fig, "curve_changes.png"))

    # 4. the five hazard sources at the frequent end, with the foreshore level
    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    ts = np.exp(np.linspace(np.log(1.0), np.log(1000.0), 400))
    for s in SOURCES:
        cv = curves[s]
        z = np.asarray(cv.level(ts), float)
        ax.plot(
            ts, z, color=COLOURS[s], ls=STYLES[s], lw=2 if s in CENTRAL else 1.3, label=LABELS[s]
        )
        if s == bl.GAUGE_SOURCE:
            pts = cv.return_period_y < bl.GAUGE_BELOW_Y
            ax.plot(
                cv.return_period_y[pts],
                cv.levels_shifted_m[pts],
                "o",
                ms=4,
                color=COLOURS[s],
                label="NOAA gauge exceedance levels, The Battery (2026 sea level)",
            )
    ax.axhline(fs["level_m"], color="#2e8b57", lw=1.0, ls="--")
    ax.text(
        1.02,
        fs["level_m"],
        f" foreshore level {fs['level_m']:.2f} m (D5)",
        va="bottom",
        fontsize=8,
        color="#2e8b57",
    )
    ax.axvline(bl.GAUGE_BELOW_Y, color="#999", lw=0.8, ls=":")
    ax.set_xscale("log")
    ax.set_xlim(1.0, 1000.0)
    ax.set_xlabel("Return period, years")
    ax.set_ylabel("Annual-maximum still-water level, m NAVD88 (2026 sea level)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title(
        "Hazard sources for buildings: the spread is gauge record against surge model",
        fontsize=11,
    )
    bottom = _footer(fig, [source, GAUGE_NOTE, tail])
    fig.tight_layout(rect=(0, bottom, 1, 1))
    out.append(_save_fig(fig, "hazard_sources.png"))
    return out


if __name__ == "__main__":
    raise SystemExit(main())
