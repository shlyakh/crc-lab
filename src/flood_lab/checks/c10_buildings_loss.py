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
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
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
SOURCES = ("low", "central", "high")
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
ALL_RUNGS = 11
SALT_LABEL = bl.SALT_LABEL
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
COLOURS = {"low": "#9ecae1", "central": "#1f5fbf", "high": "#08306b", "rain": "#777777"}
STYLES = {"low": ":", "central": "-", "high": "--", "rain": "-."}


def word(v: bool | None) -> str:
    return "not judged" if v is None else ("pass" if v else "fail")


def _f(v: float | None, d: int = 6) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    return f"{float(v):.{d}g}" if isinstance(v, float) else str(v)


def _csv(frame: pd.DataFrame) -> str:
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
    blds = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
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
        blds.assign(curve_id=[""] * n), lut_r, label=bl.TABLE_RIVERINE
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
    b_rain_curves = bset(rain_ids)
    b_v = bset(v_ids)
    is_coastal_curve = np.array([coast_table[j] == bl.TABLE_COASTAL for j in sel_idx])
    is_res = np.array([str(blds["occupancy"].iat[j]).startswith("RES") for j in sel_idx])

    # --- years ---
    band = hazard_band()
    u, perm = bl.draws()
    rain_ids_y, rain_runs_y = rain_year_ids()
    if len(rain_ids_y) != bl.YEARS:
        raise ValueError(f"{len(rain_ids_y)} rain years, not {bl.YEARS}")
    top = lad.top_m
    low_rung = lad.wet_at_lowest()
    rows, per_source, eal_b, crc_check, levels_check = [], {}, {}, {}, {}
    ratios = {}
    for src in SOURCES:
        cv = band.curves[src]
        yt = bl.year_table(b, cv, points, u)
        lv = yt["levels"]
        loss_m = yt["loss"]
        ratios[src] = yt["ratio"]
        total = loss_m.sum(axis=0)
        eal = float(total.mean())
        eal_b[src] = loss_m.mean(axis=1)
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
            for t in CHECK_Y
        }
        per_source[src]["_total"] = total

    # --- the drawn levels against the CHS 95% limit ---
    gaps, half = [], []
    for t in CHECK_Y:
        c = levels_check["central"][str(t)]
        h = float(band.high.level(t)) - c["curve_m"]
        half.append(h)
        gaps.append(abs(c["drawn_m"] - c["curve_m"]))
        levels_check["central"][str(t)]["cl95_m"] = float(band.high.level(t))
    worst = max(gaps)
    inside = all(g <= h for g, h in zip(gaps, half, strict=True))
    other_gaps = {
        s: max(abs(v["drawn_m"] - v["curve_m"]) for v in levels_check[s].values() if v["curve_m"])
        for s in SOURCES
    }

    # --- monotone and zero below the wetting level, on a level grid ---
    grid = np.round(np.arange(0.0, top + 1.0 + 1e-9, LEVEL_STEP_M), 4)
    lg = b.losses(grid, points)
    falls = int((np.diff(lg, axis=1) < -FALL_TOL_USD).any(axis=1).sum())
    wl_b = lad.wetting_levels()
    below_wl = grid[None, :] < wl_b[:, None]
    nonzero_below = int(((lg > 0) & below_wl).any(axis=1).sum())
    again = bl.year_table(b, band.central, points, u)["loss"]
    first = bl.year_table(b, band.central, points, u)["loss"]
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
        "motf": event(motf_depth),
        "replay_salt": {},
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

    # --- top contributors (central) ---
    ec = eal_b["central"]
    full = np.zeros(int(in_sums.sum()))
    order_in = {j: k for k, j in enumerate(np.nonzero(in_sums)[0])}
    for k, j in enumerate(sel_idx):
        full[order_in[j]] = ec[k]
    contributors = {
        "of_buildings_in_sums": {
            "top_1pct": bl.top_share(full, 0.01),
            "top_10pct": bl.top_share(full, 0.10),
        },
        "of_buildings_with_loss": {
            "top_1pct": bl.top_share(ec[ec > 0], 0.01),
            "top_10pct": bl.top_share(ec[ec > 0], 0.10),
        },
    }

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
    write_text_atomic(YEAR_TABLE, _csv(year_frame))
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
    keep_rows = wet_any | (reason_arr != "")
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
            note=(
                f"unit: buildings; rain sums {len(rain_sums)}, coastal sums {int(in_sums.sum())}; "
                "rain-sum buildings left out of the coastal sums by reason: "
                f"{rain_to_left or 'none'}"
            ),
        ),
        Check(
            "coastal functions present in the curve library",
            "functions the coastal A table names that SPHERE's flBldgDmgFn.csv lacks (plan C10 "
            "stop)",
            not missing,
            len(missing),
            0,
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
            note=f"unit: functions or rows; compared {len(set(in_fast))} functions",
        ),
        Check(
            "rain curves reproduced by FAST's riverine rule",
            "buildings whose curve_id in exposures.csv differs from FAST's riverine assignment "
            "re-run here (the rain study's rule C-2, which the coastal rule extends)",
            riverine_differ == 0,
            riverine_differ,
            0,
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
            note=(
                "unit: share of value (all buildings with a value). Left out as "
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
            note=(
                "unit: share of value (buildings wet on some rung). Not judged: the plan's stop "
                "names the share of value, read here as the district's (check above); this "
                "narrower share is above 5% and is put to the owner (coastal_questions.md Q36). "
                "The buildings are left out by the rain study's named reason, as rain does"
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
            note=f"unit: buildings, of {len(lad.ids)} with a loss",
        ),
        Check(
            "loss is 0 below the wetting level",
            "buildings with a loss at a level below their wetting level (plan C10 test)",
            nonzero_below == 0,
            nonzero_below,
            0,
            note=f"unit: buildings; grid step {LEVEL_STEP_M} m",
        ),
        Check(
            "table reproducible",
            "the central year table computed twice is identical at every building and year",
            repro == 0,
            repro,
            0,
            note="unit: buildings that differ",
        ),
        Check(
            "levels above the top rung (held, counted)",
            "drawn years whose level lies above the top rung run; their depths are held at the "
            "top rung (plan C9 step 4)",
            None,
            {s: per_source[s]["years_above_top_rung"] for s in SOURCES},
            0,
            note=(
                "unit: years of 1,000. Not judged: a count, not a rule; with the 6.0 and 6.5 m "
                "rungs read it falls; share of each source's expected annual loss from them: "
                + ", ".join(
                    f"{s} {per_source[s]['share_of_eal_from_years_above_top_rung']:.4f}"
                    for s in SOURCES
                )
                + ". The 5.5 m rung's water stands above the boundary peak in places "
                "(coastal_questions.md Q31); not corrected"
            ),
        ),
        Check(
            "rain building figure on the page equals the rain study's",
            "the page's rain building expected annual loss against site/flood/data/f6/"
            "metrics.json (rain results must not change)",
            abs(page_eal - rain["eal_usd"]) <= 0.1,
            round(abs(page_eal - rain["eal_usd"]), 4),
            0.1,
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
        "by_source": per_source,
        "drawn_levels": levels_check,
        "top_contributors_central": contributors,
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
            "note": "sanity comparison only; C11 adds the two year by year",
        },
        "monotone": {"buildings_falling": falls, "nonzero_below_wetting_level": nonzero_below},
    }
    figs = figures(
        totals, rain, eal_frame, in_sums, table, by_occ, band, per_source, rungs, word(passed)
    )
    meta = {
        "disclaimer": DISCLAIMER,
        "generated_by": "python -m flood_lab.checks.c10_buildings_loss",
        "files": {
            YEAR_TABLE.name: {
                "rows": "one per synthetic year (1..1000) and hazard source (low, central, high)",
                "columns": {
                    "u": "the year's stratified uniform draw (C6's, seed 20261130)",
                    "return_period_y": "1 / (1 - u)",
                    "level_m": "annual-maximum still-water level used, m NAVD88 "
                    "(held as 'held' says)",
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
                "rain_eal_usd: the rain study's (f6/buildings.csv eal_event_table)",
            },
            CURVE_CHANGES.name: {
                "rows": "occupancy x rain curve x coastal curve, for buildings whose curve changes",
            },
        },
        "transfer_functions": f"{rungs_used} of {ALL_RUNGS} rungs",
    }
    write_json_atomic(METADATA, meta, indent=1, sort_keys=True)

    notes = [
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
        "low source ends at 500 years); the share of loss from them is printed. Years more "
        "frequent than its first return period are held at its first level (an upper bound for "
        "those years; the low source starts at 1.01 years).",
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
        "Buildings already wet at the lowest rung (C9's one-for-one rule below it, Q30) are wet "
        "in every synthetic year; share of each source's expected annual loss from them: "
        + ", ".join(
            f"{s} {per_source[s]['share_of_eal_from_buildings_wet_below_lowest_rung']:.1%}"
            for s in SOURCES
        )
        + " (coastal_questions.md Q37).",
        f"Salt water, sensitivity only: coastal damage ratios divided by "
        f"{', '.join(f'{f:g}' for f in bl.SALT_FACTORS)}, capped at 1, {SALT_LABEL}.",
        "V-zone table (step 7): an upper comparison for the residential share, not a result.",
        "Sandy (step 8): loss by the same curves at the replay's wall depths and at FEMA's "
        "Sandy depth grid (MOTF) read the same way; no public loss figure for the district is "
        "held in the facts files and none was fetched.",
        "Rain and coastal are not added here (C11).",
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
    ]
    inputs = [
        Input.of(TRANSFER, root=paths.ROOT),
        Input.of(el.EXPOSURES, root=paths.ROOT),
        Input.of(crc_adapter.CURVES, root=paths.ROOT),
        Input.of(RAIN_BUILDINGS, root=paths.ROOT),
        Input.of(RAIN_YEARS, root=paths.ROOT),
        Input.of(RAIN_METRICS, root=paths.ROOT),
    ] + [Input.of(cache / p, root=paths.ROOT) for p in (LUT_A, LUT_V, LUT_R, FAST_LIB, SPHERE)]
    rows_table = [
        [
            s,
            per_source[s]["eal_usd"],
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
                    "eal_usd",
                    "eal_crc_usd",
                    "share_beyond_curve_end",
                    "share_above_top_rung",
                    *[f"one_in_{t}_usd" for t in REPORT_Y],
                ],
                "rows": rows_table,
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
                "crc": crc_check,
                "falls": falls,
            }
        )
    )
    return 0


