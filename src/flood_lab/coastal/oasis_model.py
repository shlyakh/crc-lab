"""C12: the coastal building loss of C10 written as an Oasis LMF model (plan C12).

The rain study's Oasis route (``tests/event_loss/test_oasis_crosscheck.py``, ``just
event-loss-crosscheck``) takes synthetic years with equal weights and Oasis's own exceedance
writers. Here the same years are the events: event ``i`` is C10's synthetic year ``i``, alone in
period ``i`` of ``n`` periods. Per event and building the intensity is the depth at the walls (C9's
transfer function at the year's level, the dry threshold applied); the vulnerability of a building
is its C10 curve (with its first-floor and basement rules) read at the middle of each depth bin;
the damage bins split 0 to 1 into equal widths with a first bin for no damage.

Oasis works in bins, C10 does not: a depth is replaced by the middle of its bin and a damage ratio
by the middle of its damage bin. ``binned_loss`` is the same arithmetic in numpy, so the gap
between Oasis and C10 can be split into what the bins do (``binned_loss`` against C10) and what
Oasis does beyond them (Oasis against ``binned_loss``).

No Oasis import here: the tables are plain frames, written as CSV and converted by Oasis's own
``csvtobin`` in the check (``flood_lab.checks.c12_oasis_crosscheck``).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

RatioFn = Callable[[np.ndarray], np.ndarray]


def intensity_bin(depth, width: float) -> np.ndarray:
    """Intensity bin of each depth: 0 for a dry depth (0), else ``floor(depth / width) + 1``."""
    d = np.asarray(depth, float)
    k = np.floor(d / width).astype(np.int64) + 1
    return np.where(d > 0, k, 0)


def bin_depth(k, width: float) -> np.ndarray:
    """The depth that stands for intensity bin ``k``: its middle."""
    return (np.asarray(k, float) - 0.5) * width


def n_damage_bins(width: float) -> int:
    n = int(round(1.0 / width))
    if not np.isclose(n * width, 1.0, rtol=0, atol=1e-12):
        raise ValueError(f"damage bin width {width} does not divide 1")
    return n


def damage_bins(width: float) -> pd.DataFrame:
    """Oasis's ``damage_bin_dict``: bin 1 is no damage, then ``1 / width`` bins of equal width
    from 0 to 1, each standing for its middle (``interpolation``)."""
    n = n_damage_bins(width)
    lo = np.r_[0.0, np.arange(n) * width]
    hi = np.r_[0.0, (np.arange(n) + 1) * width]
    hi[-1] = 1.0
    return pd.DataFrame(
        {
            "bin_index": np.arange(1, n + 2),
            "bin_from": lo,
            "bin_to": hi,
            "interpolation": (lo + hi) / 2,
            "damage_type": 0,
        }
    )


def damage_bin(ratio, width: float) -> np.ndarray:
    """Damage bin of each ratio: 1 for 0, else the bin whose (from, to] holds it."""
    n = n_damage_bins(width)
    r = np.asarray(ratio, float)
    k = np.clip(np.ceil(r / width).astype(np.int64), 1, n) + 1
    return np.where(r > 0, k, 1)


def damage_middle(ratio, width: float) -> np.ndarray:
    """The ratio Oasis's mean takes for ``ratio``: the middle of its damage bin."""
    table = damage_bins(width)["interpolation"].to_numpy()
    return table[damage_bin(ratio, width) - 1]


def footprint(depth: np.ndarray, width: float) -> pd.DataFrame:
    """One row per (event, building) with water at the walls, sorted by event then areaperil.
    ``depth`` is buildings x events; building j is areaperil j + 1, event i is event i + 1."""
    k = intensity_bin(depth, width)
    b, e = np.nonzero(k.T > 0)  # event-major order: rows of k.T are events
    return pd.DataFrame(
        {
            "event_id": b + 1,
            "areaperil_id": e + 1,
            "intensity_bin_id": k.T[b, e],
            "probability": 1.0,
        }
    )


def bin_ratios(ratio: RatioFn, n_buildings: int, bins: int, depth_bin_m: float, dry_m: float):
    """Ratio of each building at the middle of intensity bins 1..``bins`` (buildings x bins),
    0 where the middle lies below the dry threshold."""
    mid = bin_depth(np.arange(1, bins + 1), depth_bin_m)
    r = np.asarray(ratio(np.tile(mid, (n_buildings, 1))), float)
    return np.where(mid[None, :] < dry_m, 0.0, r)


