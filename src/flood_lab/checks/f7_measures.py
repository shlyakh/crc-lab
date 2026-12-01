"""F7 visual test: measures, outage, benefit-cost (FM1-FM8; plan F7).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.f7_measures

Offline. Reads what ``python -m flood_lab.risk.f7_run`` wrote under ``site/flood/data/f7/``, draws
the figures of plan F7 under ``docs/flood/figures/f7/``, writes the draft investment one-pager
``docs/flood/reports/F7-one-pager.md`` (generated from the numbers, never typed) and the record
``site/flood/tests/records/f7.json``. Every figure prints the number of storms it rests on.

Pass rules (plan F7): a zero-height measure equals the baseline to machine precision for every
asset (FM6); no asset's loss rises under any measure (FM6); the step at H is read on both sides
(FM2, FM8); every placeholder on the one-pager is marked.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.checks import f3_model
from flood_lab.checks.f6_risk import (
    AQUA,
    BLUE,
    FAMILY_COLOURS,
    INK,
    INK2,
    ORANGE,
    PURPLE,
    _style,
    plotting_positions,
    storms_text,
)
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import crc_adapter, measures
from flood_lab.risk import event_loss as el
from flood_lab.risk import f7_run as run

RECORD_ID = "f7"
REL = "docs/flood/figures/f7"
DATA = paths.SITE / "data" / "f7"
ONE_PAGER = paths.ROOT / "docs" / "flood" / "reports" / "F7-one-pager.md"
MEASURE_COLOURS = {"FM1_h0.3": AQUA, "FM1_h0.9": ORANGE, "FM2_H1.2": PURPLE}
MEASURE_NAMES = {
    "FM1_h0.3": "FM1 raise 0.3 m [P]",
    "FM1_h0.9": "FM1 raise 0.9 m [P]",
    "FM2_H1.2": "FM2 wall 1.2 m [P]",
}
#: cost levels drawn on the BCR-against-value panels: axis values for the reader, not estimates
COST_LINES = (1e5, 1e6, 1e7)


def _png(figure, name: str, out: Path) -> str:
    import io

    plt = f3_model._plt()
    buffer = io.BytesIO()
    figure.savefig(
        buffer, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(figure)
    return f"{REL}/{name}"


def money(x: float) -> str:
    if abs(x) >= 1e6:
        return f"${x / 1e6:,.2f} M"
    if abs(x) >= 1e3:
        return f"${x / 1e3:,.1f}k"
    return f"${x:,.0f}"


# --- figures ----------------------------------------------------------------------------------


def figure_substation_curves(mod: dict, metrics: dict, subs: pd.DataFrame, txt: str, out: Path):
    plt = f3_model._plt()
    ids = [
        "nirandjan_F2",
        "williams_substation_max",
        "williams_substation_min",
        "williams_grid_exit_point_max",
        "williams_grid_exit_point_min",
        "bor_hv345_anchored",
    ]
    figure, axes = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    lead_d = metrics["lead"]["catalogue_max_lead_depth_m"]
    for axis, cid in zip(axes.ravel(), ids, strict=True):
        c = mod["substations"][cid]
        b = np.array(c["baseline"])
        axis.plot(b[:, 0], b[:, 1], color=INK, lw=2.4, label="baseline")
        for name, colour in MEASURE_COLOURS.items():
            p = np.array(c[name])
            axis.plot(p[:, 0], p[:, 1], color=colour, lw=1.6, label=MEASURE_NAMES[name])
        for loc, ls in ((run.LEAD, "--"), (run.SECOND, ":")):
            axis.axvline(lead_d[loc], color=INK2, ls=ls, lw=1)
        axis.axvline(bc.OUTAGE_DEPTH_M, color="#c0392b", lw=1, ls="-.")
        axis.set_xlim(0, 3.0)
        axis.set_ylim(0, 0.8)
        axis.set_title(cid, fontsize=9)
        axis.set_xlabel("Depth above ground at the site, m")
        axis.set_ylabel("Damage ratio")
        _style(axis)
    axes[0, 0].legend(fontsize=7, frameon=False, loc="upper left")
    axes[0, 1].text(
        0.02,
        0.97,
        f"dashed: {metrics['lead']['name']} deepest catalogue depth "
        f"{lead_d[run.LEAD]:.2f} m\ndotted: Farragut {lead_d[run.SECOND]:.2f} m\n"
        f"dash-dot: Hazus outage depth {bc.OUTAGE_DEPTH_M:.2f} m (4 ft + 0.1 ft)",
        transform=axes[0, 1].transAxes,
        fontsize=7,
        va="top",
    )
    figure.suptitle(
        "Substation damage curves before and after each measure (curve modifications sent to "
        f"CRC as tables) — depths marked from {txt}",
        fontsize=10,
    )
    figure.tight_layout()
    return _png(figure, "curves_substations.png", out)


def figure_building_curves(mod: dict, per_b: pd.DataFrame, txt: str, out: Path):
    plt = f3_model._plt()
    top = per_b.groupby("curve_id")["eal_baseline"].sum().sort_values(ascending=False).index[:6]
    figure, axes = plt.subplots(2, 3, figsize=(15, 8.5), sharex=True)
    for axis, cid in zip(axes.ravel(), top, strict=True):
        c = mod["buildings"][cid]
        b = np.array(c["baseline"])
        axis.plot(b[:, 0], b[:, 1], color=INK, lw=2.4, label="baseline (Hazus)")
        for key, colour, label in (
            ("FM8_H0.3_zero", AQUA, "FM8 0.3 m, main reading [P]"),
            ("FM8_H0.9_zero", ORANGE, "FM8 0.9 m, main reading [P]"),
            ("FM8_H0.9_hold", PURPLE, "FM8 0.9 m, 'hold' reading [P]"),
        ):
            p = np.array(c[key])
            axis.plot(p[:, 0], p[:, 1], color=colour, lw=1.5, label=label)
        n = int((per_b["curve_id"] == cid).sum())
        share = (
            per_b.loc[per_b["curve_id"] == cid, "eal_baseline"].sum() / per_b["eal_baseline"].sum()
        )
        axis.set_title(f"{cid}: {n:,} buildings, {share:.0%} of buildings' EAL", fontsize=9)
        axis.axvline(0, color=INK2, lw=0.8)
        axis.set_xlim(-1.3, 2.5)
        axis.set_ylim(0, None)
        axis.set_xlabel("Depth above first floor, m")
        axis.set_ylabel("Damage ratio")
        _style(axis)
    axes[0, 0].legend(fontsize=7, frameon=False, loc="upper left")
    figure.suptitle(
        "FM8 dry floodproofing on the six building curves that carry most expected loss "
        f"(below the first floor unchanged) — losses from {txt}",
        fontsize=10,
    )
    figure.tight_layout()
    return _png(figure, "curves_buildings.png", out)


def _exceed_step(axis, values, w, m, **kw):
    d, p = plotting_positions(np.asarray(values, float), w, m)
    keep = d > 0
    if keep.any():
        axis.step(1 / p[keep], d[keep] / 1e6, where="post", **kw)
    else:
        axis.plot([], [], **kw)


def figure_exceedance(annual: pd.DataFrame, metrics: dict, txt: str, out: Path):
    plt = f3_model._plt()
    w = annual["mass"].to_numpy() * metrics["catalogue"]["M"]
    m = float(metrics["catalogue"]["M"])
    fam = run.REFERENCE_FAMILY
    figure, axes = plt.subplots(1, 3, figsize=(16, 5))
    for axis, loc in zip(axes[:2], (run.LEAD, run.SECOND), strict=True):
        base = annual[f"sub|{loc}|{fam}|baseline"].to_numpy()
        _exceed_step(axis, base, w, m, color=INK, lw=2.2, label="baseline")
        for name, colour in MEASURE_COLOURS.items():
            after = base - annual[f"sub|{loc}|{fam}|{name}|avoided"].to_numpy()
            _exceed_step(axis, after, w, m, color=colour, lw=1.6, label=MEASURE_NAMES[name])
        axis.set_xscale("log")
        axis.set_xlim(1, 1000)
        axis.set_xlabel("Return period, years (P(L >= x) by weight)")
        axis.set_ylabel("Annual loss, million 2026 USD (mid value [P])")
        axis.set_title(
            f"{metrics['site_names'][loc]}: {el.FAMILY_NAMES[fam]}\n"
            "0.9 m raise and 1.2 m wall leave no loss in any catalogue storm",
            fontsize=9,
        )
        axis.legend(fontsize=7, frameon=False, loc="upper left")
        _style(axis)
    c = axes[2]
    base = annual["fm8|baseline|all"].to_numpy()
    _exceed_step(c, base, w, m, color=INK, lw=2.2, label="buildings, baseline")
    for h, colour in ((0.3, AQUA), (0.6, BLUE), (0.9, ORANGE)):
        after = base - annual[f"fm8|FM8_H{h:g}_zero|all|avoided"].to_numpy()
        _exceed_step(c, after, w, m, color=colour, lw=1.5, label=f"FM8 {h} m, all buildings [P]")
    after = base - annual["fm8|FM8_H0.9_zero|nonres|avoided"].to_numpy()
    _exceed_step(
        c, after, w, m, color=PURPLE, lw=1.5, ls="--", label="FM8 0.9 m, non-residential only"
    )
    c.set_xscale("log")
    c.set_xlim(1, 1000)
    c.set_xlabel("Return period, years")
    c.set_ylabel("Annual loss, million 2026 USD")
    c.set_title("Buildings (NSI and Hazus-substitute values)", fontsize=9)
    c.legend(fontsize=7, frameon=False, loc="upper left")
    _style(c)
    figure.suptitle(f"Exceedance curves before and after each measure — {txt}", fontsize=10)
    figure.tight_layout()
    return _png(figure, "exceedance.png", out)


def figure_fm7(
    metrics: dict, txt: str, out: Path, sites=(run.LEAD, run.SECOND), name="fm7_breakeven.png"
):
    plt = f3_model._plt()
    figure, axes = plt.subplots(len(sites), 3, figsize=(16, 4.8 * len(sites)), squeeze=False)
    life = bc.LIVES["FM1"]
    for row, loc in zip(axes, sites, strict=True):
        g = metrics["fm7_grid"][loc]
        v = np.array(g["value_axis"])
        lo, mid, hi = g["value_range_fd4"]
        a = row[0]
        for fam, rho in g["avoided_eal_per_value"].items():
            for r, ls in ((bc.FEMA_RATE, "-"), (bc.SENSITIVITY_RATE, "--")):
                y = rho * v * g["annuity"][f"{r:g}|{life.main}"]
                a.plot(
                    v / 1e6,
                    y / 1e6,
                    color=FAMILY_COLOURS[fam],
                    ls=ls,
                    lw=1.5,
                    label=f"{el.FAMILY_NAMES[fam]}, {bc.RATE_LABEL[r]}"
                    if loc == sites[0]
                    else None,
                )
            ylo = rho * v * g["annuity"][f"{bc.FEMA_RATE:g}|{life.low}"]
            yhi = rho * v * g["annuity"][f"{bc.FEMA_RATE:g}|{life.high}"]
            a.fill_between(v / 1e6, ylo / 1e6, yhi / 1e6, color=FAMILY_COLOURS[fam], alpha=0.08)
        a.axvspan(
            lo / 1e6,
            hi / 1e6,
            color="#f3d9a4",
            alpha=0.35,
            label="FD4 value range [P]" if loc == sites[0] else None,
        )
        a.axvline(mid / 1e6, color=INK2, lw=0.8)
        a.set_xscale("log")
        a.set_yscale("log")
        a.set_xlabel("Replacement value, million 2026 USD")
        a.set_ylabel("Break-even cost (BCR = 1), million USD")
        a.set_title(
            f"{metrics['site_names'][loc]}, FM1 raise 0.9 m [P]: break-even cost\n"
            f"life {life.main} y [P] (shade: {life.low}-{life.high} y at 7%)",
            fontsize=9,
        )
        _style(a)
        for axis, r in ((row[1], bc.FEMA_RATE), (row[2], bc.SENSITIVITY_RATE)):
            rho = g["avoided_eal_per_value"][run.REFERENCE_FAMILY]
            ann = g["annuity"][f"{r:g}|{life.main}"]
            for cost, ls in zip(COST_LINES, (":", "-", "--"), strict=True):
                ratio = rho * v * ann / cost
                axis.plot(
                    v / 1e6,
                    ratio,
                    color=BLUE,
                    ls=ls,
                    lw=1.6,
                    label=f"cost {money(cost)} (axis value, not an estimate)",
                )
                vstar = cost / (rho * ann)
                if v[0] <= vstar <= v[-1]:
                    axis.plot(vstar / 1e6, 1, "o", color=ORANGE, ms=6)
                    axis.annotate(
                        f"BCR = 1 at {money(vstar)}",
                        (vstar / 1e6, 1),
                        fontsize=7,
                        xytext=(4, 6),
                        textcoords="offset points",
                    )
            axis.axhline(1, color="#c0392b", lw=1)
            axis.axvspan(lo / 1e6, hi / 1e6, color="#f3d9a4", alpha=0.35)
            axis.set_xscale("log")
            axis.set_yscale("log")
            axis.set_ylim(1e-3, 1e2)
            axis.set_xlabel("Replacement value, million 2026 USD (FD4 range shaded [P])")
            axis.set_ylabel("Benefit-cost ratio")
            axis.set_title(
                f"BCR against value at {bc.RATE_LABEL[r]}, {el.FAMILY_NAMES[run.REFERENCE_FAMILY]},"
                f" life {life.main} y [P]",
                fontsize=9,
            )
            axis.legend(fontsize=7, frameon=False, loc="upper left")
            _style(axis)
    axes[0, 0].legend(fontsize=6, frameon=False, loc="upper left")
    figure.suptitle(
        "Break-even view (FM7): no measure cost is assumed; 3.1% is not a FEMA rate — " + txt,
        fontsize=10,
    )
    figure.tight_layout()
    return _png(figure, name, out)


def figure_tornado(metrics: dict, txt: str, out: Path):
    plt = f3_model._plt()
    figure, axes = plt.subplots(1, 2, figsize=(16, 4.8))
    for axis, loc in zip(axes, (run.LEAD, run.SECOND), strict=True):
        t = metrics["tornado"][loc]
        bars = sorted(t["bars"].items(), key=lambda kv: abs(np.log(max(kv[1]) / min(kv[1]))))
        for i, (_label, (a, b)) in enumerate(bars):
            lo, hi = min(a, b), max(a, b)
            axis.barh(i, np.log10(hi) - np.log10(lo), left=np.log10(lo), color=BLUE, alpha=0.7)
            axis.text(np.log10(hi) + 0.03, i, f"x{lo:.2f} to x{hi:.2f}", va="center", fontsize=7)
        axis.barh(len(bars), 0, left=0)
        axis.text(
            -1.45,
            len(bars),
            "measure cost: no cost assumed (FM3); BCR = break-even / cost, so a factor k in cost\n"
            "moves BCR by 1/k",
            va="center",
            fontsize=7,
            color=INK2,
        )
        axis.set_yticks(
            range(len(bars) + 1), [b[0] for b in bars] + ["measure cost [no value]"], fontsize=8
        )
        axis.axvline(0, color=INK, lw=1)
        axis.set_xlim(-1.5, 1.6)
        ticks = [-1, -0.5, 0, 0.5, 1, 1.5]
        axis.set_xticks(ticks, [f"x{10**x:.2g}" for x in ticks])
        ref = t["reference"]
        axis.set_xlabel("Factor on the BCR (= factor on the break-even cost), log scale")
        axis.set_title(
            f"{metrics['site_names'][loc]}, FM1 raise 0.9 m: reference break-even "
            f"{money(ref['break_even_usd'])}\n({el.FAMILY_NAMES[ref['family']]}, mid value [P], "
            f"7%, {ref['life_y']} y [P])",
            fontsize=9,
        )
        _style(axis)
    figure.suptitle(f"What moves the benefit-cost ratio most — {txt}", fontsize=10)
    figure.tight_layout()
    return _png(figure, "tornado.png", out)


def figure_ratio_hist(metrics: dict, annual: pd.DataFrame, txt: str, out: Path):
    plt = f3_model._plt()
    figure, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    life1, life8 = bc.LIVES["FM1"], bc.LIVES["FM8"]
    keys = (
        (
            f"{run.LEAD}|FM1_h0.9|{run.REFERENCE_FAMILY}|0.07",
            f"{metrics['lead']['name']}, FM1 0.9 m, {life1.main} y [P], 7%",
        ),
        (
            "buildings|FM8_H0.9_zero|all|0.07",
            f"Buildings, FM8 0.9 m (all), {life8.main} y [P], 7%",
        ),
    )
    for axis, (key, title) in zip(axes[:2], keys, strict=True):
        r = metrics["ratios"][key]
        h = r["histogram"]
        e = np.array(h["edges"])
        axis.bar(
            e[:-1],
            np.array(h["counts"]) / sum(h["counts"]),
            width=np.diff(e),
            align="edge",
            color=BLUE,
            alpha=0.75,
            edgecolor="white",
        )
        axis.axvline(1, color="#c0392b", lw=1)
        axis.set_xlabel("PV of a drawn life's avoided losses / break-even cost")
        axis.set_ylabel(f"Share of {run.LIFE_DRAWS:,} drawn lives")
        axis.set_title(
            f"{title}\nzero in {r['share_zero']:.0%}; below 1 in {r['share_below_1']:.0%}; "
            f"median {r['q50']:.2f}; 95% {r['q95']:.2f}",
            fontsize=9,
        )
        _style(axis)
    c = axes[2]
    av = annual[f"sub|{run.LEAD}|{run.REFERENCE_FAMILY}|FM1_h0.9|avoided"].to_numpy()
    mass = annual["mass"].to_numpy()
    pos = av > 0
    c.hist(av[pos] / 1e3, bins=20, weights=mass[pos], color=ORANGE, alpha=0.8, edgecolor="white")
    c.set_xlabel("Avoided loss in a synthetic year, thousand USD (mid value [P])")
    c.set_ylabel("Probability (year mass)")
    c.set_title(
        f"{metrics['lead']['name']}, FM1 0.9 m: avoided loss per synthetic year\n"
        f"zero in {1 - mass[pos].sum():.1%} of years (not drawn)",
        fontsize=9,
    )
    _style(c)
    figure.suptitle(f"The ratio across synthetic years (FM4) — {txt}", fontsize=10)
    figure.tight_layout()
    return _png(figure, "ratio_histogram.png", out)


def figure_fm8(metrics: dict, per_b: pd.DataFrame, txt: str, out: Path):
    plt = f3_model._plt()
    figure, axes = plt.subplots(1, 2, figsize=(15, 5))
    a = axes[0]
    p = metrics["fm8"]["portfolio"]
    hs = list(measures.FM8_SWEEP_M)
    for scope, colour in (("all", BLUE), ("nonres", ORANGE)):
        for reading, ls in (("zero", "-"), ("hold", ":")):
            for r, mk in ((bc.FEMA_RATE, "o"), (bc.SENSITIVITY_RATE, "s")):
                ys = [
                    p[f"FM8_H{h:g}_{reading}"][f"break_even_per_m_{scope}_{r:g}_main"] for h in hs
                ]
                a.plot(
                    hs,
                    ys,
                    color=colour,
                    ls=ls,
                    marker=mk,
                    ms=4,
                    lw=1.4,
                    label=f"{'all with a curve' if scope == 'all' else 'non-residential'}, "
                    f"{reading} reading, {bc.RATE_LABEL[r]}",
                )
            lo = [p[f"FM8_H{h:g}_zero"][f"break_even_per_m_{scope}_0.07_low"] for h in hs]
            hi = [p[f"FM8_H{h:g}_zero"][f"break_even_per_m_{scope}_0.07_high"] for h in hs]
            if reading == "zero":
                a.fill_between(hs, lo, hi, color=colour, alpha=0.1)
    a.set_xlabel("Floodproofing height H above the first floor, m [P]")
    a.set_ylabel("Break-even cost per metre of footprint perimeter, USD/m")
    life = bc.LIVES["FM8"]
    a.set_title(
        f"FM8 portfolio break-even per metre; life {life.main} y [P] "
        f"(shade {life.low}-{life.high} y, 7%)",
        fontsize=9,
    )
    a.legend(fontsize=6.5, frameon=False, loc="upper left")
    _style(a)
    b = axes[1]
    ann = bc.annuity_factor(bc.FEMA_RATE, life.main)
    for scope, colour in (("all", BLUE), ("nonres", ORANGE)):
        sel = per_b if scope == "all" else per_b[per_b["non_residential"]]
        per_m = (sel["avoided_FM8_H0.9_zero"] * ann / sel["perimeter_m"]).to_numpy()
        order = np.argsort(-per_m)
        cum = np.cumsum(sel["perimeter_m"].to_numpy()[order]) / 1e3
        pos = per_m[order] > 0
        if scope == "all":
            b.set_xlim(0, float(cum[pos][-1]) * 1.05)
        b.step(
            cum,
            per_m[order],
            where="post",
            color=colour,
            lw=1.6,
            label=f"{'all with a curve' if scope == 'all' else 'non-residential'} "
            f"({len(sel):,} buildings)",
        )
    b.set_yscale("log")
    b.set_ylim(1, None)
    b.set_xlabel("Perimeter sealed, km (buildings by break-even per metre, highest first)")
    b.set_ylabel("Building's break-even cost per metre, USD/m (7%)")
    b.set_title(
        "FM8 0.9 m, main reading: how much perimeter would pay at a given cost per metre",
        fontsize=9,
    )
    b.legend(fontsize=7, frameon=False)
    _style(b)
    figure.suptitle(f"Dry floodproofing of buildings (FM8, CH-32) — {txt}", fontsize=10)
    figure.tight_layout()
    return _png(figure, "fm8_breakeven.png", out)


def figure_outage(
    metrics: dict, annual_lead: np.ndarray, site_ids: list[str], w, m, txt: str, out: Path
):
    plt = f3_model._plt()
    figure, axis = plt.subplots(figsize=(9, 5))
    colours = (BLUE, ORANGE, AQUA, PURPLE, INK2)
    for j, loc in enumerate(site_ids):
        d, p = plotting_positions(annual_lead[:, j], w, m)
        keep = d > 0
        axis.step(
            1 / p[keep],
            d[keep],
            where="post",
            color=colours[j % 5],
            lw=1.6,
            label=metrics["site_names"].get(loc, loc),
        )
    for name, ls in (("baseline", "-"), ("FM1_h0.3", "--"), ("FM1_h0.9", ":")):
        thr = metrics["outage"][site_ids[0]][name]["outage_depth_m"]
        axis.axhline(thr, color="#c0392b", ls=ls, lw=1)
        axis.text(
            1.05,
            thr + 0.02,
            f"out of service above {thr:.2f} m ({name}; Hazus 4 ft + 0.1 ft)",
            fontsize=7,
        )
    axis.set_xscale("log")
    axis.set_xlim(1, 1000)
    axis.set_ylim(0, 2.4)
    axis.set_xlabel("Return period, years")
    axis.set_ylabel("Lead depth at the site, m")
    axis.set_title(
        "Outage (FM5): no catalogue storm reaches the Hazus functional depth at any site\n"
        "(Hazus 7 does not analyse substations in flood: the 4 ft is a caveated threshold)",
        fontsize=9,
    )
    axis.legend(fontsize=7, frameon=False, loc="upper right")
    _style(axis)
    figure.suptitle(txt, fontsize=9)
    figure.tight_layout()
    return _png(figure, "outage.png", out)


# --- one-pager --------------------------------------------------------------------------------

#: every placeholder on the one-pager: (phrase that must appear, tag); the check below looks for
#: each phrase followed by its tag
PLACEHOLDERS = (
    ("replacement value", "[P]"),
    ("project life", "[P]"),
    ("raise height 0.9 m", "[P]"),
    ("curve family", "[P]"),
    ("lead depth over 25 m²", "[P]"),
    ("dry threshold 0.05 m", "[P]"),
    ("outage threshold 4 ft", "[S, caveated]"),
    ("3.1%", "[not a FEMA rate]"),
)


def one_pager(metrics: dict, subs: pd.DataFrame, figure_rel: str) -> str:
    lead, second = run.LEAD, run.SECOND
    name = metrics["lead"]["name"]
    life = bc.LIVES["FM1"]

    def q(loc, fam, measure, level="mid"):
        return subs[
            (subs.LocNumber == loc)
            & (subs.family == fam)
            & (subs.measure == measure)
            & (subs.value_level == level)
        ].iloc[0]

    rows = []
    for loc in (lead, second):
        for fam in el.FAMILIES:
            r = q(loc, fam, "FM1_h0.9")
            rows.append(
                f"| {metrics['site_names'][loc]} | {el.FAMILY_NAMES[fam]} | "
                f"{money(r.eal_baseline)} | "
                f"{money(r.avoided_eal)} | {money(r['break_even_0.07_main'])} "
                f"({money(r['break_even_0.07_low'])}–{money(r['break_even_0.07_high'])}) | "
                f"{money(r['break_even_0.031_main'])} |"
            )
    fams = [q(lead, f, "FM1_h0.9") for f in el.FAMILIES]
    be_lo = min(r["break_even_0.07_low"] for r in fams)
    be_hi = max(r["break_even_0.07_high"] for r in fams)
    lo_v = [q(lead, f, "FM1_h0.9", "low") for f in el.FAMILIES]
    hi_v = [q(lead, f, "FM1_h0.9", "high") for f in el.FAMILIES]
    be_vlo = min(r["break_even_0.07_low"] for r in lo_v)
    be_vhi = max(r["break_even_0.07_high"] for r in hi_v)
    value = fams[0]["value_usd_2026"]
    ratio_share = max(r["avoided_eal"] for r in fams) / value
    d = metrics["lead"]["catalogue_max_lead_depth_m"]
    wet = metrics["lead"]["wet_share_of_years"]
    out = metrics["outage"]
    n, m = metrics["catalogue"]["runs"], metrics["catalogue"]["M"]
    bars = metrics["tornado"][lead]["bars"]
    ranked = sorted(bars.items(), key=lambda kv: -abs(np.log(max(kv[1]) / min(kv[1]))))
    eal_lo = money(min(r["eal_baseline"] for r in fams))
    lives = f"{life.low}–{life.high} y"
    p_before = out[lead]["baseline"]["annual_probability"]
    p_after = out[lead]["FM1_h0.9"]["annual_probability"]
    ida = metrics["lead"]["ida_lead_depth_m"]
    header = (
        f"| Site | Curve family | EAL, baseline | Avoided EAL, raise 0.9 m | Break-even at 7%, "
        f"{life.main} y ({lives}) | Break-even at 3.1% [not a FEMA rate], {life.main} y |"
    )
    ranking = "; ".join(f"{k} (x{min(v):.2f} to x{max(v):.2f})" for k, v in ranked)
    return f"""# Draft investment one-pager: should {name} be raised by 0.9 m?

