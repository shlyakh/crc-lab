"""The story's chapter "The future" (mozambique.story_future): helpers and the committed file."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from flood_lab.mozambique import story_future as sf
from flood_lab.page_mozambique import TOKENS, png_palette, png_read, rgb, token_colours

ROOT = Path(__file__).parents[2]


def test_classify_is_two_sided_about_zero() -> None:
    values = np.array([np.nan, -25.0, -10.0, -0.1, 0.0, 9.9, 10.0, 45.0, 60.0])
    assert sf.classify(values, sf.RAIN_EDGES).tolist() == [0, 1, 2, 2, 3, 3, 4, 5, 6]
    # the classes below zero are the "less" ones, the others "more"
    below = sum(e <= 0 for e in sf.RAIN_EDGES)
    assert all("less" in label for _, label in sf.RAIN_CLASSES[:below])
    assert all("more" in label for _, label in sf.RAIN_CLASSES[below:])
    assert len(sf.RAIN_CLASSES) == len(sf.RAIN_EDGES) + 1


def test_surface_keeps_a_constant_field() -> None:
    lon = np.array([30.0, 31.0, 30.0, 31.0, 30.5])
    lat = np.array([-20.0, -20.0, -21.0, -21.0, -20.5])
    grid, x, y = sf.surface(lon, lat, np.full(5, 7.0), (29.9, -21.1, 31.1, -19.9))
    assert grid.shape == (len(y), len(x)) and y[0] > y[-1]
    assert np.allclose(grid, 7.0)


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads((ROOT / sf.OUT).read_text())


def test_committed_file_is_current() -> None:
    assert sf.faults(ROOT) == []


def test_rain_figures_come_from_the_cells(data: dict) -> None:
    country = json.loads((ROOT / sf.DATA / "country.json").read_text())
    v = next(x for x in country["variables"] if x["id"] == sf.RAIN)
    rows = [r for r in v["cells"]["values"] if r[0] is not None and r[-1] is not None]
    change = np.array([r[-1] - r[0] for r in rows])
    rain = data["rain"]
    assert rain["cells"] == len(rows)
    assert rain["cells_higher"] == int((change > 0).sum())
    assert rain["cells_lower"] == int((change < 0).sum())
    assert rain["median_change"] == pytest.approx(float(np.median(change)), abs=0.05)
    assert [p["name"] for p in rain["provinces"]] == [
        p["name"] for p in sorted(rain["provinces"], key=lambda p: -p["change"])
    ]
    assert sum(rain["share_of_land_by_class"]) == pytest.approx(1, abs=1e-3)


def test_rain_image_is_in_token_colours_and_cut_to_the_country(data: dict) -> None:
    png = (ROOT / sf.DATA / data["rain"]["image"]["file"]).read_bytes()
    grid = data["rain"]["image"]["grid"]
    index = png_read(png)
    assert index.shape == (sum(int(r) for r in grid["row_repeats"]), grid["cols"])
    colours = token_colours(TOKENS.read_text(), [t for t, _ in sf.RAIN_CLASSES])
    assert png_palette(png)[1 : 1 + len(sf.RAIN_CLASSES)] == [
        (*rgb(colours[t]), 255) for t, _ in sf.RAIN_CLASSES
    ]
    assert index[0, 0] == 0 and index[-1, -1] == 0  # the corners of the box are outside the country
    assert 0.2 < (index > 0).mean() < 0.6


def test_return_period_and_sea_blocks_repeat_the_country_file(data: dict) -> None:
    country = json.loads((ROOT / sf.DATA / "country.json").read_text())
    rain = next(x for x in country["variables"] if x["id"] == sf.RAIN)
    river = next(x for x in country["variables"] if x["id"] == sf.FLOOD)
    sea = next(x for x in country["variables"] if x["id"] == sf.SEA)
    shift = data["rain"]["shift"]
    assert shift["median"] == rain["shift_summary"]["median"]
    assert shift["cells_more_often"] == rain["shift_summary"]["cells_more_often"]
    assert len(shift["classes"]) == len(rain["shift_breaks"]) + 1 == len(sf.SHIFT_TOKENS)
    assert sum(shift["share_of_land_by_class"]) == pytest.approx(1, abs=1e-3)
    assert (ROOT / sf.DATA / shift["image"]["file"]).is_file()
    town = data["chokwe"]["town_cell"]
    at = river["cells"]["ids"].index(town)
    assert data["chokwe"]["shift"]["town"] == river["cells"]["shift"][at][-1]
    assert data["chokwe"]["country_cells"] == river["cell_count"]
    assert data["sea"]["cells"] == sea["cell_count"]
    assert data["sea"]["publisher_label"] == sea["label"]
    assert data["sea"]["classes_are_placeholders"] is True
    assert 0 < data["sea"]["box_cells"] == len(data["sea"]["cells_geojson"]["features"])


def test_chokwe_and_loss_repeat_the_trial_files(data: dict) -> None:
    forward = json.loads((ROOT / sf.DATA / "forward.json").read_text())
    loss = json.loads((ROOT / sf.DATA / "loss.json").read_text())
    country_loss = json.loads((ROOT / sf.DATA / "country_loss.json").read_text())
    c, lo = data["chokwe"], data["loss"]
    assert (c["town_depth_first"], c["town_depth_last"]) == (
        forward["reference"]["first"],
        forward["reference"]["last"],
    )
    assert all(
        f["properties"]["k0"] or f["properties"]["k1"] for f in c["cells_geojson"]["features"]
    )
    assert lo["placeholder"] is True
    assert lo["chokwe"]["first"] == loss["years"][0]["loss_cost_pct"]
    assert lo["chokwe"]["last"] == loss["years"][-1]["loss_cost_pct"]
    assert lo["country"]["first"] == country_loss["country"][0]["loss_cost_pct"]
    assert lo["country"]["last"] == country_loss["country"][-1]["loss_cost_pct"]
    assert (
        "rp100_first" not in lo["country"]
    )  # the country ran in pieces: no once-in-100-years loss
    assert {p["name"] for p in lo["provinces"]} == {p["name"] for p in country_loss["provinces"]}
    assert all(0 <= p["class"] < len(lo["classes"]) for p in lo["provinces"])
    assert len(data["limits"]) == len(sf.LIMITS)
