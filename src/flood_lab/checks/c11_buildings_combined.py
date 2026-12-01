"""C11: rain plus coastal for the district's buildings, year by year, with checks.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c11_buildings_combined

Reads C10's coastal year-loss table (``site/flood/data/coastal/buildings/coastal_year_losses.csv``,
each coastal year already paired with a rain year by C6's permutation) and per-building coastal
expected annual loss (``coastal_building_eal.csv``), the rain study's building event-loss table
(the F6 cache, ``f6/event_losses_buildings_main.parquet``) and published figures
(``site/flood/data/f6/metrics.json``, ``annual_losses.csv``, ``buildings.csv``, the page's
``page.json``) and the exposures, and writes

* ``site/flood/data/coastal/buildings/combined_year_losses.csv``: one row per synthetic year and
  hazard source, rain, coastal and combined;
* ``c11_metadata.json``: columns, rules and the disclaimer;

the figures ``docs/flood/figures/c11/*.png`` and the record ``c11.json``. Re-run after
``just flood-c10`` (``just flood-c11``).
"""

from __future__ import annotations

import io
import json
import os
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.checks import c10_buildings_loss as c10
from flood_lab.coastal import buildings_combined as bc
from flood_lab.coastal import buildings_loss as bl
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.risk import metrics as mx
from lab_common.io import write_json_atomic, write_text_atomic

FIGURES = paths.FIGURES / "c11"
OUT_DIR = c10.OUT_DIR
COASTAL_YEARS = c10.YEAR_TABLE
COASTAL_EAL = c10.BUILDING_EAL
C10_RECORD = paths.RECORDS / "c10.json"
COMBINED_YEARS = OUT_DIR / "combined_year_losses.csv"
METADATA = OUT_DIR / "c11_metadata.json"
RAIN_EVENT_TABLE = paths.CACHE / mx.WORK / "event_losses_buildings_main.parquet"
SOURCES = c10.SOURCES
LABELS = c10.LABELS
DISCLAIMER = c10.DISCLAIMER
GAUGE_NOTE = c10.GAUGE_NOTE
#: plan C11 pass rule: combined EAL equals the sum of the parts within 1 USD per million
SUM_RULE = 1e-6
#: plan C11 pass rule: rain figures unchanged, difference 0 USD
RAIN_LIMIT_USD = 0.0
#: the page rounds the rain building EAL to 0.1 USD
PAGE_ROUNDING_USD = 0.1
#: C10's year table writes losses at six significant figures; its EAL against C10's record [P]
C10_ROUNDING = 1e-6
#: words of the range sentences (decision D9)
RANGE_WORDS = {"coastal": "coastal", "combined": "rain plus coastal"}
#: the lot of coastal_questions.md Q49 to Q53 (MapPLUTO BBL), named by the owner's question
LOT_BBL = 3020230001
TOP_SHARES = (0.01, 0.10)
BASEMENT_WORDS = {"Y": "basement", "N": "no basement", "": "basement not stated"}
COLOURS = {"rain": "#777777", "coastal": "#1f5fbf", "combined": "#00b894"}
STYLES = {"rain": "-.", "coastal": "--", "combined": "-"}
word = c10.word


def _csv(frame: pd.DataFrame) -> str:
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, lineterminator="\n", float_format="%.12g")
    return buffer.getvalue()


# --- inputs --------------------------------------------------------------------------------------


def rain_runs() -> dict[str, Any]:
    """The rain study's district building loss per catalogue run and the runs' weights: from its
    event-loss table in the cache (full precision, the table ``metrics.py`` summed), else from the
    published ``annual_losses.csv`` (``main__buildings``, written at 12 significant figures)."""
    published = pd.read_csv(c10.RAIN_YEARS)
    w = published["weight_years"].to_numpy(float)
    ids = published["event_id"].astype(str).tolist()
    csv_values = published["main__buildings"].to_numpy(float)
    if RAIN_EVENT_TABLE.exists():
        from crc_event_loss import EventLossTable
        from flood_lab.risk import event_loss as el

        annual = el.annual(EventLossTable.read(RAIN_EVENT_TABLE))
        by = dict(zip(annual.years.year_ids, annual.totals, strict=True))
        mass = dict(zip(annual.years.year_ids, annual.years.weights, strict=True))
        values = np.array([float(by[i]) for i in ids])
        weights = np.array([float(mass[i]) for i in ids])
        source = str(RAIN_EVENT_TABLE.relative_to(paths.ROOT))
        components = len(annual.components)
    else:
        values = csv_values
        weights = w / w.sum()
        source = str(c10.RAIN_YEARS.relative_to(paths.ROOT)) + " (main__buildings)"
        components = None
    return {
        "ids": ids,
        "weight_years": w,
        "weights": weights,
        "values": values,
        "csv_values": csv_values,
        "source": source,
        "components": components,
    }


