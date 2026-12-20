"""Forward trial, part A (docs/flood/mozambique_forward_crcopen_cdt_plan.md): offline tests."""

from __future__ import annotations

import pandas as pd
import pytest

from flood_lab.mozambique import forward_trial as ft


def _levels(values: dict[str, dict[int, float]], rp: float = 100.0) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "asset_id": cell,
                "start": year,
                "return_period": r,
                "value": v * (1 if r == rp else 0.5),
            }
            for cell, by_year in values.items()
            for year, v in by_year.items()
            for r in (50.0, rp)
        ]
    )


def test_window_change_reports_none_for_identical_curves() -> None:
    out = ft.window_change(_levels({"a": {2025: 1.0, 2050: 1.0}, "b": {2025: 0.0, 2050: 0.0}}))
    assert out["cells"] == 2 and out["periods"] == 2
    assert out["cells_changed"] == 0 and out["share_changed"] == 0.0
    assert out["cells_zero_in_every_period"] == 1
    assert out["rp100_largest_absolute_change"] == 0.0


def test_window_change_measures_share_size_and_direction() -> None:
    out = ft.window_change(
        _levels(
            {
                "up": {2025: 2.0, 2050: 3.0, 2100: 5.0},  # 150% above its lowest
                "down": {2025: 1.0, 2050: 0.8, 2100: 0.5},
                "same": {2025: 1.0, 2050: 1.0, 2100: 1.0},
                "from_zero": {
                    2025: 0.0,
                    2050: 0.0,
                    2100: 0.4,
                },  # no ratio: lowest is below the floor
            }
        )
    )
    assert out["cells_changed"] == 3 and out["share_changed"] == pytest.approx(0.75)
    assert out["rp100_largest_relative_change"] == pytest.approx(1.5)
    assert out["rp100_largest_absolute_change"] == pytest.approx(3.0)
    assert out["rp100_cells_at_or_above_floor_in_every_period"] == 3
    assert (out["rp100_cells_higher_in_last_period"], out["rp100_cells_lower_in_last_period"]) == (
        2,
        1,
    )
    assert (out["first_period"], out["last_period"]) == (2025, 2100)


def test_aggregate_to_cells_matches_a_hand_computed_cell() -> None:
    import h3

    lat, lon = -24.53, 33.01
    cell = "h3:" + h3.latlng_to_cell(lat, lon, 7)
    step = 0.0008333
    pixels = pd.DataFrame(
        {
            "pixel": ["p1", "p2", "p3"],
            "lon": [lon, lon + step, lon + 2 * step],
            "lat": [lat, lat, lat],
            **{f"rp{rp}": [0.0, 0.0, 0.0] for rp in ft.JRC_RETURN_PERIODS},
        }
    )
    pixels["rp100"] = [1.0, 3.0, 0.0]  # two wet pixels: deepest 3.0, mean 2.0; the third is dry
    out = ft.aggregate_to_cells(pixels, 7, step)
    assert set(out["return_period"]) == {100.0} and list(out["cell"]) == [cell]
    row = out.iloc[0]
    assert (row["jrc_max_depth_m"], row["jrc_mean_wet_depth_m"], row["jrc_wet_pixels"]) == (
        3.0,
        2.0,
        2,
    )
    assert row["jrc_wet_share"] == pytest.approx(2 / ft.pixels_per_cell(7, -24.6, step))
    assert 500 < ft.pixels_per_cell(7, -24.6, step) < 800  # about 5 km² over 93 m by 84 m pixels


def test_jrc_at_points_reads_the_pixel_or_zero() -> None:
    step = 0.0008333
    pixels = pd.DataFrame(
        {
            "pixel": ["p1"],
            "lon": [33.0],
            "lat": [-24.5],
            **{f"rp{rp}": [float(rp) / 100] for rp in ft.JRC_RETURN_PERIODS},
        }
    )
    points = pd.DataFrame(
        {"asset_id": ["in", "out"], "longitude": [33.0002, 33.2], "latitude": [-24.5001, -24.5]}
    )
    out = ft.jrc_at_points(pixels, points, step).pivot(
        index="asset_id", columns="return_period", values="value"
    )
    assert out.loc["in", 100.0] == 1.0 and out.loc["in", 500.0] == 5.0
    assert (out.loc["out"] == 0.0).all()


def test_comparison_counts_cells_of_each_source() -> None:
    crc = pd.DataFrame(
        {
            "asset_id": ["a", "b", "c"],
            "start": 2025,
            "return_period": 100.0,
            "value": [1.0, 2.0, 0.0],
        }
    )
    jrc = pd.DataFrame(
        {
            "cell": ["a", "d"],
            "return_period": 100.0,
            "jrc_max_depth_m": [2.0, 1.0],
            "jrc_mean_wet_depth_m": [1.0, 0.5],
            "jrc_wet_pixels": [10, 5],
            "jrc_wet_share": [0.1, 0.05],
        }
    )
    row = ft.comparison_summary(ft.compare_cells(crc, jrc, 2025)).iloc[0]
    assert (row["cells_crc_open_wet"], row["cells_jrc_wet"], row["cells_both"]) == (2, 2, 1)
    assert (row["cells_crc_open_only"], row["cells_jrc_only"]) == (1, 1)


def test_points_file_has_the_kinds_of_the_plan() -> None:
    points = ft.load_points()
    kinds = points["kind"].value_counts().to_dict()
    assert kinds["town"] == 1 and kinds["upland control"] == 1
    assert 3 <= kinds["channel"] <= 5 and kinds["floodplain"] == 2
    assert points["picked_from"].str.len().min() > 10 and points["asset_id"].is_unique
    west, south, east, north = ft.BOX
    assert (
        points["longitude"].between(west, east).all()
        and points["latitude"].between(south, north).all()
    )


def test_failure_text() -> None:
    assert ft.failure_text(None) is None and ft.failure_text(float("nan")) is None
    assert (
        ft.failure_text({"kind": "query_outside_support", "message": "x"})
        == "query_outside_support: x"
    )
