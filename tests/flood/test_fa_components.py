"""FA: the component prototype. Component rules (FA1), the composite event-loss table through CRC
on a made-up catalogue (FA2, FA3), one-component measures (FA4), and a reconciliation of the
committed outputs with F6 and F7."""

from __future__ import annotations

import json
import tomllib

import numpy as np
import pandas as pd
import pytest

from crc_event_loss import EventSet, YearWeights
from flood_lab import paths
from flood_lab.risk import component_shares as cs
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
    assert comp.by_name("switchgear").height_m == pytest.approx(3 * 0.3048, abs=1e-15)
    assert comp.by_name("switchgear").height_tag == "S"
    assert comp.MAIN_SHARES == "miso"
    for sset in comp.SHARE_SETS:
        comp.check_shares(comp.components_for(sset))
    assert {c.share for c in comp.components_for("equal")} == {1 / 3}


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
    assert eq["switchgear"] == measures.raise_equipment(pts, comp.SWITCHGEAR_HEIGHT_M)
    assert eq["control_house"] == shared["control_house"]
    with pytest.raises(ValueError):
        comp.component_curves(pts, "tuned")


# --- FA2, FA3 through CRC -------------------------------------------------------------------


@pytest.mark.parametrize("sset", sorted(comp.SHARE_SETS))
@pytest.mark.parametrize("cid", sorted(SUB))
def test_shared_rule_recombines_through_crc(cid, sset):
    pts = SUB[cid]["points"]
    a = _whole(comp.component_curves(pts, "shared"), comp.components_for(sset))
    single = VALUE * measures.evaluate(pts, DEPTH)
    single[DEPTH <= 0] = 0.0
    assert np.allclose(a.totals, single, rtol=comp.RECOMBINE_RTOL, atol=1e-9)
    # FA2: the whole is the sum of the component columns
    parts = sum(np.asarray(v) for v in a.components.values())
    assert np.allclose(a.totals, parts, rtol=0, atol=1e-9)
    assert set(a.components) == {f"S#{n}" for n in comp.NAMES}


@pytest.mark.parametrize("sset", sorted(comp.SHARE_SETS))
def test_eq9_1_rule_by_hand(sset):
    pts = SUB["nirandjan_F2"]["points"]
    a = _whole(comp.component_curves(pts, "eq9_1"), comp.components_for(sset))
    r = lambda d: float(measures.evaluate(pts, d))  # noqa: E731
    sw = comp.SHARE_SETS[sset]["switchgear"]
    h = comp.SWITCHGEAR_HEIGHT_M
    # below 3 ft the switchgear is dry: 1 - its share of the single curve
    assert a.totals[2] == pytest.approx((1 - sw) * VALUE * r(0.6), rel=1e-12)
    # above it, the switchgear reads the single curve at depth - 3 ft
    want = (1 - sw) * VALUE * r(1.5) + sw * VALUE * r(1.5 - h)
    assert a.totals[3] == pytest.approx(want, rel=1e-12)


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
    assert {k.split("|")[2] for k in m["recombination"]} == set(comp.SHARE_SETS)
    for key, v in m["recombination"].items():
        fam, rule, sset = key.split("|")
        assert v["eal_single"] == pytest.approx(f6.loc[fam, "eal_event_table"], rel=1e-10)
        if rule == "shared":
            assert v["max_rel_difference"] <= comp.RECOMBINE_RTOL
        else:
            dry = 1 - comp.SHARE_SETS[sset]["switchgear"]
            assert v["eal_whole"] / v["eal_single"] == pytest.approx(dry, rel=1e-12)
    assert m["share_sets"] == comp.SHARE_SETS
    shares_doc = json.loads((DATA / "shares.json").read_text())
    assert shares_doc["shares"] == pytest.approx(cs.shares(cs.MAIN), rel=1e-12)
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


# --- MISO-based value shares (component_shares) --------------------------------------------

FACTS = paths.FACTS


def _passages(name: str) -> dict[str, str]:
    data = tomllib.loads((FACTS / f"{name}.toml").read_text(encoding="utf-8"))
    return {f["name"]: f["passage"] for f in data["fact"]}


