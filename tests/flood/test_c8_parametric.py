"""C8: the optional coastal parametric cover on The Battery's annual maximum (coastal FR-11)."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from scipy import stats

from flood_lab.coastal import parametric as pm
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.coastal.sites import Transfer


def year_file(path, year, values, *, hours=None):
    """A CO-OPS hourly_height file with one value per hour from 1 January; ``None`` is missing."""
    start = np.datetime64(f"{year}-01-01T00:00")
    rows = []
    for i, v in enumerate(values):
        t = str(start + np.timedelta64(i, "h")).replace("T", " ")[:16]
        rows.append({"t": t, "v": "" if v is None else f"{v:.3f}", "s": "0.0", "f": "0,0"})
    doc = {"metadata": {"id": "8518750", "name": "The Battery"}, "data": rows}
    path.write_text(json.dumps(doc))
    return path


# --- the annual table ----------------------------------------------------------------------------


def test_annual_row_from_a_synthetic_year(tmp_path):
    values = [0.1] * 100 + [None] * 20 + [1.5] + [0.2] * 50
    row = pm.year_summary(year_file(tmp_path / "2001.json", 2001, values), 2001)
    assert row.year == 2001
    assert row.hours_in_year == 8760
    assert row.valid_hours == 151
    assert row.coverage == pytest.approx(151 / 8760, abs=1e-4)
    assert row.max_m == pytest.approx(1.5)
    assert row.max_time_gmt == "2001-01-06 00:00"
    want = (0.1 * 100 + 1.5 + 0.2 * 50) / 151
    assert row.mean_m == pytest.approx(want, abs=1e-4)
    assert row.partial


def test_a_leap_year_has_8784_hours_and_an_error_file_is_empty(tmp_path):
    row = pm.year_summary(year_file(tmp_path / "2004.json", 2004, [1.0] * 8784), 2004)
    assert row.hours_in_year == 8784
    assert row.coverage == pytest.approx(1.0)
    assert not row.partial
    (tmp_path / "1923.json").write_text(json.dumps({"error": {"message": "No data was found."}}))
    empty = pm.year_summary(tmp_path / "1923.json", 1923)
    assert empty.valid_hours == 0 and empty.max_m is None and empty.mean_m is None


def test_the_first_maximum_is_kept_on_a_tie(tmp_path):
    values = [0.0, 2.0, 1.0, 2.0]
    row = pm.year_summary(year_file(tmp_path / "1990.json", 1990, values), 1990)
    assert row.max_time_gmt == "1990-01-01 01:00"


def test_table_round_trip_through_the_csv(tmp_path):
    for year, top in ((1990, 1.2), (1991, 1.4)):
        year_file(tmp_path / f"{year}.json", year, [0.1, top, None])
    rows = pm.build_annual_table(tmp_path, range(1990, 1992))
    out = tmp_path / "annual.csv"
    pm.write_annual_csv(rows, out, header=["source: test"])
    back = pm.read_annual_csv(out)
    assert back == rows
    assert out.read_text().startswith("# source: test\n")


def test_the_committed_table_reads_and_has_the_plan_s_years():
    rows = pm.read_annual_csv()
    years = [r.year for r in rows]
    assert years[0] == 1920 and years[-1] == 2025
    assert years == list(range(1920, 2026))
    rec = pm.record_rows(rows)
    assert rec[0].year == pm.RECORD_FIRST_YEAR
    assert all(r.max_m is not None for r in rec)


def test_gaps_are_runs_of_years_without_data():
    rows = pm.read_annual_csv()
    gaps = pm.gaps(rows)
    assert all(g["years"] >= 1 for g in gaps)
    long = [g for g in gaps if g["years"] > pm.MAX_GAP_Y]
    assert long, "the committed record has a gap of more than two years before 1927"
    assert all(g["last"] < pm.RECORD_FIRST_YEAR for g in long)


# --- sea level -----------------------------------------------------------------------------------


def test_trend_and_adjustment_to_2026():
    years = np.arange(1950, 2000)
    means = -0.2 + 0.003 * (years - 1950)
    slope, intercept = pm.trend(years, means)
    assert slope == pytest.approx(0.003)
    maxima = np.full(years.shape, 1.0)
    adjusted = pm.at_sea_level(years, maxima, slope, 2026)
    assert adjusted[0] == pytest.approx(1.0 + 0.003 * 76)
    assert adjusted[-1] == pytest.approx(1.0 + 0.003 * 27)


def test_trend_from_the_table_skips_partial_years():
    rows = pm.read_annual_csv()
    rec = pm.record_rows(rows)
    used = [r for r in rec if not r.partial]
    tr = pm.sea_level_trend(rec)
    assert tr["years_used"] == len(used)
    assert tr["slope_mm_per_y"] > 0


# --- the GEV ----------------------------------------------------------------------------------


def test_gev_round_trip_on_synthetic_data():
    c, loc, scale = -0.1, 1.3, 0.2
    x = stats.genextreme.rvs(c, loc=loc, scale=scale, size=4000, random_state=7)
    fit = pm.fit_gev(x)
    assert fit.xi == pytest.approx(-fit.c)
    assert fit.loc == pytest.approx(loc, abs=0.02)
    assert fit.scale == pytest.approx(scale, abs=0.02)
    for t in (25.0, 100.0):
        z = fit.level(t)
        assert fit.return_period(z) == pytest.approx(t, rel=1e-9)
        want = stats.genextreme.ppf(1 - 1 / t, c, loc=loc, scale=scale)
        assert z == pytest.approx(want, abs=0.06)


def test_bootstrap_is_seeded():
    x = stats.genextreme.rvs(-0.1, loc=1.3, scale=0.2, size=60, random_state=3)
    a = pm.bootstrap_levels(x, (25.0, 100.0), n=40, seed=pm.SEED)
    b = pm.bootstrap_levels(x, (25.0, 100.0), n=40, seed=pm.SEED)
    assert a == b
    assert a[100.0]["p05"] <= a[100.0]["p95"]


# --- payout --------------------------------------------------------------------------------------


def test_payout_at_attachment_half_and_exhaustion():
    assert pm.payout_fraction(2.0, 2.0, 3.0) == 0.0
    assert pm.payout_fraction(1.0, 2.0, 3.0) == 0.0
    assert pm.payout_fraction(2.5, 2.0, 3.0) == pytest.approx(0.5)
    assert pm.payout_fraction(3.0, 2.0, 3.0) == 1.0
    assert pm.payout_fraction(9.0, 2.0, 3.0) == 1.0
    np.testing.assert_allclose(
        pm.payout_fraction(np.array([1.0, 2.25, 4.0]), 2.0, 3.0), [0, 0.25, 1]
    )


def test_a_step_cover_pays_in_full_at_the_attachment():
    assert pm.payout_fraction(2.0, 2.0, None) == 1.0
    assert pm.payout_fraction(1.999, 2.0, None) == 0.0
    assert pm.payout_fraction(2.0, 2.0, 1.5) == 1.0


# --- back-test -----------------------------------------------------------------------------------


def synthetic_rows():
    rows = []
    for i, year in enumerate(range(1960, 2000)):
        top = 1.0 + 0.02 * ((i * 7) % 13) + (1.5 if year == 1985 else 0.0)
        rows.append(
            pm.AnnualRow(
                year,
                8760,
                8760 if year != 1970 else 4000,
                0.0,
                top,
                f"{year}-03-01 00:00",
                -0.1 + 0.002 * i,
            )
        )
    return [
        pm.AnnualRow(**{**r.__dict__, "coverage": round(r.valid_hours / r.hours_in_year, 4)})
        for r in rows
    ]


def test_backtest_is_reproducible():
    rows = synthetic_rows()
    one = json.dumps(pm.analyse(rows, n_boot=20, first_year=1960), sort_keys=True)
    two = json.dumps(pm.analyse(rows, n_boot=20, first_year=1960), sort_keys=True)
    assert one == two


def test_backtest_lists_the_paying_years():
    rows = synthetic_rows()
    out = pm.analyse(rows, n_boot=10, first_year=1960)
    bt = out["backtest"]
    paying = [r for r in bt["years"] if r["payout_fraction_2026"] > 0]
    assert [r["year"] for r in paying] == [p["year"] for p in bt["paying_years_2026"]]
    assert 1985 in [p["year"] for p in bt["paying_years_2026"]]
    assert bt["burn_2026"] == pytest.approx(
        np.mean([r["payout_fraction_2026"] for r in bt["years"]])
    )
    assert [r["year"] for r in bt["years"] if r["partial"]] == [1970]


def test_candidates_take_their_levels_from_the_table():
    rows = pm.read_annual_csv()
    rec = pm.record_rows(rows)
    by_year = {r.year: r for r in rec}
    found = pm.candidate_levels(rec, slope_m_per_y=0.0, target_year=2026)
    assert [c["year"] for c in found] == [c["year"] for c in pm.candidates()]
    for c in found:
        assert c["annual_max_m"] == by_year[c["year"]].max_m
        assert c["annual_max_time_gmt"] == by_year[c["year"]].max_time_gmt


def test_named_storm_table_classes_only_the_five_candidates():
    table = pm.candidates()
    assert len(table) == 5
    assert {c["kind"] for c in table} == {"tropical cyclone", "extratropical"}
    assert all(c["tag"] == "P" for c in table)


# --- basis risk ----------------------------------------------------------------------------------


def curve():
    return HazardCurve(
        "synthetic",
        "test",
        "test",
        np.array([1.0, 10.0, 100.0, 1000.0]),
        np.array([1.0, 2.0, 3.0, 4.0]),
    )


def test_basis_risk_probabilities_sum_to_one():
    for trigger, loss in ((2.0, 3.0), (3.0, 2.0), (2.5, 2.5)):
        p = pm.basis_probabilities(curve(), trigger, loss)
        total = p["loss_and_no_payment"] + p["payment_and_no_loss"] + p["both"] + p["neither"]
        assert total == pytest.approx(1.0, abs=1e-12)
    p = pm.basis_probabilities(curve(), 2.0, 3.0)
    assert p["payment_and_no_loss"] == pytest.approx(0.1 - 0.01)
    assert p["loss_and_no_payment"] == pytest.approx(0.0)
    assert p["both"] == pytest.approx(0.01)


def test_expected_payout_of_a_step_is_its_exceedance():
    e = pm.expected_payout(curve(), 2.0, None)
    assert e["fraction"] == pytest.approx(0.1, rel=1e-6)
    lin = pm.expected_payout(curve(), 2.0, 3.0)
    assert 0.01 < lin["fraction"] < 0.1


def test_loss_level_is_the_lowest_wetting_level():
    a = Transfer.from_rungs("A", 2.0, [(1.5, None), (2.5, 2.5), (3.5, 3.5)])
    b = Transfer.from_rungs("B", 3.0, [(1.5, None), (2.5, None), (3.5, 3.5)])
    level, site = pm.loss_level({"A": a, "B": b})
    assert site == "A"
    assert level == pytest.approx(2.0, abs=1e-6)
    level_p, site_p = pm.loss_level({"A": a.protected(3.2), "B": b})
    assert site_p in ("A", "B") and level_p > 2.0
    assert math.isfinite(level_p)


def test_basis_counts_over_years():
    levels = np.array([1.0, 2.2, 3.1, 2.6])
    loss = levels >= 2.5
    counts = pm.basis_counts(levels, 2.0, 3.0, loss)
    assert counts == {
        "loss_and_no_payment": 0,
        "payment_and_no_loss": 1,
        "both": 2,
        "neither": 1,
        "years": 4,
    }


# --- revision of 1 Dec 2026: two covers, each judged in one frame ---------------------------------


def test_expected_value_of_one_above_a_level_is_its_exceedance():
    e = pm.expected_value(curve(), lambda z: np.where(np.asarray(z) >= 2.0, 1.0, 0.0), 2.0, 1000.0)
    assert e == pytest.approx(0.1, rel=1e-3)


def test_expected_value_holds_years_beyond_the_cap_at_the_cap():
    # f = level - 3 above 3 m: inside the cap the integral, beyond it 1/1000 x f(level(1000))
    e = pm.expected_value(curve(), lambda z: np.maximum(np.asarray(z) - 3.0, 0.0), 3.0, 1000.0)
    tail = 1.0 / 1000.0 * 1.0
    assert tail < e < 0.01


def test_expected_value_works_on_a_gev_fit():
    fit = pm.GevFit(-0.1, 1.3, 0.2, 99)
    e = pm.expected_value(fit, lambda z: np.ones_like(np.asarray(z, float)), fit.level(25.0), 1e6)
    assert e == pytest.approx(1 / 25.0, rel=1e-3)


def test_backtest_cover_lists_paying_years_for_any_trigger():
    rows = [
        {
            "year": 2000,
            "max_m": 1.0,
            "max_time_gmt": "2000-01-01 00:00",
            "index_2026_m": 1.1,
            "partial": False,
        },
        {
            "year": 2001,
            "max_m": 2.4,
            "max_time_gmt": "2001-10-01 00:00",
            "index_2026_m": 2.5,
            "partial": True,
        },
        {
            "year": 2002,
            "max_m": 3.0,
            "max_time_gmt": "2002-12-01 00:00",
            "index_2026_m": 3.1,
            "partial": False,
        },
    ]
    bt = pm.backtest_cover(rows, 2.0, 3.0)
    assert [p["year"] for p in bt["paying_years_2026"]] == [2001, 2002]
    assert [p["year"] for p in bt["paying_years_as_recorded"]] == [2001, 2002]
    assert bt["burn_2026"] == pytest.approx((0.5 + 1.0) / 3)
    assert bt["burn_as_recorded"] == pytest.approx((0.4 + 1.0) / 3)


def test_named_storm_condition_removes_only_classed_extratropical_years():
    paying = [
        {"year": 1953, "time_gmt": "1953-11-07 12:00", "payout_fraction": 0.2},
        {"year": 1992, "time_gmt": "1992-12-11 14:00", "payout_fraction": 0.1},
        {"year": 2012, "time_gmt": "2012-10-30 01:00", "payout_fraction": 1.0},
    ]
    out = pm.named_storm_effect(paying, 10)
    kinds = {y["year"]: y["kind"] for y in out["years"]}
    assert kinds == {1953: "unknown (not classed)", 1992: "extratropical", 2012: "tropical cyclone"}
    assert out["removed_years"] == [1992]
    assert out["unknown_years"] == [1953]
    assert out["burn_without_condition"] == pytest.approx(0.13)
    assert out["burn_with_condition"] == pytest.approx(0.12)
