"""M7: flow series, return levels, release cases and the GRRR reader, on synthetic inputs.

Offline. One test reads the Open-Meteo Flood API and runs only with FLOOD_M7_NETWORK=1.
"""

from __future__ import annotations

import json
import math
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from flood_lab import net, paths
from flood_lab.mozambique import ewds_fetch as ef
from flood_lab.mozambique import flows as fl
from flood_lab.mozambique import holdout as ho
from flood_lab.mozambique import m7_fetch as mf
from flood_lab.mozambique import release_2026 as rel
from flood_lab.risk import flow_frequency as ff


def _daily(start: date, values: list[float]) -> fl.Series:
    return fl.series([start + timedelta(i) for i in range(len(values))], values)


# ---------------------------------------------------------------------------- series
def test_water_year_runs_october_to_september() -> None:
    assert fl.water_year(date(1999, 10, 1)) == 2000
    assert fl.water_year(date(2000, 9, 30)) == 2000
    assert fl.water_year(date(2000, 2, 27)) == 2000


def test_annual_maxima_take_the_water_year_maximum_and_need_a_full_season() -> None:
    start = date(1997, 10, 1)
    n = (date(2000, 9, 30) - start).days + 1
    q = [10.0] * n
    days = [start + timedelta(i) for i in range(n)]
    q[days.index(date(1998, 2, 3))] = 500.0  # WY 1998
    q[days.index(date(1999, 9, 20))] = 300.0  # WY 1999, outside the season but counted
    q[days.index(date(2000, 1, 5))] = math.nan  # WY 2000: a gap in the season
    m = fl.annual_maxima(fl.series(days, q))
    assert sorted(m) == [1998, 1999]
    assert m[1998] == (500.0, date(1998, 2, 3))
    assert m[1999] == (300.0, date(1999, 9, 20))
    assert fl.maxima_in_season_share(m) == 0.5


def test_peak_and_continuity() -> None:
    s = _daily(date(2013, 1, 1), [1.0, 5.0, 3.0, math.nan, 2.0])
    assert fl.peak(s, date(2013, 1, 1), date(2013, 1, 5)) == (5.0, date(2013, 1, 2))
    assert fl.peak(s, date(2013, 2, 1), date(2013, 2, 5)) is None
    c = fl.continuity(fl.series([date(2013, 1, 1), date(2013, 1, 3)], [1.0, -1.0]))
    assert c["missing_days"] == 1 and c["negative"] == 1 and c["nonfinite"] == 0


def test_compare_flags_the_plan_fallback() -> None:
    w = (date(2000, 2, 26), date(2000, 2, 27))
    assert fl.days_outside(date(2000, 2, 26), *w) == 0
    assert fl.days_outside(date(2000, 2, 20), *w) == -6
    assert fl.days_outside(date(2000, 3, 1), *w) == 3
    ok = fl.compare(1500.0, date(2000, 2, 25), 1000.0, w)
    assert ok == {"ratio": 1.5, "days_outside": -1, "factor_flag": False, "days_flag": False}
    low = fl.compare(3900.0, None, 15800.0, None)
    assert low["factor_flag"] is True and low["days_flag"] is None
    late = fl.compare(1000.0, date(2000, 3, 5), 1000.0, w)
    assert late["days_flag"] is True and late["factor_flag"] is False


def test_gringorten_and_volume() -> None:
    pos = fl.gringorten([3.0, 1.0, 2.0])
    assert pos[0][1] == 3.0 and pos[0][0] == pytest.approx(3.12 / 0.56)
    assert fl.volume_km3([0, 24], [1000.0, 1000.0]) == pytest.approx(0.0864)


# ---------------------------------------------------------------------------- return levels
def test_gev_levels_follow_the_fitted_parameters() -> None:
    x = np.random.default_rng(3).gumbel(2000.0, 800.0, 40)
    r = ff.fit(x, "gev", bootstrap=50)
    loc, scale, c = r["location"], r["scale"], r["shape_crc"]
    for t in ff.RETURN_PERIODS:
        y = -math.log(1 - 1 / t)
        hand = loc + scale * (1 - y**c) / c if abs(c) > 1e-9 else loc - scale * math.log(y)
        lv = r["levels"][str(t)]
        assert lv["value"] == pytest.approx(hand, rel=1e-6)
        assert lv["low"] <= lv["value"] <= lv["high"]
    assert r["levels"]["100"]["extrapolated"] is True  # 100 > 2 x 40
    assert r["levels"]["50"]["extrapolated"] is False


