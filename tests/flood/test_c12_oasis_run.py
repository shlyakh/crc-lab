"""C12 with Oasis LMF: a small model through Oasis equals the numpy replica of its bins.

Needs ``oasislmf`` (``just flood-c12-test``, as ``just event-loss-crosscheck``); skipped otherwise.
"""

from __future__ import annotations

import numpy as np
import pytest

from flood_lab.coastal import oasis_model as om

pytest.importorskip("oasislmf")


def test_small_model_through_oasis_equals_the_binned_replica(tmp_path):
    rng = np.random.default_rng(7)
    n, years = 6, 40
    depth = np.where(rng.random((n, years)) < 0.4, rng.uniform(0.05, 3.0, (n, years)), 0.0)
    value = rng.uniform(1e5, 1e6, n).round()
    scale = np.linspace(0.5, 1.0, n)[:, None]

    def ratio(d):
        return np.clip(d / 3.0, 0, 1) * scale

    kw = {"depth_bin_m": 0.1, "damage_bin": 0.02, "dry_m": 0.05}
    out = om.run(om.tables(depth, value, ratio, **kw), tmp_path / "run")
    years_loss = om.binned_loss(depth, value, ratio, **kw).sum(axis=0)
    assert out["aal"] == pytest.approx(years_loss.mean(), rel=1e-5)
    for t in (2, 5, 10, 40):
        assert om.oasis_one_in(out["ept"], t) == pytest.approx(
            om.ranked_one_in(years_loss, t), rel=1e-5
        )
