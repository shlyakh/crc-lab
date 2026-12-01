"""C1 visual test: datum harness and coastal hazard band (coastal FR-1, FR-2; plan C1).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c1_hazard

Offline. Reads the committed NOAA datums, NOAA's exceedance levels, the planning values of the
requirements (``src/flood_lab/coastal/data/``) and, when committed, the normalised CHS export.
Draws the hazard band and The Battery's datum stick diagram under ``docs/flood/figures/c1/`` and
writes the record ``site/flood/tests/records/c1.json``.

Pass rules (plan C1): the FR-1 numbers; NOAA's datums agree with requirements section 3 within
0.01 ft; every curve strictly increasing; nothing beyond the 1000-year cap. The CHS check is not
judged while the CHS export is not available; differences of CHS from the planning values above
0.3 ft are flagged and shown, not failed.
"""

from __future__ import annotations

import argparse
import io
import itertools
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.checks import f3_model
from flood_lab.checks.f6_risk import AQUA, BLUE, INK, INK2, ORANGE, PURPLE, _style
from flood_lab.coastal import datums, hazard
from flood_lab.records import Check, Input, Parameter, Record, verdict_caption

RECORD_ID = "c1"
REL = "docs/flood/figures/c1"
NINE = (2, 5, 10, 25, 50, 100, 250, 500, 1000)
RED = "#c0392b"
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
#: lowest ground inside each substation outline, m NAVD88: from C0 (coastal_c0_inventory.md
#: section 5), 1 m lidar
LOWEST_GROUND_M = {"Farragut": 2.89, "Plymouth": 5.14, "Hudson Avenue": 6.17, "Water Street": 8.71}
GROUND_TAG = "from C0, 1 m lidar"
#: the 6-minute Sandy record, read only if the git-ignored cache holds it (cross-check)
WL6 = paths.CACHE / "coastal" / "noaa" / "wl6_8518750_20121027_20121031.json"
WL6_URL = (
    "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=water_level&station=8518750"
    "&begin_date=20121027&end_date=20121031&datum=NAVD&units=metric&time_zone=gmt&format=json"
)


def verdict_word(passed: bool | None) -> str:
    """The gallery's wording."""
    return "not judged" if passed is None else ("pass" if passed else "fail")


def _png(figure, name: str, out: Path) -> str:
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


def _footer(figure, lines: list[str]) -> None:
    figure.text(0.01, 0.01, "\n".join(lines), fontsize=7.2, color=INK2, va="bottom", ha="left")


def common_footer(band: hazard.HazardBand, verdict: list[str], shift_m: float) -> list[str]:
    """``verdict``: the verdict lines with their conditions (``records.verdict_caption``)."""
    return [
        *verdict,
        "Screening grade; still water; waves excluded. FEMA levels include wave setup; CHS "
        "levels do not.",
        f"Sea level 2026 (+{shift_m:.2f} m on 1992). Return periods capped at "
        f"{band.cap_y:g} years; no extrapolation.",
        DISCLAIMER,
    ]


# --- figures ----------------------------------------------------------------------------------


