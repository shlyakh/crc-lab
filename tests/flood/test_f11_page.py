"""F11 first part: depth scale (FP7), the page's data (FP1, FP3, FP8, FM7), the FP10 re-run."""

from __future__ import annotations

import json
import re

import pandas as pd
import pytest

from flood_lab import depth_scale, page, paths
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import single_asset as sa

PAGE = paths.SITE / "data" / "page.json"


@pytest.fixture(scope="module")
def built() -> dict:
    return json.loads(page.render())


# --- FP7 ----------------------------------------------------------------------------------------


def test_depth_scale_has_the_city_classes_and_fixed_breaks() -> None:
    assert 0.1016 in depth_scale.BREAKS_M and 0.3048 in depth_scale.BREAKS_M
    assert list(depth_scale.BREAKS_M) == sorted(depth_scale.BREAKS_M)
    n = len(depth_scale.BREAKS_M)
    assert len(depth_scale.COLOURS) == len(depth_scale.TAGS) == len(depth_scale.LABELS) == n
    assert depth_scale.class_of(0.0) == -1 and depth_scale.class_of(0.05) == 0
    assert depth_scale.class_of(0.2) == 1 and depth_scale.class_of(5.0) == n - 1


def test_figure_scripts_keep_the_same_breaks() -> None:
    """Figures made before F11 carry copies; they must equal the one scale."""
    from flood_lab.checks import f3_model, f3_sites

    assert tuple(f3_model.DEPTH_BREAKS) == depth_scale.BREAKS_M[:3]
    assert tuple(f3_sites.MAP_BREAKS) == depth_scale.BREAKS_M
    assert tuple(f3_sites.MAP_COLOURS) == depth_scale.COLOURS
    f5 = (paths.ROOT / "src" / "flood_lab" / "checks" / "f5_validation.py").read_text()
    assert "BoundaryNorm([0.05, 0.1016, 0.3048, 0.6096, 99.0]" in f5


# --- the page's data ----------------------------------------------------------------------------


def test_committed_page_data_is_current(built: dict) -> None:
    assert json.loads(PAGE.read_text()) == built
    assert built["draft"] is True


def test_lead_figures_reconcile_with_f6_and_f7(built: dict) -> None:
    lead = built["sites"][built["lead"]]
    f6 = pd.read_csv(paths.SITE / "data" / "f6" / "substations.csv")
    f6 = f6[f6.LocNumber == built["lead"]].set_index("family")
    f7 = pd.read_csv(paths.SITE / "data" / "f7" / "substation_measures.csv")
    for fam, f in lead["families"].items():
        assert f["eal"] == pytest.approx(f6.loc[fam, "eal_event_table"], rel=1e-9)
        row = f7[
            (f7.LocNumber == built["lead"])
            & (f7.family == fam)
            & (f7.measure == built["question"])
            & (f7.value_level == "mid")
        ].iloc[0]
        q = f["measures"][built["question"]]
        assert q["avoided_eal"] == pytest.approx(row["avoided_eal"], rel=1e-9)
        assert q["break_even"]["0.07|main"] == pytest.approx(row["break_even_0.07_main"], rel=1e-9)


def test_breakeven_reference_points_solve_bcr_equal_one(built: dict) -> None:
    b = built["breakeven"]
    lead = built["sites"][built["lead"]]
    for key, ref in b["reference"].items():
        fam, measure, rate = key.split("|")
        rho = lead["families"][fam]["measures"][measure]["avoided_eal_per_value"]
        years = bc.LIVES[measure.split("_")[0]].main
        if rho > 0:
            got = bc.bcr(rho * ref["value_at_bcr_1"], b["default_cost"], float(rate), years)
            assert float(got) == pytest.approx(1.0, rel=1e-9)


def test_captions_state_limits_and_label_the_rate(built: dict) -> None:
    caps = built["captions"]
    for name, text in caps.items():
        if name in ("answer", "rerun"):
            continue
        assert "Limit" in text or "[P]" in text, name
    for text in [*caps.values(), *built["rate_labels"].values()]:
        for hit in re.finditer(r"3\.1%", text):
            assert "not a FEMA rate" in text[hit.start() : hit.start() + 40], text


