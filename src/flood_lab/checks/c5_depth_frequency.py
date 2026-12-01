"""C5: depth-frequency curves per substation, threshold case and hazard source (FR-6, FR-10).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c5_depth_frequency

Composes the C1 hazard band (low, central, high) with the C3/C4 transfer functions
(``site/flood/data/coastal/transfer_functions.csv``: the solver's ladder when it has the plan's
five cut-line rungs, else the bathtub, labelled), writes
``site/flood/data/coastal/coastal_depth_curves.json``, one figure per site under
``docs/flood/figures/c5/`` and the record ``site/flood/tests/records/c5.json``.

The rain depth-frequency overlaid on the figures is the rain study's lead depth from the 150-run
catalogue (``single_asset.run``); it needs the data cache (``data/cache/flood/f4``) and is left out,
with a note, without it. Re-runnable as the ladder fills in: nothing here names a source.
"""

from __future__ import annotations

import io
import json
import math
import textwrap
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.checks import f3_model
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import hazard, sites
from flood_lab.records import Check, Input, Parameter, Record, verdict_caption
from flood_lab.risk import coastal_crc

RECORD_ID = "c5"
REL = "docs/flood/figures/c5"
OUT_JSON = paths.SITE / "data" / "coastal" / "coastal_depth_curves.json"
TRANSFER = paths.SITE / sites.TRANSFER_CSV
#: FR-6: P(wet) from the CRC curve equals the hazard exceedance at the wetting level
FR6_TOL = 1e-6
#: CRC's curve read back at random probabilities against depth(level(T)), metres
READBACK_TOL_M = 1e-3
READBACK_N = 200
READBACK_SEED = 20261201
OUT_OF_SERVICE_M = (1.25, 0.5)
RAIN_HEIGHT_M = 0.9
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
INK, INK2 = "#191919", "#666666"
CASE_COLOURS = {"unprotected": "#257de0", "protected": "#f47230"}
SOURCE_STYLES = {
    "central": {"ls": "-", "lw": 2.2},
    "low": {"ls": ":", "lw": 1.6},
    "high": {"ls": "--", "lw": 1.6},
}
CASE_LABELS = {
    "unprotected": "unprotected (ground from lidar)",
    "protected": "protected, wall at +14.0 ft NAVD88 (4.267 m), completion not confirmed",
}


def verdict_word(passed: bool | None) -> str:
    return "not judged" if passed is None else ("pass" if passed else "fail")


def sources_line(band: hazard.HazardBand, transfer_label: str) -> str:
    central = band.central.vintage
    when = "file dated 3 Nov 2016" if "03 Nov 2016" in central else central
    return (
        f"Sources: CHS/NACCS save point {band.save_point} ({when}), mean = central, 95% limit = "
        f"high, at 2026 sea level +{band.shift_m:.2f} m [P]; FEMA preliminary FIS transect K-49 "
        f"with NOAA gauge levels below 10 y = low [P]; {transfer_label}; rain: F7 catalogue of "
        "150 runs."
    )


def footer_lines(band, transfer_label: str, verdict: list[str], cases: str) -> list[str]:
    """``verdict``: the verdict lines with their conditions (``records.verdict_caption``)."""
    return [
        *textwrap.wrap(sources_line(band, transfer_label), 190),
        *verdict,
        *textwrap.wrap(f"Cases: {cases}. Screening grade; still water; waves excluded.", 190),
        "Replacement values and damage curves are placeholders [P]; the curves are not "
        "saltwater-specific.",
        "Rain and coastal treated as independent; the joint tail is understated.",
        DISCLAIMER,
    ]


