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
from .gallery import load_records, ordered_checks
from .records import condition_line

DATA = paths.SITE / "data" / "coastal"
OUT = DATA / "section.json"
HEADLINE = DATA / "headline.json"
CURVES = DATA / "coastal_depth_curves.json"
F6_METRICS = paths.SITE / "data" / "f6" / "metrics.json"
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
#: the break-even with full credit for years beyond the hazard curve's end (C6)
UPPER = "break_even_raise_7pct_main_usd_upper_full_tail_credit"
SHARE = "share_of_eal_from_years_beyond_curve_end"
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
    if ref.startswith("f6:"):
        return resolve(d["f6"], ref.removeprefix("f6:"))
    if ref.startswith("quote:"):
        # a phrase quoted from the requirements, e.g. the planning note's "about 4 ft"
        return ref.removeprefix("quote:")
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
        "f6": json.loads((root / F6_METRICS.relative_to(paths.ROOT)).read_text(encoding="utf-8")),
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


def _code(measure: str) -> str:
    return measure.split(":")[0]


def _break_even(
    c: dict[str, Any],
    hz: str,
    a: str,
    dry: str | None,
    cap: list[str],
    t_end: float,
    site: dict[str, Any],
    case: str,
) -> dict[str, Any]:
    """One break-even cell. A row compares one measure only: the case's measure is the coastal
    one; a column whose figure is for another measure says so instead of showing it."""
    x = c[hz]
    code = _code(c["coastal"]["measure"])
    if _code(x["measure"]) != code:
        combined = c["combined"]["measure"]
        why = combined.split("; ", 1)[1] if "; " in combined else "it does not act here"
        what = x["measure"].split(": ", 1)[-1]
        others = [k for k in site["cases"] if k != case]
        where = f" is in the {others[0]} block" if others else " is not shown"
        return {
            "text": f"no break-even for the wall here ({why}); the break-even against rain of "
            f"the other measure ({what}){where}",
            "refs": [f"{a}/measure"],
            "measure": None,
        }
    if dry is not None:
        refs = [f"{a}/break_even_raise_7pct_main_usd/{f}" for f in FAMILIES]
        return {"text": dry, "refs": refs + cap, "measure": code}
    main = [x["break_even_raise_7pct_main_usd"][f] for f in FAMILIES]
    upper = [x.get(f"{UPPER}", {}).get(f, v) for f, v in zip(FAMILIES, main, strict=True)]
    refs = [f"{a}/break_even_raise_7pct_main_usd/{f}" for f in FAMILIES]
    if max(main) == 0 and max(upper) == 0:
        return {"text": "nothing to avoid", "refs": refs, "measure": code}
    if usd_range(main) == usd_range(upper):
        return {"text": usd_range(main), "refs": refs, "measure": code}
    refs += [f"{a}/{UPPER}/{f}" for f in FAMILIES]
    refs.append(f"{a.rsplit('/', 1)[0]}/coastal/t_end_y")
    return {
        "text": f"{usd_range(main)} with no credit for years rarer than the {t_end:,.0f}-year "
        f"level, up to {usd_range(upper)} with full credit for them",
        "refs": refs,
        "measure": code,
    }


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
            # break-even cost of the raise at 7%: published (no credit for years beyond the
            # curve's end) and, where it differs, the upper end with full credit for them
            cells["be"].append(_break_even(c, hz, a, dry if is_dry else None, cap, t_end, s, case))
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
        codes = dict.fromkeys(x["measure"] for x in cells["be"] if x.get("measure"))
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
            # unprotected first: "about 1 year in N if unprotected, 1 in M behind a wall"
            for c in sorted(coastal, key=lambda k: k == "protected"):
                refs += [
                    f"sites/{i}/cases/{c}/coastal/p_wet",
                    f"sites/{i}/cases/{c}/coastal/t_end_y",
                ]
                p = coastal[c]["p_wet"]
                if c == "protected":
                    parts.append(
                        f"1 in {years(1 / p)} ({pct(p)}) behind a +{design / FT:.1f} ft "
                        f"({design:.2f} m) NAVD88 wall"
                    )
                else:
                    parts.append(f"about 1 year in {years(1 / p)} ({pct(p)}) if unprotected")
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
    n = len(h["sites"])
    within = f"within the {t_end:,.0f}-year curve"
    refs.append("sites")
    if len(wet) == 1:
        text = (
            f"Of the {_word(n)} substations the sea reaches only {wet[0][0]} {within}: {wet[0][1]}."
        )
    else:
        text = (
            f"Of the {_word(n)} substations the sea reaches {_join(x for x, _ in wet)} {within}: "
            + "; ".join(f"{x}, {t}" for x, t in wet)
            + "."
        )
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
                "conditions": conditions(rec["checks"], Path(f["figure"]).name),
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
        n = c["value"].get("marks inside the domain", c["value"].get("marks"))
        return f"with {_word(n)} mark{'s' if n != 1 else ''} inside, bias and RMSE are not judged"
    if name == "ladder rungs run":
        planned = (
            c["threshold"].removeprefix("includes ")
            if isinstance(c["threshold"], str)
            else ", ".join(f"{x:g}" for x in c["threshold"])
        )
        if not c["value"]:
            return f"none of the planned solver ladder rungs ({planned} m) has run yet"
        done = ", ".join(f"{x:g}" for x in c["value"])
        return f"{len(c['value'])} of the planned ladder rungs ({planned} m) have run ({done} m)"
    if name == "solver not above the bathtub":
        return "the cross-check waits on the solver's ladder"
    if name == "transfer function from the solver's ladder":
        return f"results do not use the solver's ladder yet ({c['threshold']} needed)"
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


