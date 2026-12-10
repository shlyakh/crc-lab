"""W3: two measures and their break-even cost, citywide (requirements WR-7, WR-8; D-15).

A measure changes the damage curve, never the depth (the ``risk.measures`` contract): every curve
of ``curves.json`` is modified, the engine of W1 and W2 runs again on the modified curves for the
buildings in the measure's scope, and the avoided expected annual damage ratio is the baseline's
less the measure's. Break-even cost (``risk.benefit_cost.break_even``) is the present value of the
avoided expected annual loss at FEMA's 7% rate [S] over the main project life [P]; no measure cost
is assumed (``f7-assumptions.md``). Costs for display are in ``MEASURE_COSTS`` (``measures.csv``).

* ``fill``: basement fill (``risk.measures.basement_fill``), residential buildings (Hazus RES*)
  with a basement. Life ``FILL_LIFE`` [P] (amendment A-7).
* ``dfp3ft``: dry floodproofing to 3 ft above the first floor (``risk.measures.dry_floodproof``,
  FM8, reading "zero"), non-residential buildings (``risk.measures.non_residential``). Life
  ``LIVES["FM8"]`` [P].

FM8 "zero" drops the curve at the first floor, so a deeper class can read less damage than a
shallower one; for the per-year integration the measure's damage is carried forward over
severity as a running maximum [P] (agreed, D-20; ``measure_<m>_damage_carried`` marks where
that changed a value): the deeper flood does at least the shallower one's damage.

Rain uses the baseline frequencies (``engine.BASELINE``); storm tide is computed separately on the
central level and never added to rain (requirements section 3).
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from flood_lab.citywide import engine
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import measures as fm

#: FEMA's discount rate since 2025-04-08 [S] (fema-bca)
RATE = bc.FEMA_RATE
#: amendment A-7 [P] (agreed placeholder, D-20)
FILL_LIFE = bc.Life(30, 15, 50)
FILL_LIFE_NOTE = (
    "same as FM1; agreed placeholder (D-20), pending Yuri's reading of the BCA Reference Guide"
)
#: D-15: 3 ft above the first floor, m (3 x 0.3048, exact)
DFP_HEIGHT_M = 3 * 0.3048


@dataclass(frozen=True)
class Measure:
    name: str
    title: str
    life: bc.Life
    life_note: str
    modify: Callable[[list[list[float]]], list[tuple[float, float]]]
    scope: str


MEASURES = (
    Measure(
        "fill",
        "Basement fill",
        FILL_LIFE,
        FILL_LIFE_NOTE,
        fm.basement_fill,
        "residential (Hazus RES1-RES6) with a basement",
    ),
    Measure(
        "dfp3ft",
        "Dry floodproofing to 3 ft (FM8)",
        bc.LIVES["FM8"],
        bc.LIFE_NOTE,
        lambda p: fm.dry_floodproof(p, DFP_HEIGHT_M, "zero"),
        "non-residential (Hazus class outside RES1-RES6)",
    ),
)

#: requirements section 6, for display only (``measures.csv``); never used in a figure
MEASURE_COSTS = (
    {
        "measure": "fill",
        "title": "Basement fill with flood vents",
        "low": 8500,
        "high": 30000,
        "unit": "USD per home",
        "source": "FloodHelpNY, flood retrofits",
        "url": "https://floodhelpny.org/en/flood-retrofits",
        "year": "current (requirements section 6, research of 7 Dec 2026)",
        "note": "",
    },
    {
        "measure": "dfp3ft",
        "title": "Dry floodproofing, flood shields",
        "low": 24,
        "high": 77,
        "unit": "USD per sq ft of opening (wood to metal)",
        "source": "FEMA 259 (2001) as reproduced by STC Planning",
        "url": "https://www.stcplanning.org/wp-content/uploads/2020/09/"
        "FProof_10_Financial_Considerations.pdf",
        "year": "2001",
        "note": "2001 prices, not inflated: indicative only",
    },
)


def applies(records: pd.DataFrame) -> dict[str, np.ndarray]:
    occ = records["occ"].fillna("").astype(str)
    return {
        "fill": (occ.str.startswith(fm.RESIDENTIAL_PREFIX) & (records["bs"] == "Y")).to_numpy(),
        "dfp3ft": occ.map(fm.non_residential).to_numpy(bool),
    }


def modified_curves(curves: dict[str, Any], modify) -> dict[str, Any]:
    """Every curve of ``curves.json`` through ``modify``; assignments unchanged."""
    out = copy.deepcopy(curves)
    for c in out["curves"].values():
        pts = [[x, r] for x, r in zip(c["depth_m"], c["ratio"], strict=True)]
        new = modify(pts)
        c["depth_m"] = [float(x) for x, _ in new]
        c["ratio"] = [float(r) for _, r in new]
    return out


def annuity(measure: Measure) -> float:
    """Break-even cost per unit of avoided expected annual loss: 7%, main life."""
    return bc.annuity_factor(RATE, measure.life.main)


def run(
    records: pd.DataFrame,
    year: pd.DataFrame,
    coast: pd.DataFrame | None,
    curves: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Per building and measure: ``measure_<m>_applies``, avoided rain EAL ratio low and high
    (baseline frequencies) and avoided storm-tide EAL ratio (central); NaN outside the scope or
    where the baseline has no figure."""
    curves = engine.read_curves() if curves is None else curves
    scope = applies(records)
    out = pd.DataFrame(index=records.index)
    for m in MEASURES:
        hit = scope[m.name]
        out[f"measure_{m.name}_applies"] = hit
        mc = modified_curves(curves, m.modify)
        sub = records[hit]
        storm = engine.rain_per_storm(sub, mc)
        after = engine.rain_per_year(storm, (engine.BASELINE,), carry_damage=True)
        out[f"measure_{m.name}_damage_carried"] = False
        out.loc[hit, f"measure_{m.name}_damage_carried"] = after["rain_damage_carried"].to_numpy()
        for end in ("low", "high"):
            col = f"measure_{m.name}_avoided_eal_ratio_{end}"
            out[col] = np.nan
            before = year.loc[hit, f"rain_eal_ratio_{end}"].to_numpy(float)
            out.loc[hit, col] = before - after[f"rain_eal_ratio_{end}"].to_numpy(float)
        col = f"measure_{m.name}_avoided_coast_eal_ratio"
        out[col] = np.nan
        if coast is not None:
            coastal = hit & (records["fz"].to_numpy(int) > 0)
            if coastal.any():
                c_after = engine.coast_per_year(records[coastal], mc, bands=("central",))
                before = coast.loc[coastal, "coast_eal_ratio"].to_numpy(float)
                out.loc[coastal, col] = before - c_after["coast_eal_ratio"].to_numpy(float)
    return out


