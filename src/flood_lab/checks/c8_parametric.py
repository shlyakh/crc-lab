"""C8: the optional coastal parametric cover on The Battery's annual maximum (coastal FR-11).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c8_parametric

Reads the committed annual table of The Battery (``coastal/data/battery_annual_8518750.csv``;
rebuilt first from the NOAA cache ``data/cache/flood/coastal/noaa/hourly_8518750`` when it is
present), the C1 hazard band, the C3 transfer functions, the C5 depth curves and the C6 coastal
expected annual losses, and writes

* ``site/flood/data/coastal/parametric.json`` and ``parametric_backtest.csv``;
* ``docs/flood/figures/c8/backtest.png`` and ``basis_risk.png``;
* ``docs/flood/reports/C8-parametric-cover.md`` (generated from the JSON);
* the record ``site/flood/tests/records/c8.json``.

Pass rule (plan C8): the back-test is reproducible (everything is computed twice and compared).
A screening illustration of a cover's structure, not a price: no premium, no loading.
"""

from __future__ import annotations

import csv
import io
import json
import math
import textwrap
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.checks import c5_depth_frequency as c5
from flood_lab.checks import f3_model
from flood_lab.coastal import datums, hazard, sites
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import loss as closs
from flood_lab.coastal import parametric as pm
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.risk import coastal_crc
from flood_lab.risk import event_loss as el
from lab_common.io import write_json_atomic, write_text_atomic

RECORD_ID = "c8"
REL = "docs/flood/figures/c8"
OUT = paths.SITE / "data" / "coastal"
OUT_JSON = OUT / "parametric.json"
OUT_CSV = OUT / "parametric_backtest.csv"
REPORT = paths.DOCS / "reports" / "C8-parametric-cover.md"
C5_JSON = OUT / "coastal_depth_curves.json"
C6_CSV = OUT / "substation_coastal_results.csv"
NOAA = paths.CACHE / "coastal" / "noaa"
HOURLY = NOAA / "hourly_8518750"
YEARS = range(1920, 2026)
#: the curve families whose limits and losses span the range (requirements: low and high)
RANGE_FAMILIES = ("low", "high")
VALUE_LEVEL = "mid"
CENTRAL = "central"
LEVEL_TOL_M = 1e-6
INK, INK2 = "#191919", "#666666"
NOPAY = "#257de0"
GAUGE, GAUGE_DARK = "#f47230", "#c04a10"
CURVE, CURVE_DARK = "#7a4fbf", "#3d2470"
BOTH = "#191919"
LOSS = {"unprotected": "#00b894", "protected": "#d6336c"}
#: expected coastal loss on the hazard curve against C6's figure (C6's CSV is rounded)
C6_RTOL = 0.01
API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
SCOPE = "Screening illustration of a cover's structure, not a price: no premium, no loading."
CASES = ("unprotected", "protected")
CASE_WORDS = {
    "unprotected": "Farragut unprotected (loss begins at its wetting level)",
    "protected": "Farragut protected (loss begins at the wall, +14.0 ft NAVD88)",
}


# --- the annual table ----------------------------------------------------------------------------


def table_header() -> list[str]:
    """``key: value`` lines for the committed table, read from the cache."""
    retrieved = (NOAA / "hourly_retrieved_utc.txt").read_text().strip()
    first = json.loads((HOURLY / "2012.json").read_text())["metadata"]
    ewl = json.loads((NOAA / "ewl_annuals_8518750.json").read_text())
    return [
        f"source: NOAA CO-OPS data API ({API}), one request per calendar year; the exact request "
        "is not recorded",
        f"station: {first['id']} {first['name']}",
        f"station_lat_lon: {first['lat']},{first['lon']}",
        "product: hourly_height (verified hourly heights); datum NAVD88; units metric (m); time "
        "GMT",
        f"retrieved_utc: {retrieved}",
        "licence: public domain, NOAA attribution",
        f"noaa_published_trend: {ewl['trend']} {ewl['trendUnits']} "
        f"({ewl['trendStartDate']} to {ewl['trendEndDate']}; ewl_annuals_8518750.json)",
        "years without data come back from the API as an error; their row has 0 valid hours",
        f"coverage = valid hours / hours of the calendar year; below {pm.COVERAGE_MIN}: "
        f"{pm.PARTIAL_NOTE}",
        "written by python -m flood_lab.checks.c8_parametric (flood_lab.coastal.parametric)",
    ]


def header_dict() -> dict[str, str]:
    out = {}
    for line in pm.header_lines(pm.ANNUAL_CSV):
        if ": " in line:
            k, v = line.split(": ", 1)
            out[k] = v
    return out


def refresh_table() -> dict[str, Any]:
    """Rebuild the committed table from the cache when the cache is present; count the rows
    (header lines included) that differ from the committed file before rewriting it."""
    if not HOURLY.is_dir():
        return {"cache": False, "differing": None, "note": "cache absent; committed table used"}
    rows = pm.build_annual_table(HOURLY, YEARS)
    header = table_header()
    have = pm.read_annual_csv() if pm.ANNUAL_CSV.exists() else []
    old_header = pm.header_lines(pm.ANNUAL_CSV) if pm.ANNUAL_CSV.exists() else []
    differing = sum(a != b for a, b in zip(have, rows, strict=False))
    differing += abs(len(have) - len(rows))
    differing += sum(a != b for a, b in zip(old_header, header, strict=False))
    differing += abs(len(old_header) - len(header))
    if differing:
        pm.write_annual_csv(rows, pm.ANNUAL_CSV, header=header)
    note = "" if not differing else "table (re)written from the cache"
    return {"cache": True, "differing": differing, "note": note}


def noaa_trend_mm_per_y(text: str) -> float | None:
    parts = text.split()
    if len(parts) < 2 or parts[1] != "in/decade":
        return None
    return float(parts[0]) * 25.4 / 10.0


def distance_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# --- the loss side -------------------------------------------------------------------------------


def transfers_by_case(source: str) -> dict[str, dict[str, sites.Transfer]]:
    base = sites.load_transfers(c5.TRANSFER, source)
    out: dict[str, dict[str, sites.Transfer]] = {}
    for case in CASES:
        out[case] = {}
        for site in df.SITES:
            options = df.cases(site, base[site])
            out[case][site] = options.get(case, options["unprotected"])
    return out


def c5_wetting_levels() -> dict[tuple[str, str], float | None]:
    doc = json.loads(C5_JSON.read_text())
    return {
        (c["site"], c["case"]): c["wetting_level_m"]
        for c in doc["curves"]
        if c["hazard_source"] == CENTRAL
    }


def c5_depths_100(case: str) -> dict[str, float]:
    doc = json.loads(C5_JSON.read_text())
    out = {}
    for site in df.SITES:
        want = case if site in df.DESIGN_LEVELS else "unprotected"
        (c,) = [
            c
            for c in doc["curves"]
            if c["site"] == site and c["case"] == want and c["hazard_source"] == CENTRAL
        ]
        d = c["depth_m_at_return_period"]["100"]
        if not isinstance(d, (int, float)):
            raise ValueError(f"{site}: no depth at 100 years on the central curve ({d})")
        out[site] = float(d)
    return out


class Losses:
    """Loss in USD at depths per site, family and the mid value, through the C6 impacts."""

    def __init__(self) -> None:
        exposures = el.read_exposures()
        self.choice = el.substation_choice(exposures)
        self.values = exposures.set_index("LocNumber")
        self.impacts = closs.base_impacts()

    def value(self, site: str) -> float:
        return float(self.values.loc[site, f"value_{VALUE_LEVEL}_usd_2026"])

    def usd(self, site: str, family: str, depths) -> np.ndarray:
        impact = self.impacts[self.choice[site][family]]
        return coastal_crc.evaluate(impact, np.asarray(depths, float)) * self.value(site)


