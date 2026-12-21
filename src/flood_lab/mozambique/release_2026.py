"""Massingir release cases for January 2026: the Elefantes branch of stage M7 (FR-13, plan step 3).

No gauged release series has been published. Each case is a hydrograph through the points that
officials and press reported, with a peak on 15 to 16 January at 10,000 (low), 14,000 (central)
or 17,000 m³/s (high), and 15,000 m³/s as an optional sensitivity case. Every case is tagged
"inferred from official statements" (requirements section 6); each point keeps its own source
and tag below ([S] read at the primary text in ``docs/research/mozambique-massingir-releases-
checked.md``, [L] a lead from the Deep Research report, [I] the report's or this module's
inference, [P] a placeholder chosen here).

Shape rules (plan step 3): rise from about 1,000 m³/s on 12 Jan to about 8,000 on 14 Jan, the
peak, 5,000 on 18 Jan, 6,500 on 19 Jan, about 3,000 on 21 Jan, then 1,000 to 3,000 to month-end.
No case holds its peak: the peak is one instant, and flow is linear in time between points.

This module reads no truth and writes nothing; it is a hold-out module (``holdout``) because it
carries 2026 statements.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

from flood_lab.mozambique import flows

CHECKED = "docs/research/mozambique-massingir-releases-checked.md"
REPORT = "docs/research/deep-research/mozambique-massingir-releases-2026-12-15.md"
TAG = "inferred from official statements"
STEP_H = 3


@dataclass(frozen=True)
class Anchor:
    when: datetime
    flow: float | None  # None: the case's peak
    tag: str
    source: str


def _t(day: int, hour: int = 12) -> datetime:
    return datetime(2026, 1, day, hour, tzinfo=UTC)


ANCHORS = (
    Anchor(
        _t(12),
        1000.0,
        "I",
        f"start of the rise, 'about 1,000 m³/s on 12 January' (the report's shape, {REPORT}, "
        "Recommendations; not a reported release)",
    ),
    Anchor(
        _t(14),
        8000.0,
        "S",
        "8,000 m³/s on Wednesday 14 Jan, reservoir 91 % full, six gates (ARA-Sul via Rádio "
        "Moçambique, 15 Jan 2026: 'forçando descargas de oito mil metros cúbicos por segundo'; "
        "checked at source in docs/research/mozambique-m7-research-checked.md R1-26)",
    ),
    Anchor(
        _t(16, 0),
        None,
        "P",
        "the peak instant: the middle of the reported window 15 to 16 Jan (as M6's peak "
        "reference); the release dates are not stated to the hour",
    ),
    Anchor(
        _t(18),
        5000.0,
        "L",
        f"5,000 m³/s on 18 Jan (Gaza governor; {CHECKED} item 11, a lead)",
    ),
    Anchor(
        _t(19),
        6500.0,
        "L",
        f"6,500 m³/s on 19 Jan, a rebound (Gaza governor; {CHECKED} item 11, a lead)",
    ),
    Anchor(
        _t(21),
        3000.0,
        "S",
        f"cut to 'aproximadamente três mil' by 21 Jan (DNGRH via AIM; {CHECKED} item 5)",
    ),
    Anchor(
        datetime(2026, 2, 1, 0, tzinfo=UTC),
        2000.0,
        "P",
        "month-end: the middle of the reported 1,000 to 3,000 m³/s (the report's shape); no "
        "value is reported",
    ),
)

CASES = {
    "low": (
        10000.0,
        "S",
        f"minister Fernando Rafael, 15 Jan: 'cerca de 10 mil' ({CHECKED} item 2)",
    ),
    "central": (
        14000.0,
        "S",
        f"DNGRH, 21 Jan: 'cerca de 14 mil ... nos últimos oito dias' ({CHECKED} item 5)",
    ),
    "high": (
        17000.0,
        "S",
        f"STV via AIM, 16 Jan: 'from 10,000 to 17,000' ({CHECKED} item 4); at the edge of the "
        "outflow possible at 127.0 to 127.5 m (item 10, the report's inference)",
    ),
    "sensitivity_15000": (
        15000.0,
        "S",
        f"DNGRH via INGD, 15 Jan: '15 mil metros cúbicos' ({CHECKED} item 1); optional run",
    ),
}
#: reservoir capacity for the volume comparison; a lead, never a model input
RESERVOIR_MM3 = (2844.0, "L", f"AfDB appraisal 2018 via {REPORT} (PCR gives 2,480 Mm³)")


def hydrograph(case: str, step_h: int = STEP_H) -> tuple[list[datetime], list[float]]:
    """Times (UTC, every ``step_h`` hours from the first anchor to the last) and flows."""
    peak = CASES[case][0]
    t0 = ANCHORS[0].when
    hours = [(a.when - t0).total_seconds() / 3600 for a in ANCHORS]
    values = [peak if a.flow is None else a.flow for a in ANCHORS]
    grid = np.arange(0, hours[-1] + 1e-9, step_h)
    q = np.interp(grid, hours, values)
    return [t0 + timedelta(hours=float(h)) for h in grid], [float(x) for x in q]


def summary(case: str) -> dict[str, Any]:
    times, q = hydrograph(case)
    t0 = times[0]
    hours = [(t - t0).total_seconds() / 3600 for t in times]
    i = int(np.argmax(q))
    above = [t for t, x in zip(times, q, strict=True) if x >= 0.9 * q[i]]
    vol = flows.volume_km3(hours, q)
    return {
        "case": case,
        "peak_m3s": q[i],
        "peak_utc": times[i].strftime("%Y-%m-%dT%H:%MZ"),
        "steps_at_peak": sum(1 for x in q if x == q[i]),
        "hours_at_or_above_90pct_of_peak": (len(above) - 1) * STEP_H if above else 0,
        "volume_km3": round(vol, 3),
        "volume_over_reservoir_capacity": round(vol * 1000 / RESERVOIR_MM3[0], 2),
        "first_utc": times[0].strftime("%Y-%m-%dT%H:%MZ"),
        "last_utc": times[-1].strftime("%Y-%m-%dT%H:%MZ"),
        "min_m3s": min(q),
        "steps": len(q),
        "tag": TAG,
        "peak_source": CASES[case][2],
    }


def daily_peak(case: str, day: int) -> float:
    """The largest flow of a case on a January day (UTC)."""
    times, q = hydrograph(case)
    return max(x for t, x in zip(times, q, strict=True) if t.day == day and t.month == 1)
