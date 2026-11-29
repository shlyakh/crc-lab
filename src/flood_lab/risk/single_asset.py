"""FP10: re-run F6 and F7 for one substation and one raise height; regenerate its card and record.

    uv run --extra flood python -m flood_lab.risk.single_asset --height 0.6
    uv run --extra flood python -m flood_lab.risk.single_asset --site S-339711332 --height 0.45

The same route as F6 and F7, cut down to one site: the catalogue and the site's lead depth per run
(``event_loss.read_catalogue``, the per-run files of F4; the wall depths of the buildings are not
read), the dry threshold of F6, one CRC event-loss table per curve family of C-3 for that site
only (``event_loss.substation_tables`` on a one-row exposure table), the measure FM1 "raise by h"
as a modified table sent to CRC (``f7_run.impacts_for``), CRC's mean of the year's loss with and
without it, and the benefit-cost arithmetic of ``benefit_cost``. No measure cost is assumed.

Writes the card the page shows, ``site/flood/data/f11/rerun.json``, and the record
``site/flood/tests/records/f11-rerun.json``, then regenerates the gallery. The record's checks:
the baseline reproduces F6's committed expected annual loss and F7's, the avoided loss equals
F7's where the height is one F7 ran and lies between F7's neighbouring heights otherwise, no
year's loss rises, and the whole re-run takes under a minute (FP10).

Needs the cache (``data/cache/flood/f4/``); everything else is committed.
"""

# ruff: noqa: E402  (the clock starts before the heavy imports)
from __future__ import annotations

import time

#: the clock starts before the heavy imports (crc-framework, pandas), so they count in FP10's minute
T_START = time.perf_counter()

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import crc_framework as cf
import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.hazard import catalogue
from flood_lab.records import Check, Input, Parameter, Record, software
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import crc_adapter, f7_run
from flood_lab.risk import event_loss as el
from lab_common.io import write_json_atomic

CARD = paths.SITE / "data" / "f11" / "rerun.json"
RECORD_ID = "f11-rerun"
#: FP10: under a minute
BUDGET_S = 60.0
#: reproduction of the committed F6 and F7 figures, relative (CSV keeps 12 significant digits)
REPRODUCE_RTOL = 1e-9
#: F7's FM1 raise heights, the neighbours a new height is bracketed by
F7_HEIGHTS = tuple(h for _, kind, h in f7_run.SUB_MEASURES if kind == "FM1")
F6_SUBSTATIONS = paths.SITE / "data" / "f6" / "substations.csv"
F7_MEASURES = paths.SITE / "data" / "f7" / "substation_measures.csv"


def read_lead(root: Path, cat: el.Catalogue, site: str) -> np.ndarray:
    """The site's lead depth per catalogue run (metres), read from the per-run files without
    loading the buildings' wall depths."""
    out = []
    for label in cat.labels:
        with np.load(root / el.PER_RUN / f"{label}.npz", allow_pickle=False) as z:
            ids = [str(s) for s in z["site_ids"]]
            if site not in ids:
                raise ValueError(f"{label}: site {site} is not among {ids}")
            out.append(float(z["site_lead"][ids.index(site)]))
    return np.asarray(out, float)


def exceed(values: np.ndarray, mass: np.ndarray) -> list[list[float]]:
    """CRC's exceedance P(X > x) (its default) at every distinct value, as F7 computes it."""
    law = cf.Distribution.discrete(values.tolist(), mass.tolist())
    xs = np.unique(values)
    return [[float(x), float(p)] for x, p in zip(xs, law.exceedance(xs.tolist()), strict=True)]


def bracket(height: float, f7_avoided: dict[float, float]) -> tuple[float, float]:
    """The avoided loss F7 found at the F7 heights next to ``height``: raising further never
    avoids less, so a new height lies between its neighbours (above the highest: at least it)."""
    below = max((h for h in f7_avoided if h <= height), default=None)
    above = min((h for h in f7_avoided if h >= height), default=None)
    lo = f7_avoided[below] if below is not None else 0.0
    hi = f7_avoided[above] if above is not None else float("inf")
    return lo, hi


