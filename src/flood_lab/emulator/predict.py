"""F9 steps 3-4: the trained ensemble on every synthetic year (FE3, FE4). Needs PyTorch:

    uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.predict [--tag eval]

For each of the M = 1,000 RainyDay years it writes ``f9/predict/<tag>/<label>.npz``:

* ``h``: the emulated ``h = zsmax - zb`` (m, float16), 0 where the ensemble calls the cell dry;
* ``p``: the ensemble's probability that the cell is wet, in 1/250 steps (uint8, 0..250);
* ``spread``: the standard deviation of the members' wet probabilities (uint8, 1/250 steps).

**Combination.** ``p`` is the mean of the members' sigmoid; a cell is wet when ``p >= 0.5``, and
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
from flood_lab.emulator import train as tr

OUT = "f9/predict"


def load_members(root: Path, tag: str, device: str) -> list:
    import torch

    nets = []
    for folder in sorted((root / tr.WORK / tag).glob("member*")):
        if not (folder / "best.pt").exists():
            continue
        cfg = json.loads((folder / "config.json").read_text())
        net = tr.build_net(cfg["channels"], cfg["base"], cfg["dropout"]).to(device)
        state = torch.load(folder / "best.pt", map_location=device, weights_only=False)
        net.load_state_dict(state["model"])
        net.eval()
        nets.append(net)
    if not nets:
        raise FileNotFoundError(f"no trained member under {root / tr.WORK / tag}")
    return nets


def ensemble(nets, x: np.ndarray, device: str, dropout_samples: int = 0) -> dict:
    """Combined output of the members on one input grid."""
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
    h = np.where((p >= 0.5) & (h >= WET_M), h, 0.0)
    return {"p": p, "h": h, "spread": np.std(probs, axis=0), "members": len(passes)}


def _save(path: Path, **arrays) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def run(tag: str = "eval", dropout_samples: int = 0, root: Path | None = None) -> dict:
    from flood_lab.emulator.assets import Geometry
    from flood_lab.risk import event_loss as el

    root = root or cache.root()
    out = root / OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    data = tr.Data(root)
    device = tr.device_name()
    nets = load_members(root, tag, device)
    geo = Geometry.build(
        root, paths.SITE / "data" / "substations.geojson", el.study_footprints(root)
    )
    years = data.meta["years"]
    walls = np.full((len(years), len(geo.starts)), np.nan, dtype="float32")
    lead = np.zeros((len(years), len(geo.site_ids)), dtype="float32")
    zb = data.zb.astype("float64")
    t0 = time.perf_counter()
    for k, y in enumerate(years):
        path = out / f"{y['label']}.npz"
        if path.exists():
            with np.load(path) as z:
                h = z["h"].astype("float64")
        else:
            res = ensemble(nets, data.inputs(y["rank"]), device, dropout_samples)
            h = res["h"]
            _save(
                path,
                h=h.astype("float16"),
                p=np.round(res["p"] * 250).astype("uint8"),
                spread=np.round(res["spread"] * 250).astype("uint8"),
            )
        level = np.where(h > 0, zb + h, np.nan)
        walls[k], lead[k] = geo.depths(level)
        data._fields.pop(y["rank"], None)
    seconds = round(time.perf_counter() - t0, 1)
    _save(
        out / "assets.npz",
        labels=np.array([y["label"] for y in years]),
        walls=walls,
        lead=lead,
        site_ids=np.array(geo.site_ids),
    )
    info = {"tag": tag, "years": len(years), "members": len(nets), "seconds": seconds}
    info["dropout_samples"] = dropout_samples
    (out / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="eval")
    ap.add_argument("--dropout-samples", type=int, default=0)
    a = ap.parse_args(argv)
    print(json.dumps(run(a.tag, a.dropout_samples)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