*Draft for Yuri, generated by `python -m flood_lab.checks.f7_measures` from
`site/flood/data/f7/` (record `f7`); not reviewed. Screening-grade: rain only, no river or coastal
surge. Every figure rests on N = {n} catalogue storms (one per synthetic year, M = {m:,} years).*

![{name}: break-even view]({figure_rel})

**Short answer.** Against rain alone, raising {name} by 0.9 m removes all of the modelled
loss, but the loss is small: the deepest water on the site in {n} catalogue storms is
{d[lead]:.2f} m (lead depth over 25 m² of open ground [P]), and the site is wet (0.05 m or more,
dry threshold 0.05 m [P]) in {wet[lead]:.1%} of synthetic years. At the mid replacement value
{money(value)} (replacement value [P], FD4) the expected annual loss is {eal_lo}
to {money(max(r.eal_baseline for r in fams))} depending on the curve family [P] — at most
{ratio_share:.2%} of the value a year. The raise pays (BCR ≥ 1 at 7%) only if it costs less than
**{money(be_lo)} to {money(be_hi)}** over a project life [P] of {lives} and the four
curve families; across the FD4 value range the bound runs from {money(be_vlo)} to {money(be_vhi)}.
No cost for raising a substation is assumed here (FM3): the reader brings one. The study does not
cover the river or coastal surge, which demo-concerns §1 names as the larger exposure of this
complex on the East River.

