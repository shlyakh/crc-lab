"""The flood page's data (F11, first part): ``site/flood/data/page.json``.

    python -m flood_lab.page

Everything the page at ``site/flood/`` shows comes from this file or from the FP10 card
(``site/flood/data/f11/rerun.json``), and this file is generated from committed files only: the
F6, F7 and FA outputs under ``site/flood/data/``, the records under ``site/flood/tests/records/``,
the facts files, ``curves.yaml`` through F7's modified tables, and the requirements' flow diagram
(``docs/flood/figures/diagrams/as-built-flow.mmd``). No number is typed here; captions are
assembled from the numbers they describe and each states its limit (FP8). Statistics are CRC's
(``crc_framework.Distribution``), as in F6 and F7; the benefit-cost arithmetic is
``benefit_cost``'s. ``flood_lab.check_site`` fails when the committed file differs from what this
module writes now.

The page is a draft: ``draft`` is true and the page says so.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from lab_common.io import write_text_atomic

from . import depth_scale, paths
from .checks import asset_schematics as schematics
from .comparison import TAGS as COMPARISON_TAGS
from .facts import load_all, summary
from .gallery import load_records
from .risk import benefit_cost as bc
from .risk.measures import FM1_HEIGHTS_M, FM8_HEIGHT_M

DATA = paths.SITE / "data"
OUT = DATA / "page.json"
FLOW = paths.DOCS / "figures" / "diagrams" / "as-built-flow.mmd"
REQUIREMENTS = paths.DOCS / "requirements.md"
LIMITS_HEADING = "## 10. Limits to state on the page"
#: the measures of F7 shown as toggles on the lead-asset card (name, label)
MEASURES = (
    ("FM1_h0.3", "raise 0.3 m"),
    ("FM1_h0.9", "raise 0.9 m"),
    ("FM2_H1.2", "wall 1.2 m"),
)
#: the measure of the demo's question (demo plan §3, "raised by 0.9 m")
QUESTION = "FM1_h0.9"
FT = 0.3048
FAMILIES = ("low", "high", "williams_min", "bor")
#: flow-diagram nodes not built yet (as-built diagram of 2026-11-29: F8 triggers and labels, FV5)
NOT_BUILT = {"V2": "FV5", "T1": "F8", "T2": "F8", "OUT2": "Demo 2"}
#: the gallery card Demo 1 points at (demo plan E4): the F3 calibration only (Yuri, 2026-11-29)
STAGE_CARDS = ("f3-model",)
#: the one finding of Demo 1 (E5, Yuri, 2026-11-29): FloodNet's clock, from the F2 second reader
FINDING_RECORD = "second-reader-floodnet-flood-events"
FINDING_FAULT = "fault, one event given its GMT date as the local day"
FINDING_EVENTS = "floodnet_events.csv"
#: the New York day of Hurricane Ida's first rain, the day the finding follows (F2-sources.md, §3)
FINDING_DAY = "2021-09-01"
FINDING_REPORT = "docs/flood/reports/F2-sources.md"
#: the "CRC and other frameworks" table: written on another branch; shown only when committed
COMPARISON = DATA / "comparison.json"
#: the tag of a cell tested here, the point of that table (``flood_lab.comparison``)
TESTED_TAG = COMPARISON_TAGS["tested"]
#: building routes of exposures.csv in the order the page lists them, with how each is valued
ROUTES = (
    ("nsi", "NSI val_struct"),
    ("nsi suffix", "NSI val_struct, occupancy by the suffix step (A-1)"),
    ("pluto", "PLUTO lot class to a Hazus class, Hazus cost per ft² x floor area (A-2, A-8)"),
    ("neighbour", "class of the neighbours, Hazus cost per ft² x floor area (A-6, A-8)"),
)
#: the FP10 record changes with every live re-run; the page shows it from its own card instead
RERUN_RECORD = "f11-rerun"


def _usd(v: float) -> str:
    a = abs(v)
    if a >= 1e9:
        return f"${v / 1e9:.2f} B"
    if a >= 1e6:
        return f"${v / 1e6:.2f} M"
    if a >= 1e3:
        return f"${v / 1e3:.1f}k"
    return f"${v:.0f}"


def _range(values: list[float]) -> str:
    lo, hi = min(values), max(values)
    return _usd(lo) if lo == hi else f"{_usd(lo)} to {_usd(hi)}"


def _pct(v: float, d: int = 1) -> str:
    return f"{100 * v:.{d}f}%"


def _round(x: Any, digits: int = 10) -> Any:
    """Floats to ``digits`` significant digits, so the file is stable across platforms."""
    if isinstance(x, float):
        return float(f"{x:.{digits}g}")
    if isinstance(x, dict):
        return {k: _round(v, digits) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [_round(v, digits) for v in x]
    return x


# --- inputs -------------------------------------------------------------------------------------


def _read(root: Path) -> dict[str, Any]:
    data = root / DATA.relative_to(paths.ROOT)
    return {
        "f6_sub": pd.read_csv(data / "f6" / "substations.csv"),
        "f6_events": pd.read_csv(data / "f6" / "substation_event_losses.csv"),
        "f6": json.loads((data / "f6" / "metrics.json").read_text()),
        "f7_sub": pd.read_csv(data / "f7" / "substation_measures.csv"),
        "f7": json.loads((data / "f7" / "metrics.json").read_text()),
        "f7_curves": json.loads((data / "f7" / "curves_modified.json").read_text()),
        "mass": pd.read_csv(data / "f7" / "annual_avoided.csv", usecols=["event_id", "mass"]),
        "assets": pd.read_csv(data / "assets_oed.csv", low_memory=False).set_index("LocNumber"),
        "exposures": pd.read_csv(data / "exposures.csv", low_memory=False).set_index("LocNumber"),
    }


def _exceed(values: list[float], mass: list[float]) -> list[list[float]]:
    """CRC's exceedance P(X > x) (its default, not inclusive) at each distinct value, through the
    re-run's helper (only ``risk/`` and ``sources/`` call CRC, FG1)."""
    import numpy as np

    from .risk.single_asset import exceed

    return exceed(np.asarray(values, float), np.asarray(mass, float))


