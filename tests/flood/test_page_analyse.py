"""The Analyse page's data (design step 2): what flood_lab.page_analyse writes from F6 and F7."""

from __future__ import annotations

import json

import pytest

from flood_lab import page_analyse, paths
from flood_lab.risk import benefit_cost as bc

pytest.importorskip("pandas")


@pytest.fixture(scope="module")
def texts() -> dict[str, str]:
    return page_analyse.render()


@pytest.fixture(scope="module")
def area(texts: dict[str, str]) -> dict:
    return json.loads(texts["area.json"])


@pytest.fixture(scope="module")
def buildings(texts: dict[str, str]) -> dict:
    return json.loads(texts["buildings.json"])


def test_committed_files_are_current(texts: dict[str, str]) -> None:
    for name, text in texts.items():
        assert (page_analyse.OUT / name).read_text(encoding="utf-8") == text, name


def test_buildings_add_up_to_the_f6_totals(area: dict, buildings: dict) -> None:
    rows, cols = buildings["rows"], buildings["columns"]
    eal = cols.index("eal")
    assert len(rows) == area["totals"]["buildings_in_sums"]
    assert sum(r[eal] for r in rows) == pytest.approx(area["totals"]["buildings_eal"], rel=1e-6)
    assert sum(r[eal] > 1 for r in rows) == area["totals"]["buildings_with_loss_over_1_usd"]


def test_every_building_has_a_position_and_a_plain_occupancy(area: dict, buildings: dict) -> None:
    cols = buildings["columns"]
    lat, lon, occ = cols.index("lat"), cols.index("lon"), cols.index("occ")
    for r in buildings["rows"]:
        assert r[lat] is not None and r[lon] is not None
        assert r[occ] in area["occupancy"], r[occ]


def test_reference_break_even_is_the_loss_pages(area: dict) -> None:
    ref = area["reference"]
    site = next(s for s in area["substations"] if s["id"] == ref["site"])
    rho = site["families"][ref["family"]]["measures"][ref["measure"]]["avoided_eal_per_value"]
    computed = rho * site["value_mid"] * bc.annuity_factor(ref["rate"], ref["life_y"])
    assert computed == pytest.approx(ref["break_even_mid"], rel=1e-6)
    page = json.loads((paths.SITE / "data" / "page.json").read_text(encoding="utf-8"))
    assert page["sites"][ref["site"]]["name"].startswith(site["name"])


def test_substations_carry_every_family_and_measures_only_where_modelled(area: dict) -> None:
    page = json.loads((paths.SITE / "data" / "page.json").read_text(encoding="utf-8"))
    families = {f["id"] for f in area["families"]}
    assert len(area["substations"]) == 4
    for s in area["substations"]:
        assert set(s["families"]) == families
        has = all("measures" in f for f in s["families"].values())
        assert has == (s["id"] in page["sites"]), s["name"]


def test_draft_and_no_typed_ids_in_labels(area: dict) -> None:
    assert area["draft"] is True
    for label in area["occupancy"].values():
        assert not any(ch.isdigit() for ch in label.split(",")[0]), label
