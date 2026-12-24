"""Forward trial, whole country: CRC Open cells by period for the Explorer (engineering display).

    uv run --extra flood python -m flood_lab.mozambique.forward_country

Reads the CRC Open variables of ``VARIABLES`` (river flood, the two rain variables of the trial,
and coastal flood) over the country's bounding box
(the ``country`` view of ``site/mozambique/data/layers.json``) through crc-sdk, into the cache
``data/cache/flood/mozambique/forward/country/`` (read again only when a file is missing), and
writes ``site/mozambique/forward/data/country.json``, which the Explorer
(``site/mozambique/explorer/``) loads when one of its "Future climate" datasets is switched on.

Transformation statement. Nothing is fitted. Each curve is evaluated by crc-sdk at the centre of
its own H3 cell at a return period of ``page_forward.RETURN_PERIOD`` years; the file keeps the
periods the Chókwè page stops at (``page_forward.stops``: every 10 years). A cell is kept when its
centre lies inside one of the 11 province outlines of ``site/mozambique/data/provinces.geojson``
(COD-AB, simplified to about 500 m for display), so cells that only touch the country at its
edge are left out and a cell on a border is counted in the province that holds its centre. Per
province the file gives the number of cells and the mean of the cells' values in each period; a
mean over cells is not an area mean of anything on the ground, because the river flood cells
exist only where CRC Open has a flood curve.

How often today's level returns (``shift``). For each cell the curve of every period is also
evaluated at the return periods of ``SHIFT_GRID``. "Today's level" is the cell's value at
``page_forward.RETURN_PERIOD`` years in the first period of the release (the source has no
historical baseline). For a later period, the return period at which that period's curve reaches
today's level is read by linear interpolation of the level against the logarithm of the return
period (where the curve is flat at that level, the return period of the flat part nearest to
``page_forward.RETURN_PERIOD``). It is reported as a return period in years, ``SHIFT_LOW`` when
it is that or less,
``SHIFT_HIGH`` when today's level is above the period's level at ``SHIFT_HIGH`` years (rarer than
the grid reaches), ``0`` when today's level is zero (a cell with no flood today has no level to
follow), and null when a value is missing. Nothing is fitted or extrapolated.

Licence: CRC Open is CC BY-NC 4.0 (attribution RiskThinking); boundaries OCHA COD-AB (CC BY-IGO).
"""

from __future__ import annotations

import argparse
import json
import math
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
VARIABLES = (*ft.VARIABLES, "crc:cflood")
SPECS: dict[str, dict[str, Any]] = {
    **pf.VARIABLES,
    "crc:cflood": {
        "title": "Coastal flood depth",
        "unit": "m",
        "digits": 2,
        "breaks": [0.25, 0.5, 1.0, 2.0],  # this study's choice [P]
        "change_breaks": [0.1, 0.25, 0.5],
        "more": "deeper",
        "less": "shallower",
    },
}
SHIFT_GRID = (2, 3, 5, 7, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500)
SHIFT_LOW, SHIFT_HIGH = SHIFT_GRID[0], SHIFT_GRID[-1]
SHIFT_BREAKS = [20, 30, 50, 100]  # classes of the return period today's level comes back at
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


def shift_of(today: float | None, levels: list[float | None]) -> float | None:
    """The return period at which a period's curve (``levels`` at ``SHIFT_GRID``) reaches today's
    level; see the module's statement for the special values.

    Where the curve is flat at today's level, the level is reached over a range of return
    periods; the figure is then the one of that range nearest to ``page_forward.RETURN_PERIOD``,
    so a curve that has not changed gives that return period and not an end of its flat part."""
    import numpy as np

    if today is None or any(v is None for v in levels) or not math.isfinite(today):
        return None
    if today <= 0:
        return 0
    lv = np.asarray(levels, dtype=float)
    logs = np.log(SHIFT_GRID)

    def between(j: int) -> float:  # lv[j] < today < lv[j + 1]
        return float(
            np.exp(logs[j] + (today - lv[j]) / (lv[j + 1] - lv[j]) * (logs[j + 1] - logs[j]))
        )

    reached = np.nonzero(lv >= today)[0]  # first return period whose level is at least today's
    if reached.size == 0:
        return SHIFT_HIGH
    j = int(reached[0])
    low = float(SHIFT_LOW) if j == 0 else float(SHIFT_GRID[j]) if lv[j] == today else between(j - 1)
    within = np.nonzero(lv <= today)[0]  # last return period whose level is at most today's
    if within.size == 0:
        return SHIFT_LOW
    k = int(within[-1])
    high = (
        float(SHIFT_HIGH)
        if k == len(lv) - 1
        else float(SHIFT_GRID[k])
        if lv[k] == today
        else between(k)
    )
    years = min(max(float(pf.RETURN_PERIOD), low), max(high, low))
    if years <= SHIFT_LOW:
        return SHIFT_LOW
    if years >= SHIFT_HIGH:
        return SHIFT_HIGH
    return round(years, 1) if years < 10 else round(years)


