"""F9 check: the emulator against the solver, and the event-loss table with and without it.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.f9_emulator

Reads the dataset (``emulator.dataset``), the training folders (``emulator.train``), the
ensemble's predictions (``emulator.predict``) and the extended event-loss figures
(``risk.f9_extend``, ``site/flood/data/f9/extended.json``). Writes
``site/flood/data/f9/scores.json``,
the figures of the plan's visual test under ``docs/flood/figures/f9/`` and the record ``f9``.

Visual test (plan F9): six held-out storms (solver, emulator, difference); asset depth, emulator
against solver; scores by split; reliability diagram; exceedance curve with and without the
emulator. Added: the training curves of the members.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
from pathlib import Path

import numpy as np

from flood_lab import cache, depth_scale, domain, paths
from flood_lab.checks import f3_model
from flood_lab.checks.f6_risk import BLUE, GRID_GREY, INK, INK2, ORANGE, PURPLE
from flood_lab.emulator import dataset as ds
from flood_lab.emulator import evaluate as ev
from flood_lab.emulator import train as tr
from flood_lab.records import Check, Input, Parameter, Record, software
from flood_lab.risk import f9_extend
from lab_common.io import write_json_atomic

RECORD_ID = "f9"
REL = "docs/flood/figures/f9"
DATA = paths.SITE / "data" / "f9"
#: plan F9 pass rule (proposed): CSI at 0.1 m on held-out storms
CSI_PASS = 0.6
#: proposed for the next version (Yuri, 2026-11-29): beat the analogue reference by this margin
NEXT_MARGIN = 0.05
FE5 = (
    "The emulator is trained and tested in one neighbourhood (the 4 km square of Williamsburg and "
    "Greenpoint) on one solver set-up; no claim is made that it transfers to another city or "
    "another model (FE5). The held-out block tests new terrain inside the same square only."
)


def _png(figure, name: str, out: Path) -> str:
    import io

    plt = f3_model._plt()
    buffer = io.BytesIO()
    figure.savefig(
        buffer, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".png.part")
    part.write_bytes(buffer.getvalue())
    part.replace(path)
    plt.close(figure)
    return f"{REL}/{name}"


def _depth_axis(axis, depth, title: str, block) -> None:
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Rectangle

    g = domain.GRID
    extent = (g.west, g.east, g.south, g.north)
    cmap = ListedColormap(list(depth_scale.COLOURS))
    norm = BoundaryNorm([*depth_scale.BREAKS_M, 99.0], cmap.N)
    shown = np.where(depth >= depth_scale.BREAKS_M[0], depth, np.nan)
    axis.imshow(shown, extent=extent, cmap=cmap, norm=norm, interpolation="nearest")
    _block_outline(axis, block, Rectangle)
    axis.set_title(title, fontsize=8)
    axis.set_xticks([])
    axis.set_yticks([])


def _block_outline(axis, block, Rectangle) -> None:
    g = domain.GRID
    r, c, s = block
    axis.add_patch(
        Rectangle(
            (g.west + c * g.cell, g.north - (r + s) * g.cell),
            s * g.cell,
            s * g.cell,
            fill=False,
            lw=0.8,
            ls="--",
            ec=INK2,
        )
    )


def figure_storms(rows, block, out: Path) -> str:
    """Rows: (label, solver depth, emulator depth, csi 0.1)."""
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch, Rectangle

    plt = f3_model._plt()
    fig, axes = plt.subplots(len(rows), 3, figsize=(8.6, 2.75 * len(rows)))
    g = domain.GRID
    extent = (g.west, g.east, g.south, g.north)
    # difference: two hues, grey middle (within 0.05 m)
    dbreaks = [-99, -0.3, -0.1, -0.05, 0.05, 0.1, 0.3, 99]
    dcols = ["#b2182b", "#ef8a62", "#fddbc7", "#f0f0f0", "#d1e5f0", "#67a9cf", "#2166ac"]
    dcmap, dnorm = ListedColormap(dcols), BoundaryNorm(dbreaks, len(dcols))
    for i, (label, sol, emu, csi) in enumerate(rows):
        wet_s, wet_e = int((sol >= 0.05).sum()), int((emu >= 0.05).sum())
        _depth_axis(axes[i, 0], sol, f"{label}: solver\n{wet_s:,} cells wet", block)
        _depth_axis(axes[i, 1], emu, f"emulator\n{wet_e:,} cells wet", block)
        diff = np.where((sol >= 0.05) | (emu >= 0.05), emu - sol, np.nan)
        axes[i, 2].imshow(diff, extent=extent, cmap=dcmap, norm=dnorm, interpolation="nearest")
        _block_outline(axes[i, 2], block, Rectangle)
        cs = "n/a" if csi is None else f"{csi:.2f}"
        axes[i, 2].set_title(f"emulator minus solver\nCSI at 0.1 m {cs}", fontsize=8)
        axes[i, 2].set_xticks([])
        axes[i, 2].set_yticks([])
    depth_h = [
        Patch(color=c, label=lab)
        for c, lab in zip(depth_scale.COLOURS, depth_scale.LABELS, strict=True)
    ]
    diff_h = [
        Patch(color=dcols[0], label="emulator shallower by 0.3 m or more"),
        Patch(color=dcols[3], label="within 0.05 m"),
        Patch(color=dcols[-1], label="emulator deeper by 0.3 m or more"),
    ]
    fig.legend(handles=depth_h + diff_h, loc="lower center", ncol=2, fontsize=7, frameon=False)
    fig.suptitle(
        "Six held-out storms: cell-centre depth, compared cells only. Dashed square: held-out "
        "block.\nLimit: one neighbourhood, one solver set-up; not a claim for another city (FE5)",
        fontsize=8.5,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.97))
    return _png(fig, "storms.png", out)


def figure_assets(sol_w, emu_w, sol_l, emu_l, n_storms: int, out: Path) -> str:
    plt = f3_model._plt()
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    ax = axes[0]
    keep = np.isfinite(sol_w) & np.isfinite(emu_w) & ((sol_w >= 0.05) | (emu_w >= 0.05))
    lim = float(max(np.nanmax(sol_w[keep]), np.nanmax(emu_w[keep]))) if keep.any() else 1.0
    hb = ax.hexbin(
        sol_w[keep],
        emu_w[keep],
        gridsize=45,
        bins="log",
        cmap="Blues",
        mincnt=1,
        extent=(0, lim, 0, lim),
    )
    fig.colorbar(hb, ax=ax, label="building-storm pairs (log)")
    ax.plot([0, lim], [0, lim], color=INK2, lw=1)
    ax.set_xlabel("solver wall depth, m")
    ax.set_ylabel("emulator wall depth, m")
    ax.set_title(
        f"Buildings, {n_storms} held-out storms\n{int(keep.sum()):,} pairs wet in either",
        fontsize=9,
    )
    ax = axes[1]
    lim2 = max(float(np.max(sol_l)), float(np.max(emu_l)), 0.1)
    ax.scatter(sol_l.ravel(), emu_l.ravel(), s=22, color=BLUE, edgecolor="white", lw=0.8)
    ax.plot([0, lim2], [0, lim2], color=INK2, lw=1)
    ax.set_xlabel("solver lead depth, m")
    ax.set_ylabel("emulator lead depth, m")
    ax.set_title(f"Substations (lead depth on 25 m2), {n_storms} held-out storms", fontsize=9)
    for a in axes:
        a.grid(color=GRID_GREY, lw=0.6)
    fig.suptitle("Depth at the assets, emulator against solver (at_assets rules)", fontsize=9)
    fig.tight_layout()
    return _png(fig, "assets.png", out)


def figure_scores(scores: dict, analogue: dict, out: Path) -> str:
    plt = f3_model._plt()
    names = ["test", "block", "block_all_storms", "val", "train"]
    titles = {
        "test": "held-out storms",
        "block": "held-out block,\nheld-out storms",
        "block_all_storms": "held-out block,\nall storms",
        "val": "validation storms",
        "train": "training storms\n(in sample)",
    }
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    x = np.arange(len(names))
    for k, (t, col) in enumerate(((0.1, BLUE), (0.3, ORANGE))):
        vals = [scores[n][f"csi_{t:.1f}"] or 0.0 for n in names]
        bars = ax.bar(
            x + (k - 0.5) * 0.36,
            vals,
            0.34,
            color=col,
            label=f"CSI at {t} m",
            edgecolor="white",
            lw=2,
        )
        for b, v in zip(bars, vals, strict=True):
            ax.text(
                b.get_x() + b.get_width() / 2,
                v + 0.01,
                f"{v:.2f}",
                ha="center",
                fontsize=7.5,
                color=INK,
            )
    for k, name in enumerate(names):
        if name in ("test", "block"):
            ax.plot(
                k - 0.44,
                analogue[name]["csi_0.1"],
                marker="D",
                ms=7,
                color=INK,
                mfc="white",
                mew=1.5,
                ls="none",
                label="nearest-storm analogue, no learning (0.1 m; in the block it reads the "
                "solver runs there, which the emulator may not)"
                if name == "test"
                else None,
            )
    ax.axhline(
        CSI_PASS, color=INK2, ls="--", lw=1, label="pass at 0.1 m on held-out storms (proposed)"
    )
    ax.set_xticks(
        x,
        [
            f"{titles[n]}\n{scores[n]['storms']} storms, RMSE {scores[n]['rmse_wet_m']} m"
            for n in names
        ],
        fontsize=7.5,
    )
    ax.set_ylim(0, 1)
    ax.set_ylabel("critical success index")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.grid(axis="y", color=GRID_GREY, lw=0.6)
    ax.set_title(
        "Scores by split: cell-centre depth on compared cells; RMSE over the cells the solver "
        "wets (0.05 m).\nLimit: one neighbourhood; the block is new terrain in the same "
        "square (FE5)",
        fontsize=8,
    )
    fig.tight_layout()
    return _png(fig, "scores.png", out)


def figure_reliability(scores: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    ax.plot([0, 1], [0, 1], color=INK2, lw=1)
    for name, col, mk in (("test", BLUE, "o"), ("block", ORANGE, "s")):
        rel = [r for r in scores[name]["reliability"] if r["cells"]]
        ax.plot(
            [r["mean_p"] for r in rel],
            [r["solver_wet_share"] for r in rel],
            marker=mk,
            ms=6,
            lw=2,
            color=col,
            label=f"{'held-out storms' if name == 'test' else 'held-out block'} "
            f"(ECE {scores[name]['ece']})",
        )
    ax.set_xlabel("ensemble wet probability (bin mean)")
    ax.set_ylabel("share of cells the solver wets")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.grid(color=GRID_GREY, lw=0.6)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    n = sum(r["cells"] for r in scores["test"]["reliability"])
    ax.set_title(
        f"Reliability of the wet head (h >= 0.05 m)\n{n:,} cell-storms, held-out storms; "
        "bins of 0.1",
        fontsize=8.5,
    )
    fig.tight_layout()
    return _png(fig, "reliability.png", out)


def figure_exceedance(ext: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    # drawn widest first: the 30 rarest years are solver runs in both the solver and the extended
    # set, so their curves coincide there
    styles = {
        "extended": ("extended: 150 solver + 850 emulated years", ORANGE, "-", 3.5),
        "solver": ("solver runs only (150 storms, block weights)", BLUE, "-", 1.6),
        "emulator_all": ("emulator only, 1,000 years", PURPLE, "--", 1.6),
        "extended_more_years": (
            "150 solver + 5,850 emulated years (M = 6,000)",
            "#1baf7a",
            ":",
            2.0,
        ),
    }
    for name, (lab, col, ls, lw) in styles.items():
        if name not in ext["results"]:
            continue
        pts = np.array(ext["results"][name]["exceedance_low"])
        if not len(pts):
            continue
        loss, p = pts[:, 0], pts[:, 2]
        ok = (loss > 0) & (p > 0)
        ax.step(1 / p[ok], loss[ok] / 1e6, where="post", color=col, ls=ls, lw=lw, label=lab)
    ax.set_xscale("log")
    ax.set_xlabel("return period, years (1 / P(L >= x))")
    ax.set_ylabel("portfolio annual loss, $ million (2026)")
    ax.grid(color=GRID_GREY, lw=0.6)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title(
        "Loss exceedance, Nirandjan substation family, main case (F6).\n"
        "Limit: emulated years carry the emulator's error; values rest on placeholder "
        "substation values [P]",
        fontsize=8,
    )
    fig.tight_layout()
    return _png(fig, "exceedance.png", out)


def figure_training(logs: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    styles = {"eval_v1": ("#a3a3a3", ":"), "eval_v2": (ORANGE, "--")}
    for name, rows in sorted(logs.items()):
        col, ls = styles.get(name.split("/")[0], (BLUE, "-"))
        ax.plot(
            [r["step"] for r in rows],
            [r["val"]["loss"] for r in rows],
            color=col,
            ls=ls,
            lw=2,
            marker="o",
            ms=4,
            label=name,
        )
    ax.set_xlabel("training step")
    ax.set_ylabel("validation loss (BCE + log-depth MSE)")
    ax.grid(color=GRID_GREY, lw=0.6)
    ax.legend(frameon=False, fontsize=8)
    ax.set_title(
        "Validation loss by version: v1 uniform storms, v2 stratified, v3 (used) with the "
        "analogue.\nValidation storms only, outside the block",
        fontsize=8.5,
    )
    fig.tight_layout()
    return _png(fig, "training.png", out)


def model_key(root: Path, tag: str) -> dict:
    """``model.json`` of a prediction folder: training tag, members, dropout passes."""
    path = root / "f9" / "predict" / tag / "model.json"
    if not path.exists():
        return {"train_tag": tag, "members": None, "dropout_samples": None}
    return json.loads(path.read_text())


def set_summary(root: Path, tag: str, scores: dict | None = None) -> dict:
    """Compact figures of one model set: its scores (held-out storms, block, validation) and
    its extended event-loss table (``f9_extend.out_dir``)."""
    scores = scores or ev.score(root, root / "f9" / "predict" / tag)
    ext = json.loads((f9_extend.out_dir(tag, root) / "extended.json").read_text())
    boot = ext["bootstrap"]
    out = {"model": model_key(root, tag), "scores": {}, "eal": {}, "eal_interval": {}}
    for split in ("test", "block", "val"):
        sc = scores[split]
        out["scores"][split] = {
            k: sc.get(k) for k in ("csi_0.1", "csi_0.3", "rmse_wet_m", "bias_wet_m", "ece")
        }
    for name, res in ext["results"].items():
        out["eal"][name] = {f: res["families"][f]["eal"] for f in ext["families"]}
    for name in boot:
        out["eal_interval"][name] = {f: boot[name][f]["eal"] for f in ext["families"]}
    return out


def comparisons(root: Path, main_tag: str) -> dict:
    """Every other model set with an extended table in the cache (``f9_extend.COMPARE``). A tag
    ``<set>-m<k>`` is member ``k`` of the ensemble ``<set>`` run alone (no dropout): its figures
    give that ensemble's member band and are not a model set of their own."""
    found = sorted(p.parent.name for p in (root / f9_extend.COMPARE).glob("*/extended.json"))
    member = re.compile(r"^(.+)-m(\d+)$")
    sets = {t: set_summary(root, t) for t in found if not member.match(t) and t != main_tag}
    for t in found:
        if m := member.match(t):
            parent, k = m.groups()
            if parent in sets or parent == main_tag:
                sets.setdefault(parent, {}).setdefault("members_alone", {})[f"member{k}"] = (
                    set_summary(root, t)
                )
    return sets


