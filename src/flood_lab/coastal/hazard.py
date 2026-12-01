"""Coastal hazard curves and the low / central / high band (coastal requirement FR-2, plan C1).

A hazard curve gives the still-water level (storm tide, astronomical tide included) against return
period. Levels are metres NAVD88. Return period T and annual exceedance probability are taken as
AEP = 1 / T, the convention of the NOAA and CHS tables read here.

Interpolation is linear in level against log(return period) between the published points. There is
no extrapolation: outside a curve's own points ``level`` returns NaN, and ``return_period`` /
``exceedance`` return NaN for a level below the lowest or above the highest point. NaN is the flag
"beyond the curve"; ``covers_return_period`` and ``covers_level`` say the same as booleans. Nothing
is clamped.

Each curve keeps its levels as published (``level_m``, at the curve's own sea level, taken as
1992 for CHS, FEMA and NOAA; a planning assumption, tag P) and carries one sea-level shift
(``sea_level_shift_m``) that is added when the curve is read. ``shifted`` replaces the shift, so
it is applied exactly once.

Sources:

- CHS: USACE Coastal Hazards System, NACCS ("Base Conditions, 96 Random Tides": storm tide, no sea
  level change), expected value ("mean") and 95% confidence limit, from the normalised export
  ``data/chs_swl_<save point>.csv`` (columns return_period_y, aep, swl_mean, swl_cl95, ..., unit,
  datum; values as published, m MSL). MSL is taken to NAVD88 with CHS's own key per save point
  (``data/chs_savepoints.csv``, column msl_to_navd88_m), as NAVD88 = MSL + key: a working
  assumption on the key's sign, tag P. NOAA's Battery offsets are not used for CHS. The files do
  not state a sea-level epoch; reading them as 1992 is a planning assumption (tag P).
- Save point: 13850 is the default, 106 m from the site (40.705 N, -73.975 W, depth 8.4 m); the
  requirements named 13898, which lies 3.7 km north, and 11781, in the Upper Bay near the
  Narrows, 11 km away. Both stay as comparison curves with 3567 and 4197.
- FEMA preliminary transects K-48 / K-49, FEMA 2007 effective and Orton et al. 2016: planning values
  of requirements section 12.1 (``data/planning_values.toml``, tag P, not yet re-read from the
  FEMA study).
- NOAA: CO-OPS extreme water levels at The Battery (``data/ewl_levels_8518750.json``, tag S).
"""

from __future__ import annotations

import csv
import dataclasses
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab.coastal import datums

DATA = Path(__file__).resolve().parent / "data"
#: where the normalised CHS export is committed (a separate name so tests can point it elsewhere)
CHS_DIR = DATA
#: the save point of the band: the nearest suitable one to the site (the one place to switch it)
DEFAULT_SAVE_POINT = "13850"
#: every save point read: the default first, then the comparison curves
SAVE_POINTS = ("13850", "13898", "11781", "3567", "4197")
#: save points with planning values in requirements section 12.1
PLANNING_SAVE_POINTS = ("13898", "11781")
SAVE_POINT_NAMES = {
    "13850": "East River at the site",
    "13898": "East River, 3.7 km north",
    "11781": "Upper Bay near the Narrows",
    "3567": "East River at the site",
    "4197": "East River at the site",
}
CONFS = {"mean": "swl_mean", "cl95": "swl_cl95"}
FALLBACK = "fallback: CHS not available"
PLANNING_SOURCE = (
    "docs/flood/coastal_requirements.md section 12.1 (planning value, not yet re-read from the "
    "primary source)"
)
_UNITS = {"m": "m", "meter": "m", "meters": "m", "metre": "m", "metres": "m"}
_UNITS |= {"ft": "ft", "feet": "ft", "foot": "ft"}
_DATUMS = {"navd88": "NAVD88", "navd 88": "NAVD88", "navd": "NAVD88", "navd-88": "NAVD88"}
_DATUMS |= {"msl": "MSL", "lmsl": "MSL", "mllw": "MLLW", "mhhw": "MHHW", "mhw": "MHW"}


def _as_float_array(values) -> np.ndarray:
    return np.array(values, dtype=float, copy=True)


