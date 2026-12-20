"""``python -m crc_lab.risk_layer``: files behind the explorer's Risk tab.

Reads the Phase 4 plant table, the Phase 5 loss table (v0 from storm reports), the radar plant
table, the statewide Stage R loss per plant (``radar_r_texas/plant_loss_v1.parquet``: v1 main case
and v0 on the same radar events, report 13) and the statewide composite
(``composite_texas/plant_composite.parquet``: hail v1, thunderstorm wind [P], tornado [P]), and
writes committed files under ``site/data/assets/``:

- ``plants.json``: one compact numeric record per plant, the map measures with their class breaks
  (so the legend, the map and the reports use the same ranges), totals and data periods; v1 (radar,
  regional screening) is the main measure since S-e, the report-based v0 measures stay as the
  comparison;
- ``plants_detail.json``: per plant, the report circle, the reports inside it, the array outline
  (USPVDB; for plants USPVDB lacks, the committed OpenStreetMap outline, display only, with its
  source in ``outline_source`` and ``outline_osm``) and the plant's damage curves as values, v1
  main case and v0 (curves are never computed in the browser);
- ``curves.json``: the curves for the Methods tab as values: the v1 solar curve on a small grid
  of glass class, stow chance and stow direction (pv_hail_v1, the gust given hail of the run), the
  four v0 curves as before, and the statewide facts the tab states (bands, the S-a check) from
  report 13's data.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pyarrow.parquet as pq

from crc_lab.assets import exposure, osm_outlines, positions, solar
from crc_lab.curves import annual_maxima as am_mod
from crc_lab.impacts import hail_curves as hc
from crc_lab.impacts import pv_hail_v1 as v1
from crc_lab.impacts import pv_hail_v1_loss as v1_loss
from crc_lab.impacts.build import curve_arguments, plant_parameters
from lab_common.texas import write_json_atomic

NICE = (1.0, 1.5, 2.0, 3.0, 5.0, 7.0)
CURVE_GRID_MM = [float(x) for x in np.arange(0.0, 112.5, 2.5)]
OUTLINE_TOLERANCE_DEG = 0.0004  # about 40 m
FACTOR_WARNING = 5.0
# Fields of the plant GeoJSON (Phases 4 and 5) carried into the collapsed detail groups
MORE = (
    "capacity_MW_DC", "first_online", "balancing_authority", "mounting", "module", "bifacial",
    "polygon", "plant_area_km2", "location_source", "value_basis",
    "hail_reports_per_100km2_per_year", "hail_size_median_mm", "hail_size_p90_mm",
    "hail_size_largest_mm", "hail_hit_area_km2", "hail_flag", "reporting_rate_fitted",
    "annual_chance_hail_1in_or_more", "annual_chance_hail_1in_or_more_bias_corrected",
    "radar_hail_days_30mm_or_more_over_plant", "radar_hail_days_50mm_or_more_over_plant",
    "gust_return_levels_ms", "loss_damage_ratio_if_2in_hail",
    "loss_damage_ratio_exceeded_1_in_100", "loss_damage_ratio_exceeded_1_in_100_bias_corrected",
)  # fmt: skip

# Statewide Stage R and composite outputs under --assets (report 13), and the commands building them
V1_TABLE = Path("radar_r_texas") / "plant_loss_v1.parquet"
V1_SUMMARY = Path("radar_r_texas") / "v1_loss.json"
V1_BUILD = "just statewide (or CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.stage_r --quick)"
COMPOSITE_TABLE = Path("composite_texas") / "plant_composite.parquet"
COMPOSITE_SUMMARY = Path("composite_texas") / "summary.json"
COMPOSITE_BUILD = "just components texas"

# id, label, unit, multiplier to the display unit, fields per basis
# (reports as they are, bias-corrected per cell, bias-corrected per region); one field three times:
# no basis. "source" says which record the measure comes from (radar event set or storm reports).
MEASURES: list[dict[str, Any]] = [
    {
        "id": "v1_usd",
        "label": "Expected hail loss (v1, radar)",
        "unit": "$ million per year",
        "scale": 1e-6,
        "fields": ["v1_usd", "v1_usd", "v1_usd"],
        "source": "radar_events",
    },
    {
        "id": "v1_ratio",
        "label": "Expected hail loss (v1, radar), share of plant value",
        "unit": "% per year",
        "scale": 100.0,
        "fields": ["v1_ratio", "v1_ratio", "v1_ratio"],
        "source": "radar_events",
    },
    {
        "id": "loss_ratio",
        "label": "Expected hail loss (v0, storm reports), share of plant value",
        "unit": "% per year",
        "scale": 100.0,
        "fields": ["loss_ratio", "loss_ratio_c", "loss_ratio_r"],
        "source": "reports",
    },
    {
        "id": "loss_usd",
        "label": "Expected hail loss (v0, storm reports)",
        "unit": "$ million per year",
        "scale": 1e-6,
        "fields": ["loss_usd", "loss_usd_c", "loss_usd_r"],
        "source": "reports",
    },
    {
        "id": "p2in",
        "label": "Annual chance of hail of 2 inches or more",
        "unit": "% per year",
        "scale": 100.0,
        "fields": ["p2in", "p2in_c", "p2in_r"],
        "source": "reports",
    },
    {
        "id": "radar_days",
        "label": "Radar hail days, 30 mm or more, 25 km mean",
        "unit": "days per year",
        "scale": 1.0,
        "fields": ["radar_days", "radar_days", "radar_days"],
        "source": "radar",
    },
]


def require(path: Path, command: str) -> Path:
    """The path, or a clear stop naming the command that builds it."""
    if not path.exists():
        raise SystemExit(f"risk_layer: {path} is missing; build it with: {command}")
    return path


def v1_meta(v1_summary: dict[str, Any], composite: dict[str, Any]) -> dict[str, Any]:
    """What the page says about v1: the main case's inputs, from the parameter file and the run's
    summary (placeholders as tagged there; the gust given hail as the run recorded it), and the
    composite's label. No number is typed here."""
    doc = v1.load()
    gusts = v1_summary["inputs"]["gust_given_hail_mrms"]
    stow = v1_summary["inputs"]["p_stow_main"]
    trigger = doc["p_stow"]["main_trigger"]
    return {
        "label": "regional screening",
        "curve_id": doc["curve_id"],
        "case": v1_loss.MAIN,
        "built": v1_summary["built"],
        "area": v1_summary["area"],
        "synthetic_years": v1_summary["event_set"]["synthetic_years"],
        "mrms_years": v1_summary["event_set"]["mrms_years"],
        "stow_tilt_deg": doc["stow"]["stow_tilt_deg"],
        "module_cost_share": doc["module_cost_share"],
        "stone_drift_factor": doc["impact_physics"]["stone_drift_factor"],
        "direction": doc["stow"]["direction"],
        "rule": doc["rules"]["main"],
        "trigger": trigger,
        "time_needed_min": doc["p_stow"]["time_needed_min"],
        "actuation": doc["p_stow"]["actuation"],
        "inelastic_at_75_deg": doc["inelastic"]["at_75_deg"],
        "inelastic_shape": doc["inelastic"]["shape"],
        "p_stow": stow,
        "gust_given_hail": {
            "events": gusts["events"],
            "share_below_floor": gusts["share_below_floor"],
            "peak_quantiles_ms": gusts["peak_quantiles_ms"],
            "floor_ms": gusts["floor_ms"],
        },
        "composite": {
            "built": composite["built"],
            "label": composite["label"],
            "synthetic_years": composite["synthetic_years"],
        },
    }


