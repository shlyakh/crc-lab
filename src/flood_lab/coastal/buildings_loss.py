"""C10: coastal damage curves for buildings and the coastal year-loss table (plan C10, D3, D4).

* **Curves (D4).** Each building keeps FAST's default assignment rule
  (``curves.hazus.assign_structure_curve``); with storm tide the lookup table is FAST's coastal
  A-zone table (``Building_DDF_CoastalA_LUT_Hazus4p0.csv``) where it has a row for the building's
  Specific Occupancy ID, and the building's rain curve (FAST's riverine table, ``exposures.csv``)
  otherwise. Curve values come from the library the rain study uses (SPHERE's copy of the Hazus
  tables, ``flBldgDmgFn.csv``); the curves already in ``curves.yaml`` are taken from there.
* **Depth to the curve.** The rain study's dry threshold (a depth below 0.05 m is 0) and its rules
  BD-1 to BD-5 (``risk.building_depth.curve_depth``), unchanged.
* **Years (D3).** ``YEARS`` synthetic years, one annual-maximum still-water level each, by C6's
  stratified draws (``coastal.loss.draws``: same seed, same permutation pairing coastal year i
  with rain year perm[i]); the level of a draw u is the hazard level at return period 1 / (1 - u).
  A draw rarer than the curve's last return period is held at the last level; one more frequent
  than its first is held at the first level (an upper bound for that year); every building sees
  the same level in a year. Level -> depth at the walls (C9's transfer function, held at the top
  rung above it) -> damage ratio (CRC ``Impact.evaluate``) -> loss (ratio x replacement value).
* **CRC integration (the check).** Per building, the depth-frequency curve of C5
  (``depth_frequency.depth_curve`` with the building's transfer function) as CRC's
  ``QuantileCurve``, completed as the rain pipeline completes its curves, through the building's
  curve written in depth above ground (``ground_points``: dry threshold and BD rules folded in).
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from flood_lab.coastal import buildings as cb
from flood_lab.coastal import depth_frequency as df
from flood_lab.coastal import loss
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.curves import hazus
from flood_lab.risk import building_depth, coastal_crc

#: synthetic years of the table (C6's FR-8 years)
YEARS = 1000
SEED = loss.SEED
#: salt-water sensitivity: coastal ratios divided by each factor, capped at 1 (requirements 12.7)
SALT_FACTORS = (0.31, 0.17, 0.8)
SALT_LABEL = "from an expert elicitation on transit assets, not on buildings [P]"
#: width of a step written into a tabulated curve, m
STEP_M = 1e-6
TABLE_COASTAL = "coastal A"
TABLE_COASTAL_V = "coastal V"
TABLE_RIVERINE = "riverine"
BASEMENT = {"Y": True, "N": False}


def curve_id(ddf: int) -> str:
    return f"hazus_struct_{int(ddf)}"


def draws(n: int = YEARS, seed: int = SEED) -> tuple[np.ndarray, np.ndarray]:
    """C6's stratified draws and the pairing with the rain years (``loss.draws``)."""
    return loss.draws(n, seed)


# --- curves --------------------------------------------------------------------------------------


def coastal_assignment(
    frame: pd.DataFrame, lut: pd.DataFrame, label: str = TABLE_COASTAL
) -> tuple[list[str], list[str]]:
    """Per building (``occupancy``, ``storeys``, ``basement`` "Y"/"N"/"", ``curve_id``): the curve
    FAST's rule gives with ``lut`` where the table has a row for it, else the rain curve; and which
    table gave it."""
    ids, table = [], []
    for occ, storeys, flag, rain in zip(
        frame["occupancy"], frame["storeys"], frame["basement"], frame["curve_id"], strict=True
    ):
        occ = "" if pd.isna(occ) else str(occ)
        stories = None if pd.isna(storeys) else float(storeys)
        ddf = hazus.assign_structure_curve(lut, occ, stories, BASEMENT.get(flag))
        if ddf is None:
            ids.append(rain)
            table.append(TABLE_RIVERINE)
        else:
            ids.append(curve_id(ddf))
            table.append(label)
    return ids, table


