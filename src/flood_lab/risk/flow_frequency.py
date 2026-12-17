"""Return levels of annual maximum flow through crc-framework (Mozambique stage M7, FR-14).

``crc_framework.fit_samples(maxima, SampleFit(family=..., estimator=MAXIMUM_LIKELIHOOD))`` for a
GEV and a Gumbel; the GEV is the distribution reported first, the Gumbel beside it. Intervals are
a nonparametric bootstrap: the annual maxima are resampled with replacement ``BOOTSTRAP`` times
with a fixed seed, each resample is fitted the same way, and the 5th and 95th percentiles of the
return level are the 90% interval. A resample whose fit fails is counted and left out.

A return period longer than ``EXTRAPOLATED_FACTOR`` times the record is labelled extrapolated
(requirement FR-21: the 100-year flow on a 46-year record). Kept here because only ``sources/``
and ``risk/`` may import crc-framework (FG1).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import crc_framework as cf
import numpy as np

RETURN_PERIODS = (2, 5, 10, 20, 50, 100)
FAMILIES = {
    "gev": cf.DistributionFamily.GENERALIZED_EXTREME_VALUE,
    "gumbel": cf.DistributionFamily.GUMBEL_RIGHT,
}
BOOTSTRAP = 1000
SEED = 20261217
INTERVAL = (0.05, 0.95)
EXTRAPOLATED_FACTOR = 2.0
MIN_YEARS = 10


def _fit(sample: np.ndarray, family: str) -> Any:
    return cf.fit_samples(sample, cf.SampleFit(family=FAMILIES[family])).distribution


def _levels(dist: Any, periods: Sequence[int]) -> np.ndarray:
    return np.asarray(dist.quantile([1.0 - 1.0 / t for t in periods]), dtype=float)


def fit(
    maxima: Sequence[float],
    family: str = "gev",
    periods: Sequence[int] = RETURN_PERIODS,
    bootstrap: int = BOOTSTRAP,
    seed: int = SEED,
) -> dict[str, Any]:
    """Parameters, return levels with 90% bootstrap intervals, and the extrapolation labels."""
    sample = np.asarray(maxima, dtype=np.float64)
    n = int(sample.size)
    if n < MIN_YEARS:
        return {"family": family, "n": n, "failed": f"fewer than {MIN_YEARS} annual maxima"}
    try:
        result = cf.fit_samples(sample, cf.SampleFit(family=FAMILIES[family]))
    except cf.FitError as error:
        return {"family": family, "n": n, "failed": str(error)}
    dist = result.distribution
    params = dict(dist._data)
    attempt = result.record.attempts[result.record.selected_attempt]
    levels = _levels(dist, periods)
    rng = np.random.default_rng(seed)
    boots, failed = [], 0
    for _ in range(bootstrap):
        resample = rng.choice(sample, size=n, replace=True)
        try:
            boots.append(_levels(_fit(resample, family), periods))
        except cf.FitError:
            failed += 1
    b = np.array(boots)
    lo, hi = np.quantile(b, INTERVAL, axis=0) if len(b) else (levels * np.nan, levels * np.nan)
    return {
        "family": family,
        "estimator": "maximum likelihood (crc-framework SampleFit default)",
        "n": n,
        "location": params["location"],
        "scale": params["scale"],
        "shape_crc": params.get("shape"),
        "ks_pvalue": attempt.diagnostic.ks_pvalue,
        "engine": result.record.engine_version,
        "bootstrap": {"resamples": bootstrap, "failed": failed, "seed": seed},
        "levels": {
            str(t): {
                "value": float(v),
                "low": float(a),
                "high": float(c),
                "extrapolated": t > EXTRAPOLATED_FACTOR * n,
            }
            for t, v, a, c in zip(periods, levels, lo, hi, strict=True)
        },
    }


def return_period(maxima: Sequence[float], flow: float, family: str = "gev") -> float | None:
    """The return period (years) of ``flow`` under the fit of ``maxima``; None if it fails."""
    sample = np.asarray(maxima, dtype=np.float64)
    try:
        dist = _fit(sample, family)
    except cf.FitError:
        return None
    p = float(np.asarray(dist.exceedance([flow]), dtype=float)[0])
    return None if p <= 0 else 1.0 / p
