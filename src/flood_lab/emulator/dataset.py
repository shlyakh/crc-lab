"""F9 step 1: the emulator's dataset from the F4 catalogue (FE1, FE2). Numpy only.

    uv run python -m flood_lab.emulator.dataset          # writes data/cache/flood/f9/dataset/

**Target.** For every catalogue run, the peak water level above the cell's lowest sub-grid level,
``h = zsmax - zb`` (m), on the 800 x 800 cells of the 5 m grid; 0 where the solver never wet the
cell (``zsmax`` NaN). From ``h`` both depths the lab uses follow without the emulator knowing them:
the cell-centre depth of ``calibration.run_depth`` (``max(zb + h - ground, 0)``), on which the
scores of FE2 are computed, and the depth at every 1 m pixel of ``at_assets`` (walls, substation
lead depth), on which F6's losses are read. A cell is *wet* for the classification head when
``h >= WET_M`` (0.05 m): below it no pixel of the cell can read 0.05 m, and F6's dry threshold sets
such depths to 0 anyway. Cells holding water from the first second (``zb`` below the start level,
``calibration.START_LEVEL_M``) are left out of every loss and score.

**Static channels (FE1).** On the cell's lowest level ``zb`` (what the solver's subgrid uses):
elevation; slope (central differences); depression depth (priority-flood fill from the square's
edge, the model's outflow boundary, less ``zb``); flow accumulation (cells draining through a cell,
on the flow tree that the priority flood builds: every cell drains to the neighbour it was reached
from, so flats and filled pits drain without an epsilon); height above nearest drainage (``zb``
less the ``zb`` of the first drainage cell downstream, drainage being accumulation of
``DRAINAGE_CELLS`` or more); the share of the cell under building footprints (the building
mask at 5 m); the centre pixel's ground above ``zb`` (sub-grid relief). Two FE1 inputs are not
channels: **imperviousness**, since no land-cover source is in the lab and the solver's loss is a
constant rate everywhere; and the **constant loss rate**, frozen at 30 mm/h for every run (CH-16),
so it carries no information (it is recorded as a parameter).

**Storm inputs (FE1).** RainyDay's synthetic year ``rank`` (1 = largest box rainfall of M = 1,000)
is the parent storm of its catalogue moved by the scenario's shift (``scenarios.csv``); its rain
over the square, with one AORC pixel to spare, is cut from the parent exactly as
``sfincs_ring.rebuild_scenario`` does (CH-26), and put on the pixels of the square runs' forcing
by HydroMT's rule (the nearest lat/lon pixel at each UTM pixel centre; on the 150 runs this gives
the forcing files of ``f4/forcing_cover`` exactly, tested). Of the 1,000 years, 10 have a spare
pixel beyond RainyDay's domain (the parent is extended by its edge pixels) and 3 a spare pixel
outside its land mask (NaN, filled from the nearest pixel); none is a solver run. Each 5 m cell
takes the bilinear interpolation between forcing pixel centres [V]. Scalars, from the cells:
square-mean total depth, peak 1-hour and peak 3-hour depth (mm), wet hours (square mean at least
1 mm in the hour), and the storm-centre offset from the square's centre (km east and north: the
rain-weighted centroid of the parent's pixels at half its peak total or more, moved by the shift).
The peak 15-minute intensity of FE1 is **not available**: AORC and so RainyDay are hourly. Fields:
total and peak-hour depth per cell (the rain the solver sees varies across the square).

**Splits (FE2).** By storm, fixed before training: runs sorted by rank, every fifth from the third
is a test storm (30), every tenth from the fifth a validation storm (15, early stopping only), the
other 105 train. One spatial block of 160 x 160 cells (800 m) is held out of training entirely
(no crop touches it): of the nine interior blocks of a 5 x 5 tiling, the one whose count of cells
wet in some run is the median.
"""

from __future__ import annotations

import csv
import glob
import heapq
import json
import os
from pathlib import Path

import numpy as np

from flood_lab import cache, paths
from flood_lab.domain import GRID, SQUARE, TERRAIN_MARGIN_M, WET_M
from flood_lab.hazard import calibration

