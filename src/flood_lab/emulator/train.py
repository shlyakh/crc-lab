"""F9 step 2: train the emulator (FE1, FE3, FE6). Needs PyTorch, which the project environment does
not hold:

    uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.train --members 0 1 2 3 4

(torch 2.15.0, the newest on 2026-11-28, aborts in the backward pass on MPS under macOS 14 with
``-[MPSNDArray arrayViewWithShape:strides:]: unrecognized selector``; 2.5.1 runs.)

**Network (FE1).** A U-Net (four levels, ``BASE`` filters at the top, doubling at each level, two
3 x 3 convolutions with batch norm and ReLU per level, dropout ``DROPOUT`` before every decoder
level) with two heads on the last layer: the logit of the probability that a cell is wet
(``h >= WET_M``) and ``log h`` given wet. Inputs per cell (20 channels): the seven static channels
of ``dataset``, the flag of water standing from the start, the two rain fields and the six storm
scalars broadcast over the grid, each standardised by its mean and deviation on the training cells
(statics) or the training storms (rain, scalars); and (v3) the **analogue**, so that the network
**corrects the nearest solver run**: the solver's ``h`` of
the training storm nearest to this storm in square-mean total and peak-hour rain (never the storm
itself), as ``log(1 + h / WET_M)``, with a flag where it is given and the two rain gaps (this storm
less the analogue, in units of the pool's spread). The analogue is withheld (zeros, flag 0) inside
the held-out block, where no solver run may be read, and, in training, from a crop with
probability ``ANALOGUE_DROP``. (v2 had no analogue: on the validation storms its critical success
index at 0.1 m was 0.40 against 0.68 for the analogue alone, ``evaluate.analogue_baseline``.)

**Loss.** Binary cross-entropy of the wet head on every valid cell (not standing water) plus the
squared error of ``log h`` on the valid cells that are wet in the solver. No class weights, so the
probabilities stay those of the training sample.

**Sampling.** Each step draws ``BATCH`` crops of ``CROP`` x ``CROP`` cells, half from the training
storms that wet at least ``WET_STORM_SHARE`` of the valid cells and half from the others, each
crop's loss weighted by its group's share of the training storms over its share of the batch (so
the weighted loss estimates that of uniform sampling and the probabilities are not biased); the
crop position is uniform among those that do not touch the held-out block. (A first version drew
storms uniformly; after 2,500 steps its critical success index at 0.1 m on the validation storms
was 0.20 and flat, since four crops in five came from storms that leave the square dry. It is kept
in ``eval_v1/`` and reported.)

**Selection and checkpoints.** Every ``EVAL_EVERY`` steps the model is scored on the validation
storms over the whole square outside the block (inference runs on the full 800 x 800 grid) and a
checkpoint is written (``last.pt``; ``best.pt`` when the validation loss is the lowest so far).
A run restarted with the same arguments resumes from ``last.pt`` (model, optimiser, step and the
random generators). The log is one JSON line per evaluation in ``log.jsonl``. Test storms are
never read here.

**Ensemble (FE3).** Members differ only by seed (``--member k`` uses seed ``SEED + k``).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import time
from pathlib import Path

import numpy as np

from flood_lab import cache
from flood_lab.domain import WET_M
from flood_lab.emulator import dataset as ds

WORK = "f9/train"
SEED = 20261128
BASE = 24
DROPOUT = 0.1
CROP = 128
BATCH = 12
LR = 1e-3
STEPS = 6000
EVAL_EVERY = 500
#: v3: the solver run of the nearest training storm (by rain) is an input; dropped from a crop
#: with this probability so that the network also works where no solver run may be read [P]
ANALOGUE = True
ANALOGUE_DROP = 0.25
#: a training storm is "wet" for the stratified sampler at this share of valid cells wet [P]
WET_STORM_SHARE = 0.01
#: floor of h for the log head, m (below WET_M, so never reached on a wet cell)
LOG_FLOOR = 1e-3


# --- data ----------------------------------------------------------------------------------------


class Data:
    """Inputs and targets in memory (float32 inputs per run built on demand from compact parts)."""

    def __init__(self, root: Path, splits_on: str = "eval") -> None:
        d = root / ds.OUT
        self.meta = json.loads((d / "meta.json").read_text())
        st = np.load(d / "statics.npz")
        sto = np.load(d / "storms.npz")
        tg = np.load(d / "targets.npz")
        self.standing = st["standing"]
        self.valid = ~self.standing
        self.zb, self.ground, self.compared = st["zb"], st["ground"], st["compared"]
        b = self.meta["block"]
        self.block = (b["row"], b["col"], b["size"])
        self.block_mask = np.zeros_like(self.valid)
        self.block_mask[b["row"] : b["row"] + b["size"], b["col"] : b["col"] + b["size"]] = True
        static = np.stack([st[n] for n in ds.STATIC_NAMES]).astype("float32")
        train_cells = self.valid & ~self.block_mask
        mu = np.array([static[i][train_cells].mean() for i in range(len(static))])
        sd = np.array([static[i][train_cells].std() for i in range(len(static))])
        self.static_norm = {"mean": mu.tolist(), "std": sd.tolist()}
        self.static = ((static - mu[:, None, None]) / sd[:, None, None]).astype("float32")
        self.forcing = sto["forcing"]
        self.bidx, self.bw = sto["bilinear_index"], sto["bilinear_weight"]
        self.scalars = sto["scalars"].astype("float32")
        self.run_ranks = [int(r) for r in tg["ranks"]]
        self.h = tg["h"]  # runs x 800 x 800 float16
        sp = self.meta["splits"]
        self.splits = {k: [self.run_ranks.index(r) for r in v] for k, v in sp.items()}
        tr = [self.run_ranks[i] for i in self.splits["train"]]
        fields = ds.rain_fields(self.forcing[[r - 1 for r in tr]], self.bidx, self.bw)
        self.field_norm = {
            "mean": [float(fields[:, k].mean()) for k in range(2)],
            "std": [float(fields[:, k].std()) for k in range(2)],
        }
        sc = self.scalars[[r - 1 for r in tr]]
        self.scalar_norm = {"mean": sc.mean(0).tolist(), "std": (sc.std(0) + 1e-6).tolist()}
        self._fields: dict[int, np.ndarray] = {}
        # the analogue pool (v3): the training storms' solver runs, matched on square-mean total
        # and peak-hour rain, each divided by its spread over the pool
        self.pool_ranks = tr
        self.pool_sc = self.scalars[[r - 1 for r in tr], :2].astype("float64")
        self.pool_scale = self.pool_sc.std(axis=0)
        self.bank = "main"  # "extra" when the scalars are those of dataset.build_extra

    def analogue_of(self, index: int) -> int:
        """Run index (into ``h``) of the pool storm nearest to year ``index`` of the current bank;
        a pool storm is never its own analogue."""
        d = (((self.pool_sc - self.scalars[index - 1, :2]) / self.pool_scale) ** 2).sum(axis=1)
        if self.bank == "main" and index in self.pool_ranks:
            d[self.pool_ranks.index(index)] = np.inf
        return self.run_ranks.index(self.pool_ranks[int(np.argmin(d))])

    def fields(self, rank: int) -> np.ndarray:
        if rank not in self._fields:
            f = ds.rain_fields(self.forcing[rank - 1 : rank], self.bidx, self.bw)[0]
            m = np.array(self.field_norm["mean"])[:, None, None]
            s = np.array(self.field_norm["std"])[:, None, None]
            self._fields[rank] = ((f - m) / s).astype("float16")
        return self._fields[rank]

    def inputs(
        self, rank: int, window: tuple[slice, slice] | None = None, avail=None
    ) -> np.ndarray:
        """(channels, rows, cols) float32 for synthetic year ``rank`` on ``window`` (all cells
        when None). ``avail``: where the analogue is given (bool or a cell mask); by default
        everywhere but the held-out block, where no solver run may be read."""
        w = window or (slice(None), slice(None))
        sc = (self.scalars[rank - 1] - np.array(self.scalar_norm["mean"])) / np.array(
            self.scalar_norm["std"]
        )
        static = self.static[:, w[0], w[1]]
        planes = np.broadcast_to(sc[:, None, None], (len(sc), *static.shape[1:]))
        parts = [
            static,
            self.standing[None, w[0], w[1]].astype("float32"),
            self.fields(rank)[:, w[0], w[1]].astype("float32"),
            planes.astype("float32"),
        ]
        if ANALOGUE:
            a = self.analogue_of(rank)
            if avail is None:
                avail = ~self.block_mask[w[0], w[1]]
            av = np.broadcast_to(np.asarray(avail, dtype="float32"), static.shape[1:])
            ha = self.h[a, w[0], w[1]].astype("float32")
            # the analogue's own rain, from the pool (built from the catalogue at init), never
            # from ``self.scalars``, which predict.run(extra=True) replaces by the extra years'
            # (the defect found by the F8 build, 2026-11-29); bit-identical on the catalogue
            own = self.pool_sc[self.pool_ranks.index(self.run_ranks[a])].astype("float32")
            gap = (self.scalars[rank - 1, :2] - own) / self.pool_scale
            parts += [
                (np.log1p(ha / WET_M) * av)[None],
                av[None],
                (gap[:, None, None] * av[None]).astype("float32"),
            ]
        return np.concatenate(parts).astype("float32", copy=False)

    def crop_origins(self, size: int) -> np.ndarray:
        """Every crop origin (row, col) whose crop does not touch the held-out block."""
        n = self.valid.shape[0] - size + 1
        r, c = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        br, bc, bs = self.block
        clear = (r + size <= br) | (r >= br + bs) | (c + size <= bc) | (c >= bc + bs)
        return np.stack([r[clear], c[clear]], axis=1)


# --- network -------------------------------------------------------------------------------------


def build_net(channels: int, base: int = BASE, dropout: float = DROPOUT):
    import torch
    from torch import nn

    def block(a: int, b: int) -> nn.Module:
        return nn.Sequential(
            nn.Conv2d(a, b, 3, padding=1, bias=False),
            nn.BatchNorm2d(b),
            nn.ReLU(inplace=True),
            nn.Conv2d(b, b, 3, padding=1, bias=False),
            nn.BatchNorm2d(b),
            nn.ReLU(inplace=True),
        )

    class UNet(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            w = [base, base * 2, base * 4, base * 8, base * 16]
            self.enc = nn.ModuleList(
                [block(channels, w[0])] + [block(w[i], w[i + 1]) for i in range(4)]
            )
            self.pool = nn.MaxPool2d(2)
            self.up = nn.ModuleList(
                [nn.ConvTranspose2d(w[i + 1], w[i], 2, stride=2) for i in range(4)]
            )
            self.dec = nn.ModuleList([block(w[i] * 2, w[i]) for i in range(4)])
            self.drop = nn.Dropout2d(dropout)
            self.head = nn.Conv2d(w[0], 2, 1)

        def forward(self, x):
            skips = []
            for i, e in enumerate(self.enc):
                x = e(x if i == 0 else self.pool(x))
                skips.append(x)
            x = skips.pop()
            for i in reversed(range(4)):
                x = self.up[i](self.drop(x))
                x = self.dec[i](torch.cat([x, skips[i]], dim=1))
            return self.head(x)

    return UNet()


def losses(out, h, valid, weight=None):
    """(wet BCE, log-h MSE, wet cells) on one batch; ``h`` m, ``valid`` bool; ``weight`` one
    importance weight per sample (None: all 1). Both terms are means over cells with each
    sample's cells weighted by its weight, so that a stratified batch estimates the loss of
    uniform sampling."""
    import torch
    import torch.nn.functional as F

    logit, logh = out[:, 0], out[:, 1]
    wet = (h >= WET_M) & valid
    w = torch.ones(h.shape[0], device=h.device) if weight is None else weight
    wc = w[:, None, None].expand_as(h)
    cell = F.binary_cross_entropy_with_logits(logit, wet.float(), reduction="none")
    bce = (cell * wc)[valid].sum() / wc[valid].sum()
    n = int(wet.sum())
    if n:
        se = (logh - torch.log(h.clamp_min(LOG_FLOOR))) ** 2
        mse = (se * wc)[wet].sum() / wc[wet].sum()
    else:
        mse = logh.sum() * 0
    return bce, mse, n


# --- training ------------------------------------------------------------------------------------


def device_name() -> str:
    import torch

    return "mps" if torch.backends.mps.is_available() else "cpu"


def full_grid(net, x, device: str):
    """Network output on the whole grid, (2, 800, 800) numpy float32."""
    import torch

    with torch.no_grad():
        return net(torch.from_numpy(x[None]).to(device)).float().cpu().numpy()[0]


def evaluate(net, data: Data, idx: list[int], device: str, region: np.ndarray) -> dict:
    """Mean losses and CSI at 0.1 m (centre depth) on runs ``idx``, cells in ``region``."""
    import torch

    net.eval()
    bces, mses, hits, miss, fa = [], [], 0, 0, 0
    valid = data.valid & region
    for i in idx:
        rank = data.run_ranks[i]
        out = full_grid(net, data.inputs(rank), device)
        h = data.h[i].astype("float32")
        b, m, n = losses(
            torch.from_numpy(out[None]), torch.from_numpy(h[None]), torch.from_numpy(valid[None])
        )
        bces.append(float(b))
        if n:
            mses.append(float(m))
        hp = np.where(out[0] > 0, np.exp(out[1]), 0.0)
        hp = np.where(hp >= WET_M, hp, 0.0)
        dp = ds.centre_depth(hp, data.zb, data.ground)
        do = ds.centre_depth(h, data.zb, data.ground)
        c = data.compared & region
        p, o = dp[c] >= 0.1, do[c] >= 0.1
        hits += int((p & o).sum())
        miss += int((~p & o).sum())
        fa += int((p & ~o).sum())
    net.train()
    if device == "mps":
        # full-grid passes leave large buffers in MPS's cache; on a 16 GB machine under memory
        # pressure they slowed training threefold
        torch.mps.empty_cache()
    denom = hits + miss + fa
    return {
        "bce": float(np.mean(bces)),
        "logh_mse": float(np.mean(mses)) if mses else None,
        "loss": float(np.mean(bces)) + (float(np.mean(mses)) if mses else 0.0),
        "csi_010": hits / denom if denom else None,
    }


def _save(path: Path, state: dict) -> None:
    import torch

    tmp = path.with_name(path.name + ".tmp")
    torch.save(state, tmp)
    os.replace(tmp, path)


def train(member: int, steps: int = STEPS, root: Path | None = None, tag: str = "eval") -> Path:
    """Train (or resume) one member; ``tag`` "eval" holds out test storms and the block, "full"
    trains on every run but the validation storms and on the whole square."""
    import torch

    root = root or cache.root()
    out = root / WORK / tag / f"member{member}"
    out.mkdir(parents=True, exist_ok=True)
    data = Data(root)
    if tag == "full":
        data.splits["train"] = data.splits["train"] + data.splits["test"]
        data.block = (0, 0, 0)
        data.block_mask[:] = False
    device = device_name()
    seed = SEED + member
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    channels = data.inputs(data.run_ranks[0]).shape[0]
    net = build_net(channels).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=steps, pct_start=0.1)
    step, best = 0, float("inf")
    last = out / "last.pt"
    if last.exists():
        state = torch.load(last, map_location=device, weights_only=False)
        net.load_state_dict(state["model"])
        opt.load_state_dict(state["optimizer"])
        sched.load_state_dict(state["scheduler"])
        step, best = state["step"], state["best"]
        rng.bit_generator.state = state["rng"]
        torch.set_rng_state(state["torch_rng"].cpu())
    config = {
        "member": member,
        "tag": tag,
        "seed": seed,
        "steps": steps,
        "base": BASE,
        "dropout": DROPOUT,
        "crop": CROP,
        "batch": BATCH,
        "lr": LR,
        "analogue": ANALOGUE,
        "analogue_drop": ANALOGUE_DROP,
        "channels": channels,
        "device": device,
        "machine": platform.platform(),
        "processor": platform.processor(),
        "torch": torch.__version__,
        "static_norm": data.static_norm,
        "field_norm": data.field_norm,
        "scalar_norm": data.scalar_norm,
        "train_runs": len(data.splits["train"]),
        "block": list(data.block),
    }
    (out / "config.json").write_text(json.dumps(config, indent=1) + "\n", encoding="utf-8")
    origins = data.crop_origins(CROP)
    # stratified storms (v2): half of each batch from the training storms that wet at least
    # WET_STORM_SHARE of the valid cells, half from the others, each sample weighted by its
    # group's share of storms over its share of the batch (an unbiased estimate of the uniform
    # loss, so the probabilities stay calibrated)
    train_idx = data.splits["train"]
    share = {
        i: float(((data.h[i] >= WET_M) & data.valid).sum() / data.valid.sum()) for i in train_idx
    }
    wet_storms = [i for i in train_idx if share[i] >= WET_STORM_SHARE]
    dry_storms = [i for i in train_idx if share[i] < WET_STORM_SHARE]
    groups = [g for g in (wet_storms, dry_storms) if g]
    group_weight = {id(g): (len(g) / len(train_idx)) * len(groups) for g in groups}
    config["wet_storms"] = len(wet_storms)
    config["dry_storms"] = len(dry_storms)
    (out / "config.json").write_text(json.dumps(config, indent=1) + "\n", encoding="utf-8")
    region = ~data.block_mask
    log = (out / "log.jsonl").open("a", encoding="utf-8")
    net.train()
    t0 = time.perf_counter()
    while step < steps:
        xs, hs, vs, ws = [], [], [], []
        for k in range(BATCH):
            group = groups[k % len(groups)]
            i = group[int(rng.integers(len(group)))]
            ws.append(group_weight[id(group)])
            r, c = origins[int(rng.integers(len(origins)))]
            xs.append(
                data.inputs(
                    data.run_ranks[i],
                    (slice(r, r + CROP), slice(c, c + CROP)),
                    bool(rng.random() >= ANALOGUE_DROP),
                )
            )
            hs.append(data.h[i, r : r + CROP, c : c + CROP].astype("float32"))
            vs.append(data.valid[r : r + CROP, c : c + CROP])
        x = torch.from_numpy(np.stack(xs)).to(device)
        h = torch.from_numpy(np.stack(hs)).to(device)
        v = torch.from_numpy(np.stack(vs)).to(device)
        bce, mse, _ = losses(net(x), h, v, torch.tensor(ws, dtype=torch.float32, device=device))
        loss = bce + mse
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        sched.step()
        step += 1
        if step % EVAL_EVERY == 0 or step == steps:
            ev = evaluate(net, data, data.splits["val"], device, region)
            row = {
                "step": step,
                "train_loss": float(loss),
                "val": ev,
                "seconds_this_session": round(time.perf_counter() - t0, 1),
                "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
            if ev["loss"] < best:
                best = ev["loss"]
                _save(out / "best.pt", {"model": net.state_dict(), "step": step, "val": ev})
                row["best"] = True
            state = {
                "model": net.state_dict(),
                "optimizer": opt.state_dict(),
                "scheduler": sched.state_dict(),
                "step": step,
                "best": best,
                "rng": rng.bit_generator.state,
                "torch_rng": torch.get_rng_state(),
            }
            _save(last, state)
            log.write(json.dumps(row) + "\n")
            log.flush()
            print(json.dumps(row), flush=True)
    log.close()
    (out / "done.json").write_text(json.dumps({"step": step, "best_val_loss": best}) + "\n")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--members", type=int, nargs="+", default=[0])
    ap.add_argument("--steps", type=int, default=STEPS)
    ap.add_argument("--tag", choices=("eval", "full"), default="eval")
    a = ap.parse_args(argv)
    for k in a.members:
        if (cache.root() / WORK / a.tag / f"member{k}" / "done.json").exists():
            print(json.dumps({"member": k, "done": True}), flush=True)
            continue
        train(k, a.steps, tag=a.tag)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
