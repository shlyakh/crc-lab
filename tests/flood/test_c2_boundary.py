"""C2/C3: the storm-tide boundary series (FR-3). Offline; no solver."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import numpy as np
import pytest

from flood_lab.coastal import boundary as b


def gauge(tmp_path, peak=3.438, hours=96):
    """A 6-minute record shaped like a tide with one surge on top, peaking at ``peak``."""
    t0 = datetime(2012, 10, 27)
    n = hours * 10 + 1
    s = np.arange(n) * 360.0
    tide = 0.7 * np.sin(2 * np.pi * s / (12.42 * 3600))
    surge = 2.6 * np.exp(-(((s - 73.4 * 3600) / (6 * 3600)) ** 2))
    v = tide + surge
    v = v * peak / v.max()
    rows = [
        {"t": (t0 + timedelta(seconds=float(x))).strftime("%Y-%m-%d %H:%M"), "v": f"{y:.3f}"}
        for x, y in zip(s, v, strict=True)
    ]
    path = tmp_path / "wl.json"
    path.write_text(json.dumps({"metadata": {"id": "8518750"}, "data": rows}))
    return path


def test_read_gauge_and_window_centre_on_the_peak(tmp_path):
    times, levels = b.read_gauge(gauge(tmp_path))
    assert len(times) == len(levels) == 961
    seconds, win, t0 = b.window(times, levels)
    assert seconds[0] == 0.0 and seconds[-1] == (b.BEFORE_H + b.AFTER_H) * 3600.0
    assert win.max() == levels.max()
    assert seconds[int(np.argmax(win))] == b.BEFORE_H * 3600.0
    assert t0 == times[int(np.argmax(levels))] - timedelta(hours=b.BEFORE_H)


def test_window_refuses_a_record_that_does_not_cover_it(tmp_path):
    times, levels = b.read_gauge(gauge(tmp_path, hours=74))
    with pytest.raises(ValueError, match="does not cover"):
        b.window(times, levels)


def test_read_gauge_refuses_a_gap(tmp_path):
    path = gauge(tmp_path)
    doc = json.loads(path.read_text())
    doc["data"][400]["v"] = ""
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="missing"):
        b.read_gauge(path)


@pytest.mark.parametrize("target", [1.5, 2.0, 3.5, 5.5])
def test_scaled_series_peaks_at_the_target(tmp_path, target):
    times, levels = b.read_gauge(gauge(tmp_path))
    _, win, _ = b.window(times, levels)
    scaled = b.scale_to_peak(win, target)
    assert scaled.max() == pytest.approx(target, abs=1e-12)
    # one shape: the scaled series is the observed one times a constant
    assert np.allclose(scaled / win, target / win.max())


def test_scale_refuses_a_series_without_a_positive_peak():
    with pytest.raises(ValueError):
        b.scale_to_peak(np.array([-1.0, -0.5]), 2.0)


def test_ramp_starts_at_the_start_level_and_leaves_the_peak_alone(tmp_path):
    times, levels = b.read_gauge(gauge(tmp_path))
    seconds, win, _ = b.window(times, levels)
    ramped = b.with_ramp(seconds, win, start_level=0.0, ramp_h=3.0)
    assert ramped[0] == 0.0
    after = seconds >= 3 * 3600.0
    assert np.array_equal(ramped[after], win[after])
    assert ramped.max() == win.max()
    inside = ~after
    # linear from the start level to the observed level at the ramp's end
    end = win[after][0]
    assert np.allclose(ramped[inside], end * seconds[inside] / (3 * 3600.0))


def test_ramp_refuses_to_cover_the_peak(tmp_path):
    times, levels = b.read_gauge(gauge(tmp_path))
    seconds, win, _ = b.window(times, levels)
    with pytest.raises(ValueError, match="peak"):
        b.with_ramp(seconds, win, start_level=0.0, ramp_h=13.0)


@pytest.mark.parametrize("target", [1.5, 3.438, 5.5])
def test_boundary_file_peak_equals_the_target_fr3(tmp_path, target):
    """FR-3: the peak written to the boundary file equals the target to 0.01 m."""
    times, levels = b.read_gauge(gauge(tmp_path))
    seconds, win, _ = b.window(times, levels)
    series = b.with_ramp(seconds, b.scale_to_peak(win, target))
    text = b.bzs_text(seconds, series, points=8)
    lines = text.splitlines()
    assert len(lines) == len(seconds)
    assert all(len(line.split()) == 9 for line in lines)
    assert b.bzs_peak(text) == pytest.approx(target, abs=0.01)
    assert (
        float(lines[0].split()[0]) == 0.0
        and float(lines[-1].split()[0]) == (b.BEFORE_H + b.AFTER_H) * 3600.0
    )


def test_sandy_peak_in_feet_fr4(tmp_path):
    """The replay's boundary peak is the observed 3.438 m: 11.29 ft NAVD88 within 0.01 ft of the
    verified 14.06 ft MLLW less 2.77 ft (the gauge's own reading is 14.055 ft)."""
    times, levels = b.read_gauge(gauge(tmp_path, peak=3.438))
    seconds, win, _ = b.window(times, levels)
    text = b.bzs_text(seconds, b.with_ramp(seconds, win), points=8)
    assert b.bzs_peak(text) / 0.3048 == pytest.approx(14.055 - 2.77, abs=0.01)


def test_ladder_levels_are_the_plan_s():
    assert b.LADDER_M == (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5)
    assert set(b.LADDER_CUT_M) <= set(b.LADDER_M) and len(b.LADDER_CUT_M) == 5