def rnd(value: float | None, digits: int) -> float | None:
    return None if value is None else (round(value) if digits == 0 else round(value, digits))


def nice(value: float) -> float:
    """The nearest of 1, 1.5, 2, 3, 5, 7 times a power of ten."""
    if value <= 0:
        return 0.0
    exponent = math.floor(math.log10(value))
    candidates = [m * 10.0**e for e in (exponent, exponent + 1) for m in NICE]
    best = min(candidates, key=lambda c: abs(math.log(c / value)))
    return float(f"{best:.6g}")


def class_breaks(values: list[float], classes: int = 5) -> list[float]:
    """Rounded quantile breaks: up to ``classes - 1`` increasing round numbers inside the data."""
    data = np.asarray([v for v in values if v is not None and math.isfinite(v)], dtype=float)
    positive = data[data > 0]
    if positive.size == 0:
        return []
    quantiles = np.quantile(positive, [i / classes for i in range(1, classes)])
    breaks: list[float] = []
    for q in quantiles:
        b = nice(float(q))
        if (not breaks or b > breaks[-1]) and positive.min() < b < positive.max():
            breaks.append(b)
    return breaks


def outline(wkbs: list[bytes]) -> list[list[list[float]]]:
    """Exterior rings of the plant's array polygons, simplified, as [lon, lat] lists."""
    import shapely

    rings: list[list[list[float]]] = []
    for wkb in wkbs:
        geometry = shapely.simplify(shapely.from_wkb(wkb), OUTLINE_TOLERANCE_DEG)
        parts = getattr(geometry, "geoms", [geometry])
        for part in parts:
            if part.geom_type == "Polygon" and not part.is_empty:
                rings.append([[round(x, 5), round(y, 5)] for x, y in part.exterior.coords])
    return rings


