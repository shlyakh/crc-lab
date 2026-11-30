"""An illustration for one insured framing (F8; `docs/flood/reports/F8-insured-framings.md`).

**Framing: a community recovery fund**, after the New York pilot as its sponsors reported it: the
payout funds emergency cash grants to households after a flood. Swiss Re's case study reports
"up to USD 1.1 million in emergency funding" and household grants "of up to USD 15,000"; the
sponsor's report (EDF, October 2023) a "10-step trigger that increases in increments of $100,000
up to a maximum payout of $1.1 million" (facts ``nyc-parametric-pilot``). Here those two figures
replace the placeholder limit and give the year's need, **for illustration only**:

* **limit** = $1.1 M (the pilot's reported maximum), on the lab's own payout structure (10% of
  the limit at the trigger, linear to the limit at the 100-year level; the pilot's own 10 steps are
  not public in detail);
* **need of a year** = $15,000 (the reported maximum grant) x the residential buildings (Hazus
  occupancy RES*) in the study area whose wall depth reaches 0.3 m in that year's run; a building is
  not a household and not every household would qualify, so this is an illustrative scale, not an
  estimate of grants;
* a **need year** is one whose need reaches its own 25-year level, as the loss year of the main
  case.

Nothing here replaces the main case; the record and the report label it an illustration.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab.risk import event_loss as el
from flood_lab.triggers import indices as ix
from flood_lab.triggers import pricing as pr

LIMIT_USD = 1_100_000.0
GRANT_USD = 15_000.0
#: wall depth at which a residential building counts towards the need, metres (illustrative)
NEED_DEPTH_M = 0.3


def residential_wet_per_run(root: Path) -> tuple[pd.Series, int]:
    """Residential buildings with wall depth >= NEED_DEPTH_M in each solver run (label index)."""
    cat = el.read_catalogue(root)
    fp = el.study_footprints(root)
    depths = el.read_depths(root, cat, fp["doitt_id"].tolist())
    exposures = el.read_exposures()
    detail = pd.read_csv(root / el.BUILDINGS_DETAIL, dtype=str)
    res = exposures[
        (exposures["asset_type"] == "building")
        & exposures["occupancy"].astype(str).str.startswith("RES")
    ]
    cols = el.wall_columns(depths.footprint_ids, detail, res["LocNumber"].tolist())
    cols = cols[cols >= 0]
    walls = depths.walls[:, cols]
    counts = (np.nan_to_num(walls) >= NEED_DEPTH_M).sum(axis=1)
    return pd.Series(counts, index=list(cat.labels), name="residential_wet"), int(len(cols))


def illustration(root: Path, solver: pd.DataFrame, trig: dict, n: int = 500) -> dict:
    wet, n_res = residential_wet_per_run(root)
    df = solver.copy()
    df["residential_wet"] = df["label"].map(wet).to_numpy()
    need = df["residential_wet"].to_numpy() * GRANT_USD
    w = df["weight_years"].to_numpy()
    strata = df["stratum"].to_numpy()
    need_level = pr.level(need, w, pr.ATTACH_T)
    out = {
        "framing": "community recovery fund (illustration)",
        "limit_usd": LIMIT_USD,
        "grant_usd": GRANT_USD,
        "need_depth_m": NEED_DEPTH_M,
        "residential_buildings_read": n_res,
        "expected_need_usd": float((w * need).sum() / w.sum()),
        "need_year_level_usd": need_level,
        "need_100y_usd": pr.level(need, w, pr.EXHAUST_T),
        "indices": {},
    }
    for k in ix.INDICES:
        t = trig[k]
        tt = pr.Trigger(t["attachment"], t["exhaustion_100y"], t["attachment_rule"], 0, 0)
        pay = pr.payout(df[k].to_numpy(), tt, LIMIT_USD)
        m = pr.money_metrics(pay, need, w, need_level)
        boots: dict[str, list] = {key: [] for key in m}
        for i, ww in pr.resamples(w, strata, n):
            for key, val in pr.money_metrics(pay[i], need[i], ww, need_level).items():
                boots[key].append(val)
        out["indices"][k] = {**m, "intervals": {key: pr.interval(v) for key, v in boots.items()}}
    return out
