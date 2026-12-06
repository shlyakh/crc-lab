"""Coastal part of the "my building" page: the coastal study's rule, citywide (decided 2026-12-06).

The coastal stage reads depth at a building from model runs inside the study square (C9). For the
whole city the page uses the coastal study's simpler measure, the one its summary names for P(wet):
still-water level at the site less the site's ground level. Rules (each also stated on the page):

- MC-1 Where: only buildings within ``page_mine.NEAR_M`` of FEMA's preliminary 1% or 0.2%
  annual-chance area (``sources.fema_zones.areas``), so that ground below the sea's level but cut
  off from it stays dry. The area, the FEMA zone and the highest base flood elevation of a 1%
  polygon within that distance are kept for display.
- MC-2 Hazard: the still-water curve of the nearest NACCS save point (``sources.chs_city``) whose
  expected-value and 95%-limit curves both have values from 1 year to the cap; read with the
  coastal study's rules (``coastal.hazard``): NAVD88 = MSL + CHS's key for the save point, linear
  in level against log(return period), capped at ``hazard.cap_years()`` and shifted by
  ``hazard.default_shift_m()`` (1992 to 2026 sea level). Central is the expected value, high the
  95% limit. The study's low curve is a FEMA transect at its site and has no citywide equivalent:
  there is no low curve here.
- MC-3 Depth on the ground: level less the city's ground elevation at the building (``z_grade``,
  lowest adjacent grade, feet NAVD88), the C9 measure with the city's ground in place of lidar.
  No walls, no waves, no time for water to travel: an upper bound, as the study's bathtub (C4).
- MC-4 Curves: FAST's coastal A-zone table where it has a row for the building, else the rain
  curve (C10, decision D4); the rain study's rules BD-1 to BD-4 and BD-6 as for rain.
- MC-5 Expected loss a year: the mean over years of the damage at the year's highest level,
  integrated over annual exceedance probability on ``GRID_Y``; years rarer than the cap count at
  the cap's damage (C6's lower-bound rule). The page does the sum (calc.js); this module ships the
  levels on the grid.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import shapely

from .coastal import hazard
from .curves.readers import FOOT_M
from .sources import chs_city, fema_zones

#: MC-5: return periods at which levels are shipped: 61 log-spaced from 1 to 1000 years, and 500
GRID_Y = tuple(sorted({round(float(t), 6) for t in np.logspace(0, 3, 61)} | {500.0}))
#: return periods shown as rows on the page
SHOWN_Y = (10.0, 100.0, 500.0)


def chs_curve(text: str, key_m: float, conf: str, name: str) -> hazard.HazardCurve:
    """A normalised CHS CSV (``chs_city.normalise``) as ``hazard.load_chs`` reads it."""
    rows = list(csv.DictReader(io.StringIO(text)))
    units = {r["unit"].strip() for r in rows}
    datums = {r["datum"].strip() for r in rows}
    if units != {"m"} or not datums <= {"MSL", "NAVD88"} or len(datums) != 1:
        raise ValueError(f"{name}: unit {units} or datum {datums} not accepted")
    shift = key_m if datums == {"MSL"} else 0.0
    pairs = []
    for r in rows:
        value = r[hazard.CONFS[conf]].strip()
        if value == "" or value.lower() == "nan":
            continue
        pairs.append((float(r["return_period_y"]), float(value) + shift))
    pairs.sort()
    t, z = (np.array(x) for x in zip(*pairs, strict=True))
    return hazard.HazardCurve(
        name=f"CHS save point {name}, {conf}",
        source=f"USACE Coastal Hazards System, NACCS, save point {name}",
        vintage="NACCS, base + 96 random tides; epoch not stated (1992 assumed [P])",
        return_period_y=t,
        level_m=z,
        tag="S",
    )


def complete(curve: hazard.HazardCurve, cap_y: float) -> bool:
    """MC-2: values from 1 year to the cap."""
    return curve.return_period_y[0] <= 1.0 and curve.return_period_y[-1] >= cap_y


def save_point_curves(root: Path) -> dict[str, dict[str, Any]]:
    """MC-2: every save point in the city box with a complete pair of curves."""
    points = chs_city.save_points(root)
    record = json.loads((Path(root) / chs_city.FOLDER / "query.json").read_text())
    cap, shift = hazard.cap_years(), hazard.default_shift_m()
    out = {}
    for sp, entry in record["files"].items():
        if entry.get("status") != 200 or sp not in points:
            continue
        text = chs_city.normalise(Path(root) / chs_city.FOLDER / entry["file"])
        key = points[sp]["msl_to_navd88_m"]
        if not np.isfinite(key):
            continue
        try:
            central = chs_curve(text, key, "mean", sp)
            high = chs_curve(text, key, "cl95", sp)
        except ValueError:
            continue  # fewer than two values, or levels not increasing: not a usable curve
        if not (complete(central, cap) and complete(high, cap)):
            continue
        out[sp] = {
            "lat": points[sp]["lat"],
            "lon": points[sp]["lon"],
            "central": central.capped(cap).shifted(shift),
            "high": high.capped(cap).shifted(shift),
            "sha256": entry["sha256"],
        }
    return out


def levels(curve: hazard.HazardCurve) -> list[float]:
    """MC-5: levels in m NAVD88 on ``GRID_Y``."""
    return [round(float(z), 4) for z in curve.level(np.array(GRID_Y))]


def nearest(points: np.ndarray, targets: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Index of the nearest target and the distance, for points and targets in one CRS."""
    tree = shapely.STRtree(targets)
    pairs, dist = tree.query_nearest(points, return_distance=True, all_matches=False)
    idx = np.full(len(points), -1)
    out = np.full(len(points), np.nan)
    idx[pairs[0]] = pairs[1]
    out[pairs[0]] = dist
    return idx, out


