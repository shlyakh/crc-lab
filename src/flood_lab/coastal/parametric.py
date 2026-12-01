"""C8: an optional parametric cover on The Battery's annual-maximum still-water level (FR-11).

Pure numpy and scipy; no CRC imports (the loss side is read by ``checks/c8_parametric.py``).

* **Annual table.** From NOAA CO-OPS station 8518750 (The Battery), product ``hourly_height``
  (verified hourly heights), datum NAVD88, metric, GMT: per calendar year the valid hours, the
  coverage (valid hours over the hours of the calendar year), the annual maximum and its time, and
  the annual mean level. Committed as ``data/battery_annual_8518750.csv``; ``build_annual_table``
  rebuilds it from the git-ignored cache. A year below ``COVERAGE_MIN`` keeps its maximum and is
  flagged "maximum may be missed".
* **Record.** The plan asks for the record since 1920; 1922 to 1925 hold no data (a gap of more than
  ``MAX_GAP_Y`` years, which the plan lists under "Not judged"), and 1926 holds about a ninth of its
  hours. The fit and the back-test use ``RECORD_FIRST_YEAR`` onwards [P]; earlier years are listed.
* **Hourly against 6-minute.** Hourly heights understate the 6-minute peak; not corrected.
* **Two series.** (a) as recorded; (b) at 2026 sea level: each maximum plus the least-squares trend
  of the annual mean level (years at or above ``COVERAGE_MIN``) times (2026 - year) [P]. The
  triggers use (b), the sea level of the C1 to C6 hazard curves and losses.
* **GEV.** ``scipy.stats.genextreme`` by maximum likelihood. scipy's shape is ``c = -xi`` (xi > 0 a
  heavy upper tail). Levels at return period T: ``isf(1 / T)``. Bootstrap: resampling the annual
  maxima with replacement, ``numpy.random.default_rng(SEED)``, percentiles 5 and 95.
* **Payout.** 0 at or below the attachment, linear to 1 at the exhaustion, 1 above; with no
  exhaustion above the attachment, a step (1 at or above the attachment).
* **Basis risk.** In the model the year's loss is a function of the river level, so a year has a
  loss when its annual maximum is at or above the loss level (the lowest wetting level of the
  sites' transfer functions) and a payment when the payout is above 0: four outcomes, whose
  probabilities under a hazard curve follow from its exceedance at the two levels.
"""

from __future__ import annotations

import calendar
import csv
import io
import json
import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats

from lab_common.io import write_text_atomic

DATA = Path(__file__).resolve().parent / "data"
ANNUAL_CSV = DATA / "battery_annual_8518750.csv"
NAMED_STORMS_CSV = DATA / "c8_named_storms.csv"
STATION = "8518750"
#: a year with less than this share of its hours keeps its maximum, flagged "maximum may be missed"
COVERAGE_MIN = 0.9
#: the plan's "Not judged" rule: gauge gaps of more than 2 years
MAX_GAP_Y = 2
#: first year of the fit and the back-test [P]: the first year after the 1922-1925 gap with most
#: of its hours (coordinator, 1 Dec 2026)
RECORD_FIRST_YEAR = 1927
#: sea level of the hazard curves and losses of C1 to C6 (requirements section 6 item 2)
TARGET_YEAR = 2026
#: bootstrap seed and size
SEED = 20261201
N_BOOT = 2000
#: the cover's return periods: attachment and exhaustion (plan C8 step 3)
ATTACH_T = 25.0
EXHAUST_T = 100.0
RETURN_PERIODS = (ATTACH_T, EXHAUST_T)
PARTIAL_NOTE = "maximum may be missed"
UNKNOWN = "unknown (not classed)"
EXTRATROPICAL = "extratropical"
COLUMNS = (
    "year",
    "hours_in_year",
    "valid_hours",
    "coverage",
    "max_m",
    "max_time_gmt",
    "mean_m",
)


# --- the annual table ----------------------------------------------------------------------------


@dataclass(frozen=True)
class AnnualRow:
    year: int
    hours_in_year: int
    valid_hours: int
    coverage: float
    max_m: float | None
    max_time_gmt: str
    mean_m: float | None

    @property
    def partial(self) -> bool:
        return self.coverage < COVERAGE_MIN


