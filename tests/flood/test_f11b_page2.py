"""F11b: the Demo 2 page's data (``site/flood/data/page2.json``) and its check."""

from __future__ import annotations

import json

import pytest

from flood_lab import page2, paths

PAGE2 = paths.SITE / "data" / "page2.json"


@pytest.fixture(scope="module")
def built() -> dict:
    return json.loads(page2.render())


def test_committed_page2_is_current_and_a_draft(built: dict) -> None:
    assert json.loads(PAGE2.read_text()) == built
    assert built["draft"] is True


def test_six_sections_each_two_sentences_and_a_caption_with_a_limit(built: dict) -> None:
    for key in ("storm", "emulator", "pricing", "storm_day", "labels", "checks"):
        assert len(built[key]["lede"]) == 2, key
        assert "Limit" in built[key]["caption"], key
    assert len(built["opening"]["sentences"]) == 3
    assert built["opening"]["result"].startswith("Result:")


def test_no_lab_person_and_no_audience_named(built: dict) -> None:
    text = page2.render()
    for name in page2.LAB_PEOPLE:
        assert name not in text
    assert page2._no_person("2 of 12 sensors (Yuri, 2026-11-29); its level") == (
        "2 of 12 sensors; its level"
    )


def test_emulator_numbers_are_f9s(built: dict) -> None:
    scores = json.loads(page2.F9_SCORES.read_text())["scores"]
    record = json.loads((paths.RECORDS / "f9.json").read_text())
    em = built["emulator"]
    assert em["rows"][0]["emulator"]["csi_0.1"] == scores["test"]["csi_0.1"]
    assert em["rows"][1]["emulator"]["csi_0.1"] == scores["block"]["csi_0.1"]
    assert (
        em["rows"][0]["copy"]["csi_0.1"]
        == record["numbers"]["analogue_baseline"]["test"]["csi_0.1"]
    )
    assert em["unrun_years"] == em["years"] - em["runs"]
    # half-up as written: the decided wording reads 0.609 for 0.6085
    assert page2._f(0.6085, 3) == "0.609" and page2._f(-0.11) == "−0.11"
    assert f"({page2._f(em['rows'][0]['copy']['csi_0.1'], 3)})" in em["lede"][1]


def test_more_years_sensitivity_corrected_or_not_shown(built: dict) -> None:
    em = built["emulator"]
    if not page2.MORE_YEARS_FIXED:
        assert "being recomputed" in em["sensitivity"]
        assert "more_years" not in built["pricing"]["frequency"]
        return
    ext = json.loads(page2.F9_EXTENDED.read_text())["results"]
    record = json.loads((paths.RECORDS / "f9.json").read_text())
    more = em["more_years"]
    fixed = ext["extended_more_years_fixed_buildings"]
    assert more["eal"] == pytest.approx(fixed["families"]["low"]["eal"])
    assert more["years"] == fixed["years"] and more["fixed_building_set"] is True
    assert more["interval"] == pytest.approx(
        record["numbers"]["bootstrap_eal"]["extended_more_years_fixed_buildings"]["low"]
    )
    lo, hi = record["numbers"]["bootstrap_eal"]["solver"]["low"]
    assert more["inside_solver"] == (lo <= more["eal"] <= hi)
    assert page2.CORRECTION in em["sensitivity"] and "withdrawn" in em["sensitivity"]
    assert "did not change" in em["sensitivity"]
    # the 1,000-year result: the main model set's extended EAL is extended.json's
    assert em["models"]["main"]["eal_extended"] == pytest.approx(
        ext["extended"]["families"]["low"]["eal"]
    )
    r = json.loads(page2.F8_RESULTS.read_text())
    assert built["pricing"]["frequency"]["more_years"]["a_share"]["p_pay"] == pytest.approx(
        r["frequency"]["more_years"]["solver_triggers"]["a_share"]["p_pay"]
    )
    assert not any("being recomputed" in x for g in built["limits"] for x in g["items"])


def test_model_sets_main_is_the_single_model_and_the_band_is_beside_it(built: dict) -> None:
    ms = json.loads((paths.RECORDS / "f9.json").read_text())["numbers"]["model_sets"]
    m = built["emulator"]["models"]
    assert ms[page2.MAIN_SET]["main"] and not ms[page2.ENSEMBLE_SET]["main"]
    assert (
        m["main"]["scores"]["test"]["csi_0.1"]
        == built["emulator"]["rows"][0]["emulator"]["csi_0.1"]
    )
    band = ms[page2.ENSEMBLE_SET]["band"]
    assert m["band"]["scores"]["test"]["csi_0.1"] == band["scores"]["test"]["csi_0.1"]
    assert m["band"]["eal_extended"] == pytest.approx(band["eal_extended"]["low"])
    assert (
        m["ensemble"]["scores"]["test"]["csi_0.1"]
        == ms[page2.ENSEMBLE_SET]["scores"]["test"]["csi_0.1"]
    )
    lo, hi = m["band"]["scores"]["test"]["csi_0.1"]
    assert lo <= m["main"]["scores"]["test"]["csi_0.1"] <= hi
    assert "Limit" in m["caption"] and "open choice" in m["caption"]


def test_pricing_numbers_are_f8s(built: dict) -> None:
    r = json.loads(page2.F8_RESULTS.read_text())
    for s, by in built["pricing"]["frequency"].items():
        for i, m in by.items():
            assert m["p_pay"] == pytest.approx(r["frequency"][s]["solver_triggers"][i]["p_pay"])
    names = {p["name"] for p in built["pricing"]["placeholders"]}
    assert {
        "limit",
        "payment at the trigger",
        "index depth",
        "4-connectivity",
        "loss-year level",
    } <= names
    assert "placeholder scale" in built["pricing"]["money_caption"]


def test_the_real_day_and_the_rain_source_finding(built: dict) -> None:
    sd = built["storm_day"]
    r = json.loads(page2.F8_RESULTS.read_text())
    paid = {row["id"]: row["paid"] for row in sd["rows"]}
    assert paid == {i: v["paid"] for i, v in r["storm_panel"][page2.DAY]["indices"].items()}
    assert sd["rain"]["mrms_peak_mm"] > sd["rain"]["aorc_peak_mm"]
    assert sd["rain"]["separable"] and 0 < sd["rain"]["rain_share"] < 1
    whos = " ".join(p["who"] for p in sd["pilot"])
    assert "THE CITY" in whos and "Claims Journal" in whos and "press" in whos


def test_labels_and_the_search_result(built: dict) -> None:
    lab = built["labels"]
    assert len(lab["sources"]) == 5
    assert all(s["days"] > 0 and s["flood_days"] > 0 for s in lab["scores"])
    assert "not proof of absence" in lab["no_precedent"]["caveat"]
    assert len(lab["no_precedent"]["items"]) == len(page2.NO_PRECEDENT)
    assert "adjacent literature" in lab["ft8"] and not lab["ft8"].startswith("FT8")


def test_figures_are_gallery_copies(built: dict) -> None:
    for key in ("emulator", "labels"):
        fig = built[key]["figure"]
        copy = paths.SITE / fig["src"].removeprefix("../")
        assert copy.read_bytes() == (paths.ROOT / fig["original"]).read_bytes()


def test_page2_check_passes_and_catches_a_stale_file(monkeypatch) -> None:
    from flood_lab import check_site

    assert check_site.page2_faults() == []
    real = PAGE2.read_text()
    monkeypatch.setattr(page2, "render", lambda root=paths.ROOT: real + " ")
    assert any("page2.json differs" in f for f in check_site.page2_faults())
