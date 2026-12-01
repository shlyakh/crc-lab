"""C2: the Sandy replay against what was seen (FR-4, FR-9; verdict rules of requirements section 9).

Pure functions; the check ``flood_lab.checks.c2_sandy_replay`` reads the files and calls them.

* **Marks.** The USGS Short-Term Network answers for event 24 ("2012 Sandy"): the filtered list
  (``filteredhwms``) gives position, elevation, quality, type and county; the raw list adds
  ``stillwater``, ``approval``, ``survey_date`` and ``uncertainty``. Rows are joined on the mark's
  ``id``. Positions are projected from their horizontal datum (NAD83 here) to UTM 18N with pyproj.
* **Planning names.** The marks' names in requirements section 12.2 (HWM-NY-KIN-504 ...) are not
  labels the database carries (every ``label`` is "no_label"). A database row takes a planning
  name when it lies within ``MATCH_M`` of the planning position and its elevation is within
  ``MATCH_FT`` of the planning peak; the name is then matched, not confirmed.
* **Model level at a mark**: the peak water level (``zsmax``) of the 5 m cell holding the mark;
  where that cell was never wet, the nearest wet cell whose centre lies within ``NEAR_M``, and the
  row says which was used. Error = model less mark, metres.
* **Verdict (section 9).** With fewer than ``MIN_MARKS`` marks inside the model domain, bias and
  RMSE are not judged and each mark is judged on its own at abs(error) <= ``MARK_TOL_M``; with
  more, abs(bias) <= ``BIAS_TOL_M`` and RMSE <= ``RMSE_TOL_M``.
* **Extent.** On the model's 5 m cells: MOTF wet where the MOTF depth (feet to metres) is at
  least ``WET_M``; model wet where peak level less the cell's lowest level (``zb``) is at least
  ``WET_M``. Cells holding water from the start (the river) and cells mostly under roofs are not
  read, as ``at_assets`` reads them; MOTF is read only inside its window. Hit rate = wet in both /
  MOTF wet; false-alarm share = model wet and MOTF dry / model wet; critical success index =
  wet in both / wet in either.
"""

from __future__ import annotations

import math
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab.domain import CRS, GRID, SQUARE, Grid

FT_M = 0.3048
PLANNING = Path(__file__).resolve().parent / "data" / "sandy_marks_planning.toml"
#: a database mark takes a planning name within this distance ... [P]
MATCH_M = 5.0
#: ... and this elevation difference (the database rounds to 0.1 ft) [P]
MATCH_FT = 0.06
#: a mark in a cell the model never wet reads the nearest wet cell within this distance, m [P]
NEAR_M = 15.0
#: verdict rules, requirements section 9 [S]
MIN_MARKS = 5
MARK_TOL_M = 0.30
BIAS_TOL_M = 0.15
RMSE_TOL_M = 0.30
HIT_RATE_MIN = 0.70
GROUND_KIN504_M = 2.10
GROUND_TOL_M = 0.30
#: wet threshold for the extent comparison, m (the lab's wet depth, domain.WET_M) [P]
WET_M = 0.05
#: horizontal datums the STN answers use, as EPSG codes
HDATUMS = {"NAD83": "EPSG:4269", "WGS84": "EPSG:4326"}

Projector = Callable[[np.ndarray, np.ndarray, str], tuple[np.ndarray, np.ndarray]]


def project(lon: np.ndarray, lat: np.ndarray, hdatum: str) -> tuple[np.ndarray, np.ndarray]:
    """Longitude and latitude in a named horizontal datum to the project CRS (UTM 18N)."""
    from pyproj import Transformer

    if hdatum not in HDATUMS:
        raise ValueError(f"horizontal datum {hdatum!r} is not one of {sorted(HDATUMS)}")
    t = Transformer.from_crs(HDATUMS[hdatum], CRS, always_xy=True)
    x, y = t.transform(np.asarray(lon, float), np.asarray(lat, float))
    return np.asarray(x, float), np.asarray(y, float)


# --- marks ---------------------------------------------------------------------------------------


