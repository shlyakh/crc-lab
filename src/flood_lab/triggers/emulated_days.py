"""The F9 emulator on the real candidate days (F8; CH-36 item 3). Needs PyTorch:

    uv run --extra flood --extra emulator python -m flood_lab.triggers.emulated_days

For each candidate day (``days.candidates``) the emulator is given the day's own AORC rain, cut and
described exactly as F9's dataset describes a synthetic year (``emulator.dataset.storms``):

* **Forcing**: the 3 hours of the day (New York day, AORC hour-ending stamps) with the largest
  3-hour total of the square-mean rain, at the solver's 9 x 9 forcing pixels (nearest AORC pixel to
  each forcing pixel centre, as HydroMT places them). The catalogue's storms are 3-hour storms,
  so the emulator never saw a longer one; rain outside the 3 hours is left out (stated).
* **Scalars**: square-mean total, peak hour, peak 3 hours, wet hours (square mean >= 1 mm) of the
  3 hours, and the storm-centre offset from the square's centre: the rain-weighted centroid of the
  AORC pixels of RainyDay's domain B (39.3-41.6 N, 75.6-71.8 W) whose 3-hour total is at least half
  the domain's largest (``dataset.CORE_SHARE``), as F9 computes it for a parent storm.
* **Model**: the F9 v3 model as recorded (``docs/flood/models/f9/``: weights
  ``f9/model/f9-emulator-v3.pt``, checked against the manifest's size and sha256), one member
  with 5 dropout passes and the wet threshold of ``threshold.json``, as F9's prediction
  ``f9/predict/eval``. The analogue input is the nearest training storm in square-mean total and
  peak hour (F9's pool), withheld in the held-out block as in F9.
* **Device**: CPU with a few threads by default, so that a training run on the GPU is not
  disturbed. Outputs go to ``f8/emulated_days/<day>.npz`` (``h`` float16, ``p``) beside
  ``info.json``; a day already predicted is not predicted again.

Known bias (F9): on held-out storms the emulated depths are about 3.5 cm shallow on average (bias
-0.035 m at solver-wet cells), and it is level with copying the nearest solver run (CSI 0.614
against 0.609 at 0.1 m). It is trained and tested in this neighbourhood only (FE5).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import cache
from flood_lab.emulator import dataset as ds
from flood_lab.emulator import predict as pd_
from flood_lab.emulator import train as tr
from flood_lab.emulator import weights as wt
from flood_lab.triggers import days as dy
from flood_lab.triggers import rain
from flood_lab.triggers import years as yr

OUT = "f8/emulated_days"
DOMAIN_B = (39.3, 41.6, -75.6, -71.8)  # south, north, west, east (F4 report, domain B)
DROPOUT_SAMPLES = 5
HOURS = 3


def square_weights(geo: yr.Geometry) -> np.ndarray:
    """Each forcing pixel's share of the square's cells (F9's square mean)."""
    n = len(geo.forcing_x) * len(geo.forcing_y)
    pw = np.bincount(geo.idx.ravel(), weights=geo.wts.ravel(), minlength=n)
    return pw / len(geo.idx)


def window(hourly: pd.DataFrame, day: str, sq_w: np.ndarray) -> pd.DatetimeIndex:
    """The 3 hour-ending stamps of the day with the largest square-mean 3-hour total."""
    days = rain.ny_day(hourly.index)
    sub = hourly[days.to_numpy() == day]
    mean = pd.Series(sub.to_numpy() @ sq_w, index=sub.index)
    three = mean.rolling(HOURS).sum()
    end = three.idxmax() if three.notna().any() else mean.idxmax()
    k = sub.index.get_loc(end)
    return sub.index[max(0, k - HOURS + 1) : k + 1]


def centre_offset_km(root: Path, stamps: pd.DatetimeIndex) -> tuple[float, float]:
    from pyproj import Transformer

    from flood_lab.domain import CRS, SQUARE

    s, n, w, e = DOMAIN_B
    total = None
    for year in sorted({t.year for t in stamps}):
        a = rain._open(root, year).sel(latitude=slice(s, n), longitude=slice(w, e))
        t_year = [t for t in stamps if t.year == year]
        block = a.sel(time=t_year).values.astype("float64")
        part = np.nansum(block, axis=0)
        total = part if total is None else total + part
        lat, lon = a["latitude"].values, a["longitude"].values
    core = total >= ds.CORE_SHARE * np.nanmax(total)
    wgt = np.where(core, total, 0.0)
    clat = float((wgt.sum(axis=1) * lat).sum() / wgt.sum())
    clon = float((wgt.sum(axis=0) * lon).sum() / wgt.sum())
    ex, ny = Transformer.from_crs(4326, CRS, always_xy=True).transform(clon, clat)
    cx, cy = (SQUARE[0] + SQUARE[2]) / 2, (SQUARE[1] + SQUARE[3]) / 2
    return (ex - cx) / 1000, (ny - cy) / 1000


def day_inputs(root: Path, geo: yr.Geometry, hourly: pd.DataFrame, days: list[str]) -> dict:
    sq_w = square_weights(geo)
    ny_, nx_ = len(geo.forcing_y), len(geo.forcing_x)
    forcing = np.zeros((len(days), HOURS, ny_, nx_), dtype="float32")
    scalars, windows = [], []
    for k, day in enumerate(days):
        stamps = window(hourly, day, sq_w)
        block = hourly.loc[stamps].to_numpy().reshape(len(stamps), ny_, nx_)
        forcing[k, : len(stamps)] = block
        mean = block.reshape(len(stamps), -1).astype("float64") @ sq_w
        three = np.convolve(mean, np.ones(3), mode="valid") if len(mean) >= 3 else [mean.sum()]
        east, north = centre_offset_km(root, stamps)
        scalars.append(
            [
                mean.sum(),
                mean.max(),
                np.max(three),
                float((mean >= ds.WET_HOUR_MM).sum()),
                east,
                north,
            ]
        )
        windows.append([str(t) for t in stamps])
    return {"forcing": forcing, "scalars": np.array(scalars, "float32"), "windows": windows}


def load_v3(device: str):
    import torch

    root = cache.root()
    m = wt.manifest()
    path = wt.cached(root, m)
    wt.verify(path, m)
    cfg = json.loads((wt.MODEL_DIR / "config.json").read_text())
    tr.ANALOGUE = bool(cfg.get("analogue", False))
    net = tr.build_net(cfg["channels"], cfg["base"], cfg["dropout"]).to(device)
    state = torch.load(path, map_location=device, weights_only=False)
    net.load_state_dict(state["model"] if isinstance(state, dict) and "model" in state else state)
    net.eval()
    threshold = json.loads((wt.MODEL_DIR / "threshold.json").read_text())["threshold"]
    return net, threshold, m


def run(days: list[str] | None = None, device: str = "cpu", threads: int = 4) -> dict:
    import torch

    torch.set_num_threads(threads)
    root = cache.root()
    out = root / OUT
    out.mkdir(parents=True, exist_ok=True)
    geo = yr.Geometry(root)
    hourly = dy.hourly_rain(root, geo)
    if days is None:
        days = dy.candidates(dy.day_rain(hourly, geo.pixel_w)).index.tolist()
    inp = day_inputs(root, geo, hourly, days)
    np.savez_compressed(
        out / "inputs.npz", forcing=inp["forcing"], scalars=inp["scalars"], days=np.array(days)
    )
    net, threshold, m = load_v3(device)
    data = tr.Data(root)
    # the days go after the 1,000 synthetic years, so that the analogue's rain gap is read from
    # the training storm's own scalars (rows 0-999 stay the catalogue's)
    base = len(data.scalars)
    data.forcing = np.concatenate([data.forcing, inp["forcing"]])
    data.scalars = np.concatenate([data.scalars, inp["scalars"]])
    data.bank = "real days"
    data._fields.clear()
    t0 = time.perf_counter()
    done = 0
    for k, day in enumerate(days):
        path = out / f"{day}.npz"
        if path.exists():
            continue
        res = pd_.ensemble([net], data.inputs(base + k + 1), device, DROPOUT_SAMPLES, threshold)
        tmp = path.with_name(path.name + ".part.npz")
        np.savez_compressed(
            tmp, h=res["h"].astype("float16"), p=np.round(res["p"] * 250).astype("uint8")
        )
        tmp.replace(path)
        data._fields.pop(base + k + 1, None)
        done += 1
        print(f"{day} {time.perf_counter() - t0:.0f}s", flush=True)
    info = {
        "model": m["file"],
        "sha256": m["sha256"],
        "threshold": threshold,
        "dropout_samples": DROPOUT_SAMPLES,
        "device": device,
        "threads": threads,
        "days": days,
        "windows_utc_hour_end": dict(zip(days, inp["windows"], strict=True)),
        "predicted_now": done,
        "seconds": round(time.perf_counter() - t0, 1),
    }
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    return info


def depth(root: Path, geo: yr.Geometry, day: str) -> np.ndarray | None:
    """Cell-centre depth of the emulated day, or None when it was not predicted."""
    path = root / OUT / f"{day}.npz"
    if not path.exists():
        return None
    with np.load(path) as z:
        return yr.emulated_depth_from_h(geo, z["h"].astype("float64"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--days", nargs="*")
    a = ap.parse_args(argv)
    info = run(a.days or None, a.device, a.threads)
    print(json.dumps({k: v for k, v in info.items() if k not in ("days", "windows_utc_hour_end")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
