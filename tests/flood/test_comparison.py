"""The Demo 1 comparison table: the page's JSON matches the note, and the note is tagged."""

from __future__ import annotations

import re

import pytest

from flood_lab import comparison

DOCUMENT = comparison.DOCUMENT.read_text(encoding="utf-8")


def test_json_is_current() -> None:
    assert comparison.OUTPUT.read_text(encoding="utf-8") == comparison.render(DOCUMENT), (
        "site/flood/data/comparison.json is stale: run `uv run python -m flood_lab.comparison`"
    )


def test_summary_shape() -> None:
    summary = comparison.build(DOCUMENT)
    assert len(summary["columns"]) <= comparison.MAX_COLUMNS
    frameworks = [row["framework"] for row in summary["rows"]]
    assert frameworks[0].startswith("CRC")
    assert len(frameworks) == len(set(frameworks))


def test_every_matrix_cell_is_tagged_and_counted_as_stated() -> None:
    tables = comparison.detail_tables(DOCUMENT)
    assert len(tables) == 4
    assert sum(len(header) - 1 for header, _ in tables) == 10
    counts = comparison.tag_counts(DOCUMENT)
    stated = re.search(
        r"(\d+) tested here, (\d+) read\s+at the source, (\d+) not checked, (\d+) reported",
        DOCUMENT,
    )
    assert stated is not None
    assert [int(n) for n in stated.groups()] == [
        counts["tested here"],
        counts["read at the source"],
        counts["not checked"],
        counts["reported by the Deep Research report, not checked"],
    ]
    assert sum(counts.values()) == 14 * 10


def test_every_reference_is_defined() -> None:
    missing = comparison.references_used(DOCUMENT) - comparison.references_defined(DOCUMENT)
    assert not missing, f"references used but not defined: {sorted(missing)}"


def test_a_cell_without_a_tag_is_refused() -> None:
    with pytest.raises(ValueError, match="without a tag"):
        comparison.parse_cell("Some text")
    with pytest.raises(ValueError, match="do not fit"):
        comparison.parse_cell("Some text [read]")
    with pytest.raises(ValueError, match="do not fit"):
        comparison.parse_cell("Some text [deep research, not checked CL1]")
    assert comparison.parse_cell("Text [read CL1, CL2]") == {
        "text": "Text",
        "tag": "read at the source",
        "refs": ["CL1", "CL2"],
    }