def shifts(table: pd.DataFrame, cells: list[str], starts: list[int]) -> list[list[float | None]]:
    """``shift_of`` for every cell and every period of ``starts`` (the first is today)."""
    wide = table.pivot_table(
        index=["asset_id", "start"], columns="return_period", values="value", aggfunc="first"
    ).reindex(columns=[float(t) for t in SHIFT_GRID])
    curves = {
        key: [None if pd.isna(v) else float(v) for v in row]
        for key, row in zip(wide.index, wide.to_numpy(), strict=True)
    }
    at = SHIFT_GRID.index(pf.RETURN_PERIOD)
    empty: list[float | None] = [None] * len(SHIFT_GRID)
    out = []
    for cell in cells:
        today = curves.get((cell, starts[0]), empty)[at]
        out.append([shift_of(today, curves.get((cell, s), empty)) for s in starts])
    return out


def shift_summary(shift: list[list[float | None]]) -> dict[str, Any]:
    """Counts and percentiles of the last period's shift, over the cells that have one."""
    import numpy as np

    last = [row[-1] for row in shift]
    known = np.array([v for v in last if v], dtype=float)
    return {
        "cells_with_a_shift": int(known.size),
        "cells_dry_today": sum(1 for v in last if v == 0),
        "cells_without_a_value": sum(1 for v in last if v is None),
        "cells_more_often": int((known < pf.RETURN_PERIOD).sum()),
        "cells_less_often": int((known > pf.RETURN_PERIOD).sum()),
        "cells_at_the_low_end": int((known <= SHIFT_LOW).sum()),
        "cells_at_the_high_end": int((known >= SHIFT_HIGH).sum()),
        "median": round(float(np.median(known))) if known.size else None,
        "p5": round(float(np.percentile(known, 5))) if known.size else None,
        "p95": round(float(np.percentile(known, 95))) if known.size else None,
    }


def shift_by_period(shift: list[list[float | None]]) -> list[dict[str, Any]]:
    """Per period: median and 5th to 95th percentile of the shift over the cells that have one.

    The first period is the reference, so its figures are the return period itself wherever a
    cell has a level. A period in which no cell has a shift gets ``None`` figures.
    """
    import numpy as np

    out = []
    for k in range(len(shift[0]) if shift else 0):
        known = np.array([row[k] for row in shift if row[k]], dtype=float)
        out.append(
            {
                "cells": int(known.size),
                "median": round(float(np.median(known))) if known.size else None,
                "p5": round(float(np.percentile(known, 5))) if known.size else None,
                "p95": round(float(np.percentile(known, 95))) if known.size else None,
            }
        )
    return out


#: the story's chapter "By decade": the return periods its picker offers (those of the JRC maps,
#: all of them on SHIFT_GRID) and the depth whose footprint it follows (a display choice [P])
DECADE_RPS = (10, 20, 50, 75, 100, 200, 500)
FOOTPRINT_M = 1.0
DECADES_VARIABLE = "crc:rflood"


def decade_class(value: float | None, breaks: list[float]) -> str:
    """One character for a depth: ``-`` no value, ``0`` dry, ``1``... the class by ``breaks``."""
    if value is None or pd.isna(value):
        return "-"
    if value <= 0:
        return "0"
    return str(1 + sum(1 for b in breaks if value >= b))


def join_code(deep: list[bool | None]) -> str:
    """How a cell's depth stands to the footprint over the periods, as one character.

    ``deep[k]`` says whether the cell is at ``FOOTPRINT_M`` or deeper in period ``k`` (None: no
    value). ``a``: in the footprint in the first period and in the last; ``x``: in it in the first
    and not in the last; ``1``...: outside it in the first, the index of the first period in which
    it is inside; ``0``: never inside; ``-``: no value in the first period.
    """
    if deep[0] is None:
        return "-"
    if deep[0]:
        return "a" if deep[-1] else "x"
    for k, inside in enumerate(deep):
        if inside:
            return str(k)
    return "0"


