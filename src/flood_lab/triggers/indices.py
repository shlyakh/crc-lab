"""The four trigger indices of FT1, on one depth grid and one rain field (numpy and scipy only).

Every index is computed for the **study area** (the Brooklyn land in the square, ``domain``) on the
cells the depth model reads (``calibration.Frame.compared``: study-area land, centre pixel not in a
building footprint, no pit, not mapped water, not holding water from the start; CH-16, CH-20).

* **(a) Share flooded**, the form the New York pilot used as its sponsor reported it (FT1, facts
  ``nyc-parametric-pilot``): read cells with depth at or above ``DEPTH_M`` divided by read cells.
* **(b) Largest connected flooded area**, the form of the City of Fremont's policy (FT1): the
  largest group of read cells at or above ``DEPTH_M`` joined through their edges (4-connectivity
  **[P]**), in m² (cells times 25 m²).
* **(c) Share of FloodNet sensors above a depth**: of the sensor sites given, the share whose
  depth is at or above ``DEPTH_M``. On a synthetic year the depth is the modelled depth at the
  sensor's cell (``sensor_cells``); on a real day it is the sensor's own recorded peak.
* **(d) Peak one-hour rainfall**: the largest hourly depth of the study-area mean rain, mm in one
  hour. The mean weights each forcing pixel by its share of the study area's cells under the
  solver's bilinear interpolation (``area_pixel_weights``), so a synthetic year and a real day
  are read the same way.

``DEPTH_M`` is the city's shallow map class, 4 in = 0.1016 m **[S]** (requirements section 5),
used here as the index depth **[P]**: the pilot's own depth was not found in a primary source
(facts ``nyc-parametric-pilot``).
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

#: index depth, metres: the city's 4 in class [S], chosen as the index depth [P]
DEPTH_M = 0.1016
CELL_AREA_M2 = 25.0
#: edge-joined cells (4-connectivity) [P]
STRUCTURE = ndimage.generate_binary_structure(2, 1)
INDICES = ("a_share", "b_largest_m2", "c_sensors", "d_peak_1h_mm")
NAMES = {
    "a_share": "(a) share of the area flooded",
    "b_largest_m2": "(b) largest connected flooded area",
    "c_sensors": "(c) share of FloodNet sensors above the depth",
    "d_peak_1h_mm": "(d) peak one-hour rainfall",
}
UNITS = {"a_share": "share", "b_largest_m2": "m²", "c_sensors": "share", "d_peak_1h_mm": "mm"}


def flooded(depth: np.ndarray, read: np.ndarray, depth_m: float = DEPTH_M) -> np.ndarray:
    """Read cells at or above the depth (NaN depth is never flooded)."""
    d = np.where(np.isfinite(depth), depth, 0.0)
    return read & (d >= depth_m)


def share_flooded(depth: np.ndarray, read: np.ndarray, depth_m: float = DEPTH_M) -> float:
    n = int(read.sum())
    if n == 0:
        raise ValueError("no read cell")
    return float(flooded(depth, read, depth_m).sum() / n)


def largest_connected_m2(
    depth: np.ndarray, read: np.ndarray, depth_m: float = DEPTH_M, cell_m2: float = CELL_AREA_M2
) -> float:
    wet = flooded(depth, read, depth_m)
    if not wet.any():
        return 0.0
    labels, n = ndimage.label(wet, structure=STRUCTURE)
    sizes = np.bincount(labels.ravel())[1:]
    return float(sizes.max() * cell_m2)


def sensor_share(depths: np.ndarray, depth_m: float = DEPTH_M) -> float:
    """Share of sensors at or above the depth; NaN when no sensor is given."""
    d = np.asarray(depths, float)
    d = d[np.isfinite(d)] if d.size else d
    if d.size == 0:
        return float("nan")
    return float((d >= depth_m).mean())


def sensor_cells(
    xy: np.ndarray, read: np.ndarray, west: float, north: float, cell: float, radius_m: float = 10.0
) -> np.ndarray:
    """Flat cell index for each sensor (x, y in EPSG:32618): its own cell when read, else the
    nearest read cell whose centre lies within ``radius_m`` [P]; -1 when there is none."""
    h, w = read.shape
    out = np.full(len(xy), -1, dtype=int)
    for k, (x, y) in enumerate(np.asarray(xy, float)):
        c = int((x - west) // cell)
        r = int((north - y) // cell)
        if 0 <= r < h and 0 <= c < w and read[r, c]:
            out[k] = r * w + c
            continue
        best, best_d = -1, radius_m
        span = int(np.ceil(radius_m / cell)) + 1
        for rr in range(max(r - span, 0), min(r + span + 1, h)):
            for cc in range(max(c - span, 0), min(c + span + 1, w)):
                if not read[rr, cc]:
                    continue
                cx = west + cell * (cc + 0.5)
                cy = north - cell * (rr + 0.5)
                dist = float(np.hypot(cx - x, cy - y))
                if dist <= best_d:
                    best, best_d = rr * w + cc, dist
        out[k] = best
    return out


def area_pixel_weights(
    idx: np.ndarray, wts: np.ndarray, area: np.ndarray, n_pixels: int
) -> np.ndarray:
    """Weight of each forcing pixel in the study-area mean of the bilinear rain (sums to 1)."""
    sel = area.ravel()
    pw = np.bincount(idx[sel].ravel(), weights=wts[sel].ravel(), minlength=n_pixels)
    return pw / pw.sum()


def peak_hour_mm(hourly_pixels: np.ndarray, pixel_w: np.ndarray) -> float:
    """(hours, pixels) rain in mm to the largest hour of the weighted mean."""
    a = np.asarray(hourly_pixels, float).reshape(len(hourly_pixels), -1)
    if a.size == 0:
        return 0.0
    return float((a @ pixel_w).max())


def all_indices(
    depth: np.ndarray,
    read: np.ndarray,
    sensor_idx: np.ndarray,
    hourly_pixels: np.ndarray,
    pixel_w: np.ndarray,
    depth_m: float = DEPTH_M,
) -> dict[str, float]:
    """The four indices of one modelled year or day (depth grid, rain in mm per hour)."""
    flat = np.where(np.isfinite(depth), depth, 0.0).ravel()
    s = sensor_idx[sensor_idx >= 0]
    return {
        "a_share": share_flooded(depth, read, depth_m),
        "b_largest_m2": largest_connected_m2(depth, read, depth_m),
        "c_sensors": sensor_share(flat[s], depth_m),
        "d_peak_1h_mm": peak_hour_mm(hourly_pixels, pixel_w),
    }