# --- main ----------------------------------------------------------------------------------------


def main() -> int:  # noqa: C901, PLR0915
    from flood_lab.checks import c6_loss
    from flood_lab.risk import event_loss as el

    before = c6_loss.digest()
    metrics = json.loads(c10.RAIN_METRICS.read_text())
    published_eal = float(metrics["results"]["main"]["buildings_eal"])
    page = json.loads(c10.RAIN_PAGE.read_text())["assets"]["buildings"]
    page_eal = float(page["mechanisms"]["eal_total_usd"])
    c10_rec = json.loads(C10_RECORD.read_text())

    # --- rain: the rain study's runs, its own figures, and the published ones ---
    rain = rain_runs()
    rain_weighted = mx.figures(
        bc.annual(rain["values"], "rain runs", weights=rain["weights"], ids=rain["ids"])
    )
    csv_gap = float(
        np.max(
            np.abs(rain["values"] - rain["csv_values"]) / np.maximum(np.abs(rain["values"]), 1.0)
        )
    )

    # --- coastal years and their rain years ---
    years = pd.read_csv(COASTAL_YEARS)
    by_run = dict(zip(rain["ids"], rain["values"], strict=True))
    per_source: dict[str, Any] = {}
    rows = []
    pairing = {}
    for s in SOURCES:
        y = years[years["hazard_source"] == s].sort_values("year")
        used = y["rain_event_id"].astype(str).tolist()
        pairing[s] = bc.pairing_faults(used, rain["ids"], rain["weight_years"])
        r = np.array([by_run[i] for i in used])
        c = y["loss_usd"].to_numpy(float)
        out = bc.combined_figures(r, c, brackets=True)
        out["sum_rule_gap"] = bc.sum_rule_gap(out)
        out["var_below_part"] = bc.var_below_part(out)
        out["rain_vs_rain_study"] = bc.figure_difference(out["rain"], rain_weighted)
        out["rain_eal_vs_published"] = abs(out["rain"]["eal"] - published_eal)
        c10_eal = float(c10_rec["numbers"]["by_source"][s]["eal_usd"])
        out["coastal_eal_c10_record_usd"] = c10_eal
        out["coastal_vs_c10_record"] = abs(out["coastal"]["eal"] - c10_eal) / c10_eal
        out["years_with_both"] = int(((r > 0) & (c > 0)).sum())
        out["years_with_coastal_loss"] = int((c > 0).sum())
        out["years_with_rain_loss"] = int((r > 0).sum())
        out["_years"] = {"rain": r, "coastal": c, "combined": r + c}
        per_source[s] = out
        rows.append(
            pd.DataFrame(
                {
                    "year": y["year"].to_numpy(int),
                    "hazard_source": s,
                    "rain_year_id": y["rain_year_id"].astype(str).to_numpy(),
                    "rain_event_id": used,
                    "level_m": y["level_m"].to_numpy(float),
                    "rain_loss_usd": r,
                    "coastal_loss_usd": c,
                    "combined_loss_usd": r + c,
                }
            )
        )

    # --- concentration (step 3) and the lot of Q49 to Q53 ---
    eal_frame = pd.read_csv(COASTAL_EAL, dtype={"LocNumber": str})
    in_sums = eal_frame["in_coastal_sums"].astype(str) == "True"
    ce = eal_frame[in_sums].reset_index(drop=True)
    exposures = el.read_exposures()
    blds = exposures[exposures["asset_type"] == "building"].set_index("LocNumber")
    rain_b = pd.read_csv(c10.RAIN_BUILDINGS, dtype={"LocNumber": str}).set_index("LocNumber")
    n_sums = int(c10_rec["numbers"]["buildings"]["in_coastal_sums"])
    occ = ce["occupancy"].fillna("").astype(str).to_numpy(dtype=object)
    flags = np.array(
        [
            BASEMENT_WORDS.get(str(blds.at[x, "basement"]), "basement not stated")
            for x in ce["LocNumber"]
        ],
        dtype=object,
    )
    lots_ce = np.array([float(blds.at[x, "lot_bbl"]) for x in ce["LocNumber"]])
    concentration: dict[str, Any] = {}
    for s in SOURCES:
        e = ce[f"eal_{s}_usd"].to_numpy(float)
        padded = np.r_[e, np.zeros(max(n_sums - e.size, 0))]
        concentration[s] = {
            "of_buildings_in_sums": {
                f"top_{int(p * 100)}pct": bl.top_share(padded, p) for p in TOP_SHARES
            },
            "of_buildings_with_loss": {
                f"top_{int(p * 100)}pct": bl.top_share(e[e > 0], p) for p in TOP_SHARES
            },
            "by_occupancy": bc.shares_by(e, occ),
            "by_basement": bc.shares_by(e, flags),
            "lot": bc.lot_share(e, lots_ce, LOT_BBL),
            "eal_from_building_table_usd": float(e.sum()),
        }
    # the lot's share of rain and combined loss (rain per building: the rain study's buildings.csv)
    rb = rain_b[rain_b["eal_event_table"].notna()]
    rain_lots = np.array(
        [float(blds.at[x, "lot_bbl"]) if x in blds.index else np.nan for x in rb.index]
    )
    rain_lot = bc.lot_share(rb["eal_event_table"].to_numpy(float), rain_lots, LOT_BBL)
    lot_rows = []
    for s in SOURCES:
        lt = concentration[s]["lot"]
        comb_total = per_source[s]["rain"]["eal"] + per_source[s]["coastal"]["eal"]
        comb_lot = rain_lot["eal_usd"] + lt["eal_usd"]
        concentration[s]["lot_combined"] = {
            "eal_usd": comb_lot,
            "share": comb_lot / comb_total if comb_total else 0.0,
            "note": "rain on the lot from f6/buildings.csv eal_event_table, coastal from "
            "coastal_building_eal.csv; total the combined expected annual loss",
        }
        lot_rows.append(
            [
                s,
                LABELS[s],
                lt["buildings"],
                lt["eal_usd"],
                lt["share"],
                rain_lot["eal_usd"],
                rain_lot["share"],
                comb_lot,
                concentration[s]["lot_combined"]["share"],
            ]
        )

    # --- write the year table ---
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_text_atomic(COMBINED_YEARS, _csv(pd.concat(rows, ignore_index=True)))

    # --- checks ---
    worst_sum = max(per_source[s]["sum_rule_gap"] for s in SOURCES)
    rain_diffs = {
        "rain EAL of the expanded years against metrics.json": max(
            per_source[s]["rain_eal_vs_published"] for s in SOURCES
        ),
        "rain EAL of the study's runs against metrics.json": abs(
            rain_weighted["eal"] - published_eal
        ),
        "rain figures of the expanded years against the study's runs": max(
            per_source[s]["rain_vs_rain_study"] for s in SOURCES
        ),
    }
    worst_rain = max(rain_diffs.values())
    var_bad = sum(per_source[s]["var_below_part"] for s in SOURCES)
    pair_bad = sum(pairing.values())
    worst_c10 = max(per_source[s]["coastal_vs_c10_record"] for s in SOURCES)
    checks = [
        Check(
            "sum rule: combined expected annual loss is rain plus coastal",
            "|combined EAL - (rain EAL + coastal EAL)| over the combined EAL, each EAL CRC's mean "
            "of its own 1,000 years (risk.metrics.figures), largest over the "
            f"{len(SOURCES)} hazard sources "
            "(plan C11 pass rule: within 1 USD per million)",
            worst_sum <= SUM_RULE,
            worst_sum,
            SUM_RULE,
            unit="share (USD per USD)",
            note="per source: "
            + ", ".join(f"{s} {per_source[s]['sum_rule_gap']:.3g}" for s in SOURCES),
            figures=("side_by_side.png",),
        ),
        Check(
            "rain figures unchanged",
            "largest absolute difference between the rain building figures used here and the rain "
            "study's: expected annual loss against site/flood/data/f6/metrics.json "
            "(results.main.buildings_eal), and EAL, VaR, CVaR and the tools' 1-in-T at 10, 100 "
            "and 500 years of the 1,000 paired years against the same function on the study's "
            "150 weighted runs (plan C11 pass rule: difference 0; stop and ask otherwise)",
            worst_rain <= RAIN_LIMIT_USD,
            worst_rain,
            RAIN_LIMIT_USD,
            unit="USD",
            note="; ".join(f"{k}: {v:.6g} USD" for k, v in rain_diffs.items())
            + f". Rain runs read from {rain['source']}. The rain study publishes no VaR or CVaR "
            "for buildings alone (its VaR and CVaR are of buildings and substations together), "
            "so these are compared with its own function on its own runs",
            figures=("side_by_side.png",),
        ),
        Check(
            "rain building figure on the page equals the rain study's",
            "the page's rain building expected annual loss (page.json) against metrics.json",
            abs(page_eal - published_eal) <= PAGE_ROUNDING_USD,
            round(abs(page_eal - published_eal), 4),
            PAGE_ROUNDING_USD,
            unit="USD",
            note="the page rounds to 0.1 USD",
        ),
        Check(
            "combined VaR not below either part's",
            "levels (10, 100, 500 years) and sources at which the combined VaR (CRC) lies below "
            "the rain or the coastal VaR (plan C11 test)",
            var_bad == 0,
            var_bad,
            0,
            unit=f"level-part pairs, of {len(mx.RETURN_PERIODS) * 2 * len(SOURCES)}",
            figures=("exceedance.png",),
        ),
        Check(
            "every rain year used once",
            "rain years used more or fewer times than their run's weight in C10's pairing, summed "
            f"over runs and the {len(SOURCES)} sources (C6's permutation: each of the 1,000 "
            "rain years meets "
            "one coastal year)",
            pair_bad == 0,
            pair_bad,
            0,
            unit="year mismatches",
        ),
        Check(
            "coastal years reproduce C10's expected annual loss",
            "|EAL of C10's year table (losses written at six significant figures) - C10's "
            f"recorded EAL| over C10's EAL, largest over the {len(SOURCES)} sources",
            worst_c10 <= C10_ROUNDING,
            worst_c10,
            C10_ROUNDING,
            proposed=True,
            unit="share (USD per USD)",
            note="per source: "
            + ", ".join(f"{s} {per_source[s]['coastal_vs_c10_record']:.3g}" for s in SOURCES),
        ),
    ]
    after = c6_loss.digest()
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    checks.append(
        Check(
            "rain results on disk unchanged",
            "SHA-256 of every file under site/flood/data/f6, f7, f11 before and after this check "
            "(plan: rain results must not change)",
            not changed and bool(before),
            len(changed),
            0,
            unit="files changed",
            note=f"of {len(after)}; changed: {changed or 'none'}",
        )
    )
    passed = Record(id="c11", stage="C11", title="", checks=checks).passed

    # --- numbers and tables ---
    def fig_of(s: str, hz: str) -> dict[str, Any]:
        f = per_source[s][hz]
        return {
            "eal_usd": f["eal"],
            **{
                f"{k}_{t}": f["levels"][str(t)][k]
                for t in mx.RETURN_PERIODS
                for k in ("var_crc", "cvar_crc", "one_in_t_tools")
            },
        }

    side_cols = [
        "hazard_source",
        "label",
        "hazard",
        "eal_usd",
        *[f"{k}_{t}_usd" for t in mx.RETURN_PERIODS for k in ("var_crc", "cvar_crc")],
        *[f"one_in_{t}_tools_usd" for t in mx.RETURN_PERIODS],
    ]
    side_rows = []
    for s in SOURCES:
        for hz in bc.HAZARDS:
            f = per_source[s][hz]
            side_rows.append(
                [
                    s,
                    LABELS[s],
                    hz,
                    f["eal"],
                    *[
                        f["levels"][str(t)][k]
                        for t in mx.RETURN_PERIODS
                        for k in ("var_crc", "cvar_crc")
                    ],
                    *[f["levels"][str(t)]["one_in_t_tools"] for t in mx.RETURN_PERIODS],
                ]
            )
    bracket_rows = []
    for s in SOURCES:
        for t in mx.RETURN_PERIODS:
            b = per_source[s]["brackets"]["levels"][str(t)]
            bracket_rows.append([s, t, *b["events"], *b["full_dependence"], *b["independence"]])
    conc_rows = []
    for s in SOURCES:
        cs = concentration[s]
        conc_rows.append(
            [
                s,
                LABELS[s],
                cs["of_buildings_in_sums"]["top_1pct"]["share"],
                cs["of_buildings_in_sums"]["top_10pct"]["share"],
                cs["of_buildings_with_loss"]["top_1pct"]["share"],
                cs["of_buildings_with_loss"]["top_10pct"]["share"],
                cs["lot"]["share"],
            ]
        )
    occ_keys = list(dict.fromkeys(k for s in SOURCES for k in concentration[s]["by_occupancy"]))
    occ_rows = [
        [k, *[concentration[s]["by_occupancy"].get(k, {}).get("share", 0.0) for s in SOURCES]]
        for k in occ_keys
    ]
    base_keys = list(dict.fromkeys(k for s in SOURCES for k in concentration[s]["by_basement"]))
    base_rows = [
        [k, *[concentration[s]["by_basement"].get(k, {}).get("share", 0.0) for s in SOURCES]]
        for k in base_keys
    ]
    numbers = {
        "years": bl.YEARS,
        "pairing": "C10's table: coastal year i meets rain year perm[i] of C6's permutation "
        "(seed 20261130); rain and coastal independent year by year (plan default)",
        "rain": {
            "source": rain["source"],
            "published_buildings_eal_usd": published_eal,
            "page_buildings_eal_usd": page_eal,
            "figures_of_the_studys_runs": rain_weighted,
            "event_table_against_annual_losses_csv_largest_relative_difference": csv_gap,
            "buildings_in_sums": rain["components"],
            "note": "the rain study publishes expected annual loss for buildings alone; its VaR "
            "and CVaR (metrics.json results.main.families) are of buildings and substations "
            "together, so the buildings' own are computed here by its function on its runs",
        },
        "by_source": {
            s: {
                "label": LABELS[s],
                **{hz: fig_of(s, hz) for hz in bc.HAZARDS},
                "brackets": per_source[s]["brackets"],
                "sum_rule_gap": per_source[s]["sum_rule_gap"],
                "coastal_eal_c10_record_usd": per_source[s]["coastal_eal_c10_record_usd"],
                "years_with_rain_loss": per_source[s]["years_with_rain_loss"],
                "years_with_coastal_loss": per_source[s]["years_with_coastal_loss"],
                "years_with_both": per_source[s]["years_with_both"],
            }
            for s in SOURCES
        },
        "concentration": concentration,
        "lot": {
            "lot_bbl": str(LOT_BBL),
            "why": "coastal_questions.md Q49 to Q53: most of the largest coastal contributors "
            "stand on this MapPLUTO lot (class T2); its share is read from the data here",
            "rain": rain_lot,
        },
        "hazard_sources": {"order": list(SOURCES), "labels": LABELS, "note": GAUGE_NOTE},
        "central_range": {
            "sources": list(c10.CENTRAL),
            "rule": "decision D9 (owner, 1 Dec 2026): the district figure for buildings is the "
            "range across the central readings, not one headline",
            **{
                hz: {
                    "eal_usd": {s: per_source[s][hz]["eal"] for s in c10.CENTRAL},
                    "sentence": c10.range_sentence(
                        {s: per_source[s][hz]["eal"] for s in SOURCES}, RANGE_WORDS[hz]
                    ),
                }
                for hz in ("coastal", "combined")
            },
        },
    }
    curves = {s: per_source[s]["_years"] for s in SOURCES}
    figs = figures(curves, per_source, concentration, word(passed))
    meta = {
        "disclaimer": DISCLAIMER,
        "generated_by": "python -m flood_lab.checks.c11_buildings_combined",
        "files": {
            COMBINED_YEARS.name: {
                "rows": "one per synthetic year (1..1000) and hazard source, as C10's table",
                "columns": {
                    "rain_year_id": "the rain year this coastal year is paired with (C10, C6)",
                    "rain_event_id": "its run in site/flood/data/f6/annual_losses.csv",
                    "level_m": "C10's annual-maximum still-water level, m NAVD88",
                    "rain_loss_usd": "the rain study's district building loss of that run, 2026 "
                    "USD (its event-loss table)",
                    "coastal_loss_usd": "C10's district coastal building loss of the year",
                    "combined_loss_usd": "rain plus coastal",
                },
            }
        },
        "hazard_sources": GAUGE_NOTE,
    }
    write_json_atomic(METADATA, meta, indent=1, sort_keys=True)

    notes = [
        "District figures (decision D9): "
        + c10.range_sentence(
            {s: per_source[s]["combined"]["eal"] for s in SOURCES}, RANGE_WORDS["combined"]
        )
        + " "
        + c10.range_sentence(
            {s: per_source[s]["coastal"]["eal"] for s in SOURCES}, RANGE_WORDS["coastal"]
        ),
        "Rain plus coastal for buildings, year by year (plan C11): each of C10's 1,000 coastal "
        "years is added to the rain year C6's permutation pairs it with; rain and coastal are "
        "independent year by year (a plan default). Expected annual loss, VaR and CVaR at the "
        "rain study's levels (1 in 10, 100, 500 years) are CRC's, by the rain study's "
        "risk.metrics.figures; brackets by its risk.metrics.bracket_figures with two components, "
        "rain and coastal (full dependence, this pairing, and independence by resampling).",
        "Rain and coastal building depths are not the same measure: rain keeps rule D-1 (deepest "
        "1 m pixel of the wall band), coastal uses decision D7 (level at the building less the "
        "band's median ground). Their losses are added, not their depths.",
        "Coastal year losses are read from C10's year table, which writes losses at six "
        "significant figures (levels at full precision since decision D8); the coastal VaR "
        "and CVaR carry that rounding (its expected annual loss is "
        "checked against C10's record). Rain year losses are the rain study's event-loss table "
        "at full precision.",
        "Joint tail understated: rain and surge are drawn independently, so years in which one "
        "storm brings both are too rare in the table (plan, future improvements).",
        "The coastal loss is concentrated on one MapPLUTO lot (3020230001; coastal_questions.md "
        "Q49 to Q53); its share per source is in numbers.concentration and the 'lot' table, "
        "read from the data. Occupancy is the exposures' (NSI) label: 40 buildings on that lot "
        "carry RES5 although the lot is class T2 (coastal_questions.md Q52), so the RES5 share "
        "mostly measures that lot.",
        GAUGE_NOTE,
        "Still water only; waves excluded. Screening grade.",
        DISCLAIMER,
    ]
    params = [
        Parameter("synthetic years", bl.YEARS, "I", "C6's FR-8 years"),
        Parameter(
            "risk levels, return periods in years",
            list(mx.RETURN_PERIODS),
            "I",
            "risk.metrics.RETURN_PERIODS (the rain study's)",
        ),
        Parameter("sum rule, USD per USD", SUM_RULE, "I", "plan C11"),
        Parameter("rain figures, largest difference, USD", RAIN_LIMIT_USD, "I", "plan C11"),
        Parameter("bracket samples", mx.BRACKET_SAMPLES, "P", "risk.metrics (the rain study's)"),
        Parameter(
            "lot named by Q49 to Q53 (MapPLUTO BBL)", str(LOT_BBL), "I", "coastal_questions.md Q50"
        ),
    ]
    inputs = [
        Input.of(COASTAL_YEARS, root=paths.ROOT),
        Input.of(COASTAL_EAL, root=paths.ROOT),
        Input.of(C10_RECORD, root=paths.ROOT),
        Input.of(c10.RAIN_YEARS, root=paths.ROOT),
        Input.of(c10.RAIN_METRICS, root=paths.ROOT),
        Input.of(c10.RAIN_BUILDINGS, root=paths.ROOT),
        Input.of(c10.RAIN_PAGE, root=paths.ROOT),
        Input.of(el.EXPOSURES, root=paths.ROOT),
    ]
    if RAIN_EVENT_TABLE.exists():
        inputs.append(Input.of(RAIN_EVENT_TABLE, root=paths.ROOT))
    Record(
        id="c11",
        stage="C11",
        title="Rain plus coastal for buildings: year-loss table, VaR and CVaR",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables={
            "side_by_side": {
                "columns": side_cols,
                "rows": side_rows,
                "note": "buildings as a class, district totals, 2026 USD; VaR and CVaR are CRC's "
                "(risk.metrics.figures); one_in_T_tools the tools' convention",
            },
            "brackets": {
                "columns": [
                    "hazard_source",
                    "return_period_y",
                    "var_this_pairing_usd",
                    "cvar_this_pairing_usd",
                    "var_full_dependence_usd",
                    "cvar_full_dependence_usd",
                    "var_independence_usd",
                    "cvar_independence_usd",
                ],
                "rows": bracket_rows,
            },
            "concentration": {
                "columns": [
                    "hazard_source",
                    "label",
                    "top_1pct_of_buildings_in_sums",
                    "top_10pct_of_buildings_in_sums",
                    "top_1pct_of_buildings_with_loss",
                    "top_10pct_of_buildings_with_loss",
                    f"share_on_lot_{LOT_BBL}",
                ],
                "rows": conc_rows,
                "note": "shares of coastal expected annual loss",
            },
            "lot": {
                "columns": [
                    "hazard_source",
                    "label",
                    "buildings_in_sums_on_lot",
                    "coastal_eal_on_lot_usd",
                    "coastal_share",
                    "rain_eal_on_lot_usd",
                    "rain_share",
                    "combined_eal_on_lot_usd",
                    "combined_share",
                ],
                "rows": lot_rows,
                "note": f"MapPLUTO lot {LOT_BBL} (coastal_questions.md Q49 to Q53)",
            },
            "coastal_share_by_occupancy": {"columns": ["occupancy", *SOURCES], "rows": occ_rows},
            "coastal_share_by_basement": {
                "columns": ["basement (exposures.csv)", *SOURCES],
                "rows": base_rows,
            },
        },
        checks=checks,
        figures=figs,
        notes=notes,
    ).write(paths.RECORDS)
    print(
        json.dumps(
            {
                "c11": word(passed),
                "eal": {
                    s: {hz: round(per_source[s][hz]["eal"]) for hz in bc.HAZARDS} for s in SOURCES
                },
                "rain_diffs": rain_diffs,
                "sum_rule": worst_sum,
            }
        )
    )
    return 0


