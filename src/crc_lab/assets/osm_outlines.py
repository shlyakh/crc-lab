"""OpenStreetMap outlines of Texas solar plants that USPVDB has no polygon for (display only).

``python -m crc_lab.assets.osm_outlines --fetch`` queries the Overpass API once for Texas
``power=plant`` + ``plant:source=solar`` ways and relations tagged ``ref:US:EIA``, keeps the
plants of the Risk tab (``site/data/assets/plants.json``) that have no USPVDB polygon, and writes
the committed reference file ``reference/osm_solar_outlines.geojson`` (one feature per plant) and
its data card ``reference/osm_solar_outlines.card.json``. ``--recheck`` applies the drawing rule
again to the committed file without fetching (it needs the census tracts in ``data/cache/census``).
Without either it only prints what the committed file holds. The build (``risk_layer.py``) reads
the committed file offline and never fetches.

An outline is drawn when it lies within ``MAX_OFFSET_KM`` of the plant's EIA position, or, farther
off, when it lies in the county EIA itself lists for the plant: then the EIA coordinates are the
suspect ones (2026-12-20: Delilah, Samson and Parliament, 20-24 km off).

The outlines are for the map only: the plant's area for the loss stays the estimate from capacity,
and no loss, area, exposure or value figure uses them. Data © OpenStreetMap contributors, ODbL 1.0.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from lab_common.texas import write_json_atomic

REFERENCE = Path(__file__).parent / "reference" / "osm_solar_outlines.geojson"
CARD = Path(__file__).parent / "reference" / "osm_solar_outlines.card.json"
PLANTS = Path("site/data/assets/plants.json")
# An outline farther than this from the plant's EIA position is drawn only when it lies in the
# county EIA lists for the plant (then the EIA coordinates, not the outline, are the likely error);
# otherwise it is kept in the file but not drawn, since which position is right is unchecked.
MAX_OFFSET_KM = 5.0
TRACTS = Path("data/cache/census/cb_2020_48_tract_500k.zip")
URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "crc-lab/1.0"
LICENCE = "ODbL 1.0 (Open Database License), https://opendatacommons.org/licenses/odbl/1-0/"
ATTRIBUTION = "© OpenStreetMap contributors"
QUERY = """[out:json][timeout:180];
area["ISO3166-2"="US-TX"]["admin_level"="4"]->.tx;
(way["power"="plant"]["plant:source"="solar"]["ref:US:EIA"](area.tx);
 relation["power"="plant"]["plant:source"="solar"]["ref:US:EIA"](area.tx););
out meta geom;"""


def overpass(query: str = QUERY, tries: int = 6) -> dict[str, Any]:
    """The Overpass answer as JSON; retries with a doubling wait while the server is busy."""
    body = urlencode({"data": query}).encode()
    wait = 15.0
    for attempt in range(tries):
        try:
            request = Request(URL, data=body, headers={"User-Agent": USER_AGENT})
            with urlopen(request, timeout=300) as response:
                return json.loads(response.read())
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == tries - 1:
                raise SystemExit(
                    f"osm_outlines: Overpass not reached ({error}); nothing written"
                ) from error
            print(f"Overpass: {error}; retrying in {wait:.0f} s")
            time.sleep(wait)
            wait *= 2
    raise AssertionError("unreachable")


def eia_ids(tag: str) -> list[str]:
    """EIA plant ids in a ref:US:EIA value (several are separated by ';')."""
    return [part.strip() for part in tag.split(";") if part.strip().isdigit()]


def element_geometry(element: dict[str, Any]) -> Any:
    """A valid (multi)polygon from a closed way, or from a relation's outer and inner members."""
    import shapely
    from shapely.geometry import LineString, Polygon
    from shapely.ops import linemerge, polygonize, unary_union

    if element["type"] == "way":
        coords = [(p["lon"], p["lat"]) for p in element.get("geometry", [])]
        if len(coords) < 4 or coords[0] != coords[-1]:
            return None
        return shapely.make_valid(Polygon(coords))

    def rings(role: str) -> Any:
        lines = [
            LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
            for m in element.get("members", [])
            if m["type"] == "way" and m.get("role", "") == role and len(m.get("geometry", [])) >= 2
        ]
        if not lines:
            return None
        return unary_union(list(polygonize(linemerge(lines))))

    outer = rings("outer") or rings("")
    if outer is None or outer.is_empty:
        return None
    inner = rings("inner")
    shape = outer if inner is None or inner.is_empty else outer.difference(inner)
    return shapely.make_valid(shape)


def polygons_only(geometry: Any) -> Any:
    """The polygonal part of a geometry (make_valid can return a collection with lines)."""
    from shapely.geometry import MultiPolygon

    parts: list[Any] = []
    for g in getattr(geometry, "geoms", [geometry]):
        if g.geom_type == "Polygon":
            parts.append(g)
        elif g.geom_type == "MultiPolygon":
            parts.extend(g.geoms)
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else MultiPolygon(parts)


