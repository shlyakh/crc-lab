"""GHCNh as crc-sdk 1.x delivers it. The only place that calls ``crc_sdk.GHCNh``.

What is read is the default output of an annual indicator: ``GHCNh(indicator=...)`` selected by
station and observation years, then ``read()``. Nothing is fitted; ``fit(...)`` is not called.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import shutil
import struct
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

INDICATORS = (
    "annual_maximum_daily_maximum_temperature",
    "annual_minimum_daily_minimum_temperature",
)
#: tries per station when the download fails part-way (crc-sdk does not retry; the files
#: already in its cache are kept, so a second try continues where the first stopped)
ATTEMPTS = 4


def _runtime(cache_dir: Path, *, live: bool) -> Any:
    from crc_sdk import Cache, Runtime

    cache_dir.mkdir(parents=True, exist_ok=True)
    return Runtime(cache=Cache.reuse(cache_dir) if live else Cache.offline(cache_dir))


def _recipe(indicator: str, fraction: float | None) -> Any:
    from crc_sdk import Coverage, GHCNh

    member = GHCNh.Indicator(indicator)
    if fraction is None:
        return GHCNh(indicator=member)
    return GHCNh(indicator=member, coverage=Coverage.minimum_fraction(fraction))


#: what the run says crc-sdk read from when it reads the reference's copies
READ_FROM_COPIES = (
    "the reference's copies of NOAA's files (station list and station-year Parquet files), each "
    "checked against the SHA-256 the reference recorded when it downloaded it"
)


def _held(folder: Path, uri: str) -> tuple[Path, Path]:
    """The reference's copy of a NOAA address and its sidecar."""
    name = uri.rsplit("/", 1)[-1]
    if name == "ghcnh-station-list.csv":
        return folder / "doc" / name, folder / "doc" / "ghcnh-station-list.json"
    if "/by-year/" in uri and name.endswith(".parquet"):
        return folder / "parquet" / name, folder / "parquet" / f"{Path(name).stem}.json"
    raise RuntimeError(f"crc-sdk asked for {uri}, which the reference does not hold")


@contextmanager
def held_copies(folder: Path | None) -> Iterator[None]:
    """Within the block crc-sdk downloads nothing: each file it asks NOAA for is the reference's
    copy in ``folder`` (``reference.download_file`` layout: the file and a ``<stem>.json``
    sidecar), checked against the sidecar's SHA-256 first. A station-year NOAA has no file for
    (sidecar ``missing``) answers 404, as NOAA does. An address the reference has no copy of
    stops the read: the run never falls back to the network. None: crc-sdk reads NOAA."""
    if folder is None:
        yield
        return
    from crc_sdk import _source_io

    def from_copy(uri: str, path: Path) -> int:
        copy, sidecar = _held(folder, uri)
        if not sidecar.exists():
            raise RuntimeError(f"no copy of {uri} in {folder}; the reference downloads it first")
        record = json.loads(sidecar.read_text(encoding="utf-8"))
        if record["missing"]:
            return 404
        digest = hashlib.sha256(copy.read_bytes()).hexdigest()
        if digest != record["sha256"]:
            raise RuntimeError(f"{copy} does not match the SHA-256 recorded when it was fetched")
        shutil.copyfile(copy, path)
        return 200

    original = _source_io._download
    _source_io._download = from_copy  # type: ignore[assignment]
    try:
        yield
    finally:
        _source_io._download = original  # type: ignore[assignment]


def defaults() -> dict[str, Any]:
    """The rule values crc-sdk holds, for the record (the reference keeps its own copy).

    The source lists and the licence text are private names in 1.0; a name that is gone is
    recorded as such instead of stopping the run.
    """
    from crc_sdk import Coverage

    found: dict[str, Any] = {"coverage_default": Coverage.complete().fraction}
    try:
        from crc_sdk import _observed_decoders as decoders
        from crc_sdk import _observed_sources as sources
    except ImportError as error:  # pragma: no cover - only if upstream renames the modules
        return found | {"private_names": f"not found: {error}"}
    for key, module, name in (
        ("quality_codes", decoders, "_GHCN_ACCEPTED"),
        ("sources_for_5", decoders, "_GHCN_ISD_SOURCES"),
        ("sources_for_1", decoders, "_GHCN_SOURCES"),
        ("licence", sources, "_NOAA_TERMS"),
        ("attribution", sources, "_NOAA_ATTRIBUTION"),
    ):
        value = getattr(module, name, None)
        found[key] = sorted(value) if isinstance(value, set | frozenset) else value
    return found


def catalogue(
    bounds: Sequence[float], years: tuple[int, int], cache_dir: Path, *, live: bool
) -> list[dict[str, Any]]:
    """Stations crc-sdk's inventory selects for a box (the station list only, no payload)."""
    from crc_sdk import Bounds, Period

    west, south, east, north = bounds
    inventory = (
        _recipe(INDICATORS[0], None)
        .select(
            area=Bounds(west=west, south=south, east=east, north=north),
            time=Period.window(*years),
        )
        .inspect(runtime=_runtime(cache_dir, live=live))
    )
    return [
        {
            "station": station.id,
            "name": station.label,
            "longitude": station.longitude,
            "latitude": station.latitude,
        }
        for station in inventory.stations
    ]