def planning_marks(path: Path = PLANNING) -> list[dict[str, Any]]:
    """The planning rows of requirements section 12.2, with their tag."""
    doc = tomllib.loads(Path(path).read_text())
    return [{**m, "tag": doc["tag"]} for m in doc["mark"]]


def in_square(x: float, y: float, square: tuple[float, float, float, float] = SQUARE) -> bool:
    west, south, east, north = square
    return west <= x < east and south <= y < north


def outside_m(x: float, y: float, square: tuple[float, float, float, float] = SQUARE) -> float:
    """Distance from a point to the square, metres; 0 inside."""
    west, south, east, north = square
    dx = max(west - x, 0.0, x - east)
    dy = max(south - y, 0.0, y - north)
    return math.hypot(dx, dy)


def _blank(value: Any) -> Any:
    return None if value is None or (isinstance(value, str) and not value.strip()) else value


def _float(value: Any) -> float | None:
    value = _blank(value)
    return None if value is None else float(value)


def match_planning(
    x: float,
    y: float,
    elev_ft: float | None,
    planning: list[dict[str, Any]],
    planning_xy: list[tuple[float, float]],
) -> str:
    """The planning name of a database mark (position within ``MATCH_M``, elevation within
    ``MATCH_FT``); empty when none or more than one fits."""
    if elev_ft is None:
        return ""
    fits = [
        p["name"]
        for p, (px, py) in zip(planning, planning_xy, strict=True)
        if math.hypot(x - px, y - py) <= MATCH_M and abs(elev_ft - p["peak_ft"]) <= MATCH_FT + 1e-9
    ]
    return fits[0] if len(fits) == 1 else ""


def county_marks(
    filtered: list[dict[str, Any]],
    raw: list[dict[str, Any]],
    county: str,
    planning: list[dict[str, Any]],
    to_utm: Projector = project,
) -> list[dict[str, Any]]:
    """One row per mark of ``county`` from the two STN answers, sorted by id."""
    extra = {int(r["id"]): r for r in raw}
    px, py = to_utm(
        np.array([p["lon"] for p in planning]), np.array([p["lat"] for p in planning]), "NAD83"
    )
    planning_xy = list(zip(px.tolist(), py.tolist(), strict=True))
    rows = []
    for f in sorted(filtered, key=lambda r: int(r["id"])):
        if f.get("county_name") != county:
            continue
        r = extra.get(int(f["id"]), {})
        hdatum = f.get("horizontal_datum_name") or ""
        x, y = to_utm(np.array([f["longitude_dd"]]), np.array([f["latitude_dd"]]), hdatum)
        x0, y0 = round(float(x[0]), 2), round(float(y[0]), 2)
        elev_ft = _float(f.get("elev_ft"))
        vdatum = f.get("vertical_datum_name") or ""
        hag = _float(f.get("height_above_ground"))
        rows.append(
            {
                "id": int(f["id"]),
                "label": f.get("label") or "",
                "site_number": f.get("site_number") or "",
                "lat": f["latitude_dd"],
                "lon": f["longitude_dd"],
                "horizontal_datum": hdatum,
                "elev_ft": elev_ft,
                "elev_m": None
                if elev_ft is None or vdatum != "NAVD88"
                else round(elev_ft * FT_M, 4),
                "vertical_datum": vdatum,
                "height_above_ground_ft": hag,
                "quality": f.get("hwm_quality_name") or "",
                "environment": f.get("environment") or "",
                "type": f.get("hwm_type_name") or "",
                "stillwater": _blank(r.get("stillwater")),
                "approval": _blank(r.get("approval")),
                "flag_date": _blank(f.get("flag_date")),
                "survey_date": _blank(r.get("survey_date")),
                "utm_x": x0,
                "utm_y": y0,
                "in_square": in_square(x0, y0),
                "outside_square_m": round(outside_m(x0, y0), 1),
                "planning_name": match_planning(x0, y0, elev_ft, planning, planning_xy),
            }
        )
    return rows


