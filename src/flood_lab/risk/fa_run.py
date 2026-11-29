"""FA1-FA4: the lead substation as three components, through CRC (CH-11; demo plan DP6).

    uv run --extra flood python -m flood_lab.risk.fa_run

Each component of Hudson Avenue (S-383102724) is one exposure of a CRC event-loss table: its
value is its share of the site's mid value [P] (main: shares from MISO MTEP24 unit costs, an
assumption, MISO Midcontinent unit costs, not a New York provider; sensitivity: equal
thirds), its impact is its own tabulated curve (``crc_adapter.impact`` ->
``Impact.tabulated``), and its intensity is the site's lead depth in each catalogue run, the
same depth F6 and F7 read (after the dry threshold ``catalogue.WET_M``). CRC evaluates each
component's damage ratio and multiplies by its value (``EventLossTable.from_intensities``); the
extension sums the components of a year, which is the value-weighted sum of component damage
(FA2); CRC gives every mean (``AnnualLosses.distribution``).

The single-curve reference is F6's own table for the site (``event_loss.substation_tables``).
FA3 compares the two per synthetic year, for every curve family, both rules of ``components``
and both share sets; FA4 raises one component (or all three) by the F7 FM1 heights.

Writes ``site/flood/data/fa/``: ``components.csv`` (the three components with tags, one row per
share set), ``shares.json`` (the MISO-based shares: equipment list, unit costs, sweep, the
Table 4.2-2 rebuild), ``results.csv`` (share set x rule x family x measure: EAL, avoided EAL,
break-even), ``annual.csv`` (loss per
run, whole asset and single curve), ``metrics.json`` (recombination, the F7 reconciliation, the
curves for the figures).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa

from crc_event_loss import EventLossTable, Exposure
from flood_lab import paths
from flood_lab.hazard import catalogue
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import component_shares as cshares
from flood_lab.risk import components as comp
from flood_lab.risk import crc_adapter, f7_run
from flood_lab.risk import event_loss as el
from flood_lab.risk import metrics as mx
from lab_common.io import write_json_atomic, write_text_atomic

OUT = paths.SITE / "data" / "fa"
F7_DATA = paths.SITE / "data" / "f7"
LEAD = f7_run.LEAD
VALUE_COLUMN = "value_mid_usd_2026"
#: the life of FM1 (F7, f7-assumptions.md) [P]
LIFE = bc.LIVES["FM1"]
SEP = "#"
#: installed transformer MVA for the share figure (4 units, any size) [P]
MVA_TOTAL = tuple(float(x) for x in range(0, 801, 25))


def component_id(site: str, name: str) -> str:
    return f"{site}{SEP}{name}"


def composite_table(
    cat: el.Catalogue,
    depth: np.ndarray,
    site: str,
    value: float,
    curves: dict[str, list],
    *,
    label: str,
    components=comp.COMPONENTS,
) -> EventLossTable:
    """The event-loss table of one composite asset: one exposure per component (value = share x
    site value, impact = the component's curve), every run with depth > 0 a row per component.
    ``depth`` is the site's depth per run after the dry threshold."""
    comp.check_shares(components)
    exposures = tuple(
        Exposure(component_id(site, c.name), c.share * value, c.name) for c in components
    )
    impacts = {
        c.name: crc_adapter.impact(
            {"id": c.name, "datum": "above ground", "points": [list(p) for p in curves[c.name]]}
        )
        for c in components
    }
    rows = [
        (cat.labels[i], component_id(site, c.name), float(depth[i]))
        for i in range(len(cat.labels))
        if depth[i] > 0
        for c in components
    ]
    intensities = pa.table(
        {
            "event_id": pa.array([r[0] for r in rows], pa.string()),
            "component_id": pa.array([r[1] for r in rows], pa.string()),
            "value": pa.array([r[2] for r in rows], pa.float64()),
        }
    )
    return EventLossTable.from_intensities(
        cat.events,
        intensities,
        intensity=crc_adapter.DEPTH,
        exposures=exposures,
        impacts=impacts,
        currency=el.CURRENCY,
        valuation_basis=el.VALUATION,
        label=label,
    )


def per_year(annual, n: int, cid: str) -> np.ndarray:
    return np.asarray(annual.components.get(cid, np.zeros(n)), float)


def recombination(whole: np.ndarray, single: np.ndarray) -> dict[str, float]:
    d = whole - single
    scale = np.maximum(np.abs(single), 1.0)
    return {
        "max_abs_difference_usd": float(np.max(np.abs(d))),
        "max_rel_difference": float(np.max(np.abs(d) / scale)),
        "whole_over_single_total": float(whole.sum() / single.sum()) if single.sum() else 1.0,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    t0 = time.perf_counter()

    root = el.root_default()
    cat = el.read_catalogue(root)
    depths = el.read_depths(root, cat)
    exposures = el.read_exposures()
    curves = crc_adapter.load()
    entries = {e["id"]: e for e in curves["substation_curves"]}
    mass = cat.weights / float(cat.m)
    wet = catalogue.WET_M
    j = depths.site_ids.index(LEAD)
    depth = np.where(depths.lead[:, j] < wet, 0.0, depths.lead[:, j])
    n = len(cat.labels)
    value = float(exposures.set_index("LocNumber").loc[LEAD, VALUE_COLUMN])
    choice = el.substation_choice(exposures)[LEAD]

    single_tables = el.substation_tables(
        cat, exposures, depths.lead, depths.site_ids, dry_below_m=wet, value_column=VALUE_COLUMN
    )
    rows: list[dict[str, Any]] = []
    annual_cols: dict[str, np.ndarray] = {"run": np.array(cat.labels), "mass": mass}
    annual_cols["lead_depth_m"] = depth
    recomb: dict[str, Any] = {}
    curves_out: dict[str, Any] = {}
    measures_list = [("baseline", "none", 0.0)] + [
        (f"raise_{t}_{h:g}", t, h) for h in comp.RAISE_M for t in ("site", *comp.NAMES)
    ]
    for fam in el.FAMILIES:
        cid = choice[fam]
        single_annual = el.annual(single_tables[fam])
        single = per_year(single_annual, n, LEAD)
        single_eal = mx.mean_of(single_annual.component_distribution(LEAD))
        annual_cols[f"single|{fam}"] = single
        curves_out[fam] = {"curve_id": cid, "single": entries[cid]["points"]}
        for rule, sset in [(r, k) for k in comp.SHARE_SETS for r in comp.RULES]:
            components = comp.components_for(sset)
            base_curves = comp.component_curves(entries[cid]["points"], rule)
            curves_out[fam][rule] = base_curves
            eal_base = None
            for name, target, h in measures_list:
                cv = base_curves if target == "none" else comp.with_raise(base_curves, target, h)
                tab = composite_table(
                    cat,
                    depth,
                    LEAD,
                    value,
                    cv,
                    label=f"{LEAD} components, {fam}, {rule}, {sset}, {name}",
                    components=components,
                )
                a = el.annual(tab)
                whole = np.asarray(a.totals, float)
                eal = mx.mean_of(a.distribution())
                parts = {
                    c: mx.mean_of(a.component_distribution(component_id(LEAD, c)))
                    for c in comp.NAMES
                }
                if target == "none":
                    eal_base = eal
                    annual_cols[f"whole|{fam}|{rule}|{sset}"] = whole
                    recomb[f"{fam}|{rule}|{sset}"] = {
                        **recombination(whole, single),
                        "eal_whole": eal,
                        "eal_single": single_eal,
                        "eal_sum_of_components": float(sum(parts.values())),
                    }
                row = {
                    "family": fam,
                    "curve_id": cid,
                    "rule": rule,
                    "shares": sset,
                    "measure": name,
                    "target": target,
                    "raise_m": h,
                    "value_usd_2026": value,
                    "eal": eal,
                    **{f"eal_{c}": parts[c] for c in comp.NAMES},
                    "eal_single_curve": single_eal,
                    "avoided_eal": eal_base - eal,
                }
                for r in bc.RATES:
                    for tag, years in (("main", LIFE.main), ("low", LIFE.low), ("high", LIFE.high)):
                        row[f"break_even_{r:g}_{tag}"] = bc.break_even(eal_base - eal, r, years)
                rows.append(row)
    results = pd.DataFrame(rows)

    # --- F7 reconciliation: whole-site raise under the shared rule = F7's FM1 -------------------
    f7 = pd.read_csv(F7_DATA / "substation_measures.csv")
    f7 = f7[(f7.LocNumber == LEAD) & (f7.value_level == "mid")]
    f7_check = {}
    for h in comp.RAISE_M:
        for fam in el.FAMILIES:
            got = results[
                (results.family == fam)
                & (results.rule == "shared")
                & (results.shares == comp.MAIN_SHARES)
                & (results.measure == f"raise_site_{h:g}")
            ]["avoided_eal"].iloc[0]
            want = f7[(f7.family == fam) & (f7.measure == f"FM1_h{h:g}")]["avoided_eal"].iloc[0]
            f7_check[f"{fam}|{h:g}"] = {"fa": float(got), "f7": float(want)}

    # --- one-component share sweep (FA-R1): avoided EAL of a raise of one component whose share
    # is s, through CRC at each s (the other two share 1 - s equally) -----------------------
    sweep = {}
    shares = tuple(
        sorted({0.0, 0.1, 0.2, 1 / 3, 0.5, 0.7, 0.9, 1.0, *comp.SHARE_SETS["miso"].values()})
    )
    fam = f7_run.REFERENCE_FAMILY
    base_curves = comp.component_curves(entries[choice[fam]]["points"], "shared")
    for target in comp.NAMES:
        for h in comp.RAISE_M:
            vals = []
            for s in shares:
                rest = (1.0 - s) / 2
                cs = tuple(
                    comp.Component(
                        c.name,
                        c.label,
                        c.height_m,
                        c.height_tag,
                        c.height_source,
                        s if c.name == target else rest,
                        "P",
                    )
                    for c in comp.COMPONENTS
                )
                e0 = mx.mean_of(
                    el.annual(
                        composite_table(
                            cat, depth, LEAD, value, base_curves, label="s", components=cs
                        )
                    ).distribution()
                )
                e1 = mx.mean_of(
                    el.annual(
                        composite_table(
                            cat,
                            depth,
                            LEAD,
                            value,
                            comp.with_raise(base_curves, target, h),
                            label="s",
                            components=cs,
                        )
                    ).distribution()
                )
                vals.append(e0 - e1)
            sweep[f"{target}|{h:g}"] = vals

    ctab = pd.DataFrame(
        [
            {
                "shares": sset,
                "main": sset == comp.MAIN_SHARES,
                "component": c.name,
                "label": c.label,
                "height_m": c.height_m,
                "height_tag": c.height_tag,
                "height_source": c.height_source,
                "share": c.share,
                "share_tag": c.share_tag,
                "share_source": comp.SHARE_SOURCES[sset],
                "value_usd_2026": c.share * value,
                "value_tag": "P",
            }
            for sset in comp.SHARE_SETS
            for c in comp.components_for(sset)
        ]
    )
    shares_doc = {
        "label": cshares.ASSUMPTION_LABEL,
        "source": "MISO Transmission Cost Estimation Guide for MTEP24 (facts file "
        f"{cshares.FACTS_FILE}, facts miso_mtep24_*)",
        "equipment_list": {
            "positions": cshares.MAIN.positions,
            "arrangement": cshares.MAIN.arrangement,
            "transformers": cshares.MAIN.transformers,
            "mva_each": cshares.MAIN.mva_each,
            "low_side_feeders": cshares.MAIN.low_side_feeders,
            "tags": "P",
            "notes": cshares.MAIN_NOTES,
        },
        "quantities": cshares.quantities(cshares.MAIN),
        "unit_costs_138kv_usd": {
            **{k: cshares.unit_cost(k) for k in cshares.UNIT_ROWS},
            "power_transformer_per_mva": cshares.transformer_per_mva(),
        },
        "component_of": cshares.COMPONENT_OF,
        "allocated_pro_rata": list(cshares.COMMON_ITEMS),
        "direct_costs_usd": cshares.direct_costs(cshares.MAIN),
        "shares": cshares.shares(cshares.MAIN),
        "price_year": "one guide, one dollar basis, one escalation rate (5%): the year cancels "
        "in the ratios",
        "sweep": cshares.sweep(),
        "mva_total": list(MVA_TOTAL),
        "mva_curve": cshares.mva_curve(list(MVA_TOTAL)),
        "table_4_2_2_rebuild": {
            f"{p}|{a}": cshares.rebuild_table_4_2_2(p, a)
            for p in (4, 6)
            for a in cshares.ARRANGEMENTS
        },
    }
    metrics = {
        "lead": {
            "id": LEAD,
            "value_mid_usd_2026": value,
            "value_tag": "P",
            "max_depth_m": float(depth.max()),
            "wet_years_share": float(mass[depth > 0].sum()),
        },
        "catalogue": {"runs": n, "M": int(cat.m)},
        "families": dict(choice),
        "recombination": recomb,
        "recombine_rtol": comp.RECOMBINE_RTOL,
        "f7_reconciliation": f7_check,
        "share_sweep": {"family": fam, "shares": list(shares), "avoided_eal": sweep},
        "share_sets": comp.SHARE_SETS,
        "main_shares": comp.MAIN_SHARES,
        "curves": curves_out,
        "life_y": [LIFE.main, LIFE.low, LIFE.high],
        "rates": list(bc.RATES),
        "seconds": round(time.perf_counter() - t0, 1),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    write_text_atomic(args.out / "components.csv", ctab.to_csv(index=False, float_format="%.12g"))
    write_text_atomic(args.out / "results.csv", results.to_csv(index=False, float_format="%.12g"))
    write_text_atomic(
        args.out / "annual.csv", pd.DataFrame(annual_cols).to_csv(index=False, float_format="%.12g")
    )
    write_json_atomic(args.out / "metrics.json", metrics)
    write_json_atomic(args.out / "shares.json", shares_doc)
    print(json.dumps({"out": str(args.out), "seconds": metrics["seconds"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
