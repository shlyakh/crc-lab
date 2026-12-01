"""C12: the coastal building loss of C10 run again through Oasis LMF (plan C12).

    uv run --extra flood --with matplotlib --with oasislmf==2.5.10 \
        python -m flood_lab.checks.c12_oasis_crosscheck

The rain study's Oasis route (``just event-loss-crosscheck``: ``oasislmf==2.5.10`` in an isolated
``uv run --with`` environment, synthetic years with equal weights) is reused: C10's 1,000 synthetic
years are Oasis's events, one per period. Intensity is the depth at each building from C9's
transfer function at the year's level (read from C10's year table), vulnerability is the curve C10
assigns with its first-floor and basement rules, exposure is the rain study's OED export
(``site/flood/data/assets_oed.csv``, the buildings in C10's sums) with C10's 2026 values. Oasis
runs ground-up loss (``evepy | gulmc | summarypy``, then ``aalpy`` and ``lecpy``); its average
annual loss and exceedance table are compared with C10's.

Oasis bins depth and damage; C10 does not. The bins are fixed before the run (``PRIMARY``, judged)
and a series of finer and coarser bins (``SERIES``) shows how the difference moves with them. The
same bins in numpy (``oasis_model.binned_loss``) split the difference into what the bins do and
what Oasis does beyond them.

If Oasis cannot be imported or run, the record says "not judged" with what was tried and the
error text. Writes ``site/flood/tests/records/c12.json`` and ``docs/flood/figures/c12/*.png``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.checks import c10_buildings_loss as c10
from flood_lab.coastal import building_overrides as bo
from flood_lab.coastal import buildings as cb
from flood_lab.coastal import buildings_loss as bl
from flood_lab.coastal import oasis_model as om
from flood_lab.records import Check, Input, Parameter, Record, software

FIGURES = paths.FIGURES / "c12"
C10_RECORD = paths.RECORDS / "c10.json"
OED = paths.SITE / "data" / "assets_oed.csv"
WORK = paths.CACHE / "coastal" / "c12_oasis"
SOURCES = c10.SOURCES
LABELS = c10.LABELS
CENTRAL = c10.CENTRAL
DISCLAIMER = c10.DISCLAIMER
OASIS = "oasislmf==2.5.10"
#: plan C12 pass rule: expected annual loss within 5%
EAL_LIMIT = 0.05
#: bins of the judged run, fixed before any run [P]: depth 0.1 m, damage ratio 0.01
PRIMARY = (0.1, 0.01)
#: bins of the series that shows the difference moving with the bins [P]
SERIES = ((0.5, 0.1), (0.25, 0.05), (0.1, 0.01), (0.05, 0.005), (0.02, 0.002))
#: Oasis holds losses in float32 (OASIS_FLOAT f4); Oasis against its numpy replica [P]
FLOAT32_REL = 1e-5
#: C10's year table writes losses at six significant figures (levels at full precision since
#: decision D8) [P]
C10_TABLE_REL = 1e-4
#: return periods of the exceedance comparison (C10's REPORT_Y)
REPORT_Y = c10.REPORT_Y
#: stop starting new Oasis runs after this many seconds (time box of the stage) [P]
TIME_BOX_S = 20 * 60


def word(v: bool | None) -> str:
    return c10.word(v)


# --- inputs --------------------------------------------------------------------------------------


def load_buildings() -> tuple[bl.Buildings, dict[str, Any], dict[str, Any]]:
    """C10's buildings with a loss on some rung (in its sums and with a wetting level), their
    curves and values, and the check of their rows in the OED export."""
    from flood_lab.curves import hazus
    from flood_lab.risk import crc_adapter
    from flood_lab.risk import event_loss as el

    eal = pd.read_csv(c10.BUILDING_EAL, dtype={"LocNumber": str}, low_memory=False)
    sel = eal[(eal["in_coastal_sums"].astype(str) == "True") & np.isfinite(eal["wetting_level_m"])]
    ids = sel["LocNumber"].tolist()
    exposures, _ = bo.load(el.read_exposures())  # decision D10, as C10 applies them
    exposures = exposures.set_index("LocNumber")
    ladder_all = cb.load(c10.TRANSFER)
    row = {loc: i for i, loc in enumerate(ladder_all.ids)}
    lad = cb.BuildingLadder.from_rungs(
        ladder_all.peaks, ladder_all.depths[[row[x] for x in ids]], ids
    )
    curve_ids = sel["coastal_curve_id"].astype(str).tolist()
    value = exposures.loc[ids, "value_mid_usd_2026"].to_numpy(float)
    sphere = hazus.read_sphere_library(paths.CACHE / c10.SPHERE)
    points = bl.curve_points(curve_ids, crc_adapter.load(), sphere)
    b = bl.Buildings.of(
        lad,
        ffh_m=exposures.loc[ids, "ffh_m"].to_numpy(float),
        basement=exposures.loc[ids, "basement"].to_numpy(dtype=object),
        curve_ids=curve_ids,
        value=value,
    )
    oed = pd.read_csv(OED, dtype={"LocNumber": str}, low_memory=False).set_index("LocNumber")
    in_oed = [x in oed.index for x in ids]
    tiv = oed.reindex(ids)["BuildingTIV"].to_numpy(float)
    have_tiv = np.isfinite(tiv)
    exposure = {
        "buildings": len(ids),
        "missing_from_oed_export": int(len(ids) - sum(in_oed)),
        "value_c10_usd": float(value.sum()),
        "value_c10_against_eal_table_largest_relative_difference": float(
            np.max(np.abs(value - sel["value_mid_usd_2026"].to_numpy(float)) / value)
        ),
        "oed_building_tiv_usd": float(tiv[have_tiv].sum()),
        "oed_building_tiv_buildings": int(have_tiv.sum()),
        "c10_value_of_those_buildings_usd": float(value[have_tiv].sum()),
        "note": "Oasis's coverages carry C10's 2026 values (exposures.csv value_mid_usd_2026); "
        "the OED export's BuildingTIV is the same NSI value at August 2025 prices and is empty "
        "where the value was substituted, so it is shown here and not used",
    }
    return b, points, exposure


def year_levels() -> dict[str, pd.DataFrame]:
    years = pd.read_csv(c10.YEAR_TABLE)
    return {s: years[years["hazard_source"] == s].sort_values("year") for s in SOURCES}


def exact_level_gap(b, points, levels) -> dict[str, float]:
    """C10's year losses recomputed from levels rebuilt as C10 builds them (not rounded)."""
    from flood_lab.coastal.hazard import hazard_band

    curves, _ = bl.building_curves(hazard_band())
    u, _ = bl.draws()
    gap, rounding = 0.0, 0.0
    for s in SOURCES:
        t = levels[s]
        c10y = t["loss_usd"].to_numpy(float)
        ex = bl.year_levels(curves[s], u)["level"]
        rounding = max(rounding, float(np.max(np.abs(ex - t["level_m"].to_numpy(float)))))
        e = b.losses(ex, points).sum(axis=0)
        gap = max(gap, float(np.max(np.abs(e - c10y) / np.maximum(np.abs(c10y), 1.0))))
    return {"largest": gap, "largest_level_rounding_m": rounding}


