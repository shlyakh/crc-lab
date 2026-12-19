"""SFINCS model of the lower Limpopo at Chókwè (Mozambique stage M8, steps 1 to 3): pure helpers.

Everything here is numpy and the standard library, so it is tested offline
(``tests/flood/test_m8_sfincs.py``). The HydroMT-SFINCS build runs in its own environment
(``sfincs_builder.py``); the check ``flood_lab.checks.m8_sfincs_build`` joins the two.

1. ``synthetic_hydrograph``: a smooth flood wave, labelled synthetic. It drives the timing run;
   no real event is run in steps 1 to 3.
2. ``channel_bed``: the bed burned along the M5 centreline is the M5 bankfull surface less one
   channel depth, made non-increasing downstream. The depth replaces M5's uniform-flow depth
   (median 12.8 m, bed below sea level), which the owner's M5 review rejected; it sits inside the
   logged range of the channel-geometry note
   (``docs/research/mozambique-channel-geometry-checked.md``).
3. ``densify`` and ``crest_per_vertex``: a weir carries its own crest at every vertex, read from
   the terrain along the line (the owner's M5 review: one level per structure sits below the
   ground on a sloping floodplain).
4. ``Duration``: hours above each depth threshold per pixel, accumulated map by map; never more
   than the event length (FR-17).
5. ``water_balance``: inflow, outflow and the change of storage; the residual as a share of the
   inflow (plan M8 test: within 1%).
6. ``normal_depth``: Manning's uniform-flow depth on a wide plane, the known answer of the
   tilted-plane solver test.
7. ``outside_roots``: every input path is checked against the hold-out roots before it is read.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

#: depth thresholds of the duration maps (m), requirement FR-17
DURATION_THRESHOLDS_M = (0.1, 0.5, 1.0)
#: largest residual of the water balance as a share of the inflow, plan M8 test
BALANCE_LIMIT = 0.01
#: one event run must take less than this on the owner's laptop (s), requirement FR-15
TIME_LIMIT_S = 20 * 60
#: SFINCS runs whose output is used, requirements section 10
RUN_CAP = 40


# ---------------------------------------------------------------------------- 1. synthetic wave
@dataclass(frozen=True)
class Wave:
    """A synthetic flood wave at one inflow point (m³/s, seconds from the model start)."""

    name: str
    base_m3s: float
    peak_m3s: float
    peak_s: float
    shape: float

    def __post_init__(self) -> None:
        if not (0 <= self.base_m3s < self.peak_m3s):
            raise ValueError("need 0 <= base < peak")
        if self.peak_s <= 0 or self.shape <= 0:
            raise ValueError("peak time and shape must be positive")


def synthetic_hydrograph(times_s: np.ndarray, wave: Wave) -> np.ndarray:
    """Q(t) = base + (peak - base) * (t/tp * exp(1 - t/tp)) ** shape.

    A gamma-shaped wave: smooth, base flow at t = 0, the peak exactly at ``tp``, one maximum, and
    a slower fall than rise. ``shape`` sets the width (larger is narrower).
    """
    t = np.asarray(times_s, dtype="float64")
    if np.any(t < 0):
        raise ValueError("times must be >= 0")
    r = t / wave.peak_s
    g = np.where(r > 0, (r * np.exp(1.0 - r)) ** wave.shape, 0.0)
    return wave.base_m3s + (wave.peak_m3s - wave.base_m3s) * g


def volume_linear(times_s: Sequence[float], q: Sequence[float]) -> float:
    """Volume (m³) of a series that the solver interpolates linearly between its points."""
    t = np.asarray(times_s, dtype="float64")
    v = np.asarray(q, dtype="float64")
    return float(np.sum(0.5 * (v[1:] + v[:-1]) * np.diff(t)))


# ---------------------------------------------------------------------------- 2. channel bed
def channel_bed(
    surface_m: Sequence[float],
    depth_m: float,
    floor_m: float | None = None,
    min_depth_m: float | None = None,
) -> np.ndarray:
    """Bed levels along one river from upstream: the bankfull surface less ``depth_m``, then a
    running minimum so the bed never rises downstream (a burned bed with steps up would pond).

    With ``floor_m``, the depth is cut where it would put the bed below the floor (the bed cannot
    lie below sea level 100 km inland), but never below ``min_depth_m``."""
    if depth_m <= 0:
        raise ValueError("depth must be positive")
    s = np.asarray(surface_m, dtype="float64")
    if not np.all(np.isfinite(s)):
        raise ValueError("surface has gaps")
    d = np.full_like(s, depth_m)
    if floor_m is not None:
        lowest = depth_m if min_depth_m is None else min(min_depth_m, depth_m)
        d = np.clip(s - floor_m, lowest, depth_m)
    return np.minimum.accumulate(s - d)


def join_bed(upstream_bed: float, joined: np.ndarray) -> np.ndarray:
    """A tributary's bed may not end below the main stem's bed at the confluence: clip it to stay
    at or above ``upstream_bed`` there so the confluence is not a pit (kept monotone)."""
    out = np.maximum(np.asarray(joined, dtype="float64"), upstream_bed)
    return np.minimum.accumulate(out)


# ---------------------------------------------------------------------------- 3. weirs
def densify(xy: np.ndarray, step_m: float) -> np.ndarray:
    """Points along a polyline (projected metres) no further than ``step_m`` apart, vertices
    kept."""
    xy = np.asarray(xy, dtype="float64")
    if len(xy) < 2:
        raise ValueError("a line needs two points")
    out = [xy[0]]
    for a, b in zip(xy[:-1], xy[1:], strict=True):
        n = max(1, int(math.ceil(float(np.hypot(*(b - a))) / step_m)))
        for k in range(1, n + 1):
            out.append(a + (b - a) * (k / n))
    return np.asarray(out)


def crest_per_vertex(
    xy: np.ndarray, sample_max: callable, half_m: float, floor_m: float | None = None
) -> np.ndarray:
    """The crest at each vertex: the highest terrain within ``half_m`` of it.

    ``sample_max(x, y, r)`` returns the largest terrain value within ``r`` of (x, y), NaN if none.
    A vertex with no terrain takes its neighbour's value; ``floor_m`` is a lowest crest.
    """
    z = np.array([sample_max(float(x), float(y), half_m) for x, y in xy], dtype="float64")
    if np.all(~np.isfinite(z)):
        raise ValueError("no terrain under the line")
    idx = np.arange(len(z))
    good = np.isfinite(z)
    z = np.interp(idx, idx[good], z[good])
    if floor_m is not None:
        z = np.maximum(z, floor_m)
    return z


# ---------------------------------------------------------------------------- 4. duration
@dataclass
class Duration:
    """Hours above each depth threshold, per pixel, from depth maps every ``step_s`` seconds.

    Each map stands for the ``step_s`` that ends at its time (the first map, at the start, for
    none), so the total never exceeds the event length.
    """

    shape: tuple[int, int]
    step_s: float
    thresholds: tuple[float, ...] = DURATION_THRESHOLDS_M
    seconds: dict[float, np.ndarray] = field(init=False)
    max_depth: np.ndarray = field(init=False)
    maps: int = field(init=False, default=0)

    def __post_init__(self) -> None:
        self.seconds = {t: np.zeros(self.shape, dtype="float32") for t in self.thresholds}
        self.max_depth = np.zeros(self.shape, dtype="float32")

    def add(self, depth: np.ndarray) -> None:
        d = np.nan_to_num(np.asarray(depth, dtype="float32"), nan=0.0)
        if self.maps > 0:
            for t, acc in self.seconds.items():
                acc[d > t] += self.step_s
        np.maximum(self.max_depth, d, out=self.max_depth)
        self.maps += 1

    @property
    def event_s(self) -> float:
        return max(self.maps - 1, 0) * self.step_s

    def hours(self, threshold: float) -> np.ndarray:
        return self.seconds[threshold] / 3600.0


def pixel_depth(zs_cell: np.ndarray, z_pixel: np.ndarray, factor: int) -> np.ndarray:
    """Depth on the sub-grid pixels: the cell's water level less each pixel's terrain, floored at
    zero; ``factor`` pixels per cell side, both arrays rows from the same edge."""
    zs = np.repeat(np.repeat(zs_cell, factor, axis=0), factor, axis=1)
    zs = zs[: z_pixel.shape[0], : z_pixel.shape[1]]
    d = zs - z_pixel
    d = np.where(np.isfinite(d), d, 0.0)
    return np.maximum(d, 0.0)


# ---------------------------------------------------------------------------- 5. water balance
def water_balance(inflow_m3: float, outflow_m3: float, stored_m3: float) -> dict[str, float]:
    """Residual = inflow - outflow - change of storage; its share of the inflow."""
    if inflow_m3 <= 0:
        raise ValueError("inflow must be positive")
    residual = inflow_m3 - outflow_m3 - stored_m3
    return {
        "inflow_m3": inflow_m3,
        "outflow_m3": outflow_m3,
        "stored_m3": stored_m3,
        "residual_m3": residual,
        "residual_share": residual / inflow_m3,
    }


def balance_closes(balance: dict[str, float], limit: float = BALANCE_LIMIT) -> bool:
    return abs(balance["residual_share"]) <= limit


# ---------------------------------------------------------------------------- 6. tilted plane
def normal_depth(q_per_m: float, manning: float, slope: float) -> float:
    """Uniform-flow depth on a wide plane (m): q = h^(5/3) sqrt(S) / n, so
    h = (q n / sqrt(S)) ^ (3/5)."""
    if q_per_m <= 0 or manning <= 0 or slope <= 0:
        raise ValueError("q, n and slope must be positive")
    return (q_per_m * manning / math.sqrt(slope)) ** 0.6


# ---------------------------------------------------------------------------- 7. inputs and runs
def outside_roots(paths_: Iterable[Path | str], roots: Sequence[Path | str]) -> list[str]:
    """The paths that lie under a root (empty when every input is allowed)."""
    bad = []
    for p in paths_:
        a = os.path.abspath(os.fspath(p))
        for r in roots:
            root = os.path.abspath(os.fspath(r)).rstrip(os.sep)
            if a == root or a.startswith(root + os.sep):
                bad.append(a)
                break
    return bad


def append_run_log(path: Path, entry: dict) -> None:
    """One line of JSON per solver run (every run is logged, used or not)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True, default=str) + "\n")


def read_run_log(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def runs_counted(entries: Sequence[dict]) -> int:
    """Runs toward the cap: those whose output is used (requirements section 10)."""
    return sum(1 for e in entries if e.get("output_used"))
