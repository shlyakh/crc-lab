"""The story's chapter "The future": its data file and its rain map, from the forward trial's files.

    uv run --extra flood python -m flood_lab.mozambique.story_future [--check]

Reads only committed files (``site/mozambique/forward/data/``: ``country.json``,
``country_loss.json``, ``forward.json``, ``loss.json``; the provinces of
``site/mozambique/data/provinces.geojson``) and writes, beside them,

- ``story_future.json``: every figure of the chapter (the story types none), and
- ``story_rain_change.png``: the change in the wettest day that comes once in 100 years between
  the first and the last period, as one surface clipped to the country (design guide 5b).

The surface is a drawing of the cell values, not a new result. CRC Open stores the rain variable on
H3 resolution 5 cells; the value at each cell centre is interpolated linearly to a grid of
``GRID_DEG`` degrees (nearest cell outside the hull of the centres), smoothed with a Gaussian of
``SMOOTH_DEG`` degrees, cut to the province outlines and drawn in the classes of ``RAIN_CLASSES``.
The image follows ``layers.json``'s conventions (indexed PNG in the colours of ``tokens.css``, rows
repeated to be even in Web Mercator), so the story repaints it in its own colours like the others.

Every statement the chapter makes about a limit is in ``LIMITS``; each comes from the trial's
findings note (``docs/flood/mozambique_forward_trial_findings.md``).
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import paths

DATA = Path("site/mozambique/forward/data")
OUT = DATA / "story_future.json"
IMAGE = "story_rain_change.png"
PROVINCES = Path("site/mozambique/data/provinces.geojson")

RAIN = "crc:rx1day"
FLOOD = "crc:rflood"
GRID_DEG = 0.02
SMOOTH_DEG = 0.1
DRAWING_TOLERANCE = 0.002

# change in mm, lower edge of each class but the first; a two-sided scale about 0, the first period
RAIN_EDGES = (-10.0, 0.0, 10.0, 30.0, 60.0)
RAIN_CLASSES = (
    ("--people-2", "over 10 mm less"),
    ("--people-0", "up to 10 mm less"),
    ("--c0", "up to 10 mm more"),
    ("--c1", "10 to 30 mm more"),
    ("--c2", "30 to 60 mm more"),
    ("--c3", "over 60 mm more"),
)
# river flood depth in m, as on the trial's page (page_forward): edges 1, 2, 4, 6
DEPTH_TOKENS = ("--c0", "--c1", "--c2", "--c3", "--c4")
# change of a province's average-year loss, points of insured value; this study's choice [P]
LOSS_EDGES = (3.0, 5.0, 8.0)
LOSS_TOKENS = ("--people-0", "--people-1", "--people-2", "--people-3")

LIMITS = (
    "One pathway only: SSP5-8.5, the highest of the standard emission pathways. The source has "
    "no lower pathway and no historical baseline, so a change is read against its own first "
    "period.",
    "One source: CRC Open, read through crc-sdk. Nothing here has been compared with a second "
    "projection.",
    "The publisher describes its river flood curves as scenario-compatible and labelled "
    "SSP5-8.5, not as independently fitted projections. How a curve for each year is made is a "
    "question the study has put to the publisher.",
    "One value per cell: about 6 km² for river flood and about 290 km² for rain. A cell's depth "
    "cannot be compared directly with the 90 m map of the earlier chapters.",
    "The loss figures are for a placeholder book: one identical building in every river flood "
    "cell, with no dikes and no raised floors. Their level is not a loss estimate; the change "
    "between the first and the last year is the result.",
    "A detailed model, the sea in a future climate and a second source are later stages.",
)


def _load(name: str) -> dict[str, Any]:
    return json.loads((paths.ROOT / DATA / name).read_text(encoding="utf-8"))


def _variable(data: dict[str, Any], vid: str) -> dict[str, Any]:
    return next(v for v in data["variables"] if v["id"] == vid)


def classify(change: np.ndarray, edges: tuple[float, ...]) -> np.ndarray:
    """Palette index per value: 0 where there is none (NaN), else 1 + the number of edges at or
    below it."""
    out = np.zeros(change.shape, dtype=np.uint8)
    known = ~np.isnan(change)
    out[known] = 1 + np.searchsorted(np.asarray(edges), change[known], side="right")
    return out


def surface(
    lon: np.ndarray, lat: np.ndarray, value: np.ndarray, bounds: tuple[float, float, float, float]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cell-centre values as a smooth grid over ``bounds``: (grid, column centres, row centres,
    north first)."""
    from scipy.interpolate import griddata
    from scipy.ndimage import gaussian_filter

    west, south, east, north = bounds
    cols = int(round((east - west) / GRID_DEG))
    rows = int(round((north - south) / GRID_DEG))
    x = west + (np.arange(cols) + 0.5) * GRID_DEG
    y = north - (np.arange(rows) + 0.5) * GRID_DEG
    gx, gy = np.meshgrid(x, y)
    points = np.column_stack([lon, lat])
    grid = griddata(points, value, (gx, gy), method="linear")
    hole = np.isnan(grid)
    grid[hole] = griddata(points, value, (gx[hole], gy[hole]), method="nearest")
    return gaussian_filter(grid, SMOOTH_DEG / GRID_DEG), x, y


