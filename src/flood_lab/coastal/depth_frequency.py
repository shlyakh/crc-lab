"""C5: depth-frequency curves per substation, threshold case and hazard source (FR-6, FR-10).

A hazard curve (still-water level against return period, ``hazard.HazardCurve``) composed with a
site's transfer function (boundary peak level to depth at the site, ``sites.Transfer``) gives the
depth at the site against return period. Annual exceedance probability is 1 / T, as in the hazard
module.

* **Wetting level** ``L_wet``: ``Transfer.wetting_level()``, the lowest peak above which the depth
  is above 0 (protected case: the design level when it lies above the natural wetting level).
  ``T_wet = curve.return_period(L_wet)``, ``P(wet) = curve.exceedance(L_wet) = 1 / T_wet``.
* **End of the curve** ``T_end``: the smallest of the 1000-year cap (requirements section 6 item
  8), the hazard curve's last return period (the low curve ends at 500 years) and the return period
  at which the hazard level reaches the top of the ladder (no transfer above it). Which one binds
  is stated. Nothing is extrapolated beyond ``T_end``.
* **Dry to the cap**: no wetting level on the ladder, or one above the level at ``T_end``. P(wet)
  is then only bounded, "below 1 / T_end"; depth is 0 at every return period up to ``T_end``.
* **Flagged**: a wetting level below the hazard curve's lowest level cannot become a probability
  without extrapolating; such a combination gets no number.
* **The CRC object**: ``QuantileCurve`` on non-exceedance probability ``u = 1 - 1/T``. Dry years are
  an exact point mass: a flat step at depth 0 from ``u = 0`` to ``u = P(dry)``. A jump at the
  wetting level (protected case: the wall is overtopped and the yard fills at once) is a step of
  width ``crc_load.STEP_GAP`` just above ``P(dry)``, as the rain pipeline writes a step. Above it,
  knots at every hazard knot, every ladder rung's return period and ``PER_DECADE`` points per
  decade of T, so that CRC's linear interpolation in probability reproduces depth(level(T)) (the
  hazard is linear in log T between its knots, the transfer piecewise linear in level). The last
  knot is at ``T_end``; the rain pipeline's completion (``metrics.complete``: depth held at the
  last knot's) then counts years rarer than ``T_end`` at the depth of ``T_end``: a lower bound on
  their loss.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab.coastal import boundary, hazard, sites
from flood_lab.coastal.hazard import HazardCurve
from flood_lab.coastal.sites import Transfer
from flood_lab.risk import coastal_crc, crc_load
from lab_common.io import write_json_atomic

#: the nine return periods of FR-6, years
RETURN_PERIODS = (2, 5, 10, 25, 50, 100, 250, 500, 1000)
#: the four substations of the coastal study, in the order of its tables
SITES = {
    "S-339711332": "Farragut",
    "S-383102724": "Hudson Avenue",
    "S-383110539": "Plymouth",
    "S-250386730": "Water Street",
}
FARRAGUT = "S-339711332"
#: feet to metres, exact (international foot)
M_PER_FT = 0.3048
#: Farragut's design level, +14.0 ft NAVD88 (requirements section 6 item 3); exact product, the
#: requirement rounds it to 4.27 m
DESIGN_LEVEL_FT = 14.0
DESIGN_LEVEL_M = DESIGN_LEVEL_FT * M_PER_FT
#: the raise of the protected case: the wall crest to +16.95 ft NAVD88 (section 6 item 5)
RAISED_DESIGN_LEVEL_FT = 16.95
RAISED_DESIGN_LEVEL_M = RAISED_DESIGN_LEVEL_FT * M_PER_FT
#: the cases with a design level, per site (protected: only Farragut has a hardening record)
DESIGN_LEVELS = {FARRAGUT: DESIGN_LEVEL_M}
CASES = ("unprotected", "protected")
#: knots per decade of return period between the hazard knots (at least 40 asked; 200 keeps
#: CRC's interpolation in probability within a few hundredths of a millimetre)
PER_DECADE = 200
#: rungs the solver's ladder must have before its transfer is used (the plan's cut line)
SOLVER_RUNGS = boundary.LADDER_CUT_M
SOURCE_LABELS = {
    "bathtub": "transfer function: bathtub (solver ladder not finished)",
}
#: a depth just above the wetting level above this is a jump, metres
_JUMP_M = 1e-6
_EPS_LEVEL_M = 1e-9

STATUS_WET = "wet"
STATUS_DRY = "dry_to_cap"
STATUS_FLAG = "below_curve"
BOUND_CAP = "1000-year cap"
BOUND_CURVE = "last return period of the hazard curve"
BOUND_LADDER = "top of the ladder"
BEYOND = "beyond the curve or the ladder; not estimated"


@dataclass
class DepthCurve:
    site: str
    name: str
    case: str
    hazard_source: str
    transfer_source: str
    design_level_m: float | None
    status: str
    wetting_level_m: float | None
    t_wet_y: float | None
    p_wet: float | None
    p_wet_below: float | None
    t_end_y: float
    end_bound: list[str]
    level_end_m: float
    depths: dict[int, float | None]
    probabilities: list[float] = field(default_factory=list)
    values: list[float] = field(default_factory=list)
    jump: bool = False
    flags: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def document(self) -> dict[str, Any]:
        return {
            "site": self.site,
            "name": self.name,
            "case": self.case,
            "hazard_source": self.hazard_source,
            "transfer_source": self.transfer_source,
            "design_level_m": self.design_level_m,
            "status": self.status,
            "wetting_level_m": self.wetting_level_m,
            "t_wet_y": self.t_wet_y,
            "p_wet": self.p_wet,
            "p_wet_below": self.p_wet_below,
            "p_wet_text": p_wet_text(self),
            "t_end_y": self.t_end_y,
            "end_bound": self.end_bound,
            "level_end_m": self.level_end_m,
            "depth_m_at_return_period": {
                str(t): (BEYOND if v is None and self.status != STATUS_FLAG else v)
                for t, v in self.depths.items()
            },
            "jump_at_wetting_level": self.jump,
            "knots": {
                "non_exceedance_probability": self.probabilities,
                "depth_m": self.values,
            },
            "flags": self.flags,
            "notes": self.notes,
        }


def p_wet_text(dc: DepthCurve) -> str:
    if dc.status == STATUS_WET:
        return f"{dc.p_wet:.4g} (1 in {dc.t_wet_y:,.0f} years)"
    if dc.status == STATUS_DRY:
        return f"below 1/{dc.t_end_y:,.0f} (dry to the end of the curve)"
    return "not estimated (flagged)"


# --- composition -------------------------------------------------------------------------------


def exact_depth(tr: Transfer, cv: HazardCurve, t: float) -> float:
    """Depth at the site in the year of return period ``t``: the transfer at the hazard level.
    Below the curve's first return period the level is below its lowest point: depth 0 when the
    site is dry there, else NaN; beyond its last, or above the ladder's top, NaN."""
    if t < cv.return_period_y[0]:
        lowest = float(cv.levels_shifted_m[0])
        return 0.0 if lowest <= tr.top_m and tr.depth(lowest) == 0 else math.nan
    level = cv.level(t)
    if math.isnan(level):
        return math.nan
    if level > tr.top_m:
        if level - tr.top_m > _EPS_LEVEL_M:
            return math.nan
        level = tr.top_m
    return tr.depth(level)


