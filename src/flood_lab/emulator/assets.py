"""F9: depths at the assets from a peak-level grid, fast enough for thousands of synthetic years.

``at_assets`` reads one run in about 4 s, most of it spent rasterising 17,750 wall bands. Here the
geometry is prepared once (``Geometry.build``) and each grid costs a gather and a reduction. The
rules are ``at_assets``'s own, unchanged:

* depth at a 1 m pixel = peak level of its 5 m cell less the pixel's ground (model terrain, never
  below the cell's ``zb``: CH-21), floored at 0; a cell never wet (level NaN) gives 0;
* pixels in cells at least ``MAX_ROOF_SHARE`` roofed, or holding water from the start, are not read;
* building: the deepest readable pixel of its 2 m band outside every footprint (NaN when the band
  has no readable pixel); substation: the depth exceeded on ``LEAD_AREA_M2`` of the site's open
  ground.

``tests/flood/test_f9_assets.py`` checks the result against the F4 per-run files.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from flood_lab.domain import GRID, TERRAIN_MARGIN_M
from flood_lab.hazard import at_assets
from flood_lab.hazard.calibration import START_LEVEL_M


@dataclass
class Geometry:
    cell: np.ndarray  # flat 5 m cell index of every band pixel (sorted by building)
    ground: np.ndarray  # ground of every band pixel, m
    starts: np.ndarray  # first band pixel of each building (len = buildings)
    readable: np.ndarray  # bool per building: some band pixel is read
    site_ids: list[str]
    site_cell: list[np.ndarray]  # per site, flat cell index of its open-ground pixels
    site_ground: list[np.ndarray]

    @classmethod
    def build(cls, cache: Path, site: Path, footprints) -> Geometry:
        import geopandas as gpd
        from rasterio import features

        model = cache / "f3" / "model"
        dem, _ = at_assets._read(model / "dem_model_1m.tif")
        bld, _ = at_assets._read(model / "buildings_1m.tif")
        zb, _ = at_assets._read(model / "zb_5m.tif")
        off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
        rows = slice(off, off + GRID.height * k)
        cols = slice(off, off + GRID.width * k)
        bld = bld[rows, cols].astype(bool)
        ground = at_assets.pixel_ground(dem, zb)
        roofed = bld.reshape(GRID.height, k, GRID.width, k).mean(axis=(1, 3)) >= (
            at_assets.MAX_ROOF_SHARE
        )
        skip = np.repeat(np.repeat(roofed | (zb < START_LEVEL_M), k, axis=0), k, axis=1)
        shape = ground.shape
        pr, pc = np.indices(shape, sparse=True)
        cell_of = (pr // k) * GRID.width + (pc // k)
        bands = [g.buffer(at_assets.BAND_M).difference(g) for g in footprints.geometry]
        labels = features.rasterize(
            ((b, i + 1) for i, b in enumerate(bands) if not b.is_empty),
            out_shape=shape,
            transform=at_assets._square_transform(),
            dtype="int32",
        )
        labels = np.where(bld | skip, 0, labels)
        flat = labels.ravel()
        pick = np.flatnonzero(flat)
        order = np.argsort(flat[pick], kind="stable")
        pick = pick[order]
        lab = flat[pick] - 1
        n = len(bands)
        counts = np.bincount(lab, minlength=n)
        starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
        cells = np.broadcast_to(cell_of, shape).ravel()
        gdf = gpd.read_file(site).to_crs("EPSG:32618")
        gdf = gdf[gdf["reviewed"].astype(str).str.startswith("kept")]
        site_ids, site_cell, site_ground = [], [], []
        for loc, group in gdf.groupby("LocNumber", sort=True):
            geoms = [g if g.geom_type == "Polygon" else g.buffer(1.0) for g in group.geometry]
            inside = at_assets._rasterize(geoms, shape) & ~bld & ~skip
            idx = np.flatnonzero(inside.ravel())
            site_ids.append(str(loc))
            site_cell.append(cells[idx].astype(np.int32))
            site_ground.append(ground.ravel()[idx])
        return cls(
            cells[pick].astype(np.int32),
            ground.ravel()[pick],
            starts.astype(np.int64),
            counts > 0,
            site_ids,
            site_cell,
            site_ground,
        )

    def depths(self, level_5m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(walls per footprint, lead depth per site) for one peak-level grid (NaN = never wet)."""
        lv = level_5m.astype("float64").ravel()
        d = lv[self.cell] - self.ground
        d = np.where(np.isfinite(d), np.maximum(d, 0.0), 0.0)
        walls = np.zeros(len(self.starts))
        if d.size:
            nonempty = self.readable
            walls[nonempty] = np.maximum.reduceat(d, self.starts[nonempty])
        walls[~self.readable] = np.nan
        lead = []
        for cells, g in zip(self.site_cell, self.site_ground, strict=True):
            if not len(cells):
                lead.append(0.0)
                continue
            s = lv[cells] - g
            s = np.sort(np.where(np.isfinite(s), np.maximum(s, 0.0), 0.0))[::-1]
            # rounded to the millimetre, as at_assets reports it and F4 stored it
            lead.append(round(float(s[min(at_assets.LEAD_AREA_M2, len(s)) - 1]), 3))
        return walls, np.array(lead)
