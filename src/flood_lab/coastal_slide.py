"""One slide's content for the briefing deck (stage C7): ``docs/flood/coastal_slide.md``.

    python -m flood_lab.coastal_slide

Text and figure paths for the owner to place on a slide, for a reader who has not seen the study:
the headline sentence, a compact rain / coastal / combined table for the four substations, the
hazard band figure, the limitations of requirements §10 in short form, the verdict line of the
coastal checks and the disclaimer. Every string with a number is taken from the coastal section of
the flood page (``site/flood/data/coastal/section.json``, ``flood_lab.page_coastal``), so the slide
and the page cannot disagree; run ``python -m flood_lab.page`` first.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from lab_common.io import write_text_atomic

from . import page_coastal, paths

OUT = paths.DOCS / "coastal_slide.md"
SECTION = page_coastal.OUT
#: the figure placed on the slide
FIGURE = "hazard-band"


def _short(text: str) -> str:
    """The first sentence of a limitation."""
    first = text.split(". ")[0].rstrip(".")
    return first + "."


def _cell(row: dict[str, Any], i: int) -> str:
    return row["cells"][i]["text"].replace("|", "/")


def render(section: dict[str, Any]) -> str:
    t = section["table"]
    fig = next(f for f in section["figures"] if f["id"] == FIGURE)
    lines = [
        "# Four Brooklyn waterfront substations: flooding from the sea beside flooding from rain",
        "",
        f"**{section['answer']['text']}**",
        "",
        "| Substation | Water in a year: rain | coastal | combined "
        "| Expected annual loss, combined | Break-even cost of the raise, combined |",
        "|---|---|---|---|---|---|",
    ]
    for g in t["groups"]:
        rows = {r["key"]: r for r in g["rows"]}
        wet, eal, be = rows["wet"], rows["eal"], rows["be"]
        name = f"{g['name']}, {g['case_label']}"
        lines.append(
            f"| {name} | {_cell(wet, 0)} | {_cell(wet, 1)} | {_cell(wet, 2)} | {_cell(eal, 2)} "
            f"| {_cell(be, 2)} |"
        )
    lines += [
        "",
        "Still-water storm tide (surge and tide; waves excluded), treated as independent of rain. "
        "Losses: range over four published substation damage-curve families at placeholder "
        "replacement values. Rain depth and coastal depth are measured differently at a site.",
        "",
        f"Figure: `{fig['original']}` ({fig['title']}).",
        "",
        "Limitations: " + " ".join(_short(x["text"]) for x in section["limitations"][:8]),
        "",
        "Checks: "
        + "; ".join(f"{c['stage']} {c['verdict']}" for c in section["checks"])
        + ". "
        + " ".join(
            f"{c['stage']} {c['verdict']}: {c['reason']}"
            for c in section["checks"]
            if c["verdict"] == "fail"
        ),
        "",
        f"*{section['disclaimer']}*",
        "",
    ]
    return "\n".join(lines)


def write(root: Path = paths.ROOT) -> Path:
    section = json.loads((root / SECTION.relative_to(paths.ROOT)).read_text(encoding="utf-8"))
    out = root / OUT.relative_to(paths.ROOT)
    write_text_atomic(out, render(section))
    return out


def main() -> int:
    out = write()
    print(f"Coastal slide: wrote {out.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
