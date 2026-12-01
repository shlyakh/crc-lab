"""C1, FR-2: hazard curves and the low / central / high band at the East River save point, offline.

Reads only committed files under ``src/flood_lab/coastal/data/``. Tests that need the normalised
CHS export are skipped, with the reason, while it is not committed."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from flood_lab.coastal import hazard

FT = 0.3048
NINE = (2, 5, 10, 25, 50, 100, 250, 500, 1000)
HAVE_CHS = (
    all(hazard.chs_path(sp).exists() for sp in hazard.SAVE_POINTS)
    and (hazard.CHS_DIR / "chs_savepoints.csv").exists()
)
needs_chs = pytest.mark.skipif(
    not HAVE_CHS,
    reason="the normalised CHS export (src/flood_lab/coastal/data/chs_swl_<save point>.csv) is "
    "not committed yet",
)


def _toy(shift=0.0):
    return hazard.HazardCurve(
        name="toy",
        source="toy",
        vintage="none",
        return_period_y=np.array([10.0, 100.0, 1000.0]),
        level_m=np.array([1.0, 2.0, 4.0]),
        sea_level_shift_m=shift,
    )


# --- HazardCurve ----------------------------------------------------------------------------


def test_exact_at_knots_and_log_linear_between():
    c = _toy()
    for t, z in zip((10, 100, 1000), (1.0, 2.0, 4.0), strict=True):
        assert c.level(t) == pytest.approx(z, abs=1e-12)
    # halfway in log10(T) between 10 and 100 is sqrt(1000)
    assert c.level(math.sqrt(1000)) == pytest.approx(1.5, abs=1e-12)


def test_return_period_inverts_level():
    c = _toy(0.1)
    for t in (10, 17.3, 100, 450, 1000):
        assert c.return_period(c.level(t)) == pytest.approx(t, rel=1e-12)
    assert c.exceedance(c.level(100)) == pytest.approx(0.01, rel=1e-12)


def test_no_extrapolation_returns_nan_and_flags():
    c = _toy()
    assert math.isnan(c.level(5))
    assert math.isnan(c.level(2000))
    assert not c.covers_return_period(5) and c.covers_return_period(10)
    # below the lowest level: the exceedance is not known, never clamped to 1/10
    assert math.isnan(c.exceedance(0.5))
    assert math.isnan(c.return_period(0.5))
    assert math.isnan(c.exceedance(4.5))
    assert not c.covers_level(0.5) and c.covers_level(1.0)
    got = c.level(np.array([5.0, 10.0, 2000.0]))
    assert np.isnan(got[0]) and got[1] == 1.0 and np.isnan(got[2])


def test_construction_requires_strictly_increasing_levels():
    with pytest.raises(ValueError, match="strictly increasing"):
        hazard.HazardCurve("x", "x", "x", np.array([10.0, 100.0]), np.array([2.0, 2.0]), 0.0)
    with pytest.raises(ValueError, match="strictly increasing"):
        hazard.HazardCurve("x", "x", "x", np.array([100.0, 10.0]), np.array([1.0, 2.0]), 0.0)
    with pytest.raises(ValueError):
        hazard.HazardCurve("x", "x", "x", np.array([10.0]), np.array([1.0, 2.0]), 0.0)


def test_shift_is_applied_once_and_replaced_not_added():
    c = _toy()
    s = c.shifted(0.10)
    assert s.level(100) == pytest.approx(2.10, abs=1e-12)
    assert s.shifted(0.41).level(100) == pytest.approx(2.41, abs=1e-12)
    assert np.array_equal(s.level_m, c.level_m)  # the published levels are kept as published
    assert np.allclose(s.levels_shifted_m, c.level_m + 0.10)


def test_cap_ends_the_curve_at_1000_years():
    c = hazard.HazardCurve(
        "x", "x", "x", np.array([10.0, 100.0, 10000.0]), np.array([1.0, 2.0, 4.0]), 0.0
    )
    capped = c.capped(1000)
    assert capped.return_period_y[-1] == 1000
    assert capped.level(1000) == pytest.approx(c.level(1000), abs=1e-12)
    assert math.isnan(capped.level(1001))


# --- committed published curves -------------------------------------------------------------


def test_planning_curves_are_tagged_and_in_metres():
    curves = hazard.planning_curves()
    k49 = curves["fema_prelim_k49"]
    assert k49.tag == "P"
    assert list(k49.return_period_y) == [10, 50, 100, 500]
    assert k49.level(100) == pytest.approx(10.9 * FT, abs=1e-12)
    assert curves["fema_prelim_k48"].level(500) == pytest.approx(14.3 * FT, abs=1e-12)


def test_noaa_gauge_curve_from_the_committed_file():
    noaa = hazard.noaa_gauge_curve()
    assert noaa.tag == "S"
    assert noaa.return_period_y[0] == pytest.approx(1.01) and noaa.return_period_y[-1] == 100
    # NOAA publishes feet above MHHW; the datum harness takes it to NAVD88
    assert noaa.level(10) == pytest.approx((3.54 + 2.28) * FT, abs=1e-9)


def test_every_curve_strictly_increasing():
    for curve in [*hazard.planning_curves().values(), hazard.noaa_gauge_curve()]:
        assert np.all(np.diff(curve.level_m) > 0), curve.name
        assert np.all(np.diff(curve.return_period_y) > 0), curve.name


def test_low_curve_joins_noaa_below_the_fema_10_year_level():
    low, used = hazard.low_curve()
    k49 = hazard.planning_curves()["fema_prelim_k49"]
    assert np.all(np.diff(low.level_m) > 0)
    assert all(t < 10 for t in used["return_period_y"])
    assert all(z < k49.level_m[0] for z in used["level_m"])
    assert low.level(100) == pytest.approx(k49.level(100), abs=1e-12)
    assert low.return_period_y[-1] == 500


# --- the band -------------------------------------------------------------------------------


def test_fallback_mode_when_chs_absent(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    band = hazard.hazard_band()
    assert band.mode == "fallback"
    for curve in band.curves.values():
        assert "fallback: CHS not available" in curve.name
        assert curve.sea_level_shift_m == 0.10
    k48 = hazard.planning_curves()["fema_prelim_k48"]
    k49 = hazard.planning_curves()["fema_prelim_k49"]
    top = k48 if k48.level(100) > k49.level(100) else k49
    assert band.high.level(100) == pytest.approx(top.level(100) + 0.10, abs=1e-12)
    assert band.low.level(10) == pytest.approx(hazard.noaa_gauge_curve().level(10) + 0.10)
    assert "higher at 100 years" in band.note


def test_load_chs_names_the_missing_file(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="chs_swl_13898.csv"):
        hazard.load_chs("13898")


def test_band_shift_applied_exactly_once(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    band = hazard.hazard_band(shift_m=0.10)
    noaa = hazard.noaa_gauge_curve()
    # fallback low is the NOAA curve: published levels kept, the shift added once on reading
    assert np.array_equal(band.low.level_m, noaa.level_m)
    assert band.low.level(50) == pytest.approx(noaa.level(50) + 0.10, abs=1e-12)
    for curve in band.curves.values():
        assert curve.level(100) - curve.shifted(0.0).level(100) == pytest.approx(0.10, abs=1e-12)
    stress = hazard.hazard_band(shift_m=0.41)
    for key in ("low", "central", "high"):
        got = stress.curves[key].level(100) - band.curves[key].level(100)
        assert got == pytest.approx(0.31, abs=1e-12)


def test_band_never_beyond_the_cap(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    band = hazard.hazard_band()
    for curve in band.curves.values():
        assert curve.return_period_y[-1] <= 1000
        assert math.isnan(curve.level(1500))
    table = band.table(NINE)
    assert [row["return_period_y"] for row in table] == list(NINE)


def test_band_order_at_100_years_is_reported(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    band = hazard.hazard_band()
    order = band.order_at(100)
    # by construction the order is a ranking of the three names; whether it is low <= central
    # <= high is what the data say, reported, not asserted
    assert sorted(order["ranking"]) == ["central", "high", "low"]
    assert isinstance(order["low_le_central_le_high"], bool)


# --- CHS export (skipped until committed) ----------------------------------------------------


@needs_chs
def test_chs_curves_increasing_and_in_m_navd88():
    for sp in hazard.SAVE_POINTS:
        for conf in ("mean", "cl95"):
            c = hazard.load_chs(sp, conf)
            assert np.all(np.diff(c.level_m) > 0)
            assert c.sea_level_shift_m == 0.0


@needs_chs
def test_band_uses_chs_when_present():
    band = hazard.hazard_band()
    assert band.mode == "chs"
    mean = hazard.load_chs(hazard.DEFAULT_SAVE_POINT, "mean").capped(1000)
    assert band.central.level(100) == pytest.approx(mean.level(100) + 0.10, abs=1e-12)
    assert band.central.return_period_y[-1] <= 1000


@needs_chs
def test_chs_against_planning_values():
    rows = hazard.chs_versus_planning()
    assert {(r["save_point"], r["return_period_y"]) for r in rows} == {
        (sp, t) for sp in hazard.PLANNING_SAVE_POINTS for t in (100, 500, 1000)
    }
    for r in rows:
        assert r["flag"] == (abs(r["difference_ft"]) > 0.3)


def test_chs_loader_converts_declared_units_and_refuses_unknown_datum(tmp_path, monkeypatch):
    monkeypatch.setattr(hazard, "CHS_DIR", tmp_path)
    head = "return_period_y,aep,swl_mean,swl_cl95,unit,datum\n"
    (tmp_path / "chs_savepoints.csv").write_text(
        "save_point,lat,lon,depth_m,msl_to_navd88_m,distance_m\n13898,40.7,-73.9,9.5,-0.08,3691\n"
    )
    (tmp_path / "chs_swl_13898.csv").write_text(
        head + "10,0.1,6.0,7.0,ft,NAVD88\n100,0.01,10.0,12.0,ft,NAVD88\n"
    )
    c = hazard.load_chs("13898", "cl95")
    assert c.level(100) == pytest.approx(12.0 * FT, abs=1e-12)
    # MSL goes through CHS's own key for the save point (NAVD88 = MSL + key), not NOAA's offsets
    (tmp_path / "chs_swl_13898.csv").write_text(
        head + "10,0.1,1.0,1.2,m,MSL\n100,0.01,2.0,2.4,m,MSL\n"
    )
    assert hazard.load_chs("13898").level(100) == pytest.approx(2.0 - 0.08, abs=1e-12)
    # MSL at a save point missing from the key, and a datum the harness does not take, refused
    (tmp_path / "chs_swl_11781.csv").write_text(
        head + "10,0.1,1.0,1.2,m,MSL\n100,0.01,2.0,2.4,m,MSL\n"
    )
    with pytest.raises(ValueError, match="11781"):
        hazard.load_chs("11781")
    (tmp_path / "chs_swl_13898.csv").write_text(
        head + "10,0.1,1.0,1.2,m,MLLW\n100,0.01,2.0,2.4,m,MLLW\n"
    )
    with pytest.raises(ValueError, match="MLLW"):
        hazard.load_chs("13898")
    (tmp_path / "chs_swl_13898.csv").write_text(
        head + "10,0.1,1.0,1.2,furlong,NAVD88\n100,0.01,2.0,2.4,furlong,NAVD88\n"
    )
    with pytest.raises(ValueError, match="furlong"):
        hazard.load_chs("13898")


@needs_chs
def test_committed_chs_uses_the_chs_key():
    import csv

    key = hazard.chs_savepoints()
    for sp in hazard.SAVE_POINTS:
        with hazard.chs_path(sp).open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert {r["unit"] for r in rows} == {"m"} and {r["datum"] for r in rows} == {"MSL"}
        row = next(r for r in rows if r["return_period_y"] == "100")
        want = float(row["swl_mean"]) + key[sp]["msl_to_navd88_m"]
        assert hazard.load_chs(sp).level(100) == pytest.approx(want, abs=1e-12)


@needs_chs
def test_default_save_point_is_the_nearest_with_a_curve():
    key = hazard.chs_savepoints()
    assert hazard.DEFAULT_SAVE_POINT == min(hazard.SAVE_POINTS, key=lambda s: key[s]["distance_m"])
    assert hazard.hazard_band().save_point == hazard.DEFAULT_SAVE_POINT
