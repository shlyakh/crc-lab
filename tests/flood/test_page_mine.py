"""The "my building" page's data (flood_lab.page_mine): the 10 m rule, curve inputs, curves file."""

from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

gpd = pytest.importorskip("geopandas")
shapely = pytest.importorskip("shapely")

from flood_lab import page_mine  # noqa: E402
from flood_lab.curves.readers import FOOT_M  # noqa: E402

NEAR_FT = page_mine.NEAR_M / FOOT_M
M = 1 / FOOT_M  # feet in a metre


def _polygons(rows: list[tuple[int, object]]) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {"code": [c for c, _ in rows]}, geometry=[g for _, g in rows], crs="EPSG:2263"
    )


def test_worst_class_within_ten_metres() -> None:
    square = shapely.box(0, 0, 1000, 1000)
    polygons = _polygons([(2, square), (1, shapely.box(2000, 0, 3000, 1000))])
    points = shapely.points(
        [
            (500, 500),  # inside the code-2 square
            (1000 + 5 * M, 500),  # 5 m outside its edge
            (1000 + 15 * M, 500),  # 15 m outside
            (2500, 500),  # inside code 1
        ]
    )
    depth, tidal = page_mine.classes_near(points, polygons, NEAR_FT)
    assert depth.tolist() == [2, 2, 0, 1]
    assert not tidal.any()


def test_worst_class_wins_where_classes_meet() -> None:
    polygons = _polygons(
        [(1, shapely.box(0, 0, 100, 100)), (2, shapely.box(100 + 3 * M, 0, 200, 100))]
    )
    depth, _ = page_mine.classes_near(shapely.points([(50, 50)]), polygons, NEAR_FT)
    assert depth.tolist() == [1]  # 50 ft from the code-2 box: more than 10 m
    depth, _ = page_mine.classes_near(shapely.points([(99, 50)]), polygons, NEAR_FT)
    assert depth.tolist() == [2]


def test_future_high_tides_never_become_a_class() -> None:
    polygons = _polygons([(3, shapely.box(0, 0, 1000, 1000))])
    depth, tidal = page_mine.classes_near(
        shapely.points([(500, 500), (5000, 5000)]), polygons, NEAR_FT
    )
    assert depth.tolist() == [0, 0]
    assert tidal.tolist() == [True, False]


def _pluto(**lot: object) -> pd.DataFrame:
    row = {"bldgclass": "A1", "numbldgs": 1.0, "numfloors": 2.0, "unitsres": 1.0, "bsmtcode": "2"}
    row.update(lot)
    return pd.DataFrame([row], index=pd.Index(["3000010001"], name="bbl"))


def test_curve_inputs_from_pluto() -> None:
    got = page_mine.curve_inputs("3000010001", "N", _pluto())
    assert (got["occ"], got["st"], got["bs"]) == ("RES1", 2, "Y")
    assert got["bs_src"].startswith("PLUTO")  # A-5: PLUTO's code wins where it gives Y or N


def test_curve_inputs_fall_back_to_city_flag_and_stay_empty() -> None:
    got = page_mine.curve_inputs("3000010001", "N", _pluto(bldgclass="O5", numbldgs=2.0))
    assert got["bs"] == "N" and got["bs_src"] == "city subgrade flag"
    assert "tallest" in got["st_src"]
    none = page_mine.curve_inputs("9999999999", "", _pluto())
    assert (none["occ"], none["st"], none["bs"]) == ("", None, "")


def test_unknown_building_class_leaves_occupancy_empty() -> None:
    got = page_mine.curve_inputs("3000010001", "", _pluto(bldgclass="??"))
    assert got["occ"] == ""


CURVES = page_mine.OUT / "curves.json"


@pytest.mark.skipif(not CURVES.exists(), reason="curves.json not built")
def test_every_assigned_curve_is_non_decreasing() -> None:
    """Acceptance 3 rests on this: a higher first floor reads the curve lower, never higher."""
    data = json.loads(CURVES.read_text(encoding="utf-8"))
    assert set(map(str, data["lut"].values())) <= set(data["curves"])
    for ddf, c in data["curves"].items():
        depth, ratio = np.asarray(c["depth_m"]), np.asarray(c["ratio"])
        assert (np.diff(depth) > 0).all(), ddf
        assert (np.diff(ratio) >= 0).all(), ddf