# --- sections -----------------------------------------------------------------------------------


def site_block(loc: str, d: dict[str, Any]) -> dict[str, Any]:
    f6s = d["f6_sub"][d["f6_sub"].LocNumber == loc].set_index("family")
    f7s = d["f7_sub"][d["f7_sub"].LocNumber == loc]
    f7 = d["f7"]
    ev = d["f6_events"][(d["f6_events"].LocNumber == loc) & (d["f6_events"].family == "low")]
    mass = d["mass"].set_index("event_id")["mass"]
    depth = ev.set_index("event_id")["depth_used_m"].reindex(mass.index)
    if depth.isna().any():
        raise ValueError(f"{loc}: a catalogue run has no depth in substation_event_losses.csv")
    expo = d["exposures"].loc[loc]
    asset = d["assets"].loc[loc]
    values = {lv: float(expo[f"value_{lv}_usd_2026"]) for lv in ("low", "mid", "high")}
    rps = d["f6"]["return_periods"]
    families = {}
    for fam in FAMILIES:
        r6 = f6s.loc[fam]
        cid = str(r6["curve_id"])
        curves = d["f7_curves"]["substations"][cid]
        measures = {}
        for name, _ in MEASURES:
            rows = f7s[(f7s.family == fam) & (f7s.measure == name)].set_index("value_level")
            mid = rows.loc["mid"]
            measures[name] = {
                "avoided_eal": float(mid["avoided_eal"]),
                "eal_measure": float(mid["eal_measure"]),
                "avoided_eal_per_value": float(mid["avoided_eal_per_value"]),
                "break_even": {
                    f"{r:g}|{t}": float(mid[f"break_even_{r:g}_{t}"])
                    for r in bc.RATES
                    for t in ("main", "low", "high")
                },
                "break_even_7_main_by_value": {
                    lv: float(rows.loc[lv]["break_even_0.07_main"]) for lv in ("low", "high")
                },
                "exceedance": f7["exceedance"].get(f"{loc}|{fam}|{name}"),
            }
        families[fam] = {
            "name": _family_name(fam),
            "curve_id": cid,
            "curve": curves["baseline"],
            "curve_measures": {name: curves[name] for name, _ in MEASURES},
            "eal": float(r6["eal_event_table"]),
            "ead_ratio": float(r6["ead_point"]),
            "loss_rp": {str(t): float(r6[f"loss_{t}y_point"]) for t in rps},
            "ratio_rp": {str(t): float(r6[f"ratio_{t}y_point"]) for t in rps},
            "exceedance": f7["exceedance"].get(f"{loc}|{fam}|baseline"),
            "measures": measures,
        }
    grid = f7["fm7_grid"].get(loc)
    return {
        "id": loc,
        "name": f7["site_names"][loc],
        "kv": float(asset["lab_voltage_kv"]) if pd.notna(asset.get("lab_voltage_kv")) else None,
        "kind": str(asset.get("lab_substation_kind", "")),
        "ida_lead_depth_m": f7["lead"]["ida_lead_depth_m"].get(loc),
        "max_lead_depth_m": f7["lead"]["catalogue_max_lead_depth_m"][loc],
        "wet_share_of_years": f7["lead"]["wet_share_of_years"][loc],
        "depth_rp": {str(t): float(f6s.loc["low"][f"depth_{t}y_point"]) for t in rps},
        "depth_exceedance": _exceed(depth.tolist(), mass.tolist()),
        "values": values,
        "value_note": str(expo["value_source"]).split(";")[0],
        "families": families,
        "outage": f7["outage"][loc],
        "fm7": grid,
    }


