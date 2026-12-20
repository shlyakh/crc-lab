"""Forward trial, step B1 (risk.forward_loss): helpers and the committed record, offline."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from flood_lab import check_site
from flood_lab.risk import forward_loss as fl

DATA = Path(__file__).parents[2] / fl.OUT


def test_rejected_reads_only_damage_curve_refusals() -> None:
    report = SimpleNamespace(
        diagnostics=[
            SimpleNamespace(code="scientific_exclusion", support_id=None, message="rows"),
            SimpleNamespace(code="loss_incomplete_portfolio", support_id=None, message="1 of 2"),
            SimpleNamespace(code="loss_damage_curve", support_id="h3:a", message="Asset: why"),
        ]
    )
    assert fl.rejected(report) == {"h3:a": "Asset: why"}


def test_years_start_at_the_baseline_and_checks_are_among_them() -> None:
    assert fl.YEARS[0] == fl.CHECK_YEARS[0] and set(fl.CHECK_YEARS) <= set(fl.YEARS)
    assert list(fl.PROBABILITIES) == sorted(fl.PROBABILITIES) and fl.PROBABILITIES[-1] < 1


@pytest.fixture(scope="module")
def data() -> dict:
    return json.loads(DATA.read_text())


def test_committed_book_adds_up(data: dict) -> None:
    book = data["book"]
    assert book["placeholder"] is True
    assert book["total_insured_value"] == book["buildings"] * book["value_each"]
    assert book["cells_left_out"] == book["cells_unreadable"] + book["cells_refused"]
    assert book["buildings"] + book["cells_left_out"] == data["variable"]["cell_count"]


def test_committed_years_are_paired_with_the_first(data: dict) -> None:
    years = data["years"]
    assert [y["year"] for y in years] == list(fl.YEARS)
    first = years[0]
    assert "change_pct_points" not in first
    total = data["book"]["total_insured_value"]
    for y in years:
        assert y["loss_cost_pct"] == pytest.approx(100 * y["average_annual_loss"] / total, abs=2e-3)
    for y in years[1:]:
        # the paired change is the difference of the two averages (same trials)
        assert y["change_pct_points"] == pytest.approx(
            y["loss_cost_pct"] - first["loss_cost_pct"], abs=2e-3
        )
        assert y["change_standard_error_pct_points"] >= 0


def test_committed_cell_layer_averages_to_the_book(data: dict) -> None:
    for k, y in enumerate(data["years"]):
        values = [c["values"][k] for c in data["variable"]["cells"] if c["values"][k] is not None]
        assert len(values) == data["book"]["buildings"]
        assert sum(values) / len(values) == pytest.approx(y["loss_cost_pct"], abs=0.02)


def test_committed_damage_curve_rises_to_total_loss(data: dict) -> None:
    fractions = [f for _, f in data["damage"]["curve"]]
    assert fractions[0] == 0 and fractions == sorted(fractions) and fractions[-1] == 1


def test_committed_convergence_has_three_seeds_per_checked_year(data: dict) -> None:
    runs = data["convergence"]["runs"]
    for year in fl.CHECK_YEARS:
        assert len({r["seed"] for r in runs if r["year"] == year}) == 1 + len(fl.EXTRA_SEEDS)
    assert data["convergence"]["largest_spread_pct_points"] < 1


def test_page_files_pass_the_site_check() -> None:
    assert check_site.forward_faults() == []