def ground_points(points, ffh_m: float, basement: str, dry_m: float = cb.DRY_M) -> list:
    """A building's curve (depth above the first floor) written in depth above ground at the
    walls, with the rain study's rules folded in: 0 below the dry threshold (and BD-1); BD-2 the
    first-floor height subtracted; BD-3 below the curve's lowest point the lowest value with a
    basement, 0 without. Steps are ``STEP_M`` wide. Ends at the curve's highest point (BD-4
    beyond it)."""
    p = np.asarray(points, float)
    x, r = p[:, 0], p[:, 1]
    f = float(ffh_m)
    if not np.isfinite(f) or basement not in ("Y", "N"):
        raise ValueError("ground_points needs a first-floor height and a basement flag")

    def at(d: float) -> float:
        a = d - f
        if a < x[0]:
            return float(r[0]) if basement == "Y" else 0.0
        return float(np.interp(a, x, r))

    out = [(0.0, 0.0)]
    if dry_m > STEP_M:
        out.append((dry_m - STEP_M, 0.0))
    out.append((dry_m, at(dry_m)))
    low = f + x[0]
    if basement == "N" and low > dry_m + STEP_M:
        out += [(low - STEP_M, 0.0), (low, float(r[0]))]
    out += [(float(f + xi), float(ri)) for xi, ri in zip(x, r, strict=True) if f + xi > dry_m]
    out.sort(key=lambda q: q[0])
    clean = [out[0]]
    for d, v in out[1:]:
        if d - clean[-1][0] > STEP_M / 2:
            clean.append((d, v))
    return [[d, v] for d, v in clean]


def curve_points(ids, yaml_curves: dict[str, Any], sphere: dict[int, Any]) -> dict[str, list]:
    """Points (m above first floor, ratio) of every curve id: from ``curves.yaml`` where it is
    there, else from SPHERE's library, converted as ``curves.build`` converts it."""
    from flood_lab.curves.build import _entry

    have = {c["id"]: c["points"] for c in yaml_curves["building_curves"]}
    out = {}
    for cid in sorted({i for i in ids if i}):
        if cid in have:
            out[cid] = have[cid]
            continue
        ddf = int(cid.rsplit("_", 1)[1])
        if ddf not in sphere:
            raise KeyError(cid)
        out[cid] = _entry(sphere[ddf].to_points(), "building", "Hazus default")["points"]
    return out


def sphere_points(ids, sphere: dict[int, Any]) -> dict[str, list]:
    from flood_lab.curves.build import _entry

    return {
        cid: _entry(sphere[int(cid.rsplit("_", 1)[1])].to_points(), "building", "")["points"]
        for cid in ids
    }


# --- levels --------------------------------------------------------------------------------------


def year_levels(cv: HazardCurve, u) -> dict[str, np.ndarray]:
    """The annual-maximum level of each draw: return period 1 / (1 - u); beyond the curve's last
    return period held at its last level, before its first held at its first level."""
    u = np.asarray(u, float)
    t = 1.0 / (1.0 - u)
    t0, t1 = float(cv.return_period_y[0]), float(cv.return_period_y[-1])
    below = t < t0
    beyond = t > t1
    level = np.asarray(cv.level(np.clip(t, t0, t1)), float)
    return {
        "u": u,
        "return_period_y": t,
        "level": level,
        "below_start": below,
        "beyond_end": beyond,
    }


#: decision D6: the gauge's levels are used below this return period, the CHS mean from it up
GAUGE_BELOW_Y = 10.0
GAUGE_SOURCE = "central_gauge"
GAUGE_LABEL = "central, gauge below 10 years"


