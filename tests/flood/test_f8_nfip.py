"""F8 (FT5): NFIP claims loader, block group placement and the DELUGE claim-date rule, offline."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from flood_lab import paths
from flood_lab.sources import nfip


def _days(first: str, n: int) -> list[str]:
    d0 = date.fromisoformat(first)
    return [(d0 + timedelta(days=k)).isoformat() for k in range(n)]


def _rain(values: dict[str, float], first: str = "2021-08-20", n: int = 30) -> pd.DataFrame:
    """One block group 'bg', zero rain except on the given days."""
    days = _days(first, n)
    return pd.DataFrame({"bg": [values.get(d, 0.0) for d in days]}, index=days)


def _one(day: str, rain: pd.DataFrame) -> dict:
    claims = pd.DataFrame({"id": [1], "dateOfLoss": [day], "censusGeoid": ["bg"]})
    return nfip.date_rule(claims, rain).iloc[0].to_dict()


def test_kept_just_above_threshold() -> None:
    r = _one("2021-09-01", _rain({"2021-09-01": 10.01}))
    assert (r["outcome"], r["corrected_day"], r["shift_days"]) == ("kept", "2021-09-01", 0)
    assert r["rain_mm"] == pytest.approx(10.01)


def test_exactly_ten_is_not_kept_since_the_rule_says_exceeds() -> None:
    r = _one("2021-09-01", _rain({"2021-09-01": 10.0}))
    assert r["outcome"] == "dropped"
    r = _one("2021-09-01", _rain({"2021-09-01": 10.0, "2021-09-03": 10.0}))
    assert r["outcome"] == "dropped"


def test_moved_minus_three_and_plus_three() -> None:
    r = _one("2021-09-04", _rain({"2021-09-01": 30.0}))
    assert (r["outcome"], r["corrected_day"], r["shift_days"]) == ("moved", "2021-09-01", -3)
    r = _one("2021-09-01", _rain({"2021-09-04": 12.0, "2021-09-02": 5.0}))
    assert (r["outcome"], r["corrected_day"], r["shift_days"]) == ("moved", "2021-09-04", 3)
    assert r["rain_mm"] == pytest.approx(12.0)


def test_rain_four_days_away_is_outside_the_window() -> None:
    r = _one("2021-09-05", _rain({"2021-09-01": 50.0}))
    assert r["outcome"] == "dropped"
    assert pd.isna(r["corrected_day"])


def test_the_largest_day_wins_even_when_farther() -> None:
    r = _one("2021-09-05", _rain({"2021-09-04": 11.0, "2021-09-08": 40.0}))
    assert (r["corrected_day"], r["shift_days"]) == ("2021-09-08", 3)


def test_tie_takes_the_nearest_then_the_earlier_day() -> None:
    r = _one("2021-09-05", _rain({"2021-09-02": 20.0, "2021-09-07": 20.0}))
    assert r["shift_days"] == 2  # +2 is nearer than -3
    r = _one("2021-09-05", _rain({"2021-09-03": 20.0, "2021-09-07": 20.0}))
    assert (r["corrected_day"], r["shift_days"]) == ("2021-09-03", -2)


def test_not_judged_at_the_record_edge() -> None:
    rain = _rain({}, first="2025-12-01", n=30)  # ends 2025-12-30
    r = _one("2025-12-29", rain)  # d+2 and d+3 are outside the record
    assert r["outcome"] == "not judged"
    assert pd.isna(r["corrected_day"])
    r = _one("2025-12-31", rain)  # the day itself is outside
    assert r["outcome"] == "not judged"
    # a wet day inside the record is kept even if the window reaches past the edge
    r = _one("2025-12-29", _rain({"2025-12-29": 15.0}, first="2025-12-01", n=30))
    assert r["outcome"] == "kept"


def test_not_judged_when_rain_is_missing_or_the_claim_has_no_block_group() -> None:
    rain = _rain({"2021-09-02": 30.0})
    rain.loc["2021-08-30", "bg"] = float("nan")
    assert _one("2021-09-01", rain)["outcome"] == "not judged"
    claims = pd.DataFrame(
        {"id": [1, 2], "dateOfLoss": ["2021-09-01"] * 2, "censusGeoid": [None, "x"]}
    )
    out = nfip.date_rule(claims, _rain({"2021-09-01": 30.0}))
    assert list(out["outcome"]) == ["not judged", "not judged"]
    assert list(out["reason"]) == ["no censusGeoid", "no rain series for the block group"]


def test_complete_days_drop_a_day_with_missing_hours() -> None:
    # hours ending 2025-12-30 01:00 UTC .. 2025-12-31 23:00 UTC: 2025-12-30 New York is complete
    # (needs end stamps 05:00 .. 05:00 next day); 2025-12-31 is not
    stamps = pd.date_range("2025-12-30 01:00", "2025-12-31 23:00", freq="h")
    assert nfip.complete_days(stamps) == {"2025-12-30"}


def _page(rows: list[dict]) -> bytes:
    return json.dumps({"metadata": {"count": len(rows), "top": 1000}, "NfipClaims": rows}).encode()


def _row(i: int, day: str, geoid: str | None = "360470515001") -> dict:
    return {
        "id": i,
        "dateOfLoss": f"{day}T00:00:00.000Z",
        "censusGeoid": geoid,
        "causeOfDamage": "4",
        "state": "NY",
        "countyCode": "36047",
        "ratedFloodZone": "X",
        "netBuildingPaymentAmount": 100.5,
        "netContentsPaymentAmount": None,
        "buildingDamageAmount": 2000,
        "latitude": 40.7,
        "longitude": -74.0,
        "asOfDate": "2026-11-16T00:00:00.000Z",
        "otherField": 1,
    }


def _cache(tmp_path: Path, rows: list[dict], name: str = "t") -> None:
    import hashlib

    folder = tmp_path / nfip.FOLDER / name
    folder.mkdir(parents=True)
    data = _page(rows)
    (folder / "page_1.json").write_bytes(data)
    query = {
        "pages": [{"file": "page_1.json", "sha256": hashlib.sha256(data).hexdigest()}],
        "metadata_count": len(rows),
    }
    (folder / "query.json").write_text(json.dumps(query))


def test_read_a_tiny_page(tmp_path: Path) -> None:
    _cache(tmp_path, [_row(1, "2021-09-01"), _row(2, "2023-09-29", None)])
    frame = nfip.read(tmp_path, "t")
    assert list(frame["dateOfLoss"]) == ["2021-09-01", "2023-09-29"]
    assert frame.loc[0, "censusGeoid"] == "360470515001"
    assert pd.isna(frame.loc[1, "censusGeoid"])
    assert frame.loc[0, "netBuildingPaymentAmount"] == pytest.approx(100.5)
    assert pd.isna(frame.loc[0, "netContentsPaymentAmount"])
    assert "otherField" not in frame.columns
    for col in ("id", "causeOfDamage", "countyCode", "ratedFloodZone", "buildingDamageAmount"):
        assert col in frame.columns


def test_read_refuses_a_time_that_is_not_midnight(tmp_path: Path) -> None:
    row = _row(1, "2021-09-01")
    row["dateOfLoss"] = "2021-09-01T04:00:00.000Z"
    _cache(tmp_path, [row])
    with pytest.raises(ValueError, match="not at"):
        nfip.read(tmp_path, "t")


def test_read_refuses_a_changed_page(tmp_path: Path) -> None:
    _cache(tmp_path, [_row(1, "2021-09-01")])
    (tmp_path / nfip.FOLDER / "t" / "page_1.json").write_bytes(_page([_row(9, "2021-09-02")]))
    with pytest.raises(ValueError, match="checksum"):
        nfip.read(tmp_path, "t")


def test_placement_by_representative_point() -> None:
    import geopandas as gpd
    from shapely.geometry import Polygon, box

    area = box(-74.00, 40.70, -73.98, 40.72)
    groups = gpd.GeoDataFrame(
        {
            "GEOID": ["inside", "mostly_out", "outside", "u_shape"],
            "geometry": [
                box(-73.995, 40.705, -73.985, 40.715),  # wholly inside
                box(-73.985, 40.705, -73.950, 40.715),  # touches in a strip only
                box(-73.95, 40.75, -73.94, 40.76),  # far away
                # a U whose arms reach into the area but whose body is outside
                Polygon(
                    [
                        (-73.999, 40.690),
                        (-73.981, 40.690),
                        (-73.981, 40.705),
                        (-73.985, 40.705),
                        (-73.985, 40.695),
                        (-73.995, 40.695),
                        (-73.995, 40.705),
                        (-73.999, 40.705),
                    ]
                ),
            ],
        },
        crs="EPSG:4326",
    )
    t = nfip.block_group_table(groups, area).set_index("geoid")
    assert t.loc["inside", "rep_inside"]
    assert t.loc["inside", "share_inside"] == pytest.approx(1.0)
    assert not t.loc["mostly_out", "rep_inside"]
    assert t.loc["mostly_out", "intersects"]
    assert 0 < t.loc["mostly_out", "share_inside"] < 0.5
    assert not t.loc["outside", "intersects"]
    assert t.loc["outside", "overlap_m2"] == 0
    assert not t.loc["u_shape", "rep_inside"]
    assert t.loc["u_shape", "intersects"]
    # the representative point lies in its own polygon, in lon/lat
    from shapely.geometry import Point

    for g, row in t.iterrows():
        poly = groups.set_index("GEOID").geometry[g]
        assert poly.contains(Point(row["rep_lon"], row["rep_lat"]))


def test_vintages_are_looked_up_2020_first() -> None:
    old = pd.DataFrame({"geoid": ["a", "b"], "vintage": "2010", "rep_inside": [True, False]})
    new = pd.DataFrame({"geoid": ["b", "c"], "vintage": "2020", "rep_inside": [False, True]})
    both = nfip.combine_vintages({"2010": old, "2020": new}).set_index("geoid")
    assert both["vintage"].to_dict() == {"b": "2020", "c": "2020", "a": "2010"}
    match = nfip.vintage_match(pd.Series(["a", "b", "c", None]), {"2010": {"a", "b"}})
    assert match["vintages"]["2010"] == {"matched": 2, "unmatched": ["c"]}
    assert match["matches_all"] == []


def test_shares_arithmetic() -> None:
    result = pd.DataFrame(
        {
            "outcome": ["kept"] * 6 + ["moved", "moved", "dropped", "not judged"],
            "shift_days": pd.array([0] * 6 + [-3, 1, None, None], dtype="Int64"),
        }
    )
    s = nfip.shares(result)
    assert s["claims"] == 10
    assert s["judged"] == 9
    assert s["counts"] == {"kept": 6, "moved": 2, "dropped": 1, "not judged": 1}
    assert s["shares_of_judged"]["kept"] == pytest.approx(6 / 9)
    assert s["shares_of_judged"]["moved"] == pytest.approx(2 / 9)
    assert s["shift_counts"] == {"-3": 1, "-2": 0, "-1": 0, "0": 6, "1": 1, "2": 0, "3": 0}
    assert sum(s["shift_counts"].values()) == 8
    assert s["paper_percent"] == {"kept": 81.1, "moved": 12.9, "dropped": 6.0}


def test_claims_per_day(tmp_path: Path) -> None:
    frame = pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "causeOfDamage": ["4", "0", "4", "4", "4"],
            "corrected_day": ["2021-09-01", "2021-09-01", "2023-09-29", None, "2021-09-01"],
            "outcome": ["moved", "kept", "kept", "dropped", "kept"],
            "in_study_area": [True, True, True, True, False],
        }
    )
    (tmp_path / nfip.FOLDER).mkdir(parents=True)
    frame.to_csv(tmp_path / nfip.FOLDER / nfip.CLAIMS_CSV, index=False)
    out = nfip.claims_per_day(tmp_path)
    assert out.to_dict("index") == {
        "2021-09-01": {"all_causes": 2, "cause_4": 1},
        "2023-09-29": {"all_causes": 1, "cause_4": 1},
    }


SUMMARY = paths.CACHE / nfip.FOLDER / nfip.SUMMARY


@pytest.mark.skipif(not SUMMARY.exists(), reason="no cached NFIP summary")
def test_cached_summary_shares_sum_to_one() -> None:
    summary = json.loads(SUMMARY.read_text())
    for part in ("kings", "study_area_rep_point", "study_area_intersects"):
        for cause in ("all_causes", "cause_4"):
            rule = summary[part][cause]["rule"]
            if not rule["judged"]:
                continue
            assert sum(rule["shares_of_judged"].values()) == pytest.approx(1.0)
            assert sum(rule["counts"].values()) == rule["claims"]
            moved = sum(v for k, v in rule["shift_counts"].items() if k != "0")
            assert moved == rule["counts"]["moved"]
    assert summary["query"]["metadata_count"] == summary["query"]["rows_received"]
