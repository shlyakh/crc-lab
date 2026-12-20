"""Forward trial, part A: what CRC Open says about river flood and heavy rain at Chókwè.

Plan: ``docs/flood/mozambique_forward_crcopen_cdt_plan.md`` (20 Dec 2026). The notebook
``docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb`` only displays what this module computes.

Sources, both through crc-sdk: CRC Open (``crc:rflood``, ``crc:rx1day``, ``crc:rx5day``; SSP5-8.5;
CC BY-NC 4.0) and the JRC global river flood maps 2.1.2 (built on GloFAS v4.0; present day). The
calls follow the crc-docs notebooks named in each function.

Nothing here is a projection made by the lab: every value is read from one of the two sources.
"""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path
from typing import Any

import pandas as pd

BOX = (32.6, -24.9, 33.4, -24.3)  # west, south, east, north (the plan's study area)
TOWN = (33.01, -24.53)  # Chókwè town centre, as the plan gives it
VARIABLES = ("crc:rflood", "crc:rx1day", "crc:rx5day")
RETURN_PERIODS = (2, 5, 10, 25, 50, 100, 250, 500)
JRC_RETURN_PERIODS = (
    10,
    20,
    50,
    75,
    100,
    200,
    500,
)  # as published; checked against the curve knots
COMMON_RETURN_PERIODS = (10, 50, 100, 500)  # in both lists
CACHE = Path("data/cache/flood/mozambique/forward")
POINTS = Path(__file__).parent / "reference" / "chokwe_test_points.csv"
# a level counts as changed between two periods when it differs by more than this (relative, or
# absolute in the variable's unit where the level is zero)
CHANGE_TOLERANCE = 1e-6


def runtime(cache: Path = CACHE) -> Any:
    """A crc-sdk runtime with a reusable cache; HTTPS verified with certifi (flood_lab/net.py)."""
    import certifi
    from crc_sdk import Cache, Runtime

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    return Runtime(cache=Cache.reuse(cache / "cache"))


def box() -> Any:
    from crc_sdk import Bounds

    return Bounds(west=BOX[0], south=BOX[1], east=BOX[2], north=BOX[3])


def period_label(start: int, end: int) -> str:
    return str(start) if start == end else f"{start}-{end}"


def inventory(rt: Any) -> pd.DataFrame:
    """Every series CRC Open lists for the box (crc_open_hazards.ipynb, "Discover what ...")."""
    from crc_sdk import CRCOpen

    series = CRCOpen().select(area=box()).inspect(runtime=rt).series
    return pd.DataFrame(
        [
            {
                "variable": s.variable.id,
                "scenario": s.scenario.id if s.scenario else None,
                "period": period_label(s.period.start, s.period.end),
                "start": s.period.start,
                "end": s.period.end,
                "unit": str(
                    getattr(
                        getattr(s.variable.measurement, "unit", None),
                        "value",
                        getattr(s.variable.measurement, "unit", ""),
                    )
                ),
                "probability": s.probability.kind.value
                + (f", {s.probability.tail.value} tail" if s.probability.tail else ""),
                "label": s.variable.label,
                "release": s.release.id,
                "release_sha256": s.release.sha256,
            }
            for s in series
        ]
    )


def read_crcopen(variable: str, rt: Any, cache: Path = CACHE) -> Any:
    """One CRC Open variable over the box, every period, as a local dataset."""
    from crc_sdk import CRCOpen

    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{variable.split(':')[1]}.parquet"
    return (
        CRCOpen().select(area=box(), variables=variable).write(target, overwrite=True, runtime=rt)
    )


def periods_of(dataset: Any) -> dict[str, tuple[int, int]]:
    return {p.id: (p.start, p.end) for p in dataset.metadata.spec.periods}


