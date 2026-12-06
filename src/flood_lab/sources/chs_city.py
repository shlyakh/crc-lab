"""USACE Coastal Hazards System (NACCS) still-water curves at every save point in the city box.

Transformation statement:

1. The save points are the rows of NACCS's conversion key
   (``NACCS_SavePts_18977_ConversionKey_MSL_to_NAVD_meters.csv``, already in the cache for stage
   C1) whose position lies inside ``fema_zones.CITY_BBOX``. For each, the file of base conditions
   with 96 random tides, combined storms, water level by annual exceedance probability
   (``URL``, the file the coastal stage C1 read for save point 13850) is asked once and kept as
   returned under ``FOLDER``; ``query.json`` records each address, the time, the HTTP status, the
   size and sha256. A save point without such a file is recorded as missing, not filled.
2. ``normalise`` writes the CSV that ``coastal.hazard.load_chs`` reads, from one file, without
   changing a value: one row per AEP of the file's attribute "AEP values corresponding to rows 0
   to 12", ``return_period_y`` = 1 / AEP, the expected value and the 95%, 84% and 98% limits, unit
   and datum from the file's attributes. It reproduces the committed C1 copies
   (``coastal/data/chs_swl_*.csv``) from their HDF5 files.
"""

from __future__ import annotations

import csv
import io
import json
import subprocess
from pathlib import Path
from typing import Any

from .fema_zones import CITY_BBOX
from .nyc_pluto import _now, _write

KEY = "coastal/chs/NACCS_SavePts_18977_ConversionKey_MSL_to_NAVD_meters.csv"
FOLDER = "coastal/chs/city"
URL = (
    "https://chs.erdc.dren.mil/Data/USACE_NACCS_V1/Virginia_to_Maine/BaseConditions+96RandomTides/"
    "StatisticsResults/ST_Combined/AEP/WL/CHS-NA_CC_SimB_Post96RT_SP{sp:05d}_WL_AEP.h5"
)
COLUMNS = {
    "swl_mean": "Expected Value AEP",
    "swl_cl95": "Confidence Limit 95 for AEP",
    "swl_cl84": "Confidence Limit 84 for AEP",
    "swl_cl98": "Confidence Limit 98 for AEP",
}


def save_points(root: Path) -> dict[str, dict[str, float]]:
    """Statement step 1: save point id -> lat, lon, msl_to_navd88_m, inside the city box."""
    west, south, east, north = CITY_BBOX
    out = {}
    with (Path(root) / KEY).open(newline="") as handle:
        rows = csv.DictReader(handle)
        for r in rows:
            try:
                sp, lat, lon = (
                    int(r["SavePointID"]),
                    float(r["SP_Latitude"]),
                    float(r["SP_Longitude"]),
                )
                key = float(r["MSL_to_NAVD88"])
            except (TypeError, ValueError):
                continue  # the units row
            if south <= lat <= north and west <= lon <= east:
                out[str(sp)] = {"lat": lat, "lon": lon, "msl_to_navd88_m": key}
    return out


def _curl(url: str) -> tuple[int, bytes]:
    done = subprocess.run(  # noqa: S603
        [
            "curl",
            "-sS",
            "-L",
            "--max-time",
            "120",
            "--retry",
            "3",
            "--retry-all-errors",  # noqa: S607
            "-A",
            "flood-lab/0.1",
            "-w",
            "\n%{http_code}",
            url,
        ],
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise OSError(f"curl {done.returncode}: {done.stderr.decode(errors='replace')}")
    body, _, code = done.stdout.rpartition(b"\n")
    return int(code), body


def fetch(root: Path, wanted: list[str] | None = None) -> dict[str, Any]:
    """Statement step 1, over the network; files already in the cache are not asked again."""
    out = Path(root) / FOLDER
    points = save_points(root)
    ids = sorted(points, key=int) if wanted is None else sorted(set(wanted), key=int)
    record_path = out / "query.json"
    record = json.loads(record_path.read_text()) if record_path.exists() else {"files": {}}
    for sp in ids:
        if sp in record["files"] and record["files"][sp]["status"] in (200, 404):
            continue
        url = URL.format(sp=int(sp))
        code, body = _curl(url)
        entry: dict[str, Any] = {"url": url, "status": code, "fetched_at": _now()}
        if code == 200 and body[:8] == b"\x89HDF\r\n\x1a\n":
            name = f"SP{int(sp):05d}_WL_AEP.h5"
            entry.update(file=name, bytes=len(body), sha256=_write(out / name, body))
        elif code == 200:
            entry["status"] = "not hdf5"
        record["files"][sp] = entry
        if len(record["files"]) % 50 == 0:
            _write(record_path, json.dumps(record, indent=1).encode())
    record["save_points_in_box"] = len(points)
    _write(record_path, json.dumps(record, indent=1).encode())
    return record


def normalise(h5_path: Path) -> str:
    """Statement step 2: the CSV text ``load_chs`` reads, from one HDF5 file."""
    import h5py

    with h5py.File(h5_path, "r") as f:
        names = list(f.keys())
        if len(names) != 1:
            raise ValueError(f"{h5_path.name}: expected one group, found {names}")
        group = f[names[0]]
        first = group[COLUMNS["swl_mean"]]
        aeps = first.attrs["AEP values corresponding to rows 0 to 12"].decode().split(", ")
        values = {k: list(group[name][()]) for k, name in COLUMNS.items()}
        units = {group[name].attrs["Units"].decode() for name in COLUMNS.values()}
        datum = f.attrs["Vertical Datum"].decode()
    if len(units) != 1:
        raise ValueError(f"{h5_path.name}: more than one unit: {units}")
    unit = units.pop()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["return_period_y", "aep", *COLUMNS, "unit", "datum"])
    for i, aep in enumerate(aeps):
        t = 1 / float(aep)
        writer.writerow([f"{t:g}", aep, *(repr(float(values[k][i])) for k in COLUMNS), unit, datum])
    return buffer.getvalue()
