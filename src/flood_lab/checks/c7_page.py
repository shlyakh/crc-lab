"""Stage C7 check: the coastal section of the flood page, the slide and the provenance.

    python -m flood_lab.checks.c7_page

Writes ``site/flood/tests/records/c7.json``. Checks, all on committed files:

- every figure the section shows has a caption with its sources, their vintage and the verdict of
  the record it belongs to, and the page shows the gallery's copy of that record's figure;
- the disclaimer of the requirements is in the section and on the slide;
- the eight limitations of requirements §10 are in the section and, in short form, on the slide;
- no number in the section differs from the data it was formatted from (``headline.json``, the
  depth curves, the C2 record): every number in every text that carries references is matched
  against the referenced values, to the precision it is printed with;
- every stage C0 to C6 has a record and its verdict is shown;
- the provenance is complete: its shape, every dataset of requirements §5, and every downloaded
  input of the coastal records has an entry;
- the section's data, the slide and the page's script are current.

The figure is a screenshot of the section's opening and headline table taken by headless Chrome
(``tools/flood/shot-coastal.mjs``, the smoke test's route), from a local server started here; when
Chrome or node is not available it is the table drawn by matplotlib, and the record says which.
"""

from __future__ import annotations

import json
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .. import coastal_provenance, coastal_slide, page_coastal, paths
from ..records import Check, Input, Parameter, Record

FIGURE = paths.FIGURES / "c7" / "coastal_table.png"
SHOT = paths.ROOT / "tools" / "flood" / "shot-coastal.mjs"
SCRIPT = paths.SITE / "coastal.js"
FT = page_coastal.FT
#: a number as printed: money, "1 in N", a percentage, or a plain number (not an ordinal,
#: not a section sign's number)
MONEY = re.compile(r"\$(\d[\d,]*(?:\.\d+)?)\s?([kMB])?")
ONE_IN = re.compile(r"1 in (\d[\d,]*(?:\.\d+)?)")
PCT = re.compile(r"(\d[\d,]*(?:\.\d+)?)%")
NUMBER = re.compile(r"(?<![§\w.])(\d[\d,]*(?:\.\d+)?)(?!\d|st\b|nd\b|rd\b|th\b|%)")
MULT = {None: 1.0, "k": 1e3, "M": 1e6, "B": 1e9}


# --- numbers against the data -------------------------------------------------------------------


