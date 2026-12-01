"""C9 step 6: the model's wet area against FEMA's 1% and 0.2% annual-chance flood hazard areas.

* **FEMA's areas** (flood hazard zones, ``S_FLD_HAZ_AR``): the 1% annual-chance area is zones AE
  and VE with ``SFHA_TF`` = "T"; the 0.2% area is those plus zone X with subtype "0.2 PCT ANNUAL
  CHANCE FLOOD HAZARD". Zone "OPEN WATER" is in neither map and its cells are not compared.
  A 5 m cell belongs to a zone when its centre does (rasterio's default rule).
* **The model's wet area at a level**: on each 5 m cell, the peak depth (peak level less the
  cell's lowest level, ``sandy_replay.cell_depth``) interpolated linearly in the boundary peak
  between the two rungs around the level; wet at ``sandy_replay.WET_M`` or more. Cells are read
  as C2's extent check reads them (not mostly under roofs, not holding water from the start).
* FEMA's levels include wave effects (VE zones; base flood elevations with wave setup and
  runup); the model is still water, so FEMA's 1% area is expected to be the larger.
"""

from __future__ import annotations

import numpy as np

ONE_PCT_ZONES = ("AE", "VE")
POINT_TWO_SUBTYPE = "0.2 PCT ANNUAL CHANCE FLOOD HAZARD"
OPEN_WATER = "OPEN WATER"


def zone_sets(frame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Per polygon of a flood hazard zone table: in the 1% area, in the 0.2% area, open water."""
    zone = frame["FLD_ZONE"].astype(str).to_numpy()
    sfha = frame["SFHA_TF"].astype(str).to_numpy()
    subtype = frame["ZONE_SUBTY"].fillna("").astype(str).to_numpy()
    one = np.isin(zone, ONE_PCT_ZONES) & (sfha == "T")
    point_two = one | ((zone == "X") & (subtype == POINT_TWO_SUBTYPE))
    return one, point_two, zone == OPEN_WATER


def depth_at_level(level: float, peaks, depths: list[np.ndarray]) -> tuple[np.ndarray, list]:
    """Cell depths at ``level``, interpolated linearly between the rungs around it, and the rungs
    used. A level outside the rungs is refused (nothing is extrapolated)."""
    p = np.asarray(peaks, float)
    if level < p[0] - 1e-9 or level > p[-1] + 1e-9:
        raise ValueError(f"{level:g} m is outside the rungs {p[0]:g} to {p[-1]:g} m")
    at = np.nonzero(np.isclose(p, level, rtol=0, atol=1e-9))[0]
    if at.size:
        return np.asarray(depths[at[0]], float), [float(p[at[0]])]
    k = int(np.clip(np.searchsorted(p, level, side="right") - 1, 0, p.size - 2))
    w = (level - p[k]) / (p[k + 1] - p[k])
    d = (1 - w) * np.asarray(depths[k], float) + w * np.asarray(depths[k + 1], float)
    return d, [float(p[k]), float(p[k + 1])]


def rasterize_cells(geoms, shape: tuple[int, int], west: float, north: float, cell: float):
    """Cells (rows from the north) whose centre lies in any of ``geoms``."""
    from rasterio import features
    from rasterio.transform import from_origin

    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros(shape, bool)
    return features.rasterize(
        ((g, 1) for g in geoms),
        out_shape=shape,
        transform=from_origin(west, north, cell, cell),
        dtype="uint8",
    ).astype(bool)
