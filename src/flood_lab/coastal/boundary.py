"""C2 and C3: the storm-tide series at the river boundary of the SFINCS model (FR-3, FR-4).

The model of F3 already has a water-level boundary where the square's edge crosses the East River
(256 cells of mask 2, eight points in ``sfincs.bnd``), held at 0 m NAVD88 in the rain runs. Here the
same points carry a still-water level that changes in time: the level NOAA observed at The Battery
(station 8518750, 6-minute, m NAVD88, GMT) through Hurricane Sandy, as observed for the replay and
rescaled for the ladder.

Choices, each a placeholder [P] recorded with the run:

* **One gauge, no lag.** The Battery is 3 km from the square's river edge. Its level is applied at
  every boundary point at the time it was observed.
* **Window.** ``BEFORE_H`` hours before the observed peak to ``AFTER_H`` hours after it, not the
  four days of the record: from the low water before Sandy's peak (0.77 m at 18:24 GMT on 29
  October) to two hours after it. The square is 4 km wide and fills within one tide; 24 simulated
  hours took about 70 minutes on this machine (timed on 30 November), so nine rungs of that
  length do not fit the stage's time (C0 inventory, section 4).
* **Start.** The model starts with water at ``START_LEVEL_M`` (as the rain runs do), so that land
  below the first observed level is not wet from the first second; the boundary rises linearly
  from there to the observed level over the first ``RAMP_H`` hours.
* **Ladder shape.** The windowed series times a constant, so that its peak is the target. The
  level is a total still-water level (tide included); no tide is added.
* **No rain and no drainage** in these runs: ``qinf`` is 0. Storm drains do not empty into a river
  that stands above them.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

#: hours of the window before and after the observed peak [P]
BEFORE_H = 8.0
AFTER_H = 2.0
#: hours over which the boundary rises from the start level to the observed level [P]
RAMP_H = 2.0
#: the model's water level at the start, m NAVD88 (the rain runs' boundary level)
START_LEVEL_M = 0.0
#: the gauge's time step, seconds
STEP_S = 360.0
#: target peaks of the ladder, m NAVD88 (plan C3), and the five kept by its cut line
LADDER_M = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5)
LADDER_CUT_M = (2.0, 3.0, 3.5, 4.0, 5.0)
#: two rungs above the plan's ladder, for buildings (plan C9: "add rungs to 6.5 m")
LADDER_EXTRA_M = (6.0, 6.5)


def read_gauge(path: Path) -> tuple[list[datetime], np.ndarray]:
    """Times (GMT) and levels (m, the datum asked of NOAA) of a CO-OPS ``water_level`` answer.

    A missing value or a step other than six minutes is refused: the boundary is never filled in.
    """
    rows = json.loads(Path(path).read_text())["data"]
    if any(not str(r.get("v", "")).strip() for r in rows):
        raise ValueError(f"{path}: the record has missing values")
    times = [datetime.strptime(r["t"], "%Y-%m-%d %H:%M") for r in rows]
    steps = {(b - a).total_seconds() for a, b in zip(times, times[1:], strict=False)}
    if steps != {STEP_S}:
        raise ValueError(f"{path}: time steps {sorted(steps)} s, expected {STEP_S} s only")
    return times, np.array([float(r["v"]) for r in rows])


def window(
    times: list[datetime], levels: np.ndarray, before_h: float = BEFORE_H, after_h: float = AFTER_H
) -> tuple[np.ndarray, np.ndarray, datetime]:
    """Seconds from the window's start, levels, and the start time, around the record's peak."""
    peak = int(np.argmax(levels))
    lo = peak - int(round(before_h * 3600 / STEP_S))
    hi = peak + int(round(after_h * 3600 / STEP_S))
    if lo < 0 or hi >= len(levels):
        raise ValueError(
            f"the record does not cover {before_h:g} h before and {after_h:g} h after its peak "
            f"at {times[peak]:%Y-%m-%d %H:%M}"
        )
    seconds = np.arange(hi - lo + 1) * STEP_S
    return seconds, np.asarray(levels[lo : hi + 1], float), times[peak] - timedelta(hours=before_h)


def scale_to_peak(levels: np.ndarray, target_m: float) -> np.ndarray:
    """The series times the constant that makes its peak ``target_m``."""
    peak = float(np.max(levels))
    if peak <= 0:
        raise ValueError("the series has no positive peak to scale")
    return np.asarray(levels, float) * (target_m / peak)


def with_ramp(
    seconds: np.ndarray,
    levels: np.ndarray,
    start_level: float = START_LEVEL_M,
    ramp_h: float = RAMP_H,
) -> np.ndarray:
    """The series with its first ``ramp_h`` hours replaced by a straight rise from ``start_level``
    to the level at the ramp's end."""
    end = ramp_h * 3600.0
    if end >= seconds[int(np.argmax(levels))]:
        raise ValueError("the ramp would cover the peak")
    out = np.asarray(levels, float).copy()
    inside = seconds < end
    at_end = float(np.interp(end, seconds, levels))
    out[inside] = start_level + (at_end - start_level) * seconds[inside] / end
    return out


def bzs_text(seconds: np.ndarray, levels: np.ndarray, points: int) -> str:
    """SFINCS ``bzsfile``: seconds since ``tref``, then the level at each boundary point."""
    return "".join(
        f"{s:9.1f}" + "".join(f"{v:8.3f}" for _ in range(points)) + "\n"
        for s, v in zip(seconds, levels, strict=True)
    )


def bzs_peak(text: str) -> float:
    """The highest level in a ``bzsfile``, as the solver will read it."""
    return max(float(x) for line in text.splitlines() for x in line.split()[1:])


def boundary_points(base: Path) -> int:
    return len([ln for ln in (Path(base) / "sfincs.bnd").read_text().splitlines() if ln.strip()])


def make_run(
    base: Path,
    out: Path,
    seconds: np.ndarray,
    levels: np.ndarray,
    t0: datetime,
    label: str,
    target_m: float | None = None,
) -> dict:
    """A run folder for one boundary series: the F3 base by hard links, no rain, no drainage."""
    from flood_lab.hazard import sfincs_model as sm

    hours = float(seconds[-1]) / 3600.0
    sm.make_run(
        Path(base),
        Path(out),
        qinf=0.0,
        rain_mm_h=0.0,
        rain_h=1.0,
        after_h=hours - 1.0,
        extra={"zsini": f"{START_LEVEL_M}"},
        tref=t0.strftime("%Y%m%d %H%M%S"),
    )
    text = bzs_text(seconds, levels, boundary_points(base))
    bzs = Path(out) / "sfincs.bzs"
    bzs.unlink()
    sm._write_text_atomic(bzs, text)
    spec = json.loads((Path(out) / "spec.json").read_text())
    spec["coastal"] = {
        "label": label,
        "target_peak_m": target_m,
        "boundary_peak_m": bzs_peak(text),
        "window_start_gmt": t0.strftime("%Y-%m-%d %H:%M"),
        "hours": hours,
        "ramp_h": RAMP_H,
        "start_level_m": START_LEVEL_M,
        "gauge": "NOAA CO-OPS 8518750 The Battery, 6-minute water level, m NAVD88, GMT",
        "rain": "none",
        "drainage": "none (qinf 0)",
    }
    sm._write_json(Path(out) / "spec.json", spec)
    return spec