def vulnerability(
    ratio: RatioFn, *, bins: int, depth_bin_m: float, damage_bin: float, dry_m: float, n: int
) -> pd.DataFrame:
    """One vulnerability per building (id j + 1): for each intensity bin, probability 1 on the
    damage bin of the curve's ratio at the bin's middle."""
    r = bin_ratios(ratio, n, bins, depth_bin_m, dry_m)
    if np.isnan(r).any():
        raise ValueError("a building's rule fails at a bin middle")
    return pd.DataFrame(
        {
            "vulnerability_id": np.repeat(np.arange(1, n + 1), bins),
            "intensity_bin_id": np.tile(np.arange(1, bins + 1), n),
            "damage_bin_id": _damage_bin(r.ravel(), damage_bin),
            "probability": 1.0,
        }
    )


_damage_bin = damage_bin


def binned_loss(
    depth: np.ndarray, value, ratio: RatioFn, *, depth_bin_m: float, damage_bin: float, dry_m
) -> np.ndarray:
    """What the Oasis model's mean loss is, in numpy (buildings x events): depth to its bin's
    middle, ratio there (0 below the dry threshold), ratio to its damage bin's middle, x value."""
    d = np.asarray(depth, float)
    k = intensity_bin(d, depth_bin_m)
    mid = np.where(k > 0, bin_depth(k, depth_bin_m), 0.0)
    r = np.asarray(ratio(mid), float)
    r = np.where((k == 0) | (mid < dry_m), 0.0, r)
    if damage_bin:
        r = np.where(k > 0, damage_middle(r, damage_bin), 0.0)
    return r * np.asarray(value, float)[:, None]


def depth_binned_loss(depth, value, ratio: RatioFn, *, depth_bin_m: float, dry_m: float):
    """Depth bins only: the ratio at the bin middle, not binned into damage bins."""
    return binned_loss(depth, value, ratio, depth_bin_m=depth_bin_m, damage_bin=0, dry_m=dry_m)


def tables(
    depth: np.ndarray, value, ratio: RatioFn, *, depth_bin_m: float, damage_bin: float, dry_m
) -> dict:
    """Every Oasis input of one run (frames in Oasis's CSV headers) and the bin counts."""
    d = np.asarray(depth, float)
    v = np.asarray(value, float)
    n, years = d.shape
    fp = footprint(d, depth_bin_m)
    top = int(fp["intensity_bin_id"].max()) if len(fp) else 1
    ids = np.arange(1, n + 1)
    return {
        "footprint": fp,
        "vulnerability": vulnerability(
            ratio, bins=top, depth_bin_m=depth_bin_m, damage_bin=damage_bin, dry_m=dry_m, n=n
        ),
        "damage_bin_dict": damage_bins(damage_bin),
        "items": pd.DataFrame(
            {
                "item_id": ids,
                "coverage_id": ids,
                "areaperil_id": ids,
                "vulnerability_id": ids,
                "group_id": ids,
            }
        ),
        "coverages": pd.DataFrame({"coverage_id": ids, "tiv": v}),
        "events": pd.DataFrame({"event_id": np.arange(1, years + 1)}),
        "occurrence": pd.DataFrame(
            {
                "event_id": np.arange(1, years + 1),
                "period_no": np.arange(1, years + 1),
                "occ_year": np.arange(1, years + 1),
                "occ_month": 1,
                "occ_day": 1,
            }
        ),
        "gul_summary_xref": pd.DataFrame({"item_id": ids, "summary_id": 1, "summaryset_id": 1}),
        "gul_summary_map": pd.DataFrame({"loc_id": ids, "item_id": ids, "building_id": 1}),
        "max_intensity_bin": top,
        "max_damage_bin": n_damage_bins(damage_bin) + 1,
        "periods": years,
    }


def ranked_one_in(values, years: float) -> float:
    """The k-th largest of n equally weighted years, k = n / T: Oasis's loss at return period
    n / k (its rank's own) and the tools' 1-in-T (``risk.metrics.tools_level``)."""
    v = np.sort(np.asarray(values, float))[::-1]
    k = int(np.ceil(v.size / years * (1 - 1e-9)))
    return float(v[k - 1]) if 1 <= k <= v.size else 0.0


# --- running Oasis -------------------------------------------------------------------------------

#: Oasis's input files: frame name -> (csvtobin type, folder, file stem)
FILES = {
    "footprint": ("footprint", "static", "footprint"),
    "vulnerability": ("vulnerability", "static", "vulnerability"),
    "damage_bin_dict": ("damagebin", "static", "damage_bin_dict"),
    "items": ("items", "input", "items"),
    "coverages": ("coverages", "input", "coverages"),
    "events": ("eve", "input", "events"),
    "occurrence": ("occurrence", "input", "occurrence"),
    "gul_summary_xref": ("gul_summary_xref", "input", "gul_summary_xref"),
}
SUMMARY = "gul_S1_summary"