def hours_in(year: int) -> int:
    return 24 * (366 if calendar.isleap(year) else 365)


def year_summary(path: Path, year: int) -> AnnualRow:
    """One year's row from a CO-OPS ``hourly_height`` file; an error file gives an empty row.
    On a tie the first hour with the maximum is kept."""
    doc = json.loads(Path(path).read_text())
    rows = doc.get("data") or []
    stamp = f"{year:04d}-"
    times, values = [], []
    for r in rows:
        if r.get("v", "") == "" or not str(r.get("t", "")).startswith(stamp):
            continue
        times.append(r["t"])
        values.append(float(r["v"]))
    total = hours_in(year)
    if not values:
        return AnnualRow(year, total, 0, 0.0, None, "", None)
    v = np.array(values)
    k = int(np.argmax(v))
    return AnnualRow(
        year=year,
        hours_in_year=total,
        valid_hours=len(values),
        coverage=round(len(values) / total, 4),
        max_m=float(v[k]),
        max_time_gmt=times[k],
        mean_m=round(float(v.mean()), 4),
    )


def build_annual_table(cache_dir: Path, years: Iterable[int]) -> list[AnnualRow]:
    """The table from the cached year files ``<cache_dir>/<year>.json``."""
    out = []
    for y in years:
        path = Path(cache_dir) / f"{y}.json"
        if not path.exists():
            raise FileNotFoundError(f"year file missing from the cache: {path}")
        out.append(year_summary(path, y))
    return out


def _cell(v: Any) -> str:
    return "" if v is None else repr(v) if isinstance(v, float) else str(v)


def write_annual_csv(rows: Sequence[AnnualRow], path: Path = ANNUAL_CSV, *, header=()) -> None:
    """Atomic write; ``header`` lines are written first as ``# ...`` comments."""
    buffer = io.StringIO()
    for line in header:
        buffer.write(f"# {line}\n")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for r in rows:
        writer.writerow([_cell(getattr(r, c)) for c in COLUMNS])
    write_text_atomic(Path(path), buffer.getvalue())


def read_annual_csv(path: Path = ANNUAL_CSV) -> list[AnnualRow]:
    lines = [x for x in Path(path).read_text().splitlines() if not x.startswith("#")]
    out = []
    for r in csv.DictReader(lines):
        out.append(
            AnnualRow(
                year=int(r["year"]),
                hours_in_year=int(r["hours_in_year"]),
                valid_hours=int(r["valid_hours"]),
                coverage=float(r["coverage"]),
                max_m=float(r["max_m"]) if r["max_m"] else None,
                max_time_gmt=r["max_time_gmt"],
                mean_m=float(r["mean_m"]) if r["mean_m"] else None,
            )
        )
    return out


def header_lines(path: Path) -> list[str]:
    return [x[2:] for x in Path(path).read_text().splitlines() if x.startswith("# ")]


def gaps(rows: Sequence[AnnualRow]) -> list[dict[str, int]]:
    """Runs of consecutive years without a valid hour."""
    out: list[dict[str, int]] = []
    for r in rows:
        if r.valid_hours:
            continue
        if out and out[-1]["last"] == r.year - 1:
            out[-1]["last"] = r.year
            out[-1]["years"] += 1
        else:
            out.append({"first": r.year, "last": r.year, "years": 1})
    return out


def record_rows(rows: Sequence[AnnualRow], first_year: int = RECORD_FIRST_YEAR) -> list[AnnualRow]:
    """The years of the fit and the back-test; refuses a year without data inside them."""
    rec = [r for r in rows if r.year >= first_year]
    empty = [r.year for r in rec if r.max_m is None]
    if empty:
        raise ValueError(f"years without data inside the record: {empty}")
    return rec


# --- sea level -----------------------------------------------------------------------------------


def trend(years, means) -> tuple[float, float]:
    """Least-squares line through the annual means: slope (m per year) and intercept."""
    slope, intercept = np.polyfit(np.asarray(years, float), np.asarray(means, float), 1)
    return float(slope), float(intercept)


