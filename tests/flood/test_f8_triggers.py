"""F8: planted floods, the payout structure, return-period levels, fusion and scoring (offline)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from flood_lab import paths
from flood_lab.triggers import fuse, rain
from flood_lab.triggers import indices as ix
from flood_lab.triggers import pricing as pr
from flood_lab.triggers import score as sc

# --- planted floods (plan F8 step 3) -------------------------------------------------------------


def _area(h=80, w=100):
    read = np.ones((h, w), bool)
    read[:, :10] = False  # a strip the model does not read
    return read


def test_rectangle_returns_its_area_and_share():
    read = _area()
    depth = np.zeros(read.shape)
    depth[20:40, 30:60] = 0.2  # 20 x 30 cells
    n_read = int(read.sum())
    assert ix.share_flooded(depth, read) == pytest.approx(600 / n_read)
    assert ix.largest_connected_m2(depth, read) == pytest.approx(600 * 25.0)


def test_rectangle_partly_outside_the_read_cells_counts_only_read_cells():
    read = _area()
    depth = np.zeros(read.shape)
    depth[0:10, 0:20] = 0.5  # 10 rows over columns 0-19; columns 0-9 are not read
    assert ix.share_flooded(depth, read) == pytest.approx(100 / read.sum())
    assert ix.largest_connected_m2(depth, read) == pytest.approx(100 * 25.0)


def test_largest_of_two_rectangles_and_diagonal_contact_does_not_join():
    read = _area()
    depth = np.zeros(read.shape)
    depth[10:20, 20:30] = 0.3  # 100 cells
    depth[50:70, 50:60] = 0.3  # 200 cells
    depth[20, 30] = 0.3  # touches the first only at a corner
    assert ix.largest_connected_m2(depth, read) == pytest.approx(200 * 25.0)
    assert ix.share_flooded(depth, read) == pytest.approx(301 / read.sum())


def test_depth_just_under_and_at_the_index_depth():
    read = _area()
    depth = np.zeros(read.shape)
    depth[30:31, 40:45] = ix.DEPTH_M - 1e-6
    assert ix.share_flooded(depth, read) == 0.0
    depth[30:31, 40:45] = ix.DEPTH_M
    assert ix.share_flooded(depth, read) == pytest.approx(5 / read.sum())


def test_nan_depth_is_never_flooded():
    read = _area()
    depth = np.full(read.shape, np.nan)
    assert ix.share_flooded(depth, read) == 0.0
    assert ix.largest_connected_m2(depth, read) == 0.0


def test_sensor_share_and_sensor_cells():
    read = np.ones((10, 10), bool)
    read[5, 5] = False
    # cell (2, 3) centre at x = 3*5+2.5, y = 50 - (2*5+2.5)
    xy = np.array([[17.5, 37.5], [27.5, 22.5], [500.0, 500.0]])
    got = ix.sensor_cells(xy, read, west=0.0, north=50.0, cell=5.0)
    assert got[0] == 2 * 10 + 3
    assert got[1] >= 0 and got[1] != 5 * 10 + 5  # the unread cell gives its nearest read one
    assert got[2] == -1
    assert ix.sensor_share(np.array([0.0, 0.2, 0.11, np.nan])) == pytest.approx(2 / 3)
    assert math.isnan(ix.sensor_share(np.array([])))


def test_peak_hour_of_the_weighted_mean():
    idx = np.array([[0, 1, 2, 3]] * 4)
    w = np.full((4, 4), 0.25)
    area = np.array([True, True, False, False]).reshape(2, 2)
    pw = ix.area_pixel_weights(idx, w, area, 4)
    assert pw.sum() == pytest.approx(1.0)
    hours = np.array([[4.0, 4.0, 4.0, 4.0], [10.0, 0.0, 10.0, 0.0]])
    assert ix.peak_hour_mm(hours, pw) == pytest.approx(5.0)


# --- payout structure: just under and just over the trigger flips the payout --------------------


def test_payout_flips_at_the_attachment_point():
    t = pr.Trigger(
        attachment=0.01,
        exhaustion=0.05,
        attachment_rule="10-year level",
        level_attach=0.01,
        level_100y=0.05,
    )
    under, at, over = np.nextafter(0.01, 0), 0.01, np.nextafter(0.01, 1)
    pay = pr.payout(np.array([under, at, over]), t, limit=100.0)
    assert pay[0] == 0.0
    assert pay[1] == pytest.approx(100.0 * pr.MIN_SHARE)
    assert pay[2] > 0.0


def test_payout_is_linear_to_the_limit_and_flat_above():
    t = pr.Trigger(1.0, 3.0, "10-year level", 1.0, 3.0)
    pay = pr.payout(np.array([2.0, 3.0, 10.0]), t, limit=10.0)
    assert pay[0] == pytest.approx(10.0 * (pr.MIN_SHARE + (1 - pr.MIN_SHARE) * 0.5))
    assert pay[1] == pytest.approx(10.0)
    assert pay[2] == pytest.approx(10.0)


def test_binary_payout_when_exhaustion_equals_attachment():
    t = pr.Trigger(2.0, 2.0, "10-year level", 2.0, 2.0)
    assert pr.payout(np.array([1.9, 2.0]), t, 5.0).tolist() == [0.0, 5.0]


# --- return-period levels ------------------------------------------------------------------------


def test_level_follows_the_weights():
    v = np.array([5.0, 4.0, 3.0, 2.0, 1.0])
    w = np.array([1.0, 1.0, 1.0, 1.0, 6.0])  # M = 10
    assert pr.level(v, w, 10) == 5.0
    assert pr.level(v, w, 5) == 4.0
    assert pr.level(v, w, 2.5) == 2.0  # M / T = 4 years reached at the fourth
    assert pr.exceedance(v, w, 4.0) == pytest.approx(0.2)


def test_trigger_at_zero_moves_to_the_smallest_positive_value():
    v = np.array([0.5, 0.0, 0.0, 0.0])
    w = np.array([0.5, 3.0, 3.0, 3.5])  # 5% of years positive
    t = pr.trigger(v, w, attach_t=10)
    assert t.level_attach == 0.0
    assert t.attachment == 0.5
    assert "smallest positive" in t.attachment_rule


def test_money_metrics_by_hand():
    pay = np.array([10.0, 0.0, 5.0, 0.0])
    loss = np.array([20.0, 8.0, 1.0, 0.0])
    w = np.array([1.0, 1.0, 1.0, 1.0])
    m = pr.money_metrics(pay, loss, w, loss_level=8.0)
    assert m["p_pay"] == 0.5
    assert m["pure_premium"] == pytest.approx(15 / 4)
    assert m["positive_basis_risk"] == pytest.approx(0.25)  # year 3: paid, loss below the level
    assert m["negative_basis_risk"] == pytest.approx(0.25)  # year 2: loss year, unpaid
    assert m["false_negative_rate"] == pytest.approx(0.5)
    assert m["false_positive_rate"] == pytest.approx(0.5)
    assert m["coverage_ratio"] == pytest.approx((10 / 4) / (29 / 4))
    assert m["expected_overpayment"] == pytest.approx(4 / 4)
    assert m["expected_shortfall"] == pytest.approx((10 + 8) / 4)


def test_resamples_keep_each_stratum_total():
    w = np.array([1.0, 1.0, 14.0, 14.0, 2.0])
    s = np.array(["T1", "T1", "T3", "T3", "T2"])
    for idx, ww in pr.resamples(w, s, n=20, seed=3):
        for k in ("T1", "T2", "T3"):
            assert ww[s[idx] == k].sum() == pytest.approx(w[s == k].sum())


# --- fusion -------------------------------------------------------------------------------------


def test_dawid_skene_recovers_known_rates():
    rng = np.random.default_rng(7)
    n = 4000
    z = rng.random(n) < 0.2
    se = np.array([0.9, 0.7, 0.6, 0.8])
    sp = np.array([0.95, 0.85, 0.9, 0.7])
    x = np.where(z[:, None], rng.random((n, 4)) < se, rng.random((n, 4)) >= sp).astype(float)
    x[rng.random((n, 4)) < 0.1] = np.nan  # missing at random
    f = fuse.fit(x)
    assert f.prior == pytest.approx(0.2, abs=0.03)
    assert np.allclose(f.se, se, atol=0.05)
    assert np.allclose(f.sp, sp, atol=0.05)


def test_missing_reports_do_not_move_the_posterior():
    se = np.array([0.9, 0.8])
    sp = np.array([0.9, 0.9])
    a = fuse.posterior(np.array([[1.0, np.nan]]), 0.3, se, sp)
    b = fuse.posterior(np.array([[1.0, np.nan]]), 0.3, se, sp)
    assert a == pytest.approx(b)
    prior_only = fuse.posterior(np.array([[np.nan, np.nan]]), 0.3, se, sp)
    assert prior_only[0] == pytest.approx(0.3)


def test_vote_two_of_n():
    x = np.array([[1, 1, 0], [1, np.nan, 0], [np.nan, np.nan, np.nan]], float)
    assert fuse.vote(x).tolist() == [True, False, False]


# --- scoring ------------------------------------------------------------------------------------


def test_precision_recall_and_average_precision():
    v = np.array([0.9, 0.8, 0.7, 0.1, 0.0])
    flood = np.array([True, False, True, False, False])
    p, r = sc.precision_recall(v >= 0.7, flood)
    assert (p, r) == (pytest.approx(2 / 3), 1.0)
    # descending: hit at 1 (P=1, R=.5), miss, hit at 3 (P=2/3, R=1)
    assert sc.average_precision(v, flood) == pytest.approx(0.5 * 1 + 0.5 * 2 / 3)
    s = sc.score(v, 0.7, flood, n=50)
    assert s["table"] == {
        "paid_flood": 2,
        "paid_no_flood": 1,
        "unpaid_flood": 0,
        "unpaid_no_flood": 2,
    }
    assert s["days"] == 5


def test_score_skips_days_where_the_index_is_undefined():
    v = np.array([1.0, np.nan, 0.0])
    s = sc.score(v, 0.5, np.array([True, True, False]), n=10)
    assert s["days"] == 2 and s["flood_days"] == 1


# --- clocks -------------------------------------------------------------------------------------


def test_ny_day_of_an_hour_ending_stamp():
    # 04:00 UTC on 30 Sep 2023 ends the hour 23:00-24:00 EDT on 29 Sep
    got = rain.ny_day(["2023-09-30T04:00", "2023-09-30T05:00", "2024-01-01T05:00"])
    assert got.tolist() == ["2023-09-29", "2023-09-30", "2023-12-31"]


# --- on the cache, when present ------------------------------------------------------------------


def test_emulator_depth_rule_equals_the_solver_per_run_depth():
    root = paths.CACHE
    targets = root / "f9" / "dataset" / "targets.npz"
    per_run = root / "f4" / "frequency_cover" / "per_run"
    if not targets.exists() or not per_run.exists():
        pytest.skip("F9 dataset or F4 per-run files not in the cache")
    from flood_lab.triggers import years as yr

    geo = yr.Geometry(root)
    with np.load(targets) as z:
        k = int(np.flatnonzero(z["ranks"] == 2)[0])
        h = z["h"][k].astype("float64")
    d_emu = yr.emulated_depth_from_h(geo, h)
    d_sol = yr.solver_depth(root, "cat_r0002")
    on = geo.read & np.isfinite(d_sol)
    # the target is stored as float16: agree to its precision
    assert np.nanmax(np.abs(d_emu[on] - d_sol[on])) < 0.01
    assert ix.share_flooded(d_emu, geo.read) == pytest.approx(
        ix.share_flooded(d_sol, geo.read), abs=2e-4
    )


def test_committed_year_tables_hold_the_weights():
    p = paths.SITE / "data" / "f8" / "years_solver.csv"
    if not p.exists():
        pytest.skip("F8 data not built")
    df = pd.read_csv(p)
    assert len(df) == 150
    assert df["weight_years"].sum() == pytest.approx(1000.0)
    assert set(ix.INDICES) <= set(df.columns)


# --- the emulator on real days: the 3-hour window -------------------------------------------------


def test_emulated_day_window_is_the_wettest_three_hours_of_the_new_york_day():
    pytest.importorskip("torch")
    from flood_lab.triggers import emulated_days as ed

    stamps = pd.date_range("2023-09-29T05:00", periods=24, freq="h")  # hour ends, UTC
    rain_mm = np.zeros((24, 2))
    rain_mm[10:13] = [[5.0, 5.0], [20.0, 20.0], [5.0, 5.0]]  # 15-17 UTC
    rain_mm[2, :] = 25.0  # one wet hour alone: a smaller 3-hour total (25 < 30)
    hourly = pd.DataFrame(rain_mm, index=stamps)
    got = ed.window(hourly, "2023-09-29", np.array([0.5, 0.5]))
    assert list(got) == list(stamps[10:13])


# --- the fitted cover (comparison) ---------------------------------------------------------------


def test_expectile_fit_recovers_a_line_and_its_asymmetry():
    rng = np.random.default_rng(3)
    x = np.linspace(0, 10, 400)
    y = 2.0 + 3.0 * x + rng.normal(0, 1.0, x.size)
    w = np.ones_like(x)
    b0, b1 = pr.expectile_fit(x, y, w, 0.5)
    assert b0 == pytest.approx(2.0, abs=0.3) and b1 == pytest.approx(3.0, abs=0.05)
    hi0, hi1 = pr.expectile_fit(x, y, w, 0.9)
    assert hi1 == pytest.approx(3.0, abs=0.1)
    assert hi0 > b0 + 0.5  # a higher expectile sits above the mean
    # at 0.9 most points lie below the line
    assert (y < hi0 + hi1 * x).mean() > 0.7


def test_expectile_fit_with_one_index_value_is_the_constant_expectile():
    x = np.ones(5)
    y = np.array([1.0, 2.0, 3.0, 4.0, 10.0])
    b0, b1 = pr.expectile_fit(x, y, np.ones(5), 0.5)
    assert b1 == 0.0 and b0 == pytest.approx(y.mean())


def test_fitted_payout_is_zero_below_the_trigger_and_capped():
    pay = pr.fitted_payout(np.array([0.5, 1.0, 100.0]), 1.0, (1.0, 2.0), limit=50.0)
    assert pay.tolist() == [0.0, 3.0, 50.0]


def test_two_folds_split_each_stratum_in_half():
    strata = np.array(["T1"] * 10 + ["T2"] * 7)
    fold = pr.two_folds(strata, seed=1)
    assert fold[:10].sum() == 5 and fold[10:].sum() == 4
    assert (pr.two_folds(strata, seed=1) == fold).all()


def test_underpayment_and_correlation_in_money_metrics():
    pay = np.array([0.0, 5.0, 10.0, 0.0])
    loss = np.array([0.0, 8.0, 9.0, 4.0])
    m = pr.money_metrics(pay, loss, np.ones(4), loss_level=4.0)
    assert m["p_underpayment"] == pytest.approx(0.5)  # years 2 and 4
    assert m["p_underpayment_in_loss_years"] == pytest.approx(2 / 3)
    assert -1.0 <= m["correlation_payout_loss"] <= 1.0
