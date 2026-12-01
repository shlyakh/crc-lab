"""C11: rain plus coastal for buildings (year by year), figures by the rain study's functions."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import buildings_combined as bc
from flood_lab.risk import metrics as mx


def rain_runs():
    """Five rain runs with whole-year weights summing to 1,000 years (the levels need 500)."""
    ids = ["r1", "r2", "r3", "r4", "r5"]
    weights = np.array([1.0, 9.0, 40.0, 150.0, 800.0])
    values = np.array([9e6, 4e6, 1e6, 2e5, 0.0])
    return ids, weights, values


def coastal_years(n=1000, seed=3):
    rng = np.random.default_rng(seed)
    v = np.where(rng.random(n) < 0.3, rng.gamma(2.0, 3e6, n), 0.0)
    return v


def paired_rain(ids, weights, values, seed=5):
    years = [i for i, w in zip(ids, weights, strict=True) for _ in range(int(w))]
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(years))
    used = [years[k] for k in order]
    by = dict(zip(ids, values, strict=True))
    return used, np.array([by[i] for i in used])


def test_combined_expected_annual_loss_is_the_sum_of_the_parts():
    ids, w, v = rain_runs()
    _, rain = paired_rain(ids, w, v)
    out = bc.combined_figures(rain, coastal_years())
    eal = {k: out[k]["eal"] for k in bc.HAZARDS}
    assert eal["combined"] == pytest.approx(eal["rain"] + eal["coastal"], rel=1e-12)
    assert bc.sum_rule_gap(out) <= 1e-12


def test_combined_var_is_not_below_either_parts_var_at_the_same_level():
    ids, w, v = rain_runs()
    _, rain = paired_rain(ids, w, v)
    out = bc.combined_figures(rain, coastal_years())
    for t in mx.RETURN_PERIODS:
        c = out["combined"]["levels"][str(t)]["var_crc"]
        assert c >= out["rain"]["levels"][str(t)]["var_crc"]
        assert c >= out["coastal"]["levels"][str(t)]["var_crc"]
    assert bc.var_below_part(out) == 0


def test_rain_figures_on_the_expanded_years_equal_the_rain_studys_weighted_runs():
    ids, w, v = rain_runs()
    used, rain = paired_rain(ids, w, v)
    weighted = mx.figures(bc.annual(v, "rain runs", weights=w / w.sum(), ids=ids))
    expanded = bc.combined_figures(rain, coastal_years())["rain"]
    assert bc.figure_difference(weighted, expanded) == pytest.approx(0.0, abs=1e-6)


def test_pairing_uses_every_rain_year_once():
    ids, w, _ = rain_runs()
    used, _ = paired_rain(ids, w, np.zeros(5))
    assert bc.pairing_faults(used, ids, w) == 0
    broken = list(used)
    broken[broken.index("r1")] = "r5"
    assert bc.pairing_faults(broken, ids, w) == 2


def test_figure_difference_sees_a_changed_figure():
    ids, w, v = rain_runs()
    a = mx.figures(bc.annual(v, "a", weights=w / w.sum(), ids=ids))
    b = mx.figures(bc.annual(v * 1.01, "b", weights=w / w.sum(), ids=ids))
    assert bc.figure_difference(a, b) > 0


def test_shares_by_group_add_to_one_and_name_every_group():
    eal = np.array([5.0, 3.0, 2.0, 0.0])
    groups = np.array(["RES", "COM", "RES", "IND"], dtype=object)
    out = bc.shares_by(eal, groups)
    assert set(out) == {"RES", "COM", "IND"}
    assert sum(g["share"] for g in out.values()) == pytest.approx(1.0)
    assert out["RES"]["eal_usd"] == pytest.approx(7.0)
    assert out["RES"]["buildings"] == 2
    assert out["IND"]["buildings_with_loss"] == 0


def test_lot_share_reads_the_lot_from_the_data():
    eal = np.array([5.0, 3.0, 2.0])
    lots = np.array([3020230001.0, np.nan, 3020230001.0])
    out = bc.lot_share(eal, lots, 3020230001)
    assert out["share"] == pytest.approx(0.7)
    assert out["buildings"] == 2
    assert bc.lot_share(np.zeros(3), lots, 3020230001)["share"] == 0.0


def test_exceedance_points_rank_equal_years():
    pts = bc.exceedance(np.array([0.0, 3.0, 1.0, 2.0]))
    assert pts["loss"].tolist() == [3.0, 2.0, 1.0]
    assert pts["return_period_y"].tolist() == [4.0, 2.0, 4.0 / 3.0]
