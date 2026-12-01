"""The flood page's coastal section (stage C7): ``site/flood/data/coastal/section.json``.

    python -m flood_lab.page_coastal      (also run by ``python -m flood_lab.page``)

The section "Coastal (surge + tide)" on ``site/flood/`` is drawn by ``site/flood/coastal.js`` from
this file only. It is generated from committed files: the side-by-side table
``site/flood/data/coastal/headline.json`` (C6), the depth curves ``coastal_depth_curves.json``
(C5; only for which sites wet under the high hazard source), the records ``c0`` to ``c6``, the
provenance ``site/flood/data/coastal/provenance.json`` and the coastal requirements (§2, §10,
§12.3 and the disclaimer, read as written there). No number is typed here; every number is
formatted here, and every text that shows one carries ``refs``, the addresses of the values it
was formatted from, which the C7 check compares with the data.

A separate file rather than a key in ``page.json``: the coastal inputs are re-run on their own
(``just flood-coastal``) while the rain page's data and its recorded walk-through stay as they
are.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

from . import paths
from .gallery import load_records

DATA = paths.SITE / "data" / "coastal"
OUT = DATA / "section.json"
HEADLINE = DATA / "headline.json"
CURVES = DATA / "coastal_depth_curves.json"
PROVENANCE = DATA / "provenance.json"
REQUIREMENTS = paths.DOCS / "coastal_requirements.md"
LIMITS_HEADING = "## 10. Limitations to print"
SITES_HEADING = "### 12.3 The four sites"
SCOPE_HEADING = "## 2. Scope"
DISCLAIMER_LEAD = "**Disclaimer, to print on every output:**"
#: the coastal stages shown in "What the checks say"
STAGES = ("c0", "c1", "c2", "c3", "c4", "c5", "c6")
FT = 0.3048
FAMILIES = ("low", "high", "williams_min", "bor")
HAZARDS = ("rain", "coastal", "combined")
VERDICT = {True: "pass", False: "fail", None: "not judged"}
LABEL = "Screening grade; still water; waves excluded."
#: the figures the section shows: record, figure, title, the provenance entries behind it
#: (``entries``, ``existing``, ``not_obtained`` by dataset) and its limit (no number in any)
FIGURES = (
    {
        "id": "hazard-band",
        "record": "c1",
        "figure": "docs/flood/figures/c1/hazard_band.png",
        "title": "Hazard band: still-water level against return period, East River",
        "entries": (
            "chs/CHS-NA_CC_SimB_Post96RT_SP13850_WL_AEP.h5",
            "noaa/ewl_levels_8518750.json",
        ),
        "not_obtained": ("FEMA flood study",),
        "limit": "the low curve joins NOAA's gauge levels to FEMA's preliminary transect levels, "
        "which include wave setup; CHS levels do not. The CHS files state no sea-level epoch, so "
        "the shift to 2026 is an assumption [P].",
    },
    {
        "id": "replay-map",
        "record": "c2",
        "figure": "docs/flood/figures/c2/replay_map.png",
        "title": "Sandy replay: modelled extent against FEMA's Sandy depth grid and the marks",
        "entries": (
            "noaa/wl6_8518750_20121027_20121031.json",
            "usgs_stn/filteredhwms_sandy_NY.json",
            "motf/motf_sandy_depth_square.tif",
        ),
        "existing": ("facts/usgs-3dep-1m",),
        "limit": "one gauge applied along the river edge without lag; only the river edge is "
        "open, so water that came from beyond the square is missing; bare-earth lidar does not "
        "show bulkheads or pier decks.",
    },
    {
        "id": "transfer",
        "record": "c3",
        "figure": "docs/flood/figures/c3/transfer_all.png",
        "title": "Transfer functions: peak still-water level to depth at each substation",
        "entries": (),
        "existing": ("facts/usgs-3dep-1m",),
        "transfer": True,
        "limit": "one depth per substation (still-water level less the site's ground level, "
        "its 5th percentile of open ground [P]); the bathtub knows no wall the lidar does not "
        "show.",
    },
    {
        "id": "depth-frequency",
        "record": "c5",
        "figure": "docs/flood/figures/c5/depth_frequency_farragut.png",
        "title": "Depth-frequency at Farragut, protected and unprotected, rain overlaid",
        "entries": (
            "chs/CHS-NA_CC_SimB_Post96RT_SP13850_WL_AEP.h5",
            "noaa/ewl_levels_8518750.json",
        ),
        "not_obtained": ("FEMA flood study", "Design levels"),
        "transfer": True,
        "limit": "rain depth (exceeded on 25 m² of open ground) and coastal depth (still-water "
        "level less ground) are different measures; years rarer than the cap are not estimated.",
    },
    {
        "id": "eal-bars",
        "record": "c6",
        "figure": "docs/flood/figures/c6/eal_bars.png",
        "title": "Expected annual loss: rain, coastal and combined",
        "entries": ("chs/CHS-NA_CC_SimB_Post96RT_SP13850_WL_AEP.h5",),
        "not_obtained": ("FEMA flood study",),
        "transfer": True,
        "limit": "replacement values and the four curve families are placeholders [P], not "
        "saltwater-specific; rain and coastal are treated as independent, so the joint tail is "
        "understated.",
    },
    {
        "id": "break-even",
        "record": "c6",
        "figure": "docs/flood/figures/c6/break_even.png",
        "title": "Break-even cost of the raise against real project costs",
        "entries": ("chs/CHS-NA_CC_SimB_Post96RT_SP13850_WL_AEP.h5",),
        "not_obtained": ("Design levels",),
        "transfer": True,
        "limit": "the project costs are totals of other projects, nominal, quoted from the "
        "requirements; break-even rests on the placeholder values [P].",
    },
)


# --- formatting (the page and the slide show these strings; the C7 check re-reads them) --------


def years(n: float) -> str:
    return f"{n:,.0f}" if n >= 10 else f"{n:.1f}"


def pct(p: float) -> str:
    v = 100 * p
    if v >= 1:
        return f"{v:.1f}%"
    if v >= 0.1:
        return f"{v:.2f}%"
    return f"{v:.3f}%"


def one_in(p: float) -> str:
    """'1 in N years (x%)' for an annual probability p > 0."""
    return f"1 in {years(1 / p)} years ({pct(p)})"


def chance(x: Any, *, zero: str = "0%") -> str:
    """An annual probability as headline.json gives it: a number, ``{"below": b}`` or
    ``{"at_least": a, "below": b}``."""
    if isinstance(x, dict):
        a, b = x.get("at_least", 0.0), x["below"]
        if a <= 0:
            return f"under 1 in {years(1 / b)} years (below {pct(b)})"
        lo, hi = years(1 / b), years(1 / a)
        span = lo if lo == hi else f"{lo} to {hi}"
        return f"1 in {span} years ({pct(a)} to under {pct(b)})"
    if x is None:
        raise ValueError("an annual probability is missing")
    return zero if x == 0 else one_in(x)


def usd(v: float) -> str:
    a = abs(v)
    if a >= 1e9:
        return f"${v / 1e9:.2f} B"
    if a >= 1e6:
        return f"${v / 1e6:.2f} M"
    if a >= 1e3:
        return f"${v / 1e3:.1f}k"
    return f"${v:.0f}"


def usd_range(values: list[float]) -> str:
    lo, hi = min(values), max(values)
    return usd(lo) if usd(lo) == usd(hi) else f"{usd(lo)} to {usd(hi)}"


def metres(v: float, d: int = 2) -> str:
    return f"{v:.{d}f} m"


def level(m: float) -> str:
    """An elevation in m and ft NAVD88."""
    return f"{m:.2f} m ({m / FT:.2f} ft) NAVD88"


def dry_text(t_end: float) -> str:
    return f"dry to the {t_end:,.0f}-year level"


def _cell(text: str, refs: list[str]) -> dict[str, Any]:
    return {"text": text, "refs": refs}


# --- requirements, read as written --------------------------------------------------------------


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def limitations(path: Path = REQUIREMENTS) -> list[str]:
    """The bullets of requirements §10, "Limitations to print"."""
    lines = _lines(path)
    start = lines.index(LIMITS_HEADING) + 1
    out = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("- "):
            out.append(line[2:].strip())
    if not out:
        raise ValueError(f"no bullets under {LIMITS_HEADING!r} in {path}")
    return out


def disclaimer(path: Path = REQUIREMENTS) -> str:
    for line in _lines(path):
        if line.startswith(DISCLAIMER_LEAD):
            return line.removeprefix(DISCLAIMER_LEAD).strip()
    raise ValueError(f"no disclaimer line in {path}")


def site_record(name: str, path: Path = REQUIREMENTS) -> dict[str, str]:
    """A row of the table in requirements §12.3 and the inference paragraph under it."""
    lines = _lines(path)
    start = lines.index(SITES_HEADING) + 1
    head: list[str] = []
    row: dict[str, str] = {}
    inference = ""
    for line in lines[start:]:
        if line.startswith("#"):
            break
        if line.startswith("|") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not head:
                head = cells
            elif cells[0].startswith(name):
                row = dict(zip(head, cells, strict=True))
        elif "inference" in line and line.strip():
            inference = line.strip()
    if not row or not inference:
        raise ValueError(f"{name!r} or the inference paragraph not found under {SITES_HEADING}")
    return {
        "record": row["Sandy record"],
        "hardening": row["Hardening record"],
        "inference": inference,
    }


def rain_only_line(path: Path = REQUIREMENTS) -> str:
    lines = _lines(path)
    start = lines.index(SCOPE_HEADING) + 1
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("Buildings and the existing rain parametric triggers"):
            return line.strip()
    raise ValueError(f"no rain-only line under {SCOPE_HEADING!r}")


# --- the data -----------------------------------------------------------------------------------


def resolve(doc: Any, address: str) -> Any:
    """The value at a "/"-separated address ("sites/0/cases/protected/coastal/p_wet")."""
    x = doc
    for part in address.split("/"):
        x = x[int(part)] if isinstance(x, list) else x[part]
    return x


def resolve_ref(ref: str, d: dict[str, Any]) -> Any:
    """A reference as the section gives it: an address in headline.json, ``curves:<address>``
    in coastal_depth_curves.json or ``record:<id>:<address>`` in a record."""
    if ref.startswith("curves:"):
        return resolve(d["curves"], ref.removeprefix("curves:"))
    if ref.startswith("record:"):
        _, rid, address = ref.split(":", 2)
        return resolve(d["records"][rid], address)
    return resolve(d["headline"], ref)


def inputs(root: Path = paths.ROOT) -> dict[str, Any]:
    data = root / DATA.relative_to(paths.ROOT)
    records = {r["id"]: r for r in load_records(root / paths.RECORDS.relative_to(paths.ROOT))}
    return {
        "headline": json.loads((data / HEADLINE.name).read_text(encoding="utf-8")),
        "curves": json.loads((data / CURVES.name).read_text(encoding="utf-8")),
        "provenance": json.loads((data / PROVENANCE.name).read_text(encoding="utf-8")),
        "records": records,
    }


def _rows(h: dict[str, Any]) -> list[tuple[int, str]]:
    """(site index, case) in table order: each site's headline case first."""
    out = []
    for i, s in enumerate(h["sites"]):
        cases = [s["headline_case"], *sorted(c for c in s["cases"] if c != s["headline_case"])]
        out += [(i, c) for c in cases]
    return out


