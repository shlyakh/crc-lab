"""W3: basement fill and dry floodproofing to 3 ft, and break-even (citywide plan W3)."""

from __future__ import annotations

import io
import json

import numpy as np
import pandas as pd
import pytest

from flood_lab.citywide import engine, measures
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import measures as fm

HAZUS = [
    [-1.2192, 0.0],
    [-0.3048, 0.04],
    [0.0, 0.11],
    [0.3048, 0.15],
    [1.2192, 0.3],
    [7.3152, 0.6],
]


def _curves() -> list[list[list[float]]]:
    out = [HAZUS]
    path = engine.MINE / "curves.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        out += [
            [[x, r] for x, r in zip(c["depth_m"], c["ratio"], strict=True)]
            for c in data["curves"].values()
        ]
    return out


def test_basement_fill_keeps_the_domain_and_zeroes_below_the_floor() -> None:
    for pts in _curves():
        new = fm.basement_fill(pts)
        assert new[0][0] == pts[0][0] and new[-1][0] == pts[-1][0]
        for x, r in new:
            if x < 0:
                assert r == 0
        x = np.linspace(pts[0][0], -fm.STEP_M, 50)
        assert np.all(fm.evaluate(new, x) == 0)
        x = np.linspace(0, pts[-1][0], 50)
        assert np.allclose(fm.evaluate(new, x), fm.evaluate(pts, x), atol=1e-12)


def test_measures_never_raise_damage() -> None:
    for pts in _curves():
        x = np.linspace(pts[0][0], pts[-1][0], 4001)
        base = fm.evaluate(pts, x)
        for new in (fm.basement_fill(pts), fm.dry_floodproof(pts, measures.DFP_HEIGHT_M)):
            assert np.all(fm.evaluate(new, x) <= base + 1e-12)


def test_dry_floodproofing_only_for_non_residential() -> None:
    recs = engine.frame(
        {
            str(3000001 + i): {"c": [1, 1, 0, 2], "bbl": "3000010001", "zg": 10.0, "zf": 11.0}
            | {"occ": occ, "st": 2, "bs": bs}
            for i, (occ, bs) in enumerate(
                [("RES1", "Y"), ("RES3A", "N"), ("COM1", "Y"), ("IND2", "N"), ("", "Y")]
            )
        }
    )
    got = measures.applies(recs)
    assert got["dfp3ft"].tolist() == [False, False, True, True, False]
    assert got["fill"].tolist() == [True, False, False, False, False]
    assert measures.DFP_HEIGHT_M == pytest.approx(0.9144)


def test_break_even_is_avoided_times_annuity_at_seven_percent() -> None:
    for m in measures.MEASURES:
        assert measures.annuity(m) == bc.annuity_factor(0.07, m.life.main)
    assert measures.FILL_LIFE == bc.Life(30, 15, 50)
    fill = measures.MEASURES[0]
    assert bc.break_even(1000.0, measures.RATE, fill.life.main) == pytest.approx(
        1000.0 * (1 - 1.07**-30) / 0.07
    )


@pytest.mark.skipif(not (engine.MINE / "curves.json").exists(), reason="curves.json not built")
def test_measures_avoid_loss_and_never_add_it() -> None:
    recs = engine.read_records()
    rng = np.random.default_rng(7)
    s = recs.iloc[np.sort(rng.choice(len(recs), 3000, replace=False))].reset_index(drop=True)
    storm = engine.rain_per_storm(s)
    year = engine.rain_per_year(storm)
    out = measures.run(s, year, None)
    for m in measures.MEASURES:
        hit = out[f"measure_{m.name}_applies"]
        for end in ("low", "high"):
            v = out[f"measure_{m.name}_avoided_eal_ratio_{end}"]
            assert v[~hit].isna().all()
            assert (v[hit].dropna() >= -1e-15).all()
            base = year.loc[hit, f"rain_eal_ratio_{end}"]
            assert (v[hit].dropna() <= base.dropna() + 1e-15).all()
    assert (out["measure_fill_avoided_eal_ratio_low"] > 0).sum() > 100
    costs = pd.read_csv(io.StringIO(measures.costs_csv()))
    assert costs["measure"].tolist() == ["fill", "dfp3ft"]


@pytest.mark.skipif(not (engine.MINE / "curves.json").exists(), reason="curves.json not built")
def test_a_measure_of_ones_own_equals_the_built_in_one() -> None:
    recs = engine.read_records()
    s = recs[recs["occ"].str.startswith("RES") & (recs["bs"] == "Y")].head(400)
    s = s.reset_index(drop=True)
    year = engine.rain_per_year(engine.rain_per_storm(s))
    built_in = measures.run(s, year, None)
    own = measures.avoided_rain(s, fm.basement_fill)
    for end in ("low", "high"):
        a = own[f"avoided_{end}"].to_numpy()
        b = built_in[f"measure_fill_avoided_eal_ratio_{end}"].to_numpy()
        assert np.allclose(a, b, equal_nan=True, rtol=0, atol=1e-15)
