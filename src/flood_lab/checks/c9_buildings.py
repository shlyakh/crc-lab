"""C9: depth at each building for each ladder rung, the transfer function per building, and checks.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c9_buildings

Reads every ladder rung that has finished (``data/cache/flood/coastal/runs/ladder_<cm>/``, the
nine of Scope A and the two of decision D2), the Sandy replay, the connected bathtub at every
rung's level and FEMA's Sandy depth grid (MOTF), each through the rain study's building route
(``at_assets.masked_depth`` then ``at_assets.building_wall_depths``), and writes

* ``site/flood/data/coastal/buildings/transfer_functions.csv``: one row per building with depth
  at each rung, wetting level, Sandy replay, bathtub and MOTF depths;
* ``docs/flood/figures/c9/*.png``;
* the record ``c9.json``.

It can be re-run as further rungs finish (``just flood-c9``): the record says how many of the
eleven rungs were used. Per-run arrays are kept in ``data/cache/flood/coastal/c9/``, keyed by the
run's ``zsmax.tif`` and the footprints, and recomputed when either changes.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.coastal import bathtub, run_levels
from flood_lab.coastal import boundary as b
from flood_lab.coastal import buildings as cb
from flood_lab.coastal import sandy_replay as sr
from flood_lab.records import Check, Input, Parameter, Record
from lab_common.io import write_text_atomic

FIGURES = paths.FIGURES / "c9"
OUT_DIR = paths.SITE / "data" / "coastal" / "buildings"
OUT = OUT_DIR / "transfer_functions.csv"
STORE = Path("coastal") / "c9"
MOTF = Path("coastal") / "motf" / "motf_sandy_depth_square.tif"
#: the rain study's per-building table (failure reasons) and its page figures
RAIN_BUILDINGS = paths.SITE / "data" / "f6" / "buildings.csv"
RAIN_PAGE = paths.SITE / "data" / "page.json"
#: a rain design storm whose per-run arrays the F4 check stored: the route is re-run on it
RAIN_ROUTE_RUN = "ds_1h_10y"
ALL_RUNGS = tuple(b.LADDER_M) + tuple(b.LADDER_EXTRA_M)
#: plan C9: limit on buildings whose depth falls by more than ``cb.FALL_TOL_M``; stop above 1%
FALLS_LIMIT = 0
FALLS_STOP_SHARE = 0.01
#: plan C9 (as C3): the 3.5 m rung against the replay, median gap less the peak gap, m
REPLAY_RUNG_M = 3.5
REPLAY_TOL_M = 0.10
#: plan C4's tolerance, solver above the bathtub at a building, m; share of buildings [P]
BATHTUB_TOL_M = 0.10
BATHTUB_SHARE_LIMIT = 0.01
#: plan C9: hit rate against each City floodplain [P]
FLOODPLAIN_HIT_RATE = 0.7
#: MOTF-only buildings this close to C2's largest miss patch are counted, km
PATCH_RADIUS_KM = 0.6
#: the rain route reproduced to float32 rounding, m
ROUTE_TOL_M = 1e-5
#: return periods marked on the histogram (plan C9's visual)
MARKED_Y = (10, 100, 1000)
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)
FLOODPLAIN = Path("coastal") / "floodplain"
PRELIM = FLOODPLAIN / "floodplain_prelim_nfhl_flood_haz_zones_square.geojson"
EFFECTIVE = FLOODPLAIN / "floodplain_effective_nfhl_flood_haz_zones_square.geojson"
NYC_500 = FLOODPLAIN / "floodplain_nyc2020s500_square.geojson"
PROVENANCE = FLOODPLAIN / "provenance.json"
#: raw files behind the clipped ones (their provenance rows carry the address)
RAW = {
    PRELIM.name: "raw_fema_prelim_nfhl_flood_haz_zones_bbox.geojson",
    EFFECTIVE.name: "raw_fema_effective_nfhl_flood_haz_zones_bbox.geojson",
    NYC_500.name: "raw_nyc_aqw3-vugz_2020s_500yr_bbox.geojson",
}


# --- reading ----------------------------------------------------------------------------------


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _key(run: Path, footprint_key: str) -> str:
    st = (run / "zsmax.tif").stat()
    return json.dumps(
        {"zsmax": [st.st_size, st.st_mtime_ns], "footprints": footprint_key, "version": 1},
        sort_keys=True,
    )


def _save(path: Path, **arrays) -> None:
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **arrays)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(buffer.getvalue())
    os.replace(part, path)


class Reader:
    """The rain route on the 1 m pixels of the square, with the wall bands rasterised once."""

    def __init__(self, cache: Path, footprints):
        from flood_lab.domain import GRID, TERRAIN_MARGIN_M
        from flood_lab.hazard import at_assets as aa
        from flood_lab.hazard.calibration import START_LEVEL_M

        self.cache = cache
        self.footprints = footprints
        self.key = _sha("\n".join(footprints["doitt_id"]))
        dem, _ = aa._read(cache / "f3" / "model" / "dem_model_1m.tif")
        bld, _ = aa._read(cache / "f3" / "model" / "buildings_1m.tif")
        zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
        off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
        self.bld = bld[off : off + GRID.height * k, off : off + GRID.width * k].astype(bool)
        self.ground = aa.pixel_ground(dem, zb)
        roofed = (
            self.bld.reshape(GRID.height, k, GRID.width, k).mean(axis=(1, 3)) >= aa.MAX_ROOF_SHARE
        )
        self.skip = np.repeat(np.repeat(roofed | (zb < START_LEVEL_M), k, axis=0), k, axis=1)
        self.labels = cb.band_labels(self.ground.shape, self.bld | self.skip, footprints)
        self.n = len(footprints)

    def run(self, run: Path) -> dict[str, np.ndarray]:
        """Wall depth (the rain function) and wet pixels in the band, for one run; cached."""
        from flood_lab.hazard import at_assets as aa

        path = self.cache / STORE / f"{run.name}.npz"
        key = _key(run, self.key)
        if path.exists():
            with np.load(path, allow_pickle=False) as z:
                if str(z["key"]) == key:
                    return {"walls": z["walls"], "wet": z["wet"], "same_mask": z["same_mask"]}
        depth, bld, _ = aa.masked_depth(run, self.cache)
        walls = aa.building_wall_depths(depth, bld, self.footprints)
        deepest, wet = cb.band_stats(depth, self.labels, self.n)
        same = bool(np.array_equal(~np.isfinite(depth), self.skip)) and bool(
            np.array_equal(deepest, walls, equal_nan=True)
        )
        _save(path, key=np.array(key), walls=walls, wet=wet, same_mask=np.array(same))
        return {"walls": walls, "wet": wet, "same_mask": np.array(same)}

    def fresh_walls(self, run: Path) -> np.ndarray:
        from flood_lab.hazard import at_assets as aa

        depth, bld, _ = aa.masked_depth(run, self.cache)
        return aa.building_wall_depths(depth, bld, self.footprints)

    def bathtub(self, level: float) -> np.ndarray:
        """The connected bathtub's wall depth at ``level`` (C4's rule, at_assets' masks)."""
        from flood_lab.hazard import at_assets as aa

        path = self.cache / STORE / f"bathtub_{round(level * 100):03d}.npz"
        key = json.dumps({"level": level, "footprints": self.key, "version": 1})
        if path.exists():
            with np.load(path, allow_pickle=False) as z:
                if str(z["key"]) == key:
                    return z["walls"]
        depth = bathtub.connected_depth(
            self.ground, level, self.ground < bathtub.RIVER_BELOW_M
        ).astype("float64")
        depth[self.skip] = np.nan
        walls = aa.building_wall_depths(depth, self.bld, self.footprints)
        _save(path, key=np.array(key), walls=walls)
        return walls

    def motf(self) -> tuple[np.ndarray, np.ndarray]:
        """FEMA's Sandy depth grid (MOTF) at the walls by the same rule (feet to metres; nodata
        inside its window is dry), and whether a building's whole band lies inside the window."""
        from pyproj import Transformer

        from flood_lab.domain import GRID

        src = _read_raster(self.cache / MOTF)
        r, c = np.nonzero(self.labels)
        xs, ys = GRID.west + c + 0.5, GRID.north - r - 0.5
        lon, lat = Transformer.from_crs("EPSG:32618", "EPSG:4269", always_xy=True).transform(xs, ys)
        values, transform, nodata = src
        feet, covered = sr.sample_nearest(
            values, transform.c, transform.f, transform.a, -transform.e, lon, lat, nodata=nodata
        )
        feet = np.where(covered, np.nan_to_num(feet, nan=0.0), np.nan)
        depth = np.full(self.labels.shape, np.nan)
        depth[r, c] = feet * sr.FT_M
        lab = self.labels[r, c]
        deepest = np.zeros(self.n + 1)
        np.maximum.at(deepest, lab, np.nan_to_num(depth[r, c], nan=0.0))
        pixels = np.bincount(lab, minlength=self.n + 1)
        inside = np.bincount(lab, weights=covered.astype(float), minlength=self.n + 1)
        whole = (pixels > 0) & (inside == pixels)
        deepest[pixels == 0] = np.nan
        return deepest[1:], whole[1:]