def gauge_joined(
    central: HazardCurve, gauge_t, gauge_level_m, below_y: float = GAUGE_BELOW_Y
) -> tuple[HazardCurve, dict[str, Any]]:
    """Decision D6, buildings only: NOAA's gauge exceedance levels below ``below_y`` years (as
    published, ``gauge_level_m`` at the gauge's own sea level, the series the low source uses)
    joined to the central curve from ``below_y`` years up. Both are read with the central curve's
    sea-level shift (the low source's, ``hazard_band``). A gauge point at or above the central
    curve's level at ``below_y`` is dropped so the curve stays strictly increasing (as
    ``hazard.low_curve`` does); the second value lists what was used and dropped."""
    t = np.asarray(gauge_t, float)
    z = np.asarray(gauge_level_m, float)
    up = central.return_period_y >= below_y
    if not up.any():
        raise ValueError(f"{central.name}: no point at or above {below_y:g} years")
    z_join = float(central.level_m[up][0])
    keep = (t < below_y) & (z < z_join)
    curve = HazardCurve(
        name=f"{GAUGE_LABEL}: NOAA gauge levels at The Battery below {below_y:g} years, "
        f"{central.name} from {below_y:g} years",
        source=f"NOAA CO-OPS extreme water levels, 8518750 [S] below {below_y:g} years; "
        f"{central.source} [S] from {below_y:g} years",
        vintage=central.vintage,
        return_period_y=np.concatenate([t[keep], central.return_period_y[up]]),
        level_m=np.concatenate([z[keep], central.level_m[up]]),
        sea_level_shift_m=central.sea_level_shift_m,
        tag="P",
        note="decision D6 (buildings only); the step at the join is the gauge-against-CHS "
        "disagreement at frequent levels, not a refinement",
    )
    used = {
        "return_period_y": [float(x) for x in t[keep]],
        "level_m_as_published": [float(x) for x in z[keep]],
        "dropped_return_period_y": [float(x) for x in t[(t < below_y) & ~keep]],
        "join_y": float(central.return_period_y[up][0]),
    }
    return curve, used


#: decision D9 (Q53): the gauge record's own extreme-value curve at every return period
RECORD_SOURCE = "gauge_record"
#: nodes of the tabulated record curve, evenly spaced in the Gumbel reduced variate
#: -ln(-ln(1 - 1/T)), where a GEV is nearly straight (read log-linearly between nodes)
RECORD_NODES = 1200


def record_years() -> tuple[int, int]:
    """First and last year of the gauge record C8 fits (``parametric.record_rows``)."""
    from flood_lab.coastal import parametric as pm

    rec = pm.record_rows(pm.read_annual_csv())
    return rec[0].year, rec[-1].year


def record_label(first_year: int, last_year: int) -> str:
    return f"gauge record alone (GEV on The Battery's annual maxima, {first_year} to {last_year})"


def gauge_record_curve(
    first_y: float, last_y: float, nodes: int = RECORD_NODES
) -> tuple[HazardCurve, dict[str, Any]]:
    """Decision D9, buildings only: the GEV of stage C8 (``parametric.fit_gev``) on The Battery's
    annual maxima of the record years (``parametric.record_rows``), each brought to 2026 sea level
    along the gauge's own trend (``sea_level_trend``, ``at_sea_level``), tabulated from ``first_y``
    to ``last_y`` years on ``nodes`` nodes evenly spaced in the Gumbel reduced variate (read
    log-linearly between nodes, as every hazard curve).
    The levels are already at 2026 sea level, so the curve carries no further shift."""
    from flood_lab.coastal import parametric as pm

    rec = pm.record_rows(pm.read_annual_csv())
    trend = pm.sea_level_trend(rec)
    years = [r.year for r in rec]
    x = pm.at_sea_level(years, [r.max_m for r in rec], trend["slope_m_per_y"])
    fit = pm.fit_gev(x)
    n = max(2, int(nodes))

    def reduced(y: float) -> float:
        return float(-np.log(-np.log1p(-1.0 / y)))

    v = np.linspace(reduced(first_y), reduced(last_y), n)
    t = 1.0 / -np.expm1(-np.exp(-v))
    t[0], t[-1] = first_y, last_y
    z = np.asarray(fit.level(t), float)
    label = record_label(years[0], years[-1])
    curve = HazardCurve(
        name=label,
        source=f"NOAA CO-OPS hourly heights, 8518750 The Battery, annual maxima {years[0]} to "
        f"{years[-1]} [S]; GEV by maximum likelihood (stage C8, parametric.fit_gev)",
        vintage=f"record {years[0]} to {years[-1]}, at {pm.TARGET_YEAR} sea level",
        return_period_y=t,
        level_m=z,
        sea_level_shift_m=0.0,
        tag="P",
        note="decision D9 (buildings only); the maxima are moved to 2026 along the gauge's own "
        "sea-level trend (C8), not by the band's planning shift",
    )
    info = {
        "rule": "decision D9 (buildings only): the GEV fitted to The Battery's annual maxima "
        f"of {years[0]} to {years[-1]} ({len(x)} years), each moved to {pm.TARGET_YEAR} sea level "
        "along the gauge's least-squares trend of annual means (stage C8's functions "
        "parametric.record_rows, sea_level_trend, at_sea_level, fit_gev; no new fit)",
        "record_years": [years[0], years[-1]],
        "years_fitted": int(fit.n),
        "sea_level_trend_mm_per_y": float(trend["slope_mm_per_y"]),
        "target_year": pm.TARGET_YEAR,
        "gev": fit.describe(),
        "first_return_period_y": float(first_y),
        "last_return_period_y": float(last_y),
        "nodes": int(n),
        "node_spacing": "even in the Gumbel reduced variate -ln(-ln(1 - 1/T))",
        "sea_level_shift_m": 0.0,
    }
    return curve, info


