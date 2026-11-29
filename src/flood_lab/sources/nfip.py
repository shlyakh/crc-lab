"""NFIP redacted claims of Kings County with the DELUGE claim-date rule (F8: FT5).

Transformation statement:

1. The rows come from OpenFEMA's "NFIP Redacted Claims" version 3, entity ``NfipClaims``
   (``ENDPOINT``; facts ``nfip-redacted-claims``). ``fetch`` asks for every claim with
   ``state eq 'NY'``, ``countyCode`` equal to the county (Kings, ``36047``) and ``dateOfLoss`` in
   the window (first day 00:00 inclusive, the day after the last exclusive), ordered by
   ``dateOfLoss,id``, with ``$count=true``, in pages of ``PAGE`` rows (``$top``/``$skip``). Each
   page is kept as returned under ``nfip/f8/<name>/page_<n>.json``; ``query.json`` holds the
   endpoint, the filter, every address asked, the time fetched, bytes and sha256 of each page,
   the ``metadata.count`` the API reported and the rows received. The two must be equal, or the
   fetch is refused. The ``asOfDate`` values seen are recorded. Paging does not trust a size
   limit: the next ``$skip`` is the number of rows received so far, until the count is reached.
2. ``dateOfLoss`` is written as ``YYYY-MM-DDT00:00:00.000Z``. The field is the "Date on which
   water first entered the insured building", and a time that is not specified defaults to
   ``T00:00:00.000Z`` (facts ``nfip-redacted-claims``, ``fields``): it is a calendar day, not an
   instant. The day is read as the ten characters written, never converted from UTC to New York
   time (which would move every claim to the day before). A value with another time is refused.
3. A claim is placed by its ``censusGeoid`` (12 digits, a census block group), never by its
   coordinates, which are rounded to 0.1 degree (requirements section 14, NFIP row). The block
   group polygons of the county come from the Census Bureau's TIGERweb map service, vintages 2010
   and 2020 (``census-block-groups``, kept as returned under ``census-block-groups/``). Neither
   vintage holds every Kings geoid of the 2016-2025 claims (the claims mix the two, at any date;
   ``summary.json`` counts them). A geoid is looked up in 2020 first, then in 2010 [P]
   (``LOOKUP_ORDER``); for the geoids in both, the placement of step 4 was checked to agree under
   either vintage (``vintage_agreement``). TIGERweb polygons are the full block groups, water
   included where a block group has water.
4. In the study area [P]: a claim is in the study area when the representative point of its
   block group (shapely ``representative_point``, computed in EPSG:32618 and given in lon/lat)
   lies inside the study area polygon (``site/flood/data/study_area.geojson``). The count of
   claims whose block group merely intersects the study area is reported as context, with each
   block group's overlapping area and the share of it inside.
5. The DELUGE claim-date rule (facts ``deluge-claim-date-rule``, ``rule_text``; Kawakami et al.
   2026, arXiv 2607.16050, a preprint not peer reviewed). ``rain`` is the daily maximum hourly
   AORC v1.1 rainfall (mm) at the block group's representative point, nearest pixel, by New York
   day (``triggers.rain.daily_max_hourly_at_points``). For a claim of day d: kept if rain(d)
   exceeds ``THRESHOLD_MM`` (strictly: 10.0 is not kept); otherwise the day of d-3..d+3 with the
   largest value; moved to it if that exceeds the threshold; otherwise dropped. Ties [P]: the
   day nearest d, and of two equally near the earlier. A claim whose day, or a day of whose window
   (when the window is needed), has no complete AORC day is "not judged", never kept or dropped.
   The AORC record of the F4 store ends with the hour stamped 2025-12-31 23:00 UTC, so New York
   day 2025-12-31 is incomplete and is not judged; a claim with no block group point has no rain
   and is not judged either.

Claims exist only where a policy was held and a claim filed; no claim is not no flood.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
import urllib.parse
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from flood_lab import paths
from lab_common.io import write_json_atomic, write_text_atomic

ENDPOINT = "https://www.fema.gov/api/open/v3/NfipClaims"
ENTITY = "NfipClaims"
FOLDER = "nfip/f8"
PAGE = 1000
#: at least this long between two requests, s
PAUSE_S = 1.1
USER_AGENT = "flood-lab/0.1"
COUNTY = "36047"
WINDOW = ("2016-01-01", "2025-12-31")
NAME = "kings-2016-2025"
MIDNIGHT = "T00:00:00.000Z"
COLUMNS = [
    "id",
    "dateOfLoss",
    "censusGeoid",
    "causeOfDamage",
    "state",
    "countyCode",
    "ratedFloodZone",
    "netBuildingPaymentAmount",
    "netContentsPaymentAmount",
    "buildingDamageAmount",
    "latitude",
    "longitude",
    "asOfDate",
]

#: TIGERweb block group layers by vintage (layer ids read from the services' listings)
TIGERWEB = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb"
BG_LAYERS = {
    "2010": f"{TIGERWEB}/tigerWMS_Census2010/MapServer/16",
    "2020": f"{TIGERWEB}/tigerWMS_Census2020/MapServer/8",
}
BG_FOLDER = "census-block-groups"
UTM = "EPSG:32618"
STUDY_AREA = paths.SITE / "data" / "study_area.geojson"

#: DELUGE rule (facts deluge-claim-date-rule, rule_text) [S]
THRESHOLD_MM = 10.0
WINDOW_DAYS = 3
OUTCOMES = ("kept", "moved", "dropped", "not judged")
#: the paper's Table 6, percent of claims, for the comparison (facts deluge-claim-date-rule)
PAPER_SHARES = {"kept": 81.1, "moved": 12.9, "dropped": 6.0}
PAPER_SHIFTS = {-3: 2.0, -2: 1.9, -1: 5.0, 0: 81.1, 1: 2.0, 2: 1.4, 3: 0.6}


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get(url: str) -> bytes:
    """One GET with curl, after a pause (one request at a time)."""
    for attempt in range(4):
        time.sleep(PAUSE_S)
        done = subprocess.run(  # noqa: S603
            ["curl", "-sS", "--fail", "--max-time", "300", "-A", USER_AGENT, url],  # noqa: S607
            capture_output=True,
            check=False,
        )
        if done.returncode == 0:
            return done.stdout
        if attempt == 3:
            raise OSError(f"curl {done.returncode}: {done.stderr.decode(errors='replace')}")
        time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def _write(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.replace(path)
    return hashlib.sha256(data).hexdigest()


def claims_filter(county: str = COUNTY, first: str = WINDOW[0], last: str = WINDOW[1]) -> str:
    """Statement step 1: the OData filter (last day inclusive: next day 00:00 exclusive)."""
    end = (date.fromisoformat(last) + timedelta(days=1)).isoformat()
    return (
        f"state eq 'NY' and countyCode eq '{county}' and "
        f"dateOfLoss ge '{first}T00:00:00.000z' and dateOfLoss lt '{end}T00:00:00.000z'"
    )


def claims_url(flt: str, skip: int, top: int = PAGE) -> str:
    params = {
        "$filter": flt,
        "$orderby": "dateOfLoss,id",
        "$count": "true",
        "$top": str(top),
        "$skip": str(skip),
    }
    return ENDPOINT + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def fetch(
    root: Path,
    county: str = COUNTY,
    first: str = WINDOW[0],
    last: str = WINDOW[1],
    name: str | None = None,
) -> dict[str, Any]:
    """Statement step 1, over the network: raw pages and ``query.json`` in ``nfip/f8/<name>/``."""
    name = name or (
        NAME if (county, first, last) == (COUNTY, *WINDOW) else f"{county}-{first}-{last}"
    )
    folder = root / FOLDER / name
    flt = claims_filter(county, first, last)
    pages: list[dict[str, Any]] = []
    received, count, as_of = 0, None, set()
    while count is None or received < count:
        url = claims_url(flt, received)
        data = _get(url)
        body = json.loads(data)
        rows = body.get(ENTITY)
        meta = body.get("metadata") or {}
        if not isinstance(rows, list) or "count" not in meta:
            raise ValueError(f"unexpected response at {url}")
        if count is not None and meta["count"] != count:
            raise ValueError(f"count changed during paging: {count} then {meta['count']}")
        count = int(meta["count"])
        page = f"page_{len(pages) + 1}.json"
        pages.append(
            {
                "file": page,
                "url": url,
                "skip": received,
                "top_asked": PAGE,
                "top_echoed": meta.get("top"),
                "rows": len(rows),
                "metadata_count": count,
                "rundate": meta.get("rundate"),
                "bytes": len(data),
                "sha256": _write(folder / page, data),
                "fetched_at": _now(),
            }
        )
        as_of |= {r.get("asOfDate") for r in rows}
        received += len(rows)
        if not rows:
            break
    ids = [r["id"] for p in pages for r in json.loads((folder / p["file"]).read_text())[ENTITY]]
    query = {
        "endpoint": ENDPOINT,
        "entity": ENTITY,
        "name": name,
        "county": county,
        "window_days": [first, last],
        "filter": flt,
        "orderby": "dateOfLoss,id",
        "page_size_asked": PAGE,
        "pages": pages,
        "metadata_count": count,
        "rows_received": received,
        "distinct_ids": len(set(ids)),
        "as_of_dates": sorted(a for a in as_of if a),
        "fetched_at": _now(),
    }
    _write(folder / "query.json", json.dumps(query, indent=1).encode())
    if received != count or len(set(ids)) != received:
        raise ValueError(
            f"refused: API count {count}, rows received {received}, distinct ids {len(set(ids))}"
        )
    return query


def query_record(root: Path, name: str) -> dict[str, Any]:
    return json.loads((root / FOLDER / name / "query.json").read_text())


def rows(root: Path, name: str) -> list[dict[str, Any]]:
    """Every cached claim row, as the API returned it, after checking the cache."""
    folder = root / FOLDER / name
    query = query_record(root, name)
    out: list[dict[str, Any]] = []
    for page in query["pages"]:
        data = (folder / page["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != page["sha256"]:
            raise ValueError(f"{page['file']}: checksum differs from query.json")
        out += json.loads(data)[ENTITY]
    if len(out) != query["metadata_count"]:
        raise ValueError(f"{len(out)} rows cached, API counted {query['metadata_count']}")
    return out


def table(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Statement step 2: one row per claim with the columns F8 uses; ``day`` is ``YYYY-MM-DD``."""
    frame = pd.DataFrame(rows).reindex(columns=COLUMNS)
    stamps = frame["dateOfLoss"].astype(str)
    bad = ~stamps.str.fullmatch(r"\d{4}-\d{2}-\d{2}" + MIDNIGHT.replace(".", r"\."))
    if bad.any():
        raise ValueError(f"dateOfLoss not at {MIDNIGHT}: {sorted(stamps[bad].unique())[:5]}")
    frame["dateOfLoss"] = stamps.str[:10]
    for col in ("censusGeoid", "causeOfDamage", "countyCode", "ratedFloodZone", "state"):
        frame[col] = frame[col].astype("string")
    for col in (
        "netBuildingPaymentAmount",
        "netContentsPaymentAmount",
        "buildingDamageAmount",
        "latitude",
        "longitude",
    ):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    return frame