OUT = "f9/dataset"
RUNS = "f4/runs_cover"
SELECTION = "f4/selection.json"
CATALOGUE = "f4/rainyday/catalogue_n960/f4_B_d3_n960"
FORCING_TEMPLATE = "f4/forcing_cover/cat_r0001.nc"
#: drainage for HAND: accumulation of this many 5 m cells (2.5 ha) [P]
DRAINAGE_CELLS = 1000
#: a wet hour: square-mean rain at least this, mm [P]
WET_HOUR_MM = 1.0
#: storm core for the centre: parent pixels at this share of its peak total or more [P]
CORE_SHARE = 0.5
BLOCK = 160
MISSING = -9999.0
#: pixels of edge extension for a year whose spare pixel leaves RainyDay's domain
EDGE_PAD = 3
STATIC_NAMES = (
    "elevation_zb_m",
    "slope",
    "depression_depth_m",
    "log_flow_accumulation",
    "hand_m",
    "roof_share",
    "centre_relief_m",
)
STORM_NAMES = (
    "total_mm",
    "peak_1h_mm",
    "peak_3h_mm",
    "wet_hours",
    "centre_offset_east_km",
    "centre_offset_north_km",
)
FIELD_NAMES = ("rain_total_mm", "rain_peak_hour_mm")


# --- terrain ---------------------------------------------------------------------------------


