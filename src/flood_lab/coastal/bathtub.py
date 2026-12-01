"""C4: the connected bathtub, a cross-check of the solver's ladder and its fallback.

Every 1 m pixel whose ground lies below a still-water level, and that is joined to the river by
pixels that also lie below it (edge to edge, not corner to corner), holds water to that level.
Nothing flows: the level is the same everywhere, at once, for ever. It is therefore an upper bound
on the depth a real storm tide of that peak reaches behind a narrow opening, and it knows nothing
of walls and bulkheads the lidar does not show.

The ground is the model's terrain (buildings raised as obstacles) read as the rain runs read it
(``at_assets.masked_depth``'s rules: cells mostly under roofs and cells holding water from the
start are not read), so the depth at a substation is the same measure in both.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

#: ground below this level is the river (the lidar's flattened water surface is -1.62 m) [P]
RIVER_BELOW_M = -1.0


def connected_depth(ground: np.ndarray, level: float, seed: np.ndarray) -> np.ndarray:
    """Depth (``level`` less ground) where the ground is below ``level`` and joined to ``seed``
    through pixels below it, sharing an edge; 0 elsewhere."""
    from scipy import ndimage

    if not seed.any():
        raise ValueError("no river pixel to start from")
    below = np.isfinite(ground) & (ground < level)
    labels, _ = ndimage.label(below | seed)
    reached = np.isin(labels, np.unique(labels[seed])) & below
    return np.where(reached, level - ground, 0.0)


def site_depths(level: float, cache: Path, site: Path) -> list[dict]:
    """The bathtub's depth at each kept substation for one level, by ``at_assets``'s rules."""
    from flood_lab.domain import GRID, TERRAIN_MARGIN_M
    from flood_lab.hazard import at_assets as aa
    from flood_lab.hazard.calibration import START_LEVEL_M

    dem, _ = aa._read(cache / "f3" / "model" / "dem_model_1m.tif")
    bld, _ = aa._read(cache / "f3" / "model" / "buildings_1m.tif")
    zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
    off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
    rows, cols = slice(off, off + GRID.height * k), slice(off, off + GRID.width * k)
    bld = bld[rows, cols].astype(bool)
    ground = aa.pixel_ground(dem, zb)
    depth = connected_depth(ground, level, ground < RIVER_BELOW_M)
    roofed = bld.reshape(GRID.height, k, GRID.width, k).mean(axis=(1, 3)) >= aa.MAX_ROOF_SHARE
    standing = zb < START_LEVEL_M
    depth[np.repeat(np.repeat(roofed | standing, k, axis=0), k, axis=1)] = np.nan
    return aa.substation_depths(depth, bld, site / "data" / "substations.geojson")