def sea_level_trend(rec: Sequence[AnnualRow]) -> dict[str, Any]:
    used = [r for r in rec if not r.partial]
    slope, intercept = trend([r.year for r in used], [r.mean_m for r in used])
    return {
        "slope_m_per_y": slope,
        "slope_mm_per_y": slope * 1000.0,
        "intercept_m": intercept,
        "years_used": len(used),
        "first_year": used[0].year,
        "last_year": used[-1].year,
        "rule": "least squares through annual mean levels of years with coverage >= "
        f"{COVERAGE_MIN}",
    }


def at_sea_level(years, maxima, slope_m_per_y: float, target_year: int = TARGET_YEAR) -> np.ndarray:
    """Each maximum moved along the trend from its year to ``target_year``."""
    y = np.asarray(years, float)
    return np.asarray(maxima, float) + slope_m_per_y * (target_year - y)


# --- GEV -----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class GevFit:
    c: float  # scipy's shape; xi = -c
    loc: float
    scale: float
    n: int

    @property
    def xi(self) -> float:
        return -self.c

    def level(self, t):
        out = stats.genextreme.isf(1.0 / np.asarray(t, float), self.c, self.loc, self.scale)
        return float(out) if np.ndim(out) == 0 else out

    def exceedance(self, z):
        out = stats.genextreme.sf(np.asarray(z, float), self.c, self.loc, self.scale)
        return float(out) if np.ndim(out) == 0 else out

    def return_period(self, z):
        out = 1.0 / np.asarray(self.exceedance(z), float)
        return float(out) if np.ndim(out) == 0 else out

    def describe(self) -> dict[str, Any]:
        return {
            "scipy_c": self.c,
            "xi": self.xi,
            "loc_m": self.loc,
            "scale_m": self.scale,
            "n": self.n,
        }


def _nll(x: np.ndarray, p: tuple[float, float, float]) -> float:
    return float(stats.genextreme.nnlf(p, x))


def fit_gev(x, *, starts: Sequence[float] = (0.1, -0.1)) -> GevFit:
    """Maximum likelihood; scipy's default start, then one start per shape in ``starts``, keeping
    the fit with the lowest negative log-likelihood."""
    x = np.asarray(x, float)
    best = stats.genextreme.fit(x)
    for c0 in starts:
        cand = stats.genextreme.fit(x, c0, loc=float(np.mean(x)), scale=float(np.std(x)))
        if _nll(x, cand) < _nll(x, best) - 1e-12:
            best = cand
    c, loc, scale = (float(v) for v in best)
    return GevFit(c, loc, scale, int(x.size))


def bootstrap_levels(
    x, return_periods: Sequence[float] = RETURN_PERIODS, *, n: int = N_BOOT, seed: int = SEED
) -> dict[float, dict[str, float]]:
    """Percentiles 5, 50 and 95 of the levels over ``n`` resamples (with replacement)."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    levels = np.empty((n, len(return_periods)))
    for i in range(n):
        sample = rng.choice(x, size=x.size, replace=True)
        fit = fit_gev(sample, starts=())
        levels[i] = [fit.level(t) for t in return_periods]
    out = {}
    for j, t in enumerate(return_periods):
        p05, p50, p95 = np.percentile(levels[:, j], [5, 50, 95])
        out[float(t)] = {"p05": float(p05), "p50": float(p50), "p95": float(p95), "n": n}
    return out


# --- payout --------------------------------------------------------------------------------------


def payout_fraction(level, attach: float, exhaust: float | None):
    """Share of the limit paid: linear from ``attach`` (0) to ``exhaust`` (1); a step at
    ``attach`` when ``exhaust`` is None or not above it."""
    z = np.asarray(level, float)
    if exhaust is None or exhaust <= attach:
        out = np.where(z >= attach, 1.0, 0.0)
    else:
        out = np.clip((z - attach) / (exhaust - attach), 0.0, 1.0)
    return float(out) if out.ndim == 0 else out


def structure(attach: float, exhaust: float | None) -> str:
    return "step" if exhaust is None or exhaust <= attach else "linear"


# --- named storms (plan C8 step 7) ---------------------------------------------------------------


def candidates(path: Path = NAMED_STORMS_CSV) -> list[dict[str, Any]]:
    """The plan's five candidate storms with their class [P]."""
    lines = [x for x in Path(path).read_text().splitlines() if not x.startswith("#")]
    out = []
    for r in csv.DictReader(lines):
        out.append(
            {
                "year": int(r["year"]),
                "month": int(r["month"]),
                "name": r["name"],
                "kind": r["kind"],
                "source": r["source"],
                "tag": r["tag"],
            }
        )
    return out