def priority_flood(z: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fill from the grid's edge (8 neighbours). Returns the filled surface, each cell's receiver
    (flat index; -1 at the edge seeds) and the order cells left the queue (outlets first)."""
    ny, nx = z.shape
    flat = z.ravel().astype("float64")
    filled = flat.copy()
    receiver = np.full(flat.size, -1, dtype=np.int64)
    done = np.zeros(flat.size, dtype=bool)
    heap: list[tuple[float, int, int]] = []
    count = 0
    for r in range(ny):
        for c in (0, nx - 1):
            i = r * nx + c
            if not done[i]:
                done[i] = True
                heap.append((flat[i], count, i))
                count += 1
    for c in range(1, nx - 1):
        for r in (0, ny - 1):
            i = r * nx + c
            if not done[i]:
                done[i] = True
                heap.append((flat[i], count, i))
                count += 1
    heapq.heapify(heap)
    order = np.empty(flat.size, dtype=np.int64)
    k = 0
    steps = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while heap:
        level, _, i = heapq.heappop(heap)
        order[k] = i
        k += 1
        r, c = divmod(i, nx)
        for dr, dc in steps:
            rr, cc = r + dr, c + dc
            if 0 <= rr < ny and 0 <= cc < nx:
                j = rr * nx + cc
                if not done[j]:
                    done[j] = True
                    filled[j] = max(flat[j], level)
                    receiver[j] = i
                    heapq.heappush(heap, (filled[j], count, j))
                    count += 1
    return filled.reshape(z.shape), receiver, order


def accumulation(receiver: np.ndarray, order: np.ndarray) -> np.ndarray:
    """Cells draining through each cell, itself included (upstream before downstream)."""
    acc = np.ones(receiver.size)
    for i in order[::-1]:
        j = receiver[i]
        if j >= 0:
            acc[j] += acc[i]
    return acc


def hand(z: np.ndarray, receiver: np.ndarray, order: np.ndarray, drain: np.ndarray) -> np.ndarray:
    """``z`` less the ``z`` of the first drainage cell downstream (edge seeds count as drainage)."""
    flat = z.ravel().astype("float64")
    base = np.empty(flat.size)
    dr = drain.ravel()
    for i in order:
        j = receiver[i]
        base[i] = flat[i] if (dr[i] or j < 0) else base[j]
    return (flat - base).reshape(z.shape)


def _read(path: Path) -> np.ndarray:
    import rasterio

    with rasterio.open(path) as src:
        return src.read(1)


def statics(root: Path) -> dict[str, np.ndarray]:
    """The static channels and the masks, float32 / bool on the 800 x 800 grid."""
    model = root / "f3" / "model"
    zb = _read(model / "zb_5m.tif").astype("float64")
    frame = calibration.Frame.load(root, paths.SITE / "data" / "study_area.geojson")
    gy, gx = np.gradient(zb, GRID.cell)
    filled, receiver, order = priority_flood(zb)
    acc = accumulation(receiver, order)
    drain = acc.reshape(zb.shape) >= DRAINAGE_CELLS
    off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
    bld = _read(model / "buildings_1m.tif").astype(bool)
    bld = bld[off : off + GRID.height * k, off : off + GRID.width * k]
    roof = bld.reshape(GRID.height, k, GRID.width, k).mean(axis=(1, 3))
    channels = {
        "elevation_zb_m": zb,
        "slope": np.hypot(gx, gy),
        "depression_depth_m": filled - zb,
        "log_flow_accumulation": np.log10(acc.reshape(zb.shape)),
        "hand_m": hand(zb, receiver, order, drain),
        "roof_share": roof,
        "centre_relief_m": frame.ground - zb,
    }
    out = {name: channels[name].astype("float32") for name in STATIC_NAMES}
    out |= {
        "zb": zb.astype("float32"),
        "ground": frame.ground.astype("float32"),
        "compared": frame.compared,
        "standing": frame.standing,
        "land": frame.land,
        "drainage": drain,
    }
    return out


# --- storms ------------------------------------------------------------------------------------


def scenario_rows(
    root: Path, table: Path | None = None, realization: int = 1, prefix: str = "cat_r"
) -> list[dict]:
    """The M synthetic years of one realization, by rank (1 = largest), as ``f4_select`` ranks
    them (``rank = M - year_index + 1``); labels ``<prefix><rank>``."""
    table = table or root / CATALOGUE / "scenarios.csv"
    with table.open(encoding="utf-8") as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["storm_in_year"] == "1" and r["realization"] == str(realization)
        ]
    m = len(rows)
    out = []
    for r in rows:
        rank = m - int(r["year_index"]) + 1
        out.append(
            {
                "label": f"{prefix}{rank:04d}",
                "rank": rank,
                "year_index": int(r["year_index"]),
                "parent_storm": int(r["parent_storm"]),
                "shift_x_cells": int(r["shift_x_cells"]),
                "shift_y_cells": int(r["shift_y_cells"]),
                "box_total_mm": float(r["total_mm"]),
            }
        )
    out.sort(key=lambda x: x["rank"])
    if [x["rank"] for x in out] != list(range(1, m + 1)):
        raise ValueError("ranks are not 1..M")
    return out


def _square_lonlat_bounds() -> tuple[float, float, float, float]:
    from pyproj import Transformer

    w, s, e, n = SQUARE
    k = 81
    xs = np.r_[np.linspace(w, e, k), np.full(k, e), np.linspace(e, w, k), np.full(k, w)]
    ys = np.r_[np.full(k, s), np.linspace(s, n, k), np.full(k, n), np.linspace(n, s, k)]
    lo, la = Transformer.from_crs(GRID_CRS, 4326, always_xy=True).transform(xs, ys)
    return float(la.min()), float(la.max()), float(lo.min()), float(lo.max())


GRID_CRS = "EPSG:32618"


def storms(root: Path, rows: list[dict]) -> dict[str, np.ndarray]:
    """Rain over the square for every synthetic year: the pixel block (years, hours, lat, lon;
    hours padded with zeros to the longest parent), the 5 m cells' nearest pixel, and the
    scalar descriptors (years, len(STORM_NAMES))."""
    import xarray as xr
    from pyproj import Transformer

    from flood_lab.hazard.sfincs_ring import cut_transposed, index_range

    lat_min, lat_max, lon_min, lon_max = _square_lonlat_bounds()
    to_lonlat = Transformer.from_crs(GRID_CRS, 4326, always_xy=True)
    to_utm = Transformer.from_crs(4326, GRID_CRS, always_xy=True)
    cx_m, cy_m = (SQUARE[0] + SQUARE[2]) / 2, (SQUARE[1] + SQUARE[3]) / 2
    parents: dict[int, tuple] = {}
    blocks, centres, edge_years, nan_years = [], [], [], []
    lat = lon = rws = cls = None
    for r in rows:
        p = r["parent_storm"]
        if p not in parents:
            files = glob.glob(str(root / CATALOGUE / "StormCatalog" / f"*_storm_{p}_*.nc"))
            if len(files) != 1:
                raise FileNotFoundError(f"parent storm {p}: {len(files)} files")
            with xr.open_dataset(files[0]) as cat:
                rain = cat["rain"].values.astype("float64")
                # the catalogue's missing value (attribute ``missing``) is -9999
                odd = (rain < 0) & (rain != MISSING)
                if odd.any():
                    raise ValueError(f"parent storm {p}: negative rain other than {MISSING}")
                rain[rain == MISSING] = np.nan
                if lat is None:
                    lat = cat["latitude"].values.astype("float64")
                    lon = cat["longitude"].values.astype("float64")
                    rws = index_range(lat, lat_min, lat_max)
                    cls = index_range(lon, lon_min, lon_max)
            total = np.nan_to_num(rain, nan=0.0).sum(axis=0)
            core = total >= CORE_SHARE * total.max()
            wgt = total * core
            clat = float((wgt.sum(axis=1) * lat).sum() / wgt.sum())
            clon = float((wgt.sum(axis=0) * lon).sum() / wgt.sum())
            parents[p] = (rain, clat, clon)
        rain, clat, clon = parents[p]
        dy, dx = r["shift_y_cells"], r["shift_x_cells"]
        try:
            block = cut_transposed(rain, dy, dx, rws, cls)
        except ValueError:
            # the spare pixel lies outside RainyDay's domain (10 of 1,000 years, none of them a
            # solver run): the parent is extended by its edge pixels, the nearest rain it has
            pad = EDGE_PAD
            wide = np.pad(rain, ((0, 0), (pad, pad), (pad, pad)), mode="edge")
            block = cut_transposed(
                wide, dy, dx, (rws[0] + pad, rws[1] + pad), (cls[0] + pad, cls[1] + pad)
            )
            edge_years.append(r["label"])
        if not np.isfinite(block).all():
            # a spare pixel outside RainyDay's land domain (NaN): it takes the nearest pixel of
            # the block that holds rain, as the forcing of CH-26 extends a scenario
            block = _fill_nearest(block)
            nan_years.append(r["label"])
        if (block < 0).any():
            raise ValueError(f"{r['label']}: negative rain over the square")
        step_lat, step_lon = float(lat[1] - lat[0]), float(lon[1] - lon[0])
        ex, ny_ = to_utm.transform(clon + dx * step_lon, clat + dy * step_lat)
        centres.append([(ex - cx_m) / 1000, (ny_ - cy_m) / 1000])
        blocks.append(block)
    hours = max(b.shape[0] for b in blocks)
    pix = np.zeros((len(blocks), hours, *blocks[0].shape[1:]), dtype="float32")
    for i, b in enumerate(blocks):
        pix[i, : b.shape[0]] = b
    blat, blon = lat[rws[0] : rws[1]], lon[cls[0] : cls[1]]
    # the solver's forcing pixels: HydroMT's nearest lat/lon pixel at each UTM pixel centre
    fx, fy = forcing_grid(root)
    gx, gy = np.meshgrid(fx, fy)
    glo, gla = to_lonlat.transform(gx, gy)
    iy = np.abs(gla[..., None] - blat[None, None, :]).argmin(axis=-1)
    ix = np.abs(glo[..., None] - blon[None, None, :]).argmin(axis=-1)
    forcing = pix[:, :, iy, ix]
    idx, wts = bilinear_weights(fx, fy)
    # the square mean of the interpolated rain is linear in the pixels: each pixel's mean weight
    pixel_w = np.bincount(idx.ravel(), weights=wts.ravel(), minlength=len(fx) * len(fy))
    hourly_mean = forcing.reshape(*forcing.shape[:2], -1).astype("float64") @ (pixel_w / len(idx))
    scalars = []
    for mean, centre in zip(hourly_mean, centres, strict=True):
        three = np.convolve(mean, np.ones(3), mode="valid") if len(mean) >= 3 else [mean.sum()]
        scalars.append(
            [mean.sum(), mean.max(), np.max(three), float((mean >= WET_HOUR_MM).sum()), *centre]
        )
    return {
        "forcing": forcing.astype("float32"),
        "forcing_x": fx,
        "forcing_y": fy,
        "bilinear_index": idx.astype("int32"),
        "bilinear_weight": wts.astype("float32"),
        "scalars": np.array(scalars, dtype="float32"),
        "edge_years": np.array(edge_years),
        "nan_filled_years": np.array(nan_years),
    }


def forcing_grid(root: Path) -> tuple[np.ndarray, np.ndarray]:
    """Pixel centres (x ascending, y from the north) of the square runs' forcing (CH-26), which
    every catalogue run shares; read from one forcing file."""
    import xarray as xr

    with xr.open_dataset(root / FORCING_TEMPLATE) as f:
        return f["x"].values.astype("float64"), f["y"].values.astype("float64")


def bilinear_weights(fx: np.ndarray, fy: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For every 5 m cell centre (row-major, rows from the north) the four forcing pixels (flat
    index into (len(fy), len(fx))) around it and their bilinear weights: the cell's rain is
    interpolated between pixel centres [V] (CH-26 found no rain beyond the outermost centres)."""
    xc = GRID.west + GRID.cell * (np.arange(GRID.width) + 0.5)
    yc = GRID.north - GRID.cell * (np.arange(GRID.height) + 0.5)
    if not (np.all(np.diff(fx) > 0) and np.all(np.diff(fy) < 0)):
        raise ValueError("forcing axes must run east and south")
    jx = np.clip(np.searchsorted(fx, xc) - 1, 0, len(fx) - 2)
    jy = np.clip(np.searchsorted(-fy, -yc) - 1, 0, len(fy) - 2)
    tx = (xc - fx[jx]) / (fx[jx + 1] - fx[jx])
    ty = (yc - fy[jy]) / (fy[jy + 1] - fy[jy])
    if tx.min() < 0 or tx.max() > 1 or ty.min() < 0 or ty.max() > 1:
        raise ValueError("a cell centre lies outside the forcing pixel centres")
    JY, JX = np.meshgrid(jy, jx, indexing="ij")
    TY, TX = np.meshgrid(ty, tx, indexing="ij")
    n = len(fx)
    idx = np.stack(
        [JY * n + JX, JY * n + JX + 1, (JY + 1) * n + JX, (JY + 1) * n + JX + 1], axis=-1
    ).reshape(-1, 4)
    w = np.stack([(1 - TY) * (1 - TX), (1 - TY) * TX, TY * (1 - TX), TY * TX], axis=-1).reshape(
        -1, 4
    )
    return idx, w


def _fill_nearest(block: np.ndarray) -> np.ndarray:
    """NaN pixels (the same in every hour) take the nearest finite pixel's values."""
    bad = ~np.isfinite(block).all(axis=0)
    if bad.all():
        raise ValueError("no pixel of the block holds rain")
    gr, gc = np.nonzero(~bad)
    out = block.copy()
    for r, c in zip(*np.nonzero(bad), strict=True):
        k = int(np.argmin((gr - r) ** 2 + (gc - c) ** 2))
        out[:, r, c] = block[:, gr[k], gc[k]]
    if not np.isfinite(out).all():
        raise ValueError("rain is missing in some hours only")
    return out


def rain_fields(forcing: np.ndarray, idx: np.ndarray, w: np.ndarray) -> np.ndarray:
    """(years, hours, ny, nx) forcing to (years, 2, 800, 800) float32: total and peak-hour
    depth per cell, mm (one year at a time, to keep memory small)."""
    out = np.empty((forcing.shape[0], 2, GRID.height, GRID.width), dtype="float32")
    for k, year in enumerate(forcing):
        flat = year.reshape(year.shape[0], -1).astype("float32")
        cells = (flat[:, idx] * w).sum(-1)  # hours, cells
        out[k, 0] = cells.sum(0).reshape(GRID.height, GRID.width)
        out[k, 1] = cells.max(0).reshape(GRID.height, GRID.width)
    return out


# --- targets and splits -------------------------------------------------------------------------


def target(zsmax: np.ndarray, zb: np.ndarray) -> np.ndarray:
    """``h = zsmax - zb`` (m), 0 where never wet; never below 0."""
    h = zsmax.astype("float64") - zb
    return np.where(np.isfinite(h), np.maximum(h, 0.0), 0.0)


def centre_depth(h: np.ndarray, zb: np.ndarray, ground: np.ndarray) -> np.ndarray:
    """Cell-centre depth of ``calibration.run_depth`` from ``h`` (0 where ``h`` is 0)."""
    d = zb + h - ground
    return np.where(h > 0, np.maximum(d, 0.0), 0.0)


def storm_splits(ranks: list[int]) -> dict[str, list[int]]:
    """Test, validation and training ranks (see the module docstring)."""
    order = sorted(ranks)
    test = order[2::5]
    val = [r for r in order[4::10] if r not in test]
    train = [r for r in order if r not in test and r not in val]
    return {"train": train, "val": val, "test": test}


def block_choice(wet_any: np.ndarray, size: int = BLOCK) -> tuple[int, int, list[dict]]:
    """(row, col) of the held-out block's north-west cell and the candidates' counts."""
    n = wet_any.shape[0] // size
    cand = []
    for bi in range(1, n - 1):
        for bj in range(1, n - 1):
            sub = wet_any[bi * size : (bi + 1) * size, bj * size : (bj + 1) * size]
            cand.append({"row": bi * size, "col": bj * size, "wet_cells": int(sub.sum())})
    ranked = sorted(cand, key=lambda c: (c["wet_cells"], c["row"], c["col"]))
    pick = ranked[len(ranked) // 2]
    return pick["row"], pick["col"], cand


def build(root: Path | None = None) -> dict:
    import rasterio

    root = root or cache.root()
    out = root / OUT
    out.mkdir(parents=True, exist_ok=True)
    st = statics(root)
    rows = scenario_rows(root)
    rain = storms(root, rows)
    selection = sorted(json.loads((root / SELECTION).read_text()), key=lambda x: x["rank"])
    zb = st["zb"].astype("float64")
    targets = []
    for item in selection:
        with rasterio.open(root / RUNS / item["label"] / "zsmax.tif") as src:
            targets.append(target(src.read(1), zb).astype("float16"))
    h = np.stack(targets)
    ranks = [x["rank"] for x in selection]
    valid = ~st["standing"]
    wet_any = ((h.astype("float32") >= WET_M) & valid[None]).any(axis=0)
    br, bc, cand = block_choice(wet_any)
    splits = storm_splits(ranks)

    def save(name: str, **arrays) -> None:
        tmp = out / f"{name}.tmp.npz"
        np.savez_compressed(tmp, **arrays)
        os.replace(tmp, out / f"{name}.npz")

    save("statics", **st)
    save("storms", **rain, ranks=np.arange(1, len(rows) + 1))
    save("targets", h=h, ranks=np.array(ranks))
    meta = {
        "static_names": list(STATIC_NAMES),
        "storm_names": list(STORM_NAMES),
        "field_names": list(FIELD_NAMES),
        "runs": len(selection),
        "synthetic_years": len(rows),
        "splits": splits,
        "block": {"row": br, "col": bc, "size": BLOCK, "candidates": cand},
        "wet_m": WET_M,
        "drainage_cells": DRAINAGE_CELLS,
        "selection": [{k: x[k] for k in ("label", "rank", "stratum", "weight")} for x in selection],
        "years": rows,
    }
    tmp = out / "meta.json.tmp"
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, out / "meta.json")
    return meta


EXTRA = "f9/rainyday_x/f4_B_d3_n960"


def build_extra(root: Path | None = None) -> dict:
    """Storm inputs of the further RainyDay realizations (``EXTRA``: the F4 storm catalogue,
    read again with ``CREATECATALOG`` false and more realizations; same parameters and seed).
    Realization 1 is compared with F4's, year by year; every realization that is not F4's is new
    years, labelled ``x<r>_r<rank>``. Writes ``storms_extra.npz`` and ``meta_extra.json``."""
    root = root or cache.root()
    table = root / EXTRA / "scenarios.csv"
    with table.open(encoding="utf-8") as f:
        realizations = sorted({int(r["realization"]) for r in csv.DictReader(f)})
    first = scenario_rows(root, table, 1)
    original = scenario_rows(root)
    same = sum(
        (a["parent_storm"], a["shift_x_cells"], a["shift_y_cells"])
        == (b["parent_storm"], b["shift_x_cells"], b["shift_y_cells"])
        for a, b in zip(first, original, strict=True)
    )
    # realization 1 of this run is new years too when it differs from F4's (RainyDay draws
    # without a fixed seed): then every realization is taken
    start = 2 if same == len(first) else 1
    rows = [y for r in realizations if r >= start for y in scenario_rows(root, table, r, f"x{r}_r")]
    rain = storms(root, rows)
    out = root / OUT
    tmp = out / "storms_extra.tmp.npz"
    np.savez_compressed(tmp, **rain)
    os.replace(tmp, out / "storms_extra.npz")
    meta = {
        "realizations": realizations,
        "realization_1_years_equal_to_f4": same,
        "realization_1_years": len(first),
        "years": rows,
    }
    tmp = out / "meta_extra.json.tmp"
    tmp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, out / "meta_extra.json")
    return meta


def main() -> int:
    import sys
    import time

    t0 = time.perf_counter()
    if "--extra" in sys.argv:
        meta = build_extra()
        print(
            json.dumps(
                {
                    "years": len(meta["years"]),
                    "realization_1_equal": [
                        meta["realization_1_years_equal_to_f4"],
                        meta["realization_1_years"],
                    ],
                    "seconds": round(time.perf_counter() - t0, 1),
                }
            )
        )
        return 0
    meta = build()
    print(
        json.dumps(
            {
                "runs": meta["runs"],
                "years": meta["synthetic_years"],
                "block": {k: meta["block"][k] for k in ("row", "col", "size")},
                "splits": {k: len(v) for k, v in meta["splits"].items()},
                "seconds": round(time.perf_counter() - t0, 1),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
