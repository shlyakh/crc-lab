"""Scoring each index against the fused label (FT7), on the candidate days.

An index **pays** on a day when it reaches its trigger (the attachment point of
``pricing.trigger``). A day is a **flood day** when its fused probability is at least
``LABEL_AT`` **[P]**. With ``paid`` and ``flood`` over the days an index is defined on:

* precision = flood days paid / days paid; recall = flood days paid / flood days;
* precision-recall curve: the same at every index value as a trigger, from the largest down;
  **PR-AUC** is the average precision, sum over the flood days in descending order of index of
  (recall step) x (precision there), ties taken as one step (the usual step-wise estimate);
* intervals: days resampled with replacement ``BOOTSTRAP_N`` times (seed ``BOOTSTRAP_SEED``),
  5-95%; the fused label is held fixed in each resample (its own uncertainty is in
  ``fuse.bootstrap``); a resample with no flood day or no payment gives no value for that figure.

FT8: this way of scoring a trigger is assembled from adjacent literature, not an established
practice for flood triggers.
"""

from __future__ import annotations

import math

import numpy as np

LABEL_AT = 0.5
BOOTSTRAP_N = 1000
BOOTSTRAP_SEED = 20261129
INTERVAL = (0.05, 0.95)


def precision_recall(paid: np.ndarray, flood: np.ndarray) -> tuple[float, float]:
    paid = np.asarray(paid, bool)
    flood = np.asarray(flood, bool)
    tp = int((paid & flood).sum())
    p = tp / paid.sum() if paid.sum() else math.nan
    r = tp / flood.sum() if flood.sum() else math.nan
    return float(p), float(r)


def pr_curve(values: np.ndarray, flood: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Precision and recall with each distinct index value as the trigger (largest first)."""
    v = np.asarray(values, float)
    f = np.asarray(flood, bool)
    levels = np.unique(v)[::-1]
    prec, rec = [], []
    for x in levels:
        p, r = precision_recall(v >= x, f)
        prec.append(p)
        rec.append(r)
    return levels, np.array(prec), np.array(rec)


def average_precision(values: np.ndarray, flood: np.ndarray) -> float:
    f = np.asarray(flood, bool)
    if f.sum() == 0:
        return math.nan
    _, prec, rec = pr_curve(values, f)
    ap, last = 0.0, 0.0
    for p, r in zip(prec, rec, strict=True):
        if r > last:
            ap += (r - last) * p
            last = r
    return float(ap)


def table2(paid: np.ndarray, flood: np.ndarray) -> dict[str, int]:
    paid = np.asarray(paid, bool)
    flood = np.asarray(flood, bool)
    return {
        "paid_flood": int((paid & flood).sum()),
        "paid_no_flood": int((paid & ~flood).sum()),
        "unpaid_flood": int((~paid & flood).sum()),
        "unpaid_no_flood": int((~paid & ~flood).sum()),
    }


def score(
    values: np.ndarray,
    trigger: float,
    flood: np.ndarray,
    n: int = BOOTSTRAP_N,
    seed: int = BOOTSTRAP_SEED,
) -> dict:
    """Precision, recall and PR-AUC with intervals, over the days where the index is defined."""
    v = np.asarray(values, float)
    f = np.asarray(flood, bool)
    ok = np.isfinite(v)
    v, f = v[ok], f[ok]
    paid = v >= trigger
    p, r = precision_recall(paid, f)
    ap = average_precision(v, f)
    rng = np.random.default_rng(seed)
    ps, rs, aps = [], [], []
    for _ in range(n):
        i = rng.integers(0, len(v), len(v))
        bp, br = precision_recall(paid[i], f[i])
        ps.append(bp)
        rs.append(br)
        aps.append(average_precision(v[i], f[i]))

    def iv(a):
        a = np.asarray(a, float)
        a = a[np.isfinite(a)]
        return [float(np.quantile(a, q)) for q in INTERVAL] if a.size else [math.nan, math.nan]

    return {
        "days": int(len(v)),
        "flood_days": int(f.sum()),
        "days_paid": int(paid.sum()),
        "precision": p,
        "recall": r,
        "pr_auc": ap,
        "precision_interval": iv(ps),
        "recall_interval": iv(rs),
        "pr_auc_interval": iv(aps),
        "base_rate": float(f.mean()) if len(f) else math.nan,
        "table": table2(paid, f),
    }


def pr_band(values: np.ndarray, flood: np.ndarray, grid: np.ndarray, n: int = 200, seed: int = 1):
    """Bootstrap band of precision at fixed recall levels (interpolated, the upper envelope)."""
    v = np.asarray(values, float)
    f = np.asarray(flood, bool)
    ok = np.isfinite(v)
    v, f = v[ok], f[ok]
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        i = rng.integers(0, len(v), len(v))
        if f[i].sum() == 0:
            continue
        _, pr, rc = pr_curve(v[i], f[i])
        rows.append(
            [np.nanmax(np.where(rc >= g, pr, np.nan)) if (rc >= g).any() else 0 for g in grid]
        )
    a = np.array(rows, float)
    return np.nanquantile(a, INTERVAL[0], axis=0), np.nanquantile(a, INTERVAL[1], axis=0)