def avoided_rain(
    records: pd.DataFrame, modify, curves: dict[str, Any] | None = None
) -> pd.DataFrame:
    """A measure of one's own (``modify``: curve points -> points on the same domain, the
    ``risk.measures`` contract) on the given buildings: baseline and after-measure rain EAL ratio
    (baseline frequencies, low and high) through the engine, the avoided ratio, and
    ``damage_carried`` where the running maximum of damage changed a value. For the notebook."""
    curves = engine.read_curves() if curves is None else curves
    before = engine.rain_per_year(engine.rain_per_storm(records, curves), (engine.BASELINE,))
    storm = engine.rain_per_storm(records, modified_curves(curves, modify))
    after = engine.rain_per_year(storm, (engine.BASELINE,), carry_damage=True)
    out = pd.DataFrame(index=records.index)
    out["bin"] = records["bin"]
    for end in ("low", "high"):
        b = before[f"rain_eal_ratio_{end}"]
        a = after[f"rain_eal_ratio_{end}"]
        out[f"before_{end}"], out[f"after_{end}"], out[f"avoided_{end}"] = b, a, b - a
    out["damage_carried"] = after["rain_damage_carried"]
    return out


def costs_csv() -> str:
    cols = ("measure", "title", "low", "high", "unit", "source", "url", "year", "note")
    return pd.DataFrame(list(MEASURE_COSTS), columns=list(cols)).to_csv(index=False)
