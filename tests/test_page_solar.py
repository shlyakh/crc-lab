"""The results page of the Texas hail and wind study (``crc_lab.page_solar``, plan step P1).

Offline. Its figures are the report data files' own, its reference is the statewide v1 hail loss,
the committed results.json is current, and the page's script types no figure.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from crc_lab import page_solar

ROOT = Path(__file__).resolve().parents[1]


def _report(name: str) -> dict:
    return json.loads((ROOT / "docs" / "reports" / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built() -> dict:
    return page_solar.build(ROOT)


def test_lead_figures_are_the_reports(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    lead = {f["id"]: f for f in built["lead"]}
    assert lead["v1"]["value"] == r13["plants"]["state"]["v1_eal_usd"]
    assert lead["composite"]["value"] == r13["composite"]["state"]["eal_usd"]
    four = next(m for m in r13["measures"] if m["id"] == "M1+M2+M3+M4")
    assert lead["avoided"]["value"] == four["avoided_eal_usd"]
    ranges = [r["value"] for r in lead["v1"]["ranges"]]
    night = r13["night"]["hail_v1"]["state"]
    assert ranges == [r13["plants"]["state"]["v0_eal_usd"], night["mix"], night["night"]]


def test_reference_is_the_statewide_v1_hail_loss(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    assert built["reference"]["value"] == r13["plants"]["state"]["v1_eal_usd"]
    assert built["reference"]["id"] == built["lead"][0]["id"]


def test_bands_regions_and_hazards_add_up(built: dict) -> None:
    r13 = _report("13-statewide.data.json")
    state = r13["composite"]["state"]
    assert sum(b["eal_usd"] for b in built["bands"]) == pytest.approx(state["eal_usd"], rel=1e-12)
    assert sum(b["plants"] for b in built["bands"]) == state["plants"]
    assert sum(r["eal_usd"] for r in built["regions"].values()) == pytest.approx(
        state["eal_usd"], rel=1e-12
    )
    assert {h["id"]: h["eal_usd"] for h in built["hazards"]} == state["by_hazard"]
    assert built["portfolio"]["plants"] == state["plants"]


def test_measures_are_report_13s_with_report_12s_factors(built: dict) -> None:
    r12, r13 = _report("12-measures.data.json"), _report("13-statewide.data.json")
    rows = {m["id"]: m for m in built["measures"]["rows"]}
    assert list(rows) == [m["id"] for m in r13["measures"]]
    af = r12["annuity_factors"]["7pct"]
    for m in r13["measures"]:
        row = rows[m["id"]]
        assert row["avoided_eal_usd"] == m["avoided_eal_usd"]
        assert row["break_even_c_per_w_ac"]["20"] == pytest.approx(
            m["break_even_c_per_w_ac_7pct_20y"], rel=1e-12
        )
        ratio = row["break_even_c_per_w_ac"]["30"] / row["break_even_c_per_w_ac"]["15"]
        assert ratio == pytest.approx(af["30"] / af["15"], rel=1e-12)
    # in the study area, report 12's own break-evens over 15 and 30 years follow the same factors
    for m in r12["measures"]:
        be = m["break_even_c_per_w_ac"]["7pct"]
        assert be["15"] / be["20"] == pytest.approx(af["15"] / af["20"], rel=1e-9)
    assert rows["M2"]["costs"] and rows["M4"]["costs"] and rows["M1"]["costs"] == []
    assert rows["M2"]["pays"] is True and rows["M1"]["pays"] is None


def test_title_is_one_constant_and_the_header_entry(built: dict) -> None:
    header = (ROOT / "site" / "shared" / "site-header.js").read_text(encoding="utf-8")
    assert built["title"] == page_solar.TITLE
    assert f'id: "solar", name: "{page_solar.TITLE}"' in header


def test_committed_results_are_current() -> None:
    assert page_solar.faults(ROOT) == []


#: a figure typed into the page: dollars, a percentage with decimals, or millions and billions
TYPED = re.compile(r"\$\s?\d|\d+\.\d+\s?%|\d[\d,.]*\s?(?:M|B)\b")


@pytest.mark.parametrize(
    "name",
    ["solar.js", "index.html", "story/index.html", "story/story.js", "story/story-text.html"],
)
def test_page_types_no_figure(name: str) -> None:
    text = (ROOT / "site" / "solar" / name).read_text(encoding="utf-8")
    # outside context sits in data-src spans; its figures come from the ledger (test below)
    text = CONTEXT_SPAN.sub("", text)
    assert not TYPED.findall(text)


#: a sentence of outside context: <span data-src="ids">text</span> (no nested spans)
CONTEXT_SPAN = re.compile(r'<span data-src="([^"]+)">([^<]*)</span>')


def test_story_context_comes_from_checked_ledger_entries() -> None:
    ledger = json.loads((ROOT / "site/solar/story/sources.json").read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in ledger}
    assert len(by_id) == len(ledger)
    assert all(e["checked"] == "S" and e["url"].startswith("https://") for e in ledger)
    assert all((ROOT / e["checked_in"].split("#")[0]).is_file() for e in ledger)
    text = (ROOT / "site/solar/story/story-text.html").read_text(encoding="utf-8")
    spans = CONTEXT_SPAN.findall(text)
    assert spans and text.count("data-src=") == len(spans)
    for ids, words in spans:
        entries = [by_id[i] for i in ids.split()]
        known = " ".join(e["claim"] + " " + e["value"] for e in entries)
        # every number in the sentence is in its entries' claim or value
        for n in re.findall(r"\d[\d,.]*\d|\d", words):
            assert n in known, (ids, n)


# ---------- the story (plan Stage T): site/solar/data/story.json ----------


@pytest.fixture(scope="module")
def story(built: dict) -> dict:
    return page_solar.story(ROOT, built)


def test_story_figures_are_the_reports(story: dict) -> None:
    r13, r8 = _report("13-statewide.data.json"), _report("8-radar-hail-north.data.json")
    assert story["headline"]["value"] == r13["composite"]["state"]["eal_usd"]
    north = story["north"]
    assert north["reports_eal_usd"] == r8["loss"]["reports_eal_usd"]
    assert north["reports_corrected_eal_usd"] == r8["loss"]["reports_corrected_eal_usd"]
    assert north["radar_v0_eal_usd"] == r8["bands"]["radar_eal_usd"]
    i = {f: k for k, f in enumerate(north["fields"])}
    rows = north["rows"]
    assert len(rows) == north["plants"]
    assert sum(r[i["reports_eal_usd"]] for r in rows) == pytest.approx(
        north["reports_eal_usd"], rel=1e-9
    )
    assert sum(r[i["radar_v0_eal_usd"]] for r in rows) == pytest.approx(
        north["radar_v0_eal_usd"], rel=1e-9
    )
    assert north["ratio_radar_to_reports"] == pytest.approx(
        north["radar_v0_eal_usd"] / north["reports_eal_usd"]
    )


def test_story_plants_and_pick_are_plants_json(story: dict) -> None:
    plants = json.loads((ROOT / "site/data/assets/plants.json").read_text(encoding="utf-8"))
    p = story["plants"]
    i = {f: k for k, f in enumerate(p["fields"])}
    assert len(p["rows"]) == len(plants["plants"]) == story["portfolio"]["plants"]
    assert sum(r[i["v1_usd"]] for r in p["rows"]) == plants["totals"]["v1_usd"]
    best = max(plants["plants"], key=lambda x: x["v1_usd"])
    assert story["pick"]["id"] == best["id"] and story["pick"]["v1_usd"] == best["v1_usd"]
    assert story["links"]["plant"].endswith(f"#tab=risk&plant={best['id']}")
    north_ids = {r[0] for r in story["north"]["rows"]}
    assert north_ids <= {r[i["id"]] for r in p["rows"]}


def test_story_curves_are_curves_json(story: dict) -> None:
    curves = json.loads((ROOT / "site/data/assets/curves.json").read_text(encoding="utf-8"))
    c = story["curves"]
    assert c["plant"] == curves["v1"]["plant"] and c["d_mm"] == curves["d_mm"]
    assert c["stow_chances"][c["main_stow_index"]] == curves["v1"]["main"]["p_stow"]
    for glass in c["plant"].values():
        for by_stow in glass.values():
            assert all(len(curve) == len(c["d_mm"]) for curve in by_stow)


def test_story_headings_follow_the_figures(story: dict) -> None:
    w = story["where"]
    regions = w["regions"]
    assert regions[w["top_region"]]["eal_usd"] == max(r["eal_usd"] for r in regions.values())
    assert w["top_band"] == max(w["bands"], key=lambda b: b["eal_usd"])["band"]
    m = story["measures"]
    singles = [r for r in m["rows"] if r["kind"] == "single"]
    top = max(singles, key=lambda r: r["break_even_c_per_w_ac"]["20"])
    assert m["top_single"] == top["id"]
    assert m["paying"] == [r["id"] for r in m["rows"] if r["pays"]]


def test_every_story_block_names_its_source(story: dict) -> None:
    for key, block in story.items():
        if isinstance(block, dict) and key not in ("versions", "links"):
            assert block.get("source"), key


def test_story_is_in_the_header() -> None:
    header = (ROOT / "site" / "shared" / "site-header.js").read_text(encoding="utf-8")
    assert '{ name: "Story", href: "solar/story/" }' in header


def test_story_closeups_follow_their_rules(story: dict) -> None:
    plants = json.loads((ROOT / "site/data/assets/plants.json").read_text(encoding="utf-8"))
    detail = json.loads((ROOT / "site/data/assets/plants_detail.json").read_text(encoding="utf-8"))
    by = story["closeups"]["online_by"]
    assert by < story["closeups"]["imagery"]["year"]
    outlined = [
        p for p in plants["plants"] if detail.get(p["id"], {}).get("outline") and p["year"] <= by
    ]
    high, south = story["closeups"]["high"], story["closeups"]["south"]
    assert high["v1_usd"] == max(p["v1_usd"] for p in outlined)
    southern = [p for p in outlined if p["band"].startswith("S")]
    assert south["band"].startswith("S") and south["mw"] == max(p["mw"] for p in southern)
    for c in (high, south):
        assert c["outline"] == detail[c["id"]]["outline"] and c["rings"] == len(c["outline"])
        (w, s), (e, n) = c["bounds"]
        (fw, fs), (fe, fn) = c["focus"]
        assert w <= fw < fe <= e and s <= fs < fn <= n
        assert c["link"].endswith(f"#tab=risk&plant={c['id']}")
        assert c["year"] <= by
    im = story["closeups"]["imagery"]
    assert im["tiles"].startswith(
        "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage?"
    )
    assert "{bbox-epsg-3857}" in im["tiles"] and str(im["year"]) in im["attribution"]


def test_story_border_is_the_hail_pages_texas(story: dict) -> None:
    geo = json.loads((ROOT / "site/data/texas.geojson").read_text(encoding="utf-8"))
    coords = geo["features"][0]["geometry"]["coordinates"]
    xs = [c[0] for poly in coords for c in poly[0]]
    ys = [c[1] for poly in coords for c in poly[0]]
    b = story["border"]
    assert b["source"] == "site/data/texas.geojson"
    pts = [c for r in b["rings"] for c in r]
    assert all(r[0] == r[-1] and len(r) >= 4 for r in b["rings"])
    # the simplified border stays within its tolerance of the hail page's extent
    tol = b["tolerance_deg"] + 0.001
    assert (
        abs(min(p[0] for p in pts) - min(xs)) < tol and abs(max(p[0] for p in pts) - max(xs)) < tol
    )
    assert (
        abs(min(p[1] for p in pts) - min(ys)) < tol and abs(max(p[1] for p in pts) - max(ys)) < tol
    )
    assert len(pts) < 600