def cell_centres(dataset: Any) -> dict[str, list[Any]]:
    """The dataset's H3 cells as an asset table at their centres."""
    import h3

    cells = sorted(set(dataset.read().table.column("support_id").to_pylist()))
    centres = [h3.cell_to_latlng(c.split(":")[-1]) for c in cells]
    return {
        "asset_id": cells,
        "longitude": [lng for _, lng in centres],
        "latitude": [lat for lat, _ in centres],
    }


def levels(dataset: Any, assets: dict[str, list[Any]], rt: Any, variable: str) -> pd.DataFrame:
    """Return levels at the assets for every period (crc_open_hazards.ipynb, "Evaluate the curves").

    Long format: variable, asset_id, cell, period, start, end, return_period, value, failure.
    """
    from crc_sdk import Assets

    evaluation = (
        dataset.evaluate(Assets(assets)).return_periods(list(RETURN_PERIODS)).read(runtime=rt)
    )
    table = evaluation.table.to_pandas()
    periods = periods_of(dataset)
    out = pd.DataFrame(
        {
            "source": "CRC Open (SSP5-8.5)",
            "variable": variable,
            "asset_id": table["asset_id"],
            "cell": table["support_id"],
            "period": [period_label(*periods[p]) for p in table["period_id"]],
            "start": [periods[p][0] for p in table["period_id"]],
            "end": [periods[p][1] for p in table["period_id"]],
            "return_period": table["query_value"].astype(float),
            "value": table["value"],
            "failure": [failure_text(f) for f in table["failure"]],
        }
    )
    out.attrs["matched_assets"] = evaluation.report.counts.matched_assets
    return out.sort_values(["asset_id", "start", "return_period"]).reset_index(drop=True)


def failure_text(failure: Any) -> str | None:
    """A failure record as short text (its kind and reason), or None where a value was returned."""
    if failure is None or (isinstance(failure, float) and math.isnan(failure)):
        return None
    if isinstance(failure, dict):
        parts = [str(failure[k]) for k in ("kind", "code", "reason", "message") if failure.get(k)]
        return ": ".join(parts) or str(failure)
    return str(failure)


def window_change(
    table: pd.DataFrame, tolerance: float = CHANGE_TOLERANCE, floor: float = 0.01
) -> dict[str, Any]:
    """Whether return levels differ between periods, for one variable's ``levels`` at cells.

    A cell counts as changed when, at any return period, its level differs between any two periods
    by more than ``tolerance`` (relative to the larger level, or absolute where both are near zero).
    The size of the change is reported at 100 years: the largest level across periods over the
    smallest, minus one, for cells whose smallest level is at least ``floor`` (a ratio to a level
    near zero says nothing); and the largest absolute difference for all cells.
    """
    wide = table.pivot_table(
        index=["asset_id", "return_period"], columns="start", values="value", dropna=False
    )
    low, high = wide.min(axis=1), wide.max(axis=1)
    scale = high.abs().clip(lower=1.0)
    changed_rows = (high - low) > tolerance * scale
    changed_cells = changed_rows.groupby(level="asset_id").any()
    always_zero = (high <= 0).groupby(level="asset_id").all()
    at100 = wide.xs(100.0, level="return_period")
    lo100, hi100 = at100.min(axis=1), at100.max(axis=1)
    positive = lo100 >= floor
    relative = (
        (hi100[positive] / lo100[positive] - 1.0) if positive.any() else pd.Series(dtype=float)
    )
    first, last = at100.columns.min(), at100.columns.max()
    trend = at100[last] - at100[first]
    return {
        "cells": int(len(changed_cells)),
        "periods": int(wide.shape[1]),
        "cells_changed": int(changed_cells.sum()),
        "share_changed": float(changed_cells.mean()) if len(changed_cells) else math.nan,
        "cells_zero_in_every_period": int(always_zero.sum()),
        "rp100_largest_absolute_change": float((hi100 - lo100).max()),
        "rp100_largest_relative_change": float(relative.max()) if len(relative) else math.nan,
        "rp100_median_relative_change": float(relative.median()) if len(relative) else math.nan,
        "rp100_cells_at_or_above_floor_in_every_period": int(positive.sum()),
        "floor": floor,
        "rp100_cells_higher_in_last_period": int((trend > tolerance).sum()),
        "rp100_cells_lower_in_last_period": int((trend < -tolerance).sum()),
        "first_period": int(first),
        "last_period": int(last),
    }


