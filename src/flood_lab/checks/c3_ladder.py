"""C3 and C4: the ladder's transfer functions, and the bathtub beside them.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.c3_ladder

Reads every ladder run that has finished (``data/cache/flood/coastal/runs/ladder_<cm>/zsmax.tif``)
and the connected bathtub at all nine ladder levels, and writes

* ``site/flood/data/coastal/transfer_functions.csv`` (both sources, every site and rung);
* ``docs/flood/figures/c3/transfer_<site>.png`` and ``transfer_all.png``;
* the records ``c3.json`` (the solver's ladder) and ``c4.json`` (solver against bathtub).

It can be run while the ladder is still running: the records then say which rungs are missing and
C3 is not judged until at least the five rungs of the plan's cut line are in.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import numpy as np

from flood_lab import paths
from flood_lab.coastal import bathtub, run_levels, sites
from flood_lab.coastal import boundary as b
from flood_lab.records import Check, Input, Parameter, Record, verdict_caption
from lab_common.io import write_text_atomic

FIGURES = paths.FIGURES / "c3"
OUT = paths.SITE / sites.TRANSFER_CSV
NAMED = {
    "S-339711332": "Farragut",
    "S-383102724": "Hudson Avenue",
    "S-383110539": "Plymouth",
    "S-250386730": "Water Street",
}
#: plan C3: at the first wet rung, depth is within this of peak less ground, m
FIRST_WET_TOL_M = 0.3
#: plan C4: the solver may exceed the bathtub by this, m; above ``FLAG_M`` the site is flagged
BATHTUB_TOL_M = 0.10
BATHTUB_FLAG_M = 0.20
#: plan C3: the 3.5 m rung against the Sandy replay (peak 3.438 m), level at a site within, m
REPLAY_TOL_M = 0.10
DISCLAIMER = (
    "Independent screening study using public data. Not endorsed by, or based on non-public "
    "information from, Con Edison, which is named only as the owner of the assets and as a source "
    "of public regulatory filings."
)


def solver_rows(cache: Path, grounds: dict) -> tuple[list[dict], list[float], dict]:
    from flood_lab.hazard import at_assets as aa

    rows, done, runs = [], [], {}
    for peak in b.LADDER_M:
        run = cache / run_levels.RUNS / run_levels.label_of(peak)
        if not (run / "zsmax.tif").exists():
            continue
        depth, _, ground = aa.masked_depth(run, cache)
        at = sites.levels_at_sites(depth, ground, paths.SITE)
        done.append(peak)
        runs[peak] = json.loads((run / "run_run.json").read_text())["wall_time_s"]
        rows += _rows("sfincs", peak, at, grounds)
    return rows, done, runs


def bathtub_rows(cache: Path, grounds: dict, peaks=b.LADDER_M) -> list[dict]:
    from flood_lab.domain import GRID, TERRAIN_MARGIN_M
    from flood_lab.hazard import at_assets as aa
    from flood_lab.hazard.calibration import START_LEVEL_M

    dem, _ = aa._read(cache / "f3" / "model" / "dem_model_1m.tif")
    bld, _ = aa._read(cache / "f3" / "model" / "buildings_1m.tif")
    zb, _ = aa._read(cache / "f3" / "model" / "zb_5m.tif")
    off, k = int(round(TERRAIN_MARGIN_M)), int(round(GRID.cell))
    bld = bld[off : off + GRID.height * k, off : off + GRID.width * k].astype(bool)
    ground = aa.pixel_ground(dem, zb)
    roofed = bld.reshape(GRID.height, k, GRID.width, k).mean(axis=(1, 3)) >= aa.MAX_ROOF_SHARE
    skip = np.repeat(np.repeat(roofed | (zb < START_LEVEL_M), k, axis=0), k, axis=1)
    rows = []
    for peak in peaks:
        depth = bathtub.connected_depth(ground, peak, ground < bathtub.RIVER_BELOW_M)
        depth[skip] = np.nan
        rows += _rows("bathtub", peak, sites.levels_at_sites(depth, ground, paths.SITE), grounds)
    return rows


def _rows(source: str, peak: float, at: dict, grounds: dict) -> list[dict]:
    out = []
    for loc, v in at.items():
        g = grounds[loc]["ground_m"]
        level = v["level_m"]
        out.append(
            {
                "source": source,
                "LocNumber": loc,
                "name": grounds[loc]["name"],
                "ground_m": g,
                "peak_m": peak,
                "level_at_site_m": "" if level is None else round(level, 3),
                "depth_m": 0.0 if level is None else round(max(0.0, level - g), 3),
                "lead_depth_25m2_m": v["lead_depth_25m2_m"],
                "max_depth_m": v["max_depth_m"],
                "wet_m2": v["wet_m2"],
            }
        )
    return out


def write_csv(rows: list[dict]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=sites.TRANSFER_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda r: (r["source"], r["LocNumber"], r["peak_m"])))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(OUT, buffer.getvalue())


def figure(rows: list[dict], verdict: list[str], done: list[float]) -> list[str]:
    """``verdict``: the C3 and C4 verdict lines with their conditions."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIGURES.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.2), sharex=True)
    for ax, (loc, name) in zip(axes.ravel(), NAMED.items(), strict=True):
        ground = next(r["ground_m"] for r in rows if r["LocNumber"] == loc)
        for source, style, label in (
            ("bathtub", {"color": "#8a8a8a", "ls": "--", "marker": "s", "ms": 4}, "bathtub (C4)"),
            ("sfincs", {"color": "#1f5fbf", "ls": "-", "marker": "o", "ms": 5}, "SFINCS ladder"),
        ):
            sel = sorted(
                (r for r in rows if r["LocNumber"] == loc and r["source"] == source),
                key=lambda r: r["peak_m"],
            )
            if sel:
                ax.plot(
                    [r["peak_m"] for r in sel], [r["depth_m"] for r in sel], label=label, **style
                )
        xs = np.linspace(b.LADDER_M[0], b.LADDER_M[-1], 50)
        ax.plot(
            xs,
            np.maximum(0, xs - ground),
            color="#c0392b",
            lw=0.8,
            ls=":",
            label="peak less ground level",
        )
        ax.axvline(ground, color="#555", lw=0.6)
        ax.text(
            min(ground, 5.45),
            ax.get_ylim()[1] * 0.02,
            f" ground {ground:.2f} m",
            fontsize=8,
            color="#555",
            ha="right" if ground > 4.5 else "left",
        )
        ax.set_title(f"{name} ({loc})", fontsize=10)
        ax.set_ylim(bottom=-0.05, top=max(3.0, ax.get_ylim()[1]))
        ax.grid(alpha=0.3)
    for ax in axes[-1]:
        ax.set_xlabel("Peak still-water level at the river boundary, m NAVD88")
    for ax in axes[:, 0]:
        ax.set_ylabel("Depth above the site's ground level, m")
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle(
        "Transfer functions: peak still-water level to depth at each substation", fontsize=12
    )
    missing = [p for p in b.LADDER_M if p not in done]
    fig.text(
        0.01,
        0.005,
        "Sources: SFINCS 2.5.0 on the F3 model (USGS 3DEP 1 m lidar, 5 m cells), boundary: NOAA "
        "8518750 Sandy series rescaled to each peak; bathtub: the same terrain, connected to the "
        "river.\n"
        f"Ladder rungs run: {', '.join(f'{p:g}' for p in done) or 'none yet'} m"
        + (f"; not yet run: {', '.join(f'{p:g}' for p in missing)} m" if missing else "")
        + ". Ground level of a site: 5th percentile of its open ground [P].\n"
        + "\n".join(verdict)
        + "\nScreening grade; still water; waves excluded. "
        + DISCLAIMER,
        fontsize=6.5,
        va="bottom",
    )
    fig.tight_layout(rect=(0, 0.04 + 0.012 * (len(verdict) + 3), 1, 0.97))
    path = FIGURES / "transfer_all.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return [str(path.relative_to(paths.ROOT))]