def osm_reference(path: Path = osm_outlines.REFERENCE) -> dict[str, dict[str, Any]]:
    """The committed OpenStreetMap outlines that are drawn, by asset id: WKB and provenance.

    Display only: they fill the map for plants USPVDB has no polygon for; the plant's area for the
    loss stays the estimate from capacity (assets/build.py), and nothing here feeds a figure.
    """
    import shapely
    from shapely.geometry import shape

    collection = json.loads(path.read_text())
    return {
        f["properties"]["asset_id"]: {
            "wkb": shapely.to_wkb(shape(f["geometry"])),
            "elements": [
                {k: e[k] for k in ("type", "id", "name", "version", "timestamp")}
                for e in f["properties"]["osm"]
            ],
            "shared_with": f["properties"]["shared_with"],
            "offset_from_eia_point_km": f["properties"]["offset_from_eia_point_km"],
            "drawn_because": f["properties"]["drawn_because"],
            "eia_county": f["properties"]["eia_county"],
            "fetched_at": collection["fetched_at"],
            "licence": collection["licence"],
            "attribution": collection["attribution"],
        }
        for f in collection["features"]
        if f["properties"]["drawn"]
    }


def osm_detail(osm_plant: dict[str, Any], names: dict[str, str]) -> dict[str, Any]:
    """The plant panel's provenance for an OpenStreetMap outline."""
    keys = ("elements", "fetched_at", "licence", "attribution", "offset_from_eia_point_km")
    return {k: osm_plant[k] for k in keys} | {
        "shared_with": [names.get(a, a) for a in osm_plant["shared_with"]],
        # far from the EIA position but in the county EIA lists: the EIA coordinates are suspect
        "far_in_eia_county": osm_plant["eia_county"]
        if osm_plant["drawn_because"] == "in the county EIA lists"
        else None,
    }


def eia_position(r: dict[str, Any]) -> dict[str, Any] | None:
    """EIA's position of a plant moved off it (assets/positions.py), for the map."""
    if not str(r.get("location_source") or "").startswith("OpenStreetMap outline centre"):
        return None
    return {
        "lon": round(r["eia_longitude"], 5),
        "lat": round(r["eia_latitude"], 5),
        "km": round(
            positions.offset_km(
                r["eia_longitude"], r["eia_latitude"], r["longitude"], r["latitude"]
            ),
            1,
        ),
    }