CALC = page_mine.paths.SITE / "mine" / "calc.js"
NODE = shutil.which("node")


def _ratio(curve: dict, ground_m: float, ffh_m: float, basement: str) -> float | None:
    """Rules BD-1..BD-4 and BD-6 of docs/flood/loss-rules.md, as the page states them."""
    if ground_m < 0.05:
        return 0.0
    a = ground_m - ffh_m
    x, r = np.asarray(curve["depth_m"]), np.asarray(curve["ratio"])
    if a < x[0]:
        return float(r[0]) if basement == "Y" else 0.0 if basement == "N" else None
    if a > x[-1]:
        return None
    return float(np.interp(a, x, r))


@pytest.mark.skipif(NODE is None or not CURVES.exists(), reason="needs node and curves.json")
def test_page_calculations_match_python() -> None:
    from flood_lab.curves import hazus

    data = json.loads(CURVES.read_text(encoding="utf-8"))
    occs = sorted({c["occupancy"] for c in data["curves"].values()} | set(data["occupancy"]))
    ids = [(o, s, b) for o in occs for s in (1, 1.5, 2, 3, 4, 5, 7, 12) for b in (True, False)]
    cases = [
        (ddf, g, f, b)
        for ddf in data["curves"]
        for g in (0.0, 0.1016, 0.3048, 0.5, 2.0)
        for f in (-0.5, 0.0, 0.3, 0.9, 2.5)
        for b in ("Y", "N", "")
    ]
    script = (
        "const K=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(0));"
        "const C=d.curves;process.stdout.write(JSON.stringify({"
        "ids:d.ids.map(([o,s,b])=>K.specificOccupancyId(o,s,b)),"
        "r:d.cases.map(([k,g,f,b])=>K.ratioAt(C.curves[k],g,f,b))}))"
    )
    payload = json.dumps({"ids": ids, "cases": cases, "curves": data})
    out = subprocess.run(  # noqa: S603
        [NODE, "-e", script, str(CALC)], input=payload, capture_output=True, text=True, check=True
    )
    got = json.loads(out.stdout)
    assert got["ids"] == [hazus.specific_occupancy_id(o, s, b) for o, s, b in ids]
    for (ddf, g, f, b), r in zip(cases, got["r"], strict=True):
        want = _ratio(data["curves"][ddf], g, f, b)
        assert (r is None) == (want is None), (ddf, g, f, b)
        if want is not None:
            assert r == pytest.approx(want, abs=1e-12), (ddf, g, f, b)


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_correction_csv_parses_with_one_row_per_change() -> None:
    import csv
    import io

    script = (
        "const K=require(process.argv[1]);process.stdout.write(K.correctionCsv("
        "{bin:'3000259',bbl:'3001407501',address:'350 JAY STREET, Brooklyn, NY, USA',"
        "timestamp_utc:'2026-12-06T18:00:00Z',source_note:'measured, \"by tape\"',tier:'screening',"
        "page_version:'mine-1'},[{field:'ffh_ft',public:0.99,corrected:2.5,unit:'ft'},"
        "{field:'basement',public:'N',corrected:'Y',unit:''}]))"
    )
    out = subprocess.run(  # noqa: S603
        [NODE, "-e", script, str(CALC)], capture_output=True, text=True, check=True
    )
    rows = list(csv.DictReader(io.StringIO(out.stdout)))
    assert [r["field"] for r in rows] == ["ffh_ft", "basement"]
    assert rows[0]["address"] == "350 JAY STREET, Brooklyn, NY, USA"
    assert rows[0]["source_note"] == 'measured, "by tape"'
    assert rows[1]["corrected_value"] == "Y"


# --- coastal (page_mine_coastal, rules MC-1 to MC-5) ------------------------------------------

from flood_lab import page_mine_coastal as coastal  # noqa: E402
from flood_lab.coastal import hazard  # noqa: E402


def test_chs_reader_matches_the_coastal_study() -> None:
    """MC-2: the same curve as ``hazard.load_chs`` from the same normalised file."""
    sp = "13850"
    text = hazard.chs_path(sp).read_text()
    key = hazard.chs_savepoints()[sp]["msl_to_navd88_m"]
    for conf in ("mean", "cl95"):
        ours, theirs = coastal.chs_curve(text, key, conf, sp), hazard.load_chs(sp, conf)
        assert np.array_equal(ours.return_period_y, theirs.return_period_y)
        assert np.allclose(ours.level_m, theirs.level_m, rtol=0, atol=1e-12)


