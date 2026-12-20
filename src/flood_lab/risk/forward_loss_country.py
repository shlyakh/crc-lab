"""Forward trial, whole country: the paired annual loss runs of ``forward_loss``, by province.

    uv run --extra flood python -m flood_lab.risk.forward_loss_country

Reads ``crc:rflood`` for the country from the cache of ``flood_lab.mozambique.forward_country``
and writes ``site/mozambique/forward/data/country_loss.json``.

Same run as at Chókwè (``flood_lab.risk.forward_loss``: placeholder book of one building per
river flood cell, crc-framework's built-in inundation damage for Africa, residential, the
framework's default simulation, each year paired with the first), with one difference forced by
crc-sdk: a loss run has a work limit ("estimated simulation work ... exceeds work_limit") and a
memory limit ("estimated simulation memory ... exceeds memory_limit"), and the work depends
on how the cells sit as well as on their number (2,000 buildings spread over
the country were accepted, 1,400 in one province were not). So each province is run as one
book when crc-sdk accepts it, and otherwise split in two by latitude, again and again, until
every piece is accepted (``pieces``).

What that means for the figures:

- An average-year loss adds up whatever the dependence, so a province's is the sum of its
  pieces' and the country's the sum of the provinces'. The paired change adds up the same way.
- The loss that comes once in 10 or 100 years is given only for a province that ran as one
  piece. For a split province or the country it would need everything simulated together;
  adding separate figures would overstate it.
- Cells are assigned to the province that holds their centre (``forward_country``).

Limits as in ``forward_loss``: the level is a screening figure, the paired change is the result.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab.mozambique import forward_country as fc
from flood_lab.risk import forward_loss as fl
from flood_lab.sources import crc_forward as crc

OUT = fc.OUT.with_name("country_loss.json")


def reduce(year: int, result: Any, baseline: Any | None) -> dict[str, Any]:
    """What is kept of one year's run: its row and each building's average loss (percent)."""
    return {
        "row": fl.year_row(year, result, baseline),
        "cells": {
            cell: round(100 * float(np.mean(losses)) / fl.VALUE, 2)
            for cell, losses in result.components.items()
        },
    }


def pieces(dataset: Any, book: dict[str, list[Any]], rt: Any) -> list[dict[str, Any]]:
    """The book run whole when crc-sdk accepts its work, else as two halves by latitude, each
    treated the same way. One entry per accepted piece: results, book as run, refused cells."""
    try:
        results, ran, refused = fl.run_all(dataset, book, None, fl.YEARS, rt, reduce)
    except fl.WorkLimit:
        order = sorted(range(len(book["asset_id"])), key=lambda i: book["latitude"][i])
        half = len(order) // 2
        if half == 0:
            raise
        south = {k: [v[i] for i in order[:half]] for k, v in book.items()}
        north = {k: [v[i] for i in order[half:]] for k, v in book.items()}
        return pieces(dataset, south, rt) + pieces(dataset, north, rt)
    return [{"results": results, "book": ran, "refused": refused}]


def province_run(dataset: Any, cells: dict[str, list[Any]], rt: Any) -> dict[str, Any]:
    book, unreadable = fl.readable_cells(dataset, rt, cells)
    parts = pieces(dataset, book, rt)
    buildings = sum(len(p["book"]["asset_id"]) for p in parts)
    total = buildings * fl.VALUE
    refused: dict[str, str] = {}
    for p in parts:
        refused |= p["refused"]

    rows = []
    for k, year in enumerate(fl.YEARS):
        loss = sum(p["results"][year]["row"]["average_annual_loss"] for p in parts)
        row: dict[str, Any] = {
            "year": year,
            "average_annual_loss": round(loss, 2),
            "loss_cost_pct": round(100 * loss / total, 3),
        }
        if len(parts) == 1:
            row["return_period_loss_pct"] = parts[0]["results"][year]["row"][
                "return_period_loss_pct"
            ]
        if k:
            row["change_pct_points"] = round(row["loss_cost_pct"] - rows[0]["loss_cost_pct"], 3)
        rows.append(row)

    # the same pieces with the other seeds, for the first, a middle and the last year
    spread = 0.0
    by_seed: dict[int, dict[int, float]] = {0: {y: 0.0 for y in fl.CHECK_YEARS}}
    for year in fl.CHECK_YEARS:
        by_seed[0][year] = rows[fl.YEARS.index(year)]["average_annual_loss"]
    for extra in fl.EXTRA_SEEDS:
        by_seed[extra] = {y: 0.0 for y in fl.CHECK_YEARS}
        for p in parts:
            again, _, _ = fl.run_all(
                dataset,
                p["book"],
                default_seed() + extra,
                fl.CHECK_YEARS,
                rt,
                lambda year, result, baseline: fl.year_row(year, result, baseline)[
                    "average_annual_loss"
                ],
                components=False,
            )
            for year in fl.CHECK_YEARS:
                by_seed[extra][year] += again[year]
    for year in fl.CHECK_YEARS:
        costs = [100 * by_seed[e][year] / total for e in by_seed]
        spread = max(spread, max(costs) - min(costs))

    return {
        "buildings": buildings,
        "pieces": len(parts),
        "largest_piece": max(len(p["book"]["asset_id"]) for p in parts),
        "cells_unreadable": len(unreadable),
        "cells_refused": len(refused),
        "refused_reasons": sorted({m.split(": ", 1)[-1] for m in refused.values()}),
        "total_insured_value": total,
        "years": rows,
        "seed": default_seed(),
        "largest_seed_spread_pct_points": round(float(spread), 3),
        "cells": {
            y: {c: v for p in parts for c, v in p["results"][y]["cells"].items()} for y in fl.YEARS
        },
    }


def default_seed() -> int:
    from crc_framework import AnnualLossSpec

    return AnnualLossSpec().seed


def build() -> dict[str, Any]:
    rt = crc.runtime(fc.CACHE)
    dataset = fc.open_or_read(fl.VARIABLE, rt)
    names, _ = fc.provinces()
    cells, where, _ = fc.cells_in_country(dataset)
    ids = cells["asset_id"]
    values: dict[str, list[float | None]] = {c: [None] * len(fl.YEARS) for c in ids}
    provinces = []
    for p, name in enumerate(names):
        rows = [i for i, w in enumerate(where) if w == p]
        if not rows:
            continue
        part = {k: [v[i] for i in rows] for k, v in cells.items()}
        run = province_run(dataset, part, rt)
        by_year = run.pop("cells")
        for k, year in enumerate(fl.YEARS):
            for cell, pct in by_year[year].items():
                values[cell][k] = pct
        provinces.append({"name": name, "cells": len(rows), **run})
        print(
            f"  {name}: {run['buildings']} buildings in {run['pieces']} piece(s), "
            f"{run['years'][0]['loss_cost_pct']}% to {run['years'][-1]['loss_cost_pct']}%",
            flush=True,
        )
    total = sum(p["total_insured_value"] for p in provinces)
    country = []
    for k, year in enumerate(fl.YEARS):
        loss = sum(p["years"][k]["average_annual_loss"] for p in provinces)
        country.append(
            {
                "year": year,
                "average_annual_loss": round(loss, 2),
                "loss_cost_pct": round(100 * loss / total, 3),
            }
        )
    for row in country[1:]:
        row["change_pct_points"] = round(row["loss_cost_pct"] - country[0]["loss_cost_pct"], 3)
    return {
        "page": "mozambique-forward-country-loss",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.risk.forward_loss_country",
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "scenario": "SSP5-8.5",
        "variable_id": fl.VARIABLE,
        "book": {
            "buildings": sum(p["buildings"] for p in provinces),
            "cells": len(ids),
            "cells_left_out": len(ids) - sum(p["buildings"] for p in provinces),
            "value_each": fl.VALUE,
            "currency": fl.CURRENCY,
            "total_insured_value": total,
            "placeholder": True,
        },
        "years": list(fl.YEARS),
        "return_periods": list(fl.RETURN_PERIODS),
        "run_by": "province, split by latitude where crc-sdk refuses the work of one run",
        "pieces": sum(p["pieces"] for p in provinces),
        "country": country,
        "provinces": provinces,
        "largest_seed_spread_pct_points": max(
            p["largest_seed_spread_pct_points"] for p in provinces
        ),
        "layer": {
            "title": "Average yearly loss",
            "unit": "%",
            "digits": 1,
            "breaks": fl.BREAKS,
            "change_breaks": fl.CHANGE_BREAKS,
            "ids": ids,
            "values": [values[c] for c in ids],
        },
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    data = build()
    fc.write_compact(args.out, data)
    print(
        f"forward_loss_country: {args.out} ({args.out.stat().st_size / 1e6:.1f} MB): "
        f"{data['book']['buildings']} buildings in {len(data['provinces'])} provinces; loss cost "
        + ", ".join(f"{r['year']} {r['loss_cost_pct']}%" for r in data["country"])
    )


if __name__ == "__main__":
    main()