def test_gumbel_levels_and_return_period_round_trip() -> None:
    x = np.random.default_rng(4).gumbel(1000.0, 300.0, 30)
    r = ff.fit(x, "gumbel", bootstrap=20)
    loc, scale = r["location"], r["scale"]
    hand = loc - scale * math.log(-math.log(1 - 1 / 10))
    assert r["levels"]["10"]["value"] == pytest.approx(hand, rel=1e-6)
    assert ff.return_period(x, r["levels"]["10"]["value"], "gumbel") == pytest.approx(10, rel=1e-4)


def test_short_records_are_not_fitted() -> None:
    assert "failed" in ff.fit([1.0, 2.0, 3.0], "gev")


# ---------------------------------------------------------------------------- release cases
def test_release_cases_pass_every_anchor_and_peak_once() -> None:
    for case, (peak, _, src) in rel.CASES.items():
        assert src
        times, q = rel.hydrograph(case)
        assert all(x >= 0 for x in q)
        for a in rel.ANCHORS:
            assert q[times.index(a.when)] == pytest.approx(peak if a.flow is None else a.flow)
        s = rel.summary(case)
        assert s["peak_m3s"] == peak
        assert s["peak_utc"] == "2026-01-16T00:00Z"
        assert s["steps_at_peak"] == 1  # the peak is one instant, never held
        assert s["tag"] == "inferred from official statements"
    assert [rel.CASES[c][0] for c in ("low", "central", "high")] == [10000.0, 14000.0, 17000.0]
    assert rel.CASES["sensitivity_15000"][0] == 15000.0


def test_release_anchors_are_the_reported_points() -> None:
    got = {(a.when.day, a.when.month): a.flow for a in rel.ANCHORS}
    assert got[(12, 1)] == 1000.0 and got[(14, 1)] == 8000.0
    assert got[(18, 1)] == 5000.0 and got[(19, 1)] == 6500.0 and got[(21, 1)] == 3000.0
    assert 1000.0 <= got[(1, 2)] <= 3000.0
    assert all(a.tag in ("S", "L", "I", "P") and a.source for a in rel.ANCHORS)
    assert rel.ANCHORS[0].when == datetime(2026, 1, 12, 12, tzinfo=UTC)


