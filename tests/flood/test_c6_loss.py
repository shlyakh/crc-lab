"""C6: coastal loss, the raise, and the combination with rain (coastal FR-7, FR-8)."""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pytest

from flood_lab import paths
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import hazard, loss, sites
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.coastal.sites import Transfer
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import crc_adapter

IMPACT = crc_adapter.substation_impacts()["nirandjan_F2"]


def curve() -> HazardCurve:
    return HazardCurve(
        "synthetic", "test", "test", np.array([1.0, 10.0, 100.0, 1000.0]), np.array([1, 2, 3, 4.0])
    )


def transfer(ground=2.0) -> Transfer:
    return Transfer.from_rungs("X", ground, [(p, p) for p in (1.5, 2.5, 3.5, 4.5)])


def dc_of(tr, cv=None, case="unprotected"):
    return df.depth_curve(
        tr, cv or curve(), site="X", case=case, hazard_source="central", transfer_source="t"
    )


# --- expected annual loss ------------------------------------------------------------------------


def test_expected_loss_non_negative_and_zero_when_dry():
    assert loss.expected_ratio(dc_of(transfer()), IMPACT) > 0
    dry = Transfer.from_rungs("X", 9.0, [(p, None) for p in (1.5, 2.5, 3.5, 4.5)])
    assert loss.expected_ratio(dc_of(dry), IMPACT) == 0.0


def test_expected_loss_none_when_flagged():
    tr = Transfer.from_rungs("X", 0.5, [(p, p) for p in (0.4, 1.5, 2.5, 3.5, 4.5)])
    assert loss.expected_ratio(dc_of(tr), IMPACT) is None


def test_analytic_expectation_matches_a_large_simulation():
    cv, tr = curve(), transfer()
    dc = dc_of(tr, cv)
    u = np.random.default_rng(5).random(200_000)
    sim = loss.simulate_coastal(u, tr, cv, dc, IMPACT, 1.0)
    analytic = loss.expected_ratio(dc, IMPACT)
    se = sim["loss"].std() / np.sqrt(len(u))
    assert abs(sim["loss"].mean() - analytic) < 4 * se
    # beyond the 1000-year end: counted, held at the end's depth
    assert sim["beyond_end"] == int((u > 1 - 1e-3).sum())


def test_protected_and_raised_never_lose_more():
    cv, tr = curve(), transfer()
    base = loss.expected_ratio(dc_of(tr, cv), IMPACT)
    protected = loss.expected_ratio(dc_of(tr.protected(2.5), cv, "protected"), IMPACT)
    raised_wall = loss.expected_ratio(dc_of(tr.protected(3.2), cv, "protected"), IMPACT)
    raised = loss.raised_impacts()["nirandjan_F2"]
    raised_equipment = loss.expected_ratio(dc_of(tr, cv), raised)
    assert protected <= base
    assert raised_wall <= protected
    assert raised_equipment <= base


def test_break_even_zero_where_nothing_is_avoided():
    out = loss.break_evens(0.0, bc.LIVES["FM1"])
    assert all(v == 0.0 for v in out.values())
    out = loss.break_evens(1000.0, bc.LIVES["FM2"])
    assert out["7%_main"] == pytest.approx(bc.break_even(1000.0, 0.07, 50))


# --- combination ---------------------------------------------------------------------------------


def test_combined_probability_formula():
    assert loss.combine_p(0.06, 0.03) == pytest.approx(1 - 0.94 * 0.97)
    assert loss.combine_p(0.06, 0.0) == pytest.approx(0.06)


def test_combined_probability_matches_simulation_of_independent_years():
    n = 100_000
    rain_wet = np.zeros(n, bool)
    rain_wet[: int(0.067 * n)] = True
    cv, tr = curve(), transfer()
    dc = dc_of(tr, cv)
    u, perm = loss.draws(n, 11)
    sim = loss.simulate_coastal(u, tr, cv, dc, IMPACT, 1.0)
    share = float(np.mean(rain_wet[perm] | (sim["depth"] > 0)))
    assert abs(share - loss.combine_p(0.067, dc.p_wet)) <= 0.005


def test_combined_eal_is_exactly_the_sum():
    assert loss.combine_eal(1234.5, 0.1) == 1234.5 + 0.1