def _position(geometry: bytes) -> tuple[float, float]:
    """Longitude and latitude of a little-endian WKB point."""
    order, kind, lon, lat = struct.unpack("<BIdd", geometry)
    if (order, kind) != (1, 1):
        raise ValueError("support geometry is not a little-endian WKB point")
    return lon, lat


def _row(record: dict[str, Any]) -> dict[str, Any]:
    lon, lat = _position(record["geometry"])
    coverage = record["coverage"] or {}
    failure = record["failure"] or {}
    return {
        "station": record["station_id"],
        "year": int(record["time"]),
        "variable_id": record["variable_id"],
        "support_id": record["support_id"],
        "longitude": lon,
        "latitude": lat,
        "cell_id": int(record["cell_id"]),
        "valid_days": coverage.get("valid"),
        "expected_days": coverage.get("expected"),
        "minimum_fraction": coverage.get("minimum_fraction"),
        "value": record["value"],
        "failure": failure.get("code", ""),
    }


def _metadata(result: Any) -> dict[str, Any]:
    """What the output's metadata states about itself, from its JSON document."""
    document = json.loads(result.metadata.to_json())
    spec = document.get("spec", {})
    return {
        "kind": document.get("kind"),
        "variables": spec.get("variables"),
        "series": spec.get("series"),
        "sampling": document.get("sampling"),
        "provenance": document.get("provenance"),
        "source": {
            key: (document.get("source") or {}).get(key)
            for key in ("provider", "product", "release")
        },
    }


def _resources(result: Any) -> list[dict[str, Any]]:
    source = result.metadata.source
    return [
        {
            "uri": item.uri,
            "sha256": item.sha256,
            "license": item.license,
            "attribution": item.attribution,
            "retrieved_at": "" if item.retrieved_at is None else item.retrieved_at.isoformat(),
        }
        for item in ([] if source is None else source.resources)
    ]


#: the opening of the message crc-sdk 1.2 gives a station-year set aside for a report it cannot
#: use (crc_sdk/_observed_sources.py, named annual reads)
UNUSABLE = "The file holds an unusable report"


def _unavailable_kind(item: Any) -> str:
    """Why crc-sdk gives a station-year no row: no file, a file with no report, or a report
    it cannot use."""
    from crc_sdk import Stage

    if str(item.message).startswith(UNUSABLE):
        return "unusable report"
    return "no file" if item.stage == Stage.ACQUISITION else "no reports"


def annual(
    indicator: str,
    stations: Sequence[str],
    years: tuple[int, int],
    cache_dir: Path,
    *,
    live: bool,
    fraction: float | None = None,
    log: Callable[[str], None] = lambda _: None,
) -> dict[str, Any]:
    """crc-sdk's annual samples for the whole selection, read in one call as a user would.

    ``fraction`` None is the default ``Coverage``; otherwise ``Coverage.minimum_fraction``.
    If the read raises a ``ValueError`` (crc-sdk 1.0 and 1.1 did so for one unusable report
    in any station's file), every station is reported with that error and no row.
    """
    from crc_sdk import Period, UnavailableStationYear

    runtime = _runtime(cache_dir, live=live)
    rows: list[dict[str, Any]] = []
    errors: dict[str, str] = {}
    unavailable: list[tuple[str, int, str]] = []
    unusable: dict[str, str] = {}
    counts: dict[str, int] = {}
    diagnostics: dict[str, int] = {}
    resources: dict[str, dict[str, Any]] = {}
    metadata: dict[str, Any] = {}
    recipe = _recipe(indicator, fraction).select(
        stations=list(stations), time=Period.window(*years)
    )
    result = None
    for attempt in range(ATTEMPTS):
        try:
            result = recipe.read(runtime=runtime)
            break
        except ValueError as error:  # crc-sdk refuses the selection's data
            errors = {station: f"{type(error).__name__}: {error}" for station in stations}
            break
        except OSError as error:  # a reset or a timeout part-way through a download
            if not live or attempt == ATTEMPTS - 1:
                raise
            log(f"crc-sdk: {error}; trying again (files already read are kept)")
            time.sleep(5 * (attempt + 1))
    if result is not None:
        rows = [_row(record) for record in result.table.to_pylist()]
        for field in dataclasses.fields(result.report.counts):
            counts[field.name] = int(getattr(result.report.counts, field.name))
        for item in result.report.diagnostics:
            diagnostics[item.code] = diagnostics.get(item.code, 0) + 1
            if isinstance(item, UnavailableStationYear):
                kind = _unavailable_kind(item)
                unavailable.append((item.station_id, item.year, kind))
                if kind == "unusable report":
                    unusable[f"{item.station_id} {item.year}"] = str(item.message)
        resources = {item["uri"]: item for item in _resources(result)}
        metadata = _metadata(result)
    return {
        "rows": rows,
        "errors": errors,
        "unavailable": sorted(unavailable),
        "unusable": dict(sorted(unusable.items())),
        "counts": counts,
        "diagnostics": dict(sorted(diagnostics.items())),
        "resources": [resources[uri] for uri in sorted(resources)],
        "metadata": metadata,
    }
