"""F9: the fast asset reader gives F4's per-run depths (on the cache; skipped without it)."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab import cache, paths


def test_fast_reader_equals_the_f4_per_run_files() -> None:
    root = cache.root()
    runs = ["cat_r0001", "cat_r0005", "cat_r0101"]
    need = [root / "f4" / "runs_cover" / r / "zsmax.tif" for r in runs]
    need += [root / "f4" / "frequency_cover" / "per_run" / f"{r}.npz" for r in runs]
    if not all(p.exists() for p in need):
        pytest.skip("no F4 runs in the cache")
    pytest.importorskip("geopandas")
    import rasterio

    from flood_lab.emulator.assets import Geometry
    from flood_lab.risk import event_loss as el

    geo = Geometry.build(
        root, paths.SITE / "data" / "substations.geojson", el.study_footprints(root)
    )
    for r in runs:
        with rasterio.open(root / "f4" / "runs_cover" / r / "zsmax.tif") as src:
            walls, lead = geo.depths(src.read(1))
        with np.load(root / "f4" / "frequency_cover" / "per_run" / f"{r}.npz") as z:
            assert [str(s) for s in z["site_ids"]] == geo.site_ids
            assert np.array_equal(np.isnan(walls), np.isnan(z["walls"]))
            ok = np.isfinite(walls)
            assert np.allclose(walls[ok], z["walls"][ok], rtol=0, atol=1e-6)
            assert np.allclose(lead, z["site_lead"], rtol=0, atol=1e-6)


def test_emulator_hazard_reads_an_emulated_year() -> None:
    root = cache.root()
    folder = root / "f9" / "predict" / "eval"
    if not (folder / "cat_r0101.npz").exists():
        pytest.skip("no emulated years in the cache")
    pytest.importorskip("geopandas")
    from flood_lab.domain import GRID
    from flood_lab.hazard import base

    hz = base.get("emulator", cache=root)
    assert "cat_r0101" in hz.scenarios()
    depth, rec = hz.depth("cat_r0101")
    assert depth.shape == (GRID.height, GRID.width)
    assert np.isfinite(depth).all() and (depth >= 0).all()
    assert rec["implementation"] == "emulator" and "FE5" in rec["values"]
