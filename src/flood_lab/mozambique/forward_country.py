"""Forward trial, whole country: CRC Open cells by period for the Explorer (engineering display).

    uv run --extra flood python -m flood_lab.mozambique.forward_country

Reads the three CRC Open variables of ``forward_trial.VARIABLES`` over the country's bounding box
(the ``country`` view of ``site/mozambique/data/layers.json``) through crc-sdk, into the cache
``data/cache/flood/mozambique/forward/country/`` (read again only when a file is missing), and
writes ``site/mozambique/forward/data/country.json``, which the Explorer (``site/mozambique/``)
loads when one of its "Future climate" datasets is switched on.

Transformation statement. Nothing is fitted. Each curve is evaluated by crc-sdk at the centre of
its own H3 cell at a return period of ``page_forward.RETURN_PERIOD`` years; the file keeps the
periods the Chókwè page stops at (``page_forward.stops``: every 10 years). A cell is kept when its
centre lies inside one of the 11 province outlines of ``site/mozambique/data/provinces.geojson``
(COD-AB, simplified to about 500 m for display), so cells that only touch the country at its
edge are left out and a cell on a border is counted in the province that holds its centre. Per
province the file gives the number of cells and the mean of the cells' values in each period; a
mean over cells is not an area mean of anything on the ground, because the river flood cells
exist only where CRC Open has a flood curve.

Licence: CRC Open is CC BY-NC 4.0 (attribution RiskThinking); boundaries OCHA COD-AB (CC BY-IGO).
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pandas as pd

from flood_lab.mozambique import forward_trial as ft
from flood_lab.mozambique import page_forward as pf
from flood_lab.sources import crc_forward as crc

SITE = Path("site/mozambique")
OUT = SITE / "forward" / "data" / "country.json"
CACHE = ft.CACHE / "country"
RING_DECIMALS = 4  # about 11 m; a resolution 7 cell edge is about 1.4 km


def country_box() -> tuple[float, float, float, float]:
    layers = json.loads((SITE / "data" / "layers.json").read_text())
    west, south, east, north = layers["views"]["country"]["bounds"]
    return (west, south, east, north)


def provinces() -> tuple[list[str], list[Any]]:
    import shapely

    features = json.loads((SITE / "data" / "provinces.geojson").read_text())["features"]
    outlines = [f for f in features if f["properties"]["kind"] == "outline"]
    return (
        [f["properties"]["name"] for f in outlines],
        [shapely.geometry.shape(f["geometry"]) for f in outlines],
    )


def province_of(longitudes: list[float], latitudes: list[float], shapes: list[Any]) -> list[int]:
    """Index of the province that holds each point, -1 when none does."""
    import shapely

    points = shapely.points(longitudes, latitudes)
    found = [-1] * len(points)
    hits = shapely.STRtree(shapes).query(points, predicate="within")
    for point, shape in zip(*hits, strict=True):
        found[int(point)] = int(shape)
    return found


def flat_ring(cell: str) -> list[float]:
    """A cell's outline as longitude, latitude, longitude ... (six corners, not closed)."""
    import h3

    out: list[float] = []
    for lat, lng in h3.cell_to_boundary(cell.split(":")[-1]):
        out += [round(lng, RING_DECIMALS), round(lat, RING_DECIMALS)]
    return out


def open_or_read(variable: str, rt: Any) -> Any:
    path = CACHE / f"{variable.split(':')[1]}.parquet"
    if path.is_file():
        return crc.open_dataset(path)
    return crc.read_crcopen(variable, country_box(), path, rt)


def cells_in_country(dataset: Any) -> tuple[dict[str, list[Any]], list[int], int]:
    """The dataset's cells whose centre is in a province, their province, and how many are not."""
    _, shapes = provinces()
    cells = ft.cell_centres(dataset)
    where = province_of(cells["longitude"], cells["latitude"], shapes)
    keep = [i for i, p in enumerate(where) if p >= 0]
    inside = {k: [v[i] for i in keep] for k, v in cells.items()}
    return inside, [where[i] for i in keep], len(where) - len(keep)