def test_flow_diagram_has_every_node_and_edge_of_the_source(built: dict) -> None:
    text = page.FLOW.read_text()
    key = set(re.findall(r'^\s*(K\d+)\["', text, re.M))
    ids = set(re.findall(r'^\s*(\w+)\["', text, re.M)) - {g["id"] for g in built["flow"]["groups"]}
    ids -= key | {"KEY"}
    assert ids <= set(built["flow"]["nodes"])
    arrows = len(re.findall(r"^\s*\w+ (?:-->|-\.->) \w+$", text, re.M))
    assert len(built["flow"]["edges"]) == arrows
    assert all(n["class"] for n in built["flow"]["nodes"].values())
    assert {"T1", "T2", "V2"} <= {k for k, n in built["flow"]["nodes"].items() if "not_built" in n}


def test_limits_are_read_from_requirements(built: dict) -> None:
    assert len(built["limits"]) >= 5
    assert any("crc_event_loss" in x for x in built["limits"])


def test_the_finding_equals_the_f2_record_and_the_events_table(built: dict) -> None:
    rec = json.loads((paths.RECORDS / f"{page.FINDING_RECORD}.json").read_text())
    f = built["finding"]
    assert f["changed"] == rec["numbers"]["events_whose_local_day_is_not_the_gmt_date"] == 824
    assert f["events"] == rec["numbers"]["events"]
    assert any(c["name"] == page.FINDING_FAULT and c["passed"] for c in rec["checks"])
    table = pd.read_csv(paths.SITE / "data" / page.FINDING_EVENTS)
    gmt_date = table["start_utc"].str.slice(0, 10)
    assert int((gmt_date != table["local_day"]).sum()) == f["changed"]
    ida = table[table["local_day"] == f["ida"]["local_day"]]
    assert len(ida) == f["ida"]["events"]
    assert set(ida["start_utc"].str.slice(0, 10)) == {f["ida"]["gmt_date"]}
    assert f["ida"]["gmt_date"] > f["ida"]["local_day"]
    assert page.STAGE_CARDS == ("f3-model",)
    assert "no depth" in built["captions"]["finding"]


def test_rerun_record_is_not_part_of_the_page_data(built: dict) -> None:
    assert page.RERUN_RECORD not in {r["id"] for r in built["gallery"]["records"]}


# --- FP10 ---------------------------------------------------------------------------------------


def test_bracket_takes_the_neighbouring_heights() -> None:
    f7 = {0.0: 0.0, 0.3: 10.0, 0.9: 20.0}
    assert sa.bracket(0.6, f7) == (10.0, 20.0)
    assert sa.bracket(0.2, f7) == (0.0, 10.0)
    assert sa.bracket(1.5, f7) == (20.0, float("inf"))
    assert sa.bracket(0.3, f7) == (10.0, 10.0)


def test_committed_rerun_card_matches_its_record_and_passed() -> None:
    card = json.loads(sa.CARD.read_text())
    record = json.loads((paths.RECORDS / f"{sa.RECORD_ID}.json").read_text())
    assert record["passed"] is True
    assert record["numbers"]["site"] == card["site"]
    assert record["numbers"]["height_m"] == card["height_m"]
    assert record["numbers"]["seconds"] < sa.BUDGET_S
    f6 = pd.read_csv(sa.F6_SUBSTATIONS)
    f6 = f6[f6.LocNumber == card["site"]].set_index("family")
    for fam, f in card["families"].items():
        assert f["levels"]["mid"]["eal_baseline"] == pytest.approx(
            f6.loc[fam, "eal_event_table"], rel=sa.REPRODUCE_RTOL
        )
        assert 0 <= f["levels"]["mid"]["avoided_eal"] <= f["levels"]["mid"]["eal_baseline"] + 1e-6


def test_page_check_passes_and_catches_a_stale_file(tmp_path, monkeypatch) -> None:
    from flood_lab import check_site

    assert check_site.page_faults() == []
    real = PAGE.read_text()
    monkeypatch.setattr(page, "render", lambda root=paths.ROOT: real + " ")
    assert any("page.json differs" in f for f in check_site.page_faults())
