"""C10: coastal damage curves and the coastal year-loss table for buildings."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from flood_lab.coastal import buildings as cb
from flood_lab.coastal import buildings_loss as bl
from flood_lab.coastal import loss
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.risk import building_depth
from flood_lab.risk import metrics as mx

PEAKS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
#: a Hazus-like curve above first floor: -4 ft (basement) to 24 ft, metres and ratios
FT = 0.3048
CURVE = [
    [d * FT, r]
    for d, r in zip(range(-4, 25), np.r_[np.full(4, 0.08), np.linspace(0.1, 0.8, 25)], strict=True)
]
FLAT_START = [
    [d * FT, r]
    for d, r in zip(range(-4, 25), np.r_[np.zeros(4), np.linspace(0.0, 0.6, 25)], strict=True)
]
POINTS = {"c1": CURVE, "c2": FLAT_START}


def hazard() -> HazardCurve:
    return HazardCurve(
        "synthetic",
        "test",
        "test",
        np.array([1.0, 10.0, 100.0, 1000.0]),
        np.array([1.2, 2.2, 3.1, 4.3]),
    )


def ladder() -> cb.BuildingLadder:
    depths = np.array(
        [
            [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],  # dry
            [0.0, 0.0, 0.03, 0.25, 0.75, 1.30],  # first wet between 2.5 and 3.0 m
            [0.2, 0.7, 1.2, 1.7, 2.2, 2.7],  # wet at the lowest rung
            [0.0, 0.0, 0.0, 0.0, 0.10, 0.60],  # first wet near 3.5 m
        ]
    )
    return cb.BuildingLadder.from_rungs(PEAKS, depths, ["B-0", "B-1", "B-2", "B-3"])


def buildings() -> bl.Buildings:
    return bl.Buildings.of(
        ladder(),
        ffh_m=np.array([0.3, 0.6, 1.0, 0.2]),
        basement=np.array(["N", "Y", "N", "Y"], dtype=object),
        curve_ids=["c1", "c1", "c2", "c2"],
        value=np.array([1e6, 2e6, 3e6, 4e6]),
    )


# --- curves --------------------------------------------------------------------------------------


def test_coastal_assignment_uses_the_coastal_row_where_there_is_one_and_the_rain_curve_else():
    lut = pd.DataFrame(
        {"Occupancy": ["RES1", "RES1"], "SpecificOccupId": ["R11N", "R12N"], "DDF_ID": [658, 107]}
    )
    frame = pd.DataFrame(
        {
            "occupancy": ["RES1", "RES1", "COM1", "RES1", ""],
            "storeys": [1.0, 2.0, 2.0, 5.0, 1.0],
            "basement": ["N", "N", "N", "Y", "N"],
            "curve_id": ["hazus_struct_129", "hazus_struct_107", "hazus_struct_217", "x", ""],
        }
    )
    ids, table = bl.coastal_assignment(frame, lut)
    assert ids == ["hazus_struct_658", "hazus_struct_107", "hazus_struct_217", "x", ""]
    assert table == ["coastal A", "coastal A", "riverine", "riverine", "riverine"]


def test_ground_points_reproduce_the_rain_rules_bd1_to_bd5():
    rng = np.random.default_rng(3)
    depth = np.r_[0.0, 0.049, 0.05, rng.uniform(0, 6, 400)]
    for cid, ffh, flag in (("c1", 0.6, "Y"), ("c1", 0.6, "N"), ("c2", 1.4, "N"), ("c1", -0.2, "Y")):
        pts = np.asarray(bl.ground_points(POINTS[cid], ffh, flag, cb.DRY_M))
        assert np.all(np.diff(pts[:, 0]) > 0)
        got = np.interp(depth, pts[:, 0], pts[:, 1])
        p = np.asarray(POINTS[cid])
        d = np.where(depth < cb.DRY_M, 0.0, depth)
        at, case = building_depth.curve_depth(
            d, np.full(d.size, ffh), np.full(d.size, flag, dtype=object), p[0, 0], p[-1, 0]
        )
        want = np.where(case == building_depth.Case.READ, np.interp(at, p[:, 0], p[:, 1]), 0.0)
        near_step = np.abs(depth - (ffh + p[0, 0])) < 1e-5
        assert np.allclose(got[~near_step], want[~near_step], atol=1e-9)


# --- draws and levels ----------------------------------------------------------------------------


def test_the_draws_are_c6s():
    u, perm = bl.draws()
    u6, perm6 = loss.draws(bl.YEARS, loss.SEED)
    assert np.array_equal(u, u6) and np.array_equal(perm, perm6)


def test_drawn_return_levels_reproduce_the_hazard_curve():
    cv = hazard()
    u, _ = bl.draws()
    lv = bl.year_levels(cv, u)
    for t in (10, 50, 100, 500):
        assert bl.empirical_level(lv["level"], t) == pytest.approx(cv.level(t), abs=0.02)
    w = np.full(u.size, 1.0 / u.size)  # the tools' 1-in-T lies at or above it
    assert mx.tools_level(lv["level"], w, 100) >= bl.empirical_level(lv["level"], 100) - 1e-9


def test_levels_beyond_the_curve_are_held_at_its_end_and_counted():
    cv = HazardCurve("short", "t", "t", np.array([2.0, 10.0, 100.0]), np.array([1.0, 2.0, 3.0]))
    u = np.array([0.1, 0.5, 0.995, 0.999])
    lv = bl.year_levels(cv, u)
    assert lv["level"][2] == pytest.approx(3.0) and lv["level"][3] == pytest.approx(3.0)
    assert lv["beyond_end"].tolist() == [False, False, True, True]
    assert lv["below_start"].tolist() == [True, False, False, False]
    assert lv["level"][0] == pytest.approx(1.0)


# --- losses --------------------------------------------------------------------------------------


def test_a_buildings_loss_does_not_fall_as_the_level_rises():
    b = buildings()
    levels = np.linspace(0.5, 5.0, 451)
    loss_ = b.losses(levels, POINTS)
    assert loss_.shape == (4, levels.size)
    assert np.all(np.diff(loss_, axis=1) >= -1e-9)


def test_loss_is_zero_below_the_wetting_level():
    b = buildings()
    wl = b.ladder.wetting_levels()
    levels = np.linspace(0.5, 5.0, 451)
    loss_ = b.losses(levels, POINTS)
    for j in range(4):
        below = levels < (wl[j] if np.isfinite(wl[j]) else np.inf)
        assert np.all(loss_[j, below] == 0.0)
    assert np.all(loss_[0] == 0.0)
    assert loss_[1, -1] > 0


def test_the_table_is_reproducible():
    b = buildings()
    cv = hazard()
    t1 = bl.year_table(b, cv, POINTS)
    t2 = bl.year_table(b, cv, POINTS)
    assert np.array_equal(t1["loss"], t2["loss"])
    assert np.array_equal(t1["levels"]["level"], t2["levels"]["level"])


def test_eal_of_the_table_equals_crc_integration_within_sampling_tolerance():
    b = buildings()
    cv = hazard()
    table = bl.year_table(b, cv, POINTS)
    crc = bl.crc_eal(b, cv, POINTS, cap_y=1000.0)
    simulated = table["loss"].mean(axis=1)
    # four synthetic buildings: the 1,000-year table's own sampling error is the tolerance
    se = loss.stratified_se(table["loss"].sum(axis=0))
    assert abs(crc["eal"].sum() - simulated.sum()) <= 3 * se
    assert crc["eal"][0] == 0.0
    # and CRC's integration equals a fine stratified sample of the same losses
    u = (np.arange(100_000) + 0.5) / 100_000
    fine = b.losses(bl.year_levels(cv, u)["level"], POINTS).mean(axis=1)
    assert crc["eal"].sum() == pytest.approx(fine.sum(), rel=1e-3)


def test_transfer_adapter_is_the_ladders_depth():
    f = ladder()
    xs = np.linspace(0.5, 5.0, 181)
    want = f.depth(xs)
    for j in range(len(f.ids)):
        tr = bl.BuildingTransfer.of(f, j)
        assert np.allclose([tr.depth(float(x)) for x in xs], want[j], atol=1e-12)


def test_salt_water_divides_ratios_and_caps_at_one():
    r = np.array([0.0, 0.1, 0.5, 0.9])
    assert np.allclose(bl.salt(r, 0.31), [0.0, 0.1 / 0.31, 1.0, 1.0])
    assert np.allclose(bl.salt(r, 0.8), [0.0, 0.125, 0.625, 1.0])


# --- decision D6: "central, gauge below 10 years" ---------------------------------------------


def test_gauge_joined_takes_the_gauge_below_ten_years_and_the_central_curve_from_ten_up():
    central = HazardCurve(
        "c", "chs", "v", np.array([1.0, 2.0, 10.0, 100.0]), np.array([1.4, 1.7, 2.3, 3.4]), 0.1
    )
    t = [1.01, 2.0, 8.0, 9.5]
    z = [1.19, 1.43, 1.72, 2.4]  # the last is above the central 10-year level: dropped
    cv, used = bl.gauge_joined(central, t, z)
    assert cv.return_period_y.tolist() == [1.01, 2.0, 8.0, 10.0, 100.0]
    assert cv.level(1.01) == pytest.approx(1.29) and cv.level(8.0) == pytest.approx(1.82)
    assert cv.level(10.0) == pytest.approx(central.level(10.0))
    assert cv.level(100.0) == pytest.approx(central.level(100.0))
    assert np.all(np.diff(cv.level_m) > 0)
    assert used["dropped_return_period_y"] == [9.5] and used["join_y"] == 10.0


def test_the_fourth_source_leaves_the_bands_three_unchanged_and_matches_the_low_source_below_ten():
    from flood_lab.coastal.hazard import hazard_band

    band = hazard_band()
    curves, used = bl.building_curves(band)
    assert list(curves)[:3] == ["low", "central", "high"]
    assert all(curves[k] is band.curves[k] for k in ("low", "central", "high"))
    g = curves[bl.GAUGE_SOURCE]
    for t in used["return_period_y"]:  # the same series, shifted the same way, as the low source
        assert g.level(t) == pytest.approx(band.low.level(t), abs=1e-9)
    for t in (10, 50, 100, 500, 1000):
        assert g.level(t) == pytest.approx(band.central.level(t), abs=1e-9)
    fs = bl.foreshore_level(band)
    assert fs["return_period_y"] == pytest.approx(1.01)
    assert fs["level_m"] == pytest.approx(band.low.level(1.01), abs=1e-9)


def test_years_wet_counts_years_with_water_at_the_walls():
    d = np.array([[0.0, 0.1, 0.2], [0.0, 0.0, 0.0], [0.3, np.nan, 0.4]])
    assert bl.years_wet(d).tolist() == [2, 0, 2]


# --- the largest contributors, read from the data (owner's request, 1 Dec 2026) ------------------


def _review_row(**kw):
    row = {
        "LocNumber": "B-1",
        "occupancy": "RES5",
        "occupancy_source": "NSI occtype",
        "pluto_bldgclass": "D4",
        "pluto_landuse": "03",
        "pluto_address": "1 MAIN STREET",
        "pluto_yearbuilt": 1960,
        "pluto_numbldgs": 1,
        "lot_footprints": 1,
        "storeys": 6.0,
        "storeys_source": "NSI num_story",
        "value_source": "NSI val_struct (asset table)",
        "value_substitute": False,
        "footprint_share_on_water_cells": 0.0,
        "band_share_on_water_cells": 0.0,
        "distance_to_water_m": 80.0,
        "band_ground_median_m": 3.0,
    }
    row.update(kw)
    return row


def test_an_ordinary_building_on_land_carries_no_flag():
    from flood_lab.coastal import building_review as br

    assert br.flags(_review_row(), two_year_level_m=1.54) == []
    line = br.reading(_review_row())
    assert "RES5" in line and "D4" in line and "1 MAIN STREET" in line


def test_flags_name_piers_shared_lots_water_and_derived_values():
    from flood_lab.coastal import building_review as br

    got = br.flags(
        _review_row(
            pluto_bldgclass="T2",
            pluto_landuse="07",
            lot_footprints=95,
            storeys=21.0,
            storeys_source="roof height 263 ft / 12.62 ft per storey (A-7)",
            value_substitute=True,
            value_source="Hazus 7 Inventory TM Table 6-2 IND2 cost/ft2 x footprint x 21 storeys",
            footprint_share_on_water_cells=0.3,
            band_share_on_water_cells=0.6,
            distance_to_water_m=0.0,
            band_ground_median_m=1.5,
        ),
        two_year_level_m=1.54,
    )
    text = " | ".join(got)
    for word in (
        "pier",
        "95 footprints",
        "roof height",
        "cost per area",
        "over water cells",
        "band",
        "touches",
        "2-year",
    ):
        assert word in text, word


def test_transfer_adapter_follows_either_onset_rule():
    base = ladder()
    for onset in ("one_for_one", "linear"):
        f = cb.BuildingLadder.from_rungs(base.peaks, base.depths, base.ids, onset=onset)
        xs = np.linspace(0.5, 5.0, 181)
        want = f.depth(xs)
        for j in range(len(f.ids)):
            tr = bl.BuildingTransfer.of(f, j)
            assert np.allclose([tr.depth(float(x)) for x in xs], want[j], atol=1e-12)
            if np.isfinite(f.wetting_levels()[j]):
                assert tr.wetting_level() == pytest.approx(f.wetting_levels()[j])


# --- decisions D8 to D10 (owner, 1 Dec 2026) ----------------------------------------------------


def test_the_year_table_writes_levels_at_full_precision():
    from flood_lab.checks import c10_buildings_loss as c10

    z = np.array([2.123456789012345, 1.0 / 3.0, 3.000000123456789])
    frame = pd.DataFrame({"year": [1, 2, 3], "level_m": z, "loss_usd": z * 1e6})
    import io

    back = pd.read_csv(io.StringIO(c10._csv(frame, exact=("level_m",))))
    assert back["level_m"].to_numpy(float).tolist() == z.tolist()
    # other float columns keep six significant figures
    assert back["loss_usd"].iloc[0] == pytest.approx(2123460.0, abs=0.0)


def test_the_gauge_record_curve_is_c8s_gev_over_the_gauge_sources_range():
    from flood_lab.coastal import parametric as pm
    from flood_lab.coastal.hazard import hazard_band

    band = hazard_band()
    curves, used = bl.building_curves(band)
    assert list(curves)[:4] == ["low", "central", "high", bl.GAUGE_SOURCE]
    assert all(curves[k] is band.curves[k] for k in ("low", "central", "high"))
    g = curves[bl.RECORD_SOURCE]
    assert g.return_period_y[0] == used["return_period_y"][0] == 1.01
    assert g.return_period_y[-1] == band.central.return_period_y[-1]
    assert g.sea_level_shift_m == 0.0
    rec = pm.record_rows(pm.read_annual_csv())
    tr = pm.sea_level_trend(rec)
    x = pm.at_sea_level([r.year for r in rec], [r.max_m for r in rec], tr["slope_m_per_y"])
    fit = pm.fit_gev(x)
    t = np.geomspace(1.01, 1000.0, 337)
    assert np.max(np.abs(g.level(t) - fit.level(t))) < 1e-4
    assert "gauge record alone" in g.name and f"{rec[0].year} to {rec[-1].year}" in g.name
    assert used["record"]["years_fitted"] == len(rec)


def test_the_range_sentence_names_both_ends_from_the_numbers():
    from flood_lab.checks import c10_buildings_loss as c10

    eal = {
        bl.RECORD_SOURCE: 2.0e6,
        bl.GAUGE_SOURCE: 9.0e6,
        "central": 12.0e6,
        "low": 1.0,
        "high": 9e9,
    }
    s = c10.range_sentence(eal, "coastal")
    assert "2.00 million" in s and "12.00 million" in s
    assert s.index(c10.LABELS[bl.RECORD_SOURCE]) < s.index(c10.LABELS["central"])
    assert "9.00 million" in s  # the reading between the ends is named too
    eal2 = {**eal, bl.RECORD_SOURCE: 20.0e6}
    s2 = c10.range_sentence(eal2, "coastal")
    assert s2.index(c10.LABELS[bl.GAUGE_SOURCE]) < s2.index(c10.LABELS[bl.RECORD_SOURCE])