def curve_end(tr: Transfer, cv: HazardCurve, cap_y: float) -> tuple[float, list[str], list[str]]:
    """``T_end``, the bounds that bind it, and flags."""
    t_last = float(cv.return_period_y[-1])
    t_reach = min(cap_y, t_last)
    flags: list[str] = []
    t_top = math.inf
    if cv.level(t_reach) > tr.top_m:
        t_top = cv.return_period(tr.top_m)
        if math.isnan(t_top):
            flags.append(
                f"top of the ladder ({tr.top_m:g} m) is below the hazard curve's lowest level "
                f"({float(cv.levels_shifted_m[0]):.3f} m): no year can be read"
            )
            t_top = float(cv.return_period_y[0])
    t_end = min(t_reach, t_top)
    bounds = []
    if cap_y <= t_last and cap_y <= t_top:
        bounds.append(BOUND_CAP)
    if t_last < cap_y and t_last <= t_top:
        bounds.append(BOUND_CURVE)
    if t_top < math.inf and t_top <= t_reach:
        bounds.append(BOUND_LADDER)
    return float(t_end), bounds, flags


def _grid(t_lo: float, t_hi: float, extra: list[float]) -> np.ndarray:
    n = max(2, math.ceil(PER_DECADE * math.log10(t_hi / t_lo)) + 1)
    ts = np.concatenate([np.logspace(math.log10(t_lo), math.log10(t_hi), n), extra, [t_hi]])
    ts = np.sort(ts[(ts > t_lo) & (ts <= t_hi)])
    keep = np.concatenate([[True], np.diff(ts) > 1e-12 * ts[1:]])
    return ts[keep]