def _read_raster(path: Path):
    import rasterio

    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.nodata


def rungs_finished(cache: Path) -> dict[float, Path]:
    out = {}
    for peak in ALL_RUNGS:
        run = cache / run_levels.RUNS / run_levels.label_of(peak)
        if cb.finished(run):
            spec = json.loads((run / "spec.json").read_text())["coastal"]
            if abs(float(spec["boundary_peak_m"]) - peak) > 1e-3:
                raise ValueError(f"{run.name}: boundary peak {spec['boundary_peak_m']} m")
            out[peak] = run
    return out


def grid_identity(cache: Path, runs: list[Path]) -> dict[str, Any]:
    """The coastal runs against a rain run: raster grid of ``zsmax.tif`` and the model files."""
    import rasterio

    rain = cache / "f4" / "runs" / RAIN_ROUTE_RUN

    def profile(run: Path):
        with rasterio.open(run / "zsmax.tif") as s:
            return (s.shape, str(s.crs), tuple(s.transform)[:6], s.dtypes[0])

    def files(run: Path):
        return {
            n: hashlib.sha256((run / n).read_bytes()).hexdigest()
            for n in ("sfincs.dep", "sfincs.msk", "sfincs.ind", "sfincs_subgrid.nc")
        }

    want_p, want_f = profile(rain), files(rain)
    differ = [r.name for r in runs if profile(r) != want_p or files(r) != want_f]
    return {
        "compared_with": f"f4/runs/{RAIN_ROUTE_RUN}",
        "runs": len(runs),
        "differ": differ,
        "grid": {"shape": list(want_p[0]), "crs": want_p[1], "transform": list(want_p[2])},
    }


def level_above_peak(runs: dict[float, Path], peaks: list[float], skip_1m: np.ndarray) -> dict:
    """Per rung, on the 5 m cells the building route reads (not mostly roofed, not water from
    the start) that were wet: how many, the median and 99th percentile of peak level less the
    boundary peak (m), and how many stood more than 0.10 m above the boundary peak."""
    from flood_lab.domain import GRID

    k = int(round(GRID.cell))
    skip = skip_1m[::k, ::k]
    out = {}
    for p in peaks:
        z, _, _ = _read_raster(runs[p] / "zsmax.tif")
        z = z.astype("float64")
        if z.shape != skip.shape:
            raise ValueError(f"{runs[p].name}: zsmax {z.shape} against cells {skip.shape}")
        read = np.isfinite(z) & ~skip
        v = z[read] - p
        out[f"{p:g}"] = {
            "wet_cells": int(read.sum()),
            "median_m": round(float(np.median(v)), 3) if v.size else None,
            "p99_m": round(float(np.percentile(v, 99)), 3) if v.size else None,
            "cells_above_0_1m": int((v > BATHTUB_TOL_M).sum()),
        }
    return out


def floodplain_comparison(cache: Path, runs: dict[float, Path], peaks: list[float], band) -> dict:
    """Plan C9 step 6: the model's wet cells at the low source's 100- and 500-year levels against
    FEMA's preliminary 1% and 0.2% areas, scored as C2 scores the Sandy extent."""
    import geopandas as gpd

    from flood_lab.coastal import floodplain as fpl
    from flood_lab.domain import GRID
    from flood_lab.hazard import at_assets as aa
    from flood_lab.hazard.calibration import START_LEVEL_M

    if not (cache / PRELIM).exists():
        return {"available": False}
    zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
    bld, _ = aa._read(cache / "f3" / "model" / "buildings_1m.tif")
    off, k = int(round(aa.TERRAIN_MARGIN_M)), int(round(GRID.cell))
    bld = bld[off : off + GRID.height * k, off : off + GRID.width * k].astype(bool)
    roofed = sr.roof_share(bld, k) >= aa.MAX_ROOF_SHARE
    standing = zb < START_LEVEL_M

    def cells(geoms):
        return fpl.rasterize_cells(geoms, zb.shape, GRID.west, GRID.north, GRID.cell)

    zones = gpd.read_file(cache / PRELIM).to_crs("EPSG:32618")
    one, two, water = fpl.zone_sets(zones)
    one_c, two_c, water_c = (
        cells(zones.geometry[one]),
        cells(zones.geometry[two]),
        cells(zones.geometry[water]),
    )
    read = ~roofed & ~standing & ~water_c
    area = zones.geometry.area.to_numpy()
    ve = zones["FLD_ZONE"].astype(str).to_numpy() == "VE"
    bfe = zones["STATIC_BFE"].astype(float).to_numpy()
    bfe_by_zone = {
        z: (
            [round(float(bfe[m].min()), 1), round(float(bfe[m].max()), 1)]
            if (m := (zones["FLD_ZONE"].astype(str).to_numpy() == z) & (bfe > -9000)).any()
            else None
        )
        for z in fpl.ONE_PCT_ZONES
    }
    units = sorted(
        {
            f"{a} {b}"
            for a, b in zip(zones["V_DATUM"].fillna(""), zones["LEN_UNIT"].fillna(""), strict=True)
            if a or b
        }
    )
    depths = []
    for p in peaks:
        z, _, _ = _read_raster(runs[p] / "zsmax.tif")
        depths.append(sr.cell_depth(z, zb))
    out: dict[str, Any] = {
        "available": True,
        "layer": str(PRELIM),
        "dfirm_id": sorted(set(zones["DFIRM_ID"].astype(str))),
        "source_cit": sorted(set(zones["SOURCE_CIT"].astype(str))),
        "bfe_units": units,
        "bfe_range_ft_by_zone": bfe_by_zone,
        "area_m2": {
            "one_pct": round(float(area[one].sum())),
            "one_pct_ve": round(float(area[one & ve].sum())),
            "point_two_pct": round(float(area[two].sum())),
            "open_water": round(float(area[water].sum())),
        },
        "ve_share_of_one_pct_area": round(float(area[one & ve].sum() / area[one].sum()), 4)
        if area[one].sum()
        else None,
        "cells_read": int(read.sum()),
        "compared": {},
    }
    maps = {}
    for key, t, fema in (("one_pct", 100, one_c), ("point_two_pct", 500, two_c)):
        level = float(band.low.level(t))
        if not np.isfinite(level):
            out["compared"][key] = {"level_m": None, "reason": f"low curve has no {t}-year level"}
            continue
        d, used = fpl.depth_at_level(level, peaks, depths)
        wet = d >= sr.WET_M
        scores = {
            ("fema_wet" if n == "motf_wet" else n): v
            for n, v in sr.extent_scores(wet, fema, read).items()
        }
        out["compared"][key] = {
            "return_period_y": t,
            "level_m": round(level, 3),
            "rungs_interpolated": used,
            **scores,
        }
        maps[key] = (wet & read, fema & read, read)
    # the map in force (effective NFHL), only to state its 1% area in the square
    if (cache / EFFECTIVE).exists():
        eff = gpd.read_file(cache / EFFECTIVE).to_crs("EPSG:32618")
        e_one, _, _ = fpl.zone_sets(eff)
        out["effective"] = {
            "layer": str(EFFECTIVE),
            "one_pct_area_m2": round(float(eff.geometry.area.to_numpy()[e_one].sum())),
            "zones": sorted(set(eff["FLD_ZONE"].astype(str))),
            "v_datum": sorted({str(x) for x in eff["V_DATUM"].dropna() if str(x).strip()}),
            "source_cit": sorted(set(eff["SOURCE_CIT"].astype(str))),
        }
    out["_maps"] = maps
    return out


