"""W1 and W2: the citywide loss engine (``docs/flood/citywide_requirements.md`` WR-2 to WR-4).

Reads the per-building records of the "my building" page (``site/flood/data/mine/``, built by
``flood_lab.page_mine``) and turns classes and storm-tide levels into damage ratios, per storm and
per year. Every damage ratio is CRC's: the Hazus curves of ``curves.json`` become CRC impacts
(``risk.coastal_crc.floor_impacts``, as ``crc_adapter`` builds them) and the rules BD-1 to BD-4 and
BD-6 (``docs/flood/loss-rules.md``) are applied around them exactly as ``site/flood/mine/calc.js``
applies them; a parity test holds the two together (WR-6). Per-year figures go through CRC
distributions (``risk.rain_frequency``, ``risk.coastal_crc.ground_expectation``). This package
never imports crc itself (rule FG1).

Rules of this module (amendments of 10 Dec 2026, ``docs/flood/reports/W0-inspect.md``):

* Class depths: class 1 is 4 in to 1 ft [S, map legend]; class 2 is 1 ft to ``CLASS2_HIGH_M``
  (2 ft) [P] (D-13; agreed placeholder, D-20), ``CLASS2_HIGH_SENS_M`` (3 ft) as a sensitivity.
  The page keeps class 2 open-ended.
* Future high tides (code 3) are not a rain depth: they add nothing to rain loss; a scenario with
  no class and the tidal flag carries ``TIDAL_WHY``. Where a class is mapped as well, the class
  counts, as on the page.
* Per year: the classes at Limited, Moderate (current sea level) and Extreme (2080) are carried
  forward as a running maximum before integration [P] (agreed, D-20; ``rain_class_carried``
  marks where that changed a class); the per-storm columns keep the mapped classes.
* First-floor height is the city table's lowest floor less its ground (``zf - zg``, feet, 0 means
  not measured), unrounded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.coastal.buildings import DRY_M
from flood_lab.coastal.buildings_loss import ground_points
from flood_lab.curves import hazus
from flood_lab.curves.readers import FOOT_M
from flood_lab.risk import coastal_crc, rain_frequency

MINE = paths.SITE / "data" / "mine"
SCENARIOS = ("limited-current", "moderate-current", "moderate-2050", "extreme-2080")
#: column stem of each scenario
STEM = {s: s.replace("-", "_") for s in SCENARIOS}
#: BD-6: a depth on the ground under this counts as dry, m [P] (CH-34; calc.js's 0.05)
WET_M = DRY_M
#: D-13: high end of class 2 ("1 ft or more"), m [P]; and its sensitivity [P] (both agreed, D-20)
CLASS2_HIGH_M = 0.6096
CLASS2_HIGH_SENS_M = 0.9144
TIDAL_WHY = "future high tides (tidal); see coastal"
#: occupancy group of a Hazus class, by prefix (requirements section 7)
GROUPS = {"RES": "residential", "COM": "commercial", "IND": "industrial"}


@dataclass(frozen=True)
class Point:
    scenario: str  # a scenario id, or "anchor" for the zero-damage point
    aep: float
    tag: str  # "S" sourced, "P" placeholder
    source: str


@dataclass(frozen=True)
class FrequencySet:
    name: str
    points: tuple[Point, ...]

    @property
    def aeps(self) -> list[float]:
        return [p.aep for p in self.points]

    @property
    def scenarios(self) -> list[str]:
        return [p.scenario for p in self.points if p.scenario != "anchor"]


_PLAN = "https://www.bers.nyc.gov/assets/orr/pdf/publications/stormwater-resiliency-plan.pdf"
_DEP = (
    "https://www.nyc.gov/assets/dep/downloads/pdf/whats-new/testimony/"
    "flooding-stormwater-infrastructure-testimony-042624.pdf"
)
_NPCC4 = "https://climateassessment.nyc/wp-content/uploads/2024/05/NPCC4_FloodingInterimR3.pdf"
_TAIL = (
    "D-14: conservative; the Extreme map includes 2080s sea level and the City's composite "
    "method (agreed placeholder, D-20)"
)
_ANCHOR = "zero-damage anchor at the 2-year storm (requirements section 6; agreed, D-20)"

#: requirements section 6, City labels
BASELINE = FrequencySet(
    "baseline",
    (
        Point("anchor", 0.5, "P", _ANCHOR),
        Point("limited-current", 0.20, "S", f"DEP's 5-year storm: {_DEP}"),
        Point("moderate-current", 0.10, "S", f"10-year storm, 2021 Plan and NPCC4: {_PLAN}"),
        Point("extreme-2080", 0.01, "P", _TAIL),
    ),
)
#: requirements section 6, NOAA Atlas 14 at Central Park, interpolated (NPCC4 table)
ATLAS14 = FrequencySet(
    "atlas14",
    (
        Point("anchor", 0.5, "P", _ANCHOR),
        Point("limited-current", 0.14, "S", f"about 7-year, interpolated: {_NPCC4}"),
        Point("moderate-current", 0.055, "S", f"about 18-year, interpolated: {_NPCC4}"),
        Point("extreme-2080", 0.01, "P", _TAIL),
    ),
)
FREQUENCY_SETS = (BASELINE, ATLAS14)


# --- reading -------------------------------------------------------------------------------------


def read_curves(folder: Path = MINE) -> dict[str, Any]:
    return json.loads((Path(folder) / "curves.json").read_text(encoding="utf-8"))


def read_meta(folder: Path = MINE) -> dict[str, Any]:
    return json.loads((Path(folder) / "meta.json").read_text(encoding="utf-8"))


def frame(records: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Records as the page writes them (``page_mine.compact``), keyed by BIN, as one frame."""
    n = len(SCENARIOS)
    rows = []
    for bin_, r in records.items():
        t = r.get("t") or [0] * n
        rows.append(
            {
                "bin": bin_,
                "bbl": r.get("bbl", ""),
                **{f"c_{k}": int(r["c"][k]) for k in range(n)},
                **{f"t_{k}": int(t[k]) for k in range(n)},
                "zg": r.get("zg", np.nan),
                "zf": r.get("zf", np.nan),
                "sg": r.get("sg", ""),
                "occ": r.get("occ", ""),
                "cls": r.get("cls", ""),
                "st": r.get("st", np.nan),
                "stl": int(r.get("stl", 0)),
                "bs": r.get("bs", ""),
                "bsp": r.get("bsp", ""),
                "fz": int(r.get("fz", 0)),
                "fzz": r.get("fzz", ""),
                "bfe": r.get("bfe", np.nan),
                "sp": r.get("sp", ""),
                "spd": r.get("spd", np.nan),
                "sa": int(r.get("sa", 0)),
            }
        )
    out = pd.DataFrame(rows)
    for col in ("zg", "zf", "st", "bfe", "spd"):
        out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)
    return out