def _family_name(fam: str) -> str:
    from .risk.event_loss import FAMILY_NAMES

    return FAMILY_NAMES[fam]


def comparison_block(path: Path = COMPARISON) -> dict[str, Any] | None:
    """The "CRC and other frameworks" table, when ``comparison.json`` is committed, else None.

    The file is ``python -m flood_lab.comparison``'s output: ``columns`` (header strings, the
    framework first), ``rows`` (``{"framework", "cells": [{"text", "tag", "refs"}]}``, one cell per
    column after the first), ``tags`` (the tag names a cell may carry), ``source`` (the note) and
    ``note``. References are not resolved here: the page links the note."""
    if not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    columns, rows, tags = doc.get("columns"), doc.get("rows"), doc.get("tags")
    if not (isinstance(columns, list) and len(columns) > 1 and isinstance(rows, list)):
        raise ValueError(f"{path.name}: needs a list 'columns' and a list 'rows'")
    if not isinstance(tags, list) or not tags:
        raise ValueError(f"{path.name}: needs a list 'tags'")
    out = []
    for row in rows:
        cells = row.get("cells") if isinstance(row, dict) else None
        if not isinstance(cells, list) or len(cells) != len(columns) - 1:
            raise ValueError(f"{path.name}: row {row!r:.60} needs one cell per column")
        for cell in cells:
            if cell.get("tag") not in tags:
                raise ValueError(f"{path.name}: unknown tag {cell.get('tag')!r}")
        out.append(
            {
                "framework": str(row["framework"]),
                "cells": [{"text": str(c["text"]), "tag": c["tag"]} for c in cells],
            }
        )
    return {
        "columns": [str(c) for c in columns],
        "rows": out,
        "tags": tags,
        "tested_tag": TESTED_TAG,
        "source": str(doc.get("source", "")),
        "note": str(doc.get("note", "")),
    }


