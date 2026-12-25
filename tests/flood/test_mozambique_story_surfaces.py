"""The stories' smooth maps (mozambique.story_surfaces): the drawing and the committed files."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from flood_lab.mozambique import story_surfaces as ss
from flood_lab.page_mozambique import TOKENS, png_palette, png_read, png_size, rgb, token_colours

ROOT = Path(__file__).parents[2]
STEP = 0.005


def test_a_wide_field_keeps_its_class_and_dry_ground_stays_dry() -> None:
    grid = np.zeros((200, 200), dtype=np.uint8)
    grid[:, :100] = 3
    out = ss.drawing(grid, STEP)
    assert set(np.unique(out[:, :80]).tolist()) == {3}
    assert not out[:, 130:].any()
    # the edge moves out by less than one Gaussian width
    edge = int(out[100].nonzero()[0].max()) + 1
    assert 100 <= edge <= 100 + ss.SMOOTH_DEG / STEP


def test_a_river_one_cell_wide_stays_on_the_map() -> None:
    cell = 0.024  # about the distance between two cell centres, degrees
    wide = int(round(cell / STEP))
    grid = np.zeros((200, 200), dtype=np.uint8)
    grid[:, 100 : 100 + wide] = 2
    out = ss.drawing(grid, STEP)
    assert out[100].any() and set(np.unique(out[out > 0]).tolist()) == {2}
    assert out[100].sum() / 2 <= 2 * wide


def test_the_class_between_two_bands_is_one_of_them_or_between() -> None:
    grid = np.zeros((100, 200), dtype=np.uint8)
    grid[:, :100], grid[:, 100:] = 1, 5
    out = ss.drawing(grid, STEP)
    assert out.min() >= 1 and out.max() <= 5
    assert np.all(np.diff(out[50].astype(int)) >= 0)


def test_joins_take_the_first_climate_that_is_deep() -> None:
    drawn = [np.array([[2, 1, 1, 0]]), np.array([[1, 2, 1, 0]]), np.array([[2, 2, 3, 1]])]
    assert ss.joins(drawn, 2).tolist() == [[1, 2, 3, 0]]


def test_cell_grid_gives_each_point_the_cell_it_lies_in() -> None:
    lon, lat = np.array([33.0, 33.1]), np.array([-24.5, -24.5])
    grid = ss.cell_grid(lon, lat, 0.014, (32.9, -24.6, 33.2, -24.4), STEP)
    assert set(np.unique(grid).tolist()) == {-1, 0, 1}
    row = grid[grid.shape[0] // 2]
    assert row[int((33.0 - 32.9) / STEP)] == 0 and row[int((33.1 - 32.9) / STEP)] == 1


def test_committed_files_are_current() -> None:
    assert ss.faults(ROOT) == []


def test_committed_images_fit_their_grids_and_carry_token_colours() -> None:
    data = json.loads((ROOT / ss.OUT).read_text())
    river = data["rflood"]
    colours = token_colours(TOKENS.read_text(), [*ss.DEPTH_TOKENS, *ss.SEA_TOKENS])
    depth = {rgb(colours[t]) for t in ss.DEPTH_TOKENS}
    files = [f for names in river["image"]["files"].values() for f in names]
    assert len(files) == len(river["return_periods"]) * len(river["periods"])
    grid = river["image"]["grid"]
    height = sum(int(ch) for ch in grid["row_repeats"])
    for name in files:
        png = (ROOT / ss.FOLDER / name).read_bytes()
        assert png_size(png) == (grid["cols"], height)
        assert {tuple(c[:3]) for c in png_palette(png)[1:]} <= depth
    codes = {rgb(c) for c in river["joins"]["join_codes"]}
    assert len(codes) == len(river["periods"]) - 1 and not codes & depth
    for name in river["joins"]["files"].values():
        png = (ROOT / ss.FOLDER / name).read_bytes()
        used = {tuple(png_palette(png)[i][:3]) for i in np.unique(png_read(png)) if i}
        assert used <= codes | {rgb(colours[river["joins"]["first"]["token"]])}
    # the drawing is wider than the cells, and says by how much
    assert 1.0 <= river["drawn_over_cells"]["least"] <= river["drawn_over_cells"]["most"] <= 1.5
