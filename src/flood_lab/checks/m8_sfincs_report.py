"""M8 steps 1 to 3: the record ``m8a``, its figures and the report MZ8a, from the runs already made.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.m8_sfincs_build record

Reads what ``m8_sfincs_build`` left in ``$FLOOD_CACHE/mozambique/m8/`` (the tilted-plane result,
the built model's summary and build log, the run log and the timing run's analysis) and the
choice of grid in ``CHOSEN``; runs the offline tests; writes ``site/flood/tests/records/m8a.json``,
``docs/flood/figures/m8/*.png`` and ``docs/flood/reports/MZ8a-sfincs-build-and-timing.md``.
Starts no solver run.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from flood_lab import paths
from flood_lab.checks import m8_sfincs_build as m8
from flood_lab.mozambique import sfincs_setup as ss
from flood_lab.records import Check, Input, Parameter, Record, sha256_file

TESTS = paths.ROOT / "tests" / "flood" / "test_m8_sfincs.py"
#: the grid fixed by the timing runs, and the run whose outputs are kept
CHOSEN = {"cell_m": 200.0, "label": "t200b"}
PLANE_TOLERANCE = m8.PLANE["tolerance"]


def run_tests() -> dict[str, Any]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    done = subprocess.run(  # noqa: S603  a fixed command
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(TESTS)],
        capture_output=True,
        text=True,
        cwd=paths.ROOT,
        env=env,
        check=False,
    )
    tail = [line for line in done.stdout.splitlines() if " passed" in line or " failed" in line]
    summary = tail[-1] if tail else done.stdout[-200:]
    counts = {w: int(n) for n, w in re.findall(r"(\d+) (passed|failed|error)", summary)}
    return {
        "summary": summary,
        "passed": counts.get("passed", 0),
        "failed": counts.get("failed", 0) + counts.get("error", 0),
    }


def parameters() -> list[Parameter]:
    P = Parameter
    chk = "docs/research/mozambique-channel-geometry-checked.md"
    return [
        P(
            "solver",
            "SFINCS v2.5.0 (deltares/sfincs-cpu:sfincs-v2.5.0-Hautacam, linux/amd64 under "
            "emulation)",
            "S",
            "src/flood_lab/facts/sfincs-release.toml",
        ),
        P(
            "builder",
            "HydroMT-SFINCS 2.0.0, sub-grid mode",
            "S",
            "src/flood_lab/facts/sfincs-release.toml",
        ),
        P(
            "crs",
            f"EPSG:{m8.EPSG}",
            "I",
            "UTM 36S, the grid of the M6 extents (mozambique.extents)",
        ),
        P(
            "cell_m",
            CHOSEN["cell_m"],
            "I",
            "fixed by the timing runs of this stage (FR-15): 100 m and 150 m were stopped at 20 "
            "minutes before the end of the event; requirements section 7 gives 50 to 100 m "
            "with 'coarser if timing fails'",
        ),
        P("subgrid_pixel_m", m8.SUBGRID_PIXEL_M, "P", "about the GLO-30 pixel (28 by 31 m here)"),
        P("subgrid_levels", m8.NR_LEVELS, "P", "HydroMT-SFINCS default"),
        P(
            "terrain",
            "M5 corrected GLO-30 (m5_terrain_corrected.tif), not FABDEM",
            "S",
            "MZ5 report; FABDEM excluded by licence (owner, M5)",
        ),
        P(
            "domain",
            "M5 domain polygon; Xai-Xai not included",
            "S",
            "MZ5 report (owner's decision, M5)",
        ),
        P(
            "channel_width",
            "M5 SWORD max_width per node",
            "I",
            f"MZ5 report; the macro-channel widths of {chk} are a proposal not yet accepted",
        ),
        P("channel_depth_m", m8.CHANNEL_DEPTH_M, "P", f"midpoint of the logged range; {chk}"),
        P(
            "channel_depth_range_m",
            list(m8.CHANNEL_DEPTH_RANGE_M),
            "S",
            f"{chk}, items 9 and 11 (banks 4 to 9 m above the channel bottom)",
        ),
        P("bed_floor_m", m8.BED_FLOOR_M, "S", f"{chk}, hard check (a): burned bed above 0 m"),
        P(
            "bed_rule",
            "M5 bankfull surface less the depth, cut at the floor (never shallower than "
            "4 m), running minimum downstream; Elefantes clipped to the main-stem bed at the "
            "confluence",
            "I",
            "replaces M5's uniform-flow depth (owner's M5 review)",
        ),
        P("manning_channel", m8.MANNING_CHANNEL, "S", f"{chk}, item 8 (Mazzoleni et al. 2020)"),
        P("manning_channel_range", list(m8.MANNING_CHANNEL_RANGE), "S", f"{chk}, items 8, 10, 11"),
        P(
            "manning_land",
            "ESA WorldCover 2021 classes through HydroMT-SFINCS's table "
            "esa_worldcover_mapping.csv (tree 0.12, shrub 0.05, grass 0.034, crop 0.037, built "
            "0.1, bare 0.023, water 0.02, wetland 0.035)",
            "P",
            "builder's default table; no literature source named in the package",
        ),
        P("manning_fallback", m8.MANNING_FALLBACK, "P", "HydroMT-SFINCS default manning_land"),
        P(
            "weirs",
            "M5 structures decided 'line weir'; crest per vertex = highest terrain within "
            f"{m8.CREST_HALF_M} m, vertices every half cell",
            "I",
            "owner's M5 review: a crest per vertex, read along the line",
        ),
        P("weir_par1", m8.WEIR_PAR1, "P", "HydroMT-SFINCS default weir coefficient"),
        P(
            "dikes",
            "none: no dike alignment is traced (M5); the ARA-Sul trace and 3.5 m height of "
            "docs/research/mozambique-dikes-checked.md are proposals for the owner",
            "I",
            "MZ5 report",
        ),
        P(
            "inflow_points",
            "Combomune (Limpopo) and below Massingir (Elefantes), M7's points "
            f"snapped to the first M5 centreline node and moved {m8.SRC_INSET_M:.0f} m down it",
            "I",
            "M7 POINTS via mozambique.domain",
        ),
        P(
            "downstream_boundary",
            "SFINCS outflow boundary (mask 3) on a cut at right angles to "
            f"the river {m8.OUTFLOW_BACK_M:.0f} m above the last centreline node",
            "I",
            "requirements section 7 default is normal depth; SFINCS's outflow boundary is used for "
            "the timing run and is an item for step 4",
        ),
        P(
            "outflow_cut",
            {
                "back_from_last_node_m": m8.OUTFLOW_BACK_M,
                "valley_direction_base_m": m8.DIRECTION_BASE_M,
                "half_length_m": m8.OUTFLOW_HALF_M,
                "polygon_depth_m": m8.OUTFLOW_FAR_M,
                "cross_section_above_cut_m": m8.CROSS_SECTION_BACK_M,
            },
            "P",
            "geometry of the outflow boundary and of the cross-section that measures outflow",
        ),
        P(
            "inflow_inset_m",
            m8.SRC_INSET_M,
            "P",
            "inflow points moved down the centreline so they fall in active cells",
        ),
        P(
            "advection_viscosity_coriolis",
            "1, 1, 1 (HydroMT-SFINCS defaults)",
            "P",
            "builder defaults",
        ),
        P("dtmapout_s", m8.DTMAPOUT_S, "P", "duration resolution of one hour"),
        P(
            "event_days",
            m8.EVENT_DAYS,
            "P",
            "synthetic event length; time per simulated day is "
            "reported so step 4 can scale to the real window",
        ),
        P(
            "wave_form",
            "Q = base + (peak - base) (t/tp exp(1 - t/tp))^k",
            "I",
            "gamma-shaped synthetic wave, labelled synthetic",
        ),
        P("wave_peak_day", m8.PEAK_DAY, "P", "synthetic"),
        P("wave_shape_k", m8.WAVE_SHAPE, "P", "synthetic"),
        P(
            "limpopo_peak_m3s",
            m8.LIMPOPO_PEAK,
            "P",
            "synthetic; inside the 2000 range of reported "
            "values at Chókwè, 9,214 to 19,967 (MZ7 report)",
        ),
        P(
            "elefantes_peak_m3s",
            m8.ELEFANTES_PEAK,
            "P",
            "synthetic; between the checked 2013 daily "
            "outflow 1,270 and the 2000 inflow 15,800 (MZ7 report)",
        ),
        P(
            "limpopo_base_m3s",
            m8.LIMPOPO_BASE,
            "S",
            "MZ5 report, GEOGLOWS v2 mean flow at Combomune",
        ),
        P(
            "elefantes_base_m3s",
            m8.ELEFANTES_BASE,
            "S",
            "MZ5 report, GEOGLOWS v2 mean flow below Massingir",
        ),
        P("duration_thresholds_m", list(ss.DURATION_THRESHOLDS_M), "S", "requirements FR-17"),
        P("balance_limit", ss.BALANCE_LIMIT, "S", "plan M8 test"),
        P("time_limit_s", ss.TIME_LIMIT_S, "S", "requirements FR-15"),
        P("run_cap", ss.RUN_CAP, "S", "requirements section 10"),
        P("plane", m8.PLANE, "P", "solver test geometry; tolerance on depth is a placeholder"),
    ]


def _save(fig: Any, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.stem + ".part.png")
    fig.savefig(part, dpi=110, bbox_inches="tight")
    os.replace(part, path)
    return str(path.relative_to(paths.ROOT))


def figures(analysis: dict, cell_m: float) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import rasterio

    out = []
    df, _ = m8.forcing(m8.EVENT_DAYS)
    days = (df.index - df.index[0]).total_seconds() / 86400.0
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(days, df[1], color="#1f4e79", label="Limpopo at Combomune (synthetic)")
    ax.plot(days, df[2], color="#c0504d", label="Elefantes below Massingir (synthetic)")
    ax.set_xlabel("days from the start of the synthetic event")
    ax.set_ylabel("m³/s")
    ax.set_title("Synthetic flood wave used for timing (not a real flood)", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    out.append(_save(fig, m8.FIGURES / "m8_synthetic_wave.png"))
    plt.close(fig)

    files = analysis["outputs"]["files"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 5))
    for ax, (key, title, cmap, vmax) in zip(
        axes,
        (
            ("depth_max_m", "maximum depth (m)", "Blues", 8.0),
            ("hours_above_0.5m", "hours above 0.5 m", "viridis", None),
            ("velocity_max_ms", "maximum velocity (m/s), per cell", "magma", 3.0),
        ),
        strict=True,
    ):
        with rasterio.open(files[key]) as src:
            step = max(1, src.width // 1200)
            a = src.read(1)[::step, ::step]
            b = src.bounds
        im = ax.imshow(a, cmap=cmap, vmin=0, vmax=vmax, extent=(b.left, b.right, b.bottom, b.top))
        ax.set_title(title, fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        fig.colorbar(im, ax=ax, shrink=0.6)
    fig.suptitle(
        f"Synthetic wave on the {cell_m:.0f} m grid: screening outputs of a timing run, "
        "not a flood map",
        fontsize=10,
    )
    out.append(_save(fig, m8.FIGURES / "m8_timing_outputs.png"))
    plt.close(fig)
    return out


def velocity_max_at(path: str) -> dict[str, Any]:
    """Where the largest velocity is, and the nearest M5 centreline node's width."""
    import numpy as np
    import rasterio
    from pyproj import Transformer

    with rasterio.open(path) as src:
        a = src.read(1)
        r, c = np.unravel_index(int(np.nanargmax(a)), a.shape)
        x, y = src.xy(r, c)
        vmax = float(a[r, c])
        med = float(np.nanmedian(a[a > 0]))
    lon, lat = Transformer.from_crs(m8.EPSG, 4326, always_xy=True).transform(x, y)
    best = None
    for river, t in m8.channel_table().items():
        nx, ny = m8.lonlat_to_utm(t["lon"], t["lat"])
        d = np.hypot(nx - x, ny - y)
        i = int(np.argmin(d))
        if best is None or d[i] < best[1]:
            best = (river, float(d[i]), float(t["width_m"][i]))
    return {
        "ms": vmax,
        "median_ms": med,
        "lon": float(lon),
        "lat": float(lat),
        "river": best[0],
        "node_distance_m": best[1],
        "width_m": best[2],
    }


