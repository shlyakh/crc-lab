"""M7 check: flow forcing, Massingir release cases and the flow envelope at Chókwè.

    uv run --extra flood --extra radar --with matplotlib \
        python -m flood_lab.checks.m7_flow_forcing [--fetch]

Mozambique stage M7 (docs/flood/mozambique_implementation_plan.md; requirements FR-13, FR-14,
FR-21, section 6, Q13).

1. GloFAS daily flow at Combomune, on the Elefantes below Massingir and below the confluence
   (Chókwè), for the 2000 and 2013 windows. GloFAS v5.0 is read from the GRIB files the Early
   Warning Data Store returned (``ewds_fetch``; the cube is never fetched here); GloFAS v4.0
   through the Open-Meteo Flood API (``m7_fetch``), labelled so everywhere.
2. January 2026 from GloFAS v5.0 and v4.0 reanalyses (v4.0 from EWDS when held, else
   Open-Meteo's day-one forecast, labelled) and from GEOGLOWS v2. Q13 stays open.
3. The three Massingir release cases and the optional 15,000 m³/s case (``release_2026``).
4. Google GRRR (public bucket, CC BY 4.0) and GEOGLOWS v2 (M5's series) at the same points.
5. Return levels per source and point: GEV (and Gumbel beside it) through crc-framework with 90%
   bootstrap intervals (``risk.flow_frequency``), on the full record and on the common water
   years of all three sources; GRRR's own published return periods beside the lab's fit.
6. Peaks and dates beside reported values per event; the 2026 combined-flow check of section 6.
7. Return-period inflow pairs for FR-21: not defined; GloFAS v5.0 and v4.0 levels shown, not
   adopted (the owner decides).
8. Gauge series requested in M0: not arrived; not judged.

Every 2026 output lies under ``holdout_2026`` and this module is a hold-out module (FR-16).
Writes ``site/flood/tests/records/m7.json``, hydrograph and return-level tables under
``site/flood/data/mozambique/m7/``, figures under ``docs/flood/figures/m7/`` and the report
``docs/flood/reports/MZ7-flow-forcing-envelope.md`` (generated from the record).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import net, paths
from flood_lab.mozambique import domain as dm
from flood_lab.mozambique import ewds_fetch as ef
from flood_lab.mozambique import flows as fl
from flood_lab.mozambique import holdout as ho
from flood_lab.mozambique import m5_fetch
from flood_lab.mozambique import m7_fetch as mf
from flood_lab.mozambique import release_2026 as rel
from flood_lab.mozambique import satellite as sat
from flood_lab.records import Check, Input, Parameter, Record
from flood_lab.risk import flow_frequency as ff

RECORD_ID = "m7"
REPORT = paths.DOCS / "reports" / "MZ7-flow-forcing-envelope.md"
DATA = paths.ROOT / "site" / "flood" / "data" / "mozambique" / "m7"
FIGURES = paths.DOCS / "figures" / "m7"
TESTS = (paths.ROOT / "tests" / "flood" / "test_m7_flows.py",)
DISCLAIMER = (
    "Independent screening study using public data. Not an official flood hazard map and not "
    "endorsed by any Mozambican authority."
)
CHECKED_ON = "2026-12-17"
CONTEXT_NOTE = (
    "docs/research/mozambique-story-context-checked.md (commit 97bf4d8 on branch "
    "docs/mozambique-story-context)"
)


@dataclass(frozen=True)
class FlowPoint:
    key: str
    label: str
    lon: float
    lat: float
    geoglows_id: int
    east_of: float | None
    why: str


_COMBO = dm.point("Combomune")
_DAM = dm.point("Massingir Dam")
_CHOKWE = dm.point("Chókwè")
POINTS = (
    FlowPoint(
        "combomune",
        "Limpopo at Combomune",
        _COMBO.lon,
        _COMBO.lat,
        120711461,
        None,
        "upstream boundary of the M5 domain on the Limpopo (domain.POINTS)",
    ),
    FlowPoint(
        "elefantes",
        "Elefantes below Massingir",
        _DAM.lon,
        _DAM.lat,
        120623292,
        _DAM.lon,
        "upstream boundary on the Elefantes; GloFAS cells east of the dam only (the river "
        "leaves the dam eastwards)",
    ),
    FlowPoint(
        "chokwe",
        "Limpopo below the confluence (Chókwè)",
        _CHOKWE.lon,
        _CHOKWE.lat,
        120691550,
        None,
        "context: modelled combined flow at Chókwè, where the reported values are",
    ),
)
SOURCES = ("glofas_v5", "glofas_v4", "grrr", "geoglows")
#: sources with values in January 2026
SOURCES_2026 = ("glofas_v5", "glofas_v4", "geoglows")
GLOFAS = ("glofas_v5", "glofas_v4")
#: sources shown beside the others but not judged (owner, 20 Dec 2026, the plan's M7 Cut):
#: GEOGLOWS v2 runs no reservoirs, so its Limpopo peaks come late and its Elefantes is unregulated
CUT_FROM_PASS = ("geoglows",)
SOURCE_LABEL = {
    "glofas_v4": "GloFAS v4.0 (via Open-Meteo)",
    "glofas_v5": "GloFAS v5.0 (EWDS)",
    "grrr": "Google GRRR (model 8583a5c2 v0)",
    "geoglows": "GEOGLOWS v2 retrospective",
}
SOURCE_TAG = {
    "glofas_v5": "reanalysis, GloFAS v5.0 consolidated (EWDS cems-glofas-historical), Oct to "
    "Apr only",
    "glofas_v4": "reanalysis, GloFAS v4.0 consolidated (Open-Meteo copy to May 2025; Oct 2025 "
    "to Apr 2026 from EWDS cems-glofas-historical when held, else Open-Meteo's day-one "
    "forecast, labelled)",
    "grrr": "reanalysis, GRRR model_id_8583a5c2_v0",
    "geoglows": "reanalysis (retrospective simulation), GEOGLOWS v2 REST 2.3.0",
}
GLOFAS_START = "1997-01-01"
GLOFAS_END = "2025-12-31"
GLOFAS_2026 = ("2025-12-01", "2026-02-28")
#: GloFAS v5.0 days from this day on are used only for the 2026 window (hold-out, FR-16)
V5_RECORD_END = date(2025, 10, 1)
#: the last water year in any return-level fit: water year 2026 holds the hold-out flood (FR-16)
LAST_WATER_YEAR = 2025
#: water years shared by the three sources (GloFAS via Open-Meteo from Jan 1997, GRRR to Dec 2023)
COMMON = (1998, 2023)
WINDOW_2026 = (date(2025, 12, 15), date(2026, 2, 28))
PEAK_2026 = (date(2026, 1, 15), date(2026, 1, 16))
COMBINED_RANGE = (11000.0, 22000.0)
MAIN_STEM_RANGE = (7000.0, 12000.0)
FR21_PERIODS = (10, 20, 50, 100)
#: a candidate cell or basin is on the main stem when its flow is at least this share of the
#: largest among the candidates; the nearest such one is taken
MAIN_STEM_SHARE = 0.9

M7_CHECKED = (
    "docs/research/mozambique-m7-research-checked.md (commit 832185d on branch "
    "docs/mozambique-m7-research)"
)

#: reported values beside the modelled peaks (plan step 6). "checked" = read at source.
REPORTED: tuple[dict[str, Any], ...] = (
    {
        "event": "2000",
        "point": "elefantes",
        "what": "peak flow 'au droit du barrage', February 2000: most likely the INFLOW to "
        "Massingir (the reservoir was low and ungated and damped the flood); no 2000 outflow is "
        "published",
        "value_m3s": 15800.0,
        "low_m3s": None,
        "high_m3s": None,
        "date": None,
        "status": "checked at source (inflow inferred)",
        "use": "fallback comparison, labelled as against the inflow (magnitude only; no date "
        "stated)",
        "source": "CFBR paper (Del Rey, Munguambe, Moquet): 'Un débit de pointe de 15 800 m3/s "
        f"fut relevé au droit du barrage'; {M7_CHECKED} R1-12, R1-13",
    },
    {
        "event": "2013",
        "point": "elefantes",
        "what": "Massingir daily mean OUTFLOW 1,200 m³/s on 22 Jan and 1,270 m³/s on 23 Jan "
        "2013 (not necessarily the peak); press figures of 3,000 to 3,500 are contradicted",
        "value_m3s": None,
        "low_m3s": None,
        "high_m3s": None,
        "date": "2013-01-23",
        "status": "checked at source; daily means, not a peak",
        "use": "comparison on the same days (Elefantes table), not the fallback",
        "source": f"DNA, Boletim Hidrológico Nacional no. 038, 23 Jan 2013; {M7_CHECKED} R2-16, "
        "R1-19, R1-20",
    },
    {
        "event": "2026",
        "point": "elefantes",
        "what": "Massingir release 8,000 m³/s on Wed 14 Jan 2026, six gates (a release on the "
        "rise, not the peak)",
        "value_m3s": None,
        "low_m3s": None,
        "high_m3s": None,
        "date": "2026-01-14",
        "status": "checked at source",
        "use": "release-case anchor; comparison on the same day (Elefantes table)",
        "source": f"ARA-Sul via Rádio Moçambique, 15 Jan 2026; {M7_CHECKED} R1-26",
    },
    {
        "event": "2000",
        "point": "chokwe",
        "what": "2000 peak flow at Chókwè: a range of reported values, not a target",
        "value_m3s": None,
        "low_m3s": 9214.0,
        "high_m3s": 19967.0,
        "date": None,
        "status": "range of reported values (context report 2026-12-17)",
        "use": "context only; no fallback judgement on a range this wide",
        "source": "9,214 (Dgedge 2022; given for Chókwè in one place and for Xai-Xai in "
        "another, contradicted within the paper), 12,973 (Sinate thesis abstract), 19,967 (an "
        f"estimate in a source table); {CONTEXT_NOTE}",
    },
    {
        "event": "2000",
        "point": "chokwe",
        "what": "13 m 'in Chokwe district' in 2000 (a thesis citing WMO 2012); not a gauge "
        "reading. The staff gauge that reads only to 10 m is at the Macarretane weir, not at "
        "E-35",
        "value_m3s": None,
        "low_m3s": None,
        "high_m3s": None,
        "date": None,
        "status": "checked at source; a level, not a flow",
        "use": "context only",
        "source": CONTEXT_NOTE,
    },
    {
        "event": "2013",
        "point": "chokwe",
        "what": "level 9.8 m at Chókwè on 23 Jan 2013 (not stated to be the peak)",
        "value_m3s": None,
        "low_m3s": None,
        "high_m3s": None,
        "date": "2013-01-23",
        "status": "checked at source; a level, not a flow",
        "use": "timing only (the M6 peak window)",
        "source": f"Lusa via RTP, 24 Jan 2013; {CONTEXT_NOTE}",
    },
    {
        "event": "2026",
        "point": "chokwe",
        "what": "combined flow below the confluence, 15 to 16 Jan: below 22,000 (DNGRH via "
        "INGD, 15 Jan) and above 11,000 (TVM, 16 Jan, a lead)",
        "value_m3s": None,
        "low_m3s": 11000.0,
        "high_m3s": 22000.0,
        "date": "2026-01-15",
        "status": "22,000 checked at source; 11,000 a lead",
        "use": "plausibility check (requirements section 6), not a boundary",
        "source": "docs/research/mozambique-massingir-releases-checked.md item 1; TVM 16 Jan "
        "2026 (lead)",
    },
    {
        "event": "2026",
        "point": "chokwe",
        "what": "Chókwè crest 'quase 10 metros' (almost 10 m), undated; about 8.5 m on 21 Jan",
        "value_m3s": None,
        "low_m3s": None,
        "high_m3s": None,
        "date": None,
        "status": "checked at source; undated, not used to time anything",
        "use": "context only",
        "source": "docs/research/mozambique-massingir-releases-checked.md item 5",
    },
)
#: Massingir values on given days (m³/s), compared with each source's flow on the same day
ELEFANTES_DAYS: tuple[tuple[str, date, float, str], ...] = (
    ("2013", date(2013, 1, 22), 1200.0, "daily mean outflow (DNA bulletin 038)"),
    ("2013", date(2013, 1, 23), 1270.0, "daily mean outflow (DNA bulletin 038)"),
    ("2026", date(2026, 1, 14), 8000.0, "release (ARA-Sul via Rádio Moçambique)"),
)
#: IWMI basin report (2022), Table 4.4 p. 59, from Aurecon (2013a): mean annual maximum and the
#: 20-, 50- and 100-year floods (m³/s); compared with each source's annual maxima and GEV levels
IWMI_T44: dict[str, dict[str, Any]] = {
    "combomune": {"site": "E33 (Combomune)", "mean": 1730.0, 20: 5882.0, 50: 9325.0, 100: 12889.0},
    "elefantes": {
        "site": "Lower Olifants (place not stated in the table)",
        "mean": 960.0,
        20: 3456.0,
        50: 6432.0,
        100: 9888.0,
    },
    "chokwe": {"site": "E35 (Chókwè)", "mean": 1952.0, 20: 6637.0, 50: 10521.0, 100: 14542.0},
}
IWMI_SOURCE = (
    "IWMI, E-flows for the Limpopo River Basin: basin report (2022, doi 10.5337/2022.217), "
    f"Table 4.4 p. 59, from Aurecon (2013a); {M7_CHECKED} R2-4"
)
#: Combomune peak of 1988 (water year 1988)
COMBOMUNE_1988 = {
    "value_m3s": 3363.0,
    "day": "1988-02-29",
    "source": f"Dgedge (2022), MedCrave MOJES, 1988 paragraph; {M7_CHECKED} R2-8",
}
#: the 5-year flood at E-35 (Chókwè), compared with the fitted 5-year flow below the confluence
E35_Q5 = {
    "value_m3s": 3639.0,
    "status": "checked at source",
    "source": f"a UEM/WaterNet working paper (not DNA 1996); {CONTEXT_NOTE}",
}


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(paths.ROOT))
    except ValueError:
        return "$FLOOD_CACHE/" + str(path.relative_to(mf.cache.root()))


def _input(path: Path, url: str = "") -> Input:
    held = net.held(path) or {}
    return Input(_relative(path), net.sha256(path), path.stat().st_size, url or held.get("url", ""))


# ---------------------------------------------------------------------------- extraction
def glofas(point: FlowPoint, live: bool, v4_cube: Any = None) -> dict[str, Any]:
    cells = mf.glofas_cells(point.key, point.lon, point.lat, live=live, east_of=point.east_of)
    cell = main_stem(cells, "mean_m3s")
    path, days, q = mf.glofas_series(
        cell["lat"],
        cell["lon"],
        "consolidated_v4",
        GLOFAS_START,
        GLOFAS_END,
        live=live,
        held_out=False,
    )
    s = fl.series(days, q)
    ok = np.isfinite(s.flows)
    s = fl.Series(tuple(d for d, k in zip(s.days, ok, strict=True) if k), s.flows[ok])
    files = [path, mf.folder() / "glofas_v4" / f"cells_{point.key}.json"]
    if v4_cube is not None:
        s26 = cube_series(v4_cube, cell["lat"], cell["lon"])
        files += cube_files("version_4_0")
        model_2026 = "consolidated v4.0 from EWDS cems-glofas-historical (Oct 2025 to Apr 2026)"
    else:
        p26, d26, q26 = mf.glofas_series(
            cell["lat"], cell["lon"], "forecast_v4", *GLOFAS_2026, live=live, held_out=True
        )
        s26 = fl.series(d26, q26)
        files.append(p26)
        model_2026 = "forecast_v4 via Open-Meteo (day-one forecasts; no reanalysis held)"
    return {
        "series": s,
        "series_2026": s26,
        "files": files,
        "site": {
            "cell_lat": cell["lat"],
            "cell_lon": cell["lon"],
            "km_from_point": cell["km_from_point"],
            "cell_mean_m3s_2000": round(cell["mean_m3s"], 1),
            "candidates": len(cells),
            "largest_mean_m3s_2000": round(cells[0]["mean_m3s"], 1),
            "rule": f"of the 7 x 7 cells around the point, the nearest whose mean 2000 flow is at "
            f"least {MAIN_STEM_SHARE:.0%} of the largest (the main stem)",
            "model": f"consolidated_v4 via Open-Meteo to May 2025; 2026: {model_2026}",
        },
    }


def cube_files(version: str) -> list[Path]:
    return ef.files(version, held_out=True)


def cube_series(cube: Any, lat: float, lon: float) -> fl.Series:
    days, lats, lons, q = cube
    i = int(np.argmin(np.abs(lats - lat)))
    j = int(np.argmin(np.abs(lons - lon)))
    if abs(lats[i] - lat) > 0.01 or abs(lons[j] - lon) > 0.01:
        raise ValueError(f"cell {lat}, {lon} not on the EWDS grid")
    return fl.series(days, [float(x) for x in q[:, i, j]])


def glofas_v5(point: FlowPoint, cube: Any) -> dict[str, Any]:
    """The v5.0 cell: the same rule as v4.0, on the v5.0 grid and its 2000 flows."""
    days, lats, lons, q = cube
    i0 = int(np.argmin(np.abs(lats - point.lat)))
    j0 = int(np.argmin(np.abs(lons - point.lon)))
    in_2000 = np.array([d.year == mf.CELL_RANK_YEAR for d in days])
    cells = []
    h = mf.CELL_HALF_WIDTH
    for i in range(max(i0 - h, 0), min(i0 + h + 1, len(lats))):
        for j in range(max(j0 - h, 0), min(j0 + h + 1, len(lons))):
            lat, lon = float(lats[i]), float(lons[j])
            if point.east_of is not None and lon <= point.east_of:
                continue
            col = q[in_2000, i, j]
            if not np.isfinite(col).any():
                continue
            cells.append(
                {
                    "lat": round(lat, 4),
                    "lon": round(lon, 4),
                    "mean_m3s": float(np.nanmean(col)),
                    "km_from_point": mf._km(point.lat, point.lon, lat, lon),
                }
            )
    cells.sort(key=lambda c: -c["mean_m3s"])
    cell = main_stem(cells, "mean_m3s")
    s26 = cube_series(cube, cell["lat"], cell["lon"])
    ok = np.isfinite(s26.flows)
    s26 = fl.Series(tuple(d for d, k in zip(s26.days, ok, strict=True) if k), s26.flows[ok])
    # the record for return levels ends with water year 2025; 2026 is held out (FR-16)
    keep = np.array([d < V5_RECORD_END for d in s26.days])
    s = fl.Series(tuple(d for d, k in zip(s26.days, keep, strict=True) if k), s26.flows[keep])
    return {
        "series": s,
        "series_2026": s26,
        "files": cube_files("version_5_0"),
        "site": {
            "cell_lat": cell["lat"],
            "cell_lon": cell["lon"],
            "km_from_point": cell["km_from_point"],
            "cell_mean_m3s_2000": round(cell["mean_m3s"], 1),
            "candidates": len(cells),
            "largest_mean_m3s_2000": round(cells[0]["mean_m3s"], 1),
            "rule": f"of the 7 x 7 cells around the point, the nearest whose mean flow over the "
            f"held days of 2000 (Jan to Apr, Oct to Dec) is at least {MAIN_STEM_SHARE:.0%} of the "
            "largest",
            "model": "version_5_0, lisflood, consolidated, time_mean (EWDS)",
            "days_held": f"{days[0]} to {days[-1]}, October to April of each year",
        },
    }


def main_stem(candidates: list[dict[str, Any]], key: str) -> dict[str, Any]:
    """The nearest candidate whose ``key`` is at least ``MAIN_STEM_SHARE`` of the largest."""
    top = max(c[key] for c in candidates)
    keep = [c for c in candidates if c[key] >= MAIN_STEM_SHARE * top]
    return min(keep, key=lambda c: c["km_from_point"])


def grrr(point: FlowPoint, live: bool) -> dict[str, Any]:
    near = mf.grrr_near(point.lat, point.lon, live=live)
    ids = mf.grrr_outlet_ids([r for r, _ in near], live=live)
    found = []
    for r, km in near:
        hybas, la, lo = ids[r]
        row = mf.grrr_row(hybas, live=live)
        if row is not None:
            found.append((r, km, hybas, la, lo, row))
    rp = mf.grrr_return_periods([x[5] for x in found], live=live)
    ranked = []
    for _r, km, hybas, la, lo, row in found:
        levels = rp.get(row)
        if levels is None or levels.get("gauge_id") != hybas:
            continue
        if point.east_of is not None and lo <= point.east_of:
            continue
        ranked.append(
            {
                "q2": levels["2"],
                "hybas": hybas,
                "row": row,
                "km_from_point": km,
                "lat": la,
                "lon": lo,
                "levels": levels,
            }
        )
    if not ranked:
        raise RuntimeError(f"no GRRR basin within {mf.GRRR_RADIUS_KM} km of {point.label}")
    ranked.sort(key=lambda x: -x["q2"])
    pick = main_stem(ranked, "q2")
    hybas, row, km, la, lo, levels = (
        pick["hybas"],
        pick["row"],
        pick["km_from_point"],
        pick["lat"],
        pick["lon"],
        pick["levels"],
    )
    flow = mf.grrr_flow(row, live=live)
    days = mf.grrr_days(live=live)
    return {
        "series": fl.series(days, flow),
        "files": mf.grrr_files(),
        "published_levels": {k: v for k, v in levels.items() if k != "gauge_id"},
        "site": {
            "hybas_id": hybas,
            "row": row,
            "outlet_lat": round(la, 4),
            "outlet_lon": round(lo, 4),
            "km_from_point": km,
            "candidates": len(ranked),
            "q2_m3s": round(pick["q2"], 1),
            "largest_q2_m3s": round(ranked[0]["q2"], 1),
            "rule": f"of the HydroBASINS outlets within {mf.GRRR_RADIUS_KM:.0f} km"
            + (" east of the dam" if point.east_of is not None else "")
            + f", the nearest whose published 2-year flow is at least {MAIN_STEM_SHARE:.0%} of "
            "the largest (the main stem)",
        },
    }


def geoglows(point: FlowPoint, live: bool) -> dict[str, Any]:
    path = m5_fetch.daily(point.geoglows_id, live=live)
    s = fl.read_csv(path)
    return {
        "series": s,
        "files": [path],
        "site": {
            "river_id": point.geoglows_id,
            "rule": "the M5 choice (record m5, numbers.flows): the reach with the largest mean "
            "flow among those nearest the candidate points",
        },
    }


# ---------------------------------------------------------------------------- analysis
def fits(maxima: dict[int, tuple[float, date]], years: tuple[int, int] | None) -> dict[str, Any]:
    vals = [v for y, (v, _) in sorted(maxima.items()) if years is None or years[0] <= y <= years[1]]
    ys = [y for y in sorted(maxima) if years is None or years[0] <= y <= years[1]]
    return {
        "years": len(vals),
        "first_year": ys[0] if ys else None,
        "last_year": ys[-1] if ys else None,
        "gev": ff.fit(vals, "gev"),
        "gumbel": ff.fit(vals, "gumbel"),
    }


def event_peaks(extracts: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    rows = []
    for ev in ("2000", "2013"):
        e = sat.EVENTS[ev]
        for p in POINTS:
            for src in SOURCES:
                s = extracts[p.key][src]["series"]
                got = fl.peak(s, e.window_start, e.window_end)
                rows.append(_peak_row(ev, p.key, src, got, (e.peak_first, e.peak_last)))
    for p in POINTS:
        for src in SOURCES_2026:
            s = extracts[p.key][src].get("series_2026") or extracts[p.key][src]["series"]
            got = fl.peak(s, *WINDOW_2026)
            rows.append(_peak_row("2026", p.key, src, got, PEAK_2026))
    return rows


def _peak_row(ev: str, point: str, src: str, got: Any, window: tuple[date, date]) -> dict:
    row = {
        "event": ev,
        "point": point,
        "source": src,
        "peak_m3s": None,
        "peak_day": None,
        "reported_window": f"{window[0]} to {window[1]}",
    }
    if got is None:
        row["note"] = "no value in the window"
        return row
    q, d = got
    row["peak_m3s"] = round(q, 1)
    row["peak_day"] = str(d)
    row["days_outside_window"] = fl.days_outside(d, *window)
    return row


def flow_on(s: fl.Series, day: date) -> float | None:
    try:
        v = float(s.flows[s.days.index(day)])
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def elefantes_days(extracts: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Each source's Elefantes flow on the days a Massingir value is checked (ELEFANTES_DAYS)."""
    rows = []
    for ev, day, value, what in ELEFANTES_DAYS:
        for src in SOURCES:
            ex = extracts["elefantes"][src]
            s = (ex.get("series_2026") or ex["series"]) if ev == "2026" else ex["series"]
            q = flow_on(s, day)
            rows.append(
                {
                    "event": ev,
                    "day": str(day),
                    "reported_m3s": value,
                    "reported_what": what,
                    "source": src,
                    "modelled_m3s": None if q is None else round(q, 1),
                    "ratio": None if q is None else round(q / value, 2),
                    "within_factor_2": None if q is None else 0.5 <= q / value <= 2.0,
                }
            )
    return rows


