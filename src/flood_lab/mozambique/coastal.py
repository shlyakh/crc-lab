"""Stage M15a's arithmetic: published sea-flood maps on the JRC pixel grid, the tally, the
comparison with the river maps and the two-map comparison at Beira.

Numpy only; no network. The fetchers are in ``coastal_sources``, the check in
``flood_lab.checks.m15a_coastal``. Screening: the maps are global, about 1 km (Aqueduct) and
90 m or 1 km (Deltares), and assume no flood defences.

Transformation statement:

1. Grids. The counting grid is M2's: the JRC mosaic's 3 arc-second pixels (about 90 m) cut to the
   1 km cells of the Mozambique page (``exposure.grid_for``), with M2's people (GHSL 2025),
   building centroids (Open Buildings v3) and cropland hectares (WorldCover 2021 class 40) already
   on it. The sea map (Aqueduct, 30 arc seconds) is coarser.
2. Bringing them together (no resampling, no interpolation). Each JRC pixel takes the sea depth of
   the coarse cell that contains the pixel's centre: column ``floor((lon - west) / dx + TIE)``,
   row ``floor((north - lat) / dy + TIE)``, with ``TIE`` = 1e-6 of a coarse cell so that a centre
   lying on a cell edge goes, always, to the cell east or south of it. Ten by ten JRC pixels fall in
   each Aqueduct cell; the check records how far the nearest centre lies from an edge.
3. A pixel is flooded by the sea at return period T when the sea map gives it a depth over 0 m
   (finite, not nodata), its centre lies inside ADM0 (M2's raster) and it is not in the JRC
   permanent-water mask (the M1 and M2 rule). Its whole exposure counts, in the depth class of the
   coarse cell's depth: [0, 0.5), [0.5, 1), [1, 2), [2, inf) metres (``SEA_EDGES``, placeholders
   of this study). Area is the pixel's area on a sphere (``exposure.row_area_km2``).
4. Sea against river at 100 years: the river map is JRC's 100-year depth with the spurious-depth
   mask applied (M2's ``spurious_masked`` variant); permanent water and the outside of ADM0 are left
   out of both. Each pixel is sea only, river only, both, or neither. The maps come from different
   models and are compared, never added into one probability.
5. Provinces and country: pixel centre in polygon (M2 rule 4); the province sums and the ADM0 figure
   are computed from separate rasters.
6. Display cells: an Aqueduct cell is drawn when at least one of its JRC pixels counts under rule 3,
   in the class of its depth (``DISPLAY_EDGES``: the four classes and a fifth over 5 m).
7. Beira. The common grid is Deltares' 90 m grid (3 arc seconds) in the box. Aqueduct and
   Deltares 1 km take their values at each 90 m cell centre by rule 2. Land: centre inside ADM0
   and the JRC permanent-water pixel containing the centre not set. A map floods a cell when its
   depth is over 0 m. Overlap is the critical success index ``hits / (hits + misses + false
   alarms)`` between each pair, symmetric, counted in cells of the common grid and weighted by
   their area.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from flood_lab.mozambique.exposure import row_area_km2

TIE = 1e-6
#: depth classes of the sea, metres: placeholders of this study (not from a source)
SEA_EDGES = (0.5, 1.0, 2.0)
SEA_LABELS = ("under 0.5 m", "0.5 to 1 m", "1 to 2 m", "over 2 m")
#: map display and the Beira depth distribution: the four classes and a fifth over 5 m
DISPLAY_EDGES = (0.5, 1.0, 2.0, 5.0)
DISPLAY_LABELS = ("under 0.5 m", "0.5 to 1 m", "1 to 2 m", "2 to 5 m", "over 5 m")
METRICS = ("area_km2", "people", "buildings", "cropland_ha")
CATEGORIES = ("sea_only", "river_only", "both")


@dataclass(frozen=True)
class CoarseGrid:
    """A north-up block of a regular grid: north-west corner, cell size, rows and columns."""

    west: float
    north: float
    dx: float
    dy: float
    height: int
    width: int

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        return (
            self.west,
            self.north - self.height * self.dy,
            self.west + self.width * self.dx,
            self.north,
        )

    def col_of(self, lon: np.ndarray) -> np.ndarray:
        x = (np.asarray(lon, dtype=np.float64) - self.west) / self.dx
        return np.floor(x + TIE).astype(np.int64)

    def row_of(self, lat: np.ndarray) -> np.ndarray:
        y = (self.north - np.asarray(lat, dtype=np.float64)) / self.dy
        return np.floor(y + TIE).astype(np.int64)


def window_of(transform: Sequence[float], box: Sequence[float]) -> tuple[int, int, int, int]:
    """Cells ``(c0, r0, c1, r1)`` of a north-up grid (affine a to f) that a box touches."""
    a, _, c, _, e, f = transform[:6]
    west, south, east, north = box
    c0 = math.floor((west - c) / a + TIE)
    c1 = math.ceil((east - c) / a - TIE)
    r0 = math.floor((f - north) / -e + TIE)
    r1 = math.ceil((f - south) / -e - TIE)
    return c0, r0, c1, r1


def grid_of_window(transform: Sequence[float], window: Sequence[int]) -> CoarseGrid:
    a, _, c, _, e, f = transform[:6]
    c0, r0, c1, r1 = window
    return CoarseGrid(west=c + c0 * a, north=f + r0 * e, dx=a, dy=-e, height=r1 - r0, width=c1 - c0)


def grid_of_centres(lat: np.ndarray, lon: np.ndarray) -> CoarseGrid:
    """The grid whose cell centres are ``lat`` (north first) and ``lon`` (regular spacing)."""
    dx = float((lon[-1] - lon[0]) / (len(lon) - 1))
    dy = float((lat[0] - lat[-1]) / (len(lat) - 1))
    if dx <= 0 or dy <= 0:
        raise ValueError("expected west-to-east columns and north-to-south rows")
    if not (
        np.allclose(np.diff(lon), dx, rtol=0, atol=dx * 1e-3)
        and np.allclose(-np.diff(lat), dy, rtol=0, atol=dy * 1e-3)
    ):
        raise ValueError("coordinates are not regularly spaced")
    return CoarseGrid(
        west=float(lon[0]) - dx / 2,
        north=float(lat[0]) + dy / 2,
        dx=dx,
        dy=dy,
        height=len(lat),
        width=len(lon),
    )


def north_up(values: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rows flipped when ``lat`` runs south to north."""
    if len(lat) > 1 and lat[0] < lat[-1]:
        return values[..., ::-1, :], lat[::-1]
    return values, lat


