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
PAY, NOPAY = "#f47230", "#257de0"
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
    """Rebuild the committed table from the cache when the cache is present."""
    if not HOURLY.is_dir():
        return {"cache": False, "same": None, "note": "cache absent; the committed table is used"}
    rows = pm.build_annual_table(HOURLY, YEARS)
    have = pm.read_annual_csv() if pm.ANNUAL_CSV.exists() else None
    header = table_header()
    same = have == rows and pm.header_lines(pm.ANNUAL_CSV) == header if have else False
    if not same:
        pm.write_annual_csv(rows, pm.ANNUAL_CSV, header=header)
    return {"cache": True, "same": same, "note": "" if same else "table (re)written from the cache"}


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


def compute(rows, band, source: str, losses: Losses, n_boot: int = pm.N_BOOT) -> dict[str, Any]:
    out = pm.analyse(rows, n_boot=n_boot)
    tb = out["triggers"]
    attach, exhaust = tb["attach_m"], tb["exhaust_m"]
    gev_b = pm.GevFit(**_gev_args(out["series"]["at_2026"]["gev"]))
    central = band.central
    bt = out["backtest"]["years"]
    levels = np.array([r["index_2026_m"] for r in bt])
    raw = np.array([r["max_m"] for r in bt])
    lim = limits(losses)
    unprot_limit = lim["unprotected"]["families"]
    by_case = transfers_by_case(source)
    covers: dict[str, Any] = {}
    for case in CASES:
        trs = by_case[case]
        loss_m, loss_site = pm.loss_level(trs)
        eal = c6_eal(case)
        yl = year_losses(levels, trs, losses)
        wet = pm.loss_years(levels, trs)
        for kind in ("index", "loss_aligned"):
            if kind == "index":
                a, e = attach, exhaust
            else:
                a = loss_m
                e = exhaust if exhaust > loss_m else None
            probs = pm.basis_probabilities(central, a, loss_m)
            exp_c = pm.expected_payout(central, a, e)
            exp_g = pm.expected_payout(gev_b, a, e)
            pay = np.asarray(pm.payout_fraction(levels, a, e), float)
            pay_raw = np.asarray(pm.payout_fraction(raw, a, e), float)
            counts = pm.basis_counts(levels, a, e, wet)
            fam_rows = {}
            for fam in el.FAMILIES:
                limit = unprot_limit[fam]["total_usd"]
                fam_rows[fam] = {
                    "limit_usd": limit,
                    "expected_payout_central_usd": exp_c["fraction"] * limit,
                    "expected_coastal_loss_central_usd": eal[fam],
                    "backtest_mean_payout_usd": float(np.mean(pay) * limit),
                    "backtest_mean_modelled_loss_usd": float(np.mean(yl[fam])),
                }
            covers[f"{kind}/{case}"] = {
                "cover": kind,
                "case": case,
                "case_words": CASE_WORDS[case],
                "attach_m": a,
                "exhaust_m": e,
                "structure": pm.structure(a, e),
                "attach_return_period_gev_y": gev_b.return_period(a),
                "attach_return_period_chs_central_y": central.return_period(a),
                "loss_level_m": loss_m,
                "loss_level_site": df.SITES[loss_site],
                "loss_level_return_period_chs_central_y": central.return_period(loss_m),
                "loss_level_return_period_gev_y": gev_b.return_period(loss_m),
                "central_curve": probs
                | {
                    "expected_payout_fraction": exp_c["fraction"],
                    "expected_payout_method": exp_c["method"],
                },
                "gev_2026_expected_payout_fraction": exp_g["fraction"],
                "backtest_counts": counts,
                "backtest_burn_2026": float(np.mean(pay)),
                "backtest_burn_as_recorded": float(np.mean(pay_raw)),
                "backtest_paying_years": [
                    {"year": r["year"], "time_gmt": r["max_time_gmt"], "fraction": float(p)}
                    for r, p in zip(bt, pay, strict=True)
                    if p > 0
                ],
                "backtest_loss_years": [r["year"] for r, w in zip(bt, wet, strict=True) if w],
                "families": fam_rows,
            }
    # named-storm condition on the index cover's paying years (series b and a)
    named = {}
    for key in ("paying_years_2026", "paying_years_as_recorded"):
        rows_ = []
        for p in out["backtest"][key]:
            cls = pm.storm_class(p["year"], p["time_gmt"])
            rows_.append(
                p
                | {
                    "storm": cls["name"],
                    "kind": cls["kind"],
                    "removed_by_named_storm_condition": cls["kind"] != "tropical cyclone",
                }
            )
        kept = [r for r in rows_ if not r["removed_by_named_storm_condition"]]
        n = out["record"]["years"]
        named[key] = {
            "years": rows_,
            "burn_without_condition": sum(r["payout_fraction"] for r in rows_) / n,
            "burn_with_condition": sum(r["payout_fraction"] for r in kept) / n,
        }
    cands = pm.candidate_levels(pm.record_rows(rows), out["trend"]["slope_m_per_y"])
    for c in cands:
        if c["in_record"]:
            c["payout_fraction_2026"] = pm.payout_fraction(c["index_2026_m"], attach, exhaust)
            c["payout_fraction_as_recorded"] = pm.payout_fraction(
                c["annual_max_m"], attach, exhaust
            )
    out["limit"] = lim
    out["covers"] = covers
    out["named_storm"] = named
    out["candidates"] = cands
    return out