def building_curves(band) -> tuple[dict[str, HazardCurve], dict[str, Any]]:
    """The five hazard sources of the buildings' loss: the band's three, unchanged, D6's
    "central, gauge below 10 years" built from the band's own ``low_noaa_used`` series, and D9's
    gauge record alone. The record curve's range follows the gauge-based sources' first return
    period (NOAA's first point, ``low_noaa_used``) and the central curve's last (the band's
    ``cap_y``)."""
    used = band.low_noaa_used
    if not used:
        raise ValueError("the band carries no NOAA gauge series (low_noaa_used)")
    gauge, info = gauge_joined(band.central, used["return_period_y"], used["level_m"])
    record, rinfo = gauge_record_curve(
        float(used["return_period_y"][0]), float(band.central.return_period_y[-1])
    )
    return {**band.curves, GAUGE_SOURCE: gauge, RECORD_SOURCE: record}, {**info, "record": rinfo}


def foreshore_level(band) -> dict[str, float]:
    """Decision D5: the foreshore level is NOAA's 99% annual-exceedance still-water level at The
    Battery, the first (1.01-year) point of ``low_noaa_used``, read at 2026 sea level with the
    band's shift as every hazard level here is [P]."""
    used = band.low_noaa_used
    t = float(used["return_period_y"][0])
    z = float(used["level_m"][0])
    return {
        "return_period_y": t,
        "annual_exceedance": 1.0 / t,
        "level_as_published_m": z,
        "shift_m": float(band.shift_m),
        "level_m": z + float(band.shift_m),
    }


def years_wet(depths: np.ndarray) -> np.ndarray:
    """Per building, the number of years (columns) with a depth above 0 at its walls."""
    d = np.asarray(depths, float)
    return (np.nan_to_num(d, nan=0.0) > 0).sum(axis=1)


def empirical_level(levels, years: float) -> float:
    """The drawn levels' T-year level: the k-th largest of n at Hazen's plotting position
    T_k = n / (k - 0.5), interpolated in log T (one draw per stratum puts the k-th largest in the
    stratum whose middle is that position)."""
    v = np.sort(np.asarray(levels, float))[::-1]
    n = v.size
    t = n / (np.arange(1, n + 1) - 0.5)
    return float(np.interp(np.log(years), np.log(t[::-1]), v[::-1]))


# --- buildings -----------------------------------------------------------------------------------