@dataclass(frozen=True, eq=False)
class HazardCurve:
    """Still-water level against return period, from published points; no extrapolation."""

    name: str
    source: str
    vintage: str
    return_period_y: np.ndarray
    level_m: np.ndarray
    sea_level_shift_m: float = 0.0
    tag: str = "S"
    note: str = ""

    def __post_init__(self) -> None:
        t = _as_float_array(self.return_period_y)
        z = _as_float_array(self.level_m)
        if t.ndim != 1 or t.shape != z.shape or t.size < 2:
            raise ValueError(f"{self.name}: need two or more (return period, level) pairs")
        if not np.all(np.isfinite(t)) or not np.all(np.isfinite(z)) or np.any(t <= 0):
            raise ValueError(f"{self.name}: return periods must be positive and levels finite")
        if not np.all(np.diff(t) > 0):
            raise ValueError(f"{self.name}: return periods must be strictly increasing")
        if not np.all(np.diff(z) > 0):
            raise ValueError(f"{self.name}: levels must be strictly increasing with return period")
        t.setflags(write=False)
        z.setflags(write=False)
        object.__setattr__(self, "return_period_y", t)
        object.__setattr__(self, "level_m", z)
        object.__setattr__(self, "sea_level_shift_m", float(self.sea_level_shift_m))

    # --- reading ------------------------------------------------------------------------------

    @property
    def levels_shifted_m(self) -> np.ndarray:
        return self.level_m + self.sea_level_shift_m

    def covers_return_period(self, t) -> bool | np.ndarray:
        t = np.asarray(t, dtype=float)
        out = (t >= self.return_period_y[0]) & (t <= self.return_period_y[-1])
        return bool(out) if out.ndim == 0 else out

    def covers_level(self, level) -> bool | np.ndarray:
        z = np.asarray(level, dtype=float) - self.sea_level_shift_m
        out = (z >= self.level_m[0]) & (z <= self.level_m[-1])
        return bool(out) if out.ndim == 0 else out

    def _own_level(self, t) -> np.ndarray:
        t = np.asarray(t, dtype=float)
        inside = (t >= self.return_period_y[0]) & (t <= self.return_period_y[-1])
        safe = np.where(inside, t, self.return_period_y[0])
        z = np.interp(np.log(safe), np.log(self.return_period_y), self.level_m)
        return np.where(inside, z, np.nan)

    def level(self, t):
        """Level in m NAVD88 (shift included) at return period ``t``; NaN beyond the curve."""
        out = self._own_level(t) + self.sea_level_shift_m
        return float(out) if out.ndim == 0 else out

    def return_period(self, level):
        """Return period in years of ``level`` (m NAVD88, shift included); NaN beyond the curve."""
        z = np.asarray(level, dtype=float) - self.sea_level_shift_m
        inside = (z >= self.level_m[0]) & (z <= self.level_m[-1])
        safe = np.where(inside, z, self.level_m[0])
        log_t = np.interp(safe, self.level_m, np.log(self.return_period_y))
        out = np.where(inside, np.exp(log_t), np.nan)
        return float(out) if out.ndim == 0 else out

    def exceedance(self, level):
        """Annual exceedance probability (1 / T) of ``level``; NaN beyond the curve."""
        out = 1.0 / np.asarray(self.return_period(level), dtype=float)
        return float(out) if out.ndim == 0 else out

    # --- new curves ---------------------------------------------------------------------------

    def shifted(self, shift_m: float) -> HazardCurve:
        """The same curve read with sea-level shift ``shift_m`` (replaces any earlier shift)."""
        return dataclasses.replace(self, sea_level_shift_m=shift_m)

    def renamed(self, name: str) -> HazardCurve:
        return dataclasses.replace(self, name=name)

    def capped(self, cap_y: float) -> HazardCurve:
        """The curve ended at ``cap_y`` years: an interpolated point at the cap if it runs past."""
        if self.return_period_y[-1] <= cap_y:
            return self
        keep = self.return_period_y < cap_y
        if keep.sum() < 1:
            raise ValueError(f"{self.name}: no point below the cap of {cap_y} years")
        t = np.append(self.return_period_y[keep], cap_y)
        z = np.append(self.level_m[keep], float(self._own_level(cap_y)))
        note = f"{self.note} ended at the {cap_y:g}-year cap".strip()
        return dataclasses.replace(self, return_period_y=t, level_m=z, note=note)

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "source": self.source,
            "vintage": self.vintage,
            "tag": self.tag,
            "sea_level_shift_m": self.sea_level_shift_m,
            "return_period_y": [float(x) for x in self.return_period_y],
            "level_m_as_published": [round(float(x), 6) for x in self.level_m],
            "note": self.note,
        }


