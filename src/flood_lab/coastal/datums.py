"""Datum harness (coastal requirement FR-1).

Converts water levels between tidal datums (MLLW, MHHW, MHW, MSL, station datum STND) and NAVD88,
in feet or metres, at The Battery (NOAA station 8518750) and Kings Point (8516945). The offsets are
read from NOAA CO-OPS's published datums, committed under ``coastal/data/``; no offset is typed in
this module. The only constant here is the exact international foot (0.3048 m).

Tidal datums are those of the National Tidal Datum Epoch 1983-2001 that NOAA publishes for each
station. They hold at the station only.
"""

from __future__ import annotations

import json
import tomllib
from functools import cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parent / "data"
#: exact by definition (international foot, 1959)
M_PER_FT = 0.3048
STATIONS = ("8518750", "8516945")
STATION_NAMES = {"8518750": "The Battery, NY", "8516945": "Kings Point, NY"}
DATUMS = ("MLLW", "MHHW", "MHW", "MSL", "STND", "NAVD88")
UNITS = ("ft", "m")


def datums_path(station: str) -> Path:
    if station not in STATIONS:
        raise ValueError(f"unknown station {station!r}; known: {', '.join(STATIONS)}")
    return DATA / f"datums_{station}.json"


@cache
def _document(station: str) -> dict[str, Any]:
    document = json.loads(datums_path(station).read_text())
    if document.get("units") != "feet":
        raise ValueError(f"datums file for {station} is not in feet: {document.get('units')!r}")
    return document


def epoch(station: str) -> str:
    return _document(station)["epoch"]


def offsets_ft(station: str = "8518750") -> dict[str, float]:
    """Height of each datum above NAVD88, in feet, from NOAA's published datums."""
    values = {d["name"]: float(d["value"]) for d in _document(station)["datums"]}
    navd = values["NAVD88"]
    return {name: values[name] - navd for name in DATUMS}


def _check_unit(unit: str) -> None:
    if unit not in UNITS:
        raise ValueError(f"unknown unit {unit!r}; known: {', '.join(UNITS)}")


def to_m(value, unit: str):
    """A length in ``unit`` ("ft" or "m") as metres."""
    _check_unit(unit)
    return value * M_PER_FT if unit == "ft" else value


def from_m(value, unit: str):
    """A length in metres as ``unit`` ("ft" or "m")."""
    _check_unit(unit)
    return value / M_PER_FT if unit == "ft" else value


def _offset(datum: str, station: str, unit: str) -> float:
    _check_unit(unit)
    if datum not in DATUMS:
        raise ValueError(f"unknown datum {datum!r}; known: {', '.join(DATUMS)}")
    return from_m(to_m(offsets_ft(station)[datum], "ft"), unit)


def to_navd88(value, datum: str, station: str = "8518750", unit: str = "ft"):
    """A level given above ``datum`` at ``station``, as a level above NAVD88 in the same unit."""
    return value + _offset(datum, station, unit)


def from_navd88(value, datum: str, station: str = "8518750", unit: str = "ft"):
    """A level above NAVD88 at ``station``, as a level above ``datum`` in the same unit."""
    return value - _offset(datum, station, unit)


@cache
def planning_values() -> dict[str, Any]:
    """The planning values of the requirements (tag P), from ``data/planning_values.toml``."""
    return tomllib.loads((DATA / "planning_values.toml").read_text())


def compare_with_requirements(station: str = "8518750") -> list[dict[str, Any]]:
    """NOAA's published datums at The Battery against the constants of requirements section 3.

    Each row gives both values in feet NAVD88 and their difference (NOAA minus requirement). The
    plan stops when any difference exceeds 0.01 ft."""
    req = planning_values()["datums_8518750"]
    noaa = offsets_ft(station)
    rows = [
        ("MLLW", noaa["MLLW"], req["mllw_ft_navd88"]),
        ("MHHW", noaa["MHHW"], req["mhhw_ft_navd88"]),
        ("MSL", noaa["MSL"], req["msl_ft_navd88"]),
    ]
    out = []
    for quantity, got, want in rows:
        diff = got - want
        out.append(
            {
                "quantity": quantity,
                "station": station,
                "noaa_ft": round(got, 6),
                "requirement_ft": want,
                "difference_ft": round(diff, 6),
                "within_0_01_ft": abs(diff) <= 0.01 + 1e-9,
            }
        )
    return out
