"""F9 step 4: the event-loss table extended by the emulator (FE4), with and without.

    uv run --extra flood python -m flood_lab.risk.f9_extend

**Event sets.** Every set holds one storm per synthetic year (RainyDay, M = 1,000 years) and is
summed by F6's own code (``event_loss``: dry threshold 0.05 m, rules BD-1 to BD-5, CRC's
``Impact.evaluate``, the four substation families; ``metrics.figures`` for EAL, VaR, CVaR and the
tools' 1 in T from CRC's distribution):

* ``solver``: F6's main case, the 150 solver runs with their block weights (recomputed here and
  checked equal to ``site/flood/data/f6/metrics.json``);
* ``extended``: all 1,000 years, each weight 1/1,000: the 150 run years keep the solver's depths,
  the 850 others take the emulator's (``emulator.predict``);
* ``emulator_all``: all 1,000 years from the emulator (no solver depth), to show what the
  emulator alone gives;
* ``emulator_on_runs``: the emulator on the 150 run years with the solver's weights, the like-for-
  like comparison with ``solver`` (in-sample for the 105 training storms);
* ``extended_more_years``: with the 5,000 further RainyDay years (``dataset.build_extra``), 150
  solver runs and 5,850 emulated years, each 1/6,000; a labelled sensitivity (Yuri, 2026-11-29);
* ``*_fixed_buildings``: the extended sets on the **fixed building set**, the buildings valid in the
  solver-only set (``fix_buildings``), so that more years do not drop more buildings under F6's
  failure rule and the difference from ``solver`` is the emulator's own.

**Bootstrap.** ``solver``'s interval is F6's (FR8: runs resampled within strata, 1,000 resamples,
seed 20261128, 5-95%). The extended set is resampled the same way with its strata (the 150 run
years, the 850 emulated years), so its interval holds the sampling error of the years, not the
emulator's error; the emulator's error is shown by ``emulator_on_runs`` against ``solver``.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from crc_event_loss import EventSet, YearWeights
from flood_lab import cache, paths
from flood_lab.hazard import catalogue
from flood_lab.risk import crc_adapter
from flood_lab.risk import event_loss as el
from flood_lab.risk import metrics as mx
from lab_common.io import write_json_atomic

PREDICT = "f9/predict"
OUT = paths.SITE / "data" / "f9"
#: the prediction folder of the record's main model set (Yuri's decision; CH-33: the single model
#: with dropout, ``eval``); every other folder is a comparison and is written to the cache
MAIN_TAG = "eval"
#: where a comparison's tables go (under the cache root): ``<COMPARE>/<tag>/extended.json``
COMPARE = "f9/extend"


def out_dir(tag: str, root: Path | None = None) -> Path:
    """``site/flood/data/f9/`` for the main model set, the cache for a comparison."""
    return OUT if tag == MAIN_TAG else (root or cache.root()) / COMPARE / tag


F6_METRICS = paths.SITE / "data" / "f6" / "metrics.json"


def make_catalogue(labels: list[str], weights: np.ndarray, strata: list[str], m: int, note: str):
    years = YearWeights(tuple(labels), tuple(float(w) / m for w in weights))
    events = EventSet.synthetic_years(
        {x: x for x in labels},
        years=years,
        description=note,
        provenance={"M": str(m), "years": str(len(labels))},
    )
    ranks = tuple(int(x.rsplit("_r", 1)[1]) for x in labels)
    return el.Catalogue(
        tuple(labels), np.asarray(weights, float), m, tuple(strata), ranks, events, ()
    )


def fix_buildings(cases: el.BuildingCases, keep: set[str]) -> int:
    """The fixed building set (Yuri, 2026-11-29): the buildings valid in the solver-only set stay in
    the sums, each failed case of theirs (a wet year with no curve, A-12, or a failed BD rule)
    counts
    as no loss instead of dropping the building; every other building stays out. Returns the number
    of (year, building) cases turned to no loss."""
    from flood_lab.risk import building_depth

    turned = 0
    for j, loc in enumerate(cases.locs):
        if loc in keep:
            failed = cases.case[:, j] == building_depth.Case.FAILED
            turned += int(failed.sum())
            cases.case[failed, j] = building_depth.Case.NO_LOSS
            cases.at[failed, j] = np.nan
            cases.reason[j] = ""
        elif not cases.reason[j]:
            cases.reason[j] = "left out of the solver-only set (fixed building set)"
    return turned


def portfolio(
    cat, buildings, exposures, walls, lead, site_ids, columns, curves, keep: set[str] | None = None
) -> dict[str, Any]:
    """F6's main case on one event set: figures per family, building EAL, annual totals. With
    ``keep``, on the fixed building set (``fix_buildings``)."""
    wet = catalogue.WET_M
    cases = el.building_cases(buildings, walls, columns, curves, dry_below_m=wet)
    turned = fix_buildings(cases, keep) if keep is not None else 0
    table, left_out = el.building_table(
        cat, buildings, cases, value_column="value_mid_used", label="buildings, main, value mid"
    )
    b_annual = el.annual(table)
    s_tables = el.substation_tables(
        cat, exposures, lead, site_ids, dry_below_m=wet, value_column="value_mid_usd_2026"
    )
    out: dict[str, Any] = {
        "years": len(cat.labels),
        "buildings_in_sums": len(b_annual.components),
        "buildings_left_out": len(left_out),
        "left_out": left_out,
        "fixed_building_set": keep is not None,
        "failed_cases_counted_as_no_loss": turned,
        "buildings_eal": mx.mean_of(b_annual.distribution()),
        "families": {},
        "totals": {},
    }
    for fam in el.FAMILIES:
        port = el.combine([b_annual, el.annual(s_tables[fam])], f"portfolio {fam}")
        fig = mx.figures(port)
        fig["levels"]["500"] = {
            "one_in_t_tools": mx.tools_level(port.totals, np.asarray(port.years.weights), 500)
        }
        out["families"][fam] = fig
        out["totals"][fam] = port.totals
        if fam == "low":
            out["exceedance_low"] = mx.exceedance_points(port)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="eval")
    ap.add_argument("--bootstrap", type=int, default=mx.BOOTSTRAP_N)
    ap.add_argument("--out", type=Path, default=None, help="default: out_dir(--tag)")
    args = ap.parse_args(argv)
    t0 = time.perf_counter()
    root = cache.root()
    args.out = args.out or out_dir(args.tag, root)
    cat = el.read_catalogue(root)
    fp = el.study_footprints(root)
    depths = el.read_depths(root, cat, fp["doitt_id"].tolist())
    exposures = el.read_exposures()
    detail = pd.read_csv(root / el.BUILDINGS_DETAIL, dtype=str)
    curves = crc_adapter.load()
    buildings = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
    buildings["value_mid_used"] = mx._valued(buildings, "mid")
    columns = el.wall_columns(depths.footprint_ids, detail, buildings["LocNumber"].tolist())

    with np.load(root / PREDICT / args.tag / "assets.npz") as z:
        e_labels = [str(s) for s in z["labels"]]
        e_walls = z["walls"].astype("float64")
        e_lead = z["lead"].astype("float64")
        if [str(s) for s in z["site_ids"]] != depths.site_ids:
            raise ValueError("emulated substation sites differ from F4's")
    if e_walls.shape[1] != depths.walls.shape[1]:
        raise ValueError("emulated walls are for another footprint set")
    pos = {x: i for i, x in enumerate(e_labels)}
    m = cat.m
    run_of = {x: i for i, x in enumerate(cat.labels)}

    sets: dict[str, tuple] = {}
    sets["solver"] = (cat, depths.walls, depths.lead)
    ext_walls = np.stack(
        [depths.walls[run_of[x]] if x in run_of else e_walls[pos[x]] for x in e_labels]
    )
    ext_lead = np.stack(
        [depths.lead[run_of[x]] if x in run_of else e_lead[pos[x]] for x in e_labels]
    )
    strata = ["run" if x in run_of else "emulated" for x in e_labels]
    ones = np.ones(len(e_labels))
    sets["extended"] = (
        make_catalogue(e_labels, ones, strata, m, "F9: 150 solver runs and 850 emulated years"),
        ext_walls,
        ext_lead,
    )
    sets["emulator_all"] = (
        make_catalogue(e_labels, ones, ["emulated"] * len(e_labels), m, "F9: 1,000 emulated years"),
        e_walls,
        e_lead,
    )
    idx = [pos[x] for x in cat.labels]
    sets["emulator_on_runs"] = (cat, e_walls[idx], e_lead[idx])
    extra = root / PREDICT / args.tag / "assets_extra.npz"
    if extra.exists():
        with np.load(extra) as z:
            x_labels = [str(s) for s in z["labels"]]
            x_walls, x_lead = z["walls"].astype("float64"), z["lead"].astype("float64")
        labels_all = e_labels + x_labels
        m_all = len(labels_all)
        sets["extended_more_years"] = (
            make_catalogue(
                labels_all,
                np.ones(m_all),
                strata + ["more"] * len(x_labels),
                m_all,
                f"F9: 150 solver runs and {m_all - 150:,} emulated years",
            ),
            np.vstack([ext_walls, x_walls]),
            np.vstack([ext_lead, x_lead]),
        )

    results: dict[str, Any] = {}
    for name, (c, w, lead) in sets.items():
        results[name] = portfolio(
            c, buildings, exposures, w, lead, depths.site_ids, columns, curves
        )
    # sensitivity (Yuri, 2026-11-29): the same sets on the solver-only set's buildings
    keep = set(buildings["LocNumber"]) - set(results["solver"]["left_out"])
    for name in ("extended", "extended_more_years"):
        if name in sets:
            c, w, lead = sets[name]
            results[f"{name}_fixed_buildings"] = portfolio(
                c, buildings, exposures, w, lead, depths.site_ids, columns, curves, keep
            )
            sets[f"{name}_fixed_buildings"] = sets[name]
    f6 = json.loads(F6_METRICS.read_text())
    same = {
        fam: abs(
            results["solver"]["families"][fam]["eal"]
            - f6["results"]["main"]["families"][fam]["eal"]
        )
        for fam in el.FAMILIES
    }
    boot = {"solver": {fam: f6["bootstrap"][fam]["interval"] for fam in el.FAMILIES}}
    for name in (
        "extended",
        "extended_more_years",
        "extended_fixed_buildings",
        "extended_more_years_fixed_buildings",
    ):
        if name not in sets:
            continue
        c_ext = sets[name][0]
        boot[name] = {
            fam: mx.bootstrap(
                results[name]["totals"][fam], c_ext.weights, c_ext.strata, n=args.bootstrap
            )["interval"]
            for fam in el.FAMILIES
        }
    # emulator on the held-out storms only: the run years of the test split, solver against emulator
    meta = json.loads((root / "f9" / "dataset" / "meta.json").read_text())
    test = {f"cat_r{r:04d}" for r in meta["splits"]["test"]}
    rows = []
    for name in ("solver", "emulator_on_runs"):
        tot = results[name]["totals"]["low"]
        rows.append(
            {
                "set": name,
                "test_storms_loss_sum": float(
                    sum(t for x, t in zip(cat.labels, tot, strict=True) if x in test)
                ),
                "test_storms_weighted_loss_per_year": float(
                    sum(
                        t * w
                        for x, t, w in zip(cat.labels, tot, cat.weights, strict=True)
                        if x in test
                    )
                    / m
                ),
            }
        )
    out = {
        "tag": args.tag,
        "generated_by": "flood_lab.risk.f9_extend",
        "currency": el.CURRENCY,
        "valuation_basis": el.VALUATION,
        "families": list(el.FAMILIES),
        "solver_equals_f6_eal_abs_diff": same,
        "results": {
            k: {kk: vv for kk, vv in v.items() if kk not in ("totals", "left_out")}
            for k, v in results.items()
        },
        "annual_totals_low": {k: v["totals"]["low"].tolist() for k, v in results.items()},
        "labels": {"solver": list(cat.labels), "extended": e_labels},
        "bootstrap": boot,
        "test_storms": rows,
        "seconds": round(time.perf_counter() - t0, 1),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.out / "extended.json", out, indent=1, default=float)
    print(
        json.dumps(
            {
                k: {f: round(v["families"][f]["eal"] / 1e6, 2) for f in el.FAMILIES}
                for k, v in results.items()
            }
        )
    )
    print(json.dumps({"solver_equals_f6": same, "seconds": out["seconds"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
