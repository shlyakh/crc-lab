"""C5 and C6: the CRC calls of the coastal add-on, kept here because only ``sources/`` and ``risk/``
may import crc-framework (FG1, ``tests/flood/test_package_rules.py``).

The coastal modules build knots and hand them over; every curve, distribution and figure read
from it is CRC's, by the same calls as the rain pipeline:

* a depth-frequency curve is ``cf.QuantileCurve(probabilities, values)`` on non-exceedance
  probability (as ``crc_load.point_route_at``);
* its completion is ``metrics.complete`` (``TailCompletion(lower=0, upper=last knot)``): years
  rarer than the last knot count at the last knot's depth;
* expected annual damage ratio is ``Impact.expectation`` of the completed distribution (as
  ``metrics`` does for the point route), exceedance and the probability of depth 0 are read
  from it;
* damage ratios at given depths are ``Impact.evaluate``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import crc_framework as cf
import numpy as np

from flood_lab.risk import metrics


def quantile_curve(probabilities: Sequence[float], values: Sequence[float]) -> cf.QuantileCurve:
    return cf.QuantileCurve([float(p) for p in probabilities], [float(v) for v in values])


def completed(curve: cf.QuantileCurve) -> cf.Distribution:
    return metrics.complete(curve)


def read(curve: cf.QuantileCurve, u: Sequence[float]) -> np.ndarray:
    """Depth at non-exceedance probabilities ``u``, CRC's linear interpolation between knots."""
    return np.array([float(curve.quantile(float(x))) for x in u])


def probability_wet(law: cf.Distribution) -> float:
    """1 - P(depth <= 0): the probability mass above depth 0."""
    return 1.0 - float(np.asarray(law.cdf([0.0]), float)[0])


def exceedance(law: cf.Distribution, x: float) -> float:
    """P(depth > x), CRC's default exceedance."""
    return float(np.asarray(law.exceedance([float(x)]), float)[0])


def expectation(impact: Any, law: cf.Distribution) -> float:
    """Expected damage ratio of the completed depth distribution through ``impact``."""
    return float(impact.expectation(law))


def evaluate(impact: Any, depths: np.ndarray) -> np.ndarray:
    """Damage ratio at each depth (0 where the depth is 0, without calling CRC)."""
    d = np.asarray(depths, float)
    out = np.zeros(d.shape)
    wet = d > 0
    if wet.any():
        out[wet] = np.asarray(impact.evaluate(d[wet].tolist()), float)
    return out


# --- C10: buildings ------------------------------------------------------------------------------


def floor_impacts(points: dict[str, Any]) -> dict[str, cf.Impact]:
    """Building curves (depth above the first floor, m; ratio) as CRC impacts, by curve id, built
    as ``crc_adapter.impact`` builds the curves of ``curves.yaml``."""
    from flood_lab.risk import crc_adapter

    return {
        cid: crc_adapter.impact({"id": cid, "datum": "above first floor", "points": p})
        for cid, p in points.items()
    }


def ratios(impact: Any, values: np.ndarray) -> np.ndarray:
    """Damage ratio at every value (a depth above the first floor may be negative)."""
    v = np.asarray(values, float)
    if v.size == 0:
        return np.zeros(v.shape)
    return np.asarray(impact.evaluate(v.ravel().tolist()), float).reshape(v.shape)


def ground_expectation(points: Any, probabilities: Sequence[float], values: Sequence[float]):
    """Expected annual damage ratio of one building: its depth-frequency curve (depth above
    ground at the walls on non-exceedance probability) as a ``QuantileCurve``, completed as the
    rain pipeline completes its curves, through the building's curve written in depth above
    ground (``Impact.tabulated``, the dry threshold and BD rules folded in)."""
    from flood_lab.risk import crc_adapter

    impact = crc_adapter.impact({"id": "building", "datum": "above ground", "points": points})
    return expectation(impact, completed(quantile_curve(probabilities, values)))


# --- W2: citywide storm tide on the page's grid ------------------------------------------------


def completed_from_supplied(curve: cf.QuantileCurve) -> cf.Distribution:
    """As ``completed`` (the last knot's value held to 1), for a curve whose first knot already
    sits at non-exceedance 0: that knot's value is kept as the lower end (CRC refuses a
    completion that would replace a supplied endpoint). A citywide save-point grid starts at the
    1-year level, which is above the ground at some buildings."""
    values = [float(v) for v in curve.values]
    probabilities = [float(p) for p in curve.probabilities]
    lower = values[0] if probabilities[0] == 0.0 else 0.0
    return curve.complete(cf.TailCompletion(lower=lower, upper=max(values)))


def grid_ground_expectation(points: Any, probabilities: Sequence[float], values: Sequence[float]):
    """``ground_expectation`` for a depth-frequency curve on a grid that may start at
    non-exceedance 0 with a depth above 0 (``completed_from_supplied``)."""
    from flood_lab.risk import crc_adapter

    impact = crc_adapter.impact({"id": "building", "datum": "above ground", "points": points})
    return expectation(impact, completed_from_supplied(quantile_curve(probabilities, values)))