def candidate_levels(
    rec: Sequence[AnnualRow], slope_m_per_y: float, target_year: int = TARGET_YEAR
) -> list[dict[str, Any]]:
    """Each candidate's year from the table: its annual maximum, the time of it, whether that falls
    in the storm's month, and the level at ``target_year`` sea level."""
    by_year = {r.year: r for r in rec}
    out = []
    for c in candidates():
        r = by_year.get(c["year"])
        if r is None:
            out.append({**c, "in_record": False})
            continue
        month = int(r.max_time_gmt[5:7])
        out.append(
            {
                **c,
                "in_record": True,
                "annual_max_m": r.max_m,
                "annual_max_time_gmt": r.max_time_gmt,
                "annual_max_in_storm_month": month == c["month"],
                "partial": r.partial,
                "index_2026_m": float(
                    at_sea_level([r.year], [r.max_m], slope_m_per_y, target_year)[0]
                ),
            }
        )
    return out


def storm_class(year: int, time_gmt: str) -> dict[str, Any]:
    """The candidate table's class of the annual maximum at ``time_gmt``; unknown if none."""
    for c in candidates():
        if c["year"] == year and int(time_gmt[5:7]) == c["month"]:
            return {"name": c["name"], "kind": c["kind"]}
    return {"name": "", "kind": UNKNOWN}


def named_storm_effect(paying: Sequence[dict[str, Any]], n_years: int) -> dict[str, Any]:
    """The paying years under a named-storm condition: a year whose maximum is a classed
    extratropical storm is removed; a year outside the candidate table is unknown, kept in the
    burn and listed. Burns are mean payout shares over ``n_years``."""
    out = []
    for p in paying:
        cls = storm_class(p["year"], p["time_gmt"])
        out.append(p | {"storm": cls["name"], "kind": cls["kind"]})
    removed = [r for r in out if r["kind"] == EXTRATROPICAL]
    kept = [r for r in out if r["kind"] != EXTRATROPICAL]
    return {
        "years": out,
        "removed_years": [r["year"] for r in removed],
        "unknown_years": [r["year"] for r in out if r["kind"] == UNKNOWN],
        "burn_without_condition": sum(r["payout_fraction"] for r in out) / n_years,
        "burn_with_condition": sum(r["payout_fraction"] for r in kept) / n_years,
        "rule": "classed extratropical years removed; unknown (not classed) years kept and listed",
    }


# --- analysis ------------------------------------------------------------------------------------


def _levels(fit: GevFit) -> dict[str, float]:
    return {f"{t:g}": fit.level(t) for t in RETURN_PERIODS}


def _series(years, x, n_boot: int, seed: int) -> dict[str, Any]:
    fit = fit_gev(x)
    boot = bootstrap_levels(x, RETURN_PERIODS, n=n_boot, seed=seed)
    return {
        "gev": fit.describe(),
        "levels_m": _levels(fit),
        "bootstrap_90": {f"{t:g}": v for t, v in boot.items()},
        "max_m": float(np.max(x)),
        "max_year": int(np.asarray(years)[int(np.argmax(x))]),
    }


def _sensitivity(years, x, keep, why: str) -> dict[str, Any]:
    fit = fit_gev(np.asarray(x)[keep])
    return {
        "dropped": [int(y) for y in np.asarray(years)[~keep]],
        "why": why,
        "gev": fit.describe(),
        "levels_m": _levels(fit),
    }