def word(v: bool | None) -> str:
    return "not judged" if v is None else ("pass" if v else "fail")


def main() -> int:
    cache = paths.CACHE
    grounds = sites.read_sites(cache, paths.SITE)
    solver, done, walls = solver_rows(cache, grounds)
    tub = bathtub_rows(cache, grounds)
    rows = solver + tub
    write_csv(rows)
    enough = set(b.LADDER_CUT_M) <= set(done)
    by = {(r["source"], r["LocNumber"], r["peak_m"]): r for r in rows}

    # --- C3 ---
    checks3: list[Check] = []
    rising, first_wet, low_wet = [], [], []
    falls: dict[str, float] = {}
    gaps_first: dict[str, float] = {}
    for loc, name in NAMED.items():
        d = [by[("sfincs", loc, p)]["depth_m"] for p in done]
        if any(y < x - 1e-9 for x, y in zip(d, d[1:], strict=False)):
            rising.append(name)
        falls[name] = max([0.0, *(x - y for x, y in zip(d, d[1:], strict=False))])
        wet = [p for p in done if by[("sfincs", loc, p)]["depth_m"] > 0]
        if wet:
            r = by[("sfincs", loc, wet[0])]
            gap = r["depth_m"] - (wet[0] - r["ground_m"])
            gaps_first[f"{name} at {wet[0]:g} m"] = round(gap, 3)
            if abs(gap) > FIRST_WET_TOL_M:
                first_wet.append(f"{name}: {gap:+.2f} m at {wet[0]:g} m")
            if wet[0] <= b.LADDER_M[0]:
                low_wet.append(name)
    judged = True if enough else None
    checks3 += [
        Check(
            "ladder rungs run",
            "at least the five rungs of the plan's cut line (2.0, 3.0, 3.5, "
            "4.0, 5.0 m) have run; the plan's nine are the aim",
            judged and True,
            [float(p) for p in done],
            "includes " + ", ".join(f"{p:g}" for p in b.LADDER_CUT_M),
            unit="m NAVD88",
            figures=("transfer_all.png",),
            note=f"wall time per rung, s: { {f'{p:g}': walls[p] for p in done} }",
        ),
        Check(
            "depth does not fall as the peak rises",
            "at every site, over the rungs run (FR-5)",
            None if not enough else not rising,
            falls,
            0,
            unit="m",
            figures=("transfer_all.png",),
            note="a fall below 1e-9 m counts as none (rounding)",
        ),
        Check(
            "first wet rung",
            "at the first rung with depth above 0, depth is within 0.3 m of "
            "peak less the site's ground level (plan C3)",
            None if not enough else not first_wet,
            gaps_first or {"sites wet on any rung": 0},
            f"absolute value at most {FIRST_WET_TOL_M}",
            unit="m",
            figures=("transfer_all.png",),
            note="; ".join(first_wet) if first_wet else "",
        ),
        Check(
            "no site wet at the lowest rung",
            "plan's stop: a substation wet below 1.5 m, by the "
            "requirement's depth (level at the site less the site's ground level)",
            None if b.LADDER_M[0] not in done else not low_wet,
            len(low_wet),
            0,
            unit=f"sites wet at the {b.LADDER_M[0]:g} m rung",
            figures=("transfer_all.png",),
            note=", ".join(low_wet),
        ),
    ]
    replay = cache / run_levels.RUNS / "sandy_replay"
    if (replay / "zsmax.tif").exists() and 3.5 in done:
        from flood_lab.hazard import at_assets as aa

        depth, _, ground = aa.masked_depth(replay, cache)
        at = sites.levels_at_sites(depth, ground, paths.SITE)
        gaps = {}
        for loc, name in NAMED.items():
            lv, rung = at[loc]["level_m"], by[("sfincs", loc, 3.5)]["level_at_site_m"]
            if lv is not None and rung != "":
                gaps[name] = round(float(rung) - lv - (3.5 - 3.438), 3)
        checks3.append(
            Check(
                "3.5 m rung against the Sandy replay",
                "water level at each wet site on the "
                "3.5 m rung, less the replay's (peak 3.438 m), equals the difference of the two "
                "peaks (0.062 m) within 0.10 m (plan C3)",
                all(abs(g) <= REPLAY_TOL_M for g in gaps.values()),
                gaps,
                f"absolute value at most {REPLAY_TOL_M}",
                unit="m",
            )
        )
    else:
        checks3.append(
            Check(
                "3.5 m rung against the Sandy replay",
                "plan C3",
                None,
                None,
                f"absolute value at most {REPLAY_TOL_M}",
                unit="m",
                note="replay or 3.5 m rung not finished",
            )
        )
    dry_top = [
        n
        for loc, n in NAMED.items()
        if b.LADDER_M[-1] in done and by[("sfincs", loc, b.LADDER_M[-1])]["depth_m"] == 0
    ]
    notes3 = [
        "Sites dry at the top rung (5.5 m), one of the plan's stops: "
        + (
            ", ".join(dry_top)
            if dry_top
            else ("none" if b.LADDER_M[-1] in done else "the 5.5 m rung has not run yet")
        )
        + ". They stay in every table as dry; no depth is made up for them.",
        "Depth is the water level at the site less the site's ground level (5th percentile of its "
        "open ground [P]); the rain study's lead depth (25 m2 rule) and the deepest pixel are in "
        "the table beside it. By the 25 m2 rule Farragut reads wet at 1.5 m, on the bank inside "
        "its outline (coastal_questions.md, Q3).",
        "Each run is 10 simulated hours (low water before the peak to 2 h after), no rain, no "
        "drainage; the river bed is the lidar's water surface, CUDEM not merged [P].",
        DISCLAIMER,
    ]

    # --- C4 ---
    over, flagged = {}, []
    for loc, name in NAMED.items():
        gaps = [
            by[("sfincs", loc, p)]["depth_m"] - by[("bathtub", loc, p)]["depth_m"] for p in done
        ]
        if gaps:
            over[name] = round(max(gaps), 3)
            if max(gaps) > BATHTUB_FLAG_M:
                flagged.append(name)
    checks4 = [
        Check(
            "solver not above the bathtub",
            "at each site and rung, SFINCS depth is at most the bathtub's depth + 0.10 m (plan C4)",
            None if not done else all(v <= BATHTUB_TOL_M for v in over.values()),
            over or None,
            f"at most {BATHTUB_TOL_M}",
            unit="m",
            figures=("transfer_all.png",),
            note=("flagged above 0.2 m: " + ", ".join(flagged))
            if flagged
            else ("" if done else "no rung run yet"),
        ),
    ]
    v3 = Record(id="c3", stage="C3", title="", checks=checks3).passed
    v4 = Record(id="c4", stage="C4", title="", checks=checks4).passed
    figs = figure(
        rows,
        verdict_caption(checks3, width=190, label="Verdict C3")
        + verdict_caption(checks4, width=190, label="Verdict C4"),
        done,
    )
    table = {
        "columns": list(sites.TRANSFER_COLUMNS),
        "rows": [[r[c] for c in sites.TRANSFER_COLUMNS] for r in rows if r["LocNumber"] in NAMED],
    }
    params = [
        Parameter("ladder peaks, m NAVD88", list(b.LADDER_M), "I", "plan C3"),
        Parameter("ground percentile", sites.GROUND_PERCENTILE, "P"),
        Parameter("window before/after the peak, h", [b.BEFORE_H, b.AFTER_H], "P"),
        Parameter("ramp, h", b.RAMP_H, "P"),
        Parameter(
            "site ground levels, m NAVD88",
            {NAMED[k]: v["ground_m"] for k, v in grounds.items() if k in NAMED},
            "I",
            "USGS 3DEP 1 m lidar, model terrain of F3",
        ),
    ]
    inputs = [Input.of(OUT, root=paths.ROOT)]
    Record(
        id="c3",
        stage="C3",
        title="Ladder runs: peak still-water level to depth at each substation",
        inputs=inputs,
        parameters=params,
        numbers={
            "rungs_run": done,
            "wall_time_s": {f"{p:g}": walls[p] for p in done},
            "sites": {NAMED[k]: v for k, v in grounds.items() if k in NAMED},
        },
        tables={"transfer_functions": table},
        checks=checks3,
        figures=figs,
        notes=notes3,
    ).write(paths.RECORDS)
    Record(
        id="c4",
        stage="C4",
        title="Bathtub cross-check of the ladder",
        inputs=inputs,
        parameters=params,
        numbers={"largest_solver_minus_bathtub_m": over},
        tables={"transfer_functions": table},
        checks=checks4,
        figures=figs,
        notes=[
            "The bathtub floods every pixel below the level that is joined to the river; "
            "nothing flows and there is no time. It is an upper bound behind narrow "
            "openings and knows no wall the lidar does not show.",
            "The solver's still water stands up to 0.03 m above the boundary peak at the top "
            "rung (5.517 m at Farragut on the 5.5 m rung), so it is not always below the "
            "bathtub; the plan's tolerance is 0.10 m.",
            "Downstream stages use the solver's ladder when its five cut-line rungs have run, "
            "the bathtub otherwise; each output names which.",
            DISCLAIMER,
        ],
    ).write(paths.RECORDS)
    print(json.dumps({"rungs": done, "c3": word(v3), "c4": word(v4), "over": over}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