def _t_end(h: dict[str, Any]) -> float:
    ends = {
        hv["t_end_y"]
        for s in h["sites"]
        for c in s["cases"].values()
        for k, hv in c.items()
        if k == "coastal"
    }
    if len(ends) != 1:
        raise ValueError(f"the coastal curves end at different return periods: {sorted(ends)}")
    return ends.pop()


def _case_label(site: dict[str, Any], case: str, design_ft: float | None) -> str:
    if case == "protected":
        return f"protected at +{design_ft:.1f} ft NAVD88 (completion of the wall not confirmed)"
    if "protected" in site["cases"]:
        return "unprotected"
    return "unprotected (no hardening record found)"


def table_block(h: dict[str, Any], design_m: float | None) -> dict[str, Any]:
    t_end = _t_end(h)
    dry = dry_text(t_end)
    life = h["lives_y"]
    groups = []
    for i, case in _rows(h):
        s = h["sites"][i]
        c = s["cases"][case]
        base = f"sites/{i}/cases/{case}"
        cells: dict[str, list[dict[str, Any]]] = {
            k: [] for k in ("wet", "depth", "eal", "be", "oos")
        }
        for hz in HAZARDS:
            x = c[hz]
            a = f"{base}/{hz}"
            is_dry = hz == "coastal" and x.get("status") == "dry_to_cap"
            # chance of water in a year
            cap = [f"{a}/t_end_y"] if is_dry else []
            cells["wet"].append(_cell(dry if is_dry else chance(x["p_wet"]), [f"{a}/p_wet", *cap]))
            # depth at 100 years
            if x.get("depth_100y_m") is None:
                cells["depth"].append(_cell(x.get("depth_note", "not combined"), []))
            elif is_dry:
                cells["depth"].append(_cell(dry, [f"{a}/depth_100y_m", *cap]))
            elif x["depth_100y_m"] == 0:
                cells["depth"].append(_cell("dry at the 100-year level", [f"{a}/depth_100y_m"]))
            else:
                cells["depth"].append(_cell(metres(x["depth_100y_m"]), [f"{a}/depth_100y_m"]))
            # expected annual loss at the central hazard source, range over the four families
            refs = [f"{a}/eal_mid_usd/{f}/central" for f in FAMILIES]
            eal = [x["eal_mid_usd"][f]["central"] for f in FAMILIES]
            cells["eal"].append(_cell(dry if is_dry else usd_range(eal), refs + cap))
            # break-even cost of the raise at 7%
            refs = [f"{a}/break_even_raise_7pct_main_usd/{f}" for f in FAMILIES]
            be = [x["break_even_raise_7pct_main_usd"][f] for f in FAMILIES]
            text = "nothing to avoid" if max(be) == 0 else usd_range(be)
            cells["be"].append(_cell(dry if is_dry else text, refs + cap))
            # out of service: 1.25 m headline, 0.5 m sensitivity
            o = x["out_of_service"]
            zero = "none in the rain catalogue" if hz == "rain" else "none modelled"
            if is_dry:
                text = dry
            else:
                text = (
                    f"{chance(o['1.25']['baseline'], zero=zero)}; at 0.5 m: "
                    f"{chance(o['0.5']['baseline'], zero=zero)}"
                )
            refs = [f"{a}/out_of_service/1.25/baseline", f"{a}/out_of_service/0.5/baseline"]
            cells["oos"].append(_cell(text, refs + cap))
        measures = []
        for hz in HAZARDS:
            m = c[hz]["measure"]
            if not measures or measures[-1]["text"] != m:
                measures.append({"hazard": hz, "text": m})
        codes = dict.fromkeys(c[hz]["measure"].split(":")[0] for hz in HAZARDS)
        lives = ", ".join(f"{k} {life[k][0]} y" for k in codes if k in life)
        groups.append(
            {
                "site": s["site"],
                "name": s["name"],
                "case": case,
                "headline": case == s["headline_case"] and len(s["cases"]) > 1,
                "case_label": _case_label(s, case, design_m / FT if design_m else None),
                "measures": measures,
                "rows": [
                    {"key": "wet", "metric": "Chance of water in a year", "cells": cells["wet"]},
                    {"key": "depth", "metric": "Depth at 100 years", "cells": cells["depth"]},
                    {
                        "metric": "Expected annual loss, range over the four curve families, "
                        "mid value [P]",
                        "cells": cells["eal"],
                        "key": "eal",
                    },
                    {
                        "metric": f"Break-even cost of the raise at {h['rate']}, life {lives} [P]",
                        "cells": cells["be"],
                        "key": "be",
                    },
                    {
                        "metric": "Chance of being out of service in a year, water above "
                        "1.25 m (0.5 m: sensitivity)",
                        "cells": cells["oos"],
                        "key": "oos",
                    },
                ],
            }
        )
    bench = h["cost_benchmarks"]
    items = sorted(bench["usd"].items(), key=lambda kv: kv[1])
    return {
        "columns": ["Rain", "Coastal", "Combined"],
        "groups": groups,
        "t_end_y": t_end,
        "depth_line": "Rain depth and coastal depth are different measures at a site: rain is "
        "the depth exceeded on 25 m² of the site's open ground; coastal is the still-water level "
        "less the site's ground level. Depths are therefore not combined.",
        "notes": [n for n in h["notes"] if n != h["disclaimer"]],
        "hazard": h["hazard"],
        "value_level": h["value_level"],
        "families": [h["families"][f] for f in FAMILIES],
        "benchmarks": {
            "text": "Real project costs for comparison with the break-even "
            f"(requirements §{bench['section']}, {bench['note']}) [{bench['tag']}]: "
            + ", ".join(
                f"{k} {usd(v)}{' final' if k in bench.get('final', []) else ''}" for k, v in items
            )
            + ".",
            "refs": [f"cost_benchmarks/usd/{k}" for k, _ in items],
        },
    }