def floodplain_inputs(cache: Path) -> tuple[list[Input], list[dict]]:
    """The layer files as record inputs (path, checksum, size, address) and their provenance."""
    path = cache / PROVENANCE
    if not path.exists():
        return [], []
    prov = {f["file"]: f for f in json.loads(path.read_text())["files"]}
    inputs, rows = [Input.of(path, root=paths.ROOT)], []
    for layer in (PRELIM, EFFECTIVE, NYC_500):
        for name in (layer.name, RAW[layer.name]):
            f = cache / FLOODPLAIN / name
            if not f.exists():
                continue
            row = prov.get(name, {})
            inputs.append(Input.of(f, root=paths.ROOT, url=row.get("url", "")))
            rows.append(
                {
                    k: row[k]
                    for k in (
                        "file",
                        "url",
                        "retrieved_utc",
                        "sha256",
                        "bytes",
                        "label",
                        "publisher",
                        "layer_name",
                        "title",
                        "dataset_id",
                        "rowsUpdatedAt_utc",
                    )
                    if k in row
                }
                | {"file": name}
            )
    return inputs, rows


def overshoot_note(overshoot: dict, peaks: list[float]) -> str:
    top = [f"{p:g}" for p in peaks[-3:]]
    parts = [
        f"{k} m: {overshoot[k]['cells_above_0_1m']} cells more than 0.10 m above, median "
        f"{overshoot[k]['median_m']} m, 99th percentile {overshoot[k]['p99_m']} m"
        for k in top
    ]

    def trend(values) -> str:
        if all(b > a for a, b in zip(values, values[1:], strict=False)):
            return "rises with every rung"
        if all(b >= a for a, b in zip(values, values[1:], strict=False)):
            return "does not fall"
        return "does not rise steadily"

    counts = [overshoot[k]["cells_above_0_1m"] for k in top]
    median = [overshoot[k]["median_m"] for k in top]
    p99 = [overshoot[k]["p99_m"] for k in top]
    return (
        "The solver's peak level on the wet land cells read, less the boundary peak, on the "
        "top rungs run: "
        + "; ".join(parts)
        + f". Over these rungs the count of cells more than 0.10 m above {trend(counts)}, the "
        f"median {trend(median)} and the 99th percentile {trend(p99)}."
        + " Lower rungs are in numbers.solver_level_above_boundary_peak (coastal_questions.md, "
        "Q31)."
    )


def floodplain_notes(cmp: dict) -> list[str]:
    if not cmp.get("available"):
        return ["FEMA's flood hazard zones are not in the cache; step 6 is not judged."]
    eff = cmp.get("effective", {})
    a = cmp["area_m2"]
    return [
        "Step 6 compares with FEMA's preliminary flood hazard zones (Prelim_NFHL service, layer "
        "S_FLD_HAZ_AR, DFIRM_ID "
        f"{', '.join(cmp['dfirm_id'])}, source {', '.join(cmp['source_cit'])}). The layer's "
        "metadata carries no date; that it is the 2015 preliminary map for New York City "
        "is an inference from the study id. Base flood elevations (STATIC_BFE) are in "
        f"{', '.join(cmp['bfe_units'])}; ranges by zone, ft: {cmp['bfe_range_ft_by_zone']}.",
        "FEMA's zones include wave effects (VE zones; base flood elevations include wave setup "
        "and runup) while the model is still water, so FEMA's 1% area is expected to be the "
        f"larger. VE is {cmp['ve_share_of_one_pct_area']:.1%} of FEMA's 1% area in the square "
        f"({a['one_pct_ve']} of {a['one_pct']} m2).",
        "The effective map (NFHL, the map in force) has "
        f"{eff.get('one_pct_area_m2', 'n/a')} m2 of 1% annual-chance area (zones "
        f"{eff.get('zones', 'n/a')}, vertical datum {eff.get('v_datum', 'n/a')}) in the square; "
        "it is read only to state that, not compared.",
        "The City's 'Future Floodplain 2020s' 500-year layer (NYC Open Data aqw3-vugz, 2013, with "
        "11 inches of sea-level rise) is in the cache for reference only and is not judged "
        "against. The City's '2020s 100-year' layer is no longer in the NYC Open Data catalogue.",
    ]


def floodplain_checks(cmp: dict) -> list[Check]:
    out = []
    for key, name, t in (("one_pct", "1%", 100), ("point_two_pct", "0.2%", 500)):
        rule = (
            f"hit rate of the model's wet cells at the low source's {t}-year level against "
            f"FEMA's preliminary {name} annual-chance area, at least {FLOODPLAIN_HIT_RATE} "
            "(plan C9 [P])"
        )
        c = cmp.get("compared", {}).get(key) if cmp.get("available") else None
        if not c or c.get("level_m") is None:
            reason = (
                "the FEMA preliminary flood hazard zones are not in the cache"
                if not cmp.get("available")
                else (c or {}).get("reason", "no level")
            )
            out.append(
                Check(
                    f"FEMA {name} area (hit rate)",
                    rule,
                    None,
                    None,
                    FLOODPLAIN_HIT_RATE,
                    proposed=True,
                    note=f"unit: share of FEMA's wet cells. Not judged: {reason}",
                )
            )
            continue
        out.append(
            Check(
                f"FEMA {name} area (hit rate)",
                rule,
                c["hit_rate"] is not None and c["hit_rate"] >= FLOODPLAIN_HIT_RATE,
                c["hit_rate"],
                FLOODPLAIN_HIT_RATE,
                proposed=True,
                note=(
                    f"unit: share of FEMA's wet cells (5 m cells read as C2 reads them, open "
                    f"water excluded); level {c['level_m']} m NAVD88, depth interpolated "
                    f"between rungs {c['rungs_interpolated']} m; false-alarm share "
                    f"{c['false_alarm_share']}, critical success index {c['csi']}; cells "
                    f"wet in the model {c['model_wet']}, in FEMA's area {c['fema_wet']}, "
                    f"both {c['hits']}"
                ),
            )
        )
    return out


