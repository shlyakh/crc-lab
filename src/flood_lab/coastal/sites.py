"""C3 and C5: one ground level and one water level per substation, and the transfer function.

The requirement defines coastal depth at an asset as the still-water level at the site less the
asset's ground level from the 1 m lidar, floored at 0 (coastal requirements, section 3).

* **Ground level of a site** [P]: the ``GROUND_PERCENTILE``-th percentile of the open ground
  inside its outline (pixels not under a roof). Not the lowest pixel and not the rain study's
  lead depth (the depth exceeded on 25 m2): Farragut's outline runs to the bulkhead, and about
  1,150 m2 of it, within 2 to 20 m of the river, is the bank below 2.8 m. Read that way the site
  would be "wet" at 1.5 m, below every spring tide's reach of the yard. The 5th percentile is
  2.89 m at Farragut; the owner's filing gives the site's lowest ground as +9.6 ft NAVD88
  (2.93 m).
* **Water level at a site**: the median peak water level of the wet pixels inside the outline
  that the rain study reads (not mostly roofed, not water from the start); none when no such
  pixel was wet. Not the highest: in the Sandy replay 98% of Farragut's 33,500 wet pixels peak
  between 3.437 and 3.442 m and one cell at 3.59 m, a splash of the solver, not a level.
* **Transfer function**: from the peak level at the river boundary to depth at the site. Between
  rungs of the ladder the water level at the site is interpolated linearly in the boundary peak.
  Up to the highest rung at which no cell of the site was wet, the site is dry (what the run
  showed), even where its ground level is lower: a sill keeps the water out. Above the top rung
  nothing is returned (no extrapolation). Below the lowest rung the lowest rung's difference
  between boundary and site is kept.
* **Protected case**: dry while the boundary peak is below the design level; at or above it, the
  unprotected depth (the wall is overtopped and the yard fills).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

#: percentile of the open ground inside an outline taken as the asset's ground level [P]
GROUND_PERCENTILE = 5.0
#: search step for the wetting level, metres
_TOL_M = 1e-9


def reference_ground(ground: np.ndarray, inside: np.ndarray, roofs: np.ndarray) -> float:
    open_ground = inside & ~roofs & np.isfinite(ground)
    if not open_ground.any():
        raise ValueError("the outline holds no open ground")
    return float(np.percentile(ground[open_ground], GROUND_PERCENTILE))


def site_level(level: np.ndarray, inside: np.ndarray) -> float | None:
    """The median water level of the wet pixels inside an outline; ``None`` when nothing inside
    was wet. ``level`` is NaN where a pixel was dry or is not read."""
    values = level[inside & np.isfinite(level)]
    return float(np.median(values)) if values.size else None


@dataclass(frozen=True)
class Transfer:
    """Depth at one site against the peak still-water level at the river boundary."""

    site: str
    ground_m: float
    peaks: tuple[float, ...]
    levels: tuple[float | None, ...]  # water level at the site per rung; None: dry
    design_level_m: float | None = None

    @classmethod
    def from_rungs(cls, site: str, ground_m: float, rungs: list[tuple[float, float | None]]):
        peaks = tuple(float(p) for p, _ in rungs)
        levels = tuple(None if v is None else float(v) for _, v in rungs)
        if any(b <= a for a, b in zip(peaks, peaks[1:], strict=False)):
            raise ValueError(f"{site}: the rungs' peaks must rise")
        wet = [v for v in levels if v is not None]
        if any(b < a - 1e-9 for a, b in zip(wet, wet[1:], strict=False)):
            raise ValueError(f"{site}: the water level at the site falls as the peak rises")
        first = next((i for i, v in enumerate(levels) if v is not None), None)
        if first is not None and any(v is None for v in levels[first:]):
            raise ValueError(f"{site}: dry at a rung above one at which it was wet")
        return cls(site, float(ground_m), peaks, levels)

    @property
    def top_m(self) -> float:
        return self.peaks[-1]

    @property
    def last_dry_m(self) -> float | None:
        """The highest rung at which no cell of the site was wet."""
        dry = [p for p, v in zip(self.peaks, self.levels, strict=True) if v is None]
        return dry[-1] if dry else None

    @property
    def sill(self) -> bool:
        """True when the site was seen dry at a boundary level above its own ground level."""
        return (
            self.last_dry_m is not None
            and self.last_dry_m > self.ground_m
            and any(v is not None for v in self.levels)
        )

    def level_at_site(self, peak_m: float) -> float | None:
        if peak_m > self.top_m + _TOL_M:
            raise ValueError(f"{self.site}: {peak_m:g} m is above the top of the ladder")
        wet = [(p, v) for p, v in zip(self.peaks, self.levels, strict=True) if v is not None]
        if not wet or (self.last_dry_m is not None and peak_m <= self.last_dry_m):
            return None
        p, v = (np.array(x) for x in zip(*wet, strict=True))
        if peak_m <= p[0]:
            return float(peak_m - (p[0] - v[0]))
        return float(np.interp(peak_m, p, v))

    def depth(self, peak_m: float) -> float:
        level = self.level_at_site(peak_m)
        if level is None:
            return 0.0
        if self.design_level_m is not None and peak_m < self.design_level_m:
            return 0.0
        return max(0.0, level - self.ground_m)

    def wetting_level(self) -> float | None:
        """The lowest boundary peak above which the depth is above 0; ``None`` if dry on the
        whole ladder."""
        if self.depth(self.top_m) <= 0:
            return None
        lo = self.peaks[0] if self.last_dry_m is None else self.last_dry_m
        lo = min(lo, self.top_m)
        if self.depth(lo) > 0:  # wet at and below the lowest rung: solve below it
            lo = self.ground_m + (self.peaks[0] - self.levels[0])  # type: ignore[operator]
            if self.design_level_m is not None:
                lo = max(lo, self.design_level_m)
            return float(lo)
        hi = self.top_m
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if self.depth(mid) > 0:
                hi = mid
            else:
                lo = mid
        return float(hi if hi - lo < 1e-6 else hi)

    def protected(self, design_level_m: float) -> Transfer:
        return replace(self, design_level_m=float(design_level_m))


def outlines(site: Path, shape: tuple[int, int]) -> dict[str, tuple[str, np.ndarray]]:
    """Name and pixel mask of every kept substation, on the 1 m pixels of the square."""
    import geopandas as gpd

    from flood_lab.hazard import at_assets as aa

    gdf = gpd.read_file(site / "data" / "substations.geojson").to_crs("EPSG:32618")
    gdf = gdf[gdf["reviewed"].astype(str).str.startswith("kept")]
    out = {}
    for loc, group in gdf.groupby("LocNumber", sort=True):
        geoms = [g if g.geom_type == "Polygon" else g.buffer(1.0) for g in group.geometry]
        name = next((n for n in group["name"] if isinstance(n, str) and n), "(no name)")
        out[str(loc)] = (name, aa._rasterize(geoms, shape))
    return out


def read_sites(cache: Path, site: Path) -> dict[str, dict]:
    """Ground statistics of every kept substation from the model terrain."""
    from flood_lab.domain import GRID, TERRAIN_MARGIN_M
    from flood_lab.hazard import at_assets as aa

    dem, _ = aa._read(cache / "f3" / "model" / "dem_model_1m.tif")
    bld, _ = aa._read(cache / "f3" / "model" / "buildings_1m.tif")
    zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
    off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
    bld = bld[off : off + GRID.height * k, off : off + GRID.width * k].astype(bool)
    ground = aa.pixel_ground(dem, zb)
    out = {}
    for loc, (name, inside) in outlines(site, ground.shape).items():
        open_ground = ground[inside & ~bld]
        out[loc] = {
            "name": name,
            "ground_m": round(reference_ground(ground, inside, bld), 3),
            "ground_lowest_m": round(float(open_ground.min()), 3),
            "ground_median_m": round(float(np.median(open_ground)), 3),
            "open_ground_m2": int(open_ground.size),
            "outline_m2": int(inside.sum()),
        }
    return out


def levels_at_sites(depth_1m: np.ndarray, ground_1m: np.ndarray, site: Path) -> dict[str, dict]:
    """Water level and depths at each kept substation from a depth raster on the 1 m pixels
    (NaN where not read): the level (median of depth + ground where depth > 0), the rain study's
    lead depth and the deepest pixel."""
    out = {}
    wet = np.where(np.isfinite(depth_1m) & (depth_1m > 0), depth_1m + ground_1m, np.nan)
    for loc, (_, inside) in outlines(site, depth_1m.shape).items():
        d = depth_1m[inside & np.isfinite(depth_1m)]
        d = np.sort(d)[::-1] if d.size else np.array([0.0])
        out[loc] = {
            "level_m": site_level(wet, inside),
            "lead_depth_25m2_m": round(float(d[min(25, len(d)) - 1]), 3),
            "max_depth_m": round(float(d.max()), 3),
            "wet_m2": int((d > 0).sum()),
        }
    return out


# --- the transfer table, as written by checks/c3_ladder.py ------------------------------------

TRANSFER_COLUMNS = (
    "source",
    "LocNumber",
    "name",
    "ground_m",
    "peak_m",
    "level_at_site_m",
    "depth_m",
    "lead_depth_25m2_m",
    "max_depth_m",
    "wet_m2",
)
#: where the transfer table is committed
TRANSFER_CSV = Path("data") / "coastal" / "transfer_functions.csv"
SOURCES = ("sfincs", "bathtub")


def load_transfers(path: Path, source: str) -> dict[str, Transfer]:
    """The transfer function of every site from the committed table, for one source
    ("sfincs": the solver's ladder; "bathtub": the connected bathtub of C4)."""
    import csv

    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")
    rows: dict[str, list[dict]] = {}
    with Path(path).open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["source"] == source:
                rows.setdefault(row["LocNumber"], []).append(row)
    if not rows:
        raise ValueError(f"{path} has no rows of source {source!r}")
    out = {}
    for loc, group in rows.items():
        group.sort(key=lambda r: float(r["peak_m"]))
        out[loc] = Transfer.from_rungs(
            loc,
            float(group[0]["ground_m"]),
            [
                (float(r["peak_m"]), float(r["level_at_site_m"]) if r["level_at_site_m"] else None)
                for r in group
            ],
        )
    return out