def compare_planning(
    planning: list[dict[str, Any]], rows: list[dict[str, Any]], to_utm: Projector = project
) -> list[dict[str, Any]]:
    """Each planning row against the database row matched to it."""
    out = []
    for p in planning:
        px, py = to_utm(np.array([p["lon"]]), np.array([p["lat"]]), "NAD83")
        px, py = float(px[0]), float(py[0])
        db = [r for r in rows if r["planning_name"] == p["name"]]
        row: dict[str, Any] = {
            "planning_name": p["name"],
            "planning_location": p["location"],
            "planning_in_square": p["in_square"],
            "planning_peak_ft": p["peak_ft"],
            "matched_id": None,
            "position_difference_m": None,
            "elevation_difference_ft": None,
            "database_in_square": None,
            "database_outside_square_m": None,
            "name_confirmed": False,
            "findings": [],
        }
        if len(db) != 1:
            row["findings"].append(
                "no database mark matches by position and elevation"
                if not db
                else f"{len(db)} database marks match"
            )
            out.append(row)
            continue
        d = db[0]
        row.update(
            {
                "matched_id": d["id"],
                "position_difference_m": round(math.hypot(d["utm_x"] - px, d["utm_y"] - py), 1),
                "elevation_difference_ft": round(d["elev_ft"] - p["peak_ft"], 2),
                "database_in_square": d["in_square"],
                "database_outside_square_m": d["outside_square_m"],
                "name_confirmed": bool(d["label"]) and d["label"] == p["name"],
            }
        )
        if not row["name_confirmed"]:
            row["findings"].append(
                f"name not in the database (label {d['label']!r}); matched by position and "
                "elevation"
            )
        expected = {"yes": True, "no": False}.get(p["in_square"])
        if expected is not None and expected != d["in_square"]:
            where = (
                "inside the square"
                if d["in_square"]
                else f"{d['outside_square_m']:.0f} m outside the square"
            )
            row["findings"].append(f"planning says in square {p['in_square']!r}; it lies {where}")
        if expected is None:
            row["findings"].append(
                "planning says 'check'; it lies "
                + (
                    "inside the square"
                    if d["in_square"]
                    else f"{d['outside_square_m']:.0f} m outside the square"
                )
            )
        if p.get("above_ground_ft") is not None and d["height_above_ground_ft"] is None:
            row["findings"].append(
                f"planning height above ground {p['above_ground_ft']} ft; the database has none"
            )
        out.append(row)
    return out


def planning_agrees(comparison: list[dict[str, Any]]) -> bool:
    """True when no planning row differs from the database in name, position or in-square flag
    (a "check" resolved is not a difference)."""
    for row in comparison:
        if row["matched_id"] is None or not row["name_confirmed"]:
            return False
        expected = {"yes": True, "no": False}.get(row["planning_in_square"])
        if expected is not None and expected != row["database_in_square"]:
            return False
    return True


# --- model against marks -------------------------------------------------------------------------


def model_level(
    zsmax: np.ndarray, x: float, y: float, grid: Grid = GRID, near_m: float = NEAR_M
) -> dict[str, Any]:
    """Peak water level at a point: its cell's, else the nearest wet cell within ``near_m``."""
    try:
        row, col = grid.cell_of(x, y)
    except ValueError:
        return {"level_m": None, "used": "outside the model domain", "distance_m": None}
    v = zsmax[row, col]
    if np.isfinite(v):
        return {"level_m": round(float(v), 3), "used": "the mark's cell", "distance_m": 0.0}
    r = int(math.ceil(near_m / grid.cell)) + 1
    r0, r1 = max(row - r, 0), min(row + r + 1, zsmax.shape[0])
    c0, c1 = max(col - r, 0), min(col + r + 1, zsmax.shape[1])
    rows, cols = np.mgrid[r0:r1, c0:c1]
    cx = grid.west + (cols + 0.5) * grid.cell
    cy = grid.north - (rows + 0.5) * grid.cell
    dist = np.hypot(cx - x, cy - y)
    ok = np.isfinite(zsmax[r0:r1, c0:c1]) & (dist <= near_m)
    if not ok.any():
        return {
            "level_m": None,
            "used": f"no wet cell within {near_m:g} m (the model is dry here)",
            "distance_m": None,
        }
    i = np.unravel_index(np.argmin(np.where(ok, dist, np.inf)), dist.shape)
    return {
        "level_m": round(float(zsmax[r0:r1, c0:c1][i]), 3),
        "used": f"nearest wet cell, centre {dist[i]:.1f} m away",
        "distance_m": round(float(dist[i]), 1),
    }


