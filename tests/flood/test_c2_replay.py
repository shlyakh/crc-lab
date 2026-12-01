"""C2: the Sandy replay's comparisons (``flood_lab.coastal.sandy_replay``). Offline, synthetic."""

from __future__ import annotations

import math

import numpy as np
import pytest

from flood_lab.coastal import sandy_replay as s
from flood_lab.domain import GRID, Grid


def _filtered(id_, lat, lon, elev, county="Kings County", label="no_label"):
    return {
        "id": id_,
        "label": label,
        "site_number": f"NYKIN{id_:05d}",
        "latitude_dd": lat,
        "longitude_dd": lon,
        "horizontal_datum_name": "NAD83",
        "elev_ft": elev,
        "vertical_datum_name": "NAVD88",
        "height_above_ground": None,
        "hwm_quality_name": "Good: +/- 0.10 ft",
        "environment": "Coastal",
        "hwm_type_name": "Seed line",
        "flag_date": "2012-10-30T00:00:00Z",
        "county_name": county,
    }


#: rows shaped like the STN answers; positions and elevations of four Kings County marks
FILTERED = [
    _filtered(6248, 40.70396, -73.99049, 11.3),
    _filtered(6249, 40.71887, -73.96524, 11.2),
    _filtered(6251, 40.703999, -73.989436, 11.0),
    _filtered(6252, 40.703999, -73.989436, 10.9),
    _filtered(9999, 40.70, -73.97, 11.0, county="Queens County"),
]
RAW = [
    {"id": i, "stillwater": False, "approval": None, "survey_date": None, "elev_ft": "11.3"}
    for i in (6248, 6249, 6251, 6252)
]


@pytest.fixture(scope="module")
def rows():
    return s.county_marks(FILTERED, RAW, "Kings County", s.planning_marks())


def test_planning_file_holds_section_12_2() -> None:
    p = {m["name"]: m for m in s.planning_marks()}
    assert set(p) == {f"HWM-NY-KIN-{n}" for n in (504, 604, 605, 510, 724)}
    assert p["HWM-NY-KIN-504"]["ground_m"] == 2.10 and p["HWM-NY-KIN-510"]["peak_ft"] == 11.24
    assert all(m["tag"] == "P" for m in p.values())
    assert p["HWM-NY-KIN-724"]["use"] is False


def test_outside_and_in_square() -> None:
    w, south, e, n = 0.0, 0.0, 10.0, 10.0
    assert s.outside_m(5, 5, (w, south, e, n)) == 0.0
    assert s.outside_m(-3, 5, (w, south, e, n)) == 3.0
    assert s.outside_m(13, 14, (w, south, e, n)) == 5.0
    assert s.in_square(0, 0, (w, south, e, n)) and not s.in_square(10, 5, (w, south, e, n))


def test_county_rows_reproduce_the_dumbo_finding(rows) -> None:
    assert [r["id"] for r in rows] == [6248, 6249, 6251, 6252]
    by = {r["id"]: r for r in rows}
    assert by[6249]["in_square"] and by[6249]["outside_square_m"] == 0.0
    for i, metres in ((6248, 219), (6251, 130), (6252, 130)):
        assert not by[i]["in_square"]
        assert by[i]["utm_x"] < GRID.west
        assert abs(by[i]["outside_square_m"] - metres) < 1.0
    assert by[6248]["elev_m"] == round(11.3 * 0.3048, 4)
    assert by[6248]["stillwater"] is False and by[6248]["approval"] is None
    names = {r["id"]: r["planning_name"] for r in rows}
    assert names == {
        6248: "HWM-NY-KIN-504",
        6249: "HWM-NY-KIN-510",
        6251: "HWM-NY-KIN-604",
        6252: "HWM-NY-KIN-605",
    }