@dataclass
class Buildings:
    """The buildings a loss is computed for: transfer functions (C9) and the loss inputs."""

    ladder: cb.BuildingLadder
    ffh_m: np.ndarray
    basement: np.ndarray
    curve_ids: list[str]
    value: np.ndarray

    @classmethod
    def of(cls, ladder, *, ffh_m, basement, curve_ids, value) -> Buildings:
        n = len(ladder.ids)
        ffh = np.asarray(ffh_m, float)
        flags = np.asarray(basement, dtype=object)
        val = np.asarray(value, float)
        if not (ffh.size == flags.size == val.size == len(curve_ids) == n):
            raise ValueError("one value per building")
        if not ladder.read().all():
            raise ValueError("a building without a readable wall band")
        return cls(ladder, ffh, flags, list(curve_ids), val)

    def subset(self, keep) -> Buildings:
        keep = np.asarray(keep, bool)
        idx = np.nonzero(keep)[0]
        lad = cb.BuildingLadder.from_rungs(
            self.ladder.peaks,
            self.ladder.depths[idx],
            [self.ladder.ids[i] for i in idx],
            self.ladder.dry_m,
            self.ladder.onset,
        )
        return Buildings(
            lad,
            self.ffh_m[idx],
            self.basement[idx],
            [self.curve_ids[i] for i in idx],
            self.value[idx],
        )

    def depths(self, levels) -> np.ndarray:
        """Depth above ground at the walls (buildings x levels), the dry threshold applied."""
        d = self.ladder.depth(np.atleast_1d(np.asarray(levels, float)))
        return np.where(d < self.ladder.dry_m, 0.0, d)

    def ratios_at(self, depth: np.ndarray, points: dict[str, Any]) -> np.ndarray:
        """Damage ratio for depths above ground (buildings x columns) by BD-1 to BD-5 and CRC's
        ``Impact.evaluate``; NaN where a BD rule fails."""
        depth = np.asarray(depth, float)
        out = np.zeros(depth.shape)
        impacts = coastal_crc.floor_impacts({c: points[c] for c in set(self.curve_ids)})
        ids = np.array(self.curve_ids, dtype=object)
        cols = depth.shape[1]
        for cid in sorted(set(self.curve_ids)):
            rows = np.nonzero(ids == cid)[0]
            d = depth[rows]
            p = np.asarray(points[cid], float)
            at, case = building_depth.curve_depth(
                d.ravel(),
                np.repeat(self.ffh_m[rows], cols),
                np.repeat(self.basement[rows], cols),
                float(p[0, 0]),
                float(p[-1, 0]),
            )
            r = np.zeros(at.shape)
            read = case == building_depth.Case.READ
            r[read] = coastal_crc.ratios(impacts[cid], at[read])
            r[case == building_depth.Case.FAILED] = np.nan
            out[rows] = r.reshape(d.shape)
        return out

    def ratios(self, levels, points) -> np.ndarray:
        return self.ratios_at(self.depths(levels), points)

    def losses(self, levels, points) -> np.ndarray:
        return self.ratios(levels, points) * self.value[:, None]


def failure_reason(m_row, wl: float, cid: str, ffh: float, flag: str, points, dry_m) -> str:
    """The rain study's left-out reasons that depend on the water (``event_loss.NO_CURVE``,
    ``BD_FAILED``), judged over every depth the transfer function reaches: the dry threshold and
    each rung's depth at or above it. "" when the building is dry on the whole ladder or none
    applies."""
    from flood_lab.risk import event_loss as el

    if not np.isfinite(wl):
        return ""
    if not cid:
        return el.NO_CURVE
    m = np.asarray(m_row, float)
    d = np.r_[dry_m, m[m >= dry_m]]
    p = np.asarray(points[cid], float)
    _, case = building_depth.curve_depth(
        d, np.full(d.size, ffh), np.full(d.size, flag, dtype=object), p[0, 0], p[-1, 0]
    )
    return el.BD_FAILED if (case == building_depth.Case.FAILED).any() else ""


def year_table(b: Buildings, cv: HazardCurve, points, u=None) -> dict[str, Any]:
    """Loss of every building in every synthetic year (buildings x years) and the levels."""
    if u is None:
        u, _ = draws()
    lv = year_levels(cv, u)
    ratio = b.ratios(lv["level"], points)
    if np.isnan(ratio).any():
        raise ValueError("a BD rule fails for a building in the sums")
    return {"levels": lv, "ratio": ratio, "loss": ratio * b.value[:, None]}


def salt(ratio, factor: float) -> np.ndarray:
    return np.minimum(1.0, np.asarray(ratio, float) / float(factor))


