"""F6 sensitivity: a generalized Pareto (GPD) tail fitted to the top annual losses (CH-41).

    uv run --extra flood python -m flood_lab.risk.tail_fit

A sensitivity only, added at Yuri's request (2026-11-30): the empirical 1-in-T figures of F6
(``metrics.py``, algorithms §16) stay the main result. This module asks how much those figures
depend on the method, by fitting a GPD to the losses above a threshold (peaks over threshold) and
reading the return-period losses from the fit, beside the empirical ones in both conventions.

* **Data.** The F6 main case, Nirandjan family, mid values: column ``main__low`` of the committed
  ``site/flood/data/f6/annual_losses.csv`` (150 runs, one storm per synthetic year, year weights 1,
  2, 14 or 24 out of M = 1,000). Nothing is re-run.
* **Thresholds.** u = CRC's VaR (``Distribution.discrete(...).quantile(1 - p)``) at the loss
  exceeded in p = 10%, 5% and 3% of years by year mass; the exceedances are the runs with
  loss > u, and p_u = their year mass / M (at most p).
* **Fit.** CRC's ``fit_samples`` with ``DistributionFamily.GENERALIZED_PARETO`` and
  ``SampleEstimator.MAXIMUM_LIKELIHOOD`` on the exceedances y = loss - u, in USD. CRC's sample
  fit takes no weights and fits a location; the location is pinned to 0 by
  ``FitConstraints(minimum_value=0, maximum_value=0, probability=0)`` (the 0-quantile of a GPD is
  its location). The year weights are integers, so each exceedance is repeated by its weight: the
  maximum of the replicated likelihood is the weighted maximum-likelihood point. Standard errors
  from the replicated sample would treat copies as observations and be too small, so none is
  used; intervals come from the stratified bootstrap. Every fit is checked against a direct
  weighted optimisation (``direct_weighted_mle``, scipy Nelder-Mead on the weighted likelihood,
  shape at or above -1): a CRC fit whose weighted negative log-likelihood is above the direct
  one by more than ``NLL_TOLERANCE`` (relative) is "not at the maximum". When CRC's fit raises at
  the main point, ``scipy.stats.genpareto`` on the replicated sample is used, labelled as a
  fallback.
* **Return levels.** x_T = u + Q_GPD(1 - (1/T) / p_u) for T = 50, 100, 200, 500, 1,000 (Q from
  CRC's fitted law). T above the catalogue's support (1/smallest year mass) keeps the label
  ``BEYOND``; no T of this list is beyond it (support 1,000 years).
* **Bootstrap.** F6's resamples (``metrics.stratified_resamples``: same strata, 1,000 resamples,
  F6's seed), the threshold re-set and the GPD refitted in each. Rescaling within T3 makes
  weights fractional; such a resample is replicated in units of ``FRACTION_UNIT`` years (the
  rounding error is recorded). CRC's failed fits and fits not at the maximum are counted and
  left out of its 5-95% intervals; the direct fit's intervals over every resample are given
  beside them.
* **Diagnostics.** A weighted mean-excess table and the shape's sign and what it implies.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import math
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import crc_framework as cf
import numpy as np
import pandas as pd
from scipy import optimize, stats

from flood_lab import paths
from flood_lab.risk import metrics as mx
from lab_common.io import write_json_atomic, write_text_atomic

DATA = paths.SITE / "data" / "f6"
OUT = DATA / "tail_fit.json"
REPORT = paths.ROOT / "docs" / "flood" / "reports" / "F6-tail-fit-sensitivity.md"
FIGURE = "docs/flood/figures/f6/tail_fit.png"
#: the F6 main case: Nirandjan family, mid values
COLUMN = "main__low"
#: thresholds: the loss exceeded in these shares of years (by year mass) [P]
SHARES = (0.10, 0.05, 0.03)
RETURN_PERIODS = (50, 100, 200, 500, 1000)
#: return periods with bootstrap intervals
INTERVAL_PERIODS = (100, 500)
#: rows of the mean-excess table (shares of years above u)
MEAN_EXCESS_SHARES = (0.12, 0.10, 0.08, 0.06, 0.05, 0.04, 0.03, 0.02, 0.01)
#: return periods of the empirical bootstrap band in the figure, years
BAND_YEARS = (
    8,
    9,
    10,
    11,
    12.5,
    14,
    16,
    18,
    20,
    22.5,
    25,
    28,
    32,
    36,
    40,
    45,
    50,
    56,
    63,
    71,
    80,
    90,
    100,
    112,
    125,
    140,
    160,
    180,
    200,
    225,
    250,
    280,
    320,
    360,
    400,
    450,
    500,
    560,
    630,
    710,
    800,
    900,
    1000,
)
#: replication unit for fractional bootstrap weights, years [P]
FRACTION_UNIT = 0.01
#: a CRC fit is "not at the maximum" above the direct weighted optimum by this, relative [P]
NLL_TOLERANCE = 1e-6
INTEGER_TOLERANCE = 1e-9
#: the direct optimisation keeps the shape at or above -1 (the likelihood has no maximum below)
SHAPE_FLOOR = -1.0
#: CRC's GPD likelihood search starts from these shapes (crc-framework-rs 1.1.0,
#: reference/curve_fitting.rs); a fit returned exactly at one is counted
CRC_SHAPE_STARTS = (-0.5, -0.15, 0.0, 0.15, 0.5)
BEYOND = "extrapolated by the fit; the empirical method refuses this level"
SPEC = cf.SampleFit(
    family=cf.DistributionFamily.GENERALIZED_PARETO,
    estimator=cf.SampleEstimator.MAXIMUM_LIKELIHOOD,
    constraints=cf.FitConstraints(minimum_value=0.0, maximum_value=0.0, probability=0.0),
)


# --- pieces -----------------------------------------------------------------------------------


def empirical_law(values: np.ndarray, mass: np.ndarray) -> cf.Distribution:
    return cf.Distribution.discrete(np.asarray(values, float).tolist(), np.asarray(mass).tolist())


def threshold(law: cf.Distribution, share: float) -> float:
    """u: CRC's lower quantile at 1 - share, so that P(L > u) <= share."""
    return float(law.quantile(1 - share))