def decades(
    curves: pd.DataFrame,
    cells: dict[str, list[Any]],
    periods: list[dict[str, Any]],
    breaks: list[float],
    areas: list[float],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The summary and the per-cell file of the story's chapter "By decade".

    Statement. For each cell, return period of ``DECADE_RPS`` and period: the depth read from the
    source's curve, classed by ``breaks``. The footprint of a return period and period is the
    cells at ``FOOTPRINT_M`` or deeper; its area is the sum of their H3 areas. A cell joins the
    footprint in the first period in which it is inside, having been outside in the first period.
    ``same_size`` is, for the last period, the shortest return period of ``DECADE_RPS`` whose
    footprint is at least as large as that of each return period in the first period. Nothing is
    interpolated between cells or periods. Cells never wet at any of these are left out of the
    per-cell file.
    """
    starts = [p["start"] for p in periods]
    column = {s: k for k, s in enumerate(starts)}
    row = {c: i for i, c in enumerate(cells["asset_id"])}
    n, m = len(row), len(starts)
    depth: dict[int, list[list[float | None]]] = {
        rp: [[None] * m for _ in range(n)] for rp in DECADE_RPS
    }
    wanted = curves[curves["return_period"].isin(DECADE_RPS) & curves["start"].isin(starts)]
    for cell, start, rp, value in zip(
        wanted["asset_id"], wanted["start"], wanted["return_period"], wanted["value"], strict=True
    ):
        depth[int(rp)][row[cell]][column[int(start)]] = None if pd.isna(value) else float(value)
    classes = ["" for _ in range(n)]
    joins = ["" for _ in range(n)]
    summary = []
    for rp in DECADE_RPS:
        wet = [0] * m
        deep_cells = [0] * m
        deep_km2 = [0.0] * m
        joined = [0] * m
        counts = {"in_first_and_last": 0, "left_by_last": 0, "never": 0, "no_value": 0}
        back_out = 0
        for i in range(n):
            line = depth[rp][i]
            classes[i] += "".join(decade_class(v, breaks) for v in line)
            deep = [None if v is None else v >= FOOTPRINT_M for v in line]
            code = join_code(deep)
            joins[i] += code
            for k, v in enumerate(line):
                if v is not None and v > 0:
                    wet[k] += 1
                if deep[k]:
                    deep_cells[k] += 1
                    deep_km2[k] += areas[i]
            if code == "a":
                counts["in_first_and_last"] += 1
            elif code == "x":
                counts["left_by_last"] += 1
            elif code == "0":
                counts["never"] += 1
            elif code == "-":
                counts["no_value"] += 1
            else:
                joined[int(code)] += 1
                if not deep[-1]:
                    back_out += 1
        summary.append(
            {
                "return_period": rp,
                "cells_wet": wet,
                "cells_deep": deep_cells,
                "km2_deep": [round(a) for a in deep_km2],
                "joined_in_period": joined,
                "joined_by_period": [sum(joined[: k + 1]) for k in range(m)],
                "joined": sum(joined),
                "joined_and_outside_in_the_last": back_out,
                **counts,
            }
        )
    first_km2 = {r["return_period"]: r["km2_deep"][0] for r in summary}
    for r in summary:
        reached = [
            q["return_period"]
            for q in summary
            if q["km2_deep"][-1] >= first_km2[r["return_period"]]
        ]
        r["same_size_in_the_last"] = min(reached) if reached else None
    keep = [i for i in range(n) if any(ch in "12345" for ch in classes[i])]
    head = {
        "variable": DECADES_VARIABLE,
        "return_periods": list(DECADE_RPS),
        "periods": periods,
        "footprint_m": FOOTPRINT_M,
        "breaks": breaks,
        "cells": len(keep),
        "cells_in_the_source": n,
    }
    return (
        {**head, "by_return_period": summary},
        {
            **head,
            "ids": [cells["asset_id"][i] for i in keep],
            "rings": [flat_ring(cells["asset_id"][i]) for i in keep],
            "classes": [classes[i] for i in keep],
            "joins": [joins[i] for i in keep],
        },
    )


def decades_faults(folder: Path = OUT.parent) -> list[str]:
    """The two files of the chapter "By decade" are there and agree: the summary counts the cells'
    classes. Both are committed and read by the Story and the Risk Explorer, so a missing one is a
    fault (it was a pass before the review of 22 Dec 2026)."""
    summary_file, cells_file = folder / "decades.json", folder / "decades_cells.json"
    missing = [
        f"missing: site/mozambique/forward/data/{f.name}"
        for f in (summary_file, cells_file)
        if not f.is_file()
    ]
    if missing:
        return missing
    summary, cells = json.loads(summary_file.read_text()), json.loads(cells_file.read_text())
    found = []
    m = len(summary["periods"])
    rps = summary["return_periods"]
    if any(summary[k] != cells[k] for k in ("return_periods", "periods", "footprint_m", "breaks")):
        found.append(
            "decades_cells.json: return periods, periods or classes differ from decades.json"
        )
    if not (
        len(cells["ids"]) == len(cells["rings"]) == len(cells["classes"]) == len(cells["joins"])
    ):
        return [*found, "decades_cells.json: ids, rings, classes and joins differ in length"]
    if any(len(c) != m * len(rps) for c in cells["classes"]) or any(
        len(j) != len(rps) for j in cells["joins"]
    ):
        return [*found, "decades_cells.json: a cell's classes or joins have the wrong length"]
    deep_from = str(1 + sum(1 for b in summary["breaks"] if summary["footprint_m"] >= b))
    for r, row in enumerate(summary["by_return_period"]):
        name = f"decades.json, once in {row['return_period']} years"
        deep = [
            sum(1 for c in cells["classes"] if "-" != c[r * m + k] >= deep_from) for k in range(m)
        ]
        if deep != row["cells_deep"]:
            found.append(f"{name}: cells_deep differs from the cells' classes")
        codes = [j[r] for j in cells["joins"]]
        joined = [sum(1 for c in codes if c == str(k)) for k in range(m)]
        joined[0] = 0
        if joined != row["joined_in_period"] or sum(joined) != row["joined"]:
            found.append(f"{name}: joined_in_period differs from the cells' joins")
        if codes.count("a") != row["in_first_and_last"] or codes.count("x") != row["left_by_last"]:
            found.append(f"{name}: the first period's footprint differs from the cells' joins")
        if row["in_first_and_last"] + row["left_by_last"] != row["cells_deep"][0]:
            found.append(f"{name}: the first period's footprint does not add up")
    return found


def variable_block(variable: str, dataset: Any, rt: Any) -> dict[str, Any]:
    import h3

    spec = SPECS[variable]
    names, _ = provinces()
    cells, where, outside = cells_in_country(dataset)
    curves = ft.levels(dataset, cells, rt, variable, SHIFT_GRID)
    table = curves[curves["return_period"] == pf.RETURN_PERIOD]
    periods = table[["period", "start", "end"]].drop_duplicates().sort_values("start").reset_index()
    kept = pf.stops([int(s) for s in periods["start"]], [int(e) for e in periods["end"]])
    column = {periods["period"][i]: k for k, i in enumerate(kept)}
    row = {c: i for i, c in enumerate(cells["asset_id"])}
    values: list[list[float | None]] = [[None] * len(kept) for _ in row]
    for cell, period, value in zip(table["asset_id"], table["period"], table["value"], strict=True):
        if period in column:
            values[row[cell]][column[period]] = pf.number(value, spec["digits"])
    shift = shifts(curves, cells["asset_id"], [int(periods["start"][i]) for i in kept])
    present = [v for line in values for v in line if v is not None]
    bare = [c.split(":")[-1] for c in cells["asset_id"]]
    areas = [h3.cell_area(c, unit="km^2") for c in bare]
    frame = pd.DataFrame(values)
    frame["province"] = where
    means = frame.groupby("province").mean()
    counts = frame.groupby("province").size()
    kept_periods = [
        {
            "label": periods["period"][i].replace("-", " to "),
            "start": int(periods["start"][i]),
            "end": int(periods["end"][i]),
        }
        for i in kept
    ]
    extra = (
        {"_decades": decades(curves, cells, kept_periods, spec["breaks"], areas)}
        if variable == DECADES_VARIABLE
        else {}
    )
    return {
        **extra,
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
        "periods": kept_periods,
        "periods_in_release": len(periods),
        "breaks": spec["breaks"] or pf.even_breaks(present),
        "change_breaks": spec["change_breaks"],
        "shift_breaks": SHIFT_BREAKS,
        "shift_low": SHIFT_LOW,
        "shift_high": SHIFT_HIGH,
        "shift_summary": shift_summary(shift),
        "shift_by_period": shift_by_period(shift),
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
            "shift": shift,
        },
    }


def build() -> dict[str, Any]:
    rt = crc.runtime(CACHE)
    datasets = {v: open_or_read(v, rt) for v in VARIABLES}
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
    stamp = {k: data[k] for k in ("built_at", "generator", "versions", "scenario", "crc_open")}
    for block in data["variables"]:
        both = block.pop("_decades", None)
        if both:
            for name, part in zip(("decades.json", "decades_cells.json"), both, strict=True):
                write_compact(
                    args.out.with_name(name), {"page": "mozambique-decades", **stamp, **part}
                )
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