def rounded(value: Any, digits: int = 6) -> Any:
    """Coordinates rounded to about 0.1 m, as lists."""
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    return value


def counties(tracts: Path = TRACTS) -> dict[str, Any]:
    """Texas county polygons by name without " County", dissolved from the census tracts."""
    import geopandas as gpd

    if not tracts.exists():
        raise SystemExit(f"osm_outlines: {tracts} missing; it comes with the hail caches")
    frame = gpd.read_file(f"zip://{tracts}")[["NAMELSADCO", "geometry"]].dissolve("NAMELSADCO")
    return {str(k).removesuffix(" County"): g for k, g in frame.geometry.items()}


def eia_record(plant: dict[str, Any]) -> dict[str, Any]:
    """The plant at its EIA position, also when assets/positions.py moved it to its outline."""
    from crc_lab.assets import positions

    c = positions.load().get(plant.get("id", ""))
    return plant | {"lon": c["eia_lon"], "lat": c["eia_lat"]} if c else plant


def place(shape: Any, plant: dict[str, Any], county_shapes: dict[str, Any]) -> dict[str, Any]:
    """Where the outline lies against the plant's EIA record, and whether the map draws it."""
    import shapely.ops
    from shapely.geometry import Point

    plant = eia_record(plant)

    # degrees to km at the plant's latitude, enough for a 5 km test
    lat_km, lon_km = 111.32, 111.32 * math.cos(math.radians(plant["lat"]))
    nearest = shapely.ops.nearest_points(shape, Point(plant["lon"], plant["lat"]))[0]
    offset_km = math.hypot((nearest.x - plant["lon"]) * lon_km, (nearest.y - plant["lat"]) * lat_km)
    overlap = {name: shape.intersection(g).area for name, g in county_shapes.items()}
    outline_county = max(overlap, key=lambda k: overlap[k]) if any(overlap.values()) else None
    near = offset_km <= MAX_OFFSET_KM
    in_eia_county = outline_county is not None and outline_county == plant["county"]
    return {
        "offset_from_eia_point_km": round(offset_km, 2),
        "eia_county": plant["county"],
        "outline_county": outline_county,
        "drawn": near or in_eia_county,
        "drawn_because": "near the EIA position"
        if near
        else "in the county EIA lists"
        if in_eia_county
        else None,
    }


def recheck(collection: dict[str, Any], plants: dict[str, Any]) -> dict[str, Any]:
    """The committed collection with the placement of every feature worked out again."""
    from shapely.geometry import shape

    by_id = {p["id"]: p for p in plants["plants"]}
    county_shapes = counties()
    for f in collection["features"]:
        props = f["properties"]
        placed = place(shape(f["geometry"]), by_id[props["asset_id"]], county_shapes)
        f["properties"] = (
            {k: v for k, v in props.items() if k not in placed and k not in ("osm", "shared_with")}
            | placed
            | {"shared_with": props["shared_with"], "osm": props["osm"]}
        )
    return collection


def build(answer: dict[str, Any], plants: dict[str, Any], fetched_at: str) -> dict[str, Any]:
    """One feature per plant of ours without a USPVDB polygon that OSM has an outline for."""
    from shapely.geometry import mapping
    from shapely.ops import unary_union

    county_shapes = counties()
    missing = {p["id"]: p for p in plants["plants"] if not p["polygon"]}
    found: dict[str, list[tuple[dict[str, Any], Any]]] = {}
    for element in answer.get("elements", []):
        geometry = element_geometry(element)
        if geometry is None or geometry.is_empty:
            continue
        for eia in eia_ids(element.get("tags", {}).get("ref:US:EIA", "")):
            if f"eia-{eia}" in missing:
                found.setdefault(f"eia-{eia}", []).append((element, geometry))
    features = []
    for asset_id in sorted(found, key=lambda a: int(a.split("-")[1])):
        items = sorted(found[asset_id], key=lambda x: (x[0]["type"], x[0]["id"]))
        shape = polygons_only(unary_union([g for _, g in items]))
        if shape is None:
            continue
        plant = missing[asset_id]
        shared = sorted(
            {
                f"eia-{i}"
                for e, _ in items
                for i in eia_ids(e.get("tags", {}).get("ref:US:EIA", ""))
                if f"eia-{i}" != asset_id
            },
            key=lambda a: int(a.split("-")[1]),
        )
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "asset_id": asset_id,
                    "eia_plant_id": int(asset_id.split("-")[1]),
                    "plant_name": plant["name"],
                    **place(shape, plant, county_shapes),
                    # other EIA plants tagged on the same OSM element(s): one outline for all
                    "shared_with": shared,
                    "osm": [
                        {
                            "type": e["type"],
                            "id": e["id"],
                            "name": e.get("tags", {}).get("name"),
                            "version": e.get("version"),
                            "timestamp": e.get("timestamp"),
                        }
                        for e, _ in items
                    ],
                },
                "geometry": rounded(mapping(shape)),
            }
        )
    return {
        "type": "FeatureCollection",
        "fetched_at": fetched_at,
        "source": f"OpenStreetMap via the Overpass API ({URL})",
        "licence": LICENCE,
        "attribution": ATTRIBUTION,
        "query": QUERY,
        "use": "display only: array outlines on the map for plants without a USPVDB polygon",
        "features": features,
    }