def test_match_needs_position_and_elevation() -> None:
    planning = [{"name": "A", "peak_ft": 11.0}, {"name": "B", "peak_ft": 10.9}]
    xy = [(0.0, 0.0), (0.0, 0.0)]
    assert s.match_planning(3.0, 3.0, 11.0, planning, xy) == "A"
    assert s.match_planning(3.0, 3.0, 10.88, planning, xy) == "B"
    assert s.match_planning(4.0, 4.0, 11.0, planning, xy) == ""  # 5.7 m away
    assert s.match_planning(0.0, 0.0, 11.1, planning, xy) == ""
    assert s.match_planning(0.0, 0.0, 10.95, planning, xy) == ""  # fits both: not named
    assert s.match_planning(0.0, 0.0, None, planning, xy) == ""


def test_compare_planning_states_the_differences(rows) -> None:
    cmp = {c["planning_name"]: c for c in s.compare_planning(s.planning_marks(), rows)}
    k504 = cmp["HWM-NY-KIN-504"]
    assert k504["matched_id"] == 6248 and not k504["database_in_square"]
    assert not k504["name_confirmed"]
    assert any("outside the square" in f for f in k504["findings"])
    assert any("database has none" in f for f in k504["findings"])
    assert any("'check'; it lies inside" in f for f in cmp["HWM-NY-KIN-510"]["findings"])
    assert cmp["HWM-NY-KIN-510"]["elevation_difference_ft"] == -0.04
    assert cmp["HWM-NY-KIN-724"]["matched_id"] is None  # not in the fixture
    assert not s.planning_agrees(list(cmp.values()))
    agree = [
        {
            "matched_id": 1,
            "name_confirmed": True,
            "planning_in_square": "check",
            "database_in_square": True,
        }
    ]
    assert s.planning_agrees(agree)


def test_model_level_reads_the_cell_or_the_nearest_wet_cell() -> None:
    g = Grid(0.0, 0.0, 50.0, 50.0, 5.0)
    z = np.full((10, 10), np.nan)
    z[2, 3] = 3.2
    at = s.model_level(z, 17.0, 37.0, g)  # cell row 2, col 3
    assert at == {"level_m": 3.2, "used": "the mark's cell", "distance_m": 0.0}
    near = s.model_level(z, 27.0, 37.0, g)  # two cells east: centre 9.5 m away
    assert near["level_m"] == 3.2 and near["distance_m"] == 9.5
    assert "nearest wet cell" in near["used"]
    far = s.model_level(z, 42.0, 12.0, g)
    assert far["level_m"] is None and "dry" in far["used"]
    assert s.model_level(z, -1.0, 5.0, g)["used"] == "outside the model domain"


def test_mark_errors_only_inside() -> None:
    marks = [
        {"id": 1, "in_square": True, "utm_x": GRID.west + 2, "utm_y": GRID.north - 2,
         "elev_m": 3.4, "elev_ft": 11.2, "planning_name": "X"},
        {"id": 2, "in_square": False, "utm_x": GRID.west - 100, "utm_y": GRID.north - 2,
         "elev_m": 3.4, "elev_ft": 11.2, "planning_name": ""},
    ]  # fmt: skip
    z = np.full((GRID.height, GRID.width), np.nan)
    z[0, 0] = 3.55
    out = s.mark_errors(marks, z)
    assert len(out) == 1 and out[0]["error_m"] == 0.15 and out[0]["model_m"] == 3.55


def test_verdict_small_sample_and_full() -> None:
    small = s.verdict([{"id": 1, "error_m": 0.29}, {"id": 2, "error_m": -0.31}])
    assert small["rule"] == "small sample"
    assert small["bias_passed"] is None and small["rmse_passed"] is None
    assert [m["passed"] for m in small["per_mark"]] == [True, False]
    dry = s.verdict([{"id": 1, "error_m": None}])
    assert dry["per_mark"][0]["passed"] is False and dry["rmse_m"] is None
    five = [{"id": i, "error_m": e} for i, e in enumerate([0.1, 0.2, 0.1, 0.2, 0.15])]
    full = s.verdict(five)
    assert full["rule"] == "full" and full["bias_m"] == 0.15 and full["bias_passed"]
    assert full["rmse_m"] == round(math.sqrt(np.mean(np.square([0.1, 0.2, 0.1, 0.2, 0.15]))), 3)
    assert full["rmse_passed"]
    off = s.verdict([{"id": i, "error_m": 0.4} for i in range(5)])
    assert off["bias_passed"] is False and off["rmse_passed"] is False


