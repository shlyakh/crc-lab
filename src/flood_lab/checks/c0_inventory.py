"""C0: the rain-only result reproduces before anything coastal is built (plan C0, FR-7).

    uv run --extra flood python -m flood_lab.checks.c0_inventory [--write-fixture]

Runs ``risk.single_asset.run`` for the four named substations on the 150-run catalogue and
compares it with what F7 committed (``site/flood/data/f7``) and with the fixture
``coastal/data/rain_regression.json``, which later coastal stages test against (FR-7: the rain-only
numbers do not change). ``--write-fixture`` writes the fixture from this run; it is done once.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from flood_lab import paths
from flood_lab.records import Check, Input, Parameter, Record
from lab_common.io import write_json_atomic

FIXTURE = Path(__file__).resolve().parents[1] / "coastal" / "data" / "rain_regression.json"
INVENTORY = paths.DOCS / "coastal_c0_inventory.md"
#: the four substations of the coastal study, in the order of its tables
SITES = {
    "S-339711332": "Farragut",
    "S-383102724": "Hudson Avenue",
    "S-383110539": "Plymouth",
    "S-250386730": "Water Street",
}
LEAD = "S-383102724"
#: the plan's figures for the lead site (C0 test): wet in 3.3% of years, deepest water 0.50 m
PLAN_WET_SHARE = 0.033
PLAN_DEEPEST_M = 0.50
HEIGHT_M = 0.9
RTOL = 1e-9


def measure(root: Path) -> dict:
    from flood_lab.risk import single_asset as sa

    out = {}
    for site in SITES:
        card = sa.run(site, HEIGHT_M, root)
        out[site] = {
            "name": SITES[site],
            "wet_share_of_years": card["depth"]["wet_share_of_years"],
            "max_lead_depth_m": card["depth"]["max_lead_m"],
            "eal_mid_usd": {
                f: v["levels"]["mid"]["eal_baseline"] for f, v in card["families"].items()
            },
            "avoided_eal_mid_usd_raise_0p9": {
                f: v["levels"]["mid"]["avoided_eal"] for f, v in card["families"].items()
            },
        }
    return out


def differences(got: dict, want: dict) -> list[str]:
    """Every number of ``got`` that is not ``want``'s to ``RTOL``."""
    out = []
    for site, row in want.items():
        for key, value in row.items():
            pairs = value.items() if isinstance(value, dict) else [(None, value)]
            for fam, v in pairs:
                g = got[site][key][fam] if fam else got[site][key]
                if isinstance(v, str):
                    continue
                if abs(g - v) > RTOL * max(1.0, abs(v)):
                    out.append(f"{site} {key} {fam or ''}: {g!r} != {v!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    from flood_lab.risk import event_loss as el
    from flood_lab.risk import single_asset as sa

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--write-fixture", action="store_true")
    args = ap.parse_args(argv)
    root = el.root_default()
    got = measure(root)
    if args.write_fixture:
        write_json_atomic(FIXTURE, got, indent=1, sort_keys=True)
    want = json.loads(FIXTURE.read_text())
    lead = got[LEAD]
    f7 = []
    for site in SITES:
        _, f7_base, _ = sa.committed(site)
        for fam, value in got[site]["eal_mid_usd"].items():
            if not sa.close(value, f7_base[(fam, "mid")]):
                f7.append(f"{site} {fam}: {value!r} != F7 {f7_base[(fam, 'mid')]!r}")
    diffs = differences(got, want)
    record = Record(
        id="c0",
        stage="C0",
        title="Coastal C0: inventory of the repo and the rain-only regression",
        inputs=[
            Input.of(INVENTORY, root=paths.ROOT),
            Input.of(FIXTURE, root=paths.ROOT),
            Input.of(sa.F7_MEASURES, root=paths.ROOT),
        ],
        parameters=[
            Parameter(
                "sites", list(SITES), "I", "the four named substations kept at the F1 review"
            ),
            Parameter("raise height, m", HEIGHT_M, "I", "coastal requirements, section 1"),
            Parameter("relative tolerance", RTOL, "I"),
        ],
        numbers={"sites": got, "catalogue_runs": 150},
        tables={
            "rain_only": {
                "columns": ["site", "wet share of years", "deepest lead depth, m"],
                "rows": [
                    [r["name"], round(r["wet_share_of_years"], 4), round(r["max_lead_depth_m"], 3)]
                    for r in got.values()
                ],
            }
        },
        checks=[
            Check(
                "lead site wet share",
                "Hudson Avenue is wet in 3.3% of years (plan C0)",
                abs(lead["wet_share_of_years"] - PLAN_WET_SHARE) < 5e-4,
                lead["wet_share_of_years"],
                f"{PLAN_WET_SHARE} ± 0.0005",
                unit="share of years",
            ),
            Check(
                "lead site deepest water",
                "the deepest lead depth at Hudson Avenue is 0.50 m to two decimals (plan C0)",
                round(lead["max_lead_depth_m"], 2) == PLAN_DEEPEST_M,
                lead["max_lead_depth_m"],
                f"{PLAN_DEEPEST_M:.2f} to two decimals",
                unit="m",
            ),
            Check(
                "F7 reproduces",
                "expected annual loss per family at each of the four sites equals F7's committed "
                "baseline",
                not f7,
                len(f7),
                0,
                note="; ".join(f7),
                unit="differing figures",
            ),
            Check(
                "fixture reproduces",
                "every number of coastal/data/rain_regression.json is reproduced (FR-7)",
                not diffs,
                len(diffs),
                0,
                note="; ".join(diffs),
                unit="differing numbers",
            ),
        ],
        notes=[
            "The inventory itself is docs/flood/coastal_c0_inventory.md: what the repo has against "
            "the plan's eight steps, where its conventions overrule the plan, run times, and the "
            "ground levels of the four sites.",
            "Limit: the regression covers the substations' rain-only figures; buildings are not "
            "touched by the coastal stages and are not re-run here.",
            "Independent screening study using public data. Not endorsed by, or based on "
            "non-public information from, Con Edison, which is named only as the owner of the "
            "assets and as a source of public regulatory filings.",
        ],
    )
    record.write(paths.RECORDS)
    print(json.dumps({"passed": record.passed, "f7": f7, "fixture": diffs}))
    return 0 if record.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
