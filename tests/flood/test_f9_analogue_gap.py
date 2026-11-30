"""The analogue's rain-gap channels of the F9 emulator's inputs (``train.Data.inputs``).

The defect found by the F8 build (2026-11-29): for the 5,000 further RainyDay years
(``predict.run(extra=True)`` swaps ``Data.scalars`` for theirs) the gap was read as the year's rain
less row ``rank - 1`` *of the extra years' scalars*, where ``rank`` is the analogue training storm's
rank, instead of less that training storm's own rain. These tests build the expected gap
independently: nearest training storm in square-mean total and peak-hour rain (each divided by its
spread over the training storms), then the year's rain less that storm's, in the same units.
Offline on a toy grid; the last two tests read the cache and are skipped without it.
"""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.emulator import train as tr

N = 4
STATIC = 7


def _toy(seed: int = 3) -> tuple[tr.Data, np.ndarray]:
    """A Data with 12 catalogue years, 6 solver runs (4 of them training storms), 4 x 4 cells."""
    rng = np.random.default_rng(seed)
    d = tr.Data.__new__(tr.Data)
    d.scalars = rng.uniform(5, 80, size=(12, 6)).astype("float32")
    d.run_ranks = [1, 2, 4, 6, 9, 11]
    d.pool_ranks = [1, 4, 9, 11]
    d.pool_sc = d.scalars[[r - 1 for r in d.pool_ranks], :2].astype("float64")
    d.pool_scale = d.pool_sc.std(axis=0)
    d.scalar_norm = {"mean": [0.0] * 6, "std": [1.0] * 6}
    d.static = np.zeros((STATIC, N, N), dtype="float32")
    d.standing = np.zeros((N, N), dtype=bool)
    d.valid = ~d.standing
    d.block_mask = np.zeros((N, N), dtype=bool)
    d.block_mask[0, 0] = True
    d.h = rng.uniform(0, 0.5, size=(len(d.run_ranks), N, N)).astype("float16")
    d.bank = "main"
    zero = np.zeros((2, N, N), dtype="float16")
    d.fields = lambda rank: zero  # rain fields do not enter the gap
    return d, d.scalars.copy()


def _expected_gap(
    main: np.ndarray, pool: list[int], year: np.ndarray, own: int | None
) -> np.ndarray:
    """Independent: the nearest pool storm (never ``own``) and the year's rain less its rain."""
    sc = main[[r - 1 for r in pool], :2].astype("float64")
    scale = sc.std(axis=0)
    best, best_d = None, np.inf
    for k, r in enumerate(pool):
        if r == own:
            continue
        dist = float((((sc[k] - year[:2]) / scale) ** 2).sum())
        if dist < best_d:
            best, best_d = r, dist
    return (year[:2].astype("float64") - main[best - 1, :2].astype("float64")) / scale


def _gap_channels(d: tr.Data, index: int) -> np.ndarray:
    x = d.inputs(index)
    assert x.shape[0] == STATIC + 1 + 2 + 6 + 4
    return x[-2:]


def test_gap_channels_of_a_catalogue_year() -> None:
    d, main = _toy()
    for rank in range(1, 13):
        own = rank if rank in d.pool_ranks else None
        gap = _expected_gap(main, d.pool_ranks, main[rank - 1], own)
        g = _gap_channels(d, rank)
        avail = ~d.block_mask
        np.testing.assert_allclose(g[:, avail], np.repeat(gap[:, None], avail.sum(), 1), rtol=1e-5)
        assert (g[:, d.block_mask] == 0).all()


def test_gap_channels_of_an_extra_year_use_the_training_storms_rain() -> None:
    """Fails on the code before the fix, which read row ``rank - 1`` of the extra years."""
    d, main = _toy()
    rng = np.random.default_rng(11)
    extra = rng.uniform(5, 80, size=(12, 6)).astype("float32")
    d.scalars, d.bank = extra, "extra"
    for index in range(1, 13):
        gap = _expected_gap(main, d.pool_ranks, extra[index - 1], None)
        g = _gap_channels(d, index)
        avail = ~d.block_mask
        np.testing.assert_allclose(g[:, avail], np.repeat(gap[:, None], avail.sum(), 1), rtol=1e-5)


def _cache_data():
    from flood_lab import cache
    from flood_lab.emulator import dataset as ds

    root = cache.root()
    if not (root / ds.OUT / "meta.json").exists():
        pytest.skip("no F9 dataset in the cache")
    d = tr.Data(root)
    zero = np.zeros((2, *d.valid.shape), dtype="float16")
    d.fields = lambda rank: zero
    return root, ds, d


def test_main_years_inputs_unchanged_by_the_fix() -> None:
    """On the cache: for all 1,000 catalogue years the gap channels equal, bit for bit, the formula
    before the fix (the year's scalars less row ``rank - 1`` of the same catalogue scalars), so the
    1,000-year predictions are those of the fixed code."""
    _, _, d = _cache_data()
    w = (slice(0, 2), slice(0, 2))  # outside the held-out block
    assert not d.block_mask[w].any()
    for rank in range(1, len(d.scalars) + 1):
        a = d.analogue_of(rank)
        old = (d.scalars[rank - 1, :2] - d.scalars[d.run_ranks[a] - 1, :2]) / d.pool_scale
        x = d.inputs(rank, w)
        assert (x[-2:, 0, 0] == old.astype("float32")).all(), rank


def test_extra_years_gap_on_the_cache() -> None:
    """On the cache: every one of the further RainyDay years has the independent gap."""
    root, ds, d = _cache_data()
    path = root / ds.OUT / "storms_extra.npz"
    if not path.exists():
        pytest.skip("no further RainyDay years in the cache")
    main = d.scalars.copy()
    d.scalars, d.bank = np.load(path)["scalars"].astype("float32"), "extra"
    w = (slice(0, 1), slice(0, 1))
    pool = d.pool_ranks
    sc = main[[r - 1 for r in pool], :2].astype("float64")
    scale = sc.std(axis=0)
    for index in range(1, len(d.scalars) + 1):
        year = d.scalars[index - 1, :2].astype("float64")
        nearest = pool[int(np.argmin((((sc - year) / scale) ** 2).sum(axis=1)))]
        gap = (year - main[nearest - 1, :2]) / scale
        np.testing.assert_allclose(d.inputs(index, w)[-2:, 0, 0], gap, rtol=1e-5, atol=1e-6)


def test_member_folders_pick_the_named_members(tmp_path) -> None:
    """The single model (member 0) can be predicted again beside a trained ensemble."""
    from flood_lab.emulator import predict as pr

    for k in (0, 1, 2):
        f = tmp_path / tr.WORK / "eval" / f"member{k}"
        f.mkdir(parents=True)
        (f / "best.pt").write_bytes(b"")
    (tmp_path / tr.WORK / "eval" / "member3").mkdir()  # training, no best.pt yet
    names = [f.name for f in pr.member_folders(tmp_path, "eval")]
    assert names == ["member0", "member1", "member2"]
    assert [f.name for f in pr.member_folders(tmp_path, "eval", [0])] == ["member0"]
    with pytest.raises(FileNotFoundError):
        pr.member_folders(tmp_path, "eval", [3])
