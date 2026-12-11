"""Data of the citywide map page (site/citywide/): neighbourhood figures and building dots.

``python -m flood_lab.page_citywide`` reads the citywide release table
(``flood_nyc_buildings.parquet`` and ``meta.json`` of a release built by
``flood_lab.citywide.table``) and the City's 2020 Neighborhood Tabulation Areas, and
writes under ``site/citywide/data/``:

- ``nta.geojson``: one feature per NTA, its outline simplified, with the figures below;
- ``meta.json``: the release it was made from, its labels and city totals, and per NTA the
  bounding box and the name of its building file;
- ``b/<nta>.json``: the buildings of one NTA as columns (dots on the map at street zoom).

Transformation statement:

1. Outlines: the NTA polygons as the City publishes them, simplified in EPSG:2263 (Douglas-Peucker,
   topology kept) with tolerance ``TOLERANCE_M`` metres, moved to EPSG:4326 and rounded to
   ``DECIMALS`` decimals. NTAs with no building in the table keep their outline and get zero counts.
2. Neighbourhood figures are sums, counts and medians over the table's rows with that ``nta2020``;
   nothing is recomputed. A sum skips rows without a figure (the reason is in a ``*_why``
   column).
   - ``rain_low``, ``rain_high``, ``rain_low_a14``, ``rain_high_a14``: sums of ``rain_eal_*_usd``.
   - ``value``: sum of ``value_usd`` over rows with a rain figure; ``share_low`` and
     ``share_high`` are rain loss a year per $1,000 of that value.
   - ``wet_moderate``: buildings with ``rain_moderate_current_class`` 1 or 2 (the City's moderate
     storm, current sea level); ``wet_extreme``: the same for the Extreme 2080 map.
   - ``fill_n``: homes where basement fill avoids rain loss (``measure_fill_avoided_eal_usd`` > 0);
     ``fill_median``: the median of ``measure_fill_break_even_usd`` over those homes (none below
     ``FILL_MIN_HOMES`` homes: too few to state a median).
   - ``fema1``, ``fema02``: buildings in FEMA's preliminary 1% and 0.2% annual-chance areas
     (``coast_area`` 1 and 2). Storm tide is given as counts only: its dollar figures are a bathtub
     upper bound (release label), not a loss to map.
3. Building dots: per building ``lon``, ``lat`` (``DECIMALS`` decimals), ``bin``, occupancy group,
   rain classes (moderate current, extreme 2080), rain loss a year low and high (whole dollars, null
   without a figure), ``coast_area`` and the fill break-even (whole dollars, null when fill does not
   avoid rain loss). Buildings without an NTA (``meta.json`` counts them) get no dot.
4. Files of a previous run that this run did not write are removed.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from lab_common.io import write_text_atomic

from . import paths

RELEASE = paths.ROOT / "data" / "release" / "flood-nyc-v0.1"
NTA = paths.ROOT / "data" / "cache" / "flood" / "nyc-nta-2020" / "nta2020.geojson"
OUT = paths.ROOT / "site" / "citywide" / "data"
TOLERANCE_M = 15.0
DECIMALS = 5
FILL_MIN_HOMES = 10
GROUPS = ["residential", "commercial", "industrial", "other", "unknown"]

COLUMNS = [
    "bin",
    "lat",
    "lon",
    "nta2020",
    "occupancy_group",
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


def _num(x: Any) -> float | None:
    """A float, or None for a missing value."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else x


def _whole(x: Any) -> int | None:
    v = _num(x)
    return None if v is None else int(round(v))


def neighbourhoods(t: pd.DataFrame) -> pd.DataFrame:
    """Neighbourhood figures (statement step 2), one row per ``nta2020``."""
    t = t[t["nta2020"] != ""].copy()
    has_rain = t["rain_eal_low_usd"].notna()
    t["value_rain"] = t["value_usd"].where(has_rain)
    fill = t["measure_fill_avoided_eal_usd"].fillna(0) > 0
    t["fill_be"] = t["measure_fill_break_even_usd"].where(fill)
    g = t.groupby("nta2020")
    out = pd.DataFrame(
        {
            "buildings": g.size(),
            "rain_low": g["rain_eal_low_usd"].sum(),
            "rain_high": g["rain_eal_high_usd"].sum(),
            "rain_low_a14": g["rain_eal_low_atlas14_usd"].sum(),
            "rain_high_a14": g["rain_eal_high_atlas14_usd"].sum(),
            "value": g["value_rain"].sum(),
            "wet_moderate": g["rain_moderate_current_class"].apply(lambda s: int((s >= 1).sum())),
            "wet_extreme": g["rain_extreme_2080_class"].apply(lambda s: int((s >= 1).sum())),
            "fill_n": g["fill_be"].count(),
            "fill_median": g["fill_be"].median(),
            "fema1": g["coast_area"].apply(lambda s: int((s == 1).sum())),
            "fema02": g["coast_area"].apply(lambda s: int((s == 2).sum())),
        }
    )
    out.loc[out["fill_n"] < FILL_MIN_HOMES, "fill_median"] = float("nan")
    for k in ("low", "high"):
        out[f"share_{k}"] = (out[f"rain_{k}"] / out["value"] * 1000).where(out["value"] > 0)
    return out