def exceedances(values: np.ndarray, years: np.ndarray, u: float) -> tuple[np.ndarray, np.ndarray]:
    """Exceedances y = loss - u of the runs with loss > u, with their year weights."""
    above = np.asarray(values, float) > u
    return np.asarray(values, float)[above] - u, np.asarray(years, float)[above]


def replicate(y: np.ndarray, w: np.ndarray, unit: float = 1.0) -> tuple[np.ndarray, float]:
    """Each value repeated round(w / unit) times; returns the sample and the largest relative
    rounding error of a weight."""
    counts = np.rint(np.asarray(w, float) / unit).astype(int)
    if np.any(counts < 1):
        raise ValueError(f"a weight rounds to no copy at unit {unit}")
    err = float(np.max(np.abs(counts * unit - w) / w)) if len(w) else 0.0
    return np.repeat(np.asarray(y, float), counts), err


def unit_for(w: np.ndarray) -> float:
    """1 year when every weight is a whole number of years, else ``FRACTION_UNIT``."""
    whole = np.all(np.abs(w - np.rint(w)) <= INTEGER_TOLERANCE * np.maximum(1.0, w))
    return 1.0 if whole else FRACTION_UNIT


def parameters(law: cf.Distribution) -> tuple[float, float, float]:
    """(shape, scale, location) of a parametric CRC law, from its JSON."""
    data = json.loads(law.to_json())
    return float(data["shape"]), float(data["scale"]), float(data["location"])


def crc_fit(sample: np.ndarray) -> cf.Distribution:
    """CRC's GPD maximum-likelihood fit with the location pinned at 0. Raises ``FitError``."""
    return cf.fit_samples(np.asarray(sample, float), SPEC).distribution


def gpd_quantile(q: float, shape: float, scale: float) -> float:
    """Q(q) = scale / shape * ((1 - q)^(-shape) - 1); scale * -log(1 - q) at shape 0."""
    if abs(shape) < 1e-12:
        return -scale * math.log1p(-q)
    return scale / shape * ((1 - q) ** (-shape) - 1)


