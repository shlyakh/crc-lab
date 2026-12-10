"""F7: resilience measures as modifications of a tabulated damage curve (FM1, FM2, FM8; CH-32).

A measure changes the curve, never the depth: the modified table goes to CRC by the same route as
the baseline (``crc_adapter`` -> ``Impact.tabulated``, linear between points), and CRC evaluates
it at the same depths. Every function here takes the baseline points ``[(depth, ratio), ...]``
(depth increasing) and returns new points on the **same domain** (first and last depth unchanged),
so that a depth outside the table is still CRC's ``out_of_domain`` and the building rules BD-1 to
BD-5, read on the baseline's ends, give the same cases.

* **FM1, raise equipment by h** (substations, depth above ground): ``r*(d) = r(d - h)``, with
  ``r(x) = 0`` for ``x < 0`` (the raised equipment is dry until the water reaches it). Knots:
  ``(0, 0)``, ``(h, r(0))`` and every baseline knot shifted by ``h`` that stays inside the domain,
  plus the last depth at ``r(last - h)``. Where the baseline does not start at 0 damage, the
  jump at ``h`` is two knots ``STEP_M`` apart. ``h = 0`` gives the baseline points exactly.
* **FM2, perimeter wall of height H** (substations): ``r*(d) = 0`` for ``d <= H``, the baseline
  once overtopped (the water inside is the water outside). The step is two knots ``STEP_M``
  apart: ``(H, 0)`` and ``(H + STEP_M, r(H + STEP_M))`` (requirement FM2). A test reads both sides.
* **FM8, dry floodproofing of buildings to H above the first floor** (CH-32, ``f7-assumptions``),
  on a Hazus curve indexed by depth above the first floor ``x``:

  - ``"zero"`` (main case, as CH-32 is written): ``r*(x) = r(x)`` for ``x < 0`` (the part of the
    curve below the first floor, "basement", unchanged) **[P]**; ``r*(x) = 0`` for
    ``0 <= x <= H``; baseline once overtopped. Two steps of ``STEP_M``: ``(-STEP_M, r(-STEP_M))``
    to ``(0, 0)``, and ``(H, 0)`` to ``(H + STEP_M, r(H + STEP_M))``. Where ``r(0) > 0`` the curve
    drops at the first floor: it is not monotone, but it is never above the baseline.
  - ``"hold"`` (sensitivity, a reading for Yuri): below the first floor unchanged; between 0 and
    ``H`` held at ``r(0)``, the damage of water at the floor (what the sealed building takes from
    the water below its floor is kept); baseline once overtopped. Monotone where the baseline is.

  ``H = 0`` seals nothing (the interval ``0 <= x < H`` is empty): the baseline points are returned.
* **Basement fill** (citywide W3, WR-7; residential buildings with a basement), on a Hazus curve
  indexed by depth above the first floor ``x``: ``r*(x) = 0`` for ``x < 0`` (the filled basement
  takes no damage), the baseline from the first floor up **[P]** (agreed, citywide D-20; WR-7 as
  written: no source gives the filled building's curve). One step of ``STEP_M``: ``(-STEP_M, 0)`` to
  ``(0, r(0))``. The lowest point keeps its depth with ratio 0, so BD-3 with a basement now reads 0.

numpy only; no crc import.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

#: width of a step in a linearly interpolated table, metres (requirement FM2: one millimetre)
STEP_M = 0.001
#: FM1 heights, metres [P] (requirement FM1)
FM1_HEIGHTS_M = (0.3, 0.9)
#: FM2 wall height, metres [P] (requirement FM2)
FM2_HEIGHT_M = 1.2
#: FM8 height, metres: main case and sweep [P] (CH-32, f7-assumptions.md)
FM8_HEIGHT_M = 0.9
FM8_SWEEP_M = (0.3, 0.45, 0.6, 0.75, 0.9)
FM8_READINGS = ("zero", "hold")

Points = list[tuple[float, float]]


def _arrays(points: Sequence[Sequence[float]]) -> tuple[np.ndarray, np.ndarray]:
    xs = np.array([float(p[0]) for p in points])
    ys = np.array([float(p[1]) for p in points])
    if len(xs) < 2 or np.any(np.diff(xs) <= 0):
        raise ValueError("a curve needs at least two points with increasing depth")
    return xs, ys


def _at(xs: np.ndarray, ys: np.ndarray, x: float) -> float:
    return float(np.interp(x, xs, ys))


def _clean(knots: list[tuple[float, float]]) -> Points:
    """Sorted by depth; a repeated depth keeps its first value; checks strictly increasing."""
    out: Points = []
    for x, y in sorted(knots, key=lambda k: k[0]):
        if out and x == out[-1][0]:
            continue
        out.append((float(x), float(y)))
    xs = np.array([k[0] for k in out])
    if np.any(np.diff(xs) <= 0):
        raise ValueError("modified curve has non-increasing depths")
    return out


def raise_equipment(points: Sequence[Sequence[float]], h: float) -> Points:
    """FM1: damage at depth d becomes the baseline damage at d - h (0 below the baseline's 0)."""
    xs, ys = _arrays(points)
    if h < 0:
        raise ValueError("a raise height is not negative")
    if h == 0:
        return [(float(x), float(y)) for x, y in zip(xs, ys, strict=True)]
    if xs[0] != 0.0:
        raise ValueError("FM1 is for curves on depth above ground starting at 0 m")
    if 0 < h <= STEP_M and ys[0] > 0:
        raise ValueError(f"a raise height must exceed the step width {STEP_M} m on this curve")
    lo, hi = xs[0], xs[-1]
    if h >= hi - lo:
        return [(float(lo), 0.0), (float(hi), 0.0)]
    knots = [(lo, 0.0)]
    if ys[0] > 0:
        knots += [(h - STEP_M, 0.0), (h, float(ys[0]))]
    else:
        knots.append((h, float(ys[0])))
    knots += [(x + h, y) for x, y in zip(xs[1:], ys[1:], strict=True) if x + h < hi]
    knots.append((hi, _at(xs, ys, hi - h)))
    return _clean(knots)


def perimeter_wall(points: Sequence[Sequence[float]], height: float) -> Points:
    """FM2: zero damage at depths up to ``height``, the baseline once overtopped; the step is two
    knots ``STEP_M`` apart."""
    xs, ys = _arrays(points)
    if height < 0:
        raise ValueError("a wall height is not negative")
    lo, hi = xs[0], xs[-1]
    if height + STEP_M >= hi:
        return [(float(lo), 0.0), (float(hi), 0.0)]
    top = height + STEP_M
    knots = [(lo, 0.0), (height, 0.0), (top, _at(xs, ys, top))]
    knots += [(x, y) for x, y in zip(xs, ys, strict=True) if x > top]
    return _clean(knots)


def dry_floodproof(
    points: Sequence[Sequence[float]], height: float, reading: str = "zero"
) -> Points:
    """FM8 on a curve indexed by depth above the first floor (see the module text)."""
    if reading not in FM8_READINGS:
        raise ValueError(f"reading must be one of {FM8_READINGS}")
    xs, ys = _arrays(points)
    if height < 0:
        raise ValueError("a floodproofing height is not negative")
    if height == 0:
        return [(float(x), float(y)) for x, y in zip(xs, ys, strict=True)]
    lo, hi = xs[0], xs[-1]
    if not (lo < -STEP_M and height + STEP_M < hi):
        raise ValueError("FM8 needs a curve that runs below 0 and above H")
    r0 = _at(xs, ys, 0.0)
    held = 0.0 if reading == "zero" else r0
    below = [(x, y) for x, y in zip(xs, ys, strict=True) if x < -STEP_M]
    knots = list(below)
    if reading == "zero":
        knots.append((-STEP_M, _at(xs, ys, -STEP_M)))
    knots += [(0.0, held), (height, held)]
    top = height + STEP_M
    knots.append((top, _at(xs, ys, top)))
    knots += [(x, y) for x, y in zip(xs, ys, strict=True) if x > top]
    return _clean(knots)


def basement_fill(points: Sequence[Sequence[float]]) -> Points:
    """Basement fill: no damage below the first floor, the baseline from it up (see the module
    text)."""
    xs, ys = _arrays(points)
    lo, hi = xs[0], xs[-1]
    if not (lo < -STEP_M and hi > 0):
        raise ValueError("basement fill needs a curve that runs below and above the first floor")
    knots = [(x, 0.0) for x in xs if x < -STEP_M]
    knots += [(-STEP_M, 0.0), (0.0, _at(xs, ys, 0.0))]
    knots += [(x, y) for x, y in zip(xs, ys, strict=True) if x > 0]
    return _clean(knots)


def evaluate(points: Sequence[Sequence[float]], depth: np.ndarray | float) -> np.ndarray:
    """Linear interpolation of a table (for figures and tests; losses come from CRC)."""
    xs, ys = _arrays(points)
    return np.interp(np.asarray(depth, float), xs, ys)


#: Hazus occupancy classes that are residential (Hazus 7 Inventory TM Table 4-1: RES1 to RES6);
#: every other class (COM, IND, AGR, REL, GOV, EDU) is non-residential for FM8's second scope [P]
RESIDENTIAL_PREFIX = "RES"


def non_residential(occupancy: str | None) -> bool:
    """FM8's non-residential scope: a Hazus class outside RES1-RES6. RES4 (hotels) and RES6
    (nursing homes) stay residential, as Hazus files them; an empty class is not counted."""
    if not occupancy or occupancy != occupancy:
        return False
    return not str(occupancy).upper().startswith(RESIDENTIAL_PREFIX)
