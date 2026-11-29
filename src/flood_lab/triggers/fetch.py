"""F8 downloads for the day-by-source table (FT5, FT6), over the network, cached and resumable.

    uv run python -m flood_lab.triggers.fetch

* **311** flooding-related requests (``nyc_311.FLOOD_TYPES``) in F5's query box, one fetch per
  year 2016-2025 under ``nyc-311/f8_<year>/`` (raw pages and ``query.json`` with every address,
  the time fetched, bytes and sha256). 2016-2019 come from ``76ig-c548`` ("311 Service Requests
  from 2010 to 2019"), 2020 on from ``erm2-nwe9`` (facts ``nyc-311``, ``identifier``).
* **NOAA Storm Events** bulk files (details and locations) for 2016-2025, the newest creation
  stamp the listing offers, under ``noaa-storm-events/``; each download is appended to
  ``fetch_log.txt`` and to ``f8_files.json`` (address, bytes, sha256, fetched at).

A year or file already cached is not fetched again. One request at a time, with a pause between.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from flood_lab import cache
from flood_lab.sources import nyc_311

YEARS = range(2016, 2026)
#: F5's 311 query box (``nyc-311/around_*/query.json``), degrees west, south, east, north
BOX = (-73.9892, 40.6855, -73.9392, 40.724)
STORM_EVENTS_LIST = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
PAUSE_S = 2.0
UA = "flood-lab/0.1"


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _curl(url: str, out: Path | None = None) -> bytes:
    cmd = ["curl", "-sS", "--fail", "--max-time", "600", "-A", UA, url]
    done = subprocess.run(cmd, capture_output=True, check=False)  # noqa: S603
    if done.returncode != 0:
        raise OSError(f"curl {done.returncode} for {url}: {done.stderr.decode(errors='replace')}")
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.name + ".part")
        part.write_bytes(done.stdout)
        part.replace(out)
    return done.stdout


def fetch_311(root: Path) -> list[dict]:
    done = []
    for year in YEARS:
        name = f"f8_{year}"
        if (root / nyc_311.FOLDER / name / "query.json").exists():
            continue
        dataset = "76ig-c548" if year < 2020 else nyc_311.DATASET
        q = nyc_311.fetch_flood(root, name, (f"{year}-01-01", f"{year}-12-31"), BOX, dataset)
        done.append({"name": name, "rows": sum(p["rows"] for p in q["pages"])})
        print(f"311 {year}: {done[-1]['rows']} rows ({dataset})", flush=True)
        time.sleep(PAUSE_S)
    return done


def storm_events_files(listing: str) -> dict[tuple[str, int], str]:
    """The newest file name per (kind, year) of the bulk listing."""
    names = set(
        re.findall(r"StormEvents_(?:details|locations)-ftp_v1\.0_d\d{4}_c\d{8}\.csv\.gz", listing)
    )
    best: dict[tuple[str, int], str] = {}
    for n in sorted(names):
        m = re.match(r"StormEvents_(details|locations)-ftp_v1\.0_d(\d{4})_c(\d{8})", n)
        assert m
        key = (m.group(1), int(m.group(2)))
        if key not in best or n > best[key]:
            best[key] = n
    return best


def fetch_storm_events(root: Path) -> list[dict]:
    folder = root / "noaa-storm-events"
    listing = _curl(STORM_EVENTS_LIST).decode()
    best = storm_events_files(listing)
    log_path = folder / "f8_files.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else []
    have = {e["file"] for e in log}
    done = []
    for kind in ("details", "locations"):
        for year in YEARS:
            name = best.get((kind, year))
            if name is None:
                raise FileNotFoundError(f"no Storm Events {kind} file for {year} in the listing")
            path = folder / name
            if name in have and path.exists():
                continue
            if not path.exists():
                time.sleep(PAUSE_S)
                data = _curl(STORM_EVENTS_LIST + name, path)
                with (folder / "fetch_log.txt").open("a") as f:
                    f.write(f"{name.removesuffix('.csv.gz')} {_now()}\n")
            else:
                data = path.read_bytes()
            entry = {
                "file": name,
                "url": STORM_EVENTS_LIST + name,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "fetched_at": _now(),
            }
            log.append(entry)
            done.append(entry)
            print(f"storm events {name}: {len(data):,} bytes", flush=True)
    part = log_path.with_name(log_path.name + ".part")
    part.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    part.replace(log_path)
    return done


def main() -> int:
    root = cache.root()
    fetch_storm_events(root)
    fetch_311(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