def answer_block(h: dict[str, Any], curves: dict[str, Any]) -> dict[str, Any]:
    """The answer in one line, from the data: who the sea reaches, and how often."""
    t_end = _t_end(h)
    high = re.search(r"(\d+% limit) \(high\)", h["hazard"])
    high_name = f"the high hazard source ({high[1]})" if high else "the high hazard source"
    design = curves["design_level_m"]
    wet, high_only, dry = [], [], []
    refs: list[str] = []
    for i, s in enumerate(h["sites"]):
        coastal = {c: s["cases"][c]["coastal"] for c in s["cases"]}
        if any(x["status"] == "wet" for x in coastal.values()):
            parts = []
            for c in [s["headline_case"], *sorted(k for k in coastal if k != s["headline_case"])]:
                refs += [
                    f"sites/{i}/cases/{c}/coastal/p_wet",
                    f"sites/{i}/cases/{c}/coastal/t_end_y",
                ]
                label = (
                    f"behind its +{design / FT:.1f} ft ({design:.2f} m) NAVD88 wall"
                    if c == "protected"
                    else "unprotected"
                )
                parts.append(f"{label} {one_in(coastal[c]['p_wet'])}")
            wet.append((s["name"], ", ".join(parts)))
            continue
        hi = [
            x for x in curves["curves"] if x["site"] == s["site"] and x["hazard_source"] == "high"
        ]
        hi_wet = [x for x in hi if x["status"] == "wet"]
        if hi_wet:
            high_only.append((s["name"], one_in(hi_wet[0]["p_wet"])))
            refs += [f"curves:curves/{curves['curves'].index(hi_wet[0])}/p_wet", "hazard"]
        else:
            dry.append(s["name"])
    if wet:
        refs.append("curves:design_level_m")
    if len(wet) == 1:
        text = f"The sea reaches only {wet[0][0]} at ordinary return periods: {wet[0][1]}."
    else:
        text = "The sea reaches " + "; ".join(f"{n} ({t})" for n, t in wet) + "."
    for name, t in high_only:
        text += (
            f" {name} stays {dry_text(t_end)} on the central hazard curve; under {high_name} "
            f"it is wet in {t}."
        )
    if dry:
        verb = "stays" if len(dry) == 1 else "stay"
        text += f" {_join(dry)} {verb} {dry_text(t_end)} on the central hazard curve"
        refs += [
            f"sites/{i}/cases/{c}/coastal/t_end_y"
            for i, s in enumerate(h["sites"])
            for c in s["cases"]
        ]
        # the other sources' curves end earlier (the low curve's data, the top of the ladder)
        ids = {s["site"] for s in h["sites"] if s["name"] in dry}
        others = [
            (k, x["t_end_y"])
            for k, x in enumerate(curves["curves"])
            if x["site"] in ids and x["hazard_source"] != "central"
        ]
        if others:
            ends = sorted({round(t) for _, t in others})
            span = f"{ends[0]:,}" if len(ends) == 1 else f"{ends[0]:,} to {ends[-1]:,}"
            text += f" and to the end of the other sources' curves ({span} years)"
            refs += [f"curves:curves/{k}/t_end_y" for k, _ in others]
        text += "."
    return {"text": text, "refs": refs}