# --- the check --------------------------------------------------------------------------------


def word(v: bool | None) -> str:
    return "not judged" if v is None else ("pass" if v else "fail")


def main() -> int:
    from flood_lab.coastal.hazard import hazard_band
    from flood_lab.risk import event_loss as el

    cache = paths.CACHE
    footprints = el.study_footprints(cache)
    exposures = el.read_exposures()
    blds = exposures[exposures["asset_type"] == "building"].reset_index(drop=True)
    detail = pd.read_csv(cache / el.BUILDINGS_DETAIL, low_memory=False)
    fp_ids = footprints["doitt_id"].tolist()
    cols = el.wall_columns(fp_ids, detail, blds["LocNumber"].tolist())
    have = cols >= 0
    locs = blds["LocNumber"][have].tolist()
    doitt = [fp_ids[c] for c in cols[have]]

    from flood_lab.checks import c6_loss

    before = c6_loss.digest()
    reader = Reader(cache, footprints)
    runs = rungs_finished(cache)
    peaks = sorted(runs)
    if not peaks:
        raise SystemExit("c9: no ladder rung has finished")
    per = {p: reader.run(runs[p]) for p in peaks}
    walls = np.stack([per[p]["walls"][cols[have]] for p in peaks], axis=1).astype("float64")
    ladder = cb.BuildingLadder.from_rungs(peaks, walls, locs)

    replay_dir = cache / run_levels.RUNS / "sandy_replay"
    replay_peak = float(
        json.loads((replay_dir / "spec.json").read_text())["coastal"]["boundary_peak_m"]
    )
    replay = reader.run(replay_dir)
    sandy = replay["walls"][cols[have]].astype("float64")
    tub = {p: reader.bathtub(p)[cols[have]] for p in ALL_RUNGS}
    motf, motf_whole = reader.motf()
    motf, motf_whole = motf[cols[have]], motf_whole[cols[have]]

    # --- step 1: the rain route and the buildings read ---
    rain = pd.read_csv(RAIN_BUILDINGS, dtype={"failure": str}, low_memory=False)
    rain["failure"] = rain["failure"].fillna("")
    page = json.loads(RAIN_PAGE.read_text())["assets"]["buildings"]
    read = ladder.read()
    not_read = sorted(np.array(locs)[~read].tolist())
    no_fp = sorted(blds["LocNumber"][~have].tolist())
    rain_no_fp = sorted(rain.loc[rain["failure"] == el.NOT_IN_HAZARD, "LocNumber"])
    rain_not_read = sorted(rain.loc[rain["failure"] == el.NOT_READ, "LocNumber"])
    no_curve = blds["curve_id"][have].eq("").to_numpy()
    wl = ladder.wetting_levels()
    wet_any = np.isfinite(wl)
    by_reason = {
        el.NOT_IN_HAZARD: len(no_fp),
        el.NOT_READ: len(not_read),
    }
    loss_stage = {
        "no structure curve, wet at some rung (C10 leaves out, A-12)": int(
            (no_curve & wet_any).sum()
        ),
        "no structure curve, dry on every rung run": int((no_curve & read & ~wet_any).sum()),
    }
    rain_read = len(rain) - len(rain_no_fp) - len(rain_not_read)
    count_gap = int(read.sum()) - rain_read
    same_sets = no_fp == rain_no_fp and not_read == rain_not_read

    route_ok = None
    route_diff = None
    rain_store = cache / "f4" / "frequency_cover" / "per_run" / f"{RAIN_ROUTE_RUN}.npz"
    if rain_store.exists() and (cache / "f4" / "runs" / RAIN_ROUTE_RUN / "zsmax.tif").exists():
        mine = reader.fresh_walls(cache / "f4" / "runs" / RAIN_ROUTE_RUN)
        with np.load(rain_store, allow_pickle=False) as z:
            stored = z["walls"].astype("float64")
        nan_differ = int((np.isnan(mine) != np.isnan(stored)).sum())
        both = np.isfinite(mine) & np.isfinite(stored)
        route_diff = float(np.abs(mine[both] - stored[both]).max())
        route_ok = nan_differ == 0 and route_diff <= ROUTE_TOL_M
    grid = grid_identity(cache, [runs[p] for p in peaks] + [replay_dir])
    masks_same = all(bool(per[p]["same_mask"]) for p in peaks) and bool(replay["same_mask"])

    # reproducible: the first rung read again from its zsmax.tif, not the cache
    again = reader.fresh_walls(runs[peaks[0]])[cols[have]]
    repro_diff = int((~np.isclose(again, walls[:, 0], rtol=0, atol=0, equal_nan=True)).sum())

    # --- hazard levels ---
    band = hazard_band()
    levels = {
        k: {
            str(t): (None if np.isnan(c.level(t)) else round(float(c.level(t)), 3))
            for t in MARKED_Y
        }
        for k, c in band.curves.items()
    }
    wl_read = wl[np.isfinite(wl)]
    distribution = {
        k: {t: int((wl_read <= v).sum()) if v is not None else None for t, v in lv.items()}
        for k, lv in levels.items()
    }
    above_top = {
        k: [t for t, v in lv.items() if v is not None and v > ladder.top_m]
        for k, lv in levels.items()
    }
    fpl_cmp = floodplain_comparison(cache, runs, peaks, band)
    fpl_maps = fpl_cmp.pop("_maps", {})
    fpl_inputs, fpl_prov = floodplain_inputs(cache)
    for row, inp in zip(fpl_prov, fpl_inputs[1:], strict=True):
        if "sha256" in row:
            row["sha256_matches_file"] = row["sha256"] == inp.sha256

    # --- checks ---
    falls = ladder.falls(cb.FALL_TOL_M)
    n_falls = int(falls.sum())
    n_read = int(read.sum())
    sandy_gap = None
    if REPLAY_RUNG_M in peaks:
        sandy_gap = cb.replay_agreement(
            walls[:, peaks.index(REPLAY_RUNG_M)],
            sandy,
            rung_peak_m=REPLAY_RUNG_M,
            replay_peak_m=replay_peak,
        )
    over, over_dry_tub = {}, {}
    over_any = np.zeros(len(locs), bool)
    for i, p in enumerate(peaks):
        d = np.nan_to_num(walls[:, i], nan=0.0)
        t = np.nan_to_num(tub[p], nan=0.0)
        exceed = (d >= cb.DRY_M) & (d > t + BATHTUB_TOL_M)
        over[f"{p:g}"] = int(exceed.sum())
        over_dry_tub[f"{p:g}"] = int((exceed & (t < cb.DRY_M)).sum())
        over_any |= exceed
    solver_wet_any = (np.nan_to_num(walls, nan=0.0) >= cb.DRY_M).any(axis=1)
    over_share = float(over_any.sum() / max(1, solver_wet_any.sum()))
    overshoot = level_above_peak(runs, peaks, reader.skip)

    checks = [
        Check(
            "rungs used (count of 11)",
            "the eleven rungs of the plan (nine of Scope A, 1.5 to 5.5 m, and the two of D2, 6.0 "
            "and 6.5 m) have finished; with fewer, the transfer functions hold at the top rung "
            "run and this check is not judged (plan C9)",
            True if len(peaks) == len(ALL_RUNGS) else None,
            len(peaks),
            len(ALL_RUNGS),
            note=f"unit: rungs; used {', '.join(f'{p:g}' for p in peaks)} m NAVD88"
            + (
                "; not finished: "
                + ", ".join(f"{p:g}" for p in ALL_RUNGS if p not in peaks)
                + " m (re-run `just flood-c9` when they are in)"
                if len(peaks) < len(ALL_RUNGS)
                else ""
            ),
        ),
        Check(
            "rain route takes coastal runs unchanged",
            "every coastal run's zsmax.tif has the rain runs' grid and model files, and the rain "
            "function re-run here reproduces the wall depths the F4 check stored for a rain run",
            None if route_ok is None else bool(route_ok and not grid["differ"] and masks_same),
            route_diff,
            ROUTE_TOL_M,
            note=(
                f"unit: m (largest difference at a building, {RAIN_ROUTE_RUN}); "
                f"runs with another grid or model: {grid['differ'] or 'none'}; masks identical "
                f"on every run: {masks_same}"
            ),
        ),
        Check(
            "buildings read against the rain study",
            "buildings read differ from the rain study's read count by no more than its "
            "'left out' list explains (the same buildings without a footprint and without a "
            "readable band); plan C9's stop",
            bool(count_gap == 0 and same_sets),
            count_gap,
            0,
            note=(
                f"unit: buildings; read here {n_read}, rain {rain_read} (= {len(rain)} less "
                f"{len(rain_no_fp)} without a footprint and {len(rain_not_read)} not read); "
                f"same buildings in both lists: {same_sets}"
            ),
        ),
        Check(
            "depth does not fall as the peak rises",
            f"buildings whose wall depth falls by more than {cb.FALL_TOL_M} m from a lower rung "
            "to a higher one; plan C9 (stop above 1% of buildings)",
            n_falls <= FALLS_LIMIT,
            n_falls,
            FALLS_LIMIT,
            note=(
                f"unit: buildings, of {n_read} read ({n_falls / max(1, n_read):.2%}); the "
                "transfer function uses the running maximum, so it never falls"
            ),
        ),
        Check(
            "3.5 m rung against the Sandy replay",
            "at buildings wet in both, the median of the 3.5 m rung's wall depth less the "
            "replay's equals the difference of the two boundary peaks within 0.10 m (plan C9, as "
            "C3)",
            None
            if sandy_gap is None or not sandy_gap["buildings_wet_in_both"]
            else abs(sandy_gap["median_gap_less_peak_gap_m"]) <= REPLAY_TOL_M,
            None if sandy_gap is None else round(sandy_gap["median_gap_less_peak_gap_m"], 4),
            REPLAY_TOL_M,
            note=(
                "unit: m; "
                + (
                    "the 3.5 m rung has not run"
                    if sandy_gap is None
                    else f"{sandy_gap['buildings_wet_in_both']} buildings wet in both; median gap "
                    f"{sandy_gap['median_gap_m']:.3f} m, peaks {REPLAY_RUNG_M} and "
                    f"{replay_peak} m"
                )
            ),
        ),
        *floodplain_checks(fpl_cmp),
        Check(
            "solver against the bathtub at the buildings",
            "share of the buildings wet on some rung whose solver wall depth exceeds the "
            "bathtub's by more than 0.10 m (C4's tolerance) on any rung; reported beside a "
            "proposed 1% [P]",
            None,
            round(over_share, 5),
            BATHTUB_SHARE_LIMIT,
            proposed=True,
            note=(
                "unit: share of buildings. Not judged: the plan sets no limit for buildings "
                "(step 7 is a cross-check) and the measure mixes two effects the bathtub cannot "
                "bound at 1 m: pixels the 1 m bathtub does not reach (cut off by a curb or wall "
                "narrower than a 5 m cell) and the solver's level standing above the boundary "
                "peak on the high rungs (coastal_questions.md, Q31). Count per rung: "
                f"{over}; of which the bathtub is dry at the walls: {over_dry_tub}"
            ),
        ),
        Check(
            "table reproducible",
            "the first rung's wall depths read a second time from its zsmax.tif, not from the "
            "cache, equal the first reading at every building",
            repro_diff == 0,
            repro_diff,
            0,
            note="unit: buildings that differ",
        ),
    ]
    after = c6_loss.digest()
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    checks.append(
        Check(
            "rain results on disk unchanged",
            "SHA-256 of every file under site/flood/data/f6, f7, f11 before and after this check "
            "(plan: rain results must not change)",
            not changed and bool(before),
            len(changed),
            0,
            note=f"unit: files changed, of {len(before)}; changed: {changed or 'none'}",
        )
    )
    record_passed = Record(id="c9", stage="C9", title="", checks=checks).passed

    # --- table ---
    motf_col = np.where(motf_whole, motf, np.nan)
    extra = {
        "sandy_replay_m": sandy,
        "motf_sandy_m": motf_col,
        **{f"bathtub_m_at_{round(p * 100):03d}": tub[p] for p in ALL_RUNGS},
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_text_atomic(OUT, cb.table_text(ladder, doitt, extra))
    long_rows = [
        (loc, f"{p:g}", cb._fmt(walls[j, i]), int(per[p]["wet"][cols[have]][j]))
        for i, p in enumerate(peaks)
        for j, loc in enumerate(locs)
    ]
    long_path = cache / STORE / "building_rung_depths.csv"
    write_text_atomic(
        long_path,
        "LocNumber,peak_m,depth_m,wet_pixels_in_band\n"
        + "".join(f"{a},{p},{d},{w}\n" for a, p, d, w in long_rows),
    )

    # --- Sandy at the buildings ---
    replay_wet = np.nan_to_num(sandy, nan=0.0) >= cb.DRY_M
    motf_wet = np.nan_to_num(motf_col, nan=0.0) >= cb.DRY_M
    both_read = np.isfinite(sandy) & np.isfinite(motf_col)
    hits = int((replay_wet & motf_wet & both_read).sum())
    misses = int((~replay_wet & motf_wet & both_read).sum())
    fa = int((replay_wet & ~motf_wet & both_read).sum())
    wet2 = replay_wet & motf_wet & both_read
    sandy_motf = {
        "buildings_compared": int(both_read.sum()),
        "outside_motf_window": int((np.isfinite(sandy) & ~motf_whole).sum()),
        "wet_replay": int((replay_wet & both_read).sum()),
        "wet_motf": int((motf_wet & both_read).sum()),
        "wet_both": hits,
        "motf_only": misses,
        "replay_only": fa,
        "hit_rate": round(hits / (hits + misses), 4) if hits + misses else None,
        "false_alarm_share": round(fa / (hits + fa), 4) if hits + fa else None,
        "median_replay_less_motf_m": round(float(np.median(sandy[wet2] - motf_col[wet2])), 3)
        if wet2.any()
        else None,
        "transfer_at_replay_peak_wet": int(
            (np.nan_to_num(ladder.depth(replay_peak), nan=0.0) >= cb.DRY_M).sum()
        ),
    }

    c2 = json.loads((paths.RECORDS / "c2.json").read_text())["numbers"]["extent"]
    patch = c2.get("largest_miss_patch")
    if patch:
        from flood_lab.domain import GRID

        only = (~replay_wet & motf_wet & both_read).nonzero()[0]
        centres = footprints.geometry.iloc[cols[have][only]].centroid
        south = GRID.north - GRID.height * GRID.cell
        east_km = (centres.x.to_numpy() - GRID.west) / 1000
        north_km = (centres.y.to_numpy() - south) / 1000
        near = np.hypot(east_km - patch["centre_km_east"], north_km - patch["centre_km_north"])
        sandy_motf["motf_only_near_c2_miss_patch"] = int((near <= PATCH_RADIUS_KM).sum())
    wet_per_rung = {f"{p:g}": int(c) for p, c in zip(peaks, ladder.wet_counts(), strict=True)}
    tub_per_rung = {
        f"{p:g}": int((np.nan_to_num(tub[p], nan=0.0) >= cb.DRY_M).sum()) for p in ALL_RUNGS
    }
    numbers = {
        "rungs_used": [float(p) for p in peaks],
        "rungs_used_of": f"{len(peaks)} of {len(ALL_RUNGS)} rungs",
        "buildings": {
            "in_exposures": len(blds),
            "with_footprint": int(have.sum()),
            "read": n_read,
            "left_out_by_reason": by_reason,
            "loss_stage_groups": loss_stage,
            "rain_page": {
                "count": page["count"],
                "in_sums": page["in_sums"],
                "left_out_by_reason": page["left_out_by_reason"],
            },
            "wet_at_lowest_rung": int(ladder.wet_at_lowest().sum()),
            "dry_at_top_rung": int((read & ~wet_any).sum()),
        },
        "wet_per_rung": wet_per_rung,
        "bathtub_wet_per_rung": tub_per_rung,
        "sandy_replay": {
            "boundary_peak_m": replay_peak,
            "wet": int(replay_wet.sum()),
            "against_rung_3_5": sandy_gap,
            "against_motf": sandy_motf,
        },
        "hazard_levels_m": levels,
        "wetting_level_at_or_below": distribution,
        "hazard_levels_above_top_rung": above_top,
        "solver_level_above_boundary_peak": overshoot,
        "floodplain": fpl_cmp,
        "floodplain_sources": fpl_prov,
        "falls": {
            "buildings": n_falls,
            "largest_m": round(float(ladder.largest_fall_m().max()), 3),
        },
        "grid": grid,
    }

    figs = figures(
        footprints,
        cols[have],
        ladder,
        levels,
        wet_per_rung,
        tub_per_rung,
        sandy,
        walls,
        peaks,
        motf_col,
        replay_peak,
        sandy_motf,
        word(record_passed),
    )
    if fpl_maps:
        figs.append(floodplain_figure(fpl_maps, fpl_cmp, peaks, word(record_passed)))

    inventory = [
        "Rain route (step 1). A run's peak water level on the 5 m cells (zsmax.tif) becomes "
        "depth on the 1 m pixels by at_assets.masked_depth: level less ground (model terrain "
        "f3/model/dem_model_1m.tif with buildings raised, never below the cell's lowest sub-grid "
        "level zb_5m.tif, CH-21), floored at 0; pixels of 5 m cells at least half under "
        "footprints (buildings_1m.tif) and of cells holding water from the start (zb below 0 m) "
        "are not read. Depth at a building is at_assets.building_wall_depths (rule D-1): the "
        "deepest readable pixel in a 2 m band around its footprint, outside every footprint; "
        "NaN when the band has no readable pixel.",
        "Footprints: f3_model.study_footprints (NYC building footprints with their "
        "representative point in the study area), in that order; joined to the buildings of "
        "site/flood/data/exposures.csv by detail_doitt_id of assets/buildings_detail.csv "
        "(event_loss.wall_columns).",
        "Rain counts on the page: "
        f"{page['count']} buildings, {page['in_sums']} in the sums, {page['left_out']} left out by "
        f"reason {json.dumps(page['left_out_by_reason'])}; the remaining "
        f"{page['count'] - page['in_sums'] - page['left_out']} have no structure curve and were "
        "dry in every rain run (no loss, not a failure). Two reasons depend only on footprints "
        "and masks (no footprint; band not readable) and apply unchanged here; the other two "
        "(no curve and wet; a BD rule failed when wet) depend on which runs wet the building and "
        "belong to C10.",
        "What the coastal runs needed: nothing beyond the rain route. Every coastal run holds "
        "zsmax.tif on the rain runs' 5 m grid, built from the same model files (sfincs.dep, "
        "msk, ind, subgrid identical by checksum); masked_depth reads only zsmax.tif and the "
        "F3 model rasters. The one difference is the run's start: both start at 0 m NAVD88, so "
        "the 'standing water' mask is the same.",
    ]
    notes = inventory + [
        "Transfer function: depth at the walls against the peak still-water level at the river "
        "boundary, linear between rungs, 0 below the wetting level, held at the top rung above "
        "it (no extrapolation). It uses the running maximum over the rungs.",
        "Wetting level: first level with wall depth at least 0.05 m (the rain study's dry "
        "threshold [P]), interpolated between the last dry and the first wet rung; for a "
        "building already wet at the lowest rung, depth is taken to fall one for one with the "
        "peak below it [P] (coastal_questions.md, Q30).",
        "Coastal and rain depths at a building are the same measure here (rule D-1), unlike the "
        "substations.",
        "Sandy: the replay's wall depths by the same rule; FEMA's Sandy depth grid (MOTF) read at "
        "the same band pixels (feet to metres; nodata inside its window counted dry; buildings "
        "whose band leaves the window not compared).",
        f"Sandy against MOTF at the buildings: {sandy_motf['wet_both']} wet in both, "
        f"{sandy_motf['motf_only']} wet in MOTF only, {sandy_motf['replay_only']} in the replay "
        f"only; {sandy_motf.get('motf_only_near_c2_miss_patch', 'n/a')} of the "
        f"MOTF-only buildings lie within {PATCH_RADIUS_KM} km of the largest patch C2 found "
        "wet in MOTF and never wet in the model "
        f"(median cell bed level {patch['zb_median_m'] if patch else 'n/a'} "
        "m NAVD88). Reported, not judged (the plan sets no limit for it).",
        overshoot_note(overshoot, peaks),
        *floodplain_notes(fpl_cmp),
        "Still water only; waves excluded. Screening grade.",
        DISCLAIMER,
    ]
    params = [
        Parameter("ladder peaks, m NAVD88", list(ALL_RUNGS), "I", "plan C9 and decision D2"),
        Parameter("dry threshold, m", cb.DRY_M, "P"),
        Parameter("wall band, m", 2.0, "I", "rain study rule D-1 (at_assets.BAND_M)"),
        Parameter("fall tolerance, m", cb.FALL_TOL_M, "I", "plan C9"),
        Parameter("bathtub share limit", BATHTUB_SHARE_LIMIT, "P"),
        Parameter("floodplain hit rate", FLOODPLAIN_HIT_RATE, "P"),
    ]
    Record(
        id="c9",
        stage="C9",
        title="Building transfer functions: peak still-water level to depth at each building",
        inputs=[
            Input.of(OUT, root=paths.ROOT),
            Input.of(RAIN_BUILDINGS, root=paths.ROOT),
            Input.of(RAIN_PAGE, root=paths.ROOT),
            *fpl_inputs,
        ],
        parameters=params,
        numbers=numbers,
        tables={
            "wet_per_rung": {
                "columns": ["peak_m", "solver_wet", "bathtub_wet", "solver_above_bathtub_0_1m"],
                "rows": [
                    [p, wet_per_rung.get(f"{p:g}"), tub_per_rung[f"{p:g}"], over.get(f"{p:g}")]
                    for p in ALL_RUNGS
                ],
            }
        },
        checks=checks,
        figures=figs,
        notes=notes,
    ).write(paths.RECORDS)
    print(
        json.dumps(
            {
                "rungs": numbers["rungs_used_of"],
                "c9": word(record_passed),
                "read": n_read,
                "falls": n_falls,
                "sandy_gap": sandy_gap,
                "bathtub_share": over_share,
            }
        )
    )
    return 0


# --- figures ----------------------------------------------------------------------------------


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _save_fig(fig, name: str) -> str:
    FIGURES.mkdir(parents=True, exist_ok=True)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=140, metadata={"Software": None}, facecolor="white")
    path = FIGURES / name
    write_bytes = path.with_name(path.name + ".part")
    write_bytes.write_bytes(buffer.getvalue())
    os.replace(write_bytes, path)
    _plt().close(fig)
    return str(path.relative_to(paths.ROOT))