# --- the comparison ------------------------------------------------------------------------------


def oasis_available() -> tuple[bool, str]:
    try:
        import oasislmf  # noqa: F401

        return True, ""
    except Exception as e:  # noqa: BLE001
        return False, f"import oasislmf: {type(e).__name__}: {e}"


def compare_source(b, points, levels, c10_eal, c10_years, *, run_oasis: bool, folder: Path):
    """One hazard source: C10 recomputed from its levels, the bins in numpy, and Oasis."""
    dry = b.ladder.dry_m
    depth = b.depths(levels)

    def ratio(d):
        return b.ratios_at(d, points)

    exact = (ratio(depth) * b.value[:, None]).sum(axis=0)
    out: dict[str, Any] = {
        "c10_eal_usd": c10_eal,
        "recomputed_eal_usd": float(exact.mean()),
        "recomputed_against_c10_table": float(
            np.max(np.abs(exact - c10_years) / np.maximum(np.abs(c10_years), 1.0))
        ),
        "c10_one_in_usd": {str(t): bl.one_in(c10_years, t) for t in REPORT_Y},
        "series": [],
        "_c10_years": np.asarray(c10_years, float),
    }
    for width, dmg in SERIES:
        kw = {"depth_bin_m": width, "dry_m": dry}
        depth_only = om.depth_binned_loss(depth, b.value, ratio, **kw).sum(axis=0)
        replica = om.binned_loss(depth, b.value, ratio, damage_bin=dmg, **kw).sum(axis=0)
        row: dict[str, Any] = {
            "depth_bin_m": width,
            "damage_bin": dmg,
            "depth_bins_only_eal_usd": float(depth_only.mean()),
            "replica_eal_usd": float(replica.mean()),
            "replica_one_in_usd": {str(t): om.ranked_one_in(replica, t) for t in REPORT_Y},
            "replica_years": replica,
        }
        if run_oasis and ((width, dmg) == PRIMARY or run_oasis == "series"):
            t = om.tables(depth, b.value, ratio, damage_bin=dmg, **kw)
            res = om.run(t, folder / f"d{width:g}_g{dmg:g}")
            row.update(
                {
                    "oasis_eal_usd": res["aal"],
                    "oasis_one_in_usd": {str(y): om.oasis_one_in(res["ept"], y) for y in REPORT_Y},
                    "oasis_curve": om.oasis_curve(res["ept"]),
                    "seconds_prepare": res["seconds_prepare"],
                    "seconds_loss": res["seconds_loss"],
                    "footprint_rows": len(t["footprint"]),
                    "vulnerability_rows": len(t["vulnerability"]),
                    "commands": res["commands"],
                }
            )
        out["series"].append(row)
    return out