def depth_curve(
    tr: Transfer,
    cv: HazardCurve,
    *,
    site: str,
    case: str,
    hazard_source: str,
    transfer_source: str,
    name: str = "",
    cap_y: float | None = None,
) -> DepthCurve:
    cap = hazard.cap_years() if cap_y is None else float(cap_y)
    t_end, bounds, flags = curve_end(tr, cv, cap)
    level_end = float(min(cv.level(t_end), tr.top_m))
    base = {
        "site": site,
        "name": name or SITES.get(site, site),
        "case": case,
        "hazard_source": hazard_source,
        "transfer_source": transfer_source,
        "design_level_m": tr.design_level_m,
        "t_end_y": t_end,
        "end_bound": bounds,
        "level_end_m": level_end,
    }
    l_wet = tr.wetting_level()
    lowest = float(cv.levels_shifted_m[0])
    notes = [
        "years rarer than the end of the curve are not estimated; in the loss they count at the "
        "depth of the curve's end (a lower bound)"
    ]
    if flags or (l_wet is not None and l_wet < lowest):
        if l_wet is not None and l_wet < lowest:
            flags.append(
                f"wetting level {l_wet:.3f} m is below the hazard curve's lowest level "
                f"{lowest:.3f} m (T = {cv.return_period_y[0]:g} y): not converted to a "
                "probability without extrapolating; no number"
            )
        return DepthCurve(
            **base,
            status=STATUS_FLAG,
            wetting_level_m=l_wet,
            t_wet_y=None,
            p_wet=None,
            p_wet_below=None,
            depths={t: None for t in RETURN_PERIODS},
            flags=flags,
            notes=notes,
        )
    u_end = 1.0 - 1.0 / t_end
    depths: dict[int, float | None] = {t: (0.0 if t <= t_end else None) for t in RETURN_PERIODS}
    if l_wet is None or l_wet >= level_end:
        why = (
            "dry on the whole ladder"
            if l_wet is None
            else (f"wetting level {l_wet:.3f} m lies above the level at the curve's end")
        )
        return DepthCurve(
            **base,
            status=STATUS_DRY,
            wetting_level_m=l_wet,
            t_wet_y=None,
            p_wet=None,
            p_wet_below=1.0 / t_end,
            depths=depths,
            probabilities=[0.0, u_end],
            values=[0.0, 0.0],
            notes=[f"dry to the end of the curve ({t_end:,.0f} years): {why}", *notes],
        )
    t_wet = float(cv.return_period(l_wet))
    p_wet = float(cv.exceedance(l_wet))
    p_dry = 1.0 - p_wet
    jump = tr.depth(min(l_wet + 1e-9, tr.top_m)) > _JUMP_M
    probs, values = [0.0], [0.0]
    if p_dry > 2 * crc_load.STEP_GAP:
        probs.append(p_dry)
        values.append(0.0)
    start = p_dry
    if jump:
        u = p_dry + crc_load.STEP_GAP
        probs.append(u)
        values.append(exact_depth(tr, cv, 1.0 / (1.0 - u)))
        start = u + crc_load.STEP_GAP
    t_lo = 1.0 / (1.0 - start) if start > 0 else 1.0
    knots = [float(t) for t in cv.return_period_y if t_wet < t < t_end]
    knots += [
        float(cv.return_period(p)) for p in tr.peaks if l_wet < p < level_end and cv.covers_level(p)
    ]
    for t in _grid(max(t_lo, t_wet), t_end, knots):
        u = 1.0 - 1.0 / t
        if u <= probs[-1]:
            continue
        probs.append(float(u))
        values.append(exact_depth(tr, cv, float(t)))
    vals = np.array(values)
    if np.any(~np.isfinite(vals)) or np.any(np.diff(vals) < -1e-12):
        raise ValueError(f"{site} {case} {hazard_source}: depth not finite or falling with T")
    for t in RETURN_PERIODS:
        if t <= t_end:
            depths[t] = 0.0 if t <= t_wet else exact_depth(tr, cv, t)
    return DepthCurve(
        **base,
        status=STATUS_WET,
        wetting_level_m=float(l_wet),
        t_wet_y=t_wet,
        p_wet=p_wet,
        p_wet_below=None,
        depths=depths,
        probabilities=probs,
        values=[float(v) for v in vals],
        jump=bool(jump),
        notes=notes,
    )


