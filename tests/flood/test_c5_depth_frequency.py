"""C5: depth-frequency curves per site, case and hazard source (coastal FR-6, FR-10)."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from flood_lab import paths
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import hazard, sites
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.coastal.sites import Transfer
from flood_lab.risk import coastal_crc, crc_load


def curve(t=(1.0, 10.0, 100.0, 1000.0), z=(1.0, 2.0, 3.0, 4.0)) -> HazardCurve:
    return HazardCurve("synthetic", "test", "test", np.array(t), np.array(z))


def transfer(ground=2.0, peaks=(1.5, 2.5, 3.5, 4.5), dry_upto=None) -> Transfer:
    rungs = [(p, None if dry_upto is not None and p <= dry_upto else p) for p in peaks]
    return Transfer.from_rungs("X", ground, rungs)


def build(tr, cv, case="unprotected"):
    return df.depth_curve(tr, cv, site="X", case=case, hazard_source="central", transfer_source="t")


# --- the wet case ------------------------------------------------------------------------------


def test_wetting_level_and_probability():
    dc = build(transfer(), curve())
    assert dc.status == "wet"
    assert dc.wetting_level_m == pytest.approx(2.0, abs=1e-6)
    assert dc.t_wet_y == pytest.approx(10.0, rel=1e-6)
    assert dc.p_wet == pytest.approx(0.1, rel=1e-6)
    assert dc.t_end_y == pytest.approx(1000.0)
    assert dc.end_bound == ["1000-year cap"]


def test_fr6_probability_of_wet_read_back_from_crc():
    cv = curve()
    dc = build(transfer(), cv)
    law = coastal_crc.completed(df.crc_curve(dc))
    want = cv.exceedance(dc.wetting_level_m)
    assert abs(coastal_crc.probability_wet(law) - want) <= 1e-6


def test_depths_at_return_periods():
    dc = build(transfer(), curve())
    assert dc.depths[2] == 0.0
    assert dc.depths[100] == pytest.approx(1.0, abs=1e-9)
    assert dc.depths[1000] == pytest.approx(2.0, abs=1e-9)
    values = [dc.depths[t] for t in df.RETURN_PERIODS]
    assert all(b >= a - 1e-12 for a, b in zip(values, values[1:], strict=False))


def test_crc_curve_reproduces_composition_within_a_millimetre():
    cv, tr = curve(), transfer()
    dc = build(tr, cv)
    rng = np.random.default_rng(1)
    u_end = 1 - 1 / dc.t_end_y
    u = rng.uniform(0, u_end, 200)
    got = coastal_crc.read(df.crc_curve(dc), u)
    want = np.array([df.exact_depth(tr, cv, 1 / (1 - x)) for x in u])
    assert np.max(np.abs(got - want)) <= 1e-3


def test_knots_dense_and_at_hazard_and_rung_points():
    cv, tr = curve(), transfer()
    dc = build(tr, cv)
    t = 1 / (1 - np.array(dc.probabilities[1:]))
    for knot in (100.0, 1000.0, cv.return_period(2.5), cv.return_period(3.5)):
        assert np.min(np.abs(t / knot - 1)) < 1e-9
    decades = math.log10(dc.t_end_y / dc.t_wet_y)
    assert len(dc.probabilities) >= 40 * decades
    assert all(b > a for a, b in zip(dc.probabilities, dc.probabilities[1:], strict=False))
    values = dc.values
    assert all(b >= a for a, b in zip(values, values[1:], strict=False))


# --- ends of the curve ---------------------------------------------------------------------------


def test_ladder_top_ends_the_curve():
    dc = build(transfer(peaks=(1.5, 2.5, 3.5)), curve())
    assert dc.t_end_y == pytest.approx(10**2.5, rel=1e-9)
    assert dc.end_bound == ["top of the ladder"]
    assert dc.depths[250] is not None and dc.depths[500] is None and dc.depths[1000] is None
    assert dc.probabilities[-1] == pytest.approx(1 - 10**-2.5, abs=1e-12)


def test_curve_end_ends_the_curve():
    dc = build(transfer(), curve(t=(1.0, 10.0, 500.0), z=(1.0, 2.0, 4.0)))
    assert dc.t_end_y == pytest.approx(500.0)
    assert dc.end_bound == ["last return period of the hazard curve"]
    assert dc.depths[1000] is None


def test_nothing_beyond_cap_or_ladder_top():
    for tr in (transfer(), transfer(peaks=(1.5, 2.5, 3.5))):
        dc = build(tr, curve())
        assert dc.probabilities[-1] <= 1 - 1 / 1000 + 1e-12
        assert max(dc.values) <= tr.depth(tr.top_m) + 1e-9


# --- dry and flagged -----------------------------------------------------------------------------


def test_dry_on_the_whole_ladder_gives_the_bound_and_zero_depths():
    tr = Transfer.from_rungs("X", 5.0, [(p, None) for p in (1.5, 2.5, 3.5, 4.5)])
    dc = build(tr, curve())
    assert dc.status == "dry_to_cap"
    assert dc.wetting_level_m is None and dc.p_wet is None
    assert dc.p_wet_below == pytest.approx(1 / 1000)
    assert all(dc.depths[t] == 0.0 for t in df.RETURN_PERIODS)
    law = coastal_crc.completed(df.crc_curve(dc))
    assert coastal_crc.probability_wet(law) == 0.0


def test_wetting_level_above_the_curve_top_is_dry_to_cap():
    dc = build(transfer(ground=4.2), curve())
    assert dc.status == "dry_to_cap"
    assert dc.wetting_level_m == pytest.approx(4.2, abs=1e-6)
    assert dc.p_wet is None and dc.p_wet_below == pytest.approx(1e-3)


def test_wetting_level_below_the_curve_is_flagged_without_a_number():
    tr = Transfer.from_rungs("X", 0.5, [(p, p) for p in (0.4, 1.5, 2.5, 3.5, 4.5)])
    dc = build(tr, curve())
    assert dc.status == "below_curve"
    assert dc.p_wet is None and dc.p_wet_below is None
    assert all(v is None for v in dc.depths.values())
    assert dc.flags and df.crc_curve(dc) is None


# --- protected case ------------------------------------------------------------------------------


def test_protected_wet_at_design_level_with_a_step():
    cv, tr = curve(), transfer()
    dc = build(tr.protected(2.5), cv, case="protected")
    assert dc.wetting_level_m == pytest.approx(2.5, abs=1e-6)
    assert dc.p_wet == pytest.approx(cv.exceedance(2.5), rel=1e-6)
    law = coastal_crc.completed(df.crc_curve(dc))
    assert abs(coastal_crc.probability_wet(law) - cv.exceedance(2.5)) <= 1e-6
    # the jump to 0.5 m is a step of STEP_GAP
    i = int(np.argmax(np.array(dc.values) > 0))
    assert dc.probabilities[i] - dc.probabilities[i - 1] == pytest.approx(crc_load.STEP_GAP)
    assert dc.values[i] == pytest.approx(0.5, abs=1e-6)


def test_protected_never_deeper_than_unprotected():
    cv, tr = curve(), transfer()
    a = build(tr, cv)
    b = build(tr.protected(2.5), cv, case="protected")
    for t in df.RETURN_PERIODS:
        assert b.depths[t] <= a.depths[t] + 1e-12


def test_out_of_service_probability():
    cv, tr = curve(), transfer()
    dc = build(tr, cv)
    got = df.out_of_service(dc, 0.5)
    assert got["p"] == pytest.approx(cv.exceedance(2.5), rel=1e-4)
    # raised by 0.9 m: depth > 1.4 m, level 3.4 m
    got = df.out_of_service(dc, 0.5, raise_m=0.9)
    assert got["p"] == pytest.approx(cv.exceedance(3.4), rel=1e-4)
    # beyond the depth at the curve's end: a bound, no number
    got = df.out_of_service(dc, 2.5)
    assert got["p"] is None and got["below"] == pytest.approx(1e-3)


# --- choices -------------------------------------------------------------------------------------


def test_source_choice(tmp_path):
    head = ",".join(sites.TRANSFER_COLUMNS)
    rows = [f"bathtub,A,a,2.0,{p},{p},0,0,0,0" for p in (1.5, 2.0, 3.0, 3.5, 4.0, 5.0, 5.5)]
    path = tmp_path / "t.csv"
    path.write_text("\n".join([head, *rows, "sfincs,A,a,2.0,3.5,3.5,0,0,0,0"]) + "\n")
    source, label = df.choose_source(path)
    assert source == "bathtub" and "not finished" in label
    more = [f"sfincs,A,a,2.0,{p},{p},0,0,0,0" for p in (2.0, 3.0, 4.0, 5.0)]
    path.write_text("\n".join([head, *rows, "sfincs,A,a,2.0,3.5,3.5,0,0,0,0", *more]) + "\n")
    assert df.choose_source(path)[0] == "sfincs"


def test_design_levels_exact_feet_to_metres():
    assert df.DESIGN_LEVEL_M == 14.0 * 0.3048
    assert df.RAISED_DESIGN_LEVEL_M == 16.95 * 0.3048


# --- the committed data --------------------------------------------------------------------------


def test_committed_data():
    band = hazard.hazard_band()
    curves = df.build_all(paths.SITE / sites.TRANSFER_CSV, band)
    by = {(c.site, c.case, c.hazard_source): c for c in curves}
    farragut = "S-339711332"
    for source, cv in band.curves.items():
        dc = by[(farragut, "unprotected", source)]
        assert dc.status == "wet"
        law = coastal_crc.completed(df.crc_curve(dc))
        assert abs(coastal_crc.probability_wet(law) - cv.exceedance(dc.wetting_level_m)) <= 1e-6
        pro = by[(farragut, "protected", source)]
        if pro.status == "wet":
            assert pro.wetting_level_m == pytest.approx(df.DESIGN_LEVEL_M, abs=1e-6)
            assert pro.p_wet == pytest.approx(cv.exceedance(df.DESIGN_LEVEL_M), rel=1e-9)
        assert pro.t_end_y <= 1000
    # Water Street is dry on the whole ladder
    for source in band.curves:
        assert by[("S-250386730", "unprotected", source)].status == "dry_to_cap"
    assert ("S-250386730", "protected", "central") not in by


def test_written_json_round_trip(tmp_path):
    band = hazard.hazard_band()
    curves = df.build_all(paths.SITE / sites.TRANSFER_CSV, band)
    out = tmp_path / "c.json"
    df.write(curves, out, transfer_label="transfer function: test")
    doc = json.loads(out.read_text())
    assert doc["transfer_function"] == "transfer function: test"
    assert len(doc["curves"]) == len(curves)
    row = doc["curves"][0]
    for key in ("site", "case", "hazard_source", "transfer_source", "wetting_level_m", "t_end_y"):
        assert key in row