def _rel(a: float, b: float) -> float:
    return (a - b) / b if b else float("nan")


# --- main ----------------------------------------------------------------------------------------


def main() -> int:  # noqa: C901, PLR0915
    start = time.perf_counter()
    c10_rec = json.loads(C10_RECORD.read_text())
    tried: list[str] = []
    available, why = oasis_available()
    tried.append(
        f"import oasislmf in this environment ({OASIS} via uv run --with): "
        + ("ok" if available else why)
    )
    b, points, exposure = load_buildings()
    levels = year_levels()
    per: dict[str, Any] = {}
    not_run: dict[str, str] = {}
    error = ""
    order = [*CENTRAL, *[s for s in SOURCES if s not in CENTRAL]]
    for s in order:
        lv = levels[s]
        c10_eal = float(c10_rec["numbers"]["by_source"][s]["eal_usd"])
        elapsed = time.perf_counter() - start
        run = available and not error and elapsed < TIME_BOX_S
        mode = "series" if (run and s in CENTRAL) else run
        if available and not run:
            not_run[s] = error or f"time box: {elapsed:.0f} s used of {TIME_BOX_S} s"
        try:
            per[s] = compare_source(
                b,
                points,
                lv["level_m"].to_numpy(float),
                c10_eal,
                lv["loss_usd"].to_numpy(float),
                run_oasis=mode,
                folder=WORK / s,
            )
        except RuntimeError as e:
            error = str(e)
            tried.append(f"Oasis run for {s}: failed: {error}")
            not_run[s] = "Oasis failed (see notes)"
            per[s] = compare_source(
                b,
                points,
                lv["level_m"].to_numpy(float),
                c10_eal,
                lv["loss_usd"].to_numpy(float),
                run_oasis=False,
                folder=WORK / s,
            )
    if not available:
        not_run = {s: why for s in SOURCES}

    def primary(s):
        return next(r for r in per[s]["series"] if (r["depth_bin_m"], r["damage_bin"]) == PRIMARY)

    ran = [s for s in SOURCES if "oasis_eal_usd" in primary(s)]

    # --- checks ---
    checks: list[Check] = []
    recomputed = max(per[s]["recomputed_against_c10_table"] for s in SOURCES)
    checks.append(
        Check(
            "C10 recomputed from its year table's levels",
            "district loss of every year from C10's levels (C9 depth, C10 curve) against C10's "
            f"year table, largest relative difference over the years and {len(SOURCES)} sources",
            recomputed <= C10_TABLE_REL,
            recomputed,
            C10_TABLE_REL,
            proposed=True,
            unit="USD per USD",
            note="the table writes levels at full precision (decision D8) and losses at six "
            "significant figures; this shows the buildings, curves and values handed to Oasis "
            "are C10's. Oasis's events use these levels.",
            figures=(),
        )
    )
    unrounded = exact_level_gap(b, points, levels)
    checks.append(
        Check(
            "C10 recomputed from its own unrounded levels",
            "as the check before, with each year's level rebuilt as C10 builds it (C6's "
            f"draws, the {len(SOURCES)} hazard curves) instead of read from the table; largest "
            f"relative difference over the years and {len(SOURCES)} sources",
            unrounded["largest"] <= C10_TABLE_REL,
            unrounded["largest"],
            C10_TABLE_REL,
            proposed=True,
            unit="USD per USD",
            note="added after the check before failed on its first run, to test the cause "
            "(levels then rounded to six significant figures in C10's table, coastal_questions.md "
            "Q54; full precision since decision D8): largest difference between the table's and "
            f"the rebuilt levels {unrounded['largest_level_rounding_m']:.2e} m",
        )
    )
    checks.append(
        Check(
            "every building in the OED export",
            "buildings of C10's sums with a loss on some rung that are missing from the rain "
            "study's OED export",
            exposure["missing_from_oed_export"] == 0,
            exposure["missing_from_oed_export"],
            0,
            unit="buildings",
        )
    )
    for s in SOURCES:
        p = primary(s)
        c10_eal = per[s]["c10_eal_usd"]
        if s in ran:
            d = _rel(p["oasis_eal_usd"], c10_eal)
            checks.append(
                Check(
                    f"expected annual loss within 5%: {LABELS[s]}",
                    "Oasis's average annual loss (bins: depth "
                    f"{PRIMARY[0]:g} m, damage {PRIMARY[1]:g}) against C10's, relative",
                    abs(d) <= EAL_LIMIT,
                    d,
                    [-EAL_LIMIT, EAL_LIMIT],
                    unit="USD per USD",
                    figures=("eal_and_bins.png",),
                )
            )
        else:
            checks.append(
                Check(
                    f"expected annual loss within 5%: {LABELS[s]}",
                    "Oasis's average annual loss against C10's, relative",
                    None,
                    threshold=[-EAL_LIMIT, EAL_LIMIT],
                    unit="USD per USD",
                    note=f"not run: {not_run.get(s, 'Oasis not available')}",
                )
            )
    if ran:
        gaps = []
        for s in ran:
            for r in per[s]["series"]:
                if "oasis_eal_usd" not in r:
                    continue
                gaps.append(abs(_rel(r["oasis_eal_usd"], r["replica_eal_usd"])))
                for t in REPORT_Y:
                    o, q = r["oasis_one_in_usd"][str(t)], r["replica_one_in_usd"][str(t)]
                    gaps.append(abs(o - q) / max(abs(q), 1.0))
        worst = float(max(gaps))
        checks.append(
            Check(
                "Oasis equals the same bins in numpy",
                "Oasis's average annual loss and 1-in-10, 100, 1,000-year losses against "
                "oasis_model.binned_loss with the same bins, largest relative difference over "
                "every Oasis run",
                worst <= FLOAT32_REL,
                worst,
                FLOAT32_REL,
                proposed=True,
                unit="USD per USD",
                note="Oasis holds losses in float32; a pass puts the whole difference to C10 on "
                "the bins",
            )
        )
        moves = {}
        for s in [h for h in CENTRAL if h in ran]:
            pts = [
                (r["depth_bin_m"], abs(_rel(r["oasis_eal_usd"], per[s]["c10_eal_usd"])))
                for r in per[s]["series"]
                if "oasis_eal_usd" in r
            ]
            moves[s] = [v for _, v in sorted(pts, reverse=True)]
        shrink = all(
            all(b2 <= a2 * (1 + 1e-9) for a2, b2 in zip(v, v[1:], strict=False))
            for v in moves.values()
        )
        finest = {s: v[-1] for s, v in moves.items()}
        checks.append(
            Check(
                "difference shrinks with finer bins",
                f"|Oasis - C10| / C10 for the {len(CENTRAL)} central readings at depth bins "
                + ", ".join(f"{w:g}" for w, _ in SERIES)
                + " m (damage bins "
                + ", ".join(f"{g:g}" for _, g in SERIES)
                + "): does not grow as the bins get finer",
                shrink if len(moves) == len(CENTRAL) else None,
                {s: v for s, v in moves.items()},
                "each value at or below the one before",
                unit="USD per USD",
                figures=("eal_and_bins.png",),
                note=f"finest bins: {', '.join(f'{s} {v:.2e}' for s, v in finest.items())}",
            )
        )
    else:
        checks.append(
            Check(
                "Oasis equals the same bins in numpy",
                "Oasis against oasis_model.binned_loss with the same bins",
                None,
                threshold=FLOAT32_REL,
                unit="USD per USD",
                note="not judged: Oasis did not run; " + "; ".join(tried),
            )
        )
    verdict = Record(id="c12", stage="C12", title="", checks=checks).passed

    # --- numbers and tables ---
    eal_rows, ex_rows, series_rows, decomposition = [], [], [], {}
    for s in SOURCES:
        p = primary(s)
        c = per[s]["c10_eal_usd"]
        o = p.get("oasis_eal_usd")
        eal_rows.append(
            [
                s,
                LABELS[s],
                c,
                o,
                _rel(o, c) if o is not None else None,
                p["replica_eal_usd"],
                p["depth_bins_only_eal_usd"],
                per[s]["recomputed_eal_usd"],
                "run" if o is not None else f"not run: {not_run.get(s, '')}",
            ]
        )
        decomposition[s] = {
            "c10_eal_usd": c,
            "c10_recomputed_eal_usd": per[s]["recomputed_eal_usd"],
            "depth_bins_only_usd": p["depth_bins_only_eal_usd"] - per[s]["recomputed_eal_usd"],
            "damage_bins_usd": p["replica_eal_usd"] - p["depth_bins_only_eal_usd"],
            "oasis_beyond_the_bins_usd": (o - p["replica_eal_usd"]) if o is not None else None,
            "c10_table_rounding_usd": per[s]["recomputed_eal_usd"] - c,
        }
        for t in REPORT_Y:
            co = per[s]["c10_one_in_usd"][str(t)]
            oo = p.get("oasis_one_in_usd", {}).get(str(t))
            ex_rows.append(
                [
                    s,
                    t,
                    co,
                    oo,
                    _rel(oo, co) if oo is not None and co else None,
                    p["replica_one_in_usd"][str(t)],
                ]
            )
        for r in per[s]["series"]:
            series_rows.append(
                [
                    s,
                    r["depth_bin_m"],
                    r["damage_bin"],
                    r.get("oasis_eal_usd"),
                    _rel(r["oasis_eal_usd"], c) if "oasis_eal_usd" in r else None,
                    r["replica_eal_usd"],
                    _rel(r["replica_eal_usd"], c),
                    r["depth_bins_only_eal_usd"],
                    _rel(r["depth_bins_only_eal_usd"], c),
                    r.get("seconds_prepare"),
                    r.get("seconds_loss"),
                    r.get("footprint_rows"),
                    r.get("vulnerability_rows"),
                ]
            )
    commands = next((r["commands"] for s in ran for r in per[s]["series"] if "commands" in r), [])
    seconds = {
        s: {
            f"d{r['depth_bin_m']:g}_g{r['damage_bin']:g}": {
                "prepare": r["seconds_prepare"],
                "loss": r["seconds_loss"],
            }
            for r in per[s]["series"]
            if "seconds_loss" in r
        }
        for s in ran
    }
    total_s = time.perf_counter() - start
    numbers = {
        "years": bl.YEARS,
        "buildings": exposure,
        "bins": {
            "primary": {"depth_m": PRIMARY[0], "damage": PRIMARY[1]},
            "series": [{"depth_m": w, "damage": g} for w, g in SERIES],
            "rule": "a depth stands for the middle of its bin (0.0 to w is bin 1); the curve is "
            "read there (0 if the middle is below the dry threshold); the ratio stands for the "
            "middle of its damage bin; bin 1 of damage is no damage",
        },
        "by_source": {
            s: {
                "label": LABELS[s],
                "c10_eal_usd": per[s]["c10_eal_usd"],
                "oasis_eal_usd": primary(s).get("oasis_eal_usd"),
                "difference": _rel(primary(s)["oasis_eal_usd"], per[s]["c10_eal_usd"])
                if "oasis_eal_usd" in primary(s)
                else None,
                "decomposition_usd": decomposition[s],
                "run": s in ran,
                "not_run_reason": not_run.get(s, ""),
            }
            for s in SOURCES
        },
        "run_seconds": {"per_run": seconds, "check_total": total_s},
        "oasis_commands": commands,
        "tried": tried,
        "hazard_sources": {"order": list(SOURCES), "labels": LABELS},
    }
    figs = figures(per, ran, word(verdict))

    notes = [
        "Oasis LMF cross-check of C10's coastal building loss (plan C12), on the rain study's "
        f"route: {OASIS} in an isolated uv environment (as just event-loss-crosscheck), "
        "synthetic years of equal weight. Event i is C10's synthetic year i, alone in period i; "
        "intensity is the depth at each building (C9's transfer function at C10's level of the "
        "year, dry below 0.05 m); each building has its own vulnerability (its C10 curve with "
        "the first-floor and basement rules, read at the middle of each depth bin, probability "
        "1 on one damage bin); exposure is the OED export's buildings with C10's 2026 values. "
        "Oasis: evepy | gulmc -S0 (mean only, no sampling) | summarypy, then aalpy and lecpy.",
        "The bins were fixed before any run (depth 0.1 m, damage 0.01, judged) and a series of "
        "bins was run around them; nothing was chosen to reach the 5% rule.",
        "Cause of the difference: the bins. numpy with the same bins (oasis_model.binned_loss) "
        "gives Oasis's numbers to float32 precision, so the difference to C10 is the binning; "
        "numbers.by_source.*.decomposition_usd splits it into the depth bins (curve read at the "
        "bin middle) and the damage bins (ratio replaced by its bin middle), and the series "
        "shows it shrinking as the bins get finer.",
        "Exceedance: Oasis lists every period with a loss at return period 1000 / k; at 10, "
        "100 and 1,000 years that is the 100th, 10th and 1st largest year, the same rank as "
        "the tools' 1-in-T of C10 (risk.metrics.tools_level), so the two are compared directly.",
        "Exposure: the OED export's BuildingTIV is the NSI value at August 2025 prices and is "
        "empty where a value was substituted; Oasis carries C10's 2026 values instead "
        "(numbers.buildings).",
        "The first control (C10 recomputed from its table's levels) failed on the stage's first "
        "run: the table then wrote levels at six significant figures, and in years whose loss "
        "is small a few millionths of a metre moved a building across the dry threshold or a "
        "curve step (coastal_questions.md Q54). Since decision D8 (owner, 1 Dec 2026) C10 "
        "writes levels at full precision; the control's limit is unchanged and its measured "
        "value is in the checks. Oasis's events use the table's levels; what remains between "
        "C10's record and the recomputation (the losses' six significant figures) is in "
        "numbers.by_source.*.decomposition_usd.c10_table_rounding_usd.",
        "The difference does not move smoothly with the bins: for 'central' (same bins in "
        "numpy) it is "
        + ", ".join(
            f"{100 * _rel(r['replica_eal_usd'], per['central']['c10_eal_usd']):+.2f}% at "
            f"{r['depth_bin_m']:g} m"
            for r in per["central"]["series"]
        )
        + "; a bin middle can lie on either side of a curve step, so the sign can change.",
        "Still water only; waves excluded. Screening grade.",
        DISCLAIMER,
    ]
    if not ran:
        notes.insert(0, "Not judged: Oasis could not be run. Tried: " + "; ".join(tried))
    params = [
        Parameter("synthetic years", bl.YEARS, "I", "C6's FR-8 years (C10's table)"),
        Parameter("expected annual loss limit, relative", EAL_LIMIT, "I", "plan C12"),
        Parameter("Oasis version", OASIS, "I", "justfile event-loss-crosscheck"),
        Parameter("judged bins (depth m, damage)", list(PRIMARY), "P", "fixed before the run"),
        Parameter("bin series", [list(x) for x in SERIES], "P", "fixed before the run"),
        Parameter("float32 tolerance, relative", FLOAT32_REL, "P", "Oasis OASIS_FLOAT f4"),
        Parameter("C10 table rounding, relative", C10_TABLE_REL, "P", "six significant figures"),
        Parameter("time box for Oasis runs, s", TIME_BOX_S, "P", "C12 brief"),
    ]
    inputs = [
        Input.of(c10.YEAR_TABLE, root=paths.ROOT),
        Input.of(c10.BUILDING_EAL, root=paths.ROOT),
        Input.of(c10.TRANSFER, root=paths.ROOT),
        Input.of(C10_RECORD, root=paths.ROOT),
        Input.of(OED, root=paths.ROOT),
        Input.of(paths.SITE / "data" / "exposures.csv", root=paths.ROOT),
        Input.of(bo.OVERRIDES, root=paths.ROOT),
    ]
    Record(
        id="c12",
        stage="C12",
        title="Oasis LMF cross-check of the coastal building loss",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables={
            "expected_annual_loss": {
                "columns": [
                    "hazard_source",
                    "label",
                    "c10_eal_usd",
                    "oasis_eal_usd",
                    "difference",
                    "same_bins_numpy_eal_usd",
                    "depth_bins_only_eal_usd",
                    "c10_recomputed_eal_usd",
                    "oasis",
                ],
                "rows": eal_rows,
                "note": f"bins: depth {PRIMARY[0]:g} m, damage {PRIMARY[1]:g}; 2026 USD",
            },
            "exceedance": {
                "columns": [
                    "hazard_source",
                    "return_period_y",
                    "c10_usd",
                    "oasis_usd",
                    "difference",
                    "same_bins_numpy_usd",
                ],
                "rows": ex_rows,
                "note": "aggregate exceedance, mean damage (Oasis EPCalc 1, EPType 3); C10's "
                "is the tools' 1-in-T of its year table",
            },
            "bins": {
                "columns": [
                    "hazard_source",
                    "depth_bin_m",
                    "damage_bin",
                    "oasis_eal_usd",
                    "oasis_difference",
                    "same_bins_numpy_eal_usd",
                    "same_bins_numpy_difference",
                    "depth_bins_only_eal_usd",
                    "depth_bins_only_difference",
                    "seconds_prepare",
                    "seconds_loss",
                    "footprint_rows",
                    "vulnerability_rows",
                ],
                "rows": series_rows,
                "note": "differences relative to C10's expected annual loss",
            },
        },
        checks=checks,
        figures=figs,
        notes=notes,
        software=software(*([OASIS.split("==")[0]] if available else [])),
    ).write(paths.RECORDS)
    print(
        json.dumps(
            {
                "c12": word(verdict),
                "eal": {r[0]: [round(r[2]), r[3] and round(r[3]), r[4]] for r in eal_rows},
                "seconds": round(total_s),
                "not_run": not_run,
            }
        )
    )
    return 0


