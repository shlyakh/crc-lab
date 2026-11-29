"""F7: measures, outage and benefit-cost from the F6 event-loss tables (FM1-FM8; plan F7 steps 1-4).

    uv run --extra flood python -m flood_lab.risk.f7_run

Every measure is a modified damage curve (``measures``), turned into a CRC impact by the same
route as F6 (``crc_adapter.impact`` -> ``Impact.tabulated``) and evaluated by CRC at the same
depths inside the same event-loss tables (``event_loss.substation_tables`` and
``event_loss.building_table``, given the modified impacts). The extension sums the losses per
synthetic year; the expected annual loss with and without the measure is CRC's mean
(``AnnualLosses.distribution``); the avoided loss is the difference. Benefit-cost arithmetic is in
``benefit_cost``. No measure cost, customer count or value of lost load is used anywhere.

Writes ``site/flood/data/f7/``: ``substation_measures.csv`` (site x family x measure x value
level), ``buildings_fm8.csv`` (one row per building in the sums), ``annual_avoided.csv`` (per run),
``metrics.json`` (identity and step tests, outage, break-even, ratio distributions, tornado, FM7
grid, exceedance points) and ``curves_modified.json`` (the modified tables, for the figures).
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

import crc_framework as cf
import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.hazard import catalogue
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import crc_adapter, measures
from flood_lab.risk import event_loss as el
from flood_lab.risk import metrics as mx
from lab_common.io import write_json_atomic, write_text_atomic

OUT = paths.SITE / "data" / "f7"
#: the lead asset by the demo plan's rule (§4): greatest modelled depth in the Ida replay among
#: the substation sites (F3 record f3-model after CH-21: Hudson Avenue 0.415 m, Farragut 0.390 m;
#: both meet the 0.3 m rule of demo-concerns §2). Farragut is kept beside it (Yuri, 2026-11-26).
LEAD = "S-383102724"
SECOND = "S-339711332"
IDA_LEAD_DEPTH_M = {"S-383102724": 0.415, "S-339711332": 0.390}
#: reference curve family for the tornado and the one-pager: Nirandjan F2, as F6's
#: sensitivities and bootstrap [P]; the bar "curve family" spans all four
REFERENCE_FAMILY = "low"
#: the substation measures: (name, kind, height m); zero heights are the identity cases (FM6)
SUB_MEASURES = (
    ("FM1_h0", "FM1", 0.0),
    ("FM1_h0.3", "FM1", 0.3),
    ("FM1_h0.9", "FM1", 0.9),
    ("FM2_H0", "FM2", 0.0),
    ("FM2_H1.2", "FM2", measures.FM2_HEIGHT_M),
)
FM8_HEIGHTS = (0.0, *measures.FM8_SWEEP_M)
#: ratio across synthetic years (FM4): lives drawn and seed [P]
LIFE_DRAWS = 20_000
LIFE_SEED = 20261128
#: FM6: machine precision for the identity, relative to the baseline loss (absolute below 1 $)
IDENTITY_RTOL = 1e-12
#: FM6: no loss rises; allowance for rounding in CRC's interpolation of a shifted table ($)
RISE_ATOL = 1e-6
#: axes of the FM7 grid: replacement value and measure cost, USD; an axis range, not an estimate
VALUE_AXIS = (1e6, 1e9)
COST_AXIS = (1e4, 1e8)


def modified(points: list, kind: str, height: float, reading: str = "zero") -> list:
    if kind == "FM1":
        return measures.raise_equipment(points, height)
    if kind == "FM2":
        return measures.perimeter_wall(points, height)
    if kind == "FM8":
        return measures.dry_floodproof(points, height, reading)
    raise ValueError(kind)


def impacts_for(entries: list[dict], kind: str, height: float, reading: str = "zero") -> dict:
    """Modified CRC impacts, keyed by the baseline curve id (the tables keep their curve ids)."""
    out = {}
    for e in entries:
        entry = dict(e, points=[list(p) for p in modified(e["points"], kind, height, reading)])
        out[e["id"]] = crc_adapter.impact(entry)
    return out


def eal(annual) -> float:
    return mx.mean_of(annual.distribution())


def component_eal(annual, cid: str) -> float:
    return mx.mean_of(annual.component_distribution(cid))


def compare(base, other) -> dict[str, float]:
    """Largest difference per year and component, ``other - base`` (aligned by component id)."""
    worst_abs, worst_rel, worst_rise = 0.0, 0.0, -math.inf
    for c, v in base.components.items():
        w = other.components.get(c, np.zeros_like(v))
        d = np.asarray(w) - np.asarray(v)
        worst_abs = max(worst_abs, float(np.max(np.abs(d))))
        scale = np.maximum(np.abs(v), 1.0)
        worst_rel = max(worst_rel, float(np.max(np.abs(d) / scale)))
        worst_rise = max(worst_rise, float(np.max(d)))
    extra = set(other.components) - set(base.components)
    for c in extra:  # a component only the measure has: its whole loss is a rise
        worst_rise = max(worst_rise, float(np.max(np.asarray(other.components[c]))))
    return {
        "max_abs_difference": worst_abs,
        "max_rel_difference": worst_rel,
        "max_rise": worst_rise,
        "components": len(base.components),
        "components_only_in_measure": len(extra),
    }


def step_reads(points: list, height: float, kind: str, reading: str = "zero") -> dict:
    """CRC reads of a modified table on both sides of its step at ``height`` (FM2, FM8)."""
    mod = modified(points, kind, height, reading)
    impact = crc_adapter.impact({"id": "x", "datum": "above ground", "points": mod})
    base = crc_adapter.impact({"id": "b", "datum": "above ground", "points": points})
    at = [height - 0.0005, height, height + measures.STEP_M, height + 0.002]
    got = [float(x) for x in impact.evaluate(at)]
    want = [float(x) for x in base.evaluate(at)]
    return {"depths": at, "measure": got, "baseline": want}


def outage(lead: np.ndarray, mass: np.ndarray, site_ids: list[str]) -> dict[str, Any]:
    """Annual probability that each site is out (FM5, Hazus 4 ft + 0.1 ft), from CRC's
    distribution of the year's lead depth (one storm a year: also the expected outage events a
    year), with and without each measure."""
    out: dict[str, Any] = {}
    cases = [("baseline", "baseline", 0.0)] + [(n, k, h) for n, k, h in SUB_MEASURES if h > 0]
    for j, loc in enumerate(site_ids):
        law = cf.Distribution.discrete(lead[:, j].tolist(), mass.tolist())
        row = {"max_lead_depth_m": float(lead[:, j].max())}
        for name, kind, h in cases:
            thr = bc.outage_depth(kind, h)
            p = float(np.asarray(law.exceedance([thr]), float)[0])
            row[name] = {"outage_depth_m": thr, "annual_probability": p, "events_per_year": p}
        out[loc] = row
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--bootstrap", type=int, default=mx.BOOTSTRAP_N)
    args = ap.parse_args(argv)
    t_start = time.perf_counter()

    root = el.root_default()
    cat = el.read_catalogue(root)
    fp = el.study_footprints(root)
    depths = el.read_depths(root, cat, fp["doitt_id"].tolist())
    exposures = el.read_exposures()
    detail = pd.read_csv(root / el.BUILDINGS_DETAIL, dtype=str)
    curves = crc_adapter.load()
    w, m = cat.weights, float(cat.m)
    mass = w / m
    wet = catalogue.WET_M
    assets = pd.read_csv(el.ASSETS, low_memory=False).set_index("LocNumber")
    site_name = {}
    for loc in depths.site_ids:
        label = assets.loc[loc].get("LocName") if loc in assets.index else None
        site_name[loc] = str(label) if isinstance(label, str) and label else f"unnamed ({loc})"

    # --- substations: every family, measure and value level ------------------------------------
    sub_entries = curves["substation_curves"]
    sub_rows = []
    annual_cols: dict[str, np.ndarray] = {"mass": mass}
    identity: dict[str, Any] = {}
    rises: dict[str, Any] = {}
    values = exposures.set_index("LocNumber")
    base_tables = {}
    for level in el.VALUE_LEVELS:
        col = f"value_{level}_usd_2026"
        base = el.substation_tables(
            cat, exposures, depths.lead, depths.site_ids, dry_below_m=wet, value_column=col
        )
        base_annual = {f: el.annual(t) for f, t in base.items()}
        base_tables[level] = base_annual
        for name, kind, h in SUB_MEASURES:
            imp = impacts_for(sub_entries, kind, h)
            tabs = el.substation_tables(
                cat,
                exposures,
                depths.lead,
                depths.site_ids,
                dry_below_m=wet,
                value_column=col,
                impacts=imp,
                label_suffix=f", {name}",
            )
            for fam, t in tabs.items():
                a = el.annual(t)
                b = base_annual[fam]
                cmp = compare(b, a)
                key = f"{name}|{fam}|{level}"
                if h == 0:
                    identity[f"substations|{key}"] = cmp
                rises[f"substations|{key}"] = cmp["max_rise"]
                for loc in b.components:
                    e0 = component_eal(b, loc)
                    e1 = component_eal(a, loc)
                    v = float(values.loc[loc, col])
                    life = bc.LIVES[kind]
                    row = {
                        "LocNumber": loc,
                        "name": site_name[loc],
                        "family": fam,
                        "measure": name,
                        "kind": kind,
                        "height_m": h,
                        "value_level": level,
                        "value_usd_2026": v,
                        "eal_baseline": e0,
                        "eal_measure": e1,
                        "avoided_eal": e0 - e1,
                        "avoided_eal_per_value": (e0 - e1) / v,
                    }
                    for r in bc.RATES:
                        for tag, years in (
                            ("main", life.main),
                            ("low", life.low),
                            ("high", life.high),
                        ):
                            row[f"break_even_{r:g}_{tag}"] = bc.break_even(e0 - e1, r, years)
                    sub_rows.append(row)
                    if level == "mid":
                        annual_cols[f"sub|{loc}|{fam}|{name}|avoided"] = np.asarray(
                            b.components[loc]
                        ) - np.asarray(a.components.get(loc, np.zeros(len(mass))))
            if level == "mid":
                for fam in el.FAMILIES:
                    for loc in base_annual[fam].components:
                        annual_cols[f"sub|{loc}|{fam}|baseline"] = np.asarray(
                            base_annual[fam].components[loc]
                        )
    subs = pd.DataFrame(sub_rows)
    t_sub = time.perf_counter() - t_start

    # --- buildings: FM8 over the sweep, both readings -----------------------------------------
    buildings = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
    columns = el.wall_columns(depths.footprint_ids, detail, buildings["LocNumber"].tolist())
    cases = el.building_cases(buildings, depths.walls, columns, curves, dry_below_m=wet)
    b_entries = curves["building_curves"]
    b_table, left_out = el.building_table(
        cat, buildings, cases, value_column="value_mid_usd_2026", label="buildings, baseline"
    )
    b_base = el.annual(b_table)
    in_sums = list(b_base.components)
    bidx = buildings.set_index("LocNumber")
    nonres = {loc: measures.non_residential(bidx.loc[loc, "occupancy"]) for loc in in_sums}
    perim_all = fp.geometry.boundary.length.to_numpy()
    col_of = dict(zip(buildings["LocNumber"], columns, strict=True))
    perimeter = {loc: float(perim_all[col_of[loc]]) for loc in in_sums}
    base_by_b = {loc: np.asarray(b_base.components[loc]) for loc in in_sums}
    eal_base_b = {loc: float(np.dot(v, mass)) for loc, v in base_by_b.items()}
    fm8: dict[str, Any] = {"portfolio": {}, "per_building": {}}
    per_b = pd.DataFrame(
        {
            "LocNumber": in_sums,
            "occupancy": [bidx.loc[x, "occupancy"] for x in in_sums],
            "non_residential": [nonres[x] for x in in_sums],
            "curve_id": [bidx.loc[x, "curve_id"] for x in in_sums],
            "value_mid_usd_2026": [float(bidx.loc[x, "value_mid_usd_2026"]) for x in in_sums],
            "perimeter_m": [perimeter[x] for x in in_sums],
            "eal_baseline": [eal_base_b[x] for x in in_sums],
        }
    )
    nonres_mask = per_b["non_residential"].to_numpy()
    eal_base_crc = eal(b_base)
    for reading in measures.FM8_READINGS:
        for h in FM8_HEIGHTS:
            if reading == "hold" and h == 0:
                continue
            imp = impacts_for(b_entries, "FM8", h, reading)
            tab, lo = el.building_table(
                cat,
                buildings,
                cases,
                value_column="value_mid_usd_2026",
                label=f"buildings, FM8 H={h} {reading}",
                impacts=imp,
            )
            if lo != left_out:
                raise ValueError("FM8 changed which buildings are left out")
            a = el.annual(tab)
            cmp = compare(b_base, a)
            key = f"FM8_H{h:g}_{reading}"
            if h == 0:
                identity[f"buildings|{key}"] = cmp
            rises[f"buildings|{key}"] = cmp["max_rise"]
            avoided = np.array(
                [base_by_b[x] - np.asarray(a.components.get(x, 0.0)) for x in in_sums]
            )  # buildings x years
            av_b = avoided @ mass
            per_b[f"avoided_{key}"] = av_b
            e_measure_crc = eal(a)
            tot_all = avoided.sum(axis=0)
            tot_nr = avoided[nonres_mask].sum(axis=0)
            # the scope 'non-residential only': CRC's mean of the portfolio with FM8 on those only
            nr_annual = tot_nr
            law_nr = cf.Distribution.discrete(nr_annual.tolist(), mass.tolist())
            fm8["portfolio"][key] = {
                "height_m": h,
                "reading": reading,
                "eal_baseline": eal_base_crc,
                "eal_measure_all": e_measure_crc,
                "avoided_eal_all": eal_base_crc - e_measure_crc,
                "avoided_eal_all_sum_of_buildings": float(av_b.sum()),
                "avoided_eal_nonres": float(
                    law_nr.statistics(metrics=[cf.Statistic.MEAN]).values[cf.Statistic.MEAN].value
                ),
                "buildings_all": len(in_sums),
                "buildings_nonres": int(nonres_mask.sum()),
                "perimeter_all_m": float(per_b["perimeter_m"].sum()),
                "perimeter_nonres_m": float(per_b.loc[nonres_mask, "perimeter_m"].sum()),
                "buildings_with_benefit_all": int((av_b > 0).sum()),
                "buildings_with_benefit_nonres": int((av_b[nonres_mask] > 0).sum()),
            }
            if reading == "zero":
                annual_cols[f"fm8|{key}|all|avoided"] = tot_all
                annual_cols[f"fm8|{key}|nonres|avoided"] = tot_nr
                if h == measures.FM8_HEIGHT_M:
                    annual_cols["fm8|baseline|all"] = b_base.totals
                    annual_cols["fm8|baseline|nonres"] = np.array(
                        [base_by_b[x] for x, n in zip(in_sums, nonres_mask, strict=True) if n]
                    ).sum(axis=0)
    for p in fm8["portfolio"].values():
        life = bc.LIVES["FM8"]
        for scope in ("all", "nonres"):
            av = p[f"avoided_eal_{scope}"]
            per = p[f"perimeter_{scope}_m"]
            for r in bc.RATES:
                for tag, years in (("main", life.main), ("low", life.low), ("high", life.high)):
                    be = bc.break_even(av, r, years)
                    p[f"break_even_{scope}_{r:g}_{tag}"] = be
                    p[f"break_even_per_m_{scope}_{r:g}_{tag}"] = be / per
    t_b = time.perf_counter() - t_start - t_sub

    # --- step reads (FM2 and FM8 on both sides of H) ------------------------------------------
    by_id = {e["id"]: e for e in sub_entries}
    steps = {
        f"FM2|{cid}": step_reads(by_id[cid]["points"], measures.FM2_HEIGHT_M, "FM2")
        for cid in by_id
    }
    for e in b_entries:
        steps[f"FM8|{e['id']}"] = step_reads(e["points"], measures.FM8_HEIGHT_M, "FM8")

    # --- outage (FM5) -------------------------------------------------------------------------
    out_age = outage(depths.lead, mass, depths.site_ids)

    # --- ratio across synthetic years, bootstrap, tornado, FM7 grid ----------------------------
    def sub_row(loc, fam, name, level="mid"):
        q = subs[
            (subs.LocNumber == loc)
            & (subs.family == fam)
            & (subs.measure == name)
            & (subs.value_level == level)
        ]
        return q.iloc[0]

    ratios: dict[str, Any] = {}
    boot: dict[str, Any] = {}
    focus = [(loc, "FM1_h0.9") for loc in (LEAD, SECOND)] + [
        (loc, "FM1_h0.3") for loc in (LEAD, SECOND)
    ]
    for loc, name in focus:
        for fam in el.FAMILIES:
            kind = name.split("_")[0]
            life = bc.LIVES[kind]
            yearly = annual_cols[f"sub|{loc}|{fam}|{name}|avoided"]
            r0 = sub_row(loc, fam, name)
            for r in bc.RATES:
                be = bc.break_even(float(r0["avoided_eal"]), r, life.main)
                pv = bc.life_draws(yearly, mass, r, life.main, draws=LIFE_DRAWS, seed=LIFE_SEED)
                key = f"{loc}|{name}|{fam}|{r:g}"
                ratios[key] = bc.ratio_distribution(pv, be)
                if fam == REFERENCE_FAMILY and r == bc.FEMA_RATE and name == "FM1_h0.9":
                    edges = np.linspace(0, max(4.0, float(np.quantile(pv / be, 0.995))), 41)
                    hist, _ = np.histogram(pv / be, bins=edges)
                    ratios[key]["histogram"] = {"edges": edges.tolist(), "counts": hist.tolist()}
        b = mx.bootstrap(
            annual_cols[f"sub|{loc}|{REFERENCE_FAMILY}|{name}|avoided"],
            w,
            cat.strata,
            n=args.bootstrap,
        )
        boot[f"{loc}|{name}|{REFERENCE_FAMILY}"] = {
            "interval_eal": b["interval"]["eal"],
            "resamples": b["resamples"],
            "seed": b["seed"],
        }
    fm8_main = f"FM8_H{measures.FM8_HEIGHT_M:g}_zero"
    fm8_year = annual_cols[f"fm8|{fm8_main}|all|avoided"]
    life8 = bc.LIVES["FM8"]
    for r in bc.RATES:
        be = bc.break_even(fm8["portfolio"][fm8_main]["avoided_eal_all"], r, life8.main)
        pv = bc.life_draws(fm8_year, mass, r, life8.main, draws=LIFE_DRAWS, seed=LIFE_SEED)
        ratios[f"buildings|{fm8_main}|all|{r:g}"] = bc.ratio_distribution(pv, be)
        if r == bc.FEMA_RATE:
            edges = np.linspace(0, max(4.0, float(np.quantile(pv / be, 0.995))), 41)
            hist, _ = np.histogram(pv / be, bins=edges)
            ratios[f"buildings|{fm8_main}|all|{r:g}"]["histogram"] = {
                "edges": edges.tolist(),
                "counts": hist.tolist(),
            }
    b8 = mx.bootstrap(fm8_year, w, cat.strata, n=args.bootstrap)
    boot[f"buildings|{fm8_main}|all"] = {
        "interval_eal": b8["interval"]["eal"],
        "resamples": b8["resamples"],
        "seed": b8["seed"],
    }

    tornado: dict[str, Any] = {}
    for loc in (LEAD, SECOND):
        name = "FM1_h0.9"
        life = bc.LIVES["FM1"]
        ref = sub_row(loc, REFERENCE_FAMILY, name)
        ref_be = bc.break_even(float(ref["avoided_eal"]), bc.FEMA_RATE, life.main)

        def factor(av, rate=bc.FEMA_RATE, years=life.main, ref_be=ref_be):
            return bc.break_even(av, rate, years) / ref_be if ref_be > 0 else float("nan")

        fams = [float(sub_row(loc, f, name)["avoided_eal"]) for f in el.FAMILIES]
        bi = boot[f"{loc}|{name}|{REFERENCE_FAMILY}"]["interval_eal"]
        tornado[loc] = {
            "reference": {
                "family": REFERENCE_FAMILY,
                "value_level": "mid",
                "rate": bc.FEMA_RATE,
                "life_y": life.main,
                "break_even_usd": ref_be,
                "avoided_eal": float(ref["avoided_eal"]),
            },
            "bars": {
                "replacement value (FD4 low-high) [P]": [
                    factor(float(sub_row(loc, REFERENCE_FAMILY, name, "low")["avoided_eal"])),
                    factor(float(sub_row(loc, REFERENCE_FAMILY, name, "high")["avoided_eal"])),
                ],
                "curve family (four, FR2)": [factor(min(fams)), factor(max(fams))],
                "discount rate (7% FEMA; 3.1% not a FEMA rate)": [
                    1.0,
                    factor(float(ref["avoided_eal"]), bc.SENSITIVITY_RATE),
                ],
                f"project life {life.low}-{life.high} y [P]": [
                    factor(float(ref["avoided_eal"]), years=life.low),
                    factor(float(ref["avoided_eal"]), years=life.high),
                ],
                "catalogue sampling (bootstrap 5-95%, FR8)": [factor(bi[0]), factor(bi[1])],
            },
            "cost": "BCR = break-even / cost: no cost is assumed (FM3), so cost moves the ratio "
            "by the inverse of whatever factor the reader's cost differs by",
        }

    grid: dict[str, Any] = {}
    vx = np.geomspace(*VALUE_AXIS, 61)
    cy = np.geomspace(*COST_AXIS, 61)
    for loc in (LEAD, SECOND):
        rows = subs[
            (subs.LocNumber == loc) & (subs.measure == "FM1_h0.9") & (subs.value_level == "mid")
        ]
        rho = {r.family: float(r.avoided_eal_per_value) for r in rows.itertuples()}
        life = bc.LIVES["FM1"]
        grid[loc] = {
            "avoided_eal_per_value": rho,
            "value_axis": vx.tolist(),
            "cost_axis": cy.tolist(),
            "value_range_fd4": [
                float(values.loc[loc, "value_low_usd_2026"]),
                float(values.loc[loc, "value_mid_usd_2026"]),
                float(values.loc[loc, "value_high_usd_2026"]),
            ],
            "annuity": {
                f"{r:g}|{y}": bc.annuity_factor(r, y)
                for r in bc.RATES
                for y in (life.low, life.main, life.high)
            },
        }

    # --- exceedance points before and after ---------------------------------------------------
    def exceed(values_: np.ndarray) -> list[list[float]]:
        law = cf.Distribution.discrete(values_.tolist(), mass.tolist())
        xs = np.unique(values_)
        return [[float(x), float(p)] for x, p in zip(xs, law.exceedance(xs.tolist()), strict=True)]

    exceedance: dict[str, Any] = {}
    for loc in (LEAD, SECOND):
        for fam in el.FAMILIES:
            b0 = annual_cols[f"sub|{loc}|{fam}|baseline"]
            exceedance[f"{loc}|{fam}|baseline"] = exceed(b0)
            for name, _, h in SUB_MEASURES:
                if h > 0:
                    after = b0 - annual_cols[f"sub|{loc}|{fam}|{name}|avoided"]
                    exceedance[f"{loc}|{fam}|{name}"] = exceed(after)
    b0 = annual_cols["fm8|baseline|all"]
    exceedance["buildings|baseline"] = exceed(b0)
    for h in measures.FM8_SWEEP_M:
        key = f"FM8_H{h:g}_zero"
        exceedance[f"buildings|{key}|all"] = exceed(b0 - annual_cols[f"fm8|{key}|all|avoided"])
        exceedance[f"buildings|{key}|nonres"] = exceed(
            b0 - annual_cols[f"fm8|{key}|nonres|avoided"]
        )

    # --- modified tables for the figures ------------------------------------------------------
    modified_curves = {
        "substations": {
            cid: {
                "baseline": by_id[cid]["points"],
                **{
                    name: modified(by_id[cid]["points"], kind, h)
                    for name, kind, h in SUB_MEASURES
                    if h > 0
                },
            }
            for cid in by_id
        },
        "buildings": {
            e["id"]: {
                "baseline": e["points"],
                **{
                    f"FM8_H{h:g}_{rd}": measures.dry_floodproof(e["points"], h, rd)
                    for h in (0.3, 0.9)
                    for rd in measures.FM8_READINGS
                },
            }
            for e in b_entries
        },
    }

    # --- write ---------------------------------------------------------------------------------
    args.out.mkdir(parents=True, exist_ok=True)
    mx._write_csv(subs, args.out / "substation_measures.csv")
    mx._write_csv(per_b, args.out / "buildings_fm8.csv")
    annual = pd.DataFrame(
        {"event_id": list(cat.labels), "stratum": list(cat.strata)}
        | {k: np.asarray(v, float) for k, v in annual_cols.items()}
    )
    mx._write_csv(annual, args.out / "annual_avoided.csv")
    metrics = {
        "catalogue": {"runs": len(cat.labels), "M": cat.m, "weights_sum": float(w.sum())},
        "lead": {
            "id": LEAD,
            "name": site_name[LEAD],
            "second": SECOND,
            "second_name": site_name[SECOND],
            "ida_lead_depth_m": IDA_LEAD_DEPTH_M,
            "catalogue_max_lead_depth_m": {
                loc: float(depths.lead[:, j].max()) for j, loc in enumerate(depths.site_ids)
            },
            "wet_share_of_years": {
                loc: float(mass[depths.lead[:, j] >= wet].sum())
                for j, loc in enumerate(depths.site_ids)
            },
            "rule": "demo-plan §4: greatest modelled depth in the Ida replay; demo-concerns §2: "
            "wet to 0.3 m or more keeps the substation as lead",
        },
        "site_names": site_name,
        "reference_family": REFERENCE_FAMILY,
        "lives": {k: [v.main, v.low, v.high] for k, v in bc.LIVES.items()},
        "rates": list(bc.RATES),
        "identity": identity,
        "max_rise": rises,
        "steps": steps,
        "outage": out_age,
        "outage_threshold": {
            "functional_depth_m": bc.FUNCTIONAL_DEPTH_M,
            "out_margin_m": bc.OUT_MARGIN_M,
            "outage_depth_m": bc.OUTAGE_DEPTH_M,
        },
        "fm8": fm8,
        "fm8_buildings_left_out": len(left_out),
        "ratios": ratios,
        "bootstrap": boot,
        "tornado": tornado,
        "fm7_grid": grid,
        "exceedance": exceedance,
        "seconds": {
            "substations": round(t_sub, 1),
            "buildings": round(t_b, 1),
            "total": round(time.perf_counter() - t_start, 1),
        },
    }
    write_json_atomic(args.out / "metrics.json", metrics, indent=1, sort_keys=True)
    write_text_atomic(
        args.out / "curves_modified.json", json.dumps(modified_curves, sort_keys=True) + "\n"
    )
    print(json.dumps(metrics["seconds"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