def elefantes_forcing(fb: list[dict[str, Any]], days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The Elefantes forcing of each event under Q14 (owner, 19 Dec 2026): GloFAS v5.0 where it lies
    within a factor of 2 of every figure checked at source for that event, else the published
    release figures."""
    out = []
    events = sorted(
        {x["event"] for x in fb if x["point"] == "elefantes"} | {x["event"] for x in days}
    )
    for ev in events:
        comps = [
            (
                x["ratio"],
                f"peak {x['glofas_peak_m3s']:,.0f} against {x['reported_m3s']:,.0f} m³/s "
                f"({x['reported_is']})",
            )
            for x in fb
            if x["event"] == ev
            and x["point"] == "elefantes"
            and x["version"] == "glofas_v5"
            and x["ratio"] is not None
        ] + [
            (
                x["ratio"],
                f"{x['day']}: {x['modelled_m3s']:,.0f} against {x['reported_m3s']:,.0f} m³/s",
            )
            for x in days
            if x["event"] == ev and x["source"] == "glofas_v5" and x["ratio"] is not None
        ]
        within = bool(comps) and all(0.5 <= r <= 2.0 for r, _ in comps)
        out.append(
            {
                "event": ev,
                "forcing": None if not comps else "glofas_v5" if within else "release figures",
                "ratios": [r for r, _ in comps],
                "compared": [w for _, w in comps],
            }
        )
    return out


def iwmi_beside(levels: dict[str, Any]) -> dict[str, Any]:
    """Each source's mean annual maximum and GEV 20-, 50- and 100-year flows beside IWMI T4.4."""
    out: dict[str, Any] = {}
    for p, ref in IWMI_T44.items():
        out[p] = {
            "site": ref["site"],
            "reported": {str(k): v for k, v in ref.items() if k != "site"},
        }
        for src in SOURCES:
            v = levels[p][src]
            mx = [q for q, _ in v["maxima"].values()]
            g = v["full"]["gev"]
            row: dict[str, Any] = {
                "years": v["full"]["years"],
                "mean_annual_max_m3s": round(float(np.mean(mx)), 1) if mx else None,
                "mean_ratio": round(float(np.mean(mx)) / ref["mean"], 2) if mx else None,
            }
            for t in (20, 50, 100):
                lv = (g.get("levels") or {}).get(str(t))
                row[str(t)] = (
                    None
                    if lv is None
                    else {
                        "value": round(lv["value"], 1),
                        "low": round(lv["low"], 1),
                        "high": round(lv["high"], 1),
                        "extrapolated": lv["extrapolated"],
                        "ratio": round(lv["value"] / ref[t], 2),
                    }
                )
            out[p][src] = row
    return out


def combomune_1988(levels: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for src in SOURCES:
        got = levels["combomune"][src]["maxima"].get(1988)
        out[src] = (
            None
            if got is None
            else {
                "peak_m3s": round(got[0], 1),
                "day": str(got[1]),
                "ratio": round(got[0] / COMBOMUNE_1988["value_m3s"], 2),
            }
        )
    return out


def fallback(peaks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """GloFAS peaks against reported peak flows checked at source, and against the windows."""
    out = []
    for r in peaks:
        if r["source"] not in GLOFAS or r["peak_m3s"] is None:
            continue
        reported = next(
            (
                x
                for x in REPORTED
                if x["event"] == r["event"]
                and x["point"] == r["point"]
                and x["value_m3s"] is not None
                and x["status"].startswith("checked at source")
            ),
            None,
        )
        timing_applies = r["point"] != "elefantes"
        c = fl.compare(
            r["peak_m3s"],
            date.fromisoformat(r["peak_day"]) if timing_applies else None,
            reported["value_m3s"] if reported else None,
            tuple(date.fromisoformat(x) for x in r["reported_window"].split(" to "))
            if timing_applies
            else None,
        )
        out.append(
            {
                "event": r["event"],
                "point": r["point"],
                "version": r["source"],
                "glofas_peak_m3s": r["peak_m3s"],
                "glofas_peak_day": r["peak_day"],
                "reported_m3s": reported["value_m3s"] if reported else None,
                **c,
                "stop": bool(c["factor_flag"] or c["days_flag"]),
                "timing_note": "" if timing_applies else "no reported date on the Elefantes",
                "reported_is": "inflow to Massingir (most likely)"
                if r["point"] == "elefantes" and reported
                else "flow at the point"
                if reported
                else "",
            }
        )
    return out


def combined_2026(extracts: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    rows = []
    for src in SOURCES_2026:
        s = extracts["combomune"][src].get("series_2026") or extracts["combomune"][src]["series"]
        got = fl.peak(s, *PEAK_2026)
        if got is None:
            continue
        main, day = got
        for case in rel.CASES:
            release = rel.summary(case)["peak_m3s"]
            total = main + release
            rows.append(
                {
                    "limpopo_source": src,
                    "combomune_peak_15_16_jan_m3s": round(main, 1),
                    "combomune_day": str(day),
                    "case": case,
                    "release_peak_m3s": release,
                    "combined_m3s": round(total, 1),
                    "inside_11000_22000": COMBINED_RANGE[0] <= total <= COMBINED_RANGE[1],
                    "main_stem_vs_7000_12000": (
                        "below"
                        if main < MAIN_STEM_RANGE[0]
                        else "above"
                        if main > MAIN_STEM_RANGE[1]
                        else "inside"
                    ),
                }
            )
    return rows


def modelled_chokwe_2026(extracts: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """Each source's own combined flow below the confluence on 15 to 16 Jan, against the range."""
    rows = []
    for src in SOURCES_2026:
        s = extracts["chokwe"][src].get("series_2026") or extracts["chokwe"][src]["series"]
        got = fl.peak(s, *PEAK_2026)
        if got is None:
            continue
        rows.append(
            {
                "source": src,
                "peak_15_16_jan_m3s": round(got[0], 1),
                "day": str(got[1]),
                "inside_11000_22000": COMBINED_RANGE[0] <= got[0] <= COMBINED_RANGE[1],
                "massingir_modelled": {
                    "glofas_v5": "likely, not confirmed by name: Massingir meets every stated v5.0 "
                    "reservoir criterion; its parameters come from v4.0 flows (checked note "
                    "R1-8, R3-14, R3-15)",
                    "glofas_v4": "not stated in what was read",
                    "geoglows": "no (GEOGLOWS v2 runs no reservoirs)",
                }[src],
            }
        )
    return rows


def ewds_log_summary() -> dict[str, Any]:
    path = ef.log_path()
    if not path.exists():
        return {"requests": 0}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    done = [r for r in rows if r.get("event") == "downloaded"]
    errors = [r for r in rows if r.get("event", "").endswith(("error", "failed"))]
    return {
        "requests": sum(1 for r in rows if r.get("event") == "submitted"),
        "downloaded": len(done),
        "errors": len(errors),
        "queue_s_total": round(sum(r.get("queue_s") or 0 for r in done)),
        "run_s_total": round(sum(r.get("run_s") or 0 for r in done)),
        "wall_s_total": round(sum(r.get("wall_s") or 0 for r in done)),
        "queue_s_max": round(max((r.get("queue_s") or 0 for r in done), default=0)),
        "bytes_total": sum(r.get("bytes") or 0 for r in done),
        "failed": [
            {
                "job": r.get("job"),
                "at": r.get("at"),
                "event": r.get("event"),
                "years": next(
                    (
                        s.get("years")
                        for s in rows
                        if s.get("job") == r.get("job") and s.get("years")
                    ),
                    None,
                ),
            }
            for r in errors
        ],
        "first": rows[0]["at"] if rows else None,
        "last": rows[-1]["at"] if rows else None,
        "log": "$FLOOD_CACHE/mozambique/m7/ewds_requests.log",
    }


# ---------------------------------------------------------------------------- outputs
def _atomic_text(path: Path, text: str) -> None:
    from lab_common.io import write_text_atomic

    path.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(path, text)


def write_hydrographs(
    path: Path, extracts: dict[str, dict[str, dict[str, Any]]], start: date, end: date, key: str
) -> dict[str, Any]:
    cols, data = [], {}
    for p in POINTS:
        for src in SOURCES:
            ex = extracts[p.key][src]
            s = ex["series"] if key == "series" else (ex.get("series_2026") or ex["series"])
            w = s.window(start, end)
            if not w.days:
                continue
            name = f"{p.key}_{src}"
            cols.append(name)
            data[name] = {d: v for d, v in zip(w.days, w.flows, strict=True)}
    days = [date.fromordinal(o) for o in range(start.toordinal(), end.toordinal() + 1)]
    buf = io.StringIO()
    w_ = csv.writer(buf, lineterminator="\n")
    w_.writerow(["date", *cols])
    for d in days:
        w_.writerow([d.isoformat()] + [_num(data[c].get(d)) for c in cols])
    _atomic_text(path, buf.getvalue())
    return {"path": _relative(path), "columns": cols, "bytes": path.stat().st_size}


def _num(v: Any) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    return f"{v:.1f}"


def write_release_cases(path: Path) -> dict[str, Any]:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    cases = list(rel.CASES)
    times, _ = rel.hydrograph(cases[0])
    w.writerow(["time_utc", *[f"{c}_m3s" for c in cases]])
    series = {c: rel.hydrograph(c)[1] for c in cases}
    for i, t in enumerate(times):
        w.writerow([t.strftime("%Y-%m-%dT%H:%MZ")] + [f"{series[c][i]:.1f}" for c in cases])
    _atomic_text(path, buf.getvalue())
    return {"path": _relative(path), "bytes": path.stat().st_size, "step_h": rel.STEP_H}


def write_return_levels(path: Path, table: list[dict[str, Any]]) -> dict[str, Any]:
    buf = io.StringIO()
    cols = list(table[0].keys())
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(table)
    _atomic_text(path, buf.getvalue())
    return {"path": _relative(path), "bytes": path.stat().st_size, "rows": len(table)}


def run_tests() -> dict[str, Any]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(  # noqa: S603  a fixed command
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *map(str, TESTS)],
        capture_output=True,
        text=True,
        cwd=paths.ROOT,
        env=env,
        check=False,
    )
    tail = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    summary = tail[-1] if tail else done.stdout[-200:]
    counts = {w: int(n) for n, w in re.findall(r"(\d+) (passed|failed|error|skipped)", summary)}
    return {
        "returncode": done.returncode,
        "summary": summary,
        "passed": counts.get("passed", 0),
        "failed": counts.get("failed", 0) + counts.get("error", 0),
        "skipped": counts.get("skipped", 0),
    }


# ---------------------------------------------------------------------------- figures
def _tokens() -> dict[str, str]:
    from flood_lab.page_mozambique import TOKENS, token_colours

    names = [
        "--ink",
        "--ink-2",
        "--mute",
        "--rule",
        "--c0",
        "--c1",
        "--c2",
        "--c3",
        "--c4",
        "--report",
    ]
    return token_colours(TOKENS.read_text(encoding="utf-8"), names)


def _save(fig: Any, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.stem + ".part.png")
    fig.savefig(part, dpi=110, bbox_inches="tight")
    os.replace(part, path)
    return str(path.relative_to(paths.ROOT))


def figures(
    extracts: dict[str, dict[str, dict[str, Any]]],
    levels: dict[str, Any],
) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    tk = _tokens()
    colour = {
        "glofas_v5": tk["--c3"],
        "glofas_v4": tk["--c0"] if "--c0" in tk else tk["--c1"],
        "grrr": tk["--c4"],
        "geoglows": tk["--ink-2"],
    }
    style = {"glofas_v5": "-", "glofas_v4": "-.", "grrr": "--", "geoglows": ":"}
    marker = {"glofas_v5": "D", "glofas_v4": "o", "grrr": "s", "geoglows": "^"}
    out = []
    for ev in ("2000", "2013", "2026"):
        if ev == "2026":
            start, end = WINDOW_2026
            window = PEAK_2026
        else:
            e = sat.EVENTS[ev]
            start, end, window = e.window_start, e.window_end, (e.peak_first, e.peak_last)
        fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), sharex=True)
        for ax, p in zip(axes, POINTS, strict=True):
            for src in SOURCES:
                ex = extracts[p.key][src]
                s = (ex.get("series_2026") or ex["series"]) if ev == "2026" else ex["series"]
                w = s.window(start, end)
                if not w.days:
                    continue
                ax.plot(
                    w.days,
                    w.flows,
                    color=colour[src],
                    ls=style[src],
                    lw=1.5,
                    label=SOURCE_LABEL[src],
                )
            if ev == "2026" and p.key == "elefantes":
                for case in rel.CASES:
                    t, q = rel.hydrograph(case)
                    ax.plot(
                        [x.replace(tzinfo=None) for x in t],
                        q,
                        color=tk["--report"],
                        lw=1.0,
                        ls="--" if case != "central" else "-",
                        label=f"release case {case}" if case == "central" else None,
                    )
            ax.axvspan(window[0], window[1], color=tk["--rule"], alpha=0.6, lw=0)
            ax.set_title(p.label, fontsize=9, color=tk["--ink"])
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
            ax.tick_params(labelsize=7, colors=tk["--ink-2"])
            ax.set_ylabel("m³/s", fontsize=8, color=tk["--ink-2"])
        axes[0].legend(fontsize=7, frameon=False)
        if ev == "2026":
            axes[1].legend(fontsize=7, frameon=False)
        fig.suptitle(
            f"{ev}: daily flow by source; grey band = reported peak window at Chókwè"
            + ("; dashed = release cases low, high, 15,000" if ev == "2026" else ""),
            fontsize=9,
        )
        sub = Path(ho.HOLDOUT_DIR) if ev == "2026" else Path()
        out.append(_save(fig, FIGURES / sub / f"m7_hydrographs_{ev}.png"))
        plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
    for ax, p in zip(axes, POINTS, strict=True):
        top = 0.0
        for src in SOURCES:
            lv = levels[p.key][src]
            mx = [v for v, _ in lv["maxima"].values()]
            pos = fl.gringorten(mx)
            ax.scatter(
                [t for t, _ in pos], [v for _, v in pos], s=9, color=colour[src], marker=marker[src]
            )
            top = max(top, max(mx) if mx else 0.0)
            g = lv["full"]["gev"]
            if "levels" in g:
                ts = [int(t) for t in g["levels"]]
                ax.plot(
                    ts,
                    [g["levels"][str(t)]["value"] for t in ts],
                    color=colour[src],
                    ls=style[src],
                    lw=1.4,
                    label=f"{SOURCE_LABEL[src]} ({lv['full']['years']} yr)",
                )
                ax.fill_between(
                    ts,
                    [g["levels"][str(t)]["low"] for t in ts],
                    [g["levels"][str(t)]["high"] for t in ts],
                    color=colour[src],
                    alpha=0.15,
                    lw=0,
                )
        ax.set_xscale("log")
        ax.set_ylim(0, 1.6 * top)
        ax.set_xlabel("return period (years)", fontsize=8, color=tk["--ink-2"])
        ax.set_ylabel("annual maximum daily flow (m³/s)", fontsize=8, color=tk["--ink-2"])
        ax.set_title(p.label, fontsize=9, color=tk["--ink"])
        ax.tick_params(labelsize=7, colors=tk["--ink-2"])
        if p.key == "chokwe":
            ax.axhline(E35_Q5["value_m3s"], color=tk["--report"], lw=0.8, ls=":")
            ax.text(
                1.05,
                E35_Q5["value_m3s"],
                "E-35 5-year 3,639 (reported)",
                fontsize=6,
                color=tk["--report"],
                va="bottom",
            )
    axes[0].legend(fontsize=6.5, frameon=False)
    fig.suptitle(
        "GEV fits (full record) with 90% bootstrap intervals (clipped at 1.6 x the "
        "largest annual maximum); markers: annual maxima (Gringorten)",
        fontsize=9,
    )
    out.append(_save(fig, FIGURES / "m7_return_levels.png"))
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------- build
def parameters() -> list[Parameter]:
    P = Parameter
    out = [
        P(
            "glofas_v5_request",
            {
                "dataset": ef.DATASET,
                "system_version": "version_5_0",
                "hydrological_model": "lisflood",
                "product_type": "consolidated",
                "timespan": "time_mean",
                "variable": "average_river_discharge_in_the_last_24_hours",
                "area_N_W_S_E": ef.AREA,
                "months": ef.SEASON_MONTHS,
                "years_per_request": 2,
                "format": "grib, unarchived",
            },
            "S",
            "values listed by the EWDS process description and constraints of "
            "cems-glofas-historical (read 18 Dec 2026); cost limit 500 fields per request, one "
            "field per day (costing endpoint)",
        ),
        P(
            "glofas_v5_cell_rule",
            f"nearest of the 7 x 7 cells whose mean flow over the held days of 2000 is at least "
            f"{MAIN_STEM_SHARE:.0%} of the largest",
            "I",
            "the same rule as for v4.0, on the v5.0 grid: the v4.0 Combomune cell is off the main "
            "stem in v5.0",
        ),
        P(
            "glofas_v5_record_end",
            str(V5_RECORD_END),
            "I",
            "return levels end with water year 2025; 2026 is held out (FR-16)",
        ),
        P(
            "glofas_v4_access",
            "Open-Meteo Flood API, models consolidated_v4 and forecast_v4",
            "I",
            "the v4.0 reanalysis without a long EWDS request plan (Open-Meteo's copy); labelled on "
            "every hydrograph; 2026 from EWDS when held",
        ),
        P(
            "glofas_cell_rule",
            "largest mean 2000 flow among 7 x 7 cells of 0.05°",
            "I",
            "Open-Meteo snaps to the nearest cell, often off the main stem (its documentation: "
            "'the closest river might not be selected correctly')",
        ),
        P(
            "glofas_period",
            f"{GLOFAS_START} to {GLOFAS_END} requested",
            "S",
            "Open-Meteo returns consolidated_v4 values from 1997-01-01 to 2025-05-31 only (its "
            "page says 1984)",
        ),
        P("grrr_radius_km", mf.GRRR_RADIUS_KM, "P", "candidate HydroBASINS outlets near a point"),
        P(
            "grrr_basin_rule",
            "largest published 2-year flow among the candidates",
            "I",
            "the main stem carries the largest flow; GRRR's return_periods.zarr",
        ),
        P(
            "geoglows_reaches",
            {p.key: p.geoglows_id for p in POINTS},
            "S",
            "M5 record (site/flood/tests/records/m5.json, numbers.flows)",
        ),
        P(
            "water_year",
            "1 Oct to 30 Sep, labelled by its end year",
            "I",
            "one Limpopo wet season (Nov to Apr) per year",
        ),
        P(
            "last_water_year",
            LAST_WATER_YEAR,
            "I",
            "return levels end with water year 2025 for every source; water year 2026 holds the "
            "hold-out flood (FR-16)",
        ),
        P(
            "season_complete",
            f"every day {fl.SEASON[0]} to {fl.SEASON[1]} (month, day) finite",
            "I",
            "a water year with a gap in the wet season is not counted",
        ),
        P(
            "distribution",
            "GEV first, Gumbel beside it; maximum likelihood",
            "I",
            "crc-framework fit_samples, as the wind project (crc_lab.wind.fit)",
        ),
        P(
            "bootstrap",
            {"resamples": ff.BOOTSTRAP, "seed": ff.SEED, "interval": ff.INTERVAL},
            "P",
            "nonparametric bootstrap of the annual maxima",
        ),
        P(
            "extrapolated_beyond",
            f"{ff.EXTRAPOLATED_FACTOR:g} x record length",
            "S",
            "requirements FR-21: 100-year flow labelled extrapolated on a 46-year record",
        ),
        P(
            "common_water_years",
            list(COMMON),
            "I",
            "years all three sources cover (GloFAS via Open-Meteo from 1997, GRRR to 2023)",
        ),
        P(
            "fallback",
            {"days": fl.FALLBACK_DAYS, "factor": fl.FALLBACK_FACTOR},
            "S",
            "plan M7 fallback",
        ),
        P(
            "peak_windows",
            {k: [str(e.peak_first), str(e.peak_last)] for k, e in sat.EVENTS.items()},
            "I",
            "M6 reported peak windows at Chókwè (satellite.EVENTS)",
        ),
        P(
            "combined_flow_range",
            list(COMBINED_RANGE),
            "S",
            "requirements section 6 (22,000: DNGRH via INGD [S]; 11,000: TVM, a lead)",
        ),
        P(
            "main_stem_range",
            list(MAIN_STEM_RANGE),
            "I",
            "requirements section 6: 'far below 7,000 to 12,000' asks to check GloFAS first",
        ),
        P("release_step_h", rel.STEP_H, "P", "time step of the release-case tables"),
    ]
    for a in rel.ANCHORS:
        out.append(
            P(
                f"release_anchor_{a.when:%m%d_%H}",
                "case peak" if a.flow is None else a.flow,
                "I" if a.tag == "L" else a.tag,
                ("[L] lead, not checked at source: " if a.tag == "L" else f"[{a.tag}] ") + a.source,
            )
        )
    for case, (peak, tag, src) in rel.CASES.items():
        out.append(P(f"release_case_{case}", peak, tag, f"{rel.TAG}; {src}"))
    return out


def build(args: argparse.Namespace) -> Record:
    started = time.perf_counter()
    live = bool(args.fetch)
    notes: list[str] = [DISCLAIMER]
    checks: list[Check] = []
    numbers: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    inputs: list[Input] = []

    tests = run_tests()
    numbers["synthetic_tests"] = tests
    checks.append(
        Check(
            "synthetic_tests",
            "the M7 synthetic tests pass (tests/flood/test_m7_flows.py); counted: tests failed, "
            "with pytest's exit code 0",
            tests["returncode"] == 0 and tests["failed"] == 0 and tests["passed"] > 0,
            value=tests["failed"],
            threshold=0,
            unit="tests failed",
            note=tests["summary"],
        )
    )

    extracts: dict[str, dict[str, dict[str, Any]]] = {}
    files: list[Path] = []
    v5_cube = ef.read_cube("version_5_0", held_out=True)
    v4_cube = ef.read_cube("version_4_0", held_out=True) if cube_files("version_4_0") else None
    numbers["glofas_v5_held"] = {
        "first_day": str(v5_cube[0][0]),
        "last_day": str(v5_cube[0][-1]),
        "days": len(v5_cube[0]),
        "files": len(cube_files("version_5_0")),
        "months": "October to April of each year (one request holds two seasons; 500 fields "
        "per request)",
        "dataset_coverage": "version_5_0 consolidated 1980-01-01 to 2026-09-30 (constraints file "
        "read 18 Dec 2026); intermediate 2026-06-01 to 2026-12-15",
    }
    numbers["ewds_requests"] = ewds_log_summary()
    for p in POINTS:
        extracts[p.key] = {
            "glofas_v5": glofas_v5(p, v5_cube),
            "glofas_v4": glofas(p, live, v4_cube),
            "grrr": grrr(p, live),
            "geoglows": geoglows(p, live),
        }
        for ex in extracts[p.key].values():
            files += ex["files"]
    seen = set()
    for f in files:
        if f in seen or not f.exists():
            continue
        seen.add(f)
        inputs.append(_input(f))
    numbers["download_bytes"] = {
        "glofas_v5_ewds": sum(f.stat().st_size for f in seen if "glofas_v5_" in f.name),
        "glofas_v4_ewds": sum(f.stat().st_size for f in seen if "glofas_v4_consolidated" in f.name),
        "glofas_v4_open_meteo": sum(f.stat().st_size for f in seen if "/glofas_v4/" in str(f)),
        "grrr": sum(f.stat().st_size for f in seen if "/grrr/" in str(f)),
        "geoglows_m5_cache": sum(f.stat().st_size for f in seen if "geoglows" in str(f)),
    }

    numbers["sites"] = {
        p.key: {
            "label": p.label,
            "lon": p.lon,
            "lat": p.lat,
            "why": p.why,
            **{src: extracts[p.key][src]["site"] for src in SOURCES},
        }
        for p in POINTS
    }
    numbers["records"] = {
        p.key: {
            src: {
                **fl.continuity(extracts[p.key][src]["series"]),
                "mean_m3s": round(float(np.nanmean(extracts[p.key][src]["series"].flows)), 1),
                "tag": SOURCE_TAG[src],
            }
            for src in SOURCES
        }
        for p in POINTS
    }

    # step 5: return levels
    levels: dict[str, Any] = {}
    rl_rows = []
    for p in POINTS:
        levels[p.key] = {}
        for src in SOURCES:
            mx = {
                y: v
                for y, v in fl.annual_maxima(extracts[p.key][src]["series"]).items()
                if y <= LAST_WATER_YEAR
            }
            full = fits(mx, None)
            common = fits(mx, COMMON)
            levels[p.key][src] = {
                "maxima": mx,
                "in_season_share": round(fl.maxima_in_season_share(mx), 3),
                "full": full,
                "common": common,
            }
            for span, f in (("full", full), ("common", common)):
                for fam in ("gev", "gumbel"):
                    g = f[fam]
                    for t, lv in (g.get("levels") or {}).items():
                        rl_rows.append(
                            {
                                "point": p.key,
                                "source": src,
                                "record": span,
                                "first_water_year": f["first_year"],
                                "last_water_year": f["last_year"],
                                "years": f["years"],
                                "distribution": fam,
                                "return_period_years": int(t),
                                "flow_m3s": round(lv["value"], 1),
                                "low_90_m3s": round(lv["low"], 1),
                                "high_90_m3s": round(lv["high"], 1),
                                "extrapolated": lv["extrapolated"],
                            }
                        )
    numbers["return_levels"] = {
        p: {
            s: {
                "in_season_share": v["in_season_share"],
                "maxima": {str(y): [round(q, 1), str(d)] for y, (q, d) in v["maxima"].items()},
                "full": v["full"],
                "common": v["common"],
            }
            for s, v in d.items()
        }
        for p, d in levels.items()
    }
    numbers["grrr_published_levels"] = {
        p.key: {k: round(v, 1) for k, v in extracts[p.key]["grrr"]["published_levels"].items()}
        for p in POINTS
    }
    numbers["glofas_v5_thresholds"] = (
        "not read in M7: Gumbel by L-moments on the 1980-2025 annual maxima of the ERA5-forced "
        "reanalysis, no trend adjustment described; public files on the GloFAS Auxiliary Data "
        f"page ({M7_CHECKED} R3-12, R3-13)"
    )
    q5 = {
        src: levels["chokwe"][src]["full"]["gev"]["levels"]["5"]
        for src in SOURCES
        if "levels" in levels["chokwe"][src]["full"]["gev"]
    }
    numbers["e35_q5"] = {
        **E35_Q5,
        "fitted": {
            s: {
                "value": round(v["value"], 1),
                "low": round(v["low"], 1),
                "high": round(v["high"], 1),
                "ratio_to_reported": round(v["value"] / E35_Q5["value_m3s"], 2),
            }
            for s, v in q5.items()
        },
    }

    # step 6: peaks
    peaks = event_peaks(extracts)
    numbers["peaks"] = peaks
    fb = fallback(peaks)
    numbers["fallback"] = fb
    numbers["reported"] = list(REPORTED)
    numbers["elefantes_days"] = elefantes_days(extracts)
    numbers["elefantes_forcing"] = elefantes_forcing(fb, numbers["elefantes_days"])
    by_release = {
        x["event"] for x in numbers["elefantes_forcing"] if x["forcing"] == "release figures"
    }
    numbers["iwmi_t44"] = iwmi_beside(levels)
    numbers["iwmi_source"] = IWMI_SOURCE
    numbers["combomune_1988"] = {**COMBOMUNE_1988, "by_source": combomune_1988(levels)}
    range_2000 = next(x for x in REPORTED if x["event"] == "2000" and x["low_m3s"])
    numbers["chokwe_2000_against_range"] = [
        {
            "source": r["source"],
            "peak_m3s": r["peak_m3s"],
            "peak_day": r["peak_day"],
            "inside_9214_19967": r["peak_m3s"] is not None
            and range_2000["low_m3s"] <= r["peak_m3s"] <= range_2000["high_m3s"],
        }
        for r in peaks
        if r["event"] == "2000" and r["point"] == "chokwe"
    ]

    # step 3 and the 2026 check (hold-out)
    numbers["release_cases"] = {c: rel.summary(c) for c in rel.CASES}
    comb = combined_2026(extracts)
    numbers["combined_2026"] = comb
    numbers["modelled_chokwe_2026"] = modelled_chokwe_2026(extracts)

    # step 7: FR-21 pairs
    fr21: dict[str, Any] = {
        "status": "not defined: Q14 sets the Elefantes forcing of each event, not the pairs; the "
        "owner decides the pairs, and the GloFAS levels below are shown, not adopted",
        "by_version": {},
    }
    for src in GLOFAS:
        fr21["by_version"][src] = {}
        for p in ("combomune", "elefantes"):
            g = levels[p][src]["full"]["gev"]
            fr21["by_version"][src][p] = {
                "stopped_by_fallback": any(
                    x["point"] == p and x["stop"] and x["version"] == src for x in fb
                ),
                "years": levels[p][src]["full"]["years"],
                "levels": {
                    str(t): {
                        "flow_m3s": round(g["levels"][str(t)]["value"], 1),
                        "low_m3s": round(g["levels"][str(t)]["low"], 1),
                        "high_m3s": round(g["levels"][str(t)]["high"], 1),
                        "extrapolated": g["levels"][str(t)]["extrapolated"],
                    }
                    for t in FR21_PERIODS
                }
                if "levels" in g
                else None,
            }
    numbers["fr21_pairs"] = fr21
    numbers["gauge_series"] = (
        "not arrived: the Mathe and Persson series and ARA-Sul/DNGRH data requested in M0 "
        "(Appendix A of docs/flood/mozambique_m0_inventory.md) are not in the repository or "
        "local/ on 17 Dec 2026"
    )
    numbers["glofas_v5"] = (
        f"extracted from EWDS cems-glofas-historical: {numbers['glofas_v5_held']['first_day']} "
        f"to {numbers['glofas_v5_held']['last_day']}, October to April"
    )

    # outputs
    DATA.mkdir(parents=True, exist_ok=True)
    tables["hydrographs_2000"] = write_hydrographs(
        DATA / "m7_hydrographs_2000.csv",
        extracts,
        sat.EVENTS["2000"].window_start,
        sat.EVENTS["2000"].window_end,
        "series",
    )
    tables["hydrographs_2013"] = write_hydrographs(
        DATA / "m7_hydrographs_2013.csv",
        extracts,
        sat.EVENTS["2013"].window_start,
        sat.EVENTS["2013"].window_end,
        "series",
    )
    tables["hydrographs_2026"] = write_hydrographs(
        DATA / ho.HOLDOUT_DIR / "m7_hydrographs_2026.csv",
        extracts,
        *WINDOW_2026,
        "series_2026_or_series",
    )
    tables["release_cases_2026"] = write_release_cases(
        DATA / ho.HOLDOUT_DIR / "m7_release_cases_2026.csv"
    )
    tables["return_levels"] = write_return_levels(DATA / "m7_return_levels.csv", rl_rows)

    # checks
    window_series = []
    for p in POINTS:
        for src in SOURCES:
            ex = extracts[p.key][src]
            for ev in ("2000", "2013"):
                e = sat.EVENTS[ev]
                window_series.append(ex["series"].window(e.window_start, e.window_end))
            s26 = ex.get("series_2026") or ex["series"]
            w26 = s26.window(*WINDOW_2026)
            if w26.days:
                window_series.append(w26)
    for c in rel.CASES:
        t, q = rel.hydrograph(c)
        window_series.append(
            fl.Series(tuple(x.date() for x in t), np.asarray(q))  # sub-daily: gaps not counted
        )
    bad = 0
    for s in window_series[: -len(rel.CASES)]:
        if not s.days:  # nothing held in the window
            bad += 1
            continue
        c = fl.continuity(s)
        bad += c["missing_days"] + c["nonfinite"] + c["negative"]
    for s in window_series[-len(rel.CASES) :]:
        bad += int((s.flows < 0).sum()) + int((~np.isfinite(s.flows)).sum())
    checks.append(
        Check(
            "hydrographs_continuous_nonnegative",
            "every hydrograph of the event windows (three points x three sources x three events, "
            "and the four release cases) has no missing day, no non-finite and no negative flow",
            bad == 0,
            value=bad,
            threshold=0,
            unit="days missing, non-finite or negative",
            note=f"{len(window_series)} series",
            figures=("m7_hydrographs_2000.png", "m7_hydrographs_2013.png"),
        )
    )
    for src in SOURCES:
        limpopo = [
            r
            for r in peaks
            if r["source"] == src
            and r["point"] != "elefantes"
            and r.get("days_outside_window") is not None
        ]
        worst = max(abs(r["days_outside_window"]) for r in limpopo)
        late = [
            f"{r['event']} {r['point']} {r['peak_day']} ({r['days_outside_window']:+d} d)"
            for r in limpopo
            if r["days_outside_window"] != 0
        ]
        checks.append(
            Check(
                f"peak_dates_{src}",
                f"{SOURCE_LABEL[src]}: on the Limpopo (Combomune and Chókwè), each event peak "
                f"falls within {fl.FALLBACK_DAYS} days of the reported peak window at Chókwè (the "
                "plan's tolerance; Combomune lies upstream); the Elefantes has no reported date",
                None if src in CUT_FROM_PASS else worst <= fl.FALLBACK_DAYS,
                value=worst,
                threshold=(
                    "shown, not judged: cut from the pass test (owner, 20 Dec 2026; plan M7 Cut)"
                    if src in CUT_FROM_PASS
                    else fl.FALLBACK_DAYS
                ),
                unit="days outside the window, largest",
                note=f"{len(limpopo)} peaks; outside the window: "
                + ("; ".join(late) if late else "none"),
                figures=("m7_hydrographs_2000.png", "m7_hydrographs_2013.png"),
            )
        )
    for src in GLOFAS:
        mine = [x for x in fb if x["version"] == src]
        # Q14: a miss on the Elefantes in an event forced by release figures is decided, not open
        handled = [
            x for x in mine if x["stop"] and x["point"] == "elefantes" and x["event"] in by_release
        ]
        stops = [x for x in mine if x["stop"] and x not in handled]
        judged = [x for x in mine if x["ratio"] is not None or x["days_outside"] is not None]
        version = "v5.0" if src == "glofas_v5" else "v4.0"
        checks.append(
            Check(
                f"{src}_fallback",
                f"GloFAS {version} meets every reported event peak checked at source within 5 "
                "days and a factor of 2 (plan M7 fallback); a miss stops that part and goes to "
                "the owner, except an Elefantes miss in an event Q14 forces by release figures",
                not stops,
                value=len(stops),
                threshold=0,
                unit="event peaks missed",
                note=(
                    "missed: "
                    + "; ".join(
                        f"{x['event']} {x['point']}: {x['glofas_peak_m3s']:,.0f} m³/s on "
                        f"{x['glofas_peak_day']}, ratio {x['ratio']} to {x['reported_m3s']:,.0f}"
                        if x["ratio"] is not None
                        else f"{x['event']} {x['point']}: {x['days_outside']:+d} days"
                        for x in stops
                    )
                    if stops
                    else "none"
                )
                + (
                    "; decided by Q14 (release figures): "
                    + "; ".join(f"{x['event']} {x['point']} ratio {x['ratio']}" for x in handled)
                    if handled
                    else ""
                )
                + f"; {len(judged)} comparisons judged",
            )
        )
    held_v5 = numbers["glofas_v5_held"]
    covers_2026 = held_v5["last_day"] >= "2026-01-31"
    missing_pairs = ["_".join(y) for y in (ef.TEST, *ef.PAIRS) if not ef.target(y).exists()]
    checks.append(
        Check(
            "glofas_v5_extracted",
            "GloFAS v5.0 historical (consolidated) daily flow held at the points for 1980 to "
            "January 2026 (FR-13, plan steps 1 and 2; Q13 side by side with v4.0)",
            held_v5["first_day"] <= "1980-01-31" and covers_2026 and not missing_pairs,
            value=held_v5["days"],
            threshold="1980-01 to 2026-01 held, every planned file",
            unit="days held",
            note=f"{held_v5['first_day']} to {held_v5['last_day']} ({held_v5['months']}); "
            f"files missing: {', '.join(missing_pairs) or 'none'}; "
            f"{held_v5['files']} files; requests: {numbers['ewds_requests'].get('requests')}",
        )
    )
    n_rl = sum(1 for src in SOURCES if "levels" in levels["combomune"][src]["full"]["gev"])
    checks.append(
        Check(
            "envelope_table",
            "return levels with 90% intervals at Combomune from each source that could be "
            "reached (FR-14)",
            n_rl >= 1,
            value=n_rl,
            threshold=">= 1",
            unit="sources with return levels",
            note=f"{len(rl_rows)} rows in {tables['return_levels']['path']}",
            figures=("m7_return_levels.png",),
        )
    )
    held = []
    for c in rel.CASES:
        s = rel.summary(c)
        held.append(s["steps_at_peak"])
    anchors_ok = 0
    for c in rel.CASES:
        times, q = rel.hydrograph(c)
        for a in rel.ANCHORS:
            want = rel.CASES[c][0] if a.flow is None else a.flow
            i = times.index(a.when) if a.when in times else None
            if i is None or abs(q[i] - want) > 0.5:
                anchors_ok += 1
    checks.append(
        Check(
            "release_cases_shape",
            "each release case passes through every anchor (FR-13) and reaches its peak at one "
            "time step only (no peak held; FR-13 'not held at its peak for days')",
            anchors_ok == 0 and max(held) == 1,
            value={"anchors_missed": anchors_ok, "steps_at_peak_max": max(held)},
            threshold="0 anchors missed; 1 step at the peak",
            unit="",
        )
    )
    inside = sum(1 for r in comb if r["inside_11000_22000"])
    checks.append(
        Check(
            "combined_flow_2026",
            "Combomune flow on 15 to 16 Jan plus each release case peak against 11,000 to "
            "22,000 m³/s below the confluence (requirements section 6)",
            None,
            threshold="a plausibility comparison for the owner, not a pass or fail",
            note=f"{inside} of {len(comb)} combinations inside the range; Combomune is about a "
            "day upstream of Chókwè and the peaks are added without routing",
        )
    )
    layout_bad = [
        str(f.relative_to(paths.ROOT))
        for f in DATA.rglob("*")
        if f.is_file() and "2026" in f.name and ho.HOLDOUT_DIR not in f.parts
    ]
    checks.append(
        Check(
            "holdout_2026_layout",
            "every M7 file about 2026 under site/flood/data/mozambique/m7/ lies in holdout_2026",
            not layout_bad,
            value=len(layout_bad),
            threshold=0,
            unit="files",
            note="; ".join(layout_bad),
        )
    )
    checks.append(
        Check(
            "gauge_series",
            "the gauge series requested in M0 compared with the three sources (plan step 8)",
            None,
            threshold="not arrived",
            note=numbers["gauge_series"],
        )
    )

    figs = figures(extracts, levels) if not args.no_figures else []
    numbers["seconds"] = round(time.perf_counter() - started, 1)
    notes += [
        "GloFAS v4.0 to 2025 is read from Open-Meteo's copy, not from the Early Warning Data "
        "Store: values may differ from the publisher's files by Open-Meteo's processing (its API "
        "data are CC BY 4.0, crediting GloFAS).",
        "GloFAS licence (CEMS-FLOODS datasets licence rev. 1, read 18 Dec 2026): free "
        "reproduction, distribution, communication to the public and adaptation, with no "
        "non-commercial clause; the data must not be presented as a flood warning; notice "
        "'Generated using Copernicus Emergency Management Service information [Year]', and "
        "'Contains modified Copernicus Emergency Management Service information [Year]' when "
        "modified; provided as is, without warranty.",
        "January 2026 GloFAS v4.0 values: "
        + _v4_2026_words({"sites": numbers["sites"]})
        + "; Open-Meteo's consolidated_v4 ends on 31 May 2025.",
        "GloFAS v5.0 files not held: "
        + (", ".join("_".join(y) for y in ef.PAIRS if not ef.target(y).exists()) or "none")
        + ". Every v5.0 number for a missing period (including the 2013 event when 2013 is "
        "missing) is absent, not estimated; return levels use the water years held.",
        "GloFAS v5.0 is held for October to April only (the wet season; a request holds two "
        "seasons within the 500-field limit). Its records therefore show the May to September "
        "days as missing; annual maxima need every day of November to April.",
        "GRRR ends on 23 Dec 2023: no 2026 values. GEOGLOWS v2 runs no reservoirs: the "
        "Elefantes flow below Massingir is unregulated in it. Whether GloFAS v4.0, v5.0 and GRRR "
        "model Massingir is not stated in what was read, including the EWDS dataset pages "
        "(research prompt R1).",
        "The GloFAS v5.0 reservoir parameters were computed from GloFAS v4.0 reanalysis flows "
        "upstream of each reservoir (LISFLOOD documentation: 'GloFASv4 reanalysis upstream of "
        f"the reservoir for GloFASv5 tables'; {M7_CHECKED} R3-15), so v4.0's low bias on the "
        "Elefantes may carry into v5.0 at Massingir. Massingir meets every stated v5.0 reservoir "
        "criterion, but no named list was reachable (R1-8, R3-14).",
        "Every reported value in the peak table is context or a plausibility check, never a "
        "parameter; leads and ranges are labelled as such.",
        "2026 hydrographs, release cases and their figure lie under holdout_2026; this record "
        "and report name 2026 numbers and are hold-out files (FR-16).",
        "Model and agents: built by Opus 5.5 (subagent) on 17 to 19 Dec 2026; no subagents. "
        "EWDS requests were sent one at a time by ewds_fetch (log under $FLOOD_CACHE).",
    ]
    return Record(
        id=RECORD_ID,
        stage="M7",
        title="Mozambique: flow forcing, Massingir release cases and flow envelope (2000, 2013, "
        "2026)",
        inputs=inputs,
        parameters=parameters(),
        numbers=numbers,
        tables=tables,
        checks=checks,
        figures=figs,
        notes=notes,
    )


# ---------------------------------------------------------------------------- report
def _fmt(v: Any) -> str:
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}" if abs(v) >= 10000 else str(v)
    return str(v)


def _cell(v: Any) -> str:
    return _fmt(v).replace("|", "/").replace("\n", " ")


def _fig(f: str) -> str:
    return f"![{Path(f).stem}](../figures/{f.split('docs/flood/figures/', 1)[1]})"


def _v4_2026_words(n: dict[str, Any]) -> str:
    model = n["sites"]["chokwe"]["glofas_v4"]["model"]
    if "EWDS" in model:
        return "its consolidated reanalysis from EWDS (October 2025 to April 2026)"
    return "Open-Meteo's day-one operational forecast (no v4.0 reanalysis held for 2026)"


def _ewds_words(r: dict[str, Any]) -> str:
    if not r.get("requests"):
        return "none logged"
    failed = "; ".join(
        f"job {x['job']} ({'-'.join(x['years'] or [])}) {x['event']} at {x['at']}"
        for x in r.get("failed", [])
    )
    return (
        (
            (
                f"one request failed and was not retried: {failed} (MARS error); its years were "
                "requested again one year per request at the owner's word (19 Dec 2026); "
                if all(ef.target(y).exists() for y in ef.PAIRS)
                else f"FAILED: {failed} (MARS error; not retried, downloading stopped); "
            )
            if failed
            else ""
        )
        + f"{r['requests']} submitted, {r['downloaded']} downloaded, {r['errors']} errors; queue "
        f"{r['queue_s_total']} s in all (longest {r['queue_s_max']} s), run {r['run_s_total']} s, "
        f"wall {r['wall_s_total']} s; {r['bytes_total'] / 1e6:.1f} MB; {r['first']} to "
        f"{r['last']} (log {r['log']})"
    )


def report(doc: dict[str, Any]) -> str:
    """The MZ7 report, every number read from the record ``doc``."""
    n = doc["numbers"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    L = [
        "# MZ7. Flow forcing, Massingir release cases and flow envelope (stage M7)",
        "",
        f"Generated from `site/flood/tests/records/m7.json` ({doc['created_at']}); do not edit.",
        "",
        f"> {DISCLAIMER}",
        "",
        f"**Verdict: {verdict}.** Requirements FR-13, FR-14, FR-21 (pairs), section 6; plan M7 "
        "steps 1 to 8.",
        "",
        "> **Hold-out (FR-16).** 2026 hydrographs, release cases and the 2026 figure lie under "
        "`holdout_2026`; this report and its record name 2026 numbers and are hold-out files.",
        "",
        "> **GloFAS version (Q13 stays open).** GloFAS v5.0 is read from the Early Warning Data "
        "Store (EWDS, dataset cems-glofas-historical, consolidated reanalysis, October to April "
        "of each year); v4.0 from the Open-Meteo Flood API copy of its reanalysis to May 2025 "
        "and, for 2026, " + _v4_2026_words(n) + ". The two are shown side by side; neither is "
        "chosen here.",
        "",
        "## Checks",
        "",
        "| Check | Verdict | Value | Threshold | Note |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in doc["checks"]:
        v = {True: "pass", False: "fail", None: "not judged"}[c["passed"]]
        th = c["threshold"] if c["threshold"] is not None else "–"
        val = json.dumps(c["value"]) if isinstance(c["value"], dict) else _cell(c["value"])
        L.append(
            f"| {c['name']} | {v} | {val} {c.get('unit', '')} | {_cell(th)} | "
            f"{_cell(c.get('note', ''))[:400]} |"
        )
    L += [
        "",
        "## 1. Points and sources (plan steps 1, 2, 4)",
        "",
        "| Point | Source | Where | Record | Mean (m³/s) | Tag |",
        "| --- | --- | --- | --- | ---: | --- |",
    ]
    for p, site in n["sites"].items():
        for src in SOURCES:
            s = site[src]
            r = n["records"][p][src]
            if src in GLOFAS:
                where = (
                    f"cell {s['cell_lat']}, {s['cell_lon']} ({s['km_from_point']} km); "
                    f"{s['candidates']} cells, 2000 mean {s['cell_mean_m3s_2000']} against "
                    f"largest {s['largest_mean_m3s_2000']}"
                )
            elif src == "grrr":
                where = (
                    f"{s['hybas_id']} outlet {s['outlet_lat']}, {s['outlet_lon']} "
                    f"({s['km_from_point']} km); {s['candidates']} candidates, 2-year "
                    f"{s['q2_m3s']} against largest {s['largest_q2_m3s']}"
                )
            else:
                where = f"river id {s['river_id']} (M5)"
            L.append(
                f"| {site['label']} | {SOURCE_LABEL[src]} | {where} | {r['first']} to "
                f"{r['last']} | {r['mean_m3s']} | {r['tag']} |"
            )
    L += [
        "",
        f"- GloFAS v5.0: {n['glofas_v5']}. Dataset coverage: "
        f"{n['glofas_v5_held']['dataset_coverage']}.",
        f"- EWDS requests: {_ewds_words(n['ewds_requests'])}.",
        f"- Downloads (bytes): {n['download_bytes']}.",
        "",
        "## 2. Peaks and dates beside reported values (plan step 6)",
        "",
        "Modelled peaks are the largest daily flow in the M6 inventory window of each event "
        "(2026: 15 Dec 2025 to 28 Feb 2026). Days outside: from the modelled day to the "
        "reported peak window at Chókwè (0 inside).",
        "",
        "| Event | Point | Source | Peak (m³/s) | Day | Reported window | Days outside |",
        "| --- | --- | --- | ---: | --- | --- | ---: |",
    ]
    for r in n["peaks"]:
        L.append(
            f"| {r['event']} | {r['point']} | {SOURCE_LABEL[r['source']]} | "
            f"{_fmt(r['peak_m3s'])} | {r['peak_day']} | {r['reported_window']} | "
            f"{_fmt(r.get('days_outside_window'))} |"
        )
    L += [
        "",
        "Reported values (context and plausibility checks; none sets a parameter):",
        "",
        "| Event | Point | What | Value or range (m³/s) | Status | Use | Source |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for x in n["reported"]:
        val = (
            _fmt(x["value_m3s"])
            if x["value_m3s"] is not None
            else f"{_fmt(x['low_m3s'])} to {_fmt(x['high_m3s'])}"
            if x["low_m3s"]
            else "–"
        )
        L.append(
            f"| {x['event']} | {x['point']} | {_cell(x['what'])} | {val} | "
            f"{_cell(x['status'])} | {_cell(x['use'])} | {_cell(x['source'])} |"
        )
    L += [
        "",
        "2000 at Chókwè against the range of reported values (9,214 to 19,967 m³/s; a range, "
        "not a target): "
        + "; ".join(
            f"{SOURCE_LABEL[r['source']]} {_fmt(r['peak_m3s'])} on {r['peak_day']} "
            f"({'inside' if r['inside_9214_19967'] else 'outside'})"
            for r in n["chokwe_2000_against_range"]
        )
        + ".",
        "",
        "### GloFAS fallback (plan M7)",
        "",
        "| Version | Event | Point | GloFAS peak | Day | Reported (checked) | Ratio | Days "
        "outside | Stop |",
        "| --- | --- | --- | ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for x in n["fallback"]:
        L.append(
            f"| {SOURCE_LABEL[x['version']]} | {x['event']} | {x['point']} | "
            f"{_fmt(x['glofas_peak_m3s'])} | "
            f"{x['glofas_peak_day']} | {_fmt(x['reported_m3s'])} {x.get('reported_is', '')} | "
            f"{_fmt(x['ratio'])} | "
            f"{_fmt(x['days_outside'])} {x['timing_note']} | {_fmt(x['stop'])} |"
        )
    L += [
        "",
        "The 2000 Elefantes value (15,800 m³/s 'au droit du barrage') is most likely the inflow "
        "to Massingir; no 2000 outflow is published. A modelled cell below the dam is the "
        "model's outflow when the model holds the reservoir, so the ratio compares unlike "
        "quantities there.",
        "",
        "### Elefantes below Massingir on the days a Massingir value is checked",
        "",
        "| Event | Day | Reported (m³/s) | What | Source | Modelled (m³/s) | Ratio | Within a "
        "factor of 2 |",
        "| --- | --- | ---: | --- | --- | ---: | ---: | --- |",
    ]
    for x in n["elefantes_days"]:
        L.append(
            f"| {x['event']} | {x['day']} | {_fmt(x['reported_m3s'])} | {x['reported_what']} | "
            f"{SOURCE_LABEL[x['source']]} | {_fmt(x['modelled_m3s'])} | {_fmt(x['ratio'])} | "
            f"{_fmt(x['within_factor_2'])} |"
        )
    L += [
        "",
        "2013: daily mean outflows, not necessarily the peak; the press figures of 3,000 to "
        "3,500 m³/s are contradicted by the same DNA bulletin. 2026: a release on the rise, "
        "not the peak.",
        "",
        "### Elefantes forcing by event (Q14, owner, 19 Dec 2026)",
        "",
        "GloFAS v5.0 is used for an event where it lies within a factor of 2 of every figure "
        "checked at source for that event; otherwise the event uses published release figures.",
        "",
        "| Event | GloFAS v5.0 compared | Ratios | Forcing |",
        "| --- | --- | --- | --- |",
    ]
    for x in n["elefantes_forcing"]:
        L.append(
            f"| {x['event']} | {'; '.join(x['compared']) or '–'} | "
            f"{', '.join(str(r) for r in x['ratios']) or '–'} | "
            f"{SOURCE_LABEL.get(x['forcing'], x['forcing']) if x['forcing'] else 'not decided'} |"
        )
    L += [""]
    for f in doc["figures"]:
        if "hydrographs" in f:
            L += [_fig(f), ""]
    L += [
        "## 3. Massingir release cases, January 2026 (plan step 3; hold-out)",
        "",
        f"Tag: {rel.TAG}. Table `{doc['tables']['release_cases_2026']['path']}` "
        f"({doc['tables']['release_cases_2026']['step_h']}-hour steps, UTC). Anchors and their "
        "tags are in Parameters (release_anchor_*).",
        "",
        "| Case | Peak (m³/s) | Peak (UTC) | Hours at ≥ 90% of peak | Volume 12 Jan to 1 Feb "
        "(km³) | Volume / reservoir capacity (lead) | Peak source |",
        "| --- | ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for c, s in n["release_cases"].items():
        L.append(
            f"| {c} | {_fmt(s['peak_m3s'])} | {s['peak_utc']} | "
            f"{s['hours_at_or_above_90pct_of_peak']} | {s['volume_km3']} | "
            f"{s['volume_over_reservoir_capacity']} | {_cell(s['peak_source'])} |"
        )
    L += [
        "",
        "Combined flow on 15 to 16 Jan (Combomune peak plus release peak, no routing) against "
        "11,000 to 22,000 m³/s below the confluence:",
        "",
        "| Limpopo source | Combomune peak (m³/s) | Day | Case | Release peak | Combined | "
        "Inside | Main stem vs 7,000 to 12,000 |",
        "| --- | ---: | --- | --- | ---: | ---: | --- | --- |",
    ]
    for r in n["combined_2026"]:
        L.append(
            f"| {SOURCE_LABEL[r['limpopo_source']]} | "
            f"{_fmt(r['combomune_peak_15_16_jan_m3s'])} | {r['combomune_day']} | "
            f"{r['case']} | {_fmt(r['release_peak_m3s'])} | {_fmt(r['combined_m3s'])} | "
            f"{_fmt(r['inside_11000_22000'])} | {r['main_stem_vs_7000_12000']} |"
        )
    L += [
        "",
        "Each source's own flow below the confluence on 15 to 16 Jan, against the same range:",
        "",
        "| Source | Peak 15 to 16 Jan (m³/s) | Day | Inside 11,000 to 22,000 | "
        "Massingir modelled |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for r in n["modelled_chokwe_2026"]:
        L.append(
            f"| {SOURCE_LABEL[r['source']]} | {_fmt(r['peak_15_16_jan_m3s'])} | {r['day']} | "
            f"{_fmt(r['inside_11000_22000'])} | {r['massingir_modelled']} |"
        )
    L += [""]
    L += [
        "## 4. Return levels per source (plan step 5, FR-14)",
        "",
        "GEV by maximum likelihood through crc-framework, 90% bootstrap interval in brackets; "
        "Gumbel in the CSV. Annual maxima per water year (Oct to Sep). *: extrapolated (return "
        "period above twice the record). Table: "
        f"`{doc['tables']['return_levels']['path']}`.",
        "",
        "| Point | Source | Record | Years | 2 | 5 | 10 | 20 | 50 | 100 | Maxima in Nov to Apr |",
        "| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- | ---: |",
    ]
    for p, d in n["return_levels"].items():
        for src, v in d.items():
            for span in ("full", "common"):
                f = v[span]
                g = f["gev"]
                if "levels" not in g:
                    L.append(
                        f"| {p} | {SOURCE_LABEL[src]} | {span} | {f['years']} | "
                        f"{g.get('failed', '')} | | | | | | |"
                    )
                    continue
                cells = []
                for t in ff.RETURN_PERIODS:
                    lv = g["levels"][str(t)]
                    star = "*" if lv["extrapolated"] else ""
                    cells.append(f"{lv['value']:,.0f}{star} [{lv['low']:,.0f}–{lv['high']:,.0f}]")
                L.append(
                    f"| {p} | {SOURCE_LABEL[src]} | {span} {f['first_year']}–"
                    f"{f['last_year']} | {f['years']} | "
                    + " | ".join(cells)
                    + f" | {v['in_season_share']:.0%} |"
                )
    L += [
        "",
        "GRRR's own published return periods (return_periods.zarr; its method is not stated in "
        "the notebook read) beside the lab's fit: "
        + "; ".join(
            f"{p}: "
            + ", ".join(
                f"{k} yr {v:,.0f}" for k, v in sorted(lv.items(), key=lambda kv: int(kv[0]))
            )
            for p, lv in n["grrr_published_levels"].items()
        )
        + ".",
        "",
        f"GloFAS v5.0 published thresholds: {n['glofas_v5_thresholds']}.",
        "",
        "### Beside the IWMI basin report, Table 4.4",
        "",
        f"Reported values: {n['iwmi_source']}. Mean annual maximum over each source's full "
        "record; GEV levels with the 90% interval; ratio = fitted / reported.",
        "",
        "| Point | Source | Years | Mean annual max (ratio) | 20 yr (ratio) | 50 yr (ratio) | "
        "100 yr (ratio) |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for p, d in n["iwmi_t44"].items():
        r = d["reported"]
        L.append(
            f"| {d['site']} | reported | – | {_fmt(r['mean'])} | {_fmt(r['20'])} | "
            f"{_fmt(r['50'])} | {_fmt(r['100'])} |"
        )
        for src in SOURCES:
            v = d[src]
            cells = []
            for t in ("20", "50", "100"):
                lv = v[t]
                cells.append(
                    "–"
                    if lv is None
                    else f"{lv['value']:,.0f}{'*' if lv['extrapolated'] else ''} "
                    f"[{lv['low']:,.0f}–{lv['high']:,.0f}] ({lv['ratio']})"
                )
            L.append(
                f"| {p} | {SOURCE_LABEL[src]} | {v['years']} | "
                f"{_fmt(v['mean_annual_max_m3s'])} ({_fmt(v['mean_ratio'])}) | "
                + " | ".join(cells)
                + " |"
            )
    c88 = n["combomune_1988"]
    L += [
        "",
        f"Combomune, 1988: reported {c88['value_m3s']:,.0f} m³/s on {c88['day']} "
        f"({c88['source']}). Water-year 1988 maximum per source: "
        + "; ".join(
            f"{SOURCE_LABEL[s]} "
            + (
                "not in the record"
                if v is None
                else f"{v['peak_m3s']:,.0f} on {v['day']} (ratio {v['ratio']})"
            )
            for s, v in c88["by_source"].items()
        )
        + ".",
        "",
        f"5-year flood at E-35 (Chókwè): reported {n['e35_q5']['value_m3s']:,.0f} m³/s "
        f"({n['e35_q5']['status']}; {n['e35_q5']['source']}). Fitted 5-year flow below the "
        "confluence: "
        + "; ".join(
            f"{SOURCE_LABEL[s]} {v['value']:,.0f} [{v['low']:,.0f}–{v['high']:,.0f}], "
            f"ratio {v['ratio_to_reported']}"
            for s, v in n["e35_q5"]["fitted"].items()
        )
        + ".",
        "",
    ]
    for f in doc["figures"]:
        if "return_levels" in f:
            L += [_fig(f), ""]
    fr = n["fr21_pairs"]
    L += [
        "## 5. Return-period inflow pairs for FR-21 (plan step 7)",
        "",
        f"**{fr['status']}.**",
        "",
        "| Version | Branch | Stopped by fallback | Years | 10 | 20 | 50 | 100 |",
        "| --- | --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for src, p, v in ((src, p, v) for src, d in fr["by_version"].items() for p, v in d.items()):
        head = f"| {SOURCE_LABEL[src]} | {p} | {_fmt(v['stopped_by_fallback'])} | {v['years']} |"
        if not v["levels"]:
            L.append(head + " – | – | – | – |")
            continue
        cells = [
            f"{v['levels'][str(t)]['flow_m3s']:,.0f}"
            f"{'*' if v['levels'][str(t)]['extrapolated'] else ''} "
            f"[{v['levels'][str(t)]['low_m3s']:,.0f}–{v['levels'][str(t)]['high_m3s']:,.0f}]"
            for t in FR21_PERIODS
        ]
        L.append(head + " " + " | ".join(cells) + " |")
    L += [
        "",
        "The independent-peaks case at 100 years and the GRRR and GEOGLOWS runs wait for the "
        "same decision (plan step 7: review with the owner before M10).",
        "",
        "## 6. Gauge series (plan step 8)",
        "",
        f"{n['gauge_series']}.",
        "",
        "## Parameters",
        "",
        "| Name | Value | Tag | Source |",
        "| --- | --- | --- | --- |",
    ]
    for p in doc["parameters"]:
        L.append(f"| {p['name']} | {_cell(p['value'])} | {p['tag']} | {_cell(p['source'])} |")
    L += ["", "## Notes", ""] + [f"- {_cell(x)}" for x in doc["notes"][1:]]
    L += ["", f"Run time {n['seconds']} s.", ""]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="download what is not held")
    parser.add_argument("--records", type=Path, default=paths.RECORDS)
    parser.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    record = build(args)
    path = record.write(args.records)
    if args.records == paths.RECORDS:
        _atomic_text(REPORT, report(json.loads(path.read_text(encoding="utf-8"))))
    print(
        json.dumps(
            {
                "record": str(path),
                "passed": record.passed,
                "checks": {c.name: c.passed for c in record.checks},
            },
            indent=1,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
