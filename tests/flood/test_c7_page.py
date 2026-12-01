"""Stage C7: the coastal section of the flood page, the slide and the provenance (offline)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from flood_lab import check_site, coastal_provenance, coastal_slide, page_coastal, paths
from flood_lab.checks import c7_page

FIXTURES = Path(__file__).parent / "fixtures" / "c7"
SECTION = paths.SITE / "data" / "coastal" / "section.json"
PROVENANCE = paths.SITE / "data" / "coastal" / "provenance.json"


@pytest.fixture(scope="module")
def fixture() -> dict:
    return {
        "headline": json.loads((FIXTURES / "headline.json").read_text()),
        "curves": json.loads((FIXTURES / "coastal_depth_curves.json").read_text()),
        "records": {},
    }


@pytest.fixture(scope="module")
def section() -> dict:
    return json.loads(SECTION.read_text())


# --- formatting ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("p", "text"),
    [
        (0.067, "1 in 15 years (6.7%)"),
        (0.0030536800236935064, "1 in 327 years (0.31%)"),
        (0.030445079183200063, "1 in 33 years (3.0%)"),
        (0.2, "1 in 5.0 years (20.0%)"),
        (0.0005, "1 in 2,000 years (0.050%)"),
    ],
)
def test_one_in_n_years(p: float, text: str) -> None:
    assert page_coastal.one_in(p) == text


def test_chance_reads_bounds_and_ranges() -> None:
    assert page_coastal.chance({"below": 0.001}) == "under 1 in 1,000 years (below 0.10%)"
    assert page_coastal.chance({"at_least": 0.0, "below": 0.0010000000000000009}) == (
        "under 1 in 1,000 years (below 0.10%)"
    )
    assert page_coastal.chance({"at_least": 0.033, "below": 0.03396700000000008}) == (
        "1 in 29 to 30 years (3.3% to under 3.4%)"
    )
    assert page_coastal.chance(0.0, zero="none") == "none"
    with pytest.raises(ValueError):
        page_coastal.chance(None)


def test_money_and_levels() -> None:
    assert page_coastal.usd_range([28586.0, 182679.9]) == "$28.6k to $182.7k"
    assert page_coastal.usd_range([5.0e6, 5.0e6]) == "$5.00 M"
    assert page_coastal.level(4.2672) == "4.27 m (14.00 ft) NAVD88"


# --- the builder on the fixture -----------------------------------------------------------------


def test_table_on_the_fixture(fixture: dict) -> None:
    t = page_coastal.table_block(fixture["headline"], None)
    assert [g["name"] for g in t["groups"]] == ["Wetside", "Dryside"]
    wet = {r["key"]: [c["text"] for c in r["cells"]] for r in t["groups"][0]["rows"]}
    assert wet["wet"] == [
        "1 in 20 years (5.0%)",
        "1 in 25 years (4.0%)",
        "1 in 11 years (8.8% to under 8.9%)",
    ]
    assert wet["depth"] == ["0.20 m", "0.60 m", "depths not combined"]
    assert wet["eal"][1] == "$3.0k to $9.0k"
    assert wet["be"][0] == "$0 to $20.0k"
    assert wet["oos"][0] == "none in the rain catalogue; at 0.5 m: none in the rain catalogue"
    assert wet["oos"][1] == "1 in 250 years (0.40%); at 0.5 m: 1 in 100 years (1.0%)"
    # every cell refers to values that exist in the fixture
    for g in t["groups"]:
        for r in g["rows"]:
            for c in r["cells"]:
                for ref in c["refs"]:
                    page_coastal.resolve_ref(ref, fixture)
    assert t["benchmarks"]["text"].endswith("Alpha $1.00 M, Beta $2.50 M.")


def test_dry_to_cap_wording_not_zeros(fixture: dict) -> None:
    t = page_coastal.table_block(fixture["headline"], None)
    dry = t["groups"][1]
    coastal = [r["cells"][1]["text"] for r in dry["rows"]]
    assert coastal == ["dry to the 1,000-year level"] * 5
    assert not any("$0" in x or "0%" in x for x in coastal)
    # the rain and combined columns of the same site are not dry-to-cap
    assert dry["rows"][0]["cells"][0]["text"] == "1 in 500 years (0.20%)"


def test_answer_on_the_fixture(fixture: dict) -> None:
    a = page_coastal.answer_block(fixture["headline"], fixture["curves"])
    assert a["text"].startswith(
        "Of the two substations the sea reaches only Wetside within the 1,000-year curve: "
        "about 1 year in 25 (4.0%) if unprotected."
    )
    assert "ordinary return periods" not in a["text"]
    assert (
        "Dryside stays dry to the 1,000-year level on the central hazard curve and to the end of "
        "the other sources' curves (479 years)."
    ) in a["text"]


def test_answer_names_a_site_wet_only_under_the_high_source(fixture: dict) -> None:
    curves = copy.deepcopy(fixture["curves"])
    curves["curves"][1].update(status="wet", p_wet=0.004)
    a = page_coastal.answer_block(fixture["headline"], curves)
    assert (
        "Dryside stays dry to the 1,000-year level on the central hazard curve; under the high "
        "hazard source (95% limit) it is wet in 1 in 250 years (0.40%)."
    ) in a["text"]


def test_numbers_check_catches_a_changed_number(fixture: dict) -> None:
    t = page_coastal.table_block(fixture["headline"], None)
    cell = t["groups"][0]["rows"][0]["cells"][1]
    assert c7_page.number_faults(cell["text"], cell["refs"], fixture) == []
    assert c7_page.number_faults("1 in 26 years (4.0%)", cell["refs"], fixture) == ["1 in 26"]
    assert c7_page.number_faults("1 in 25 years (4.2%)", cell["refs"], fixture) == ["4.2%"]
    eal = t["groups"][0]["rows"][2]["cells"][1]
    assert c7_page.number_faults(eal["text"].replace("9.0k", "9.1k"), eal["refs"], fixture)


# --- requirements read as written ---------------------------------------------------------------


def test_limitations_and_disclaimer_are_read_from_the_requirements() -> None:
    lim = page_coastal.limitations()
    assert len(lim) == 8
    assert lim[0] == "Still water only; waves are excluded."
    assert page_coastal.disclaimer().startswith("Independent screening study using public data.")
    rec = page_coastal.site_record("Farragut")
    assert "not impacted" in rec["record"]
    assert rec["inference"].endswith("This is an inference, not a record.")


# --- the committed section, page script and slide -----------------------------------------------


def test_section_has_the_disclaimer_limitations_and_every_stage(section: dict) -> None:
    assert section["disclaimer"] == page_coastal.disclaimer()
    texts = [x["text"] for x in section["limitations"]]
    kept = [x for x in page_coastal.limitations() if not x.startswith(page_coastal.REPLACED)]
    assert len(kept) == 7 and all(x in texts for x in kept)
    assert sum(1 for x in section["limitations"] if x.get("generated")) == 1
    replaced = next(x for x in page_coastal.limitations() if x.startswith(page_coastal.REPLACED))
    assert replaced not in json.dumps(section, ensure_ascii=False)
    assert "lower bound" not in json.dumps(section, ensure_ascii=False)
    assert [c["stage"] for c in section["checks"]] == [s.upper() for s in page_coastal.STAGES]
    assert all(c["reason"] for c in section["checks"] if c["verdict"] != "pass")
    for f in section["figures"]:
        assert f["caption"].startswith("Sources: ") and "Verdict, stage" in f["caption"]
        assert page_coastal.LABEL in f["caption"] and f["href"].startswith("tests/#record-")
    script = (paths.SITE / "coastal.js").read_text()
    assert "D.disclaimer" in script and "D.limitations" in script
    assert 'id="coastal"' in (paths.SITE / "index.html").read_text()


def test_no_company_is_named_as_an_audience(section: dict) -> None:
    text = json.dumps(section) + (paths.DOCS / "coastal_slide.md").read_text()
    for word in ("for Con Edison", "customer", "prepared for", "client"):
        assert word not in text


def test_slide_generator(section: dict) -> None:
    text = coastal_slide.render(section)
    lines = text.splitlines()
    assert lines[0].startswith("# ") and not any(ch.isdigit() for ch in lines[0])
    assert section["answer"]["text"] in text
    assert section["disclaimer"] in text
    assert "docs/flood/figures/c1/hazard_band.png" in text
    for lim in page_coastal.limitations():
        if lim.startswith(page_coastal.REPLACED):
            assert lim not in text
        else:
            assert coastal_slide._short(lim) in text
    generated = next(x for x in section["limitations"] if x.get("generated"))
    assert coastal_slide._short(generated["text"]) in text
    assert sum(1 for x in lines if x.startswith("| ")) == 1 + len(section["table"]["groups"])
    assert len(lines) <= 30


def test_committed_section_and_slide_are_current() -> None:
    assert check_site.coastal_faults() == []


# --- provenance ---------------------------------------------------------------------------------


def test_provenance_shape() -> None:
    doc = json.loads(PROVENANCE.read_text())
    assert coastal_provenance.faults(doc) == []
    for e in doc["entries"]:
        assert len(e["sha256"]) == 64 and e["bytes"] > 0
        assert e["url"] or e["url_note"]
    datasets = coastal_provenance.section5_datasets()
    assert "Hazard curves" in datasets and "Design levels" in datasets
    present = {e["dataset"] for e in doc["entries"] + doc["existing"]}
    absent = {n["dataset"] for n in doc["not_obtained"]}
    assert set(datasets) <= present | absent
    cudem = [e for e in doc["entries"] if e["dataset"] == "Bathymetry"]
    assert cudem and all(e["used_in"] == [] for e in cudem)


def test_provenance_faults_catch_a_bad_entry() -> None:
    doc = json.loads(PROVENANCE.read_text())
    bad = copy.deepcopy(doc)
    bad["entries"][0]["sha256"] = "abc"
    bad["not_obtained"] = [n for n in bad["not_obtained"] if n["dataset"] != "Design levels"]
    found = coastal_provenance.faults(bad)
    assert any("64 hex" in f for f in found)
    assert any("'Design levels'" in f for f in found)


# --- review changes: break-even, one measure per row, band line, stress lines -----------------


def _protected(fixture: dict) -> dict:
    """The fixture's wet site with a wall case: coastal and combined priced for the wall, with a
    larger figure when years beyond the curve's end get full credit."""
    h = copy.deepcopy(fixture["headline"])
    case = h["sites"][0]["cases"]["unprotected"]
    wall = copy.deepcopy(case)
    wall["coastal"]["measure"] = "FM2: wall crest raised"
    wall["combined"]["measure"] = "FM2: wall crest raised; rain: no benefit from a wall [P]"
    for hz in ("coastal", "combined"):
        main = wall[hz]["break_even_raise_7pct_main_usd"]
        wall[hz][page_coastal.UPPER] = {f: 2 * v for f, v in main.items()}
    h["sites"][0]["cases"] = {"protected": wall, "unprotected": case}
    h["sites"][0]["headline_case"] = "protected"
    h["lives_y"]["FM2"] = [50, 30, 50]
    return h