def _footer(fig, lines: list[str], size: float = 6.5) -> float:
    """Footer text wrapped to the figure's width; returns the share of the height it takes."""
    import textwrap

    width = int(fig.get_figwidth() * 125 / size)
    wrapped = [w for line in lines for w in textwrap.wrap(line, width)]
    fig.text(0.01, 0.005, "\n".join(wrapped), fontsize=size, va="bottom")
    return 0.02 + len(wrapped) * size * 1.3 / 72 / fig.get_figheight()


def _rungs_line(peaks: list[float]) -> str:
    missing = [p for p in ALL_RUNGS if p not in peaks]
    return (
        f"Rungs used: {len(peaks)} of {len(ALL_RUNGS)} ({', '.join(f'{p:g}' for p in peaks)} m)"
        + (f"; not finished: {', '.join(f'{p:g}' for p in missing)} m" if missing else "")
    )


def figures(
    footprints,
    columns,
    ladder,
    levels,
    wet_per_rung,
    tub_per_rung,
    sandy,
    walls,
    peaks,
    motf,
    replay_peak,
    sandy_motf,
    verdict,
) -> list[str]:
    plt = _plt()
    from matplotlib import colors

    out = []
    source = (
        "Sources: SFINCS 2.5.0 on the F3 model (USGS 3DEP 1 m lidar, 5 m cells, NYC building "
        "footprints); boundary NOAA 8518750 Sandy series rescaled to each peak; depth at the walls "
        "by the rain study's rule D-1."
    )
    tail = f"Verdict C9: {verdict}. Still water; waves excluded. Screening grade. " + DISCLAIMER
    wl = ladder.wetting_levels()
    read = ladder.read()

    # 1. map of wetting level
    fig, ax = plt.subplots(figsize=(9.5, 8.6))
    geo = footprints.iloc[columns].reset_index(drop=True).copy()
    geo["wl"] = wl
    edges = np.arange(
        np.floor(np.nanmin(wl) * 2) / 2 if np.isfinite(wl).any() else 1.0, ladder.top_m + 0.51, 0.5
    )
    cmap = colors.ListedColormap(plt.get_cmap("Blues")(np.linspace(1.0, 0.35, len(edges) - 1)))
    norm = colors.BoundaryNorm(edges, cmap.N)
    geo[read & ~np.isfinite(wl)].plot(ax=ax, color="#e3e3e3", linewidth=0)
    geo[~read].plot(ax=ax, color="#c0392b", linewidth=0)
    wet = geo[np.isfinite(wl)]
    wet.plot(ax=ax, column="wl", cmap=cmap, norm=norm, linewidth=0)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    bar = fig.colorbar(sm, ax=ax, shrink=0.6, pad=0.01)
    bar.set_label("Wetting level: peak still-water level at the river boundary, m NAVD88")
    c = levels["central"]
    for t, v in c.items():
        if v is not None:
            bar.ax.axhline(v, color="#c0392b", lw=1.6)
            bar.ax.text(
                -0.15,
                v,
                f"{t}-y",
                transform=bar.ax.get_yaxis_transform(),
                va="center",
                ha="right",
                fontsize=7.5,
                color="#c0392b",
                clip_on=False,
            )
    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(color="#e3e3e3", label=f"dry at the top rung ({ladder.top_m:g} m)"),
            Patch(color="#c0392b", label="not read (no readable pixel in the wall band)"),
        ],
        loc="lower left",
        fontsize=8,
    )
    ax.set_axis_off()
    fig.suptitle(
        "Wetting level of each building (first level with 0.05 m at its walls)", fontsize=11
    )
    bottom = _footer(
        fig,
        [
            source,
            _rungs_line(peaks) + ". Red ticks on the scale: central hazard curve (CHS mean) 10-, "
            "100-, 1,000-year levels.",
            tail,
        ],
    )
    fig.tight_layout(rect=(0, bottom, 1, 0.95))
    out.append(_save_fig(fig, "wetting_map.png"))

    # 2. histogram of wetting levels with the hazard levels
    fig, ax = plt.subplots(figsize=(10, 5.6))
    v = wl[np.isfinite(wl)]
    lo = np.floor((v.min() if v.size else 1.0) * 10) / 10
    bins = np.round(np.arange(lo, ladder.top_m + 0.1001, 0.1), 1)
    ax.hist(v, bins=bins, color="#1f5fbf", edgecolor="white", linewidth=0.5)
    styles = {"low": ":", "central": "-", "high": "--"}
    top = ax.get_ylim()[1]
    for k, lv in levels.items():
        for t, z in lv.items():
            if z is None:
                continue
            ax.axvline(z, color="#c0392b", ls=styles[k], lw=1.0 if k != "central" else 1.6)
            if k == "central":
                ax.text(z, top * 0.97, f" {t}-y\n {z:.2f} m", fontsize=8, color="#c0392b", va="top")
    ax.axvline(ladder.top_m, color="#555", lw=0.8)
    ax.text(ladder.top_m, top * 0.75, " top\n rung", ha="left", fontsize=8, color="#555")
    from matplotlib.lines import Line2D

    ax.legend(
        handles=[
            Line2D([], [], color="#c0392b", ls=styles[k], label=f"{k} hazard curve")
            for k in ("low", "central", "high")
        ],
        fontsize=8,
        loc="upper left",
    )
    ax.set_xlabel("Wetting level, m NAVD88 (peak still-water level at the river boundary)")
    ax.set_ylabel("Buildings per 0.1 m")
    ax.grid(alpha=0.3, axis="y")
    dry = int((read & ~np.isfinite(wl)).sum())
    ax.set_title(
        f"Wetting levels of {v.size:,} buildings; {dry:,} dry at the top rung, "
        f"{int((~read).sum())} not read",
        fontsize=11,
    )
    bottom = _footer(
        fig,
        [
            source,
            _rungs_line(peaks)
            + ". Hazard levels: hazard_band() (CHS 13850 mean and 95% limit, FEMA "
            "preliminary K-49 with NOAA below 10 years), shifted to 2026.",
            tail,
        ],
    )
    fig.tight_layout(rect=(0, bottom, 1, 1))
    out.append(_save_fig(fig, "wetting_histogram.png"))

    # 3. count wet per rung, solver against bathtub
    fig, ax = plt.subplots(figsize=(9, 5.6))
    xs = [float(p) for p in ALL_RUNGS]
    ax.plot(
        xs,
        [tub_per_rung[f"{p:g}"] for p in ALL_RUNGS],
        color="#8a8a8a",
        ls="--",
        marker="s",
        ms=5,
        label="bathtub (connected, C4's rule)",
    )
    ax.plot(
        peaks,
        [wet_per_rung[f"{p:g}"] for p in peaks],
        color="#1f5fbf",
        marker="o",
        ms=6,
        lw=2,
        label="SFINCS ladder",
    )
    n_replay = int((np.nan_to_num(sandy, nan=0.0) >= cb.DRY_M).sum())
    ax.plot(
        [replay_peak],
        [n_replay],
        marker="D",
        ms=8,
        color="#e67e22",
        ls="none",
        label=f"Sandy replay (peak {replay_peak:.3f} m)",
    )
    if sandy_motf["wet_motf"]:
        ax.plot(
            [replay_peak],
            [sandy_motf["wet_motf"]],
            marker="^",
            ms=8,
            color="#2e8b57",
            ls="none",
            label="FEMA Sandy depth grid (MOTF), in its window",
        )
    ax.set_xlabel("Peak still-water level at the river boundary, m NAVD88")
    ax.set_ylabel("Buildings with at least 0.05 m at the walls")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    ax.set_title("Buildings wet per rung: solver against bathtub", fontsize=11)
    bottom = _footer(fig, [source, _rungs_line(peaks) + ".", tail])
    fig.tight_layout(rect=(0, bottom, 1, 1))
    out.append(_save_fig(fig, "wet_per_rung.png"))

    # 4. Sandy: replay against the 3.5 m rung and against MOTF
    if REPLAY_RUNG_M in peaks:
        fig, axes = plt.subplots(1, 2, figsize=(11, 5.4))
        r = walls[:, peaks.index(REPLAY_RUNG_M)]
        pairs = (
            (
                axes[0],
                sandy,
                r,
                f"Sandy replay ({replay_peak:.3f} m)",
                f"{REPLAY_RUNG_M:g} m rung",
                "#1f5fbf",
            ),
            (
                axes[1],
                sandy,
                motf,
                f"Sandy replay ({replay_peak:.3f} m)",
                "FEMA Sandy depth grid (MOTF)",
                "#2e8b57",
            ),
        )
        for ax, x, y, xl, yl, col in pairs:
            ok = np.isfinite(x) & np.isfinite(y) & ((x >= cb.DRY_M) | (y >= cb.DRY_M))
            ax.scatter(x[ok], y[ok], s=5, alpha=0.4, color=col, linewidths=0)
            m = float(np.nanmax(np.r_[x[ok], y[ok], 0.5]))
            ax.plot([0, m], [0, m], color="#555", lw=0.8, ls=":")
            ax.set_xlim(0, m * 1.02)
            ax.set_ylim(0, m * 1.02)
            ax.set_xlabel(f"{xl}: depth at the walls, m")
            ax.set_ylabel(f"{yl}: depth at the walls, m")
            ax.grid(alpha=0.3)
            ax.set_title(f"{int(ok.sum()):,} buildings wet in one or both", fontsize=10)
        fig.suptitle(
            "Sandy at the buildings: replay against the ladder and against FEMA's grid", fontsize=11
        )
        bottom = _footer(
            fig,
            [
                source + " MOTF: FEMA Modeling Task Force Sandy depth grid, feet to metres.",
                _rungs_line(peaks) + ". Dotted line: equal depth.",
                tail,
            ],
        )
        fig.tight_layout(rect=(0, bottom, 1, 0.96))
        out.append(_save_fig(fig, "sandy_buildings.png"))
    return out


