"""Forward trial, step B1: paired annual loss runs on CRC Open river flood at Chókwè.

    uv run --extra flood python -m flood_lab.risk.forward_loss

Plan: ``docs/flood/mozambique_forward_crcopen_cdt_plan.md`` (B1). Reads ``crc:rflood`` over the
Chókwè box from the trial's cache and writes ``site/mozambique/forward/data/loss.json``.

What is run. crc-sdk's ``LossRun`` (annual insured loss, new in crc-sdk 1.3.0; the calls follow
``docs/insurance.md`` of crc-sdk), once per year of ``YEARS``, with the same book, terms, damage
model, seed and settings, so that each future year is paired with the first year
(``future.compare(baseline)``).

- Book [P]: one building at the centre of every river flood cell whose curve can be read at every
  probability of ``PROBABILITIES`` in every year of ``YEARS``; each insured for ``VALUE``. The
  book is a placeholder, not an inventory: equal value everywhere, so results are read as a share
  of insured value. No deductible, no limit below the value, full share: the loss is ground-up.
- Damage: crc-framework's built-in inundation model, ``FloodRegion.AFRICA``,
  ``AssetType.RESIDENTIAL``. No damage number is set here; the curve is tabulated for display by
  evaluating the model on a made-up dataset whose quantiles are the depths of ``CURVE_DEPTHS``.
- Simulation: ``AnnualLossSpec`` with the framework's defaults (20,000 trials, seed 20261027,
  spatial dependence and beta secondary uncertainty as the record states them).
- Tail: the curves give no finite depth at probability 1, so the grid stops at ``PROBABILITIES[-1]``
  and ``TailCompletion(lower=0, upper=1)`` takes damage to total loss at probability 1. This is an
  assumption of this run; it can add at most half of ``1 - PROBABILITIES[-1]`` of the value to a
  year's average loss.
- Convergence: the first, a middle and the last year again with two other seeds.

Limits, stated on the page too: one depth per cell of about 5.8 km² is applied to a building; the
hazard is CRC Open's SSP5-8.5-labelled river flood, which its publisher says is not an
independently fitted projection; no flood protection. The level of loss is a screening figure;
the paired change is what the run is for.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab.mozambique import forward_trial as ft
from flood_lab.mozambique import page_forward as pf
from lab_common.io import write_json_atomic

OUT = Path("site/mozambique/forward/data/loss.json")
VARIABLE = "crc:rflood"
YEARS = (2025, 2030, 2040, 2050, 2060, 2070, 2080, 2090, 2100)
CHECK_YEARS = (2025, 2050, 2100)  # run again with the other seeds
EXTRA_SEEDS = (1, 2)  # added to the spec's seed
PROBABILITIES = (0.0, 0.5, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998, 0.999)
VALUE = 100_000.0  # [P] insured value of each building, USD
CURRENCY = "USD"
VALUATION_BASIS = "placeholder: equal value per building"
PERIL = "river_flood"
RESPONSE = "damage_fraction"
RETURN_PERIODS = (10, 100)
CURVE_DEPTHS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
# class breaks of the map layer (average yearly loss, percent of insured value), level and change
BREAKS = [5.0, 10.0, 20.0, 40.0]
CHANGE_BREAKS = [2.0, 10.0, 20.0]


def damage_model() -> tuple[Any, Any]:
    from crc_framework import AssetType, BuiltinImpact, FloodRegion, Impact, InundationContext

    return (
        Impact.builtin(BuiltinImpact.INUNDATION),
        InundationContext(region=FloodRegion.AFRICA, asset_type=AssetType.RESIDENTIAL),
    )


def periods_by_year(dataset: Any) -> dict[int, Any]:
    return {p.start: p for p in dataset.metadata.spec.periods}


def readable_cells(
    dataset: Any, rt: Any, cells: dict[str, list[Any]] | None = None
) -> tuple[dict[str, list[Any]], list[str]]:
    """The cells whose curve gives a depth at every probability in every year, and the others."""
    from crc_sdk import Assets

    cells = cells or ft.cell_centres(dataset)
    wanted = {periods_by_year(dataset)[y].id for y in YEARS}
    table = (
        dataset.evaluate(Assets(cells))
        .probabilities(list(PROBABILITIES))
        .read(runtime=rt)
        .table.to_pandas()
    )
    table = table[table["period_id"].isin(wanted)]
    unreadable = set(table.loc[table["value"].isna(), "asset_id"])
    keep = [i for i, c in enumerate(cells["asset_id"]) if c not in unreadable]
    book = {k: [v[i] for i in keep] for k, v in cells.items()}
    book["insured_value"] = [VALUE] * len(keep)
    return book, sorted(unreadable)


def loss_run(
    dataset: Any,
    book: dict[str, list[Any]],
    year: int,
    seed: int | None,
    stream: int,
    components: bool = True,
):
    from crc_framework import AnnualLossSpec, TailCompletion
    from crc_sdk import Assets, LossRun, PolicyColumns

    model, context = damage_model()
    evaluation = (
        dataset.evaluate(Assets(book))
        .select(periods=[periods_by_year(dataset)[year]])
        .probabilities(list(PROBABILITIES))
        .impact(RESPONSE, model, variable=VARIABLE, context=context)
    )
    spec = AnnualLossSpec() if seed is None else AnnualLossSpec(seed=seed)
    return LossRun(
        evaluation,
        damage_response=RESPONSE,
        peril=PERIL,
        policy=PolicyColumns(
            total_insured_value="insured_value",
            currency=CURRENCY,
            valuation_basis=VALUATION_BASIS,
        ),
        spec=spec,
        tail_completion=TailCompletion(lower=0.0, upper=1.0),
        secondary_stream=stream,
        include_components=components,
    )


class WorkLimit(Exception):
    """crc-sdk refused a loss run because its estimated work or memory is over the simulator's
    limit ("exceeds work_limit=...", "exceeds memory_limit=...")."""


def rejected(report: Any) -> dict[str, str]:
    """Assets the loss run refuses, with crc-sdk's reason, from a validation report."""
    return {
        d.support_id: d.message
        for d in report.diagnostics
        if d.code == "loss_damage_curve" and d.support_id
    }