# ---------------------------------------------------------------------------- fetchers
def _hold(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    net.write_json(
        net.sidecar(path),
        {
            "url": "test",
            "sha256": net.sha256(path),
            "bytes": len(payload),
            "retrieved_at": "",
            "last_modified": "",
            "etag": "",
        },
    )


def test_glofas_cells_rank_by_mean_and_keep_east_of_a_dam(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    answers = [
        {"latitude": -23.975, "longitude": 32.125, "daily": {"river_discharge": [900.0, 900.0]}},
        {"latitude": -23.975, "longitude": 32.325, "daily": {"river_discharge": [300.0, 340.0]}},
        {"latitude": -23.975, "longitude": 32.325, "daily": {"river_discharge": [1.0, 1.0]}},
        {"latitude": -23.925, "longitude": 32.225, "daily": {"river_discharge": [5.0, None]}},
    ]
    _hold(mf.folder() / "glofas_v4" / "cells_x.json", json.dumps(answers).encode())
    cells = mf.glofas_cells("x", 32.1615, -23.9065, live=False, east_of=32.1615)
    assert [(c["lat"], c["lon"]) for c in cells] == [(-23.975, 32.325), (-23.925, 32.225)]
    assert cells[0]["mean_m3s"] == pytest.approx(320.0)
    everything = mf.glofas_cells("x", 32.1615, -23.9065, live=False)
    assert everything[0]["lon"] == 32.125


def test_grrr_chunks_decode_and_the_row_search_finds_a_basin(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from numcodecs import Blosc, VLenUTF8

    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    blosc = {"id": "blosc", "cname": "lz4", "clevel": 5, "shuffle": 1, "blocksize": 0}
    store = "reanalysis/streamflow.zarr"
    ids = np.array([f"hybas_{i:010d}" for i in range(6)], dtype="<U16")
    meta = {
        "metadata": {
            "gauge_id/.zarray": {
                "shape": [6],
                "chunks": [2],
                "dtype": "<U16",
                "compressor": blosc,
                "filters": None,
            },
        }
    }
    _hold(mf._grrr_path(f"{store}/.zmetadata"), json.dumps(meta).encode())
    codec = Blosc(cname="lz4", clevel=5, shuffle=1)
    for c in range(3):
        _hold(
            mf._grrr_path(f"{store}/gauge_id/{c}"), codec.encode(ids[2 * c : 2 * c + 2].tobytes())
        )
    assert mf.grrr_row("hybas_0000000004", live=False) == 4
    assert mf.grrr_row("hybas_0000000000", live=False) == 0
    assert mf.grrr_row("hybas_0000000009", live=False) is None
    vmeta = {"compressor": blosc, "filters": [{"id": "vlen-utf8"}], "dtype": "|O"}
    raw = codec.encode(VLenUTF8().encode(np.array(["a", "bc"], dtype=object)))
    assert list(mf._decode(raw, vmeta)) == ["a", "bc"]


# ---------------------------------------------------------------------------- hold-out
def test_m7_hold_out_roots_and_modules(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    roots = [str(r) for r in ho.holdout_roots()]
    assert str(tmp_path / "mozambique" / "m7" / "holdout_2026") in roots
    data = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m7"
    assert str(data / "holdout_2026") in roots
    assert str(paths.ROOT / "site" / "flood" / "tests" / "records" / "m7.json") in roots
    assert "flood_lab.mozambique.release_2026" in ho.HOLDOUT_MODULES
    assert "flood_lab.checks.m7_flow_forcing" in ho.HOLDOUT_MODULES
    assert not ho.is_holdout(data / "m7_hydrographs_2013.csv")


def test_m7_site_files_about_2026_sit_under_holdout() -> None:
    data = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m7"
    figures = paths.DOCS / "figures" / "m7"
    stray = [
        f
        for root in (data, figures)
        if root.exists()
        for f in root.rglob("*")
        if f.is_file() and "2026" in f.name and ho.HOLDOUT_DIR not in f.parts
    ]
    assert stray == []


def test_non_holdout_flow_modules_name_no_2026() -> None:
    for name in ("flows.py", "m7_fetch.py"):
        text = (paths.ROOT / "src" / "flood_lab" / "mozambique" / name).read_text("utf-8")
        assert "2026-01" not in text  # no 2026 event dates outside the hold-out modules


# ---------------------------------------------------------------------------- EWDS requests
def _fields(body: dict) -> int:
    """Days a request asks for: one field per day (the EWDS costing endpoint, 18 Dec 2026)."""
    n = 0
    for y in body["year"]:
        for m in body["month"]:
            for d in body["day"]:
                try:
                    date(int(y), int(m), int(d))
                except ValueError:
                    continue
                n += 1
    return n


def test_ewds_requests_use_only_the_published_values_and_stay_under_500_fields() -> None:
    bodies = [ef.request(y) for y in ef.plan()] + [ef.request_v4_2026()]
    for body in bodies:
        assert body["hydrological_model"] == ["lisflood"]
        assert body["product_type"] == ["consolidated"]
        assert body["timespan"] == ["time_mean"]
        assert body["variable"] == ["average_river_discharge_in_the_last_24_hours"]
        assert body["system_version"][0] in ("version_4_0", "version_5_0")
        n, w, s, e = body["area"]
        assert n > s and e > w
        assert _fields(body) <= 500
    assert ef.request_v4_2026()["system_version"] == ["version_4_0"]
    assert len(ef.plan()) + 1 <= ef.CAP


def test_ewds_plan_covers_every_wet_season_once() -> None:
    years = [int(y) for pair in ef.PAIRS for y in pair]
    assert years == list(range(1980, 2026))
    assert set(ef.SEASON_MONTHS) == {"10", "11", "12", "01", "02", "03", "04"}
    # Combomune, below Massingir and Chókwè lie inside the box
    n, w, s, e = ef.AREA
    for lat, lon in ((-23.50, 32.47), (-23.91, 32.16), (-24.52, 33.00)):
        assert s < lat < n and w < lon < e


def test_ewds_files_with_the_last_year_sit_under_the_holdout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    assert ho.is_holdout(ef.target(ef.TEST))
    assert ho.is_holdout(ef.target(ef.V4_2026, "version_4_0"))
    assert not ho.is_holdout(ef.target(ef.PAIRS[10]))
    for f in (ef.target(ef.TEST), ef.target(ef.PAIRS[0])):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"")
    assert ef.files() == [ef.target(ef.PAIRS[0])]
    assert len(ef.files(held_out=True)) == 2


def test_ewds_fetch_submits_once_and_never_retries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import sys
    import types

    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    seen: dict = {}

    class Failing:
        def __init__(self, **kw: object) -> None:
            seen["kw"] = kw

        def retrieve(self, name: str, body: dict) -> None:
            seen["calls"] = seen.get("calls", 0) + 1
            raise RuntimeError("403 User is disabled")

    monkeypatch.setitem(sys.modules, "cdsapi", types.SimpleNamespace(Client=Failing))
    with pytest.raises(RuntimeError, match="User is disabled"):
        ef.main(["--all"])
    assert seen["calls"] == 1
    assert seen["kw"]["retry_max"] == 1 and seen["kw"]["delete"] is False
    log = [json.loads(x) for x in ef.log_path().read_text("utf-8").splitlines()]
    assert [x["event"] for x in log] == ["submit_error"]
    assert "key" not in json.dumps(log).lower()


# ---------------------------------------------------------------------------- network (opt-in)
@pytest.mark.skipif(os.environ.get("FLOOD_M7_NETWORK") != "1", reason="set FLOOD_M7_NETWORK=1")
def test_open_meteo_answers_with_daily_discharge(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path))
    path, days, q = mf.glofas_series(
        -23.575, 32.425, "consolidated_v4", "2000-02-20", "2000-02-28", live=True, held_out=False
    )
    assert len(days) == 9 and all(v is not None for v in q)


def test_q14_forces_each_event_by_v5_only_within_a_factor_of_2() -> None:
    from flood_lab.checks.m7_flow_forcing import elefantes_forcing

    fb = [
        {
            "event": "2000",
            "point": "elefantes",
            "version": "glofas_v5",
            "ratio": 0.13,
            "glofas_peak_m3s": 2060.0,
            "reported_m3s": 15800.0,
            "reported_is": "inflow",
        },
        {
            "event": "2000",
            "point": "elefantes",
            "version": "glofas_v4",
            "ratio": 1.0,
            "glofas_peak_m3s": 15800.0,
            "reported_m3s": 15800.0,
            "reported_is": "inflow",
        },
    ]
    days = [
        {
            "event": "2013",
            "day": "2013-01-22",
            "source": "glofas_v5",
            "ratio": 1.9,
            "modelled_m3s": 2280.0,
            "reported_m3s": 1200.0,
        },
        {
            "event": "2013",
            "day": "2013-01-23",
            "source": "glofas_v5",
            "ratio": 2.56,
            "modelled_m3s": 3250.0,
            "reported_m3s": 1270.0,
        },
        {
            "event": "2026",
            "day": "2026-01-14",
            "source": "glofas_v5",
            "ratio": 1.03,
            "modelled_m3s": 8238.0,
            "reported_m3s": 8000.0,
        },
        {
            "event": "2026",
            "day": "2026-01-14",
            "source": "grrr",
            "ratio": 9.0,
            "modelled_m3s": 72000.0,
            "reported_m3s": 8000.0,
        },
    ]
    got = {x["event"]: x["forcing"] for x in elefantes_forcing(fb, days)}
    # v4.0 and other sources never decide; one v5.0 day outside the factor is enough
    assert got == {"2000": "release figures", "2013": "release figures", "2026": "glofas_v5"}