def sea_depth(raw: np.ndarray, nodata: float | None) -> np.ndarray:
    """float32 depth where the map gives one over 0 m; NaN where dry, nodata or not finite."""
    out = raw.astype(np.float32, copy=True)
    if nodata is not None:
        out[raw == np.asarray(nodata, dtype=raw.dtype)] = np.nan
    out[~np.isfinite(out) | (out <= 0)] = np.nan
    return out


def centres(origin: float, step: float, count: int, offset: int = 0, sign: int = 1) -> np.ndarray:
    """Centres of ``count`` cells from ``origin`` (west edge, or north edge with ``sign`` -1)."""
    return origin + sign * (np.arange(offset, offset + count) + 0.5) * step


def edge_distance(points: np.ndarray, origin: float, step: float) -> float:
    """Smallest distance of ``points`` from a cell edge of a grid, in cells of that grid."""
    x = (np.asarray(points, dtype=np.float64) - origin) / step
    return float(np.min(np.abs(x - np.round(x)))) if x.size else float("nan")


def sample(values: np.ndarray, rows: np.ndarray, cols: np.ndarray) -> np.ndarray:
    """``values[..., rows, cols]`` as an outer product; NaN where an index is off the grid."""
    h, w = values.shape[-2:]
    r_ok = (rows >= 0) & (rows < h)
    c_ok = (cols >= 0) & (cols < w)
    out = values[..., np.clip(rows, 0, h - 1)[:, None], np.clip(cols, 0, w - 1)[None, :]]
    out = out.astype(np.float32, copy=True)
    out[..., ~(r_ok[:, None] & c_ok[None, :])] = np.nan
    return out


