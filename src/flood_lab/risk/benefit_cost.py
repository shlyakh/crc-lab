"""F7: present value, break-even cost and benefit-cost ratio of a measure (FM4, FM7; CH-32).

No measure cost is assumed (``f7-assumptions.md``): the result is the **break-even cost**, the
present value of the avoided expected annual loss over the project life, which is the largest cost
at which the benefit-cost ratio is still 1; the ratio at any cost ``C`` is ``break_even / C``.

* Present value of a constant annual benefit ``B`` received at the end of each of ``L`` years at
  rate ``r``: ``B * (1 - (1 + r) ** -L) / r`` (the uniform-series present-worth factor; at r = 0,
  ``B * L``).
* Rates: 7% is FEMA's required rate since 2025-04-08 **[S]** (facts file ``fema-bca``); 3.1% is the
  revoked 2023 OMB A-94 rate, kept as a sensitivity and always labelled **"not a FEMA rate"**.
* Project lives are working assumptions **[P]** (``f7-assumptions.md``), swept.
* **Ratio across synthetic years (FM4).** A project life of ``L`` years is drawn from the
  catalogue's synthetic years with replacement, each year with its mass (weight / M); the
  present value of the avoided losses of the drawn years, divided by the break-even cost, is
  the ratio the measure would have returned at the break-even cost in that life (mean 1). Its
  distribution's figures come from CRC (``Distribution.empirical``); the draw is done here.

numpy only, apart from ``ratio_distribution`` (crc_framework).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

#: FEMA's discount rate since 2025-04-08 [S] (fema-bca, discount_rate)
FEMA_RATE = 0.07
#: the revoked 2023 OMB A-94 rate [S as a value], used here as a sensitivity only [P]
SENSITIVITY_RATE = 0.031
RATES = (FEMA_RATE, SENSITIVITY_RATE)
RATE_LABEL = {FEMA_RATE: "7% (FEMA)", SENSITIVITY_RATE: "3.1% (not a FEMA rate)"}


@dataclass(frozen=True)
class Life:
    """A project life: main case and sweep, years [P] (f7-assumptions.md)."""

    main: int
    low: int
    high: int


#: f7-assumptions.md, "Project useful life" [P], pending Yuri's reading of the BCA Reference
#: Guide Appendix D and FEMA P-1037
LIVES = {
    "FM1": Life(30, 15, 50),
    "FM2": Life(50, 30, 50),
    "FM8": Life(20, 15, 30),
}
LIFE_NOTE = "assumption pending Yuri's reading of the BCA Reference Guide Appendix D and P-1037"


def annuity_factor(rate: float, years: float) -> float:
    """Present value of 1 a year, paid at the end of each of ``years`` years, at ``rate``."""
    if years < 0:
        raise ValueError("a life is not negative")
    if rate == 0:
        return float(years)
    return float((1 - (1 + rate) ** (-years)) / rate)


def break_even(avoided_eal: float, rate: float, years: float) -> float:
    """The largest cost at which BCR = 1: the present value of the avoided expected annual loss."""
    return avoided_eal * annuity_factor(rate, years)


def bcr(avoided_eal: float, cost: np.ndarray | float, rate: float, years: float) -> np.ndarray:
    """Benefit-cost ratio at ``cost`` (FM4): present value of avoided EAL / cost."""
    c = np.asarray(cost, float)
    if np.any(c <= 0):
        raise ValueError("a cost is positive")
    return break_even(avoided_eal, rate, years) / c


def life_draws(
    avoided_by_year: np.ndarray,
    mass: np.ndarray,
    rate: float,
    years: int,
    *,
    draws: int,
    seed: int,
) -> np.ndarray:
    """Present value of the avoided losses of ``draws`` project lives of ``years`` years, each
    year drawn with replacement from the synthetic years by their mass (summing to 1)."""
    p = np.asarray(mass, float)
    if abs(p.sum() - 1) > 1e-9:
        raise ValueError("year masses sum to 1")
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(p), size=(draws, years), replace=True, p=p / p.sum())
    discount = (1 + rate) ** -np.arange(1, years + 1)
    return np.asarray(avoided_by_year, float)[idx] @ discount


def ratio_distribution(pv_draws: np.ndarray, break_even_cost: float) -> dict[str, float]:
    """Figures of the ratio ``pv / break_even`` across drawn lives, from CRC."""
    import crc_framework as cf

    if break_even_cost <= 0:
        return {"share_zero": 1.0}
    ratio = np.asarray(pv_draws, float) / break_even_cost
    law = cf.Distribution.empirical(ratio)
    out = {f"q{int(q * 100):02d}": float(law.quantile(q)) for q in (0.05, 0.25, 0.5, 0.75, 0.95)}
    mean = law.statistics(metrics=[cf.Statistic.MEAN]).values[cf.Statistic.MEAN]
    out["mean"] = float(mean.value)
    out["share_zero"] = float(np.mean(ratio == 0))
    out["share_below_1"] = float(np.mean(ratio < 1))
    return out


#: Hazus functional depth of a substation, 4 ft [S] (Hazus 7.0 Inventory TM Table 9-13, p. 9-17;
#: CH-25), out of service when the depth exceeds it by 0.1 ft (Flood TM §9.4.2) [S]; caveat:
#: Hazus 7 does not analyse substations in flood ("mapping only")
FUNCTIONAL_DEPTH_M = 4 * 0.3048
OUT_MARGIN_M = 0.1 * 0.3048
OUTAGE_DEPTH_M = FUNCTIONAL_DEPTH_M + OUT_MARGIN_M


def outage_depth(measure: str, height: float) -> float:
    """Depth above ground at the site beyond which the substation is out (FM5 with the Hazus
    threshold): raised equipment (FM1) needs ``h`` more water; behind a wall (FM2) the water must
    first overtop the wall, after which it stands at the outside depth."""
    if measure == "FM1":
        return OUTAGE_DEPTH_M + height
    if measure == "FM2":
        return max(OUTAGE_DEPTH_M, height)
    if measure == "baseline":
        return OUTAGE_DEPTH_M
    raise ValueError(f"no outage rule for {measure}")
