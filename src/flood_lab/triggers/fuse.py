"""Label fusion (FT6): a latent-class model of "a damaging flood in the study area that day".

**Model** (Dawid and Skene 1979, two classes). Each candidate day ``i`` has an unseen class
``Z_i`` (1 flood day, 0 not) with prior ``pi = P(Z = 1)``. Source ``j`` reports ``X_ij`` in
{0, 1} or is missing. Given the class, sources are independent, with sensitivity
``se_j = P(X = 1 | Z = 1)`` and specificity ``sp_j = P(X = 0 | Z = 0)``. A missing entry adds
nothing to the likelihood (it is unlabelled, FT6). The fused label is the posterior
``P(Z_i = 1 | X_i)``.

**Fit.** Expectation-maximisation from the soft vote (each day's share of reporting sources) to
a change below ``TOL``, with add-one smoothing of every rate (the MAP estimate under a
Beta(``ALPHA`` + 1, ``ALPHA`` + 1) prior, i.e. Beta(2, 2); ``ALPHA`` = 1 adds
one report and one non-report to each count, **[P]**), so no rate reaches exactly 0 or 1. The
class called 1 is the one in which the sources report more on average (resolves the label swap).

**Intervals.** Days are resampled with replacement (``BOOTSTRAP_N`` times, seed
``BOOTSTRAP_SEED``) and the model refitted; 5-95% of each rate and of each original day's
posterior under the refitted rates.

**What it is.** An estimate under the model's assumptions (two classes; sources independent given
the class; no report missing at random where marked missing). Sources that share a cause of
reporting (a storm that makes people call and claim) break the independence and make the fused
label more confident than it should be. It is not the truth.

**Fallback** (the plan's overrun rule): ``vote``, a day is positive when at least two sources
report.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

ALPHA = 1.0
TOL = 1e-10
MAX_ITER = 2000
BOOTSTRAP_N = 1000
BOOTSTRAP_SEED = 20261129
INTERVAL = (0.05, 0.95)


@dataclass
class Fit:
    prior: float
    se: np.ndarray
    sp: np.ndarray
    posterior: np.ndarray
    iterations: int
    log_likelihood: float


def _loglik_terms(x: np.ndarray, se: np.ndarray, sp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    obs = ~np.isnan(x)
    xv = np.nan_to_num(x)
    l1 = np.where(obs, xv * np.log(se) + (1 - xv) * np.log1p(-se), 0.0).sum(axis=1)
    l0 = np.where(obs, xv * np.log1p(-sp) + (1 - xv) * np.log(sp), 0.0).sum(axis=1)
    return l1, l0


def posterior(x: np.ndarray, prior: float, se: np.ndarray, sp: np.ndarray) -> np.ndarray:
    l1, l0 = _loglik_terms(np.asarray(x, float), se, sp)
    a = math.log(prior) + l1
    b = math.log1p(-prior) + l0
    return 1.0 / (1.0 + np.exp(b - a))


def fit(x: np.ndarray, alpha: float = ALPHA, tol: float = TOL, max_iter: int = MAX_ITER) -> Fit:
    x = np.asarray(x, float)
    obs = ~np.isnan(x)
    xv = np.nan_to_num(x)
    with np.errstate(invalid="ignore"):
        t = np.where(obs.sum(1) > 0, (xv * obs).sum(1) / np.maximum(obs.sum(1), 1), 0.5)
    prev = None
    iterations = 0
    for _ in range(max_iter):
        iterations += 1
        prior = (t.sum() + alpha) / (len(t) + 2 * alpha)
        w1 = t[:, None] * obs
        w0 = (1 - t)[:, None] * obs
        se = ((w1 * xv).sum(0) + alpha) / (w1.sum(0) + 2 * alpha)
        sp = ((w0 * (1 - xv)).sum(0) + alpha) / (w0.sum(0) + 2 * alpha)
        t = posterior(x, prior, se, sp)
        cur = np.r_[prior, se, sp]
        if prev is not None and np.max(np.abs(cur - prev)) < tol:
            break
        prev = cur
    # label swap: class 1 is the class with more reports
    if np.mean(se) < np.mean(1 - sp):
        prior, se, sp, t = 1 - prior, 1 - sp, 1 - se, 1 - t
    l1, l0 = _loglik_terms(x, se, sp)
    ll = float(np.logaddexp(math.log(prior) + l1, math.log1p(-prior) + l0).sum())
    return Fit(float(prior), se, sp, t, iterations, ll)


def bootstrap(
    x: np.ndarray, n: int = BOOTSTRAP_N, seed: int = BOOTSTRAP_SEED, alpha: float = ALPHA
) -> dict:
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    priors, ses, sps, posts = [], [], [], []
    for _ in range(n):
        idx = rng.integers(0, len(x), len(x))
        f = fit(x[idx], alpha)
        priors.append(f.prior)
        ses.append(f.se)
        sps.append(f.sp)
        posts.append(posterior(x, f.prior, f.se, f.sp))
    q = list(INTERVAL)
    return {
        "prior": np.quantile(priors, q).tolist(),
        "se": np.quantile(np.array(ses), q, axis=0).T.tolist(),
        "sp": np.quantile(np.array(sps), q, axis=0).T.tolist(),
        "posterior": np.quantile(np.array(posts), q, axis=0).T.tolist(),
        "n": n,
        "seed": seed,
    }


def vote(x: np.ndarray, k: int = 2) -> np.ndarray:
    """The fallback: 1 when at least ``k`` sources report."""
    return (np.nan_to_num(np.asarray(x, float)) >= 1).sum(axis=1) >= k