def program(name: str) -> str:
    """An Oasis command from the environment that runs this Python (``uv run --with``)."""
    import shutil
    import sys
    from pathlib import Path

    beside = Path(sys.executable).parent / name
    if beside.exists():
        return str(beside)
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"Oasis command {name!r} not found beside {sys.executable}")
    return found


def run(t: dict, folder) -> dict:
    """Write the tables into ``folder``, convert them with Oasis's ``csvtobin`` and run ground-up
    loss: ``evepy | gulmc -S0 | summarypy``, then ``aalpy`` (average annual loss) and ``lecpy``
    (exceedance table, mean damage). Returns the commands, Oasis's AAL and EPT and the seconds
    taken. Raises ``RuntimeError`` with the command and its error text."""
    import shutil
    import subprocess
    import time
    from pathlib import Path

    root = Path(folder)
    if root.exists():
        shutil.rmtree(root)
    for sub in ("static", "input", f"work/{SUMMARY}", "output"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    commands: list[str] = []

    def call(args: list[str], shell: bool = False) -> None:
        text = args[0] if shell else " ".join(args)
        commands.append(text)
        done = subprocess.run(
            text if shell else args, cwd=root, shell=shell, capture_output=True, text=True
        )
        if done.returncode != 0:
            raise RuntimeError(f"{text}\n{done.stderr[-2000:]}")

    start = time.perf_counter()
    for name, (kind, sub, stem) in FILES.items():
        csv = root / sub / f"{stem}.csv"
        t[name].to_csv(csv, index=False, lineterminator="\n", float_format="%.10g")
        args = [program("csvtobin"), kind, "-i", str(csv), "-o", str(csv.with_suffix(".bin"))]
        if kind == "footprint":
            args += ["-x", str(root / sub / "footprint.idx"), "-m", str(t["max_intensity_bin"])]
        if kind == "vulnerability":
            args += ["-d", str(t["max_damage_bin"])]
        if kind == "occurrence":
            args += ["-P", str(t["periods"])]
        call(args)
    # summarypy reads the cross-reference under the ktools name, and a summary map
    t["gul_summary_xref"].to_csv(root / "input" / "gulsummaryxref.csv", index=False)
    t["gul_summary_map"].to_csv(root / "input" / "gul_summary_map.csv", index=False)
    (root / "input" / "correlations.bin").write_bytes(b"")  # no correlation between items
    prepared = time.perf_counter()
    call(
        [
            f"{program('evepy')} 1 1 -n | {program('gulmc')} -S0 -a0 -L0 | "
            f"{program('summarypy')} -m -t gul -1 work/{SUMMARY}/P1.bin"
        ],
        shell=True,
    )
    call([program("aalpy"), "-K", SUMMARY, "-a", "output/aal.csv"])
    call([program("lecpy"), "-K", SUMMARY, "-O", "output/ept.csv", "-F", "-f"])
    finished = time.perf_counter()
    aal = pd.read_csv(root / "output" / "aal.csv")
    ept = pd.read_csv(root / "output" / "ept.csv")
    return {
        "commands": [c.replace(str(Path(program("csvtobin")).parent) + "/", "") for c in commands],
        "aal": float(aal.loc[aal["SampleType"] == 1, "MeanLoss"].iloc[0]),
        "ept": ept,
        "seconds_prepare": prepared - start,
        "seconds_loss": finished - prepared,
    }


#: lecpy's EPType codes (oasislmf.pytools.lec.data): 1 OEP, 3 AEP; EPCalc 1 is the mean damage
EP_OEP, EP_AEP, EP_MEAN = 1, 3, 1


def oasis_one_in(ept: pd.DataFrame, years: float, ep_type: int = EP_AEP) -> float:
    """Oasis's loss at return period ``years`` (mean damage), 0 if it lists no such period:
    with every period listed, the rank whose return period is ``years``."""
    rows = ept[(ept["EPCalc"] == EP_MEAN) & (ept["EPType"] == ep_type)]
    at = rows[np.isclose(rows["ReturnPeriod"], years, rtol=1e-6)]
    return float(at["Loss"].iloc[0]) if len(at) else 0.0


def oasis_curve(ept: pd.DataFrame, ep_type: int = EP_AEP) -> tuple[np.ndarray, np.ndarray]:
    rows = ept[(ept["EPCalc"] == EP_MEAN) & (ept["EPType"] == ep_type)]
    return rows["ReturnPeriod"].to_numpy(float), rows["Loss"].to_numpy(float)
