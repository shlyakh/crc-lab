"""The Chókwè forward-scenario page (page_forward): helpers and the committed data, offline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from flood_lab.mozambique import forward_trial as ft
from flood_lab.mozambique import page_forward as pf

DATA = Path(__file__).parents[2] / pf.OUT


def test_stops_single_years_count_back_from_the_last() -> None:
    years = list(range(2025, 2101, 5))
    assert [years[i] for i in pf.stops(years, years)] == [
        2025,
        2030,
        2040,
        2050,
        2060,
        2070,
        2080,
        2090,
        2100,
    ]


def test_stops_windows_do_not_overlap() -> None:
    starts = list(range(2021, 2087, 5))
    chosen = pf.stops(starts, [s + 9 for s in starts])
    assert [starts[i] for i in chosen] == [2021, 2031, 2041, 2051, 2061, 2071, 2081]


def test_even_breaks_are_inside_the_range_and_rising() -> None:
    breaks = pf.even_breaks([143.6, 226.2])
    assert len(breaks) == 4 and breaks == sorted(set(breaks))
    assert 140 < breaks[0] and breaks[-1] < 230


def test_ring_is_closed_hexagon_in_lon_lat() -> None:
    ring = pf.ring("h3:8797251a3ffffff")
    assert len(ring) == 7 and ring[0] == ring[-1]
    assert all(
        ft.BOX[0] - 0.1 < lon < ft.BOX[2] + 0.1 and ft.BOX[1] - 0.1 < lat < ft.BOX[3] + 0.1
        for lon, lat in ring
    )


def test_number_keeps_missing_values_missing() -> None:
    assert pf.number(None, 2) is None and pf.number(float("nan"), 2) is None
    assert pf.number(1.23456, 2) == 1.235


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads(DATA.read_text())


def test_committed_data_has_the_three_variables_at_their_own_resolution(data: dict) -> None:
    assert [v["id"] for v in data["variables"]] == list(ft.VARIABLES)
    river, rain1, rain5 = data["variables"]
    assert river["resolution"] > rain1["resolution"] == rain5["resolution"]
    assert river["cell_area_km2"] < rain1["cell_area_km2"]
    for v in data["variables"]:
        assert v["cell_count"] == len(v["cells"])
        assert all(len(c["values"]) == len(v["periods"]) for c in v["cells"])
        assert v["breaks"] == sorted(v["breaks"]) and len(v["breaks"]) == 4
        assert v["stops"][0] == 0 and v["stops"] == sorted(v["stops"])


def test_committed_reference_matches_the_cells(data: dict) -> None:
    ref = data["reference"]
    river = data["variables"][0]
    cell = next(c for c in river["cells"] if c["id"] == ref["cell"])
    assert (cell["values"][0], cell["values"][-1]) == (ref["first"], ref["last"])
    assert ref["change"] == round(ref["last"] - ref["first"], 3)


def test_committed_data_names_licence_and_attribution(data: dict) -> None:
    assert data["crc_open"]["licence"] and data["crc_open"]["attribution"]
    assert data["jrc"]["licence"] and data["jrc"]["attribution"]
    assert data["return_period"] == pf.RETURN_PERIOD
