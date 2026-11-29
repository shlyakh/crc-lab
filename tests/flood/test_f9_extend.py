"""F9: the extended event set (FE4) on its own terms (offline)."""

from __future__ import annotations

import numpy as np

from flood_lab.risk import f9_extend


def test_make_catalogue_gives_equal_years_and_ranks() -> None:
    labels = ["cat_r0001", "cat_r0002", "x2_r0001"]
    cat = f9_extend.make_catalogue(labels, np.ones(3), ["run", "emulated", "more"], 3, "test")
    assert cat.labels == tuple(labels)
    assert cat.ranks == (1, 2, 1)
    assert cat.m == 3
    assert np.isclose(cat.weights.sum(), 3.0)
    assert cat.strata == ("run", "emulated", "more")