def weighted_nll(y: np.ndarray, w: np.ndarray, shape: float, scale: float) -> float:
    """-sum w log f(y) of a GPD with location 0; inf outside the support."""
    if scale <= 0:
        return math.inf
    z = np.asarray(y, float) / scale
    if abs(shape) < 1e-12:
        logf = -math.log(scale) - z
    else:
        t = 1 + shape * z
        if np.any(t <= 0):
            return math.inf
        logf = -math.log(scale) - (1 + 1 / shape) * np.log(t)
    return float(-(np.asarray(w, float) * logf).sum())


def direct_weighted_mle(y: np.ndarray, w: np.ndarray) -> tuple[float, float, float]:
    """The weighted likelihood maximised directly (no replication): Nelder-Mead over
    (shape, log scale) from five shape starts, shape held at or above ``SHAPE_FLOOR`` (below -1
    the GPD likelihood grows without bound towards the largest value, so no maximum exists).
    Returns (shape, scale, weighted NLL)."""
    mean = float(np.average(y, weights=w))
    best = None

    def objective(p: np.ndarray) -> float:
        if p[0] < SHAPE_FLOOR:
            return 1e300
        return min(weighted_nll(y, w, p[0], mean * math.exp(p[1])), 1e300)

    for start in (-0.5, -0.2, 0.0, 0.2, 0.5):
        result = optimize.minimize(
            objective,
            [start, math.log(max(1e-12, 1 - start))],
            method="Nelder-Mead",
            options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 20_000, "maxfev": 40_000},
        )
        if best is None or result.fun < best.fun:
            best = result
    shape, scale = float(best.x[0]), mean * math.exp(float(best.x[1]))
    return shape, scale, weighted_nll(y, w, shape, scale)


def return_level(
    u: float, p_u: float, t: float, quantile: Callable[[float], float]
) -> float | None:
    """x_T = u + Q(1 - (1/T) / p_u); None when 1/T > p_u (below the threshold)."""
    q = 1 - (1 / t) / p_u
    if q < 0:
        return None
    return u + float(quantile(q))


def mean_excess(values: np.ndarray, years: np.ndarray, law: cf.Distribution) -> list[dict]:
    m = float(np.sum(years))
    rows = []
    for share in MEAN_EXCESS_SHARES:
        u = threshold(law, share)
        y, w = exceedances(values, years, u)
        rows.append(
            {
                "share": share,
                "u": u,
                "runs_above": int(len(y)),
                "years_above": float(w.sum()),
                "p_u": float(w.sum()) / m,
                "mean_excess": float(np.average(y, weights=w)) if len(y) else None,
            }
        )
    return rows


def _interval(values: list[float]) -> list[float] | None:
    if not values:
        return None
    law = cf.Distribution.empirical(np.asarray(values, float))
    return [float(law.quantile(q)) for q in mx.BOOTSTRAP_INTERVAL]


# --- one fit at one threshold -----------------------------------------------------------------


def fit_at(
    values: np.ndarray, years: np.ndarray, law: cf.Distribution, share: float, *, main: bool
) -> dict[str, Any]:
    """Threshold, CRC fit, the direct weighted optimisation and the return levels of both. When
    CRC's fit raises: at the main point scipy is used (labelled fallback); in a resample the
    method is "failed" and only the direct fit is given."""
    m = float(np.sum(years))
    u = threshold(law, share)
    y, w = exceedances(values, years, u)
    unit = unit_for(w)
    sample, rounding = replicate(y, w, unit)
    out: dict[str, Any] = {
        "share": share,
        "u": u,
        "runs_above": int(len(y)),
        "years_above": float(w.sum()),
        "p_u": float(w.sum()) / m,
        "replication_unit_years": unit,
        "replicated_sample_size": int(len(sample)),
        "replication_rounding_max_rel": rounding,
    }
    d_shape, d_scale, d_nll = direct_weighted_mle(y, w)
    out["direct"] = {
        "shape": d_shape,
        "scale": d_scale,
        "weighted_nll": d_nll,
        "at_shape_floor": bool(d_shape <= SHAPE_FLOOR + 1e-6),
        "return_levels": {
            str(t): return_level(u, out["p_u"], t, lambda q: gpd_quantile(q, d_shape, d_scale))
            for t in RETURN_PERIODS
        },
    }
    try:
        fitted = crc_fit(sample)
        shape, scale, location = parameters(fitted)
        quantile = fitted.quantile
        out["method"] = "crc"
    except ValueError as error:  # FitError is a ValueError
        out["crc_error"] = f"{type(error).__name__}: {error}"
        if not main:
            out["method"] = "failed"
            return out
        shape, location, scale = (float(v) for v in stats.genpareto.fit(sample, floc=0))
        quantile = lambda q: float(stats.genpareto.ppf(q, shape, 0, scale))  # noqa: E731
        out["method"] = "scipy fallback"
    nll = weighted_nll(y, w, shape, scale)
    out |= {
        "shape": shape,
        "scale": scale,
        "location": location,
        "weighted_nll": nll,
        "at_maximum": bool(nll <= d_nll + NLL_TOLERANCE * abs(d_nll)),
        "at_crc_start_shape": bool(any(abs(shape - s) < 1e-9 for s in CRC_SHAPE_STARTS)),
        "return_levels": {str(t): return_level(u, out["p_u"], t, quantile) for t in RETURN_PERIODS},
    }
    if main:
        out["upper_endpoint"] = u + scale / -shape if shape < 0 else None
        out["tail"] = (
            "bounded (shape < 0): no loss above the upper endpoint"
            if shape < 0
            else "unbounded (shape >= 0): " + ("finite mean" if shape < 1 else "infinite mean")
        )
        curve_t = sorted({*np.geomspace(1 / out["p_u"], 1000, 40).tolist(), *RETURN_PERIODS})
        out["curve"] = [
            [float(t), return_level(u, out["p_u"], t, quantile)]
            for t in curve_t
            if t >= 1 / out["p_u"]
        ]
    return out