def test_year_expansion_needs_whole_weights():
    years = loss.expand_years(("a", "b"), np.array([2.0, 1.0]), np.array([5.0, 7.0]))
    assert years["ids"] == ["a/0", "a/1", "b/0"]
    assert list(years["values"]) == [5.0, 5.0, 7.0]
    with pytest.raises(ValueError):
        loss.expand_years(("a",), np.array([1.5]), np.array([1.0]))


def test_one_in_t_from_equal_years():
    v = np.arange(1000, dtype=float)
    assert loss.one_in(v, 100) == 990.0
    assert loss.one_in(v, 10) == 900.0


def test_rain_readings_from_the_exceedance_pairs():
    pairs = [[0.0, 0.1], [0.2, 0.05], [0.6, 0.01], [1.0, 0.0]]
    assert loss.rain_exceed(pairs, 0.5) == 0.05
    assert loss.rain_exceed(pairs, 1.3) == 0.0
    assert loss.rain_depth_at(pairs, 10) == 0.2
    assert loss.rain_depth_at(pairs, 100) == 1.0
    assert loss.rain_depth_at(pairs, 2) == 0.0


def test_draws_are_seeded():
    a, pa = loss.draws(1000, loss.SEED)
    b, pb = loss.draws(1000, loss.SEED)
    assert np.array_equal(a, b) and np.array_equal(pa, pb)
    assert sorted(pa) == list(range(1000))


def test_draws_are_stratified_one_per_thousandth():
    u, _ = loss.draws(1000, loss.SEED)
    assert np.array_equal(np.floor(u * 1000).astype(int), np.arange(1000))
    assert np.all((u >= 0) & (u < 1))


def test_stratified_wet_share_within_one_stratum_of_analytic():
    cv, tr = curve(), transfer()
    dc = dc_of(tr, cv)
    u, _ = loss.draws(1000, loss.SEED)
    sim = loss.simulate_coastal(u, tr, cv, dc, IMPACT, 1.0)
    assert abs(float(np.mean(sim["depth"] > 0)) - dc.p_wet) <= 1 / 1000


# --- the committed data, without the cache -------------------------------------------------------


@pytest.fixture(scope="module")
def coastal():
    band = hazard.hazard_band()
    source = df.choose_source(paths.SITE / sites.TRANSFER_CSV)[0]
    return loss.coastal_table(band, source)


def test_family_low_not_above_high(coastal):
    rows = [r for r in coastal["rows"] if r["value_level"] == "mid" and r["eal"] is not None]
    by = {(r["site"], r["case"], r["hazard_source"], r["family"]): r for r in rows}
    for (site, case, src, fam), r in by.items():
        if fam == "low":
            assert r["eal"] <= by[(site, case, src, "high")]["eal"] + 1e-9


def test_eal_ordering_and_signs(coastal):
    rows = coastal["rows"]
    by = {
        (r["site"], r["case"], r["hazard_source"], r["family"], r["value_level"]): r for r in rows
    }
    for r in rows:
        if r["eal"] is None:
            continue
        assert r["eal"] >= 0 and r["eal_raised"] >= 0
        assert r["eal_raised"] <= r["eal"] + 1e-9
        if r["avoided"] == 0:
            assert r["break_even_7%_main"] == 0
        if r["case"] == "protected":
            u = by[(r["site"], "unprotected", r["hazard_source"], r["family"], r["value_level"])]
            assert r["eal"] <= u["eal"] + 1e-9