# --- CRC ---------------------------------------------------------------------------------------


def crc_curve(dc: DepthCurve):
    """The depth-frequency curve as CRC's ``QuantileCurve``; None for a flagged combination."""
    if dc.status == STATUS_FLAG:
        return None
    return coastal_crc.quantile_curve(dc.probabilities, dc.values)


def law(dc: DepthCurve):
    """The completed CRC distribution of the year's depth; None for a flagged combination."""
    curve = crc_curve(dc)
    return None if curve is None else coastal_crc.completed(curve)


def out_of_service(dc: DepthCurve, threshold_m: float, raise_m: float = 0.0) -> dict[str, Any]:
    """Annual probability that the depth the equipment sees exceeds ``threshold_m``; with the
    equipment raised by ``raise_m`` it sees depth - raise_m. CRC's exceedance of the completed
    curve; where the depth at the curve's end does not pass the threshold the probability is
    only bounded (``below``: less than 1 / T_end)."""
    x = threshold_m + raise_m
    if dc.status == STATUS_FLAG:
        return {"p": None, "below": None, "note": "flagged"}
    if dc.status == STATUS_DRY or dc.values[-1] <= x:
        return {
            "p": None,
            "below": 1.0 / dc.t_end_y,
            "note": f"below 1/{dc.t_end_y:,.0f} inside the curve; not estimated beyond it",
        }
    return {"p": coastal_crc.exceedance(law(dc), x), "below": None, "note": ""}


# --- the committed data --------------------------------------------------------------------------


def _rungs(path: Path) -> dict[str, dict[str, set[float]]]:
    out: dict[str, dict[str, set[float]]] = {}
    with Path(path).open(newline="") as handle:
        for row in csv.DictReader(handle):
            out.setdefault(row["source"], {}).setdefault(row["LocNumber"], set()).add(
                float(row["peak_m"])
            )
    return out


def choose_source(path: Path) -> tuple[str, str]:
    """ "sfincs" when every site of the solver's ladder has at least the rungs of the plan's cut
    line (2.0, 3.0, 3.5, 4.0, 5.0 m), else "bathtub"; with the label printed on every output."""
    rungs = _rungs(path)
    solver = rungs.get("sfincs", {})
    if solver and all(set(SOLVER_RUNGS) <= r for r in solver.values()):
        common = sorted(set.intersection(*solver.values()))
        return "sfincs", (
            f"transfer function: SFINCS ladder ({len(common)} of {len(boundary.LADDER_M)} rungs: "
            f"{', '.join(f'{p:g}' for p in common)} m)"
        )
    return "bathtub", SOURCE_LABELS["bathtub"]


def cases(site: str, tr: Transfer) -> dict[str, Transfer]:
    out = {"unprotected": tr}
    if site in DESIGN_LEVELS:
        out["protected"] = tr.protected(DESIGN_LEVELS[site])
    return out


def build_all(path: Path, band: hazard.HazardBand, source: str | None = None) -> list[DepthCurve]:
    """Every site x case x hazard source of the study from the committed transfer table."""
    source = choose_source(path)[0] if source is None else source
    transfers = sites.load_transfers(path, source)
    out = []
    for site, name in SITES.items():
        for case, tr in cases(site, transfers[site]).items():
            for key, cv in band.curves.items():
                out.append(
                    depth_curve(
                        tr,
                        cv,
                        site=site,
                        case=case,
                        hazard_source=key,
                        transfer_source=source,
                        name=name,
                        cap_y=band.cap_y,
                    )
                )
    return out


def write(
    curves: list[DepthCurve],
    path: Path,
    *,
    transfer_label: str,
    extras: list[dict[str, Any]] | None = None,
    **meta: Any,
) -> None:
    """``extras``: one dict per curve (same order), merged into its document."""
    extras = extras or [{} for _ in curves]
    write_json_atomic(
        path,
        {
            "transfer_function": transfer_label,
            "return_periods_y": list(RETURN_PERIODS),
            "design_level_m": DESIGN_LEVEL_M,
            "design_level_note": (
                f"+{DESIGN_LEVEL_FT} ft NAVD88 x 0.3048 = {DESIGN_LEVEL_M} m exactly (the "
                "requirement rounds it to 4.27 m)"
            ),
            **meta,
            "curves": [c.document() | x for c, x in zip(curves, extras, strict=True)],
        },
        indent=1,
        sort_keys=True,
    )
