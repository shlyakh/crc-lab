"""Mozambique stage M8, steps 1 to 3: offline tests of the SFINCS set-up and its outputs.

Known answers: a still-water case (flat water over known terrain), Manning's uniform-flow depth
on a tilted plane (the solver itself is run on that plane by the M8 check), a water balance that
closes, durations that never exceed the event length (FR-17), and FR-16: no input of the build or
the timing run lies under a 2026 hold-out root, and the builder refuses one that does.
"""

from __future__ import annotations

import importlib.util
import json
import math
from datetime import timedelta
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from flood_lab import paths
from flood_lab.mozambique import holdout as ho
from flood_lab.mozambique import sfincs_setup as ss

BUILDER = paths.ROOT / "src" / "flood_lab" / "mozambique" / "sfincs_builder.py"


def _builder():
    spec = importlib.util.spec_from_file_location("m8_builder", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------- synthetic wave
def test_wave_starts_at_base_and_peaks_once_at_its_time() -> None:
    w = ss.Wave("x", 100.0, 10_000.0, 5 * 86400.0, 3.0)
    t = np.arange(0.0, 20 * 86400.0 + 1, 3600.0)
    q = ss.synthetic_hydrograph(t, w)
    assert q[0] == pytest.approx(100.0)
    assert q.max() == pytest.approx(10_000.0)
    assert t[int(np.argmax(q))] == pytest.approx(5 * 86400.0)
    d = np.diff(q)
    rising, falling = d[: int(np.argmax(q))], d[int(np.argmax(q)) :]
    assert np.all(rising >= 0) and np.all(falling <= 0)
    assert np.all(q >= 100.0)


def test_wave_rejects_peak_below_base() -> None:
    with pytest.raises(ValueError):
        ss.Wave("x", 500.0, 100.0, 1.0, 1.0)


def test_volume_of_linear_series() -> None:
    assert ss.volume_linear([0, 10, 20], [0, 10, 0]) == pytest.approx(100.0)


# ---------------------------------------------------------------------------- channel bed
def test_bed_is_surface_less_depth_and_never_rises() -> None:
    surface = np.array([80.0, 79.0, 79.5, 70.0, 60.0])
    bed = ss.channel_bed(surface, 6.5)
    assert bed[0] == pytest.approx(73.5)
    assert np.all(np.diff(bed) <= 0)
    assert np.all(bed <= surface - 6.5 + 1e-9)


def test_bed_floor_cuts_depth_within_range() -> None:
    surface = np.array([20.0, 10.0, 6.0, 5.0])
    bed = ss.channel_bed(surface, 6.5, floor_m=0.0, min_depth_m=4.0)
    assert np.all(bed >= 0.0)
    depth = surface - bed
    assert np.all(depth >= 4.0 - 1e-9) and np.all(depth <= 6.5 + 1e-9)


def test_tributary_bed_not_below_main_stem_at_the_confluence() -> None:
    out = ss.join_bed(40.0, np.array([60.0, 50.0, 35.0]))
    assert out[-1] == 40.0 and np.all(np.diff(out) <= 0)


# ---------------------------------------------------------------------------- weirs
def test_densify_keeps_ends_and_spacing() -> None:
    xy = np.array([[0.0, 0.0], [250.0, 0.0], [250.0, 95.0]])
    pts = ss.densify(xy, 100.0)
    assert np.allclose(pts[0], xy[0]) and np.allclose(pts[-1], xy[-1])
    assert np.max(np.hypot(*np.diff(pts, axis=0).T)) <= 100.0 + 1e-9


def test_crest_per_vertex_follows_a_sloping_ridge() -> None:
    # terrain: a ridge 3 m above a plain that falls 1 m per 100 m eastwards; the crest along the
    # ridge must fall with it (one level per line would sit below the ground at one end)
    def sample_max(x: float, y: float, r: float) -> float:
        return 50.0 - x / 100.0 + 3.0

    pts = ss.densify(np.array([[0.0, 0.0], [1000.0, 0.0]]), 100.0)
    z = ss.crest_per_vertex(pts, sample_max, 45.0)
    assert z[0] == pytest.approx(53.0) and z[-1] == pytest.approx(43.0)


def test_crest_fills_a_vertex_with_no_terrain() -> None:
    vals = iter([10.0, float("nan"), 12.0])
    z = ss.crest_per_vertex(np.zeros((3, 2)), lambda x, y, r: next(vals), 45.0)
    assert z.tolist() == [10.0, 11.0, 12.0]


# ---------------------------------------------------------------------------- still water
def test_still_water_depth_on_pixels_is_level_less_terrain() -> None:
    z = np.array([[1.0, 2.0, 3.0, 4.0], [0.0, 0.5, 5.0, 6.0]])  # 2 x 4 pixels
    zs = np.array([[3.0, 3.0]])  # one row of two cells, 2 pixels per side
    d = ss.pixel_depth(zs, z, 2)
    assert d.tolist() == [[2.0, 1.0, 0.0, 0.0], [3.0, 2.5, 0.0, 0.0]]


def test_still_water_duration_counts_whole_event() -> None:
    dur = ss.Duration((1, 1), 3600.0)
    for _ in range(25):  # maps at 0..24 h, 0.7 m all the time
        dur.add(np.array([[0.7]]))
    assert dur.event_s == 24 * 3600.0
    assert dur.hours(0.1)[0, 0] == 24.0
    assert dur.hours(0.5)[0, 0] == 24.0
    assert dur.hours(1.0)[0, 0] == 0.0
    assert dur.max_depth[0, 0] == pytest.approx(0.7)


@settings(max_examples=50, deadline=None)
@given(st.lists(st.floats(0.0, 5.0), min_size=1, max_size=60))
def test_duration_never_exceeds_event_length(depths: list[float]) -> None:
    dur = ss.Duration((1, 1), 1800.0)
    for d in depths:
        dur.add(np.array([[d]], dtype="float32"))
    for t in ss.DURATION_THRESHOLDS_M:
        assert dur.seconds[t][0, 0] <= dur.event_s
    # durations are ordered: deeper thresholds hold no longer
    h = [dur.seconds[t][0, 0] for t in sorted(ss.DURATION_THRESHOLDS_M)]
    assert h == sorted(h, reverse=True)


def test_duration_thresholds_are_fr17() -> None:
    assert ss.DURATION_THRESHOLDS_M == (0.1, 0.5, 1.0)


# ---------------------------------------------------------------------------- balance, plane
def test_balance_closes_and_fails() -> None:
    ok = ss.water_balance(1000.0, 600.0, 395.0)
    assert ok["residual_share"] == pytest.approx(0.005) and ss.balance_closes(ok)
    bad = ss.water_balance(1000.0, 600.0, 380.0)
    assert not ss.balance_closes(bad)
    assert ss.BALANCE_LIMIT == 0.01


def test_normal_depth_known_value() -> None:
    # q = 0.1 m2/s, n = 0.03, S = 5e-4: h = (0.1 * 0.03 / sqrt(5e-4)) ** 0.6
    h = ss.normal_depth(0.1, 0.03, 5e-4)
    assert h == pytest.approx(0.2996, abs=1e-4)
    # check by Manning: q = h^(5/3) sqrt(S) / n
    assert h ** (5 / 3) * math.sqrt(5e-4) / 0.03 == pytest.approx(0.1)


# ---------------------------------------------------------------------------- hold-out (FR-16)
def test_m8_modules_are_tuning_code_and_clean() -> None:
    mods = {m.name for m in ho.tuning_modules(paths.ROOT / "src")}
    assert {"sfincs_setup.py", "sfincs_builder.py", "m8_sfincs_build.py"} <= mods
    for m in ho.tuning_modules(paths.ROOT / "src"):
        assert ho.scan_file(m) == []


def test_study_inputs_and_run_folders_lie_outside_holdout(monkeypatch, tmp_path) -> None:
    from flood_lab.checks import m8_sfincs_build as m8

    monkeypatch.setenv("FLOOD_CACHE", str(tmp_path / "cache"))
    paths_ = m8.study_input_paths()
    assert ss.outside_roots(paths_, ho.holdout_roots()) == []
    # the solver container mounts only a run folder below the M8 cache
    assert ss.outside_roots([m8.m8_cache() / "runs" / "x"], ho.holdout_roots()) == []
    # and the roots do catch a hold-out file
    planted = tmp_path / "cache" / "mozambique" / "m7" / ho.HOLDOUT_DIR / "x.csv"
    assert ss.outside_roots([planted], ho.holdout_roots()) == [str(planted)]


def test_builder_refuses_holdout_input(tmp_path) -> None:
    b = _builder()
    root = tmp_path / "holdout"
    spec = {
        "root": str(tmp_path / "model"),
        "elevation": str(root / "dem.tif"),
        "outflow": str(tmp_path / "o.geojson"),
        "src": str(tmp_path / "s.geojson"),
        "dis": str(tmp_path / "d.csv"),
        "holdout_roots": [str(root)],
    }
    with pytest.raises(PermissionError):
        b.check_inputs(spec)
    spec["elevation"] = str(tmp_path / "dem.tif")
    b.check_inputs(spec)  # clean spec passes


def test_builder_hook_refuses_open_under_root(tmp_path) -> None:
    b = _builder()
    root = tmp_path / "held"
    root.mkdir()
    (root / "f.txt").write_text("x")
    b.ROOTS = (str(root),)
    with pytest.raises(PermissionError):
        b._hook("open", (str(root / "f.txt"), "r", 0))
    b._hook("open", (str(tmp_path / "other.txt"), "r", 0))  # allowed, and logged
    assert str((tmp_path / "other.txt").resolve()) in {str(Path(p).resolve()) for p in b.OPENED}
    b.ROOTS = ()


# ---------------------------------------------------------------------------- runs and timing
def test_event_length_set_in_run_file(tmp_path) -> None:
    from flood_lab.checks import m8_sfincs_build as m8

    inp = tmp_path / "sfincs.inp"
    inp.write_text(
        "tref                 = 20010101 000000\ntstop                = x\n"
        "dtmaxout             = 1\n"
    )
    m8.set_event_days(tmp_path, 2.0)
    text = inp.read_text()
    stop = (m8.TREF + timedelta(days=2)).strftime("%Y%m%d %H%M%S")
    assert f"= {stop}" in text and "172800.0" in text


def test_run_cap_counts_used_runs_only(tmp_path) -> None:
    log = tmp_path / "runs.jsonl"
    ss.append_run_log(log, {"label": "a", "output_used": True})
    ss.append_run_log(log, {"label": "b", "output_used": False})
    entries = ss.read_run_log(log)
    assert [e["label"] for e in entries] == ["a", "b"]
    assert ss.runs_counted(entries) == 1
    assert ss.RUN_CAP == 40 and ss.TIME_LIMIT_S == 1200
    assert json.loads(log.read_text().splitlines()[0])["label"] == "a"


def test_synthetic_forcing_peaks_in_checked_range() -> None:
    from flood_lab.checks import m8_sfincs_build as m8

    df, vol = m8.forcing(m8.EVENT_DAYS)
    assert df[1].max() == pytest.approx(m8.LIMPOPO_PEAK, rel=1e-6)
    assert 9_214 <= m8.LIMPOPO_PEAK <= 19_967  # 2000 Chókwè reported range (M7 report)
    assert vol > 0 and (df.values >= 0).all()