def deepest_box(path: str, depth_m: float = 5.0, box_deg: float = 0.1) -> dict[str, Any]:
    """The 0.1-degree box holding the most area deeper than ``depth_m`` (where water collects)."""
    import numpy as np
    import rasterio
    from pyproj import Transformer

    with rasterio.open(path) as src:
        a = src.read(1)
        t = src.transform
    rows, cols = np.where(a > depth_m)
    x = t.c + (cols + 0.5) * t.a
    y = t.f + (rows + 0.5) * t.e
    lon, lat = Transformer.from_crs(m8.EPSG, 4326, always_xy=True).transform(x, y)
    kx = np.floor(np.asarray(lon) / box_deg).astype(int)
    ky = np.floor(np.asarray(lat) / box_deg).astype(int)
    keys, counts = np.unique(np.stack([kx, ky]), axis=1, return_counts=True)
    j = int(np.argmax(counts))
    px = abs(t.a * t.e)
    return {
        "depth_m": depth_m,
        "lon_from": round(float(keys[0, j] * box_deg), 2),
        "lat_from": round(float(keys[1, j] * box_deg), 2),
        "box_deg": box_deg,
        "km2_in_box": float(counts[j] * px / 1e6),
        "km2_total": float(len(rows) * px / 1e6),
    }