def read_records(folder: Path = MINE) -> pd.DataFrame:
    """Every building record of the page, one row per BIN (W1 ``read_records``)."""
    meta = read_meta(folder)
    got = tuple(s["id"] for s in meta["scenarios"])
    if got != SCENARIOS:
        raise ValueError(f"meta.json scenarios {got} differ from {SCENARIOS}")
    records: dict[str, dict[str, Any]] = {}
    for path in sorted((Path(folder) / "b").glob("*.json")):
        records.update(json.loads(path.read_text(encoding="utf-8")))
    return frame(records)


# --- inputs --------------------------------------------------------------------------------------


def measured(v: pd.Series) -> pd.Series:
    """The city table's elevations: 0 or missing means not measured (as ``mine.js``)."""
    x = pd.to_numeric(v, errors="coerce").astype(float)
    return x.where(np.isfinite(x) & (x != 0))


def ffh_m(records: pd.DataFrame) -> np.ndarray:
    """First-floor height above grade, m: (lowest floor - ground) x 0.3048; NaN if not known."""
    return ((measured(records["zf"]) - measured(records["zg"])) * FOOT_M).to_numpy(float)


def ground_m(records: pd.DataFrame) -> np.ndarray:
    return (measured(records["zg"]) * FOOT_M).to_numpy(float)


def occupancy_group(occ: pd.Series) -> pd.Series:
    """residential, commercial, industrial, other; "" where the occupancy is not known."""
    o = occ.fillna("").astype(str)
    return o.map(lambda x: "" if not x else GROUPS.get(x[:3], "other"))