# ---------- JRC present day ----------


def read_jrc(rt: Any, cache: Path = CACHE) -> Any:
    """The JRC flood depth maps over the box (jrc_global_flood_hazard.ipynb, "Read the ...")."""
    from crc_sdk import JRC

    cache.mkdir(parents=True, exist_ok=True)
    return (
        JRC(product=JRC.Product.GLOFAS)
        .select(area=box())
        .write(cache / "jrc_chokwe.parquet", overwrite=True, runtime=rt)
    )


def jrc_pixels(dataset: Any) -> pd.DataFrame:
    """One row per wet pixel: its centre and the published depth at each JRC return period (m).

    The depths are the curve's own knots, read without interpolation; the return periods are
    checked against ``JRC_RETURN_PERIODS``.
    """
    import numpy as np
    import shapely

    table = dataset.read().table.to_pandas()
    centres = shapely.centroid(shapely.from_wkb(table["geometry"].to_numpy()))
    first = table["curve"].iloc[0]["quantile_curve"]
    published = tuple(round(1 / (1 - p)) for p in first["probabilities"])
    if published != JRC_RETURN_PERIODS:
        raise SystemExit(
            f"forward_trial: JRC return periods are {published}, expected {JRC_RETURN_PERIODS}"
        )
    depths = np.vstack([c["quantile_curve"]["values"] for c in table["curve"]])
    out = pd.DataFrame(
        {"pixel": table["support_id"], "lon": shapely.get_x(centres), "lat": shapely.get_y(centres)}
    )
    for i, rp in enumerate(JRC_RETURN_PERIODS):
        out[f"rp{rp}"] = depths[:, i]
    return out


def pixels_per_cell(resolution: int, latitude: float, pixel_degrees: float) -> float:
    """About how many map pixels fit in one H3 cell of this resolution at this latitude."""
    import h3

    cell_km2 = h3.average_hexagon_area(resolution, unit="km^2")
    side_km = pixel_degrees * 111.32
    return cell_km2 / (side_km * side_km * math.cos(math.radians(latitude)))


def aggregate_to_cells(pixels: pd.DataFrame, resolution: int, pixel_degrees: float) -> pd.DataFrame:
    """JRC pixels summarised per H3 cell (flood_risk_by_province.ipynb, ``depth_by_cell``).

    Per cell and return period: the deepest pixel, the mean depth of wet pixels, the number of wet
    pixels and the wet share (wet pixels over the pixels that fit in a cell, an approximation).
    Cells with no wet pixel at any return period are absent.
    """
    import h3

    cells = [
        "h3:" + h3.latlng_to_cell(lat, lon, resolution)
        for lat, lon in zip(pixels["lat"], pixels["lon"], strict=True)
    ]
    fit = pixels_per_cell(resolution, (BOX[1] + BOX[3]) / 2, pixel_degrees)
    rows = []
    for rp in JRC_RETURN_PERIODS:
        depth = pixels[f"rp{rp}"]
        frame = pd.DataFrame({"cell": cells, "depth": depth})
        wet = frame[frame["depth"] > 0]
        grouped = wet.groupby("cell")["depth"].agg(["max", "mean", "size"])
        for cell, r in grouped.iterrows():
            rows.append(
                {
                    "cell": cell,
                    "return_period": float(rp),
                    "jrc_max_depth_m": float(r["max"]),
                    "jrc_mean_wet_depth_m": float(r["mean"]),
                    "jrc_wet_pixels": int(r["size"]),
                    "jrc_wet_share": min(1.0, float(r["size"]) / fit),
                }
            )
    return pd.DataFrame(rows)