def assets_block(root: Path, d: dict[str, Any]) -> dict[str, Any]:
    """Two asset classes (Demo 1 opening): counts, value basis, curves, depth, what is left out,
    the worked example building, and the component split of the lead substation (FA)."""
    data = root / DATA.relative_to(paths.ROOT)
    x = d["exposures"]
    f6, f7 = d["f6"], d["f7"]
    spec = schematics.spec(root)
    # substations
    subs = x[x.asset_type == "substation"]
    removed = subs[subs.route != "substation"]
    kept = subs[subs.route == "substation"]
    in_sums = f6["failures"]["substations"]["with_value_and_curve"]
    without = [s for s in f6["failures"]["substations"]["without"] if s in kept.index]
    valued = kept[kept.value_mid_usd_2026.notna()]
    classes = {}
    for loc, r in valued.iterrows():
        cls = re.search(r"placeholder for class '(\w+)'", str(r["value_source"]))[1]
        parts = dict(re.findall(r"\b(low|mid|high) = ([^;]+)", str(r["value_source"])))
        c = classes.setdefault(
            cls,
            {
                "class": cls,
                "sites": [],
                "low": float(r["value_low_usd_2026"]),
                "mid": float(r["value_mid_usd_2026"]),
                "high": float(r["value_high_usd_2026"]),
                "low_source": parts["low"],
                "high_source": parts["high"],
                "mid_rule": parts["mid"],
                "tag": str(r["value_tag"]),
            },
        )
        c["sites"].append(f7["site_names"].get(loc, loc))
    lead_depth = "the depth exceeded on 25 m² of the site's open ground (lead depth [P])"
    sub_routes = f6["routes"]["substations"]["low"]
    substations = {
        "count": len(subs),
        "kept": len(kept),
        "in_sums": in_sums,
        "removed": [
            {
                "id": loc,
                "name": str(d["assets"].loc[loc, "LocName"]),
                "reason": str(r["notes"]).split(": ", 1)[-1].split(". ")[0],
            }
            for loc, r in removed.iterrows()
        ],
        "left_out": [
            {
                "id": loc,
                "name": f7["site_names"].get(loc, loc),
                "reason": "no value and no stated role, so no curve (C-5); an open-air "
                "transformer yard that may serve a plant beside it (F1)",
            }
            for loc in without
        ],
        "value_classes": sorted(classes.values(), key=lambda c: c["mid"]),
        "families": [{"id": f, "name": _family_name(f)} for f in FAMILIES],
        "depth": lead_depth,
        "depth_point_compared": sub_routes["point"]["assets_compared"],
        "depth_grid_compared": sub_routes["grid"]["assets_compared"],
    }
    # buildings
    b = x[x.asset_type == "building"]
    routes = []
    for route, basis in ROUTES:
        rows = b[b.route == route]
        routes.append(
            {
                "route": route,
                "basis": basis,
                "count": len(rows),
                "tag": "/".join(sorted(set(rows.value_tag.dropna()))),
                "value_total": float(rows.value_mid_usd_2026.sum()),
                "value_median": float(rows.value_mid_usd_2026.median()),
            }
        )
    main = f6["results"]["main"]
    bl_routes = f6["routes"]["buildings"]
    buildings = {
        "count": len(b),
        "in_sums": main["buildings_in_sums"],
        "left_out": main["buildings_left_out"],
        "left_out_by_reason": f6["failures"]["by_reason"],
        "left_out_value": f6["failures"]["value_of_failed_buildings"],
        "value_in_sums": main["buildings_value_in_sums"],
        "routes": routes,
        "with_curve": int((b.curve_id.notna() & (b.curve_id != "")).sum()),
        "curves_used": int(b.curve_id.dropna().nunique()),
        "curve_source": "Hazus structure curves as SPHERE ships them (C-1), FAST's default "
        "assignment from occupancy, storeys and basement (C-2)",
        "depth": "the deepest readable 1 m pixel in a 2 m band around the walls, each "
        "catalogue run (point route)",
        "depth_point_compared": bl_routes["point"]["assets_compared"],
        "depth_grid_compared": bl_routes["grid"]["assets_compared"],
        "dry_threshold_m": f6["dry_threshold_m"],
        "mechanisms": json.loads((data / "f6" / "building_mechanisms.json").read_text()),
    }
    # the component split (FA): shares and heights, recombination, one component against the site
    fa = json.loads((data / "fa" / "metrics.json").read_text())
    res = pd.read_csv(data / "fa" / "results.csv")
    fam = f7["reference_family"]
    life = bc.LIVES["FM1"].main
    raises = []
    for h in FM1_HEIGHTS_M:
        sel = res[
            (res.family == fam)
            & (res["rule"] == "shared")
            & (res.shares == fa["main_shares"])
            & (res.raise_m == h)
        ].set_index("target")
        site_avoided = float(sel.loc["site", "avoided_eal"])
        for target in ("site", *(c["name"] for c in spec["substation"]["components"])):
            r = sel.loc[target]
            raises.append(
                {
                    "height_m": h,
                    "target": target,
                    "avoided_eal": float(r["avoided_eal"]),
                    "share_of_site": float(r["avoided_eal"]) / site_avoided,
                    "break_even_7": float(r["break_even_0.07_main"]),
                    "break_even_31": float(r["break_even_0.031_main"]),
                }
            )
    rec = fa["recombination"]
    components = {
        "site": fa["lead"]["id"],
        "family": fam,
        "family_name": _family_name(fam),
        "life_y": life,
        "value_mid": fa["lead"]["value_mid_usd_2026"],
        "components": spec["substation"]["components"],
        "share_label": spec["substation"]["share_label"],
        "recombination": [
            {
                "family": f,
                "name": _family_name(f),
                "eal_single": rec[f"{f}|shared|{fa['main_shares']}"]["eal_single"],
                "eal_whole": rec[f"{f}|shared|{fa['main_shares']}"]["eal_whole"],
                "max_rel_difference": rec[f"{f}|shared|{fa['main_shares']}"]["max_rel_difference"],
                "eq9_1_ratio": rec[f"{f}|eq9_1|{fa['main_shares']}"]["whole_over_single_total"],
            }
            for f in FAMILIES
        ],
        "tolerance": fa["recombine_rtol"],
        "raises": raises,
    }
    return {
        "substations": substations,
        "buildings": buildings,
        "example": spec["building"],
        "schematics": {
            "files": spec["files"],
            "captions": spec["captions"],
            "sources": spec["sources"],
            "stamp": spec["stamp"],
            "substation": spec["substation"],
        },
        "components": components,
        "comparison": comparison_block(root / COMPARISON.relative_to(paths.ROOT)),
    }


