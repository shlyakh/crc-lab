"""C2 and C3: make, run and read the storm-tide runs (the Sandy replay and the ladder).

    uv run --extra flood python -m flood_lab.coastal.run_levels replay
    uv run --extra flood python -m flood_lab.coastal.run_levels ladder [--cut] [--levels 3.5 4.0]

Run folders are ``data/cache/flood/coastal/runs/<label>/``; a folder that already holds
``zsmax.tif`` is read, not run again, and one that holds a failed run is refused, never overwritten.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from flood_lab import paths
from flood_lab.coastal import boundary as b

GAUGE = Path("coastal") / "noaa" / "wl6_8518750_20121027_20121031.json"
RUNS = Path("coastal") / "runs"
BASE = Path("f3") / "model" / "base"
#: seconds one run may take before it is stopped [P]
TIMEOUT_S = 3 * 3600


def label_of(target_m: float | None) -> str:
    return "sandy_replay" if target_m is None else f"ladder_{round(target_m * 100):03d}"


def one(target_m: float | None, cache: Path = paths.CACHE) -> dict:
    """One run to its ``zsmax.tif``: the replay (``target_m`` None) or a ladder rung."""
    from flood_lab.hazard import run_sfincs, sfincs_model

    label = label_of(target_m)
    out = cache / RUNS / label
    if not (out / "zsmax.tif").exists():
        if out.exists():
            raise FileExistsError(f"{out} exists without a result; look at it, then remove it")
        times, levels = b.read_gauge(cache / GAUGE)
        seconds, win, t0 = b.window(times, levels)
        if target_m is not None:
            win = b.scale_to_peak(win, target_m)
        b.make_run(cache / BASE, out, seconds, b.with_ramp(seconds, win), t0, label, target_m)
        record = run_sfincs.run(out, "run", timeout=TIMEOUT_S)
        if record["exit_code"] != 0 or record["timed_out"]:
            raise RuntimeError(f"{label}: solver exit {record['exit_code']}, see {out}")
        sfincs_model.analyse(out)
    run = json.loads((out / "run_run.json").read_text())
    spec = json.loads((out / "spec.json").read_text())
    return {
        "label": label,
        "folder": str(out),
        "wall_time_s": run["wall_time_s"],
        "peak_memory_bytes": run.get("peak_memory_bytes"),
        **spec["coastal"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("replay", "ladder"))
    ap.add_argument("--cut", action="store_true", help="the five rungs of the plan's cut line")
    ap.add_argument("--levels", type=float, nargs="+", help="these rungs only, in this order")
    ap.add_argument("--jobs", type=int, default=1, help="runs at the same time")
    args = ap.parse_args(argv)
    targets: list[float | None] = (
        [None] if args.what == "replay" else list(b.LADDER_CUT_M if args.cut else b.LADDER_M)
    )
    if args.what == "ladder" and args.levels:
        allowed = b.LADDER_M + b.LADDER_EXTRA_M
        if not set(args.levels) <= set(allowed):
            ap.error(f"--levels must be rungs of the ladder {allowed}")
        targets = list(args.levels)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for result in pool.map(one, targets):
            print(json.dumps(result), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
