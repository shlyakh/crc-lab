"""Data of the Chókwè forward-scenario page (site/mozambique/forward/): CRC Open cells by period.

    uv run --extra flood python -m flood_lab.mozambique.page_forward

Part of the forward trial (``docs/flood/mozambique_forward_crcopen_cdt_plan.md``). Reads the three
CRC Open variables of ``forward_trial.VARIABLES`` and the JRC flood maps over the Chókwè box from
the trial's cache (``data/cache/flood/mozambique/forward/``; read through crc-sdk when the cache is
empty) and writes ``site/mozambique/forward/data/forward.json``.

Transformation statement. Nothing is fitted. Each CRC Open curve is evaluated by crc-sdk at the
centre of its own H3 cell at a return period of ``RETURN_PERIOD`` years, for every period the
release holds; the page draws those cells as the release stores them (river flood at H3
resolution 7, rain at resolution 5). JRC pixels (about 90 m) are summarised per resolution 7 cell
(mean depth of wet pixels, deepest pixel, wet share) by ``forward_trial.aggregate_to_cells``. The
page itself computes only the difference between a period and the first period, the class of a
value from the breaks written here, and the drawing of the chart.

Licences: CRC Open is CC BY-NC 4.0 (attribution RiskThinking); the JRC maps ask for credit.
"""

from __future__ import annotations

import argparse
import math
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pandas as pd

from flood_lab.mozambique import forward_trial as ft
from flood_lab.sources import crc_forward as crc
from lab_common.io import write_json_atomic

OUT = Path("site/mozambique/forward/data/forward.json")
RETURN_PERIOD = 100
STEP_YEARS = 10  # the slider's default step

# What the page calls each variable, and the class breaks of its maps (level, then change).
VARIABLES: dict[str, dict[str, Any]] = {
    "crc:rflood": {
        "title": "River flood depth",
        "unit": "m",
        "digits": 2,
        "breaks": [1.0, 2.0, 4.0, 6.0],
        "change_breaks": [0.25, 1.0, 3.0],
        "more": "deeper",
        "less": "shallower",
    },
    "crc:rx1day": {
        "title": "Wettest day of the year",
        "unit": "mm",
        "digits": 0,
        "breaks": None,  # set from the data by even_breaks
        "change_breaks": [10.0, 30.0, 60.0],
        "more": "wetter",
        "less": "drier",
    },
    "crc:rx5day": {
        "title": "Wettest 5 days of the year",
        "unit": "mm",
        "digits": 0,
        "breaks": None,
        "change_breaks": [20.0, 60.0, 120.0],
        "more": "wetter",
        "less": "drier",
    },
}
JRC_BREAKS = VARIABLES["crc:rflood"]["breaks"]


def even_breaks(values: list[float], classes: int = 5, step: float = 10.0) -> list[float]:
    """``classes - 1`` evenly spaced breaks between the lowest and highest value, on ``step``."""
    low, high = min(values), max(values)
    low, high = math.floor(low / step) * step, math.ceil(high / step) * step
    width = (high - low) / classes
    return [round((low + width * i) / step) * step for i in range(1, classes)]


def stops(starts: list[int], ends: list[int], step: int = STEP_YEARS) -> list[int]:
    """Indexes of the periods the slider stops at, ``step`` years apart.

    Windows (2021 to 2030, 2026 to 2035 ...) are counted from the first, which gives the windows
    that do not overlap. Single years (2025, 2030 ... 2100) are counted back from the last, with
    the first year added: 2025, 2030, 2040 ... 2100.
    """
    if starts[0] != ends[0]:
        return [i for i, s in enumerate(starts) if (s - starts[0]) % step == 0]
    chosen = [i for i, s in enumerate(starts) if (starts[-1] - s) % step == 0]
    return chosen if chosen[0] == 0 else [0, *chosen]


def ring(cell: str) -> list[list[float]]:
    """A cell's outline as a closed ring of [longitude, latitude]."""
    import h3

    edge = [[round(lng, 5), round(lat, 5)] for lat, lng in h3.cell_to_boundary(cell.split(":")[-1])]
    return [*edge, edge[0]]


def number(value: Any, digits: int) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), digits + 1)


def open_or_read(variable: str, rt: Any) -> Any:
    path = ft.CACHE / f"{variable.split(':')[1]}.parquet"
    return crc.open_dataset(path) if path.is_file() else ft.read_crcopen(variable, rt)


def open_or_read_jrc(rt: Any) -> Any:
    path = ft.CACHE / "jrc_chokwe.parquet"
    return crc.open_dataset(path) if path.is_file() else ft.read_jrc(rt)


def label_of(variable: str) -> str | None:
    """CRC Open's own description of the variable, from the inventory the trial saved."""
    path = ft.CACHE / "chokwe_crcopen_inventory.csv"
    if not path.is_file():
        return None
    inventory = pd.read_csv(path)
    labels = inventory.loc[inventory["variable"] == variable, "label"].dropna()
    return str(labels.iloc[0]) if len(labels) else None