def breakeven_block(site: dict[str, Any]) -> dict[str, Any]:
    """FM7: what the page needs to draw BCR against replacement value, and reference points
    computed here (``benefit_cost``) that the smoke test compares with what the page draws."""
    grid = site["fm7"]
    life = bc.LIVES["FM1"]
    cost_axis = grid["cost_axis"]
    default_cost = cost_axis[len(cost_axis) // 2]
    reference = {}
    for fam, f in site["families"].items():
        for name, _ in MEASURES:
            rho = f["measures"][name]["avoided_eal_per_value"]
            kind = name.split("_")[0]
            years = bc.LIVES[kind].main
            for r in bc.RATES:
                pv1 = bc.annuity_factor(r, years) * rho  # break-even cost per dollar of value
                reference[f"{fam}|{name}|{r:g}"] = {
                    "value_at_bcr_1": default_cost / pv1 if pv1 > 0 else None,
                    "bcr_at_mid_value": float(
                        bc.bcr(rho * site["values"]["mid"], default_cost, r, years)
                    )
                    if rho > 0
                    else 0.0,
                }
    lives = {k: {"main": v.main, "low": v.low, "high": v.high} for k, v in bc.LIVES.items()}
    return {
        "value_axis": [grid["value_axis"][0], grid["value_axis"][-1]],
        "cost_axis": [cost_axis[0], cost_axis[-1]],
        "default_cost": default_cost,
        "default_cost_note": "axis value, not an estimate: no measure cost is assumed (FM3)",
        "annuity": {
            f"{r:g}|{y}": bc.annuity_factor(r, y)
            for r in bc.RATES
            for y in sorted({x for v in bc.LIVES.values() for x in (v.main, v.low, v.high)})
        },
        "lives": lives,
        # the public page names no person: "Yuri's reading" becomes "a reading"
        "life_note": bc.LIFE_NOTE.replace("Yuri's reading", "a reading"),
        "fm1_life": {"main": life.main, "low": life.low, "high": life.high},
        "reference": reference,
    }


def portfolio_block(f7: dict[str, Any]) -> dict[str, Any]:
    key = f"FM8_H{FM8_HEIGHT_M:g}_zero"
    p = f7["fm8"]["portfolio"][key]
    return {
        "baseline": f7["exceedance"]["buildings|baseline"],
        "fm8_all": f7["exceedance"][f"buildings|{key}|all"],
        "fm8_nonres": f7["exceedance"][f"buildings|{key}|nonres"],
        "eal_baseline": p["eal_baseline"],
        "avoided_all": p["avoided_eal_all"],
        "avoided_nonres": p["avoided_eal_nonres"],
        "buildings": p["buildings_all"],
        "buildings_nonres": p["buildings_nonres"],
        "left_out": f7["fm8_buildings_left_out"],
        "height_m": FM8_HEIGHT_M,
    }


def flow_block(path: Path = FLOW) -> dict[str, Any]:
    """The as-built flow diagram as groups, nodes, edges and classes (Mermaid read
    for its subgraphs, nodes, edges and ``class`` lines only)."""
    text = path.read_text(encoding="utf-8")
    groups: list[dict[str, Any]] = []
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[list[Any]] = []
    classes: dict[str, str] = {}
    styles: dict[str, dict[str, str]] = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if m := re.match(r'subgraph (\w+)\["(.*)"\]', line):
            current = {"id": m[1], "title": m[2], "nodes": []}
            groups.append(current)
        elif line == "end":
            current = None
        elif m := re.match(r"(\w+) (-->|-\.->) (\w+)$", line):
            edges.append([m[1], m[3], m[2] == "-.->"])
        elif m := re.match(r'(\w+)\["(.*)"\]$', line):
            label = [s for s in m[2].split("<br/>")]
            nodes[m[1]] = {"id": m[1], "label": label}
            if current is None:
                current = {"id": m[1], "title": "", "nodes": []}
                groups.append(current)
                current["nodes"].append(m[1])
                current = None
            else:
                current["nodes"].append(m[1])
        elif m := re.match(r"classDef (\w+) (.*)$", line):
            styles[m[1]] = dict(kv.split(":", 1) for kv in m[2].split(","))
        elif m := re.match(r"class ([\w,]+) (\w+)$", line):
            for n in m[1].split(","):
                classes[n] = m[2]
    # the diagram's own key (subgraph KEY) is drawn by the page's legend instead
    for g in [g for g in groups if g["id"] == "KEY"]:
        for n in g["nodes"]:
            nodes.pop(n, None)
        groups.remove(g)
    for n, node in nodes.items():
        node["class"] = classes.get(n, "")
        if n in NOT_BUILT:
            node["not_built"] = NOT_BUILT[n]
    legend = {
        "src": "source",
        "own": "flood_lab's own code",
        "solver": "depth solver and its tools",
        "crc": "CRC 1.1.0 (crc-sdk, crc-framework)",
        "ext": "crc_event_loss: extension of CRC built here (D17)",
        "emu": "emulator (F9)",
    }
    return {
        "source": str(path.relative_to(paths.ROOT)),
        "groups": groups,
        "nodes": nodes,
        "edges": edges,
        "styles": styles,
        "legend": legend,
    }


def limits(path: Path = REQUIREMENTS) -> list[str]:
    """The bullets of requirements §10, "Limits to state on the page", as written there."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index(LIMITS_HEADING) + 1
    out: list[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif line.startswith("  ") and out:
            out[-1] += " " + line.strip()
    if not out:
        raise ValueError(f"no bullets under {LIMITS_HEADING!r} in {path}")
    return [re.sub(r"`([^`]*)`", r"\1", x) for x in out]


def gallery_block(root: Path) -> dict[str, Any]:
    records = load_records(root / paths.RECORDS.relative_to(paths.ROOT))
    sources = load_all(root / paths.FACTS.relative_to(paths.ROOT))
    prefix = "second-reader-"
    second = {r["id"].removeprefix(prefix): r for r in records if r["id"].startswith(prefix)}
    verdict = {True: "pass", False: "fail", None: "not judged"}
    from .page_coastal import conditions

    cards = [
        {
            "id": r["id"],
            "stage": r["stage"],
            "title": r["title"],
            "verdict": verdict[r["passed"]] if r["checks"] else "not judged",
            "checks": len(r["checks"]),
            # the conditions behind the verdict, for the stage cards the section names
            **({"conditions": conditions(r["checks"])} if r["id"] in STAGE_CARDS else {}),
        }
        for r in records
        if r["id"] != RERUN_RECORD
    ]
    rows = []
    for s in sources:
        counts = summary(s)
        sr = second.get(s.id)
        rows.append(
            {
                "id": s.id,
                "title": s.title,
                "stage": s.stage,
                "facts": counts,
                "level": "values recomputed by an independent reader"
                if sr is not None
                else "facts confirmed"
                if counts["differs"] == 0 and counts["not checked"] == 0
                else "facts checked",
                "second_reader": verdict[sr["passed"]] if sr is not None else None,
                **(
                    {"second_reader_conditions": conditions(sr["checks"])} if sr is not None else {}
                ),
            }
        )
    return {"records": cards, "sources": rows, "stage_cards": list(STAGE_CARDS)}


def finding_block(root: Path) -> dict[str, Any]:
    """The one finding of Demo 1: the publisher's clock. Every number is read from the F2 record
    and from the committed events table the F2 loader wrote (``floodnet_events.csv``)."""
    records = {r["id"]: r for r in load_records(root / paths.RECORDS.relative_to(paths.ROOT))}
    rec = records[FINDING_RECORD]
    nums = rec["numbers"]
    fault = next(c for c in rec["checks"] if c["name"] == FINDING_FAULT)
    table = pd.read_csv(root / DATA.relative_to(paths.ROOT) / FINDING_EVENTS)
    ida = table[table["local_day"] == FINDING_DAY]
    start = pd.to_datetime(ida["start_utc"], utc=True)
    gmt_dates = sorted({t.strftime("%Y-%m-%d") for t in start})
    assert len(gmt_dates) == 1, gmt_dates
    return {
        "record": rec["id"],
        "stage": rec["stage"],
        "events": nums["events"],
        "changed": nums["events_whose_local_day_is_not_the_gmt_date"],
        "ida": {
            "events": len(ida),
            "gmt_date": gmt_dates[0],
            "local_day": FINDING_DAY,
            "first_gmt": start.min().strftime("%H:%M"),
            "last_gmt": start.max().strftime("%H:%M"),
        },
        "fault_check": {"name": fault["name"], "passed": fault["passed"], "rule": fault["rule"]},
        "report": FINDING_REPORT,
    }


# --- captions (FP8: each states its limit) ------------------------------------------------------


def captions(page: dict[str, Any]) -> dict[str, str]:
    n, m = page["catalogue"]["runs"], page["catalogue"]["M"]
    lead = page["sites"][page["lead"]]
    q = {f: lead["families"][f]["measures"][QUESTION] for f in FAMILIES}
    eal = [lead["families"][f]["eal"] for f in FAMILIES]
    be7 = [q[f]["break_even"]["0.07|main"] for f in FAMILIES]
    be7_all = [q[f]["break_even"][f"0.07|{t}"] for f in FAMILIES for t in ("low", "high")]
    be_values = [q[f]["break_even_7_main_by_value"][lv] for f in FAMILIES for lv in ("low", "high")]
    life = page["breakeven"]["fm1_life"]
    qh = dict(MEASURES)[QUESTION].removeprefix("raise ")
    r7, r3 = (page["rate_labels"][f"{r:g}"] for r in bc.RATES)
    storms = f"N = {n} catalogue storms, one per synthetic year, M = {m:,} years"
    dry = page["dry_threshold_m"]
    return {
        "answer": (
            f"Against rain alone, raising {lead['name']} by {qh} [P] removes "
            f"{'all' if all(abs(q[f]['eal_measure']) < 1e-9 for f in FAMILIES) else 'part'} of the "
            f"modelled loss, and that loss is small: expected annual loss {_range(eal)} at the mid "
            f"replacement value [P] across the four curve families. The raise pays (benefit-cost "
            f"ratio 1 or more at {r7}) only if it costs less than {_range(be7)} over "
            f"{life['main']} years [P], {_range(be7_all)} over {life['low']} to {life['high']} "
            f"years, and {_range(be_values)} across the placeholder range of replacement values."
        ),
        "answer_limit": (
            "Screening-grade. These figures are for rain only; flooding from the sea (storm tide) is "
            "in the coastal section below, and river flooding is not a separate hazard here "
            f"because the East River is a tidal strait. {storms}. Replacement "
            "value, raise height, project life and curve family are placeholders [P]; no "
            "measure cost is assumed (the reader brings one)."
        ),
        "depth": (
            f"Lead depth (the depth exceeded on 25 m² of the site's open ground [P]) in each "
            "catalogue year: CRC's probability that a year's depth exceeds x. Deepest "
            f"{lead['max_lead_depth_m']:.2f} m; "
            f"wet (≥ {dry} m [P]) in {_pct(lead['wet_share_of_years'])} of synthetic years. "
            f"Limit: {storms}; anything rarer than about 1 in 100 years is extrapolation; "
            "a reduced-physics model with sewers as a calibrated constant loss rate."
        ),
        "curves": (
            "Damage ratio against depth above ground for the site's four curve families (C-3, "
            "chosen by the site's role, C-5), and the same curve under the selected measure. "
            "Limit (requirements §10): substation curves disagree by a factor of three to five at "
            "3 m; the families "
            "are our construction from published points [P]."
        ),
        "loss_rp": (
            "Loss in the year at 1 in 10, 100 and 500 years, tools' convention (the largest loss "
            "with P(L ≥ x) ≥ 1/T), at the mid replacement value [P], dollars shown as the range "
            f"over the four families. Limit: {storms}; 1 in 500 rests on a handful of runs."
        ),
        "exceedance": (
            "Probability that a year's loss exceeds x (CRC's exceedance), before and after the "
            "selected measure, from CRC's distribution of the yearly sums. Limit: mid "
            f"replacement value [P]; one family at a time; {storms}."
        ),
        "no_value": (
            "Results that need no replacement value: damage as a share of value. Limit: they "
            "still rest on the curve family [P] and the lead depth [P]."
        ),
        "outage": (
            f"Out of service above {page['outage_threshold_m']:.2f} m (Hazus functional depth "
            f"{bc.FUNCTIONAL_DEPTH_M / FT:g} ft plus {bc.OUT_MARGIN_M / FT:g} ft [S, caveated]). "
            "Limit: Hazus 7 does not analyse substations in flood; customer-hours and outage cost "
            "are not computed, since no customer count exists (FD7)."
        ),
        "loss_curves": (
            "Exceedance of a year's loss, before and after: the lead substation and the second "
            "site under the selected raise, and the study area's buildings under dry floodproofing "
            f"{page['portfolio']['height_m']:g} m [P] (FM8, reading 'zero': no damage up to the "
            "sealed height; 'hold' is a sensitivity). "
            "Limit: mid values [P]; buildings "
            f"left out of the sums are named in F6 ({page['portfolio']['left_out']}); {storms}."
        ),
        "breakeven": (
            "Benefit-cost ratio against replacement value for one measure cost. The shaded band "
            "is the placeholder range of replacement values (FD4) [P]; the dot marks where the "
            f"ratio is 1. Rates: {r7} [S, fema-bca] and {r3}. The pale band around the "
            f"{r7} line is project life "
            f"{life['low']} to {life['high']} years [P]. Limit: the cost is an axis value you set, "
            "not an estimate; the ratio scales by 1/k for a cost k times larger."
        ),
        "flow": (
            "The chain as built (2026-11-29; the plan is requirements §3): blue sources, orange "
            "the depth solver, green CRC 1.1.0, teal the extension written here, grey flood_lab, "
            "violet the emulator. Limit: the extension "
            "(crc_event_loss) is not part of CRC and has not been reviewed by CRC's authors; "
            "dashed boxes are not built yet."
        ),
        "gallery": (
            "One card per check record, generated from the records. Limit: a source marked "
            "'facts confirmed' has had its identity, licence, fields and coverage read from the "
            "publisher; only one marked 'values recomputed' has been read a second time by "
            "independent code."
        ),
        "finding": (
            "Limit: the day rule matters wherever floods are matched to storm days; it changes "
            "no depth."
        ),
        **asset_captions(page),
        "rerun": (
            "One substation and one raise height through the F6 and F7 route in one command "
            "(FP10); the card and its test record are rewritten. Limit: as the card above; the "
            "re-run checks itself against F6 and F7."
        ),
    }


def asset_captions(page: dict[str, Any]) -> dict[str, str]:
    a = page["assets"]
    sub, bld, ex, comp = a["substations"], a["buildings"], a["example"], a["components"]
    n, m = page["catalogue"]["runs"], page["catalogue"]["M"]
    spread = [c["high"] / c["low"] for c in sub["value_classes"]]
    subst = sum(r["count"] for r in bld["routes"] if r["tag"] != "S")
    wall = bld["mechanisms"]["wet_building_years"]["percentiles_m"]
    one = next(r for r in comp["raises"] if r["target"] != "site")
    shares = ", ".join(f"{c['label']} {_pct(c['share'])}" for c in comp["components"])
    return {
        "assets": (
            f"The study area holds {sub['count']} substation records and {bld['count']:,} "
            f"buildings. {sub['in_sums']} substations and {bld['in_sums']:,} buildings carry a "
            "loss; the rest are named below with the reason. Limit: rain only, N = "
            f"{n} catalogue storms, M = {m:,} synthetic years."
        ),
        "assets_substations": (
            "Limit: no public figure gives the replacement value of any of these sites; each "
            "range is a placeholder [P] between a grid operator's new outdoor substation and "
            f"Con Edison's new indoor one, a factor of {min(spread):.0f} to {max(spread):.0f} "
            "from low to high (FD4). The curve families are our construction from published "
            "points [P], and they disagree widely (requirements §10)."
        ),
        "assets_buildings": (
            f"Limit: {subst:,} building values are substitutes computed here [I] (Hazus cost per "
            "ft², no location factor, not depreciated), the others are NSI's [S]; "
            f"{bld['left_out']} buildings are left out of every sum, never counted as zero. "
            f"Below {bld['dry_threshold_m']:g} m at the wall a building counts as dry (BD-6) [P]. "
            "Building depth is the deepest 1 m pixel in a 2 m band at the walls (D-1), which can "
            "be a sunken areaway: over wet building-years its median is "
            f"{wall['50']:.2f} m, its 90th percentile {wall['90']:.2f} m and its 99th "
            f"{wall['99']:.2f} m."
        ),
        "example": (
            f"Building {ex['id']}, an ordinary building chosen by a stated rule: "
            f"{ex['selection']['rule']} ({ex['selection']['candidates']} candidates; median "
            f"expected annual loss of the {ex['selection']['wet_buildings']:,} wet buildings "
            f"{_usd(ex['selection']['median_wet_eal_usd'])}). Limit: one building; its loss "
            "rests on one Hazus curve and the depth at its wall in each of the "
            f"{page['catalogue']['runs']} catalogue runs; "
            "a test recomputes its 1-in-100 loss by hand from the committed figures."
        ),
        "comparison": (
            "Limit: cells not tested here were read at each project's own documentation on "
            "2026-11-29 and are unverified until checked by a second reader; no ranking is "
            "intended."
        ),
        "components": (
            f"{a['schematics']['substation']['name']} as three subsystems: {shares} of the "
            f"replacement value [P] ({comp['share_label']}; equal thirds as the sensitivity). "
            "A one-component raise avoids exactly its value share of what raising the whole site "
            "avoids, by construction: there is one depth per site and no sourced component "
            f"curves (here {_pct(one['share_of_site'])} for the "
            f"{one['target'].replace('_', ' ')}). "
            "Limit: the component curves are placeholders [P]; the split adds no new physics, "
            f"only the route through CRC; {comp['family_name']}, mid value [P]; 3.1% is not a "
            "FEMA rate."
        ),
    }


# --- the whole file -----------------------------------------------------------------------------


def build(root: Path = paths.ROOT) -> dict[str, Any]:
    d = _read(root)
    f7 = d["f7"]
    lead, second = f7["lead"]["id"], f7["lead"]["second"]
    sites = {loc: site_block(loc, d) for loc in (lead, second)}
    for s in sites.values():
        s["breakeven"] = breakeven_block(s)
    records = {r["id"]: r for r in load_records(root / paths.RECORDS.relative_to(paths.ROOT))}
    page: dict[str, Any] = {
        "generated_by": "python -m flood_lab.page",
        "draft": True,
        "software": records["f7"]["software"],
        "catalogue": {"runs": f7["catalogue"]["runs"], "M": f7["catalogue"]["M"]},
        "dry_threshold_m": d["f6"]["dry_threshold_m"],
        "currency": d["f6"]["valuation_basis"],
        "rates": list(bc.RATES),
        "rate_labels": {f"{r:g}": bc.RATE_LABEL[r] for r in bc.RATES},
        "return_periods": d["f6"]["return_periods"],
        "lead": lead,
        "second": second,
        "lead_rule": f7["lead"]["rule"],
        "question": QUESTION,
        "measures": [{"id": k, "label": v} for k, v in MEASURES],
        "families": [{"id": f, "name": _family_name(f)} for f in FAMILIES],
        "sites": sites,
        "outage_threshold_m": f7["outage_threshold"]["outage_depth_m"],
        "portfolio": portfolio_block(f7),
        "depth_scale": depth_scale.as_json(),
        "flow": flow_block(root / FLOW.relative_to(paths.ROOT)),
        "gallery": gallery_block(root),
        "finding": finding_block(root),
        "limits": limits(root / REQUIREMENTS.relative_to(paths.ROOT)),
    }
    page["assets"] = assets_block(root, d)
    page["breakeven"] = sites[lead]["breakeven"]
    page["captions"] = captions(page)
    return _round(page)


def render(root: Path = paths.ROOT) -> str:
    return json.dumps(build(root), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    write_text_atomic(OUT, render())
    print(f"Flood page: wrote {OUT.relative_to(paths.ROOT)}")
    # the coastal section (C7) has its own data file, so this file stays as the rain page had it
    from . import page_coastal

    return page_coastal.main()


if __name__ == "__main__":
    sys.exit(main())
