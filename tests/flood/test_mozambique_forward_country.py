"""Forward trial, whole country (forward_country, risk.forward_loss_country): helpers and the
committed records, offline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from flood_lab.mozambique import forward_country as fc
from flood_lab.risk import forward_loss as fl
from flood_lab.risk import forward_loss_country as flc

ROOT = Path(__file__).parents[2]


def test_province_of_finds_the_province_or_none() -> None:
    names, shapes = fc.provinces()
    assert len(names) == len(set(names)) == 11
    # Chókwè town is in Gaza; a point in the Mozambique Channel is in no province
    found = fc.province_of([33.005, 41.5], [-24.533, -20.0], shapes)
    assert names[found[0]] == "Gaza" and found[1] == -1


def test_flat_ring_is_six_corners() -> None:
    ring = fc.flat_ring("h3:8797251a3ffffff")
    assert len(ring) == 12
    assert all(30 < ring[i] < 41 and -27 < ring[i + 1] < -10 for i in range(0, 12, 2))


def test_pieces_split_by_latitude_until_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_all(dataset, book, seed, years, rt, reduce=None, components=True):
        if len(book["asset_id"]) > 2:
            raise fl.WorkLimit("exceeds work_limit")
        return {"n": len(book["asset_id"])}, book, {}

    monkeypatch.setattr(fl, "run_all", run_all)
    book = {"asset_id": list("abcde"), "latitude": [-12.0, -25.0, -18.0, -15.0, -20.0]}
    parts = flc.pieces(None, book, None)
    assert [p["book"]["asset_id"] for p in parts] == [["b", "e"], ["c"], ["d", "a"]]


def test_one_cell_over_the_limit_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_all(*args, **kwargs):
        raise fl.WorkLimit("exceeds memory_limit")

    monkeypatch.setattr(fl, "run_all", run_all)
    with pytest.raises(fl.WorkLimit):
        flc.pieces(None, {"asset_id": ["a"], "latitude": [-12.0]}, None)


def test_shift_of_reads_the_return_period_of_todays_level() -> None:
    grid = [float(t) for t in fc.SHIFT_GRID]
    at = fc.SHIFT_GRID.index(100)
    same = [float(k) for k in range(len(grid))]  # a curve that rises by one unit per grid step
    assert fc.shift_of(same[at], same) == 100
    assert fc.shift_of(same[at], [v + 2 for v in same]) == fc.SHIFT_GRID[at - 2]  # comes more often
    assert fc.shift_of(same[at], [v - 20 for v in same]) == fc.SHIFT_HIGH  # rarer than the grid
    assert fc.shift_of(same[at], [v + 20 for v in same]) == fc.SHIFT_LOW
    assert fc.shift_of(0.0, same) == 0  # no flood today: nothing to follow
    assert fc.shift_of(None, same) is None and fc.shift_of(1.0, [None, *same[1:]]) is None
    # a flat curve at today's level has not changed: the figure stays at 100
    assert fc.shift_of(3.0, [3.0] * len(grid)) == 100
    assert fc.shift_of(3.0, [1.0, 2.0, 3.0, 3.0, 3.0, *[4.0] * (len(grid) - 5)]) == fc.SHIFT_GRID[4]
    # between two grid points the return period is interpolated on its logarithm
    half = fc.shift_of(10.5, [v for v in same])
    assert fc.SHIFT_GRID[10] < half < fc.SHIFT_GRID[11]


@pytest.fixture(scope="module")
def country() -> dict:
    return json.loads((ROOT / fc.OUT).read_text())


@pytest.fixture(scope="module")
def loss() -> dict:
    return json.loads((ROOT / flc.OUT).read_text())


def test_committed_cells_are_whole(country: dict) -> None:
    assert country["scenario"] == "SSP5-8.5"
    for v in country["variables"]:
        cells = v["cells"]
        n = v["cell_count"]
        assert len(cells["ids"]) == len(set(cells["ids"])) == n
        assert len(cells["province"]) == len(cells["rings"]) == len(cells["values"]) == n
        assert all(len(r) == 12 for r in cells["rings"])
        assert all(len(row) == len(v["periods"]) for row in cells["values"])
        assert set(cells["province"]) <= set(range(len(country["province_names"])))
        assert sum(p["cells"] for p in v["provinces"]) == n
        # how often the first period's level returns: one figure per value, 100 in the first period
        shift = cells["shift"]
        assert len(shift) == n and all(len(row) == len(v["periods"]) for row in shift)
        assert {row[0] for row in shift} <= {None, 0, country["return_period"]}
        assert all(
            x is None or x == 0 or v["shift_low"] <= x <= v["shift_high"]
            for row in shift
            for x in row
        )
        q = v["shift_summary"]
        by = v["shift_by_period"]
        assert len(by) == len(v["periods"])
        assert (by[-1]["median"], by[-1]["p5"], by[-1]["p95"]) == (q["median"], q["p5"], q["p95"])
        assert by[-1]["cells"] == q["cells_with_a_shift"]
        assert q["cells_with_a_shift"] + q["cells_dry_today"] + q["cells_without_a_value"] == n
    assert [v["id"] for v in country["variables"]] == list(fc.VARIABLES)
    river, rain = country["variables"][0], country["variables"][1]
    assert river["resolution"] > rain["resolution"]


def test_committed_loss_adds_up(country: dict, loss: dict) -> None:
    book = loss["book"]
    assert book["placeholder"] is True
    assert book["buildings"] == sum(p["buildings"] for p in loss["provinces"])
    assert book["buildings"] + book["cells_left_out"] == book["cells"]
    assert loss["pieces"] == sum(p["pieces"] for p in loss["provinces"])
    assert [r["year"] for r in loss["country"]] == list(fl.YEARS)
    for k, row in enumerate(loss["country"]):
        total = sum(p["years"][k]["average_annual_loss"] for p in loss["provinces"])
        assert row["average_annual_loss"] == pytest.approx(total, abs=0.02)
    for p in loss["provinces"]:
        # once-in-N-years losses only where the province ran as one book
        assert all(("return_period_loss_pct" in y) == (p["pieces"] == 1) for y in p["years"])
    # the loss layer is on the river flood cells of the country file, in the same order
    assert loss["layer"]["ids"] == country["variables"][0]["cells"]["ids"]
    valued = sum(1 for row in loss["layer"]["values"] if row[0] is not None)
    assert valued == book["buildings"]


def test_shift_by_period_summarises_each_period() -> None:
    by = fc.shift_by_period([[100, 50, 20], [100, 30, None], [0, 0, 0], [None, None, None]])
    assert [q["cells"] for q in by] == [2, 2, 1]
    assert [q["median"] for q in by] == [100, 40, 20]
    assert fc.shift_by_period([[None]]) == [{"cells": 0, "median": None, "p5": None, "p95": None}]


def test_decade_class_and_join_code() -> None:
    breaks = [1.0, 2.0, 4.0, 6.0]
    assert [fc.decade_class(v, breaks) for v in (None, 0.0, 0.4, 1.0, 3.9, 6.0)] == list("-01235")
    assert fc.join_code([True, False, True]) == "a"
    assert fc.join_code([True, True, False]) == "x"
    assert fc.join_code([False, False, True]) == "2"
    assert fc.join_code([False, True, False]) == "1"
    assert fc.join_code([False, False, False]) == "0"
    assert fc.join_code([None, True, True]) == "-"


def test_committed_decades_agree_with_their_cells() -> None:
    assert fc.decades_faults() == []
    summary = json.loads((fc.OUT.parent / "decades.json").read_text())
    for row in summary["by_return_period"]:
        assert row["joined_by_period"][-1] == row["joined"]
        assert (
            row["same_size_in_the_last"] is None
            or row["same_size_in_the_last"] <= row["return_period"]
        )