def limits(losses: Losses) -> dict[str, Any]:
    """The four sites' loss at the 100-year depth (C5, central, mid value) per family and case."""
    out = {}
    for case in CASES:
        depths = c5_depths_100(case)
        per = {}
        for fam in el.FAMILIES:
            by_site = {df.SITES[s]: float(losses.usd(s, fam, [d])[0]) for s, d in depths.items()}
            per[fam] = {"total_usd": sum(by_site.values()), "by_site_usd": by_site}
        out[case] = {"depth_100y_m": {df.SITES[s]: d for s, d in depths.items()}, "families": per}
    return out


def c6_eal(case: str) -> dict[str, float]:
    """Coastal expected annual loss of the four sites per family (C6, central, mid value)."""
    out = dict.fromkeys(el.FAMILIES, 0.0)
    seen = set()
    with C6_CSV.open(newline="") as handle:
        for r in csv.DictReader(handle):
            want = case if r["site"] in df.DESIGN_LEVELS else "unprotected"
            if (
                r["hazard"] == "coastal"
                and r["hazard_source"] == CENTRAL
                and r["value_level"] == VALUE_LEVEL
                and r["case"] == want
            ):
                out[r["family"]] += float(r["eal_usd"])
                seen.add((r["site"], r["family"]))
    if len(seen) != len(df.SITES) * len(el.FAMILIES):
        raise ValueError(f"C6 table: {len(seen)} site x family rows for case {case}")
    return out


def year_losses(levels, transfers, losses: Losses) -> dict[str, np.ndarray]:
    depths = {s: np.array([t.depth(float(z)) for z in levels]) for s, t in transfers.items()}
    return {fam: sum(losses.usd(s, fam, d) for s, d in depths.items()) for fam in el.FAMILIES}


# --- the whole computation (run twice for the pass rule) -----------------------------------------

#: the two covers: each takes its trigger and exhaustion from one curve and is read on that curve
COVERS = ("gauge", "curve")
VARIANTS = ("index", "loss_aligned")
COVER_WORDS = {
    "gauge": "Gauge cover: triggers at the GEV 25- and 100-year levels of The Battery's annual "
    "maxima at 2026 sea level (series b); read on that GEV",
    "curve": "Hazard-curve cover: triggers at the 25- and 100-year levels of the study's central "
    "hazard curve (CHS {sp} mean, 2026 sea level); read on that curve",
}
VARIANT_WORDS = {"index": "index", "loss_aligned": "loss-aligned"}
COVER_NAMES = {"gauge": "Gauge cover", "curve": "Hazard-curve cover"}


def _gev_args(g: dict[str, Any]) -> dict[str, Any]:
    return {"c": g["scipy_c"], "loc": g["loc_m"], "scale": g["scale_m"], "n": g["n"]}


def frames(out: dict[str, Any], band) -> dict[str, Any]:
    """The curve each cover is set and read on."""
    return {
        "gauge": pm.GevFit(**_gev_args(out["series"]["at_2026"]["gev"])),
        "curve": band.central,
    }


def frame_names(band) -> dict[str, str]:
    return {
        "gauge": "gauge GEV (series b, 2026 sea level)",
        "curve": f"CHS {band.save_point} mean (central hazard curve, 2026 sea level)",
    }


def _rp(curve, z: float | None) -> float | None:
    if z is None:
        return None
    v = float(curve.return_period(z))
    return None if math.isnan(v) else v


def loss_function(trs, losses: Losses, family: str, top_m: float):
    """Loss in USD of the four sites as a function of the river level (levels above the ladder's
    top read at the top)."""

    def f(z):
        z = np.minimum(np.asarray(z, float), top_m)
        total = np.zeros(z.shape)
        for site, t in trs.items():
            d = np.array([t.depth(float(v)) for v in z])
            total = total + losses.usd(site, family, d)
        return total

    return f


def compute(rows, band, source: str, losses: Losses, n_boot: int = pm.N_BOOT) -> dict[str, Any]:
    out = pm.analyse(rows, n_boot=n_boot)
    curves = frames(out, band)
    names = frame_names(band)
    cap = band.cap_y
    bt = out["backtest"]["years"]
    n_years = out["record"]["years"]
    levels = np.array([r["index_2026_m"] for r in bt])
    lim = limits(losses)
    unprot_limit = lim["unprotected"]["families"]
    by_case = transfers_by_case(source)
    triggers = {
        "gauge": (out["triggers"]["attach_m"], out["triggers"]["exhaust_m"]),
        "curve": (band.central.level(pm.ATTACH_T), band.central.level(pm.EXHAUST_T)),
    }
    loss_side = {}
    for case in CASES:
        trs = by_case[case]
        loss_m, loss_site = pm.loss_level(trs)
        top = min(t.top_m for t in trs.values())
        loss_side[case] = {
            "transfers": trs,
            "loss_m": loss_m,
            "loss_site": loss_site,
            "wet": pm.loss_years(levels, trs),
            "year_losses": year_losses(levels, trs, losses),
            "c6": c6_eal(case),
            "expected_loss": {
                cover: {
                    fam: pm.expected_value(
                        curves[cover], loss_function(trs, losses, fam, top), loss_m, cap, n=2001
                    )
                    for fam in el.FAMILIES
                }
                for cover in COVERS
            },
        }
    covers: dict[str, Any] = {}
    backtests: dict[str, Any] = {}
    for cover in COVERS:
        cv = curves[cover]
        attach, exhaust = triggers[cover]
        backtests[cover] = pm.backtest_cover(bt, attach, exhaust)
        for variant in VARIANTS:
            for case in CASES:
                ls = loss_side[case]
                loss_m = ls["loss_m"]
                if variant == "index":
                    a, e = attach, exhaust
                else:
                    a, e = loss_m, (exhaust if exhaust > loss_m else None)
                probs = pm.basis_probabilities(cv, a, loss_m)
                exp = pm.expected_payout(cv, a, e)
                vb = pm.backtest_cover(bt, a, e)
                pay = np.array([y["payout_fraction_2026"] for y in vb["years"]])
                fams = {}
                for fam in el.FAMILIES:
                    limit = unprot_limit[fam]["total_usd"]
                    fams[fam] = {
                        "limit_usd": limit,
                        "expected_payout_usd": exp["fraction"] * limit,
                        "expected_coastal_loss_usd": ls["expected_loss"][cover][fam],
                        "backtest_mean_payout_usd": float(np.mean(pay) * limit),
                        "backtest_mean_modelled_loss_usd": float(np.mean(ls["year_losses"][fam])),
                    }
                covers[f"{cover}/{variant}/{case}"] = {
                    "cover": cover,
                    "variant": variant,
                    "case": case,
                    "case_words": CASE_WORDS[case],
                    "frame": names[cover],
                    "attach_m": a,
                    "exhaust_m": e,
                    "structure": pm.structure(a, e),
                    "attach_return_period_y": _rp(cv, a),
                    "exhaust_return_period_y": _rp(cv, e),
                    "loss_level_m": loss_m,
                    "loss_level_site": df.SITES[ls["loss_site"]],
                    "loss_level_return_period_y": _rp(cv, loss_m),
                    "probabilities": probs,
                    "expected_payout_fraction": exp["fraction"],
                    "expected_payout_method": exp["method"],
                    "backtest_counts": pm.basis_counts(levels, a, e, ls["wet"]),
                    "backtest_burn_2026": vb["burn_2026"],
                    "backtest_burn_as_recorded": vb["burn_as_recorded"],
                    "backtest_paying_years_2026": vb["paying_years_2026"],
                    "backtest_paying_years_as_recorded": vb["paying_years_as_recorded"],
                    "backtest_loss_years": [
                        r["year"] for r, w in zip(bt, ls["wet"], strict=True) if w
                    ],
                    "families": fams,
                }
    named = {
        cover: {
            key: pm.named_storm_effect(backtests[cover][key], n_years)
            for key in ("paying_years_2026", "paying_years_as_recorded")
        }
        for cover in COVERS
    }
    cands = pm.candidate_levels(pm.record_rows(rows), out["trend"]["slope_m_per_y"])
    for c in cands:
        if c["in_record"]:
            for cover in COVERS:
                a, e = triggers[cover]
                c[f"{cover}_payout_fraction_2026"] = pm.payout_fraction(c["index_2026_m"], a, e)
                c[f"{cover}_payout_fraction_as_recorded"] = pm.payout_fraction(
                    c["annual_max_m"], a, e
                )
    hazard_vs_c6 = {
        case: {
            fam: {
                "here_usd": loss_side[case]["expected_loss"]["curve"][fam],
                "c6_usd": loss_side[case]["c6"][fam],
            }
            for fam in el.FAMILIES
        }
        for case in CASES
    }
    out["limit"] = lim
    out["covers"] = covers
    out["cover_backtests"] = backtests
    out["cover_triggers"] = {
        k: {"attach_m": a, "exhaust_m": e, "frame": names[k]} for k, (a, e) in triggers.items()
    }
    out["named_storm"] = named
    out["candidates"] = cands
    out["finding"] = finding(out, band, curves, triggers, loss_side)
    out["expected_loss_hazard_curve_vs_c6"] = hazard_vs_c6
    return out