def variable_block(variable: str, dataset: Any, rt: Any) -> dict[str, Any]:
    import h3

    spec = VARIABLES[variable]
    table = ft.levels(dataset, ft.cell_centres(dataset), rt, variable)
    table = table[table["return_period"] == RETURN_PERIOD]
    periods = table[["period", "start", "end"]].drop_duplicates().sort_values("start").reset_index()
    order = {p: i for i, p in enumerate(periods["period"])}
    cells = []
    for cell, part in table.groupby("asset_id"):
        values: list[float | None] = [None] * len(order)
        for period, value in zip(part["period"], part["value"], strict=True):
            values[order[period]] = number(value, spec["digits"])
        cells.append({"id": cell, "ring": ring(cell), "values": values})
    bare = [c["id"].split(":")[-1] for c in cells]
    resolution = h3.get_resolution(bare[0])
    areas = [h3.cell_area(c, unit="km^2") for c in bare]
    present = [v for c in cells for v in c["values"] if v is not None]
    breaks = spec["breaks"] or even_breaks(present)
    return {
        "id": variable,
        "title": spec["title"],
        "unit": spec["unit"],
        "digits": spec["digits"],
        "more": spec["more"],
        "less": spec["less"],
        "label": label_of(variable),
        "resolution": resolution,
        "cell_area_km2": round(sum(areas) / len(areas), 1),
        "cell_count": len(cells),
        "cells_without_value": sum(1 for c in cells if any(v is None for v in c["values"])),
        "periods": [
            {"label": r.period.replace("-", " to "), "start": int(r.start), "end": int(r.end)}
            for r in periods.itertuples()
        ],
        "stops": stops([int(s) for s in periods["start"]], [int(e) for e in periods["end"]]),
        "breaks": breaks,
        "change_breaks": spec["change_breaks"],
        "cells": cells,
    }


def jrc_block(dataset: Any) -> dict[str, Any]:
    pixels = ft.jrc_pixels(dataset)
    size = ft.pixel_degrees(pixels)
    cells = ft.aggregate_to_cells(pixels, 7, size)
    cells = cells[cells["return_period"] == RETURN_PERIOD]
    source = dataset.metadata.source
    return {
        "title": "JRC present-day flood maps",
        "unit": "m",
        "digits": 2,
        "pixel_m": round(size * 111_320),
        "wet_pixels": int((pixels[f"rp{RETURN_PERIOD}"] > 0).sum()),
        "resolution": 7,
        "breaks": JRC_BREAKS,
        "licence": ", ".join(sorted({r.license for r in source.resources if r.license})),
        "attribution": "; ".join(
            sorted({r.attribution for r in source.resources if r.attribution})
        ),
        "cells": [
            {
                "id": r.cell,
                "ring": ring(r.cell),
                "mean_wet": number(r.jrc_mean_wet_depth_m, 2),
                "max": number(r.jrc_max_depth_m, 2),
                "wet_share": number(r.jrc_wet_share, 2),
            }
            for r in cells.itertuples()
        ],
    }


def build() -> dict[str, Any]:
    import h3

    rt = ft.runtime()
    datasets = {v: open_or_read(v, rt) for v in ft.VARIABLES}
    variables = [variable_block(v, ds, rt) for v, ds in datasets.items()]
    river = variables[0]
    town_cell = "h3:" + h3.latlng_to_cell(ft.TOWN[1], ft.TOWN[0], river["resolution"])
    town = next(c for c in river["cells"] if c["id"] == town_cell)
    return {
        "page": "mozambique-forward",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.mozambique.page_forward",
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "scenario": "SSP5-8.5",
        "return_period": RETURN_PERIOD,
        "step_years": STEP_YEARS,
        "box": list(ft.BOX),
        "town": {"name": "Chókwè", "longitude": ft.TOWN[0], "latitude": ft.TOWN[1]},
        "crc_open": ft.provenance(datasets["crc:rflood"]),
        "variables": variables,
        "jrc": jrc_block(open_or_read_jrc(rt)),
        # the tests and the smoke test reproduce these through the page
        "reference": {
            "variable": "crc:rflood",
            "cell": town_cell,
            "first": town["values"][0],
            "last": town["values"][-1],
            "change": round(town["values"][-1] - town["values"][0], 3),
        },
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    data = build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.out, data)
    river = data["variables"][0]
    print(
        f"page_forward: {args.out} ({args.out.stat().st_size / 1e3:.0f} kB): "
        + ", ".join(
            f"{v['id']} {v['cell_count']} cells x {len(v['periods'])}" for v in data["variables"]
        )
        + f"; JRC {len(data['jrc']['cells'])} cells; town {data['reference']['first']} to "
        f"{data['reference']['last']} {river['unit']}"
    )


if __name__ == "__main__":
    main()