def curve_for(curves: dict[str, Any], occ: str, stories: float, basement: str) -> tuple[str, str]:
    """``calc.js`` ``curveFor``: (DDF id as text, Specific Occupancy ID) or ("", reason)."""
    if not occ:
        return "", "occupancy not known"
    if stories is None or not (stories > 0):
        return "", "number of floors not known"
    if basement not in ("Y", "N"):
        return "", "basement not known"
    soid = hazus.specific_occupancy_id(occ, stories, basement == "Y")
    ddf = curves["lut"].get(soid)
    if ddf is None:
        return "", f"no Hazus curve for {soid}"
    return str(ddf), soid


def pick(records: pd.DataFrame, curves: dict[str, Any], coastal: bool = False) -> pd.DataFrame:
    """Curve per building: ``ddf``, ``soid``, ``why`` (empty when a curve is found) and, for the
    coastal pick (``calc.js`` ``coastalCurveFor``), ``table``."""
    ddf, soid, why, table = [], [], [], []
    for occ, st, bs in zip(records["occ"], records["st"], records["bs"], strict=True):
        st = None if pd.isna(st) else float(st)
        d, s = curve_for(curves, occ or "", st, bs or "")
        if not d:
            ddf.append("")
            soid.append("")
            why.append(s)
            table.append("")
            continue
        if coastal:
            c = curves["lut_coastal"].get(s)
            if c is None:
                table.append("riverine (no coastal A row)")
            else:
                d = str(c)
                table.append("coastal A")
        else:
            table.append("riverine")
        ddf.append(d)
        soid.append(s)
        why.append("")
    return pd.DataFrame({"ddf": ddf, "soid": soid, "why": why, "table": table}, index=records.index)


def _points(curves: dict[str, Any], ddf: str) -> list[list[float]]:
    c = curves["curves"][ddf]
    return [[float(x), float(r)] for x, r in zip(c["depth_m"], c["ratio"], strict=True)]


class Ratios:
    """Damage ratio at a depth on the ground through CRC, with the rules of ``calc.js``
    ``ratioAt`` (BD-1/BD-6 dry, BD-2 less first-floor height, BD-3 below the curve, BD-4 above
    it gives NaN). Basement must be Y or N."""

    def __init__(self, curves: dict[str, Any]):
        self.curves = curves
        self._impacts: dict[str, Any] = {}

    def impact(self, ddf: str):
        if ddf not in self._impacts:
            self._impacts.update(coastal_crc.floor_impacts({ddf: _points(self.curves, ddf)}))
        return self._impacts[ddf]

    def at(
        self, ddf: np.ndarray, ground: np.ndarray, ffh: np.ndarray, basement: np.ndarray
    ) -> np.ndarray:
        ground = np.asarray(ground, float)
        ffh = np.asarray(ffh, float)
        out = np.full(ground.shape, np.nan)
        for d in np.unique(ddf):
            if not d:
                continue
            idx = np.flatnonzero(ddf == d)
            c = self.curves["curves"][d]
            x0, xl, r0 = float(c["depth_m"][0]), float(c["depth_m"][-1]), float(c["ratio"][0])
            g, f, b = ground[idx], ffh[idx], basement[idx]
            a = g - f
            vals = np.full(idx.shape, np.nan)
            dry = ~(g >= WET_M)
            below = ~dry & (a < x0)
            vals[dry] = 0.0
            vals[below & (b == "Y")] = r0
            vals[below & (b == "N")] = 0.0
            inside = ~dry & (a >= x0) & (a <= xl)
            if inside.any():
                vals[inside] = coastal_crc.ratios(self.impact(d), a[inside])
            out[idx] = vals
        return out


# --- W1: rain per storm --------------------------------------------------------------------------


