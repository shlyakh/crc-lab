"""Plant positions moved off a wrong EIA position onto the centre of the plant's outline.

Decision of 2026-12-20 (Yuri): where the EIA position is known to be wrong, the plant is placed at
the centre of its arrays and every statistic around the plant (report circle, report density, radar
cells, regions, loss) is taken there; the EIA position is kept and still shown on the map. "Known to
be wrong" means, for now: USPVDB has no polygon, the OpenStreetMap outline lies more than
``osm_outlines.MAX_OFFSET_KM`` from the EIA position, and the outline lies in the county EIA itself
lists for the plant (``drawn_because == "in the county EIA lists"``). That gives Delilah Solar
Energy (eia-63194) and Parliament Solar (eia-69320). Samson (eia-63211) is left at its EIA position:
EIA's county and city disagree, and the outline is not checked against imagery.

``python -m crc_lab.assets.positions --write`` writes the committed
``reference/position_corrections.json`` from the committed OSM outlines and the EIA plant table in
the cache; the asset build (``assets/build.py``) applies it with :func:`apply`. The centre is the
outline's centroid, or the point of the outline nearest to it when the centroid falls outside (a
U-shaped site).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc

from crc_lab.assets import osm_outlines
from lab_common.texas import write_json_atomic

CORRECTIONS = Path(__file__).parent / "reference" / "position_corrections.json"
RULE = "in the county EIA lists"
DECIDED = (
    "Yuri, 2026-12-20: use the centre of the arrays where the EIA position is known to be wrong"
)


def offset_km(lon: float, lat: float, lon2: float, lat2: float) -> float:
    """Distance in km on a local flat approximation (enough at plant scale)."""
    return math.hypot((lon2 - lon) * 111.32 * math.cos(math.radians(lat)), (lat2 - lat) * 111.32)


def centre(geometry: Any) -> tuple[float, float]:
    """The outline's centroid, or the outline's point nearest to it when the centroid is outside."""
    import shapely.ops

    c = geometry.centroid
    if not geometry.contains(c):
        c = shapely.ops.nearest_points(geometry, c)[0]
    return round(c.x, 5), round(c.y, 5)


def build(
    collection: dict[str, Any], eia_positions: dict[str, tuple[float, float]]
) -> dict[str, Any]:
    """A correction per OSM outline drawn by the county rule, with the EIA position it replaces."""
    from shapely.geometry import shape

    plants = []
    for f in collection["features"]:
        p = f["properties"]
        if p["drawn_because"] != RULE:
            continue
        lon, lat = centre(shape(f["geometry"]))
        eia_lon, eia_lat = eia_positions[p["asset_id"]]
        plants.append(
            {
                "asset_id": p["asset_id"],
                "plant_name": p["plant_name"],
                "eia_lon": eia_lon,
                "eia_lat": eia_lat,
                "lon": lon,
                "lat": lat,
                "moved_km": round(offset_km(eia_lon, eia_lat, lon, lat), 1),
                "eia_county": p["eia_county"],
                "outline_county": p["outline_county"],
                "osm": [{k: e[k] for k in ("type", "id", "version")} for e in p["osm"]],
            }
        )
    return {
        "decided": DECIDED,
        "rule": "USPVDB has no polygon; the OpenStreetMap outline lies more than "
        f"{osm_outlines.MAX_OFFSET_KM:g} km from the EIA position and in the county EIA lists",
        "position": "centroid of the outline, or the outline's point nearest to it when the "
        "centroid is outside",
        "osm_fetched_at": collection["fetched_at"],
        "plants": plants,
    }


def load(path: Path = CORRECTIONS) -> dict[str, dict[str, Any]]:
    """The committed corrections by asset id."""
    return {p["asset_id"]: p for p in json.loads(path.read_text())["plants"]}


def source_text(c: dict[str, Any]) -> str:
    """The ``location_source`` of a corrected plant."""
    return f"OpenStreetMap outline centre (EIA position {c['moved_km']:g} km away, likely wrong)"


def apply(assets: pa.Table, corrections: dict[str, dict[str, Any]]) -> pa.Table:
    """The asset table with corrected positions; ``eia_longitude``/``eia_latitude`` keep EIA's.

    A correction applies only where the position used is EIA's (USPVDB has no polygon); one that
    no longer matches the EIA position it was made from stops the build, so a changed EIA record
    is looked at again.
    """
    ids = assets["asset_id"].to_pylist()
    lon, lat = assets["longitude"].to_pylist(), assets["latitude"].to_pylist()
    eia_lon, eia_lat = assets["eia_longitude"].to_pylist(), assets["eia_latitude"].to_pylist()
    source = assets["location_source"].to_pylist()
    for i, asset_id in enumerate(ids):
        c = corrections.get(asset_id)
        if c is None:
            continue
        if source[i] != "EIA":
            raise SystemExit(
                f"positions: {asset_id} now has a {source[i]} position; drop its correction"
            )
        if offset_km(eia_lon[i], eia_lat[i], c["eia_lon"], c["eia_lat"]) > 0.1:
            raise SystemExit(
                f"positions: the EIA position of {asset_id} changed since its correction; "
                "check it and run python -m crc_lab.assets.positions --write"
            )
        lon[i], lat[i], source[i] = c["lon"], c["lat"], source_text(c)
    missing = set(corrections) - set(ids)
    if missing:
        raise SystemExit(f"positions: corrected plants not in the asset table: {sorted(missing)}")
    for name, values in (("longitude", lon), ("latitude", lat), ("location_source", source)):
        assets = assets.set_column(assets.schema.get_field_index(name), name, pa.array(values))
    return assets


def corrected_mask(assets: pa.Table) -> pa.Array:
    """True for plants placed at their outline's centre."""
    return pc.starts_with(assets["location_source"], "OpenStreetMap outline centre")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite the committed corrections")
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    args = parser.parse_args(argv)
    if args.write:
        from crc_lab.assets import eia

        table = eia.plants(args.cache)
        positions = {
            r["asset_id"]: (r["longitude"], r["latitude"])
            for r in table.select(["asset_id", "longitude", "latitude"]).to_pylist()
        }
        payload = build(json.loads(osm_outlines.REFERENCE.read_text()), positions)
        write_json_atomic(CORRECTIONS, payload, indent=1, separators=(",", ": "))
    for c in load().values():
        print(f"{c['asset_id']} {c['plant_name']}: moved {c['moved_km']} km to the outline centre")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
