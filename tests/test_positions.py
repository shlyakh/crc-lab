"""Plants moved off a wrong EIA position onto the outline's centre (decision of 2026-12-20)."""

from __future__ import annotations

import json

import pyarrow as pa
import pytest

from crc_lab.assets import osm_outlines, positions


def _table(source: str = "EIA", eia: tuple[float, float] = (-95.163557, 33.284418)) -> pa.Table:
    return pa.table(
        {
            "asset_id": ["eia-63194", "eia-1"],
            "longitude": [eia[0], -97.0],
            "latitude": [eia[1], 31.0],
            "eia_longitude": [eia[0], -97.0],
            "eia_latitude": [eia[1], 31.0],
            "location_source": [source, "USPVDB (imagery-verified)"],
        }
    )


def _one() -> dict[str, dict]:
    return {"eia-63194": positions.load()["eia-63194"]}


def test_apply_moves_only_the_corrected_plant_and_keeps_the_eia_position() -> None:
    c = positions.load()["eia-63194"]
    out = positions.apply(_table(), _one()).to_pylist()
    assert (out[0]["longitude"], out[0]["latitude"]) == (c["lon"], c["lat"])
    assert (out[0]["eia_longitude"], out[0]["eia_latitude"]) == (c["eia_lon"], c["eia_lat"])
    assert out[0]["location_source"].startswith("OpenStreetMap outline centre")
    assert out[1]["longitude"] == -97.0 and out[1]["location_source"].startswith("USPVDB")
    assert positions.corrected_mask(positions.apply(_table(), _one())).to_pylist() == [True, False]


def test_apply_stops_when_the_eia_record_changed_or_uspvdb_has_the_plant() -> None:
    with pytest.raises(SystemExit, match="EIA position .* changed"):
        positions.apply(_table(eia=(-95.0, 33.0)), _one())
    with pytest.raises(SystemExit, match="USPVDB"):
        positions.apply(_table(source="USPVDB (imagery-verified)"), _one())
    with pytest.raises(SystemExit, match="not in the asset table"):
        positions.apply(_table().slice(1), _one())


def test_corrections_are_the_outlines_drawn_by_the_county_rule() -> None:
    from shapely.geometry import Point, shape

    collection = json.loads(osm_outlines.REFERENCE.read_text())
    by_county = {
        f["properties"]["asset_id"]: f
        for f in collection["features"]
        if f["properties"]["drawn_because"] == positions.RULE
    }
    corrections = positions.load()
    assert set(corrections) == set(by_county) == {"eia-63194", "eia-69320"}  # Delilah, Parliament
    for asset_id, c in corrections.items():
        outline = shape(by_county[asset_id]["geometry"])
        assert outline.buffer(1e-4).contains(Point(c["lon"], c["lat"])), asset_id  # on the arrays
        assert c["moved_km"] > osm_outlines.MAX_OFFSET_KM and c["eia_county"] == c["outline_county"]


def test_outline_offsets_are_measured_from_the_eia_position() -> None:
    c = positions.load()["eia-69320"]
    moved = {"id": "eia-69320", "lon": c["lon"], "lat": c["lat"], "county": "Waller"}
    assert osm_outlines.eia_record(moved)["lon"] == c["eia_lon"]
    other = {"id": "eia-1", "lon": -97.0, "lat": 31.0}
    assert osm_outlines.eia_record(other) == other


def test_detail_carries_the_eia_position_of_a_moved_plant() -> None:
    from crc_lab import risk_layer

    c = positions.load()["eia-63194"]
    row = {
        "location_source": positions.source_text(c),
        "eia_longitude": c["eia_lon"],
        "eia_latitude": c["eia_lat"],
        "longitude": c["lon"],
        "latitude": c["lat"],
    }
    moved = risk_layer.eia_position(row)
    assert moved == {
        "lon": round(c["eia_lon"], 5),
        "lat": round(c["eia_lat"], 5),
        "km": c["moved_km"],
    }
    assert risk_layer.eia_position(row | {"location_source": "EIA"}) is None