# --- the whole sensitivity --------------------------------------------------------------------


def empirical(values: np.ndarray, mass: np.ndarray, support: float) -> dict[str, Any]:
    law = empirical_law(values, mass)
    out = {}
    for t in RETURN_PERIODS:
        if t > support:
            out[str(t)] = {"var_crc": None, "tools": None, "label": BEYOND}
        else:
            out[str(t)] = {
                "var_crc": float(law.quantile(1 - 1 / t)),
                "tools": mx.tools_level(values, mass, t),
            }
    return out


def bootstrap_fits(
    values: np.ndarray, weights: np.ndarray, strata: tuple[str, ...], *, n: int, seed: int
) -> dict[str, Any]:
    """F6's resamples; per resample the empirical figures and, per threshold, CRC's refit and
    the direct weighted optimisation. Intervals: CRC's fits at the likelihood maximum only
    (failed and not-at-maximum fits left out and counted), and the direct fit on every
    resample."""
    m = float(weights.sum())
    keys = [str(s) for s in SHARES]
    crc: dict[str, dict[str, list[float]]] = {k: {"shape": []} for k in keys}
    direct: dict[str, dict[str, list[float]]] = {k: {"shape": []} for k in keys}
    for k in keys:
        for t in INTERVAL_PERIODS:
            crc[k][str(t)] = []
            direct[k][str(t)] = []
    counts = {
        k: Counter(failed=0, not_at_maximum=0, at_crc_start_shape=0, direct_at_shape_floor=0)
        for k in keys
    }
    messages: dict[str, Counter] = {k: Counter() for k in keys}
    fractional = dict.fromkeys(keys, 0)
    rounding = dict.fromkeys(keys, 0.0)
    emp: dict[str, dict[str, list[float]]] = {
        str(t): {"var_crc": [], "tools": []} for t in RETURN_PERIODS
    }
    band = []
    for idx, bmass in mx.stratified_resamples(weights, strata, n=n, seed=seed):
        bvalues = values[idx]
        blaw = empirical_law(bvalues, bmass)
        for t in RETURN_PERIODS:
            emp[str(t)]["var_crc"].append(float(blaw.quantile(1 - 1 / t)))
            emp[str(t)]["tools"].append(mx.tools_level(bvalues, bmass, t))
        band.append([float(blaw.quantile(1 - 1 / t)) for t in BAND_YEARS])
        for s, k in zip(SHARES, keys, strict=True):
            f = fit_at(bvalues, bmass * m, blaw, s, main=False)
            if f["replication_unit_years"] != 1.0:
                fractional[k] += 1
                rounding[k] = max(rounding[k], f["replication_rounding_max_rel"])
            d = f["direct"]
            counts[k]["direct_at_shape_floor"] += d["at_shape_floor"]
            direct[k]["shape"].append(d["shape"])
            for t in INTERVAL_PERIODS:
                direct[k][str(t)].append(d["return_levels"][str(t)])
            if f["method"] == "failed":
                counts[k]["failed"] += 1
                messages[k][f["crc_error"]] += 1
                continue
            counts[k]["at_crc_start_shape"] += f["at_crc_start_shape"]
            if not f["at_maximum"]:
                counts[k]["not_at_maximum"] += 1
                continue
            crc[k]["shape"].append(f["shape"])
            for t in INTERVAL_PERIODS:
                crc[k][str(t)].append(f["return_levels"][str(t)])
    band_arr = np.array(band)

    def intervals(lists: dict[str, list[float]]) -> dict[str, Any]:
        return {
            "used": len(lists["shape"]),
            "shape": _interval(lists["shape"]),
            "return_levels": {str(t): _interval(lists[str(t)]) for t in INTERVAL_PERIODS},
        }

    return {
        "resamples": n,
        "seed": seed,
        "strata": "as F6 (metrics.stratified_resamples)",
        "interval_quantiles": list(mx.BOOTSTRAP_INTERVAL),
        "empirical": {t: {c: _interval(v) for c, v in row.items()} for t, row in emp.items()},
        "empirical_band_var_crc": {
            f"{t:g}": _interval(band_arr[:, j].tolist()) for j, t in enumerate(BAND_YEARS)
        },
        "fits": {
            k: {
                **dict(counts[k]),
                "failure_messages": dict(messages[k]),
                "fractional_weight_resamples": fractional[k],
                "fractional_rounding_max_rel": rounding[k],
                "crc": intervals(crc[k]),
                "direct": intervals(direct[k]),
            }
            for k in keys
        },
    }


