"""C3 and C5: one ground level and one water level per site, and the transfer function."""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import sites as s


def test_reference_ground_is_the_stated_percentile_of_open_ground():
    ground = np.arange(100, dtype=float).reshape(10, 10) / 10.0
    inside = np.ones((10, 10), bool)
    roofs = np.zeros((10, 10), bool)
    roofs[0, :] = True  # the ten lowest pixels are under a roof: not read
    ref = s.reference_ground(ground, inside, roofs)
    assert ref == pytest.approx(np.percentile(ground[1:, :], s.GROUND_PERCENTILE))


def test_reference_ground_refuses_a_site_without_open_ground():
    with pytest.raises(ValueError):
        s.reference_ground(np.ones((2, 2)), np.ones((2, 2), bool), np.ones((2, 2), bool))


def test_site_level_is_the_median_water_level_inside_or_none_when_dry():
    level = np.full((4, 4), np.nan)
    inside = np.zeros((4, 4), bool)
    inside[1:3, 1:3] = True
    assert s.site_level(level, inside) is None
    level[0, 0] = 9.0  # outside the outline
    assert s.site_level(level, inside) is None
    level[1, 1], level[2, 2], level[1, 2] = 3.1, 3.3, 9.9  # one cell splashed
    assert s.site_level(level, inside) == pytest.approx(3.3)


def rungs():
    # peak at the boundary, water level at the site (None: no water inside the outline)
    return [(1.5, None), (2.0, None), (2.5, 2.45), (3.0, 2.95), (3.5, 3.40), (4.0, 3.90)]


def test_transfer_is_zero_below_ground_and_level_less_ground_above():
    f = s.Transfer.from_rungs("X", ground_m=2.9, rungs=rungs())
    assert f.depth(2.0) == 0.0  # seen dry
    assert f.depth(2.9) == 0.0  # water inside (2.85) but below the reference ground
    assert f.depth(3.0) == pytest.approx(0.05)
    assert f.depth(3.5) == pytest.approx(0.50)
    assert f.depth(3.25) == pytest.approx(0.275)  # halfway between rungs
    assert f.depth(4.0) == pytest.approx(1.00)


def test_transfer_never_falls_and_stops_at_the_top_rung():
    f = s.Transfer.from_rungs("X", ground_m=2.9, rungs=rungs())
    xs = np.linspace(1.5, 4.0, 251)
    d = np.array([f.depth(x) for x in xs])
    assert np.all(np.diff(d) >= -1e-12)
    with pytest.raises(ValueError, match="top of the ladder"):
        f.depth(4.01)
    assert f.top_m == 4.0


def test_wetting_level_is_where_depth_leaves_zero():
    f = s.Transfer.from_rungs("X", ground_m=2.9, rungs=rungs())
    w = f.wetting_level()
    assert w == pytest.approx(2.95)  # level less 0.05 m of attenuation equals the ground
    assert f.depth(w) == pytest.approx(0.0, abs=1e-9) and f.depth(w + 0.01) > 0


def test_site_seen_dry_at_a_rung_is_dry_up_to_it_even_if_ground_is_lower():
    # a sill: ground 2.0, but no water inside until the 3.5 m rung
    f = s.Transfer.from_rungs("X", 2.0, [(2.5, None), (3.0, None), (3.5, 3.5), (4.0, 4.0)])
    assert f.depth(3.0) == 0.0
    assert f.depth(3.5) == pytest.approx(1.5)
    assert f.wetting_level() == pytest.approx(3.0)
    assert f.sill is True


def test_site_dry_on_every_rung_has_no_wetting_level():
    f = s.Transfer.from_rungs("X", 8.7, [(1.5, None), (5.5, None)])
    assert f.wetting_level() is None
    assert f.depth(5.5) == 0.0


def test_protected_case_is_dry_below_the_design_level_then_fills():
    f = s.Transfer.from_rungs("X", ground_m=2.9, rungs=rungs())
    p = f.protected(design_level_m=3.6)
    assert p.depth(3.5) == 0.0
    assert p.depth(3.6) == pytest.approx(f.depth(3.6))
    assert p.depth(4.0) == pytest.approx(f.depth(4.0))
    assert p.wetting_level() == pytest.approx(3.6)


def test_a_wall_below_the_natural_wetting_level_changes_nothing():
    f = s.Transfer.from_rungs("X", ground_m=2.9, rungs=rungs())
    p = f.protected(design_level_m=2.0)
    assert p.wetting_level() == pytest.approx(f.wetting_level())


def test_rungs_must_rise_and_levels_must_not_fall():
    with pytest.raises(ValueError):
        s.Transfer.from_rungs("X", 2.9, [(2.0, None), (1.5, None)])
    with pytest.raises(ValueError):
        s.Transfer.from_rungs("X", 2.9, [(2.5, 2.5), (3.0, 2.4)])