def conditions(checks: list[dict[str, Any]], figure: str = "") -> dict[str, list[str]]:
    """Condition lines (``records.condition_line``) of a record: ``open`` the failed and not
    judged, in full; ``passed`` the passed ones, shown folded. For a figure, ``passed`` keeps the
    checks that name it (by file name) when any does."""
    ordered = ordered_checks(checks)
    passed = [c for c in ordered if c["passed"] is True]
    if figure and any(figure in (c.get("figures") or ()) for c in checks):
        passed = [c for c in passed if figure in (c.get("figures") or ())]
    return {
        "open": [condition_line(c) for c in ordered if c["passed"] is not True],
        "passed": [condition_line(c) for c in passed],
    }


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
                "conditions": conditions(rec["checks"]),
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


#: the bullet of requirements §10 that the built band contradicts; replaced by a generated line
REPLACED = "Hazard sources disagree"


def band_line(c1: dict[str, Any], replaced: str) -> dict[str, Any]:
    """The hazard band at 100 years from the C1 record, in place of the requirement's planning
    note (quoted, never stated as fact)."""
    rows = c1["numbers"]["band_2026_m_and_ft_navd88"]
    k = next(i for i, r in enumerate(rows) if r["return_period_y"] == 100)
    r = rows[k]
    cmp_rows = c1["tables"]["chs_versus_planning_ft"]
    above = [-x["difference_ft"] for x in cmp_rows]
    note = re.search(r"by (about [\d.]+ ft)", replaced)
    quoted = note[1] if note else "a large difference"

    def lv(src: str) -> str:
        return f"{r[src + '_ft']:.2f} ft ({r[src + '_m']:.2f} m)"

    lc_ft, lc_m = r["central_ft"] - r["low_ft"], r["central_m"] - r["low_m"]
    w_ft, w_m = r["high_ft"] - r["low_ft"], r["high_m"] - r["low_m"]
    return {
        "text": f"At the 100-year level the built hazard band is low {lv('low')}, central "
        f"{lv('central')} and high {lv('high')} NAVD88: low and central differ by {lc_ft:.2f} ft "
        f"({lc_m:.2f} m) and low to high spans {w_ft:.2f} ft ({w_m:.2f} m); the requirement's "
        f"planning note of {quoted} between sources is not found in the downloaded data (its "
        f"planning CHS values were {min(above):.2f} to {max(above):.2f} ft above the download).",
        "source": "C1 record, in place of a planning note of requirements §10",
        "refs": [
            f"record:c1:numbers/band_2026_m_and_ft_navd88/{k}",
            "record:c1:tables/chs_versus_planning_ft",
            "quote:" + quoted,
        ],
        "generated": True,
    }