**Outage.** With the Hazus functional depth (outage threshold 4 ft [S, caveated]: Hazus 7 does not
analyse substations in flood; out above 4 ft + 0.1 ft = {bc.OUTAGE_DEPTH_M:.2f} m), no catalogue
storm puts {name} out of service, with or without the measure: annual probability
{p_before:.3g} before and {p_after:.3g}
after (the catalogue resolves down to 1 in {m:,}). Customer-hours and outage cost cannot be given:
no customer count exists (FD7), so the ICE Calculator was not called and no value of lost load is
used.

{header}
| --- | --- | ---: | ---: | ---: | ---: |
{chr(10).join(rows)}

Values at the mid replacement value [P]. {metrics["site_names"][second]} (deepest
catalogue depth {d[second]:.2f} m, wet in {wet[second]:.1%} of years) is kept beside the lead at
Yuri's word (F3); the lead is {name} by the demo plan's rule (greatest depth in the Ida replay:
{ida[lead]:.3f} m against {ida[second]:.3f} m).

**What would change the answer.** In order of effect on the ratio (tornado,
`docs/flood/figures/f7/tornado.png`): {ranking}; the measure cost is not assumed and moves the
ratio by the inverse of the reader's cost. A raise height 0.9 m [P] and a 1.2 m wall avoid the
same loss here, since no catalogue storm reaches 0.9 m.