def analyse(
    rows: Sequence[AnnualRow],
    *,
    n_boot: int = N_BOOT,
    first_year: int = RECORD_FIRST_YEAR,
    seed: int = SEED,
    target_year: int = TARGET_YEAR,
) -> dict[str, Any]:
    """Record, trend, both series' fits with intervals and sensitivities, the triggers (series b)
    and the back-test of every record year. Deterministic for fixed inputs."""
    rec = record_rows(rows, first_year)
    years = np.array([r.year for r in rec])
    raw = np.array([r.max_m for r in rec], float)
    partial = np.array([r.partial for r in rec])
    tr = sea_level_trend(rec)
    adj = at_sea_level(years, raw, tr["slope_m_per_y"], target_year)
    series = {}
    for key, x in (("as_recorded", raw), (f"at_{target_year}", adj)):
        s = _series(years, x, n_boot, seed)
        top = years == s["max_year"]
        s["without_top_year"] = _sensitivity(years, x, ~top, "the record's highest year")
        s["without_partial_years"] = _sensitivity(
            years, x, ~partial, f"coverage below {COVERAGE_MIN}: {PARTIAL_NOTE}"
        )
        series[key] = s
    head = series[f"at_{target_year}"]
    attach, exhaust = (head["levels_m"][f"{t:g}"] for t in RETURN_PERIODS)
    pay_b = payout_fraction(adj, attach, exhaust)
    pay_a = payout_fraction(raw, attach, exhaust)
    bt_rows = []
    for i, r in enumerate(rec):
        bt_rows.append(
            {
                "year": r.year,
                "max_m": r.max_m,
                "max_time_gmt": r.max_time_gmt,
                "coverage": r.coverage,
                "partial": r.partial,
                "index_2026_m": float(adj[i]),
                "payout_fraction_2026": float(pay_b[i]),
                "payout_fraction_as_recorded": float(pay_a[i]),
            }
        )

    listed = [asdict(r) | {"partial": r.partial} for r in rows if r.year < first_year]
    return {
        "record": {
            "first_year": int(years[0]),
            "last_year": int(years[-1]),
            "years": int(years.size),
            "partial_years": [int(y) for y in years[partial]],
            "gaps": gaps(rows),
            "listed_not_used": listed,
            "coverage_min": COVERAGE_MIN,
        },
        "trend": tr,
        "series": series,
        "triggers": {
            "series": f"at_{target_year}",
            "attach_m": attach,
            "exhaust_m": exhaust,
            "attach_return_period_y": ATTACH_T,
            "exhaust_return_period_y": EXHAUST_T,
            "structure": structure(attach, exhaust),
        },
        "backtest": {"years": bt_rows}
        | {k: v for k, v in backtest_cover(bt_rows, attach, exhaust).items() if k != "years"},
    }


def backtest_cover(years: Sequence[dict[str, Any]], attach: float, exhaust: float | None):
    """One cover over the back-test years (rows with year, max_m, max_time_gmt, index_2026_m,
    partial): payout shares on the 2026 series (b) and, against the same levels, as recorded (a)."""
    b = np.array([r["index_2026_m"] for r in years], float)
    a = np.array([r["max_m"] for r in years], float)
    pay_b = np.asarray(payout_fraction(b, attach, exhaust), float)
    pay_a = np.asarray(payout_fraction(a, attach, exhaust), float)

    def paying(pay, key: str) -> list[dict[str, Any]]:
        return [
            {
                "year": r["year"],
                "time_gmt": r["max_time_gmt"],
                "index_m": r[key],
                "payout_fraction": float(f),
                "partial": r["partial"],
            }
            for r, f in zip(years, pay, strict=True)
            if f > 0
        ]

    return {
        "attach_m": attach,
        "exhaust_m": exhaust,
        "structure": structure(attach, exhaust),
        "years": [
            {
                "year": r["year"],
                "payout_fraction_2026": float(fb),
                "payout_fraction_as_recorded": float(fa),
            }
            for r, fb, fa in zip(years, pay_b, pay_a, strict=True)
        ],
        "paying_years_2026": paying(pay_b, "index_2026_m"),
        "paying_years_as_recorded": paying(pay_a, "max_m"),
        "burn_2026": float(np.mean(pay_b)),
        "burn_as_recorded": float(np.mean(pay_a)),
    }


# --- basis risk ----------------------------------------------------------------------------------


def _exceed(curve) -> Callable[[float], float]:
    return curve.exceedance if hasattr(curve, "exceedance") else curve