def class_depths(
    curves: dict[str, Any], class2_high_m: float = CLASS2_HIGH_M
) -> tuple[dict[int, float], dict[int, float]]:
    """Low and high depth on the ground of each class, m, from ``curves.json`` (class 1: 4 in to
    1 ft [S]); class 2's high end is ``class2_high_m`` [P] (the page leaves it open)."""
    c = curves["class_depth_m"]
    lows = {1: float(c["1"][0]), 2: float(c["2"][0])}
    highs = {1: float(c["1"][1]), 2: float(class2_high_m)}
    if c["2"][1] is not None:
        raise ValueError(f"curves.json gives class 2 a high end now: {c['2']}")
    return lows, highs


def class_ratios(
    records: pd.DataFrame,
    curves: dict[str, Any],
    picked: pd.DataFrame,
    ffh: np.ndarray,
    class2_high_m: float = CLASS2_HIGH_M,
) -> dict[str, np.ndarray]:
    """Damage ratio of each building at the low and high depth of each class (NaN where a curve or
    the first-floor height is missing or the depth is outside the curve)."""
    lows, highs = class_depths(curves, class2_high_m)
    reader = Ratios(curves)
    ddf = picked["ddf"].to_numpy(object)
    bs = records["bs"].fillna("").to_numpy(object)
    n = len(records)
    out = {}
    for k in (1, 2):
        for end, depth in (("low", lows[k]), ("high", highs[k])):
            out[f"{k}_{end}"] = reader.at(ddf, np.full(n, depth), ffh, bs)
    out["2_high_sens"] = reader.at(ddf, np.full(n, CLASS2_HIGH_SENS_M), ffh, bs)
    return out


def rain_per_storm(
    records: pd.DataFrame,
    curves: dict[str, Any] | None = None,
    class2_high_m: float = CLASS2_HIGH_M,
) -> pd.DataFrame:
    """WR-2: per building and scenario the mapped class, its depth range, the damage ratio range
    and the reason a ratio is not available (``calc.js`` ``lossRows``); plus the building's curve
    and the class ratios ``_r<class>_<end>`` that ``rain_per_year`` integrates."""
    curves = read_curves() if curves is None else curves
    picked = pick(records, curves)
    ffh = ffh_m(records)
    r = class_ratios(records, curves, picked, ffh, class2_high_m)
    out = pd.DataFrame(index=records.index)
    out["ffh_m"] = ffh
    out["curve_id"] = picked["ddf"].to_numpy()
    out["soid"] = picked["soid"].to_numpy()
    out["curve_why"] = picked["why"].to_numpy()
    for key, v in r.items():
        out[f"_r{key}"] = v
    no_ffh = np.isnan(ffh)
    no_curve = picked["ddf"].to_numpy(object) == ""
    curve_why = picked["why"].to_numpy(object)
    depth_low, depth_high = class_depths(curves, class2_high_m)
    for k, sid in enumerate(SCENARIOS):
        stem = f"rain_{STEM[sid]}"
        cls = records[f"c_{k}"].to_numpy(int)
        tidal = records[f"t_{k}"].to_numpy(int) == 1
        low = np.zeros(len(records))
        high = np.zeros(len(records))
        dlow = np.full(len(records), np.nan)
        dhigh = np.full(len(records), np.nan)
        why = np.where((cls == 0) & tidal, TIDAL_WHY, "").astype(object)
        for c in (1, 2):
            m = cls == c
            dlow[m], dhigh[m] = depth_low[c], depth_high[c]
            low[m] = r[f"{c}_low"][m]
            high[m] = r[f"{c}_high"][m]
        wet = cls > 0
        bad_ffh = wet & no_ffh
        bad_curve = wet & ~no_ffh & no_curve
        low[bad_ffh | bad_curve] = np.nan
        high[bad_ffh | bad_curve] = np.nan
        why[bad_ffh] = "floor height above grade not known"
        why[bad_curve] = curve_why[bad_curve]
        outside = wet & ~bad_ffh & ~bad_curve & np.isnan(low)
        why[outside] = "outside the curve"
        out[f"{stem}_class"] = cls
        out[f"{stem}_tidal"] = tidal
        out[f"{stem}_depth_low_m"] = dlow
        out[f"{stem}_depth_high_m"] = dhigh
        out[f"{stem}_ratio_low"] = low
        out[f"{stem}_ratio_high"] = high
        out[f"{stem}_why"] = why
    return out


# --- W2: rain per year ---------------------------------------------------------------------------


