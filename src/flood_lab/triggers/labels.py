"""The day-by-source table (FT5, FT6): did each source report a flood in the study area that day?

One row per candidate day (``days.candidates``), one column per source, values 1 (reported), 0
(no report where a report was possible) or missing (unlabelled). Each rule below is the lab's
**[P]**; a report says that someone wrote, called, measured or claimed, not that water stood.

* ``nfip``: at least one NFIP claim with cause 4 (accumulation of rainfall or snowmelt) placed in
  the study area by its block group, on its date after the DELUGE claim-date rule
  (``sources.nfip``); else 0. The rule comes from a preprint, not peer reviewed (FT5).
* ``s311``: the flooding-related 311 requests (``nyc_311.FLOOD_TYPES``, both naming schemes,
  twins paired by ``nyc_311.twins``) placed in the study area on that New York day number more
  than ``K311``, the 99th percentile of the same count on dry days **[P]** (AORC study-area total
  under 1 mm on the day and on each of the two days before **[P]**, as F5's dry-day rule with
  AORC in place of the three gauges); else 0. 2016-2019 from ``76ig-c548``, 2020 on from
  ``erm2-nwe9``.
* ``floodnet``: any FloodNet sensor in the study area in service that day (not tidally
  influenced) recorded an event that started that New York day; 0 if sensors were in service and
  none recorded; missing if none was in service.
* ``storm_events``: a NOAA Storm Events event of a rain type (``RAIN_TYPES``: Flash Flood, Flood,
  Heavy Rain **[P]**; coastal and surge types are left out, as FT5 asks for rain floods) in Kings
  County (county 47) or NWS zone 75 whose span on the New York clock holds the day; else 0. A county
  event names Brooklyn, not the study area.
* ``groundsource``: a Groundsource place whose centroid lies in the study area, dated to a range
  that holds the day; **else missing** (FT6: a day with no news report is unlabelled, not
  negative). A sensitivity reads no report as 0 (``groundsource_as_negative``).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import domain, paths
from flood_lab.sources import groundsource, nfip, nyc_311, storm_events
from flood_lab.triggers import years as yr

SOURCES = ("nfip", "s311", "floodnet", "storm_events", "groundsource")
NAMES = {
    "nfip": "NFIP claims (date rule)",
    "s311": "311 requests",
    "floodnet": "FloodNet sensors",
    "storm_events": "NOAA Storm Events",
    "groundsource": "Groundsource news",
}
DRY_MM = 1.0
DRY_BEFORE = 2
K311_QUANTILE = 0.99
KINGS_COUNTY, KINGS_ZONE = 47, 75
#: Storm Events types that count as a rain-flood report [P] (review of 2026-11-29: two Coastal
#: Flood days of October 2019 were counted before)
RAIN_TYPES = ("Flash Flood", "Flood", "Heavy Rain")


def study_area():
    import geopandas as gpd

    return gpd.read_file(yr.STUDY_AREA).to_crs(4326).geometry.union_all()


def requests_311(root: Path) -> pd.DataFrame:
    """Flooding-related 311 rows of F8's fetches in the study area, with twins marked."""
    import geopandas as gpd
    from pyproj import Transformer

    rows: list[dict] = []
    for year in range(2016, 2026):
        folder = root / nyc_311.FOLDER / f"f8_{year}"
        q = json.loads((folder / "query.json").read_text())
        for page in q["pages"]:
            rows += json.loads((folder / page["file"]).read_text())
    t = nyc_311.requests_table(rows)
    t = t[t["scheme"].notna() & t["latitude"].notna()].copy()
    area = study_area()
    pts = gpd.points_from_xy(t["longitude"], t["latitude"])
    t = t[np.asarray(pts.within(area))].reset_index(drop=True)
    x, y = Transformer.from_crs(4326, domain.CRS, always_xy=True).transform(
        t["longitude"].to_numpy(), t["latitude"].to_numpy()
    )
    t["x"], t["y"] = x, y
    pairs = nyc_311.twins(t, t["x"], t["y"])
    # each pair names a current-scheme and a legacy-scheme row of one request; the legacy row is
    # counted as the copy
    copies = {str(p["legacy"]) for p in pairs}
    t["twin_copy"] = t["unique_key"].astype(str).isin(copies)
    return t


def requests_per_day(t: pd.DataFrame) -> pd.Series:
    return t[~t["twin_copy"]].groupby("local_day").size()