def mark_errors(rows: list[dict[str, Any]], zsmax: np.ndarray) -> list[dict[str, Any]]:
    """Model level and error (model less mark, m) for each mark inside the square."""
    out = []
    for r in rows:
        if not r["in_square"]:
            continue
        m = model_level(zsmax, r["utm_x"], r["utm_y"])
        err = (
            None
            if m["level_m"] is None or r["elev_m"] is None
            else round(m["level_m"] - r["elev_m"], 3)
        )
        out.append(
            {
                "id": r["id"],
                "planning_name": r["planning_name"],
                "mark_m": r["elev_m"],
                "mark_ft": r["elev_ft"],
                "model_m": m["level_m"],
                "model_read_from": m["used"],
                "error_m": err,
            }
        )
    return out


def verdict(errors: list[dict[str, Any]]) -> dict[str, Any]:
    """Section 9 on the marks inside the domain."""
    e = np.array([r["error_m"] for r in errors if r["error_m"] is not None], float)
    n = len(errors)
    stats = {
        "marks_inside": n,
        "marks_with_error": int(e.size),
        "bias_m": round(float(e.mean()), 3) if e.size else None,
        "rmse_m": round(float(np.sqrt((e**2).mean())), 3) if e.size else None,
    }
    if n < MIN_MARKS:
        per_mark = [
            {
                "id": r["id"],
                "error_m": r["error_m"],
                # a mark where the model holds no water is a miss: the model is below the mark
                "passed": False
                if r["error_m"] is None
                else bool(abs(r["error_m"]) <= MARK_TOL_M + 1e-9),
            }
            for r in errors
        ]
        return {
            **stats,
            "rule": "small sample",
            "bias_passed": None,
            "rmse_passed": None,
            "per_mark": per_mark,
        }
    return {
        **stats,
        "rule": "full",
        "bias_passed": None if stats["bias_m"] is None else abs(stats["bias_m"]) <= BIAS_TOL_M,
        "rmse_passed": None if stats["rmse_m"] is None else stats["rmse_m"] <= RMSE_TOL_M,
        "per_mark": [],
    }


# --- ground at a mark ----------------------------------------------------------------------------


def ground_at(
    dem: np.ndarray,
    west: float,
    north: float,
    res: float,
    x: float,
    y: float,
    radii: tuple[float, ...] = (3.0, 10.0),
    nodata: float | None = None,
) -> dict[str, Any]:
    """Ground at a point on a north-up raster: the pixel holding it, and the median and range of
    the pixels whose centres lie within each radius."""
    z = np.asarray(dem, float)
    if nodata is not None:
        z = np.where(z == nodata, np.nan, z)
    row, col = int(math.floor((north - y) / res)), int(math.floor((x - west) / res))
    if not (0 <= row < z.shape[0] and 0 <= col < z.shape[1]):
        raise ValueError(f"point ({x}, {y}) is outside the raster")
    pixel = float(z[row, col])
    out: dict[str, Any] = {"pixel_m": None if math.isnan(pixel) else round(pixel, 3)}
    for radius in radii:
        k = int(math.ceil(radius / res)) + 1
        r0, r1 = max(row - k, 0), min(row + k + 1, z.shape[0])
        c0, c1 = max(col - k, 0), min(col + k + 1, z.shape[1])
        rows, cols = np.mgrid[r0:r1, c0:c1]
        cx, cy = west + (cols + 0.5) * res, north - (rows + 0.5) * res
        v = z[r0:r1, c0:c1][(np.hypot(cx - x, cy - y) <= radius)]
        v = v[np.isfinite(v)]
        key = f"within_{radius:g}m"
        out[key] = (
            {
                "pixels": int(v.size),
                "median_m": round(float(np.median(v)), 3),
                "min_m": round(float(v.min()), 3),
                "max_m": round(float(v.max()), 3),
            }
            if v.size
            else {"pixels": 0, "median_m": None, "min_m": None, "max_m": None}
        )
    return out


