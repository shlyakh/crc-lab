"""M7 check: flow forcing, Massingir release cases and the flow envelope at Chókwè.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.m7_flow_forcing [--fetch]

Mozambique stage M7 (docs/flood/mozambique_implementation_plan.md; requirements FR-13, FR-14,
FR-21, section 6, Q13).

1. GloFAS daily flow at Combomune, on the Elefantes below Massingir and below the confluence
   (Chókwè), for the 2000 and 2013 windows. GloFAS v5.0 needs an Early Warning Data Store account
   (``m7_fetch.EWDS_STATUS``) and is not extracted; GloFAS v4.0 is read through the Open-Meteo
   Flood API, which serves it without an account (``m7_fetch``), and is labelled so everywhere.
2. January 2026 from GloFAS v4.0 (Open-Meteo serves only the day-one operational forecast for
   2026, not the reanalysis) and from GEOGLOWS v2; v5.0 blocked as in step 1 (Q13 stays open).
3. The three Massingir release cases and the optional 15,000 m³/s case (``release_2026``).
4. Google GRRR (public bucket, CC BY 4.0) and GEOGLOWS v2 (M5's series) at the same points.
5. Return levels per source and point: GEV (and Gumbel beside it) through crc-framework with 90%
   bootstrap intervals (``risk.flow_frequency``), on the full record and on the common water
   years of all three sources; GRRR's own published return periods beside the lab's fit.
6. Peaks and dates beside reported values per event; the 2026 combined-flow check of section 6.
7. Return-period inflow pairs for FR-21 (from GloFAS v5.0: blocked; v4.0 shown, not adopted).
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
SOURCES = ("glofas_v4", "grrr", "geoglows")
SOURCE_LABEL = {
    "glofas_v4": "GloFAS v4.0 (via Open-Meteo)",
    "glofas_v5": "GloFAS v5.0 (EWDS)",
    "grrr": "Google GRRR (model 8583a5c2 v0)",
    "geoglows": "GEOGLOWS v2 retrospective",
}
SOURCE_TAG = {
    "glofas_v4": "reanalysis, GloFAS v4.0 consolidated (2026: v4.0 day-one forecast)",
    "grrr": "reanalysis, GRRR model_id_8583a5c2_v0",
    "geoglows": "reanalysis (retrospective simulation), GEOGLOWS v2 REST 2.3.0",
}
GLOFAS_START = "1997-01-01"
GLOFAS_END = "2025-12-31"
GLOFAS_2026 = ("2025-12-01", "2026-02-28")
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

#: reported values beside the modelled peaks (plan step 6). "checked" = read at source.
REPORTED: tuple[dict[str, Any], ...] = (
    {
        "event": "2000",
        "point": "elefantes",
        "what": "peak flow at Massingir dam, February 2000",
        "value_m3s": 15800.0,
        "low_m3s": None,
        "high_m3s": None,
        "date": None,
        "status": "checked at source",
        "use": "fallback comparison (magnitude only; no date stated)",
        "source": "CFBR paper (Del Rey, Munguambe, Moquet): 'Un débit de pointe de 15 800 m3/s "
        "fut relevé au droit du barrage' (docs/research/mozambique-massingir-releases-checked.md "
        "item 9)",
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
def glofas(point: FlowPoint, live: bool) -> dict[str, Any]:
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
    p26, d26, q26 = mf.glofas_series(
        cell["lat"], cell["lon"], "forecast_v4", *GLOFAS_2026, live=live, held_out=True
    )
    return {
        "series": s,
        "series_2026": fl.series(d26, q26),
        "files": [path, mf.folder() / "glofas_v4" / f"cells_{point.key}.json", p26],
        "site": {
            "cell_lat": cell["lat"],
            "cell_lon": cell["lon"],
            "km_from_point": cell["km_from_point"],
            "cell_mean_m3s_2000": round(cell["mean_m3s"], 1),
            "candidates": len(cells),
            "largest_mean_m3s_2000": round(cells[0]["mean_m3s"], 1),
            "rule": f"of the 7 x 7 cells around the point, the nearest whose mean 2000 flow is at "
            f"least {MAIN_STEM_SHARE:.0%} of the largest (the main stem)",
            "model": "consolidated_v4 (reanalysis), forecast_v4 for 2026",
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
        for src in ("glofas_v4", "geoglows"):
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


def fallback(peaks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """GloFAS peaks against reported peak flows checked at source, and against the windows."""
    out = []
    for r in peaks:
        if r["source"] != "glofas_v4" or r["peak_m3s"] is None:
            continue
        reported = next(
            (
                x
                for x in REPORTED
                if x["event"] == r["event"]
                and x["point"] == r["point"]
                and x["value_m3s"] is not None
                and x["status"] == "checked at source"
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
                "glofas_peak_m3s": r["peak_m3s"],
                "glofas_peak_day": r["peak_day"],
                "reported_m3s": reported["value_m3s"] if reported else None,
                **c,
                "stop": bool(c["factor_flag"] or c["days_flag"]),
                "timing_note": "" if timing_applies else "no reported date on the Elefantes",
            }
        )
    return out


def combined_2026(extracts: dict[str, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    rows = []
    for src in ("glofas_v4", "geoglows"):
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
    for src in ("glofas_v4", "geoglows"):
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
                    "glofas_v4": "not stated in what was read",
                    "geoglows": "no (GEOGLOWS v2 runs no reservoirs)",
                }[src],
            }
        )
    return rows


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

    names = ["--ink", "--ink-2", "--mute", "--rule", "--c1", "--c2", "--c3", "--c4", "--report"]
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
    colour = {"glofas_v4": tk["--c1"], "grrr": tk["--c4"], "geoglows": tk["--ink-2"]}
    style = {"glofas_v4": "-", "grrr": "--", "geoglows": ":"}
    marker = {"glofas_v4": "o", "grrr": "s", "geoglows": "^"}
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
                s = ex.get("series_2026") if ev == "2026" and src == "glofas_v4" else ex["series"]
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
            "glofas_v4_access",
            "Open-Meteo Flood API, models consolidated_v4 and forecast_v4",
            "I",
            "the only GloFAS route open without an account (EWDS needs one); labelled on every "
            "hydrograph",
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
    for p in POINTS:
        extracts[p.key] = {
            "glofas_v4": glofas(p, live),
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
        "glofas_v4": sum(f.stat().st_size for f in seen if "glofas_v4" in str(f)),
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
            mx = fl.annual_maxima(extracts[p.key][src]["series"])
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
    numbers["glofas_v5_thresholds"] = "blocked: " + mf.EWDS_STATUS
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
    fr21 = {
        "status": "not defined: FR-21 takes GloFAS v5.0 return levels, which are blocked "
        "(EWDS account); the v4.0 levels below are shown, not adopted",
        "v4_provisional": {},
    }
    for p in ("combomune", "elefantes"):
        g = levels[p]["glofas_v4"]["full"]["gev"]
        stopped = any(x["point"] == p and x["stop"] for x in fb)
        fr21["v4_provisional"][p] = {
            "stopped_by_fallback": stopped,
            "years": levels[p]["glofas_v4"]["full"]["years"],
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
    numbers["glofas_v5"] = mf.EWDS_STATUS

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
            s26 = ex.get("series_2026") if src == "glofas_v4" else ex["series"]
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
                worst <= fl.FALLBACK_DAYS,
                value=worst,
                threshold=fl.FALLBACK_DAYS,
                unit="days outside the window, largest",
                note=f"{len(limpopo)} peaks; outside the window: "
                + ("; ".join(late) if late else "none"),
                figures=("m7_hydrographs_2000.png", "m7_hydrographs_2013.png"),
            )
        )
    stops = [x for x in fb if x["stop"]]
    judged = [x for x in fb if x["ratio"] is not None or x["days_outside"] is not None]
    checks.append(
        Check(
            "glofas_v4_fallback",
            "GloFAS v4.0 meets every reported event peak checked at source within 5 days and a "
            "factor of 2 (plan M7 fallback); a miss stops that part and goes to the owner",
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
            + f"; {len(judged)} comparisons judged",
        )
    )
    checks.append(
        Check(
            "glofas_v5_extracted",
            "GloFAS v5.0 daily flow extracted at the points for 2000, 2013 and, where it covers "
            "it, January 2026 (FR-13, plan steps 1 and 2; Q13 side by side with v4.0)",
            None,
            threshold="blocked",
            note=mf.EWDS_STATUS,
        )
    )
    n_rl = sum(1 for src in SOURCES if "levels" in levels["combomune"][src]["full"]["gev"])
    checks.append(
        Check(
            "envelope_table",
            "return levels with 90% intervals at Combomune from each source that could be "
            "reached (FR-14); GloFAS v5.0 blocked",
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
        "GloFAS v4.0 is read from Open-Meteo's copy, not from the Early Warning Data Store: "
        "values may differ from the publisher's files by Open-Meteo's processing (its API data "
        "are CC BY 4.0, crediting GloFAS). The GloFAS licence named on EWDS (CEMS-FLOODS) could "
        "not be read: the PDF address Open-Meteo links returns an error page (17 Dec 2026).",
        "January 2026 GloFAS v4.0 values are Open-Meteo's forecast_v4 series (day-one "
        "operational forecasts), not the reanalysis; consolidated_v4 ends on 31 May 2025.",
        "GRRR ends on 23 Dec 2023: no 2026 values. GEOGLOWS v2 runs no reservoirs: the "
        "Elefantes flow below Massingir is unregulated in it. Whether GloFAS v4.0 and GRRR "
        "model Massingir is not stated in what was read (research prompt R1).",
        "Every reported value in the peak table is context or a plausibility check, never a "
        "parameter; leads and ranges are labelled as such.",
        "2026 hydrographs, release cases and their figure lie under holdout_2026; this record "
        "and report name 2026 numbers and are hold-out files (FR-16).",
        "Model and agents: built by Opus 5.5 (subagent) on 17 Dec 2026; no subagents.",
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
        "> **GloFAS version.** GloFAS v5.0 could not be extracted (no Early Warning Data Store "
        "account). Every GloFAS number below is **v4.0, read through the Open-Meteo Flood API**; "
        "for 2026 it is v4.0's day-one operational forecast. Q13 stays open.",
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
            if src == "glofas_v4":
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
        f"- GloFAS v5.0: {n['glofas_v5']}.",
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
        "| Event | Point | GloFAS v4.0 peak | Day | Reported (checked) | Ratio | Days outside | "
        "Stop |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for x in n["fallback"]:
        L.append(
            f"| {x['event']} | {x['point']} | {_fmt(x['glofas_peak_m3s'])} | "
            f"{x['glofas_peak_day']} | {_fmt(x['reported_m3s'])} | {_fmt(x['ratio'])} | "
            f"{_fmt(x['days_outside'])} {x['timing_note']} | {_fmt(x['stop'])} |"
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
        f"GloFAS v5.0 published trend-adjusted thresholds: {n['glofas_v5_thresholds']}.",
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
        "| Branch | Stopped by fallback | Years | 10 | 20 | 50 | 100 |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for p, v in fr["v4_provisional"].items():
        if not v["levels"]:
            L.append(f"| {p} | {_fmt(v['stopped_by_fallback'])} | {v['years']} | – | – | – | – |")
            continue
        cells = [
            f"{v['levels'][str(t)]['flow_m3s']:,.0f}"
            f"{'*' if v['levels'][str(t)]['extrapolated'] else ''} "
            f"[{v['levels'][str(t)]['low_m3s']:,.0f}–{v['levels'][str(t)]['high_m3s']:,.0f}]"
            for t in FR21_PERIODS
        ]
        L.append(
            f"| {p} | {_fmt(v['stopped_by_fallback'])} | {v['years']} | " + " | ".join(cells) + " |"
        )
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