def dry_days(daily: pd.DataFrame) -> list[str]:
    tot = daily["total_mm"].sort_index()
    dry = tot < DRY_MM
    ok = dry.copy()
    for k in range(1, DRY_BEFORE + 1):
        ok &= dry.shift(k, fill_value=False)
    return [d for d in ok[ok].index if "2016-01-01" <= d <= "2025-12-30"]


def storm_events_days(root: Path) -> pd.DataFrame:
    folder = root / storm_events.FOLDER
    frames = []
    for year in range(2016, 2026):
        det = sorted(folder.glob(f"StormEvents_details-ftp_v1.0_d{year}_c*.csv.gz"))[-1]
        loc = sorted(folder.glob(f"StormEvents_locations-ftp_v1.0_d{year}_c*.csv.gz"))[-1]
        frames.append(storm_events.events(det, loc))
    t = pd.concat(frames, ignore_index=True)
    kings = ((t["cz_type"] == "C") & (t["cz_fips"] == KINGS_COUNTY)) | (
        (t["cz_type"] == "Z") & (t["cz_fips"] == KINGS_ZONE)
    )
    rain_type = t["event_type"].isin(RAIN_TYPES)
    return t[kings & t["in_counties_or_zones"] & rain_type].reset_index(drop=True)


def groundsource_places(root: Path) -> pd.DataFrame:
    import shapely

    table = groundsource.dated_places(root / groundsource.FILE, {"nyc": groundsource.BOXES["nyc"]})
    area = study_area()
    pts = shapely.points(table["centroid_lon"].to_numpy(), table["centroid_lat"].to_numpy())
    return table[shapely.within(pts, area)].reset_index(drop=True)


def covering(table: pd.DataFrame, first: str, last: str, day: str) -> pd.DataFrame:
    return table[(table[first] <= day) & (table[last] >= day)]


def build(root: Path, cand: pd.DataFrame, daily: pd.DataFrame, obs_c: pd.DataFrame) -> dict:
    """The table and what went into it."""
    days = cand.index.tolist()
    claims = nfip.claims_per_day(root)
    t311 = requests_311(root)
    per_day = requests_per_day(t311)
    dry = dry_days(daily)
    dry_counts = per_day.reindex(dry, fill_value=0)
    k311 = float(np.quantile(dry_counts.to_numpy(), K311_QUANTILE))
    se = storm_events_days(root)
    gs = groundsource_places(root)
    rows = []
    for day in days:
        n311 = int(per_day.get(day, 0))
        c4 = int(claims["cause_4"].get(day, 0)) if day in claims.index else 0
        fn_in = int(obs_c.loc[day, "sensors_in_service"])
        fn_rec = int(obs_c.loc[day, "sensors_recording"])
        n_se = len(covering(se, "begin_local_day", "end_local_day", day))
        n_gs = len(covering(gs, "start_date", "end_date", day))
        rows.append(
            {
                "day": day,
                "nfip": 1 if c4 >= 1 else 0,
                "s311": 1 if n311 > k311 else 0,
                "floodnet": (1 if fn_rec > 0 else 0) if fn_in > 0 else np.nan,
                "storm_events": 1 if n_se > 0 else 0,
                "groundsource": 1 if n_gs > 0 else np.nan,
                "n_claims_cause4": c4,
                "n_311_requests": n311,
                "n_sensors_in_service": fn_in,
                "n_sensors_recording": fn_rec,
                "n_storm_events": n_se,
                "n_groundsource_places": n_gs,
            }
        )
    table = pd.DataFrame(rows).set_index("day")
    return {
        "table": table,
        "k311": k311,
        "dry_days": len(dry),
        "dry_day_311": {
            "mean": float(dry_counts.mean()),
            "max": int(dry_counts.max()),
            "q99": k311,
        },
        "requests_311_study_area": int((~t311["twin_copy"]).sum()),
        "rows_311_study_area": len(t311),
        "storm_events_kings": len(se),
        "groundsource_places_in_area": len(gs),
        "claims_days": int(len(claims)),
    }


def write(out: dict, folder: Path = paths.SITE / "data" / "f8") -> Path:
    from lab_common.io import write_text_atomic

    folder.mkdir(parents=True, exist_ok=True)
    p = folder / "day_by_source.csv"
    write_text_atomic(p, out["table"].to_csv(float_format="%.6g"))
    return p