def limits_block(root: Path, d: dict[str, Any]) -> list[dict[str, Any]]:
    h, c1, c2 = d["headline"], d["records"]["c1"], d["records"]["c2"]
    req = root / REQUIREMENTS.relative_to(paths.ROOT)
    out = []
    for x in limitations(req):
        if x.startswith(REPLACED):
            out.append(band_line(c1, x))
        else:
            out.append({"text": x, "source": "requirements §10", "refs": []})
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
            "extrapolated; years rarer than a hazard curve's end are counted at the end's depth, "
            "which understates their loss (their share of each loss is given under the table).",
            "source": "headline.json",
            "refs": [],
        }
    )
    out.append({"text": rain_only_line(req), "source": "requirements §2", "refs": []})
    gauge = gauge_line(root, h)
    if gauge:
        out.append(gauge)
    out.append(RIVER_LINE)
    return out


#: why river (fluvial) flooding is not a third hazard in this square
RIVER_LINE = {
    "text": "River flooding is not a separate hazard in this study. The East River is a tidal "
    "strait that connects Long Island Sound with New York Upper Bay, not a river with a flood of "
    "its own: its high water is storm tide, which this section covers. The gauge record and the "
    "hazard curves are total still-water levels, so they already hold whatever river flow adds "
    "at the gauge or the save point. No stream with its own catchment is modelled in the "
    "square [P]. Not covered: a storm that brings heavy rain and storm tide together, and "
    "drains that cannot empty against a high river level.",
    "source": "NOAA, U.S. Coast Pilot 2, Chapter 9 (edition of 29 Nov 2026), on the East River",
    "refs": [],
}


#: The Battery's annual maxima, hourly record (NOAA CO-OPS 8518750); the years used are those
#: after the gap of 1922 to 1925
GAUGE_TABLE = "src/flood_lab/coastal/data/battery_annual_8518750.csv"
GAUGE_FIRST_YEAR = 1927
TRANSFER_TABLE = "site/flood/data/coastal/transfer_functions.csv"
RESULTS_TABLE = "site/flood/data/coastal/substation_coastal_results.csv"


def gauge_line(root: Path, h: dict[str, Any]) -> dict[str, Any] | None:
    """How often the gauge record reached the lead coastal site's ground level, beside what the
    hazard curves say: the two disagree, and the page's figures follow the curves."""
    import csv

    table = root / GAUGE_TABLE
    if not table.exists():
        return None
    with table.open() as handle:
        rows = list(csv.DictReader(x for x in handle if not x.startswith("#")))
    used = [
        (int(r["year"]), float(r["max_m"]))
        for r in rows
        if int(r["year"]) >= GAUGE_FIRST_YEAR and r["max_m"]
    ]
    site = h["sites"][0]
    with (root / TRANSFER_TABLE).open() as handle:
        ground = next(
            float(r["ground_m"])
            for r in csv.DictReader(handle)
            if r["LocNumber"] == site["site"] and r["source"] == "sfincs"
        )
    with (root / RESULTS_TABLE).open() as handle:
        p_wet = {
            r["hazard_source"]: float(r["p_wet"])
            for r in csv.DictReader(handle)
            if r["site"] == site["site"] and r["case"] == "unprotected" and r["hazard"] == "coastal"
        }
    reached = sorted(x for x in used if x[1] >= ground)
    below = max((x for x in used if x[1] < ground), key=lambda x: x[1])
    names = ", ".join(f"{y}, {metres(v)}" for y, v in reached) or "none"
    return {
        "text": f"The gauge record and the hazard curves disagree on how often the sea reaches "
        f"{site['name']}'s ground level ({metres(ground)} NAVD88). In The Battery's hourly record, "
        f"{used[0][0]} to {used[-1][0]} ({len(used)} years with data, as recorded, not adjusted "
        f"for the rise in sea level since), the annual maximum reached that level in "
        f"{len(reached)} of them ({names}); the next highest was {metres(below[1])} ({below[0]}). "
        f"The hazard curves, built from surge models of synthetic storms, give "
        f"{one_in(p_wet['central'])} on the central curve and {one_in(p_wet['low'])} on the low "
        "one. The figures on this page follow the hazard curves.",
        "source": "NOAA CO-OPS 8518750 hourly heights, retrieved 2026-12-01; "
        "substation_coastal_results.csv",
        "refs": [],
    }


# --- notes under the table (items with numbers carry references) -----------------------------


def _pct_range(values: list[float]) -> str:
    lo, hi = min(values), max(values)
    return pct(lo) if pct(lo) == pct(hi) else f"{pct(lo)} to {pct(hi)}"