# --- figures -------------------------------------------------------------------------------------


def _save_fig(fig, name: str) -> str:
    import io
    import os

    plt = c10._plt()
    FIGURES.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=140, metadata={"Software": None}, facecolor="white")
    path = FIGURES / name
    part = path.with_name(path.name + ".part")
    part.write_bytes(buffer.getvalue())
    os.replace(part, path)
    plt.close(fig)
    return str(path.relative_to(paths.ROOT))


def figures(per, ran, verdict) -> list[str]:
    plt = c10._plt()
    out = []
    tail = f"Verdict C12: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER

    # 1. exceedance: C10 against Oasis, every source
    fig, ax = plt.subplots(figsize=(8, 5.6))
    for s in SOURCES:
        col = c10.COLOURS.get(s, "#333333")
        sty = c10.STYLES.get(s, "-")
        c10_years = None
        for r in per[s]["series"]:
            if (r["depth_bin_m"], r["damage_bin"]) == PRIMARY:
                c10_years = r
        # C10's own curve from its table: rank k of n at return period n / k
        vals = np.sort(per[s]["_c10_years"])[::-1]
        rp = len(vals) / np.arange(1, len(vals) + 1)
        keep = vals > 0
        ax.plot(rp[keep], vals[keep] / 1e6, sty, color=col, lw=1.4, label=f"C10, {LABELS[s]}")
        if c10_years is not None and "oasis_curve" in c10_years:
            orp, oloss = c10_years["oasis_curve"]
            ax.plot(orp, oloss / 1e6, "o", ms=2.2, color=col, label=f"Oasis, {LABELS[s]}")
    ax.set_xscale("log")
    ax.set_xlabel("return period, years")
    ax.set_ylabel("district coastal building loss in the year, million 2026 USD")
    ax.set_title(
        "Coastal building loss: C10 (lines) against Oasis LMF (dots), "
        f"bins {PRIMARY[0]:g} m / {PRIMARY[1]:g}"
    )
    ax.grid(True, which="both", lw=0.3)
    ax.legend(fontsize=6.5, loc="upper left")
    bottom = c10._footer(
        fig,
        [
            "Source: C10's year table (site/flood/data/coastal/buildings/coastal_year_losses.csv);"
            " Oasis: oasislmf 2.5.10, gulmc mean (no sampling), lecpy aggregate exceedance, "
            "mean damage. Above 10 years 'central, gauge below 10 years' lies under 'central'. "
            "Not run: " + (", ".join(LABELS[s] for s in SOURCES if s not in ran) or "none") + ".",
            tail,
        ],
    )
    fig.subplots_adjust(bottom=bottom + 0.09, top=0.93)
    out.append(_save_fig(fig, "exceedance.png"))

    # 2. EAL difference against bin width
    fig, ax = plt.subplots(figsize=(8, 5.2))
    for s in SOURCES:
        col = c10.COLOURS.get(s, "#333333")
        c = per[s]["c10_eal_usd"]
        w = [r["depth_bin_m"] for r in per[s]["series"]]
        rep = [100 * _rel(r["replica_eal_usd"], c) for r in per[s]["series"]]
        dep = [100 * _rel(r["depth_bins_only_eal_usd"], c) for r in per[s]["series"]]
        ax.plot(w, rep, "-", color=col, lw=1.2, label=f"same bins in numpy, {LABELS[s]}")
        ax.plot(w, dep, ":", color=col, lw=1.0, label=f"depth bins only, {LABELS[s]}")
        ow = [
            (r["depth_bin_m"], 100 * _rel(r["oasis_eal_usd"], c))
            for r in per[s]["series"]
            if "oasis_eal_usd" in r
        ]
        if ow:
            ax.plot(
                *zip(*ow, strict=True),
                "o",
                color=col,
                ms=5,
                mfc="none",
                label=f"Oasis, {LABELS[s]}",
            )
    ax.axhspan(
        -100 * EAL_LIMIT, 100 * EAL_LIMIT, color="#dddddd", alpha=0.5, lw=0, label="plan limit, ±5%"
    )
    ax.axvline(PRIMARY[0], color="#888888", lw=0.8, ls="--")
    ax.set_xscale("log")
    ax.set_xticks([w for w, _ in SERIES], [f"{w:g}" for w, _ in SERIES])
    ax.minorticks_off()
    ax.set_xlabel("depth bin width, m (damage bin widths in the footer)")
    ax.set_ylabel("expected annual loss against C10, %")
    ax.set_title("Expected annual loss against C10 as the bins change (dashed: judged bins)")
    ax.grid(True, which="both", lw=0.3)
    ax.legend(fontsize=6, loc="best", ncol=2)
    bottom = c10._footer(
        fig,
        [
            "Bins (depth m, damage): "
            + "; ".join(f"{w:g}, {g:g}" for w, g in SERIES)
            + ". Depth stands for its bin's middle; damage for its bin's middle.",
            tail,
        ],
    )
    fig.subplots_adjust(bottom=bottom + 0.09, top=0.93)
    out.append(_save_fig(fig, "eal_and_bins.png"))
    return out


if __name__ == "__main__":
    raise SystemExit(main())