# --- figures -------------------------------------------------------------------------------------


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


def figures(totals, rain, eal_frame, in_sums, table, by_occ, band, per_source, rungs, verdict):
    plt = _plt()
    from matplotlib import colors

    out = []
    rung_line = (
        f"Transfer functions from {len(rungs)} of {ALL_RUNGS} ladder rungs ({rungs[0]:g} to "
        f"{rungs[-1]:g} m); levels above the top rung are held there."
    )
    tail = f"Verdict C10: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER
    source = (
        "Sources: C9 transfer functions (SFINCS ladder, rule D-1); hazard_band() (CHS 13850 mean "
        "and 95% limit; FEMA preliminary K-49 with NOAA below 10 years), shifted to 2026; Hazus "
        "structure curves (SPHERE copy) as FAST assigns them for coastal A zones; replacement "
        "values of exposures.csv (2026 USD)."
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
            lw=2,
            label=f"coastal, {s} source (expected annual loss "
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
    bottom = _footer(fig, [source, rung_line, tail])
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
    fig, ax = plt.subplots(figsize=(9.5, 8.8))
    fp.plot(ax=ax, color="#e6e6e6", linewidth=0)
    pos = geo["eal_central_usd"].fillna(0) > 0
    why = geo["left_out_reason"].fillna("")
    left = why.isin([el.NO_CURVE, el.BD_FAILED])
    unread = why == el.NOT_READ
    lo = max(1.0, float(geo.loc[pos, "eal_central_usd"].min())) if pos.any() else 1.0
    hi = float(geo.loc[pos, "eal_central_usd"].max()) if pos.any() else 10.0
    norm = colors.LogNorm(vmin=lo, vmax=hi)
    geo[pos].plot(ax=ax, column="eal_central_usd", cmap="Blues", norm=norm, linewidth=0)
    geo[left].plot(ax=ax, color="#c0392b", linewidth=0)
    geo[unread].plot(ax=ax, color="#555555", linewidth=0)
    sm = plt.cm.ScalarMappable(cmap="Blues", norm=norm)
    bar = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.01)
    bar.set_label("Coastal expected annual loss, USD (central source, log scale)")
    from matplotlib.patches import Patch

    ax.legend(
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
    ax.set_axis_off()
    fig.suptitle(
        "Coastal expected annual loss of each building (central hazard source)", fontsize=11
    )
    bottom = _footer(fig, [source, rung_line, tail])
    fig.tight_layout(rect=(0, bottom, 1, 0.95))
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
    return out


if __name__ == "__main__":
    raise SystemExit(main())