def read(root: Path, name: str = NAME) -> pd.DataFrame:
    """The cached claims of ``fetch`` as a table (statement step 2)."""
    return table(rows(root, name))


# --- block groups (statement step 3) -------------------------------------------------------


def block_groups_url(vintage: str, county: str = COUNTY) -> str:
    params = {
        "where": f"STATE='{county[:2]}' AND COUNTY='{county[2:]}'",
        "outFields": "GEOID,STATE,COUNTY,TRACT,BLKGRP,AREALAND,AREAWATER",
        "returnGeometry": "true",
        "outSR": "4326",
        "orderByFields": "GEOID",
        "f": "geojson",
    }
    return BG_LAYERS[vintage] + "/query?" + urllib.parse.urlencode(params)


def fetch_block_groups(root: Path, vintage: str, county: str = COUNTY) -> dict[str, Any]:
    """Block group polygons of one county and vintage from TIGERweb, kept as returned."""
    folder = root / BG_FOLDER
    url = block_groups_url(vintage, county)
    data = _get(url)
    body = json.loads(data)
    if body.get("type") != "FeatureCollection":
        raise ValueError(f"not a FeatureCollection from {url}: {str(body)[:300]}")
    if body.get("exceededTransferLimit") or (body.get("properties") or {}).get(
        "exceededTransferLimit"
    ):
        raise ValueError(f"transfer limit exceeded at {url}")
    file = f"bg{vintage}_{county}.geojson"
    record = {
        "layer": BG_LAYERS[vintage],
        "vintage": vintage,
        "county": county,
        "url": url,
        "file": file,
        "features": len(body["features"]),
        "bytes": len(data),
        "sha256": _write(folder / file, data),
        "fetched_at": _now(),
    }
    _write(folder / f"bg{vintage}_{county}.query.json", json.dumps(record, indent=1).encode())
    return record


