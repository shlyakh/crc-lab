"""F9 step 3: scores of the emulator against the solver (FE2, FE3). Numpy only; reads the
dataset and the ensemble's predictions (``emulator.predict``).

**Depth scored.** The cell-centre depth of ``calibration.run_depth`` on the cells it compares
(study-area land, centre not in a footprint, no pit, not water, not standing water: ``compared``),
solver and emulator both derived from ``h`` by ``dataset.centre_depth``.

**Splits.** ``test`` (the 30 held-out storms, cells outside the held-out block), ``block`` (the
held-out storms, cells inside the block: neither storm nor terrain seen in training),
``block_all_storms`` (all 150 storms inside the block; the training storms are seen, the terrain is
not), ``val`` and ``train`` (outside the block; ``train`` is in-sample, shown for reference).

**Critical success index** at a threshold ``t``: hits / (hits + misses + false alarms) of
"depth >= t", pooled over every storm and cell of the split; the per-storm values are reported
beside it (storms where neither model reaches ``t`` have none). **RMSE on wet cells**: over the
cells the solver wets (centre depth >= 0.05 m), emulator minus solver depth.

**Calibration (FE3).** Over the valid cells (not standing water) of a split, the ensemble's wet
probability ``p`` is binned in tenths and each bin's share of cells that the solver wets
(``h >= 0.05 m``) is set against its mean ``p``; the expected calibration error is the
cell-weighted mean absolute gap.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from flood_lab.domain import WET_M
from flood_lab.emulator import dataset as ds

THRESHOLDS = (0.1, 0.3)
BINS = np.linspace(0, 1, 11)


class Scores:
    """Accumulates the contingency counts, squared errors and calibration bins of one split."""

    def __init__(self) -> None:
        self.c = {t: [0, 0, 0] for t in THRESHOLDS}
        self.per_storm: dict[float, list] = {t: [] for t in THRESHOLDS}
        self.se, self.n_wet, self.bias = 0.0, 0, 0.0
        self.bin_n = np.zeros(len(BINS) - 1)
        self.bin_p = np.zeros(len(BINS) - 1)
        self.bin_o = np.zeros(len(BINS) - 1)
        self.storms = 0

    def add(self, d_sol, d_emu, cells, p=None, wet_sol=None, valid=None, label="") -> None:
        self.storms += 1
        a, b = d_sol[cells], d_emu[cells]
        for t in THRESHOLDS:
            o, f = a >= t, b >= t
            h, m, fa = int((o & f).sum()), int((o & ~f).sum()), int((~o & f).sum())
            self.c[t][0] += h
            self.c[t][1] += m
            self.c[t][2] += fa
            if h + m + fa:
                self.per_storm[t].append([label, round(h / (h + m + fa), 4), h + m])
        w = a >= WET_M
        self.se += float(((b[w] - a[w]) ** 2).sum())
        self.bias += float((b[w] - a[w]).sum())
        self.n_wet += int(w.sum())
        if p is not None:
            pv, ov = p[valid], wet_sol[valid]
            k = np.clip(np.digitize(pv, BINS) - 1, 0, len(BINS) - 2)
            self.bin_n += np.bincount(k, minlength=len(BINS) - 1)
            self.bin_p += np.bincount(k, weights=pv, minlength=len(BINS) - 1)
            self.bin_o += np.bincount(k, weights=ov.astype(float), minlength=len(BINS) - 1)

    def result(self) -> dict:
        out: dict = {"storms": self.storms}
        for t in THRESHOLDS:
            h, m, fa = self.c[t]
            key = f"{t:.1f}"
            out[f"csi_{key}"] = round(h / (h + m + fa), 4) if h + m + fa else None
            out[f"counts_{key}"] = {"hits": h, "misses": m, "false_alarms": fa}
            vals = [v[1] for v in self.per_storm[t]]
            out[f"csi_{key}_per_storm_median"] = round(float(np.median(vals)), 4) if vals else None
            out[f"per_storm_{key}"] = self.per_storm[t]
        out["rmse_wet_m"] = round(float(np.sqrt(self.se / self.n_wet)), 4) if self.n_wet else None
        out["bias_wet_m"] = round(self.bias / self.n_wet, 4) if self.n_wet else None
        out["wet_cells"] = self.n_wet
        if self.bin_n.sum():
            n = self.bin_n
            with np.errstate(invalid="ignore", divide="ignore"):
                mp, mo = self.bin_p / n, self.bin_o / n
            ok = n > 0
            out["reliability"] = [
                {
                    "bin": [round(BINS[i], 1), round(BINS[i + 1], 1)],
                    "cells": int(n[i]),
                    "mean_p": round(float(mp[i]), 4) if ok[i] else None,
                    "solver_wet_share": round(float(mo[i]), 4) if ok[i] else None,
                }
                for i in range(len(n))
            ]
            out["ece"] = round(float((np.abs(mp[ok] - mo[ok]) * n[ok]).sum() / n.sum()), 5)
        return out


def score(root: Path, pred: Path) -> dict:
    """Scores per split from the dataset (``root``) and a prediction folder."""
    d = root / ds.OUT
    meta = json.loads((d / "meta.json").read_text())
    st = np.load(d / "statics.npz")
    tg = np.load(d / "targets.npz")
    zb, ground = st["zb"].astype("float64"), st["ground"].astype("float64")
    compared, valid = st["compared"], ~st["standing"]
    b = meta["block"]
    block = np.zeros_like(compared)
    block[b["row"] : b["row"] + b["size"], b["col"] : b["col"] + b["size"]] = True
    ranks = [int(r) for r in tg["ranks"]]
    split_of = {r: k for k, v in meta["splits"].items() for r in v}
    acc = {k: Scores() for k in ("test", "block", "block_all_storms", "val", "train")}
    for i, r in enumerate(ranks):
        label = f"cat_r{r:04d}"
        h_sol = tg["h"][i].astype("float64")
        with np.load(pred / f"{label}.npz") as z:
            h_emu = z["h"].astype("float64")
            p = z["p"].astype("float64") / 250
        d_sol = ds.centre_depth(h_sol, zb, ground)
        d_emu = ds.centre_depth(h_emu, zb, ground)
        wet_sol = h_sol >= WET_M
        s = split_of[r]
        acc[s].add(d_sol, d_emu, compared & ~block, p, wet_sol, valid & ~block, label)
        acc["block_all_storms"].add(
            d_sol, d_emu, compared & block, p, wet_sol, valid & block, label
        )
        if s == "test":
            acc["block"].add(d_sol, d_emu, compared & block, p, wet_sol, valid & block, label)
    return {k: v.result() for k, v in acc.items()}


def analogue_baseline(root: Path, split: str = "test") -> dict:
    """A reference without learning: each held-out storm is given the solver depth of the training
    storm nearest to it in square-mean total and peak-hour rain (each divided by its spread over
    the training storms). Scored like the emulator on the storms of ``split`` (outside the block,
    as ``test``) and inside the block (as ``block``)."""
    d = root / ds.OUT
    meta = json.loads((d / "meta.json").read_text())
    st = np.load(d / "statics.npz")
    tg = np.load(d / "targets.npz")
    sc = np.load(d / "storms.npz")["scalars"][:, :2].astype("float64")
    zb, ground, compared = (
        st["zb"].astype("float64"),
        st["ground"].astype("float64"),
        st["compared"],
    )
    b = meta["block"]
    block = np.zeros_like(compared)
    block[b["row"] : b["row"] + b["size"], b["col"] : b["col"] + b["size"]] = True
    ranks = [int(r) for r in tg["ranks"]]
    train = meta["splits"]["train"]
    scale = sc[[r - 1 for r in train]].std(axis=0)
    acc = {"test": Scores(), "block": Scores()}
    pairs = []
    for r in meta["splits"][split]:
        dist = (((sc[[t - 1 for t in train]] - sc[r - 1]) / scale) ** 2).sum(axis=1)
        a = train[int(np.argmin(dist))]
        pairs.append([r, a])
        d_sol = ds.centre_depth(tg["h"][ranks.index(r)].astype("float64"), zb, ground)
        d_ana = ds.centre_depth(tg["h"][ranks.index(a)].astype("float64"), zb, ground)
        label = f"cat_r{r:04d}"
        acc["test"].add(d_sol, d_ana, compared & ~block, label=label)
        acc["block"].add(d_sol, d_ana, compared & block, label=label)
    out = {k: v.result() for k, v in acc.items()}
    out["pairs_test_to_training_rank"] = pairs
    return out