def member_band(summary: dict) -> dict | None:
    """Lowest and highest value over the members run alone: CSI by split and threshold, and the
    extended EAL of each family (1,000 years)."""
    alone = summary.get("members_alone")
    if not alone:
        return None
    m = list(alone.values())
    band: dict = {"members": sorted(alone), "scores": {}, "eal_extended": {}}
    for split in ("test", "block"):
        band["scores"][split] = {
            k: [min(x["scores"][split][k] for x in m), max(x["scores"][split][k] for x in m)]
            for k in ("csi_0.1", "csi_0.3")
        }
    for f in m[0]["eal"]["extended"]:
        vals = [x["eal"]["extended"][f] for x in m]
        band["eal_extended"][f] = [min(vals), max(vals)]
    return band


def figure_model_sets(sets: dict, analogue: dict, solver_interval: list, out: Path) -> str:
    """CSI on held-out storms and the block, and the extended EAL, of each model set; whiskers:
    the members run alone; diamonds: the analogue reference."""
    plt = f3_model._plt()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
    names = list(sets)
    cols = [BLUE, ORANGE, PURPLE, "#1baf7a"]
    groups = [("test", 0.1), ("test", 0.3), ("block", 0.1), ("block", 0.3)]
    ax = axes[0]
    width = 0.8 / len(names)
    x = np.arange(len(groups))
    for k, name in enumerate(names):
        vals = [sets[name]["scores"][sp][f"csi_{t:.1f}"] or 0.0 for sp, t in groups]
        pos = x + (k - (len(names) - 1) / 2) * width
        ax.bar(pos, vals, width * 0.92, color=cols[k % 4], label=sets[name]["label"])
        for xp, v in zip(pos, vals, strict=True):
            ax.text(xp, v + 0.012, f"{v:.3f}", ha="center", fontsize=7, color=INK)
        band = sets[name].get("band")
        if band:
            lo = [band["scores"][sp][f"csi_{t:.1f}"][0] for sp, t in groups]
            hi = [band["scores"][sp][f"csi_{t:.1f}"][1] for sp, t in groups]
            ax.vlines(pos, lo, hi, color=INK, lw=1.4)
            ax.plot(pos, lo, "_", color=INK, ms=8)
            ax.plot(pos, hi, "_", color=INK, ms=8)
    ax.plot(
        x,
        [analogue[sp][f"csi_{t:.1f}"] for sp, t in groups],
        "D",
        ms=7,
        color=INK,
        mfc="white",
        mew=1.5,
        ls="none",
        label="nearest-storm analogue (in the block it reads the solver runs there)",
    )
    ax.axhline(CSI_PASS, color=INK2, ls="--", lw=1, label="pass at 0.1 m, held-out storms")
    ax.set_xticks(
        x, [f"{'held-out storms' if sp == 'test' else 'held-out block'}\n{t} m" for sp, t in groups]
    )
    ax.set_ylim(0, 1)
    ax.set_ylabel("critical success index")
    ax.grid(axis="y", color=GRID_GREY, lw=0.6)
    ax.legend(frameon=False, fontsize=7, loc="upper right")
    ax.set_title("CSI by model set; whiskers: the five members run alone", fontsize=8.5)
    ax = axes[1]
    ax.axhspan(solver_interval[0] / 1e6, solver_interval[1] / 1e6, color=GRID_GREY, alpha=0.6)
    for k, name in enumerate(names):
        v = sets[name]["eal"]["extended"]["low"] / 1e6
        lo, hi = (np.array(sets[name]["eal_interval"]["extended"]["low"]) / 1e6).tolist()
        ax.errorbar(k, v, yerr=[[v - lo], [hi - v]], fmt="o", color=cols[k % 4], ms=8, capsize=5)
        ax.text(k + 0.08, v, f"${v:.2f} M", fontsize=7.5, color=INK, va="center")
        band = sets[name].get("band")
        if band:
            b = np.array(band["eal_extended"]["low"]) / 1e6
            ax.vlines(k - 0.12, b[0], b[1], color=INK, lw=3)
    ax.set_xticks(range(len(names)), [sets[n]["label"] for n in names], fontsize=7.5)
    ax.set_xlim(-0.6, len(names) - 0.4)
    ax.set_ylabel("EAL, $ million (2026), Nirandjan family")
    ax.grid(axis="y", color=GRID_GREY, lw=0.6)
    ax.set_title(
        "Extended EAL, 150 solver + 850 emulated\nyears, 5-95% bootstrap. Grey: solver-only\n"
        "interval. Black bar: members run alone",
        fontsize=8.5,
    )
    fig.suptitle(
        "Model sets of the emulator. Limit: one neighbourhood, one solver set-up (FE5)", fontsize=9
    )
    fig.tight_layout()
    return _png(fig, "model_sets.png", out)