def build_record() -> Record:
    cache = m8.m8_cache()
    cell = CHOSEN["cell_m"]
    label = CHOSEN["label"]
    plane = json.loads((cache / "plane_result.json").read_text())
    summary = json.loads((cache / f"model_{int(cell)}m.summary.json").read_text())
    built = json.loads((m8.study_folder(cell) / "build.json").read_text())
    entries = ss.read_run_log(m8.run_log())
    timing = next(e for e in entries if e["label"] == label)
    analysis = json.loads((cache / "runs" / label / "analysis.json").read_text())
    tests = run_tests()
    mp = m8.m5_paths()

    rec = Record(m8.RECORD_ID, "M8", "SFINCS build and timing on a synthetic wave (M8 steps 1-3)")
    for p in [mp["terrain"], mp["structures"], *mp["worldcover"]]:
        rec.inputs.append(
            Input(str(p.relative_to(m8.cache.root())), sha256_file(p), p.stat().st_size)
        )
    for p in (mp["domain"], mp["channel"]):
        rec.inputs.append(Input.of(p, root=paths.ROOT))
    rec.parameters = parameters()
    rec.software = {
        **rec.software,
        **{f"builder:{k}": v for k, v in built["versions"].items()},
        "sfincs_image_digest": timing["image_digest"],
    }

    pa = plane["analysis"]
    b = analysis["balance"]
    o = analysis["outputs"]
    wall = timing["wall_time_s"]
    days = timing["parameters"]["event_days"]
    roots = m8.holdout_roots()
    used_inputs = summary["spec"]
    spec_inputs = [
        used_inputs[k]
        for k in (
            "elevation",
            "domain",
            "outflow",
            "rivers",
            "lulc",
            "weirs",
            "src",
            "dis",
            "crs",
            "obs",
        )
    ]
    holdout_hits = (
        built["opened_under_holdout"]
        + ss.outside_roots(spec_inputs, roots)
        + ss.outside_roots([timing["docker_mount"].split(":")[0]], roots)
    )
    counted = ss.runs_counted(entries)
    bed_min = min(v["bed_min_m"] for v in summary["channel"].values())
    longest = max(o["longest_hours"].values())

    rec.checks = [
        Check(
            "synthetic_tests",
            "offline tests of tests/flood/test_m8_sfincs.py pass",
            tests["failed"] == 0 and tests["passed"] > 0,
            tests["failed"],
            0,
            unit="tests failed",
            note=tests["summary"],
        ),
        Check(
            "plane_normal_depth",
            "tilted plane: modelled depth within the tolerance of Manning's uniform-flow depth",
            abs(pa["relative_error"]) <= PLANE_TOLERANCE,
            round(abs(pa["relative_error"]), 4),
            PLANE_TOLERANCE,
            proposed=True,
            unit="relative error",
            note=f"known {pa['normal_depth_known_m']:.4f} m, model {pa['depth_model_m']:.4f} m",
        ),
        Check(
            "plane_water_balance",
            "tilted plane: water balance closes within 1%",
            ss.balance_closes(pa["balance"]),
            round(abs(pa["balance"]["residual_share"]), 5),
            ss.BALANCE_LIMIT,
            unit="share of inflow",
        ),
        Check(
            "study_water_balance",
            "timing run: water balance closes within 1%",
            ss.balance_closes(b),
            round(abs(b["residual_share"]), 5),
            ss.BALANCE_LIMIT,
            unit="share of inflow",
        ),
        Check(
            "timing_fr15",
            "one event run under 20 minutes on the owner's laptop",
            wall < ss.TIME_LIMIT_S,
            round(wall, 1),
            ss.TIME_LIMIT_S,
            unit="s",
            note=f"{days:g} simulated days on the {cell:.0f} m grid",
        ),
        Check(
            "duration_within_event",
            "no cell is wet longer than the event (FR-17)",
            longest <= o["event_hours"] + 1e-6,
            round(longest, 2),
            round(o["event_hours"], 2),
            unit="hours",
        ),
        Check(
            "holdout_not_opened",
            "no input, opened file or solver mount lies under a hold-out root (FR-16)",
            not holdout_hits,
            len(holdout_hits),
            0,
            unit="paths",
            note=f"{len(built['opened'])} files opened by the builder logged",
        ),
        Check(
            "bed_above_floor",
            "burned channel bed above 0 m everywhere",
            bed_min >= m8.BED_FLOOR_M,
            bed_min,
            m8.BED_FLOOR_M,
            unit="m",
        ),
        Check(
            "run_cap",
            "runs whose output is used stay within the cap of 40",
            counted <= ss.RUN_CAP,
            counted,
            ss.RUN_CAP,
            unit="runs",
        ),
        Check(
            "outputs_fr17",
            "depth, duration above 0.1, 0.5 and 1.0 m and maximum velocity written",
            len(o["files"]) == 5,
            len(o["files"]),
            5,
            unit="rasters",
        ),
    ]
    rec.numbers = {
        "plane": pa,
        "grid": {**summary["spec"]["grid"], "mask_counts": built["mask_counts"]},
        "build_s": built["wall_s"],
        "build_steps_s": built["steps_s"],
        "channel": summary["channel"],
        "weirs": summary["weirs"],
        "inflow_points": summary["inflow_points"],
        "timing": {
            "label": label,
            "wall_time_s": wall,
            "event_days": days,
            "minutes_per_simulated_day": wall / 60.0 / days,
            "average_dt_s": timing["parsed"].get("average_time_step_s"),
            "threads": timing["parsed"].get("threads"),
            "active_cells": timing["parsed"].get("active_cells"),
        },
        "balance": b,
        "outputs": {k: v for k, v in o.items() if k != "files"},
        "runs": [
            {
                k: e.get(k)
                for k in (
                    "label",
                    "purpose",
                    "parameters",
                    "wall_time_s",
                    "exit_code",
                    "finished",
                    "timed_out",
                    "progress_percent",
                    "output_used",
                    "started_at",
                    "note",
                )
            }
            for e in entries
        ],
        "runs_counted": counted,
    }
    rec.tables = {
        "output_files": {
            k: str(Path(v).relative_to(m8.cache.root())) for k, v in o["files"].items()
        }
    }
    rec.figures = figures(analysis, cell)
    vat = velocity_max_at(o["files"]["velocity_max_ms"])
    rec.numbers["velocity_max_at"] = vat
    deep = deepest_box(o["files"]["depth_max_m"])
    rec.numbers["deepest_box"] = deep
    rec.notes = [
        f"Water deeper than {deep['depth_m']:g} m covers {deep['km2_total']:.0f} km²; the most "
        f"of it, {deep['km2_in_box']:.0f} km², lies in the box {deep['lon_from']:.1f} to "
        f"{deep['lon_from'] + deep['box_deg']:.1f} E, "
        f"{abs(deep['lat_from'] + deep['box_deg']):.1f}"
        f" to {abs(deep['lat_from']):.1f} S. If that is beside the downstream cut, water may be "
        "collecting against the closed domain edge (or filling the low valley the Changane "
        "joins by); not examined here, an item for step 4 with the downstream boundary.",
        f"The largest velocity, {vat['ms']:.2f} m/s, is at {vat['lon']:.3f} E "
        f"{abs(vat['lat']):.3f} S, {vat['node_distance_m']:.0f} m from the {vat['river']} "
        f"centreline where the M5 width is {vat['width_m']:.0f} m; the median over wet cells is "
        f"{vat['median_ms']:.2f} m/s. Narrow M5 widths (SWORD's 42 m nodes) are an open item "
        "of the channel-geometry note.",
        "The timing run is driven by a synthetic wave, not by any real flood; its maps are "
        "screening outputs of a timing run, not a flood map.",
        "No 2013 run, no tuning and nothing for the held-out flood: those are M8 step 4 onward "
        "and wait for the owner.",
        "Dikes: none in the model (no alignment traced in M5).",
    ]
    return rec