def figure_band(
    band: hazard.HazardBand,
    verdict: list[str],
    sandy_m: float,
    planning_rows: list[dict],
    out: Path,
) -> str:
    plt = f3_model._plt()
    shift = band.shift_m
    figure, axis = plt.subplots(figsize=(15, 8.6))
    figure.subplots_adjust(left=0.06, right=0.66, top=0.92, bottom=0.21)
    styles = {
        "low": {"color": BLUE, "ls": "--", "lw": 2.0},
        "central": {"color": INK, "ls": "-", "lw": 2.6},
        "high": {"color": ORANGE, "ls": "-", "lw": 2.0},
    }
    for key, curve in band.curves.items():
        t = np.geomspace(curve.return_period_y[0], curve.return_period_y[-1], 300)
        axis.plot(t, curve.level(t), label=short_label(band, key), **styles[key])
    if band.mode == "chs":
        where = hazard.chs_savepoints()
        others = [s for s in hazard.comparison_curves(band.cap_y) if s != band.save_point]
        for sp, colour in zip(others, (PURPLE, AQUA, "#9a9a9a", "#c8a400"), strict=False):
            curve = hazard.comparison_curves(band.cap_y)[sp].shifted(shift)
            t = np.geomspace(curve.return_period_y[0], curve.return_period_y[-1], 200)
            axis.plot(
                t,
                curve.level(t),
                color=colour,
                lw=1.0,
                alpha=0.9,
                label=f"CHS {sp} mean, {where[sp]['distance_m'] / 1000:.1f} km away (comparison)",
            )
    points = hazard.planning_points()
    marks = (
        ("fema_prelim_k48", "^", PURPLE, "FEMA prelim. K-48 (DUMBO) [P]"),
        ("fema_prelim_k49", "s", BLUE, "FEMA prelim. K-49 (Vinegar Hill / Navy Yard) [P]"),
        ("fema_2007_effective_battery", "D", AQUA, "FEMA 2007 effective, The Battery [P]"),
        ("orton_2016", "*", RED, "Orton et al. 2016, about 9.0 ft [P]"),
        ("chs_13898_mean", "o", INK, "CHS 13898 mean, planning values [P]"),
        ("chs_11781_mean", "o", INK2, "CHS 11781 mean, planning values [P]"),
    )
    for key, marker, colour, label in marks:
        p = points[key]
        hollow = key.startswith("chs")
        axis.plot(
            p["return_period_y"],
            np.array(p["level_m"]) + shift,
            marker,
            ms=9 if marker == "*" else 6.5,
            mfc="none" if hollow else colour,
            mec=colour,
            mew=1.4,
            ls="none",
            label=label,
            zorder=5,
        )
    noaa = hazard.noaa_gauge_curve()
    axis.plot(
        noaa.return_period_y,
        noaa.level_m + shift,
        ".",
        color=BLUE,
        ms=5,
        label="NOAA gauge, The Battery, published levels [S]",
        zorder=4,
    )
    axis.plot(
        [],
        [],
        color=INK2,
        lw=0.8,
        alpha=0.5,
        label=f"site ground level, 5th percentile of open ground ({GROUND_TAG})",
    )
    for name, z in LOWEST_GROUND_M.items():
        axis.axhline(z, color=INK2, lw=0.8, alpha=0.35)
        axis.text(
            1.05,
            z + 0.05,
            f"{name}, ground level {z:.2f} m",
            fontsize=7.5,
            color=INK2,
        )
    axis.axhline(sandy_m, color=RED, lw=1.0, ls=":")
    axis.text(
        1.05,
        sandy_m - 0.17,
        f"Sandy peak at The Battery {sandy_m:.2f} m (observed, 2012 sea level)",
        fontsize=7.5,
        color=RED,
    )
    axis.set_xscale("log")
    axis.set_xlim(1, 1300)
    axis.set_ylim(1.0, 9.0)
    axis.set_xticks([1, 2, 5, 10, 25, 50, 100, 250, 500, 1000])
    axis.set_xticklabels(["1", "2", "5", "10", "25", "50", "100", "250", "500", "1000"])
    axis.set_xlabel("Return period, years (annual exceedance probability = 1 / return period)")
    axis.set_ylabel("Still-water level (storm tide), m NAVD88")
    right = axis.secondary_yaxis(
        "right", functions=(lambda m: datums.from_m(m, "ft"), lambda f: datums.to_m(f, "ft"))
    )
    right.set_ylabel("ft NAVD88")
    _style(axis)
    axis.legend(
        fontsize=7.8,
        frameon=False,
        loc="upper left",
        bbox_to_anchor=(1.08, 1.0),
        borderaxespad=0,
    )
    mode = "CHS" if band.mode == "chs" else "fallback: CHS not available"
    axis.set_title(
        f"Coastal hazard band at the East River (save point {band.save_point}), {mode}\n"
        f"all curves and markers at 2026 sea level (+{shift:.2f} m on 1992 [P]); markers: "
        "published values",
        fontsize=10,
    )
    if planning_rows:
        lines = ["CHS mean against planning values (section 12.1), ft NAVD88, 1992 sea level:"]
        for r in planning_rows:
            mark = "FLAG" if r["flag"] else "ok"
            lines.append(
                f"  {r['save_point']} {r['return_period_y']:>4} y: "
                f"{r['download_ft_navd88']:.2f} vs {r['planning_ft_navd88']:.1f} "
                f"({r['difference_ft']:+.2f}) {mark}"
            )
        lines.append("Download authoritative; |difference| > 0.3 ft flagged (FR-2).")
        axis.text(
            0.985,
            0.90,
            "\n".join(lines),
            transform=axis.transAxes,
            fontsize=7.2,
            family="monospace",
            ha="right",
            va="top",
            color=RED if any(r["flag"] for r in planning_rows) else INK2,
            bbox={"facecolor": "white", "edgecolor": "#dddddd", "alpha": 0.95},
        )
    vint = "; ".join(f"{c.name} ({c.vintage})" for c in band.curves.values())
    _footer(
        figure,
        _wrap(f"Sources and vintage: {vint}.", 240) + common_footer(band, verdict, shift),
    )
    return _png(figure, "hazard_band.png", out)