def variable_block(variable: str, dataset: Any, rt: Any) -> dict[str, Any]:
    import h3

    spec = pf.VARIABLES[variable]
    names, _ = provinces()
    cells, where, outside = cells_in_country(dataset)
    table = ft.levels(dataset, cells, rt, variable)
    table = table[table["return_period"] == pf.RETURN_PERIOD]
    periods = table[["period", "start", "end"]].drop_duplicates().sort_values("start").reset_index()
    kept = pf.stops([int(s) for s in periods["start"]], [int(e) for e in periods["end"]])
    column = {periods["period"][i]: k for k, i in enumerate(kept)}
    row = {c: i for i, c in enumerate(cells["asset_id"])}
    values: list[list[float | None]] = [[None] * len(kept) for _ in row]
    for cell, period, value in zip(table["asset_id"], table["period"], table["value"], strict=True):
        if period in column:
            values[row[cell]][column[period]] = pf.number(value, spec["digits"])
    present = [v for line in values for v in line if v is not None]
    bare = [c.split(":")[-1] for c in cells["asset_id"]]
    areas = [h3.cell_area(c, unit="km^2") for c in bare]
    frame = pd.DataFrame(values)
    frame["province"] = where
    means = frame.groupby("province").mean()
    counts = frame.groupby("province").size()
    return {
        "id": variable,
        "title": spec["title"],
        "unit": spec["unit"],
        "digits": spec["digits"],
        "more": spec["more"],
        "less": spec["less"],
        "label": dataset.metadata.spec.variables[0].label,
        "resolution": h3.get_resolution(bare[0]),
        "cell_area_km2": round(sum(areas) / len(areas), 1),
        "cell_count": len(bare),
        "cells_outside_the_provinces": outside,
        "cells_without_value": sum(1 for line in values if any(v is None for v in line)),
        "periods": [
            {
                "label": periods["period"][i].replace("-", " to "),
                "start": int(periods["start"][i]),
                "end": int(periods["end"][i]),
            }
            for i in kept
        ],
        "periods_in_release": len(periods),
        "breaks": spec["breaks"] or pf.even_breaks(present),
        "change_breaks": spec["change_breaks"],
        "provinces": [
            {
                "name": names[p],
                "cells": int(counts[p]),
                "mean": [pf.number(v, spec["digits"]) for v in means.loc[p]],
            }
            for p in sorted(counts.index)
        ],
        "cells": {
            "ids": cells["asset_id"],
            "province": where,
            "rings": [flat_ring(c) for c in cells["asset_id"]],
            "values": values,
        },
    }


def build() -> dict[str, Any]:
    rt = crc.runtime(CACHE)
    datasets = {v: open_or_read(v, rt) for v in ft.VARIABLES}
    names, _ = provinces()
    return {
        "page": "mozambique-forward-country",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.mozambique.forward_country",
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "scenario": "SSP5-8.5",
        "return_period": pf.RETURN_PERIOD,
        "step_years": pf.STEP_YEARS,
        "box": list(country_box()),
        "province_names": names,
        "crc_open": ft.provenance(datasets[ft.VARIABLES[0]]),
        "variables": [variable_block(v, ds, rt) for v, ds in datasets.items()],
    }


def write_compact(path: Path, data: dict[str, Any]) -> None:
    """Atomic write without indentation: the file holds tens of thousands of cells."""
    import os

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(temporary, path)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    data = build()
    write_compact(args.out, data)
    print(
        f"forward_country: {args.out} ({args.out.stat().st_size / 1e6:.1f} MB): "
        + ", ".join(
            f"{v['id']} {v['cell_count']} cells x {len(v['periods'])} periods "
            f"({v['cells_outside_the_provinces']} outside)"
            for v in data["variables"]
        )
    )


if __name__ == "__main__":
    main()
