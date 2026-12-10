"""W1 and W2 (docs/flood/citywide_implementation_plan.md): the citywide engine.

Parity (WR-6): ``site/flood/mine/calc.js`` run through node on a sample of at least 500 buildings
drawn with a fixed seed from the committed per-building records, stratified by occupancy group,
basement and depth class, gives the same per-storm ratios and reasons as Python within 1e-9
(amendment A-4: high ratios for class 1 only; the page leaves class 2 open-ended).
"""

from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

from flood_lab.citywide import engine
from flood_lab.curves.hazus import specific_occupancy_id as soid

MINE = engine.MINE
CALC = engine.paths.SITE / "mine" / "calc.js"
NODE = shutil.which("node")
HAVE = (MINE / "curves.json").exists() and (MINE / "b").exists()
SEED = 20261210
PER_STRATUM = 25
EXTRA = 25
TOL = 1e-9


# --- the sample ----------------------------------------------------------------------------------


def sample(records: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Up to ``PER_STRATUM`` buildings per (occupancy group, basement, deepest class) and
    ``EXTRA`` each with future high tides, no first-floor height, no storeys, falling classes and
    a storm-tide save point; fixed seed."""
    rng = np.random.default_rng(seed)
    grp = engine.occupancy_group(records["occ"]).replace("", "unknown")
    deepest = records[[f"c_{k}" for k in range(4)]].max(axis=1)
    picked: list[int] = []
    for _, idx in records.groupby([grp, records["bs"], deepest]).groups.items():
        idx = np.asarray(sorted(idx))
        picked += rng.choice(idx, size=min(PER_STRATUM, len(idx)), replace=False).tolist()
    c = records[["c_0", "c_1", "c_3"]].to_numpy()
    extras = {
        "tidal": records["t_3"] == 1,
        "no_ffh": engine.measured(records["zg"]).isna(),
        "no_storeys": records["st"].isna(),
        "falling": pd.Series((np.diff(c, axis=1) < 0).any(axis=1), index=records.index),
        "coastal": records["sp"] != "",
    }
    for mask in extras.values():
        idx = np.flatnonzero(mask.to_numpy())
        picked += rng.choice(idx, size=min(EXTRA, len(idx)), replace=False).tolist()
    return records.iloc[sorted(set(picked))].reset_index(drop=True)


@pytest.fixture(scope="module")
def drawn() -> tuple[pd.DataFrame, dict]:
    if not HAVE:
        pytest.skip("site/flood/data/mine not built")
    records = engine.read_records()
    return sample(records), engine.read_curves()


def _node(script: str, payload: dict) -> object:
    out = subprocess.run(  # noqa: S603
        [NODE, "-e", script, str(CALC)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


def test_sample_covers_the_strata(drawn) -> None:
    s, _ = drawn
    assert len(s) >= 500
    grp = engine.occupancy_group(s["occ"]).replace("", "unknown")
    assert set(grp) == {"residential", "commercial", "industrial", "other", "unknown"}
    assert set(s["bs"]) == {"Y", "N"}
    for k in range(4):
        assert set(s[f"c_{k}"]) == {0, 1, 2}


def _payload(s: pd.DataFrame, storm: pd.DataFrame) -> list:
    items = []
    for i in range(len(s)):
        r = s.iloc[i]
        rec = {"c": [int(r[f"c_{k}"]) for k in range(4)]}
        if any(int(r[f"t_{k}"]) for k in range(4)):
            rec["t"] = [int(r[f"t_{k}"]) for k in range(4)]
        f = storm["ffh_m"].iat[i]
        inputs = {
            "occ": r["occ"] or "",
            "storeys": None if pd.isna(r["st"]) else float(r["st"]),
            "basement": r["bs"],
            "ffhM": None if np.isnan(f) else float(f),
        }
        items.append([rec, inputs])
    return items


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_rain_per_storm_matches_the_page(drawn) -> None:
    s, curves = drawn
    storm = engine.rain_per_storm(s, curves)
    meta = engine.read_meta()
    script = (
        "const K=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(0));"
        "process.stdout.write(JSON.stringify(d.items.map(([rec,i])=>K.lossRows(d.C,d.meta,rec,i))))"
    )
    got = _node(script, {"items": _payload(s, storm), "C": curves, "meta": meta})
    checked = {"low": 0, "high": 0, "why": 0, "open": 0, "tidal": 0}
    for i, rows in enumerate(got):
        for k, sid in enumerate(engine.SCENARIOS):
            js = rows[k]
            stem = f"rain_{engine.STEM[sid]}"
            cls = int(storm[f"{stem}_class"].iat[i])
            assert js["cls"] == cls
            low, high = storm[f"{stem}_ratio_low"].iat[i], storm[f"{stem}_ratio_high"].iat[i]
            why = storm[f"{stem}_why"].iat[i]
            where = (s["bin"].iat[i], sid)
            assert (js["low"] is None) == bool(np.isnan(low)), where
            if js["low"] is not None:
                assert abs(js["low"] - low) <= TOL, where
            checked["low"] += 1
            if cls == 2:
                # the page reaches its open end only where it reads the curve at all
                read = js["low"] is not None or js["why"] == "outside the curve"
                assert js["high"] is None and js["openEnded"] is read, where
                checked["open"] += 1
            else:
                assert (js["high"] is None) == bool(np.isnan(high)), where
                if js["high"] is not None:
                    assert abs(js["high"] - high) <= TOL, where
                checked["high"] += 1
            if why == engine.TIDAL_WHY:
                assert js["tidal"] is True and js["why"] == "" and cls == 0, where
                checked["tidal"] += 1
            else:
                assert js["why"] == why, where
                checked["why"] += 1
    assert checked["open"] > 0 and checked["tidal"] > 0


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_storm_tide_rows_match_the_page(drawn) -> None:
    """The storm-tide rows shown (1 in 10, 100, 500 years, central) equal ``coastalLoss``'s."""
    s, curves = drawn
    s = s[(s["fz"] > 0) & (s["sp"] != "")].reset_index(drop=True)
    coast = engine.coast_per_year(s, curves, bands=("central",))
    meta = engine.read_meta()["coastal"]
    docs = engine.read_save_points(s["sp"])
    ffh = engine.ffh_m(s)
    ground = engine.ground_m(s)
    items = [
        [
            s["sp"].iat[i],
            None if np.isnan(ground[i]) else float(ground[i]),
            {
                "occ": s["occ"].iat[i] or "",
                "storeys": None if pd.isna(s["st"].iat[i]) else float(s["st"].iat[i]),
                "basement": s["bs"].iat[i],
                "ffhM": None if np.isnan(ffh[i]) else float(ffh[i]),
            },
        ]
        for i in range(len(s))
    ]
    script = (
        "const K=require(process.argv[1]);const d=JSON.parse(require('fs').readFileSync(0));"
        "process.stdout.write(JSON.stringify(d.items.map(([sp,g,i])=>"
        "K.coastalLoss(d.C,d.meta,d.docs[sp],g,i))))"
    )
    got = _node(script, {"items": items, "C": curves, "meta": meta, "docs": docs})
    assert len(got) >= EXTRA
    for i, out in enumerate(got):
        if out["why"] == "ground elevation not measured":
            assert coast["coast_why"].iat[i] == out["why"]
            continue
        assert str(out["pick"].get("ddf", "")) == coast["coast_curve_id"].iat[i]
        for row in out["rows"]:
            want = coast[f"coast_ratio_{int(row['t'])}"].iat[i]
            js = row["ratio"]["central"]
            assert (js is None) == bool(np.isnan(want)), (s["bin"].iat[i], row["t"])
            if js is not None:
                assert abs(js - want) <= TOL


# --- unit rules on a toy curve (offline, no data) -----------------------------------------------

TOY = {
    "class_depth_m": {"1": [0.1016, 0.3048], "2": [0.3048, None]},
    "lut": {soid("RES1", 2, True): 1, soid("RES1", 2, False): 2},
    "lut_coastal": {},
    "curves": {
        "1": {"depth_m": [-1.0, 0.0, 1.0, 2.0], "ratio": [0.1, 0.2, 0.4, 0.5]},
        "2": {"depth_m": [-1.0, 0.0, 1.0, 2.0], "ratio": [0.0, 0.1, 0.3, 0.4]},
    },
}


def _toy(**over) -> pd.DataFrame:
    rec = {"c": [0, 0, 0, 0], "bbl": "3000010001", "zg": 10.0, "zf": 11.0, "occ": "RES1"}
    rec.update({"st": 2, "bs": "Y"})
    rec.update(over)
    return engine.frame({"3000001": rec})


def test_class_two_high_end_is_two_feet() -> None:
    assert engine.CLASS2_HIGH_M == pytest.approx(2 * 0.3048)
    assert engine.CLASS2_HIGH_SENS_M == pytest.approx(3 * 0.3048)
    storm = engine.rain_per_storm(_toy(c=[2, 2, 2, 2], zf=10.0), TOY)
    # first floor at grade: 0.6096 m above the floor on curve 1 (0.2 + 0.2 x 0.6096)
    assert storm["rain_limited_current_ratio_high"].iat[0] == pytest.approx(0.2 + 0.2 * 0.6096)
    assert storm["rain_limited_current_depth_high_m"].iat[0] == pytest.approx(0.6096)


def test_tidal_without_class_is_not_rain() -> None:
    storm = engine.rain_per_storm(_toy(c=[0, 0, 0, 0], t=[0, 0, 0, 1]), TOY)
    assert storm["rain_extreme_2080_ratio_low"].iat[0] == 0
    assert storm["rain_extreme_2080_why"].iat[0] == engine.TIDAL_WHY
    year = engine.rain_per_year(storm)
    assert year["rain_eal_ratio_low"].iat[0] == 0


def test_reasons_follow_the_page_order() -> None:
    no_floor = engine.rain_per_storm(_toy(c=[1, 0, 0, 0], zf=0.0, occ=""), TOY)
    assert no_floor["rain_limited_current_why"].iat[0] == "floor height above grade not known"
    no_occ = engine.rain_per_storm(_toy(c=[1, 0, 0, 0], occ=""), TOY)
    assert no_occ["rain_limited_current_why"].iat[0] == "occupancy not known"
    assert np.isnan(no_occ["rain_limited_current_ratio_low"].iat[0])
    deep_floor = engine.rain_per_storm(_toy(c=[1, 0, 0, 0], zf=-10.0, zg=20.0), TOY)
    assert deep_floor["rain_limited_current_why"].iat[0] == "outside the curve"


def test_basement_below_the_curve() -> None:
    high_floor = {"zg": 10.0, "zf": 10.0 + 2.0 / 0.3048}  # 2 m: below the toy curve's -1 m
    y = engine.rain_per_storm(_toy(c=[1, 0, 0, 0], bs="Y", **high_floor), TOY)
    n = engine.rain_per_storm(_toy(c=[1, 0, 0, 0], bs="N", **high_floor), TOY)
    assert y["rain_limited_current_ratio_low"].iat[0] == pytest.approx(0.1)
    assert n["rain_limited_current_ratio_low"].iat[0] == 0


# --- W2: per year -------------------------------------------------------------------------------


def test_wet_only_at_extreme_is_trapezoid_plus_tail() -> None:
    """Amendment A-1: d x (0.5 x 0.09 + 0.01) = 0.055 d under section 6, not the tail alone."""
    storm = engine.rain_per_storm(_toy(c=[0, 0, 0, 1]), TOY)
    d = storm["rain_extreme_2080_ratio_low"].iat[0]
    assert d > 0
    year = engine.rain_per_year(storm)
    assert year["rain_eal_ratio_low"].iat[0] == pytest.approx(0.055 * d, rel=1e-12)
    # Atlas 14 has the same tail and the same last interval end
    assert year["rain_eal_ratio_low_atlas14"].iat[0] == pytest.approx(
        d * (0.5 * (0.055 - 0.01) + 0.01), rel=1e-12
    )


def test_dry_building_has_no_loss() -> None:
    year = engine.rain_per_year(engine.rain_per_storm(_toy(zf=0.0, occ=""), TOY))
    for col in ("rain_eal_ratio_low", "rain_eal_ratio_high", "rain_eal_ratio_low_atlas14"):
        assert year[col].iat[0] == 0
    assert year["rain_eal_why"].iat[0] == ""


def test_all_points_by_hand() -> None:
    storm = engine.rain_per_storm(_toy(c=[1, 1, 2, 2]), TOY)
    r1 = storm["rain_limited_current_ratio_low"].iat[0]
    r2 = storm["rain_extreme_2080_ratio_low"].iat[0]
    want = 0.3 * r1 / 2 + 0.1 * r1 + 0.09 * (r1 + r2) / 2 + 0.01 * r2
    year = engine.rain_per_year(storm)
    assert year["rain_eal_ratio_low"].iat[0] == pytest.approx(want, rel=1e-12)


def test_falling_class_is_carried_forward() -> None:
    falling = engine.rain_per_storm(_toy(c=[2, 1, 0, 1]), TOY)
    steady = engine.rain_per_storm(_toy(c=[2, 2, 0, 2]), TOY)
    a, b = engine.rain_per_year(falling), engine.rain_per_year(steady)
    assert bool(a["rain_class_carried"].iat[0]) and not bool(b["rain_class_carried"].iat[0])
    assert a["rain_eal_ratio_low"].iat[0] == b["rain_eal_ratio_low"].iat[0]
    assert falling["rain_moderate_current_class"].iat[0] == 1  # per storm stays as mapped


def test_baseline_is_at_least_atlas14_everywhere(drawn) -> None:
    s, curves = drawn
    year = engine.rain_per_year(engine.rain_per_storm(s, curves))
    for end in ("low", "high"):
        a, b = year[f"rain_eal_ratio_{end}"], year[f"rain_eal_ratio_{end}_atlas14"]
        both = a.notna() & b.notna()
        assert both.sum() > 400
        assert (a[both] >= b[both] - 1e-15).all()
        assert (a.isna() == b.isna()).all()


def test_storm_tide_per_year_is_crc_ground_expectation(drawn) -> None:
    from flood_lab.coastal.buildings_loss import ground_points
    from flood_lab.risk import coastal_crc

    s, curves = drawn
    s = s[(s["fz"] > 0) & (s["sp"] != "")].reset_index(drop=True)
    coast = engine.coast_per_year(s, curves, bands=("central",))
    meta = engine.read_meta()["coastal"]
    grid = np.asarray(meta["grid_y"], float)
    docs = engine.read_save_points(s["sp"])
    ffh, ground = engine.ffh_m(s), engine.ground_m(s)
    compared = 0
    for i in range(len(s)):
        got = coast["coast_eal_ratio"].iat[i]
        if np.isnan(got):
            assert coast["coast_why"].iat[i] != ""
            continue
        depth = np.maximum(np.asarray(docs[s["sp"].iat[i]]["central"]) - ground[i], 0.0)
        if depth[0] > 0:
            continue  # wet at 1 year: CRC needs the supplied lower end (completed_from_supplied)
        c = curves["curves"][coast["coast_curve_id"].iat[i]]
        pts = [[x, r] for x, r in zip(c["depth_m"], c["ratio"], strict=True)]
        g = ground_points(pts, ffh[i], s["bs"].iat[i], engine.WET_M)
        want = coastal_crc.ground_expectation(g, 1 - 1 / grid, depth)
        assert got == pytest.approx(want, abs=1e-12)
        compared += 1
    assert compared >= 20