FINDING_SENTENCE = (
    "A {n}-year gauge record and a surge model of synthetic storms disagree about how often these "
    "levels are reached at this site, so a cover's price depends on which is believed."
)


def finding(out, band, curves, triggers, loss_side) -> dict[str, Any]:
    """The one cross-frame statement: each cover's levels read on the other curve."""
    gev, chs = curves["gauge"], curves["curve"]
    levels = {}
    for t, (g, c) in zip(
        pm.RETURN_PERIODS, zip(triggers["gauge"], triggers["curve"], strict=True), strict=True
    ):
        levels[f"{t:g}"] = {
            "gauge_m": g,
            "curve_m": c,
            "gauge_minus_curve_m": g - c,
            "gauge_level_on_curve_y": _rp(chs, g),
            "curve_level_on_gauge_y": _rp(gev, c),
        }
    loss = {
        case: {
            "level_m": ls["loss_m"],
            "site": df.SITES[ls["loss_site"]],
            "on_gauge_y": _rp(gev, ls["loss_m"]),
            "on_curve_y": _rp(chs, ls["loss_m"]),
        }
        for case, ls in loss_side.items()
    }
    return {
        "levels": levels,
        "loss_levels": loss,
        "sentence": FINDING_SENTENCE.format(n=out["record"]["years"]),
        "protected_note": "the protected loss level lies far beyond the gauge record: the gauge "
        "fit cannot be trusted there",
        "context": cross_check(out, band),
    }


def cross_check(out: dict[str, Any], band) -> dict[str, Any]:
    """Levels of the gauge GEV at 25 and 100 years beside NOAA's published GEV and every committed
    CHS save point (2026 sea level): part of the finding, plan C8 step 2."""
    shift = band.shift_m
    curves = {
        f"CHS {band.save_point} mean (central)": band.central,
        "NOAA CO-OPS published GEV, The Battery": hazard.noaa_gauge_curve().shifted(shift),
    }
    for sp, cv in hazard.comparison_curves(band.cap_y).items():
        if sp != band.save_point:
            curves[f"CHS {sp} mean ({hazard.SAVE_POINT_NAMES.get(sp, '?')})"] = cv.shifted(shift)
    rows = []
    for t in pm.RETURN_PERIODS:
        key = f"{t:g}"
        for name, cv in curves.items():
            z = cv.level(t)
            row = {"return_period_y": t, "curve": name, "level_m": None if math.isnan(z) else z}
            for s in ("as_recorded", "at_2026"):
                g = out["series"][s]["levels_m"][key]
                row[f"gev_{s}_m"] = g
                row[f"gev_{s}_minus_curve_m"] = None if math.isnan(z) else g - z
            rows.append(row)
    head = header_dict()
    lat, lon = (float(v) for v in head["station_lat_lon"].split(","))
    pts = hazard.chs_savepoints()
    dist = {sp: distance_km(lat, lon, p["lat"], p["lon"]) for sp, p in sorted(pts.items())}
    return {
        "sea_level_shift_m": shift,
        "rows": rows,
        "save_point_distance_to_battery_km": dist,
        "nearest_save_point_to_battery": min(dist, key=dist.get),
        "central_save_point": band.save_point,
        "battery_lat_lon": [lat, lon],
    }


# --- figures -------------------------------------------------------------------------------------


def footer(verdict: str, trf_label: str, band) -> list[str]:
    head = header_dict()
    return [
        *textwrap.wrap(
            f"Sources: NOAA CO-OPS {head['station']}, hourly_height (verified hourly heights), "
            f"NAVD88, m, GMT, retrieved {head['retrieved_utc'][:10]}; CHS/NACCS save point "
            f"{band.save_point} mean (central) at 2026 sea level +{band.shift_m:.2f} m [P]; "
            f"{trf_label}; damage curves and replacement values [P] (C6).",
            190,
        ),
        *textwrap.wrap(
            f"Verdict: {verdict}. Screening grade; still water; waves excluded. Hourly maxima "
            "understate the 6-minute peak. The Battery's level stands for the river level at the "
            "site. " + SCOPE,
            190,
        ),
        c5.DISCLAIMER,
    ]


