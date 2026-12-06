"""Map tiles of the "my building" page (site/flood/mine/map.js): flood maps near the building.

``python -m flood_lab.page_mine_map`` reads the four NYC Stormwater Flood Maps
(``sources.nyc_flood_maps``) and FEMA's preliminary flood zones for the city
(``sources.fema_zones``) and writes under ``site/flood/data/mine/map/`` one GeoJSON file per cell
of a fixed longitude-latitude grid, plus ``index.json``. No tile tool is used: the files are
plain GeoJSON that the page fetches for the cells in view.

Transformation statement:

1. Stormwater maps: each scenario's polygons as ``nyc_flood_maps.read_polygons`` gives them
   (EPSG:2263, US survey feet, the publisher's ``Flooding_Category`` as ``code``), split into
   single polygons. All three codes are kept: 1 nuisance, 2 deep and contiguous, 3 future high
   tides. Scenarios are numbered by their place in ``page_mine.SCENARIO_ORDER``.
2. FEMA: the preliminary map's features as ``fema_zones.read`` gives them, reduced by
   ``fema_zones.areas`` to the 1% annual-chance area (``a`` "1") and the 0.2% area (``a`` "2",
   zone X shaded); other zones and open water are dropped. Moved to EPSG:2263, split into single
   polygons. The query's bounding box reaches into New Jersey; what it returned there is kept.
3. Every polygon is simplified in EPSG:2263 (Douglas-Peucker, topology kept) with tolerance
   ``TOLERANCE_M`` metres; a polygon that collapses is dropped. Polygons of one class are
   simplified one by one, so neighbouring classes can part or overlap by up to the tolerance.
4. The simplified polygons go to EPSG:4326 (longitude, latitude; NAD83 and WGS84 are not told
   apart, about 1 m here) and are cut by the grid: cell ``col_row`` covers longitude
   ``ORIGIN[0] + col * CELL`` to ``+ CELL`` and latitude ``ORIGIN[1] + row * CELL`` to ``+ CELL``.
5. Coordinates are rounded to ``DECIMALS`` decimals (shapely ``set_precision``, which keeps the
   polygons valid); a piece that vanishes is dropped.
6. Within a cell, the pieces of one layer, scenario and class are written as one MultiPolygon
   (pieces collected, not merged). Properties: ``{"k":"r","s":scenario,"c":code}`` for rain,
   ``{"k":"f","a":"1"|"2"}`` for FEMA. No outlines are written: a polygon's outline would include
   the cell edges it was cut along, so the page draws FEMA areas as a hatch, not as outlines.
7. A cell with no piece gets no file. Files of a previous run that this run did not write are
   removed. ``index.json`` gives the grid, the cells, the tolerance, the decimals, the scenarios,
   the sources and the counts and sizes.

Nothing here changes a class or a zone: what is drawn is what the publishers mapped, within the
tolerance and the rounding.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import shapely

from lab_common.io import write_text_atomic

from . import cache, paths
from .curves.readers import FOOT_M
from .page_mine import SCENARIO_ORDER
from .sources import fema_zones, nyc_flood_maps

OUT = paths.SITE / "data" / "mine" / "map"
#: south-west corner of cell 0_0, degrees (longitude, latitude)
ORIGIN = (-74.4, 40.4)
#: cell size, degrees
CELL = 0.005
#: simplification tolerance, metres (statement, step 3)
TOLERANCE_M = 2.5
#: decimals of a coordinate (statement, step 5); 5 decimals is about 1 m
DECIMALS = 5
#: budget: largest tile and all tiles together, bytes
MAX_TILE_BYTES = 300_000
MAX_TOTAL_BYTES = 40_000_000
FEMA_AREA = {"1pct": "1", "0.2pct": "2"}

_POLY = ("Polygon", "MultiPolygon")


@dataclass(frozen=True)
class Grid:
    """A fixed grid in degrees; cell ``col_row``, counted from ``origin``."""

    origin: tuple[float, float] = ORIGIN
    cell: float = CELL

    def index(self, lon: float, lat: float) -> tuple[int, int]:
        """The cell holding a point (a point on an edge belongs to the cell east or north)."""
        col = math.floor(round((lon - self.origin[0]) / self.cell, 9))
        row = math.floor(round((lat - self.origin[1]) / self.cell, 9))
        return col, row

    def bounds(self, col: int, row: int) -> tuple[float, float, float, float]:
        x0 = round(self.origin[0] + col * self.cell, 9)
        y0 = round(self.origin[1] + row * self.cell, 9)
        return x0, y0, round(x0 + self.cell, 9), round(y0 + self.cell, 9)

    @staticmethod
    def name(col: int, row: int) -> str:
        return f"{col}_{row}"

    @staticmethod
    def parse(name: str) -> tuple[int, int]:
        col, row = name.split("_")
        return int(col), int(row)


GRID = Grid()


def _parts(geom: Any, kinds: tuple[str, ...]) -> list[Any]:
    """Single parts of ``geom`` whose type is in ``kinds`` (collections taken apart)."""
    out = []
    for part in shapely.get_parts(geom):
        t = part.geom_type
        if t == "GeometryCollection":
            out.extend(_parts(part, kinds))
        elif t in kinds and not part.is_empty:
            out.extend(shapely.get_parts(part) if t.startswith("Multi") else [part])
    return out


def _rounded(value: Any, decimals: int) -> Any:
    if isinstance(value, float):
        return round(value, decimals)
    return [_rounded(v, decimals) for v in value]


def _geometry(parts: list[Any], decimals: int) -> dict[str, Any]:
    geom = shapely.MultiPolygon(parts) if len(parts) > 1 else parts[0]
    mapped = shapely.geometry.mapping(geom)
    return {"type": mapped["type"], "coordinates": _rounded(mapped["coordinates"], decimals)}


def tile(
    geoms: Sequence[Any],
    props: Sequence[dict[str, Any]],
    grid: Grid = GRID,
    decimals: int = DECIMALS,
) -> dict[str, list[dict[str, Any]]]:
    """Statement steps 4 (cut) to 6 for polygons already in EPSG:4326: cell name to features.

    A line or point that a cut makes (a polygon touching a cell edge) is dropped. Features of a
    cell keep the order in which their properties first appear in ``props``.
    """
    geoms = np.asarray(geoms, dtype=object)
    if len(geoms) == 0:
        return {}
    keys = [json.dumps(p, sort_keys=True) for p in props]
    order = {k: i for i, k in reversed(list(enumerate(keys)))}
    west, south, east, north = shapely.total_bounds(geoms)
    c0, r0 = grid.index(west, south)
    c1, r1 = grid.index(east, north)
    cells = [(c, r) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)]
    boxes = np.array([shapely.box(*grid.bounds(c, r)) for c, r in cells], dtype=object)
    tree = shapely.STRtree(geoms)
    ib, ig = tree.query(boxes, predicate="intersects")
    cut = shapely.set_precision(shapely.intersection(geoms[ig], boxes[ib]), 10.0**-decimals)
    pieces: dict[tuple[int, str], list[Any]] = {}
    for b, g, piece in zip(ib, ig, cut, strict=True):
        if piece is None or piece.is_empty:
            continue
        parts = _parts(piece, _POLY)
        if parts:
            pieces.setdefault((int(b), keys[g]), []).extend(parts)
    out: dict[str, list[dict[str, Any]]] = {}
    for b, key in sorted(pieces, key=lambda bk: (bk[0], order[bk[1]])):
        name = grid.name(*cells[b])
        out.setdefault(name, []).append(
            {
                "type": "Feature",
                "properties": json.loads(key),
                "geometry": _geometry(pieces[(b, key)], decimals),
            }
        )
    return out


def simplified(frame: gpd.GeoDataFrame, tolerance_m: float) -> gpd.GeoDataFrame:
    """Statement step 3 for a frame in EPSG:2263: single polygons, simplified, then EPSG:4326."""
    if frame.crs is None or frame.crs.to_epsg() != 2263:
        raise ValueError(f"expected EPSG:2263, found {frame.crs}")
    parts = frame.explode(index_parts=False).reset_index(drop=True)
    geoms = shapely.simplify(parts.geometry.values, tolerance_m / FOOT_M, preserve_topology=True)
    parts = parts.set_geometry(gpd.GeoSeries(geoms, crs=frame.crs).values)
    parts = parts[~parts.geometry.is_empty & (parts.geometry.area > 0)]
    return parts.to_crs("EPSG:4326").reset_index(drop=True)


def rain_features(root: Path, tolerance_m: float) -> tuple[list[Any], list[dict], dict]:
    """Statement steps 1 and 3 for the stormwater maps."""
    geoms: list[Any] = []
    props: list[dict] = []
    counts: dict[str, Any] = {}
    for s, sid in enumerate(SCENARIO_ORDER):
        polygons = nyc_flood_maps.read_polygons(
            nyc_flood_maps.source_path(nyc_flood_maps.SCENARIOS[sid], root)
        )
        parts = simplified(polygons, tolerance_m)
        counts[sid] = {str(c): int((parts["code"] == c).sum()) for c in sorted(set(parts["code"]))}
        geoms.extend(parts.geometry.values)
        props.extend({"k": "r", "s": s, "c": int(c)} for c in parts["code"])
    return geoms, props, counts


def fema_features(root: Path, tolerance_m: float) -> tuple[list[Any], list[dict], dict, dict]:
    """Statement steps 2 and 3 for FEMA's preliminary zones."""
    zones, record = fema_zones.read(root)
    kept = fema_zones.areas(zones)[["area", "geometry"]].to_crs(nyc_flood_maps.SOURCE_CRS)
    parts = simplified(kept, tolerance_m)
    geoms: list[Any] = []
    props: list[dict] = []
    for area, poly in zip(parts["area"], parts.geometry.values, strict=True):
        p = {"k": "f", "a": FEMA_AREA[area]}
        geoms.append(poly)
        props.append(p)
    counts = {
        "features_read": len(zones),
        "polygons": {a: int((parts["area"] == k).sum()) for k, a in FEMA_AREA.items()},
    }
    fetched = [f["fetched_at"] for f in record["files"]]
    source = {
        "layer": record["layer"],
        "features": record["features"],
        "fetched_at": max(fetched) if fetched else None,
        "sha256": [f["sha256"] for f in record["files"]],
    }
    return geoms, props, counts, source


