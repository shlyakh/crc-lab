"""Decision D10: the per-building override file of the coastal building stages (synthetic rows)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from flood_lab.coastal import building_overrides as bo

HEADER = ",".join(bo.COLUMNS)
GOOD = "B-1,ffh_m,2.5,m,Flood zone filing,City agency,2026-01-01,https://example.org/f,2026-12-01,tester,synthetic"


def buildings() -> pd.DataFrame:
    return pd.DataFrame({"LocNumber": ["B-1", "B-2"], "ffh_m": [0.34, 0.5], "storeys": [21.0, 3.0]})


def write(tmp_path: Path, *rows: str) -> Path:
    p = tmp_path / "overrides.csv"
    p.write_text("\n".join([HEADER, *rows]) + "\n")
    return p


def test_the_committed_file_has_no_rows_and_changes_nothing():
    frame = bo.read()
    assert len(frame) == 0
    out, applied = bo.load(buildings())
    assert applied == [] and out.equals(buildings())
    assert bo.summary(applied)["sentence"] == "0 overrides applied"


def test_an_override_is_applied_and_recorded(tmp_path):
    p = write(tmp_path, GOOD, GOOD.replace("ffh_m,2.5,m", "storeys,17,storeys"))
    b = buildings()
    out, applied = bo.load(b, p)
    assert out.loc[0, "ffh_m"] == 2.5 and out.loc[0, "storeys"] == 17.0
    assert b.loc[0, "ffh_m"] == 0.34  # the input is not touched
    assert applied[0]["old_value"] == 0.34 and applied[0]["new_value"] == 2.5
    assert "Flood zone filing" in applied[0]["source"] and applied[0]["url"].startswith("https")
    assert bo.summary(applied, p)["sentence"] == "2 overrides applied"
    assert "ffh_m 0.34 -> 2.5 m" in bo.per_building(applied)["B-1"]


@pytest.mark.parametrize("column", ["source_title", "source_publisher", "source_date", "url"])
def test_an_override_without_its_source_is_refused(tmp_path, column):
    cells = GOOD.split(",")
    cells[bo.COLUMNS.index(column)] = ""
    with pytest.raises(bo.OverrideError, match="source"):
        bo.read(write(tmp_path, ",".join(cells)))


def test_an_unknown_building_or_field_or_unit_is_refused(tmp_path):
    with pytest.raises(bo.OverrideError, match="unknown building"):
        bo.load(buildings(), write(tmp_path, GOOD.replace("B-1", "B-9")))
    with pytest.raises(bo.OverrideError, match="unknown field"):
        bo.read(write(tmp_path, GOOD.replace("ffh_m,2.5,m", "value,2.5,m")))
    with pytest.raises(bo.OverrideError, match="unit"):
        bo.read(write(tmp_path, GOOD.replace("2.5,m", "2.5,ft")))
    with pytest.raises(bo.OverrideError, match="twice"):
        bo.read(write(tmp_path, GOOD, GOOD))
    with pytest.raises(bo.OverrideError, match="range"):
        bo.read(write(tmp_path, GOOD.replace("ffh_m,2.5,m", "storeys,0,storeys")))
