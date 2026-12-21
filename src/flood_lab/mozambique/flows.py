"""Daily flow series of Mozambique stage M7: annual maxima, event peaks, continuity, comparisons.

Pure functions on (days, flows) pairs; no network and no 2026 truth. The fit of return levels is
in ``flood_lab.risk.flow_frequency`` (only ``risk/`` and ``sources/`` may import crc-framework).

- Annual maxima are taken per water year, 1 October to 30 September, labelled by the year in
  which it ends (the Limpopo's floods fall from November to April, so a water year holds one wet
  season). A water year counts only when every day of its season (``SEASON``, 1 November to 30
  April) has a finite flow; the maximum is taken over the whole water year.
- An event peak is the largest daily flow inside a window of days.
- A comparison of a modelled peak with a reported one gives the ratio and the days between the
  modelled date and the reported window (0 inside it), and flags the plan's fallback (M7): more
  than 5 days, or a factor of 2 either way.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np

#: first and last (month, day) of the flood season that a counted water year must cover fully
SEASON = ((11, 1), (4, 30))
#: the plan's fallback (M7): a modelled peak this many days outside the reported window, or
FALLBACK_DAYS = 5
#: off by this factor either way, stops that part and goes to the owner
FALLBACK_FACTOR = 2.0


@dataclass(frozen=True)
class Series:
    """A daily flow series (m³/s); NaN where the source has no value."""

    days: tuple[date, ...]
    flows: np.ndarray

    def __post_init__(self) -> None:
        if len(self.days) != len(self.flows):
            raise ValueError("one flow per day")

    def window(self, start: date, end: date) -> Series:
        keep = [i for i, d in enumerate(self.days) if start <= d <= end]
        return Series(tuple(self.days[i] for i in keep), self.flows[keep])

    @property
    def first(self) -> date:
        return self.days[0]

    @property
    def last(self) -> date:
        return self.days[-1]


def series(days: Iterable[date], flows: Iterable[float | None]) -> Series:
    d = tuple(days)
    f = np.array([math.nan if v is None else float(v) for v in flows], dtype=float)
    order = np.argsort(np.array([x.toordinal() for x in d]), kind="stable")
    return Series(tuple(d[i] for i in order), f[order])


def read_csv(path: Path, column: int = 1) -> Series:
    """A CSV with a header and an ISO date (or datetime) in the first column."""
    days, flows = [], []
    with path.open(encoding="utf-8") as fh:
        rows = csv.reader(fh)
        next(rows)
        for row in rows:
            days.append(date.fromisoformat(row[0][:10]))
            flows.append(float(row[column]) if row[column] not in ("", "nan", "None") else None)
    return series(days, flows)


def water_year(d: date) -> int:
    return d.year + 1 if d.month >= 10 else d.year


def _season_days(wy: int) -> list[date]:
    (m0, d0), (m1, d1) = SEASON
    start = date(wy - 1, m0, d0)
    end = date(wy, m1, d1)
    return [start + timedelta(n) for n in range((end - start).days + 1)]


def annual_maxima(s: Series) -> dict[int, tuple[float, date]]:
    """Maximum flow and its day per counted water year (module docstring)."""
    by_day = {d: v for d, v in zip(s.days, s.flows, strict=True)}
    years = sorted({water_year(d) for d in s.days})
    out: dict[int, tuple[float, date]] = {}
    for wy in years:
        season = _season_days(wy)
        if not all(d in by_day and math.isfinite(by_day[d]) for d in season):
            continue
        start, end = date(wy - 1, 10, 1), date(wy, 9, 30)
        best = max(
            ((v, d) for d, v in by_day.items() if start <= d <= end and math.isfinite(v)),
            key=lambda p: p[0],
        )
        out[wy] = (float(best[0]), best[1])
    return out


def maxima_in_season_share(maxima: dict[int, tuple[float, date]]) -> float:
    """Share of annual maxima that fall inside the season (a check on the water-year rule)."""
    if not maxima:
        return math.nan
    season = [d for _, d in maxima.values() if d.month >= SEASON[0][0] or d.month <= SEASON[1][0]]
    return len(season) / len(maxima)


def peak(s: Series, start: date, end: date) -> tuple[float, date] | None:
    """The largest finite flow in ``start``..``end`` and its day; None when there is none."""
    w = s.window(start, end)
    ok = np.isfinite(w.flows)
    if not ok.any():
        return None
    i = int(np.nanargmax(np.where(ok, w.flows, -np.inf)))
    return float(w.flows[i]), w.days[i]


def continuity(s: Series) -> dict[str, Any]:
    """Days missing between the first and last day, non-finite and negative flows."""
    span = (s.last - s.first).days + 1
    return {
        "first": str(s.first),
        "last": str(s.last),
        "days": len(s.days),
        "missing_days": span - len(set(s.days)),
        "nonfinite": int((~np.isfinite(s.flows)).sum()),
        "negative": int((s.flows < 0).sum()),
    }


def days_outside(day: date, start: date, end: date) -> int:
    """Days from ``day`` to the window ``start``..``end``: 0 inside, negative before, positive
    after."""
    if day < start:
        return (day - start).days
    if day > end:
        return (day - end).days
    return 0


def compare(
    modelled: float,
    modelled_day: date | None,
    reported: float | None,
    window: tuple[date, date] | None,
) -> dict[str, Any]:
    """Ratio modelled/reported, days outside the reported window, and the fallback flags."""
    ratio = modelled / reported if reported else None
    off = days_outside(modelled_day, *window) if (modelled_day and window) else None
    return {
        "ratio": None if ratio is None else round(ratio, 3),
        "days_outside": off,
        "factor_flag": None
        if ratio is None
        else not (1 / FALLBACK_FACTOR <= ratio <= FALLBACK_FACTOR),
        "days_flag": None if off is None else abs(off) > FALLBACK_DAYS,
    }


def gringorten(values: Sequence[float]) -> list[tuple[float, float]]:
    """(return period in years, value) of each annual maximum, Gringorten plotting positions."""
    v = sorted(values, reverse=True)
    n = len(v)
    return [((n + 0.12) / (i + 1 - 0.44), x) for i, x in enumerate(v)]


def volume_km3(times_h: Sequence[float], flows: Sequence[float]) -> float:
    """Volume under a hydrograph given at hours ``times_h`` (trapezoid), in km³."""
    t = np.asarray(times_h, float) * 3600.0
    q = np.asarray(flows, float)
    return float(np.sum((q[1:] + q[:-1]) / 2 * np.diff(t)) / 1e9)