# --- committed published values ---------------------------------------------------------------


def _sources() -> dict[str, Any]:
    return json.loads((DATA / "sources.json").read_text())["files"]


def cap_years() -> float:
    """Return-period cap of requirements section 6 item 8."""
    return float(datums.planning_values()["return_period"]["cap_y"])


def default_shift_m() -> float:
    """1992 to 2026 mean sea level, requirements section 6 item 2 (planning value)."""
    return float(datums.planning_values()["sea_level"]["shift_1992_to_2026_m"])


def planning_points() -> dict[str, dict[str, Any]]:
    """Every row of the requirements' section 12.1 table, in m NAVD88 (tag P)."""
    out = {}
    for entry in datums.planning_values()["curves"]:
        out[entry["id"]] = {
            "label": entry["label"],
            "vintage": entry.get("vintage", ""),
            "return_period_y": [float(t) for t in entry["return_period_y"]],
            "level_ft_navd88": list(entry["level_ft_navd88"]),
            "level_m": [datums.to_m(z, "ft") for z in entry["level_ft_navd88"]],
            "approximate": bool(entry.get("approximate", False)),
            "tag": "P",
        }
    return out


def planning_curves() -> dict[str, HazardCurve]:
    """The section 12.1 rows with two or more points, as curves (tag P)."""
    return {
        key: HazardCurve(
            name=p["label"],
            source=PLANNING_SOURCE,
            vintage=p["vintage"] or "as quoted in the requirements",
            return_period_y=np.array(p["return_period_y"]),
            level_m=np.array(p["level_m"]),
            tag="P",
        )
        for key, p in planning_points().items()
        if len(p["return_period_y"]) >= 2
    }


def noaa_gauge_curve() -> HazardCurve:
    """NOAA CO-OPS extreme water levels (GEV, high) at The Battery, in m NAVD88 (tag S).

    NOAA publishes feet above MHHW; the datum harness takes them to NAVD88 with NOAA's 1983-2001
    datums. The levels are read as being at the epoch's (1992) sea level; the file does not say."""
    name = "ewl_levels_8518750.json"
    document = json.loads((DATA / name).read_text())
    unit = _UNITS.get(str(document["units"]).lower())
    datum = _DATUMS.get(str(document["datum"]).lower())
    if unit is None or datum is None:
        raise ValueError(f"{name}: unit {document['units']!r} or datum {document['datum']!r}")
    rows = document["GEV_HI"]["exceedanceLevels"]
    t = np.array([r["returnPeriod"] for r in rows], dtype=float)
    z = np.array(
        [datums.to_m(datums.to_navd88(r["level"], datum, "8518750", unit), unit) for r in rows]
    )
    meta = _sources()[name]
    return HazardCurve(
        name="NOAA gauge, The Battery (GEV of annual maxima)",
        source=f"NOAA CO-OPS extreme water levels, station 8518750 ({meta['url']})",
        vintage=f"retrieved {meta['retrieved_utc'][:10]}; 1983-2001 datums",
        return_period_y=t,
        level_m=z,
        tag="S",
    )


def chs_path(save_point: str) -> Path:
    return CHS_DIR / f"chs_swl_{save_point}.csv"


def chs_savepoints() -> dict[str, dict[str, Any]]:
    """CHS save points near the site: lat, lon, depth_m, msl_to_navd88_m, distance_m."""
    path = CHS_DIR / "chs_savepoints.csv"
    if not path.exists():
        raise FileNotFoundError(f"CHS save point table not found: {path.name} (expected at {path})")
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    numbers = ("lat", "lon", "depth_m", "msl_to_navd88_m", "distance_m")
    return {r["save_point"]: {k: float(r[k]) for k in numbers} for r in rows}