def notes_block(root: Path, d: dict[str, Any], table: dict[str, Any]) -> list[dict[str, Any]]:
    h, curves, records = d["headline"], d["curves"], d["records"]
    t_end = _t_end(h)
    f6 = json.loads((root / F6_METRICS.relative_to(paths.ROOT)).read_text(encoding="utf-8"))
    out = []
    # what "water" means in each column (item 7)
    i, case = _rows(h)[0]
    rain = f"sites/{i}/cases/{case}/rain/depth_measure"
    out.append(
        {
            "text": "Chance of water. Coastal: still water above the site's ground level, which "
            "is taken as the 5th percentile of the site's open ground [P], so about a twentieth "
            "of the yard's open ground lies lower and can be wet before the site counts as wet. "
            f"Rain: at least {f6['dry_threshold_m']:g} m of water by the rain study's "
            f"{h['sites'][i]['cases'][case]['rain']['depth_measure']}. The combined chance (one "
            "minus the product of the two chances of staying dry) therefore joins two "
            "definitions.",
            "refs": ["f6:dry_threshold_m", rain],
        }
    )
    # break-even ranges (item 1)
    for g in table["groups"]:
        k = next(j for j, s in enumerate(h["sites"]) if s["site"] == g["site"])
        c = h["sites"][k]["cases"][g["case"]]["coastal"]
        a = f"sites/{k}/cases/{g['case']}/coastal"
        main = [c["break_even_raise_7pct_main_usd"][f] for f in FAMILIES]
        upper = [c.get(UPPER, {}).get(f, v) for f, v in zip(FAMILIES, main, strict=True)]
        if usd_range(main) == usd_range(upper):
            continue
        out.append(
            {
                "text": f"Break-even of the raise at {g['name']}, {g['case']} ({c['measure']}): "
                f"the published figure, {usd_range(main)} over the four curve families, takes no "
                f"credit for years rarer than the {t_end:,.0f}-year level, where the raised "
                "wall's benefit lies beyond the end of the hazard curve; with full credit for "
                f"those years it is {usd_range(upper)}. The benefit lies between the two.",
                "refs": [
                    *(f"{a}/break_even_raise_7pct_main_usd/{f}" for f in FAMILIES),
                    *(f"{a}/{UPPER}/{f}" for f in FAMILIES),
                    f"{a}/t_end_y",
                    f"{a}/measure",
                ],
            }
        )
    # years beyond the curve's end (item 4)
    parts, refs = [], []
    low_part = ""
    for g in table["groups"]:
        k = next(j for j, s in enumerate(h["sites"]) if s["site"] == g["site"])
        c = h["sites"][k]["cases"][g["case"]]["coastal"]
        a = f"sites/{k}/cases/{g['case']}/coastal/{SHARE}"
        shares = [c.get(SHARE, {}).get(f, {}).get("central") for f in FAMILIES]
        if c.get("status") != "wet" or any(x is None for x in shares):
            continue
        parts.append(f"{g['name']} {g['case']} {_pct_range(shares)}")
        refs += [f"{a}/{f}/central" for f in FAMILIES]
        refs.append(f"sites/{k}/cases/{g['case']}/coastal/t_end_y")
        if g["case"] == "protected":
            low = [c[SHARE][f]["low"] for f in FAMILIES]
            ends = [
                (j, x["t_end_y"])
                for j, x in enumerate(curves["curves"])
                if x["site"] == g["site"]
                and x["case"] == "protected"
                and x["hazard_source"] == "low"
            ]
            low_part = (
                f"; on the low hazard source, whose curve ends at {ends[0][1]:,.0f} years, the "
                f"protected case's share is {_pct_range(low)}"
            )
            refs += [f"{a}/{f}/low" for f in FAMILIES] + [f"curves:curves/{ends[0][0]}/t_end_y"]
    if parts:
        out.append(
            {
                "text": "Years rarer than the end of the hazard curve are counted at the end's "
                "depth, which understates their loss. Share of the coastal expected annual loss "
                f"that comes from those years, central source (beyond {t_end:,.0f} years), "
                f"range over the four curve families: {'; '.join(parts)}{low_part}.",
                "refs": refs,
            }
        )
    # the transfer function and the solver so far (item 4)
    out.append(transfer_note(h, records))
    # the headline's own notes that nothing above restates
    for k, n in enumerate(h["notes"]):
        if n == h["disclaimer"] or any(w in n for w in NOTES_RESTATED):
            continue
        out.append({"text": n, "refs": [f"notes/{k}"]})
    return out