def _merge(*tiles: dict[str, list[dict]]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for t in tiles:
        for name, feats in t.items():
            out.setdefault(name, []).extend(feats)
    return out


def write(
    tiles: dict[str, list[dict]], out: Path, meta: dict[str, Any], grid: Grid = GRID
) -> dict[str, Any]:
    """Statement step 7: one file per cell, stale files removed, then ``index.json``."""
    sizes: dict[str, int] = {}
    for name in sorted(tiles, key=grid.parse):
        text = json.dumps(
            {"type": "FeatureCollection", "features": tiles[name]}, separators=(",", ":")
        )
        write_text_atomic(out / f"{name}.json", text)
        sizes[name] = len(text.encode("utf-8"))
    for old in out.glob("*_*.json"):
        if old.stem not in sizes:
            old.unlink()
    largest = max(sizes, key=sizes.__getitem__) if sizes else None
    index = {
        "grid": {
            "crs": "EPSG:4326",
            "origin": list(grid.origin),
            "cell_deg": grid.cell,
            "name": "<col>_<row>.json, col = floor((lon - origin[0]) / cell_deg), "
            "row = floor((lat - origin[1]) / cell_deg)",
        },
        **meta,
        "cells": sorted(sizes, key=grid.parse),
        "bytes": {
            "total": sum(sizes.values()),
            "max_tile": sizes[largest] if largest else 0,
            "max_tile_cell": largest,
            "budget_total": MAX_TOTAL_BYTES,
            "budget_tile": MAX_TILE_BYTES,
        },
    }
    write_text_atomic(out / "index.json", json.dumps(index, indent=1) + "\n")
    return index


def build(
    root: Path, out: Path = OUT, tolerance_m: float = TOLERANCE_M, fema: bool = True
) -> dict[str, Any]:
    rain_g, rain_p, rain_counts = rain_features(root, tolerance_m)
    parts: Iterable[dict[str, list[dict]]] = [tile(rain_g, rain_p)]
    sources: dict[str, Any] = {"9i7c-xyvv": {"zip_sha256": nyc_flood_maps.ZIP_SHA256}}
    counts: dict[str, Any] = {"rain_polygons": rain_counts}
    if fema:
        fema_g, fema_p, fema_counts, fema_source = fema_features(root, tolerance_m)
        parts = [*parts, tile(fema_g, fema_p)]
        sources["fema-prelim-nfhl-21"] = fema_source
        counts["fema"] = fema_counts
    else:
        sources["fema-prelim-nfhl-21"] = None
    tiles = _merge(*parts)
    counts["features_by_layer"] = {
        k: sum(1 for feats in tiles.values() for f in feats if f["properties"]["k"] == k)
        for k in ("r", "f")
    }
    counts["tiles"] = len(tiles)
    meta = {
        "tolerance_m": tolerance_m,
        "decimals": DECIMALS,
        "scenarios": [
            {"s": s, "id": sid, "title": nyc_flood_maps.SCENARIOS[sid].title}
            for s, sid in enumerate(SCENARIO_ORDER)
        ],
        "rain_codes": {str(k): v for k, v in nyc_flood_maps.LABELS.items()},
        "fema_areas": {"1": "1% annual chance (zones A, AE, AO, VE)", "2": "0.2% annual chance"},
        "sources": sources,
        "counts": counts,
    }
    return write(tiles, out, meta)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tolerance-m", type=float, default=TOLERANCE_M)
    parser.add_argument(
        "--rain-only", action="store_true", help="leave FEMA out (its download is missing)"
    )
    args = parser.parse_args(argv)
    index = build(cache.root(), tolerance_m=args.tolerance_m, fema=not args.rain_only)
    print(json.dumps({"counts": index["counts"], "bytes": index["bytes"]}, indent=1))


if __name__ == "__main__":
    main()
