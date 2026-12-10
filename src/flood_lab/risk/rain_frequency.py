"""W2: expected annual damage ratio of a building from a few (annual exceedance probability, damage
ratio) points, through CRC (requirements WR-3 and section 6 of ``citywide_requirements.md``).

The points become a CRC ``QuantileCurve`` of damage ratio on non-exceedance probability ``1 - AEP``
(``coastal_crc.quantile_curve``), completed as every other curve of the lab is completed
(``coastal_crc.completed``: ratio 0 at non-exceedance 0, the last point's ratio held to 1), and the
expected value is CRC's mean of that distribution (``Statistic.MEAN``). With linear interpolation
between points this is the trapezoid over AEP between the points plus the last point's damage
times its AEP (the tail), which is the rule of section 6; the zero-damage anchor is one of the
points.

Kept here because only ``sources/`` and ``risk/`` may import crc-framework (FG1).
"""

from __future__ import annotations

from collections.abc import Sequence

import crc_framework as cf
import numpy as np

from flood_lab.risk import coastal_crc


def expected_annual_ratio(aeps: Sequence[float], ratios: Sequence[float]) -> float:
    """CRC's mean of the completed damage-frequency curve. ``aeps`` strictly decreasing,
    ``ratios`` non-decreasing (damage rises as storms get rarer)."""
    a = np.asarray(aeps, float)
    r = np.asarray(ratios, float)
    if a.shape != r.shape or a.size < 2:
        raise ValueError("one ratio per AEP, at least two points")
    if np.any(np.diff(a) >= 0):
        raise ValueError("AEPs must decrease (rarer storms later)")
    if np.any(np.diff(r) < 0):
        raise ValueError("damage ratios must not fall as storms get rarer")
    law = coastal_crc.completed(coastal_crc.quantile_curve(1.0 - a, r))
    stats = law.statistics(metrics=[cf.Statistic.MEAN])
    return float(stats.values[cf.Statistic.MEAN].value)


def expected_annual_ratios(aeps: Sequence[float], ratios: np.ndarray) -> np.ndarray:
    """``expected_annual_ratio`` for every row of ``ratios`` (buildings x points); a row with a
    missing ratio (NaN) gives NaN. Rows that repeat are sent to CRC once."""
    m = np.asarray(ratios, float)
    if m.ndim != 2 or m.shape[1] != len(aeps):
        raise ValueError("ratios: one row per building, one column per AEP")
    out = np.full(m.shape[0], np.nan)
    ok = ~np.isnan(m).any(axis=1)
    if not ok.any():
        return out
    rows, inverse = np.unique(m[ok], axis=0, return_inverse=True)
    values = np.array([expected_annual_ratio(aeps, row) for row in rows])
    out[ok] = values[np.asarray(inverse).ravel()]
    return out