def pixel_degrees(pixels: pd.DataFrame) -> float:
    """The map's pixel size in degrees, from the smallest gap between pixel columns."""
    lons = sorted(set(pixels["lon"].round(7)))
    return min(b - a for a, b in zip(lons, lons[1:], strict=False))


def jrc_at_points(pixels: pd.DataFrame, points: pd.DataFrame, size: float) -> pd.DataFrame:
    """JRC depth at each point: the wet pixel that holds it, or zero where no water is mapped."""
    rows = []
    for p in points.itertuples():
        near = pixels[
            ((pixels["lon"] - p.longitude).abs() <= size / 2)
            & ((pixels["lat"] - p.latitude).abs() <= size / 2)
        ]
        for rp in JRC_RETURN_PERIODS:
            rows.append(
                {
                    "source": "JRC maps 2.1.2 (present day)",
                    "variable": "jrc:glofas:flood_depth",
                    "asset_id": p.asset_id,
                    "cell": near["pixel"].iloc[0] if len(near) else None,
                    "period": "present day",
                    "start": None,
                    "end": None,
                    "return_period": float(rp),
                    "value": float(near[f"rp{rp}"].iloc[0]) if len(near) else 0.0,
                    "failure": None,
                }
            )
    return pd.DataFrame(rows)


def compare_cells(crc_levels: pd.DataFrame, jrc_cells: pd.DataFrame, year: int) -> pd.DataFrame:
    """CRC Open river flood per cell in one year beside the JRC pixels summarised to the same cells.

    One row per cell and common return period, for cells either source has: ``crc_depth_m`` (NaN
    where CRC Open has no cell or no value) and the JRC columns (NaN where no JRC pixel is wet).
    """
    crc = crc_levels[
        (crc_levels["start"] == year) & crc_levels["return_period"].isin(COMMON_RETURN_PERIODS)
    ][["asset_id", "return_period", "value"]].rename(
        columns={"asset_id": "cell", "value": "crc_depth_m"}
    )
    jrc = jrc_cells[jrc_cells["return_period"].isin(COMMON_RETURN_PERIODS)]
    return crc.merge(jrc, on=["cell", "return_period"], how="outer").sort_values(
        ["return_period", "cell"]
    )


def comparison_summary(merged: pd.DataFrame) -> pd.DataFrame:
    """Per return period: the cells each source has, and how their depths relate where both do."""
    rows = []
    for rp, part in merged.groupby("return_period"):
        crc = part["crc_depth_m"].notna() & (part["crc_depth_m"] > 0)
        jrc = part["jrc_max_depth_m"].notna()
        both = part[crc & jrc]
        rows.append(
            {
                "return_period": rp,
                "cells_crc_open_wet": int(crc.sum()),
                "cells_jrc_wet": int(jrc.sum()),
                "cells_both": int(len(both)),
                "cells_crc_open_only": int((crc & ~jrc).sum()),
                "cells_jrc_only": int((jrc & ~crc).sum()),
                "median_crc_depth_m": float(both["crc_depth_m"].median()),
                "median_jrc_mean_wet_depth_m": float(both["jrc_mean_wet_depth_m"].median()),
                "median_jrc_max_depth_m": float(both["jrc_max_depth_m"].median()),
                "correlation_with_jrc_mean": float(
                    both["crc_depth_m"].corr(both["jrc_mean_wet_depth_m"], method="spearman")
                ),
                "correlation_with_jrc_max": float(
                    both["crc_depth_m"].corr(both["jrc_max_depth_m"], method="spearman")
                ),
            }
        )
    return pd.DataFrame(rows)


# ---------- test points ----------