def basis_probabilities(curve, trigger_m: float, loss_m: float) -> dict[str, float]:
    """Annual probabilities of the four outcomes when a payment is made above ``trigger_m`` and a
    loss occurs above ``loss_m``, under ``curve`` (a hazard curve or a GEV fit). Raises when a
    level lies beyond the curve (no extrapolation)."""
    ex = _exceed(curve)
    p = {}
    for name, z in (("trigger", trigger_m), ("loss", loss_m)):
        v = float(ex(z))
        if math.isnan(v):
            raise ValueError(f"{name} level {z:.3f} m lies beyond the curve")
        p[name] = v
    both = min(p["trigger"], p["loss"])  # exceedance of the higher of the two levels
    return {
        "p_payment": p["trigger"],
        "p_loss": p["loss"],
        "both": both,
        "loss_and_no_payment": p["loss"] - both,
        "payment_and_no_loss": p["trigger"] - both,
        "neither": 1.0 - max(p["trigger"], p["loss"]),
    }


def expected_payout(curve, attach: float, exhaust: float | None, n: int = 4001) -> dict[str, Any]:
    """Expected payout as a share of the limit under ``curve``: the exceedance at the attachment
    for a step; for the linear payout the mean exceedance over [attach, exhaust] (the identity
    E[min((L - a)+, e - a)] = integral of P(L > z) dz from a to e), by the trapezoid rule on
    ``n`` levels."""
    ex = _exceed(curve)
    if structure(attach, exhaust) == "step":
        v = float(ex(attach))
        if math.isnan(v):
            raise ValueError("attachment beyond the curve")
        return {"fraction": v, "method": "exceedance at the attachment (step)"}
    z = np.linspace(attach, exhaust, n)
    p = np.asarray(ex(z), float)
    if np.any(np.isnan(p)):
        raise ValueError("a level between attachment and exhaustion lies beyond the curve")
    integral = float(np.sum((p[1:] + p[:-1]) * np.diff(z)) / 2.0)
    return {
        "fraction": integral / (exhaust - attach),
        "method": f"mean exceedance between attachment and exhaustion, trapezoid on {n} levels",
    }


def expected_value(curve, f: Callable, z_from: float, t_cap: float, n: int = 4001) -> float:
    """E[f(L)] for the annual maximum L under ``curve`` (a hazard curve or a GEV fit), for a
    function ``f`` that is 0 below ``z_from``: the integral of f(level(1 / p)) over annual
    exceedance probability p from 1 / ``t_cap`` to the exceedance of ``z_from`` (trapezoid on
    ``n`` points, log-spaced), plus the years rarer than ``t_cap`` counted at the level of
    ``t_cap`` (the C5 convention: a lower bound for a rising f)."""
    ex = _exceed(curve)
    p_lo = 1.0 / t_cap
    p_hi = float(ex(z_from))
    if math.isnan(p_hi):
        raise ValueError(f"level {z_from:.3f} m lies beyond the curve")
    tail = p_lo * float(np.asarray(f(np.array([curve.level(t_cap)])), float)[0])
    if p_hi <= p_lo:
        return tail
    p = np.logspace(math.log10(p_lo), math.log10(p_hi), n)
    z = np.asarray(curve.level(1.0 / p), float)
    if np.any(np.isnan(z)):
        raise ValueError("a return period inside the integral lies beyond the curve")
    v = np.asarray(f(z), float)
    return float(np.sum((v[1:] + v[:-1]) * np.diff(p)) / 2.0) + tail


def basis_counts(levels, attach: float, exhaust: float | None, loss) -> dict[str, int]:
    """Counts of the four outcomes over years: payment when the payout is above 0."""
    pay = np.asarray(payout_fraction(np.asarray(levels, float), attach, exhaust)) > 0
    lo = np.asarray(loss, bool)
    return {
        "loss_and_no_payment": int(np.sum(lo & ~pay)),
        "payment_and_no_loss": int(np.sum(pay & ~lo)),
        "both": int(np.sum(pay & lo)),
        "neither": int(np.sum(~pay & ~lo)),
        "years": int(lo.size),
    }


def loss_level(transfers: dict) -> tuple[float, str]:
    """The lowest wetting level of the sites' transfer functions (``sites.Transfer``), and the
    site that sets it."""
    found = [(t.wetting_level(), s) for s, t in transfers.items()]
    found = [(z, s) for z, s in found if z is not None]
    if not found:
        raise ValueError("no site is wet on the ladder")
    z, s = min(found)
    return float(z), s


def loss_years(levels, transfers: dict) -> np.ndarray:
    """True where any site has depth above 0 at the year's level (``Transfer.depth``)."""
    return np.array([any(t.depth(float(z)) > 0 for t in transfers.values()) for z in levels])