def _join(items: Any) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# --- figures ------------------------------------------------------------------------------------


def _source_text(p: dict[str, Any], ids: tuple[str, ...], kind: str) -> list[str]:
    out = []
    if kind == "entries":
        by = {e["id"]: e for e in p["entries"]}
        for i in ids:
            e = by[i]
            out.append(f"{e['label']} ({e['vintage']}; retrieved {e['retrieved_utc'][:10]})")
    elif kind == "existing":
        by = {e["id"]: e for e in p["existing"]}
        for i in ids:
            e = by[i]
            out.append(f"{e['label']} (the rain study's input; facts checked {e['checked_on']})")
    else:
        by = {n["dataset"]: n for n in p["not_obtained"]}
        for d in ids:
            n = by[d]
            out.append(f"{n['item']}: {n['reason']}")
    return out


def figures_block(root: Path, d: dict[str, Any]) -> list[dict[str, Any]]:
    records, p, h = d["records"], d["provenance"], d["headline"]
    out = []
    for f in FIGURES:
        rec = records[f["record"]]
        if f["figure"] not in rec["figures"]:
            raise ValueError(f"{f['figure']} is not named by record {f['record']}")
        inside = Path(f["figure"]).relative_to(paths.FIGURES.relative_to(paths.ROOT))
        copy = root / paths.SITE.relative_to(paths.ROOT) / "tests" / "figures" / inside
        if not copy.is_file():
            raise ValueError(
                f"the gallery copy of {f['figure']} is missing (run `python -m flood_lab.gallery`)"
            )
        verdict = VERDICT[rec["passed"]] if rec["checks"] else "not judged"
        sources = [
            *_source_text(p, f.get("entries", ()), "entries"),
            *_source_text(p, f.get("existing", ()), "existing"),
            *_source_text(p, f.get("not_obtained", ()), "not_obtained"),
        ]
        transfer = f" Water level to depth: {h['transfer_function']}." if f.get("transfer") else ""
        out.append(
            {
                "id": f["id"],
                "record": rec["id"],
                "stage": rec["stage"],
                "src": f"tests/figures/{inside.as_posix()}",
                "original": f["figure"],
                "title": f["title"],
                "alt": f"{f['title']} ({rec['stage']} record figure)",
                "sources": sources,
                "verdict": verdict,
                "caption": f"Sources: {'; '.join(sources)}. Verdict, stage {rec['stage']}: "
                f"{verdict}.{transfer} {LABEL} Limit: {f['limit']}",
                "href": f"tests/#record-{rec['id']}",
            }
        )
    return out


