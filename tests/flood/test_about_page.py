"""The About page (site/flood/about/): its data current, links that resolve, numbers equal to their
sources (offline)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from flood_lab import page_about, paths
from flood_lab.records import condition_line

ABOUT = paths.SITE / "about"
DATA = paths.SITE / "data" / "about.json"
#: names, not quantities, that hold digits in the Sandy section's own wording
NAMES = ("NAVD88", "6-minute", "§9", "§12.2")


@pytest.fixture(scope="module")
def about() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sources() -> dict:
    return page_about.inputs()


def test_about_json_is_current() -> None:
    assert DATA.read_text(encoding="utf-8") == page_about.render(), (
        "run `python -m flood_lab.page_about`"
    )


def test_mermaid_sources_are_current() -> None:
    for path, text in page_about.mermaid().items():
        assert path.read_text(encoding="utf-8") == text, f"{path.name}: run `just flood-about`"


def test_page_faults_are_none() -> None:
    assert page_about.faults() == []


def test_every_value_equals_its_source(about: dict, sources: dict) -> None:
    assert about["values"], "no values recorded"
    for item in about["values"]:
        value = page_about.resolve_ref(item["ref"], sources)
        assert page_about.FORMATS[item["fmt"]](value) == item["shown"], item["ref"]


def test_condition_lines_are_the_records_wording(about: dict, sources: dict) -> None:
    rec = sources["records"]["c2"]
    failed = [condition_line(c) for c in rec["checks"] if c["passed"] is False]
    assert about["sandy"]["why"]["failed"] == failed and failed
    for line in failed:  # both numbers shown with each failed condition
        assert re.search(r"measured [^,]*\d", line) and re.search(r"limit [^:]*\d", line), line


def _sandy_texts(s: dict) -> list[str]:
    rows = [str(v) for r in s["marks"]["rows"] for k, v in r.items() if k != "in_square"]
    return [
        s["run"],
        s["boundary_note"],
        s["extent"]["text"],
        s["extent"]["condition"],
        *rows,
        *s["why"]["failed"],
        *s["why"]["not_judged"],
        s["why"]["text"],
        s["why"]["plain"]["lead"],
        s["why"]["plain"]["bottom_line"],
        *(r["why"] + " " + r["means"] for r in s["why"]["plain"]["rows"]),
    ]


def test_every_sandy_condition_is_explained_in_plain_words(about: dict, sources: dict) -> None:
    rows = about["sandy"]["why"]["plain"]["rows"]
    assert len(rows) == len(sources["records"]["c2"]["checks"])
    assert all(r["why"] and r["means"] and r["verdict"] in r["condition"] for r in rows)
    assert [r["verdict"] for r in rows][0] == "fail"


def test_no_number_in_the_sandy_section_or_the_answer_is_typed(about: dict) -> None:
    """Remove every value shown (each checked against its source above) and the names that hold
    digits: no digit may remain."""
    shown = sorted({i["shown"] for i in about["values"]}, key=len, reverse=True)
    texts = _sandy_texts(about["sandy"]) + [
        about["answer"]["rain"],
        about["answer"]["coastal"],
        about["answer"]["rain_limit"],
    ]
    for text in texts:
        rest = text
        for s in shown:
            rest = rest.replace(s, " ")
        for n in NAMES:
            rest = rest.replace(n, " ")
        assert not re.search(r"\d", rest), (text, rest)


def test_answer_is_the_generated_text_of_both_pages(about: dict, sources: dict) -> None:
    assert about["answer"]["rain"] == sources["page"]["captions"]["answer"]
    assert about["answer"]["coastal"] == sources["section"]["answer"]["text"]
    assert about["sandy"]["accounts"] == sources["section"]["sandy"]


def test_marks_table_has_the_mark_inside_and_the_three_outside(about: dict, sources: dict) -> None:
    rows = about["sandy"]["marks"]["rows"]
    assert len(rows) == 4
    assert [r["in_square"] for r in rows] == [True, False, False, False]
    inside = sources["records"]["c2"]["tables"]["marks_inside"][0]
    assert rows[0]["mark"] == inside["planning_name"]
    assert f"{inside['error_m']:.3f} m" in rows[0]["difference"]


def test_every_stage_row_has_existing_records(about: dict) -> None:
    rows = about["stages"]["rows"]
    stages = [r["stage"] for r in rows]
    for s in [f"F{i}" for i in range(10)] + ["F11"] + [f"C{i}" for i in range(8)]:
        assert s in stages
    records = paths.RECORDS
    for r in rows:
        assert r["records"], r["stage"]
        for x in r["records"]:
            doc = json.loads((records / f"{x['id']}.json").read_text(encoding="utf-8"))
            assert doc["stage"] == r["stage"]
            assert x["verdict"] == page_about.VERDICT[doc["passed"]]


def _anchors(html: str) -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', html))


def _links(about: dict) -> list[str]:
    out = [link["href"] for s in about["steps"] for link in s["links"]]
    out += [f["href"] for f in about["sandy"]["figures"]]
    out += [f["src"] for f in about["sandy"]["figures"]]
    out += [x["href"] for r in about["stages"]["rows"] for x in r["records"]]
    for key in ("architecture", "stages"):
        out += [about["diagrams"][key]["png"], about["diagrams"][key]["svg"]]
    html = (ABOUT / "index.html").read_text(encoding="utf-8")
    out += [
        h for h in re.findall(r'href="([^"]+)"', html) if not h.startswith(("#", "http", "data:"))
    ]
    return out


def test_every_link_target_exists(about: dict) -> None:
    for href in _links(about):
        parts = urlsplit(href)
        target = (ABOUT / parts.path).resolve()
        if parts.path.endswith("/") or target.is_dir():
            target = target / "index.html"
        assert target.is_file(), href
        if parts.fragment:
            assert parts.fragment in _anchors(target.read_text(encoding="utf-8")), href


def test_header_links_to_about_from_both_pages() -> None:
    # the shared header (site/shared/site-header.js) lists the flood pages, About among them, and
    # draws them on every page that names the flood project; tools/smoke-about.mjs follows the link
    header = (paths.SITE.parent / "shared" / "site-header.js").read_text(encoding="utf-8")
    assert '{ name: "About", href: "flood/about/" }' in header
    for page in (paths.SITE / "index.html", paths.SITE / "triggers" / "index.html"):
        text = page.read_text(encoding="utf-8")
        assert '<header class="top" data-project="flood">' in text
        assert "shared/site-header.js" in text


def test_disclaimer_present_exactly(about: dict) -> None:
    text = (
        "Independent screening study using public data. Not endorsed by, or based on "
        "non-public information from, Con Edison, which is named only as the owner of the "
        "assets and as a source of public regulatory filings."
    )
    assert about["disclaimer"] == text
    assert 'id="disclaimer"' in (ABOUT / "index.html").read_text(encoding="utf-8")


def test_architecture_diagram_colours_every_box_by_its_owner(about: dict) -> None:
    mmd = page_about.ARCH.read_text(encoding="utf-8")
    owners = {o["id"] for o in about["diagrams"]["legend"]}
    assert owners == {"crc", "framework", "public", "here"}
    for b in about["diagrams"]["boxes"]:
        line = next(
            x for x in mmd.splitlines() if x.startswith("  class ") and x.split()[-1] == b["owner"]
        )
        assert b["id"] in line.split()[1].split(","), b["id"]
    sw = json.loads((paths.SITE / "data" / "page.json").read_text(encoding="utf-8"))["software"]
    assert f"CRC {sw['crc-sdk']} (crc-sdk, crc-framework)" in mmd
    # the event-loss table is labelled as an extension of CRC written here
    ext = next(b for b in about["diagrams"]["boxes"] if b["id"] == "EL")
    assert ext["owner"] == "here" and "extension of CRC" in ext["label"]


def test_coastal_stages_carry_the_records_verdicts(about: dict, sources: dict) -> None:
    mmd = page_about.STAGES_MMD.read_text(encoding="utf-8")
    for s in about["coastal_stages"]:
        rec = sources["records"][s["record"]]
        assert s["verdict"] == page_about.VERDICT[rec["passed"]]
        assert f"<b>{s['stage']}</b>" in mmd and f"verdict: {s['verdict']}" in mmd


def test_rendered_diagrams_and_copies_exist() -> None:
    for copy, original in page_about.copies().items():
        assert original.is_file() and copy.read_bytes() == original.read_bytes(), copy.name


def test_no_typed_numbers_in_the_page_files() -> None:
    for name in ("index.html", "about.js"):
        text = (ABOUT / name).read_text(encoding="utf-8")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        # numbers in markup and code (sizes, indexes) are not quantities of the study; look at
        # visible prose only: words followed by a number and a unit
        assert not re.search(r"\b\d[\d,.]*\s?(m|ft|%|years?|cells|marks)\b", text), name


def test_steps_are_seven_with_links(about: dict) -> None:
    assert len(about["steps"]) == 7
    assert all(s["links"] and s["used"] and 2 <= len(s["text"]) <= 3 for s in about["steps"])


def test_no_figure_without_alt_text(about: dict) -> None:
    for f in about["sandy"]["figures"]:
        assert f["alt"]
    for key in ("architecture", "stages"):
        assert about["diagrams"][key]["alt"]
    assert Path(ABOUT / "about.js").read_text(encoding="utf-8").count('loading="lazy"') >= 2


def test_numbers_in_the_steps_equal_their_sources(about: dict, sources: dict) -> None:
    cat = sources["page"]["catalogue"]
    hazard = " ".join(about["steps"][1]["text"])
    assert f"{cat['runs']:,} catalogue storms" in hazard and f"{cat['M']:,} synthetic" in hazard
    assert f"{len(sources['page']['families'])} curve families" in about["steps"][3]["text"][0]
    recs = sources["records"].values()
    tally = {
        w: sum(page_about.VERDICT[r["passed"]] == w for r in recs)
        for w in ("pass", "fail", "not judged")
    }
    checks = about["steps"][6]["text"][1]
    assert f"{len(recs)} records: {tally['pass']} pass, {tally['fail']} fail" in checks
    assert f"{tally['not judged']} not judged" in checks
