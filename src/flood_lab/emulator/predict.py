"""F9 steps 3-4: the trained ensemble on every synthetic year (FE3, FE4). Needs PyTorch:

    uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.predict [--tag eval]

For each of the M = 1,000 RainyDay years it writes ``f9/predict/<tag>/<label>.npz``:

* ``h``: the emulated ``h = zsmax - zb`` (m, float16), 0 where the ensemble calls the cell dry;
* ``p``: the ensemble's probability that the cell is wet, in 1/250 steps (uint8, 0..250);
* ``spread``: the standard deviation of the members' wet probabilities (uint8, 1/250 steps).

**Combination.** ``p`` is the mean of the members' sigmoid; a cell is wet when ``p`` reaches the
threshold chosen on the validation storms (``choose_threshold``; ``threshold.json``), and
its ``h`` is then ``exp`` of the mean of the members' ``log h`` (floored at 0; below ``WET_M`` it
is 0, as in the training target). With one member and ``--dropout-samples n`` the members are
``n`` passes with dropout on (the overrun rule of the plan).

It also writes ``assets.npz``: wall depths (years x footprints) and substation lead depths
(years x sites) read from each emulated grid by ``emulator.assets`` with ``at_assets``'s rules.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

from flood_lab import cache, paths
from flood_lab.domain import WET_M
from flood_lab.emulator import dataset as ds
from flood_lab.emulator import train as tr

OUT = "f9/predict"


def member_folders(root: Path, tag: str, members: list[int] | None = None) -> list[Path]:
    """The trained members of ``f9/train/<tag>/`` (those with ``best.pt``), all or those named."""
    folders = sorted(p.parent for p in (root / tr.WORK / tag).glob("member*/best.pt"))
    if members is not None:
        want = {f"member{k}" for k in members}
        missing = want - {f.name for f in folders}
        if missing:
            raise FileNotFoundError(f"not trained under {root / tr.WORK / tag}: {sorted(missing)}")
        folders = [f for f in folders if f.name in want]
    return folders


def load_members(root: Path, tag: str, device: str, members: list[int] | None = None) -> list:
    import torch

    nets = []
    for folder in member_folders(root, tag, members):
        cfg = json.loads((folder / "config.json").read_text())
        # the inputs follow the members' own version (v3: the analogue channels)
        tr.ANALOGUE = bool(cfg.get("analogue", False))
        net = tr.build_net(cfg["channels"], cfg["base"], cfg["dropout"]).to(device)
        state = torch.load(folder / "best.pt", map_location=device, weights_only=False)
        net.load_state_dict(state["model"])
        net.eval()
        nets.append(net)
    if not nets:
        raise FileNotFoundError(f"no trained member under {root / tr.WORK / tag}")
    return nets


def ensemble(
    nets, x: np.ndarray, device: str, dropout_samples: int = 0, threshold: float = 0.5
) -> dict:
    """Combined output of the members on one input grid; wet where ``p >= threshold``."""
    import torch

    probs, logs = [], []
    with torch.no_grad():
        xt = torch.from_numpy(x[None]).to(device)
        passes = []
        for net in nets:
            if dropout_samples:
                for m in net.modules():
                    if isinstance(m, torch.nn.Dropout2d):
                        m.train()
                passes += [net] * dropout_samples
            else:
                passes.append(net)
        for net in passes:
            out = net(xt).float().cpu().numpy()[0]
            probs.append(1 / (1 + np.exp(-out[0])))
            logs.append(out[1])
    p = np.mean(probs, axis=0)
    h = np.exp(np.mean(logs, axis=0))
    raw = h
    h = np.where((p >= threshold) & (h >= WET_M), h, 0.0)
    return {"p": p, "h": h, "raw_h": raw, "spread": np.std(probs, axis=0), "members": len(passes)}


#: wet thresholds tried on the validation storms
THRESHOLDS = tuple(round(t, 2) for t in np.arange(0.2, 0.81, 0.05))


def choose_threshold(nets, data, device: str, dropout_samples: int = 0) -> dict:
    """The wet threshold on ``p`` with the highest critical success index at 0.1 m (cell-centre
    depth, compared cells outside the block) pooled over the validation storms. Test storms are
    not read."""
    counts = {t: [0, 0, 0] for t in THRESHOLDS}
    cells = data.compared & ~data.block_mask
    for i in data.splits["val"]:
        res = ensemble(nets, data.inputs(data.run_ranks[i]), device, dropout_samples)
        obs = ds.centre_depth(data.h[i].astype("float64"), data.zb, data.ground)[cells] >= 0.1
        for t in THRESHOLDS:
            h = np.where((res["p"] >= t) & (res["raw_h"] >= WET_M), res["raw_h"], 0.0)
            f = ds.centre_depth(h, data.zb, data.ground)[cells] >= 0.1
            counts[t][0] += int((obs & f).sum())
            counts[t][1] += int((obs & ~f).sum())
            counts[t][2] += int((~obs & f).sum())
    csi = {t: (c[0] / sum(c) if sum(c) else 0.0) for t, c in counts.items()}
    best = max(THRESHOLDS, key=lambda t: (csi[t], -abs(t - 0.5)))
    return {"threshold": best, "val_csi_0.1": {str(t): round(v, 4) for t, v in csi.items()}}


def _save(path: Path, **arrays) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def run(
    tag: str = "eval",
    dropout_samples: int = 0,
    root: Path | None = None,
    extra: bool = False,
    out_tag: str | None = None,
    members: list[int] | None = None,
    max_new: int = 0,
) -> dict:
    """Predict every year of realization 1 (or, with ``extra``, of the further realizations of
    ``dataset.build_extra``, into ``extra/`` and ``assets_extra.npz``) with the members of
    ``f9/train/<tag>/``, into ``f9/predict/<out_tag>/`` (default ``tag``). A prediction folder
    holds one model set: ``model.json`` names its members and dropout passes, and a run with
    another set into the same folder is refused (years already predicted are reused).
    ``members``: the member numbers to use (default every trained member of ``tag``), so that the
    single model (member 0) can be run again after the ensemble is trained beside it.
    ``max_new``: stop after predicting this many new years (0: no limit) and return
    ``incomplete``; the command line then exits with code 3, so a script runs it again."""
    from flood_lab.emulator.assets import Geometry
    from flood_lab.risk import event_loss as el

    root = root or cache.root()
    out = root / OUT / (out_tag or tag)
    out.mkdir(parents=True, exist_ok=True)
    data = tr.Data(root)
    device = tr.device_name()
    nets = load_members(root, tag, device, members)
    names = [f.name for f in member_folders(root, tag, members)]
    key = {"train_tag": tag, "members": names, "dropout_samples": dropout_samples}
    key_path = out / "model.json"
    if key_path.exists():
        old = json.loads(key_path.read_text())
        if old != key:
            raise SystemExit(f"{out} holds predictions of {old}, not {key}: use another --out-tag")
    else:
        key_path.write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
    geo = Geometry.build(
        root, paths.SITE / "data" / "substations.geojson", el.study_footprints(root)
    )
    chosen_path = out / "threshold.json"
    if chosen_path.exists():
        chosen = json.loads(chosen_path.read_text())
    else:
        chosen = choose_threshold(nets, data, device, dropout_samples)
        chosen_path.write_text(json.dumps(chosen, indent=1) + "\n", encoding="utf-8")
    years = [dict(y, index=y["rank"]) for y in data.meta["years"]]
    if extra:
        z = np.load(root / ds.OUT / "storms_extra.npz")
        data.forcing, data.scalars = z["forcing"], z["scalars"].astype("float32")
        data.bank = "extra"
        data._fields.clear()
        meta_x = json.loads((root / ds.OUT / "meta_extra.json").read_text())
        years = [dict(y, index=k + 1) for k, y in enumerate(meta_x["years"])]
        out = out / "extra"
        out.mkdir(parents=True, exist_ok=True)
    walls = np.full((len(years), len(geo.starts)), np.nan, dtype="float32")
    lead = np.zeros((len(years), len(geo.site_ids)), dtype="float32")
    zb = data.zb.astype("float64")
    t0 = time.perf_counter()
    new = 0
    for k, y in enumerate(years):
        path = out / f"{y['label']}.npz"
        if path.exists():
            with np.load(path) as z:
                h = z["h"].astype("float64")
        else:
            res = ensemble(
                nets, data.inputs(y["index"]), device, dropout_samples, chosen["threshold"]
            )
            h = res["h"]
            new += 1
            _save(
                path,
                h=h.astype("float16"),
                p=np.round(res["p"] * 250).astype("uint8"),
                spread=np.round(res["spread"] * 250).astype("uint8"),
            )
        level = np.where(h > 0, zb + h, np.nan)
        walls[k], lead[k] = geo.depths(level)
        data._fields.pop(y["index"], None)
        if max_new and new >= max_new and k + 1 < len(years):
            # a fresh process for the next chunk (a long process slows down on this machine,
            # 2026-11-29); assets and info are written by the run that finds every year done
            return {"tag": tag, "extra": extra, "incomplete": True, "predicted_now": new}
    seconds = round(time.perf_counter() - t0, 1)
    _save(
        (out.parent / "assets_extra.npz") if extra else (out / "assets.npz"),
        labels=np.array([y["label"] for y in years]),
        walls=walls,
        lead=lead,
        site_ids=np.array(geo.site_ids),
    )
    info = {"tag": tag, "years": len(years), "members": len(nets), "seconds": seconds}
    info["extra"] = extra
    info["threshold"] = chosen
    info["dropout_samples"] = dropout_samples
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="eval")
    ap.add_argument("--dropout-samples", type=int, default=0)
    ap.add_argument("--extra", action="store_true")
    ap.add_argument("--out-tag", default=None, help="prediction folder (default: --tag)")
    ap.add_argument("--members", type=int, nargs="*", default=None, help="default: all trained")
    ap.add_argument("--max-new", type=int, default=0, help="new years per process (0: all)")
    a = ap.parse_args(argv)
    members = a.members or None
    info = run(
        a.tag,
        a.dropout_samples,
        extra=a.extra,
        out_tag=a.out_tag,
        members=members,
        max_new=a.max_new,
    )
    print(json.dumps(info), flush=True)
    return 3 if info.get("incomplete") else 0


if __name__ == "__main__":
    raise SystemExit(main())