def carried_classes(storm: pd.DataFrame, scenarios: list[str]) -> np.ndarray:
    """Classes at ``scenarios`` (in order of severity), carried forward as a running maximum."""
    cls = np.column_stack([storm[f"rain_{STEM[s]}_class"].to_numpy(int) for s in scenarios])
    return np.maximum.accumulate(cls, axis=1)


def _ratio_matrix(storm: pd.DataFrame, carried: np.ndarray, end: str) -> np.ndarray:
    """Ratio of each building at each carried class: 0 for class 0, else its class ratio."""
    m = np.zeros(carried.shape)
    for c in (1, 2):
        v = storm[f"_r{c}_{end}"].to_numpy(float)
        hit = carried == c
        m[hit] = np.broadcast_to(v[:, None], carried.shape)[hit]
    return m


def rain_per_year(
    storm: pd.DataFrame,
    frequencies: tuple[FrequencySet, ...] = FREQUENCY_SETS,
    carry_damage: bool = False,
) -> pd.DataFrame:
    """WR-3: expected annual damage ratio, low and high, for each frequency set, through CRC
    (``risk.rain_frequency``). Columns ``rain_eal_ratio_<end>`` for the first set and
    ``rain_eal_ratio_<end>_<name>`` for the others; ``rain_eal_ratio_high_class2_3ft`` the
    first set with class 2 high at ``CLASS2_HIGH_SENS_M``; ``rain_class_carried`` and
    ``rain_eal_why``.

    ``carry_damage`` (for a measure's curve that is not monotone, FM8 "zero"): the damage ratio is
    carried forward over severity as a running maximum [P] (agreed, D-20), so that a deeper class
    never counts less damage than a shallower one; ``rain_damage_carried`` marks the buildings where
    that changed a value. Without it a falling damage ratio is an error (CRC's quantile curve)."""
    out = pd.DataFrame(index=storm.index)
    first = frequencies[0]
    for fs in frequencies:
        scen = fs.scenarios
        if scen != frequencies[0].scenarios or fs.points[0].scenario != "anchor":
            raise ValueError("every frequency set has the anchor then the same scenarios")
    carried = carried_classes(storm, first.scenarios)
    mapped = np.column_stack(
        [storm[f"rain_{STEM[s]}_class"].to_numpy(int) for s in first.scenarios]
    )
    out["rain_class_carried"] = (carried != mapped).any(axis=1)
    anchor = np.zeros((len(storm), 1))
    ends = {"low": "low", "high": "high", "high_class2_3ft": "high_sens"}
    for fs in frequencies:
        suffix = "" if fs is first else f"_{fs.name}"
        for end, key in ends.items():
            if end == "high_class2_3ft" and fs is not first:
                continue
            m = _ratio_matrix(storm, carried, key if key != "high_sens" else "high")
            if key == "high_sens":
                v = storm["_r2_high_sens"].to_numpy(float)
                m = np.where(carried == 2, v[:, None], m)
            if carry_damage:
                held = np.fmax.accumulate(m, axis=1)
                held[np.isnan(m)] = np.nan
                if end == "low" and fs is first:
                    out["rain_damage_carried"] = (held > m).any(axis=1)
                m = held
            eal = rain_frequency.expected_annual_ratios(fs.aeps, np.hstack([anchor, m]))
            out[f"rain_eal_ratio_{end}{suffix}"] = eal
    why = np.full(len(storm), "", dtype=object)
    wet = carried.max(axis=1) > 0
    curve_why = storm["curve_why"].to_numpy(object)
    no_ffh = storm["ffh_m"].isna().to_numpy()
    why[wet & no_ffh] = "floor height above grade not known"
    why[wet & ~no_ffh & (curve_why != "")] = curve_why[wet & ~no_ffh & (curve_why != "")]
    left = wet & (why == "")
    low_nan = out["rain_eal_ratio_low"].isna().to_numpy()
    high_nan = out["rain_eal_ratio_high"].isna().to_numpy()
    why[left & low_nan] = "outside the curve"
    why[left & ~low_nan & high_nan] = "outside the curve (high end)"
    out["rain_eal_why"] = why
    return out