def run(
    frame: pd.DataFrame, *, n: int = mx.BOOTSTRAP_N, seed: int = mx.BOOTSTRAP_SEED
) -> dict[str, Any]:
    values = frame[COLUMN].to_numpy(float)
    weights = frame["weight_years"].to_numpy(float)
    m = float(weights.sum())
    mass = weights / m
    support = 1 / float(mass.min())
    law = empirical_law(values, mass)
    fits = {str(s): fit_at(values, weights, law, s, main=True) for s in SHARES}
    for f in fits.values():
        for t in f["return_levels"]:
            if int(t) > support:
                f.setdefault("labels", {})[t] = BEYOND
    bootstrap = bootstrap_fits(values, weights, tuple(frame["stratum"]), n=n, seed=seed)
    me = mean_excess(values, weights, law)
    rows = [r for r in me if r["mean_excess"] is not None]
    slope = float(np.polyfit([r["u"] for r in rows], [r["mean_excess"] for r in rows], 1)[0])
    exceed = sorted({float(v) for v in values if v > 0})
    return {
        "generated_by": "flood_lab.risk.tail_fit",
        "what": "sensitivity (CH-41): GPD tail fit beside the empirical 1-in-T; the empirical "
        "figures stay the main result",
        "case": "F6 main case, Nirandjan family, mid values (annual_losses.csv column main__low)",
        "software": {
            "crc-framework": importlib.metadata.version("crc-framework"),
            "scipy": importlib.metadata.version("scipy"),
            "fit": "crc_framework.fit_samples, GENERALIZED_PARETO, MAXIMUM_LIKELIHOOD, location "
            "pinned at 0 by FitConstraints(0, 0, probability 0); weights by replication",
        },
        "currency": "USD 2026",
        "catalogue": {
            "runs": int(len(values)),
            "M_synthetic_years": m,
            "highest_return_period_supported_y": support,
            "runs_with_loss": int((values > 0).sum()),
            "years_with_loss": float(weights[values > 0].sum()),
            "largest_loss": float(values.max()),
        },
        "parameters": {
            "shares": list(SHARES),
            "return_periods": list(RETURN_PERIODS),
            "nll_tolerance_rel": NLL_TOLERANCE,
            "fraction_unit_years": FRACTION_UNIT,
        },
        "eal": mx.mean_of(law),
        "empirical": empirical(values, mass, support),
        "fits": fits,
        "mean_excess": {
            "rows": me,
            "slope": slope,
            "shape_implied_by_slope": slope / (1 + slope),
        },
        "bootstrap": bootstrap,
        "plot": {
            "points": [[x, float(weights[values >= x].sum()) / m] for x in exceed],
            "band_years": list(BAND_YEARS),
            "figure": FIGURE,
        },
    }