def test_every_unit_cost_row_is_quoted_in_the_facts():
    passages = _passages(cs.FACTS_FILE)
    rows = [r for item in cs.UNIT_ROWS.values() for r in item] + [cs.TRANSFORMER_ROW]
    for fact, label, cells in rows:
        assert f"{label} {' '.join(cells)}" in passages[fact], (fact, label)
    for positions, items in cs.QTY_ROWS.items():
        for label, cell in items.values():
            # the 138 kV cell is the third column: 69, 115, 138, 161 kV
            assert f"{label} " in passages[cs.QTY]
            row = passages[cs.QTY].split(f"{positions} positions")[1]
            line = row.split(f"{label} ")[1].split(" | ")[0].split()
            assert line[2] == cell, (positions, label, line)
    common = passages[cs.COMMON]
    assert "$403,539" in common and "$593,636 per mile" in common
    assert "5.5%" in common and "1.5%" in common and "3% of the project cost" in common
    assert "contingency (30%) and AFUDC (7.5%)" in common


def test_unit_cost_sums():
    assert cs.unit_cost("circuit_breaker") == 92_542
    assert cs.unit_cost("disconnect_switch") == 52_490
    assert cs.unit_cost("bus_support") == 37_514
    assert cs.unit_cost("voltage_transformer") == 53_705
    assert cs.unit_cost("control_enclosure") == 752_237
    assert cs.unit_cost("relay_panel") == 104_183
    assert cs.unit_cost("circuit_breaker", "69") == 71_494
    assert cs.transformer_per_mva() == 5_050


def test_main_shares_by_hand():
    # 6 positions, breaker-and-a-half (Table 3.2-5): 9 CB, 18 DS, 8 VT, 16 bus, 1 enclosure,
    # 11 relay panels, 300 ft trench, 4,500 ft conduit, 60,000 ft cable; 4 x 93 MVA
    sg = 9 * 92_542 + 18 * 52_490 + 8 * 53_705 + 16 * 37_514
    ch = 752_237 + 11 * 104_183 + 300 * 296 + 4.5 * 51_053 + 60 * 9_498
    tr = 4 * 93 * 5_050
    d = cs.direct_costs(cs.MAIN)
    assert d == pytest.approx({"control_house": ch, "switchgear": sg, "transformers": tr})
    s = cs.shares()
    assert sum(s.values()) == pytest.approx(1, abs=1e-15)
    assert s["switchgear"] == pytest.approx(sg / (sg + ch + tr), rel=1e-12)
    assert comp.SHARE_SETS["miso"] == pytest.approx(s, rel=1e-15)


def test_shares_move_as_stated():
    base = cs.shares()
    more_mva = cs.shares(cs.EquipmentList(mva_each=150.0))
    assert more_mva["transformers"] > base["transformers"]
    feeders = cs.shares(cs.EquipmentList(low_side_feeders=50))
    assert feeders["switchgear"] > base["switchgear"]
    no_trafo = cs.shares(cs.EquipmentList(transformers=0))
    assert no_trafo["transformers"] == 0
    with pytest.raises(ValueError):
        cs.shares(cs.EquipmentList(positions=5))


def test_rebuild_of_table_4_2_2_reads_the_guide_consistently():
    # a guard on the reading of the quantities and unit costs, not a pass rule: the rebuild
    # (no land) lies below MISO's printed totals and within 10 % of them
    for p in (4, 6):
        for a in cs.ARRANGEMENTS:
            r = cs.rebuild_table_4_2_2(p, a)["ratio"]
            assert 0.9 < r < 1.0, (p, a, r)


def test_switchgear_height_is_quoted_from_hazus_2_1():
    passages = _passages("hazus-flood-functions")
    t = passages["hazus21_table_7_9_substations"]
    assert "Assumes electrical switch gear is located 3-feet above grade." in t
    assert "Control room damaged starting at 0 feet" in t
    assert "ESSH ESS5, ESS6 High Voltage Substation 4 0 2 4 6 7 8 9 10 12 14 15" in t