def test_break_even_shows_both_ends_and_one_measure_per_row(fixture: dict) -> None:
    h = _protected(fixture)
    t = page_coastal.table_block(h, 4.2672)
    g = t["groups"][0]
    assert g["case"] == "protected"
    be = next(r for r in g["rows"] if r["key"] == "be")
    rain, coastal, combined = be["cells"]
    assert rain["text"].startswith("no break-even for the wall here (rain: no benefit from a wall")
    assert rain["text"].endswith("is in the unprotected block")
    assert "$" not in rain["text"] and rain["measure"] is None
    assert coastal["text"] == (
        "$40.0k to $90.0k with no credit for years rarer than the 1,000-year level, up to "
        "$80.0k to $180.0k with full credit for them"
    )
    assert {c["measure"] for c in (coastal, combined)} == {"FM2"}
    assert "FM2 50 y" in be["metric"] and "FM1" not in be["metric"]
    data = {"headline": h, "curves": fixture["curves"], "records": {}}
    assert c7_page.number_faults(coastal["text"], coastal["refs"], data) == []


def test_band_line_replaces_the_planning_note() -> None:
    c1 = {
        "numbers": {
            "band_2026_m_and_ft_navd88": [
                {
                    "return_period_y": 100,
                    "low_ft": 11.0,
                    "low_m": 3.3528,
                    "central_ft": 11.5,
                    "central_m": 3.5052,
                    "high_ft": 14.0,
                    "high_m": 4.2672,
                }
            ]
        },
        "tables": {"chs_versus_planning_ft": [{"difference_ft": -0.5}, {"difference_ft": -1.5}]},
    }
    note = "Hazard sources disagree by about 4 ft at the 100-year level."
    x = page_coastal.band_line(c1, note)
    assert x["generated"] and note not in x["text"]
    assert (
        "low 11.00 ft (3.35 m), central 11.50 ft (3.51 m) and high 14.00 ft (4.27 m)" in x["text"]
    )
    assert "differ by 0.50 ft (0.15 m)" in x["text"] and "spans 3.00 ft (0.91 m)" in x["text"]
    assert "planning note of about 4 ft between sources is not found" in x["text"]
    assert "0.50 to 1.50 ft above the download" in x["text"]
    assert c7_page.number_faults(x["text"], x["refs"], {"records": {"c1": c1}}) == []