def rain_block(country: dict[str, Any], tokens_path: Path | None = None) -> dict[str, Any]:
    import h3
    import shapely

    from flood_lab.page_mozambique import TOKENS, _corners, _image, rgb, row_repeats, token_colours

    v = _variable(country, RAIN)
    cells = v["cells"]
    values = np.array([[np.nan if x is None else x for x in row] for row in cells["values"]], float)
    first, last = values[:, 0], values[:, -1]
    known = ~np.isnan(first) & ~np.isnan(last)
    change = (last - first)[known]
    centres = np.array([h3.cell_to_latlng(c.split(":")[-1]) for c in cells["ids"]])[known]

    shapes = [
        shapely.geometry.shape(f["geometry"])
        for f in json.loads((paths.ROOT / PROVINCES).read_text(encoding="utf-8"))["features"]
        if f["properties"]["kind"] == "outline"
    ]
    land = shapely.union_all(shapes)
    w, s, e, n = land.bounds
    bounds = (
        float(np.floor(w / GRID_DEG) * GRID_DEG),
        float(np.floor(s / GRID_DEG) * GRID_DEG),
        float(np.ceil(e / GRID_DEG) * GRID_DEG),
        float(np.ceil(n / GRID_DEG) * GRID_DEG),
    )
    grid, x, y = surface(centres[:, 1], centres[:, 0], change, bounds)
    gx, gy = np.meshgrid(x, y)
    inside = shapely.contains_xy(land, gx, gy)
    index = np.where(inside, classify(grid, RAIN_EDGES), 0).astype(np.uint8)

    colours = token_colours(
        (tokens_path or TOKENS).read_text(encoding="utf-8"), [t for t, _ in RAIN_CLASSES]
    )
    palette = [(0, 0, 0, 0)] + [(*rgb(colours[t]), 255) for t, _ in RAIN_CLASSES]
    repeats = row_repeats(bounds[3], GRID_DEG, index.shape[0])
    png = _image(index, repeats, palette)
    rounded = [round(b, 6) for b in bounds]

    periods = v["periods"]
    means = {p["name"]: p["mean"] for p in v["provinces"]}
    return {
        "variable": RAIN,
        "title": v["title"],
        "unit": v["unit"],
        "first": periods[0]["label"],
        "last": periods[-1]["label"],
        "resolution": v["resolution"],
        "cell_km2": v["cell_area_km2"],
        "cells": int(known.sum()),
        "cells_higher": int((change > 0).sum()),
        "cells_lower": int((change < 0).sum()),
        "median_first": round(float(np.median(first[known])), 1),
        "median_last": round(float(np.median(last[known])), 1),
        "median_change": round(float(np.median(change)), 1),
        "median_change_pct": round(float(np.median(100 * change / first[known])), 1),
        "largest_fall": round(float(change.min()), 1),
        "largest_rise": round(float(change.max()), 1),
        "classes": [
            {"index": k + 1, "token": t, "label": label}
            for k, (t, label) in enumerate(RAIN_CLASSES)
        ],
        "reference": f"0 mm: the same as in {periods[0]['label']}",
        "share_of_land_by_class": [
            round(float((index == k + 1).sum() / inside.sum()), 4) for k in range(len(RAIN_CLASSES))
        ],
        "provinces": [
            {
                "name": name,
                "first": round(m[0], 1),
                "last": round(m[-1], 1),
                "change": round(m[-1] - m[0], 1),
            }
            for name, m in sorted(means.items(), key=lambda kv: kv[1][0] - kv[1][-1])
        ],
        "image": {
            "file": IMAGE,
            "bounds": rounded,
            "coordinates": _corners(rounded),
            "grid": {
                "rows": index.shape[0],
                "cols": index.shape[1],
                "row_deg": GRID_DEG,
                "col_deg": GRID_DEG,
                "row_repeats": "".join(str(r) for r in repeats),
            },
        },
        "how": (
            f"CRC Open stores this quantity on H3 resolution {v['resolution']} cells of about "
            f"{round(v['cell_area_km2'])} km². The map is a drawing of those values: the change at "
            f"each cell centre, interpolated to a {GRID_DEG}° grid, smoothed over {SMOOTH_DEG}° "
            "and cut to the country. Every figure in the text is computed from the cell values, "
            "not from the drawing."
        ),
        "_png": png,
    }