def png(figure, name: str) -> str:
    plt = f3_model._plt()
    buffer = io.BytesIO()
    figure.savefig(
        buffer, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = paths.ROOT / REL / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(figure)
    return f"{REL}/{name}"


# --- rain overlay --------------------------------------------------------------------------------


def rain_curves() -> tuple[dict[str, list[tuple[float, float]]], str]:
    """Per site, (return period, lead depth) steps of the rain study's catalogue; empty without
    the cache."""
    from flood_lab.risk import event_loss as el

    root = el.root_default()
    if not (root / "f4").exists():
        return {}, "rain overlay left out: data cache data/cache/flood/f4 absent"
    from flood_lab.risk import single_asset

    out = {}
    for site in df.SITES:
        pairs = single_asset.run(site, RAIN_HEIGHT_M, root)["depth"]["exceedance"]
        steps = []
        for (_, p_prev), (x, _) in zip(pairs, pairs[1:], strict=False):
            if p_prev > 0 and x > 0:
                steps.append((1.0 / p_prev, float(x)))
        out[site] = steps
    return out, ""


# --- checks --------------------------------------------------------------------------------------


def ladder_check(source: str) -> Check:
    """Whether the transfer function is the solver's ladder: cut-line rungs run, per site."""
    solver = df._rungs(TRANSFER).get("sfincs", {})
    cut = set(df.SOLVER_RUNGS)
    return Check(
        "transfer function from the solver's ladder",
        "the SFINCS ladder has the plan's five cut-line rungs; until then the bathtub is used, "
        "labelled, and this stage is not judged",
        True if source == "sfincs" else None,
        {df.SITES.get(loc, loc): len(cut & rungs) for loc, rungs in sorted(solver.items())} or None,
        f"{len(cut)} at every site ({', '.join(f'{p:g}' for p in sorted(cut))} m)",
        unit="cut-line rungs",
        note="" if source == "sfincs" else f"not judged: the {source} transfer function is used",
    )


def run_checks(curves: list[df.DepthCurve], band, source: str) -> tuple[list[Check], dict]:
    rng = np.random.default_rng(READBACK_SEED)
    wet = [c for c in curves if c.status == df.STATUS_WET]
    loaded = sites.load_transfers(TRANSFER, source)
    fr6, readback, rising, beyond, dl = {}, {}, [], [], {}
    largest_fall, checked = 0.0, 0
    for c in curves:
        key = f"{df.SITES[c.site]} {c.case} {c.hazard_source}"
        tr = df.cases(c.site, loaded[c.site])[c.case]
        cv = band.curves[c.hazard_source]
        if c.status == df.STATUS_FLAG:
            continue
        values = np.array(c.values)
        checked += 1
        if values.size > 1:
            largest_fall = max(largest_fall, float(-np.min(np.diff(values))))
        if np.any(np.diff(values) < -1e-12):
            rising.append(key)
        if (
            c.probabilities[-1] > 1 - 1 / band.cap_y + 1e-12
            or values.max() > tr.depth(tr.top_m) + 1e-9
        ):
            beyond.append(key)
        if c.status != df.STATUS_WET:
            continue
        law = df.law(c)
        fr6[key] = abs(coastal_crc.probability_wet(law) - cv.exceedance(c.wetting_level_m))
        u_end = 1 - 1 / c.t_end_y
        u = rng.uniform(0, u_end, READBACK_N)
        # away from the step at the wetting level (CRC reads the step's slope inside STEP_GAP)
        u = u[np.abs(u - (1 - c.p_wet)) > 1e-6]
        got = coastal_crc.read(df.crc_curve(c), u)
        want = np.array([df.exact_depth(tr, cv, 1 / (1 - x)) for x in u])
        readback[key] = float(np.max(np.abs(got - want)))
        if c.case == "protected":
            natural = loaded[c.site].wetting_level()
            if natural is not None and df.DESIGN_LEVEL_M > natural:
                dl[key] = abs(c.p_wet - cv.exceedance(df.DESIGN_LEVEL_M))
    flagged = {f"{df.SITES[c.site]} {c.case} {c.hazard_source}": c.flags for c in curves if c.flags}
    checks = [
        Check(
            "FR-6: probability of wet from the CRC curve",
            "1 - P(depth <= 0) of CRC's completed QuantileCurve equals the hazard curve's "
            "exceedance probability at the wetting level, every wet combination",
            bool(wet) and max(fr6.values()) <= FR6_TOL,
            {"largest": max(fr6.values()) if fr6 else None, "combinations": len(fr6)},
            FR6_TOL,
            unit="probability",
            note="largest |difference| over the wet combinations",
        ),
        Check(
            "CRC curve reproduces the composition",
            f"CRC's QuantileCurve read at {READBACK_N} random non-exceedance probabilities "
            "(seeded) equals the transfer function at the hazard level, every wet combination",
            bool(readback) and max(readback.values()) <= READBACK_TOL_M,
            max(readback.values()) if readback else None,
            READBACK_TOL_M,
            unit="m",
            note="largest |difference| over the wet combinations",
        ),
        Check(
            "Farragut protected: wet at the design level",
            "where the design level lies above the natural wetting level, P(wet) equals the "
            "hazard exceedance at 14.0 ft x 0.3048 = 4.2672 m",
            None if not dl else max(dl.values()) <= FR6_TOL,
            dl or None,
            FR6_TOL,
            unit="probability",
            note="" if dl else "not judged: no wet protected combination",
        ),
        Check(
            "depth does not fall as the return period rises",
            "every combination's knots",
            not rising,
            max(largest_fall, 0.0),
            0,
            unit="m",
            note=f"largest fall in depth between knots over {checked} combinations; a fall "
            "below 1e-12 m counts as none" + (": " + ", ".join(rising) if rising else ""),
        ),
        Check(
            "nothing beyond the cap or the ladder",
            "last knot at or below 1000 years and its depth at most the depth at the top rung",
            not beyond,
            len(beyond),
            0,
            unit=f"combinations of {checked}",
            note=", ".join(beyond),
        ),
        Check(
            "no wetting level below a hazard curve",
            "a combination whose wetting level lies below the curve's lowest level is flagged "
            "and has no number (a stop for the owner, not a failure of the code)",
            True if not flagged else None,
            len(flagged),
            0,
            unit=f"combinations of {len(curves)}",
            note="; ".join(f"{k}: {v}" for k, v in flagged.items()),
        ),
        ladder_check(source),
    ]
    return checks, {"fr6": fr6, "readback_m": readback}


def tail_shares(c: df.DepthCurve) -> dict[str, float | None]:
    """Per curve family: the share of the coastal expected annual loss from years rarer than the
    curve's end (counted at the end's depth; C6's completion). None where the loss is 0 or the
    combination is flagged."""
    from flood_lab.coastal import loss
    from flood_lab.risk import event_loss as el

    choice = el.substation_choice(el.read_exposures())[c.site]
    impacts = loss.base_impacts()
    out = {}
    for fam in el.FAMILIES:
        total = loss.expected_ratio(c, impacts[choice[fam]])
        out[fam] = None if not total else loss.tail_ratio(c, impacts[choice[fam]]) / total
    return out


# --- figure --------------------------------------------------------------------------------------


def figure_site(site, curves, band, rain, rain_note, transfer_label, verdict) -> str:
    plt = f3_model._plt()
    mine = [c for c in curves if c.site == site]
    fig, ax = plt.subplots(figsize=(10.5, 8.4))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.93, bottom=0.36)
    ymax = 0.5
    for c in mine:
        if c.status == df.STATUS_FLAG:
            continue
        colour = CASE_COLOURS[c.case]
        # protected first, wide and light: above the design level it is the unprotected curve
        style = dict(SOURCE_STYLES[c.hazard_source])
        if c.case == "protected":
            style = {**style, "lw": style["lw"] + 3, "alpha": 0.45, "zorder": 1}
        else:
            style = {**style, "zorder": 3}
        label = f"coastal, {c.case}, {c.hazard_source} hazard"
        if c.status == df.STATUS_DRY:
            ax.plot([1, c.t_end_y], [0, 0], color=colour, **style)
            ax.plot([], [], color=colour, label=label + " (dry to the end)", **style)
        else:
            u = np.array(c.probabilities)
            t = 1 / (1 - u)
            t[0] = 1.0
            ax.plot(t, c.values, color=colour, label=label, **style)
            ymax = max(ymax, max(c.values))
        ax.plot([c.t_end_y], [c.values[-1]], marker="o", ms=5, color=colour)
    if rain.get(site):
        t, d = zip(*rain[site], strict=True)
        ax.step(
            t,
            d,
            where="post",
            color=INK2,
            lw=1.6,
            label="rain, lead depth (depth exceeded on 25 m2 of open ground; another measure)",
        )
        ymax = max(ymax, max(d))
    for x, txt in ((1.25, "out of service 1.25 m"), (0.5, "out of service 0.5 m (sensitivity)")):
        ax.axhline(x, color=INK2, lw=0.8, ls="-.")
        ax.text(1.05, x + 0.03, txt, fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_xlim(1, 1000)
    ax.set_ylim(-0.05, max(2.1, ymax * 1.12))
    ax.set_xlabel("Return period, years (log scale)")
    ax.set_ylabel("Depth above the site's ground level, m")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8, loc="upper left")
    name = df.SITES[site]
    ax.set_title(
        f"{name} ({site}): coastal depth-frequency, still water, with rain beside it", fontsize=12
    )
    rows = []
    for c in mine:
        if c.status == df.STATUS_WET:
            rows.append(
                f"{c.case}, {c.hazard_source}: wet from {c.wetting_level_m:.2f} m, 1 in "
                f"{c.t_wet_y:,.0f} y; curve ends at {c.t_end_y:,.0f} y ({', '.join(c.end_bound)})"
            )
        elif c.status == df.STATUS_DRY:
            rows.append(
                f"{c.case}, {c.hazard_source}: dry to {c.t_end_y:,.0f} y "
                f"({', '.join(c.end_bound)}); P(wet) below 1/{c.t_end_y:,.0f}"
            )
        else:
            rows.append(f"{c.case}, {c.hazard_source}: flagged, no number")
    fig.text(0.08, 0.255, "\n".join(rows), fontsize=7.8, ha="left", va="top", color=INK)
    cases = "; ".join(CASE_LABELS[k] for k in sorted({c.case for c in mine}, reverse=True))
    lines = footer_lines(band, transfer_label, verdict, cases)
    lines[-2:-2] = textwrap.wrap(
        "Coastal depth: still-water level at the site less the site's ground level (5th percentile "
        "of open ground [P]); dots mark each curve's end (no extrapolation beyond 1000 y, the "
        "curve or the ladder's top)." + (f" {rain_note}." if rain_note else ""),
        190,
    )
    fig.text(
        0.01, 0.01, "\n".join(lines), fontsize=7, color=INK2, va="bottom", ha="left", wrap=True
    )
    return png(fig, f"depth_frequency_{name.lower().replace(' ', '_')}.png")


