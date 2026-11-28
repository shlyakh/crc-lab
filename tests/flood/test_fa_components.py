"""FA: the component prototype. Component rules (FA1), the composite event-loss table through CRC
on a made-up catalogue (FA2, FA3), one-component measures (FA4), and a reconciliation of the
committed outputs with F6 and F7."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from crc_event_loss import EventSet, YearWeights
from flood_lab import paths
from flood_lab.risk import components as comp
from flood_lab.risk import crc_adapter, measures
from flood_lab.risk import event_loss as el
from flood_lab.risk import fa_run as run

CURVES = crc_adapter.load()
SUB = {e["id"]: e for e in CURVES["substation_curves"]}
DATA = paths.SITE / "data" / "fa"
LABELS = ("r1", "r2", "r3", "r4")
WEIGHTS = np.array([1.0, 2.0, 3.0, 4.0])
DEPTH = np.array([0.0, 0.2, 0.6, 1.5])  # r4 reaches above the switchgear height
VALUE = 1_000_000.0


def _cat():
    years = YearWeights(LABELS, tuple(WEIGHTS / 10))
    events = EventSet.synthetic_years({x: x for x in LABELS}, years=years, description="t")
    return el.Catalogue(LABELS, WEIGHTS, 10, ("T1",) * 4, (1, 2, 3, 4), events, ())


def _whole(curves, components=comp.COMPONENTS):
    tab = run.composite_table(_cat(), DEPTH, "S", VALUE, curves, label="t", components=components)
    return el.annual(tab)


# --- FA1 ------------------------------------------------------------------------------------


def test_three_components_with_tags():
    assert comp.NAMES == ("control_house", "switchgear", "transformers")
    comp.check_shares()
    assert all(c.share_tag == "P" for c in comp.COMPONENTS)
    assert comp.by_name("switchgear").height_m == 0.91
    assert comp.by_name("switchgear").height_tag == "S"


def test_shares_must_sum_to_one():
    bad = [comp.Component("a", "a", 0, "P", "", 0.5, "P")]
    with pytest.raises(ValueError):
        comp.check_shares(bad)


@pytest.mark.parametrize("cid", sorted(SUB))
def test_rules_give_each_component_a_curve(cid):
    pts = SUB[cid]["points"]
    shared = comp.component_curves(pts, "shared")
    assert all(v == [(float(x), float(y)) for x, y in pts] for v in shared.values())
    eq = comp.component_curves(pts, "eq9_1")
    assert eq["switchgear"] == measures.raise_equipment(pts, 0.91)
    assert eq["control_house"] == shared["control_house"]
    with pytest.raises(ValueError):
        comp.component_curves(pts, "tuned")


# --- FA2, FA3 through CRC -------------------------------------------------------------------


@pytest.mark.parametrize("cid", sorted(SUB))
def test_shared_rule_recombines_through_crc(cid):
    pts = SUB[cid]["points"]
    a = _whole(comp.component_curves(pts, "shared"))
    single = VALUE * measures.evaluate(pts, DEPTH)
    single[DEPTH <= 0] = 0.0
    assert np.allclose(a.totals, single, rtol=comp.RECOMBINE_RTOL, atol=1e-9)
    # FA2: the whole is the sum of the component columns
    parts = sum(np.asarray(v) for v in a.components.values())
    assert np.allclose(a.totals, parts, rtol=0, atol=1e-9)
    assert set(a.components) == {f"S#{n}" for n in comp.NAMES}


def test_eq9_1_rule_by_hand():
    pts = SUB["nirandjan_F2"]["points"]
    a = _whole(comp.component_curves(pts, "eq9_1"))
    r = lambda d: float(measures.evaluate(pts, d))  # noqa: E731
    third = VALUE / 3
    # below 0.91 m the switchgear is dry: two thirds of the single curve
    assert a.totals[2] == pytest.approx(2 * third * r(0.6), rel=1e-12)
    # above it, the switchgear reads the single curve at depth - 0.91 m
    assert a.totals[3] == pytest.approx(2 * third * r(1.5) + third * r(1.5 - 0.91), rel=1e-12)


# --- FA4 ------------------------------------------------------------------------------------


@pytest.mark.parametrize("target", comp.NAMES)
@pytest.mark.parametrize("h", comp.RAISE_M)
def test_one_component_raise_is_share_of_site_raise_under_shared_rule(target, h):
    pts = SUB["williams_substation_max"]["points"]
    base = comp.component_curves(pts, "shared")
    b = np.asarray(_whole(base).totals)
    one = b - np.asarray(_whole(comp.with_raise(base, target, h)).totals)
    site = b - np.asarray(_whole(comp.with_raise(base, "site", h)).totals)
    assert np.allclose(one, site * comp.by_name(target).share, rtol=1e-12, atol=1e-9)
    assert np.all(one <= site + 1e-9)


def test_with_raise_leaves_the_others():
    pts = SUB["nirandjan_F2"]["points"]
    base = comp.component_curves(pts, "shared")
    mod = comp.with_raise(base, "switchgear", 0.3)
    assert mod["control_house"] == base["control_house"]
    assert mod["switchgear"] == measures.raise_equipment(base["switchgear"], 0.3)
    with pytest.raises(KeyError):
        comp.with_raise(base, "roof", 0.3)


# --- committed outputs -----------------------------------------------------------------------


@pytest.mark.skipif(not (DATA / "metrics.json").exists(), reason="FA outputs not built")
def test_committed_outputs_reconcile():
    m = json.loads((DATA / "metrics.json").read_text())
    f6 = pd.read_csv(paths.SITE / "data" / "f6" / "substations.csv")
    f6 = f6[f6.LocNumber == run.LEAD].set_index("family")
    for key, v in m["recombination"].items():
        fam, rule = key.split("|")
        assert v["eal_single"] == pytest.approx(f6.loc[fam, "eal_event_table"], rel=1e-10)
        if rule == "shared":
            assert v["max_rel_difference"] <= comp.RECOMBINE_RTOL
        else:
            assert v["eal_whole"] / v["eal_single"] == pytest.approx(2 / 3, rel=1e-12)
    for v in m["f7_reconciliation"].values():
        assert v["fa"] == pytest.approx(v["f7"], rel=1e-10)
    sweeps = list(m["share_sweep"]["avoided_eal"].items())
    for key, vals in sweeps:
        h = key.split("|")[1]
        same = m["share_sweep"]["avoided_eal"][f"control_house|{h}"]
        assert np.allclose(vals, same, rtol=1e-12)
        assert np.allclose(vals, np.array(m["share_sweep"]["shares"]) * vals[-1], rtol=1e-12)


@pytest.mark.parametrize("rule", comp.RULES)
@pytest.mark.parametrize("cid", sorted(SUB))
def test_collapsed_table_equals_the_composite_through_crc(rule, cid):
    curves = comp.component_curves(SUB[cid]["points"], rule)
    one = crc_adapter.impact({"id": "c", "datum": "above ground", "points": comp.collapsed(curves)})
    d = np.linspace(0, 6, 1201)
    want = sum(
        c.share
        * np.asarray(
            crc_adapter.impact(
                {"id": c.name, "datum": "above ground", "points": curves[c.name]}
            ).evaluate(d),
            float,
        )
        for c in comp.COMPONENTS
    )
    assert np.allclose(np.asarray(one.evaluate(d), float), want, rtol=1e-12, atol=1e-15)
