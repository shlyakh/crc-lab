"""F7: measures as curve modifications (FM1, FM2, FM8), the identity tests of FM6 through CRC on a
small made-up catalogue, benefit-cost arithmetic (FM4), outage thresholds (FM5), and a
reconciliation of the committed outputs."""

from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
import pytest

from crc_event_loss import EventSet, YearWeights
from flood_lab import paths
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import crc_adapter, measures
from flood_lab.risk import event_loss as el
from flood_lab.risk import f7_run as run

CURVES = crc_adapter.load()
SUB = {e["id"]: e for e in CURVES["substation_curves"]}
BLD = {e["id"]: e for e in CURVES["building_curves"]}
DATA = paths.SITE / "data" / "f7"


def _crc(points, at):
    impact = crc_adapter.impact({"id": "t", "datum": "above ground", "points": points})
    return np.asarray(impact.evaluate(np.asarray(at, float)), float)


# --- FM1 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("cid", sorted(SUB))
def test_raise_zero_is_baseline_exactly(cid):
    pts = SUB[cid]["points"]
    assert measures.raise_equipment(pts, 0.0) == [(float(x), float(y)) for x, y in pts]


@pytest.mark.parametrize("cid", sorted(SUB))
@pytest.mark.parametrize("h", measures.FM1_HEIGHTS_M)
def test_raise_is_baseline_shifted(cid, h):
    pts = SUB[cid]["points"]
    mod = measures.raise_equipment(pts, h)
    assert mod[0][0] == pts[0][0] and mod[-1][0] == pts[-1][0]  # same domain
    d = np.linspace(0, pts[-1][0], 997)
    want = np.where(d < h, 0.0, np.interp(d - h, *np.array(pts).T))
    assert np.allclose(_crc(mod, d), want, atol=1e-12)
    assert np.all(_crc(mod, d) <= _crc(pts, d) + 1e-12)  # monotone baseline: never above


def test_raise_with_damage_at_zero_steps_at_h():
    pts = [(0.0, 0.2), (1.0, 0.5), (6.0, 1.0)]
    mod = measures.raise_equipment(pts, 0.3)
    got = _crc(mod, [0.3 - 0.002, 0.3, 1.3])
    assert got[0] == 0 and got[1] == pytest.approx(0.2) and got[2] == pytest.approx(0.5)


# --- FM2 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("cid", sorted(SUB))
def test_wall_step_read_on_both_sides(cid):
    pts = SUB[cid]["points"]
    H = measures.FM2_HEIGHT_M
    mod = measures.perimeter_wall(pts, H)
    below = _crc(mod, [0.1, H - 0.0005, H])
    assert np.all(below == 0)
    above = [H + measures.STEP_M, H + 0.002, 3.0, 6.0]
    assert np.allclose(_crc(mod, above), _crc(pts, above), rtol=1e-12, atol=1e-15)


@pytest.mark.parametrize("cid", sorted(SUB))
def test_wall_of_zero_height_is_baseline(cid):
    pts = SUB[cid]["points"]
    d = np.linspace(0, 6, 1201)
    assert np.allclose(
        _crc(measures.perimeter_wall(pts, 0.0), d), _crc(pts, d), rtol=1e-14, atol=1e-15
    )


# --- FM8 ----------------------------------------------------------------------------------


@pytest.mark.parametrize("cid", sorted(BLD))
@pytest.mark.parametrize("reading", measures.FM8_READINGS)
def test_floodproofing(cid, reading):
    pts = BLD[cid]["points"]
    H = measures.FM8_HEIGHT_M
    mod = measures.dry_floodproof(pts, H, reading)
    assert mod[0][0] == pts[0][0] and mod[-1][0] == pts[-1][0]
    base = np.array(pts)
    r0 = float(np.interp(0.0, *base.T))
    held = 0.0 if reading == "zero" else r0
    # below the first floor unchanged (to the 1 mm step)
    x = np.linspace(pts[0][0], -measures.STEP_M, 50)
    assert np.allclose(_crc(mod, x), _crc(pts, x), atol=1e-12)
    # sealed: 0 (or the floor value) up to H, read on both sides of H
    assert np.allclose(_crc(mod, [0.0, 0.4, H - 0.0005, H]), held)
    above = [H + measures.STEP_M, H + 0.002, 3.0, pts[-1][0]]
    assert np.allclose(_crc(mod, above), _crc(pts, above), rtol=1e-12, atol=1e-15)
    xs = np.linspace(pts[0][0], pts[-1][0], 2001)
    assert np.all(_crc(mod, xs) <= _crc(pts, xs) + 1e-12)


@pytest.mark.parametrize("cid", sorted(BLD))
def test_floodproofing_zero_height_is_baseline(cid):
    pts = BLD[cid]["points"]
    for reading in measures.FM8_READINGS:
        assert measures.dry_floodproof(pts, 0.0, reading) == [(float(a), float(b)) for a, b in pts]


def test_non_residential():
    assert not measures.non_residential("RES3B")
    assert not measures.non_residential("RES4")
    assert measures.non_residential("COM1")
    assert measures.non_residential("EDU1")
    assert not measures.non_residential("")
    assert not measures.non_residential(float("nan"))


# --- FM6 through CRC, on a made-up catalogue -----------------------------------------------

LABELS = ("r1", "r2", "r3", "r4")
WEIGHTS = np.array([1.0, 2.0, 3.0, 4.0])