def fema_near(
    points: np.ndarray, areas: gpd.GeoDataFrame, near_ft: float
) -> tuple[np.ndarray, list[str], list[float | None]]:
    """MC-1 for points in EPSG:2263: area (1 = 1%, 2 = 0.2%, 0 = neither), the FEMA zone of the
    1% polygon (or "X" for the 0.2% area) and the highest base flood elevation (ft) of a 1% polygon
    with one, within ``near_ft``."""
    parts = areas.to_crs(2263).explode(index_parts=False).reset_index(drop=True)
    tree = shapely.STRtree(parts.geometry.values)
    i, j = tree.query(points, predicate="dwithin", distance=near_ft)
    area = np.zeros(len(points), dtype=np.int8)
    zone = [""] * len(points)
    bfe: list[float | None] = [None] * len(points)
    for p, q in zip(i, j, strict=True):
        row = parts.iloc[q]
        code = 1 if row["area"] == "1pct" else 2
        if area[p] == 0 or code < area[p]:
            area[p] = code
            zone[p] = str(row["FLD_ZONE"]) if code == 1 else "X"
        value = row["STATIC_BFE"]
        if code == 1 and value is not None and np.isfinite(value) and value > 0:
            bfe[p] = max(bfe[p] or 0.0, float(value))
    return area, zone, bfe


def build_city(
    root: Path, lonlat: gpd.GeoSeries, near_m: float
) -> tuple[dict[str, np.ndarray | list], dict[str, Any], dict[str, Any]]:
    """MC-1 and MC-2 for every keyed building: arrays by building, save point files, meta."""
    points = lonlat.to_crs(2263).values
    zones, zone_record = fema_zones.read(root)
    area, zone, bfe = fema_near(points, fema_zones.areas(zones), near_m / FOOT_M)
    curves = save_point_curves(root)
    ids = sorted(curves, key=int)
    sp_points = (
        gpd.GeoSeries(
            gpd.points_from_xy([curves[s]["lon"] for s in ids], [curves[s]["lat"] for s in ids]),
            crs=4326,
        )
        .to_crs(2263)
        .values
    )
    coastal = np.flatnonzero(area > 0)
    near_idx, near_ft = nearest(points[coastal], sp_points)
    sp = np.full(len(points), "", dtype=object)
    dist_m = np.full(len(points), np.nan)
    sp[coastal] = [ids[k] for k in near_idx]
    dist_m[coastal] = near_ft * FOOT_M
    used = sorted(set(sp[coastal]), key=int)
    files = {
        s: {
            "sp": s,
            "lat": curves[s]["lat"],
            "lon": curves[s]["lon"],
            "central": levels(curves[s]["central"]),
            "high": levels(curves[s]["high"]),
        }
        for s in used
    }
    record = json.loads((Path(root) / chs_city.FOLDER / "query.json").read_text())
    statuses: dict[str, int] = {}
    for entry in record["files"].values():
        statuses[str(entry["status"])] = statuses.get(str(entry["status"]), 0) + 1
    meta = {
        "grid_y": list(GRID_Y),
        "shown_y": list(SHOWN_Y),
        "cap_y": hazard.cap_years(),
        "shift_m": hazard.default_shift_m(),
        "counts": {
            "buildings_in_1pct": int((area == 1).sum()),
            "buildings_in_0_2pct_only": int((area == 2).sum()),
            "save_points_in_box": record.get("save_points_in_box"),
            "save_point_files": statuses,
            "save_points_complete": len(curves),
            "save_points_used": len(used),
            "distance_m_median": round(float(np.nanmedian(dist_m[coastal])), 1)
            if len(coastal)
            else None,
            "distance_m_max": round(float(np.nanmax(dist_m[coastal])), 1) if len(coastal) else None,
        },
        "sources": {
            "fema_prelim_nfhl_layer21": {
                "features": zone_record["features"],
                "fetched_at": zone_record["files"][0]["fetched_at"],
            },
            "chs": {"files": len(record["files"]), "url_pattern": chs_city.URL},
        },
    }
    arrays = {"area": area, "zone": zone, "bfe": bfe, "sp": sp, "dist_m": dist_m}
    return arrays, files, meta