def run_all(
    dataset: Any,
    book: dict[str, list[Any]],
    seed: int | None,
    years: tuple[int, ...],
    rt: Any,
    reduce: Any = None,
    components: bool = True,
):
    """One valid result per year on the same book; assets a run refuses leave the book.

    Returns the results, the book as run and the refused assets with their reason. The loop
    starts again whenever a year refuses an asset, so every year is run on the final book.
    ``reduce(year, result, baseline)`` (``baseline`` is None for the first year) replaces each
    result by what it returns, so that a large book does not keep every year's trials in memory.
    """
    refused: dict[str, str] = {}
    while True:
        results: dict[int, Any] = {}
        baseline = None
        for k, year in enumerate(years):
            run = loss_run(dataset, book, year, seed, 0 if k == 0 else 1, components)
            with run.execute(runtime=rt) as execution:
                check = execution.validate()
                if check.valid:
                    result = execution.read()
                    results[year] = reduce(year, result, baseline) if reduce else result
                    baseline = baseline or result
                    continue
            new = rejected(check)
            if not new:
                errors = [
                    f"{d.code}: {d.message}"
                    for d in check.diagnostics
                    if d.severity.name == "ERROR"
                ]
                if any("work_limit" in e or "memory_limit" in e for e in errors):
                    raise WorkLimit("; ".join(errors))
                raise SystemExit(f"forward_loss: the {year} loss run is not valid: {errors}")
            refused |= new
            keep = [i for i, c in enumerate(book["asset_id"]) if c not in new]
            book = {k2: [v[i] for i in keep] for k2, v in book.items()}
            break
        else:
            return results, book, refused