def _gev_args(g: dict[str, Any]) -> dict[str, Any]:
    return {"c": g["scipy_c"], "loc": g["loc_m"], "scale": g["scale_m"], "n": g["n"]}


def cross_check(out: dict[str, Any], band) -> dict[str, Any]:
    """GEV levels against CHS (central = save point 13850 mean at 2026), NOAA's published GEV and
    the other committed save points, at 25 and 100 years."""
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
    bt = res["backtest"]["years"]
    tb = res["triggers"]
    years = np.array([r["year"] for r in bt])
    b = np.array([r["index_2026_m"] for r in bt])
    a = np.array([r["max_m"] for r in bt])
    pays = np.array([r["payout_fraction_2026"] > 0 for r in bt])
    partial = np.array([r["partial"] for r in bt])
    fig, ax = plt.subplots(figsize=(14, 8.2))
    fig.subplots_adjust(left=0.06, right=0.77, top=0.9, bottom=0.2)
    floor = 0.8
    colours = [PAY if p else NOPAY for p in pays]
    bars = ax.bar(years, b - floor, 0.8, bottom=floor, color=colours, edgecolor="white", lw=0.3)
    for bar, part in zip(bars, partial, strict=True):
        if part:
            bar.set_hatch("////")
            bar.set_edgecolor(INK2)
    ax.plot(years, a, "o", ms=3, color=INK, label="annual maximum as recorded", zorder=4)
    lines = [
        (tb["attach_m"], "-", PAY, "trigger: GEV 25-year level (2026 sea level)"),
        (tb["exhaust_m"], "-", "#c04a10", "exhaustion: GEV 100-year level"),
        (band.central.level(pm.ATTACH_T), ":", INK2, "CHS 13850 mean, 25-year"),
        (band.central.level(pm.EXHAUST_T), ":", INK, "CHS 13850 mean, 100-year"),
    ]
    for case in CASES:
        c = res["covers"][f"loss_aligned/{case}"]
        lines.append(
            (
                c["loss_level_m"],
                "--",
                "#00b894" if case == "unprotected" else "#7a4fbf",
                f"loss begins, {case}"
                + (" (Farragut wetting level)" if case == "unprotected" else " (wall, +14.0 ft)"),
            )
        )
    right = years[-1] + 1.5
    label_y = []
    for z, ls, col, text in sorted(lines, key=lambda x: x[0]):
        ax.axhline(z, ls=ls, color=col, lw=1.2, zorder=3)
        y = max(z, label_y[-1] + 0.13) if label_y else z
        label_y.append(y)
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
    for r, p in zip(bt, pays, strict=True):
        if p:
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
    top = max(max(z for z, *_ in lines), b.max()) + 0.35
    ax.set_ylim(floor, top)
    ax.set_ylabel("Annual maximum hourly still-water level, m NAVD88")
    ax.set_xlabel("Year (GMT calendar year)")
    ax.grid(axis="y", alpha=0.3)
    from matplotlib.patches import Patch

    handles = [
        Patch(color=PAY, label="pays (index at 2026 sea level above the trigger)"),
        Patch(color=NOPAY, label="does not pay"),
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
        f"Back-test of a parametric cover on The Battery's annual maximum, {rec['first_year']} to "
        f"{rec['last_year']} ({rec['years']} years): bars at 2026 sea level (trend "
        f"{res['trend']['slope_mm_per_y']:.2f} mm/yr [P]), dots as recorded\nPayout linear from "
        "the GEV 25-year to the 100-year level of the 2026 series; "
        f"burn {res['backtest']['burn_2026']:.4f} of the limit per year (as recorded: "
        f"{res['backtest']['burn_as_recorded']:.4f})",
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


def basis_rows(res) -> list[list[str]]:
    out = []
    for c in res["covers"].values():
        p = c["central_curve"]
        n = c["backtest_counts"]
        fams = c["families"]
        lo, hi = (fams[f] for f in RANGE_FAMILIES)
        e = "-" if c["exhaust_m"] is None else f"{c['exhaust_m']:.2f}"
        out.append(
            [
                "index\n(GEV 25 to 100 y)" if c["cover"] == "index" else "loss-aligned",
                c["case"],
                f"{c['attach_m']:.2f} / {e} ({c['structure']})",
                f"{c['attach_return_period_gev_y']:,.0f} / "
                f"{c['attach_return_period_chs_central_y']:,.1f}",
                f"{c['loss_level_m']:.2f}",
                _p(p["loss_and_no_payment"]),
                _p(p["payment_and_no_loss"]),
                _p(p["both"]),
                _p(p["neither"]),
                f"{p['expected_payout_fraction']:.4f}",
                f"{_usd(lo['expected_payout_central_usd'])} to "
                f"{_usd(hi['expected_payout_central_usd'])}",
                f"{_usd(lo['expected_coastal_loss_central_usd'])} to "
                f"{_usd(hi['expected_coastal_loss_central_usd'])}",
                f"{n['loss_and_no_payment']} / {n['payment_and_no_loss']} / {n['both']} / "
                f"{n['neither']}",
            ]
        )
    return out


BASIS_HEADER = [
    "cover",
    "case",
    "attach / exhaust\nm NAVD88",
    "attach T, y\nGEV / CHS",
    "loss begins\nm NAVD88",
    "P(loss,\nno payment)",
    "P(payment,\nno loss)",
    "P(both)",
    "P(neither)",
    "E[payout]\nshare of limit",
    "E[payout] USD\nfamily low to high",
    "E[coastal loss] USD\nfamily low to high",
    "back-test years\nmiss / false /\nboth / neither",
]


def fig_basis(res, band, verdict, trf_label) -> str:
    plt = f3_model._plt()
    fig = plt.figure(figsize=(15, 6.4))
    ax = fig.add_axes((0.01, 0.29, 0.98, 0.55))
    ax.axis("off")
    cells = [
        [x.replace(" to ", " to\n").replace("$", r"\$") if "$" in x else x for x in row]
        for row in basis_rows(res)
    ]
    widths = [
        0.11,
        0.075,
        0.095,
        0.075,
        0.065,
        0.065,
        0.065,
        0.06,
        0.06,
        0.065,
        0.085,
        0.085,
        0.095,
    ]
    table = ax.table(
        cellText=cells,
        colLabels=BASIS_HEADER,
        colWidths=widths,
        cellLoc="center",
        bbox=(0, 0, 1, 1),
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    for (r, _), cell in table.get_celld().items():
        if r == 0:
            cell.set_text_props(weight="bold", fontsize=7.5)
            cell.set_facecolor("#eeeeee")
    lim = res["limit"]["unprotected"]["families"]
    lo, hi = (lim[f]["total_usd"] for f in RANGE_FAMILIES)
    rec = res["record"]
    title = textwrap.wrap(
        "Basis risk of the cover against the modelled coastal loss of the four substations: annual "
        f"probabilities under the central hazard curve (CHS {band.save_point} mean, 2026 sea "
        "level) "
        f"and counts over the back-test years ({rec['first_year']} to {rec['last_year']}, levels "
        "at "
        "2026 sea level through the transfer function)",
        150,
    )
    title += textwrap.wrap(
        "Limit [P]: the four sites' loss at the 100-year depth, unprotected case, central hazard, "
        f"mid value: {_usd(lo)} (family low) to {_usd(hi)} (family high). Miss: loss and no "
        "payment; false: payment and no loss.",
        150,
    )
    fig.suptitle("\n".join(title).replace("$", r"\$"), fontsize=10, y=0.985)
    notes = textwrap.wrap(
        "In the model the loss is a function of the river level, so basis risk here is a "
        "difference of thresholds. The Battery's level is used as the river level at the site "
        "(the 6-minute Battery series is the model's boundary); waves, rain on the same day and "
        "the sites' actual defences are outside it. Loss-aligned: attachment where modelled loss "
        "begins, exhaustion at the GEV 100-year level if higher, else a step. Attachment return "
        f"periods far beyond the {rec['years']}-year record rest on the GEV's extrapolation and "
        "cannot be trusted. Expected payout and loss in USD per year.",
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
    cols = (
        "year",
        "max_m",
        "max_time_gmt",
        "coverage",
        "partial",
        "index_2026_m",
        "payout_fraction_2026",
        "payout_fraction_as_recorded",
    )
    buffer = io.StringIO()
    w = csv.writer(buffer, lineterminator="\n")
    w.writerow(cols)
    for r in res["backtest"]["years"]:
        w.writerow([r[c] if not isinstance(r[c], float) else f"{r[c]:.6g}" for c in cols])
    write_text_atomic(OUT_CSV, buffer.getvalue())


def report(doc: dict[str, Any]) -> str:
    """The report, every number read from ``doc`` (parametric.json)."""
    r = doc["result"]
    rec, tr, tb = r["record"], r["trend"], r["triggers"]
    s_a, s_b = r["series"]["as_recorded"], r["series"]["at_2026"]
    x = doc["cross_check"]
    lim = r["limit"]["unprotected"]["families"]
    lines = [
        "# C8. Optional coastal parametric cover (The Battery annual maximum)",
        "",
        f"Generated by `python -m flood_lab.checks.c8_parametric` from `site/flood/data/coastal/"
        f"parametric.json` (every number below is read from it) · record "
        f"`site/flood/tests/records/c8.json` · figures `docs/flood/figures/c8/` · verdict: "
        f"**{doc['verdict']}**.",
        "",
        doc["disclaimer"],
        "",
        f"{SCOPE} Tags: [S] source, [I] computed here, [P] placeholder or choice; numbers are [I] "
        "unless tagged.",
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
        "hourly "
        f"against {doc['sandy']['six_minute_m']:.3f} m at 6 minutes (C2 record). Not corrected.",
        "",
        "## Sea level",
        "",
        f"- Trend of the annual mean level ({tr['years_used']} years with full coverage, "
        f"{tr['first_year']} to {tr['last_year']}): {tr['slope_mm_per_y']:.2f} mm/yr; NOAA's "
        f"published trend {doc['noaa_trend']['text']} = {doc['noaa_trend']['mm_per_y']:.2f} mm/yr.",
        "- Series (a) as recorded; series (b) each maximum moved along the trend to 2026 [P]. The "
        "triggers use (b), the sea level of C1 to C6.",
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
            f"{wt['100']:.2f} "
            f"| {wp['25']:.2f} / {wp['100']:.2f} |"
        )
    lines += [
        "",
        "## Cross-check (all at 2026 sea level)",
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
        "## Cover and back-test",
        "",
        f"- Trigger {tb['attach_m']:.3f} m, exhaustion {tb['exhaust_m']:.3f} m NAVD88 (series b, "
        "GEV 25- and 100-year levels); payout linear between them.",
        "- Limit [P]: the four sites' loss at the 100-year depth on the central curve, "
        "unprotected "
        f"case, mid value: {_usd(lim['low']['total_usd'])} (family low) to "
        f"{_usd(lim['high']['total_usd'])} (family high); all families: "
        + ", ".join(f"{k} {_usd(v['total_usd'])}" for k, v in lim.items())
        + ". Protected case: "
        + ", ".join(
            f"{k} {_usd(v['total_usd'])}" for k, v in r["limit"]["protected"]["families"].items()
        )
        + " (Farragut dry behind its wall at the 100-year level), so the unprotected case sets the "
        "limit.",
        f"- Burn (mean payout share per year): series b {r['backtest']['burn_2026']:.4f}; series a "
        f"against the same trigger {r['backtest']['burn_as_recorded']:.4f}.",
        "",
        "| Year | Time of maximum (GMT) | Index (b) m | Share paid (b) | As recorded m | Share "
        "paid (a) | Storm class [P] |",
        "|---|---|---|---|---|---|---|",
    ]
    by = {y["year"]: y for y in r["backtest"]["years"]}
    named = {y["year"]: y for y in r["named_storm"]["paying_years_2026"]["years"]}
    paying = sorted(
        {p["year"] for p in r["backtest"]["paying_years_2026"]}
        | {p["year"] for p in r["backtest"]["paying_years_as_recorded"]}
    )
    for yv in paying:
        y = by[yv]
        cls = named.get(yv, {}).get("kind", pm.storm_class(yv, y["max_time_gmt"])["kind"])
        lines.append(
            f"| {yv} | {y['max_time_gmt']} | {y['index_2026_m']:.3f} | "
            f"{y['payout_fraction_2026']:.3f} "
            f"| {y['max_m']:.3f} | {y['payout_fraction_as_recorded']:.3f} | {cls} |"
        )
    lines += ["", "Candidates of the plan (levels from the table):", ""]
    lines += [
        "| Storm | Annual maximum m (time GMT) | In the storm's month | Index (b) m | Pays (b) | "
        "Pays (a) |",
        "|---|---|---|---|---|---|",
    ]
    for c in r["candidates"]:
        lines.append(
            f"| {c['name']} ({c['year']}) | {c['annual_max_m']:.3f} ({c['annual_max_time_gmt']}) | "
            f"{'yes' if c['annual_max_in_storm_month'] else 'no'} | {c['index_2026_m']:.3f} | "
            f"{c['payout_fraction_2026']:.3f} | {c['payout_fraction_as_recorded']:.3f} |"
        )
    ns = r["named_storm"]["paying_years_2026"]
    removed = [y for y in ns["years"] if y["removed_by_named_storm_condition"]]
    lines += [
        "",
        f"Named-storm condition [P]: removes {len(removed)} of {len(ns['years'])} paying years of "
        "series b ("
        + (
            ", ".join(
                f"{y['year']} "
                f"({y['kind']}{'; counted as removed' if y['kind'] == 'not classed' else ''})"
                for y in removed
            )
            or "none"
        )
        + f"); burn {ns['burn_without_condition']:.4f} without it, "
        f"{ns['burn_with_condition']:.4f} with it.",
        "",
        "NWS flood thresholds at The Battery (requirements §12.8; context only): "
        + ", ".join(
            f"{k} {v:.2f} m"
            for k, v in sorted(doc["nws_thresholds_m_navd88"].items(), key=lambda kv: kv[1])
        )
        + " NAVD88.",
        "",
        "## Basis risk",
        "",
        "In the model the loss is a function of the river level, so basis risk is a difference of "
        "thresholds. The Battery's level is used as the river level at the site (the 6-minute "
        "Battery series is the model's boundary); waves, rain on the same day and the sites' "
        "actual defences are outside it.",
        "",
        "| Cover | Case | Attach / exhaust m | Attach T: GEV / CHS y | Loss begins m | P(loss, no "
        "pay) | P(pay, no loss) | P(both) | P(neither) | E[payout] share, CHS | E[payout] share, "
        "GEV (b) | Back-test miss / false / both / neither |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row, c in zip(basis_rows(r), r["covers"].values(), strict=True):
        cells = [x.replace("\n", " ") for i, x in enumerate(row) if i not in (10, 11)]
        cells.insert(10, f"{c['gev_2026_expected_payout_fraction']:.4f}")
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "Expected payout against expected coastal loss (central curve, mid value; USD per year):",
        "",
    ]
    lines += [
        "| Cover | Case | Family | Limit | E[payout] | E[coastal loss] (C6) | Back-test mean "
        "payout | Back-test mean modelled loss |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for c in r["covers"].values():
        for fam in RANGE_FAMILIES:
            f = c["families"][fam]
            lines.append(
                f"| {c['cover']} | {c['case']} | {fam} | {_usd(f['limit_usd'])} | "
                f"{_usd(f['expected_payout_central_usd'])} | "
                f"{_usd(f['expected_coastal_loss_central_usd'])} | "
                f"{_usd(f['backtest_mean_payout_usd'])} | "
                f"{_usd(f['backtest_mean_modelled_loss_usd'])} |"
            )
    lines += ["", "## Checks", ""]
    for ch in doc["checks"]:
        v = c5.verdict_word(ch["passed"])
        lines.append(f"- **{ch['name']}**: {v}. {ch['note']}")
    lines += ["", "## Notes", ""] + [f"- {n}" for n in doc["notes"]]
    return "\n".join(lines) + "\n"


# --- main ----------------------------------------------------------------------------------------


def main() -> int:
    table = refresh_table()
    rows = pm.read_annual_csv()
    head = header_dict()
    band = hazard.hazard_band()
    source, trf_label = df.choose_source(c5.TRANSFER)
    losses = Losses()
    res = compute(rows, band, source, losses)
    again = compute(pm.read_annual_csv(), hazard.hazard_band(), source, Losses())
    dump = json.dumps(res, sort_keys=True, default=str)
    same = dump == json.dumps(again, sort_keys=True, default=str)
    xc = cross_check(res, band)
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
    wet_diff = {}
    for case in CASES:
        for site, t in trs[case].items():
            mine = t.wetting_level()
            theirs = c5_wet.get((site, case if site in df.DESIGN_LEVELS else "unprotected"))
            if mine is not None or theirs is not None:
                wet_diff[f"{df.SITES[site]} {case}"] = (
                    None if mine is None or theirs is None else abs(mine - theirs)
                )
    sums = {
        k: sum(
            c["central_curve"][x]
            for x in ("loss_and_no_payment", "payment_and_no_loss", "both", "neither")
        )
        for k, c in res["covers"].items()
    }
    rec = res["record"]
    long_gaps = [g for g in rec["gaps"] if g["years"] > pm.MAX_GAP_Y]
    inside = [g for g in rec["gaps"] if g["last"] >= rec["first_year"]]
    sb = res["series"]["at_2026"]
    cross = {r["curve"]: r for r in xc["rows"] if r["curve"].endswith("(central)")}
    cross_vals = {
        f"{r['return_period_y']:g} y": r["gev_at_2026_minus_curve_m"]
        for r in xc["rows"]
        if r["curve"].endswith("(central)")
    }
    del cross
    prot = res["covers"]["loss_aligned/protected"]
    checks = [
        Check(
            "The back-test is reproducible (plan C8 pass rule)",
            "the whole computation (table read, trend, fits, bootstrap, back-test, basis risk) run "
            "twice gives identical JSON",
            same,
            len(dump),
            "identical",
            note="two runs in one process, same seed; compared as sorted JSON text",
        ),
        Check(
            "Record since 1920 (plan C8 step 1)",
            f"gauge gaps of more than {pm.MAX_GAP_Y} years: not judged (plan)",
            None,
            [f"{g['first']}-{g['last']}" for g in long_gaps],
            f"no gap > {pm.MAX_GAP_Y} years",
            note=f"1922 to 1925 hold no data; the fit and the back-test use {rec['first_year']} to "
            f"{rec['last_year']} [P]; earlier years are listed, not used",
        ),
        Check(
            "No gauge gap inside the years used",
            f"no year without data from {rec['first_year']} on",
            not inside,
            len(inside),
            0,
            note=f"{len(rec['partial_years'])} years below {pm.COVERAGE_MIN:.0%} coverage kept "
            "and flagged",
        ),
        Check(
            "Committed annual table matches the NOAA cache",
            "the table rebuilt from the cached year files equals the committed one",
            table["same"] if table["cache"] else None,
            table["note"] or "same",
            "identical",
            note="not judged without the cache" if not table["cache"] else "",
        ),
        Check(
            "Sea-level trend against NOAA's published trend",
            "reported, no threshold",
            None,
            {"here_mm_per_y": res["trend"]["slope_mm_per_y"], "noaa_mm_per_y": noaa_mm},
            None,
            note=f"NOAA: {noaa_text}; here: annual means of full years, "
            f"{res['trend']['first_year']} to {res['trend']['last_year']}",
        ),
        Check(
            "GEV (2026 series) against the CHS central curve (plan C8 step 2)",
            "difference reported; the plan expects the gauge-only fit low in the tail",
            None,
            cross_vals,
            None,
            note=f"GEV minus CHS {band.save_point} mean at 2026, m; {band.save_point} is at the "
            "site, not at The Battery",
        ),
        Check(
            "Loss levels agree with C5",
            f"wetting levels from the transfer functions within {LEVEL_TOL_M} m of the C5 output",
            all(v is not None and v <= LEVEL_TOL_M for v in wet_diff.values()),
            wet_diff,
            LEVEL_TOL_M,
        ),
        Check(
            "Basis-risk probabilities sum to 1",
            "loss only + payment only + both + neither = 1 for every cover and case",
            all(abs(v - 1.0) < 1e-12 for v in sums.values()),
            sums,
            "1 within 1e-12",
        ),
        Check(
            "Loss-aligned protected attachment within the record",
            "reported, no threshold",
            None,
            {
                "gev_y": prot["attach_return_period_gev_y"],
                "chs_central_y": prot["attach_return_period_chs_central_y"],
                "record_years": rec["years"],
            },
            None,
            note="the GEV return period of the wall crest lies far beyond the record: the gauge "
            "fit cannot be trusted there",
        ),
        Check(
            "Kings Point two-gauge index (plan C8 step 8)",
            "cut (the plan's own cut line)",
            None,
            "cut",
            None,
            note="station 8516945's record begins in 1998 (coordinator), too short for a "
            "100-year level; not fetched",
        ),
    ]
    verdict = c5.verdict_word(Record(id="x", stage="C8", title="", checks=checks).passed)
    verdict_text = (
        f"{verdict} (pass rule, back-test reproducible: {c5.verdict_word(same)}; record since "
        "1920: not judged)"
    )
    figures = [
        fig_backtest(res, band, verdict_text, trf_label),
        fig_basis(res, band, verdict_text, trf_label),
    ]
    write_backtest_csv(res)
    notes = [
        f"Record: {rec['first_year']} to {rec['last_year']} [P]; 1922 to 1925 hold no data and "
        "1926 "
        "about a ninth of its hours; 1920, 1921 and 1926 are listed, not used.",
        f"Years below {pm.COVERAGE_MIN:.0%} coverage keep their maximum, flagged "
        f"'{pm.PARTIAL_NOTE}'; "
        "the fit without them is given as a sensitivity.",
        "Hourly heights understate the 6-minute peak (Sandy: hourly against 6-minute in 'sandy'); "
        "not corrected.",
        "Series (b), at 2026 sea level, is the headline: each maximum plus the least-squares "
        "trend of "
        "the annual mean (years with full coverage) times (2026 - year) [P]. Series (a), as "
        "recorded, "
        "is the plan's literal reading, shown beside it against the same trigger levels.",
        "GEV by maximum likelihood (scipy.stats.genextreme; xi = -c). Bootstrap: resampling the "
        f"annual maxima with replacement, {pm.N_BOOT} resamples, seed {pm.SEED}, percentiles 5 "
        "and 95.",
        "Limit [P]: the four sites' loss at the 100-year depth (C5, central hazard, mid value) "
        "through "
        "the C6 impacts; the unprotected case, because Farragut behind its wall is dry at the "
        "100-year "
        "level and the protected case gives a limit of 0. Families low and high give the range.",
        "Basis risk: a year has a loss when any site's depth is above 0 at its level (the lowest "
        "wetting level of the case), a payment when the payout is above 0. Annual probabilities "
        "under "
        "the central hazard curve by its log-linear interpolation, as C5 reads it; counts over the "
        "back-test years at 2026 sea level through the transfer function.",
        "The Battery's level is used as the river level at the site (the 6-minute Battery series "
        "is "
        "the model's boundary); waves, rain on the same day and the sites' actual defences are "
        "outside it.",
        "Named-storm condition [P]: only the plan's five candidates are classed "
        "(coastal/data/c8_named_storms.csv); any other paying year is 'not classed' and counted "
        "as removed.",
        "Kings Point two-gauge index: cut (plan C8 'Cut'); its record begins in 1998.",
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
        "cross_check": xc,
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
        Parameter(
            "sea level of the index", pm.TARGET_YEAR, "P", "requirements 6 item 2; coordinator"
        ),
        Parameter(
            "attachment / exhaustion return periods, y",
            list(pm.RETURN_PERIODS),
            "S",
            "plan C8 step 3",
        ),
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
        "gev_2026": sb["gev"],
        "gev_as_recorded": res["series"]["as_recorded"]["gev"],
        "triggers": res["triggers"],
        "burn_2026": res["backtest"]["burn_2026"],
        "burn_as_recorded": res["backtest"]["burn_as_recorded"],
        "limit_unprotected_usd": {
            f: res["limit"]["unprotected"]["families"][f]["total_usd"] for f in el.FAMILIES
        },
        "paying_years_2026": res["backtest"]["paying_years_2026"],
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
        "cross_check": xc["rows"],
        "basis_risk": [
            dict(zip([h.replace("\n", " ") for h in BASIS_HEADER], row, strict=True))
            for row in basis_rows(res)
        ],
        "candidates": res["candidates"],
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
    print(json.dumps({"verdict": verdict, "reproducible": same, "figures": figures}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
