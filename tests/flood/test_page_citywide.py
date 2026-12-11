"""Neighbourhood figures of the citywide map page (flood_lab.page_citywide), constructed table."""

from __future__ import annotations

import math

import pandas as pd

from flood_lab import page_citywide


def _table() -> pd.DataFrame:
    nan = float("nan")
    rows = [
        # nta, value, cls_mod, cls_ext, rain low, high, a14 low, high, coast, fill avoided, fill b-e
        ("A", 100_000, 1, 2, 100.0, 300.0, 60.0, 200.0, 1, 50.0, 600.0),
        ("A", 200_000, 0, 1, 0.0, 0.0, 0.0, 0.0, 2, 0.0, 0.0),
        ("A", nan, 2, 2, nan, nan, nan, nan, 0, nan, nan),
        ("B", 50_000, 0, 0, 10.0, 20.0, 5.0, 10.0, 0, 5.0, 60.0),
        ("", 80_000, 1, 1, 999.0, 999.0, 999.0, 999.0, 1, 1.0, 12.0),
    ]
    cols = [
        "nta2020",
        "value_usd",
        "rain_moderate_current_class",
        "rain_extreme_2080_class",
        "rain_eal_low_usd",
        "rain_eal_high_usd",
        "rain_eal_low_atlas14_usd",
        "rain_eal_high_atlas14_usd",
        "coast_area",
        "measure_fill_avoided_eal_usd",
        "measure_fill_break_even_usd",
    ]
    return pd.DataFrame(rows, columns=cols)


def test_sums_counts_and_shares():
    f = page_citywide.neighbourhoods(_table())
    assert set(f.index) == {"A", "B"}, "a building without a neighbourhood is left out"
    a = f.loc["A"]
    assert a["buildings"] == 3
    assert a["rain_low"] == 100.0 and a["rain_high"] == 300.0 and a["rain_high_a14"] == 200.0
    assert a["value"] == 300_000, "value counts only rows with a rain figure"
    assert math.isclose(a["share_high"], 300.0 / 300_000 * 1000)
    assert a["wet_moderate"] == 2 and a["wet_extreme"] == 3
    assert a["fema1"] == 1 and a["fema02"] == 1


def test_fill_median_needs_enough_homes():
    f = page_citywide.neighbourhoods(_table())
    assert f.loc["A", "fill_n"] == 1, "only homes where fill avoids rain loss"
    assert math.isnan(f.loc["A", "fill_median"]), (
        f"no median below {page_citywide.FILL_MIN_HOMES} homes"
    )
    many = pd.concat([_table().iloc[[0]]] * page_citywide.FILL_MIN_HOMES, ignore_index=True)
    g = page_citywide.neighbourhoods(many)
    assert g.loc["A", "fill_median"] == 600.0