def _chs_vintage(save_point: str) -> str:
    meta = _sources().get(chs_path(save_point).name, {})
    when = meta.get("derived_from", {}).get("http_last_modified", "")
    stamp = f"file dated {when[5:16]}" if when else "file date not recorded"
    return f"NACCS, base + 96 random tides, {stamp}; epoch not stated (1992 assumed [P])"


def load_chs(save_point: str, conf: str = "mean") -> HazardCurve:
    """CHS still-water hazard curve at ``save_point`` in m NAVD88, at its own sea level.

    ``conf`` is "mean" (CHS's expected value) or "cl95" (95% confidence limit). Unit and datum are
    read from the file. NAVD88 is used as it is; MSL is converted with CHS's own key for the save
    point (NAVD88 = MSL + msl_to_navd88_m, tag P); any other datum is refused, as is MSL at a save
    point missing from the key. The CHS files state no sea-level epoch (1992 assumed, tag P)."""
    if conf not in CONFS:
        raise ValueError(f"conf must be one of {', '.join(CONFS)}, got {conf!r}")
    path = chs_path(save_point)
    if not path.exists():
        raise FileNotFoundError(
            f"CHS export not found: {path.name} (expected at {path}); copy the normalised CSV "
            "for this save point there"
        )
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    pairs, skipped = [], 0
    units = {r["unit"].strip() for r in rows}
    datum_names = {r["datum"].strip() for r in rows}
    if len(units) != 1 or len(datum_names) != 1:
        raise ValueError(f"{path.name}: more than one unit or datum: {units}, {datum_names}")
    raw_unit, raw_datum = units.pop(), datum_names.pop()
    unit = _UNITS.get(raw_unit.lower())
    datum = _DATUMS.get(raw_datum.lower())
    if unit is None:
        raise ValueError(f"{path.name}: unit {raw_unit!r} cannot be converted")
    if datum is None:
        raise ValueError(f"{path.name}: datum {raw_datum!r} cannot be converted")
    key_m = 0.0
    if datum == "MSL":
        known = chs_savepoints()
        if save_point not in known:
            raise ValueError(
                f"{path.name}: datum MSL ({raw_datum!r}) cannot be converted: save point "
                f"{save_point} is not in chs_savepoints.csv (CHS's MSL-to-NAVD88 key)"
            )
        key_m = known[save_point]["msl_to_navd88_m"]
    elif datum != "NAVD88":
        raise ValueError(
            f"{path.name}: datum {datum} ({raw_datum!r}) cannot be converted at save point "
            f"{save_point}: only NAVD88, or MSL with CHS's key, is accepted for CHS curves"
        )
    for r in rows:
        value = r[CONFS[conf]].strip()
        if value == "" or value.lower() == "nan":
            skipped += 1
            continue
        pairs.append((float(r["return_period_y"]), datums.to_m(float(value), unit) + key_m))
    pairs.sort()
    t, z = (np.array(x) for x in zip(*pairs, strict=True))
    note = f"published as {raw_unit} {raw_datum}"
    if datum == "MSL":
        note += f", NAVD88 = MSL + ({key_m:+.4f} m), CHS key for this save point [P: sign assumed]"
    if skipped:
        note += f"; {skipped} row(s) without a value skipped"
    return HazardCurve(
        name=f"CHS save point {save_point} ({SAVE_POINT_NAMES.get(save_point, '?')}), {conf}",
        source=f"USACE Coastal Hazards System, NACCS, save point {save_point}",
        vintage=_chs_vintage(save_point),
        return_period_y=t,
        level_m=z,
        tag="S",
        note=note,
    )


