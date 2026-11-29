"""The four indices on every synthetic year (FT1, FT2): solver runs and emulated years.

    uv run python -m flood_lab.triggers.years      # writes site/flood/data/f8/years_*.csv

**Year sets** (Yuri, 2026-11-29; CH-33):

* ``solver`` (main case): the 150 F4 catalogue runs with rain on the whole square (CH-26), each
  with its F4 block weight (years it stands for; the weights sum to M = 1,000). Depth is F4's
  per-run cell-centre depth (``f4/frequency_cover/per_run/<label>.npz``, ``depth_5m``).
* ``extended``: all 1,000 years of RainyDay realization 1, each weight 1: the 150 run years keep
  the solver's depth, the 850 others take the F9 emulator's (``hazard.base.EmulatorHazard``
  files ``f9/predict/<tag>/<label>.npz``, turned into the same cell-centre depth by
  ``emulator.dataset.centre_depth``). Shown beside the main case as a comparison: the emulated
  depths are about 3.5 cm shallow on average (F9 report, bias -0.035 m on held-out storms).
* ``more_years``: ``extended`` plus the 5,000 further RainyDay years (``f9/predict/<tag>/extra/``),
  each weight 1 of 6,000; a labelled sensitivity only (CH-33), 28 of its years beyond the
  emulator's training range of rain.

Rain for index (d) is the solver's own forcing of every year (``f9/dataset/storms*.npz``, equal
to F4's forcing files on the 150 runs, F9 test). If the emulated grids are missing, only the
``solver`` set is written and the record says so.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import cache, domain, paths
from flood_lab.emulator import dataset as ds
from flood_lab.hazard import calibration
from flood_lab.risk import event_loss as el
from flood_lab.triggers import indices as ix
from lab_common.io import write_text_atomic

OUT = paths.SITE / "data" / "f8"
PREDICT = "f9/predict"
STUDY_AREA = paths.SITE / "data" / "study_area.geojson"
SENSORS = "floodnet-sensors/kb2e-tjy3.csv"
#: the synthetic sensor network: sensors in the study area in service on this day [P]
SENSOR_DAY = "2025-12-31"


class Geometry:
    """What every year needs: the read cells, the ground and zb, the sensor cells, the rain
    weights of the study-area mean."""

    def __init__(self, root: Path) -> None:
        import rasterio

        self.root = root
        self.frame = calibration.Frame.load(root, STUDY_AREA)
        self.read = self.frame.compared
        with rasterio.open(root / "f3" / "model" / "zb_5m.tif") as src:
            self.zb = src.read(1).astype("float64")
        self.sensors = study_sensors(root, SENSOR_DAY)
        xy = self.sensors[["x", "y"]].to_numpy()
        g = domain.GRID
        self.sensor_idx = ix.sensor_cells(xy, self.read, g.west, g.north, g.cell)
        z = np.load(root / ds.OUT / "storms.npz")
        self.idx = z["bilinear_index"]
        self.wts = z["bilinear_weight"]
        n_pix = len(z["forcing_x"]) * len(z["forcing_y"])
        self.forcing_x, self.forcing_y = z["forcing_x"], z["forcing_y"]
        self.pixel_w = ix.area_pixel_weights(self.idx, self.wts, self.frame.land, n_pix)


def study_sensors(root: Path, day: str) -> pd.DataFrame:
    """FloodNet sensors in the study area in service on ``day``, not tidally influenced [P]."""
    import geopandas as gpd
    from pyproj import Transformer

    s = pd.read_csv(root / SENSORS, dtype={"sensor_id": "string"})
    installed = s["date_installed"].str.slice(0, 10)
    removed = s["date_removed"].str.slice(0, 10)
    s = s[(installed <= day) & (removed.isna() | (removed >= day))].copy()
    s = s[s["tidally_influenced"].astype(str).str.lower() != "yes"]
    area = gpd.read_file(STUDY_AREA).to_crs(4326).geometry.union_all()
    pts = gpd.points_from_xy(s["longitude"].astype(float), s["latitude"].astype(float))
    s = s[np.asarray(pts.within(area))].copy()
    x, y = Transformer.from_crs(4326, domain.CRS, always_xy=True).transform(
        s["longitude"].astype(float).to_numpy(), s["latitude"].astype(float).to_numpy()
    )
    s["x"], s["y"] = x, y
    return s.sort_values("sensor_id").reset_index(drop=True)


def _year_rows(geo: Geometry, labels, depth_of, forcing, source_of) -> list[dict]:
    rows = []
    for k, label in enumerate(labels):
        d = depth_of(label)
        rows.append(
            {
                "label": label,
                "source": source_of(label),
                **ix.all_indices(d, geo.read, geo.sensor_idx, forcing[k], geo.pixel_w),
            }
        )
    return rows


def solver_depth(root: Path, label: str) -> np.ndarray:
    with np.load(root / el.PER_RUN / f"{label}.npz") as z:
        return z["depth_5m"].astype("float64")


def emulated_depth_from_h(geo: Geometry, h: np.ndarray) -> np.ndarray:
    """Cell-centre depth from ``h = zsmax - zb`` (F9's target and prediction)."""
    return ds.centre_depth(np.asarray(h, "float64"), geo.zb, geo.frame.ground)


def emulated_depth(geo: Geometry, path: Path) -> np.ndarray:
    with np.load(path) as z:
        h = z["h"].astype("float64")
    return emulated_depth_from_h(geo, h)


def build(root: Path | None = None, tag: str = "eval") -> dict:
    root = root or cache.root()
    t0 = time.perf_counter()
    geo = Geometry(root)
    cat = el.read_catalogue(root)
    selection = {x["label"]: x for x in json.loads((root / el.SELECTION).read_text())}
    z = np.load(root / ds.OUT / "storms.npz")
    ranks = z["ranks"].tolist()
    labels_1000 = [f"cat_r{r:04d}" for r in ranks]
    forcing_of = {x: z["forcing"][k] for k, x in enumerate(labels_1000)}
    runs = list(cat.labels)
    out: dict = {"sets": {}, "missing": []}

    solver = _year_rows(
        geo,
        runs,
        lambda x: solver_depth(root, x),
        [forcing_of[x] for x in runs],
        lambda x: "solver",
    )
    sdf = pd.DataFrame(solver)
    sdf.insert(1, "weight_years", [float(selection[x]["weight"]) for x in runs])
    sdf.insert(2, "stratum", [selection[x]["stratum"] for x in runs])
    sdf.insert(3, "rank", [int(selection[x]["rank"]) for x in runs])
    out["sets"]["solver"] = sdf

    folder = root / PREDICT / tag
    have = {p.stem for p in folder.glob("cat_r*.npz")}
    if set(labels_1000) - set(runs) <= have:
        run_set = set(runs)
        solver_of = {r["label"]: r for r in solver}
        rows = []
        for x in labels_1000:
            if x in run_set:
                rows.append(solver_of[x])
            else:
                d = emulated_depth(geo, folder / f"{x}.npz")
                rows.append(
                    {
                        "label": x,
                        "source": "emulator",
                        **ix.all_indices(d, geo.read, geo.sensor_idx, forcing_of[x], geo.pixel_w),
                    }
                )
        edf = pd.DataFrame(rows)
        edf.insert(1, "weight_years", 1.0)
        edf.insert(2, "stratum", ["run" if x in run_set else "emulated" for x in labels_1000])
        edf.insert(3, "rank", ranks)
        out["sets"]["extended"] = edf
        # the emulator on the run years too, for the like-for-like comparison
        like = []
        for x in runs:
            d = emulated_depth(geo, folder / f"{x}.npz")
            like.append(
                {
                    "label": x,
                    "source": "emulator",
                    **ix.all_indices(d, geo.read, geo.sensor_idx, forcing_of[x], geo.pixel_w),
                }
            )
        ldf = pd.DataFrame(like)
        ldf.insert(1, "weight_years", sdf["weight_years"].to_numpy())
        ldf.insert(2, "stratum", sdf["stratum"].to_numpy())
        ldf.insert(3, "rank", sdf["rank"].to_numpy())
        out["sets"]["emulator_on_runs"] = ldf
        extra = folder / "extra"
        xpath = root / ds.OUT / "storms_extra.npz"
        meta_x = root / ds.OUT / "meta_extra.json"
        if extra.exists() and xpath.exists() and meta_x.exists():
            zx = np.load(xpath)
            years_x = json.loads(meta_x.read_text())["years"]
            labels_x = [y["label"] for y in years_x]
            if all((extra / f"{x}.npz").exists() for x in labels_x):
                xrows = []
                for k, x in enumerate(labels_x):
                    d = emulated_depth(geo, extra / f"{x}.npz")
                    xrows.append(
                        {
                            "label": x,
                            "source": "emulator",
                            **ix.all_indices(
                                d, geo.read, geo.sensor_idx, zx["forcing"][k], geo.pixel_w
                            ),
                        }
                    )
                xdf = pd.DataFrame(xrows)
                xdf.insert(1, "weight_years", 1.0)
                xdf.insert(2, "stratum", "more")
                xdf.insert(3, "rank", [int(y["rank"]) for y in years_x])
                out["sets"]["more_years"] = pd.concat([edf, xdf], ignore_index=True)
            else:
                out["missing"].append(f"{extra}: some of the 5,000 further years are missing")
        else:
            out["missing"].append(f"{extra}: the further years are not in the cache")
    else:
        out["missing"].append(f"{folder}: emulated years missing; solver set only")
    out["sensors"] = geo.sensors
    out["sensor_cells_found"] = int((geo.sensor_idx >= 0).sum())
    out["read_cells"] = int(geo.read.sum())
    out["seconds"] = round(time.perf_counter() - t0, 1)
    return out


def write(out: dict, folder: Path = OUT) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name, df in out["sets"].items():
        p = folder / f"years_{name}.csv"
        write_text_atomic(p, df.to_csv(index=False, float_format="%.10g"))
        written.append(p)
    cols = ["sensor_id", "sensor_name", "date_installed", "latitude", "longitude", "x", "y"]
    p = folder / "sensors_synthetic.csv"
    write_text_atomic(p, out["sensors"][cols].to_csv(index=False))
    written.append(p)
    return written


def main() -> int:
    out = build()
    for p in write(out):
        print(p.relative_to(paths.ROOT))
    print(
        json.dumps(
            {
                "missing": out["missing"],
                "sensors": len(out["sensors"]),
                "sensor_cells_found": out["sensor_cells_found"],
                "read_cells": out["read_cells"],
                "seconds": out["seconds"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
