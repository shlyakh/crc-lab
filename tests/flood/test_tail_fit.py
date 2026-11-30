"""The GPD tail-fit sensitivity (CH-41): CRC's fit, weights by replication, return levels, F6."""

from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest

cf = pytest.importorskip("crc_framework")
from flood_lab import paths  # noqa: E402
from flood_lab.risk import tail_fit as tf  # noqa: E402

DATA = paths.SITE / "data" / "f6"


def test_crc_fit_recovers_a_known_gpd():
    """(a) 4,000 draws from GPD(shape 0.2, scale 3), equal weights: shape within 0.06 and scale
    within 6% (about two standard errors at this size)."""
    rng = np.random.default_rng(7)
    shape, scale = 0.2, 3.0
    sample = scale / shape * ((1 - rng.random(4000)) ** (-shape) - 1)
    got_shape, got_scale, location = tf.parameters(tf.crc_fit(sample))
    assert location == pytest.approx(0.0, abs=1e-9)
    assert got_shape == pytest.approx(shape, abs=0.06)
    assert got_scale == pytest.approx(scale, rel=0.06)


def test_crc_fit_recovers_a_bounded_gpd():
    rng = np.random.default_rng(11)
    shape, scale = -0.3, 2.0
    sample = scale / shape * ((1 - rng.random(4000)) ** (-shape) - 1)
    got_shape, got_scale, _ = tf.parameters(tf.crc_fit(sample))
    assert got_shape == pytest.approx(shape, abs=0.06)
    assert got_scale == pytest.approx(scale, rel=0.06)


def test_replication_matches_direct_weighted_optimisation():
    """(b) CRC on values repeated by integer weights reaches the maximum of the weighted
    likelihood found directly (no replication); both are at the same shape and scale."""
    y = np.array([0.4, 1.1, 0.2, 2.7, 0.9, 1.6, 0.05, 3.3])
    w = np.array([1, 2, 14, 1, 2, 1, 14, 2], float)
    sample, err = tf.replicate(y, w)
    assert err == 0 and len(sample) == 37
    shape, scale, _ = tf.parameters(tf.crc_fit(sample))
    d_shape, d_scale, d_nll = tf.direct_weighted_mle(y, w)
    assert tf.weighted_nll(y, w, shape, scale) == pytest.approx(d_nll, rel=1e-6)
    assert shape == pytest.approx(d_shape, abs=1e-3)
    assert scale == pytest.approx(d_scale, rel=1e-3)
    # replication weighs the likelihood: an equal-weight fit lands elsewhere
    assert tf.weighted_nll(y, w, *tf.direct_weighted_mle(y, np.ones_like(w))[:2]) > d_nll + 1e-3


def test_weighted_nll_by_hand():
    # shape 0.5, scale 2: log f(y) = -log 2 - 3 log(1 + y/4)
    y, w = np.array([1.0, 4.0]), np.array([2.0, 1.0])
    expected = -(2 * (-math.log(2) - 3 * math.log(1.25)) + (-math.log(2) - 3 * math.log(2)))
    assert tf.weighted_nll(y, w, 0.5, 2.0) == pytest.approx(expected, rel=1e-12)
    assert (
        tf.weighted_nll(y, w, -0.5, 2.0) == math.inf
    )  # y = 4 sits on the endpoint scale/|shape| = 4
    assert tf.weighted_nll(np.array([1.0]), np.array([1.0]), 0.0, 2.0) == pytest.approx(
        math.log(2) + 0.5
    )