def test_grid_holds_the_shown_return_periods() -> None:
    grid = coastal.GRID_Y
    assert grid[0] == 1.0 and grid[-1] == 1000.0
    assert all(t in grid for t in coastal.SHOWN_Y)
    assert list(grid) == sorted(set(grid))


def test_fema_area_prefers_the_one_percent_area_and_keeps_its_highest_bfe() -> None:
    zones = gpd.GeoDataFrame(
        {
            "area": ["0.2pct", "1pct", "1pct"],
            "FLD_ZONE": ["X", "AE", "VE"],
            "STATIC_BFE": [-9999.0, 11.0, 13.0],
        },
        geometry=[
            shapely.box(0, 0, 1000, 1000),
            shapely.box(0, 0, 500, 1000),
            shapely.box(500 + 5 * M, 0, 1000, 1000),
        ],
        crs="EPSG:2263",
    )
    points = shapely.points([(250, 500), (500, 500), (750, 500), (5000, 5000)])
    area, zone, bfe = coastal.fema_near(points, zones, NEAR_FT)
    assert area.tolist() == [1, 1, 1, 0]
    assert bfe == [11.0, 13.0, 13.0, None]  # the second point is within 10 m of both
    assert zone[3] == ""


def test_nearest_save_point() -> None:
    idx, dist = coastal.nearest(
        shapely.points([(0, 0), (100, 0)]), shapely.points([(90, 0), (0, 30)])
    )
    assert idx.tolist() == [1, 0]
    assert dist.tolist() == [30.0, 10.0]


def _eal(curve: dict, levels: list[float], grid: list[float], ground: float, ffh: float, bs: str):
    d = [_ratio(curve, z - ground, ffh, bs) for z in levels]
    if any(x is None for x in d):
        return None
    p = 1 / np.asarray(grid)
    return float(
        np.sum((p[:-1] - p[1:]) * (np.array(d[:-1]) + np.array(d[1:])) / 2) + p[-1] * d[-1]
    )


@pytest.mark.skipif(NODE is None or not CURVES.exists(), reason="needs node and curves.json")
def test_page_coastal_loss_matches_python() -> None:
    data = json.loads(CURVES.read_text(encoding="utf-8"))
    grid = list(coastal.GRID_Y)
    meta = {"grid_y": grid, "shown_y": list(coastal.SHOWN_Y), "cap_y": 1000.0}
    sp = {
        "central": [1.6 + 0.9 * np.log10(t) for t in grid],
        "high": [2.2 + 1.0 * np.log10(t) for t in grid],
    }
    cases = [
        (occ, st, bs, ground, ffh)
        for occ, st in (("RES1", 2), ("RES3B", 3), ("COM1", 1))
        for bs in ("Y", "N")
        for ground in (1.0, 2.5, 4.0, 9.0)
        for ffh in (0.0, 0.6, 1.5)
    ]
    script = (
        "const K=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(0));"
        "process.stdout.write(JSON.stringify(d.cases.map(([o,s,b,g,f])=>K.coastalLoss(d.C,d.meta,d.sp,g,"
        "{occ:o,storeys:s,basement:b,ffhM:f}))))"
    )
    payload = json.dumps({"cases": cases, "C": data, "meta": meta, "sp": sp})
    out = subprocess.run(  # noqa: S603
        [NODE, "-e", script, str(CALC)], input=payload, capture_output=True, text=True, check=True
    )
    from flood_lab.curves import hazus

    for (occ, st, bs, ground, ffh), got in zip(cases, json.loads(out.stdout), strict=True):
        soid = hazus.specific_occupancy_id(occ, st, bs == "Y")
        ddf = data["lut_coastal"].get(soid, data["lut"].get(soid))
        assert got["pick"]["ddf"] == ddf
        curve = data["curves"][str(ddf)]
        for band in ("central", "high"):
            want = _eal(curve, sp[band], grid, ground, ffh, bs)
            assert got["eal"][band] == pytest.approx(want, abs=1e-12), (occ, st, bs, ground, ffh)
        row = got["rows"][1]  # 100 years
        assert row["t"] == 100.0
        assert row["ratio"]["central"] == pytest.approx(
            _ratio(curve, sp["central"][grid.index(100.0)] - ground, ffh, bs), abs=1e-12
        )
