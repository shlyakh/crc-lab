"""Candidate days (FT6) and the four indices on each real day (FT1, FT4, FT7).

**Rain.** AORC v1.1 hourly (``triggers.rain``) at the solver's forcing pixels: for each forcing
pixel centre (EPSG:32618, ``f9/dataset/storms.npz``) the nearest AORC pixel, as HydroMT and F9's
dataset place them. The study-area mean of an hour weights the pixels as index (d) does
(``indices.area_pixel_weights``).

**Candidate day** (FT6) **[P]**: a complete New York day from 2016-01-01 to 2025-12-30 (AORC v1.1
ends 2025-12-31 UTC, so that New York day is not complete) on which some forcing pixel that
carries study-area weight has an hour of ``SCREEN_MM`` or more. 10 mm is the DELUGE threshold of
"heavy" hourly rain (facts ``deluge-claim-date-rule``, ``rule_text`` note), borrowed as the screen.
FT6 names a radar screen; AORC is used because it is the catalogue's own rainfall record, so index
(d) on a real day is read on the same footing as its trigger.

**Indices on a real day.**

* (d) the peak hour of the study-area mean AORC rain of that New York day.
* (a), (b) and the modelled (c) need a depth grid. For the two replayed storms it is the frozen
  solver replay of F3 (``ida_q30`` for 2021-09-01, ``sep_q30`` for 2023-09-29; MRMS rain, loss
  rate 30 mm/h). For every other candidate day no solver run exists; the grid is the **analogue**:
  the catalogue solver run nearest to the day in (largest 3-hour total, peak hour) of the
  study-area mean rain, distance in mm **[P]**, the reference F9 measured beside the emulator
  (CSI 0.609 at 0.1 m on held-out storms, against 0.614 for the emulator). It is a stand-in,
  not a model of that day's rain pattern; the analogue's own values are also given for the two
  storms, beside the replay.
* (c) observed: of the FloodNet sensors in the study area in service that day (not tidally
  influenced **[P]**), the share with an event starting that New York day with a peak at or above
  the index depth. No sensor in service: undefined (NaN).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import domain
from flood_lab.hazard import base
from flood_lab.sources import floodnet
from flood_lab.triggers import indices as ix
from flood_lab.triggers import rain
from flood_lab.triggers import years as yr

FIRST_DAY, LAST_DAY = "2016-01-01", "2025-12-30"
#: hourly rain at some study-area forcing pixel that makes a day a candidate, mm [P]
SCREEN_MM = 10.0
#: the two storms and their frozen solver replays (F3)
REPLAYS = {"2021-09-01": "ida_q30", "2023-09-29": "sep_q30"}
STORMS = {"2021-09-01": "Ida", "2023-09-29": "29 Sep 2023"}


def forcing_pixels_lonlat(geo: yr.Geometry) -> tuple[np.ndarray, np.ndarray]:
    from pyproj import Transformer

    gx, gy = np.meshgrid(geo.forcing_x, geo.forcing_y)
    lon, lat = Transformer.from_crs(domain.CRS, 4326, always_xy=True).transform(gx, gy)
    return lon.ravel(), lat.ravel()


def hourly_rain(root: Path, geo: yr.Geometry) -> pd.DataFrame:
    """AORC hourly at the forcing pixels (columns in the forcing's flat order), 2015-2025."""
    lon, lat = forcing_pixels_lonlat(geo)
    iy, ixx = rain.pixel_index(root, lon, lat)
    return rain.hourly_at(root, iy, ixx, 2015, rain.LAST_YEAR)


def day_rain(hourly: pd.DataFrame, pixel_w: np.ndarray) -> pd.DataFrame:
    """Per New York day: index (d), the largest 3-hour total of the study-area mean, the day's
    mean total, the largest hour at any study-area pixel, and the hours present."""
    mean = pd.Series(hourly.to_numpy() @ pixel_w, index=hourly.index)
    on = pixel_w > 0
    pix_max = pd.Series(hourly.to_numpy()[:, on].max(axis=1), index=hourly.index)
    three = mean.rolling(3, min_periods=1).sum()
    days = rain.ny_day(hourly.index).to_numpy()
    out = pd.DataFrame(
        {
            "d_peak_1h_mm": mean.groupby(days).max(),
            "peak_3h_mm": three.groupby(days).max(),
            "total_mm": mean.groupby(days).sum(),
            "pixel_peak_1h_mm": pix_max.groupby(days).max(),
            "hours": mean.groupby(days).size(),
        }
    )
    out.index.name = "day"
    return out


def candidates(daily: pd.DataFrame, screen_mm: float = SCREEN_MM) -> pd.DataFrame:
    d = daily[(daily.index >= FIRST_DAY) & (daily.index <= LAST_DAY) & (daily["hours"] >= 23)]
    return d[d["pixel_peak_1h_mm"] >= screen_mm].copy()


def run_rain(geo: yr.Geometry, labels: list[str]) -> pd.DataFrame:
    """Study-area mean largest 3-hour total and peak hour of each catalogue run (its forcing)."""
    z = np.load(geo.root / "f9" / "dataset" / "storms.npz")
    pos = {f"cat_r{r:04d}": k for k, r in enumerate(z["ranks"].tolist())}
    rows = []
    for x in labels:
        f = z["forcing"][pos[x]].reshape(z["forcing"].shape[1], -1).astype("float64")
        mean = f @ geo.pixel_w
        three = np.convolve(mean, np.ones(3), mode="valid").max() if len(mean) >= 3 else mean.sum()
        rows.append({"label": x, "peak_3h_mm": float(three), "d_peak_1h_mm": float(mean.max())})
    return pd.DataFrame(rows).set_index("label")


def analogue(day: pd.Series, runs: pd.DataFrame) -> tuple[str, float]:
    d = np.hypot(runs["peak_3h_mm"] - day["peak_3h_mm"], runs["d_peak_1h_mm"] - day["d_peak_1h_mm"])
    k = int(np.argmin(d.to_numpy()))
    return str(runs.index[k]), float(d.iloc[k])


def observed_sensor_share(root: Path, days: list[str]) -> pd.DataFrame:
    """Index (c) as FloodNet recorded it, per day, with the sensors in service and recording."""
    table = floodnet.events(root / floodnet.EVENTS, root / floodnet.SENSORS)
    rows = []
    for day in days:
        s = yr.study_sensors(root, day)
        peak = table[table["local_day"] == day].groupby("sensor_id")["peak_depth_m"].max()
        p = s["sensor_id"].map(peak)
        n = len(s)
        rows.append(
            {
                "day": day,
                "sensors_in_service": n,
                "sensors_recording": int(p.notna().sum()),
                "sensors_above_depth": int((p >= ix.DEPTH_M).sum()),
                "c_sensors_observed": float((p >= ix.DEPTH_M).sum() / n) if n else np.nan,
            }
        )
    return pd.DataFrame(rows).set_index("day")


def day_indices(root: Path, geo: yr.Geometry, cand: pd.DataFrame, solver_years: pd.DataFrame):
    """The indices of every candidate day: (d) from AORC, (a) (b) (c-modelled) from the replay or
    the analogue run, (c) observed from FloodNet."""
    runs = run_rain(geo, solver_years["label"].tolist())
    by_label = solver_years.set_index("label")
    solver = base.SolverHazard()
    rows = []
    for day, r in cand.iterrows():
        lab, dist = analogue(r, runs)
        row = {
            "day": day,
            "d_peak_1h_mm": r["d_peak_1h_mm"],
            "peak_3h_mm": r["peak_3h_mm"],
            "total_mm": r["total_mm"],
            "pixel_peak_1h_mm": r["pixel_peak_1h_mm"],
            "analogue_run": lab,
            "analogue_distance_mm": dist,
            "depth_from": "analogue",
        }
        for k in ("a_share", "b_largest_m2", "c_sensors"):
            row[f"{k}_analogue"] = float(by_label.loc[lab, k])
            row[k] = float(by_label.loc[lab, k])
        if day in REPLAYS:
            depth, _ = solver.depth(REPLAYS[day])
            got = ix.all_indices(
                depth, geo.read, geo.sensor_idx, np.zeros((1, geo.pixel_w.size)), geo.pixel_w
            )
            for k in ("a_share", "b_largest_m2", "c_sensors"):
                row[k] = got[k]
            row["depth_from"] = f"solver replay {REPLAYS[day]}"
        rows.append(row)
    out = pd.DataFrame(rows).set_index("day")
    # second column (CH-36): the F9 emulator on the day's own AORC rain, where predicted
    from flood_lab.triggers import emulated_days as ed

    for k in ("a_share", "b_largest_m2", "c_sensors"):
        out[f"{k}_emulated"] = np.nan
        out[f"{k}_emulated_on_aorc"] = np.nan
    for day in out.index:
        d = ed.depth(root, geo, day)
        if d is None:
            continue
        got = ix.all_indices(
            d, geo.read, geo.sensor_idx, np.zeros((1, geo.pixel_w.size)), geo.pixel_w
        )
        for k in ("a_share", "b_largest_m2", "c_sensors"):
            out.loc[day, f"{k}_emulated_on_aorc"] = got[k]
            # the two storms keep their solver replays in this column too (CH-36)
            out.loc[day, f"{k}_emulated"] = out.loc[day, k] if day in REPLAYS else got[k]
    obs = observed_sensor_share(root, out.index.tolist())
    return out.join(obs)