def test_return_level_by_hand():
    """(c) u = 100, p_u = 0.05, shape 0.25, scale 40, T = 100: q = 1 - 0.01/0.05 = 0.8,
    Q(0.8) = 40/0.25 * (0.2^-0.25 - 1) = 160 * (1.495349 - 1) = 79.2559; x = 179.2559."""
    expected = 100 + 160 * (0.2**-0.25 - 1)
    assert expected == pytest.approx(179.2559, abs=1e-4)
    hand = tf.return_level(100, 0.05, 100, lambda q: tf.gpd_quantile(q, 0.25, 40))
    law = cf.Distribution.parametric(
        cf.DistributionFamily.GENERALIZED_PARETO, location=0.0, scale=40.0, shape=0.25
    )
    assert hand == pytest.approx(expected, rel=1e-12)
    assert tf.return_level(100, 0.05, 100, law.quantile) == pytest.approx(expected, rel=1e-10)
    # 1/T above p_u: the fit gives no level below its threshold
    assert tf.return_level(100, 0.05, 10, law.quantile) is None


def test_threshold_and_exceedances():
    values = np.array([0.0, 5.0, 10.0, 20.0, 40.0])
    years = np.array([80.0, 10.0, 5.0, 3.0, 2.0])
    law = tf.empirical_law(values, years / years.sum())
    u = tf.threshold(law, 0.05)  # P(L > u) <= 0.05: u = 10
    assert u == 10.0
    y, w = tf.exceedances(values, years, u)
    assert y.tolist() == [10.0, 30.0] and w.tolist() == [3.0, 2.0]


def test_fractional_weights_are_replicated_in_units():
    w = np.array([14 * 850 / 840, 1.0])
    assert tf.unit_for(w) == tf.FRACTION_UNIT
    assert tf.unit_for(np.array([1.0, 2.0, 14.0])) == 1.0
    sample, err = tf.replicate(np.array([1.0, 2.0]), w, tf.FRACTION_UNIT)
    assert len(sample) == 1417 + 100
    assert err < 5e-4


def test_reproduces_f6_empirical_one_in_100():
    """(d) From the stored annual totals: F6's EAL and 1 in 100 in both conventions."""
    frame = pd.read_csv(DATA / "annual_losses.csv")
    values = frame[tf.COLUMN].to_numpy(float)
    mass = frame["weight_years"].to_numpy(float) / 1000
    emp = tf.empirical(values, mass, 1000)
    metrics = json.loads((DATA / "metrics.json").read_text())
    f6 = metrics["results"]["main"]["families"]["low"]["levels"]
    for t in ("100", "500"):
        assert emp[t]["var_crc"] == pytest.approx(f6[t]["var_crc"], abs=0.01)
        assert emp[t]["tools"] == pytest.approx(f6[t]["one_in_t_tools"], abs=0.01)
    assert round(emp["100"]["var_crc"] / 1e6, 1) == 2299.7
    assert round(emp["100"]["tools"] / 1e6, 1) == 2379.0
    assert round(tf.mx.mean_of(tf.empirical_law(values, mass)) / 1e6, 2) == 88.90


def test_beyond_support_is_labelled():
    emp = tf.empirical(np.array([1.0, 2.0]), np.array([0.5, 0.5]), 2.0)
    assert emp["50"]["label"] == tf.BEYOND and emp["50"]["var_crc"] is None


def test_committed_outputs_agree():
    """The committed result reproduces F6's figures and the report is what the generator writes."""
    result = json.loads((DATA / "tail_fit.json").read_text())
    metrics = json.loads((DATA / "metrics.json").read_text())
    f6 = metrics["results"]["main"]["families"]["low"]
    assert result["eal"] == pytest.approx(f6["eal"], abs=0.01)
    assert result["empirical"]["100"]["var_crc"] == pytest.approx(
        f6["levels"]["100"]["var_crc"], abs=0.01
    )
    # the empirical bootstrap uses F6's resamples: same 1-in-100 interval
    boot = metrics["bootstrap"]["low"]["interval"]
    for ours, theirs in zip(
        result["bootstrap"]["empirical"]["100"]["var_crc"], boot["var_100_crc"], strict=True
    ):
        assert ours == pytest.approx(theirs, abs=0.01)
    assert tf.REPORT.read_text(encoding="utf-8") == tf.report(result)
    assert (paths.ROOT / result["plot"]["figure"]).is_file()