def refresh_outlines(detail: dict[str, Any], names: dict[str, str]) -> dict[str, Any]:
    """The committed plant details with only their OpenStreetMap outlines worked out again.

    Display only, and needs no built outputs: plants with a USPVDB outline are left as they are;
    for the others the outline, its source, its provenance and the polygon text follow the
    committed OSM reference file. Every other field is kept.
    """
    osm = osm_reference()
    for asset_id, d in detail.items():
        if d["outline_source"] == "USPVDB":
            continue
        osm_plant = osm.get(asset_id)
        d.pop("outline_osm", None)
        if osm_plant:
            d["outline"], d["outline_source"] = outline([osm_plant["wkb"]]), "OpenStreetMap"
            d["more"]["polygon"] = OSM_POLYGON_TEXT
            d["outline_osm"] = osm_detail(osm_plant, names)
        else:
            d["outline"], d["outline_source"] = [], None
            if d["more"].get("polygon") == OSM_POLYGON_TEXT:
                d["more"]["polygon"] = NO_POLYGON_TEXT  # as assets/build.py writes it
    return detail


NO_POLYGON_TEXT = "none yet (area estimated from capacity)"
OSM_POLYGON_TEXT = (
    "none in USPVDB; outline shown from OpenStreetMap (ODbL), area for the loss estimated "
    "from capacity"
)


