"""W4: the citywide table ``flood_nyc_buildings`` and its release files (WR-9 to WR-12).

    python -m flood_lab.citywide.table [--tag flood-nyc-v0.1] [--out data/release/<tag>]

Joins W1 to W3 and W6 into one row per building of the "my building" page's records and writes,
into ``data/release/<tag>/`` (git-ignored; release assets, never committed):

- ``flood_nyc_buildings.parquet`` and ``.csv``: the table (``COLUMNS``, requirements section 7);
- ``meta.json``: tag, commit, crc-sdk and crc-framework versions, frequency sets, class 2 depth,
  rate and lives, labels (section 8), counts, sources with their checksums;
- ``measures.csv``: the measure costs for display (section 6);
- ``detailed_unjoined.csv``: the Brooklyn study buildings that did not join by BIN (W6);
- ``DATA_CARD.md``: the data card (``flood_lab.data_cards.release_card``), also the release notes.

Reads the committed page records and curves, F6's committed files, and from the cache the city's
building elevation table, PLUTO floor area (``sources.citywide.fetch_pluto_area``), the 2020 NTAs
and the Brooklyn footprints.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
import time
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from lab_common import PINNED
from lab_common.io import write_text_atomic

from .. import cache, data_cards, paths
from ..risk import benefit_cost as bc
from ..sources import citywide
from . import engine, measures, tiers, value

TAG = "flood-nyc-v0.1"
RELEASE = paths.ROOT / "data" / "release"
NAME = "flood_nyc_buildings"
LABEL = (
    "Screening estimate from public data. Rain and storm tide only; no river flooding; still "
    "water, no waves. Not a quote, an appraisal or insurance advice."
)
TAIL_NOTE = (
    "Conservative: the Extreme map, used as the 1% rain tail, includes 2080s sea level and the "
    "City's composite modelling method (D-14)."
)
VALUE_NOTE = "Replacement value from Hazus unit costs, not market value (D-16)."
COAST_NOTE = (
    "Storm tide is a bathtub upper bound (still-water level less ground, no walls, no time for "
    "water to travel; MC-3); waves are left out, so in zone VE it can understate damage."
)
ADD_NOTE = "Rain and storm tide are separate estimates; do not add them."

SCEN = [engine.STEM[s] for s in engine.SCENARIOS]

#: requirements section 7, in order, with the dtype kind each column has ("str", "float",
#: "int", "bool")
_BASE: list[tuple[str, str]] = [
    ("bin", "str"),
    ("bbl", "str"),
    ("lat", "float"),
    ("lon", "float"),
    ("borough", "str"),
    ("nta2020", "str"),
    ("nta2020_name", "str"),
    ("occupancy", "str"),
    ("occupancy_source", "str"),
    ("occupancy_group", "str"),
    ("occupancy_group_source", "str"),
    ("storeys", "float"),
    ("storeys_source", "str"),
    ("basement", "str"),
    ("basement_source", "str"),
    ("ffh_m", "float"),
    ("ffh_source", "str"),
    ("curve_id", "str"),
    ("curve_source", "str"),
    ("floor_area_sqft", "float"),
    ("value_usd", "float"),
    ("value_source", "str"),
    ("value_why", "str"),
]
_RAIN = [
    (f"rain_{s}_{c}", k)
    for s in SCEN
    for c, k in (
        ("class", "int"),
        ("tidal", "bool"),
        ("depth_low_m", "float"),
        ("depth_high_m", "float"),
        ("ratio_low", "float"),
        ("ratio_high", "float"),
        ("why", "str"),
    )
]
_RAIN_YEAR = [
    ("rain_eal_ratio_low", "float"),
    ("rain_eal_ratio_high", "float"),
    ("rain_eal_ratio_low_atlas14", "float"),
    ("rain_eal_ratio_high_atlas14", "float"),
    ("rain_eal_ratio_high_class2_3ft", "float"),
    ("rain_class_carried", "bool"),
    ("rain_eal_why", "str"),
]
_COAST = [
    ("coast_area", "int"),
    ("coast_zone", "str"),
    ("coast_bfe_ft", "float"),
    ("coast_save_point", "str"),
    ("coast_save_point_m", "float"),
    ("coast_curve_id", "str"),
    ("coast_curve_table", "str"),
    ("coast_eal_ratio", "float"),
    ("coast_eal_ratio_high", "float"),
    ("coast_ratio_10", "float"),
    ("coast_ratio_100", "float"),
    ("coast_ratio_500", "float"),
    ("coast_ve_flag", "bool"),
    ("coast_why", "str"),
]
_MEASURE = [
    (f"measure_{m}_{c}", k)
    for m in ("fill", "dfp3ft")
    for c, k in (
        ("applies", "bool"),
        ("damage_carried", "bool"),
        ("avoided_eal_ratio_low", "float"),
        ("avoided_eal_ratio_high", "float"),
        ("avoided_coast_eal_ratio", "float"),
    )
]
RATIO_COLUMNS = [c for c, _ in _RAIN + _RAIN_YEAR + _COAST + _MEASURE if "_ratio" in c]


def usd_name(ratio_column: str) -> str:
    """The dollar twin of a ratio column: ratio x value_usd."""
    if ratio_column.startswith("measure_"):
        m = ratio_column.replace("_ratio_low", "").replace("_ratio_high", "_high")
        return m.replace("_ratio", "") + "_usd"
    return ratio_column.replace("_ratio", "") + "_usd"


def break_even_name(measure: str, end: str) -> str:
    return {
        "low": f"measure_{measure}_break_even_usd",
        "high": f"measure_{measure}_break_even_high_usd",
        "coast": f"measure_{measure}_coast_break_even_usd",
    }[end]


_USD = [(usd_name(c), "float") for c in RATIO_COLUMNS]
_BREAK_EVEN = [
    (break_even_name(m, e), "float") for m in ("fill", "dfp3ft") for e in ("low", "high", "coast")
]
_TIER = [
    ("tier", "str"),
    ("detailed_eal_usd", "float"),
    ("detailed_value_usd", "float"),
    ("detailed_why", "str"),
    ("release", "str"),
]
COLUMNS: list[tuple[str, str]] = (
    _BASE + _RAIN + _RAIN_YEAR + _COAST + _MEASURE + _USD + _BREAK_EVEN + _TIER
)


def _commit() -> str:
    try:
        out = subprocess.run(  # noqa: S603
            ["git", "rev-parse", "HEAD"],  # noqa: S607
            cwd=paths.ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _dirty() -> bool:
    out = subprocess.run(  # noqa: S603
        ["git", "status", "--porcelain", "--untracked-files=no"],  # noqa: S607
        cwd=paths.ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return bool(out.stdout.strip())


def _sources(records: pd.DataFrame) -> pd.DataFrame:
    """The ``*_source`` columns from the record codes (``page_mine.compact``)."""
    out = pd.DataFrame(index=records.index)
    cls = records["cls"].fillna("")
    out["occupancy_source"] = np.where(
        records["occ"] != "", "PLUTO building class " + cls + " (FAST/Hazus rule A-2)", ""
    )
    out["occupancy_group_source"] = np.where(records["occ"] != "", "Hazus class prefix", "")
    st = records["st"].notna()
    out["storeys_source"] = np.where(
        st & (records["stl"] == 1),
        "PLUTO floors of the lot's tallest building",
        np.where(st, "PLUTO floors", ""),
    )
    bsp = records["bsp"].fillna("")
    out["basement_source"] = np.where(
        bsp != "",
        "PLUTO basement code " + bsp,
        np.where(records["bs"] != "", "city subgrade flag (bsin-59hv)", ""),
    )
    return out


def build(root: Path, tag: str = TAG) -> tuple[pd.DataFrame, dict[str, Any], pd.DataFrame]:
    t0 = time.time()
    commit = _commit()  # the code that runs is the code at the start
    clock: dict[str, float] = {}
    recs = engine.read_records()
    curves = engine.read_curves()
    storm = engine.rain_per_storm(recs, curves)
    year = engine.rain_per_year(storm)
    clock["rain_s"] = round(time.time() - t0, 1)
    coast = engine.coast_per_year(recs, curves)
    clock["coast_s"] = round(time.time() - t0 - clock["rain_s"], 1)
    meas = measures.run(recs, year, coast, curves)
    clock["measures_s"] = round(time.time() - t0 - clock["rain_s"] - clock["coast_s"], 1)

    bes, bes_query = citywide.read_bes(root)
    pts = value.city_points(bes)
    lots, area_query = citywide.read_pluto_area(root)
    shares = value.footprint_shares(root / value.FOOTPRINTS)
    area, split, area_why = value.floor_area(
        recs["bin"], recs["bbl"], lots, pts["bbl"].value_counts(), shares
    )
    worth, worth_why = value.values(recs["occ"], recs["st"], recs["bs"], area)
    lat = pts["latitude"].reindex(recs["bin"].to_numpy()).to_numpy(float)
    lon = pts["longitude"].reindex(recs["bin"].to_numpy()).to_numpy(float)
    nta_code, nta_name = value.nta(lat, lon, root / value.NTA)
    detailed = tiers.read_detailed()
    tier, unjoined = tiers.join(recs["bin"], detailed, set(pts.index))

    t = pd.DataFrame(index=recs.index)
    t["bin"] = recs["bin"]
    t["bbl"] = recs["bbl"]
    t["lat"], t["lon"] = lat, lon
    t["borough"] = value.borough(recs["bbl"])
    t["nta2020"], t["nta2020_name"] = nta_code, nta_name
    t["occupancy"] = recs["occ"]
    t["occupancy_group"] = engine.occupancy_group(recs["occ"])
    t["storeys"] = recs["st"]
    t["basement"] = recs["bs"]
    t["ffh_m"] = storm["ffh_m"]
    t["ffh_source"] = np.where(
        storm["ffh_m"].notna(), "city table: lowest floor less ground (bsin-59hv)", ""
    )
    t["curve_id"] = storm["curve_id"]
    t["curve_source"] = np.where(
        storm["curve_id"] != "",
        "FEMA FAST riverine assignment (Hazus 4.0), " + storm["soid"],
        storm["curve_why"],
    )
    t = t.join(_sources(recs))
    t["floor_area_sqft"] = area
    t["value_usd"] = worth
    has = np.isfinite(worth)
    t["value_source"] = np.where(
        has, np.where(split, value.VALUE_SOURCE + value.SPLIT_NOTE, value.VALUE_SOURCE), ""
    )
    why = np.where(worth_why != "", worth_why, area_why)
    t["value_why"] = np.where(has, "", why)
    for c in storm.columns:
        if c.startswith("rain_"):
            t[c] = storm[c]
    t = t.join(year).join(coast.drop(columns=[], errors="ignore")).join(meas)
    v = t["value_usd"].to_numpy(float)
    for c in RATIO_COLUMNS:
        t[usd_name(c)] = t[c].to_numpy(float) * v
    for m in measures.MEASURES:
        a = measures.annuity(m)
        t[break_even_name(m.name, "low")] = t[f"measure_{m.name}_avoided_eal_usd"] * a
        t[break_even_name(m.name, "high")] = t[f"measure_{m.name}_avoided_eal_high_usd"] * a
        t[break_even_name(m.name, "coast")] = t[f"measure_{m.name}_avoided_coast_eal_usd"] * a
    for c in ("tier", "detailed_eal_usd", "detailed_value_usd", "detailed_why"):
        t[c] = tier[c]
    t["release"] = tag
    t = conform(t)

    meta = metadata(t, tag, unjoined, bes_query, area_query, clock)
    meta["detailed_tier"] = tiers.summary(detailed, unjoined)
    meta["commit"] = commit
    return t, meta, unjoined


def conform(t: pd.DataFrame) -> pd.DataFrame:
    """Columns in ``COLUMNS`` order with their kinds."""
    out = pd.DataFrame(index=t.index)
    for c, kind in COLUMNS:
        x = t[c]
        if kind == "str":
            out[c] = x.fillna("").astype(str)
        elif kind == "float":
            out[c] = pd.to_numeric(x, errors="coerce").astype("float64")
        elif kind == "int":
            out[c] = x.astype("int64")
        else:
            out[c] = x.astype(bool)
    return out.reset_index(drop=True)


def _counts(s: pd.Series) -> dict[str, int]:
    return {str(k): int(v) for k, v in s.value_counts().items()}


def _sum(t: pd.DataFrame, c: str) -> float:
    return round(float(t[c].sum()), 0)


def metadata(
    t: pd.DataFrame,
    tag: str,
    unjoined: pd.DataFrame,
    bes_query: dict,
    area_query: dict,
    clock: dict[str, float],
) -> dict[str, Any]:
    def freq(fs: engine.FrequencySet) -> list[dict[str, Any]]:
        return [
            {"scenario": p.scenario, "aep": p.aep, "tag": p.tag, "source": p.source}
            for p in fs.points
        ]

    groups = ["residential", "commercial", "industrial", "other", ""]
    by_group = {}
    for g in groups:
        h = t["occupancy_group"] == g
        by_group[g or "unknown"] = {
            "buildings": int(h.sum()),
            "with_value": int((h & t["value_usd"].notna()).sum()),
            "rain_eal_low_usd": _sum(t[h], "rain_eal_low_usd"),
            "rain_eal_high_usd": _sum(t[h], "rain_eal_high_usd"),
            "rain_eal_low_atlas14_usd": _sum(t[h], "rain_eal_low_atlas14_usd"),
            "rain_eal_high_atlas14_usd": _sum(t[h], "rain_eal_high_atlas14_usd"),
            "coast_eal_usd": _sum(t[h], "coast_eal_usd"),
        }
    measures_meta = {}
    for m in measures.MEASURES:
        be = t[break_even_name(m.name, "low")]
        pos = be > 0
        measures_meta[m.name] = {
            "title": m.title,
            "scope": m.scope,
            "life_years": {"main": m.life.main, "low": m.life.low, "high": m.life.high},
            "life_tag": "P",
            "life_note": m.life_note,
            "rate": measures.RATE,
            "rate_label": bc.RATE_LABEL[measures.RATE],
            "annuity_factor": measures.annuity(m),
            "applies": int(t[f"measure_{m.name}_applies"].sum()),
            "avoided_rain_eal_positive": int(pos.sum()),
            "median_break_even_usd_low": round(float(be[pos].median()), 0) if pos.any() else None,
            "median_break_even_usd_low_by_group": {
                (g or "unknown"): round(float(be[pos & (t["occupancy_group"] == g)].median()), 0)
                for g in groups
                if (pos & (t["occupancy_group"] == g)).any()
            },
            "damage_carried": int(t[f"measure_{m.name}_damage_carried"].sum()),
        }
    wet_rain = t["rain_eal_ratio_low"].notna()
    return {
        "name": NAME,
        "release": tag,
        "commit": _commit(),
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "versions": {
            "crc-sdk": version("crc-sdk"),
            "crc-framework": version("crc-framework"),
            "pinned": PINNED,
        },
        "labels": [LABEL, TAIL_NOTE, VALUE_NOTE, COAST_NOTE, ADD_NOTE],
        "rules": {
            "loss_rules": "docs/flood/loss-rules.md BD-1 to BD-6",
            "page_rules": "page_mine M-1 to M-4, page_mine_coastal MC-1 to MC-5",
            "amendments": "docs/flood/reports/W0-inspect.md A-1 to A-9",
            "rain_through_crc": True,
        },
        "frequency_sets": {fs.name: freq(fs) for fs in engine.FREQUENCY_SETS},
        "class_depth_m": {
            "1": [4 * 0.0254, 12 * 0.0254],
            "2": [12 * 0.0254, engine.CLASS2_HIGH_M],
            "2_high_tag": "P",
            "2_high_sensitivity_m": engine.CLASS2_HIGH_SENS_M,
        },
        "wet_m": engine.WET_M,
        "measures": measures_meta,
        "counts": {
            "buildings": len(t),
            "rain_eal_figure": int(wet_rain.sum()),
            "rain_eal_positive": int((t["rain_eal_ratio_low"] > 0).sum()),
            "rain_eal_without": _counts(t.loc[~wet_rain, "rain_eal_why"]),
            "rain_class_carried": int(t["rain_class_carried"].sum()),
            "coastal": int((t["coast_area"] > 0).sum()),
            "coast_eal_figure": int(t["coast_eal_ratio"].notna().sum()),
            "coast_eal_without": _counts(
                t.loc[(t["coast_area"] > 0) & t["coast_eal_ratio"].isna(), "coast_why"]
            ),
            "coast_ve": int(t["coast_ve_flag"].sum()),
            "with_value": int(t["value_usd"].notna().sum()),
            "value_without": _counts(t.loc[t["value_usd"].isna(), "value_why"]),
            "value_split_by_footprint": int(t["value_source"].str.endswith(value.SPLIT_NOTE).sum()),
            "tier": _counts(t["tier"]),
            "detailed_unjoined": len(unjoined),
            "detailed_unjoined_reasons": _counts(unjoined["reason"]),
            "by_group": by_group,
            "by_borough": _counts(t["borough"].replace("", "unknown")),
            "nta_missing": int((t["nta2020"] == "").sum()),
        },
        "totals_usd": {
            c: _sum(t, c)
            for c in (
                "rain_eal_low_usd",
                "rain_eal_high_usd",
                "rain_eal_high_class2_3ft_usd",
                "rain_eal_low_atlas14_usd",
                "rain_eal_high_atlas14_usd",
                "coast_eal_usd",
                "coast_eal_high_usd",
                "detailed_eal_usd",
            )
        },
        "timing_s": clock,
        "sources": {
            "site/flood/data/mine": "page records, curves.json, coastal levels (committed)",
            "site/flood/data/f6/buildings.csv": "Brooklyn study EAL (F6, committed)",
            "bsin-59hv": {
                "rows": bes_query["rows"],
                "fetched_at": bes_query["files"][0]["fetched_at"],
                "sha256": [f["sha256"] for f in bes_query["files"]],
            },
            "64uk-42ks (bldgarea)": {
                "columns": area_query["columns"],
                "rows": area_query["rows"],
                "urls": [f["url"] for f in area_query["files"]],
                "fetched_at": area_query["files"][0]["fetched_at"],
                "sha256": [f["sha256"] for f in area_query["files"]],
            },
            "9nt8-h7nd": "2020 NTAs (DCP), data/cache/flood/nyc-nta-2020/nta2020.geojson",
            "5zhs-2jue": "building footprints, Brooklyn box only (footprint shares)",
        },
    }


def _atomic_bytes(path: Path, write) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
    os.close(fd)
    try:
        write(tmp)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write(out: Path, t: pd.DataFrame, meta: dict[str, Any], unjoined: pd.DataFrame) -> list[Path]:
    files = [
        out / f"{NAME}.parquet",
        out / f"{NAME}.csv",
        out / "meta.json",
        out / "measures.csv",
        out / "detailed_unjoined.csv",
        out / "DATA_CARD.md",
    ]
    _atomic_bytes(files[0], lambda p: t.to_parquet(p, index=False))
    _atomic_bytes(files[1], lambda p: t.to_csv(p, index=False))
    write_text_atomic(files[2], json.dumps(meta, indent=1, default=str) + "\n")
    write_text_atomic(files[3], measures.costs_csv())
    write_text_atomic(files[4], unjoined.to_csv(index=False))
    write_text_atomic(files[5], data_cards.release_card(meta, COLUMNS))
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", default=TAG)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--fetch", action="store_true", help="fetch PLUTO floor area first")
    parser.add_argument(
        "--require-clean", action="store_true", help="refuse to run with uncommitted changes"
    )
    args = parser.parse_args(argv)
    if args.require_clean and _dirty():
        print("refused: the working tree has uncommitted changes (WR-11)")
        return 2
    root = cache.root()
    if args.fetch:
        citywide.fetch_pluto_area(root)
    t, meta, unjoined = build(root, args.tag)
    out = args.out or RELEASE / args.tag
    for f in write(out, t, meta, unjoined):
        print(f"{f.relative_to(paths.ROOT) if f.is_relative_to(paths.ROOT) else f}")
    print(json.dumps(meta["totals_usd"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


SKILL_COLUMNS = paths.ROOT / ".agents" / "skills" / "nyc-flood-building-cost" / "reference"


def columns_markdown() -> str:
    """``reference/columns.md`` of the skill, generated from ``COLUMNS``."""
    lines = [
        "<!-- generated from flood_lab.citywide.table.COLUMNS; do not edit -->",
        "",
        f"# Columns of {NAME} ({TAG})",
        "",
        "Empty means not available, never 0. `*_usd` = the ratio column of the same name x "
        "`value_usd`. Scenarios: " + ", ".join(f"`{s}`" for s in SCEN) + ".",
        "",
        "| Column | Kind |",
        "| --- | --- |",
    ]
    lines += [f"| `{c}` | {k} |" for c, k in COLUMNS]
    return "\n".join(lines) + "\n"
