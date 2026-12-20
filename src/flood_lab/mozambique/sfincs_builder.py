"""Build one SFINCS model folder with HydroMT-SFINCS from a spec file (Mozambique stage M8).

Runs in the builder's own environment (as the F1 and F3 builders do), so it imports nothing from
the project::

    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 \\
        --with "rasterio<1.5.2; sys_platform == 'darwin'" --with scipy \\
        python src/flood_lab/mozambique/sfincs_builder.py <spec.json>

The spec (written by ``flood_lab.checks.m8_sfincs_build``) holds every input path and every
number; this script only assembles them, so no parameter is set here. It writes the model into
``spec["root"]`` and ``build.json`` beside it: versions, timings, mask counts, the sha256 of the
roughness table used, and every file Python opened while building (the hold-out record).

Hold-out (requirement FR-16): before anything is read, every input path is compared with
``spec["holdout_roots"]``; an audit hook then refuses any Python ``open`` below those roots and
logs every path opened. GDAL opens files in C, out of the hook's sight, which is why the input
paths themselves are checked first.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from importlib import metadata
from pathlib import Path

OPENED: set[str] = set()
ROOTS: tuple[str, ...] = ()


def _under(path: str) -> bool:
    a = os.path.abspath(path)
    return any(a == r or a.startswith(r + os.sep) for r in ROOTS)


def _hook(event: str, args: tuple) -> None:
    if event != "open" or not args:
        return
    target = args[0]
    if isinstance(target, (str, bytes, os.PathLike)):
        name = os.path.abspath(os.fsdecode(target))
        OPENED.add(name)
        if _under(name):
            raise PermissionError(f"FR-16: the M8 build may not read hold-out files: {name}")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _write_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _versions() -> dict[str, str]:
    found = {"python": sys.version.split()[0]}
    for name in ("hydromt-sfincs", "hydromt", "rasterio", "xarray", "numpy", "geopandas"):
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = "not installed"
    return found


def input_paths(spec: dict) -> list[str]:
    keys = ("elevation", "domain", "outflow", "rivers", "lulc", "weirs", "src", "dis", "crs", "obs")
    return [spec[k] for k in keys if spec.get(k)]


def check_inputs(spec: dict) -> None:
    """Refuse a spec whose inputs or model folder lie under a hold-out root."""
    global ROOTS
    ROOTS = tuple(os.path.abspath(r).rstrip(os.sep) for r in spec["holdout_roots"])
    bad = [p for p in [*input_paths(spec), spec["root"]] if _under(p)]
    if bad:
        raise PermissionError(f"FR-16: inputs under a hold-out root: {bad}")


def build(spec: dict) -> dict:
    import geopandas as gpd
    import hydromt_sfincs
    import numpy as np
    import pandas as pd
    from hydromt_sfincs import SfincsModel

    root = Path(spec["root"])
    steps: dict[str, float] = {}
    t = time.perf_counter()
    sf = SfincsModel(root=str(root), mode="w+")
    cfg = spec["config"]
    t0 = pd.Timestamp(cfg["tref"])
    t1 = pd.Timestamp(cfg["tstop"])
    sf.config.update(
        {
            "tref": t0.to_pydatetime(),
            "tstart": t0.to_pydatetime(),
            "tstop": t1.to_pydatetime(),
            **{k: v for k, v in cfg.items() if k not in ("tref", "tstop")},
        }
    )
    g = spec["grid"]
    sf.grid.create(
        x0=g["x0"],
        y0=g["y0"],
        dx=g["dx"],
        dy=g["dx"],
        nmax=g["nmax"],
        mmax=g["mmax"],
        rotation=0,
        epsg=g["epsg"],
    )
    elev = [{"elevation": spec["elevation"]}]
    sf.elevation.create(elevation_list=elev)
    if spec.get("domain"):
        sf.mask.create(include_polygon=gpd.read_file(spec["domain"]))
    else:
        sf.mask.create(zmin=-1.0e4)
    sf.mask.create_boundary(btype="outflow", include_polygon=gpd.read_file(spec["outflow"]))
    steps["grid_mask_s"] = round(time.perf_counter() - t, 1)

    t = time.perf_counter()
    rough: list[dict] = []
    table = None
    if spec.get("lulc"):
        table = Path(hydromt_sfincs.__file__).parent / "data" / "lulc" / spec["lulc_table"]
        rough = [{"lulc": spec["lulc"], "reclass_table": str(table)}]
    rivers: list[dict] = []
    if spec.get("rivers"):
        rivers = [{"centerlines": gpd.read_file(spec["rivers"])}]
    sg = spec["subgrid"]
    sf.subgrid.create(
        elevation_list=elev,
        roughness_list=rough,
        river_list=rivers,
        nr_levels=sg["nr_levels"],
        nr_subgrid_pixels=sg["nr_subgrid_pixels"],
        manning_land=sg["manning_land"],
        manning_sea=sg["manning_land"],
        rgh_lev_land=-1.0e4,
        write_dep_tif=True,
        write_man_tif=True,
    )
    steps["subgrid_s"] = round(time.perf_counter() - t, 1)

    if spec.get("weirs"):
        w = gpd.read_file(spec["weirs"])
        w["elevation"] = [
            json.loads(v) if isinstance(v, str) else [float(x) for x in v]
            for v in w["elevation_json"]
        ]
        sf.weirs.create(locations=w[["name", "elevation", "par1", "geometry"]])
    src = gpd.read_file(spec["src"])
    dis = pd.read_csv(spec["dis"], index_col=0, parse_dates=True)
    dis.columns = [int(c) for c in dis.columns]
    sf.discharge_points.create(timeseries=dis, locations=src)
    if spec.get("crs"):
        sf.cross_sections.set(gpd.read_file(spec["crs"]))
    if spec.get("obs"):
        sf.observation_points.set(gpd.read_file(spec["obs"]))
    t = time.perf_counter()
    sf.write()
    steps["write_s"] = round(time.perf_counter() - t, 1)

    msk = sf.grid.data["mask"].values
    counts = {int(k): int(v) for k, v in zip(*np.unique(msk, return_counts=True), strict=True)}
    return {
        "versions": _versions(),
        "steps_s": steps,
        "mask_counts": {
            "inactive_0": counts.get(0, 0),
            "active_1": counts.get(1, 0),
            "waterlevel_2": counts.get(2, 0),
            "outflow_3": counts.get(3, 0),
        },
        "roughness_table": {"path": str(table), "sha256": _sha256(table)} if table else None,
        "files": sorted(p.name for p in root.iterdir()),
    }


def main() -> None:
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    check_inputs(spec)
    sys.addaudithook(_hook)
    t = time.perf_counter()
    result = build(spec)
    result["wall_s"] = round(time.perf_counter() - t, 1)
    result["inputs_checked"] = input_paths(spec)
    result["opened"] = sorted(OPENED)
    result["opened_under_holdout"] = sorted(p for p in OPENED if _under(p))
    _write_json(Path(spec["root"]) / "build.json", result)
    print(json.dumps({k: result[k] for k in ("wall_s", "mask_counts", "steps_s")}))


if __name__ == "__main__":
    main()