def test_stress_lines_keep_their_labels(fixture: dict) -> None:
    label = "stress line: curve at +0.51 m on its 1992 sea level, +0.41 m on 2026 [P]"
    h = copy.deepcopy(fixture["headline"])
    h["stress"] = {
        "rows": [
            {
                "label": label,
                "name": "Wetside",
                "case": "unprotected",
                "status": "wet",
                "p_wet": 0.08,
                "depth_100y_m": 0.98,
                "t_end_y": 1000.0,
                "eal_mid": {"low": 1.0e5, "high": 2.0e5, "williams_min": 1.5e5, "bor": 1.2e5},
            },
            {
                "label": label,
                "name": "Dryside",
                "case": "unprotected",
                "status": "dry_to_cap",
                "p_wet": None,
                "depth_100y_m": 0.0,
                "t_end_y": 1000.0,
                "eal_mid": {"low": 0.0, "high": 0.0, "williams_min": 0.0, "bor": 0.0},
            },
        ]
    }
    lines = page_coastal.stress_block(h)
    assert [x["label"] for x in lines] == [label]
    wet, dry = lines[0]["rows"]
    assert [c["text"] for c in wet["cells"]] == [
        "1 in 12 years (8.0%)",
        "0.98 m",
        "$100.0k to $200.0k",
    ]
    assert [c["text"] for c in dry["cells"]] == ["dry to the 1,000-year level"] * 3