def low_curve() -> tuple[HazardCurve, dict[str, Any]]:
    """FEMA preliminary K-49 (10 to 500 years) with NOAA's gauge levels at the frequent end.

    NOAA points are kept only below 10 years and below the FEMA 10-year level, so the joined curve
    stays strictly increasing. The second value says which NOAA points were used and dropped."""
    k49 = planning_curves()["fema_prelim_k49"]
    noaa = noaa_gauge_curve()
    t_min, z_min = k49.return_period_y[0], k49.level_m[0]
    keep = (noaa.return_period_y < t_min) & (noaa.level_m < z_min)
    below = noaa.return_period_y < t_min
    used = {
        "return_period_y": [float(x) for x in noaa.return_period_y[keep]],
        "level_m": [float(x) for x in noaa.level_m[keep]],
        "dropped_return_period_y": [float(x) for x in noaa.return_period_y[below & ~keep]],
    }
    curve = HazardCurve(
        name="FEMA preliminary K-49 with NOAA gauge levels below 10 years",
        source=f"{k49.name} [P]; {noaa.source} [S] below 10 years",
        vintage=f"{k49.vintage}; NOAA {noaa.vintage}",
        return_period_y=np.concatenate([noaa.return_period_y[keep], k49.return_period_y]),
        level_m=np.concatenate([noaa.level_m[keep], k49.level_m]),
        tag="P",
        note="FEMA levels include wave setup; NOAA's do not",
    )
    return curve, used


def _extended(fema: HazardCurve) -> HazardCurve:
    """A FEMA transect curve with NOAA's levels below 10 years, as ``low_curve`` builds it."""
    noaa = noaa_gauge_curve()
    keep = (noaa.return_period_y < fema.return_period_y[0]) & (noaa.level_m < fema.level_m[0])
    return HazardCurve(
        name=f"{fema.name} with NOAA gauge levels below 10 years",
        source=f"{fema.name} [P]; {noaa.source} [S] below 10 years",
        vintage=f"{fema.vintage}; NOAA {noaa.vintage}",
        return_period_y=np.concatenate([noaa.return_period_y[keep], fema.return_period_y]),
        level_m=np.concatenate([noaa.level_m[keep], fema.level_m]),
        tag="P",
        note="FEMA levels include wave setup; NOAA's do not",
    )


# --- the band ---------------------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class HazardBand:
    """Low, central and high hazard curves, each at the same sea-level shift."""

    mode: str  # "chs" or "fallback"
    save_point: str
    shift_m: float
    cap_y: float
    low: HazardCurve
    central: HazardCurve
    high: HazardCurve
    note: str
    low_noaa_used: dict[str, Any] = field(default_factory=dict)

    @property
    def curves(self) -> dict[str, HazardCurve]:
        return {"low": self.low, "central": self.central, "high": self.high}

    def table(self, return_periods=(2, 5, 10, 25, 50, 100, 250, 500, 1000)) -> list[dict]:
        """Levels at each return period in m and ft NAVD88; None where beyond a curve."""
        rows = []
        for t in return_periods:
            row: dict[str, Any] = {"return_period_y": t}
            for key, curve in self.curves.items():
                z = curve.level(t) if t <= self.cap_y else math.nan
                row[f"{key}_m"] = None if math.isnan(z) else round(z, 4)
                row[f"{key}_ft"] = None if math.isnan(z) else round(datums.from_m(z, "ft"), 3)
            rows.append(row)
        return rows

    def order_at(self, t: float) -> dict[str, Any]:
        """The three levels at ``t``, ranked from lowest; reported, not required."""
        levels = {k: c.level(t) for k, c in self.curves.items()}
        known = {k: v for k, v in levels.items() if not math.isnan(v)}
        ranking = sorted(known, key=known.get)
        ordered = len(known) == 3 and known["low"] <= known["central"] <= known["high"]
        return {
            "return_period_y": t,
            "levels_m": {k: (None if math.isnan(v) else round(v, 4)) for k, v in levels.items()},
            "ranking": ranking,
            "low_le_central_le_high": bool(ordered),
        }


