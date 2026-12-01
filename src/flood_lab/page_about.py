"""The About page of the flood lab (rain and coastal together): ``site/flood/data/about.json``.

    uv run --extra flood python -m flood_lab.page_about

Reads only generated or committed files: the main page's data (``site/flood/data/page.json``), the
coastal section (``site/flood/data/coastal/section.json``), the records of the test gallery, the
Sandy high-water marks (``site/flood/data/coastal/sandy_hwm.csv``) and the stage tables of the two
plans. It writes three things:

* ``site/flood/data/about.json``, which ``site/flood/about/about.js`` lays out without formatting
  or computing anything;
* the two Mermaid sources ``docs/flood/figures/diagrams/about-architecture.mmd`` and
  ``coastal-stages.mmd`` (generated, so that the CRC version and each coastal stage's verdict are
  read from the data; ``just flood-about`` renders them with ``mmdc`` as ``just flood-diagrams``
  does);
* copies of the rendered diagrams under ``site/flood/about/figures/`` (when they are rendered).

Every number shown in the answer and the Sandy section is listed under ``values`` with the
address it was read from, so the test can check each against its source. Verdicts are worded by
``records.condition_line``.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

from . import paths
from .gallery import load_records
from .records import condition_line

OUT = paths.SITE / "data" / "about.json"
PAGE = paths.SITE / "data" / "page.json"
SECTION = paths.SITE / "data" / "coastal" / "section.json"
HWM = paths.SITE / "data" / "coastal" / "sandy_hwm.csv"
PLAN = paths.DOCS / "plan.md"
COASTAL_PLAN = paths.DOCS / "coastal_implementation_plan.md"
DIAGRAMS = paths.FIGURES / "diagrams"
ARCH = DIAGRAMS / "about-architecture.mmd"
STAGES_MMD = DIAGRAMS / "coastal-stages.mmd"
COPIES = paths.SITE / "about" / "figures"
SANDY = "c2"
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
VERDICT = {True: "pass", False: "fail", None: "not judged"}
#: numeric columns of sandy_hwm.csv
CSV_NUMBERS = {"elev_m", "elev_ft", "outside_square_m", "lat", "lon"}

# --- who does the work ------------------------------------------------------------------------

#: legend of the architecture diagram: id, label, fill, stroke (the colours of as-built-flow.mmd)
OWNERS = {
    "crc": ("CRC {crc} (crc-sdk, crc-framework)", "#dcfce7", "#15803d"),
    "framework": ("Other frameworks", "#ffedd5", "#c2410c"),
    "public": ("Public data sources", "#dbeafe", "#1d4ed8"),
    "here": ("Built here (flood_lab and crc_event_loss)", "#e5e7eb", "#4b5563"),
}

#: the boxes of the architecture diagram: id, lane, label, owner, evidence (file or record that
#: shows who does the step). The labels hold no numbers.
BOXES: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "RS",
        "rain",
        "Rain record: NOAA AORC hourly rain; MRMS radar rain for the two storm replays",
        "public",
        "hazard/aorc_rainyday.py (AORC to RainyDay's input); record f3-model (MRMS replays)",
    ),
    (
        "GS",
        "rain",
        "Ground and drainage: USGS 3DEP lidar, building footprints, NYC stormwater flood maps",
        "public",
        "records f1-terrain, second-reader-nyc-stormwater-flood-maps",
    ),
    (
        "RC",
        "rain",
        "Storm catalogue: RainyDay stochastic storm transposition into synthetic years",
        "framework",
        "hazard/rainyday_run.py starts RainyDay at a pinned commit; facts/rainyday.toml",
    ),
    (
        "MB",
        "rain",
        "Model build: HydroMT-SFINCS, in its own builder environment",
        "framework",
        "hazard/sfincs_model.py (uv run --no-project --with hydromt-sfincs); "
        "record f0-solver-timing (builder:hydromt-sfincs)",
    ),
    (
        "RR",
        "rain",
        "Solver runs: SFINCS in Docker, the catalogue storms and the two replays",
        "framework",
        "hazard/run_sfincs.py (IMAGE deltares/sfincs-cpu); record f0-solver-timing (sfincs_image)",
    ),
    (
        "EM",
        "rain",
        "Emulator: a U-Net trained here on PyTorch, corrects the nearest solver run",
        "here",
        "emulator/train.py (import torch); record f9 (software torch)",
    ),
    (
        "HS",
        "coastal",
        "Hazard sources: USACE CHS/NACCS, NOAA CO-OPS extreme water levels, FEMA flood studies",
        "public",
        "record c1 inputs; section.json figures (hazard band sources)",
    ),
    (
        "HC",
        "coastal",
        "Hazard curve: still-water level against annual exceedance probability, datum harness",
        "here",
        "coastal/hazard.py, coastal/datums.py (no CRC import)",
    ),
    (
        "BT",
        "coastal",
        "The Battery: NOAA CO-OPS observed water levels during Sandy",
        "public",
        "record c2 inputs (api.tidesandcurrents.noaa.gov)",
    ),
    (
        "SR",
        "coastal",
        "Sandy replay: SFINCS on the rain study's grid, the observed record at the river boundary",
        "framework",
        "coastal/sandy_replay.py, coastal/boundary.py (hazard.sfincs_model); record c2 "
        "(numbers.run.solver)",
    ),
    (
        "OB",
        "coastal",
        "Sandy evidence: USGS STN high-water marks, FEMA MOTF depth grid",
        "public",
        "record c2 inputs (api.waterdata.usgs.gov, arcgis.com item)",
    ),
    (
        "LD",
        "coastal",
        "Ladder: SFINCS runs at fixed peak still-water levels at the river boundary",
        "framework",
        "coastal/run_levels.py (hazard.run_sfincs.run); record c3",
    ),
    (
        "TF",
        "coastal",
        "Transfer function: boundary level to depth at each substation; bathtub cross-check",
        "here",
        "coastal/sites.py, coastal/bathtub.py; records c3, c4",
    ),
    (
        "AS",
        "join",
        "Assets and curves: OpenStreetMap substations, NSI, PLUTO; published damage curves",
        "public",
        "record f1-assets; curves/curves.yaml",
    ),
    (
        "DA",
        "join",
        "Depth at each asset: per storm (rain), per still-water level (coastal)",
        "here",
        "hazard/at_assets.py; coastal/sites.py",
    ),
    (
        "DF",
        "crc",
        "Depth-frequency curves: Dataset.from_quantiles, QuantileCurve, TailCompletion",
        "crc",
        "risk/crc_load.py (crc_sdk), risk/coastal_crc.py and risk/metrics.py (crc_framework)",
    ),
    (
        "IM",
        "crc",
        "Damage curves as Impact.tabulated; damage ratio per storm by Impact.evaluate",
        "crc",
        "risk/crc_adapter.py, risk/coastal_crc.py (crc_framework)",
    ),
    (
        "EL",
        "crc",
        "Event-loss table and sums per year: crc_event_loss, an extension of CRC written here",
        "here",
        "src/crc_event_loss (imports crc_framework); risk/event_loss.py",
    ),
    (
        "LS",
        "crc",
        "Loss statistics: Distribution, Impact.expectation, expected annual loss, VaR, CVaR",
        "crc",
        "risk/metrics.py, risk/coastal_crc.py (crc_framework)",
    ),
    (
        "ME",
        "out",
        "Measures: modified damage curves (raise, wall, dry floodproofing), back through CRC",
        "here",
        "risk/measures.py (curves go back to CRC by Impact.tabulated)",
    ),
    (
        "BE",
        "out",
        "Break-even cost and benefit-cost ratio",
        "here",
        "risk/benefit_cost.py (numpy; the ratio's distribution from CRC's Distribution.empirical)",
    ),
    (
        "CO",
        "out",
        "Rain plus coastal: independent hazards, chances combined, losses added year by year",
        "here",
        "coastal/loss.py (CRC impacts through risk/coastal_crc.py)",
    ),
)

#: edges: from, to, dashed
EDGES: tuple[tuple[str, str, bool], ...] = (
    ("RS", "RC", False),
    ("RS", "RR", False),
    ("GS", "MB", False),
    ("MB", "RR", False),
    ("RC", "RR", False),
    ("RR", "EM", False),
    ("EM", "DA", False),
    ("RR", "DA", False),
    ("HS", "HC", False),
    ("BT", "SR", False),
    ("OB", "SR", True),
    ("SR", "LD", False),
    ("HC", "TF", False),
    ("LD", "TF", False),
    ("TF", "DA", False),
    ("AS", "IM", False),
    ("DA", "DF", False),
    ("DA", "IM", False),
    ("IM", "EL", False),
    ("DF", "LS", False),
    ("EL", "LS", False),
    ("LS", "ME", False),
    ("ME", "BE", False),
    ("LS", "CO", False),
)

LANES = {
    "rain": "Rain (pluvial)",
    "coastal": "Coastal (storm tide)",
    "join": "Both hazards",
    "crc": "Through CRC",
    "out": "Measures and results",
}

#: the framework behind each stage, read from the code (module docstrings and imports)
STAGE_FRAMEWORKS = {
    "F0": "CRC (calls on toy data); SFINCS and HydroMT-SFINCS stood up and timed",
    "F1": "Public data (lidar, footprints, OSM, NSI, PLUTO); flood_lab",
    "F2": "CRC loaders (crc-sdk); second readers written in flood_lab",
    "F3": "HydroMT-SFINCS, SFINCS (Docker); MRMS radar rain",
    "F4": "RainyDay, SFINCS; CRC (Dataset.from_quantiles, from_raster)",
    "F5": "flood_lab comparisons; USGS marks, FloodNet sensors, 311, Storm Events",
    "F6": "CRC (Impact.tabulated, evaluate, Distribution); crc_event_loss (extension written here)",
    "F7": "flood_lab (measures, benefit-cost); CRC (Impact.tabulated, Distribution.empirical)",
    "F8": "flood_lab (trigger indices, label fusion)",
    "F9": "PyTorch (emulator written in flood_lab); crc_event_loss",
    "FA": "CRC (Impact.tabulated); flood_lab",
    "F11": "flood_lab (page); CRC (re-run of one asset)",
    "C0": "flood_lab (inventory and rain-only regression)",
    "C1": "Public data (USACE CHS/NACCS, NOAA CO-OPS, FEMA); flood_lab datum harness",
    "C2": "SFINCS (Docker); NOAA CO-OPS, USGS STN, FEMA MOTF",
    "C3": "SFINCS (Docker); flood_lab transfer function",
    "C4": "flood_lab (bathtub, scipy)",
    "C5": "CRC (QuantileCurve, TailCompletion)",
    "C6": "CRC (Impact.expectation, evaluate); flood_lab (combination, break-even)",
    "C7": "flood_lab (page section, slide, provenance)",
    "C8": "flood_lab (gauge record, payout rules); scipy (GEV fit); NOAA CO-OPS hourly heights",
}

# --- formatting of the values the test re-reads ------------------------------------------------

FORMATS: dict[str, Callable[[Any], str]] = {
    "text": str,
    "m3": lambda v: f"{v:.3f} m",
    "m2": lambda v: f"{v:.2f} m",
    "ft1": lambda v: f"{v:.1f} ft",
    "int": lambda v: f"{v:,.0f}",
    "pct1": lambda v: f"{100 * v:.1f}%",
    "dec3": lambda v: f"{v:.3f}",
    "dist": lambda v: f"{v:,.0f} m",
    "condition": condition_line,
}


class Values:
    """Collects every value shown, with the address it came from and its formatting."""

    def __init__(self, sources: dict[str, Any]) -> None:
        self.sources = sources
        self.items: list[dict[str, Any]] = []

    def __call__(self, ref: str, fmt: str) -> str:
        value = resolve_ref(ref, self.sources)
        shown = FORMATS[fmt](value)
        item = {"ref": ref, "fmt": fmt, "shown": shown}
        if item not in self.items:
            self.items.append(item)
        return shown


def resolve(doc: Any, address: str) -> Any:
    x = doc
    for part in address.split("/"):
        x = x[int(part)] if isinstance(x, list) else x[part]
    return x


def resolve_ref(ref: str, sources: dict[str, Any]) -> Any:
    """``page:<address>``, ``section:<address>``, ``record:<id>:<address>`` or
    ``csv:<mark id>:<column>`` (``sandy_hwm.csv``, numeric columns as numbers)."""
    kind, rest = ref.split(":", 1)
    if kind == "record":
        rid, address = rest.split(":", 1)
        return resolve(sources["records"][rid], address)
    if kind == "csv":
        mark, column = rest.split(":", 1)
        row = sources["hwm"][mark]
        value = row[column]
        return float(value) if column in CSV_NUMBERS else value
    return resolve(sources[kind], rest)


# --- inputs -------------------------------------------------------------------------------------


def _rel(root: Path, path: Path) -> Path:
    return root / path.relative_to(paths.ROOT)


def inputs(root: Path = paths.ROOT) -> dict[str, Any]:
    records = {r["id"]: r for r in load_records(_rel(root, paths.RECORDS))}
    with _rel(root, HWM).open(encoding="utf-8", newline="") as f:
        hwm = {row["id"]: row for row in csv.DictReader(f)}
    return {
        "page": json.loads(_rel(root, PAGE).read_text(encoding="utf-8")),
        "section": json.loads(_rel(root, SECTION).read_text(encoding="utf-8")),
        "records": records,
        "hwm": hwm,
        "plan": stage_titles(_rel(root, PLAN), "F"),
        "coastal_plan": stage_titles(_rel(root, COASTAL_PLAN), "C"),
    }


def stage_titles(path: Path, letter: str) -> dict[str, str]:
    """``| F4 | Storm catalogue and batch runs | 8 | F3 |`` rows of a plan's stage table (the
    one whose third column is the hours)."""
    found: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if (
            line.startswith("|")
            and len(cells) >= 3
            and cells[0].startswith(letter)
            and cells[0][1:].isdigit()
            and re.fullmatch(r"[0-9:]+", cells[2])
        ):
            # a planning note in brackets at the end ("(cut first)") is not the stage's title
            found.setdefault(cells[0], re.sub(r"\s*\([^)]*\)$", "", cells[1]))
    if not found:
        raise ValueError(f"no stage table in {path}")
    return found


# --- blocks -------------------------------------------------------------------------------------


def crc_version(page: dict[str, Any]) -> str:
    sdk, fw = page["software"]["crc-sdk"], page["software"]["crc-framework"]
    return sdk if sdk == fw else f"crc-sdk {sdk}, crc-framework {fw}"


def legend(page: dict[str, Any]) -> list[dict[str, str]]:
    version = crc_version(page)
    return [
        {"id": k, "label": label.format(crc=version), "fill": fill, "stroke": stroke}
        for k, (label, fill, stroke) in OWNERS.items()
    ]


def answer_block(d: dict[str, Any], v: Values) -> dict[str, Any]:
    lead = d["page"]["sites"][d["page"]["lead"]]["name"]
    return {
        "question": (
            f"Should a substation on the Brooklyn waterfront ({lead} leads the rain study, "
            "Farragut the coastal one) be raised, and what does flooding from rain and from the "
            "sea cost at the four substations of the study square?"
        ),
        "lead": lead,
        "rain": v("page:captions/answer", "text"),
        "rain_limit": v("page:captions/answer_limit", "text"),
        "coastal": v("section:answer/text", "text"),
    }


def _mmd_label(text: str) -> str:
    return text.replace('"', "#quot;")


def architecture_mmd(page: dict[str, Any]) -> str:
    leg = legend(page)
    lines = [
        "%% Generated by python -m flood_lab.page_about; do not edit. Colours: who does the work.",
        '%%{init: {"themeVariables": {"fontSize": "20px"}}}%%',
        "flowchart TD",
        '  subgraph KEY["Key: who does the work"]',
        "    direction LR",
    ]
    for item in leg:
        lines.append(f'    K_{item["id"]}["{_mmd_label(item["label"])}"]')
    lines.append("  end")
    for lane, title in LANES.items():
        lines.append(f'  subgraph L_{lane}["{title}"]')
        for box, box_lane, label, _, _ in BOXES:
            if box_lane == lane:
                lines.append(f'    {box}["{_mmd_label(label)}"]')
        lines.append("  end")
    for a, b, dashed in EDGES:
        lines.append(f"  {a} {'-.->' if dashed else '-->'} {b}")
    for item in leg:
        lines.append(
            f"  classDef {item['id']} fill:{item['fill']},stroke:{item['stroke']},"
            "color:#111,stroke-width:2px"
        )
    for item in leg:
        ids = [b[0] for b in BOXES if b[3] == item["id"]] + [f"K_{item['id']}"]
        lines.append(f"  class {','.join(ids)} {item['id']}")
    return "\n".join(lines) + "\n"


def coastal_stages(d: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for stage, title in d["coastal_plan"].items():
        rid = stage.lower()
        rec = d["records"].get(rid)
        if rec is None:
            continue
        out.append(
            {
                "stage": stage,
                "plan_title": title,
                "record": rid,
                "title": rec["title"],
                "verdict": VERDICT[rec["passed"]],
                "checks": len(rec["checks"]),
            }
        )
    return out


def stages_mmd(stages: list[dict[str, Any]]) -> str:
    lines = [
        "%% Generated by python -m flood_lab.page_about from the records; do not edit.",
        "flowchart TD",
    ]
    half = (len(stages) + 1) // 2
    for row, part in enumerate((stages[:half], stages[half:])):
        lines += [f'  subgraph R{row}[" "]', "    direction LR"]
        for s in part:
            label = f"<b>{s['stage']}</b> {s['plan_title']}<br/>verdict: {s['verdict']}"
            lines.append(f'    {s["stage"]}["{_mmd_label(label)}"]')
        lines.append("  end")
    for part in (stages[:half], stages[half:]):
        for a, b in zip(part, part[1:], strict=False):
            lines.append(f"  {a['stage']} --> {b['stage']}")
    # subgraph to subgraph, so that each row keeps its direction (Mermaid drops a subgraph's
    # direction when one of its nodes links outside it)
    lines.append("  R0 --> R1")
    lines += [
        "  classDef pass fill:#dcfce7,stroke:#15803d,color:#111,stroke-width:2px",
        "  classDef fail fill:#fde2dd,stroke:#b42318,color:#111,stroke-width:2px",
        "  classDef nj fill:#f3f4f6,stroke:#6b7280,color:#111,stroke-width:2px",
        "  style R0 fill:#ffffff,stroke:#ffffff",
        "  style R1 fill:#ffffff,stroke:#ffffff",
    ]
    for verdict, cls in (("pass", "pass"), ("fail", "fail"), ("not judged", "nj")):
        ids = [s["stage"] for s in stages if s["verdict"] == verdict]
        if ids:
            lines.append(f"  class {','.join(ids)} {cls}")
    return "\n".join(lines) + "\n"


def diagrams_block(page: dict[str, Any]) -> dict[str, Any]:
    return {
        "legend": legend(page),
        "boxes": [
            {"id": b, "lane": LANES[lane], "label": label, "owner": owner, "evidence": ev}
            for b, lane, label, owner, ev in BOXES
        ],
        "architecture": {
            "png": "figures/about-architecture.png",
            "svg": "figures/about-architecture.svg",
            "source": "docs/flood/figures/diagrams/about-architecture.mmd",
            "alt": "Architecture of the study: a rain lane and a coastal lane join at depth at "
            "each asset and continue through CRC to loss, measures, break-even and the combined "
            "rain-plus-coastal figures; each box coloured by who does the work.",
            "caption": "Each box is coloured by who does the work, read from the code: which "
            "modules import crc-sdk or crc-framework, what runs in Docker or in its own "
            "environment, and which data are downloaded. The dashed arrow: the Sandy replay is "
            "compared with the marks and FEMA's grid. The table under the diagram names the "
            "evidence for each box.",
        },
        "stages": {
            "png": "figures/coastal-stages.png",
            "svg": "figures/coastal-stages.svg",
            "source": "docs/flood/figures/diagrams/coastal-stages.mmd",
            "alt": "The coastal addition stage by stage, each with the verdict of its record.",
            "caption": "Stage titles from the coastal implementation plan; each verdict is read "
            "from the stage's record when the page data is built.",
        },
    }


def _link(href: str, label: str) -> dict[str, str]:
    return {"href": href, "label": label}


def steps_block(d: dict[str, Any]) -> list[dict[str, Any]]:
    p = d["page"]
    runs, years = p["catalogue"]["runs"], p["catalogue"]["M"]
    families = len(p["families"])
    recs = list(d["records"].values())
    tally = {w: sum(VERDICT[r["passed"]] == w for r in recs) for w in VERDICT.values()}
    return [
        {
            "title": "Sources",
            "text": [
                "Every input is a public dataset. Rain comes from NOAA's AORC hourly record and "
                "MRMS radar; ground from USGS 3DEP lidar; coastal water levels from the USACE "
                "Coastal Hazards System, NOAA's gauge at The Battery and FEMA flood studies; "
                "assets from OpenStreetMap, the National Structure Inventory and PLUTO.",
                "Each source has a data card in the gallery. Where a source is read through "
                "CRC's loaders, a second reader written without seeing the loader checks it.",
            ],
            "used": ["public data", "CRC loaders (crc-sdk)"],
            "links": [
                _link("../#checks", "Sources table on the main page"),
                _link("../tests/#record-f2-primer", "F2 primer record"),
                _link("../tests/#record-c1", "C1 record (coastal sources)"),
            ],
        },
        {
            "title": "Hazard",
            "text": [
                "Rain: RainyDay transposes observed storms into a catalogue of synthetic years; "
                f"{runs:,} catalogue storms, weighted to {years:,} synthetic years, were run "
                "through SFINCS on a model built with HydroMT-SFINCS. A U-Net emulator trained "
                "on those runs predicts depth for storms without a solver run.",
                "Coastal: a still-water hazard curve (storm tide, waves excluded) is assembled "
                "from CHS, NOAA and FEMA levels. SFINCS was run first on Sandy and then on a "
                "ladder of fixed peak still-water levels at the river boundary.",
            ],
            "used": ["RainyDay", "HydroMT-SFINCS", "SFINCS", "PyTorch", "public data"],
            "links": [
                _link("../tests/#record-f4", "F4 record (catalogue and runs)"),
                _link("../tests/#record-f9", "F9 record (emulator)"),
                _link("../tests/#record-c1", "C1 record (hazard band)"),
                _link("../tests/#record-c3", "C3 record (ladder)"),
            ],
        },
        {
            "title": "Depth at assets",
            "text": [
                "Rain: the depth each storm leaves at each asset is read from the solver's grid "
                "(the point route); a grid route through CRC's raster loader is kept for "
                "comparison.",
                "Coastal: depth at a substation is the still-water level at the site less its "
                "ground level from lidar, floored at zero. Between the ladder's rungs the level "
                "is interpolated; above the top rung nothing is returned, and a site the runs "
                "left dry stays dry.",
            ],
            "used": ["flood_lab", "SFINCS output", "CRC (Dataset.from_raster, comparison)"],
            "links": [
                _link("../#card", "Lead-asset card"),
                _link("../tests/#record-f3-sites", "F3 sites record"),
                _link("../tests/#record-c3", "C3 record (transfer function)"),
                _link("../tests/#record-c4", "C4 record (bathtub cross-check)"),
            ],
        },
        {
            "title": "Damage curves",
            "text": [
                "Depth becomes a damage ratio through published curves: "
                f"{families} curve families for substations, whose spread is shown rather than "
                "averaged, and Hazus curves for buildings.",
                "Each curve is handed to CRC as Impact.tabulated, linear between points; a "
                "depth outside the table is refused, not extrapolated.",
            ],
            "used": ["CRC (Impact.tabulated)", "published curves"],
            "links": [
                _link("../#card", "Curve families on the lead-asset card"),
                _link("../#assets", "Two asset classes"),
                _link("../tests/#record-f6", "F6 record"),
            ],
        },
        {
            "title": "Loss through CRC",
            "text": [
                "Rain: CRC evaluates the damage ratio per storm and asset. The event-loss table "
                "and the sums per synthetic year, which carry the dependence between assets, "
                "come from crc_event_loss, an extension of CRC written here and not reviewed by "
                "CRC's authors; CRC's Distribution then gives expected annual loss, VaR and CVaR.",
                "Coastal: the depth-frequency curve of each substation goes into CRC as a "
                "QuantileCurve, and the expected annual damage ratio is Impact.expectation of "
                "the completed distribution.",
            ],
            "used": ["CRC (Impact, Distribution, QuantileCurve)", "crc_event_loss (extension)"],
            "links": [
                _link("../#flow", "What CRC did and what was added"),
                _link("../#loss-curves", "Loss curves"),
                _link("../tests/#record-c5", "C5 record"),
                _link("../tests/#record-c6", "C6 record"),
            ],
        },
        {
            "title": "Measures and break-even",
            "text": [
                "A measure changes the damage curve, not the depth: raising equipment shifts "
                "the curve, a wall holds it at zero up to its crest. No measure cost is "
                "assumed; the result is the break-even cost, the present value of the avoided "
                "expected annual loss over the project life.",
                "Rain and coastal are combined as independent hazards: the chances of a wet "
                "year combine, expected annual losses add, and tail figures come from pairing "
                "rain years with coastal years.",
            ],
            "used": ["flood_lab (measures, benefit-cost, combination)", "CRC (Impact.tabulated)"],
            "links": [
                _link("../#breakeven", "Break-even"),
                _link("../#rerun", "Live re-run"),
                _link("../#coastal", "Coastal section"),
                _link("../tests/#record-f7", "F7 record"),
            ],
        },
        {
            "title": "Checks",
            "text": [
                "Each stage writes a record: its inputs with checksums, the software, the "
                "parameters with source tags, and each rule with the measured value, the limit "
                "and the verdict. The test gallery is generated from the records, and a fail "
                "stays visible.",
                f"The gallery holds {len(recs)} records: {tally['pass']} pass, "
                f"{tally['fail']} fail, {tally['not judged']} not judged. Depth was compared "
                "with Ida's high-water marks and FloodNet sensors (rain) and with Sandy's marks "
                "and FEMA's depth grid (coastal).",
            ],
            "used": ["flood_lab (records, gallery)"],
            "links": [
                _link("../#checks", "How it was checked"),
                _link("../tests/", "Test gallery"),
                _link("../tests/#record-f5", "F5 record"),
                _link("../tests/#record-c2", "C2 record (Sandy)"),
            ],
        },
    ]


#: The Sandy record's conditions in plain words, keyed by the start of the check's name: why the
#: condition was chosen and what its result means. Words only; every number stays in the
#: condition line beside it, which is read from the record.
PLAIN: dict[str, dict[str, str]] = {
    "Ground at": {
        "why": "A high-water mark is a height of water. To compare it with a model, the model's "
        "ground at that spot has to be the ground the mark was surveyed on. The requirements "
        "give a ground height for this one mark, so it was chosen as the test of whether the "
        "lidar terrain can be trusted near the marks.",
        "means": "The lidar ground there is a little higher than the allowed range. The terrain "
        "near that mark is therefore not confirmed. It says nothing against the water level "
        "the replay computes, and this mark turned out to lie outside the model square.",
    },
    "Marks agree": {
        "why": "The requirements list the marks to use, with names, positions and elevations, "
        "from planning research done before any data was downloaded. Each is checked against "
        "the USGS database before it is used, so that a wrong name or a wrong place cannot "
        "enter the comparison unnoticed.",
        "means": "The database carries no names for these marks, and three of the marks the "
        "plan put inside the model square lie just west of it. Only one mark can be compared "
        "with the model. This is a failure of the planned list of evidence, not of the replay.",
    },
    "Bias and RMSE": {
        "why": "These are the usual two scores for a flood model against surveyed marks: is it "
        "too high or too low on average (bias), and how far off is it typically (root-mean-"
        "square error). They mean little for a handful of marks, so the requirements set a "
        "minimum number of marks and say 'not judged' below it.",
        "means": "With one mark inside the model the two scores are not judged. That mark is "
        "judged on its own instead, in the condition on its level error.",
    },
    "Mark id": {
        "why": "When there are too few marks for the two scores, the requirements ask that "
        "each mark inside the model be judged alone: the model's peak level at the mark "
        "against the surveyed level.",
        "means": "At the one mark inside the model square the replay is within the allowed error.",
    },
    "Boundary peak in ft": {
        "why": "The replay is driven by the water level observed at The Battery's gauge. This "
        "condition guards against a slip of datum or unit: the peak written to the model's "
        "river edge, converted to feet, must equal the published Sandy peak.",
        "means": "The model was driven by the observed peak, in the right datum.",
    },
    "Boundary peak equals": {
        "why": "The same guard in metres: nothing in preparing the boundary series (the window, "
        "the ramp at the start) may change the peak.",
        "means": "The peak at the river edge is the gauge's peak.",
    },
    "Extent hit rate": {
        "why": "Marks test a few points. The extent tests the whole map: of the ground that "
        "FEMA's field-verified Sandy depth grid shows wet, what share does the replay also "
        "wet. It was chosen because that grid covers the square where the marks do not.",
        "means": "The replay wets most of the ground FEMA mapped as flooded, above the share "
        "the requirements ask for.",
    },
}

PLAIN_BOTTOM_LINE = (
    "What the verdict means: the replay reproduces the observed peak at the river edge, the "
    "one surveyed mark it can be compared with, and most of FEMA's mapped flood extent. It "
    "reads 'fail' because the evidence planned for judging it was thinner than the "
    "requirements assumed: one usable mark instead of several, and a ground height that does "
    "not match the lidar. The verdict is kept as it is, not softened; it would change with "
    "more surveyed marks inside the model square, or with a wider square."
)


def _plain(name: str) -> dict[str, str]:
    for start, words in PLAIN.items():
        if name.startswith(start):
            return words
    raise KeyError(f"no plain-language entry for the Sandy check {name!r} (PLAIN)")


def sandy_block(d: dict[str, Any], v: Values) -> dict[str, Any]:
    rec = d["records"][SANDY]
    r = f"record:{SANDY}:"
    run = (
        f"{v(r + 'numbers/run/solver', 'text')} was run on the study's grid for "
        f"{v(r + 'numbers/boundary/hours', 'int')} hours of Sandy's storm tide, from "
        f"{v(r + 'numbers/boundary/window_start_gmt', 'text')} GMT, through the peak at "
        f"{v(r + 'numbers/boundary/gauge_peak_gmt', 'text')} GMT. The river boundary carried "
        "The Battery's observed 6-minute water levels; there was no rain and no drainage. The "
        f"boundary peak was {v(r + 'numbers/boundary/peak_m_navd88', 'm3')} NAVD88. The run "
        f"finished with exit code {v(r + 'numbers/run/exit_code', 'int')} after "
        f"{v(r + 'numbers/run/wall_time_s', 'int')} s."
    )
    boundary_note = v(r + "notes/1", "text")
    figures = []
    for i, fig in enumerate(rec["figures"][:2]):
        name = Path(fig).name
        figures.append(
            {
                "src": f"../tests/figures/{SANDY}/{name}",
                "alt": (
                    "Sandy replay map: modelled extent against FEMA's Sandy depth grid and the "
                    "high-water marks"
                    if i == 0
                    else "Boundary series: The Battery's observed water level as applied at the "
                    "river boundary"
                ),
                "caption": (
                    "Modelled extent against FEMA's MOTF depth grid, with the marks."
                    if i == 0
                    else "The water level applied at the river boundary."
                ),
                "href": f"../tests/#record-{SANDY}",
            }
        )
    inside = rec["tables"]["marks_inside"]
    planning = rec["tables"]["planning_vs_database"]
    rows = []
    for i, m in enumerate(inside):
        mark = str(m["id"])
        k = next(j for j, p in enumerate(planning) if p["matched_id"] == m["id"])
        rows.append(
            {
                "mark": v(f"{r}tables/marks_inside/{i}/planning_name", "text"),
                "stn_id": v(f"csv:{mark}:id", "text"),
                "where": v(f"{r}tables/planning_vs_database/{k}/planning_location", "text"),
                "level": f"{v(f'{r}tables/marks_inside/{i}/mark_m', 'm3')} "
                f"({v(f'{r}tables/marks_inside/{i}/mark_ft', 'ft1')})",
                "inside": "inside the model square",
                "model": v(f"{r}tables/marks_inside/{i}/model_m", "m3"),
                "difference": f"error {v(f'{r}tables/marks_inside/{i}/error_m', 'm3')}",
                "in_square": True,
            }
        )
    for k, p in enumerate(planning):
        if p["database_in_square"] or p["planning_in_square"] != "yes":
            continue
        mark = str(p["matched_id"])
        rows.append(
            {
                "mark": v(f"{r}tables/planning_vs_database/{k}/planning_name", "text"),
                "stn_id": v(f"csv:{mark}:id", "text"),
                "where": v(f"{r}tables/planning_vs_database/{k}/planning_location", "text"),
                "level": f"{v(f'csv:{mark}:elev_m', 'm3')} ({v(f'csv:{mark}:elev_ft', 'ft1')})",
                "inside": v(f"{r}tables/planning_vs_database/{k}/database_outside_square_m", "dist")
                + " outside the model square",
                "model": f"no model cell; river boundary peak "
                f"{v(r + 'numbers/boundary/peak_m_navd88', 'm3')}",
                "difference": "not compared (outside the model)",
                "in_square": False,
            }
        )
    checks = rec["checks"]
    idx = {c["name"]: i for i, c in enumerate(checks)}
    extent_i = next(i for n, i in idx.items() if n.startswith("Extent hit rate"))
    e = r + "numbers/extent/"
    extent = (
        f"Of the {v(e + 'motf_wet', 'int')} cells FEMA's grid shows wet, the replay wets "
        f"{v(e + 'hits', 'int')}: a hit rate of {v(e + 'hit_rate', 'pct1')}. It also wets "
        f"{v(e + 'false_alarms', 'int')} cells FEMA shows dry (false alarms, "
        f"{v(e + 'false_alarm_share', 'pct1')} of the {v(e + 'model_wet', 'int')} cells the "
        f"model wets). Critical success index {v(e + 'csi', 'dec3')}, over "
        f"{v(e + 'cells_read', 'int')} land cells read by both."
    )
    failed = [
        v(f"{r}checks/{i}", "condition") for i, c in enumerate(checks) if c["passed"] is False
    ]
    not_judged = [
        v(f"{r}checks/{i}", "condition") for i, c in enumerate(checks) if c["passed"] is None
    ]
    verdict = VERDICT[rec["passed"]]
    return {
        "record": SANDY,
        "title": rec["title"],
        "verdict": verdict,
        "run": run,
        "boundary_note": boundary_note,
        "figures": figures,
        "marks": {
            "columns": [
                "Mark (planning name)",
                "STN id",
                "Where",
                "Mark level, NAVD88",
                "Position",
                "Model level, NAVD88",
                "Difference",
            ],
            "rows": rows,
            "caption": "The marks of requirements §12.2 said to be in or near the square. The "
            "USGS STN database carries no names for them, so each is matched by position and "
            "elevation. One lies inside the model square; three the planning list puts in the "
            "square lie west of it, outside the model domain, so the model has no cell there and "
            "the river level at the model's boundary is shown beside them.",
        },
        "extent": {"text": extent, "condition": v(f"{r}checks/{extent_i}", "condition")},
        "accounts": d["section"]["sandy"],
        "why": {
            "text": f'The replay ran. "{verdict}" is the verdict of the record\'s checks against '
            "the coastal requirements (§9 verdict rules, and the list of marks in §12.2), not a "
            "failed run. These conditions failed:",
            "failed": failed,
            "not_judged": not_judged,
            "plain": {
                "lead": "In plain words: what each condition tests, why it was chosen, and "
                "what its result means.",
                "rows": [
                    {
                        "condition": v(f"{r}checks/{i}", "condition"),
                        "verdict": VERDICT[c["passed"]],
                        **_plain(c["name"]),
                    }
                    for i, c in sorted(
                        enumerate(checks),
                        key=lambda x: {False: 0, None: 1, True: 2}[x[1]["passed"]],
                    )
                ],
                "bottom_line": PLAIN_BOTTOM_LINE,
            },
        },
    }


def stages_block(d: dict[str, Any]) -> dict[str, Any]:
    by_stage: dict[str, list[dict[str, Any]]] = {}
    for rec in d["records"].values():
        by_stage.setdefault(rec["stage"], []).append(rec)
    titles = {**d["plan"], **d["coastal_plan"]}
    order = [s for s in d["plan"] if s in by_stage or int(s[1:]) <= 11]
    order.insert(order.index("F11") if "F11" in order else len(order), "FA")
    order += [s for s in d["coastal_plan"] if s in by_stage]
    rows, missing = [], []
    for stage in order:
        recs = by_stage.get(stage, [])
        if not recs:
            missing.append({"stage": stage, "title": titles.get(stage, "")})
            continue
        rows.append(
            {
                "stage": stage,
                "does": titles.get(stage) or recs[0]["title"],
                "framework": STAGE_FRAMEWORKS[stage],
                "records": [
                    {
                        "id": rec["id"],
                        "title": rec["title"],
                        "verdict": VERDICT[rec["passed"]],
                        "href": f"../tests/#record-{rec['id']}",
                    }
                    for rec in recs
                ],
            }
        )
    return {"rows": rows, "missing": missing}


def build(root: Path = paths.ROOT) -> dict[str, Any]:
    d = inputs(root)
    page, section = d["page"], d["section"]
    if section["disclaimer"] != DISCLAIMER:
        raise ValueError("section.json's disclaimer differs from the About page's disclaimer")
    v = Values(d)
    answer = answer_block(d, v)
    sandy = sandy_block(d, v)
    stages = coastal_stages(d)
    return {
        "generated_by": "python -m flood_lab.page_about",
        "draft": page["draft"],
        "software": page["software"],
        "answer": answer,
        "diagrams": diagrams_block(page),
        "coastal_stages": stages,
        "steps": steps_block(d),
        "sandy": sandy,
        "stages": stages_block(d),
        "limitations": {"rain": page["limits"], "coastal": section["limitations"]},
        "disclaimer": section["disclaimer"],
        "values": v.items,
    }


def render(root: Path = paths.ROOT) -> str:
    return json.dumps(build(root), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def mermaid(root: Path = paths.ROOT) -> dict[Path, str]:
    """The two Mermaid sources as they should be, by path."""
    d = inputs(root)
    return {
        _rel(root, ARCH): architecture_mmd(d["page"]),
        _rel(root, STAGES_MMD): stages_mmd(coastal_stages(d)),
    }


def copies(root: Path = paths.ROOT) -> dict[Path, Path]:
    """Copy under ``site/flood/about/figures/`` to its rendered original, for each that exists
    or should exist (the PNG of each diagram; the SVG when rendered)."""
    out = {}
    for mmd in (ARCH, STAGES_MMD):
        for ext in (".png", ".svg"):
            original = _rel(root, mmd.with_suffix(ext))
            if ext == ".png" or original.exists():
                out[_rel(root, COPIES / original.name)] = original
    return out


def _write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def faults(root: Path = paths.ROOT) -> list[str]:
    """For ``check_site``: the page's files, about.json and the diagrams current."""
    site = _rel(root, paths.SITE)
    found = [
        f"missing: site/flood/{n}"
        for n in ("about/index.html", "about/about.js", "about/about.css", "data/about.json")
        if not (site / n).is_file()
    ]
    if found:
        return found
    try:
        text = render(root)
    except (KeyError, ValueError, FileNotFoundError) as error:
        return [f"about: cannot be generated from the committed files ({error})"]
    if (site / "data" / "about.json").read_text(encoding="utf-8") != text:
        found.append(
            "stale: site/flood/data/about.json differs from what `python -m flood_lab.page_about` "
            "writes now"
        )
    for path, want in mermaid(root).items():
        if not path.is_file() or path.read_text(encoding="utf-8") != want:
            found.append(f"stale: {path.relative_to(root)} (run `just flood-about`)")
    for copy, original in copies(root).items():
        if not original.is_file():
            found.append(f"missing: {original.relative_to(root)} (run `just flood-about`)")
        elif not copy.is_file() or copy.read_bytes() != original.read_bytes():
            found.append(f"stale: {copy.relative_to(root)} differs from its original")
    return found


def write(root: Path = paths.ROOT) -> Path:
    for path, text in mermaid(root).items():
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            write_text_atomic(path, text)
    for copy, original in copies(root).items():
        if original.is_file():
            _write_bytes_atomic(copy, original.read_bytes())
    out = _rel(root, OUT)
    write_text_atomic(out, render(root))
    return out


def main() -> int:
    out = write()
    print(f"Flood About page: wrote {out.relative_to(paths.ROOT)} and the two Mermaid sources")
    return 0


if __name__ == "__main__":
    sys.exit(main())