# --- figures -------------------------------------------------------------------------------------


def _save_fig(fig, name: str) -> str:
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


def figures(curves, per_source, concentration, verdict) -> list[str]:
    plt = c10._plt()
    out = []
    tail = f"Verdict C11: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER
    source = (
        "Sources: rain, the F6 building event-loss table (rule D-1 depths); coastal, C10's year "
        f"table (D7 depths, {len(SOURCES)} hazard sources); paired year by year by C6's "
        "permutation, "
        "independent. Figures by the rain study's risk.metrics.figures (CRC)."
    )

    # 1. exceedance: rain, coastal and combined, one panel per source
    nrow = int(np.ceil(len(SOURCES) / 2))
    fig, axes = plt.subplots(nrow, 2, figsize=(12, 4.3 * nrow), sharex=True, sharey=True)
    for ax in axes.ravel()[len(SOURCES) :]:
        ax.set_axis_off()
    for ax, s in zip(axes.ravel(), SOURCES, strict=False):
        for hz in bc.HAZARDS:
            ex = bc.exceedance(curves[s][hz])
            ax.step(
                ex["return_period_y"],
                ex["loss"] / 1e6,
                where="post",
                color=COLOURS[hz],
                ls=STYLES[hz],
                lw=1.8 if hz == "combined" else 1.3,
                label=f"{hz} (expected annual loss ${per_source[s][hz]['eal'] / 1e6:,.2f} M)",
            )
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(bottom=0.1)
        ax.grid(alpha=0.3, which="both")
        ax.set_title(f"Hazard source: {LABELS[s]}", fontsize=10)
        ax.legend(fontsize=7.5, loc="upper left")
    for ax in axes.ravel()[max(0, len(SOURCES) - 2) : len(SOURCES)]:
        ax.xaxis.set_tick_params(labelbottom=True)
        ax.set_xlabel("Return period, years (rank k of 1,000 synthetic years at 1,000 / k)")
    fig.supylabel("District building loss in the year, USD million (2026), log scale")
    fig.suptitle(
        "District buildings: rain, coastal and rain plus coastal, exceedance by hazard source "
        "(years below 0.1 USD million not drawn)",
        fontsize=11,
    )
    bottom = c10._footer(fig, [source, GAUGE_NOTE, tail])
    fig.tight_layout(rect=(0, bottom, 1, 0.97))
    out.append(_save_fig(fig, "exceedance.png"))

    # 2. the side-by-side table
    fig, ax = plt.subplots(figsize=(13, 1.2 + 0.24 * 3 * len(SOURCES)))
    ax.axis("off")
    head = [
        "source",
        "hazard",
        "EAL",
        *[f"VaR {t}" for t in mx.RETURN_PERIODS],
        *[f"CVaR {t}" for t in mx.RETURN_PERIODS],
    ]
    cells = []
    for s in SOURCES:
        for hz in bc.HAZARDS:
            f = per_source[s][hz]
            cells.append(
                [
                    LABELS[s] if hz == "rain" else "",
                    hz,
                    f"{f['eal'] / 1e6:,.2f}",
                    *[f"{f['levels'][str(t)]['var_crc'] / 1e6:,.1f}" for t in mx.RETURN_PERIODS],
                    *[f"{f['levels'][str(t)]['cvar_crc'] / 1e6:,.1f}" for t in mx.RETURN_PERIODS],
                ]
            )
    widths = [0.2, 0.08] + [0.09] * 7
    tb = ax.table(
        cellText=cells, colLabels=head, loc="upper center", cellLoc="right", colWidths=widths
    )
    tb.auto_set_font_size(False)
    tb.set_fontsize(7.5)
    tb.scale(1, 1.25)
    ax.set_title(
        "District buildings, USD million (2026): expected annual loss, VaR and CVaR (CRC) at "
        "1 in 10, 100 and 500 years",
        fontsize=10,
    )
    bottom = c10._footer(fig, [source, tail])
    fig.tight_layout(rect=(0, bottom, 1, 1))
    out.append(_save_fig(fig, "side_by_side.png"))

    # 3. concentration: occupancy shares and the lot's share per source
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.6))
    keys = list(dict.fromkeys(k for s in SOURCES for k in concentration[s]["by_occupancy"]))[:8]
    width = 0.8 / len(SOURCES)
    x = np.arange(len(keys))
    for k, s in enumerate(SOURCES):
        vals = [concentration[s]["by_occupancy"].get(o, {}).get("share", 0.0) for o in keys]
        a1.bar(x + k * width, vals, width, color=c10.COLOURS[s], label=LABELS[s])
    a1.set_xticks(x + 0.4 - width / 2, keys, fontsize=8, rotation=30)
    a1.set_ylabel("Share of coastal expected annual loss")
    a1.set_title("By occupancy (the eight largest)", fontsize=10)
    a1.legend(fontsize=7)
    names = ["top 1% of buildings", "top 10% of buildings", "lot 3020230001"]
    x2 = np.arange(len(names))
    for k, s in enumerate(SOURCES):
        cs = concentration[s]
        vals = [
            cs["of_buildings_in_sums"]["top_1pct"]["share"],
            cs["of_buildings_in_sums"]["top_10pct"]["share"],
            cs["lot"]["share"],
        ]
        a2.bar(x2 + k * width, vals, width, color=c10.COLOURS[s], label=LABELS[s])
    a2.set_xticks(x2 + 0.4 - width / 2, names, fontsize=8)
    a2.set_ylim(0, 1)
    a2.set_title("Largest buildings (of those in the coastal sums) and one lot", fontsize=10)
    fig.suptitle("Which buildings carry the coastal loss", fontsize=11)
    bottom = c10._footer(
        fig,
        [
            "Source: C10's coastal_building_eal.csv; exposures.csv (basement flag, MapPLUTO lot).",
            tail,
        ],
    )
    fig.tight_layout(rect=(0, bottom, 1, 0.95))
    out.append(_save_fig(fig, "concentration.png"))
    return out


if __name__ == "__main__":
    raise SystemExit(main())