def hazard_band(save_point: str = DEFAULT_SAVE_POINT, shift_m: float | None = None) -> HazardBand:
    """The band at ``save_point``: CHS mean (central), CHS 95% limit (high), FEMA K-49 with NOAA
    below 10 years (low), each capped at 1000 years and shifted by ``shift_m`` (default: the
    1992-to-2026 shift of requirements section 6 item 2).

    Without the CHS export the plan's fallback is used and every name says so: central and high
    are the FEMA preliminary transects K-49 and K-48 (the one higher at 100 years is high), each
    with NOAA's levels below 10 years; low is the NOAA gauge curve."""
    shift = default_shift_m() if shift_m is None else float(shift_m)
    cap = cap_years()
    low, used = low_curve()
    have = chs_path(save_point).exists()
    if have:
        central = load_chs(save_point, "mean").capped(cap)
        high = load_chs(save_point, "cl95").capped(cap)
        band = HazardBand(
            mode="chs",
            save_point=save_point,
            shift_m=shift,
            cap_y=cap,
            low=low.renamed(f"low: {low.name}").shifted(shift),
            central=central.renamed(f"central: {central.name}").shifted(shift),
            high=high.renamed(f"high: {high.name}").shifted(shift),
            note=(
                f"CHS save point {save_point}: mean is central, 95% limit is high; FEMA levels "
                "include wave setup, CHS levels do not"
            ),
            low_noaa_used=used,
        )
        return band
    curves = planning_curves()
    k48, k49 = curves["fema_prelim_k48"], curves["fema_prelim_k49"]
    top, other = (k48, k49) if k48.level(100) > k49.level(100) else (k49, k48)
    central, high = _extended(other), _extended(top)
    noaa = noaa_gauge_curve().capped(cap)
    note = (
        f"{FALLBACK}: high is {top.name} ({datums.from_m(top.level(100), 'ft'):.1f} ft NAVD88 at "
        f"100 years), the transect higher at 100 years; central is {other.name} "
        f"({datums.from_m(other.level(100), 'ft'):.1f} ft); low is the NOAA gauge curve"
    )
    return HazardBand(
        mode="fallback",
        save_point=save_point,
        shift_m=shift,
        cap_y=cap,
        low=noaa.renamed(f"low ({FALLBACK}): {noaa.name}").shifted(shift),
        central=central.renamed(f"central ({FALLBACK}): {central.name}").shifted(shift),
        high=high.renamed(f"high ({FALLBACK}): {high.name}").shifted(shift),
        note=note,
        low_noaa_used={},
    )


# --- comparisons with the planning values -----------------------------------------------------

FLAG_FT = 0.3


def versus_planning(curve: HazardCurve, planning_id: str, **label: Any) -> list[dict[str, Any]]:
    """A downloaded curve (at its own sea level) against a section 12.1 row, in ft NAVD88.

    The download is authoritative; a difference above 0.3 ft is flagged (FR-2)."""
    plan = planning_points()[planning_id]
    rows = []
    for t, want in zip(plan["return_period_y"], plan["level_ft_navd88"], strict=True):
        z = curve.shifted(0.0).level(t)
        got = None if math.isnan(z) else round(datums.from_m(z, "ft"), 3)
        diff = None if got is None else round(got - want, 3)
        rows.append(
            {
                **label,
                "return_period_y": int(t) if float(t).is_integer() else t,
                "download_ft_navd88": got,
                "planning_ft_navd88": want,
                "difference_ft": diff,
                "flag": None if diff is None else abs(diff) > FLAG_FT,
            }
        )
    return rows


def chs_versus_planning() -> list[dict[str, Any]]:
    """CHS mean at 100, 500 and 1000 years against the planning values, both save points."""
    rows = []
    for sp in PLANNING_SAVE_POINTS:
        rows += versus_planning(load_chs(sp, "mean"), f"chs_{sp}_mean", save_point=sp)
    return rows


def comparison_curves(cap_y: float | None = None) -> dict[str, HazardCurve]:
    """CHS mean at every committed save point, at its own sea level, ended at the cap."""
    cap = cap_years() if cap_y is None else cap_y
    return {sp: load_chs(sp, "mean").capped(cap) for sp in SAVE_POINTS if chs_path(sp).exists()}


def noaa_versus_planning() -> list[dict[str, Any]]:
    """NOAA's published gauge levels against the section 12.1 NOAA row."""
    return versus_planning(noaa_gauge_curve(), "noaa_gauge_8518750", source="NOAA gauge")