# --- what the checks say ------------------------------------------------------------------------


def _show(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False)


def _generic(c: dict[str, Any]) -> str:
    return f"{c['name']}: {_show(c['value'])} against {_show(c['threshold'])}"


def _numbers_c2(rec: dict[str, Any]) -> str:
    """What passed beside C2's failures: the marks inside and the extent."""
    inside = rec["tables"]["marks_inside"]
    hit = rec["numbers"]["extent"]["hit_rate"]
    if len(inside) == 1:
        marks = f"the one mark inside is matched to {inside[0]['error_m']:.3f} m"
    else:
        marks = f"the {len(inside)} marks inside are matched to within "
        marks += f"{max(abs(m['error_m']) for m in inside):.3f} m"
    return f"{marks}, and the flooded extent matches FEMA's Sandy depth grid at {hit:.0%}"


def _phrase(rec: dict[str, Any], c: dict[str, Any]) -> str:
    name = c["name"]
    if name.startswith("Ground at KIN-504"):
        return (
            f"the lidar ground at mark KIN-504 is {c['value']:.2f} m against {c['threshold']} m "
            "NAVD88"
        )
    if name.startswith("Marks agree with requirements"):
        rows = rec["tables"]["planning_vs_database"]
        near = [r for r in rows if r["planning_in_square"] != "no"]
        out = [r for r in near if not r["database_in_square"]]
        return (
            f"{_word(len(out))} of the {_word(len(near))} planning marks said to be in the square "
            "lie outside the model square"
        )
    if name.startswith("Bias and RMSE"):
        n = c["value"]["marks"]
        return f"with {_word(n)} mark{'s' if n != 1 else ''} inside, bias and RMSE are not judged"
    if name == "ladder rungs run":
        planned = ", ".join(f"{x:g}" for x in c["threshold"])
        if not c["value"]:
            return f"none of the planned solver ladder rungs ({planned} m) has run yet"
        done = ", ".join(f"{x:g}" for x in c["value"])
        return f"{len(c['value'])} of the planned ladder rungs ({planned} m) have run ({done} m)"
    if name == "solver not above the bathtub":
        return f"the cross-check waits on the solver's ladder ({c['value']})"
    if name == "transfer function from the solver's ladder":
        return (
            f"results use the {c['value']} transfer function, not yet the solver's ladder "
            f"({c['threshold']})"
        )
    return _generic(c)


