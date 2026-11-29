"""AORC v1.1 hourly rain by New York day, read from the F4 cache (F8: FT1 (d), FT5, FT6).

The store is F4's regional copy of NOAA AORC v1.1 (``f4/aorc/store/<year>.zarr``, variable
``APCP_surface``, mm in the hour; facts ``rainfall-aorc``). Each stamp is the **end** of its hour
(facts ``rainfall-aorc``: "ending at the top of each hour"), so the hour stamped ``t`` covers
``(t - 1 h, t]``. An hour belongs to the New York calendar day that holds its midpoint,
``t - 30 min``, on the zone database's clock (requirements section 5).

Nothing here writes a file; every function reads only.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab.domain import TIMEZONE

STORE = "f4/aorc/store"
VARIABLE = "APCP_surface"
#: AORC v1.1 ends on 2025-12-31 (requirements section 14, FH5/FT5 row)
FIRST_YEAR, LAST_YEAR = 2002, 2025


def ny_day(stamps: Iterable) -> pd.Index:
    """The New York day (``YYYY-MM-DD``) of each hour given by its UTC end stamp."""
    t = pd.DatetimeIndex(pd.to_datetime(list(stamps))).tz_localize("UTC")
    mid = t - pd.Timedelta(minutes=30)
    return pd.Index(mid.tz_convert(TIMEZONE).strftime("%Y-%m-%d"))


def _open(root: Path, year: int):
    import xarray as xr

    path = root / STORE / f"{year}.zarr"
    if not path.exists():
        raise FileNotFoundError(f"no AORC store for {year} at {path}")
    return xr.open_zarr(path)[VARIABLE]


def pixel_index(root: Path, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Row and column of the nearest AORC pixel centre to each point (degrees)."""
    a = _open(root, LAST_YEAR)
    la = a["latitude"].values
    lo = a["longitude"].values
    iy = np.abs(np.asarray(lat, float)[..., None] - la).argmin(axis=-1)
    ix = np.abs(np.asarray(lon, float)[..., None] - lo).argmin(axis=-1)
    return iy, ix


def hourly_at(
    root: Path, rows: np.ndarray, cols: np.ndarray, first_year: int, last_year: int
) -> pd.DataFrame:
    """Hourly rain (mm) at the given pixels, one column per pixel, indexed by the UTC end stamp.

    The store's first stamp of a year (00:00 on 1 January) covers the last hour of the year
    before; hours are concatenated in stamp order, so a day is never split between stores.
    """
    rows = np.asarray(rows, int)
    cols = np.asarray(cols, int)
    r0, r1 = int(rows.min()), int(rows.max()) + 1
    c0, c1 = int(cols.min()), int(cols.max()) + 1
    parts = []
    for year in range(first_year, last_year + 1):
        a = _open(root, year)
        block = a.isel(latitude=slice(r0, r1), longitude=slice(c0, c1)).values.astype("float32")
        values = block[:, rows - r0, cols - c0]
        stamps = pd.DatetimeIndex(a["time"].values)
        ok = ~stamps.isna()
        parts.append(pd.DataFrame(values[ok], index=stamps[ok]))
    out = pd.concat(parts)
    out = out[~out.index.duplicated(keep="first")].sort_index()
    if (out < 0).to_numpy().any():
        raise ValueError("negative AORC rain")
    return out


def daily_max_hourly(hourly: pd.DataFrame) -> pd.DataFrame:
    """Largest hourly depth of each New York day, per column (mm in one hour)."""
    days = ny_day(hourly.index)
    return hourly.groupby(days.to_numpy()).max()


def daily_total(hourly: pd.DataFrame) -> pd.DataFrame:
    """Rain of each New York day, per column (mm)."""
    days = ny_day(hourly.index)
    return hourly.groupby(days.to_numpy()).sum()


def daily_max_hourly_at_points(
    root: Path,
    points: dict[str, tuple[float, float]],
    first_year: int = 2016,
    last_year: int = LAST_YEAR,
) -> pd.DataFrame:
    """Daily maximum hourly AORC rain at each named point ``{id: (lon, lat)}``, nearest pixel.

    Rows are New York days, columns the point ids. This is step 1 of the DELUGE claim-date rule
    (facts ``deluge-claim-date-rule``, ``rule_text``) evaluated at a claim's location.
    """
    ids = list(points)
    lon = np.array([points[i][0] for i in ids])
    lat = np.array([points[i][1] for i in ids])
    iy, ix = pixel_index(root, lon, lat)
    pix = sorted(set(zip(iy.tolist(), ix.tolist(), strict=True)))
    where = {p: k for k, p in enumerate(pix)}
    hourly = hourly_at(
        root, np.array([p[0] for p in pix]), np.array([p[1] for p in pix]), first_year, last_year
    )
    daily = daily_max_hourly(hourly)
    cols = [where[(int(a), int(b))] for a, b in zip(iy, ix, strict=True)]
    out = daily.iloc[:, cols]
    out.columns = ids
    return out
