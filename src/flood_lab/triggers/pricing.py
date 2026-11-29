"""Triggers, the payout structure and how often each index pays (FT2, FT3; Demo 2 item 3).

Terms (prior-art survey, ``docs/research/parametric-insurance-prior-art.md`` §5, web-sourced and
unverified): each of FT1's measures is an **index**; the index value at which payment starts is
the **trigger**, here the **attachment point**; the value at which the payout reaches its
**limit** is the **exhaustion point**; the schedule between them is the **payout structure**; the
expected payout per year is the **pure premium**; a payment in a year without loss is **positive
basis risk**, a loss year without payment **negative basis risk**.

**Return-period level** (FT2). For an index ``I`` over synthetic years ``i`` with weights ``w_i``
(years each stands for, summing to ``M``), the level at ``T`` years is the largest index value
``x`` with ``P(I >= x) >= 1/T``, ``P(I >= x) = sum(w_i [I_i >= x]) / M`` (the tools' convention of
F4 and F6: sort the years by index, largest first, and take the first whose cumulative weight
reaches ``M / T``).

**Trigger at a common frequency** (FT2). Main case (Yuri, 2026-11-29, CH-36): attachment ``A`` =
the **25-year** level for all four indices, so that they are compared at one frequency; the
10-year level of FT2's text is the reported sensitivity (``SENSITIVITY_T``), because at 10 years
the two depth indices trigger on the first wet cells. When fewer than ``M / T`` years have a
positive index, the T-year level is 0, a trigger at 0 would pay in every year, and ``A`` becomes
the smallest positive index value instead; the index then pays less often than once in T years,
and the table says so (``attachment_rule``).

**Payout structure** (FT3) **[P]**, the same for every index, set in return-period terms:
attachment at the 25-year level, exhaustion ``E`` at the 100-year level **[P]**, minimum payment
``MIN_SHARE`` of the limit at the attachment (a placeholder scale **[P]**), linear in the index
to the full limit at the exhaustion point, flat above. Below ``A`` nothing is paid. When
``E <= A`` the payment is the full limit at ``A`` (a binary payout). The **limit** is a
placeholder scale **[P]** (``limit`` in the functions; the check sets it to the solver set's
modelled 1-in-100 portfolio loss so that payout and loss are on one scale).

Nothing here reads a file.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

#: payment at the attachment point as a share of the limit [P]
MIN_SHARE = 0.1
#: attachment and exhaustion as return periods, years [P] (FT2 fixes the first at about 10)
ATTACH_T = 25.0
#: the 10-year level of FT2's text, kept as a sensitivity (CH-36)
SENSITIVITY_T = 10.0
EXHAUST_T = 100.0
BOOTSTRAP_N = 1000
BOOTSTRAP_SEED = 20261128
INTERVAL = (0.05, 0.95)


def exceedance(values: np.ndarray, weights: np.ndarray, x: float) -> float:
    """Annual probability that the index reaches ``x``: sum of weights with ``I >= x`` over M."""
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    return float(w[v >= x].sum() / w.sum())


def level(values: np.ndarray, weights: np.ndarray, t: float) -> float:
    """Return-period level at ``t`` years (the tools' convention, module docstring)."""
    v = np.asarray(values, float)
    w = np.asarray(weights, float)
    m = w.sum()
    order = np.argsort(-v, kind="stable")
    cum = np.cumsum(w[order])
    # a small tolerance so that exactly M / T years count as reaching it
    k = int(np.searchsorted(cum, m / t - 1e-9 * m))
    k = min(k, len(v) - 1)
    return float(v[order][k])


@dataclass(frozen=True)
class Trigger:
    attachment: float
    exhaustion: float
    attachment_rule: str  # "25-year level" or "smallest positive value (25-year level is 0)"
    level_attach: float  # the index's level at the attachment return period
    level_100y: float


def trigger(values: np.ndarray, weights: np.ndarray, attach_t: float = ATTACH_T) -> Trigger:
    la = level(values, weights, attach_t)
    e100 = level(values, weights, EXHAUST_T)
    rule = f"{attach_t:g}-year level"
    a = la
    if la <= 0:
        pos = np.asarray(values, float)
        pos = pos[pos > 0]
        a = float(pos.min()) if pos.size else math.inf
        rule = f"smallest positive value ({attach_t:g}-year level is 0)"
    return Trigger(a, max(e100, a), rule, la, e100)


def payout(values: np.ndarray, trig: Trigger, limit: float = 1.0) -> np.ndarray:
    """The payout structure of FT3 for each index value (same units as ``limit``)."""
    v = np.asarray(values, float)
    a, e = trig.attachment, trig.exhaustion
    out = np.zeros_like(v)
    on = v >= a
    if e <= a:
        out[on] = limit
        return out
    frac = np.clip((v - a) / (e - a), 0.0, 1.0)
    out[on] = limit * (MIN_SHARE + (1.0 - MIN_SHARE) * frac[on])
    return out


def money_metrics(
    pay: np.ndarray, loss: np.ndarray, weights: np.ndarray, loss_level: float
) -> dict[str, float]:
    """Basis risk on synthetic years, all weighted by the years each stands for.

    * ``p_pay``: annual probability of a payment; ``pure_premium``: expected payout per year;
    * ``p_loss_year``: probability that the modelled loss reaches ``loss_level``;
    * ``positive_basis_risk``: P(payment and loss below the level); ``negative_basis_risk``:
      P(loss at or above the level and no payment);
    * ``false_negative_rate`` = P(no payment | loss year); ``false_positive_rate`` =
      P(payment | not a loss year);
    * ``coverage_ratio`` = expected payout in loss years / expected loss (all years);
    * ``expected_overpayment`` = E[max(payout - loss, 0)]; ``expected_shortfall`` =
      E[max(loss - payout, 0)], both per year, reported apart;
    * ``rmse_payout_vs_loss`` = sqrt(E[(payout - loss)^2]), a labelled comparison only: the
      ranking of payout options by this error is Steinmann et al.'s (prior-art survey §5,
      unverified), not a rule of FT3.
    """
    w = np.asarray(weights, float) / np.sum(weights)
    p = np.asarray(pay, float)
    loss = np.asarray(loss, float)
    paid = p > 0
    ly = loss >= loss_level
    p_ly = float(w[ly].sum())
    p_nly = 1.0 - p_ly
    el_ = float((w * loss).sum())
    return {
        "p_pay": float(w[paid].sum()),
        "pure_premium": float((w * p).sum()),
        "p_loss_year": p_ly,
        "paid_and_loss": float(w[paid & ly].sum()),
        "paid_no_loss": float(w[paid & ~ly].sum()),
        "unpaid_loss": float(w[~paid & ly].sum()),
        "unpaid_no_loss": float(w[~paid & ~ly].sum()),
        "positive_basis_risk": float(w[paid & ~ly].sum()),
        "negative_basis_risk": float(w[~paid & ly].sum()),
        "false_negative_rate": float(w[~paid & ly].sum() / p_ly) if p_ly > 0 else math.nan,
        "false_positive_rate": float(w[paid & ~ly].sum() / p_nly) if p_nly > 0 else math.nan,
        "expected_loss": el_,
        "coverage_ratio": float((w * p * ly).sum() / el_) if el_ > 0 else math.nan,
        "expected_overpayment": float((w * np.maximum(p - loss, 0)).sum()),
        "expected_shortfall": float((w * np.maximum(loss - p, 0)).sum()),
        "rmse_payout_vs_loss": float(np.sqrt((w * (p - loss) ** 2).sum())),
        "correlation_payout_loss": _corr(p, loss, w),
        "p_underpayment": float(w[loss > p].sum()),
        "p_underpayment_in_loss_years": float(w[ly & (loss > p)].sum() / p_ly)
        if p_ly > 0
        else math.nan,
    }


def _corr(a: np.ndarray, b: np.ndarray, w: np.ndarray) -> float:
    """Weighted Pearson correlation (Hartati et al. report it beside underpayment)."""
    ma, mb = (w * a).sum(), (w * b).sum()
    va, vb = (w * (a - ma) ** 2).sum(), (w * (b - mb) ** 2).sum()
    if va <= 0 or vb <= 0:
        return math.nan
    return float((w * (a - ma) * (b - mb)).sum() / math.sqrt(va * vb))


# --- the fitted cover: conditional expectile of loss given the index (Maier and Scherer) ---------

#: expectile levels: 0.5 weighs over- and underpayment alike (the conditional mean, the RMSE-optimal
#: fit); 0.8 weighs underpayment four times as much [P]
EXPECTILE_LEVELS = (0.5, 0.8)
FIT_SEED = 20261129


def expectile_fit(
    x: np.ndarray, y: np.ndarray, w: np.ndarray, gamma: float, iters: int = 200
) -> tuple[float, float]:
    """Linear expectile regression of ``y`` on ``x`` by asymmetric least squares (Newey and Powell;
    Maier and Scherer 2025, Remark 4, eq. 10): minimise sum w_m |gamma - 1{y_m < s_m}| (y_m - s_m)^2
    with s = b0 + b1 x, by iteratively reweighted least squares. Returns (b0, b1); with fewer than
    3 distinct x values the slope is 0 (the fixed-payment expectile of Remark 2)."""
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    slope = len(np.unique(x)) >= 3
    design = np.c_[np.ones_like(x), x] if slope else np.ones((len(x), 1))
    beta = np.linalg.lstsq(design * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0]
    for _ in range(iters):
        s = design @ beta
        a = w * np.where(y >= s, gamma, 1 - gamma)
        new = np.linalg.lstsq(design * np.sqrt(a)[:, None], y * np.sqrt(a), rcond=None)[0]
        if np.allclose(new, beta, rtol=1e-12, atol=1e-6):
            beta = new
            break
        beta = new
    return (float(beta[0]), float(beta[1]) if slope else 0.0)


def fitted_payout(
    values: np.ndarray, attachment: float, beta: tuple[float, float], limit: float
) -> np.ndarray:
    """Payout of the fitted cover: 0 below the trigger; above it the fitted expectile of loss,
    floored at 0 and capped at the same limit as the fixed schedule."""
    v = np.asarray(values, float)
    s = np.clip(beta[0] + beta[1] * v, 0.0, limit)
    return np.where(v >= attachment, s, 0.0)


def two_folds(strata: np.ndarray, seed: int = FIT_SEED) -> np.ndarray:
    """Fold 0 or 1 for every year, half of each stratum in each (seeded), for out-of-sample fits."""
    rng = np.random.default_rng(seed)
    labels = np.asarray(strata)
    fold = np.zeros(len(labels), int)
    for s in dict.fromkeys(labels.tolist()):
        idx = np.flatnonzero(labels == s)
        idx = idx[rng.permutation(len(idx))]
        fold[idx[len(idx) // 2 :]] = 1
    return fold


def resamples(
    weights: np.ndarray, strata: np.ndarray, n: int = BOOTSTRAP_N, seed: int = BOOTSTRAP_SEED
):
    """F6's bootstrap (FR8): years resampled with replacement within strata, each stratum's
    drawn weights rescaled to its own total. Yields (index, weights) per resample."""
    rng = np.random.default_rng(seed)
    weights = np.asarray(weights, float)
    labels = np.asarray(strata)
    groups = [np.flatnonzero(labels == s) for s in dict.fromkeys(labels.tolist())]
    for _ in range(n):
        idx, w = [], []
        for members in groups:
            drawn = rng.choice(members, size=len(members), replace=True)
            scale = weights[members].sum() / weights[drawn].sum()
            idx.append(drawn)
            w.append(weights[drawn] * scale)
        yield np.concatenate(idx), np.concatenate(w)


def interval(samples) -> list[float]:
    a = np.asarray(list(samples), float)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return [math.nan, math.nan]
    return [float(np.quantile(a, q)) for q in INTERVAL]