def _word(n: int) -> str:
    words = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    return words[n] if 0 <= n < len(words) else f"{n:,}"


def reason(rec: dict[str, Any]) -> str:
    """One sentence for a record that failed or is not judged, from its checks."""
    verdict = VERDICT[rec["passed"]] if rec["checks"] else "not judged"
    if verdict == "pass":
        return ""
    if not rec["checks"]:
        return "the record has no checks."
    bad = [c for c in rec["checks"] if c["passed"] is (False if verdict == "fail" else None)]
    # checks that wait on the ladder say so once, not once each
    ladder = [c for c in bad if c["name"] == "ladder rungs run"]
    if ladder:
        others = len(bad) - 1
        text = _phrase(rec, ladder[0])
        if others:
            text += f"; the other {_word(others)} checks wait on it"
    else:
        parts = [_phrase(rec, c) for c in bad]
        if rec["id"] == "c2":
            parts += [_phrase(rec, c) for c in rec["checks"] if c["passed"] is None]
            parts.append(_numbers_c2(rec))
        text = "; ".join(dict.fromkeys(parts))
    return text[0].upper() + text[1:] + "."


def checks_block(records: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for sid in STAGES:
        rec = records.get(sid)
        if rec is None:
            out.append(
                {
                    "id": sid,
                    "stage": sid.upper(),
                    "title": "",
                    "verdict": "missing",
                    "reason": "no record",
                    "href": "tests/",
                }
            )
            continue
        out.append(
            {
                "id": rec["id"],
                "stage": rec["stage"],
                "title": rec["title"],
                "verdict": VERDICT[rec["passed"]] if rec["checks"] else "not judged",
                "checks": len(rec["checks"]),
                "reason": reason(rec),
                "href": f"tests/#record-{rec['id']}",
            }
        )
    return out


# --- Sandy at Farragut --------------------------------------------------------------------------


def sandy_block(root: Path, d: dict[str, Any]) -> dict[str, Any]:
    h, c2, p = d["headline"], d["records"]["c2"], d["provenance"]
    site = next(s for s in h["sites"] if "protected" in s["cases"])
    rows = c2["tables"]["substations"]
    i = next(k for k, r in enumerate(rows) if r["LocNumber"] == site["site"])
    r = rows[i]
    t = f"record:c2:tables/substations/{i}"
    b = c2["numbers"]["boundary"]
    motf = next(e for e in p["entries"] if e["dataset"] == "Sandy depth grid")
    req = site_record(site["name"], root / REQUIREMENTS.relative_to(paths.ROOT))
    return {
        "site": site["name"],
        "verdict": VERDICT[c2["passed"]],
        "items": [
            {
                "label": "The replay (SFINCS, driven by the observed Battery record)",
                "text": f"Still-water level at the site {level(r['model_level_m'])}; "
                f"{metres(r['depth_above_ground_m'])} above the site's ground level "
                f"({level(r['ground_m'])}, 5th percentile of its open ground [P]); "
                f"{r['wet_m2']:,} m² of the outline wet. Run window {b['hours']:g} hours.",
                "refs": [
                    f"{t}/model_level_m",
                    f"{t}/depth_above_ground_m",
                    f"{t}/ground_m",
                    f"{t}/wet_m2",
                    "record:c2:numbers/boundary/hours",
                ],
            },
            {
                "label": f"FEMA's Sandy depth grid ({motf['vintage']})",
                "text": f"{pct(r['motf_share_wet'])} of the {r['motf_pixels_1m']:,} one-metre "
                f"pixels read inside the outline are wet; median depth of the wet pixels "
                f"{metres(r['motf_median_m'])}.",
                "refs": [f"{t}/motf_share_wet", f"{t}/motf_pixels_1m", f"{t}/motf_median_m"],
            },
            {
                "label": "The owner's filings, as quoted in requirements §12.3 (not re-read)",
                "text": req["record"],
                "refs": [],
            },
        ],
        "inference": {
            "label": "Inference, not a record (requirements §12.3)",
            "text": req["inference"],
        },
    }


# --- limitations --------------------------------------------------------------------------------


def limits_block(root: Path, d: dict[str, Any]) -> list[dict[str, Any]]:
    h, c1, c2 = d["headline"], d["records"]["c1"], d["records"]["c2"]
    req = root / REQUIREMENTS.relative_to(paths.ROOT)
    out = [{"text": x, "source": "requirements §10", "refs": []} for x in limitations(req)]
    tf = h["transfer_function"]
    source = "sfincs" if "sfincs" in tf.lower() and "not finished" not in tf else "bathtub"
    out.append(
        {
            "text": f"Water level to depth: {tf} (source '{source}').",
            "source": "headline.json",
            "refs": [],
        }
    )
    b = c2["numbers"]["boundary"]
    from datetime import datetime

    start = datetime.strptime(b["window_start_gmt"], "%Y-%m-%d %H:%M")
    peak = datetime.strptime(b["gauge_peak_gmt"], "%Y-%m-%d %H:%M")
    before = (peak - start).total_seconds() / 3600
    out.append(
        {
            "text": f"Each solver run covers {b['hours']:g} hours: from {before:g} hours before "
            f"the peak to {b['hours'] - before:g} after, the first {b['ramp_h']:g} hours a ramp; "
            "a longer storm could fill low ground the short window does not.",
            "source": "C2 record",
            "refs": [],
        }
    )
    t_end = _t_end(h)
    out.append(
        {
            "text": f"Return periods are capped at {t_end:,.0f} years and nothing is "
            "extrapolated: in the expected annual loss, years rarer than a curve's end count at "
            "the depth of its end, so the coastal figures are a lower bound.",
            "source": "headline.json",
            "refs": [],
        }
    )
    cmp_rows = c1["tables"]["chs_versus_planning_ft"]
    diffs = [x["difference_ft"] for x in cmp_rows]
    ex = next(x for x in cmp_rows if x["return_period_y"] == 100)
    band = c1["numbers"]["band_order_at_100_y"]["levels_m"]
    out.append(
        {
            "text": f"The downloaded CHS levels are lower than the planning values of the "
            f"requirements at {sum(x['flag'] for x in cmp_rows)} of {len(cmp_rows)} compared "
            f"points, by {abs(max(diffs)):.2f} to {abs(min(diffs)):.2f} ft (save point "
            f"{ex['save_point']} at 100 years: {ex['download_ft_navd88']:.2f} ft against "
            f"{ex['planning_ft_navd88']:.2f} ft NAVD88); the download is used. In this build the "
            f"100-year level is {level(band['low'])} (low), {level(band['central'])} (central) "
            f"and {level(band['high'])} (high).",
            "source": "C1 record",
            "refs": [],
        }
    )
    out.append({"text": rain_only_line(req), "source": "requirements §2", "refs": []})
    return out


# --- the whole file -----------------------------------------------------------------------------


def build(root: Path = paths.ROOT) -> dict[str, Any]:
    d = inputs(root)
    h = d["headline"]
    req = root / REQUIREMENTS.relative_to(paths.ROOT)
    text = disclaimer(req)
    if h["disclaimer"] != text:
        raise ValueError("headline.json's disclaimer differs from the requirements' disclaimer")
    design = d["curves"]["design_level_m"]
    return {
        "generated_by": "python -m flood_lab.page_coastal",
        "title": "Coastal (surge + tide)",
        "headline_title": h["title"],
        "intro": [
            "This section adds coastal flooding as a second hazard at the four substations: "
            "still-water storm tide (surge and astronomical tide together; waves excluded), "
            "treated as independent of rain. Rain only, coastal only and the two combined are "
            "shown side by side.",
            f"Hazard: {h['hazard']}. Farragut is shown twice: protected by its flood wall "
            "(the headline case; the wall is recorded in a filing, its completion is not "
            "confirmed) and unprotected.",
        ],
        "answer": answer_block(h, d["curves"]),
        "transfer_function": h["transfer_function"],
        "verdict": h["verdict"],
        "design_level": {"m": design, "ft": design / FT} if design else None,
        "table": table_block(h, design),
        "figures": figures_block(root, d),
        "checks": checks_block(d["records"]),
        "sandy": sandy_block(root, d),
        "limitations": limits_block(root, d),
        "disclaimer": text,
    }


def render(root: Path = paths.ROOT) -> str:
    return json.dumps(build(root), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def write(root: Path = paths.ROOT) -> Path:
    out = root / OUT.relative_to(paths.ROOT)
    write_text_atomic(out, render(root))
    return out


def main() -> int:
    out = write()
    print(f"Flood page, coastal section: wrote {out.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