def chokwe_block(forward: dict[str, Any]) -> dict[str, Any]:
    v = _variable(forward, FLOOD)
    edges = tuple(float(b) for b in v["breaks"])
    k0, k1 = v["stops"][0], v["stops"][-1]
    features = []
    deeper = shallower = wet_first = wet_last = no_value = 0
    for cell in v["cells"]:
        a, b = cell["values"][k0], cell["values"][k1]
        if a is None or b is None:
            no_value += 1
        else:
            deeper += b > a
            shallower += b < a
        wet_first += bool(a)
        wet_last += bool(b)
        cls = [
            0 if d is None or d <= 0 else int(1 + np.searchsorted(edges, d, side="right"))
            for d in (a, b)
        ]
        if not any(cls):
            continue
        features.append(
            {
                "type": "Feature",
                "properties": {"id": cell["id"], "k0": cls[0], "k1": cls[1], "d0": a, "d1": b},
                "geometry": {"type": "Polygon", "coordinates": [cell["ring"]]},
            }
        )
    labels = (
        [f"under {edges[0]:g} m"]
        + [f"{lo:g} to {hi:g} m" for lo, hi in zip(edges, edges[1:], strict=False)]
        + [f"{edges[-1]:g} m and over"]
    )
    ref = forward["reference"]
    return {
        "variable": FLOOD,
        "box": forward["box"],
        "town": forward["town"],
        "first": v["periods"][k0]["label"],
        "last": v["periods"][k1]["label"],
        "resolution": v["resolution"],
        "cell_km2": v["cell_area_km2"],
        "cells": v["cell_count"],
        "cells_wet_first": int(wet_first),
        "cells_wet_last": int(wet_last),
        "cells_deeper": int(deeper),
        "cells_shallower": int(shallower),
        "cells_without_a_value": int(no_value),
        "town_cell": ref["cell"],
        "town_depth_first": ref["first"],
        "town_depth_last": ref["last"],
        "publisher_label": v["label"],
        "classes": [
            {"index": k + 1, "token": t, "label": label}
            for k, (t, label) in enumerate(zip(DEPTH_TOKENS, labels, strict=True))
        ],
        "cells_geojson": {"type": "FeatureCollection", "features": features},
    }


def loss_block(loss: dict[str, Any], country_loss: dict[str, Any]) -> dict[str, Any]:
    def ends(rows: list[dict[str, Any]]) -> dict[str, Any]:
        a, b = rows[0], rows[-1]
        out = {
            "first": a["loss_cost_pct"],
            "last": b["loss_cost_pct"],
            "change": round(b["loss_cost_pct"] - a["loss_cost_pct"], 3),
        }
        if "return_period_loss_pct" in a:
            out["rp100_first"] = a["return_period_loss_pct"]["100"]
            out["rp100_last"] = b["return_period_loss_pct"]["100"]
        return out

    provinces = []
    for p in country_loss["provinces"]:
        row = {"name": p["name"], "buildings": p["buildings"], **ends(p["years"])}
        row["class"] = int(np.searchsorted(LOSS_EDGES, row["change"], side="right"))
        provinces.append(row)
    provinces.sort(key=lambda r: -r["change"])
    labels = (
        [f"under {LOSS_EDGES[0]:g} points"]
        + [f"{lo:g} to {hi:g}" for lo, hi in zip(LOSS_EDGES, LOSS_EDGES[1:], strict=False)]
        + [f"{LOSS_EDGES[-1]:g} points and over"]
    )
    book, damage, sim = loss["book"], loss["damage"], loss["simulation"]
    return {
        "placeholder": True,
        "value_each": book["value_each"],
        "currency": book["currency"],
        "terms": book["terms"],
        "damage": f"{damage['model']} ({damage['region'].title()}, {damage['asset_type']})",
        "trials": sim["trials"],
        "first_year": loss["years"][0]["year"],
        "last_year": loss["years"][-1]["year"],
        "chokwe": {
            "buildings": book["buildings"],
            "cells_left_out": book["cells_left_out"],
            **ends(loss["years"]),
        },
        "country": {
            "buildings": country_loss["book"]["buildings"],
            "cells_left_out": country_loss["book"]["cells_left_out"],
            "runs": country_loss["pieces"],
            **ends(country_loss["country"]),
            "by_year": [
                {"year": r["year"], "loss_cost_pct": r["loss_cost_pct"]}
                for r in country_loss["country"]
            ],
        },
        "provinces": provinces,
        "classes": [
            {"index": k, "token": t, "label": label}
            for k, (t, label) in enumerate(zip(LOSS_TOKENS, labels, strict=True))
        ],
        "classes_are_placeholders": True,
    }


