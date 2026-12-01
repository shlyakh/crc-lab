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


# --- faults from a broken copy of the inputs (review of the redesign, follow-up section 3) -------

#: the files under site/flood/ that the Analyse page and its generator read
ANALYSE_INPUTS = (
    "analyse",
    "data/analyse",
    "data/page.json",
    "data/f6/metrics.json",
    "data/f6/buildings.csv",
    "data/f6/substations.csv",
    "data/assets_oed.csv",
    "data/exposures.csv",
    "data/study_area.geojson",
)


@pytest.fixture
def copy_root(tmp_path):
    """A repository root holding only what ``check_site.analyse_faults`` reads."""
    import shutil

    for name in ANALYSE_INPUTS:
        source = paths.SITE / name
        target = tmp_path / "site" / "flood" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)
    return tmp_path


def _data(root):
    return root / "site" / "flood" / "data"


def test_analyse_check_passes_on_an_unchanged_copy(copy_root) -> None:
    from flood_lab import check_site

    assert check_site.analyse_faults(copy_root) == []


def test_analyse_check_reports_a_missing_reference_site(copy_root) -> None:
    """Without the reference substation the generator's lookup raised StopIteration."""
    import pandas as pd

    from flood_lab import check_site

    path = _data(copy_root) / "f6" / "substations.csv"
    s = pd.read_csv(path)
    s[s.LocNumber != page_analyse.REFERENCE[0]].to_csv(path, index=False)
    found = check_site.analyse_faults(copy_root)
    assert len(found) == 1 and found[0].startswith("analyse: cannot be generated"), found
    assert page_analyse.REFERENCE[0] in found[0]


def test_analyse_check_reports_a_missing_building_column(copy_root) -> None:
    """A column read by attribute (``r.ffh_m``) raised AttributeError when absent."""
    import pandas as pd

    from flood_lab import check_site

    path = _data(copy_root) / "f6" / "buildings.csv"
    pd.read_csv(path).drop(columns=["ffh_m"]).to_csv(path, index=False)
    found = check_site.analyse_faults(copy_root)
    assert len(found) == 1 and found[0].startswith("analyse: cannot be generated"), found
    assert "ffh_m" in found[0]


def test_analyse_check_reports_an_empty_study_area(copy_root) -> None:
    """An outline with no feature raised IndexError."""
    from flood_lab import check_site

    path = _data(copy_root) / "study_area.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
    found = check_site.analyse_faults(copy_root)
    assert len(found) == 1 and found[0].startswith("analyse: cannot be generated"), found
    assert "study_area.geojson" in found[0]


@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("buildings.csv", "depth_100y_point"),
        ("buildings.csv", "loss_10y_point"),
        ("buildings.csv", "value_mid_usd_2026"),
        ("substations.csv", "depth_500y_point"),
        ("substations.csv", "loss_100y_point"),
        ("substations.csv", "value_mid_usd_2026"),
    ],
)
def test_a_missing_depth_loss_or_value_fails_with_the_row_and_column(
    copy_root, table: str, column: str
) -> None:
    """A blank would be written as null or NaN and drawn as 0 by the page; the generator stops."""
    import pandas as pd

    path = _data(copy_root) / "f6" / table
    t = pd.read_csv(path)
    rows = t.index[t.eal_event_table.notna()]
    t.loc[rows[0], column] = float("nan")
    t.to_csv(path, index=False)
    loc = t.loc[rows[0], "LocNumber"]
    with pytest.raises(ValueError, match=rf"{loc}.*{column}"):
        page_analyse.render(copy_root)