def damage_curve(rt: Any) -> list[list[float]]:
    """The built-in model's damage fraction at ``CURVE_DEPTHS`` (m), read through crc-sdk."""
    from crc_framework import DepthAboveGround, LengthUnit, Tail
    from crc_sdk import Assets, Dataset, Period, Probability, Variable

    model, context = damage_model()
    ranks = [i / (len(CURVE_DEPTHS) - 1) for i in range(len(CURVE_DEPTHS))]
    variable = Variable("lab:depth-ladder", measurement=DepthAboveGround(unit=LengthUnit.METRE))
    ladder = Dataset.from_quantiles(
        {
            "support_id": ["ladder"] * len(ranks),
            "longitude": [ft.TOWN[0]] * len(ranks),
            "latitude": [ft.TOWN[1]] * len(ranks),
            "probability": ranks,
            "value": list(CURVE_DEPTHS),
        },
        variable=variable,
        period=Period.window(2025, 2025),
        probability=Probability.annual(tail=Tail.UPPER),
    )
    site = Assets({"asset_id": ["ladder"], "longitude": [ft.TOWN[0]], "latitude": [ft.TOWN[1]]})
    table = (
        ladder.evaluate(site)
        .probabilities(ranks)
        .impact(RESPONSE, model, variable=variable, context=context)
        .read(runtime=rt)
        .table.to_pandas()
    )
    rows = table[table["response_id"] == RESPONSE].sort_values("query_value")
    return [[d, round(float(f), 4)] for d, f in zip(CURVE_DEPTHS, rows["value"], strict=True)]


def year_row(year: int, result: Any, baseline: Any | None) -> dict[str, Any]:
    summary = result.summary(levels=[0.99], return_periods=list(RETURN_PERIODS))
    row: dict[str, Any] = {
        "year": year,
        "run_id": result.metadata.run_id,
        "average_annual_loss": round(summary.average_annual_loss, 2),
        "loss_cost_pct": round(100 * summary.loss_cost, 3),
        "standard_deviation": round(summary.standard_deviation, 2),
        "return_period_loss_pct": {
            str(int(e.return_period)): round(100 * e.loss / summary.total_insured_value, 3)
            for e in summary.aep
        },
    }
    if baseline is not None:
        change = result.compare(baseline)
        differences = np.asarray(change.trial_differences, dtype=float)
        total = summary.total_insured_value
        row["change_pct_points"] = round(100 * change.average_annual_loss_change / total, 3)
        row["change_standard_error_pct_points"] = round(
            100 * float(differences.std(ddof=1)) / math_sqrt(len(differences)) / total, 4
        )
        row["share_of_trials_higher"] = round(float((differences > 0).mean()), 4)
    return row


def math_sqrt(n: int) -> float:
    return float(np.sqrt(n))


def cell_layer(dataset: Any, all_cells: list[str], results: dict[int, Any]) -> dict[str, Any]:
    """Average yearly loss per cell as a share of its value: the page's fifth map layer."""
    import h3

    values: dict[str, list[float | None]] = {c: [None] * len(YEARS) for c in all_cells}
    for k, year in enumerate(YEARS):
        for cell, losses in results[year].components.items():
            values[cell][k] = round(100 * float(np.mean(losses)) / VALUE, 2)
    bare = [c.split(":")[-1] for c in all_cells]
    areas = [h3.cell_area(c, unit="km^2") for c in bare]
    return {
        "id": "loss",
        "title": "Average yearly loss",
        "unit": "%",
        "phrase": "of a building's value lost in an average year",
        "legend": "Share of a building's value lost in an average year (%)",
        "change_unit": "points",
        "note": "placeholder building per cell",
        "digits": 1,
        "more": "higher",
        "less": "lower",
        "label": None,
        "resolution": h3.get_resolution(bare[0]),
        "cell_area_km2": round(sum(areas) / len(areas), 1),
        "cell_count": len(all_cells),
        "cells_without_value": sum(1 for v in values.values() if any(x is None for x in v)),
        "periods": [{"label": str(y), "start": y, "end": y} for y in YEARS],
        "stops": list(range(len(YEARS))),
        "breaks": BREAKS,
        "change_breaks": CHANGE_BREAKS,
        "cells": [{"id": c, "ring": pf.ring(c), "values": values[c]} for c in all_cells],
    }


