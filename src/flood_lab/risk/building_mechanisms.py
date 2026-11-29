"""How the buildings' expected annual loss arises: which rule reads the curve, year by building.

    uv run --extra flood python -m flood_lab.risk.building_mechanisms

Reads the F4 per-run wall depths from the cache exactly as F6 does (``event_loss.read_catalogue``,
``read_depths``, ``wall_columns``, ``building_cases`` with the main dry threshold), and splits
each building-year that is read into one of three mechanisms:

* ``bd3_floor``: the depth above first floor is below the curve's lowest point (−4 ft) and the
  building has a basement, so BD-3 reads the curve at that point (a placeholder rule [P]);
* ``curve_basement``: read on the curve itself, building with a basement;
* ``curve_no_basement``: read on the curve itself, building without a basement.

Loss per building-year is the curve's ratio (linear between points, as ``Impact.tabulated``)
times the mid value; the expected annual loss is the weighted sum over runs divided by M. The
split is reported as shares of the buildings' EAL, with the total, which must reproduce F6's
``results.main.buildings_eal``. Also: weighted percentiles of the wall depth over wet
building-years (depth at or above the dry threshold, buildings in the sums).

Writes ``site/flood/data/f6/building_mechanisms.json`` (committed; the page reads it).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.hazard import catalogue
from flood_lab.risk import building_depth, crc_adapter
from flood_lab.risk import event_loss as el
from lab_common.io import write_text_atomic

OUT = paths.SITE / "data" / "f6" / "building_mechanisms.json"
MECHANISMS = {
    "bd3_floor": "read at the curve's lowest point, −4 ft (BD-3, basement, water below it) [P]",
    "curve_basement": "read on the curve, building with a basement",
    "curve_no_basement": "read on the curve, building without a basement",
}
PERCENTILES = (50, 90, 99)


def weighted_percentile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    """The smallest value whose cumulative weight reaches q% of the total (no interpolation)."""
    order = np.argsort(values, kind="stable")
    cum = np.cumsum(weights[order])
    k = int(np.searchsorted(cum, q / 100 * cum[-1], side="left"))
    return float(values[order][min(k, len(values) - 1)])


def compute(root: Path) -> dict[str, Any]:
    cat = el.read_catalogue(root)
    fp = el.study_footprints(root)
    depths = el.read_depths(root, cat, fp["doitt_id"].tolist())
    exposures = el.read_exposures()
    detail = pd.read_csv(root / el.BUILDINGS_DETAIL, dtype=str)
    curves = crc_adapter.load()
    buildings = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
    columns = el.wall_columns(depths.footprint_ids, detail, buildings["LocNumber"].tolist())
    cases = el.building_cases(buildings, depths.walls, columns, curves, dry_below_m=catalogue.WET_M)
    points = {c["id"]: np.asarray(c["points"], float) for c in curves["building_curves"]}
    w, m = cat.weights, float(cat.m)
    in_sums = np.array([r == "" for r in cases.reason]) & (buildings["curve_id"] != "").to_numpy()
    value = buildings["value_mid_usd_2026"].to_numpy(float)
    ffh = buildings["ffh_m"].to_numpy(float)
    basement = buildings["basement"].to_numpy(object)
    eal = dict.fromkeys(MECHANISMS, 0.0)
    years = dict.fromkeys(MECHANISMS, 0.0)
    for j in np.flatnonzero(in_sums):
        read = cases.case[:, j] == building_depth.Case.READ
        if not read.any():
            continue
        p = points[buildings.at[j, "curve_id"]]
        ratio = np.interp(cases.at[read, j], p[:, 0], p[:, 1])
        loss = ratio * value[j] * w[read] / m
        floor = (cases.depth[read, j] - ffh[j]) < p[0, 0]
        kind = np.where(
            floor, "bd3_floor", "curve_basement" if basement[j] == "Y" else "curve_no_basement"
        )
        for k in MECHANISMS:
            eal[k] += float(loss[kind == k].sum())
            years[k] += float((w[read][kind == k]).sum() / m)
    total = sum(eal.values())
    # wall depth over wet building-years of buildings in the sums, weighted by the run weights
    d = cases.depth[:, in_sums]
    wet = np.isfinite(d) & (d >= catalogue.WET_M)
    ww = np.broadcast_to(w[:, None], d.shape)[wet]
    dv = d[wet]
    return {
        "generated_by": "python -m flood_lab.risk.building_mechanisms",
        "buildings_in_sums": int(in_sums.sum()),
        "eal_total_usd": total,
        "mechanisms": {
            k: {
                "label": MECHANISMS[k],
                "eal_usd": eal[k],
                "share": eal[k] / total,
                "building_years": years[k],
            }
            for k in MECHANISMS
        },
        "wet_building_years": {
            "count": int(wet.sum()),
            "weighted_by": "run weights (years each run stands for)",
            "dry_threshold_m": catalogue.WET_M,
            "percentiles_m": {
                str(q): weighted_percentile(dv, np.asarray(ww, float), q) for q in PERCENTILES
            },
        },
        "depth_rule": "D-1: deepest 1 m pixel in a 2 m band around the footprint (at_assets)",
    }


def _round(x: Any) -> Any:
    if isinstance(x, float):
        return float(f"{x:.10g}")
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    return x


def main() -> int:
    out = _round(compute(el.root_default()))
    write_text_atomic(OUT, json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(paths.ROOT)}")
    for k, v in out["mechanisms"].items():
        print(f"  {k}: {100 * v['share']:.1f}% (${v['eal_usd']:,.0f})")
    print(f"  total ${out['eal_total_usd']:,.0f}; wall depth {out['wet_building_years']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