def short_label(band: hazard.HazardBand, key: str) -> str:
    """Legend text for a band curve; the full name is in the footer."""
    if band.mode == "chs":
        what = {
            "low": "FEMA prelim. K-49, NOAA gauge below 10 y [P, S]",
            "central": f"CHS {band.save_point} mean [S]",
            "high": f"CHS {band.save_point} 95% limit [S]",
        }[key]
    else:
        top = "K-48" if "K-48" in band.high.name else "K-49"
        other = "K-49" if top == "K-48" else "K-48"
        what = {
            "low": "NOAA gauge, The Battery [S]",
            "central": f"FEMA prelim. {other}, NOAA gauge below 10 y [P, S]",
            "high": f"FEMA prelim. {top}, NOAA gauge below 10 y [P, S]",
        }[key]
        what += " (fallback)"
    return f"{key}: {what}"


def _wrap(text: str, width: int) -> list[str]:
    import textwrap

    return textwrap.wrap(text, width)


def _spread(ys: list[float], gap: float) -> list[float]:
    """Label positions at least ``gap`` apart, as close to ``ys`` as the order allows."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    placed = [0.0] * len(ys)
    last = -math.inf
    for i in order:
        placed[i] = max(ys[i], last + gap)
        last = placed[i]
    return placed


def figure_datums(
    band: hazard.HazardBand, verdict: list[str], sandy_ft_mllw: float, nws: dict, out: Path
) -> str:
    plt = f3_model._plt()
    off = datums.offsets_ft("8518750")
    items = [(name, off[name], "[S] NOAA") for name in ("MLLW", "MSL", "NAVD88", "MHHW")]
    for key in ("minor", "moderate", "major"):
        ft_mllw = nws[f"{key}_ft_mllw"]
        items.append(
            (
                f"NWS {key} flood",
                datums.to_navd88(ft_mllw, "MLLW"),
                "[P] req. 12.8",
            )
        )
    items.append(
        (
            "Sandy peak, verified",
            datums.to_navd88(sandy_ft_mllw, "MLLW"),
            "[P] req. 3",
        )
    )
    figure, axis = plt.subplots(figsize=(10, 8.2))
    figure.subplots_adjust(left=0.10, right=0.88, top=0.92, bottom=0.20)
    axis.plot([0, 0], [-4, 13], color=INK, lw=2)
    labels = _spread([z for _, z, _ in items], 0.55)
    for (name, z, tag), y in zip(items, labels, strict=True):
        colour = RED if name.startswith("Sandy") else (ORANGE if "NWS" in name else BLUE)
        axis.plot([-0.08, 0.08], [z, z], color=colour, lw=2)
        axis.plot([0.08, 0.25], [z, y], color=colour, lw=0.6)
        axis.text(
            0.27,
            y,
            f"{name}: {datums.from_navd88(z, 'MLLW'):+.2f} ft MLLW = {z:+.2f} ft "
            f"({datums.to_m(z, 'ft'):+.3f} m) NAVD88   {tag}",
            va="center",
            fontsize=8.2,
            color=colour if colour != BLUE else INK,
        )
    axis.set_xlim(-0.3, 2.4)
    axis.set_ylim(-4, 13)
    axis.set_xticks([])
    axis.set_ylabel("ft NAVD88")
    right = axis.secondary_yaxis(
        "right", functions=(lambda f: datums.to_m(f, "ft"), lambda m: datums.from_m(m, "ft"))
    )
    right.set_ylabel("m NAVD88")
    axis.spines[["top", "right", "bottom"]].set_visible(False)
    axis.grid(axis="y", color="#e5e5e5", lw=0.8)
    axis.set_axisbelow(True)
    axis.set_title(
        "Datums at The Battery (NOAA 8518750), National Tidal Datum Epoch "
        f"{datums.epoch('8518750')}, ft and m",
        fontsize=10,
    )
    meta = json.loads((hazard.DATA / "sources.json").read_text())["files"]["datums_8518750.json"]
    _footer(
        figure,
        _wrap(
            f"Sources and vintage: NOAA CO-OPS published datums, station 8518750, epoch "
            f"{datums.epoch('8518750')}, retrieved {meta['retrieved_utc'][:10]}; NWS thresholds "
            "and the verified Sandy peak as quoted in the requirements (planning values).",
            150,
        )
        + common_footer(band, verdict, band.shift_m)[: len(verdict) + 1]
        + [
            f"Sea level 2026 (+{band.shift_m:.2f} m on 1992) applies to the hazard band; datums "
            "here are those of the 1983-2001 epoch.",
            *_wrap(DISCLAIMER, 150),
        ],
    )
    return _png(figure, "datum_stick.png", out)


# --- numbers and checks -----------------------------------------------------------------------


def sandy_from_record() -> dict[str, Any] | None:
    """Peak of NOAA's 6-minute verified record, if the cache holds it (a cross-check)."""
    if not WL6.exists():
        return None
    rows = json.loads(WL6.read_text())["data"]
    best = max((r for r in rows if r["v"] not in ("", None)), key=lambda r: float(r["v"]))
    return {"peak_m_navd88": float(best["v"]), "time_gmt": best["t"]}