def read_block_groups(root: Path, vintage: str, county: str = COUNTY):
    """The cached polygons as a GeoDataFrame in EPSG:4326, after checking the checksum."""
    import geopandas as gpd

    folder = root / BG_FOLDER
    record = json.loads((folder / f"bg{vintage}_{county}.query.json").read_text())
    data = (folder / record["file"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"{record['file']}: checksum differs")
    frame = gpd.read_file(folder / record["file"])
    frame = frame.set_crs("EPSG:4326", allow_override=True)
    frame["GEOID"] = frame["GEOID"].astype(str)
    return frame


def vintage_match(geoids: pd.Series, by_vintage: dict[str, set[str]]) -> dict[str, Any]:
    """How many distinct claim geoids each vintage holds; the vintage that holds all, if any."""
    distinct = sorted(set(geoids.dropna().astype(str)))
    out: dict[str, Any] = {"distinct_geoids": len(distinct), "vintages": {}}
    for vintage, known in by_vintage.items():
        missing = [g for g in distinct if g not in known]
        out["vintages"][vintage] = {
            "matched": len(distinct) - len(missing),
            "unmatched": missing,
        }
    full = [v for v, r in out["vintages"].items() if not r["unmatched"]]
    out["matches_all"] = full
    return out


def load_study_area():
    """The study area polygon (EPSG:4326) as a shapely geometry."""
    from shapely.geometry import shape
    from shapely.ops import unary_union

    data = json.loads(STUDY_AREA.read_text())
    return unary_union([shape(f["geometry"]) for f in data["features"]])


def block_group_table(groups, area) -> pd.DataFrame:
    """Per block group: area, overlap with the study area, share inside, representative point.

    ``groups`` is a GeoDataFrame (EPSG:4326, column ``GEOID``), ``area`` a shapely polygon in
    EPSG:4326. Areas are computed in EPSG:32618. ``rep_inside`` is the placement rule of
    statement step 4; ``intersects`` is the context count.
    """
    import geopandas as gpd

    utm = groups.to_crs(UTM)
    area_utm = gpd.GeoSeries([area], crs="EPSG:4326").to_crs(UTM).iloc[0]
    reps = utm.geometry.representative_point()
    reps_ll = gpd.GeoSeries(reps, crs=UTM).to_crs("EPSG:4326")
    overlap = utm.geometry.intersection(area_utm).area
    total = utm.geometry.area
    return pd.DataFrame(
        {
            "geoid": groups["GEOID"].astype(str).to_numpy(),
            "area_m2": total.to_numpy(),
            "overlap_m2": overlap.to_numpy(),
            "share_inside": (overlap / total).to_numpy(),
            "rep_lon": reps_ll.x.to_numpy(),
            "rep_lat": reps_ll.y.to_numpy(),
            "rep_inside": reps.within(area_utm).to_numpy(),
            "intersects": utm.geometry.intersects(area_utm).to_numpy() & (overlap > 0).to_numpy(),
        }
    )


#: statement step 3 [P]: a geoid is looked up in 2020 first, then in 2010
LOOKUP_ORDER = ("2020", "2010")


def combine_vintages(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per geoid: the row of the first vintage in ``LOOKUP_ORDER`` that holds it."""
    parts = [tables[v] for v in LOOKUP_ORDER if v in tables]
    both = pd.concat(parts, ignore_index=True)
    return both.drop_duplicates("geoid", keep="first").reset_index(drop=True)


def vintage_agreement(old: pd.DataFrame, new: pd.DataFrame) -> dict[str, Any]:
    """For geoids in both vintages: do placement verdicts agree, and are the polygons alike?"""
    a = old.set_index("geoid")
    b = new.set_index("geoid")
    shared = sorted(set(a.index) & set(b.index))
    a, b = a.loc[shared], b.loc[shared]
    ratio = a["area_m2"] / b["area_m2"]
    return {
        "shared_geoids": len(shared),
        "rep_inside_disagree": sorted(a.index[a["rep_inside"] != b["rep_inside"]]),
        "intersects_disagree": sorted(a.index[a["intersects"] != b["intersects"]]),
        "area_ratio_outside_1pct": int(((ratio < 0.99) | (ratio > 1.01)).sum()),
        "only_2010": len(set(old["geoid"]) - set(new["geoid"])),
        "only_2020": len(set(new["geoid"]) - set(old["geoid"])),
    }


# --- the DELUGE rule (statement step 5) ---------------------------------------------------


def complete_days(stamps: pd.DatetimeIndex) -> set[str]:
    """New York days that have every hour in the given UTC end stamps (23, 24 or 25 hours)."""
    from flood_lab.domain import TIMEZONE

    t = pd.DatetimeIndex(stamps)
    t = t[~t.isna()].unique()
    utc = t.tz_localize("UTC") if t.tz is None else t.tz_convert("UTC")
    days = (utc - pd.Timedelta(minutes=30)).tz_convert(TIMEZONE).strftime("%Y-%m-%d")
    have = pd.Series(1, index=days).groupby(level=0).sum()
    out = set()
    for day, n in have.items():
        start = pd.Timestamp(day, tz=TIMEZONE)
        end = start + pd.DateOffset(days=1)
        need = int((end - start) / pd.Timedelta(hours=1))
        if n == need:
            out.add(day)
    return out


def _shift(day: str, k: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=k)).isoformat()


def judge(
    day: str, series: pd.Series | None, threshold: float = THRESHOLD_MM, window: int = WINDOW_DAYS
) -> tuple[str, str | None, int | None, float | None, str]:
    """The rule for one claim: outcome, corrected day, shift, rain used (mm), reason."""

    def value(d: str) -> float | None:
        if series is None or d not in series.index:
            return None
        v = series.loc[d]
        return None if pd.isna(v) else float(v)

    v0 = value(day)
    if v0 is None:
        return "not judged", None, None, None, "no complete AORC day for the claim's day"
    if v0 > threshold:
        return "kept", day, 0, v0, ""
    values: list[tuple[int, float]] = []
    for k in range(-window, window + 1):
        v = value(_shift(day, k))
        if v is None:
            return "not judged", None, None, v0, f"no complete AORC day at d{k:+d}"
        values.append((k, v))
    top = max(v for _, v in values)
    # ties [P]: nearest to d, then the earlier
    k_best = min((k for k, v in values if v == top), key=lambda k: (abs(k), k))
    if top > threshold:
        return "moved", _shift(day, k_best), k_best, top, ""
    return "dropped", None, None, top, ""


def date_rule(
    claims: pd.DataFrame,
    rain: pd.DataFrame,
    threshold: float = THRESHOLD_MM,
    window: int = WINDOW_DAYS,
    point_column: str = "censusGeoid",
) -> pd.DataFrame:
    """Statement step 5 for each claim.

    ``claims`` has ``id``, ``dateOfLoss`` (``YYYY-MM-DD``) and the point column; ``rain`` is the
    daily maximum hourly rain (mm) indexed by New York day, one column per point id, holding only
    complete days. Returns ``id``, ``original_day``, ``corrected_day``, ``outcome``, ``shift_days``,
    ``rain_mm`` (the value that decided), ``reason`` (for "not judged").
    """
    out = []
    for claim_id, day, point in zip(
        claims["id"], claims["dateOfLoss"], claims[point_column], strict=True
    ):
        series = rain[point] if (pd.notna(point) and point in rain.columns) else None
        outcome, corrected, shift, used, reason = judge(day, series, threshold, window)
        if pd.isna(point):
            reason = "no censusGeoid"
        elif series is None:
            reason = "no rain series for the block group"
        out.append(
            {
                "id": claim_id,
                "original_day": day,
                "corrected_day": corrected,
                "outcome": outcome,
                "shift_days": shift,
                "rain_mm": used,
                "reason": reason,
            }
        )
    frame = pd.DataFrame(
        out,
        columns=[
            "id",
            "original_day",
            "corrected_day",
            "outcome",
            "shift_days",
            "rain_mm",
            "reason",
        ],
    )
    frame["shift_days"] = frame["shift_days"].astype("Int64")
    return frame


def shares(result: pd.DataFrame) -> dict[str, Any]:
    """Counts and shares kept/moved/dropped and the shift distribution (-3..+3).

    Shares are of the judged claims (kept + moved + dropped); "not judged" is counted apart.
    The paper's shares (Table 6, a preprint not peer reviewed) are given beside them.
    """
    counts = {o: int((result["outcome"] == o).sum()) for o in OUTCOMES}
    judged = counts["kept"] + counts["moved"] + counts["dropped"]
    shifted = result.loc[result["outcome"].isin(["kept", "moved"]), "shift_days"].astype(int)
    shift_counts = {k: int((shifted == k).sum()) for k in range(-WINDOW_DAYS, WINDOW_DAYS + 1)}

    def share(n: int) -> float | None:
        return n / judged if judged else None

    return {
        "claims": len(result),
        "judged": judged,
        "counts": counts,
        "shares_of_judged": {o: share(counts[o]) for o in ("kept", "moved", "dropped")},
        "shift_counts": {str(k): v for k, v in shift_counts.items()},
        "shift_shares_of_judged": {str(k): share(v) for k, v in shift_counts.items()},
        "paper_percent": PAPER_SHARES,
        "paper_shift_percent": {str(k): v for k, v in PAPER_SHIFTS.items()},
        "paper_note": "Kawakami et al. 2026, arXiv 2607.16050, Table 6; preprint, unreviewed",
    }


# --- the run ------------------------------------------------------------------------------

SUMMARY = "summary.json"
CLAIMS_CSV = "claims_corrected.csv"
BG_CSV = "block_groups.csv"


def claims_per_day(root: Path = paths.CACHE) -> pd.DataFrame:
    """Per New York day, corrected claims in the study area (from the cached per-claim table).

    Index ``day`` (``YYYY-MM-DD``, the corrected day of kept and moved claims); columns
    ``all_causes`` and ``cause_4`` (causeOfDamage '4', rainfall or snowmelt). Placement is by
    block group representative point (statement step 4). Days without a claim are absent.
    """
    frame = pd.read_csv(
        root / FOLDER / CLAIMS_CSV, dtype={"censusGeoid": str, "causeOfDamage": str}
    )
    use = frame[frame["in_study_area"].astype(bool) & frame["outcome"].isin(["kept", "moved"])]
    out = pd.DataFrame(
        {
            "all_causes": use.groupby("corrected_day").size(),
            "cause_4": use[use["causeOfDamage"] == "4"].groupby("corrected_day").size(),
        }
    )
    out = out.fillna(0).astype(int)
    out.index.name = "day"
    return out.sort_index()


def _year_counts(frame: pd.DataFrame) -> dict[str, int]:
    return {
        str(k): int(v) for k, v in frame["dateOfLoss"].str[:4].value_counts().sort_index().items()
    }


def run(root: Path = paths.CACHE, name: str = NAME) -> dict[str, Any]:
    from flood_lab.triggers import rain as aorc

    folder = root / FOLDER
    if not (folder / name / "query.json").exists():
        fetch(root, COUNTY, WINDOW[0], WINDOW[1], name)
    query = query_record(root, name)
    claims = read(root, name)
    for vintage in BG_LAYERS:
        if not (root / BG_FOLDER / f"bg{vintage}_{COUNTY}.query.json").exists():
            fetch_block_groups(root, vintage)
    groups = {v: read_block_groups(root, v) for v in BG_LAYERS}
    geoids = claims["censusGeoid"]
    lengths = geoids.dropna().str.len().value_counts().to_dict()
    in_county = geoids.dropna().str.startswith(COUNTY)
    match = vintage_match(
        geoids[geoids.str.startswith(COUNTY, na=False)],
        {v: set(g["GEOID"]) for v, g in groups.items()},
    )
    area = load_study_area()
    tables = {}
    for v, g in groups.items():
        t = block_group_table(g, area)
        t["has_water"] = g["AREAWATER"].astype(float).to_numpy() > 0
        t["vintage"] = v
        tables[v] = t
    agreement = vintage_agreement(tables["2010"], tables["2020"])
    bg = combine_vintages(tables)
    write_text_atomic(folder / BG_CSV, bg.to_csv(index=False))
    vintage = "+".join(LOOKUP_ORDER)

    points = {r.geoid: (r.rep_lon, r.rep_lat) for r in bg.itertuples()}
    used = sorted(set(geoids.dropna()) & set(points))
    first_year = int(WINDOW[0][:4]) - 1  # the window d-3 of early-January claims
    rain = aorc.daily_max_hourly_at_points(
        root, {g: points[g] for g in used}, first_year=first_year, last_year=aorc.LAST_YEAR
    )
    stamps = []
    for year in range(first_year, aorc.LAST_YEAR + 1):
        stamps.append(pd.DatetimeIndex(aorc._open(root, year)["time"].values))
    complete = complete_days(stamps[0].append(stamps[1:]))
    rain = rain.loc[[d for d in rain.index if d in complete]]

    result = date_rule(claims, rain)
    merged = claims.merge(result, on="id", how="left")
    side = bg.set_index("geoid")
    merged["in_study_area"] = (
        merged["censusGeoid"].map(side["rep_inside"]).fillna(False).astype(bool)
    )
    merged["bg_intersects"] = (
        merged["censusGeoid"].map(side["intersects"]).fillna(False).astype(bool)
    )
    merged["bg_share_inside"] = merged["censusGeoid"].map(side["share_inside"])
    merged["bg_vintage"] = merged["censusGeoid"].map(side["vintage"])
    write_text_atomic(folder / CLAIMS_CSV, merged.to_csv(index=False))

    def block(frame: pd.DataFrame) -> dict[str, Any]:
        part = result[result["id"].isin(frame["id"])]
        return {
            "claims": len(frame),
            "per_year": _year_counts(frame),
            "rule": shares(part),
        }

    c4 = merged["causeOfDamage"] == "4"
    study = merged["in_study_area"]
    inter = merged["bg_intersects"]
    corrected = merged[study & merged["outcome"].isin(["kept", "moved"])]
    days = ["2021-09-01", "2021-09-02", "2023-09-29"]
    summary = {
        "what": "NFIP redacted claims v3, Kings County, with the DELUGE claim-date rule (FT5)",
        "endpoint": ENDPOINT,
        "query": {
            "name": name,
            "filter": query["filter"],
            "metadata_count": query["metadata_count"],
            "rows_received": query["rows_received"],
            "pages": len(query["pages"]),
            "as_of_dates": query["as_of_dates"],
            "fetched_at": query["fetched_at"],
        },
        "geoid": {
            "lengths": {str(k): int(v) for k, v in lengths.items()},
            "starting_with_county": int(in_county.sum()),
            "missing": int(geoids.isna().sum()),
            "vintage_check": match,
            "vintage_agreement": agreement,
            "lookup_order": list(LOOKUP_ORDER),
            "claims_by_vintage_used": {
                str(k): int(v)
                for k, v in merged["bg_vintage"].fillna("<none>").value_counts().items()
            },
        },
        "cause_values": {
            str(k): int(v)
            for k, v in merged["causeOfDamage"].fillna("<empty>").value_counts().items()
        },
        "block_groups": {
            "by_vintage": {
                v: {
                    "kings": len(t),
                    "rep_point_inside_study_area": int(t["rep_inside"].sum()),
                    "intersecting_study_area": int(t["intersects"].sum()),
                    "intersecting_with_water": int((t["intersects"] & t["has_water"]).sum()),
                    "source": BG_LAYERS[v],
                }
                for v, t in tables.items()
            },
            "combined_geoids": len(bg),
            "lookup_order": vintage,
        },
        "rain": {
            "source": "AORC v1.1, F4 store, daily max hourly at block group representative point",
            "years": [first_year, aorc.LAST_YEAR],
            "points": len(used),
            "complete_days": [min(complete), max(complete)],
            "threshold_mm": THRESHOLD_MM,
            "window_days": WINDOW_DAYS,
            "tie_rule": "nearest to d, then the earlier [P]",
        },
        "kings": {"all_causes": block(merged), "cause_4": block(merged[c4])},
        "study_area_rep_point": {
            "all_causes": block(merged[study]),
            "cause_4": block(merged[study & c4]),
        },
        "study_area_intersects": {
            "all_causes": block(merged[inter]),
            "cause_4": block(merged[inter & c4]),
        },
        "study_area_days": {
            d: {
                "corrected_all_causes": int((corrected["corrected_day"] == d).sum()),
                "corrected_cause_4": int(
                    ((corrected["corrected_day"] == d) & (corrected["causeOfDamage"] == "4")).sum()
                ),
                "original_all_causes": int((merged[study]["dateOfLoss"] == d).sum()),
                "original_cause_4": int((merged[study & c4]["dateOfLoss"] == d).sum()),
            }
            for d in days
        },
        "paper": "Kawakami et al. 2026, arXiv 2607.16050 (DELUGE), preprint, not peer reviewed",
    }
    write_json_atomic(folder / SUMMARY, summary, indent=1)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=paths.CACHE)
    args = parser.parse_args(argv)
    summary = run(args.root)
    print(json.dumps({k: summary[k] for k in ("query", "block_groups")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