def run(site: str, height: float, root: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    cat = el.read_catalogue(root)
    lead = read_lead(root, cat, site)
    t_read = time.perf_counter() - t0
    exposures = el.read_exposures()
    one = exposures[exposures["LocNumber"] == site]
    if one.empty or one.iloc[0]["asset_type"] != "substation":
        raise ValueError(f"{site} is not a substation of exposures.csv")
    if not one.iloc[0]["curve_id"] or not np.isfinite(one.iloc[0]["value_mid_usd_2026"]):
        raise ValueError(f"{site} has no curve or no value: it is not in F6's sums")
    curves = crc_adapter.load()
    entries = curves["substation_curves"]
    mass = cat.weights / float(cat.m)
    wet = catalogue.WET_M
    depth = np.where(lead < wet, 0.0, lead)
    choice = el.substation_choice(one)[site]
    impacts = f7_run.impacts_for(entries, "FM1", height)
    life = bc.LIVES["FM1"]
    families: dict[str, Any] = {}
    yearly: dict[str, dict[str, np.ndarray]] = {}
    max_rise = 0.0
    for level in el.VALUE_LEVELS:
        col = f"value_{level}_usd_2026"
        base = el.substation_tables(
            cat, one, lead[:, None], [site], dry_below_m=wet, value_column=col
        )
        after = el.substation_tables(
            cat,
            one,
            lead[:, None],
            [site],
            dry_below_m=wet,
            value_column=col,
            impacts=impacts,
            label_suffix=f", FM1_h{height:g} (FP10)",
        )
        for fam in el.FAMILIES:
            a0, a1 = el.annual(base[fam]), el.annual(after[fam])
            y0 = np.asarray(a0.components[site], float)
            y1 = np.asarray(a1.components.get(site, np.zeros_like(y0)), float)
            max_rise = max(max_rise, float(np.max(y1 - y0)))
            e0 = f7_run.component_eal(a0, site)
            e1 = f7_run.component_eal(a1, site) if site in a1.components else 0.0
            value = float(one.iloc[0][col])
            row = families.setdefault(
                fam,
                {
                    "name": el.FAMILY_NAMES[fam],
                    "curve_id": choice[fam],
                    "levels": {},
                },
            )
            entry = {
                "value_usd": value,
                "eal_baseline": e0,
                "eal_measure": e1,
                "avoided_eal": e0 - e1,
                "avoided_eal_per_value": (e0 - e1) / value,
                "break_even": {
                    f"{r:g}|{y}": bc.break_even(e0 - e1, r, y)
                    for r in bc.RATES
                    for y in (life.main, life.low, life.high)
                },
            }
            row["levels"][level] = entry
            if level == "mid":
                yearly[fam] = {"baseline": y0, "measure": y1}
    t_crc = time.perf_counter() - t0 - t_read
    for fam, ys in yearly.items():
        families[fam]["exceedance"] = {
            "baseline": exceed(ys["baseline"], mass),
            "measure": exceed(ys["measure"], mass),
        }
    law = cf.Distribution.discrete(lead.tolist(), mass.tolist())
    outage = {
        name: float(np.asarray(law.exceedance([bc.outage_depth(kind, h)]), float)[0])
        for name, kind, h in (("baseline", "FM1", 0.0), ("measure", "FM1", height))
    }
    return {
        "site": site,
        "site_name": str(one.iloc[0].get("LocNumber")),
        "height_m": height,
        "measure": f"FM1 raise by {height:g} m",
        "catalogue": {"runs": len(cat.labels), "M": cat.m},
        "dry_threshold_m": wet,
        "depth": {
            "max_lead_m": float(lead.max()),
            "wet_share_of_years": float(mass[depth > 0].sum()),
            "exceedance": exceed(depth, mass),
        },
        "rates": list(bc.RATES),
        "rate_labels": {f"{r:g}": bc.RATE_LABEL[r] for r in bc.RATES},
        "life_y": {"main": life.main, "low": life.low, "high": life.high},
        "families": families,
        "outage": {"threshold_m": bc.OUTAGE_DEPTH_M, "annual_probability": outage},
        "max_rise_usd": max_rise,
        "seconds": {"read": round(t_read, 2), "crc": round(t_crc, 2)},
    }


def committed(site: str) -> tuple[dict[str, float], dict[tuple[str, str], float], dict]:
    """F6's EAL per family (mid), F7's baseline per family and level, F7's avoided per height."""
    f6 = pd.read_csv(F6_SUBSTATIONS)
    f6 = f6[f6.LocNumber == site]
    f6_eal = {r.family: float(r.eal_event_table) for r in f6.itertuples()}
    f7 = pd.read_csv(F7_MEASURES)
    f7 = f7[(f7.LocNumber == site) & (f7.kind == "FM1")]
    f7_base = {(r.family, r.value_level): float(r.eal_baseline) for r in f7.itertuples()}
    f7_avoided: dict[tuple[str, str], dict[float, float]] = {}
    for r in f7.itertuples():
        f7_avoided.setdefault((r.family, r.value_level), {})[float(r.height_m)] = float(
            r.avoided_eal
        )
    return f6_eal, f7_base, f7_avoided


def close(a: float, b: float) -> bool:
    return abs(a - b) <= REPRODUCE_RTOL * max(abs(a), abs(b), 1.0)


def record(card: dict[str, Any], root: Path, seconds: float) -> Record:
    site, h = card["site"], card["height_m"]
    f6_eal, f7_base, f7_avoided = committed(site)
    fam = card["families"]
    f6_diff = {f: fam[f]["levels"]["mid"]["eal_baseline"] - f6_eal[f] for f in fam if f in f6_eal}
    f6_ok = bool(f6_eal) and all(
        close(fam[f]["levels"]["mid"]["eal_baseline"], f6_eal[f]) for f in f6_eal
    )
    f7_ok = bool(f7_base) and all(
        close(fam[f]["levels"][lv]["eal_baseline"], v) for (f, lv), v in f7_base.items()
    )
    exact = any(abs(h - x) < 1e-12 for x in F7_HEIGHTS)
    worst = []
    in_bracket = True
    for (f, lv), per_h in f7_avoided.items():
        got = fam[f]["levels"][lv]["avoided_eal"]
        if exact:
            want = per_h[min(per_h, key=lambda x: abs(x - h))]
            ok = close(got, want)
            worst.append(abs(got - want))
        else:
            lo, hi = bracket(h, per_h)
            ok = (got >= lo or close(got, lo)) and (got <= hi or close(got, hi))
        in_bracket &= ok
    checks = [
        Check(
            "baseline reproduces F6 (FR4, FR5)",
            "expected annual loss of the site without a measure, mid value, each of the four "
            "curve families, equals site/flood/data/f6/substations.csv eal_event_table",
            f6_ok,
            {"families": len(f6_eal), "differences_usd": f6_diff},
            REPRODUCE_RTOL,
        ),
        Check(
            "baseline reproduces F7",
            "expected annual loss without a measure, every family and value level, equals "
            "site/flood/data/f7/substation_measures.csv eal_baseline",
            f7_ok,
            {"cases": len(f7_base)},
            REPRODUCE_RTOL,
        ),
        Check(
            "avoided loss agrees with F7 (FM1)",
            "at an F7 height: equal to F7's avoided EAL; at another height: between F7's "
            "avoided EAL at the neighbouring heights (raising further never avoids less)",
            in_bracket,
            {
                "height_m": h,
                "f7_heights_m": [x for x in F7_HEIGHTS],
                "mode": "equal" if exact else "between neighbours",
                "cases": len(f7_avoided),
                **({"max_abs_difference_usd": max(worst)} if worst else {}),
            },
            REPRODUCE_RTOL if exact else "F7 neighbours",
        ),
        Check(
            "no year's loss rises (FM6)",
            "loss with the measure minus loss without it, every synthetic year, family and value "
            "level, at most the rounding allowance of F7",
            card["max_rise_usd"] <= f7_run.RISE_ATOL,
            card["max_rise_usd"],
            f7_run.RISE_ATOL,
        ),
        Check(
            "re-run under a minute (FP10)",
            "wall-clock seconds from the module's first line (before its imports) to the card "
            "written (imports, reading the catalogue, CRC tables for 4 families x 3 value "
            "levels x 2 cases, the card)",
            seconds < BUDGET_S,
            round(seconds, 2),
            BUDGET_S,
        ),
    ]
    mid = {f: fam[f]["levels"]["mid"] for f in fam}
    numbers = {
        "site": site,
        "height_m": h,
        "N_catalogue_runs": card["catalogue"]["runs"],
        "M_synthetic_years": card["catalogue"]["M"],
        "max_lead_depth_m": card["depth"]["max_lead_m"],
        "wet_share_of_years": card["depth"]["wet_share_of_years"],
        "eal_baseline_mid_usd": {f: v["eal_baseline"] for f, v in mid.items()},
        "avoided_eal_mid_usd": {f: v["avoided_eal"] for f, v in mid.items()},
        "break_even_mid_7pct_30y_usd": {
            f: v["break_even"][f"{bc.FEMA_RATE:g}|{bc.LIVES['FM1'].main}"] for f, v in mid.items()
        },
        "outage_annual_probability": card["outage"]["annual_probability"],
        "seconds": round(seconds, 2),
    }
    inputs = [
        Input.of(root / el.SELECTION, root=root),
        Input.of(el.EXPOSURES, root=paths.ROOT),
        Input.of(crc_adapter.CURVES, root=paths.ROOT),
        Input.of(F6_SUBSTATIONS, root=paths.ROOT),
        Input.of(F7_MEASURES, root=paths.ROOT),
    ]
    life = bc.LIVES["FM1"]
    parameters = [
        Parameter("site", site, "I", "command line"),
        Parameter("raise_height_m", h, "P", "command line (FM1)"),
        Parameter("dry_threshold_m", card["dry_threshold_m"], "P", "catalogue.WET_M, F6"),
        Parameter("synthetic_years_M", card["catalogue"]["M"], "P", "RainyDay NYEARS, CH-19"),
        Parameter("discount_rate_fema", bc.FEMA_RATE, "S", "fema-bca discount_rate"),
        Parameter(
            "discount_rate_sensitivity_not_a_fema_rate",
            bc.SENSITIVITY_RATE,
            "P",
            "revoked OMB A-94 (2023), fema-bca alternative_rate",
        ),
        Parameter("life_FM1_y", [life.main, life.low, life.high], "P", bc.LIFE_NOTE),
        Parameter("replacement_value", "FD4 low/mid/high", "P", "exposures.csv value_tag P"),
    ]
    return Record(
        id=RECORD_ID,
        stage="F11",
        title=f"FP10 single-asset re-run: {card['site_label']}, raise {h:g} m",
        inputs=inputs,
        parameters=parameters,
        numbers=numbers,
        tables={},
        checks=checks,
        figures=[],
        software=software("pyarrow"),
        notes=[
            f"One site and one raise height through the F6 and F7 route (CRC tables, the "
            f"extension's yearly sums, CRC's mean); N = {card['catalogue']['runs']} catalogue "
            f"storms, one per synthetic year, M = {card['catalogue']['M']:,}. Replacement value, "
            "raise height and project life are placeholders [P]; no measure cost is assumed; "
            "3.1% is not a FEMA rate. Rain only: no river or coastal surge.",
            f"Command: {card['command']}. The card is site/flood/data/f11/rerun.json, shown on "
            "the flood page under 'Live re-run'.",
        ],
    )


def main(argv: list[str] | None = None) -> int:
    t0 = T_START
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site", default=f7_run.LEAD, help="substation LocNumber (default: lead)")
    ap.add_argument("--height", type=float, required=True, help="FM1 raise height, metres")
    ap.add_argument("--card", type=Path, default=CARD)
    ap.add_argument("--records", type=Path, default=paths.RECORDS)
    ap.add_argument("--no-gallery", action="store_true", help="do not regenerate the gallery")
    args = ap.parse_args(argv)
    if not 0 < args.height <= 6:
        ap.error("the raise height is in metres, above 0 and at most 6 (the tables' end)")
    root = el.root_default()
    card = run(args.site, args.height, root)
    names = pd.read_csv(el.ASSETS, low_memory=False).set_index("LocNumber")["LocName"]
    label = names.get(args.site)
    card["site_label"] = str(label) if isinstance(label, str) and label else args.site
    del card["site_name"]
    card["command"] = (
        "uv run --extra flood python -m flood_lab.risk.single_asset "
        f"--site {args.site} --height {args.height:g}"
    )
    card["software"] = software()
    card["seconds"]["total_to_card"] = round(time.perf_counter() - t0, 2)
    write_json_atomic(args.card, card, indent=1, sort_keys=True)
    seconds = time.perf_counter() - t0
    rec = record(card, root, seconds)
    rec.write(args.records)
    if not args.no_gallery:
        from flood_lab import gallery

        gallery.write()
    verdict = {True: "pass", False: "fail", None: "not judged"}[rec.passed]
    print(
        json.dumps(
            {
                "site": args.site,
                "height_m": args.height,
                "seconds_to_card": round(seconds, 2),
                "seconds_total": round(time.perf_counter() - t0, 2),
                "record": verdict,
            }
        )
    )
    return 0 if rec.passed else 1


if __name__ == "__main__":
    sys.exit(main())
