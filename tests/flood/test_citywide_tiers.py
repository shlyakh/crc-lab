"""W6: the Brooklyn detailed tier joined by BIN (citywide plan W6)."""

from __future__ import annotations

import pandas as pd
import pytest

from flood_lab.citywide import engine, tiers


def _detailed(rows: list[tuple[str, float | None, str]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "LocNumber": [f"B-{b}" for b, _, _ in rows],
            "bin": [b for b, _, _ in rows],
            "eal_event_table": [e for _, e, _ in rows],
            "failure": [f for _, _, f in rows],
            "value_mid_usd_2026": [1e6] * len(rows),
            "minor_structure": [False] * len(rows),
        }
    )


def test_every_study_building_joins_once_or_has_a_reason() -> None:
    bins = pd.Series(["1", "2", "3", "5"])
    detailed = _detailed(
        [("1", 10.0, ""), ("2", None, "no structure curve"), ("4", 3.0, ""), ("5", 1.0, ""),
         ("5", 2.0, "")]
    )  # fmt: skip
    out, unmatched = tiers.join(bins, detailed, city_bins={"1", "2", "3"})
    assert out["detailed_eal_usd"].iloc[0] == 10.0 and out["tier"].iloc[0] == "both"
    assert out["tier"].iloc[1] == "screening"
    assert out["detailed_why"].iloc[1] == "no structure curve"
    assert out["tier"].iloc[2] == "screening" and not out["detailed_joined"].iloc[2]
    assert out["tier"].iloc[3] == "screening"  # duplicated in F6: never given two values
    assert dict(zip(unmatched["bin"], unmatched["reason"], strict=True)) == {
        "4": tiers.NOT_IN_CITY,
        "5": tiers.DUPLICATE,
    }


@pytest.mark.skipif(not tiers.F6.exists() or not (engine.MINE / "b").exists(), reason="no data")
def test_f6_join_is_clean_and_keeps_screening_columns() -> None:
    recs = engine.read_records()
    storm = engine.rain_per_storm(recs)
    detailed = tiers.read_detailed()
    out, unmatched = tiers.join(recs["bin"], detailed)
    joined = out["detailed_joined"]
    # every study building: joined to exactly one row, or listed with a reason
    assert joined.sum() + len(unmatched) == len(detailed)
    assert recs.loc[joined, "bin"].is_unique
    assert (unmatched["reason"] != "").all()
    # a joined building's screening columns are those of the engine, unchanged
    again = engine.rain_per_storm(recs[joined])
    pd.testing.assert_frame_equal(again, storm[joined])
    assert set(out["tier"]) == {"screening", "both"}
    # D-19: the plan's 5% limit, counted without minor structures; both shares are stated
    got = tiers.summary(detailed, unmatched)
    assert got["unjoined"] == len(unmatched)
    assert got["unjoined_share_excluding_minor"] <= tiers.LIMIT
    assert got["unjoined_share"] >= got["unjoined_share_excluding_minor"]
    assert sum(got["reasons"].values()) == got["unjoined"]
