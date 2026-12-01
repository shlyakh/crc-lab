"""C1, FR-1: the datum harness converts MLLW / MHHW / MHW / MSL / STND / NAVD88 and ft / m at The
Battery and Kings Point from NOAA's published datums (committed copies), offline."""

from __future__ import annotations

import itertools

import pytest

from flood_lab.coastal import datums

FT = 0.3048


def test_sandy_peak_mllw_to_navd88():
    assert datums.to_navd88(14.06, "MLLW") == pytest.approx(11.29, abs=0.01)
    # 3.44 m NAVD88, the metric figure of requirements section 3
    assert datums.to_navd88(14.06, "MLLW") * FT == pytest.approx(3.44, abs=0.005)


def test_unit_m_converts_the_offset():
    # 14.06 ft MLLW given in m must give the same height as the ft call, in m
    in_m = datums.to_navd88(14.06 * FT, "MLLW", unit="m")
    assert in_m == pytest.approx(datums.to_navd88(14.06, "MLLW") * FT, abs=1e-12)


def test_tidal_datums_at_the_battery():
    assert datums.to_navd88(0.0, "MHHW") == pytest.approx(2.28, abs=0.005)
    assert datums.to_navd88(0.0, "MSL") == pytest.approx(-0.20, abs=0.005)
    assert datums.to_navd88(0.0, "MLLW") == pytest.approx(-2.77, abs=0.005)
    assert datums.to_navd88(0.0, "NAVD88") == 0.0


@pytest.mark.parametrize("station", datums.STATIONS)
@pytest.mark.parametrize(("datum", "unit"), list(itertools.product(datums.DATUMS, datums.UNITS)))
def test_round_trip_every_datum_and_unit(station, datum, unit):
    for value in (-3.0, 0.0, 2.5, 14.06):
        there = datums.to_navd88(value, datum, station=station, unit=unit)
        back = datums.from_navd88(there, datum, station=station, unit=unit)
        error_m = abs(back - value) * (FT if unit == "ft" else 1.0)
        assert error_m < 0.001
        assert error_m < 1e-9  # in fact exact to rounding


def test_kings_point_uses_its_own_datums():
    offsets = datums.offsets_ft("8516945")
    # NOAA's file for 8516945: MLLW 12.88, NAVD88 17.09 ft above station datum
    assert datums.to_navd88(0.0, "MLLW", station="8516945") == pytest.approx(
        offsets["MLLW"], abs=1e-12
    )
    assert datums.to_navd88(0.0, "MLLW", station="8516945") == pytest.approx(
        12.88 - 17.09, abs=1e-9
    )
    assert datums.to_navd88(0.0, "MLLW", station="8516945") != datums.to_navd88(0.0, "MLLW")


def test_offsets_come_from_the_committed_file():
    import json

    document = json.loads(datums.datums_path("8518750").read_text())
    values = {d["name"]: d["value"] for d in document["datums"]}
    assert datums.offsets_ft("8518750")["MHHW"] == pytest.approx(
        values["MHHW"] - values["NAVD88"], abs=1e-12
    )
    assert datums.epoch("8518750") == "1983-2001"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"datum": "MTL2"},
        {"datum": "MLLW", "station": "9999999"},
        {"datum": "MLLW", "unit": "yd"},
    ],
)
def test_unknown_inputs_raise(kwargs):
    with pytest.raises(ValueError):
        datums.to_navd88(1.0, **kwargs)
    with pytest.raises(ValueError):
        datums.from_navd88(1.0, **kwargs)


def test_unit_conversion_exact():
    assert datums.to_m(1.0, "ft") == 0.3048
    assert datums.to_m(2.0, "m") == 2.0
    assert datums.from_m(0.3048, "ft") == pytest.approx(1.0, abs=1e-15)
    with pytest.raises(ValueError):
        datums.to_m(1.0, "inch")


def test_comparison_with_requirement_constants():
    rows = datums.compare_with_requirements()
    by = {r["quantity"]: r for r in rows}
    assert set(by) == {"MLLW", "MHHW", "MSL"}
    for row in rows:
        assert row["difference_ft"] == pytest.approx(row["noaa_ft"] - row["requirement_ft"])
        assert abs(row["difference_ft"]) <= 0.01  # the plan's stop: datum check off by > 0.01 ft
        assert row["within_0_01_ft"] is True