def build(
    cache: Path, events: Path, assets: Path, site: Path
) -> tuple[dict[str, Any], dict[str, Any]]:
    radar_v1 = {
        r["asset_id"]: r for r in pq.read_table(require(assets / V1_TABLE, V1_BUILD)).to_pylist()
    }
    v1_summary = json.loads(require(assets / V1_SUMMARY, V1_BUILD).read_text())
    composite = {
        r["asset_id"]: r
        for r in pq.read_table(require(assets / COMPOSITE_TABLE, COMPOSITE_BUILD)).to_pylist()
    }
    composite_summary = json.loads(require(assets / COMPOSITE_SUMMARY, COMPOSITE_BUILD).read_text())
    meta = v1_meta(v1_summary, composite_summary)
    g = meta["gust_given_hail"]
    gusts = v1.Gusts.from_table(g["share_below_floor"], g["peak_quantiles_ms"], g["floor_ms"])
    rows = pq.read_table(assets / "solar_tx.parquet").to_pylist()
    ids = {r["asset_id"] for r in rows}
    for name, table, command in (
        (V1_TABLE, radar_v1, V1_BUILD),
        (COMPOSITE_TABLE, composite, COMPOSITE_BUILD),
    ):
        if set(table) != ids:
            raise SystemExit(
                f"risk_layer: {assets / name} does not hold the plants of solar_tx.parquet "
                f"({len(set(table) ^ ids)} differ); rebuild it with: {command}"
            )
    loss = {
        r["asset_id"]: r for r in pq.read_table(assets / "solar_tx_hail_loss.parquet").to_pylist()
    }
    radar_table = pq.read_table(assets / "radar_plants.parquet")
    radar = {r["asset_id"]: r for r in radar_table.to_pylist()}
    window = am_mod.Window(
        am_mod.FIRST_FULL_YEAR, am_mod.last_complete_year(str(events), duckdb.connect())
    )
    reports = exposure.load_reports(
        str(events), window.start, window.end, events.parent / "hail_neighbours.parquet"
    )
    region = exposure.reporting_region(cache / "cb_2024_us_state_500k.zip")
    rule = exposure.Rule()
    polygons = {
        r["asset_id"]: r["geometry_wkb"]
        for r in solar.load(cache, solar.fetch(cache))
        .select(["asset_id", "geometry_wkb"])
        .to_pylist()
    }
    osm = osm_reference()
    names = {r["asset_id"]: r["name"] for r in rows}

    geojson = site / "solar_tx.geojson"
    props = (
        {
            f["properties"]["asset_id"]: f["properties"]
            for f in json.loads(geojson.read_text())["features"]
        }
        if geojson.exists()
        else {}
    )
    compare_path = site.parent / "hail_compare" / "cells.json"
    compare = json.loads(compare_path.read_text()) if compare_path.exists() else None
    cell_index = {c: i for i, c in enumerate(compare["cells"])} if compare else {}

    def hail_days(lat: float, lon: float) -> dict[str, Any] | None:
        """Hail days per year in the plant's cell from the four records of the comparison layer."""
        import h3

        i = (
            cell_index.get(h3.latlng_to_cell(lat, lon, compare["h3_resolution"]))
            if compare
            else None
        )
        if i is None:
            return None
        return {
            k: {"title": s["title"], "period": s["period"], "value": s["values"][i]}
            for k, s in compare["sources"].items()
        }

    plants: list[dict[str, Any]] = []
    detail: dict[str, Any] = {}
    for r in rows:
        o, rad = loss[r["asset_id"]], radar.get(r["asset_id"], {})
        rv, cp = radar_v1[r["asset_id"]], composite[r["asset_id"]]
        params = plant_parameters(r)
        ratio_c = o["expected_annual_damage_ratio_corrected"]
        factor = (
            ratio_c / o["expected_annual_damage_ratio"]
            if ratio_c and o["expected_annual_damage_ratio"]
            else None
        )
        plants.append(
            {
                "id": r["asset_id"],
                "name": r["name"],
                "county": r["county"],
                "lon": round(r["longitude"], 5),
                "lat": round(r["latitude"], 5),
                "mw": r["capacity_ac_mw"],
                "year": r["year"],
                "mount": "tracker" if params["tracker"] else "fixed tilt",
                "glass": params["glass_class"],
                "value": round(r["value_usd"]),
                "loss_ratio": round(o["expected_annual_damage_ratio"], 6),
                "loss_ratio_c": None if ratio_c is None else round(ratio_c, 6),
                "loss_usd": round(o["expected_annual_loss_usd"]),
                "loss_usd_c": None
                if ratio_c is None
                else round(o["expected_annual_loss_usd_corrected"]),
                "loss_ratio_r": rnd(o["expected_annual_damage_ratio_regional"], 6),
                "loss_usd_r": rnd(o["expected_annual_loss_usd_regional"], 0),
                "p2in_r": rnd(o["annual_prob_ge_2in_regional"], 5),
                "region": o["region"],
                "thin_film": bool(r["thin_film_cdte"])
                or "thin-film" in (r["uspvdb_module_tech"] or ""),
                "factor": None if factor is None else round(factor, 2),
                "factor_warning": bool(factor is not None and factor > FACTOR_WARNING),
                "p2in": r["hail_annual_prob_ge_2in"],
                "p2in_c": r["hail_annual_prob_ge_2in_corrected"],
                "radar_days": None if not rad else round(rad["radar_local_rate_ge_30mm"], 3),
                "radar_max_mm": None
                if not rad or not rad["radar_max_mm"]
                else round(rad["radar_max_mm"]),
                "radar_max_day": rad.get("radar_max_day"),
                "radius_km": r["hail_radius_km"],
                "reports": o["reports_in_circle"],
                "polygon": bool(r["has_polygon"]),
                # statewide Stage R (report 13): v1 main case, v0 on the same radar events
                "band": rv["band"],
                "v1_usd": round(rv["v1_eal_usd"]),
                "v1_ratio": round(rv["v1_eal_usd"] / rv["value_usd"], 6),
                "v1_100_usd": round(rv["v1_loss_1_in_100_usd"]),
                "v0r_usd": round(rv["v0_eal_usd"]),
                "v0r_ratio": round(rv["v0_eal_usd"] / rv["value_usd"], 6),
                "v0r_100_usd": round(rv["v0_loss_1_in_100_usd"]),
                # composite (report 13 §4): hail v1, thunderstorm wind [P], tornado [P]
                "comp_usd": round(cp["eal_usd"]),
                "comp_hail_usd": round(cp["eal_hail_usd"]),
                "comp_wind_usd": round(cp["eal_wind_usd"]),
                "comp_tornado_usd": round(cp["eal_tornado_usd"]),
            }
        )
        sizes, radius, _, fraction = exposure.local_reports(
            r["longitude"], r["latitude"], reports, rule, region=region
        )
        inside = exposure.distances_km(r["longitude"], r["latitude"], reports) <= radius
        ids = (r["uspvdb_ids"] or "").split(",")
        uspvdb = [polygons[i.strip()] for i in ids if i.strip() in polygons]
        more = {k: props.get(r["asset_id"], {}).get(k) for k in MORE}
        # the outline on the map: USPVDB first; OpenStreetMap only where USPVDB has none (display)
        osm_plant = None if uspvdb else osm.get(r["asset_id"])
        if uspvdb:
            rings, outline_source = outline(uspvdb), "USPVDB"
        elif osm_plant:
            rings, outline_source = outline([osm_plant["wkb"]]), "OpenStreetMap"
            more["polygon"] = OSM_POLYGON_TEXT
        else:
            rings, outline_source = [], None
        detail[r["asset_id"]] = {
            "circle": {
                "radius_km": round(radius, 2),
                "share_inside_region": round(fraction, 3),
                "reports": len(sizes),
            },
            "reports": [
                [round(float(x), 3), round(float(y), 3), round(float(s), 1)]
                for x, y, s in zip(
                    reports.lon[inside], reports.lat[inside], reports.size_mm[inside], strict=True
                )
            ],
            "outline": rings,
            "outline_source": outline_source if rings else None,
            "curve": {
                "d_mm": CURVE_GRID_MM,
                # v0 as in the report-based loss
                "damage_ratio": [
                    round(float(v), 5)
                    for v in hc.pv_plant_hail(CURVE_GRID_MM, **curve_arguments(params))
                ],
                # v1 main case with the plant's own glass, mounting and tilt, as Stage R builds it
                "v1_damage_ratio": [
                    round(float(v), 5)
                    for v in v1.damage_ratio(
                        np.asarray(CURVE_GRID_MM), v1_loss.base_case(_Row(rv)), gusts
                    )
                ],
            },
            "hail_days": hail_days(r["latitude"], r["longitude"]),
            "more": more,
            "region": {
                "id": o["region"],
                "cells": o["region_cells"],
                "reports": o["region_reports"],
                "mean_reporting_rate": rnd(o["region_mean_reporting_rate"], 3),
                "rate_per_100km2_year": rnd(o["region_rate_per_100km2_year"], 4),
            },
            "stow_basis": params["stow_basis"],
            "notes": params["notes"],
        }
        if osm_plant and rings:
            detail[r["asset_id"]]["outline_osm"] = osm_detail(osm_plant, names)
        moved = eia_position(r)
        if moved:
            detail[r["asset_id"]]["eia_position"] = moved

    measures = []
    for m in MEASURES:
        values = [p[f] * m["scale"] for p in plants for f in set(m["fields"]) if p[f] is not None]
        measures.append(
            m | {"breaks": class_breaks(values), "has_basis": m["fields"][0] != m["fields"][1]}
        )
    radar_meta = json.loads((radar_table.schema.metadata or {}).get(b"crc_lab.radar", b"{}"))
    radar_period = "–".join(
        dict.fromkeys(str(radar_meta[k])[:4] for k in ("first_day", "last_day") if k in radar_meta)
    )
    payload = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "periods": {"reports": f"{window.start}–{window.end}", "radar": radar_period},
        "rule": exposure.rule_dict(rule),
        "curve_defaults": hc.load()["curves"]["pv_plant_hail_v0"]["defaults"],
        "factor_warning_above": FACTOR_WARNING,
        "measures": measures,
        "v1": meta,
        "totals": {
            "plants": len(plants),
            "mw": round(sum(p["mw"] for p in plants)),
            "value": sum(p["value"] for p in plants),
            "v1_usd": sum(p["v1_usd"] for p in plants),
            "v1_100_usd": sum(p["v1_100_usd"] for p in plants),
            "v0r_usd": sum(p["v0r_usd"] for p in plants),
            "v0r_100_usd": sum(p["v0r_100_usd"] for p in plants),
            "comp_usd": sum(p["comp_usd"] for p in plants),
            "comp_hail_usd": sum(p["comp_hail_usd"] for p in plants),
            "comp_wind_usd": sum(p["comp_wind_usd"] for p in plants),
            "comp_tornado_usd": sum(p["comp_tornado_usd"] for p in plants),
            "loss_usd": sum(p["loss_usd"] for p in plants),
            "loss_usd_c": sum(p["loss_usd_c"] or 0 for p in plants),
            "loss_usd_r": sum(p["loss_usd_r"] or 0 for p in plants),
        },
        "plants": plants,
    }
    return payload, detail


