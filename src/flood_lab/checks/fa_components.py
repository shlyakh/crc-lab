"""FA visual test: the lead substation as three components (FA1-FA4; CH-11, demo plan DP6).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.fa_components

Offline. Reads what ``python -m flood_lab.risk.fa_run`` wrote under ``site/flood/data/fa/`` and
F7's ``substation_measures.csv``, draws four figures under ``docs/flood/figures/fa/`` and writes
the record ``site/flood/tests/records/fa.json``. Every figure prints the number of storms it
rests on and says that the component shares and curves are placeholders [P].

Pass rules: the components' shares sum to 1 and every component has a height, a share and its
own CRC impact (FA1); the whole-asset loss is the sum of the component losses CRC computed (FA2);
under the main rule FA-R1 the components reproduce the single-curve loss of F6 per synthetic
year within ``components.RECOMBINE_RTOL`` (FA3), and under FA-R2 the difference is reported,
not passed or failed; raising all three components equals F7's FM1 for the site (FA4); no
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
from flood_lab.risk import components as comp
from flood_lab.risk import crc_adapter
from flood_lab.risk import event_loss as el
from flood_lab.risk import fa_run as run

RECORD_ID = "fa"
REL = "docs/flood/figures/fa"
DATA = run.OUT
COMPONENT_COLOURS = {"control_house": BLUE, "switchgear": ORANGE, "transformers": AQUA}
PLACEHOLDER = "PLACEHOLDER [P]: component value shares (1/3 each) and component curves"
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
    figure.text(0.01, 0.005, f"{txt}. {PLACEHOLDER}.", fontsize=7.5, color="#b45309")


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
        "FA-R2: switchgear read at depth - 0.91 m)",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.03, 1, 0.97))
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
            w = annual[f"whole|{fam}|{rule}"].to_numpy() / value
            wet = s > 0
            top = max(top, float(s.max()))
            r = metrics["recombination"][f"{fam}|{rule}"]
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
        axis.plot(x, x * 2 / 3, color=INK2, lw=1, ls=":", label="2/3 of the single curve")
        axis.set_xlabel("Single-curve damage ratio of the site in a wet year (F6)")
        axis.set_ylabel("Whole-asset damage ratio, sum of components (CRC)")
        axis.set_title(comp.RULE_NAMES[rule], fontsize=9)
        axis.legend(fontsize=6.5, frameon=False, loc="upper left")
        _style(axis)
    n_wet = int((annual["lead_depth_m"] > 0).sum())
    figure.suptitle(
        f"Recombination test (FA3): components against the single curve, {n_wet} wet runs "
        "of the catalogue, four curve families",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.03, 1, 0.96))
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
        sub = results[results.rule == rule]
        ref = sub[sub.family == "low"].set_index("measure")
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
        _style(axis)
    figure.suptitle(
        "A measure on one component against raising the whole site (FA4). Bars: Nirandjan F2; "
        "whiskers: range over the four families. Break-even at 7% (FEMA), 30 y [P]",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.03, 1, 0.95))
    _footer(figure, txt)
    return _png(figure, "fa_measures.png", out)


def figure_share_sweep(metrics: dict, results: pd.DataFrame, txt: str, out: Path) -> str:
    plt = f3_model._plt()
    sw = metrics["share_sweep"]
    shares = np.array(sw["shares"])
    figure, axis = plt.subplots(figsize=(8.6, 5.4))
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
    axis.axvline(comp.EQUAL_SHARE, color="#b45309", lw=1, ls=":")
    axis.text(
        comp.EQUAL_SHARE + 0.01,
        0.02,
        "share used: 1/3 [P]",
        color="#b45309",
        fontsize=8,
        transform=axis.get_xaxis_transform(),
    )
    axis.set_xlabel("Share of the site's value held by the raised component")
    axis.set_ylabel("Break-even cost (BCR = 1), USD 2026, life 30 y [P]")
    axis.set_title(
        "Break-even of a one-component raise over its value share\n(FA-R1, Nirandjan F2, mid "
        "value [P]; the same line for any of the three components)",
        fontsize=9,
    )
    axis.legend(fontsize=7.5, frameon=False, loc="upper left")
    _style(axis)
    figure.tight_layout(rect=(0, 0.04, 1, 1))
    _footer(figure, txt)
    return _png(figure, "fa_share_sweep.png", out)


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
    n, m = metrics["catalogue"]["runs"], metrics["catalogue"]["M"]
    txt = storms_text(n, m)
    figures = [
        figure_curves(metrics, txt, args.figures),
        figure_recombination(annual, metrics, txt, args.figures),
        figure_measures(results, txt, args.figures),
        figure_share_sweep(metrics, results, txt, args.figures),
    ]

    # --- checks -------------------------------------------------------------------------------
    checks = []
    fa1 = bool(
        abs(ctab["share"].sum() - 1) <= 1e-12
        and len(ctab) == 3
        and ctab["height_m"].notna().all()
        and all(len(metrics["curves"][f][r]) == 3 for f in el.FAMILIES for r in comp.RULES)
    )
    checks.append(
        Check(
            "three components, each with a height, a share and its own CRC impact (FA1)",
            "control house, switchgear, transformers; shares sum to 1; one tabulated impact per "
            "component in every table",
            fa1,
            {"components": ctab["component"].tolist(), "share_sum": float(ctab["share"].sum())},
            "3 components, shares sum to 1",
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
    shared = {k: v for k, v in r.items() if k.endswith("|shared")}
    worst = max(v["max_rel_difference"] for v in shared.values())
    checks.append(
        Check(
            "FA3 recombination, rule FA-R1: components reproduce the single-curve result",
            "per synthetic year and curve family, |whole - single| / max(single, 1 USD)",
            worst <= comp.RECOMBINE_RTOL,
            {k: v["max_rel_difference"] for k, v in shared.items()},
            comp.RECOMBINE_RTOL,
            proposed=True,
            note="exact by construction: one shared curve, shares summing to 1",
        )
    )
    eq = {k: v for k, v in r.items() if k.endswith("|eq9_1")}
    sw = comp.by_name("switchgear")
    dry = metrics["lead"]["max_depth_m"] < sw.height_m
    explained = 1.0 - sw.share if dry else None
    ratios = {k: v["eal_whole"] / v["eal_single"] for k, v in eq.items()}
    checks.append(
        Check(
            "FA3 recombination, rule FA-R2 (Hazus Eq. 9-1): the difference and its cause",
            "whole-asset EAL / single-curve EAL per family; the cause holds when no catalogue "
            "depth at the site reaches the switchgear height, so the ratio is 1 - switchgear "
            "share (within 1e-12)",
            bool(dry and all(abs(x - explained) <= 1e-12 for x in ratios.values())),
            {
                "ratios": ratios,
                "max_depth_m": metrics["lead"]["max_depth_m"],
                "explained_ratio": explained,
            },
            "1 - share of switchgear",
            note="the difference is not a failure of the prototype: the single curve already "
            "assumes switchgear at 0.91 m and damages from 0 m, and FA-R2 counts that height "
            "a second time",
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
    for (fam, rule, h), g in results[results.measure != "baseline"].groupby(
        ["family", "rule", "raise_m"]
    ):
        site = g[g.target == "site"]["avoided_eal"].iloc[0]
        for row in g[g.target != "site"].itertuples():
            if row.avoided_eal > site + 1e-6:
                over.append(f"{fam}|{rule}|{h}|{row.target}")
    checks.append(
        Check(
            "no one-component measure avoids more than raising the whole site",
            "avoided EAL of each component raise <= that of the site raise, same height, family "
            "and rule (allowance 1e-6 USD)",
            not over,
            {"cases_above": over},
            "none above",
        )
    )

    ref = results[results.family == "low"]
    numbers: dict[str, Any] = {
        "N_catalogue_runs": n,
        "M_synthetic_years": m,
        "lead": metrics["lead"],
        "recombination": r,
        "avoided_eal_mid_usd": {
            f"{row.family}|{row.rule}|{row.measure}": row.avoided_eal
            for row in results.itertuples()
            if row.measure != "baseline"
        },
        "break_even_7pct_30y_nirandjan": {
            f"{row['rule']}|{row['measure']}": row["break_even_0.07_main"]
            for row in ref.to_dict(orient="records")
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
                for p in ("components.csv", "results.csv", "annual.csv", "metrics.json")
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
                Parameter(f"share_{c.name}", c.share, c.share_tag, comp.SHARE_SOURCE)
                for c in comp.COMPONENTS
            ],
            Parameter("rule_main", "FA-R1 shared curve", "P", "components.py"),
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
        },
        checks=checks,
        figures=figures,
        notes=[
            "Every component share and component curve is a placeholder [P]: no source read gives "
            "per-component substation curves or value shares. The switchgear height (0.91 m) is "
            "FEMA 2013's assumption as Nirandjan et al. 2024 s. 3.1.1 report it.",
            "Under FA-R1 a one-component measure avoids its share times what the same raise of "
            "the whole site avoids: the prototype shows the route through CRC, not new physics.",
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