def classes(depth: np.ndarray, edges: Sequence[float] = SEA_EDGES) -> np.ndarray:
    """Class number 0 .. len(edges) of each depth; meaningless where depth is NaN."""
    return np.digitize(np.nan_to_num(depth, nan=0.0), edges, right=False).astype(np.int64)


def display_index(depth: np.ndarray, shown: np.ndarray) -> np.ndarray:
    """Palette index: 0 not shown, 1 .. 5 the ``DISPLAY_EDGES`` classes."""
    out = np.zeros(depth.shape, dtype=np.uint8)
    wet = shown & ~np.isnan(depth)
    out[wet] = 1 + classes(depth[wet], DISPLAY_EDGES).astype(np.uint8)
    return out


class SeaTally:
    """Sea flooding per region x period x class x metric, national likewise, and the 100-year
    sea-against-river table. Region 0 collects pixels outside every province."""

    def __init__(self, regions: int, periods: Sequence[int], overlap_period: int) -> None:
        self.n = regions + 1
        self.periods = tuple(periods)
        self.k100 = self.periods.index(overlap_period)
        shape = (self.n, len(self.periods), len(SEA_LABELS), len(METRICS))
        self.flooded = np.zeros(shape)
        self.national = np.zeros(shape[1:])
        self.overlap = np.zeros((self.n, len(CATEGORIES), len(METRICS)))
        self.overlap_national = np.zeros((len(CATEGORIES), len(METRICS)))
        self.totals = np.zeros((self.n, len(METRICS)))
        self.national_totals = np.zeros(len(METRICS))
        #: sea-wet area left out: in permanent water (inside ADM0), and outside ADM0 (land or sea)
        self.sea_in_permanent_water_km2 = np.zeros(len(self.periods))
        self.sea_outside_adm0_km2 = np.zeros(len(self.periods))
        self.max_depth = np.full(len(self.periods), -np.inf)

    def add(
        self,
        sea: np.ndarray,
        river: np.ndarray,
        water: np.ndarray,
        region: np.ndarray,
        adm0: np.ndarray,
        metrics: Sequence[np.ndarray],
    ) -> np.ndarray:
        """Add one strip. ``sea`` is (period, h, w) depths, NaN dry; ``river`` the 100-year river
        pixels (bool); ``metrics`` in the order of ``METRICS``. Returns the counted pixels
        (period, h, w) for the display cells."""
        reg = region.astype(np.int64)
        inside = adm0.astype(bool)
        land = inside & ~water
        area = metrics[0]
        for m, values in enumerate(metrics):
            self.totals[:, m] += np.bincount(reg.ravel(), weights=values.ravel(), minlength=self.n)
            self.national_totals[m] += float(values[inside].sum())
        counted = np.zeros(sea.shape, dtype=bool)
        nclass = len(SEA_LABELS)
        for k in range(len(self.periods)):
            d = sea[k]
            wet = ~np.isnan(d)
            self.sea_in_permanent_water_km2[k] += float(area[wet & inside & water].sum())
            self.sea_outside_adm0_km2[k] += float(area[wet & ~inside].sum())
            sel = wet & land
            counted[k] = sel
            if sel.any():
                self.max_depth[k] = max(self.max_depth[k], float(d[sel].max()))
            band = classes(d)
            idx = reg[sel] * nclass + band[sel]
            for m, values in enumerate(metrics):
                self.flooded[:, k, :, m] += np.bincount(
                    idx, weights=values[sel], minlength=self.n * nclass
                ).reshape(self.n, nclass)
                self.national[k, :, m] += np.bincount(
                    band[sel], weights=values[sel], minlength=nclass
                )
        sea100 = counted[self.k100]
        riv = river & land
        for c, sel in enumerate((sea100 & ~riv, riv & ~sea100, sea100 & riv)):
            for m, values in enumerate(metrics):
                self.overlap[:, c, m] += np.bincount(
                    reg[sel], weights=values[sel], minlength=self.n
                )
                self.overlap_national[c, m] += float(values[sel].sum())
        return counted