def build() -> dict[str, Any]:
    rt = ft.runtime()
    dataset = pf.open_or_read(VARIABLE, rt)
    all_cells = ft.cell_centres(dataset)["asset_id"]
    book, unreadable = readable_cells(dataset, rt)

    results, book, refused = run_all(dataset, book, None, YEARS, rt)
    baseline = results[YEARS[0]]
    years = [
        year_row(year, results[year], None if k == 0 else baseline) for k, year in enumerate(YEARS)
    ]

    spec = baseline.metadata.spec
    convergence = [
        {"year": y, "seed": spec.seed, "loss_cost_pct": r["loss_cost_pct"]}
        for y, r in zip(YEARS, years, strict=True)
        if y in CHECK_YEARS
    ]
    for extra in EXTRA_SEEDS:
        again, _, _ = run_all(dataset, book, spec.seed + extra, CHECK_YEARS, rt)
        for year in CHECK_YEARS:
            summary = again[year].summary(levels=[0.99], return_periods=list(RETURN_PERIODS))
            convergence.append(
                {
                    "year": year,
                    "seed": spec.seed + extra,
                    "loss_cost_pct": round(100 * summary.loss_cost, 3),
                }
            )
    spread = (
        pd.DataFrame(convergence).groupby("year")["loss_cost_pct"].agg(lambda s: s.max() - s.min())
    )

    evidence = baseline.metadata.perils[PERIL].evidence
    uncertainty = spec.secondary_uncertainty
    layer = cell_layer(dataset, all_cells, results)
    town = next(c for c in layer["cells"] if c["id"] == pf_town_cell(layer["resolution"]))
    return {
        "page": "mozambique-forward-loss",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "generator": "python -m flood_lab.risk.forward_loss",
        "versions": {"crc-sdk": version("crc-sdk"), "crc-framework": version("crc-framework")},
        "scenario": "SSP5-8.5",
        "variable_id": VARIABLE,
        "peril": PERIL,
        "book": {
            "buildings": len(book["asset_id"]),
            "cells_left_out": len(unreadable) + len(refused),
            "cells_unreadable": len(unreadable),
            "cells_refused": len(refused),
            "refused_reasons": sorted({m.split(": ", 1)[-1] for m in refused.values()}),
            "value_each": VALUE,
            "currency": CURRENCY,
            "total_insured_value": baseline.metadata.total_insured_value,
            "placeholder": True,
            "terms": "no deductible, limit equal to the insured value, full share",
        },
        "damage": {
            "model": "crc-framework built-in inundation damage",
            "region": "africa",
            "asset_type": "residential",
            "response_model_sha256": evidence["response_model_sha256"],
            "curve": damage_curve(rt),
        },
        "simulation": {
            "trials": spec.trials,
            "seed": spec.seed,
            "peak_correlation": spec.peak_correlation,
            "decay_length_km": spec.decay_length_km,
            "secondary_uncertainty": f"{uncertainty.kind.value}, cv {uncertainty.cv}",
            "probability_grid": list(PROBABILITIES),
            "tail_completion": {"lower": 0.0, "upper": 1.0},
            "tail_completion_bound_pct": round(100 * (1 - PROBABILITIES[-1]) / 2, 3),
            "rng": baseline.metadata.rng_algorithm,
        },
        "return_periods": list(RETURN_PERIODS),
        "years": years,
        "convergence": {
            "runs": convergence,
            "largest_spread_pct_points": round(float(spread.max()), 3),
        },
        "variable": layer,
        # the tests and the smoke test reproduce these through the page
        "reference": {
            "cell": town["id"],
            "first": town["values"][0],
            "last": town["values"][-1],
            "book_first_pct": years[0]["loss_cost_pct"],
            "book_last_pct": years[-1]["loss_cost_pct"],
        },
    }


def pf_town_cell(resolution: int) -> str:
    import h3

    return "h3:" + h3.latlng_to_cell(ft.TOWN[1], ft.TOWN[0], resolution)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    data = build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(args.out, data)
    print(
        f"forward_loss: {args.out}: {data['book']['buildings']} buildings "
        f"({data['book']['cells_left_out']} cells left out); loss cost "
        + ", ".join(f"{r['year']} {r['loss_cost_pct']}%" for r in data["years"])
        + f"; seeds differ by at most {data['convergence']['largest_spread_pct_points']} points"
    )


if __name__ == "__main__":
    main()