def pick_points(pixels: pd.DataFrame, size: float) -> list[dict[str, Any]]:
    """The test points, by rule from the JRC maps (the plan's kinds; for the owner to correct).

    - town: the plan's town centre;
    - channel: in each of four longitude bands across the box, the pixel deepest at 10 years;
    - floodplain: the two pixels nearest the town that are dry at 10 years and at least 0.5 m deep
      at 100 years, at least 3 km from the town and from each other (stand-ins for the irrigation
      scheme, whose outline is not in this branch);
    - upland: the box corner farthest from any wet pixel (no water at 500 years within 5 km).
    """

    def km(lon: Any, lat: Any, lon0: float, lat0: float) -> Any:
        dx = (lon - lon0) * 111.32 * math.cos(math.radians(lat0))
        return ((dx) ** 2 + ((lat - lat0) * 111.32) ** 2) ** 0.5

    points = [
        {
            "asset_id": "town",
            "longitude": TOWN[0],
            "latitude": TOWN[1],
            "kind": "town",
            "picked_from": "the plan: Chókwè town centre, about 33.01 E, 24.53 S",
        }
    ]
    edges = [BOX[0] + (BOX[2] - BOX[0]) * i / 4 for i in range(5)]
    for i in range(4):
        band = pixels[(pixels["lon"] >= edges[i]) & (pixels["lon"] < edges[i + 1])]
        top = band.loc[band["rp10"].idxmax()]
        points.append(
            {
                "asset_id": f"channel-{i + 1}",
                "longitude": round(float(top["lon"]), 5),
                "latitude": round(float(top["lat"]), 5),
                "kind": "channel",
                "picked_from": f"JRC pixel deepest at 10 years between {edges[i]:.1f} and "
                f"{edges[i + 1]:.1f} E",
            }
        )
    plain = pixels[(pixels["rp10"] <= 0) & (pixels["rp100"] >= 0.5)].copy()
    plain["km"] = km(plain["lon"], plain["lat"], *TOWN)
    chosen: list[Any] = []
    for row in plain[plain["km"] >= 3.0].sort_values("km").itertuples():
        if all(km(row.lon, row.lat, c.lon, c.lat) >= 3.0 for c in chosen):
            chosen.append(row)
        if len(chosen) == 2:
            break
    for i, row in enumerate(chosen):
        points.append(
            {
                "asset_id": f"floodplain-{i + 1}",
                "longitude": round(float(row.lon), 5),
                "latitude": round(float(row.lat), 5),
                "kind": "floodplain",
                "picked_from": "JRC pixel nearest the town, at least 3 km away, that is dry at 10 "
                "years and at least 0.5 m deep at 100 years (stand-in for the irrigation scheme)",
            }
        )
    wet500 = pixels[pixels["rp500"] > 0]
    inset = 0.05
    corners = [
        (BOX[0] + inset, BOX[1] + inset),
        (BOX[0] + inset, BOX[3] - inset),
        (BOX[2] - inset, BOX[1] + inset),
        (BOX[2] - inset, BOX[3] - inset),
    ]
    far = max(corners, key=lambda c: float(km(wet500["lon"], wet500["lat"], *c).min()))
    distance = float(km(wet500["lon"], wet500["lat"], *far).min())
    points.append(
        {
            "asset_id": "upland",
            "longitude": far[0],
            "latitude": far[1],
            "kind": "upland control",
            "picked_from": "box corner farthest from JRC water at 500 years "
            f"({distance:.1f} km away)",
        }
    )
    return points


def write_points(points: list[dict[str, Any]], path: Path = POINTS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["asset_id", "longitude", "latitude", "kind", "picked_from"]
        )
        writer.writeheader()
        writer.writerows(points)
    os.replace(temporary, path)


def load_points(path: Path = POINTS) -> pd.DataFrame:
    return pd.read_csv(path)


def provenance(dataset: Any) -> dict[str, Any]:
    """Release, checksum, licence and attribution (crc_open_hazards.ipynb, "Provenance")."""
    source = dataset.metadata.source
    return {
        "release": source.release.id,
        "release sha256": source.release.sha256,
        "licence": ", ".join(sorted({r.license for r in source.resources if r.license})),
        "attribution": "; ".join(
            sorted({r.attribution for r in source.resources if r.attribution})
        ),
        "resources": len(source.resources),
    }
