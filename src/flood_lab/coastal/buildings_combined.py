"""C11: rain plus coastal for the district's buildings, year by year (plan C11, FR-8).

* **Pairing.** Coastal year i of C10's table (``coastal_year_losses.csv``) carries the rain year it
  meets (C6's permutation, ``rain_year_id``); the rain year's loss is the rain study's district
  building total of that run. Rain and coastal are independent year by year (a default of the
  plan); the two losses are added.
* **Figures.** Every figure is the rain study's: ``risk.metrics.figures`` (CRC's expected annual
  loss, VaR and CVaR at ``metrics.RETURN_PERIODS`` and the tools' 1-in-T) on equally weighted
  synthetic years, and ``risk.metrics.bracket_figures`` (full dependence, the pairing's own figure
  and independence by resampling) with two components, rain and coastal.
* **Concentration.** Shares of a per-building expected annual loss by group, by MapPLUTO lot and
  for the largest buildings (``buildings_loss.top_share``).
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from crc_event_loss import AnnualLosses, AnnualMeasure, YearWeights
from flood_lab.risk import event_loss as el
from flood_lab.risk import metrics as mx

HAZARDS = ("rain", "coastal", "combined")


def annual(
    values,
    label: str,
    *,
    weights=None,
    ids=None,
    components: dict[str, np.ndarray] | None = None,
) -> AnnualLosses:
    """An ``AnnualLosses`` of one value per year; equally weighted unless ``weights`` are given
    (they must add to 1)."""
    v = np.asarray(values, float)
    n = v.size
    w = np.full(n, 1.0 / n) if weights is None else np.asarray(weights, float)
    names = tuple(str(i) for i in (range(n) if ids is None else ids))
    return AnnualLosses(
        measure=AnnualMeasure.AGGREGATE,
        years=YearWeights(names, tuple(float(x) for x in w)),
        totals=v,
        components=components if components is not None else {label: v},
        currency=el.CURRENCY,
        valuation_basis=el.VALUATION,
        label=label,
        diagnostics=(),
    )


def combined_figures(rain, coastal, *, brackets: bool = False) -> dict[str, Any]:
    """Figures of rain, coastal and their year-by-year sum over the same equally weighted years;
    with ``brackets``, the rain study's brackets of the sum (components rain and coastal)."""
    r = np.asarray(rain, float)
    c = np.asarray(coastal, float)
    if r.shape != c.shape:
        raise ValueError("one rain and one coastal value per year")
    out = {
        "rain": mx.figures(annual(r, "rain")),
        "coastal": mx.figures(annual(c, "coastal")),
    }
    both = annual(r + c, "combined", components={"rain": r, "coastal": c})
    out["combined"] = mx.figures(both)
    if brackets:
        out["brackets"] = mx.bracket_figures(both)
    return out


def sum_rule_gap(out: dict[str, Any]) -> float:
    """|combined EAL - (rain EAL + coastal EAL)| as a share of the combined EAL."""
    c = out["combined"]["eal"]
    gap = abs(c - out["rain"]["eal"] - out["coastal"]["eal"])
    return gap / c if c else gap


def var_below_part(out: dict[str, Any]) -> int:
    """Levels at which the combined VaR (CRC) lies below either part's."""
    bad = 0
    for t in mx.RETURN_PERIODS:
        c = out["combined"]["levels"][str(t)]["var_crc"]
        for part in ("rain", "coastal"):
            bad += int(c < out[part]["levels"][str(t)]["var_crc"])
    return bad


FIGURE_KEYS = ("var_crc", "cvar_crc", "one_in_t_tools")


def figure_difference(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Largest absolute difference, USD, between two sets of ``metrics.figures``."""
    diffs = [abs(a["eal"] - b["eal"])]
    for t in mx.RETURN_PERIODS:
        for k in FIGURE_KEYS:
            diffs.append(abs(a["levels"][str(t)][k] - b["levels"][str(t)][k]))
    return float(max(diffs))


def pairing_faults(used_ids, run_ids, weights) -> int:
    """Rain years used more or fewer times than their run's weight (in years), summed over runs:
    0 when the pairing uses every rain year once."""
    used = Counter(used_ids)
    want = {i: int(round(w)) for i, w in zip(run_ids, weights, strict=True)}
    keys = set(used) | set(want)
    return int(sum(abs(used.get(k, 0) - want.get(k, 0)) for k in keys))


def shares_by(eal, groups) -> dict[str, dict[str, Any]]:
    """Expected annual loss per group, its share of the total, buildings and buildings with a
    loss; groups in order of loss."""
    e = np.asarray(eal, float)
    g = np.asarray(groups, dtype=object)
    total = float(e.sum())
    out = {}
    for key in dict.fromkeys(g.tolist()):
        m = g == key
        s = float(e[m].sum())
        out[str(key)] = {
            "buildings": int(m.sum()),
            "buildings_with_loss": int((e[m] > 0).sum()),
            "eal_usd": s,
            "share": s / total if total else 0.0,
        }
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["eal_usd"]))


def lot_share(eal, lots, lot) -> dict[str, Any]:
    """Share of the expected annual loss on one MapPLUTO lot (BBL)."""
    e = np.asarray(eal, float)
    v = np.asarray(lots, float)
    m = np.isfinite(v) & (v == float(lot))
    total = float(e.sum())
    s = float(e[m].sum())
    return {
        "lot_bbl": str(int(lot)),
        "buildings": int(m.sum()),
        "buildings_with_loss": int((e[m] > 0).sum()),
        "eal_usd": s,
        "total_usd": total,
        "share": s / total if total else 0.0,
    }


def exceedance(values) -> dict[str, np.ndarray]:
    """Equally weighted years ranked: the loss of rank k of n at return period n / k (years with
    a loss only)."""
    v = np.sort(np.asarray(values, float))[::-1]
    n = v.size
    t = n / np.arange(1, n + 1)
    pos = v > 0
    return {"loss": v[pos], "return_period_y": t[pos]}