def _hardware() -> dict:
    def sysctl(key: str) -> str:
        try:
            return subprocess.run(
                ["sysctl", "-n", key], capture_output=True, text=True, check=True
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return "not available"

    mem = sysctl("hw.memsize")
    return {
        "machine": platform.machine(),
        "chip": sysctl("machdep.cpu.brand_string"),
        "memory_gb": round(int(mem) / 2**30, 1) if mem.isdigit() else mem,
        "os": platform.platform(),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--tag", default=f9_extend.MAIN_TAG, help="prediction folder of the record's main set"
    )
    ap.add_argument("--train-tag", default=None, help="training folder (default: model.json's)")
    ap.add_argument("--figures", type=Path, default=paths.FIGURES / "f9")
    ap.add_argument("--records", type=Path, default=paths.RECORDS)
    args = ap.parse_args(argv)
    root = cache.root()
    d = root / ds.OUT
    meta = json.loads((d / "meta.json").read_text())
    pred = root / "f9" / "predict" / args.tag
    scores = ev.score(root, pred)
    analogue = ev.analogue_baseline(root)
    analogue_val = ev.analogue_baseline(root, "val")
    versions, all_logs = {}, {}
    key = model_key(root, args.tag)
    train_tag = args.train_tag or key["train_tag"]
    used = key["members"]  # the members of the main set (None: every member of train_tag)

    def member_dirs(name: str) -> list[Path]:
        dirs = sorted((root / tr.WORK / name).glob("member*"))
        return [f for f in dirs if used is None or name != train_tag or f.name in used]

    for name in ("eval_v1", "eval_v2", train_tag):
        for folder in member_dirs(name):
            rows_v = [json.loads(x) for x in (folder / "log.jsonl").read_text().splitlines() if x]
            if rows_v:
                all_logs[f"{name}/{folder.name}".replace(f"{train_tag}/", "eval_v3/")] = rows_v
                versions[f"{name}/{folder.name}"] = {
                    "steps": rows_v[-1]["step"],
                    "val_csi_0.1_at_p_0.5_last": round(rows_v[-1]["val"]["csi_010"], 4),
                    "val_loss_best": round(min(r["val"]["loss"] for r in rows_v), 4),
                }
    tg = np.load(d / "targets.npz")
    st = np.load(d / "statics.npz")
    zb, ground, compared = (
        st["zb"].astype("float64"),
        st["ground"].astype("float64"),
        st["compared"],
    )
    b = meta["block"]
    block = (b["row"], b["col"], b["size"])
    ranks = [int(r) for r in tg["ranks"]]
    test = meta["splits"]["test"]

    # six held-out storms: of the test storms the solver wets (>= 100 compared cells at 0.1 m),
    # six spread evenly by wet area
    wet_area = {}
    for r in test:
        h = tg["h"][ranks.index(r)].astype("float64")
        wet_area[r] = int((ds.centre_depth(h, zb, ground)[compared] >= 0.1).sum())
    cand = sorted((r for r in test if wet_area[r] >= 100), key=lambda r: wet_area[r])
    pick = (
        [cand[int(round(k))] for k in np.linspace(0, len(cand) - 1, min(6, len(cand)))]
        if cand
        else []
    )
    csi_of = {lab: v for lab, v, _ in scores["test"]["per_storm_0.1"]}
    rows = []
    for r in pick:
        label = f"cat_r{r:04d}"
        h = tg["h"][ranks.index(r)].astype("float64")
        with np.load(pred / f"{label}.npz") as z:
            he = z["h"].astype("float64")
        sol = np.where(compared, ds.centre_depth(h, zb, ground), np.nan)
        emu = np.where(compared, ds.centre_depth(he, zb, ground), np.nan)
        rows.append((f"rank {r}", np.nan_to_num(sol), np.nan_to_num(emu), csi_of.get(label)))

    # asset depths on the held-out storms
    with np.load(pred / "assets.npz") as z:
        labels = [str(s) for s in z["labels"]]
        e_w, e_l = z["walls"], z["lead"]
    sw, ew, sl, el_ = [], [], [], []
    for r in test:
        label = f"cat_r{r:04d}"
        with np.load(root / "f4" / "frequency_cover" / "per_run" / f"{label}.npz") as z:
            sw.append(z["walls"])
            sl.append(z["site_lead"])
        ew.append(e_w[labels.index(label)])
        el_.append(e_l[labels.index(label)])
    sw, ew, sl, el_ = map(np.asarray, (sw, ew, sl, el_))
    both = np.isfinite(sw) & np.isfinite(ew)
    asset_numbers = {}
    for t in (0.05, 0.3):
        o, f = (sw >= t) & both, (ew >= t) & both
        h_, m_, fa = int((o & f).sum()), int((o & ~f).sum()), int((~o & f).sum())
        asset_numbers[f"buildings_csi_{t}"] = (
            round(h_ / (h_ + m_ + fa), 4) if h_ + m_ + fa else None
        )
        asset_numbers[f"buildings_wet_{t}_solver_emulator"] = [int(o.sum()), int(f.sum())]
    wet_pairs = both & ((sw >= 0.05) | (ew >= 0.05))
    asset_numbers["buildings_rmse_wet_m"] = round(
        float(np.sqrt(np.mean((ew[wet_pairs] - sw[wet_pairs]) ** 2))), 4
    )
    asset_numbers["substation_lead_mae_m"] = round(float(np.mean(np.abs(el_ - sl))), 4)
    asset_numbers["substation_lead_max_abs_m"] = round(float(np.max(np.abs(el_ - sl))), 4)

    # training
    logs, configs = {}, {}
    for folder in member_dirs(train_tag):
        logs[folder.name] = [
            json.loads(x) for x in (folder / "log.jsonl").read_text().splitlines() if x
        ]
        configs[folder.name] = json.loads((folder / "config.json").read_text())
    train_seconds = {}
    for k, rows_ in logs.items():
        # the session clock restarts on resume: sum the last value of each session
        total, prev = 0.0, 0.0
        for r in rows_:
            if r["seconds_this_session"] < prev:
                total += prev
            prev = r["seconds_this_session"]
        train_seconds[k] = round(total + prev, 1)
    info = json.loads((pred / "info.json").read_text())
    ext = json.loads((DATA / "extended.json").read_text())

    figures = [
        figure_storms(rows, block, args.figures),
        figure_assets(sw.ravel(), ew.ravel(), sl, el_, len(test), args.figures),
        figure_scores(scores, analogue, args.figures),
        figure_reliability(scores, args.figures),
        figure_exceedance(ext, args.figures),
        figure_training(all_logs, args.figures),
    ]
    # the other model sets (the ensemble of five beside the single model, or the reverse)
    others = comparisons(root, args.tag)
    model_sets = {args.tag: set_summary(root, args.tag, scores)}
    if args.tag in others:
        model_sets[args.tag]["members_alone"] = others.pop(args.tag)["members_alone"]
    model_sets |= others
    for name, sset in model_sets.items():
        sset["band"] = member_band(sset)
        sset.pop("members_alone", None)
        mk = sset["model"]
        n = len(mk["members"] or [])
        sset["label"] = (
            f"{name}: {n} members"
            if not mk.get("dropout_samples")
            else f"{name}: {n} model, {mk['dropout_samples']} dropout passes"
        )
        sset["main"] = name == args.tag
    if len(model_sets) > 1:
        figures.append(
            figure_model_sets(
                model_sets, analogue, ext["bootstrap"]["solver"]["low"]["eal"], args.figures
            )
        )

    eal = {
        k: {f: ext["results"][k]["families"][f]["eal"] for f in ext["families"]}
        for k in ext["results"]
    }
    within = {
        f: ext["bootstrap"]["solver"][f]["eal"][0]
        <= eal["extended"][f]
        <= ext["bootstrap"]["solver"][f]["eal"][1]
        for f in ext["families"]
    }
    csi_test = scores["test"]["csi_0.1"]
    checks = [
        Check(
            "CSI at 0.1 m on held-out storms",
            "critical success index of depth >= 0.1 m, pooled over the 30 held-out storms, "
            "compared "
            "cells outside the held-out block",
            None if csi_test is None else csi_test >= CSI_PASS,
            csi_test,
            CSI_PASS,
            proposed=True,
            note=(
                f"reported with the analogue reference beside it (CSI "
                f"{analogue['test']['csi_0.1']}): level with copying the nearest solver run; weak "
                f"on new terrain (block {scores['block']['csi_0.1']}). Kept for Demo 2 by Yuri, "
                "2026-11-29 (CH-33)"
            ),
        ),
        Check(
            "extended EAL inside the solver's bootstrap interval",
            "F6 main-case portfolio EAL with the emulator (150 solver + 850 emulated years) "
            "within the "
            "5-95% bootstrap interval of the solver-only value (FR8), each substation family",
            all(within.values()),
            {
                f: [
                    round(eal["extended"][f]),
                    [round(v) for v in ext["bootstrap"]["solver"][f]["eal"]],
                ]
                for f in within
            },
            "inside [5%, 95%]",
            proposed=True,
        ),
        Check(
            "held-out block reported with FE5's statement",
            "the spatial-block score is reported whatever it is, with the statement that no "
            "transfer is claimed",
            True,
            {"csi_0.1": scores["block"]["csi_0.1"], "csi_0.3": scores["block"]["csi_0.3"]},
            "reported whatever the value, with FE5's statement",
        ),
        Check(
            "solver-only figures equal F6",
            "the solver set summed again by F6's code gives F6's EAL (metrics.json), each family",
            max(ext["solver_equals_f6_eal_abs_diff"].values()) < 1.0,
            ext["solver_equals_f6_eal_abs_diff"],
            "< $1",
        ),
        Check(
            "hardware and time recorded (FE6)",
            "device, chip, memory and training seconds of every member are in the record",
            bool(train_seconds) and all(c["device"] for c in configs.values()),
            {
                "devices": len({c["device"] for c in configs.values()}),
                "training seconds": train_seconds,
            },
            "a device and training seconds for every member",
            note="device: " + ", ".join(sorted({c["device"] for c in configs.values()})),
        ),
    ]
    numbers = {
        "scores": {
            k: {kk: vv for kk, vv in v.items() if not kk.startswith("per_storm_")}
            for k, v in scores.items()
        },
        "assets_held_out_storms": asset_numbers,
        "eal": eal,
        "eal_extended_within_solver_interval": within,
        "bootstrap_eal": {
            k: {f: ext["bootstrap"][k][f]["eal"] for f in ext["families"]} for k in ext["bootstrap"]
        },
        "tails_low": {
            k: {t: ext["results"][k]["families"]["low"]["levels"][t] for t in ("100", "500")}
            for k in ext["results"]
        },
        "test_storms_losses": ext["test_storms"],
        "hardware": _hardware(),
        "training_seconds": train_seconds,
        "members": len(configs),
        "prediction": info,
        "dataset": {
            "runs": meta["runs"],
            "synthetic_years": meta["synthetic_years"],
            "splits": {k: len(v) for k, v in meta["splits"].items()},
            "block": block,
            "bytes": int(sum(p.stat().st_size for p in d.glob("*"))),
        },
        "six_storms": pick,
        "analogue_baseline": {
            k: {kk: analogue[k][kk] for kk in ("csi_0.1", "csi_0.3", "rmse_wet_m", "bias_wet_m")}
            for k in ("test", "block")
        },
        "analogue_baseline_val_csi_0.1": analogue_val["test"]["csi_0.1"],
        "versions": versions,
        "threshold": info.get("threshold"),
        "model_sets": model_sets,
    }
    DATA.mkdir(parents=True, exist_ok=True)
    write_json_atomic(
        DATA / "scores.json", {"scores": scores, "assets": asset_numbers, "fe5": FE5}, indent=1
    )
    cfg0 = next(iter(configs.values())) if configs else {}
    record = Record(
        id=RECORD_ID,
        stage="F9",
        title="Solver emulator: scores on held-out storms and block, and the extended "
        "event-loss table",
        inputs=[
            Input.of(d / "meta.json", root=root),
            Input.of(d / "targets.npz", root=root),
            Input.of(d / "storms.npz", root=root),
            Input.of(d / "statics.npz", root=root),
            Input.of(pred / "assets.npz", root=root),
            Input.of(DATA / "extended.json", root=paths.ROOT),
        ],
        parameters=[
            Parameter("wet_m", ds.WET_M, "P", "domain.WET_M"),
            Parameter("drainage_cells", ds.DRAINAGE_CELLS, "P", "emulator.dataset"),
            Parameter("block_cells", ds.BLOCK, "P", "emulator.dataset"),
            Parameter("unet_base_filters", tr.BASE, "P", "emulator.train"),
            Parameter("dropout", tr.DROPOUT, "P", "emulator.train"),
            Parameter("crop_cells", tr.CROP, "P", "emulator.train"),
            Parameter("batch", tr.BATCH, "P", "emulator.train"),
            Parameter("steps", cfg0.get("steps"), "P", "emulator.train"),
            Parameter("learning_rate", tr.LR, "P", "emulator.train"),
            Parameter("seed", tr.SEED, "P", "emulator.train; member k uses seed + k"),
            Parameter("members", len(configs), "P", "FE3; overrun rule: one model with dropout"),
            Parameter("dropout_samples", info.get("dropout_samples", 0), "P", "FE3"),
            Parameter(
                "constant_loss_rate_mm_h", 30.0, "S", "F3 freeze, CH-16 (not a channel: constant)"
            ),
            Parameter("csi_pass", CSI_PASS, "P", "plan F9 (proposed)"),
        ],
        numbers=numbers,
        tables={"per_storm_csi_0.1_test": scores["test"]["per_storm_0.1"]},
        checks=checks,
        figures=figures,
        software=software("torch") | {"torch_used": cfg0.get("torch", "not recorded")},
        notes=[
            FE5,
            "FE1 inputs not used: peak 15-minute intensity (AORC and RainyDay are hourly); "
            "imperviousness (no land-cover source in the lab; the solver's loss is uniform); the "
            "constant loss rate (the same 30 mm/h in every run). Added: the rain fields (total and "
            "peak hour per cell) and the flag of standing water.",
            "The emulated years carry the emulator's error; the bootstrap interval of the "
            "extended set "
            "holds the sampling error of the years only.",
            "Test storms were never read in training or model selection (validation storms only).",
            "The analogue input: the network corrects the nearest solver run (the training storm "
            "nearest in total and peak-hour rain); it is withheld in the held-out block.",
            f"Rule proposed for the next version (not applied here): beat the analogue reference "
            f"by a stated margin, e.g. CSI at 0.1 m on held-out storms >= analogue + "
            f"{NEXT_MARGIN} (here {analogue['test']['csi_0.1']} + {NEXT_MARGIN}).",
            "Main result: the 1,000-year extended set (150 solver runs + 850 emulated years). The "
            "6,000-year set is a labelled sensitivity, also on the fixed building set (the "
            "buildings valid in the solver-only set).",
            "Correction of 2026-11-29 (CH-39, found by the F8 build): the 5,000 further years had "
            "the analogue's rain gap read from their own scalars instead of the training storm's; "
            "fixed and predicted again. The 1,000 catalogue years were not affected (tested).",
            "model_sets: every model set predicted (the main one first); 'band' is the lowest and "
            "highest value over the members of an ensemble run alone, one pass each.",
        ],
    )
    path = record.write(args.records)
    print(
        json.dumps(
            {"record": str(path), "passed": record.passed, "csi_test": csi_test, "figures": figures}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