#: headline notes restated above with sizes from the data (or, for "lower bound", withdrawn)
NOTES_RESTATED = ("Coastal P(wet)", "lower bound", "upper_full_tail_credit", SHARE)


def transfer_note(h: dict[str, Any], records: dict[str, Any]) -> dict[str, Any]:
    tf = h["transfer_function"]
    c3, c4 = records["c3"], records["c4"]
    rungs = c3["numbers"]["rungs_run"]
    table = c4["tables"]["transfer_functions"]
    col = {name: j for j, name in enumerate(table["columns"])}
    rows = table["rows"]
    pairs, refs, dry = [], ["record:c3:numbers/rungs_run"], set()
    for rung in rungs:
        for j, r in enumerate(rows):
            if r[col["source"]] != "sfincs" or r[col["peak_m"]] != rung:
                continue
            m = next(
                (q, b)
                for q, b in enumerate(rows)
                if b[col["source"]] == "bathtub"
                and b[col["LocNumber"]] == r[col["LocNumber"]]
                and b[col["peak_m"]] == rung
            )
            if r[col["depth_m"]] == 0 and m[1][col["depth_m"]] == 0:
                dry.add(r[col["name"]])
                continue
            pairs.append(
                f"{r[col['name']]} at {rung:g} m: solver {r[col['depth_m']]:.3f} m, bathtub "
                f"{m[1][col['depth_m']]:.3f} m"
            )
            refs += [
                f"record:c4:tables/transfer_functions/rows/{j}",
                f"record:c4:tables/transfer_functions/rows/{m[0]}",
            ]
    largest = c4["numbers"]["largest_solver_minus_bathtub_m"]
    refs.append("record:c4:numbers/largest_solver_minus_bathtub_m")
    verdict = VERDICT[c4["passed"]] if c4["checks"] else "not judged"
    lead = (
        "While the bathtub is the transfer function (now: "
        if "bathtub" in tf
        else "The bathtub, kept as a cross-check of the solver (transfer function now: "
    )
    if not rungs:
        so_far = "no solver rung has run yet, so the bathtub is not yet compared with the solver."
    else:
        so_far = (
            f"Solver rungs run so far: {', '.join(f'{x:g}' for x in rungs)} m NAVD88; "
            + "; ".join(pairs)
            + (f"; {_join(sorted(dry))} dry on these rungs in both" if dry else "")
            + f". Largest solver-minus-bathtub depth at any site: "
            f"{max(largest.values()):.3f} m (C4 record: {verdict})."
        )
    return {
        "text": f"{lead}{tf}), it overstates depth behind narrow openings: it fills every pixel "
        f"below the level that is joined to the river, at once. {so_far}",
        "refs": refs,
    }


# --- sea-level stress lines (item 6) ------------------------------------------------------------


def stress_block(h: dict[str, Any]) -> list[dict[str, Any]]:
    rows = h.get("stress", {}).get("rows", [])
    out: list[dict[str, Any]] = []
    for k, r in enumerate(rows):
        if not out or out[-1]["label"] != r["label"]:
            out.append({"label": r["label"], "rows": []})
        a = f"stress/rows/{k}"
        if r["status"] == "dry_to_cap" or r["p_wet"] is None:
            wet = _cell(dry_text(r["t_end_y"]), [f"{a}/t_end_y"])
            eal = _cell(dry_text(r["t_end_y"]), [f"{a}/t_end_y"])
            depth = _cell(dry_text(r["t_end_y"]), [f"{a}/t_end_y"])
        else:
            wet = _cell(one_in(r["p_wet"]), [f"{a}/p_wet"])
            v = [r["eal_mid"][f] for f in FAMILIES]
            eal = _cell(usd_range(v), [f"{a}/eal_mid/{f}" for f in FAMILIES])
            d100 = r["depth_100y_m"]
            depth = _cell(
                metres(d100) if d100 else "dry at the 100-year level", [f"{a}/depth_100y_m"]
            )
        out[-1]["rows"].append({"name": r["name"], "case": r["case"], "cells": [wet, depth, eal]})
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
    table = table_block(h, design)
    table["notes"] = notes_block(root, d, table)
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
        "table": table,
        "stress": {
            "columns": [
                "Chance of water in a year",
                "Depth at 100 years",
                "Expected annual loss, four curve families, mid value [P]",
            ],
            "lines": stress_block(h),
        },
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