# --- extent against MOTF -------------------------------------------------------------------------


def sample_nearest(
    values: np.ndarray,
    west: float,
    north: float,
    xres: float,
    yres: float,
    xs: np.ndarray,
    ys: np.ndarray,
    nodata: float | None = None,
    fill: float = np.nan,
) -> tuple[np.ndarray, np.ndarray]:
    """The pixel of a north-up raster holding each point (nearest-neighbour), and whether the
    point falls inside the raster. Nodata pixels give ``fill``; points outside give NaN."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    cols = np.floor((xs - west) / xres).astype(int)
    rows = np.floor((north - ys) / yres).astype(int)
    inside = (rows >= 0) & (rows < values.shape[0]) & (cols >= 0) & (cols < values.shape[1])
    out = np.full(xs.shape, np.nan)
    v = values[rows[inside], cols[inside]].astype(float)
    if nodata is not None:
        v = np.where((v == nodata) | ~np.isfinite(v), fill, v)
    out[inside] = v
    return out, inside


def cell_depth(zsmax: np.ndarray, zb: np.ndarray) -> np.ndarray:
    """Peak depth per cell: peak level less the cell's lowest level, 0 where never wet."""
    d = np.asarray(zsmax, float) - np.asarray(zb, float)
    return np.where(np.isfinite(d), np.maximum(d, 0.0), 0.0)


def roof_share(buildings_1m: np.ndarray, k: int) -> np.ndarray:
    """Share of each k-by-k block of 1 m pixels under footprints."""
    h, w = buildings_1m.shape[0] // k, buildings_1m.shape[1] // k
    return buildings_1m[: h * k, : w * k].astype(float).reshape(h, k, w, k).mean(axis=(1, 3))


def extent_scores(model_wet: np.ndarray, motf_wet: np.ndarray, read: np.ndarray) -> dict[str, Any]:
    """Contingency of two wet/dry maps over the cells read by both."""
    m, f = model_wet & read, motf_wet & read
    hits = int((m & f).sum())
    misses = int((~m & f).sum())
    false_alarms = int((m & ~f).sum())
    model_n, motf_n = hits + false_alarms, hits + misses
    either = hits + misses + false_alarms
    return {
        "cells_read": int(read.sum()),
        "motf_wet": motf_n,
        "model_wet": model_n,
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "hit_rate": round(hits / motf_n, 4) if motf_n else None,
        "false_alarm_share": round(false_alarms / model_n, 4) if model_n else None,
        "csi": round(hits / either, 4) if either else None,
    }


def motf_in_outline(motf_m: np.ndarray, covered: np.ndarray, inside: np.ndarray) -> dict[str, Any]:
    """MOTF depth inside an outline: median and maximum of its valid (wet) pixels, metres, and
    the share of the outline it shows wet to ``WET_M``. ``motf_m`` is NaN where MOTF has no
    value; ``covered`` is where the MOTF window reaches."""
    pixels = inside & covered
    v = motf_m[pixels & np.isfinite(motf_m)]
    if not pixels.any():
        return {"pixels": 0, "valid": 0, "median_m": None, "max_m": None, "share_wet": None}
    return {
        "pixels": int(pixels.sum()),
        "valid": int(v.size),
        "median_m": round(float(np.median(v)), 3) if v.size else None,
        "max_m": round(float(v.max()), 3) if v.size else None,
        "share_wet": round(float((v >= WET_M).sum() / pixels.sum()), 4),
    }


def depth_above_ground(level_m: float | None, ground_m: float) -> float:
    return 0.0 if level_m is None else round(max(0.0, level_m - ground_m), 3)