def outlines(nta_path: Path) -> gpd.GeoDataFrame:
    """NTA outlines (statement step 1)."""
    g = gpd.read_file(nta_path)[["nta2020", "ntaname", "boroname", "geometry"]]
    g = g.to_crs(2263)
    g["geometry"] = g.geometry.simplify(TOLERANCE_M / 0.3048006096, preserve_topology=True)
    g = g.to_crs(4326)
    g["geometry"] = g.geometry.set_precision(10**-DECIMALS)
    return g[~g.geometry.is_empty]


def build(release: Path, nta_path: Path, out: Path) -> dict[str, Any]:
    meta = json.loads((release / "meta.json").read_text(encoding="utf-8"))
    t = pd.read_parquet(release / "flood_nyc_buildings.parquet", columns=COLUMNS)
    figs = neighbourhoods(t)
    shapes = outlines(nta_path)

    features, ntas = [], {}
    for row in shapes.sort_values("nta2020").itertuples():
        code = row.nta2020
        f = figs.loc[code] if code in figs.index else None
        props: dict[str, Any] = {"nta": code, "name": row.ntaname, "borough": row.boroname}
        for k in ("buildings", "wet_moderate", "wet_extreme", "fill_n", "fema1", "fema02"):
            props[k] = int(f[k]) if f is not None else 0
        for k in ("rain_low", "rain_high", "rain_low_a14", "rain_high_a14", "value", "fill_median"):
            props[k] = _whole(f[k]) if f is not None else None
        for k in ("share_low", "share_high"):
            v = _num(f[k]) if f is not None else None
            props[k] = None if v is None else round(v, 3)
        features.append(
            {"type": "Feature", "properties": props, "geometry": row.geometry.__geo_interface__}
        )
        minx, miny, maxx, maxy = row.geometry.bounds
        ntas[code] = {
            "name": row.ntaname,
            "borough": row.boroname,
            "bbox": [minx, miny, maxx, maxy],
            "buildings": props["buildings"],
        }

    (out / "b").mkdir(parents=True, exist_ok=True)
    written = {"nta.geojson", "meta.json"}
    gidx = {g: i for i, g in enumerate(GROUPS)}
    fill = t["measure_fill_avoided_eal_usd"].fillna(0) > 0
    t = t.assign(fill_be=t["measure_fill_break_even_usd"].where(fill))
    sizes = 0
    for code, b in t[t["nta2020"] != ""].groupby("nta2020"):
        cols = {
            "lon": [round(float(v), DECIMALS) for v in b["lon"]],
            "lat": [round(float(v), DECIMALS) for v in b["lat"]],
            "bin": [str(v) for v in b["bin"]],
            "group": [gidx.get(v, len(GROUPS) - 1) for v in b["occupancy_group"]],
            "cls_mod": [int(v) for v in b["rain_moderate_current_class"]],
            "cls_ext": [int(v) for v in b["rain_extreme_2080_class"]],
            "rain_low": [_whole(v) for v in b["rain_eal_low_usd"]],
            "rain_high": [_whole(v) for v in b["rain_eal_high_usd"]],
            "coast": [int(v) for v in b["coast_area"]],
            "fill_be": [_whole(v) for v in b["fill_be"]],
        }
        text = json.dumps(cols, separators=(",", ":")) + "\n"
        write_text_atomic(out / "b" / f"{code}.json", text)
        written.add(f"b/{code}.json")
        sizes += len(text)
        if code in ntas:
            ntas[code]["file"] = f"b/{code}.json"

    geo = {"type": "FeatureCollection", "features": features}
    geo_text = json.dumps(geo, separators=(",", ":")) + "\n"
    write_text_atomic(out / "nta.geojson", geo_text)

    page_meta = {
        "release": meta["release"],
        "commit": meta["commit"],
        "built_at": meta["built_at"],
        "versions": meta["versions"],
        "labels": meta["labels"],
        "totals_usd": {
            k: meta["totals_usd"][k]
            for k in (
                "rain_eal_low_usd",
                "rain_eal_high_usd",
                "rain_eal_low_atlas14_usd",
                "rain_eal_high_atlas14_usd",
            )
        },
        "counts": {
            "buildings": meta["counts"]["buildings"],
            "by_borough": meta["counts"]["by_borough"],
            "nta_missing": meta["counts"]["nta_missing"],
            "rain_eal_positive": meta["counts"]["rain_eal_positive"],
            "coastal": meta["counts"]["coastal"],
            "fill_homes": int(fill.sum()),
            "fill_median_usd": _whole(t["fill_be"].median()),
        },
        "groups": GROUPS,
        "statement": {
            "tolerance_m": TOLERANCE_M,
            "decimals": DECIMALS,
            "fill_min_homes": FILL_MIN_HOMES,
        },
        "ntas": ntas,
        "bytes": {"nta.geojson": len(geo_text), "buildings": sizes},
    }
    write_text_atomic(out / "meta.json", json.dumps(page_meta, indent=1, ensure_ascii=False) + "\n")

    for p in out.rglob("*.json*"):
        if p.relative_to(out).as_posix() not in written:
            p.unlink()
    return page_meta


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--release",
        type=Path,
        default=RELEASE,
        help="release folder (meta.json and the Parquet table)",
    )
    parser.add_argument(
        "--nta", type=Path, default=NTA, help="2020 NTA GeoJSON (NYC Open Data 9nt8-h7nd)"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    a = parser.parse_args(argv)
    m = build(a.release, a.nta, a.out)
    print(
        json.dumps({"release": m["release"], "counts": m["counts"], "bytes": m["bytes"]}, indent=1)
    )


if __name__ == "__main__":
    main()