def cell_flags(
    counted: np.ndarray, rows: np.ndarray, cols: np.ndarray, shape: tuple[int, int]
) -> np.ndarray:
    """Coarse cells (``shape``) holding at least one counted fine pixel; ``rows`` and ``cols`` are
    the coarse indices of the fine rows and columns (statement rule 6)."""
    out = np.zeros((*counted.shape[:-2], *shape), dtype=bool)
    lead = counted.reshape(-1, *counted.shape[-2:])
    flat = out.reshape(-1, *shape)
    for k in range(lead.shape[0]):
        r, c = np.nonzero(lead[k])
        rr, cc = rows[r], cols[c]
        ok = (rr >= 0) & (rr < shape[0]) & (cc >= 0) & (cc < shape[1])
        flat[k, rr[ok], cc[ok]] = True
    return out


# ---------------------------------------------------------------------------- Beira
def pixel_areas(grid: CoarseGrid) -> np.ndarray:
    """Area (km²) of each cell of ``grid``, rows x 1."""
    north_edges = grid.north - np.arange(grid.height) * grid.dy
    return row_area_km2(north_edges, grid.dy, grid.dx)[:, None]


def csi(a: np.ndarray, b: np.ndarray, weight: np.ndarray) -> dict[str, float]:
    """Critical success index of two wet masks, with hits, misses and false alarms (weighted)."""
    w = np.broadcast_to(weight, a.shape)
    hits = float(w[a & b].sum())
    only_a = float(w[a & ~b].sum())
    only_b = float(w[~a & b].sum())
    union = hits + only_a + only_b
    return {
        "csi": hits / union if union else float("nan"),
        "both": hits,
        "first_only": only_a,
        "second_only": only_b,
    }


def depth_summary(depth: np.ndarray, land: np.ndarray, area: np.ndarray) -> dict[str, Any]:
    """Wet land area, its distribution over ``DISPLAY_EDGES`` and depth percentiles."""
    wet = land & ~np.isnan(depth)
    w = np.broadcast_to(area, depth.shape)[wet]
    d = depth[wet]
    total = float(w.sum())
    band = classes(d, DISPLAY_EDGES)
    by = np.bincount(band, weights=w, minlength=len(DISPLAY_LABELS))
    out: dict[str, Any] = {
        "wet_land_km2": total,
        "wet_land_cells": int(wet.sum()),
        "km2_by_class": dict(zip(DISPLAY_LABELS, map(float, by), strict=True)),
        "share_over_5m": float(by[-1] / total) if total else float("nan"),
        "cells_over_5m": int((d >= DISPLAY_EDGES[-1]).sum()),
    }
    if d.size:
        q = np.percentile(d, [50, 90, 99])
        out.update(
            depth_min_m=float(d.min()),
            depth_median_m=float(q[0]),
            depth_p90_m=float(q[1]),
            depth_p99_m=float(q[2]),
            depth_max_m=float(d.max()),
        )
    return out


def native_summary(depth: np.ndarray) -> dict[str, Any]:
    """On a map's own cells in the box, land and sea alike: wet cells and the share over 5 m."""
    wet = ~np.isnan(depth)
    n = int(wet.sum())
    over = int((depth[wet] >= DISPLAY_EDGES[-1]).sum())
    return {
        "wet_cells": n,
        "cells_over_5m": over,
        "share_over_5m": over / n if n else float("nan"),
        "depth_max_m": float(np.nanmax(depth)) if n else float("nan"),
    }


def relative_difference(a: float, b: float) -> float:
    if a == b:
        return 0.0
    return abs(a - b) / abs(b) if b else float("inf")