def png(fig, name: str) -> str:
    plt = f3_model._plt()
    buffer = io.BytesIO()
    fig.savefig(
        buffer, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = paths.ROOT / REL / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(fig)
    return f"{REL}/{name}"


def fig_backtest(res, band, verdict, trf_label) -> str:
    plt = f3_model._plt()
    from matplotlib.patches import Patch

    bt = res["backtest"]["years"]
    cb = res["cover_backtests"]
    trig = res["cover_triggers"]
    years = np.array([r["year"] for r in bt])
    b = np.array([r["index_2026_m"] for r in bt])
    a = np.array([r["max_m"] for r in bt])
    pays = {k: np.array([y["payout_fraction_2026"] > 0 for y in cb[k]["years"]]) for k in COVERS}
    partial = np.array([r["partial"] for r in bt])
    fig, ax = plt.subplots(figsize=(14, 8.6))
    fig.subplots_adjust(left=0.06, right=0.74, top=0.89, bottom=0.2)
    floor = 0.8
    colours = []
    for g, c in zip(pays["gauge"], pays["curve"], strict=True):
        colours.append(BOTH if g and c else GAUGE if g else CURVE if c else NOPAY)
    bars = ax.bar(years, b - floor, 0.8, bottom=floor, color=colours, edgecolor="white", lw=0.3)
    for bar, part in zip(bars, partial, strict=True):
        if part:
            bar.set_hatch("////")
            bar.set_edgecolor(INK2)
    ax.plot(years, a, "o", ms=3, color=INK, label="annual maximum as recorded", zorder=4)
    gl, cl = trig["gauge"], trig["curve"]
    lines = [
        (gl["attach_m"], "-", GAUGE, "gauge cover trigger (GEV 25-year)"),
        (gl["exhaust_m"], "-", GAUGE_DARK, "gauge cover exhaustion (GEV 100-year)"),
        (
            cl["attach_m"],
            "-.",
            CURVE,
            f"hazard-curve cover trigger (CHS {band.save_point} 25-year)",
        ),
        (cl["exhaust_m"], "-.", CURVE_DARK, "hazard-curve cover exhaustion (CHS 100-year)"),
    ]
    for case in CASES:
        z = res["finding"]["loss_levels"][case]["level_m"]
        text = "Farragut wetting level" if case == "unprotected" else "wall, +14.0 ft"
        lines.append((z, "--", LOSS[case], f"loss begins, {case} ({text})"))
    right = years[-1] + 1.5
    placed: list[float] = []
    for z, ls, col, text in sorted(lines, key=lambda x: x[0]):
        ax.axhline(z, ls=ls, color=col, lw=1.3, zorder=3)
        y = max(z, placed[-1] + 0.14) if placed else z
        placed.append(y)
        ax.annotate(
            f"{z:.2f} m  {text}",
            xy=(right, z),
            xytext=(right + 2.5, y),
            fontsize=7.5,
            va="center",
            color=col,
            annotation_clip=False,
            arrowprops={"arrowstyle": "-", "color": col, "lw": 0.5},
        )
    for r, g, c in zip(bt, pays["gauge"], pays["curve"], strict=True):
        if g or c:
            ax.text(
                r["year"],
                r["index_2026_m"] + 0.05,
                f"{r['year']}\n{r['max_time_gmt'][5:10]}",
                ha="center",
                va="bottom",
                fontsize=7,
                color=INK,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5, "alpha": 0.85},
                zorder=5,
            )
    ax.set_xlim(years[0] - 1, years[-1] + 1)
    top = max(max(z for z, *_ in lines), b.max()) + 0.4
    ax.set_ylim(floor, top)
    ax.set_ylabel("Annual maximum hourly still-water level, m NAVD88")
    ax.set_xlabel("Year (GMT calendar year)")
    ax.grid(axis="y", alpha=0.3)
    handles = [
        Patch(color=BOTH, label="pays under both covers (series b)"),
        Patch(color=GAUGE, label="pays under the gauge cover only"),
        Patch(color=CURVE, label="pays under the hazard-curve cover only"),
        Patch(color=NOPAY, label="pays under neither"),
        Patch(
            facecolor="white",
            edgecolor=INK2,
            hatch="////",
            label=f"coverage < {pm.COVERAGE_MIN:.0%}: maximum may be missed",
        ),
        *ax.get_legend_handles_labels()[0],
    ]
    ax.legend(handles=handles, fontsize=8, loc="upper left")
    rec = res["record"]
    fig.suptitle(
        "\n".join(
            textwrap.wrap(
                "Back-test of two parametric covers on The Battery's annual maximum, "
                f"{rec['first_year']} to {rec['last_year']} ({rec['years']} years): bars at 2026 "
                f"sea level (trend {res['trend']['slope_mm_per_y']:.2f} mm/yr [P]), dots as "
                f"recorded. Burn (share of the limit per year, series b): gauge cover "
                f"{cb['gauge']['burn_2026']:.4f}, hazard-curve cover "
                f"{cb['curve']['burn_2026']:.4f}",
                130,
            )
        ),
        fontsize=11,
    )
    fig.text(
        0.01, 0.01, "\n".join(footer(verdict, trf_label, band)), fontsize=7, color=INK2, va="bottom"
    )
    return png(fig, "backtest.png")


def _p(v: float) -> str:
    return "0" if v == 0 else (f"{v:.4f}" if v >= 1e-3 else f"{v:.2e}")


def _usd(v: float) -> str:
    return f"${v / 1e3:,.1f}k" if abs(v) < 1e6 else f"${v / 1e6:,.2f}M"


def _t(v: float | None) -> str:
    return "-" if v is None else f"{v:,.0f}" if v >= 99.5 else f"{v:,.1f}"


def basis_rows(res, cover: str) -> list[list[str]]:
    out = []
    for variant in VARIANTS:
        for case in CASES:
            c = res["covers"][f"{cover}/{variant}/{case}"]
            p = c["probabilities"]
            n = c["backtest_counts"]
            lo, hi = (c["families"][f] for f in RANGE_FAMILIES)
            e = "-" if c["exhaust_m"] is None else f"{c['exhaust_m']:.2f}"
            out.append(
                [
                    VARIANT_WORDS[variant],
                    case,
                    f"{c['attach_m']:.2f} / {e} ({c['structure']})",
                    f"{_t(c['attach_return_period_y'])} / {_t(c['exhaust_return_period_y'])}",
                    f"{c['loss_level_m']:.2f} ({_t(c['loss_level_return_period_y'])})",
                    _p(p["loss_and_no_payment"]),
                    _p(p["payment_and_no_loss"]),
                    _p(p["both"]),
                    _p(p["neither"]),
                    f"{c['expected_payout_fraction']:.4f}",
                    f"{_usd(lo['expected_payout_usd'])} to {_usd(hi['expected_payout_usd'])}",
                    f"{_usd(lo['expected_coastal_loss_usd'])} to "
                    f"{_usd(hi['expected_coastal_loss_usd'])}",
                    f"{n['loss_and_no_payment']} / {n['payment_and_no_loss']} / {n['both']} / "
                    f"{n['neither']}",
                ]
            )
    return out


BASIS_HEADER = [
    "variant",
    "case",
    "attach / exhaust\nm NAVD88",
    "attach / exhaust\nreturn period, y",
    "loss begins, m\n(return period, y)",
    "P(loss,\nno payment)",
    "P(payment,\nno loss)",
    "P(both)",
    "P(neither)",
    "E[payout]\nshare of limit",
    "E[payout] USD/yr\nfamily low to high",
    "E[coastal loss] USD/yr\nfamily low to high",
    "back-test years\nmiss / false /\nboth / neither",
]


