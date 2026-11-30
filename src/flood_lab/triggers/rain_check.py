"""Rain-source check for the two storms (F8, Yuri 2026-11-29): AORC against the replays' MRMS radar.

    uv run --extra flood --extra emulator python -m flood_lab.triggers.rain_check

On 2023-09-29 the emulator on AORC rain floods the study area little while the solver replay on
MRMS radar rain floods it widely. Without running the solver, this separates the two causes:

1. **The rain fields.** For each storm, AORC v1.1 and MRMS (MultiSensor QPE 01H Pass2, the
   replays' source, ``f3/mrms/<storm>.nc``, 0.01 degree, hour-ending stamps) are put on the solver's
   9 x 9 forcing pixels the same way: for each forcing pixel centre the nearest source pixel in
   latitude and longitude (HydroMT's rule, used for the catalogue's AORC rain). Totals, the peak
   hour and its time, of the square mean and of the study-area mean (index (d)), over the hours
   the MRMS file covers.
2. **The emulator on MRMS rain.** The F9 v3 model (as in ``emulated_days``) is given the MRMS rain
   prepared exactly as a candidate day's AORC rain: the 3 hours with the largest square-mean
   total, the same scalars (the storm-centre offset is the AORC one for those hours, since the
   MRMS copy covers only the city; stated), the same analogue input. Whether the storm lies
   inside the training range is checked on the two scalars the analogue uses (square-mean total
   and peak hour) against the 105 training storms; outside it the emulator extrapolates.
3. **The split.** For index (a), with R = solver replay on MRMS (all hours), E_M = emulator on
   MRMS (3 hours), E_A = emulator on AORC (3 hours): the gap R - E_A is the sum of the rain-data
   part E_M - E_A and the emulator part R - E_M (which also holds the hours outside the 3-hour
   window). Shares are reported only when both parts have the sign of the gap; otherwise the
   check says they cannot be separated.

Writes ``f8/rain_check/`` (emulated grids) in the cache and returns the numbers; the check script
draws the figure.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import cache
from flood_lab.emulator import predict as pd_
from flood_lab.emulator import train as tr
from flood_lab.hazard import base
from flood_lab.triggers import days as dy
from flood_lab.triggers import emulated_days as ed
from flood_lab.triggers import indices as ix
from flood_lab.triggers import years as yr

OUT = "f8/rain_check"
STORMS = {"2023-09-29": "sep29_2023", "2021-09-01": "ida_2021"}


def mrms_hourly(root: Path, geo: yr.Geometry, storm: str) -> pd.DataFrame:
    """MRMS hourly at the forcing pixels (columns in the forcing's flat order), hour-end stamps."""
    import xarray as xr

    lon, lat = dy.forcing_pixels_lonlat(geo)
    with xr.open_dataset(root / "f3" / "mrms" / f"{storm}.nc") as d:
        la, lo = d["lat"].values, d["lon"].values
        iy = np.abs(lat[:, None] - la[None, :]).argmin(axis=1)
        ixx = np.abs(lon[:, None] - lo[None, :]).argmin(axis=1)
        p = d["precip"].values.astype("float64")
        times = pd.DatetimeIndex(d["time"].values)
    vals = p[:, iy, ixx]
    if np.isnan(vals).any():
        raise ValueError(f"{storm}: MRMS has missing values at the forcing pixels")
    return pd.DataFrame(vals, index=times)


def describe(hourly: pd.DataFrame, geo: yr.Geometry) -> dict:
    sq_w = ed.square_weights(geo)
    sq = pd.Series(hourly.to_numpy() @ sq_w, index=hourly.index)
    sa = pd.Series(hourly.to_numpy() @ geo.pixel_w, index=hourly.index)
    tot = hourly.sum(axis=0).to_numpy()

    def ny(t):
        return str(pd.Timestamp(t).tz_localize("UTC").tz_convert(dy.domain.TIMEZONE))

    return {
        "hours": int(len(hourly)),
        "first_hour_end_utc": str(hourly.index[0]),
        "last_hour_end_utc": str(hourly.index[-1]),
        "square_total_mm": float(sq.sum()),
        "square_peak_hour_mm": float(sq.max()),
        "study_area_total_mm": float(sa.sum()),
        "study_area_peak_hour_mm": float(sa.max()),
        "study_area_peak_hour_end_ny": ny(sa.idxmax()),
        "pixel_max_total_mm": float(tot.max()),
        "pixel_min_total_mm": float(tot.min()),
        "pixel_peak_hour_mm": float(hourly.to_numpy().max()),
        "pixel_totals_mm": tot.reshape(len(geo.forcing_y), len(geo.forcing_x)).round(2).tolist(),
        "study_area_hourly_mm": [round(float(v), 3) for v in sa.to_numpy()],
        "hour_ends_utc": [str(t) for t in hourly.index],
    }


def inputs_from(root: Path, geo: yr.Geometry, hourly: pd.DataFrame, centre_hourly: pd.DataFrame):
    """One storm's emulator inputs from an hourly frame at the forcing pixels (``ed.day_inputs``
    logic on a window of the given frame); the centre offset is read from AORC (``centre_hourly``
    is only used for its stamps)."""
    from flood_lab.emulator import dataset as ds

    sq_w = ed.square_weights(geo)
    mean = pd.Series(hourly.to_numpy() @ sq_w, index=hourly.index)
    three = mean.rolling(ed.HOURS).sum()
    end = three.idxmax()
    k = hourly.index.get_loc(end)
    stamps = hourly.index[max(0, k - ed.HOURS + 1) : k + 1]
    ny_, nx_ = len(geo.forcing_y), len(geo.forcing_x)
    block = hourly.loc[stamps].to_numpy().reshape(len(stamps), ny_, nx_)
    m = block.reshape(len(stamps), -1) @ sq_w
    east, north = ed.centre_offset_km(root, stamps)
    sc = [m.sum(), m.max(), m.sum(), float((m >= ds.WET_HOUR_MM).sum()), east, north]
    f = np.zeros((1, ed.HOURS, ny_, nx_), dtype="float32")
    f[0, : len(stamps)] = block
    return f, np.array([sc], "float32"), [str(t) for t in stamps]


def run(device: str = "cpu", threads: int = 4) -> dict:
    import torch

    torch.set_num_threads(threads)
    root = cache.root()
    out = root / OUT
    out.mkdir(parents=True, exist_ok=True)
    geo = yr.Geometry(root)
    aorc = dy.hourly_rain(root, geo)
    net, threshold, m = ed.load_v3(device)
    data = tr.Data(root)
    pool = data.scalars[[r - 1 for r in data.pool_ranks], :2]
    catalogue_n = len(data.scalars)
    result: dict = {"model": m["file"], "sha256": m["sha256"], "storms": {}}
    solver = base.SolverHazard()
    for day, storm in STORMS.items():
        mr = mrms_hourly(root, geo, storm)
        ao = aorc.loc[mr.index[0] : mr.index[-1]]
        row = {"mrms": describe(mr, geo), "aorc": describe(ao, geo)}
        f, sc, stamps = inputs_from(root, geo, mr, ao)
        base_n = catalogue_n
        data.forcing = np.concatenate([data.forcing[:base_n], f])
        data.scalars = np.concatenate([data.scalars[:base_n], sc])
        data.bank = "rain check"
        data._fields.clear()
        path = out / f"{day}_mrms.npz"
        if not path.exists():
            res = pd_.ensemble(
                [net], data.inputs(base_n + 1), device, ed.DROPOUT_SAMPLES, threshold
            )
            np.savez_compressed(path, h=res["h"].astype("float16"))
        with np.load(path) as z:
            d_m = yr.emulated_depth_from_h(geo, z["h"].astype("float64"))
        d_a = ed.depth(root, geo, day)
        d_r, _ = solver.depth(dy.REPLAYS[day])

        def idx(d):
            z0 = np.zeros((1, geo.pixel_w.size))
            g = ix.all_indices(d, geo.read, geo.sensor_idx, z0, geo.pixel_w)
            return {k: g[k] for k in ("a_share", "b_largest_m2", "c_sensors")}

        r_, em, ea = idx(d_r), idx(d_m), (idx(d_a) if d_a is not None else None)
        row["indices"] = {"replay_solver_mrms": r_, "emulator_mrms": em, "emulator_aorc": ea}
        row["mrms_window_utc"] = stamps
        row["mrms_scalars"] = {
            "square_total_mm_3h": float(sc[0, 0]),
            "square_peak_hour_mm": float(sc[0, 1]),
        }
        row["training_range"] = {
            "total_mm": [float(pool[:, 0].min()), float(pool[:, 0].max())],
            "peak_hour_mm": [float(pool[:, 1].min()), float(pool[:, 1].max())],
            "inside": bool(
                pool[:, 0].min() <= sc[0, 0] <= pool[:, 0].max()
                and pool[:, 1].min() <= sc[0, 1] <= pool[:, 1].max()
            ),
        }
        if ea is not None:
            gap = r_["a_share"] - ea["a_share"]
            rain_part = em["a_share"] - ea["a_share"]
            emu_part = r_["a_share"] - em["a_share"]
            same_sign = gap != 0 and rain_part * gap >= 0 and emu_part * gap >= 0
            row["split_a_share"] = {
                "gap_replay_minus_emulator_aorc": gap,
                "rain_data_part": rain_part,
                "emulator_part": emu_part,
                "rain_share": rain_part / gap if same_sign else None,
                "emulator_share": emu_part / gap if same_sign else None,
                "separable": bool(same_sign),
            }
        result["storms"][day] = row
    (out / "result.json").write_text(json.dumps(result, indent=1, default=float) + "\n")
    return result


def main() -> int:
    r = run()
    for day, row in r["storms"].items():
        print(day, json.dumps({k: row[k] for k in ("indices", "training_range", "mrms_scalars")}))
        print(" split", row.get("split_a_share"))
        for p in ("aorc", "mrms"):
            d = row[p]
            print(
                f" {p}: square {d['square_total_mm']:.1f} / {d['square_peak_hour_mm']:.1f} mm; "
                f"study area {d['study_area_total_mm']:.1f} / {d['study_area_peak_hour_mm']:.1f} "
                f"mm at {d['study_area_peak_hour_end_ny']}; "
                f"pixel peak {d['pixel_peak_hour_mm']:.1f}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