**Placeholders on this page.** replacement value [P] (FD4: MISO MTEP24 and Con Edison figures,
converted by V-2 to V-5); project life [P] (`f7-assumptions.md`, pending the BCA Reference Guide
Appendix D and P-1037); raise height 0.9 m [P] (FM1); curve family [P] (C-3 envelope, our
construction from published points); lead depth over 25 m² [P] (F3); dry threshold 0.05 m [P]
(F6); outage threshold 4 ft [S, caveated] (Hazus 7 Inventory TM Table 9-13, p. 9-17); 3.1%
[not a FEMA rate] (revoked OMB A-94 2023; 7% is FEMA's rate since 2025-04-08 [S]).
"""


def placeholders_marked(text: str) -> dict[str, bool]:
    low = text
    return {f"{p} {t}": f"{p} {t}" in low for p, t in PLACEHOLDERS}


# --- main -------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--figures", type=Path, default=paths.ROOT / REL)
    ap.add_argument("--records", type=Path, default=paths.SITE / "tests" / "records")
    args = ap.parse_args(argv)
    metrics = json.loads((args.data / "metrics.json").read_text())
    mod = json.loads((args.data / "curves_modified.json").read_text())
    subs = pd.read_csv(args.data / "substation_measures.csv")
    per_b = pd.read_csv(args.data / "buildings_fm8.csv", dtype={"curve_id": str})
    annual = pd.read_csv(args.data / "annual_avoided.csv")
    n, m = metrics["catalogue"]["runs"], metrics["catalogue"]["M"]
    txt = storms_text(n, m)
    root = el.root_default()
    cat = el.read_catalogue(root)
    depths = el.read_depths(root, cat)

    figures = [
        figure_substation_curves(mod, metrics, subs, txt, args.figures),
        figure_building_curves(mod, per_b, txt, args.figures),
        figure_exceedance(annual, metrics, txt, args.figures),
        figure_fm7(metrics, txt, args.figures),
        figure_tornado(metrics, txt, args.figures),
        figure_ratio_hist(metrics, annual, txt, args.figures),
        figure_fm8(metrics, per_b, txt, args.figures),
        figure_outage(
            metrics, depths.lead, depths.site_ids, cat.weights, float(cat.m), txt, args.figures
        ),
        figure_fm7(metrics, txt, args.figures, sites=(run.LEAD,), name="one_pager.png"),
    ]
    text = one_pager(metrics, subs, "../figures/f7/one_pager.png")
    from lab_common.io import write_text_atomic

    write_text_atomic(ONE_PAGER, text)

    # --- checks -------------------------------------------------------------------------------
    ident = metrics["identity"]
    worst = max(v["max_rel_difference"] for v in ident.values())
    checks = [
        Check(
            "zero-height measure equals the baseline for every asset (FM6)",
            "FM1 h = 0, FM2 H = 0 (four families, three value levels) and FM8 H = 0 (every "
            "building): largest difference per year and asset relative to the baseline loss "
            "(absolute below $1) at machine precision",
            worst <= run.IDENTITY_RTOL
            and all(v["components_only_in_measure"] == 0 for v in ident.values()),
            {
                "cases": len(ident),
                "max_rel_difference": worst,
                "max_abs_difference_usd": max(v["max_abs_difference"] for v in ident.values()),
            },
            run.IDENTITY_RTOL,
        )
    ]
    rise = max(metrics["max_rise"].values())
    checks.append(
        Check(
            "no asset's loss rises under any measure (FM6)",
            "for every measure, family, value level and asset, loss with the measure minus the "
            "baseline loss, per synthetic year, at most the rounding allowance",
            rise <= run.RISE_ATOL,
            {"max_rise_usd": rise, "cases": len(metrics["max_rise"])},
            run.RISE_ATOL,
            note="rises of order 1e-8 USD are rounding in CRC's interpolation of a table with an "
            "extra knot on the baseline line",
        )
    )
    steps_ok = {}
    for k, s in metrics["steps"].items():
        got, want = np.array(s["measure"]), np.array(s["baseline"])
        steps_ok[k] = bool(
            got[0] == 0 and got[1] == 0 and np.allclose(got[2:], want[2:], rtol=1e-12, atol=1e-15)
        )
    checks.append(
        Check(
            "the step at H read on both sides (FM2 1.2 m, FM8 0.9 m)",
            "through CRC: 0 at H - 0.5 mm and at H; the baseline at H + 1 mm and H + 2 mm, every "
            "substation and building curve",
            all(steps_ok.values()),
            {"curves": len(steps_ok), "failed": sum(1 for v in steps_ok.values() if not v)},
            "0 failed (0 below H, the baseline above)",
            note=", ".join(k for k, v in steps_ok.items() if not v),
        )
    )
    marked = placeholders_marked(text)
    checks.append(
        Check(
            "every placeholder on the one-pager is marked",
            "each placeholder of the one-pager appears with its tag in the generated text",
            all(marked.values()),
            {"placeholders": len(marked), "marked": sum(1 for v in marked.values() if v)},
            "marked equals placeholders",
            note="unmarked: " + ", ".join(k for k, v in marked.items() if not v)
            if not all(marked.values())
            else "marked: " + ", ".join(marked),
        )
    )
    p8 = metrics["fm8"]["portfolio"]
    sums_ok = all(
        abs(v["avoided_eal_all"] - v["avoided_eal_all_sum_of_buildings"])
        <= 1e-6 * max(1.0, v["avoided_eal_all"])
        for v in p8.values()
    )
    checks.append(
        Check(
            "FM8 avoided loss: CRC's portfolio means against the sum over buildings",
            "difference of CRC's means with and without FM8 equals the sum of the buildings' "
            "weighted avoided losses, within 1e-6 relative",
            sums_ok,
            {
                k: [v["avoided_eal_all"], v["avoided_eal_all_sum_of_buildings"]]
                for k, v in p8.items()
            },
            1e-6,
        )
    )
    sub_mid = subs[subs.value_level == "mid"]
    numbers: dict[str, Any] = {
        "N_catalogue_runs": n,
        "M_synthetic_years": m,
        "lead": metrics["lead"],
        "avoided_eal_mid_usd": {
            f"{r.name}|{r.family}|{r.measure}": r.avoided_eal
            for r in sub_mid.itertuples()
            if r.height_m > 0
        },
        "fm8_portfolio": p8,
        "tornado": metrics["tornado"],
        "bootstrap": metrics["bootstrap"],
    }
    inputs = [
        Input.of(root / el.SELECTION, root=root),
        Input.of(el.EXPOSURES, root=paths.ROOT),
        Input.of(crc_adapter.CURVES, root=paths.ROOT),
        *[Input.of(p, root=paths.ROOT) for p in sorted(args.data.glob("*.csv"))],
        Input.of(args.data / "metrics.json", root=paths.ROOT),
        Input.of(args.data / "curves_modified.json", root=paths.ROOT),
    ]
    record = Record(
        id=RECORD_ID,
        stage="F7",
        title="Measures as curve modifications, outage, break-even benefit-cost",
        inputs=inputs,
        parameters=[
            Parameter("runs", n, "I", "f4/selection.json"),
            Parameter("synthetic_years_M", m, "P", "RainyDay NYEARS, CH-19"),
            Parameter("FM1_heights_m", list(measures.FM1_HEIGHTS_M), "P", "requirement FM1"),
            Parameter("FM2_height_m", measures.FM2_HEIGHT_M, "P", "requirement FM2"),
            Parameter("FM8_height_m", measures.FM8_HEIGHT_M, "P", "CH-32, f7-assumptions.md"),
            Parameter("FM8_sweep_m", list(measures.FM8_SWEEP_M), "P", "CH-32"),
            Parameter("FM8_reading_main", "zero", "P", "CH-32 as written; 'hold' a sensitivity"),
            Parameter("step_m", measures.STEP_M, "P", "requirement FM2"),
            Parameter("discount_rate_fema", bc.FEMA_RATE, "S", "fema-bca discount_rate"),
            Parameter(
                "discount_rate_sensitivity_not_a_fema_rate",
                bc.SENSITIVITY_RATE,
                "P",
                "revoked OMB A-94 (2023), fema-bca alternative_rate",
            ),
            *[
                Parameter(f"life_{k}_y", [v.main, v.low, v.high], "P", bc.LIFE_NOTE)
                for k, v in bc.LIVES.items()
            ],
            Parameter(
                "outage_depth_m",
                bc.OUTAGE_DEPTH_M,
                "S",
                "Hazus 7.0 Inventory TM Table 9-13 p. 9-17 (4 ft) + Flood TM §9.4.2 (0.1 ft); "
                "caveated",
            ),
            Parameter("reference_family", run.REFERENCE_FAMILY, "P", "as F6 sensitivities"),
            Parameter("life_draws", run.LIFE_DRAWS, "P", "FM4"),
            Parameter("life_seed", run.LIFE_SEED, "P", "FM4"),
            Parameter(
                "lead_asset", run.LEAD, "I", "demo-plan §4 rule on the Ida replay (F3, CH-21)"
            ),
            Parameter("measure_cost", "none assumed", "P", "FM3, f7-assumptions.md"),
            Parameter("customers_served", "none (FD7)", "P", "F1 left it empty"),
        ],
        numbers=numbers,
        tables={
            "substation_measures_mid": sub_mid.to_dict(orient="records"),
            "outage": metrics["outage"],
            "ratios": {
                k: {a: b for a, b in v.items() if a != "histogram"}
                for k, v in metrics["ratios"].items()
            },
            "identity": ident,
        },
        checks=checks,
        figures=figures,
        notes=[
            "Measures are modified damage curves sent to CRC as tables (Impact.tabulated) and "
            "evaluated at the F6 depths; CRC gives the means; the extension sums per year.",
            "No measure cost, customer count or value of lost load is used: break-even cost "
            "(BCR = 1) and BCR over a cost axis are shown instead.",
            "3.1% is not a FEMA rate (revoked OMB A-94, 2023); 7% is FEMA's rate since 2025-04-08.",
            "FM8 'zero' reading (CH-32 as written) sets damage to 0 between the first floor and H "
            "and keeps the curve below the first floor; the 'hold' reading keeps the damage of "
            "water at the floor: the two differ by a factor of about 4 (question for Yuri).",
            "Non-residential (FM8 second scope): Hazus classes outside RES1-RES6.",
        ],
    )
    path = record.write(args.records)
    print(json.dumps({"record": str(path), "passed": record.passed, "figures": figures}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
