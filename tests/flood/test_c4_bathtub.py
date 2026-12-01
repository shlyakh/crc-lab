"""C4: the connected bathtub. Offline, on small arrays."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import bathtub as bt


def ground():
    # river in column 0 (level -2), a quay at 1 m, a wall at 4 m with one gap, low land behind
    g = np.full((5, 7), 1.0)
    g[:, 0] = -2.0
    g[:, 3] = 4.0
    g[2, 3] = 1.5  # the gap
    g[:, 4:] = 0.5
    return g


def test_water_reaches_only_what_is_connected_to_the_river():
    g = ground()
    seed = g < -1.0
    d = bt.connected_depth(g, 1.2, seed)
    assert np.all(d[:, 1:3] == pytest.approx(0.2))  # the quay
    assert np.all(d[:, 4:] == 0.0)  # behind the wall: lower than the level, not connected
    d = bt.connected_depth(g, 2.0, seed)
    assert d[2, 3] == pytest.approx(0.5)  # through the gap
    assert np.all(d[:, 4:] == pytest.approx(1.5))
    assert np.all(d[[0, 1, 3, 4], 3] == 0.0)  # the wall itself stays dry


def test_depth_never_falls_as_the_level_rises():
    g = ground()
    seed = g < -1.0
    previous = np.zeros_like(g)
    for level in (0.0, 0.6, 1.2, 1.6, 2.0, 4.5):
        d = bt.connected_depth(g, level, seed)
        assert np.all(d >= previous - 1e-12)
        previous = d


def test_diagonal_contact_does_not_connect():
    g = np.array([[-2.0, 9.0], [9.0, 0.0]])
    d = bt.connected_depth(g, 1.0, g < -1.0)
    assert d[1, 1] == 0.0


def test_no_seed_is_refused():
    with pytest.raises(ValueError):
        bt.connected_depth(np.ones((2, 2)), 1.0, np.zeros((2, 2), bool))