def _cat():
    years = YearWeights(LABELS, tuple(WEIGHTS / 10))
    events = EventSet.synthetic_years({x: x for x in LABELS}, years=years, description="t")
    return el.Catalogue(LABELS, WEIGHTS, 10, ("T1",) * 4, (1, 2, 3, 4), events, ())


def _buildings():
    return pd.DataFrame(
        {
            "LocNumber": ["A", "B"],
            "ffh_m": [0.3, 0.0],
            "basement": ["N", "Y"],
            "curve_id": ["hazus_struct_107", "hazus_struct_108"],
            "value": [100.0, 1000.0],
        }
    )


WALLS = np.array([[0.0, 0.0], [0.5, 0.2], [1.0, 0.8], [2.0, 1.5]])


@pytest.mark.parametrize("h", (0.0, 0.3, 0.9))
def test_building_tables_with_floodproofing(h):
    cat, b = _cat(), _buildings()
    cases = el.building_cases(b, WALLS, np.array([0, 1]), CURVES, dry_below_m=0.05)
    base, _ = el.building_table(cat, b, cases, value_column="value", label="base")
    imp = run.impacts_for(CURVES["building_curves"], "FM8", h)
    mod, _ = el.building_table(cat, b, cases, value_column="value", label="m", impacts=imp)
    a0, a1 = el.annual(base), el.annual(mod)
    cmp = run.compare(a0, a1)
    if h == 0:
        assert cmp["max_abs_difference"] == 0.0
    assert cmp["max_rise"] <= run.RISE_ATOL
    # by hand: building A in run r3 stands 0.7 m above its floor; sealed to 0.9 m it has no loss
    if h == 0.9:
        assert a1.components["A"][2] == 0.0
        assert a0.components["A"][2] > 0.0


# --- benefit-cost ----------------------------------------------------------------------------


def test_annuity_factor_by_hand():
    assert bc.annuity_factor(0.07, 1) == pytest.approx(1 / 1.07)
    assert bc.annuity_factor(0.07, 30) == pytest.approx(sum(1.07**-t for t in range(1, 31)))
    assert bc.annuity_factor(0.0, 20) == 20
    assert bc.break_even(1000.0, 0.07, 30) == pytest.approx(12409.04, abs=0.01)
    assert bc.bcr(1000.0, 12409.04, 0.07, 30) == pytest.approx(1.0, abs=1e-6)


def test_life_draws_mean_is_break_even():
    av = np.array([0.0, 0.0, 10.0, 100.0])
    mass = WEIGHTS / 10
    pv = bc.life_draws(av, mass, 0.07, 30, draws=40_000, seed=1)
    be = bc.break_even(float(av @ mass), 0.07, 30)
    assert pv.mean() / be == pytest.approx(1.0, abs=0.02)
    r = bc.ratio_distribution(pv, be)
    assert 0 <= r["share_zero"] <= r["share_below_1"] <= 1


def test_outage_depths():
    assert bc.OUTAGE_DEPTH_M == pytest.approx(4.1 * 0.3048)
    assert bc.outage_depth("FM1", 0.9) == pytest.approx(bc.OUTAGE_DEPTH_M + 0.9)
    assert bc.outage_depth("FM2", 1.2) == pytest.approx(bc.OUTAGE_DEPTH_M)
    assert bc.outage_depth("FM2", 2.0) == 2.0


def test_rates_and_lives_as_stated():
    assert bc.FEMA_RATE == 0.07 and bc.SENSITIVITY_RATE == 0.031
    assert "not a FEMA rate" in bc.RATE_LABEL[0.031]
    assert (bc.LIVES["FM1"].main, bc.LIVES["FM2"].main, bc.LIVES["FM8"].main) == (30, 50, 20)


# --- committed outputs -----------------------------------------------------------------------


@pytest.mark.skipif(not (DATA / "metrics.json").exists(), reason="F7 outputs not built")
def test_committed_outputs_reconcile():
    m = json.loads((DATA / "metrics.json").read_text())
    assert all(v["max_rel_difference"] <= run.IDENTITY_RTOL for v in m["identity"].values())
    assert max(m["max_rise"].values()) <= run.RISE_ATOL
    subs = pd.read_csv(DATA / "substation_measures.csv")
    mid = subs[subs.value_level == "mid"]
    # baseline EAL as F6 wrote it (event table)
    f6 = pd.read_csv(paths.SITE / "data" / "f6" / "substations.csv")
    for r in f6.itertuples():
        got = mid[(mid.LocNumber == r.LocNumber) & (mid.family == r.family)]["eal_baseline"]
        assert np.allclose(got, r.eal_event_table, rtol=1e-10)
    # break-even = avoided EAL x annuity factor
    for r in mid.itertuples():
        assert math.isclose(
            r.avoided_eal * bc.annuity_factor(0.07, bc.LIVES[r.kind].main),
            subs.loc[r.Index, "break_even_0.07_main"],
            rel_tol=1e-10,  # the CSV holds 12 significant digits
            abs_tol=1e-9,
        )
    assert m["lead"]["id"] == run.LEAD


def test_raise_below_step_width_is_refused():
    """A raise of 1 mm or less would put a knot below 0 m on a curve wet at 0 (review, 2026-11-28)."""
    with pytest.raises(ValueError):
        measures.raise_equipment([(0.0, 0.2), (1.0, 0.5), (6.0, 1.0)], 0.0005)