def _flatten(x: Any) -> list[float]:
    if isinstance(x, bool) or x is None:
        return []
    if isinstance(x, int | float):
        return [float(x)]
    if isinstance(x, str):
        return [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", x)]
    if isinstance(x, dict):
        return [v for y in x.values() for v in _flatten(y)]
    if isinstance(x, list | tuple):
        return [v for y in x for v in _flatten(y)]
    return []


def _candidates(refs: list[str], d: dict[str, Any]) -> list[float]:
    """Values a printed number may come from: each referenced value, as it is, in %, as 1 in N,
    in ft, and numbers in the reference's own address (``out_of_service/1.25``)."""
    out: set[float] = set()
    for ref in refs:
        values = _flatten(page_coastal.resolve_ref(ref, d))
        for v in values:
            out |= {v, abs(v), 100 * v, v / FT}
            if v > 0:
                out.add(1 / v)
        # a record's row: differences between its values (a band's width, low to central)
        if ref.startswith("record:") and len(values) <= 40:
            out |= {abs(a - b) for a in values for b in values}
        for part in ref.split(":")[-1].split("/"):
            out |= set(_flatten(part)) if re.fullmatch(r"\d+(\.\d+)?", part) else set()
            out |= {float(n) for n in re.findall(r"\d+", part)} if "_" in part else set()
    return sorted(out)


def _decimals(token: str) -> int:
    return len(token.split(".")[1]) if "." in token else 0


def number_faults(text: str, refs: list[str], d: dict[str, Any]) -> list[str]:
    """Numbers in ``text`` that match none of the referenced values at their printed precision."""
    cands = _candidates(refs, d)
    found = []
    rest = text

    def match(value: float, tol: float) -> bool:
        return any(abs(value - c) <= tol * 1.0001 + 1e-12 for c in cands)

    for m in MONEY.finditer(text):
        tok, mult = m[1], MULT[m[2]]
        v = float(tok.replace(",", "")) * mult
        if not match(v, 0.5 * 10 ** -_decimals(tok) * mult):
            found.append(m[0])
    rest = MONEY.sub(" ", rest)
    for m in ONE_IN.finditer(rest):
        tok = m[1]
        if not match(float(tok.replace(",", "")), 0.5 * 10 ** -_decimals(tok)):
            found.append(m[0])
    rest = ONE_IN.sub(" ", rest)
    for m in PCT.finditer(rest):
        tok = m[1]
        if not match(float(tok.replace(",", "")), 0.5 * 10 ** -_decimals(tok)):
            found.append(m[0])
    rest = PCT.sub(" ", rest)
    for m in NUMBER.finditer(rest):
        tok = m[1]
        if not match(float(tok.replace(",", "")), 0.5 * 10 ** -_decimals(tok)):
            found.append(tok)
    return found


def numbered_items(section: dict[str, Any]) -> list[tuple[str, str, list[str]]]:
    """(where, text, refs) for every text of the section that shows numbers from the data."""
    items = [("answer", section["answer"]["text"], section["answer"]["refs"])]
    for g in section["table"]["groups"]:
        for r in g["rows"]:
            for col, c in zip(section["table"]["columns"], r["cells"], strict=True):
                items.append((f"{g['name']} {g['case']} {r['key']} {col}", c["text"], c["refs"]))
    b = section["table"]["benchmarks"]
    items.append(("cost benchmarks", b["text"], b["refs"]))
    for i in section["sandy"]["items"]:
        if i["refs"]:
            items.append((f"Sandy: {i['label']}", i["text"], i["refs"]))
    for k, n in enumerate(section["table"]["notes"]):
        items.append((f"note {k + 1} under the table", n["text"], n["refs"]))
    for L in section["stress"]["lines"]:
        for r in L["rows"]:
            for col, c in zip(section["stress"]["columns"], r["cells"], strict=True):
                items.append(
                    (
                        f"stress {L['label'][:40]} {r['name']} {r['case']} {col}",
                        c["text"],
                        c["refs"],
                    )
                )
    for x in section["limitations"]:
        if x.get("generated"):
            items.append(("generated limitation", x["text"], x["refs"]))
    return items


# --- the checks ---------------------------------------------------------------------------------


def _figure_check(section: dict[str, Any], d: dict[str, Any], root: Path) -> Check:
    bad = []
    prov = d["provenance"]
    vintages = {e["id"]: e["vintage"] for e in prov["entries"]}
    for f in section["figures"]:
        rec = d["records"][f["record"]]
        verdict = page_coastal.VERDICT[rec["passed"]] if rec["checks"] else "not judged"
        cap = f["caption"]
        spec = next(x for x in page_coastal.FIGURES if x["id"] == f["id"])
        missing = []
        if not cap.startswith("Sources: ") or not f["sources"]:
            missing.append("sources")
        if any(vintages[i] not in cap for i in spec.get("entries", ())) or (
            spec.get("existing") and "facts checked" not in cap
        ):
            missing.append("vintage")
        if f"Verdict, stage {rec['stage']}: {verdict}." not in cap or f["verdict"] != verdict:
            missing.append("verdict")
        if page_coastal.LABEL not in cap or "Limit:" not in cap:
            missing.append("label or limit")
        copy = root / paths.SITE.relative_to(paths.ROOT) / f["src"]
        original = root / f["original"]
        if f["original"] not in rec["figures"] or copy.read_bytes() != original.read_bytes():
            missing.append("gallery copy")
        if missing:
            bad.append(f"{f['id']}: {', '.join(missing)}")
    return Check(
        "every figure has a caption with source, vintage and verdict",
        "each figure of the section names its sources with their vintage, the current verdict of "
        "its record, the label 'screening grade; still water; waves excluded' and a limit, and "
        "shows the gallery's copy of the record's figure",
        not bad,
        len(bad),
        0,
        unit=f"figures missing an item, of {len(section['figures'])}",
        note="; ".join(bad),
    )


def checks(root: Path = paths.ROOT) -> tuple[list[Check], dict[str, Any]]:
    d = page_coastal.inputs(root)
    req = root / page_coastal.REQUIREMENTS.relative_to(paths.ROOT)
    section_path = root / page_coastal.OUT.relative_to(paths.ROOT)
    slide_path = root / coastal_slide.OUT.relative_to(paths.ROOT)
    section = json.loads(section_path.read_text(encoding="utf-8"))
    slide = slide_path.read_text(encoding="utf-8") if slide_path.is_file() else ""
    script = (root / SCRIPT.relative_to(paths.ROOT)).read_text(encoding="utf-8")
    out = []
    # current
    current = section_path.read_text(encoding="utf-8") == page_coastal.render(root)
    slide_current = slide == coastal_slide.render(section)
    out.append(
        Check(
            "section data and slide are current",
            "site/flood/data/coastal/section.json equals what python -m flood_lab.page writes "
            "now, and docs/flood/coastal_slide.md equals what python -m flood_lab.coastal_slide "
            "writes from it",
            current and slide_current,
            int(not current) + int(not slide_current),
            0,
            unit="files out of date, of 2",
            note=", ".join(
                n for n, ok in (("section.json", current), ("slide", slide_current)) if not ok
            ),
        )
    )
    out.append(_figure_check(section, d, root))
    # disclaimer
    text = page_coastal.disclaimer(req)
    on_page = section["disclaimer"] == text and "D.disclaimer" in script
    out.append(
        Check(
            "disclaimer on the page and on the slide",
            "the disclaimer of the requirements, word for word, is in the section's data (drawn "
            "by coastal.js) and on the slide",
            on_page and text in slide,
            int(not on_page) + int(text not in slide),
            0,
            unit="places without it, of 2",
            note=", ".join(n for n, ok in (("page", on_page), ("slide", text in slide)) if not ok),
        )
    )
    # limitations: §10 as written, except the planning note the built band contradicts, which
    # is replaced by a line generated from the C1 record and stated nowhere as fact
    lim = page_coastal.limitations(req)
    kept = [x for x in lim if not x.startswith(page_coastal.REPLACED)]
    replaced = [x for x in lim if x.startswith(page_coastal.REPLACED)]
    generated = [x for x in section["limitations"] if x.get("generated")]
    page_lims = [x["text"] for x in section["limitations"]]
    shown = [coastal_slide._short(x) for x in [*kept, *(g["text"] for g in generated)]]
    slide_ok = [x in slide for x in shown]
    absent = not any(r in json.dumps(section, ensure_ascii=False) or r in slide for r in replaced)
    out.append(
        Check(
            "the limitations of requirements §10 on the page and the slide",
            "the bullets of requirements §10 are in the section as written and on the slide in "
            "short form (their first sentence), except the planning note on how far the hazard "
            "sources disagree, which is replaced on both by a line generated from the C1 record "
            "and appears nowhere as written",
            all(x in page_lims for x in kept)
            and len(generated) == len(replaced)
            and all(slide_ok)
            and absent
            and "D.limitations" in script,
            {
                "as written on the page": sum(x in page_lims for x in kept),
                "generated": len(generated),
                "on the slide": sum(slide_ok),
                "replaced sentence found": int(not absent),
                "drawn by coastal.js": int("D.limitations" in script),
            },
            {
                "as written on the page": len(kept),
                "generated": len(replaced),
                "on the slide": len(shown),
                "replaced sentence found": 0,
                "drawn by coastal.js": 1,
            },
            unit="bullets",
        )
    )
    # break-even rows compare one measure and show both ends where they differ
    be_bad = []
    h = d["headline"]
    for g in section["table"]["groups"]:
        row = next(r for r in g["rows"] if r["key"] == "be")
        codes = {c.get("measure") for c in row["cells"]} - {None}
        if len(codes) > 1:
            be_bad.append(f"{g['name']} {g['case']}: measures {sorted(codes)} in one row")
        for c in row["cells"]:
            if c.get("measure") is None and not c["text"].startswith("no break-even"):
                be_bad.append(f"{g['name']} {g['case']}: a cell of another measure is shown")
        site = next(s for s in h["sites"] if s["site"] == g["site"])
        for col, hz in zip(section["table"]["columns"], page_coastal.HAZARDS, strict=True):
            x = site["cases"][g["case"]][hz]
            main = [x["break_even_raise_7pct_main_usd"][f] for f in page_coastal.FAMILIES]
            upper = [x[page_coastal.UPPER][f] for f in page_coastal.FAMILIES]
            cell = row["cells"][section["table"]["columns"].index(col)]
            if cell.get("measure") and page_coastal.usd_range(main) != page_coastal.usd_range(
                upper
            ):
                if page_coastal.usd_range(upper) not in cell["text"]:
                    be_bad.append(f"{g['name']} {g['case']} {col}: full-credit end missing")
    out.append(
        Check(
            "break-even rows compare one measure and show both ends",
            "in each block the break-even row shows one measure across rain, coastal and "
            "combined (a column whose figure is for another measure says so instead), and where "
            "the figure with full credit for years beyond the curve's end differs from the "
            "published one both are shown",
            not be_bad,
            len(be_bad),
            0,
            unit=f"faults over {len(section['table']['groups'])} blocks",
            note="; ".join(be_bad),
        )
    )
    # numbers
    bad = []
    refs_bad = []
    items = numbered_items(section)
    for where, t, refs in items:
        try:
            faults = number_faults(t, refs, d)
        except (KeyError, IndexError, TypeError) as error:
            refs_bad.append(f"{where}: {error!r}")
            continue
        if faults:
            bad.append(f"{where}: {', '.join(faults)}")
        if re.search(r"\d", t) and not refs:
            bad.append(f"{where}: numbers without references")
    out.append(
        Check(
            "no number in the section differs from the data",
            "every number in every text of the section that shows data (the answer, the headline "
            "table, the cost benchmarks, Sandy at Farragut) matches a value it references in "
            "headline.json, coastal_depth_curves.json or the C2 record (as printed: as is, in %, "
            "as 1 in N years, in ft), to the precision it is printed with",
            not bad and not refs_bad,
            {
                "texts": len(items),
                "texts with a number that differs": len(bad),
                "references not found": len(refs_bad),
            },
            "0 differ, 0 not found",
            note="; ".join(bad + refs_bad),
        )
    )
    # stages
    rows = {c["stage"]: c for c in section["checks"]}
    stage_bad = []
    for sid in page_coastal.STAGES:
        rec = d["records"].get(sid)
        if rec is None:
            stage_bad.append(f"{sid}: no record")
            continue
        verdict = page_coastal.VERDICT[rec["passed"]] if rec["checks"] else "not judged"
        row = rows.get(rec["stage"])
        if row is None or row["verdict"] != verdict:
            stage_bad.append(
                f"{rec['stage']}: shown {row and row['verdict']!r}, record {verdict!r}"
            )
        elif verdict != "pass" and not row["reason"]:
            stage_bad.append(f"{rec['stage']}: {verdict} without a reason")
    out.append(
        Check(
            "every stage C0 to C6 has a record and its verdict is shown",
            "one row per stage in 'What the checks say', with the record's verdict and, for fail "
            "or not judged, a reason",
            not stage_bad,
            {"stages": len(page_coastal.STAGES), "not shown as recorded": len(stage_bad)},
            "0 not shown as recorded",
            note="; ".join(stage_bad)
            or "shown: " + ", ".join(f"{r['stage']} {r['verdict']}" for r in section["checks"]),
        )
    )
    # provenance
    prov = d["provenance"]
    faults = coastal_provenance.faults(
        prov, root / coastal_provenance.REQUIREMENTS.relative_to(paths.ROOT)
    )
    shas = {e["sha256"] for e in prov["entries"]} | {e["sha256"] for e in prov["existing"]}
    copies = {c["sha256"] for e in prov["entries"] for c in e.get("committed_copy", [])}
    for sid in page_coastal.STAGES:
        for i in d["records"][sid]["inputs"]:
            path = i["path"]
            if path.startswith("data/cache/flood/coastal/") and "/runs/" not in path:
                if path.endswith("provenance_sandy.json"):
                    continue
                if i["sha256"] not in shas:
                    faults.append(f"{sid}: input {path} has no provenance entry")
            elif path.startswith("src/flood_lab/coastal/data/") and i.get("url"):
                if i["sha256"] not in copies:
                    faults.append(f"{sid}: committed copy {path} has no provenance entry")
    out.append(
        Check(
            "provenance complete",
            "site/flood/data/coastal/provenance.json: required keys, 64-hex checksums, every "
            "dataset of requirements §5 present or listed as not obtained with a reason, and every "
            "downloaded input of records C0 to C6 has an entry",
            not faults,
            {
                "entries": len(prov["entries"]),
                "not obtained, with a reason": len(prov["not_obtained"]),
                "faults": len(faults),
            },
            "0 faults",
            note="; ".join(faults),
        )
    )
    return out, {"section": section, "data": d, "slide": slide}


# --- the figure ---------------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def screenshot(out: Path, root: Path = paths.ROOT) -> str | None:
    """The section's opening and headline table through headless Chrome; None when the route is
    not available here (no node, no Chrome, or the shot failed)."""
    node = shutil.which("node")
    if node is None or not (root / SHOT.relative_to(paths.ROOT)).is_file():
        return None
    port = _free_port()
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "http.server",
            str(port),
            "--bind",
            "127.0.0.1",
            "--directory",
            str(root / "site"),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(0.8)
        run = subprocess.run(
            [
                node,
                str(root / SHOT.relative_to(paths.ROOT)),
                str(out),
                f"http://127.0.0.1:{port}/flood/",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
    finally:
        server.terminate()
        server.wait(timeout=10)
    if run.returncode != 0 or not out.is_file():
        print(run.stdout + run.stderr)
        return None
    return "headless Chrome screenshot of the section (tools/flood/shot-coastal.mjs)"


def table_figure(section: dict[str, Any], out: Path) -> str:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cols = ["", *section["table"]["columns"]]
    rows = []
    for g in section["table"]["groups"]:
        rows.append([f"{g['name']}, {g['case_label']}", "", "", ""])
        for r in g["rows"]:
            rows.append([r["metric"][:48], *(c["text"][:40] for c in r["cells"])])
    fig, ax = plt.subplots(figsize=(15, 0.28 * len(rows) + 1.6))
    ax.axis("off")
    table = ax.table(cellText=rows, colLabels=cols, loc="upper left", cellLoc="left")
    table.auto_set_font_size(False)
    table.set_fontsize(7)
    ax.set_title(section["headline_title"], loc="left", fontsize=10)
    fig.text(0.01, 0.01, f"{page_coastal.LABEL} {section['disclaimer']}", fontsize=6, wrap=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return "the headline table drawn by matplotlib (no headless browser here)"


# --- the record ---------------------------------------------------------------------------------


def main(root: Path = paths.ROOT) -> int:
    found, ctx = checks(root)
    section = ctx["section"]
    out = root / FIGURE.relative_to(paths.ROOT)
    out.parent.mkdir(parents=True, exist_ok=True)
    how = screenshot(out, root) or table_figure(section, out)
    files = [
        page_coastal.OUT,
        coastal_slide.OUT,
        page_coastal.HEADLINE,
        page_coastal.CURVES,
        page_coastal.PROVENANCE,
        page_coastal.REQUIREMENTS,
        SCRIPT,
    ]
    record = Record(
        id="c7",
        stage="C7",
        title="Coastal page section, slide and provenance",
        inputs=[Input.of(root / p.relative_to(paths.ROOT), root=root) for p in files],
        parameters=[
            Parameter(
                "figures shown",
                [f["original"] for f in section["figures"]],
                "P",
                "the plan's C7 list: hazard band, Sandy replay map, transfer functions, "
                "depth-frequency at Farragut, loss bars and break-even",
            ),
            Parameter(
                "disclaimer", page_coastal.disclaimer(), "S", "coastal_requirements.md, header"
            ),
        ],
        numbers={
            "texts_with_numbers": len(numbered_items(section)),
            "figures": len(section["figures"]),
            "limitations": len(section["limitations"]),
            "stages": {c["stage"]: c["verdict"] for c in section["checks"]},
            "transfer_function": section["transfer_function"],
            "answer": section["answer"]["text"],
        },
        tables={
            "headline": [
                {
                    "site": g["name"],
                    "case": g["case"],
                    **{
                        f"{r['key']}|{col}": c["text"]
                        for r in g["rows"]
                        for col, c in zip(section["table"]["columns"], r["cells"], strict=True)
                    },
                }
                for g in section["table"]["groups"]
            ]
        },
        checks=found,
        figures=[out.relative_to(root).as_posix()],
        notes=[
            f"Figure: {how}. The section is site/flood/index.html#coastal, drawn by coastal.js "
            "from site/flood/data/coastal/section.json; the slide is docs/flood/coastal_slide.md.",
            f"Water level to depth: {section['transfer_function']}. Re-run with `just "
            "flood-coastal` when the solver's ladder is in.",
            page_coastal.disclaimer(root / page_coastal.REQUIREMENTS.relative_to(paths.ROOT)),
        ],
    )
    path = record.write(root / paths.RECORDS.relative_to(paths.ROOT))
    for c in found:
        print(f"{'pass' if c.passed else 'FAIL' if c.passed is False else 'n/j '}  {c.name}")
    print(f"C7: wrote {path.relative_to(root)}; verdict {page_coastal.VERDICT[record.passed]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