def _fmt(v: Any) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e9:
            return f"{int(v):,}"
        return f"{v:,.4g}" if abs(v) < 1 else f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def report(doc: dict[str, Any]) -> str:
    n = doc["numbers"]
    verdict = {True: "pass", False: "fail", None: "not judged"}[doc["passed"]]
    g, t, o, b = n["grid"], n["timing"], n["outputs"], n["balance"]
    L = [
        "# MZ8a. SFINCS build and timing on a synthetic wave (stage M8, steps 1 to 3)",
        "",
        f"Generated from `site/flood/tests/records/m8a.json` ({doc['created_at']}); do not edit.",
        "",
        f"> {m8.DISCLAIMER}",
        "",
        f"**Verdict: {verdict}.** Requirements FR-15, FR-17 (FR-16 guard); plan M8 steps 1 to 3. "
        "Steps 4 onward (2013 run, tuning, 2000 check, freeze) are not started.",
        "",
        "## Checks",
        "",
        "| Check | Verdict | Value | Threshold | Note |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in doc["checks"]:
        v = {True: "pass", False: "fail", None: "not judged"}[c["passed"]]
        L.append(
            f"| {c['name']} | {v} | {_fmt(c['value'])} {c.get('unit', '')} | "
            f"{_fmt(c['threshold'])}{' (proposed)' if c.get('proposed') else ''} | {c['note']} |"
        )
    L += [
        "",
        "## What was built",
        "",
        f"- Grid: {g['dx']:.0f} m cells, {g['mmax']} by {g['nmax']}, EPSG:{g['epsg']}; active "
        f"{g['mask_counts']['active_1']:,}, outflow boundary {g['mask_counts']['outflow_3']}. "
        f"Sub-grid pixels {m8.SUBGRID_PIXEL_M:.0f} m, {m8.NR_LEVELS} levels. Build "
        f"{n['build_s']:.0f} s.",
        "- Terrain: the M5 corrected GLO-30 (not FABDEM); domain: the M5 polygon (Xai-Xai not "
        "included).",
        f"- Channel: burned by HydroMT-SFINCS along the M5 centreline with M5 widths, depth "
        f"{m8.CHANNEL_DEPTH_M} m below the M5 bankfull surface (range "
        f"{m8.CHANNEL_DEPTH_RANGE_M[0]:g} to {m8.CHANNEL_DEPTH_RANGE_M[1]:g} m), Manning "
        f"{m8.MANNING_CHANNEL}. Bed: "
        + "; ".join(
            f"{r} {v['bed_first_m']} to {v['bed_last_m']} m ({v['nodes_depth_cut_by_floor']} nodes "
            "with the depth cut by the 0 m floor)"
            for r, v in n["channel"].items()
        )
        + ".",
        "- Roughness on land: ESA WorldCover 2021 through HydroMT-SFINCS's own class table "
        "(placeholder values).",
        f"- Weirs: {n['weirs']['lines']} M5 line weirs with {n['weirs']['vertices']} vertices, a "
        "crest per vertex; crest range along a line median "
        f"{n['weirs']['crest_range_along_line_m_median']:.1f} m, largest "
        f"{n['weirs']['crest_range_along_line_m_max']:.1f} m. No dikes (none traced).",
        "- Inflow points: "
        + "; ".join(
            f"{r} at {v['node_lon']:.4f} E {abs(v['node_lat']):.4f} S ({v['m7_point']}, "
            f"{v['chainage_m']:.0f} m down the centreline)"
            for r, v in n["inflow_points"].items()
        )
        + ". Downstream: SFINCS outflow boundary on a cut at right angles to the river.",
        "",
        "## Timing (FR-15)",
        "",
        f"Run `{t['label']}`: {t['event_days']:g} simulated days of the synthetic wave in "
        f"{t['wall_time_s']:.0f} s ({t['minutes_per_simulated_day']:.2f} min per simulated day), "
        f"average time step {_fmt(t['average_dt_s'])} s, {t['threads']} threads, "
        f"{_fmt(t['active_cells'])} active cells. Docker on Apple Silicon runs the amd64 image "
        "under emulation.",
        "",
        "| Run | Purpose | Grid (m) | Days | Wall (s) | Finished | Progress (%) | Output used |",
        "| --- | --- | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    for r in n["runs"]:
        p = r["parameters"] or {}
        L.append(
            f"| {r['label']} | {r['purpose']} | {_fmt(p.get('cell_m'))} | "
            f"{_fmt(p.get('event_days', (p.get('hours') or 0) / 24))} | {_fmt(r['wall_time_s'])} | "
            f"{r.get('finished')} | {_fmt(r.get('progress_percent'))} | {r['output_used']} |"
        )
    L += ["", "Grid choice:", ""]
    for r in n["runs"]:
        p = r["parameters"] or {}
        if "event_days" not in p:
            continue
        if r.get("timed_out"):
            L.append(
                f"- {r['label']} ({_fmt(p['cell_m'])} m): stopped at {_fmt(r['wall_time_s'])} s "
                f"with {_fmt(r.get('progress_percent'))}% of the {_fmt(p['event_days'])}-day event "
                "done, so this grid cannot run the event inside 20 minutes."
            )
        elif r.get("finished"):
            L.append(
                f"- {r['label']} ({_fmt(p['cell_m'])} m): {_fmt(r['wall_time_s'])} s for "
                f"{_fmt(p['event_days'])} days ({r['wall_time_s'] / 60 / p['event_days']:.2f} "
                "min per simulated day)."
            )
    L += [
        "",
        f"Runs counted toward the cap of 40: {n['runs_counted']}.",
        "",
        "## Checks in numbers",
        "",
        f"- Tilted plane: Manning depth {n['plane']['normal_depth_known_m']:.4f} m, model "
        f"{n['plane']['depth_model_m']:.4f} m; balance residual "
        f"{n['plane']['balance']['residual_share']:.2e} of the inflow.",
        f"- Timing run balance: inflow {b['inflow_m3']:.4g} m³, outflow {b['outflow_m3']:.4g} m³, "
        f"stored {b['stored_m3']:.4g} m³, residual share {b['residual_share']:.2e}.",
        f"- Outputs (FR-17): maximum depth {o['depth_max_m']:.2f} m; maximum velocity "
        f"{_fmt(o['velocity_max_ms'])} m/s; longest hours above 0.1, 0.5, 1.0 m "
        f"{o['longest_hours']} against an event of {o['event_hours']:.0f} h; area deeper than each "
        f"threshold (km²) {o['area_km2_deeper_than']}. Rasters in the cache under "
        "`mozambique/m8/outputs/`.",
        "",
    ]
    for f in doc["figures"]:
        L.append(f"![{Path(f).stem}](../figures/m8/{Path(f).name})")
        L.append("")
    L += [
        "## What M8 step 4 needs next",
        "",
        "- The owner's go for step 4, and the 2013 GloFAS v5.0 files (still downloading); the "
        "Elefantes forcing for 2013 by the Q14 rule against DNA bulletin 038.",
        "- A real event window: time per simulated day above scales the run; a window longer "
        "than the synthetic event needs the same check against 20 minutes.",
        "- Decisions on the proposals of the channel-geometry and dike notes (macro-channel "
        "widths, depth tuning range, dike trace and 3.5 m height); until then the channel uses M5 "
        "widths and no dikes are modelled.",
        "- The downstream boundary: normal depth (section 7) instead of SFINCS's outflow "
        "boundary, if the owner wants the default.",
        "- Tuning ranges are logged: channel depth 4 to 9 m, channel Manning 0.014 to 0.043; "
        "floodplain roughness and dike crest offset ranges still to be set.",
        "",
        "## Parameters",
        "",
        "| Name | Value | Tag | Source |",
        "| --- | --- | --- | --- |",
    ]
    for p in doc["parameters"]:
        L.append(f"| {p['name']} | {p['value']} | {p['tag']} | {p['source']} |")
    L += ["", "## Notes", ""] + [f"- {x}" for x in doc["notes"]]
    return "\n".join(L) + "\n"


def write() -> None:
    rec = build_record()
    path = rec.write(paths.RECORDS)
    doc = json.loads(path.read_text())
    tmp = m8.REPORT.with_name(m8.REPORT.name + ".tmp")
    tmp.write_text(report(doc), encoding="utf-8")
    os.replace(tmp, m8.REPORT)
    print(path, m8.REPORT, doc["passed"])