class _Row:
    """A Stage R plant row (glass_class, tracker, stow_tilt_deg) as attributes, for base_case."""

    def __init__(self, row: dict[str, Any]) -> None:
        self.glass_class = row["glass_class"]
        self.tracker = bool(row["tracker"])
        self.stow_tilt_deg = row["stow_tilt_deg"]


STOW_TILTS_DEG = (45, 50, 52, 55, 60, 65, 70, 75)
STOW_CHANCES = (0.0, 0.25, 0.5, 0.8, 0.95, 1.0)
# v1 grid for the Methods tab: the main case's stow chance is added to these (never stowed and
# always stowed are the chart's references); the directions are pv_hail_v1.Case.direction's cases
V1_STOW_CHANCES = (0.0, 0.5, 0.95, 1.0)
V1_DIRECTIONS = ("uniform", "sheltered_side", "away")
REPORT13 = Path("docs/reports/13-statewide.data.json")


def v1_curves(v1_meta: dict[str, Any]) -> dict[str, Any]:
    """The v1 solar curve for a tracker at the main case's stow angle, per glass class, stow chance
    and direction, with the gust given hail recorded for the run (as the Risk tab's plant
    curves)."""
    doc = v1.load()
    g = v1_meta["gust_given_hail"]
    gusts = v1.Gusts.from_table(g["share_below_floor"], g["peak_quantiles_ms"], g["floor_ms"])
    main = v1_meta["p_stow"]["p_stow"]
    chances = sorted({*V1_STOW_CHANCES, main})
    d = np.asarray(CURVE_GRID_MM)

    def values(glass: str, p: float, direction: str) -> list[float]:
        case = v1.Case(glass_class=glass, p_stow=p, direction=direction)
        return [float(f"{v:.6g}") for v in v1.damage_ratio(d, case, gusts)]

    classes = doc["glass_classes"]
    return {
        "schema": doc["schema"],
        "as_of": doc["as_of"],
        "curve_id": doc["curve_id"],
        "main": {"glass_class": "glass_glass_2_0", "p_stow": main, "direction": v1.Case.direction},
        "stow_tilt_deg": doc["stow"]["stow_tilt_deg"],
        "module_cost_share": doc["module_cost_share"],
        "stow_chances": chances,
        "directions": list(V1_DIRECTIONS),
        "glass": {
            name: {
                "tag": c["tag"],
                "energy_factor": c["energy_factor"],
                "v0": next((k for k, v in v1.GLASS_V0.items() if v == name), None),
            }
            for name, c in classes.items()
        },
        "gust_given_hail_events": g["events"],
        # plant[glass][direction][i]: the curve at stow_chances[i]
        "plant": {
            glass: {
                direction: [values(glass, p, direction) for p in chances]
                for direction in V1_DIRECTIONS
            }
            for glass in classes
        },
    }


