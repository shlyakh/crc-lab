"""GloFAS v5.0 historical daily river discharge from the CEMS Early Warning Data Store (stage M7).

    uv run python -m flood_lab.mozambique.ewds_fetch --test     # the one test request
    uv run python -m flood_lab.mozambique.ewds_fetch --all      # the rest, one at a time

Dataset ``cems-glofas-historical``, read only through the official ``cdsapi`` client with the
owner's key in ``~/.cdsapirc`` (never read, printed or logged here). The owner's rules
(18 Dec 2026), after ECMWF's service-protection notice of 22 Oct 2026 (forum thread 15481):

- every request is built from values listed in the dataset's own metadata (process description
  and constraints file, read 18 Dec 2026): system_version ``version_5_0``, hydrological_model
  ``lisflood``, product_type ``consolidated``, variable
  ``average_river_discharge_in_the_last_24_hours``, timespan ``time_mean``, GRIB, ``area``;
- the costing endpoint gives a limit of 500 fields per request and one field per day, whatever
  the area; so one request holds two years of October to April (425 fields), and 24 requests
  cover 1980 to April 2026 (the flood season of every water year; May to September is not
  fetched);
- requests run strictly one after another, with at least ``PAUSE_S`` seconds between them;
  status is read every ``POLL_S`` seconds; nothing is retried (``retry_max=1``), nothing is
  cancelled or deleted before its download (``delete=False``); any error stops the run;
- every request is logged to ``$FLOOD_CACHE/mozambique/m7/ewds_requests.log`` (JSON lines) and
  every file is kept; a file held is never requested again;
- at most ``CAP`` requests in total (the log is counted).
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from flood_lab import cache, net
from flood_lab.mozambique import holdout as ho

DATASET = "cems-glofas-historical"
#: north, west, south, east: Combomune, Massingir and Chókwè with the 7 x 7 search block
AREA = [-23.3, 31.95, -24.75, 33.25]
SEASON_MONTHS = ["01", "02", "03", "04", "10", "11", "12"]
DAYS = [f"{d:02d}" for d in range(1, 32)]
PAUSE_S = 90
POLL_S = 180
CAP = 60
#: the last calendar year of the request plan; its files are hold-out files
LAST_YEAR = "2026"
TEST = (LAST_YEAR,)
#: v5.0 consolidated runs from 1980-01-01 to 2026-09-30 (constraints file, 18 Dec 2026)
#: 2012-2013 as two one-year requests: the two-year request failed in MARS on 19 Dec 2026 (job
#: ec3324e9, "MarsRuntimeError"); the owner chose to resend it split (19 Dec 2026)
PAIRS = tuple(
    p
    for y in range(1980, 2025, 2)
    for p in (((str(y),), (str(y + 1),)) if y == 2012 else ((str(y), str(y + 1)),))
)


def folder() -> Path:
    return cache.root() / "mozambique" / "m7" / "glofas_v5"


def held_out_folder() -> Path:
    """Files that hold days of calendar year 2026 lie under the M7 hold-out root (FR-16)."""
    return cache.root() / "mozambique" / "m7" / ho.HOLDOUT_DIR / "glofas_ewds"


def log_path() -> Path:
    return cache.root() / "mozambique" / "m7" / "ewds_requests.log"


def request(years: tuple[str, ...]) -> dict[str, Any]:
    months = ["01", "02", "03", "04"] if years == TEST else SEASON_MONTHS
    return {
        "system_version": ["version_5_0"],
        "hydrological_model": ["lisflood"],
        "product_type": ["consolidated"],
        "variable": ["average_river_discharge_in_the_last_24_hours"],
        "timespan": ["time_mean"],
        "year": list(years),
        "month": months,
        "day": DAYS,
        "data_format": "grib",
        "download_format": "unarchived",
        "area": AREA,
    }


def target(years: tuple[str, ...], version: str = "version_5_0") -> Path:
    tag = "v5" if version == "version_5_0" else "v4"
    base = held_out_folder() if LAST_YEAR in years else folder()
    return base / f"glofas_{tag}_consolidated_{'_'.join(years)}.grib"


def files(version: str = "version_5_0", held_out: bool = False) -> list[Path]:
    """Held GRIB files of a version; those under the hold-out root only with ``held_out``."""
    tag = "v5" if version == "version_5_0" else "v4"
    roots = [folder(), held_out_folder()] if held_out else [folder()]
    return sorted(f for r in roots for f in r.glob(f"glofas_{tag}_consolidated_*.grib"))


#: the one GloFAS v4.0 historical request: October 2025 to April 2026 (Q13 side by side; the
#: Open-Meteo copy of v4.0 has only forecasts for 2026). v4.0 consolidated runs to 2026-09-30.
V4_2026 = ("2025", "2026")


def request_v4_2026() -> dict[str, Any]:
    body = request(V4_2026)
    body["system_version"] = ["version_4_0"]
    return body


def plan() -> list[tuple[str, ...]]:
    return [TEST, *PAIRS]


def _log(entry: dict[str, Any]) -> None:
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True, default=str) + "\n")


def logged_submissions() -> int:
    if not log_path().exists():
        return 0
    lines = log_path().read_text(encoding="utf-8").splitlines()
    return sum(1 for line in lines if json.loads(line).get("event") == "submitted")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def fetch_one(years: tuple[str, ...], version: str = "version_5_0") -> Path:
    """Submit one request, wait for it, download it. Raises on anything unexpected."""
    import cdsapi

    out = target(years, version)
    if net.held(out):
        return out
    if logged_submissions() >= CAP:
        raise RuntimeError(f"cap of {CAP} requests reached; stop and report")
    body = request(years) if version == "version_5_0" else request_v4_2026()
    client = cdsapi.Client(
        retry_max=1, sleep_max=POLL_S, wait_until_complete=False, delete=False, quiet=True
    )
    t0 = time.time()
    try:
        remote = client.retrieve(DATASET, body)
    except Exception as error:
        _log(
            {
                "event": "submit_error",
                "at": _now(),
                "years": years,
                "request": body,
                "error": f"{type(error).__name__}: {error}",
            }
        )
        raise
    job = remote.request_id
    _log({"event": "submitted", "at": _now(), "years": years, "request": body, "job": job})
    while True:
        try:
            status = remote.status
        except Exception as error:
            _log(
                {
                    "event": "status_error",
                    "at": _now(),
                    "job": job,
                    "error": f"{type(error).__name__}: {error}",
                }
            )
            raise
        if status == "successful":
            break
        if status not in ("accepted", "running"):
            _log(
                {
                    "event": "job_failed",
                    "at": _now(),
                    "job": job,
                    "status": status,
                    "reply": json.dumps(remote.json)[:2000],
                }
            )
            raise RuntimeError(f"job {job} ended {status!r}")
        time.sleep(POLL_S)
    created, started, finished = remote.created_at, remote.started_at, remote.finished_at
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    try:
        remote.download(str(part))
    except Exception as error:
        _log(
            {
                "event": "download_error",
                "at": _now(),
                "job": job,
                "error": f"{type(error).__name__}: {error}",
            }
        )
        raise
    part.replace(out)
    net.write_json(
        net.sidecar(out),
        {
            "url": f"ewds:{DATASET}:{job}",
            "request": body,
            "sha256": net.sha256(out),
            "bytes": out.stat().st_size,
            "retrieved_at": _now(),
            "last_modified": "",
            "etag": "",
        },
    )
    _log(
        {
            "event": "downloaded",
            "at": _now(),
            "job": job,
            "years": years,
            "created_at": created,
            "started_at": started,
            "finished_at": finished,
            "queue_s": (started - created).total_seconds() if started and created else None,
            "run_s": (finished - started).total_seconds() if finished and started else None,
            "wall_s": round(time.time() - t0, 1),
            "bytes": out.stat().st_size,
            "path": str(out),
        }
    )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--test", action="store_true")
    which.add_argument("--all", action="store_true")
    which.add_argument("--v4-2026", action="store_true")
    args = parser.parse_args(argv)
    if args.v4_2026:
        todo = [(V4_2026, "version_4_0")]
    else:
        todo = [(y, "version_5_0") for y in ([TEST] if args.test else plan())]
    first = True
    for years, version in todo:
        if net.held(target(years, version)):
            continue
        if not first:
            time.sleep(PAUSE_S)
        first = False
        path = fetch_one(years, version)  # any error propagates: the run stops
        print(f"{_now()} {years} -> {path.name} ({path.stat().st_size} bytes)", flush=True)
    print(f"{_now()} done; {logged_submissions()} submissions in the log", flush=True)
    return 0


def read_cube(
    version: str = "version_5_0", held_out: bool = False
) -> tuple[list[Any], Any, Any, Any]:
    """Every held GRIB of a version as (days, latitudes, longitudes, flows[day, lat, lon]).

    Files under the hold-out root are read only with ``held_out`` (``files``).

    The day is GRIB ``time``, the start of the 24 hours the flow is averaged over (``valid_time``
    is a day later). Needs cfgrib and eccodes (the ``radar`` extra)."""
    import numpy as np
    import xarray as xr

    held = files(version, held_out)
    if not held:
        raise FileNotFoundError(f"no GloFAS {version} GRIB under {folder()}")
    by_day: dict[Any, Any] = {}
    lats = lons = None
    for f in held:
        ds = xr.open_dataset(f, engine="cfgrib", backend_kwargs={"indexpath": ""})
        a = ds["avg_dis"]
        if a.attrs.get("units") != "m**3 s**-1":
            raise ValueError(f"{f.name}: units {a.attrs.get('units')!r}")
        la, lo = a.latitude.values, a.longitude.values
        if lats is None:
            lats, lons = la, lo
        elif not (np.allclose(la, lats) and np.allclose(lo, lons)):
            raise ValueError(f"{f.name}: grid differs from the first file")
        values = a.values
        for i, t in enumerate(a.time.values):
            by_day[np.datetime64(t, "D").astype(object)] = values[i]
        ds.close()
    days = sorted(by_day)
    return days, lats, lons, np.stack([by_day[d] for d in days])


if __name__ == "__main__":
    raise SystemExit(main())