# --- CRC integration -----------------------------------------------------------------------------


@dataclass
class BuildingTransfer:
    """One building's transfer function in the shape ``depth_frequency.depth_curve`` reads
    (``sites.Transfer``): the same rule as ``BuildingLadder.depth``. ``floor_m``: a wetting level
    below the hazard curve's first level is reported at that level (no year lies below it when
    the curve starts at 1 year; when it starts later, the years before its start count as dry
    here and are held at the first level in the year table)."""

    peaks: tuple[float, ...]
    m: tuple[float, ...]
    wl: float
    floor_m: float | None = None
    design_level_m: float | None = None
    #: Q48: index of the first wet rung above the lowest, under the one-for-one onset (else -1)
    onset_k: int = -1

    @classmethod
    def of(cls, ladder: cb.BuildingLadder, j: int, floor_m: float | None = None):
        m = ladder.monotone()[j]
        k = int(ladder.first_wet()[j])
        return cls(
            tuple(float(p) for p in ladder.peaks),
            tuple(float(v) for v in m),
            float(ladder.wetting_levels()[j]),
            floor_m,
            onset_k=k if ladder.onset == "one_for_one" and k > 0 else -1,
        )

    @property
    def top_m(self) -> float:
        return self.peaks[-1]

    def depth(self, x: float) -> float:
        if not np.isfinite(self.wl) or x < self.wl:
            return 0.0
        p, m = self.peaks, self.m
        xc = min(x, p[-1])
        if xc < p[0]:
            return m[0] - (p[0] - xc)
        if len(p) == 1:
            return m[0]
        k = min(max(bisect.bisect_right(p, xc) - 1, 0), len(p) - 2)
        w = min(max((xc - p[k]) / (p[k + 1] - p[k]), 0.0), 1.0)
        d = m[k] + w * (m[k + 1] - m[k])
        if self.onset_k > 0 and xc <= p[self.onset_k]:
            d = min(d, m[self.onset_k] - (p[self.onset_k] - xc))
        return d

    def wetting_level(self) -> float | None:
        if not np.isfinite(self.wl):
            return None
        if self.floor_m is not None and self.wl < self.floor_m:
            return float(self.floor_m)
        return self.wl


def crc_eal(b: Buildings, cv: HazardCurve, points, *, cap_y: float) -> dict[str, Any]:
    """Expected annual loss of each building from its depth-frequency curve through CRC."""
    wl = b.ladder.wetting_levels()
    lowest = float(cv.levels_shifted_m[0])
    floor = lowest
    eal = np.zeros(len(b.ladder.ids))
    status = [df.STATUS_DRY] * len(eal)
    floored = 0
    for j in np.nonzero(np.isfinite(wl))[0]:
        tr = BuildingTransfer.of(b.ladder, j, floor)
        floored += int(floor is not None and wl[j] < floor)
        dc = df.depth_curve(
            tr,
            cv,
            site=b.ladder.ids[j],
            case="unprotected",
            hazard_source=cv.name,
            transfer_source="c9",
            cap_y=cap_y,
        )
        status[j] = dc.status
        if dc.status != df.STATUS_WET:
            continue
        g = ground_points(points[b.curve_ids[j]], b.ffh_m[j], b.basement[j], b.ladder.dry_m)
        eal[j] = coastal_crc.ground_expectation(g, dc.probabilities, dc.values) * b.value[j]
    return {
        "eal": eal,
        "status": status,
        "flagged": int(sum(s == df.STATUS_FLAG for s in status)),
        "floored": floored,
    }


# --- summaries -----------------------------------------------------------------------------------


def one_in(values, years: float) -> float:
    """The rain study's tools' 1-in-T of equally weighted years."""
    return loss.one_in(values, years)


def top_share(eal: np.ndarray, share: float) -> dict[str, Any]:
    v = np.sort(np.asarray(eal, float))[::-1]
    k = max(1, int(round(share * v.size)))
    total = float(v.sum())
    return {
        "buildings": k,
        "of": int(v.size),
        "share": float(v[:k].sum() / total) if total else 0.0,
    }
