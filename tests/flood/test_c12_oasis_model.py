"""C12: the coastal building model written in Oasis LMF's file layout (offline: no Oasis needed)."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import oasis_model as om


def test_intensity_bins_and_their_middle_depths():
    d = np.array([0.0, 0.05, 0.0999, 0.1, 0.34])
    k = om.intensity_bin(d, 0.1)
    assert k.tolist() == [0, 1, 1, 2, 4]  # 0: dry, no footprint row
    assert om.bin_depth(np.array([1, 4]), 0.1) == pytest.approx([0.05, 0.35])


def test_damage_bins_cover_zero_to_one():
    t = om.damage_bins(0.25)
    assert t["bin_index"].tolist() == [1, 2, 3, 4, 5]
    assert t["bin_from"].tolist() == [0.0, 0.0, 0.25, 0.5, 0.75]
    assert t["bin_to"].tolist() == [0.0, 0.25, 0.5, 0.75, 1.0]
    assert t["interpolation"].tolist() == [0.0, 0.125, 0.375, 0.625, 0.875]
    r = np.array([0.0, 1e-9, 0.25, 0.26, 1.0])
    assert om.damage_bin(r, 0.25).tolist() == [1, 2, 2, 3, 5]


def test_footprint_rows_sorted_one_per_wet_building_and_event():
    depth = np.array([[0.0, 0.35, 0.12], [0.2, 0.0, 0.0]])  # buildings x events
    fp = om.footprint(depth, 0.1)
    assert list(fp.columns) == ["event_id", "areaperil_id", "intensity_bin_id", "probability"]
    assert fp[["event_id", "areaperil_id", "intensity_bin_id"]].values.tolist() == [
        [1, 2, 3],
        [2, 1, 4],
        [3, 1, 2],
    ]
    assert (fp["probability"] == 1.0).all()


def test_vulnerability_reads_the_curve_at_bin_middles():
    def ratio(depths):  # buildings x depths
        return np.clip(depths / 2.0, 0, 1) * np.array([[1.0], [0.5]])

    v = om.vulnerability(ratio, bins=3, depth_bin_m=0.5, damage_bin=0.1, dry_m=0.3, n=2)
    # building 1 at 0.25 (dry: below 0.3), 0.75, 1.25 m -> 0, 0.375, 0.625
    one = v[v["vulnerability_id"] == 1]
    assert one["damage_bin_id"].tolist() == [1, 5, 8]
    two = v[v["vulnerability_id"] == 2]
    assert two["damage_bin_id"].tolist() == [1, 3, 5]  # 0, 0.1875, 0.3125
    assert (v["probability"] == 1.0).all()


def test_replica_matches_hand_calculation_and_converges_to_exact():
    depth = np.array([[0.0, 0.33, 1.71]])
    value = np.array([1000.0])

    def ratio(d):
        return np.where(d < 0.05, 0.0, np.clip(d / 2.0, 0, 1))

    loss = om.binned_loss(depth, value, ratio, depth_bin_m=0.5, damage_bin=0.25, dry_m=0.05)
    # 0.33 -> bin 1, middle 0.25 -> ratio 0.125 -> damage bin (0, 0.25], middle 0.125
    # 1.71 -> bin 4, middle 1.75 -> ratio 0.875 -> damage bin (0.75, 1], middle 0.875
    assert loss[0].tolist() == pytest.approx([0.0, 125.0, 875.0])
    exact = ratio(depth) * value[:, None]
    fine = om.binned_loss(depth, value, ratio, depth_bin_m=1e-4, damage_bin=1e-5, dry_m=0.05)
    assert np.abs(fine - exact).max() < 0.1


def test_tables_for_a_run_are_consistent():
    depth = np.array([[0.0, 0.25], [0.2, 0.0]])
    value = np.array([100.0, 200.0])

    def ratio(d):
        return np.clip(d, 0, 1)

    t = om.tables(depth, value, ratio, depth_bin_m=0.1, damage_bin=0.1, dry_m=0.05)
    assert t["items"]["item_id"].tolist() == [1, 2]
    assert t["coverages"]["tiv"].tolist() == [100.0, 200.0]
    assert t["occurrence"]["period_no"].tolist() == [1, 2]
    assert t["events"]["event_id"].tolist() == [1, 2]
    assert t["max_intensity_bin"] == 3
    assert t["max_damage_bin"] == 11
    vb = t["vulnerability"].groupby("vulnerability_id")["intensity_bin_id"].max()
    assert (vb == 3).all()  # every intensity bin of the footprint has a row


def test_exceedance_ranks_match_the_tools_one_in():
    from flood_lab.risk import metrics as mx

    rng = np.random.default_rng(1)
    v = np.where(rng.random(1000) < 0.2, rng.gamma(2.0, 1e6, 1000), 0.0)
    for t in (10, 100, 1000):
        assert om.ranked_one_in(v, t) == mx.tools_level(v, np.full(1000, 1e-3), t)
