"""W4: the citywide table's schema and invariants (citywide plan W4, requirements section 7)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from flood_lab.citywide import table

SECTION_7 = [
    "bin", "bbl", "lat", "lon", "borough", "nta2020",
    "occupancy", "occupancy_source", "occupancy_group", "storeys", "storeys_source",
    "basement", "basement_source", "ffh_m", "ffh_source", "curve_id", "curve_source",
    "floor_area_sqft", "value_usd", "value_source",
    *[f"rain_{s}_{c}" for s in table.SCEN for c in ("class", "ratio_low", "ratio_high", "why")],
    "rain_eal_ratio_low", "rain_eal_ratio_high",
    "rain_eal_ratio_low_atlas14", "rain_eal_ratio_high_atlas14",
    "coast_area", "coast_zone", "coast_save_point", "coast_eal_ratio",
    "coast_ratio_10", "coast_ratio_100", "coast_ratio_500", "coast_ve_flag",
    "measure_fill_avoided_eal_usd", "measure_fill_break_even_usd",
    "measure_dfp3ft_avoided_eal_usd", "measure_dfp3ft_break_even_usd",
    "tier", "detailed_eal_usd", "release",
]  # fmt: skip
NOT_TWINS = {"detailed_eal_usd", "detailed_value_usd"}
BUILT = table.RELEASE / table.TAG / f"{table.NAME}.parquet"


def test_schema_has_every_column_of_section_7() -> None:
    names = [c for c, _ in table.COLUMNS]
    assert len(names) == len(set(names))
    assert not set(SECTION_7) - set(names)
    for c in table.RATIO_COLUMNS:  # a dollar twin for every ratio column
        assert table.usd_name(c) in names
    for prefix in ("occupancy", "storeys", "basement", "ffh", "curve"):
        assert f"{prefix}_source" in names


def test_usd_names() -> None:
    assert table.usd_name("rain_eal_ratio_low_atlas14") == "rain_eal_low_atlas14_usd"
    assert table.usd_name("coast_ratio_100") == "coast_100_usd"
    assert table.usd_name("measure_fill_avoided_eal_ratio_low") == "measure_fill_avoided_eal_usd"
    assert table.usd_name("measure_fill_avoided_eal_ratio_high") == (
        "measure_fill_avoided_eal_high_usd"
    )


@pytest.mark.skipif(not BUILT.exists(), reason="release not built (just flood-nyc-release)")
def test_built_table() -> None:
    t = pd.read_parquet(BUILT)
    assert list(t.columns) == [c for c, _ in table.COLUMNS]
    kinds = dict(table.COLUMNS)
    for c in t.columns:
        k = kinds[c]
        if k == "float":
            assert t[c].dtype == np.float64, c
        elif k == "int":
            assert t[c].dtype == np.int64, c
        elif k == "bool":
            assert t[c].dtype == bool, c
        else:
            assert t[c].map(type).eq(str).all(), c
    assert t["bin"].is_unique
    assert (t["release"] == table.TAG).all()
    no_value = t["value_usd"].isna()
    for c in t.columns:
        if c.endswith("_usd") and c not in NOT_TWINS and c != "value_usd":
            assert t.loc[no_value, c].isna().all(), c
    for c in table.RATIO_COLUMNS:
        usd = t[table.usd_name(c)]
        assert (usd.isna() == (no_value | t[c].isna())).all(), c
    assert set(t["tier"]) <= {"screening", "both"}


# --- value (WR-5) --------------------------------------------------------------------------------


def test_floor_area_single_split_and_empty() -> None:
    from flood_lab.citywide import value

    lots = pd.DataFrame(
        {"bldgarea": [2000.0, 9000.0, 0.0, 5000.0], "numbldgs": [2.0, 2.0, 1.0, 3.0]},
        index=pd.Index(["1", "2", "3", "4"], name="bbl"),
    )
    per_lot = pd.Series({"1": 1, "2": 2, "3": 1, "4": 2})
    shares = pd.Series({"b2a": 2 / 3, "b2b": 1 / 3})
    bins = pd.Series(["b1", "b2a", "b2b", "b3", "b4", "b5"])
    bbls = pd.Series(["1", "2", "2", "3", "4", "9"])
    area, split, why = value.floor_area(bins, bbls, lots, per_lot, shares)
    assert area[0] == 2000.0 and not split[0]  # one building of the city table: the lot's area
    assert area[1] == pytest.approx(6000.0) and area[2] == pytest.approx(3000.0) and split[1]
    assert np.isnan(area[3]) and why[3] == "PLUTO floor area missing or 0"
    assert np.isnan(area[4]) and why[4].startswith("lot shared")
    assert np.isnan(area[5]) and why[5] == "lot not in PLUTO"


def test_value_is_hazus_cost_times_area_in_2026_dollars() -> None:
    from flood_lab.assets import exposures
    from flood_lab.citywide import value

    v, why = value.values(
        pd.Series(["COM1", "RES1", "", "RES1"]),
        pd.Series([2.0, 2.0, 1.0, np.nan]),
        pd.Series(["N", "Y", "Y", "Y"]),
        np.array([1000.0, 1500.0, 1000.0, 1000.0]),
    )
    assert v[0] == pytest.approx(exposures.to_2026(133.61 * 1000.0, exposures.HAZUS_QUARTER))
    assert v[1] == pytest.approx(exposures.to_2026(140.98 * 1500.0, exposures.HAZUS_QUARTER))
    assert np.isnan(v[2]) and why[2] == "occupancy not known"
    assert np.isnan(v[3]) and why[3] == "storeys not known"
    assert value.borough(pd.Series(["3000010001", "5", ""])).tolist() == [
        "Brooklyn",
        "Staten Island",
        "",
    ]


def test_skill_columns_file_is_current() -> None:
    path = table.SKILL_COLUMNS / "columns.md"
    assert path.read_text(encoding="utf-8") == table.columns_markdown()