def statewide_facts(path: Path = REPORT13) -> dict[str, Any]:
    """What the Methods tab states about the statewide run, read from report 13's data file."""
    doc = json.loads(path.read_text())
    check = doc["s_a_check"]
    south, north = check["south_no_lightning"], check["north_main"]
    return {
        "source": str(REPORT13),
        "built": doc["built"],
        "synthetic_years": doc["event_set"]["synthetic_years"],
        "bands": [
            {k: b[k] for k in ("band", "region", "plants", "edges_tag")} for b in doc["bands"]
        ],
        "s_a_check": {
            "conversion_used": check["conversion_used"],
            "south_pairs_with_report": south["hits"],
            "south_share_at_or_below_median": south["share_at_or_below_conversion"]["0.5"],
            "north_share_at_or_below_median": north["share_at_or_below_conversion"]["0.5"],
            "south_median_report_to_mesh": south["median_ratio_report_to_mesh"],
            "north_median_report_to_mesh": north["median_ratio_report_to_mesh"],
        },
    }


def curves_payload(v1_meta: dict[str, Any], report13: Path = REPORT13) -> dict[str, Any]:
    """The curves as values for the Methods tab: v1 (main chart) and the four v0 curves, the v0
    solar curve on a grid of stow settings; plus the statewide facts of report 13.

    ``v1_meta`` is plants.json's ``v1`` block (its gust given hail and stow chance). The page picks
    among these with its controls; it never computes a curve.
    """
    doc = hc.load()
    pv = doc["curves"]["pv_plant_hail_v0"]
    grid = CURVE_GRID_MM

    def values(function: Any, **kwargs: Any) -> list[float]:
        return [float(f"{v:.6g}") for v in function(grid, **kwargs)]

    solar = {
        glass: {
            f"{tilt}|{chance:g}": values(
                hc.pv_plant_hail, glass_class=glass, stow_tilt_deg=tilt, p_stow=chance
            )
            for tilt in STOW_TILTS_DEG
            for chance in STOW_CHANCES
        }
        for glass in pv["break_probability"]
    }
    return {
        "schema": doc["schema"],
        "as_of": doc["as_of"],
        "d_mm": grid,
        "v1": v1_curves(v1_meta),
        "statewide": statewide_facts(report13),
        "solar": {
            "meta": hc.metadata("pv_plant_hail_v0"),
            "defaults": pv["defaults"],
            "stow_tilts_deg": list(STOW_TILTS_DEG),
            "stow_chances": list(STOW_CHANCES),
            "break_probability_knots": pv["break_probability"],
            "plant": solar,
        },
        "buildings": {
            "swiss": {
                "meta": hc.metadata("bld_hail_swiss_v0"),
                "damage_ratio": values(hc.bld_hail_swiss),
            },
            "roof": {
                "meta": hc.metadata("bld_hail_roof_v0"),
                "defaults": doc["curves"]["bld_hail_roof_v0"]["defaults"],
                "asphalt_laminated": values(hc.bld_hail_roof, roof_class="asphalt_laminated"),
                "asphalt_3tab": values(hc.bld_hail_roof, roof_class="asphalt_3tab"),
            },
        },
        "cars": {
            "swiss": {
                "meta": hc.metadata("car_hail_swiss_v0"),
                "damage_ratio": values(hc.car_hail_swiss),
            }
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache"))
    parser.add_argument("--events", type=Path, default=Path("data/storm-events/events.parquet"))
    parser.add_argument("--assets", type=Path, default=Path("data/assets"))
    parser.add_argument("--site", type=Path, default=Path("site/data/assets"))
    parser.add_argument(
        "--outlines-only",
        action="store_true",
        help="refresh only the OpenStreetMap outlines in the committed plants_detail.json "
        "(display only; needs no built outputs)",
    )
    args = parser.parse_args(argv)
    if args.outlines_only:
        names = {
            p["id"]: p["name"]
            for p in json.loads((args.site / "plants.json").read_text())["plants"]
        }
        path = args.site / "plants_detail.json"
        detail = refresh_outlines(json.loads(path.read_text()), names)
        write_json_atomic(path, detail)
        shown = sum(d["outline_source"] == "OpenStreetMap" for d in detail.values())
        print(f"plants_detail.json: {shown} OpenStreetMap outlines drawn")
        return 0
    payload, detail = build(args.cache, args.events, args.assets, args.site)
    write_json_atomic(args.site / "plants.json", payload)
    write_json_atomic(args.site / "plants_detail.json", detail)
    write_json_atomic(args.site / "curves.json", curves_payload(payload["v1"]))
    for m in payload["measures"]:
        print(f"{m['id']}: breaks {m['breaks']} {m['unit']}")
    sizes = [
        (args.site / n).stat().st_size // 1024
        for n in ("plants.json", "plants_detail.json", "curves.json")
    ]
    print(
        f"{len(payload['plants'])} plants; plants.json {sizes[0]} KB, detail {sizes[1]} KB, "
        f"curves {sizes[2]} KB"
    )
    t = payload["totals"]
    print(
        f"expected annual loss: v1 (radar) ${t['v1_usd'] / 1e6:,.1f} M, v0 on the same radar "
        f"events ${t['v0r_usd'] / 1e6:,.1f} M, composite ${t['comp_usd'] / 1e6:,.1f} M; "
        f"v0 from reports ${t['loss_usd'] / 1e6:,.1f} M as reported"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