# --- main ----------------------------------------------------------------------------------------


def summary_rows(curves: list[df.DepthCurve]) -> list[list[Any]]:
    rows = []
    for c in curves:
        oos = {x: df.out_of_service(c, x) for x in OUT_OF_SERVICE_M}
        rows.append(
            [
                df.SITES[c.site],
                c.case,
                c.hazard_source,
                c.transfer_source,
                None if c.wetting_level_m is None else round(c.wetting_level_m, 4),
                None if c.t_wet_y is None else round(c.t_wet_y, 2),
                df.p_wet_text(c),
                round(c.t_end_y, 2),
                ", ".join(c.end_bound),
                *[
                    None if c.depths[t] is None else round(c.depths[t], 4)
                    for t in df.RETURN_PERIODS
                ],
                *[
                    oos[x]["p"]
                    if oos[x]["p"] is not None
                    else f"below {oos[x]['below']:.3g}"
                    if oos[x]["below"]
                    else None
                    for x in OUT_OF_SERVICE_M
                ],
                "; ".join(c.flags),
            ]
        )
    return rows


def main() -> int:
    band = hazard.hazard_band()
    source, label = df.choose_source(TRANSFER)
    curves = df.build_all(TRANSFER, band, source)
    checks, detail = run_checks(curves, band, source)
    verdict = verdict_word(Record(id="x", stage="C5", title="", checks=checks).passed)
    df.write(
        curves,
        OUT_JSON,
        transfer_label=label,
        extras=[{"share_of_eal_from_years_beyond_curve_end": tail_shares(c)} for c in curves],
        hazard={k: c.name for k, c in band.curves.items()},
        sea_level_shift_m=band.shift_m,
        verdict=verdict,
        disclaimer=DISCLAIMER,
    )
    rain, rain_note = rain_curves()
    figures = [
        figure_site(site, curves, band, rain, rain_note, label, verdict_caption(checks, width=190))
        for site in df.SITES
    ]
    columns = [
        "site",
        "case",
        "hazard source",
        "transfer source",
        "wetting level m NAVD88",
        "T_wet y",
        "P(wet)",
        "T_end y",
        "end bound",
        *[f"depth {t} y m" for t in df.RETURN_PERIODS],
        *[f"P(depth > {x} m)" for x in OUT_OF_SERVICE_M],
        "flags",
    ]
    inputs = [
        Input.of(TRANSFER, root=paths.ROOT),
        Input.of(hazard.chs_path(band.save_point), root=paths.ROOT),
        Input.of(hazard.DATA / "planning_values.toml", root=paths.ROOT),
        Input.of(hazard.DATA / "ewl_levels_8518750.json", root=paths.ROOT),
    ]
    params = [
        Parameter("transfer source", source, "I", label),
        Parameter("hazard save point", band.save_point, "I", "C1, coastal_questions.md Q7"),
        Parameter("sea-level shift 1992 to 2026, m", band.shift_m, "P", "requirements 6 item 2"),
        Parameter("return-period cap, years", band.cap_y, "P", "requirements 6 item 8"),
        Parameter(
            "Farragut design level, m NAVD88",
            df.DESIGN_LEVEL_M,
            "S",
            "+14.0 ft NAVD88, owner's 2015 capital filing Appendix I via requirements 12.3; "
            "14.0 x 0.3048 exactly",
        ),
        Parameter("knots per decade of return period", df.PER_DECADE, "I", "this stage"),
        Parameter("step width in probability", df.crc_load.STEP_GAP, "I", "crc_load.STEP_GAP"),
        Parameter("out-of-service depths, m", list(OUT_OF_SERVICE_M), "P", "requirements 3, 6"),
        Parameter("read-back seed", READBACK_SEED, "I", "this stage"),
    ]
    numbers = {
        "transfer_function": label,
        "combinations": len(curves),
        "wet": sum(c.status == df.STATUS_WET for c in curves),
        "dry_to_cap": sum(c.status == df.STATUS_DRY for c in curves),
        "flagged": sum(c.status == df.STATUS_FLAG for c in curves),
        **detail,
    }
    notes = [
        f"Transfer function used: {label}. Re-run this check when the ladder is in; the source is "
        "chosen from the table.",
        "Dry years are an exact point mass at depth 0 (a flat step of knots from 0 to P(dry)); a "
        "jump at the wetting level (the protected case: the yard fills once the wall is "
        "overtopped) is a step of width 1e-9 in probability, as the rain pipeline writes a step.",
        "Years rarer than each curve's end are not estimated; the loss of C6 counts them at the "
        "depth of the curve's end (the rain pipeline's completion): a lower bound.",
        "The rain depth on the figures is the rain study's lead depth (exceeded on 25 m2 of the "
        "site's open ground); the coastal depth is still-water level less the site's ground level "
        "(5th percentile of its open ground). They are different measures (coastal_questions Q3).",
        "Design level: 14.0 ft x 0.3048 = 4.2672 m exactly; the requirement rounds to 4.27 m.",
        "share_of_eal_from_years_beyond_curve_end (coastal_depth_curves.json): per curve family, "
        "the part of C6's coastal expected annual loss from years rarer than the curve's end "
        "(central: beyond 1000 y; low: beyond 500 y; high: beyond the ladder's top).",
        *([rain_note] if rain_note else []),
        DISCLAIMER,
    ]
    rec = Record(
        id=RECORD_ID,
        stage="C5",
        title="Depth-frequency curves and threshold cases (coastal)",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables={"depth_curves": {"columns": columns, "rows": summary_rows(curves)}},
        checks=checks,
        figures=figures,
        notes=notes,
    )
    rec.write(paths.RECORDS)
    print(
        json.dumps(
            {
                "transfer": source,
                "verdict": verdict,
                "curves": len(curves),
                "figures": figures,
                "fr6_largest": max(detail["fr6"].values()) if detail["fr6"] else math.nan,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
