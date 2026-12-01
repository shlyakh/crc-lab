"""C6: coastal loss, the raise, and the combination with rain (coastal FR-7, FR-8, FR-10).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c6_loss

Reads the C5 inputs (hazard band, transfer table: the solver's ladder when it has the plan's five
cut-line rungs, else the bathtub, labelled), the rain study's catalogue through
``single_asset.run`` and its CRC tables (needs ``data/cache/flood/f4``), and writes

* ``site/flood/data/coastal/substation_coastal_results.csv`` (long table);
* ``site/flood/data/coastal/headline.json`` (the side-by-side table for the page and the slide);
* ``docs/flood/figures/c6/eal_bars.png`` and ``break_even.png``;
* the record ``site/flood/tests/records/c6.json``.

Checksums of every committed file under ``site/flood/data/f6``, ``f7`` and ``f11`` are taken before
and after; a change is a failed check (the rain-only results must not move).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import textwrap
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.checks import c5_depth_frequency as c5
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import hazard, loss
from flood_lab.records import Check, Input, Parameter, Record, verdict_caption
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import event_loss as el
from lab_common.io import write_json_atomic, write_text_atomic

RECORD_ID = "c6"
REL = "docs/flood/figures/c6"
OUT = paths.SITE / "data" / "coastal"
CSV_OUT = OUT / "substation_coastal_results.csv"
HEADLINE = OUT / "headline.json"
BEYOND_NOTE = "not estimated beyond it"
RAIN_FOLDERS = tuple(paths.SITE / "data" / x for x in ("f6", "f7", "f11"))
PWET_TOL = 0.005
SUM_RTOL = 1e-9
FR7_RTOL = 1e-9
HAZARD_COLOURS = {"rain": "#666666", "coastal": "#257de0", "combined": "#00b894"}
SITE_CASES = (
    ("S-339711332", "protected"),
    ("S-339711332", "unprotected"),
    ("S-383102724", "unprotected"),
    ("S-383110539", "unprotected"),
    ("S-250386730", "unprotected"),
)
COLUMNS = (
    "site",
    "name",
    "case",
    "hazard_source",
    "transfer_source",
    "family",
    "value_level",
    "hazard",
    "p_wet",
    "depth_100y_m",
    "eal_usd",
    "eal_raised_usd",
    "avoided_usd",
    "avoided_upper_full_tail_credit_usd",
    "share_of_eal_from_years_beyond_curve_end",
    "break_even_7pct_main_usd",
    "break_even_7pct_low_usd",
    "break_even_7pct_high_usd",
    "break_even_3p1pct_main_usd",
    "break_even_7pct_main_upper_full_tail_credit_usd",
    "oos_1p25_baseline",
    "oos_1p25_raised",
    "oos_0p5_baseline",
    "oos_0p5_raised",
    "measure",
    "flags",
)


def digest() -> dict[str, str]:
    out = {}
    for folder in RAIN_FOLDERS:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(paths.ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def p_text(v: Any) -> str:
    if v is None:
        return "not estimated"
    if isinstance(v, dict):
        if "at_least" in v:
            return f"{v['at_least']:.6g} to <{v['below']:.4g} inside the curve; {BEYOND_NOTE}"
        return f"<{v['below']:.4g} inside the curve; {BEYOND_NOTE}"
    return f"{v:.6g}"


def num(v: Any) -> str:
    return "" if v is None else f"{v:.6g}" if isinstance(v, float) else str(v)


def oos_value(entry: Any) -> Any:
    if isinstance(entry, dict) and "p" in entry:
        if entry["p"] is not None:
            return entry["p"]
        return None if entry["below"] is None else {"below": entry["below"]}
    return entry


def write_csv(rows: list[dict]) -> None:
    buffer = io.StringIO()
    w = csv.writer(buffer, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in rows:
        oos = {f"{x}_{k}": oos_value(r["oos"][x][k]) for x in r["oos"] for k in r["oos"][x]}
        w.writerow(
            [
                r["site"],
                r["name"],
                r["case"],
                r["hazard_source"],
                r["transfer_source"],
                r["family"],
                r["value_level"],
                r["hazard"],
                p_text(r["p_wet"]),
                num(r["depth_100y_m"]),
                num(r["eal"]),
                num(r["eal_raised"]),
                num(r["avoided"]),
                num(r.get("avoided_upper")),
                num(r.get("tail_share")),
                num(r["break_even_7%_main"]),
                num(r["break_even_7%_low"]),
                num(r["break_even_7%_high"]),
                num(r["break_even_3.1%_main"]),
                num(r.get("break_even_upper_7%_main")),
                p_text(oos["1.25_baseline"]),
                p_text(oos["1.25_raised"]),
                p_text(oos["0.5_baseline"]),
                p_text(oos["0.5_raised"]),
                r["measure"],
                r["flags"],
            ]
        )
    write_text_atomic(CSV_OUT, buffer.getvalue())


# --- headline ------------------------------------------------------------------------------------


def headline(rows, coastal, rain, sim, salt, stress_rows, label, verdict) -> dict[str, Any]:
    by = {
        (r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"], r["hazard"]): r
        for r in rows
    }
    sites_out = []
    for site, name in df.SITES.items():
        cases = {}
        for s, case in SITE_CASES:
            if s != site:
                continue
            entry = {}
            for hz in ("rain", "coastal", "combined"):
                c = by[(site, case, "central", "low", "mid", hz)]
                dc = coastal["curves"][(site, case, "central")]
                d500 = (
                    rain[site]["depth_500y_m"]
                    if hz == "rain"
                    else (dc.depths[500] if hz == "coastal" else None)
                )
                e = {
                    "p_wet": c["p_wet"],
                    "p_wet_text": p_text(c["p_wet"]),
                    "depth_100y_m": c["depth_100y_m"],
                    "depth_500y_m": d500,
                    "eal_mid_usd": {},
                    "break_even_raise_7pct_main_usd": {},
                    "break_even_raise_7pct_main_usd_upper_full_tail_credit": {},
                    "avoided_mid_usd": {},
                    "avoided_mid_usd_upper_full_tail_credit": {},
                    "share_of_eal_from_years_beyond_curve_end": {},
                    "out_of_service": {
                        x: {k: oos_value(v) for k, v in c["oos"][x].items()} for x in c["oos"]
                    },
                    "measure": c["measure"],
                }
                for fam in el.FAMILIES:
                    vals = {
                        src: by[(site, case, src, fam, "mid", hz)]["eal"]
                        for src in ("low", "central", "high")
                    }
                    e["eal_mid_usd"][fam] = {
                        "central": vals["central"],
                        "low_source": vals["low"],
                        "high_source": vals["high"],
                    }
                    here = by[(site, case, "central", fam, "mid", hz)]
                    e["break_even_raise_7pct_main_usd"][fam] = here["break_even_7%_main"]
                    e["break_even_raise_7pct_main_usd_upper_full_tail_credit"][fam] = here[
                        "break_even_upper_7%_main"
                    ]
                    e["avoided_mid_usd"][fam] = here["avoided"]
                    e["avoided_mid_usd_upper_full_tail_credit"][fam] = here["avoided_upper"]
                    e["share_of_eal_from_years_beyond_curve_end"][fam] = {
                        src: by[(site, case, src, fam, "mid", hz)].get("tail_share")
                        for src in ("low", "central", "high")
                    }
                if hz == "coastal":
                    e |= {
                        "wetting_level_m": dc.wetting_level_m,
                        "t_wet_y": dc.t_wet_y,
                        "t_end_y": dc.t_end_y,
                        "end_bound": dc.end_bound,
                        "status": dc.status,
                    }
                if hz == "rain":
                    e["depth_measure"] = "lead depth (exceeded on 25 m2 of open ground)"
                if hz == "combined":
                    e["depth_note"] = "depths not combined: rain and coastal are different measures"
                entry[hz] = e
            cases[case] = entry
        sites_out.append(
            {"site": site, "name": name, "headline_case": loss.HEADLINE_CASE[site], "cases": cases}
        )
    tails = [{k: v for k, v in r.items()} for r in sim["rows"] if r["hazard_source"] == "central"]
    return {
        "title": "Rain, coastal (surge + tide) and combined, four substations",
        "transfer_function": label,
        "hazard": "CHS/NACCS save point 13850 mean (central), 95% limit (high), FEMA preliminary "
        "K-49 with NOAA gauge levels below 10 y (low); 2026 sea level +0.10 m [P]",
        "verdict": verdict,
        "value_level": "mid [P]",
        "families": dict(el.FAMILY_NAMES),
        "rate": "7% (FEMA)",
        "lives_y": {k: [v.main, v.low, v.high] for k, v in bc.LIVES.items() if k in ("FM1", "FM2")},
        "sites": sites_out,
        "tails_mid_central": {
            "rows": tails,
            "seed": sim["seed"],
            "sampling": sim["sampling"],
            "note": sim["note"],
        },
        "cost_benchmarks": loss.cost_benchmarks(),
        "saltwater": {
            "factors": list(loss.SALT_FACTORS),
            "default": loss.SALT_DEFAULT,
            "tag": "P",
            "note": "rain-case damage x factor, coastal unchanged (requirements 6 item 7)",
            "rows": salt,
        },
        "stress": {"rows": stress_rows},
        "notes": [
            "Coastal P(wet) and depth: still-water level at the site less the site's ground level; "
            "rain: the lead depth (25 m2 rule). Different measures.",
            "Years rarer than each coastal curve's end are not estimated; the coastal expected "
            "annual loss counts them at the end's depth: a lower bound.",
            "Farragut protected: the raise is the wall crest from +14.0 ft to +16.95 ft NAVD88; "
            "rain is taken to gain nothing from it [P]. Elsewhere: equipment raised 0.9 m.",
            "Avoided loss and break-even take no credit for years beyond the hazard curve's end: "
            "where the raised wall lies beyond the curve's end, the raised case counts those years "
            "at the baseline's end depth. The figure with full credit for them is given beside it "
            "as the upper end of the range ('upper_full_tail_credit').",
            "share_of_eal_from_years_beyond_curve_end: the part of the coastal expected annual "
            "loss from years rarer than the curve's end (central: beyond 1000 y; low: beyond "
            "500 y; high: beyond the ladder's top), counted at the end's depth.",
            "Rain and coastal treated as independent; the joint tail is understated.",
            c5.DISCLAIMER,
        ],
        "disclaimer": c5.DISCLAIMER,
    }


# --- figures -------------------------------------------------------------------------------------


def _label(site, case) -> str:
    name = df.SITES[site]
    return f"{name}\n{case}" if site == df.FARRAGUT else name


def fig_eal(rows, band, label, verdict) -> str:
    plt = c5.f3_model._plt()
    by = {
        (r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"], r["hazard"]): r
        for r in rows
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 10.2), sharey=True)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.16, hspace=0.42, wspace=0.06)
    floor = 1.0
    x = np.arange(len(SITE_CASES))
    width = 0.26
    for ax, fam in zip(axes.ravel(), el.FAMILIES, strict=True):
        for k, hz in enumerate(("rain", "coastal", "combined")):
            mid, lo, hi = [], [], []
            for site, case in SITE_CASES:
                vals = [
                    by[(site, case, s, fam, "mid", hz)]["eal"] for s in ("central", "low", "high")
                ]
                c, a, b = (v if v is not None else math.nan for v in vals)
                mid.append(c)
                lo.append(min(a, b, c))
                hi.append(max(a, b, c))
            pos = x + (k - 1) * width
            heights = [max(v, floor) for v in mid]
            ax.bar(pos, heights, width * 0.92, color=HAZARD_COLOURS[hz], label=hz, bottom=0)
            err = [
                [max(m, floor) - max(lo_, floor) for m, lo_ in zip(mid, lo, strict=True)],
                [max(hi_, floor) - max(m, floor) for m, hi_ in zip(mid, hi, strict=True)],
            ]
            if hz != "rain":
                ax.errorbar(pos, heights, yerr=err, fmt="none", ecolor="#191919", lw=0.9, capsize=2)
            for p_, m in zip(pos, mid, strict=True):
                if not m > floor:
                    ax.text(p_, floor * 1.3, "0", ha="center", fontsize=7, color="#191919")
        ax.set_yscale("log")
        ax.set_ylim(floor, 3e7)
        ax.set_xticks(x, [_label(s, c) for s, c in SITE_CASES], fontsize=8)
        ax.set_title(f"{el.FAMILY_NAMES[fam]} (family '{fam}')", fontsize=10)
        ax.grid(axis="y", alpha=0.3, which="major")
    for ax in axes[:, 0]:
        ax.set_ylabel("Expected annual loss, USD (log scale; 0 marked '0')")
    axes[0, 0].legend(fontsize=9, loc="upper right")
    fig.suptitle(
        "Expected annual loss: rain, coastal and combined (central hazard; whiskers: low to high "
        "hazard source; mid value [P])",
        fontsize=11.5,
    )
    cases = "; ".join(c5.CASE_LABELS.values())
    fig.text(
        0.01,
        0.01,
        "\n".join(c5.footer_lines(band, label, verdict, cases)),
        fontsize=7,
        color="#666666",
        va="bottom",
        ha="left",
    )
    return png(fig, "eal_bars.png")


def fig_break_even(rows, band, label, verdict) -> str:
    plt = c5.f3_model._plt()
    by = {
        (r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"], r["hazard"]): r
        for r in rows
    }
    bench = loss.cost_benchmarks()
    fig, axes = plt.subplots(2, 2, figsize=(13, 10.2), sharey=True)
    fig.subplots_adjust(left=0.08, right=0.86, top=0.9, bottom=0.16, hspace=0.42, wspace=0.06)
    floor = 1e3
    x = np.arange(len(SITE_CASES))
    width = 0.36
    for ax, fam in zip(axes.ravel(), el.FAMILIES, strict=True):
        for k, hz in enumerate(("rain", "combined")):
            vals = [
                by[(s, c, "central", fam, "mid", hz)]["break_even_7%_main"] for s, c in SITE_CASES
            ]
            pos = x + (k - 0.5) * width
            ax.bar(
                pos,
                [max(v or 0, floor) for v in vals],
                width * 0.92,
                color=HAZARD_COLOURS[hz],
                label="rain only (equipment raised 0.9 m)" if hz == "rain" else "rain + coastal",
            )
            upper = [
                by[(s, c, "central", fam, "mid", hz)]["break_even_upper_7%_main"]
                for s, c in SITE_CASES
            ]
            for p_, v, u_ in zip(pos, vals, upper, strict=True):
                if not (v or 0) > floor:
                    ax.text(p_, floor * 1.3, "0", ha="center", fontsize=7)
                if (u_ or 0) > (v or 0) * (1 + 1e-9):
                    ax.plot([p_, p_], [max(v or 0, floor), u_], color="#191919", lw=1.0)
                    ax.plot([p_], [u_], marker="_", ms=8, color="#191919")
        for name, usd in bench["usd"].items():
            ax.axhline(usd, color="#f47230" if name == "Farragut" else "#bbbbbb", lw=0.8, ls="--")
        ax.set_yscale("log")
        ax.set_ylim(floor, 1e9)
        ax.set_xticks(x, [_label(s, c) for s, c in SITE_CASES], fontsize=8)
        ax.set_title(f"{el.FAMILY_NAMES[fam]} (family '{fam}')", fontsize=10)
        ax.grid(axis="y", alpha=0.3, which="major")
    for ax in axes[:, 1]:
        for name, usd, y in label_positions(bench["usd"]):
            colour = "#c04a10" if name == "Farragut" else "#666666"
            ax.annotate(
                f"{name} \\${usd / 1e6:g}M",
                xy=(4.55, usd),
                xytext=(4.85, y),
                fontsize=6.5,
                va="center",
                color=colour,
                annotation_clip=False,
                arrowprops={"arrowstyle": "-", "color": colour, "lw": 0.5},
            )
    for ax in axes[:, 0]:
        ax.set_ylabel("Break-even cost of the raise, USD (7%, main life; log scale)")
    axes[0, 0].legend(fontsize=8.5, loc="upper left")
    fig.suptitle(
        "Break-even cost of the raise: rain only against rain + coastal (central hazard, mid "
        "value [P]); dashed: project totals of section 12.6 [P], nominal\nBars: no credit for "
        "years beyond the hazard curve's end; thin line up to: full credit for them (upper end)",
        fontsize=11,
    )
    lines = c5.footer_lines(band, label, verdict, "; ".join(c5.CASE_LABELS.values()))
    lines[-2:-2] = textwrap.wrap(
        "Raise: equipment +0.9 m, life 30 y (15-50) [P]; Farragut protected: wall crest +14.0 to "
        "+16.95 ft NAVD88, life 50 y (30-50) [P], rain gains nothing from it [P]. Benchmarks are "
        "project totals, nominal, of other stations' hardening [P].",
        190,
    )
    fig.text(0.01, 0.01, "\n".join(lines), fontsize=7, color="#666666", va="bottom", ha="left")
    return png(fig, "break_even.png")


def label_positions(usd: dict[str, float], gap: float = 0.2) -> list[tuple[str, float, float]]:
    """Each benchmark with a label height spread so labels are at least ``gap`` decades apart."""
    out, last = [], -math.inf
    for name, v in sorted(usd.items(), key=lambda kv: kv[1]):
        y = max(math.log10(v), last + gap)
        out.append((name, v, 10**y))
        last = y
    return out


def png(fig, name: str) -> str:
    plt = c5.f3_model._plt()
    buffer = io.BytesIO()
    fig.savefig(
        buffer, format="png", dpi=c5.f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = paths.ROOT / REL / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(fig)
    return f"{REL}/{name}"


# --- checks --------------------------------------------------------------------------------------


def checks_of(rows, coastal, rain, years, sim, fr7, unchanged, source) -> list[Check]:
    crow = coastal["rows"]
    neg = [r for r in rows if r["eal"] is not None and (r["eal"] < 0 or (r["eal_raised"] or 0) < 0)]
    by = {
        (r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"]): r for r in crow
    }
    order = [
        k
        for k, r in by.items()
        if k[3] == "low"
        and r["eal"] is not None
        and r["eal"] > by[(k[0], k[1], k[2], "high", k[4])]["eal"] + 1e-9
    ]
    prot = [
        k
        for k, r in by.items()
        if k[1] == "protected"
        and r["eal"] is not None
        and r["eal"] > by[(k[0], "unprotected", *k[2:])]["eal"] + 1e-9
    ]
    raised = [
        k for k, r in by.items() if r["eal"] is not None and r["eal_raised"] > r["eal"] + 1e-9
    ]
    over = [
        k
        for k, r in by.items()
        if r["eal"] is not None
        and not (-1e-9 <= r["avoided"] <= r["avoided_upper"] + 1e-9 <= r["eal"] + 2e-9)
    ]
    be = [
        (r["site"], r["case"], r["hazard"])
        for r in rows
        if r["avoided"] == 0 and r["break_even_7%_main"] != 0
    ]
    nothing_avoided = sum(1 for r in rows if r["avoided"] == 0)

    def largest(values) -> float:
        """The largest of ``values`` and 0: how far a rule "at most 0" is exceeded."""
        return max([0.0, *(float(v) for v in values)])

    judged = {k: r for k, r in by.items() if r["eal"] is not None}
    order_excess = largest(
        r["eal"] - by[(k[0], k[1], k[2], "high", k[4])]["eal"]
        for k, r in judged.items()
        if k[3] == "low"
    )
    prot_excess = largest(
        r["eal"] - by[(k[0], "unprotected", *k[2:])]["eal"]
        for k, r in judged.items()
        if k[1] == "protected"
    )
    raise_excess = largest(r["eal_raised"] - r["eal"] for r in judged.values())
    avoided_range = {
        "lowest avoided": min((r["avoided"] for r in judged.values()), default=0.0),
        "largest avoided less full-credit avoided": largest(
            r["avoided"] - r["avoided_upper"] for r in judged.values()
        ),
        "largest full-credit avoided less baseline": largest(
            r["avoided_upper"] - r["eal"] for r in judged.values()
        ),
    }
    sums = [
        abs(
            r["eal"]
            - (
                rain[r["site"]]["eal"][r["family"]][r["value_level"]]
                + by[(r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"])][
                    "eal"
                ]
            )
        )
        / max(abs(r["eal"]), 1.0)
        for r in rows
        if r["hazard"] == "combined" and r["eal"] is not None
    ]
    sim_sum = max(
        abs(s["combined_eal_simulated"] - s["rain_eal_years"] - s["coastal_eal_simulated"])
        / max(s["combined_eal_simulated"], 1.0)
        for s in sim["rows"]
    )
    gaps = {
        f"{df.SITES[s['site']]} {s['case']} {s['hazard_source']}": round(
            s["p_wet_simulated_combined"] - s["p_wet_analytic_combined"], 5
        )
        for s in sim["rows"]
        if s["family"] == "low"
    }
    rain_years_ok = max(
        abs(s["rain_eal_years"] - rain[s["site"]]["eal"][s["family"]]["mid"])
        / max(rain[s["site"]]["eal"][s["family"]]["mid"], 1.0)
        for s in sim["rows"]
    )
    return [
        Check(
            "FR-7: rain-only figures unchanged",
            "single_asset.run for the four sites equals coastal/data/rain_regression.json "
            "(wet share, deepest lead depth, EAL and avoided EAL per family, mid value)",
            not fr7,
            len(fr7),
            0,
            unit="figures differing",
            note=f"a figure differs when its relative difference exceeds {FR7_RTOL:g}"
            + (": " + "; ".join(map(str, fr7)) if fr7 else ""),
        ),
        Check(
            "rain results on disk unchanged",
            "SHA-256 of every file under site/flood/data/f6, f7, f11 before and after this check",
            unchanged["same"],
            {"files": unchanged["files"], "changed": len(unchanged["changed"])},
            "0 changed",
            unit="files",
            note=", ".join(unchanged["changed"]),
        ),
        Check(
            "FR-8: combined P(wet), analytic against simulated",
            "1 - (1 - p_rain)(1 - p_coast) against the share of the 1,000 paired years wet from "
            "either, every site, case and hazard source (seed 20261130)",
            all(abs(g) <= PWET_TOL for g in gaps.values()),
            gaps,
            f"absolute value at most {PWET_TOL}",
            unit="probability",
            note=f"coastal draws {loss.SAMPLING}: the coastal share of wet years is within "
            "1/1000 of the analytic P(wet); the rest of a gap is the pairing with rain years",
        ),
        Check(
            "FR-8: combined expected annual loss is the sum",
            "combined EAL equals rain EAL + coastal EAL (analytic), and the simulated combined "
            "mean equals the simulated rain mean + coastal mean",
            bool(sums) and max(sums) <= SUM_RTOL and sim_sum <= SUM_RTOL,
            {"largest_relative": max(sums) if sums else None, "simulated": sim_sum},
            SUM_RTOL,
            unit="relative difference",
        ),
        Check(
            "rain years reproduce the rain EAL",
            "mean of the 1,000 expanded synthetic years' rain loss equals single_asset's EAL",
            rain_years_ok <= SUM_RTOL,
            rain_years_ok,
            SUM_RTOL,
            unit="relative difference",
        ),
        Check(
            "run weights whole numbers",
            "each catalogue run's weight (years it stands for) is a whole number, so the runs "
            "expand to exactly M = 1,000 years",
            bool(years["weights_whole"]) and len(years["ids"]) == years["m"],
            {"runs": years["runs"], "years": len(years["ids"])},
            f"whole weights; years {years['m']}",
        ),
        Check(
            "expected annual loss non-negative",
            "every row",
            not neg,
            len(neg),
            0,
            unit=f"negative rows of {len(rows)}",
        ),
        Check(
            "family low not above family high",
            "coastal EAL, every site, case, source and value level (the repo has no Williams max "
            "family, so the plan's ordering test is low <= high)",
            not order,
            order_excess,
            0,
            unit="USD",
            note="largest excess of family low over family high; below 1e-9 USD counts as none"
            + (": " + "; ".join(map(str, order)) if order else ""),
        ),
        Check(
            "protected never loses more than unprotected",
            "Farragut, every source, family and value level",
            not prot,
            prot_excess,
            0,
            unit="USD",
            note="largest excess of protected over unprotected; below 1e-9 USD counts as none"
            + (": " + "; ".join(map(str, prot)) if prot else ""),
        ),
        Check(
            "raise never raises the loss",
            "coastal, every row",
            not raised,
            raise_excess,
            0,
            unit="USD",
            note="largest rise of the loss under the raise; below 1e-9 USD counts as none"
            + (": " + "; ".join(map(str, raised)) if raised else ""),
        ),
        Check(
            "avoided loss within its range",
            "0 <= avoided (no credit beyond the curve's end) <= avoided with full credit <= "
            "baseline expected annual loss, every coastal row",
            not over,
            avoided_range,
            "lowest at least 0; the two others at most 0",
            unit="USD",
            note="tolerance 1e-9 USD" + (": " + "; ".join(map(str, over)) if over else ""),
        ),
        Check(
            "break-even 0 where nothing is avoided",
            "every row of the long table",
            not be,
            len(be),
            0,
            unit=f"rows with break-even not 0, of {nothing_avoided} with nothing avoided",
            note="; ".join(map(str, be)),
        ),
        c5.ladder_check(source),
    ]


def fr7_differences(rain: dict) -> list[str]:
    want = json.loads(loss.RAIN_REGRESSION.read_text())
    out = []

    def close(a, b):
        return abs(a - b) <= FR7_RTOL * max(1.0, abs(b))

    for site, row in want.items():
        g = rain[site]
        if not close(g["wet_share_of_years"], row["wet_share_of_years"]):
            out.append(f"{site} wet share")
        if not close(g["max_lead_depth_m"], row["max_lead_depth_m"]):
            out.append(f"{site} deepest")
        for fam, v in row["eal_mid_usd"].items():
            if not close(g["eal"][fam]["mid"], v):
                out.append(f"{site} eal {fam}")
        for fam, v in row["avoided_eal_mid_usd_raise_0p9"].items():
            if not close(g["avoided"][fam]["mid"], v):
                out.append(f"{site} avoided {fam}")
    return out


# --- main ----------------------------------------------------------------------------------------


def main() -> int:
    before = digest()
    root = el.root_default()
    if not (root / el.SELECTION).exists():
        raise SystemExit("C6 needs the data cache data/cache/flood/f4 (the rain catalogue)")
    band = hazard.hazard_band()
    source, label = df.choose_source(c5.TRANSFER)
    coastal = loss.coastal_table(band, source)
    rain = loss.rain_figures(root, list(df.SITES))
    years = loss.rain_years(root, list(df.SITES))
    rows = loss.combined_rows(coastal, rain)
    sim = loss.simulate(coastal, band.curves, years)
    salt = loss.saltwater(rain, coastal)
    stress_rows = loss.stress(band, source)
    fr7 = fr7_differences(rain)
    write_csv(rows)
    after = digest()
    unchanged = {
        "same": before == after,
        "files": len(before),
        "changed": sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)),
    }
    checks = checks_of(rows, coastal, rain, years, sim, fr7, unchanged, source)
    verdict = c5.verdict_word(Record(id="x", stage="C6", title="", checks=checks).passed)
    head = headline(rows, coastal, rain, sim, salt, stress_rows, label, verdict)
    write_json_atomic(HEADLINE, head, indent=1, sort_keys=True, default=str)
    lines = verdict_caption(checks, width=190)
    figures = [fig_eal(rows, band, label, lines), fig_break_even(rows, band, label, lines)]
    flags = sorted({r["flags"] for r in rows if r["flags"]})
    sim_counts = {
        f"{df.SITES[s['site']]} {s['case']} {s['hazard_source']}": {
            "beyond_end": s["beyond_end_draws"],
            "below_curve": s["below_curve_draws"],
            "below_curve_wet": s["below_curve_wet_draws"],
        }
        for s in sim["rows"]
        if s["family"] == "low"
    }
    numbers = {
        "transfer_function": label,
        "seed": loss.SEED,
        "simulated_years": sim["years"],
        "draw_counts": sim_counts,
        "flags": flags or "none",
        "coastal_mean_analytic_vs_simulated_mid_central": [
            {
                "site": df.SITES[s["site"]],
                "case": s["case"],
                "family": s["family"],
                "analytic": s["coastal_eal_analytic"],
                "simulated": s["coastal_eal_simulated"],
                "sampling_se_iid_formula": s["coastal_eal_simulated_se"],
                "sampling_se_stratified": s["coastal_eal_simulated_se_stratified"],
            }
            for s in sim["rows"]
            if s["hazard_source"] == "central"
        ],
    }
    tables = {
        "headline": head["sites"],
        "tails_mid_central": head["tails_mid_central"],
        "saltwater": head["saltwater"],
        "stress": head["stress"],
        "cost_benchmarks": head["cost_benchmarks"],
    }
    life1, life2 = bc.LIVES["FM1"], bc.LIVES["FM2"]
    params = [
        Parameter("transfer source", source, "I", label),
        Parameter("raise of equipment, m", loss.RAISE_M, "P", "requirements 6 item 5"),
        Parameter(
            "raised wall crest, m NAVD88",
            df.RAISED_DESIGN_LEVEL_M,
            "P",
            "requirements 6 item 5: +16.95 ft x 0.3048",
        ),
        Parameter("discount rate", bc.FEMA_RATE, "S", "fema-bca discount_rate"),
        Parameter("rate sensitivity (not a FEMA rate)", bc.SENSITIVITY_RATE, "P", "OMB A-94 2023"),
        Parameter("life FM1 y", [life1.main, life1.low, life1.high], "P", bc.LIFE_NOTE),
        Parameter("life FM2 y", [life2.main, life2.low, life2.high], "P", bc.LIFE_NOTE),
        Parameter("out-of-service depths, m", list(loss.OUT_OF_SERVICE_M), "P", "requirements 3"),
        Parameter("pairing seed", loss.SEED, "P", "requirements 6 item 9"),
        Parameter("coastal sampling design", loss.SAMPLING, "I", "coordinator, 1 Dec 2026"),
        Parameter("saltwater factors", list(loss.SALT_FACTORS), "P", "requirements 12.7"),
        Parameter(
            "stress shifts on the curves' 1992 sea level, m",
            [loss.stress_shift_m(), round(loss.stress_shift_m() + band.shift_m, 6)],
            "P",
            "requirements 6 item 2 (+16 in, 0.41 m, by 2050; baseline not named): read as +0.41 m "
            "on 1992 (+0.31 m on 2026) and as +0.51 m on 1992 (+0.41 m on 2026)",
        ),
        Parameter("replacement value", "exposures.csv low/mid/high", "P", "F6 FD4"),
    ]
    inputs = [
        Input.of(c5.TRANSFER, root=paths.ROOT),
        Input.of(hazard.chs_path(band.save_point), root=paths.ROOT),
        Input.of(hazard.DATA / "planning_values.toml", root=paths.ROOT),
        Input.of(el.EXPOSURES, root=paths.ROOT),
        Input.of(loss.RAIN_REGRESSION, root=paths.ROOT),
        Input.of(root / el.SELECTION, root=root),
    ]
    notes = [
        f"Transfer function used: {label}. Re-run this check when the ladder is in.",
        "Coastal expected annual loss: CRC's completed depth curve (years rarer than the curve's "
        "end held at its end's depth: a lower bound) through each family's impact, times the "
        "replacement value [P]. Rain: single_asset.run, unchanged.",
        f"Coastal years: {loss.SAMPLING} (u_i = (i + U_i) / 1000, then an independent "
        "permutation by the same generator pairs them with the rain years); inverse transform "
        "through the hazard curve. The sampling error of the simulated coastal mean is given by "
        "the iid formula and by the collapsed-strata estimator (pairs of adjacent strata).",
        "Combined: P(wet) = 1 - (1 - p_rain)(1 - p_coast); expected annual losses added. Tails "
        f"from {sim['years']:,} paired years (seed {loss.SEED}): {sim['note']}. Separate "
        "1-in-100 losses are never added.",
        "Rain wet: lead depth at least 0.05 m; coastal wet: depth above 0 by the still-water "
        "level less the site's ground level. Rain out-of-service probabilities are read at 1.25 m "
        "and 0.5 m from the rain card's exceedance points (the rain study's own Hazus figure, "
        "1.2497 m, is kept in the card).",
        "Farragut protected: the raise is the wall crest +14.0 to +16.95 ft; rain is taken to "
        "gain nothing from it [P], so its combined break-even is the coastal one.",
        "Avoided loss and break-even of a measure take no credit for years beyond the hazard "
        "curve's end (where the raised wall lies beyond it, the raised case counts those years at "
        "the baseline's end depth); the full-credit figure is kept beside it as the upper end. "
        "Out-of-service probabilities given as a bound read 'below 1/T_end inside the curve; not "
        "estimated beyond it'.",
        "The simulated coastal mean is reported beside the analytic one with its sampling error; "
        "it is not a pass rule.",
        c5.DISCLAIMER,
    ]
    rec = Record(
        id=RECORD_ID,
        stage="C6",
        title="Coastal loss, the raise, and the combination with rain",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables=tables,
        checks=checks,
        figures=figures,
        notes=notes,
    )
    rec.write(paths.RECORDS)
    print(json.dumps({"transfer": source, "verdict": verdict, "figures": figures}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
