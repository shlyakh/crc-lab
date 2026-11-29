"""F9 dataset helpers on small synthetic inputs (offline)."""

from __future__ import annotations

import numpy as np

from flood_lab.domain import GRID, SQUARE
from flood_lab.emulator import dataset as ds


def test_priority_flood_fills_a_pit_and_drains_to_the_edge() -> None:
    z = np.array(
        [
            [5.0, 5.0, 5.0, 5.0, 5.0],
            [5.0, 4.0, 4.0, 4.0, 5.0],
            [5.0, 4.0, 1.0, 4.0, 5.0],
            [5.0, 4.0, 4.0, 4.0, 5.0],
            [5.0, 5.0, 3.0, 5.0, 5.0],
        ]
    )
    filled, receiver, order = ds.priority_flood(z)
    # the pit fills to its spill level, the 4 m ring around it (the outlet is 3 m on the edge)
    assert filled[2, 2] == 4.0
    assert (filled >= z).all()
    assert sorted(order.tolist()) == list(range(z.size))
    acc = ds.accumulation(receiver, order)
    # every interior cell drains through the outlet cell (4, 2)
    assert acc[4 * 5 + 2] >= 10
    assert acc.sum() >= z.size
    drain = (acc >= 10).reshape(z.shape)
    h = ds.hand(z, receiver, order, drain)
    assert h[4, 2] == 0.0
    assert h[2, 2] == 1.0 - 3.0


def test_storm_splits_are_disjoint_and_fixed() -> None:
    ranks = list(range(1, 151))
    s = ds.storm_splits(ranks)
    assert (len(s["train"]), len(s["val"]), len(s["test"])) == (105, 15, 30)
    assert set(s["train"]) | set(s["val"]) | set(s["test"]) == set(ranks)
    assert not set(s["train"]) & set(s["test"])
    assert not set(s["val"]) & set(s["test"])
    assert s["test"][:3] == [3, 8, 13]


def test_block_choice_takes_the_median_interior_block() -> None:
    wet = np.zeros((800, 800), dtype=bool)
    for k, (r, c) in enumerate([(160, 160), (160, 320), (160, 480), (320, 160), (320, 320)]):
        wet[r : r + 1 + k, c] = True
    row, col, cand = ds.block_choice(wet)
    assert len(cand) == 9
    counts = sorted(c["wet_cells"] for c in cand)
    assert next(c["wet_cells"] for c in cand if (c["row"], c["col"]) == (row, col)) == counts[4]


def test_target_and_centre_depth() -> None:
    zb = np.array([[1.0, 1.0, 2.0]])
    ground = np.array([[1.2, 1.0, 2.5]])
    zsmax = np.array([[1.5, np.nan, 2.3]], dtype="float32")
    h = ds.target(zsmax, zb)
    assert np.allclose(h, [[0.5, 0.0, 0.3]])
    assert np.allclose(ds.centre_depth(h, zb, ground), [[0.3, 0.0, 0.0]])


def test_bilinear_weights_reproduce_a_plane() -> None:
    fx = np.linspace(SQUARE[0] - 700, SQUARE[2] + 700, 9)
    fy = np.linspace(SQUARE[3] + 700, SQUARE[1] - 700, 9)
    idx, w = ds.bilinear_weights(fx, fy)
    assert idx.shape == (GRID.width * GRID.height, 4)
    assert np.allclose(w.sum(axis=1), 1.0)
    gx, gy = np.meshgrid(fx, fy)
    plane = 2.0 * gx - 0.5 * gy
    got = (plane.ravel()[idx] * w).sum(axis=1)
    xc = GRID.west + GRID.cell * (np.arange(GRID.width) + 0.5)
    yc = GRID.north - GRID.cell * (np.arange(GRID.height) + 0.5)
    want = (2.0 * xc[None, :] - 0.5 * yc[:, None]).ravel()
    assert np.allclose(got, want, rtol=0, atol=1e-6)
    forcing = np.zeros((1, 3, 9, 9), dtype="float32")
    forcing[0, 1] = 4.0
    forcing[0, 2] = 1.0
    f = ds.rain_fields(forcing, idx, w)
    assert np.allclose(f[0, 0], 5.0) and np.allclose(f[0, 1], 4.0)


def test_fill_nearest() -> None:
    block = np.ones((2, 3, 3))
    block[:, 0, 0] = np.nan
    block[:, 0, 1] = 7.0
    out = ds._fill_nearest(block)
    assert np.isfinite(out).all()
    assert out[0, 0, 0] in (7.0, 1.0)


def test_storm_forcing_equals_the_solver_runs_forcing() -> None:
    """On the cache (skipped without it): every catalogue run's forcing file is the dataset's."""
    import pytest

    from flood_lab import cache

    root = cache.root()
    storms = root / ds.OUT / "storms.npz"
    if not storms.exists():
        pytest.skip("no F9 dataset in the cache")
    xr = pytest.importorskip("xarray")
    z = np.load(storms)
    labels = sorted((root / "f4" / "forcing_cover").glob("cat_r*.nc"))[:10]
    assert labels
    for path in labels:
        rank = int(path.stem[5:])
        with xr.open_dataset(path) as f:
            v = f[next(iter(f.data_vars))].values
        mine = z["forcing"][rank - 1]
        k = mine.shape[0]
        assert np.array_equal(v[:k], mine)
        assert not v[k:].any()


def test_scores_count_hits_misses_and_calibration() -> None:
    from flood_lab.emulator.evaluate import Scores

    sol = np.array([0.0, 0.2, 0.4, 0.05, 0.0])
    emu = np.array([0.15, 0.2, 0.0, 0.1, 0.0])
    cells = np.ones(5, dtype=bool)
    p = np.array([0.95, 0.95, 0.05, 0.55, 0.05])
    s = Scores()
    s.add(sol, emu, cells, p, sol >= 0.05, cells, "x")
    r = s.result()
    # at 0.1 m: solver wet {1, 2}, emulator wet {0, 1, 3}: 1 hit, 1 miss, 2 false alarms
    assert r["counts_0.1"] == {"hits": 1, "misses": 1, "false_alarms": 2}
    assert r["csi_0.1"] == 0.25
    # RMSE over the solver-wet cells (>= 0.05 m): errors 0, -0.4, 0.05
    assert np.isclose(r["rmse_wet_m"], round(float(np.sqrt((0.16 + 0.0025) / 3)), 4))
    rel = {tuple(b["bin"]): b for b in r["reliability"] if b["cells"]}
    assert rel[(0.9, 1.0)]["cells"] == 2 and rel[(0.9, 1.0)]["solver_wet_share"] == 0.5
