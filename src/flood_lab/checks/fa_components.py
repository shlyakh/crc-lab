"""FA visual test: the lead substation as three components (FA1-FA4; CH-11, demo plan DP6).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.fa_components

Offline. Reads what ``python -m flood_lab.risk.fa_run`` wrote under ``site/flood/data/fa/`` and
F7's ``substation_measures.csv``, draws four figures under ``docs/flood/figures/fa/`` and writes
the record ``site/flood/tests/records/fa.json``. Every figure prints the number of storms it
rests on and says that the component curves are placeholders [P] and that the value shares are
an assumption from MISO Midcontinent unit costs, not a New York provider (equal thirds beside).

Pass rules: in each share set the components' shares sum to 1 and every component has a
height, a share and its own CRC impact (FA1); the whole-asset loss is the sum of the component
losses CRC computed (FA2); under the main rule FA-R1 the components reproduce the single-curve
loss of F6 per synthetic year within ``components.RECOMBINE_RTOL`` for both share sets (FA3),
and under FA-R2 the difference is explained by the switchgear share; the MISO-based shares in
the outputs are the ones ``component_shares`` derives; raising all three components equals F7's
FM1 for the site (FA4); no
one-component measure avoids more than raising the whole site.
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
    storms_text,
)
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import component_shares as cshares
from flood_lab.risk import components as comp
from flood_lab.risk import crc_adapter
from flood_lab.risk import event_loss as el
from flood_lab.risk import fa_run as run

RECORD_ID = "fa"
REL = "docs/flood/figures/fa"
DATA = run.OUT
COMPONENT_COLOURS = {"control_house": BLUE, "switchgear": ORANGE, "transformers": AQUA}
PLACEHOLDER = (
    "PLACEHOLDER [P]: component curves. ASSUMPTION [P]: value shares from MISO MTEP24 unit costs "
    "(MISO Midcontinent unit costs, not a New York provider); equal thirds as sensitivity"
)
MAIN = comp.MAIN_SHARES
#: the F7 reconciliation tolerance: F7's CSV holds 12 significant digits
F7_RTOL = 1e-10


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


def tex(text: str) -> str:
    """Dollar signs escaped for matplotlib, which reads a pair of them as mathematics."""
    return text.replace("$", r"\$")


def _footer(figure, txt: str) -> None:
    figure.text(0.01, 0.005, f"{txt}.\n{PLACEHOLDER}.", fontsize=7.5, color="#b45309")


def figure_curves(metrics: dict, txt: str, out: Path) -> str:
    plt = f3_model._plt()
    families = list(el.FAMILIES)
    figure, axes = plt.subplots(2, len(families), figsize=(16, 7.6), sharex=True, sharey="col")
    dmax = metrics["lead"]["max_depth_m"]
    for col, fam in enumerate(families):
        c = metrics["curves"][fam]
        single = np.array(c["single"])
        for row, rule in enumerate(comp.RULES):
            axis = axes[row, col]
            axis.plot(
                single[:, 0], single[:, 1], color=INK, lw=3.2, alpha=0.35, label="single curve (F6)"
            )
            for k, name in enumerate(comp.NAMES):
                p = np.array(c[rule][name])
                axis.plot(
                    p[:, 0],
                    p[:, 1],
                    color=COMPONENT_COLOURS[name],
                    lw=1.4,
                    ls=("-", "--", ":")[k],
                    label=f"{comp.by_name(name).label} [P]",
                )
            axis.axvline(dmax, color=INK2, lw=1, ls="-.")
            axis.set_xlim(0, 3.0)
            axis.set_title(f"{el.FAMILY_NAMES[fam]}\n{comp.RULE_NAMES[rule]}", fontsize=8.5)
            axis.set_xlabel("Depth above ground at the site, m")
            axis.set_ylabel("Damage ratio of the component")
            _style(axis)
    axes[0, 0].legend(fontsize=7, frameon=False, loc="upper left")
    axes[1, 0].text(
        0.98,
        0.04,
        f"dash-dot: deepest catalogue depth {dmax:.2f} m",
        transform=axes[1, 0].transAxes,
        fontsize=7,
        ha="right",
    )
    figure.suptitle(
        "Hudson Avenue as three components: each component's curve, by family and rule "
        "(FA-R1: the three lines lie on the single curve; "
        "FA-R2: switchgear read at depth - 0.9144 m, Hazus 2.1's 3 ft)",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.05, 1, 0.97))
    _footer(figure, txt)
    return _png(figure, "fa_curves.png", out)


def figure_recombination(annual: pd.DataFrame, metrics: dict, txt: str, out: Path) -> str:
    plt = f3_model._plt()
    value = metrics["lead"]["value_mid_usd_2026"]
    figure, axes = plt.subplots(1, 2, figsize=(12, 5.4))
    for axis, rule in zip(axes, comp.RULES, strict=True):
        top = 0.0
        for fam in el.FAMILIES:
            s = annual[f"single|{fam}"].to_numpy() / value
            w = annual[f"whole|{fam}|{rule}|{MAIN}"].to_numpy() / value
            wet = s > 0
            top = max(top, float(s.max()))
            r = metrics["recombination"][f"{fam}|{rule}|{MAIN}"]
            axis.scatter(
                s[wet],
                w[wet],
                s=22,
                color=FAMILY_COLOURS[fam],
                alpha=0.8,
                label=tex(
                    f"{el.FAMILY_NAMES[fam]}: EAL {money(r['eal_whole'])} vs "
                    f"{money(r['eal_single'])}"
                ),
            )
        x = np.array([0, top * 1.05])
        axis.plot(x, x, color=INK, lw=1, label="1:1")
        dry = 1 - comp.SHARE_SETS[MAIN]["switchgear"]
        axis.plot(x, x * dry, color=INK2, lw=1, ls=":", label=f"1 - switchgear share = {dry:.3f}")
        axis.set_xlabel("Single-curve damage ratio of the site in a wet year (F6)")
        axis.set_ylabel("Whole-asset damage ratio, sum of components (CRC)")
        axis.set_title(f"{comp.RULE_NAMES[rule]}; shares: MISO-based (assumption)", fontsize=9)
        axis.legend(fontsize=6.5, frameon=False, loc="upper left")
        _style(axis)
    n_wet = int((annual["lead_depth_m"] > 0).sum())
    figure.suptitle(
        f"Recombination test (FA3): components against the single curve, {n_wet} wet runs "
        "of the catalogue, four curve families",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.05, 1, 0.96))
    _footer(figure, txt)
    return _png(figure, "fa_recombination.png", out)


def _measure_label(target: str, h: float) -> str:
    who = "whole site" if target == "site" else comp.by_name(target).label
    return f"raise {who} {h:g} m [P]"


def figure_measures(results: pd.DataFrame, txt: str, out: Path) -> str:
    plt = f3_model._plt()
    figure, axes = plt.subplots(1, 2, figsize=(14, 6.4), sharey=True)
    order = [(t, h) for h in comp.RAISE_M for t in ("site", *comp.NAMES)]
    labels = [_measure_label(t, h) for t, h in order]
    y = np.arange(len(order))[::-1]
    factor = bc.annuity_factor(bc.FEMA_RATE, run.LIFE.main)
    for axis, rule in zip(axes, comp.RULES, strict=True):
        sub = results[(results.rule == rule) & (results.shares == MAIN)]
        ref = sub[sub.family == "low"].set_index("measure")
        eq = results[
            (results.rule == rule) & (results.shares == "equal") & (results.family == "low")
        ]
        eq = eq.set_index("measure")
        lo = sub.groupby("measure")["avoided_eal"].min()
        hi = sub.groupby("measure")["avoided_eal"].max()
        vals = [ref.loc[f"raise_{t}_{h:g}", "avoided_eal"] for t, h in order]
        lows = [lo[f"raise_{t}_{h:g}"] for t, h in order]
        highs = [hi[f"raise_{t}_{h:g}"] for t, h in order]
        colours = [INK2 if t == "site" else COMPONENT_COLOURS[t] for t, _ in order]
        axis.barh(y, vals, color=colours, alpha=0.85, height=0.6)
        axis.hlines(y, lows, highs, color=INK, lw=1.2)
        axis.plot(lows, y, "|", color=INK)
        axis.plot(highs, y, "|", color=INK)
        eq_vals = [eq.loc[f"raise_{t}_{h:g}", "avoided_eal"] for t, h in order]
        axis.plot(
            eq_vals, y, "x", color=INK, ms=5, label="equal thirds (sensitivity), Nirandjan F2"
        )
        for yi, v in zip(y, vals, strict=True):
            axis.text(
                max(v, 1.0) * 1.1,
                yi + 0.22,
                tex(f"{money(v)}; break-even {money(v * factor)}"),
                fontsize=6.5,
                va="center",
            )
        axis.set_xscale("symlog", linthresh=1e3)
        axis.set_xlim(0, 2e6)
        axis.set_yticks(y)
        axis.set_yticklabels(labels, fontsize=8)
        axis.set_xlabel("Avoided expected annual loss, USD 2026 (mid value [P])")
        axis.set_title(f"{comp.RULE_NAMES[rule]}", fontsize=9)
        axis.legend(fontsize=7, frameon=False, loc="lower right")
        _style(axis)
    figure.suptitle(
        "A measure on one component against raising the whole site (FA4). Bars: Nirandjan F2, "
        "MISO-based shares (assumption);\nwhiskers: range over the four families; x: equal thirds. "
        "Break-even at 7% (FEMA), 30 y [P]",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.05, 1, 0.93))
    _footer(figure, txt)
    return _png(figure, "fa_measures.png", out)


def figure_share_sweep(metrics: dict, results: pd.DataFrame, txt: str, out: Path) -> str:
    plt = f3_model._plt()
    sw = metrics["share_sweep"]
    shares = np.array(sw["shares"])
    figure, axis = plt.subplots(figsize=(11, 6.0))
    for h, colour in zip(comp.RAISE_M, (AQUA, PURPLE), strict=True):
        av = np.array(sw["avoided_eal"][f"control_house|{h:g}"])
        for rate, ls in ((bc.FEMA_RATE, "-"), (bc.SENSITIVITY_RATE, "--")):
            be = av * bc.annuity_factor(rate, run.LIFE.main)
            axis.plot(
                shares,
                be,
                color=colour,
                ls=ls,
                marker="o",
                ms=3,
                label=f"raise one component {h:g} m [P], {bc.RATE_LABEL[rate]}",
            )
    axis.axvline(comp.EQUAL_SHARE, color=INK2, lw=1, ls=":")
    axis.text(
        comp.EQUAL_SHARE + 0.005,
        0.02,
        "equal thirds",
        color=INK2,
        fontsize=7,
        rotation=90,
        transform=axis.get_xaxis_transform(),
    )
    for k, (name, sh) in enumerate(comp.SHARE_SETS[MAIN].items()):
        axis.axvline(sh, color=COMPONENT_COLOURS[name], lw=1.2, ls="--")
        axis.text(
            sh + 0.005,
            0.55 + 0.13 * k,
            f"{comp.by_name(name).label} {sh:.3f}\n(MISO-based)",
            color=COMPONENT_COLOURS[name],
            fontsize=7,
            transform=axis.get_xaxis_transform(),
        )
    axis.set_xlabel("Share of the site's value held by the raised component")
    axis.set_ylabel("Break-even cost (BCR = 1), USD 2026, life 30 y [P]")
    axis.set_title(
        "Break-even of a one-component raise over its value share\n(FA-R1, Nirandjan F2, mid "
        "value [P]; the same line for any of the three components)",
        fontsize=9,
    )
    axis.legend(fontsize=7.5, frameon=False, loc="lower right")
    _style(axis)
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    _footer(figure, txt)
    return _png(figure, "fa_share_sweep.png", out)


def figure_shares(shares_doc: dict, txt: str, out: Path) -> str:
    """The MISO-based shares: the one-at-a-time sweep and the shares over installed MVA."""
    plt = f3_model._plt()
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(15, 6.4), gridspec_kw={"width_ratios": [1.25, 1]}
    )
    rows = shares_doc["sweep"]
    labels = [r["case"] for r in rows]
    y = np.arange(len(rows))[::-1]
    start = np.zeros(len(rows))
    for name in comp.NAMES:
        v = np.array([r[f"share_{name}"] for r in rows])
        left.barh(
            y,
            v,
            left=start,
            color=COMPONENT_COLOURS[name],
            alpha=0.85,
            height=0.65,
            label=comp.by_name(name).label,
        )
        for yi, x0, vi in zip(y, start, v, strict=True):
            left.text(x0 + vi / 2, yi, f"{vi:.2f}", ha="center", va="center", fontsize=6.5)
        start += v
    left.set_yticks(y)
    left.set_yticklabels(labels, fontsize=7.5)
    left.set_xlim(0, 1)
    left.set_xlabel("Share of the direct cost (= value share after pro-rata common costs)")
    left.set_title(
        "One change at a time from the main list\n"
        "(6 positions, breaker-and-a-half, 4 x 93 MVA) [P]",
        fontsize=8.5,
    )
    left.legend(fontsize=7, frameon=False, loc="lower right", ncol=3, bbox_to_anchor=(1, -0.16))
    _style(left)
    mva = np.array(shares_doc["mva_total"])
    curves = shares_doc["mva_curve"]
    main_key = f"{cshares.MAIN.positions}|{cshares.MAIN.arrangement}"
    for name in comp.NAMES:
        band = np.array([curves[k][name] for k in curves])
        right.fill_between(
            mva, band.min(axis=0), band.max(axis=0), color=COMPONENT_COLOURS[name], alpha=0.18
        )
        right.plot(
            mva,
            curves[main_key][name],
            color=COMPONENT_COLOURS[name],
            lw=1.8,
            label=f"{comp.by_name(name).label}",
        )
    main_mva = cshares.MAIN.transformers * cshares.MAIN.mva_each
    right.axvline(main_mva, color=INK2, lw=1, ls=":")
    right.text(main_mva + 6, 0.93, f"main: {main_mva:g} MVA", fontsize=7, color=INK2)
    right.set_xlabel("Installed transformer capacity, MVA (4 units) [P]")
    right.set_ylabel("Value share")
    right.set_ylim(0, 1)
    right.set_title(
        "Shares over installed MVA. Line: 6 positions, breaker-and-a-half; band: MISO's six\n"
        "templates (4 or 6 positions x ring, breaker-and-a-half, double-breaker)",
        fontsize=8.5,
    )
    right.legend(fontsize=7, frameon=False, loc="upper right")
    _style(right)
    figure.suptitle(
        "Component value shares from MISO MTEP24 unit costs (Tables 2.3-2 to 2.3-13, 3.2-4, "
        "3.2-5) and an assumed 138 kV equipment list. ASSUMPTION: MISO Midcontinent unit costs, "
        "not a New York provider",
        fontsize=9.5,
    )
    figure.tight_layout(rect=(0, 0.04, 1, 0.95))
    figure.text(
        0.01,
        0.005,
        "Not in the guide: 138/27 kV transformers (138-69 kV $/MVA stands in) and 27 kV feeder "
        "switchgear (69 kV unit costs stand in, sensitivity only). Common costs pro rata. "
        "A cost model: no catalogue storm is used in this figure.",
        fontsize=7.5,
        color="#b45309",
    )
    return _png(figure, "fa_shares.png", out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=DATA)
    ap.add_argument("--figures", type=Path, default=paths.ROOT / REL)
    ap.add_argument("--records", type=Path, default=paths.SITE / "tests" / "records")
    args = ap.parse_args(argv)
    metrics = json.loads((args.data / "metrics.json").read_text())
    results = pd.read_csv(args.data / "results.csv")
    annual = pd.read_csv(args.data / "annual.csv")
    ctab = pd.read_csv(args.data / "components.csv")
    shares_doc = json.loads((args.data / "shares.json").read_text())
    n, m = metrics["catalogue"]["runs"], metrics["catalogue"]["M"]
    txt = storms_text(n, m)
    figures = [
        figure_curves(metrics, txt, args.figures),
        figure_recombination(annual, metrics, txt, args.figures),
        figure_measures(results, txt, args.figures),
        figure_share_sweep(metrics, results, txt, args.figures),
        figure_shares(shares_doc, txt, args.figures),
    ]

    # --- checks -------------------------------------------------------------------------------
    checks = []
    by_set = ctab.groupby("shares")["share"]
    fa1 = bool(
        all(abs(v - 1) <= 1e-12 for v in by_set.sum())
        and set(by_set.size()) == {3}
        and set(ctab["shares"]) == set(comp.SHARE_SETS)
        and ctab["height_m"].notna().all()
        and all(len(metrics["curves"][f][r]) == 3 for f in el.FAMILIES for r in comp.RULES)
    )
    checks.append(
        Check(
            "three components, each with a height, a share and its own CRC impact (FA1)",
            "control house, switchgear, transformers; in each share set (MISO-based, equal "
            "thirds) the shares sum to 1; one tabulated impact per component in every table",
            fa1,
            {
                "components": len(comp.NAMES),
                "share_sums": {k: float(v) for k, v in by_set.sum().items()},
            },
            "3 components, shares sum to 1 in each set",
            note="components: " + ", ".join(comp.NAMES),
        )
    )
    r = metrics["recombination"]
    sums = max(
        abs(v["eal_whole"] - v["eal_sum_of_components"]) / max(v["eal_whole"], 1.0)
        for v in r.values()
    )
    checks.append(
        Check(
            "whole-asset loss is the value-weighted sum of component losses from CRC (FA2)",
            "CRC's mean of the site's annual totals equals the sum of CRC's means per component",
            sums <= 1e-12,
            {"max_rel_difference": sums},
            1e-12,
        )
    )
    shared = {k: v for k, v in r.items() if "|shared|" in k}
    worst = max(v["max_rel_difference"] for v in shared.values())
    checks.append(
        Check(
            "FA3 recombination, rule FA-R1: components reproduce the single-curve result",
            "per synthetic year, curve family and share set, |whole - single| / max(single, 1 USD)",
            worst <= comp.RECOMBINE_RTOL,
            {k: v["max_rel_difference"] for k, v in shared.items()},
            comp.RECOMBINE_RTOL,
            proposed=True,
            note="exact by construction for any shares: one shared curve, shares summing to 1",
        )
    )
    eq = {k: v for k, v in r.items() if "|eq9_1|" in k}
    sw = comp.by_name("switchgear")
    dry = metrics["lead"]["max_depth_m"] < sw.height_m
    explained = {
        k: (1.0 - comp.SHARE_SETS[k.split("|")[2]]["switchgear"]) if dry else None for k in eq
    }
    ratios = {k: v["eal_whole"] / v["eal_single"] for k, v in eq.items()}
    checks.append(
        Check(
            "FA3 recombination, rule FA-R2 (Hazus Eq. 9-1): the difference and its cause",
            "whole-asset EAL / single-curve EAL per family and share set; the cause holds when "
            "no catalogue depth at the site reaches the switchgear height, so the ratio is 1 - "
            "switchgear share of that set (within 1e-12)",
            bool(dry and all(abs(x - explained[k]) <= 1e-12 for k, x in ratios.items())),
            {
                "ratios": ratios,
                "max_depth_m": metrics["lead"]["max_depth_m"],
                "explained_ratio": explained,
            },
            "1 - share of switchgear",
            note="the difference is not a failure of the prototype: the single curve already "
            "assumes switchgear at 3 ft (0.9144 m) and damages from 0 m, and FA-R2 counts that "
            "height a second time",
        )
    )
    f7c = metrics["f7_reconciliation"]
    f7_ok = all(abs(v["fa"] - v["f7"]) <= F7_RTOL * max(abs(v["f7"]), 1.0) for v in f7c.values())
    checks.append(
        Check(
            "raising all three components equals F7's FM1 for the site (FA4)",
            "rule FA-R1, raise 0.3 and 0.9 m, four families, mid value: avoided EAL against F7's "
            "substation_measures.csv",
            f7_ok,
            f7c,
            F7_RTOL,
        )
    )
    over = []
    excess = 0.0
    for (fam, rule, sset, h), g in results[results.measure != "baseline"].groupby(
        ["family", "rule", "shares", "raise_m"]
    ):
        site = g[g.target == "site"]["avoided_eal"].iloc[0]
        for row in g[g.target != "site"].itertuples():
            excess = max(excess, float(row.avoided_eal - site))
            if row.avoided_eal > site + 1e-6:
                over.append(f"{fam}|{rule}|{sset}|{h}|{row.target}")
    checks.append(
        Check(
            "no one-component measure avoids more than raising the whole site",
            "avoided EAL of each component raise <= that of the site raise, same height, family, "
            "rule and share set (allowance 1e-6 USD)",
            not over,
            excess,
            1e-6,
            unit="USD",
            note="largest excess of a component raise's avoided EAL over the site raise's"
            + (f"; cases above: {', '.join(over)}" if over else "; no case above"),
        )
    )

    derived = cshares.shares(cshares.MAIN)
    stored = shares_doc["shares"]
    used = comp.SHARE_SETS[MAIN]
    same = all(
        abs(derived[k] - stored[k]) <= 1e-12 and abs(derived[k] - used[k]) <= 1e-12
        for k in comp.NAMES
    )
    checks.append(
        Check(
            "the MISO-based shares in the outputs are the ones derived from the unit costs",
            "component_shares.shares(MAIN) = shares.json = the shares the composite tables used",
            bool(same and abs(sum(derived.values()) - 1) <= 1e-12),
            {"derived": derived, "stored": stored, "used": used},
            1e-12,
        )
    )

    ref = results[(results.family == "low") & (results.shares == MAIN)]
    ref_equal = results[(results.family == "low") & (results.shares == "equal")]
    numbers: dict[str, Any] = {
        "N_catalogue_runs": n,
        "M_synthetic_years": m,
        "lead": metrics["lead"],
        "recombination": r,
        "share_sets": comp.SHARE_SETS,
        "main_shares": MAIN,
        "miso_direct_costs_usd": shares_doc["direct_costs_usd"],
        "miso_table_4_2_2_rebuild": shares_doc["table_4_2_2_rebuild"],
        "avoided_eal_mid_usd": {
            f"{row.family}|{row.rule}|{row.shares}|{row.measure}": row.avoided_eal
            for row in results.itertuples()
            if row.measure != "baseline"
        },
        "break_even_7pct_30y_nirandjan": {
            f"{row['rule']}|{row['shares']}|{row['measure']}": row["break_even_0.07_main"]
            for row in pd.concat([ref, ref_equal]).to_dict(orient="records")
            if row["measure"] != "baseline"
        },
    }
    record = Record(
        id=RECORD_ID,
        stage="FA",
        title="Component prototype: Hudson Avenue as three components through CRC",
        inputs=[
            Input.of(el.EXPOSURES, root=paths.ROOT),
            Input.of(crc_adapter.CURVES, root=paths.ROOT),
            Input.of(run.F7_DATA / "substation_measures.csv", root=paths.ROOT),
            *[
                Input.of(args.data / p, root=paths.ROOT)
                for p in (
                    "components.csv",
                    "results.csv",
                    "annual.csv",
                    "metrics.json",
                    "shares.json",
                )
            ],
        ],
        parameters=[
            Parameter("lead_asset", run.LEAD, "I", "demo-plan §4 rule (F3, CH-21), as F7"),
            Parameter("value_mid_usd_2026", metrics["lead"]["value_mid_usd_2026"], "P", "FD4"),
            *[
                Parameter(f"height_{c.name}_m", c.height_m, c.height_tag, c.height_source)
                for c in comp.COMPONENTS
            ],
            *[
                Parameter(f"share_{sset}_{c.name}", c.share, c.share_tag, comp.SHARE_SOURCES[sset])
                for sset in comp.SHARE_SETS
                for c in comp.components_for(sset)
            ],
            Parameter(
                "shares_main", MAIN, "P", "Yuri, 2026-11-28: MISO-based, labelled an assumption"
            ),
            *[
                Parameter(f"equipment_{k}", v, "P", cshares.MAIN_NOTES.get(k, "component_shares"))
                for k, v in shares_doc["equipment_list"].items()
                if k not in ("tags", "notes")
            ],
            Parameter(
                "transformer_usd_per_mva",
                cshares.transformer_per_mva(),
                "P",
                cshares.MAIN_NOTES["transformer_cost"],
            ),
            Parameter(
                "common_costs",
                "pro rata",
                "P",
                ", ".join(cshares.COMMON_ITEMS) + " allocated pro rata to direct costs",
            ),
            Parameter("rule_main", "FA-R1 shared curve", "P", "accepted by Yuri, 2026-11-28"),
            Parameter(
                "rule_sensitivity",
                "FA-R2 depth minus height",
                "P",
                "Hazus 7.0 Flood TM Eq. 9-1 (utility components Hazus analyses), by analogy",
            ),
            Parameter("raise_m", list(comp.RAISE_M), "P", "requirement FM1, as F7"),
            Parameter("recombine_rtol", comp.RECOMBINE_RTOL, "P", "rounding allowance"),
            Parameter("discount_rate_fema", bc.FEMA_RATE, "S", "fema-bca discount_rate"),
            Parameter(
                "discount_rate_sensitivity_not_a_fema_rate",
                bc.SENSITIVITY_RATE,
                "P",
                "revoked OMB A-94 (2023), fema-bca alternative_rate",
            ),
            Parameter(
                "life_FM1_y", [run.LIFE.main, run.LIFE.low, run.LIFE.high], "P", bc.LIFE_NOTE
            ),
            Parameter("measure_cost", "none assumed", "P", "FM3, f7-assumptions.md"),
        ],
        numbers=numbers,
        tables={
            "components": ctab.to_dict(orient="records"),
            "results_nirandjan": ref.drop(columns=["curve_id"]).to_dict(orient="records"),
            "results_nirandjan_equal_thirds": ref_equal.drop(columns=["curve_id"]).to_dict(
                orient="records"
            ),
            "miso_share_sweep": shares_doc["sweep"],
        },
        checks=checks,
        figures=figures,
        notes=[
            "Every component curve is a placeholder [P]: no source read gives per-component "
            "substation curves. The value shares are derived from MISO MTEP24 unit costs and an "
            "assumed equipment list: an assumption, MISO Midcontinent unit costs, not a New York "
            "provider (Con Edison area substations differ); equal thirds are the sensitivity.",
            "The switchgear height, 3 ft (0.9144 m), is read in Hazus-MH 2.1 Flood TM Table 7.9 "
            "footnote 2 (p. 7-20); Nirandjan et al. 2024 s. 3.1.1 print it as 0.91 m.",
            "Under FA-R1 (main rule, accepted 2026-11-28) a one-component measure avoids its share "
            "times what the same raise of the whole site avoids: the prototype shows the route "
            "through CRC, not new physics.",
            "Components are exposures of one CRC event-loss table (one Impact.tabulated each); "
            "CRC has no composite asset, so the grouping is by component id (site#component).",
            "3.1% is not a FEMA rate (revoked OMB A-94, 2023); 7% is FEMA's rate since 2025-04-08.",
        ],
    )
    path = record.write(args.records)
    print(json.dumps({"record": str(path), "passed": record.passed, "figures": figures}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