def _digest(folders) -> dict[str, str]:
    out = {}
    for folder in folders:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                out[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_coastal_modules_leave_rain_files_unchanged(tmp_path):
    folders = [paths.SITE / "data" / x for x in ("f6", "f7", "f11")]
    before = _digest(folders)
    band = hazard.hazard_band()
    curves = df.build_all(paths.SITE / sites.TRANSFER_CSV, band)
    df.write(curves, tmp_path / "c.json", transfer_label="test")
    loss.coastal_table(band, curves[0].transfer_source)
    assert _digest(folders) == before


# --- FR-7: the rain-only figures, with the cache -------------------------------------------------


def test_fr7_rain_only_figures_unchanged():
    from flood_lab.risk import event_loss as el

    root = el.root_default()
    if not (root / el.SELECTION).exists():
        pytest.skip("data cache data/cache/flood/f4 absent (CI has no cache): FR-7 not run here")
    want = json.loads(loss.RAIN_REGRESSION.read_text())
    got = loss.rain_figures(root, list(want))
    for site, row in want.items():
        g = got[site]
        assert g["wet_share_of_years"] == pytest.approx(row["wet_share_of_years"], rel=1e-9)
        assert g["max_lead_depth_m"] == pytest.approx(row["max_lead_depth_m"], rel=1e-9)
        for fam, v in row["eal_mid_usd"].items():
            assert g["eal"][fam]["mid"] == pytest.approx(v, rel=1e-9, abs=1e-9)
        for fam, v in row["avoided_eal_mid_usd_raise_0p9"].items():
            assert g["avoided"][fam]["mid"] == pytest.approx(v, rel=1e-9, abs=1e-9)


# --- a measure against its baseline: years beyond the curve's end ------------------------------


def test_wall_raised_beyond_the_curve_end_takes_no_credit_for_the_tail():
    cv, tr = curve(), transfer()
    base = dc_of(tr.protected(2.5), cv, "protected")
    raised = dc_of(tr.protected(4.2), cv, "protected")  # above the 1000-year level (4.0 m)
    assert raised.status == df.STATUS_DRY
    m = loss.measure_ratios(base, raised, IMPACT, IMPACT)
    tail = loss.tail_ratio(base, IMPACT)
    full = loss.expected_ratio(base, IMPACT)
    assert tail > 0
    assert m["baseline"] == pytest.approx(full)
    assert m["avoided"] == pytest.approx(full - tail, rel=1e-12)
    assert m["avoided"] < m["baseline"]
    assert m["avoided_upper"] == pytest.approx(full)  # full credit: what was published before
    assert m["measure"] == pytest.approx(tail)


def test_wall_raised_inside_the_curve_is_unchanged():
    cv, tr = curve(), transfer()
    base = dc_of(tr.protected(2.5), cv, "protected")
    raised = dc_of(tr.protected(3.2), cv, "protected")
    assert raised.status == df.STATUS_WET
    m = loss.measure_ratios(base, raised, IMPACT, IMPACT)
    old = loss.expected_ratio(base, IMPACT) - loss.expected_ratio(raised, IMPACT)
    assert m["avoided"] == pytest.approx(old, rel=1e-12)
    assert m["avoided_upper"] == pytest.approx(old, rel=1e-12)


def test_equipment_raise_does_not_move():
    cv, tr = curve(), transfer()
    dc = dc_of(tr, cv)
    raised = loss.raised_impacts()["nirandjan_F2"]
    m = loss.measure_ratios(dc, dc, IMPACT, raised)
    old = loss.expected_ratio(dc, IMPACT) - loss.expected_ratio(dc, raised)
    assert m["avoided"] == pytest.approx(old, rel=1e-12)
    assert m["avoided_upper"] == pytest.approx(old, rel=1e-12)


def test_avoided_never_exceeds_baseline(coastal):
    for r in coastal["rows"]:
        if r["eal"] is None:
            continue
        assert 0 <= r["avoided"] <= r["avoided_upper"] + 1e-9
        assert r["avoided_upper"] <= r["eal"] + 1e-9
        assert r["break_even_7%_main"] <= r["break_even_upper_7%_main"] + 1e-9


def test_tail_share_of_the_loss():
    cv, tr = curve(), transfer()
    dc = dc_of(tr, cv)
    share = loss.tail_ratio(dc, IMPACT) / loss.expected_ratio(dc, IMPACT)
    assert 0 < share < 1
    dry = Transfer.from_rungs("X", 9.0, [(p, None) for p in (1.5, 2.5, 3.5, 4.5)])
    assert loss.tail_ratio(dc_of(dry), IMPACT) == 0.0


def test_stress_has_both_readings():
    band = hazard.hazard_band()
    source = df.choose_source(paths.SITE / sites.TRANSFER_CSV)[0]
    rows = loss.stress(band, source)
    shifts = sorted({r["shift_on_1992_m"] for r in rows})
    assert shifts == [0.41, 0.51]
    for r in rows:
        assert "1992 sea level" in r["label"] and "2026 baseline" in r["label"]