# --- W2: coastal per year ------------------------------------------------------------------------


def read_save_points(ids, folder: Path = MINE) -> dict[str, dict[str, Any]]:
    out = {}
    for sp in sorted({s for s in ids if s}):
        out[sp] = json.loads((Path(folder) / "coastal" / f"{sp}.json").read_text(encoding="utf-8"))
    return out


def coast_per_year(
    records: pd.DataFrame,
    curves: dict[str, Any] | None = None,
    folder: Path = MINE,
    bands: tuple[str, ...] = ("central", "high"),
) -> pd.DataFrame:
    """WR-4: storm tide per building (rules MC-1 to MC-5 of ``page_mine_coastal``). Depth on the
    ground is the save point's still-water level less the city's ground; damage at 1 in 10, 100
    and 500 years (central level) with the rules of ``calc.js``; expected annual damage ratio
    through ``coastal_crc.ground_expectation`` (the depth-frequency curve on non-exceedance
    probability ``1 - 1/T`` over the shipped grid, completed at the cap; depths below the ground
    count as 0, BD-1), central and high."""
    curves = read_curves(folder) if curves is None else curves
    meta = read_meta(folder)["coastal"]
    grid = np.asarray(meta["grid_y"], float)
    shown = [float(t) for t in meta["shown_y"]]
    u = 1.0 - 1.0 / grid
    out = pd.DataFrame(index=records.index)
    area = records["fz"].to_numpy(int)
    out["coast_area"] = area
    out["coast_zone"] = records["fzz"].fillna("").to_numpy(object)
    out["coast_bfe_ft"] = records["bfe"].to_numpy(float)
    out["coast_save_point"] = records["sp"].fillna("").to_numpy(object)
    out["coast_save_point_m"] = records["spd"].to_numpy(float)
    out["coast_ve_flag"] = out["coast_zone"].astype(str).str.startswith("V").to_numpy()
    picked = pick(records, curves, coastal=True)
    out["coast_curve_id"] = picked["ddf"].to_numpy()
    out["coast_curve_table"] = picked["table"].to_numpy()
    n = len(records)
    for t in shown:
        out[f"coast_ratio_{int(t)}"] = np.full(n, np.nan)
    for b in bands:
        out["coast_eal_ratio" + ("" if b == "central" else f"_{b}")] = np.full(n, np.nan)
    why = np.full(n, "", dtype=object)
    ground = ground_m(records)
    ffh = ffh_m(records)
    bs = records["bs"].fillna("").to_numpy(object)
    ddf = picked["ddf"].to_numpy(object)
    coastal = area > 0
    why[coastal & np.isnan(ground)] = "ground elevation not measured"
    no_curve = coastal & ~np.isnan(ground) & (ddf == "")
    why[no_curve] = picked["why"].to_numpy(object)[no_curve]
    no_ffh = coastal & ~np.isnan(ground) & (ddf != "") & np.isnan(ffh)
    why[no_ffh] = "floor height above grade not known"
    ok = coastal & (why == "")
    docs = read_save_points(records["sp"][ok], folder)
    reader = Ratios(curves)
    idx = np.flatnonzero(ok)
    sp = records["sp"].to_numpy(object)
    # shown rows: the central level at 10, 100, 500 years
    for t in shown:
        i = list(grid).index(t)
        depth = np.array([docs[sp[j]]["central"][i] for j in idx]) - ground[idx]
        out.iloc[idx, out.columns.get_loc(f"coast_ratio_{int(t)}")] = reader.at(
            ddf[idx], depth, ffh[idx], bs[idx]
        )
    for b in bands:
        col = out.columns.get_loc("coast_eal_ratio" + ("" if b == "central" else f"_{b}"))
        for j in idx:
            pts = _points(curves, ddf[j])
            depth = np.maximum(np.asarray(docs[sp[j]][b], float) - ground[j], 0.0)
            if depth[-1] - ffh[j] > pts[-1][0]:
                if b == "central":
                    why[j] = "outside the curve"
                continue
            g = ground_points(pts, ffh[j], bs[j], WET_M)
            out.iat[j, col] = coastal_crc.grid_ground_expectation(g, u, depth)
    out["coast_why"] = why
    return out