# --- the report -------------------------------------------------------------------------------


def _m(x: float | None) -> str:
    return "n/a" if x is None else f"${x / 1e6:,.1f} M"


def _iv(pair: list[float] | None) -> str:
    return "n/a" if pair is None else f"{pair[0] / 1e6:,.0f}–{pair[1] / 1e6:,.0f}"


def _pct(x: float) -> str:
    return f"{100 * x:g}%"


def report(r: dict[str, Any]) -> str:
    """The report, every number read from the generated ``tail_fit.json``."""
    cat = r["catalogue"]
    boot = r["bootstrap"]
    emp = r["empirical"]
    keys = [str(s) for s in r["parameters"]["shares"]]
    fits = r["fits"]
    lo, hi = (int(100 * q) for q in boot["interval_quantiles"])
    methods = sorted({f["method"] for f in fits.values()})
    lines = [
        "# F6 sensitivity: a GPD tail fit beside the empirical 1 in T",
        "",
        "Generated by `python -m flood_lab.risk.tail_fit` (`just flood-tail-fit`) from "
        "`site/flood/data/f6/tail_fit.json`; every number below is read from that file. Change "
        "CH-41 (sensitivity added at Yuri's request, 2026-11-30). Not on the web page.",
        "",
        "**This is a sensitivity.** The empirical figures of F6 (`F6-risk.md`) stay the main "
        "result. The table shows how much the 1-in-T losses depend on the method, not a better "
        "estimate.",
        "",
        "## What",
        "",
        f"Case: {r['case']}. N = {cat['runs']} catalogue storms (one per synthetic year, "
        f"M = {cat['M_synthetic_years']:,.0f} years); {cat['runs_with_loss']} runs "
        f"({cat['years_with_loss']:,.0f} years) have any loss. EAL {_m(r['eal'])} "
        f"(F6). Highest return period the catalogue supports: "
        f"{cat['highest_return_period_supported_y']:,.0f} years.",
        "",
        "## Method",
        "",
        "- Threshold u: CRC's VaR at 1 − p (lower quantile) for p = "
        + ", ".join(_pct(float(k)) for k in keys)
        + " of years; the exceedances are the runs with loss > u, p_u their year mass / M.",
        f"- Fit: {r['software']['fit']} (crc-framework {r['software']['crc-framework']}). CRC's "
        "sample fit takes no weights; the year weights are whole numbers, so each exceedance is "
        "repeated by its weight, which gives the weighted maximum-likelihood point. Standard "
        "errors from the replicated sample would count copies as observations and be too "
        "small: none is used; the intervals are from the bootstrap.",
        "- Each fit is checked against a direct weighted optimisation (scipy Nelder-Mead on the "
        "weighted likelihood, no replication). Method used at the main point: "
        + ", ".join(methods)
        + ".",
        "- Return level: x_T = u + Q_GPD(1 − (1/T)/p_u).",
        f"- Bootstrap: F6's stratified resamples ({boot['resamples']:,}, seed {boot['seed']}), "
        f"the threshold re-set and the GPD refitted in each; intervals {lo}–{hi}%. Within T3 "
        "the rescaled weights are fractional; such resamples are replicated in units of "
        f"{r['parameters']['fraction_unit_years']} years.",
        "",
        "## Fits",
        "",
        "| p | u | runs above u | years above u | shape ξ | scale σ | shape "
        f"{lo}–{hi}% | tail | method | at the likelihood maximum |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for k in keys:
        f = fits[k]
        b = boot["fits"][k]
        iv = b["crc"]["shape"]
        sh = "n/a" if iv is None else f"{iv[0]:.2f} to {iv[1]:.2f}"
        end = (
            f"bounded, endpoint {_m(f['upper_endpoint'])}"
            if f["upper_endpoint"] is not None
            else f["tail"]
        )
        lines.append(
            f"| {_pct(float(k))} | {_m(f['u'])} | {f['runs_above']} | {f['years_above']:,.0f} | "
            f"{f['shape']:.3f} | {_m(f['scale'])} | {sh} | {end} | {f['method']} | "
            f"{'yes' if f['at_maximum'] else 'no'} |"
        )
    lines += [
        "",
        f"Largest annual loss in the catalogue: {_m(cat['largest_loss'])}.",
        "",
        "## Return-period losses, million 2026 USD",
        "",
        f"Empirical in CRC's convention (VaR, lower quantile) and the tools' convention (largest "
        f"loss with P(L ≥ x) ≥ 1/T); fitted x_T per threshold. Brackets: {lo}–{hi}% bootstrap "
        "interval (empirical: same resamples).",
        "",
        "| T (years) | empirical, CRC | empirical, tools | "
        + " | ".join(f"GPD, u at {_pct(float(k))}" for k in keys)
        + " |",
        "|---|---|---|" + "---|" * len(keys),
    ]
    for t in map(str, r["parameters"]["return_periods"]):
        e = emp[t]
        be = boot["empirical"][t]
        cells = []
        for k in keys:
            x = fits[k]["return_levels"][t]
            cell = "n/a" if x is None else f"{x / 1e6:,.1f}"
            iv = boot["fits"][k]["crc"]["return_levels"].get(t)
            if iv is not None:
                cell += f" ({_iv(iv)})"
            if t in fits[k].get("labels", {}):
                cell += f" — {fits[k]['labels'][t]}"
            cells.append(cell)
        if e.get("label"):
            ecrc = etools = e["label"]
        else:
            ecrc = f"{e['var_crc'] / 1e6:,.1f}"
            etools = f"{e['tools'] / 1e6:,.1f}"
            if t in ("100", "500"):
                ecrc += f" ({_iv(be['var_crc'])})"
                etools += f" ({_iv(be['tools'])})"
        lines.append(f"| {t} | {ecrc} | {etools} | " + " | ".join(cells) + " |")
    beyond = [t for t, e in emp.items() if e.get("label")]
    lines += [
        "",
        (
            "No return period of this table lies beyond the catalogue's support, so none "
            'carries the label "' + BEYOND + '".'
            if not beyond
            else f"Beyond the catalogue's support: {', '.join(beyond)} years."
        ),
        "",
        "Intervals in the table above are from CRC's refits that reached the likelihood "
        "maximum. CRC's refit fails or stops short of the maximum in part of the resamples "
        "(below), and those resamples are left out, which can bias the interval. Beside it, the "
        "direct weighted optimisation on every resample (shape held at or above "
        f"{SHAPE_FLOOR:g}: below −1 the GPD likelihood has no maximum):",
        "",
        "| p | CRC used | CRC failed | CRC not at the maximum | CRC at a start shape | "
        "direct at shape −1 | x_100, CRC | x_100, direct | x_500, CRC | x_500, direct | "
        "shape, CRC | shape, direct |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for k in keys:
        b = boot["fits"][k]
        c, d = b["crc"], b["direct"]

        def shp(iv: list[float] | None) -> str:
            return "n/a" if iv is None else f"{iv[0]:.2f} to {iv[1]:.2f}"

        lines.append(
            f"| {_pct(float(k))} | {c['used']} | {b['failed']} | {b['not_at_maximum']} | "
            f"{b['at_crc_start_shape']} | {b['direct_at_shape_floor']} | "
            f"{_iv(c['return_levels']['100'])} | {_iv(d['return_levels']['100'])} | "
            f"{_iv(c['return_levels']['500'])} | {_iv(d['return_levels']['500'])} | "
            f"{shp(c['shape'])} | {shp(d['shape'])} |"
        )
    lines += [
        "",
        "CRC at a start shape: the fit returned a shape equal to one of the starting shapes of "
        "CRC's likelihood search (" + ", ".join(f"{x:g}" for x in CRC_SHAPE_STARTS) + "). "
        "Resamples with fractional weights (T3 rescaled) and the largest weight rounding: "
        + "; ".join(
            f"{_pct(float(k))}: {boot['fits'][k]['fractional_weight_resamples']}, "
            f"{boot['fits'][k]['fractional_rounding_max_rel']:.1e}"
            for k in keys
        )
        + ".",
    ]
    msgs = {k: boot["fits"][k]["failure_messages"] for k in keys if boot["fits"][k]["failed"]}
    if msgs:
        lines += ["", "CRC's failure messages (resamples):", ""]
        for k, found in msgs.items():
            for text, count in found.items():
                lines.append(f"- {_pct(float(k))}, {count}×: `{text}`")
    lines += [
        "",
        "## Diagnostics",
        "",
        "Mean excess e(u) = weighted mean of (loss − u) over the runs above u. Under a GPD tail "
        "e(u) is a straight line in u with slope ξ/(1 − ξ): rising for a heavy tail, falling "
        "for a bounded one.",
        "",
        "| p | u | runs above | years above | e(u) |",
        "|---|---|---|---|---|",
    ]
    for row in r["mean_excess"]["rows"]:
        lines.append(
            f"| {_pct(row['share'])} | {_m(row['u'])} | {row['runs_above']} | "
            f"{row['years_above']:,.0f} | {_m(row['mean_excess'])} |"
        )
    me = r["mean_excess"]
    lines += [
        "",
        f"Least-squares slope of e(u) over these rows: {me['slope']:.3f}, the shape it implies "
        f"ξ = slope/(1 + slope) = {me['shape_implied_by_slope']:.3f} (a rough reading; the rows "
        "share runs and are not independent).",
        "",
    ]
    for k in keys:
        f = fits[k]
        lines.append(
            f"- u at {_pct(float(k))}: ξ = {f['shape']:.3f}, {f['tail']}"
            + (
                f"; the fit's endpoint {_m(f['upper_endpoint'])} against the largest catalogue "
                f"loss {_m(cat['largest_loss'])}."
                if f["upper_endpoint"] is not None
                else "."
            )
        )
    lines += [
        "",
        "",
        "## Figure",
        "",
        "![Empirical exceedance curve and three GPD tails](../figures/f6/tail_fit.png)",
        "",
        f"*Annual portfolio loss against return period: the {cat['runs']} runs at their "
        "tools' plotting positions, the empirical bootstrap band (CRC's VaR, "
        f"{lo}–{hi}%), and the GPD tail from each threshold with its {lo}–{hi}% intervals at "
        "100 and 500 years. Limit: each fitted tail rests on the few runs above its threshold, "
        "and losses are bounded by terrain and exposure, so the curves show method "
        "sensitivity, not a better estimate.*",
        "",
        "## Limits",
        "",
        "- Few runs: each fit rests on "
        + ", ".join(f"{fits[k]['runs_above']}" for k in keys)
        + " runs above the thresholds, most of them the single-year runs of stratum T1; "
        "the 3% fit is the most local and the least determined.",
        "- Extreme-value conditions are doubtful: depth is bounded by terrain and the 1 m "
        "model ground, loss by the exposure (values and damage ratios ≤ 1), and the annual "
        "maximum is one storm of a 24-year record replicated by RainyDay. A GPD tail is an "
        "asymptotic approximation; nothing here shows the asymptotics apply.",
        "- The weights are sampling weights of a stratified design, not independent "
        "observations; the weighted likelihood treats them as frequencies.",
        "- The result is method sensitivity, not a better estimate; it adds no information "
        "about the flood model, curves or values (the same limits as F6).",
        "",
        "## How to rerun",
        "",
        "```sh",
        "just flood-tail-fit",
        "# or",
        "uv run --extra flood python -m flood_lab.risk.tail_fit",
        "uv run --extra flood --with matplotlib python -m flood_lab.checks.f6_tail_fit",
        "```",
        "",
        "Reads only the committed `site/flood/data/f6/annual_losses.csv`; offline.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resamples", type=int, default=mx.BOOTSTRAP_N)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args(argv)
    frame = pd.read_csv(DATA / "annual_losses.csv")
    result = run(frame, n=args.resamples)
    write_json_atomic(args.out, result)
    write_text_atomic(args.report, report(json.loads(args.out.read_text(encoding="utf-8"))))
    for k, f in result["fits"].items():
        x = f["return_levels"]
        print(
            f"u at {k}: u={f['u'] / 1e6:,.1f}M runs={f['runs_above']} shape={f['shape']:.3f} "
            f"x100={x['100'] / 1e6:,.1f}M x500={x['500'] / 1e6:,.1f}M "
            f"({f['method']}, at max {f['at_maximum']})"
        )
    print(f"wrote {args.out} and {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
