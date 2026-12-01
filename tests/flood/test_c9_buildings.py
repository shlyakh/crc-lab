"""C9: depth at each building for each ladder rung, and the transfer function per building."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import buildings as cb

PEAKS = (1.5, 2.0, 2.5, 3.0, 3.5)


def ladder(depths, ids=None, peaks=PEAKS):
    depths = np.asarray(depths, float)
    ids = ids or [f"B-{i}" for i in range(depths.shape[0])]
    return cb.BuildingLadder.from_rungs(peaks, depths, ids)


def example():
    return ladder(
        [
            [0.0, 0.0, 0.0, 0.0, 0.0],  # dry on the whole ladder
            [0.0, 0.0, 0.03, 0.25, 0.75],  # first wet at 3.0 m
            [0.2, 0.7, 1.2, 1.7, 2.2],  # wet at the lowest rung
            [0.0, 0.0, 0.30, 0.28, 0.80],  # a small fall (0.02 m) between 2.5 and 3.0 m
            [np.nan] * 5,  # band has no readable pixel
        ]
    )


def test_depth_does_not_fall_as_the_peak_rises_for_every_building():
    rng = np.random.default_rng(7)
    raw = np.cumsum(rng.uniform(-0.02, 0.4, size=(200, len(PEAKS))), axis=1)
    raw = np.where(raw < 0.1, 0.0, raw)
    f = ladder(raw)
    xs = np.linspace(1.0, 4.0, 301)
    d = f.depth(xs)  # buildings x peaks
    assert d.shape == (200, xs.size)
    assert np.all(np.diff(d, axis=1) >= -1e-12)


def test_a_building_dry_at_the_top_rung_has_no_wetting_level():
    f = example()
    w = f.wetting_levels()
    assert np.isnan(w[0])
    assert np.all(f.depth(np.array([1.0, 2.0, 3.5, 9.0]))[0] == 0.0)


def test_interpolation_returns_the_rung_value_at_a_rung():
    f = example()
    for k, p in enumerate(PEAKS):
        d = f.depth(p)
        for j in (1, 2):  # monotone rows; at or above their wetting level when wet
            want = f.depths[j, k] if f.depths[j, k] >= cb.DRY_M else 0.0
            assert d[j] == pytest.approx(want)


def test_wetting_level_is_interpolated_between_the_last_dry_and_the_first_wet_rung():
    f = example()
    w = f.wetting_levels()
    # 0.03 m at 2.5 m, 0.25 m at 3.0 m: the dry threshold is crossed 0.02 / 0.22 of the way
    assert w[1] == pytest.approx(2.5 + 0.5 * (cb.DRY_M - 0.03) / (0.25 - 0.03))
    assert f.depth(w[1])[1] == pytest.approx(cb.DRY_M)
    assert f.depth(w[1] - 1e-6)[1] == 0.0  # below the wetting level: 0, not the raw depth


def test_a_building_wet_at_the_lowest_rung_loses_depth_one_for_one_below_it():
    f = example()
    w = f.wetting_levels()
    assert f.wet_at_lowest()[2] and not f.wet_at_lowest()[1]
    assert w[2] == pytest.approx(1.5 - (0.2 - cb.DRY_M))
    assert f.depth(1.4)[2] == pytest.approx(0.1)


def test_levels_above_the_top_rung_are_held_and_counted():
    f = example()
    assert f.depth(5.0)[1] == pytest.approx(f.depth(3.5)[1])
    assert f.above_top([3.0, 3.5, 3.6, 7.0]) == 2


def test_a_fall_above_the_tolerance_is_counted_and_smoothed():
    f = example()
    falls = f.falls(cb.FALL_TOL_M)
    assert falls.tolist() == [False, False, False, True, False]
    assert ladder([[0.0, 0.1, 0.095, 0.2, 0.3]]).falls(cb.FALL_TOL_M).tolist() == [False]
    assert f.depth(3.0)[3] == pytest.approx(0.30)  # the running maximum, not 0.28


def test_a_building_not_read_has_no_depth_and_no_wetting_level():
    f = example()
    assert np.isnan(f.wetting_levels()[4])
    assert np.isnan(f.depth(3.0)[4])
    assert f.read().tolist() == [True, True, True, True, False]


def test_a_building_read_at_some_rungs_only_is_refused():
    with pytest.raises(ValueError, match="read at some rungs"):
        ladder([[0.0, np.nan, 0.1, 0.2, 0.3]])


def test_rungs_must_rise():
    with pytest.raises(ValueError, match="rise"):
        ladder([[0.0, 0.0]], peaks=(2.0, 1.5))


def test_the_table_is_the_same_on_a_second_run():
    f = example()
    extra = {"sandy_replay_m": np.array([0.0, 0.1, 1.5, 0.2, np.nan])}
    doitt = ["1", "2", "3", "4", "5"]
    a = cb.table_text(f, doitt, extra)
    b = cb.table_text(example(), doitt, {k: v.copy() for k, v in extra.items()})
    assert a == b
    head = a.splitlines()[0].split(",")
    assert head[:3] == ["LocNumber", "doitt_id", "read"]
    assert "depth_m_at_350" in head and "wetting_level_m" in head
    rows = {r.split(",")[0]: r.split(",") for r in a.splitlines()[1:]}
    assert rows["B-0"][head.index("wetting_level_m")] == ""  # dry: no wetting level
    assert rows["B-4"][head.index("read")] == "False"


def test_table_round_trip_gives_the_same_transfer_functions():
    f = example()
    text = cb.table_text(f, ["1", "2", "3", "4", "5"], {})
    g = cb.read_table_text(text)
    assert g.ids == f.ids
    np.testing.assert_allclose(g.peaks, f.peaks)
    np.testing.assert_allclose(g.depths, f.depths, atol=5e-4)


def test_replay_agreement_is_the_median_gap_at_buildings_wet_in_both_less_the_peak_gap():
    rung = np.array([0.0, 0.30, 0.50, 1.00, np.nan, 0.2])
    replay = np.array([0.0, 0.20, 0.45, 0.90, 0.5, 0.0])
    out = cb.replay_agreement(rung, replay, rung_peak_m=3.5, replay_peak_m=3.45)
    assert out["buildings_wet_in_both"] == 3
    assert out["median_gap_m"] == pytest.approx(0.10)
    assert out["median_gap_less_peak_gap_m"] == pytest.approx(0.05)


def test_wet_counts_in_the_band_use_the_rain_rule_and_agree_with_its_deepest_pixel():
    pytest.importorskip("rasterio")
    import geopandas as gpd
    from shapely.geometry import box

    from flood_lab.domain import GRID
    from flood_lab.hazard import at_assets as aa

    shape = (40, 40)
    # two 6 m by 6 m footprints, 1 m pixels from the square's north-west corner
    w, n = GRID.west, GRID.north
    fps = gpd.GeoDataFrame(
        geometry=[box(w + 5, n - 11, w + 11, n - 5), box(w + 25, n - 31, w + 31, n - 25)],
        crs="EPSG:32618",
    )
    bld = aa._rasterize(fps.geometry, shape)
    depth = np.zeros(shape)
    depth[3:13, 3:13] = 0.04  # a film around the first, below the dry threshold
    depth[12, 8] = 0.30  # one deep pixel at its south wall
    depth[23:33, 23:33] = 0.10  # the second stands in 0.10 m all round
    depth[0, 0] = np.nan  # not read (a roofed cell elsewhere)
    labels = cb.band_labels(shape, bld | ~np.isfinite(depth), fps)
    deepest, wet = cb.band_stats(depth, labels, len(fps))
    np.testing.assert_allclose(deepest, aa.building_wall_depths(depth, bld, fps))
    assert wet[0] == 1
    assert wet[1] == int(((labels == 2) & (depth >= cb.DRY_M)).sum()) > 20


# --- step 6: FEMA's flood hazard areas ---------------------------------------------------------


def test_fema_zone_sets_follow_the_one_and_point_two_percent_rules():
    import pandas as pd

    from flood_lab.coastal import floodplain as fp

    frame = pd.DataFrame(
        {
            "FLD_ZONE": ["AE", "VE", "X", "X", "OPEN WATER", "AE"],
            "SFHA_TF": ["T", "T", "F", "F", "F", "F"],
            "ZONE_SUBTY": [
                None,
                None,
                fp.POINT_TWO_SUBTYPE,
                "AREA OF MINIMAL FLOOD HAZARD",
                None,
                None,
            ],
        }
    )
    one, two, water = fp.zone_sets(frame)
    assert one.tolist() == [True, True, False, False, False, False]
    assert two.tolist() == [True, True, True, False, False, False]
    assert water.tolist() == [False, False, False, False, True, False]


def test_cell_depth_is_interpolated_between_rungs_and_never_extrapolated():
    from flood_lab.coastal import floodplain as fp

    a, b = np.array([0.0, 0.2]), np.array([0.1, 0.6])
    d, used = fp.depth_at_level(3.25, [3.0, 3.5], [a, b])
    np.testing.assert_allclose(d, [0.05, 0.4])
    assert used == [3.0, 3.5]
    d, used = fp.depth_at_level(3.5, [3.0, 3.5], [a, b])
    np.testing.assert_allclose(d, b)
    assert used == [3.5]
    with pytest.raises(ValueError, match="outside"):
        fp.depth_at_level(3.6, [3.0, 3.5], [a, b])