def floodplain_figure(maps: dict, cmp: dict, peaks: list[float], verdict: str) -> str:
    """Two panels (1% and 0.2%): model wet only, FEMA's area only, both; cells not read pale."""
    plt = _plt()
    from matplotlib import colors
    from matplotlib.patches import Patch

    from flood_lab.domain import GRID

    palette = ["#ffffff", "#ececec", "#e67e22", "#9ccf9a", "#1f5fbf"]
    cmap = colors.ListedColormap(palette)
    names = {"one_pct": "1%", "point_two_pct": "0.2%"}
    fig, axes = plt.subplots(1, 2, figsize=(12, 7.6))
    extent = (0, GRID.width * GRID.cell / 1000, 0, GRID.height * GRID.cell / 1000)
    for ax, key in zip(axes, ("one_pct", "point_two_pct"), strict=True):
        if key not in maps:
            ax.set_axis_off()
            continue
        model, fema, read = maps[key]
        cls = np.where(~read, 1, 0)
        cls = np.where(model & ~fema, 2, cls)
        cls = np.where(fema & ~model, 3, cls)
        cls = np.where(model & fema, 4, cls)
        ax.imshow(cls, cmap=cmap, vmin=-0.5, vmax=4.5, extent=extent, interpolation="nearest")
        c = cmp["compared"][key]
        ax.set_title(
            f"FEMA preliminary {names[key]} area against the model at {c['level_m']:.2f} m\n"
            f"(low source, {c['return_period_y']}-year): hit rate {c['hit_rate']:.2f}, "
            f"false-alarm share {c['false_alarm_share']:.2f}, CSI {c['csi']:.2f}",
            fontsize=9.5,
        )
        ax.set_xlabel("km east of the square's west edge")
        ax.set_aspect("equal")
    axes[0].set_ylabel("km north of the square's south edge")
    fig.legend(
        handles=[
            Patch(color=palette[4], label="wet in both"),
            Patch(color=palette[2], label="model wet only"),
            Patch(color=palette[3], label="FEMA's area only"),
            Patch(
                color=palette[1], label="not read (mostly roofed, water from the start, open water)"
            ),
        ],
        loc="upper center",
        ncol=4,
        fontsize=8.5,
        bbox_to_anchor=(0.5, 0.95),
        frameon=False,
    )
    fig.suptitle(
        "Model wet area (still water) against FEMA's preliminary flood hazard zones", fontsize=11
    )
    bottom = _footer(
        fig,
        [
            "Sources: SFINCS 2.5.0 on the F3 model (USGS 3DEP 1 m lidar, 5 m cells); FEMA "
            "Prelim_NFHL flood hazard zones (S_FLD_HAZ_AR, DFIRM_ID "
            f"{', '.join(cmp['dfirm_id'])}; 2015 preliminary map by inference from the study id); "
            "hazard levels from hazard_band() (low: FEMA preliminary K-49). Depth per 5 m cell "
            "interpolated between rungs; wet at 0.05 m.",
            _rungs_line(peaks) + ". FEMA's levels include waves (VE zones, wave setup and "
            f"runup; VE is {cmp['ve_share_of_one_pct_area']:.0%} of the 1% area); the model is "
            "still water.",
            f"Verdict C9: {verdict}. Screening grade. " + DISCLAIMER,
        ],
    )
    fig.subplots_adjust(left=0.06, right=0.98, top=0.82, bottom=bottom + 0.07, wspace=0.15)
    return _save_fig(fig, "floodplain.png")


if __name__ == "__main__":
    raise SystemExit(main())