def round_trip_error_m() -> float:
    worst = 0.0
    for station, datum, unit in itertools.product(datums.STATIONS, datums.DATUMS, datums.UNITS):
        for value in (-3.0, 0.0, 2.5, 14.06):
            back = datums.from_navd88(
                datums.to_navd88(value, datum, station, unit), datum, station, unit
            )
            worst = max(worst, abs(datums.to_m(back - value, unit)))
    return worst


def build(args) -> Record:
    band = hazard.hazard_band(args.save_point)
    plan = datums.planning_values()
    sandy_mllw = plan["sandy_8518750"]["peak_ft_mllw"]
    sandy_navd = datums.to_navd88(sandy_mllw, "MLLW")
    mhhw, msl = datums.to_navd88(0.0, "MHHW"), datums.to_navd88(0.0, "MSL")
    rt = round_trip_error_m()
    compare = datums.compare_with_requirements()
    have_chs = band.mode == "chs"
    curves_all = {
        **{f"band {k}": c for k, c in band.curves.items()},
        **{f"planning {k}": c for k, c in hazard.planning_curves().items()},
        "NOAA gauge": hazard.noaa_gauge_curve(),
    }
    if have_chs:
        for sp in hazard.SAVE_POINTS:
            for conf in hazard.CONFS:
                curves_all[f"CHS {sp} {conf}"] = hazard.load_chs(sp, conf)
    increasing = {k: bool(np.all(np.diff(c.level_m) > 0)) for k, c in curves_all.items()}
    chs_rows = hazard.chs_versus_planning() if have_chs else []
    flags = [r for r in chs_rows if r["flag"]]

    checks = [
        Check(
            "FR-1: Sandy peak 14.06 ft MLLW in NAVD88 at The Battery",
            "to_navd88(14.06, MLLW, 8518750) within 0.01 ft of 11.29 ft NAVD88",
            abs(sandy_navd - 11.29) <= 0.01 + 1e-9,
            round(sandy_navd, 4),
            "11.29 ± 0.01",
            unit="ft NAVD88",
            figures=("datum_stick.png",),
        ),
        Check(
            "FR-1: MHHW and MSL in NAVD88 at The Battery",
            "MHHW within 0.005 ft of +2.28 ft NAVD88; MSL within 0.005 ft of -0.20 ft NAVD88",
            abs(mhhw - 2.28) <= 0.005 + 1e-9 and abs(msl + 0.20) <= 0.005 + 1e-9,
            {"MHHW": round(mhhw, 4), "MSL": round(msl, 4)},
            "MHHW 2.28 ± 0.005, MSL -0.20 ± 0.005",
            unit="ft NAVD88",
            figures=("datum_stick.png",),
        ),
        Check(
            "FR-1: round trip through every datum, unit and station",
            "largest |from_navd88(to_navd88(x)) - x| over MLLW, MHHW, MHW, MSL, STND, NAVD88; "
            "ft and m; The Battery and Kings Point; below 0.001 m",
            rt < 0.001,
            rt,
            "below 0.001",
            unit="m",
        ),
        Check(
            "NOAA datums agree with requirements section 3",
            "|NOAA - requirement| at most 0.01 ft for MLLW, MHHW and MSL (the plan stops above)",
            all(r["within_0_01_ft"] for r in compare),
            {r["quantity"]: r["difference_ft"] for r in compare},
            "at most 0.01 each",
            unit="ft",
            figures=("datum_stick.png",),
        ),
        Check(
            "every hazard curve strictly increasing",
            "level strictly increasing with return period for the band and every source curve",
            all(increasing.values()),
            sum(1 for v in increasing.values() if not v),
            0,
            unit=f"of {len(increasing)} curves",
            figures=("hazard_band.png",),
        ),
        Check(
            "nothing beyond the 1000-year cap",
            "the last return period of each band curve is at most the cap",
            all(c.return_period_y[-1] <= band.cap_y for c in band.curves.values()),
            {k: float(c.return_period_y[-1]) for k, c in band.curves.items()},
            band.cap_y,
            unit="years",
            figures=("hazard_band.png",),
        ),
        Check(
            "CHS export available",
            "the normalised CHS export is committed for both save points",
            True
            if have_chs and all(hazard.chs_path(s).exists() for s in hazard.SAVE_POINTS)
            else None,
            sum(1 for s in hazard.SAVE_POINTS if hazard.chs_path(s).exists()),
            len(hazard.SAVE_POINTS),
            note=""
            if have_chs
            else "not judged while the export is unavailable (plan C1); the band is in fallback "
            "mode and says so",
            unit="save points with the export",
        ),
    ]
    if chs_rows:
        flagged = [r for r in chs_rows if r["flag"]]
        beyond = [
            r
            for r in chs_rows
            if r["difference_ft"] is not None and abs(r["difference_ft"]) > hazard.FLAG_FT
        ]
        checks.append(
            Check(
                "CHS against the planning values of section 12.1: differences are flagged",
                "FR-2: the downloaded CHS values are authoritative; every difference of more than "
                "0.3 ft from a planning value is flagged in this record's table "
                "chs_versus_planning_ft and on the hazard figure. The rule is that the flag is "
                "shown, not that the values agree",
                len(flagged) == len(beyond),
                {
                    "points compared": len(chs_rows),
                    "differing by more than 0.3 ft": len(beyond),
                    "flagged": len(flagged),
                },
                "flagged equals differing by more than 0.3 ft",
                unit="points",
                figures=("hazard_band.png",),
                note="; ".join(
                    f"{r['save_point']} at {r['return_period_y']} y: CHS "
                    f"{r['download_ft_navd88']:.2f} ft against planning "
                    f"{r['planning_ft_navd88']:.1f} ft ({r['difference_ft']:+.2f} ft)"
                    for r in flagged
                ),
            )
        )
    if not have_chs:
        checks.append(
            Check(
                "CHS against the planning values of section 12.1",
                "CHS mean at 100, 500, 1000 years, save points 13898 and 11781, within 0.3 ft",
                None,
                "no CHS data",
                "0.3 ft (flag)",
            )
        )
    band_lines = verdict_caption(checks, "hazard_band.png", width=200)
    datum_lines = verdict_caption(checks, "datum_stick.png", width=150)

    sandy_obs = sandy_from_record()
    figures = [
        figure_band(band, band_lines, datums.to_m(sandy_navd, "ft"), chs_rows, args.figures),
        figure_datums(band, datum_lines, sandy_mllw, plan["nws_thresholds_8518750"], args.figures),
    ]

    table = band.table(NINE)
    numbers: dict[str, Any] = {
        "mode": band.mode,
        "save_point": band.save_point,
        "band_note": band.note,
        "sea_level_shift_m": band.shift_m,
        "band_2026_m_and_ft_navd88": table,
        "band_order_at_100_y": band.order_at(100),
        "low_curve_noaa_points_used": band.low_noaa_used,
        "datum_differences_ft": compare,
        "fr1_sandy_ft_navd88": round(sandy_navd, 4),
        "fr1_sandy_m_navd88": round(datums.to_m(sandy_navd, "ft"), 4),
        "fr1_round_trip_max_error_m": rt,
        "kings_point_offsets_ft_navd88": {
            k: round(v, 4) for k, v in datums.offsets_ft("8516945").items()
        },
        "battery_offsets_ft_navd88": {
            k: round(v, 4) for k, v in datums.offsets_ft("8518750").items()
        },
    }
    if sandy_obs:
        numbers["sandy_6min_record_peak"] = sandy_obs
    tables = {
        "band_2026": table,
        "chs_versus_planning_ft": chs_rows or "CHS export not available",
        "noaa_versus_planning_ft": hazard.noaa_versus_planning(),
        "curves": {k: c.describe() for k, c in band.curves.items()},
    }
    if have_chs:
        where = hazard.chs_savepoints()
        tables["chs_save_points_mean_2026_m_navd88"] = [
            {
                "save_point": sp,
                "distance_m": where[sp]["distance_m"],
                "depth_m_msl": where[sp]["depth_m"],
                "msl_to_navd88_m": where[sp]["msl_to_navd88_m"],
                **{
                    f"{t}_y": round(c.shifted(band.shift_m).level(t), 4)
                    for t in NINE
                    if c.covers_return_period(t)
                },
            }
            for sp, c in hazard.comparison_curves(band.cap_y).items()
        ]
    data_files = [
        "datums_8518750.json",
        "datums_8516945.json",
        "ewl_levels_8518750.json",
        "planning_values.toml",
        "sources.json",
    ]
    meta = json.loads((hazard.DATA / "sources.json").read_text())["files"]
    inputs = [
        Input.of(hazard.DATA / f, root=paths.ROOT, url=meta.get(f, {}).get("url", ""))
        for f in data_files
    ]
    if have_chs:
        inputs += [
            Input.of(hazard.chs_path(s), root=paths.ROOT, url=meta[hazard.chs_path(s).name]["url"])
            for s in hazard.SAVE_POINTS
        ]
        inputs.append(
            Input.of(
                hazard.CHS_DIR / "chs_savepoints.csv",
                root=paths.ROOT,
                url=meta["chs_savepoints.csv"]["url"],
            )
        )
    if sandy_obs:
        inputs.append(Input.of(WL6, root=paths.ROOT, url=WL6_URL))
    parameters = [
        Parameter(
            "sea_level_shift_1992_to_2026_m",
            band.shift_m,
            "P",
            "coastal_requirements.md section 6 item 2",
        ),
        Parameter(
            "stress_line_2050_m",
            plan["sea_level"]["stress_2050_m"],
            "P",
            "coastal_requirements.md section 6 item 2 (not drawn in C1; hazard_band(shift_m=...))",
        ),
        Parameter("return_period_cap_y", band.cap_y, "P", "coastal_requirements.md section 6.8"),
        Parameter("flag_threshold_ft", hazard.FLAG_FT, "P", "coastal_requirements.md FR-2"),
        Parameter(
            "save_point",
            band.save_point,
            "I",
            "nearest CHS save point with a curve to 40.705 N, -73.975 W (plan C1 step 2); "
            "requirements section 5 named 13898",
        ),
        Parameter(
            "chs_msl_to_navd88",
            "NAVD88 = MSL + msl_to_navd88_m (CHS key per save point)",
            "P",
            "working assumption on the key's sign; NACCS_SavePts_18977_ConversionKey_MSL_to_"
            "NAVD_meters.csv",
        ),
        Parameter(
            "chs_sea_level_epoch",
            "1992 (not stated in the CHS files)",
            "P",
            "coastal_requirements.md section 6 item 2",
        ),
        Parameter(
            "chs_product",
            "Base Conditions, 96 Random Tides (storm tide, no sea level change)",
            "S",
            "CHS HDF5 attributes, recorded in sources.json",
        ),
        Parameter(
            "datums_8518750",
            "NOAA CO-OPS datums, epoch 1983-2001",
            "S",
            meta["datums_8518750.json"]["url"],
        ),
        Parameter(
            "datums_8516945",
            "NOAA CO-OPS datums, epoch 1983-2001",
            "S",
            meta["datums_8516945.json"]["url"],
        ),
        Parameter(
            "noaa_exceedance_levels_8518750",
            "GEV, high, ft above MHHW",
            "S",
            meta["ewl_levels_8518750.json"]["url"],
        ),
        Parameter(
            "fema_and_orton_levels",
            "section 12.1 table",
            "P",
            "planning values read from coastal_requirements.md section 12.1, not yet re-read "
            "from the FEMA study PDF or Orton et al. 2016",
        ),
        Parameter(
            "sandy_peak_ft_mllw", sandy_mllw, "P", "coastal_requirements.md section 3 (verified)"
        ),
        Parameter(
            "nws_thresholds_ft_mllw",
            plan["nws_thresholds_8518750"],
            "P",
            "coastal_requirements.md section 12.8",
        ),
        Parameter(
            "lowest_ground_m_navd88",
            LOWEST_GROUND_M,
            "I",
            f"{GROUND_TAG}: coastal_c0_inventory.md section 5",
        ),
    ]
    notes = [
        "Screening grade; still water; waves excluded. FEMA levels include wave setup; CHS "
        f"levels do not. Sea level 2026 (+{band.shift_m:.2f} m on 1992). " + DISCLAIMER,
        f"Band mode: {band.mode}. {band.note}.",
        "Save point: 13850 is used for the band, 106 m from the site (40.705 N, -73.975 W; depth "
        "8.4 m MSL), the nearest save point with a hazard curve. The requirements named 13898, "
        "which lies 3.7 km north (40.7368 N, -73.9624 W), and 11781, which is in the Upper Bay "
        "near the Narrows, 11 km away and not at The Battery; both are kept as comparison curves "
        "with 3567 and 4197 (189 m and 281 m away).",
        "CHS files are m MSL as published, product 'Base Conditions, 96 Random Tides' (no sea "
        "level change). MSL is taken to NAVD88 with CHS's own key per save point (NAVD88 = MSL + "
        "key, e.g. -0.0827 m at 13850; the sign is a working assumption [P]); NOAA's Battery "
        "offsets are not used for CHS. The files do not state a sea-level epoch: reading them as "
        "1992, and so the +0.10 m shift, is a planning assumption [P].",
        "Interpolation is linear in level against log(return period) between published points; "
        "outside a curve's points the level is NaN (null in the tables): beyond the curve, never "
        "extrapolated or clamped. FEMA curves end at 500 years and NOAA's at 100 years.",
        "FEMA K-48, K-49, FEMA 2007 effective and Orton values are planning values read from the "
        "requirements (tag P), not yet re-read from the FEMA study PDF.",
        "NOAA's exceedance levels are feet above MHHW; they are taken to be at the 1983-2001 "
        "epoch's (1992) sea level, as CHS and FEMA are; the file does not state it.",
        "The low curve joins NOAA's gauge levels (below 10 years) to FEMA's 10-year level: the "
        "step between NOAA's 8-year and FEMA's 10-year level mixes two sources, and FEMA's "
        "levels include wave setup.",
        "Annual exceedance probability is taken as 1 / return period throughout.",
    ]
    if chs_rows:
        diffs = [r["difference_ft"] for r in chs_rows]
        notes.append(
            f"CHS mean differs from the planning values of section 12.1 by more than 0.3 ft at "
            f"{len(flags)} of {len(chs_rows)} compared points (differences {min(diffs):+.2f} to "
            f"{max(diffs):+.2f} ft); per FR-2 the download is authoritative, each flagged point "
            "is a check shown as not passed, and nothing is changed."
        )
    if sandy_obs:
        notes.append(
            f"Cross-check: NOAA's 6-minute verified record peaks at {sandy_obs['peak_m_navd88']} m "
            f"NAVD88 at {sandy_obs['time_gmt']} GMT; the harness gives "
            f"{datums.to_m(sandy_navd, 'ft'):.4f} m from 14.06 ft MLLW."
        )
    return Record(
        id=RECORD_ID,
        stage="C1",
        title="Coastal datum harness and hazard band (East River)",
        inputs=inputs,
        parameters=parameters,
        numbers=numbers,
        tables=tables,
        checks=checks,
        figures=figures,
        notes=notes,
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--save-point", default=hazard.DEFAULT_SAVE_POINT)
    ap.add_argument("--figures", type=Path, default=paths.ROOT / REL)
    ap.add_argument("--records", type=Path, default=paths.RECORDS)
    args = ap.parse_args(argv)
    record = build(args)
    path = record.write(args.records)
    print(
        json.dumps(
            {"record": str(path), "passed": record.passed, "figures": record.figures}, indent=1
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