def card(collection: dict[str, Any], plants: dict[str, Any], elements: int) -> dict[str, Any]:
    """The data card: source, date fetched, licence, coverage, known biases."""
    missing = [p for p in plants["plants"] if not p["polygon"]]
    ids = {f["properties"]["asset_id"] for f in collection["features"]}
    covered = [p for p in missing if p["id"] in ids]
    props = [f["properties"] for f in collection["features"]]
    drawn_ids = {f["asset_id"] for f in props if f["drawn"]}
    drawn = [p for p in missing if p["id"] in drawn_ids]
    far = [f for f in props if not f["drawn"]]
    far_drawn = [f for f in props if f["drawn_because"] == "in the county EIA lists"]
    shared = [f["asset_id"] for f in props if f["shared_with"]]
    return {
        "name": "OpenStreetMap outlines of Texas solar plants without a USPVDB polygon",
        "source": collection["source"],
        "query": collection["query"],
        "fetched_at": collection["fetched_at"],
        "licence": collection["licence"],
        "attribution": collection["attribution"],
        "coverage": {
            "osm_elements_returned": elements,
            "plants_without_uspvdb_polygon": len(missing),
            "plants_without_uspvdb_polygon_mw_ac": round(sum(p["mw"] for p in missing), 1),
            "plants_with_osm_outline": len(covered),
            "plants_with_osm_outline_mw_ac": round(sum(p["mw"] for p in covered), 1),
            "max_offset_km": MAX_OFFSET_KM,
            "plants_drawn": len(drawn),
            "plants_drawn_mw_ac": round(sum(p["mw"] for p in drawn), 1),
            "drawn_far_from_eia_point_in_eia_county": [
                {
                    k: f[k]
                    for k in ("asset_id", "plant_name", "offset_from_eia_point_km", "eia_county")
                }
                for f in far_drawn
            ],
            "not_drawn_too_far_from_eia_point": [
                {
                    k: f[k]
                    for k in (
                        "asset_id",
                        "plant_name",
                        "offset_from_eia_point_km",
                        "eia_county",
                        "outline_county",
                    )
                }
                for f in far
            ],
            "outline_shared_by_several_eia_plants": shared,
        },
        "use": "display only: the Risk tab draws the outline; the plant's area for the loss stays "
        "the estimate from capacity, and no loss, area, exposure or value figure uses it",
        "known_biases": [
            "volunteer-mapped: coverage and detail depend on who mapped the plant and when",
            "the footprint may include the fenced area, roads and the substation rather than "
            "the arrays",
            "not checked against imagery",
            "matched on the ref:US:EIA tag only; a wrong or missing tag gives a wrong or missing "
            "outline",
            "one OSM element can carry several EIA ids (a site built in phases); each of those "
            "plants then shows the outline of the whole site",
            f"an outline more than {MAX_OFFSET_KM:g} km from the plant's EIA position is drawn "
            "only when it lies in the county EIA lists for the plant; the EIA coordinates are "
            "then the likely error, and the hazard figures still use them (listed under "
            "coverage); other far outlines are kept in the file and not drawn",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="query Overpass and rewrite the file")
    parser.add_argument(
        "--recheck", action="store_true", help="apply the drawing rule to the committed file again"
    )
    parser.add_argument("--plants", type=Path, default=PLANTS)
    args = parser.parse_args(argv)
    if args.recheck and not args.fetch:
        plants = json.loads(args.plants.read_text())
        collection = recheck(json.loads(REFERENCE.read_text()), plants)
        elements = json.loads(CARD.read_text())["coverage"]["osm_elements_returned"]
        write_json_atomic(REFERENCE, collection)
        write_json_atomic(
            CARD, card(collection, plants, elements), indent=1, separators=(",", ": ")
        )
    if args.fetch:
        plants = json.loads(args.plants.read_text())
        fetched_at = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
        answer = overpass()
        collection = build(answer, plants, fetched_at)
        elements = len(answer.get("elements", []))
        write_json_atomic(REFERENCE, collection)
        payload = card(collection, plants, elements)
        write_json_atomic(CARD, payload, indent=1, separators=(",", ": "))
    data = json.loads(CARD.read_text())
    print(json.dumps(data["coverage"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
