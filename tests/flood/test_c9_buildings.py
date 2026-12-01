"""C9: depth at each building for each ladder rung, and the transfer function per building."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import buildings as cb

PEAKS = (1.5, 2.0, 2.5, 3.0, 3.5)


def ladder(depths, ids=None, peaks=PEAKS, onset=None):
    depths = np.asarray(depths, float)
    ids = ids or [f"B-{i}" for i in range(depths.shape[0])]
    if onset is None:
        return cb.BuildingLadder.from_rungs(peaks, depths, ids)
    return cb.BuildingLadder.from_rungs(peaks, depths, ids, onset=onset)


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


def test_the_old_onset_interpolates_linearly_between_the_last_dry_and_the_first_wet_rung():
    f = cb.BuildingLadder.from_rungs(
        example().peaks, example().depths, example().ids, onset="linear"
    )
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


# --- decision D5: the foreshore rule, and the median-ground sensitivity ------------------------


def _two_footprints():
    import geopandas as gpd
    from shapely.geometry import box

    from flood_lab.domain import GRID

    w, n = GRID.west, GRID.north
    return gpd.GeoDataFrame(
        geometry=[box(w + 5, n - 11, w + 11, n - 5), box(w + 25, n - 31, w + 31, n - 25)],
        crs="EPSG:32618",
    )


def test_foreshore_rule_skips_band_pixels_below_the_foreshore_level():
    pytest.importorskip("rasterio")
    from flood_lab.hazard import at_assets as aa

    shape = (40, 40)
    fps = _two_footprints()
    bld = aa._rasterize(fps.geometry, shape)
    ground = np.full(shape, 2.0)
    ground[12, 8] = 0.2  # a foreshore pixel at the first building's south wall
    ground[20:36, 20:36] = 0.5  # the second building's whole band is foreshore
    level = 2.3
    depth = np.maximum(level - ground, 0.0)
    unread = bld | ~np.isfinite(depth)
    d1, _ = cb.band_stats(depth, cb.band_labels(shape, unread, fps), len(fps))
    assert d1[0] == pytest.approx(2.1) and d1[1] == pytest.approx(1.8)  # rule D-1: the foreshore
    shore = cb.foreshore(ground, 1.3)
    assert shore[12, 8] and not shore[0, 0]
    d5, _ = cb.band_stats(depth, cb.band_labels(shape, unread | shore, fps), len(fps))
    assert d5[0] == pytest.approx(0.3)  # the ground the building stands on
    assert np.isnan(d5[1])  # no readable pixel left: "not read"


def test_foreshore_leaves_nan_ground_to_the_other_masks():
    g = np.array([np.nan, 0.5, 1.29, 1.31])
    assert cb.foreshore(g, 1.3).tolist() == [False, True, True, False]


def test_band_ground_and_band_level_give_count_lowest_and_median():
    labels = np.array([[1, 1, 1, 0], [2, 2, 0, 0], [0, 0, 0, 0]])
    ground = np.array([[1.0, 3.0, 2.0, 9.0], [4.0, 5.0, 9.0, 9.0], [9.0, 9.0, 9.0, 9.0]])
    out = cb.band_ground(ground, labels, 3)
    assert out["pixels"].tolist() == [3, 2, 0]
    np.testing.assert_allclose(out["lowest_m"][:2], [1.0, 4.0])
    np.testing.assert_allclose(out["median_m"][:2], [2.0, 4.5])
    assert np.isnan(out["median_m"][2]) and np.isnan(out["lowest_m"][2])
    depth = np.array([[1.5, 0.0, 0.6, 0.0], [0.02, 0.01, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]])
    lv = cb.band_level(depth, ground, labels, 3)
    assert lv[0] == pytest.approx(2.55)  # wet pixels at 2.5 and 2.6 m
    assert np.isnan(lv[1]) and np.isnan(lv[2])  # films below the dry threshold; nothing


def test_median_ground_depth_is_level_less_median_ground_floored():
    lv = np.array([2.5, np.nan, 1.0, 3.0])
    g = np.array([2.0, 2.0, 1.5, np.nan])
    d = cb.median_ground_depth(lv, g)
    assert d[0] == pytest.approx(0.5) and d[1] == 0.0 and d[2] == 0.0 and np.isnan(d[3])


def test_table_columns_of_the_comparison_rules_are_read_by_prefix():
    f = example()
    extra = {
        f"{cb.PREFIX_D1}{round(p * 100):03d}": f.depths[:, k] + 0.5 for k, p in enumerate(f.peaks)
    }
    text = cb.table_text(f, ["1", "2", "3", "4", "5"], extra)
    g = cb.read_table_text(text)
    h = cb.read_table_text(text, prefix=cb.PREFIX_D1)
    np.testing.assert_allclose(g.depths, f.depths, atol=5e-4)
    np.testing.assert_allclose(h.depths, f.depths + 0.5, atol=5e-4)
    with pytest.raises(ValueError, match="no column"):
        cb.read_table_text(text, prefix=cb.PREFIX_DEEPEST)


# --- decision D7: median ground is the coastal depth rule --------------------------------------


def _one_band():
    labels = np.array([[1, 1, 1, 1, 1, 0]])
    ground = np.array([[1.0, 2.0, 2.2, 3.0, 4.0, 9.0]])  # 1.0 m is foreshore below 1.29 m
    return labels, ground


def test_wall_depths_headline_is_the_level_less_the_median_ground_of_the_band():
    labels, ground = _one_band()
    shore = cb.foreshore(ground, 1.29)
    depth = np.maximum(2.5 - ground, 0.0)
    out = cb.wall_depths(depth, ground, labels, 1, shore)
    # D7: foreshore cut applied, median of 2.0, 2.2, 3.0, 4.0 is 2.6; wet pixels stand at 2.5 m
    assert out["ground_median_m"][0] == pytest.approx(2.6)
    assert out["level_m"][0] == pytest.approx(2.5)
    assert out["median_ground"][0] == 0.0  # level below the median ground: dry
    assert out["deepest_d5"][0] == pytest.approx(0.5)  # the comparison: deepest pixel, cut
    assert out["deepest_d1"][0] == pytest.approx(1.5)  # rule D-1: the foreshore pixel
    depth = np.maximum(3.1 - ground, 0.0)
    out = cb.wall_depths(depth, ground, labels, 1, shore)
    assert out["median_ground"][0] == pytest.approx(0.5)
    # the same rule without the foreshore cut, for the record's count of what the choice changes
    assert out["median_ground_no_cut"][0] == pytest.approx(3.1 - 2.2)


def test_wall_depths_of_a_band_with_no_readable_pixel_are_nan():
    labels = np.array([[1, 1, 0]])
    ground = np.array([[0.5, 0.8, 3.0]])  # the whole band is foreshore
    shore = cb.foreshore(ground, 1.29)
    out = cb.wall_depths(np.maximum(2.0 - ground, 0.0), ground, labels, 1, shore)
    assert np.isnan(out["median_ground"][0]) and np.isnan(out["deepest_d5"][0])
    assert out["deepest_d1"][0] == pytest.approx(1.5)


def test_the_table_headline_column_is_the_median_ground_rule():
    assert cb.HEADLINE_RULE == "median_ground"
    assert cb.PREFIX == "depth_m_at_"
    assert cb.PREFIX_DEEPEST == "deepest_d5_depth_m_at_"
    assert len({cb.PREFIX, cb.PREFIX_DEEPEST, cb.PREFIX_D1}) == 3


def test_the_level_at_a_building_is_the_highest_wet_band_level_so_a_courtyard_cannot_lower_it():
    # a band with street water at 6.41 m on three pixels and a courtyard filling to 4.19 m on five
    labels = np.array([[1, 1, 1, 1, 1, 1, 1, 1]])
    ground = np.array([[5.0, 5.5, 6.0, 1.8, 2.0, 2.5, 3.0, 3.5]])
    level = np.array([[6.41, 6.41, 6.41, 4.19, 4.19, 4.19, 4.19, 4.19]])
    depth = np.maximum(level - ground, 0.0)
    shore = cb.foreshore(ground, 1.29)
    out = cb.wall_depths(depth, ground, labels, 1, shore)
    assert out["level_m"][0] == pytest.approx(6.41)
    assert out["median_ground"][0] == pytest.approx(6.41 - 3.25)  # median ground of 8 pixels
    assert out["median_ground_median_level"][0] == pytest.approx(4.19 - 3.25)  # the alternative


# --- Q48: depth rises one for one from the onset, as below the lowest rung ---------------------


def test_depth_rises_one_for_one_between_the_last_dry_and_the_first_wet_rung():
    f = example()  # the default onset
    assert cb.ONSET == "one_for_one"
    w = f.wetting_levels()
    # 0.25 m at 3.0 m: water reached median ground + dry threshold at 3.0 - (0.25 - 0.05)
    assert w[1] == pytest.approx(3.0 - (0.25 - cb.DRY_M))
    assert f.depth(2.9)[1] == pytest.approx(0.25 - 0.1)
    assert f.depth(3.0)[1] == pytest.approx(0.25)  # the wet rung keeps its own value
    assert f.depth(w[1] - 1e-6)[1] == 0.0
    lin = ladder(f.depths, onset="linear")
    assert lin.wetting_levels()[1] < w[1]  # the old rule wets earlier


def test_a_steep_onset_falls_back_to_the_linear_rule_and_is_counted():
    # 0.9 m on the first wet rung, 0.5 m above a dry one: one for one would wet the dry rung
    f = ladder([[0.0, 0.9, 1.4, 1.9, 2.4]])
    w = f.wetting_levels()[0]
    assert w == pytest.approx(1.5 + 0.5 * cb.DRY_M / 0.9)  # the linear rule, never below 1.5 m
    assert f.depth(2.0)[0] == pytest.approx(0.9)
    assert f.steep_onset().tolist() == [True]
    assert example().steep_onset().tolist() == [False, False, False, False, False]
    xs = np.linspace(1.0, 4.0, 301)
    assert np.all(np.diff(f.depth(xs)[0]) >= -1e-12)