def fig_basis(res, band, verdict, trf_label) -> str:
    plt = f3_model._plt()
    fig = plt.figure(figsize=(15, 9.2))
    ax = fig.add_axes((0.01, 0.23, 0.98, 0.58))
    ax.axis("off")
    cells, heads = [], {}
    for cover in COVERS:
        heads[len(cells) + 1] = COVER_WORDS[cover].format(sp=band.save_point)
        cells.append([""] * len(BASIS_HEADER))
        for row in basis_rows(res, cover):
            cells.append(
                [x.replace(" to ", " to\n").replace("$", r"\$") if "$" in x else x for x in row]
            )
    widths = [0.075, 0.075, 0.1, 0.075, 0.08, 0.065, 0.065, 0.06, 0.06, 0.065, 0.09, 0.095, 0.095]
    table = ax.table(
        cellText=cells,
        colLabels=BASIS_HEADER,
        colWidths=widths,
        cellLoc="center",
        bbox=(0, 0, 1, 1),
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    n_rows = len(cells) + 1
    tints = dict(zip(heads, ("#fdf1e8", "#efeaf7"), strict=True))
    for (r, _), cell in table.get_celld().items():
        if r == 0:
            cell.set_text_props(weight="bold", fontsize=7.5)
            cell.set_facecolor("#eeeeee")
        elif r in heads:
            cell.set_facecolor(tints[r])
            cell.set_edgecolor(tints[r])
    for r, text in heads.items():
        ax.text(
            0.006,
            1 - (r + 0.5) / n_rows,
            text,
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=8.5,
            weight="bold",
            color=INK,
            zorder=10,
        )
    lim = res["limit"]["unprotected"]["families"]
    lo, hi = (lim[f]["total_usd"] for f in RANGE_FAMILIES)
    f = res["finding"]
    l25, l100 = f["levels"]["25"], f["levels"]["100"]
    title = textwrap.wrap(
        "Basis risk of two covers against the modelled coastal loss of the four substations; "
        "each block is read only on the curve that sets its triggers. Probabilities are annual; "
        f"back-test counts over {res['record']['years']} years at 2026 sea level through the "
        "transfer function.",
        150,
    )
    title += textwrap.wrap(
        f"Finding: the gauge 25-year level ({l25['gauge_m']:.2f} m) is a 1-in-"
        f"{l25['gauge_level_on_curve_y']:.1f}-year level on the hazard curve; the hazard curve's "
        f"100-year level ({l100['curve_m']:.2f} m) is a 1-in-{l100['curve_level_on_gauge_y']:,.0f}"
        f"-year level on the gauge GEV. {f['sentence']}",
        150,
    )
    title += textwrap.wrap(
        "Limit [P]: the four sites' loss at the 100-year depth (C5, central hazard, unprotected, "
        f"mid value): {_usd(lo)} (family low) to {_usd(hi)} (family high). Miss: loss and no "
        "payment; false: payment and no loss.",
        150,
    )
    fig.suptitle("\n".join(title).replace("$", r"\$"), fontsize=10, y=0.99)
    notes = textwrap.wrap(
        "In the model the loss is a function of the river level, so basis risk here is a "
        "difference of thresholds. The Battery's level is used as the river level at the site "
        "(the 6-minute Battery series is the model's boundary); waves, rain on the same day and "
        "the sites' actual defences are outside it. Loss-aligned: attachment where modelled loss "
        "begins, exhaustion at the cover's 100-year level if higher, else a step. Expected "
        "coastal loss: the C6 loss function integrated over the block's curve, years rarer than "
        "1,000 held at the 1,000-year level (C5 convention). Gauge return periods far beyond the "
        f"{res['record']['years']}-year record rest on the GEV's extrapolation; "
        f"{f['protected_note']}.",
        190,
    )
    fig.text(
        0.01,
        0.01,
        "\n".join(notes + footer(verdict, trf_label, band)),
        fontsize=7,
        color=INK2,
        va="bottom",
    )
    return png(fig, "basis_risk.png")


# --- outputs -------------------------------------------------------------------------------------


def write_backtest_csv(res) -> None:
    cols = ("year", "max_m", "max_time_gmt", "coverage", "partial", "index_2026_m")
    cb = res["cover_backtests"]
    extra = [f"{k}_payout_fraction_{s}" for k in COVERS for s in ("2026", "as_recorded")]
    buffer = io.StringIO()
    w = csv.writer(buffer, lineterminator="\n")
    w.writerow(cols + tuple(extra))
    for i, r in enumerate(res["backtest"]["years"]):
        vals = [r[c] for c in cols]
        for k in COVERS:
            y = cb[k]["years"][i]
            vals += [y["payout_fraction_2026"], y["payout_fraction_as_recorded"]]
        w.writerow([f"{v:.6g}" if isinstance(v, float) else v for v in vals])
    write_text_atomic(OUT_CSV, buffer.getvalue())


def report(doc: dict[str, Any]) -> str:
    """The report, every number read from ``doc`` (parametric.json)."""
    r = doc["result"]
    rec, tr = r["record"], r["trend"]
    s_a, s_b = r["series"]["as_recorded"], r["series"]["at_2026"]
    f = r["finding"]
    x = f["context"]
    lim = r["limit"]["unprotected"]["families"]
    trig = r["cover_triggers"]
    cb = r["cover_backtests"]
    lines = [
        "# C8. Optional coastal parametric cover (The Battery annual maximum)",
        "",
        "Generated by `python -m flood_lab.checks.c8_parametric` from `site/flood/data/coastal/"
        "parametric.json` (every number below is read from it) · record "
        "`site/flood/tests/records/c8.json` · figures `docs/flood/figures/c8/` · verdict: "
        f"**{doc['verdict_text']}**.",
        "",
        doc["disclaimer"],
        "",
        f"{SCOPE} Tags: [S] source, [I] computed here, [P] placeholder or choice; numbers are [I] "
        "unless tagged.",
        "",
        "Two covers are shown, each judged in one frame (owner's choice, 1 Dec 2026): the "
        "**gauge cover** takes its trigger and exhaustion from the GEV of The Battery's annual "
        "maxima and is read on that GEV; the **hazard-curve cover** takes them from the study's "
        "central hazard curve and is read on that curve. The disagreement between the two curves "
        "is the finding.",
        "",
        "## Finding",
        "",
        "| T, y | Gauge GEV (b) m | Hazard curve m | Gauge minus curve m | Gauge level on the "
        "hazard curve, 1 in … y | Hazard-curve level on the gauge GEV, 1 in … y |",
        "|---|---|---|---|---|---|",
    ]
    for t, v in sorted(f["levels"].items(), key=lambda kv: float(kv[0])):
        lines.append(
            f"| {t} | {v['gauge_m']:.3f} | {v['curve_m']:.3f} | {v['gauge_minus_curve_m']:+.3f} | "
            f"{_t(v['gauge_level_on_curve_y'])} | {_t(v['curve_level_on_gauge_y'])} |"
        )
    lines += [""]
    for case, v in f["loss_levels"].items():
        lines.append(
            f"- Loss begins ({case}, {v['site']}): {v['level_m']:.3f} m, 1 in "
            f"{_t(v['on_gauge_y'])} y on the gauge GEV, 1 in {_t(v['on_curve_y'])} y on the hazard "
            "curve."
        )
    lines += [
        f"- {f['protected_note'].capitalize()}.",
        "",
        f"**{f['sentence']}** No premium, no loading.",
        "",
        "Context (plan step 2; all at 2026 sea level): the gauge GEV against NOAA's published GEV "
        "and every committed CHS save point.",
        "",
        "| T, y | Curve | Level m | GEV (b) minus curve m | GEV (a) minus curve m |",
        "|---|---|---|---|---|",
    ]
    for row in x["rows"]:
        if row["level_m"] is None:
            continue
        lines.append(
            f"| {row['return_period_y']:g} | {row['curve']} | {row['level_m']:.2f} | "
            f"{row['gev_at_2026_minus_curve_m']:+.2f} | "
            f"{row['gev_as_recorded_minus_curve_m']:+.2f} |"
        )
    d = x["save_point_distance_to_battery_km"]
    lines += [
        "",
        "Save points against The Battery: "
        + ", ".join(f"{sp} {km:.1f} km" for sp, km in sorted(d.items(), key=lambda kv: kv[1]))
        + ". None is at The Battery; the nearest committed one is "
        f"{x['nearest_save_point_to_battery']}. The central curve "
        f"({x['central_save_point']}) is at the site, not at The Battery.",
        "",
        "## Record",
        "",
        f"- NOAA CO-OPS {doc['table']['station']}, {doc['table']['product']}; retrieved "
        f"{doc['table']['retrieved_utc']}; {doc['table']['licence']}.",
        f"- Years used: {rec['first_year']} to {rec['last_year']} ({rec['years']} years) [P]. "
        "Years without data: "
        + ", ".join(
            f"{g['first']}-{g['last']}" if g["years"] > 1 else f"{g['first']}" for g in rec["gaps"]
        )
        + ". Listed, not used: "
        + ", ".join(
            f"{y['year']} ({y['valid_hours']:,} h, coverage {y['coverage']:.2f})"
            for y in rec["listed_not_used"]
            if y["valid_hours"]
        )
        + ".",
        f"- Years below {rec['coverage_min']:.0%} coverage (kept, {pm.PARTIAL_NOTE}): "
        + ", ".join(str(y) for y in rec["partial_years"])
        + ".",
        f"- Hourly maxima understate the 6-minute peak: Sandy {doc['sandy']['hourly_m']:.3f} m "
        f"hourly against {doc['sandy']['six_minute_m']:.3f} m at 6 minutes (C2 record). Not "
        "corrected.",
        "",
        "## Sea level",
        "",
        f"- Trend of the annual mean level ({tr['years_used']} years with full coverage, "
        f"{tr['first_year']} to {tr['last_year']}): {tr['slope_mm_per_y']:.2f} mm/yr; NOAA's "
        f"published trend {doc['noaa_trend']['text']} = {doc['noaa_trend']['mm_per_y']:.2f} mm/yr "
        "(information, no rule).",
        "- Series (a) as recorded; series (b) each maximum moved along the trend to 2026 [P]. Both "
        "covers' back-tests use (b); (a) is shown against the same levels.",
        "",
        "## GEV fits (maximum likelihood; xi = -c of scipy; bootstrap 90% interval, "
        f"{s_b['bootstrap_90']['100']['n']:,} resamples, seed {doc['seed']})",
        "",
        "| Series | xi | location m | scale m | 25-year m (90%) | 100-year m (90%) | without "
        f"{s_b['without_top_year']['dropped'][0]}: 25 / 100 m | without partial years: 25 / 100 m "
        "|",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, s in (("(a) as recorded", s_a), ("(b) at 2026", s_b)):
        g, lv, bt = s["gev"], s["levels_m"], s["bootstrap_90"]
        wt, wp = s["without_top_year"]["levels_m"], s["without_partial_years"]["levels_m"]
        lines.append(
            f"| {name} | {g['xi']:.3f} | {g['loc_m']:.3f} | {g['scale_m']:.3f} | {lv['25']:.2f} "
            f"({bt['25']['p05']:.2f} to {bt['25']['p95']:.2f}) | {lv['100']:.2f} "
            f"({bt['100']['p05']:.2f} to {bt['100']['p95']:.2f}) | {wt['25']:.2f} / "
            f"{wt['100']:.2f} | {wp['25']:.2f} / {wp['100']:.2f} |"
        )
    lines += [
        "",
        "## The two covers and their back-test",
        "",
        f"- Limit [P], both covers: the four sites' loss at the 100-year depth on the central "
        f"curve, unprotected case, mid value: {_usd(lim['low']['total_usd'])} (family low) to "
        f"{_usd(lim['high']['total_usd'])} (family high); all families: "
        + ", ".join(f"{k} {_usd(v['total_usd'])}" for k, v in lim.items())
        + ". The protected case gives "
        + ", ".join(
            f"{k} {_usd(v['total_usd'])}" for k, v in r["limit"]["protected"]["families"].items()
        )
        + " (Farragut dry behind its wall at the 100-year level), so the unprotected case sets "
        "the limit.",
    ]
    for k in COVERS:
        t = trig[k]
        lines.append(
            f"- {COVER_NAMES[k]} ({t['frame']}): trigger {t['attach_m']:.3f} m, exhaustion "
            f"{t['exhaust_m']:.3f} m NAVD88, payout linear between them. Burn (mean payout share "
            f"per year): series b {cb[k]['burn_2026']:.4f}; series a against the same levels "
            f"{cb[k]['burn_as_recorded']:.4f}."
        )
    lines += [
        "",
        "| Year | Time of maximum (GMT) | Index (b) m | Gauge cover (b) | Hazard-curve cover (b) "
        "| As recorded m | Gauge cover (a) | Hazard-curve cover (a) | Storm class [P] |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    by = {y["year"]: y for y in r["backtest"]["years"]}
    share = {
        (k, s, y["year"]): y[f"payout_fraction_{s}"]
        for k in COVERS
        for s in ("2026", "as_recorded")
        for y in cb[k]["years"]
    }
    paying = sorted(
        {
            p["year"]
            for k in COVERS
            for s in ("2026", "as_recorded")
            for p in cb[k][f"paying_years_{s}"]
        }
    )
    for yv in paying:
        y = by[yv]
        cls = pm.storm_class(yv, y["max_time_gmt"])["kind"]
        lines.append(
            f"| {yv} | {y['max_time_gmt']} | {y['index_2026_m']:.3f} | "
            f"{share[('gauge', '2026', yv)]:.3f} | {share[('curve', '2026', yv)]:.3f} | "
            f"{y['max_m']:.3f} | {share[('gauge', 'as_recorded', yv)]:.3f} | "
            f"{share[('curve', 'as_recorded', yv)]:.3f} | {cls} |"
        )
    lines += [
        "",
        "Candidates of the plan (levels from the table; shares paid, series b and a):",
        "",
        "| Storm | Annual maximum m (time GMT) | In the storm's month | Index (b) m | Gauge (b) "
        "| Gauge (a) | Hazard curve (b) | Hazard curve (a) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in r["candidates"]:
        lines.append(
            f"| {c['name']} ({c['year']}) | {c['annual_max_m']:.3f} ({c['annual_max_time_gmt']}) | "
            f"{'yes' if c['annual_max_in_storm_month'] else 'no'} | {c['index_2026_m']:.3f} | "
            f"{c['gauge_payout_fraction_2026']:.3f} | {c['gauge_payout_fraction_as_recorded']:.3f} "
            f"| {c['curve_payout_fraction_2026']:.3f} | "
            f"{c['curve_payout_fraction_as_recorded']:.3f} |"
        )
    lines += [
        "",
        "Named-storm condition [P] (classed extratropical years removed; unknown kept):",
        "",
    ]
    for k in COVERS:
        ns = r["named_storm"][k]["paying_years_2026"]
        lines.append(
            f"- {COVER_NAMES[k]}, series b: removes "
            + (", ".join(str(y) for y in ns["removed_years"]) or "no year")
            + "; unknown (not classed): "
            + (", ".join(str(y) for y in ns["unknown_years"]) or "none")
            + f". Burn {ns['burn_without_condition']:.4f} without the condition, "
            f"{ns['burn_with_condition']:.4f} with it."
        )
    lines += [
        "",
        "NWS flood thresholds at The Battery (requirements §12.8; context only): "
        + ", ".join(
            f"{k} {v:.2f} m"
            for k, v in sorted(doc["nws_thresholds_m_navd88"].items(), key=lambda kv: kv[1])
        )
        + " NAVD88.",
        "",
        "## Basis risk, each cover on its own curve",
        "",
        "In the model the loss is a function of the river level, so basis risk is a difference of "
        "thresholds. The Battery's level is used as the river level at the site (the 6-minute "
        "Battery series is the model's boundary); waves, rain on the same day and the sites' "
        "actual defences are outside it. Expected coastal loss: the C6 loss function integrated "
        "over the cover's curve (years rarer than 1,000 held at the 1,000-year level, the C5 "
        "convention); on the hazard curve this reproduces C6 (checked).",
    ]
    head = [h.replace("\n", " ") for h in BASIS_HEADER]
    for k in COVERS:
        lines += [
            "",
            f"**{COVER_WORDS[k].format(sp=doc['cross_check_save_point'])}.**",
            "",
            "| " + " | ".join(head) + " |",
            "|" + "---|" * len(head),
        ]
        for row in basis_rows(r, k):
            lines.append("| " + " | ".join(c.replace("\n", " ") for c in row) + " |")
        if k == "gauge":
            lines += [
                "",
                "On the gauge GEV the protected loss level lies beyond the 1,000-year cap of "
                "requirements §6 item 8, so its expected coastal loss is 0 by the C5 convention "
                "(nothing is estimated beyond the cap), while its exceedance probability is given "
                "as the GEV reads it. " + f["protected_note"].capitalize() + ".",
            ]
    lines += [
        "",
        "Back-test means (USD per year, mid value; series b through the transfer function):",
        "",
        "| Cover | Variant | Case | Family | Limit | Mean payout | Mean modelled loss |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in sorted(r["covers"].values(), key=lambda c: COVERS.index(c["cover"])):
        for fam in RANGE_FAMILIES:
            v = c["families"][fam]
            lines.append(
                f"| {c['cover']} | {VARIANT_WORDS[c['variant']]} | {c['case']} | {fam} | "
                f"{_usd(v['limit_usd'])} | {_usd(v['backtest_mean_payout_usd'])} | "
                f"{_usd(v['backtest_mean_modelled_loss_usd'])} |"
            )
    lines += ["", "## Checks", ""]
    for ch in doc["checks"]:
        v = c5.verdict_word(ch["passed"])
        lines.append(
            f"- **{ch['name']}**: {v}. Value {ch['value']}; limit {ch['threshold']}. {ch['note']}"
        )
    lines += ["", "## Notes", ""] + [f"- {n}" for n in doc["notes"]]
    return "\n".join(lines) + "\n"


# --- main ----------------------------------------------------------------------------------------


def differing_lines(a: str, b: str) -> int:
    x, y = a.splitlines(), b.splitlines()
    return sum(p != q for p, q in zip(x, y, strict=False)) + abs(len(x) - len(y))


def main() -> int:
    table = refresh_table()
    rows = pm.read_annual_csv()
    head = header_dict()
    band = hazard.hazard_band()
    source, trf_label = df.choose_source(c5.TRANSFER)
    res = compute(rows, band, source, Losses())
    again = compute(pm.read_annual_csv(), hazard.hazard_band(), source, Losses())
    dump = json.dumps(res, sort_keys=True, indent=1, default=str)
    n_diff = differing_lines(dump, json.dumps(again, sort_keys=True, indent=1, default=str))
    noaa_text = head.get("noaa_published_trend", "")
    noaa_mm = noaa_trend_mm_per_y(noaa_text)
    c2 = json.loads((paths.RECORDS / "c2.json").read_text())
    (gauge,) = [c for c in c2["checks"] if c["name"] == "Boundary peak equals the gauge peak"]
    top = max(res["backtest"]["years"], key=lambda y: y["max_m"])
    sandy = {
        "hourly_m": top["max_m"],
        "hourly_time_gmt": top["max_time_gmt"],
        "six_minute_m": gauge["value"],
        "six_minute_note": gauge["note"],
    }
    nws = datums.planning_values()["nws_thresholds_8518750"]
    nws_m = {
        k.replace("_ft_mllw", ""): datums.to_m(datums.to_navd88(v, "MLLW", "8518750", "ft"), "ft")
        for k, v in nws.items()
        if k.endswith("_ft_mllw")
    }
    c5_wet = c5_wetting_levels()
    trs = transfers_by_case(source)
    wet_diff = []
    for case in CASES:
        for site, t in trs[case].items():
            mine = t.wetting_level()
            theirs = c5_wet.get((site, case if site in df.DESIGN_LEVELS else "unprotected"))
            if mine is None and theirs is None:
                continue
            wet_diff.append(math.inf if mine is None or theirs is None else abs(mine - theirs))
    sums = [
        sum(c["probabilities"][k] for k in ("loss_and_no_payment", "payment_and_no_loss", "both"))
        + c["probabilities"]["neither"]
        for c in res["covers"].values()
    ]
    rel_c6 = [
        abs(v["here_usd"] - v["c6_usd"]) / v["c6_usd"]
        for case in res["expected_loss_hazard_curve_vs_c6"].values()
        for v in case.values()
        if v["c6_usd"] > 0
    ]
    zero_c6 = [
        v["here_usd"]
        for case in res["expected_loss_hazard_curve_vs_c6"].values()
        for v in case.values()
        if v["c6_usd"] == 0
    ]
    rec = res["record"]
    long_gaps = [g for g in rec["gaps"] if g["years"] > pm.MAX_GAP_Y]
    inside = [g for g in rec["gaps"] if g["last"] >= rec["first_year"]]
    checks = [
        Check(
            "The back-test is reproducible (plan C8 pass rule)",
            "lines of the result (sorted JSON, one value per line) that differ between two runs "
            "of the whole computation (table read, trend, fits, bootstrap, both covers, basis "
            "risk); unit: lines",
            n_diff == 0,
            n_diff,
            0,
            note=f"two runs in one process, seed {pm.SEED}; {len(dump.splitlines()):,} lines "
            "compared",
        ),
        Check(
            "Record since 1920 (plan C8 step 1)",
            f"plan: gauge gaps of more than {pm.MAX_GAP_Y} years are not judged",
            None,
            [f"{g['first']}-{g['last']}" for g in long_gaps],
            f"not judged: the record has a gap of more than {pm.MAX_GAP_Y} years (plan C8 'Not "
            "judged')",
            note=f"1922 to 1925 hold no data; the fit and the back-test use {rec['first_year']} to "
            f"{rec['last_year']} [P]; earlier years are listed, not used",
        ),
        Check(
            "No gauge gap inside the years used",
            f"years without data from {rec['first_year']} on; unit: years",
            not inside,
            sum(g["years"] for g in inside),
            0,
            note=f"{len(rec['partial_years'])} years below {pm.COVERAGE_MIN:.0%} coverage kept "
            "and flagged",
        ),
        Check(
            "Committed annual table matches the NOAA cache",
            "rows and header lines of the committed table that differ from the table rebuilt from "
            "the cached year files; unit: lines",
            None if not table["cache"] else table["differing"] == 0,
            table["differing"],
            0 if table["cache"] else "not judged: the NOAA cache is absent",
            note=table["note"],
        ),
        Check(
            "Loss levels agree with C5",
            "largest difference between the wetting levels from the transfer functions and the C5 "
            "output; unit: m",
            max(wet_diff) <= LEVEL_TOL_M,
            max(wet_diff),
            LEVEL_TOL_M,
        ),
        Check(
            "Basis-risk probabilities sum to 1",
            "largest |loss only + payment only + both + neither - 1| over covers, variants and "
            "cases; unit: annual probability",
            max(abs(v - 1.0) for v in sums) <= 1e-12,
            max(abs(v - 1.0) for v in sums),
            1e-12,
        ),
        Check(
            "Expected coastal loss on the hazard curve reproduces C6",
            "largest relative difference between the loss function integrated over the central "
            "curve and C6's expected annual loss (four families, both cases, mid value); unit: "
            "fraction of C6",
            max(rel_c6) <= C6_RTOL and all(v == 0 for v in zero_c6),
            max(rel_c6),
            C6_RTOL,
            note="C6 values are rounded in its CSV; where C6 is 0 the integral is 0 too"
            if all(v == 0 for v in zero_c6)
            else "a C6 zero is not matched",
        ),
    ]
    verdict = c5.verdict_word(Record(id="x", stage="C8", title="", checks=checks).passed)
    verdict_text = (
        f"{verdict}: pass rule (back-test reproducible) {c5.verdict_word(n_diff == 0)}; record "
        "since 1920 not judged"
    )
    figures = [
        fig_backtest(res, band, verdict_text, trf_label),
        fig_basis(res, band, verdict_text, trf_label),
    ]
    write_backtest_csv(res)
    f = res["finding"]
    notes = [
        f"The record reads '{verdict}' because the check 'record since 1920' is not judged (plan "
        f"C8: gauge gaps of more than {pm.MAX_GAP_Y} years; 1922 to 1925 hold no data); the plan's "
        f"pass rule, a reproducible back-test, is {c5.verdict_word(n_diff == 0)}.",
        "Two covers, each judged in one frame (owner, 1 Dec 2026): the gauge cover (triggers and "
        "every probability on the GEV of series b) and the hazard-curve cover (on the central "
        "hazard curve). The finding is their disagreement: " + f["sentence"],
        f"Record: {rec['first_year']} to {rec['last_year']} [P]; 1920, 1921 and 1926 are listed, "
        f"not used. Years below {pm.COVERAGE_MIN:.0%} coverage keep their maximum, flagged "
        f"'{pm.PARTIAL_NOTE}'; the fit without them is a sensitivity.",
        "Hourly heights understate the 6-minute peak (Sandy: see 'sandy'); not corrected.",
        "Series (b), at 2026 sea level: each maximum plus the least-squares trend of the annual "
        "mean (years with full coverage) times (2026 - year) [P]; series (a), as recorded, is "
        "shown against the same levels. The trend against NOAA's published trend is information "
        "(numbers), not a check.",
        "GEV by maximum likelihood (scipy.stats.genextreme; xi = -c). Bootstrap: resampling the "
        f"annual maxima with replacement, {pm.N_BOOT} resamples, seed {pm.SEED}, percentiles 5 "
        "and 95.",
        "Limit [P]: the four sites' loss at the 100-year depth (C5, central hazard, mid value) "
        "through the C6 impacts, unprotected case for both threshold cases: behind its wall "
        "Farragut is dry at the 100-year level. Families low and high give the range.",
        "Basis risk: a year has a loss when any site's depth is above 0 at its level (the lowest "
        "wetting level of the case), a payment when the payout is above 0. Loss-aligned variant: "
        "attachment at that level, exhaustion at the cover's own 100-year level if higher, else "
        "a step. " + f["protected_note"].capitalize() + ".",
        "The Battery's level is used as the river level at the site (the 6-minute Battery series "
        "is the model's boundary); waves, rain on the same day and the sites' actual defences are "
        "outside it.",
        "Named-storm condition [P]: only the plan's five candidates are classed "
        "(coastal/data/c8_named_storms.csv); classed extratropical years are removed, other "
        "paying years are unknown and kept.",
        "Kings Point two-gauge index: cut (plan C8 'Cut'): station 8516945's record begins in "
        "1998 (coordinator), too short for a 100-year level; nothing fetched.",
        SCOPE,
        c5.DISCLAIMER,
    ]
    doc = {
        "about": "C8: optional coastal parametric cover on The Battery's annual maximum (FR-11)",
        "disclaimer": c5.DISCLAIMER,
        "scope": SCOPE,
        "verdict": verdict,
        "verdict_text": verdict_text,
        "seed": pm.SEED,
        "table": {
            "file": str(pm.ANNUAL_CSV.relative_to(paths.ROOT)),
            "station": head.get("station"),
            "product": head.get("product"),
            "retrieved_utc": head.get("retrieved_utc"),
            "licence": head.get("licence"),
            "source": head.get("source"),
        },
        "noaa_trend": {"text": noaa_text, "mm_per_y": noaa_mm},
        "sandy": sandy,
        "nws_thresholds_m_navd88": nws_m,
        "transfer_function": trf_label,
        "hazard": {"central": band.central.name, "shift_m": band.shift_m},
        "cross_check_save_point": band.save_point,
        "kings_point": "cut (plan C8 'Cut'); record begins in 1998 (coordinator); not fetched",
        "result": res,
        "checks": [c.__dict__ for c in checks],
        "notes": notes,
    }
    write_json_atomic(OUT_JSON, doc, indent=1, sort_keys=True, default=str)
    doc = json.loads(OUT_JSON.read_text())
    write_text_atomic(REPORT, report(doc))
    params = [
        Parameter(
            "record first year",
            pm.RECORD_FIRST_YEAR,
            "P",
            "coordinator, 1 Dec 2026 (gap 1922-1925)",
        ),
        Parameter("coverage for a full year", pm.COVERAGE_MIN, "P", "coordinator, 1 Dec 2026"),
        Parameter("sea level of the index", pm.TARGET_YEAR, "P", "requirements 6 item 2"),
        Parameter(
            "attachment / exhaustion return periods, y",
            list(pm.RETURN_PERIODS),
            "S",
            "plan C8 step 3",
        ),
        Parameter("covers", list(COVERS), "P", "owner, 1 Dec 2026: two covers, each in one frame"),
        Parameter("bootstrap seed", pm.SEED, "P", "coordinator"),
        Parameter("bootstrap resamples", pm.N_BOOT, "P", "coordinator"),
        Parameter(
            "limit", "four sites' loss at the 100-year depth, unprotected", "P", "plan C8 step 3"
        ),
        Parameter("value level", VALUE_LEVEL, "P", "F6 FD4"),
        Parameter(
            "named-storm classes", "five candidates only", "P", "requirements 12.8 / plan C8 step 7"
        ),
        Parameter("transfer source", source, "I", trf_label),
    ]
    inputs = [
        Input.of(pm.ANNUAL_CSV, root=paths.ROOT, url=API),
        Input.of(pm.NAMED_STORMS_CSV, root=paths.ROOT),
        Input.of(c5.TRANSFER, root=paths.ROOT),
        Input.of(C5_JSON, root=paths.ROOT),
        Input.of(C6_CSV, root=paths.ROOT),
        Input.of(hazard.chs_path(band.save_point), root=paths.ROOT),
        Input.of(el.EXPOSURES, root=paths.ROOT),
    ]
    numbers = {
        "trend_mm_per_y": res["trend"]["slope_mm_per_y"],
        "noaa_trend_mm_per_y": noaa_mm,
        "gev_2026": res["series"]["at_2026"]["gev"],
        "gev_as_recorded": res["series"]["as_recorded"]["gev"],
        "cover_triggers": res["cover_triggers"],
        "burn_2026": {k: res["cover_backtests"][k]["burn_2026"] for k in COVERS},
        "burn_as_recorded": {k: res["cover_backtests"][k]["burn_as_recorded"] for k in COVERS},
        "limit_unprotected_usd": {
            k: v["total_usd"] for k, v in res["limit"]["unprotected"]["families"].items()
        },
        "paying_years_2026": {k: res["cover_backtests"][k]["paying_years_2026"] for k in COVERS},
        "finding": {k: v for k, v in f.items() if k != "context"},
        "gev_vs_curves": f["context"]["rows"],
        "kings_point": doc["kings_point"],
        "expected_loss_hazard_curve_vs_c6": res["expected_loss_hazard_curve_vs_c6"],
    }
    tables = {
        "levels": {
            k: {
                "levels_m": v["levels_m"],
                "bootstrap_90": v["bootstrap_90"],
                "without_top_year": v["without_top_year"]["levels_m"],
            }
            for k, v in res["series"].items()
        },
        "basis_risk": {
            k: [
                dict(zip([h.replace("\n", " ") for h in BASIS_HEADER], row, strict=True))
                for row in basis_rows(res, k)
            ]
            for k in COVERS
        },
        "candidates": res["candidates"],
        "named_storm": res["named_storm"],
    }
    Record(
        id=RECORD_ID,
        stage="C8",
        title="Optional coastal parametric cover on The Battery's annual maximum",
        inputs=inputs,
        parameters=params,
        numbers=numbers,
        tables=tables,
        checks=checks,
        figures=figures,
        notes=notes,
    ).write(paths.RECORDS)
    print(json.dumps({"verdict": verdict, "differing_lines": n_diff, "figures": figures}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