def build(tokens_path: Path | None = None) -> tuple[dict[str, Any], bytes]:
    country, forward = _load("country.json"), _load("forward.json")
    loss, country_loss = _load("loss.json"), _load("country_loss.json")
    rain = rain_block(country, tokens_path)
    png = rain.pop("_png")
    release = country["crc_open"]
    data = {
        "page": "mozambique-story-future",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.mozambique.story_future",
        "versions": country["versions"],
        "scenario": country["scenario"],
        "return_period": country["return_period"],
        "source": {
            "title": "CRC Open",
            "provider": release["attribution"],
            "release": release["release"],
            "licence": release["licence"],
            "attribution": release["attribution"],
        },
        "rain": rain,
        "chokwe": chokwe_block(forward),
        "loss": loss_block(loss, country_loss),
        "limits": list(LIMITS),
        "explorer": "../#rp=100&on=water,provlines,fc-rflood&fy=2100",
        "trial_page": "../forward/",
    }
    return data, png


def _atomic(path: Path, payload: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(payload)
    os.replace(tmp, path)


def faults(root: Path = paths.ROOT) -> list[str]:
    """The committed files are what the generator writes now. The build time is left out, and the
    drawing is compared with a tolerance (``DRAWING_TOLERANCE`` of its pixels, and of the share of
    land per class): interpolation and smoothing may round differently on another machine, and the
    drawing carries no figure of the text."""
    from flood_lab.page_mozambique import png_read

    out, image = root / OUT, root / DATA / IMAGE
    again = "run python -m flood_lab.mozambique.story_future"
    if not out.is_file() or not image.is_file():
        return [f"missing: {OUT} or {DATA / IMAGE}; {again}"]
    data, png = build()
    have, now = json.loads(out.read_text(encoding="utf-8")), json.loads(json.dumps(data))
    shares = [d["rain"].pop("share_of_land_by_class") for d in (have, now)]
    found = []
    if {**have, "built_at": ""} != {**now, "built_at": ""}:
        found.append(f"{OUT}: not current; {again}")
    elif max(abs(a - b) for a, b in zip(*shares, strict=True)) > DRAWING_TOLERANCE:
        found.append(f"{OUT}: the rain map's classes are not current; {again}")
    old, new = png_read(image.read_bytes()), png_read(png)
    if old.shape != new.shape or float((old != new).mean()) > DRAWING_TOLERANCE:
        found.append(f"{DATA / IMAGE}: not current; {again}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with the committed files")
    args = parser.parse_args(argv)
    if args.check:
        found = faults()
        for line in found:
            print(line)
        print("story_future: " + ("not current" if found else "current"))
        return 1 if found else 0
    data, png = build()
    out = paths.ROOT / OUT
    old = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else None
    if old and {**old, "built_at": ""} == {**json.loads(json.dumps(data)), "built_at": ""}:
        data["built_at"] = old["built_at"]  # nothing changed: keep the file as it is
    _atomic(paths.ROOT / DATA / IMAGE, png)
    _atomic(out, (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    r, c, lo = data["rain"], data["chokwe"], data["loss"]
    print(
        f"story_future: {OUT} ({out.stat().st_size / 1e3:.0f} kB), {IMAGE} "
        f"({len(png) / 1e3:.0f} kB): "
        f"wettest day {r['first']} to {r['last']} median {r['median_change']:+} mm "
        f"({r['median_change_pct']:+}%), {r['cells_lower']} of {r['cells']} cells lower; Chókwè "
        f"{c['town_depth_first']} m to {c['town_depth_last']} m; country loss "
        f"{lo['country']['first']}% to {lo['country']['last']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