def test_ground_at_pixel_and_neighbourhood() -> None:
    dem = np.arange(400, dtype=float).reshape(20, 20)
    dem[0, 0] = -9999.0
    g = s.ground_at(dem, 0.0, 20.0, 1.0, 10.5, 9.5, radii=(1.0, 3.0), nodata=-9999.0)
    assert g["pixel_m"] == dem[10, 10]
    assert g["within_1m"]["pixels"] == 5  # the pixel and its four edge neighbours
    assert g["within_1m"]["median_m"] == dem[10, 10]
    assert g["within_1m"]["min_m"] == dem[9, 10] and g["within_1m"]["max_m"] == dem[11, 10]
    corner = s.ground_at(dem, 0.0, 20.0, 1.0, 0.5, 19.5, radii=(1.0,), nodata=-9999.0)
    assert corner["pixel_m"] is None and corner["within_1m"]["pixels"] == 2
    with pytest.raises(ValueError):
        s.ground_at(dem, 0.0, 20.0, 1.0, -1.0, 5.0)


def test_sample_nearest() -> None:
    v = np.array([[1.0, -1e38], [3.0, 4.0]])
    out, inside = s.sample_nearest(
        v, 0.0, 2.0, 1.0, 1.0, np.array([0.5, 1.5, 1.5, 5.0]), np.array([1.5, 1.5, 0.2, 0.5]),
        nodata=-1e38,
    )  # fmt: skip
    assert inside.tolist() == [True, True, True, False]
    assert out[0] == 1.0 and np.isnan(out[1]) and out[2] == 4.0 and np.isnan(out[3])
    filled, _ = s.sample_nearest(v, 0.0, 2.0, 1.0, 1.0, [1.5], [1.5], nodata=-1e38, fill=0.0)
    assert filled[0] == 0.0


def test_cell_depth_and_roof_share() -> None:
    d = s.cell_depth(np.array([[3.0, np.nan], [1.0, 2.0]]), np.array([[1.0, 0.0], [2.0, 2.0]]))
    assert d.tolist() == [[2.0, 0.0], [0.0, 0.0]]
    b = np.zeros((4, 4), bool)
    b[:2, :2] = True
    b[2, 2] = True
    assert s.roof_share(b, 2).tolist() == [[1.0, 0.0], [0.0, 0.25]]


def test_extent_scores() -> None:
    model = np.array([True, True, False, True, False, True])
    motf = np.array([True, False, True, True, False, True])
    read = np.array([True, True, True, True, True, False])
    sc = s.extent_scores(model, motf, read)
    assert (sc["hits"], sc["misses"], sc["false_alarms"]) == (2, 1, 1)
    assert sc["hit_rate"] == round(2 / 3, 4)
    assert sc["false_alarm_share"] == round(1 / 3, 4)
    assert sc["csi"] == 0.5 and sc["cells_read"] == 5
    none = s.extent_scores(np.zeros(3, bool), np.zeros(3, bool), np.ones(3, bool))
    assert none["hit_rate"] is None and none["csi"] is None


def test_motf_in_outline_and_depth_above_ground() -> None:
    motf = np.array([[0.02, 0.5, np.nan], [1.0, np.nan, np.nan]])
    covered = np.array([[True, True, True], [True, True, False]])
    inside = np.array([[True, True, True], [True, True, True]])
    out = s.motf_in_outline(motf, covered, inside)
    assert out["pixels"] == 5 and out["valid"] == 3
    assert out["median_m"] == 0.5 and out["max_m"] == 1.0 and out["share_wet"] == 0.4
    assert s.motf_in_outline(motf, ~covered & False, inside)["median_m"] is None
    assert s.depth_above_ground(None, 2.0) == 0.0
    assert s.depth_above_ground(3.5, 2.89) == 0.61
    assert s.depth_above_ground(2.5, 2.89) == 0.0
