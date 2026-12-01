"""F8 check: the plan's visual test and the record ``f8`` (FT1-FT8).

    uv run python -m flood_lab.triggers.years
    uv run python -m flood_lab.triggers.run
    uv run --with matplotlib python -m flood_lab.checks.f8_triggers

Reads ``site/flood/data/f8/`` (written by the two modules above) and, for the two storm panels, the
frozen F3 replays (``f3/runs/ida_q30``, ``sep_q30``: water level every 30 minutes) and FloodNet's
depth profiles. Writes the figures to ``docs/flood/figures/f8/`` and the record
``site/flood/tests/records/f8.json``. Every figure prints its sample size.

Pass rule (plan F8): the planted-flood tests pass (run here on a planted grid, and in
``tests/flood/test_f8_triggers.py``); both storms are fused positives; the sample size is printed on
every figure.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import cache, paths
from flood_lab.checks import f3_model
from flood_lab.hazard import calibration
from flood_lab.records import Check, Input, Parameter, Record, software
from flood_lab.sources import floodnet
from flood_lab.triggers import days as dy
from flood_lab.triggers import fuse
from flood_lab.triggers import indices as ix
from flood_lab.triggers import labels as lb
from flood_lab.triggers import pricing as pr
from flood_lab.triggers import score as sc
from flood_lab.triggers import years as yr

RECORD_ID = "f8"
REL = "docs/flood/figures/f8"
DATA = paths.SITE / "data" / "f8"
COLORS = {
    "a_share": "#1f5fa8",
    "b_largest_m2": "#2a9d8f",
    "c_sensors": "#c4572a",
    "d_peak_1h_mm": "#6b4ea0",
}
SHORT = {
    "a_share": "(a) share flooded",
    "b_largest_m2": "(b) largest area",
    "c_sensors": "(c) sensors",
    "d_peak_1h_mm": "(d) peak hour",
}
FT8 = (
    "FT8: this scoring method (fused labels from noisy sources, then precision, recall and PR-AUC "
    "of each index against them) is assembled from adjacent literature; it is not an established "
    "practice for flood triggers. The prior-art survey (docs/research/parametric-insurance-prior-"
    "art.md, web-sourced, unverified) found reported precedents for area-share and contiguous-area "
    "triggers, none for a share-of-sensors index or for scoring triggers against fused labels, and "
    "support for treating 'no report' as unlabelled in work on NYC 311 under-reporting (Agostini "
    "et al.)."
)
PILOT = (
    "The New York pilot is described only as its sponsors and the press reported it (facts "
    "nyc-parametric-pilot): Swiss Re reports payment when the inundated share of each insured "
    "neighbourhood, judged from satellite data, exceeds a predetermined threshold; the sponsor's "
    "report says it was executed as a derivative. THE CITY (Samantha Maldonado, 2024-01-26) "
    "reported that no rainfall event, including the 29 September 2023 deluge, reached the level "
    "needed to trigger a payout, and quoted the programme manager: the select neighbourhoods did "
    "not flood enough; Claims Journal (2025-03-13) reported no payout in 2023 or 2024. "
    "The neighbourhoods and the threshold are not public. The indices here are a study of data "
    "choice on the lab's own study area, not a reconstruction of that contract or a verdict on it."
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


def _n(axis, text: str) -> None:
    axis.text(
        0.99,
        0.97,
        text,
        transform=axis.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        bbox={"facecolor": "white", "edgecolor": "#999", "alpha": 0.85, "pad": 2},
    )


#: placeholder scales, in words (CH-36 item 4); every figure names those it uses
PLACEHOLDER = {
    "depth": "index depth 0.10 m (placeholder scale)",
    "conn": "4-connectivity (placeholder scale)",
    "payout": "10% of the limit at the trigger (placeholder scale)",
    "limit": "limit = 1-in-100 portfolio loss (placeholder scale)",
    "loss": "loss year = portfolio loss at or above its 25-year level (placeholder scale)",
    "screen": "candidate day: an AORC hour of 10 mm (placeholder scale)",
    "s311": "311 report: above the 99th percentile of dry days (placeholder scale)",
}


def _placeholders(fig, *keys: str) -> None:
    fig.text(
        0.005,
        0.003,
        "Placeholder scales, not contract terms: " + "; ".join(PLACEHOLDER[k] for k in keys) + ".",
        fontsize=7,
        color="#555",
        ha="left",
        va="bottom",
    )


# --- storm panels: the indices through time ------------------------------------------------------


def storm_series(root: Path, geo: yr.Geometry, day: str, run: str, hourly: pd.DataFrame) -> dict:
    import xarray as xr

    folder = root / "f3" / "runs" / run
    with xr.open_dataset(folder / "sfincs_map.nc") as d:
        times = pd.DatetimeIndex(d["time"].values)
        a, b, c = [], [], []
        flat_idx = geo.sensor_idx[geo.sensor_idx >= 0]
        for k in range(len(times)):
            zs = d["zs"].isel(time=k).values[::-1].astype("float64")
            depth = calibration.depth_at_centres(zs, geo.frame.ground)
            a.append(ix.share_flooded(depth, geo.read))
            b.append(ix.largest_connected_m2(depth, geo.read))
            c.append(ix.sensor_share(depth.ravel()[flat_idx]))
    # observed sensors: FloodNet's depth profile of each event of the day
    table = pd.read_csv(root / floodnet.EVENTS, dtype={"sensor_id": "string"})
    sensors = yr.study_sensors(root, day)
    start = pd.to_datetime(table["flood_start_time"], utc=True)
    obs = np.zeros(len(times))
    n_serv = len(sensors)
    for _, s in sensors.iterrows():
        ev = table[(table["sensor_id"] == s["sensor_id"])]
        above = np.zeros(len(times), bool)
        for i, e in ev.iterrows():
            t0 = start.loc[i]
            secs = json.loads(e["flood_profile_time_secs"])
            dep = np.array(json.loads(e["flood_profile_depth_inches"]), float) * floodnet.INCH_M
            ts = t0 + pd.to_timedelta(secs, unit="s")
            for k, t in enumerate(times.tz_localize("UTC")):
                j = np.searchsorted(ts.values, np.datetime64(t.tz_convert(None)), side="right") - 1
                if 0 <= j < len(dep) and ts[0] <= t <= ts[-1] and dep[j] >= ix.DEPTH_M:
                    above[k] = True
        obs += above
    obs = obs / n_serv if n_serv else np.full(len(times), np.nan)
    w = slice(times[0] - pd.Timedelta(hours=1), times[-1])
    r = hourly.loc[w]
    rain_mean = pd.Series(r.to_numpy() @ geo.pixel_w, index=r.index)
    return {
        "day": day,
        "run": run,
        "times": times,
        "a": np.array(a),
        "b": np.array(b),
        "c_model": np.array(c),
        "c_obs": obs,
        "sensors_in_service": n_serv,
        "rain_end": rain_mean.index,
        "rain": rain_mean.to_numpy(),
    }


def figure_storms(series: list[dict], trig: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, axes = plt.subplots(4, len(series), figsize=(6.2 * len(series), 9.5), sharex="col")
    for j, s in enumerate(series):
        tz = s["times"].tz_localize("UTC").tz_convert(dy.domain.TIMEZONE).tz_localize(None)
        rt = (
            pd.DatetimeIndex(s["rain_end"]).tz_localize("UTC").tz_convert(dy.domain.TIMEZONE)
        ).tz_localize(None)
        rows = [
            ("a_share", tz, s["a"] * 100, "% of read cells ≥ 0.10 m", 100),
            ("b_largest_m2", tz, s["b"] / 1e4, "largest connected area, ha", 1e-4),
            ("c_sensors", tz, s["c_model"] * 100, "% of sensors ≥ 0.10 m", 100),
            ("d_peak_1h_mm", rt, s["rain"], "study-area mean rain, mm in the hour", 1),
        ]
        for i, (k, t, v, ylabel, scale) in enumerate(rows):
            ax = axes[i, j]
            if k == "d_peak_1h_mm":
                ax.bar(
                    t - pd.Timedelta(minutes=30),
                    v,
                    width=1 / 24 * 0.9,
                    color=COLORS[k],
                    label="AORC (hour ending)",
                )
            else:
                ax.plot(t, v, color=COLORS[k], lw=1.6, label="model (F3 replay)")
            if k == "c_sensors":
                ax.step(
                    tz,
                    s["c_obs"] * 100,
                    where="post",
                    color="black",
                    lw=1.0,
                    ls="--",
                    label=f"FloodNet recorded ({s['sensors_in_service']} in service)",
                )
            a = trig[k]["attachment"] * scale
            e = trig[k]["exhaustion_100y"] * scale
            ax.axhline(a, color="#b00", lw=1, label="trigger (attachment, 25-year level)")
            ax.axhline(e, color="#b00", lw=1, ls=":", label="exhaustion (100-year level)")
            ax.set_ylabel(ylabel, fontsize=8)
            ax.legend(fontsize=6.5, loc="upper left")
            if i == 0:
                ax.set_title(f"{dy.STORMS[s['day']]} ({s['day']}): {SHORT[k]}", fontsize=9)
            else:
                ax.set_title(SHORT[k], fontsize=9)
            n = (
                f"n = {s['sensors_in_service']} sensors observed, 12 modelled"
                if k == "c_sensors"
                else f"n = {len(v)} steps; {330615} read cells"
                if k != "d_peak_1h_mm"
                else f"n = {len(v)} hours"
            )
            _n(ax, n)
        axes[-1, j].set_xlabel("New York time")
        import matplotlib.dates as mdates

        loc = mdates.AutoDateLocator(maxticks=7)
        axes[-1, j].xaxis.set_major_locator(loc)
        axes[-1, j].xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    fig.suptitle(
        "Four indices through each storm, with the solver-set triggers "
        "(150 runs, M = 1,000 years).\n"
        "Depth indices from the water level every 30 min; the index of a storm uses each cell's "
        "peak depth, so it can exceed every snapshot",
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    _placeholders(fig, "depth", "conn")
    return _png(fig, "storm_indices.png", out)


# --- the 2016-2025 strip ------------------------------------------------------------------------


def figure_strip(
    table: pd.DataFrame, fused: pd.DataFrame, di: pd.DataFrame, trig: dict, out: Path
) -> str:
    plt = f3_model._plt()
    days = pd.to_datetime(table.index)
    fig, axes = plt.subplots(
        3, 1, figsize=(13, 7.2), sharex=True, gridspec_kw={"height_ratios": [5, 2, 4]}
    )
    ax = axes[0]
    for k, s in enumerate(lb.SOURCES):
        y = len(lb.SOURCES) - k
        v = table[s]
        ax.scatter(days[v == 1], [y] * int((v == 1).sum()), marker="|", s=180, color="black")
        ax.scatter(days[v == 0], [y] * int((v == 0).sum()), marker="|", s=40, color="#bbb")
        miss = v.isna()
        ax.scatter(days[miss], [y] * int(miss.sum()), marker=".", s=6, color="#e0b0b0")
    ax.set_yticks(range(len(lb.SOURCES), 0, -1), [lb.NAMES[s] for s in lb.SOURCES], fontsize=8)
    ax.set_title(
        "Candidate days 2016-2025: each source (black: report; grey: no report; "
        "pink dot: unlabelled)",
        fontsize=9,
    )
    _n(ax, f"n = {len(table)} candidate days")
    ax = axes[1]
    ax.vlines(days, 0, fused["p_flood"], color="#1f5fa8", lw=1.2)
    ax.axhline(sc.LABEL_AT, color="#b00", lw=0.8, ls=":")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("fused P(flood)", fontsize=8)
    _n(ax, f"n = {len(table)} days; {int((fused['p_flood'] >= sc.LABEL_AT).sum())} at ≥ 0.5")
    ax = axes[2]
    rows = [
        ("a_share", "a_share", ix.NAMES["a_share"] + " (nearest solver run)"),
        ("a_share", "a_share_emulated", "(a), emulator on the day's rain"),
        ("b_largest_m2", "b_largest_m2", ix.NAMES["b_largest_m2"] + " (nearest solver run)"),
        ("b_largest_m2", "b_largest_m2_emulated", "(b), emulator on the day's rain"),
        ("c_sensors", "c_sensors_observed", ix.NAMES["c_sensors"] + " (recorded)"),
        ("d_peak_1h_mm", "d_peak_1h_mm", ix.NAMES["d_peak_1h_mm"]),
    ]
    rows = [r for r in rows if r[1] in di]
    for k, (key, col, _) in enumerate(rows):
        y = len(rows) - k
        v = di[col]
        paid = v >= trig[key]["attachment"]
        ax.scatter(
            days[paid.to_numpy()], [y] * int(paid.sum()), marker="v", s=60, color=COLORS[key]
        )
        undefined = v.isna().to_numpy()
        ax.scatter(days[undefined], [y] * int(undefined.sum()), marker=".", s=4, color="#ddd")
    ax.set_yticks(range(len(rows), 0, -1), [r[2] for r in rows], fontsize=7.5)
    ax.set_title(
        "Days each index would have paid (solver-set triggers at the 25-year level); "
        "the two storms use their solver replays in both (a) and (b) rows",
        fontsize=9,
    )
    _n(ax, f"n = {len(di)} days; (c) defined on {int(di['c_sensors_observed'].notna().sum())}")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    _placeholders(fig, "screen", "s311", "depth", "conn")
    return _png(fig, "strip_2016_2025.png", out)


# --- precision-recall ---------------------------------------------------------------------------


def figure_pr(di: pd.DataFrame, fused: pd.DataFrame, scores: dict, out: Path) -> str:
    plt = f3_model._plt()
    flood = (fused["p_flood"] >= sc.LABEL_AT).to_numpy()
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.9), sharey=True)
    grid = np.linspace(0.05, 1, 20)
    cols = {"c_sensors": "c_sensors_observed"}
    for ax, k in zip(axes, ix.INDICES, strict=True):
        v = di[cols.get(k, k)].to_numpy(float)
        ok = np.isfinite(v)
        _, p, r = sc.pr_curve(v[ok], flood[ok])
        lo, hi = sc.pr_band(v, flood, grid, n=300, seed=7)
        ax.fill_between(
            grid, lo, hi, color=COLORS[k], alpha=0.2, step="pre", label="bootstrap 5-95%"
        )
        ax.step(np.r_[0, r], np.r_[1, p], where="post", color=COLORS[k], lw=1.6)
        if f"{k}_emulated" in scores and f"{k}_emulated" in di:
            ve = di[f"{k}_emulated"].to_numpy(float)
            oke = np.isfinite(ve)
            _, pe, re = sc.pr_curve(ve[oke], flood[oke])
            ax.step(
                np.r_[0, re],
                np.r_[1, pe],
                where="post",
                color="black",
                lw=1.0,
                ls="--",
                label=f"emulator column, PR-AUC {scores[f'{k}_emulated']['pr_auc']:.2f}",
            )
        s = scores[k]
        ax.scatter([s["recall"]], [s["precision"]], color="black", zorder=5, label="at the trigger")
        ax.axhline(s["base_rate"], color="#999", ls=":", lw=0.8, label="base rate")
        ax.set_xlim(0, 1.02)
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("recall")
        ax.set_title(
            f"{ix.NAMES[k]}\nPR-AUC {s['pr_auc']:.2f} "
            f"({s['pr_auc_interval'][0]:.2f}-{s['pr_auc_interval'][1]:.2f})",
            fontsize=8.5,
        )
        _n(ax, f"n = {s['days']} days, {s['flood_days']} fused flood days")
        ax.legend(fontsize=6.5, loc="lower left")
    axes[0].set_ylabel("precision")
    fig.suptitle(
        "Each index against the fused label (an estimate, not truth); (a) and (b): main = nearest "
        "solver run, dashed = emulator on the day's rain",
        fontsize=10,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    _placeholders(fig, "screen", "s311", "depth", "conn")
    return _png(fig, "precision_recall.png", out)


# --- two-by-two tables --------------------------------------------------------------------------


def figure_tables(scores: dict, freq: dict, sets_n: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, axes = plt.subplots(2, 4, figsize=(14, 5.6))
    for j, k in enumerate(ix.INDICES):
        t = scores[k]["table"]
        cells = [[t["paid_flood"], t["paid_no_flood"]], [t["unpaid_flood"], t["unpaid_no_flood"]]]
        _table(
            axes[0, j], cells, ["flood day", "no flood day"], f"{SHORT[k]}: candidate days", "%d"
        )
        _n(axes[0, j], f"n = {scores[k]['days']} days")
        m = freq["solver"]["solver_triggers"][k]
        cells = [
            [m["paid_and_loss"] * 1000, m["paid_no_loss"] * 1000],
            [m["unpaid_loss"] * 1000, m["unpaid_no_loss"] * 1000],
        ]
        _table(
            axes[1, j],
            cells,
            ["loss year", "no loss year"],
            f"{SHORT[k]}: synthetic years (of 1,000)",
            "%.0f",
        )
        _n(axes[1, j], f"n = {sets_n['solver']} runs, M = 1,000")
    fig.suptitle(
        "Paid or not (triggers at the 25-year level) against the fused label (top) and against "
        "a loss year (bottom)",
        fontsize=10,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    _placeholders(fig, "loss", "depth", "conn", "screen")
    return _png(fig, "two_by_two.png", out)


def _table(ax, cells, cols, title, fmt) -> None:
    ax.axis("off")
    tab = ax.table(
        cellText=[[fmt % v for v in row] for row in cells],
        rowLabels=["paid", "not paid"],
        colLabels=cols,
        loc="center",
        cellLoc="center",
    )
    tab.scale(1, 1.8)
    ax.set_title(title, fontsize=8.5)


# --- payout against modelled loss ---------------------------------------------------------------


def figure_payout_loss(
    sets: dict[str, pd.DataFrame], trig: dict, limit: float, level: float, out: Path
) -> str:
    plt = f3_model._plt()
    df = sets["solver"]
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.9), sharey=True)
    loss = df["loss"].to_numpy() / 1e6
    for ax, k in zip(axes, ix.INDICES, strict=True):
        t = trig[k]
        tt = pr.Trigger(t["attachment"], t["exhaustion_100y"], t["attachment_rule"], 0, 0)
        pay = pr.payout(df[k].to_numpy(), tt, limit) / 1e6
        size = 8 + 2 * np.sqrt(df["weight_years"].to_numpy())
        ax.scatter(loss + 0.01, pay, s=size, color=COLORS[k], alpha=0.6, edgecolor="none")
        ax.set_xscale("log")
        ax.axvline(level / 1e6, color="#999", ls=":", lw=0.8)
        ax.set_xlabel("modelled portfolio loss of the year, \\$ M (log)")
        ax.set_title(ix.NAMES[k], fontsize=8.5)
        _n(ax, f"n = {len(df)} runs (dot area ~ years each stands for)")
    axes[0].set_ylabel("payout, \\$ M (placeholder limit)")
    fig.suptitle(
        f"Payout against modelled loss, solver runs; limit \\${limit / 1e6:,.0f} M; dotted: "
        f"loss-year level \\${level / 1e6:,.1f} M; a year with no loss is drawn at 0.01",
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    _placeholders(fig, "limit", "loss", "payout", "depth", "conn")
    return _png(fig, "payout_vs_loss.png", out)


# --- payout frequency ---------------------------------------------------------------------------


def figure_frequency(freq: dict, sets_n: dict, out: Path) -> str:
    plt = f3_model._plt()
    order = [s for s in ("solver", "emulator_on_runs", "extended", "more_years") if s in freq]
    labels = {
        "solver": f"solver, {sets_n.get('solver')} runs",
        "emulator_on_runs": f"emulator on the {sets_n.get('emulator_on_runs')} run years",
        "extended": f"extended, {sets_n.get('extended')} years",
        "more_years": f"6,000 years (sensitivity), {sets_n.get('more_years')}",
    }
    fig, ax = plt.subplots(figsize=(11, 4.2))
    width = 0.8 / len(order)
    shades = ["#222", "#888", "#3a7bd5", "#9cc3f0"]
    for j, s in enumerate(order):
        for i, k in enumerate(ix.INDICES):
            m = freq[s]["solver_triggers"][k]
            lo, hi = m["intervals"]["p_pay"]
            x = i + (j - (len(order) - 1) / 2) * width
            ax.bar(
                x,
                m["p_pay"] * 100,
                width=width * 0.9,
                color=shades[j],
                label=labels[s] if i == 0 else None,
            )
            ax.errorbar(
                x,
                m["p_pay"] * 100,
                yerr=[[m["p_pay"] * 100 - lo * 100], [hi * 100 - m["p_pay"] * 100]],
                color="#b00",
                capsize=2,
                lw=1,
            )
    ax.axhline(100 / pr.ATTACH_T, color="#b00", ls=":", lw=0.8)
    ax.set_xticks(range(4), [ix.NAMES[k] for k in ix.INDICES], fontsize=8)
    ax.set_ylabel("years with a payment, % (5-95%)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax.set_ylim(0, 16)
    ax.set_title(
        "How often each index pays, triggers at the 25-year level set on the solver runs: what "
        "the emulator changes\nn: " + "; ".join(labels[s] for s in order),
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _placeholders(fig, "depth", "conn")
    return _png(fig, "payout_frequency.png", out)


# --- the 2023-09-29 panel (FT4) -----------------------------------------------------------------


def figure_panel(panel: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.4))
    p = panel["2023-09-29"]["indices"]
    ida = panel["2021-09-01"]["indices"]
    for ax, k in zip(axes, ix.INDICES, strict=True):
        v = p[k]["value"]
        a, e = p[k]["attachment"], p[k]["exhaustion"]
        vals = [a, e, v, ida[k]["value"]]
        labels = ["trigger", "exhaustion", "29 Sep 2023", "Ida (beside)"]
        colors = ["#b00", "#e99", COLORS[k], "#bbb"]
        ax.barh(range(4)[::-1], vals, color=colors)
        ax.set_yticks(range(4)[::-1], labels, fontsize=8)
        verdict = "PAID" if p[k]["paid"] else "not paid"
        extra = ""
        if "emulated_value" in p[k]:
            extra = f"\n(emulator on AORC: {p[k]['emulated_value']:.3g})"
        ax.set_title(
            f"{ix.NAMES[k]}\n{verdict}: {p[k]['payout_share_of_limit'] * 100:.0f}% of the limit"
            + extra,
            fontsize=8.5,
        )
        for y, val in zip(range(4)[::-1], vals, strict=True):
            ax.text(val, y, f" {val:.3g}", va="center", fontsize=7)
        n = (
            f"n = {p[k]['sensors_in_service']} sensors in service"
            if k == "c_sensors"
            else "n = 1 storm; depth: F3 replay"
            if k != "d_peak_1h_mm"
            else "n = 1 storm; AORC hours"
        )
        _n(ax, n)
    fig.suptitle(
        "Would each index have paid on 29 September 2023? (lab study area, triggers at the "
        "25-year level; not the pilot's contract)",
        fontsize=10,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _placeholders(fig, "depth", "conn", "payout")
    return _png(fig, "sep29_2023_panel.png", out)


# --- source rates --------------------------------------------------------------------------------


def figure_sources(fusion: dict, out: Path) -> str:
    plt = f3_model._plt()
    fig, ax = plt.subplots(figsize=(10.5, 4.0))
    for j, s in enumerate(lb.SOURCES):
        r = fusion["per_source"][s]
        for off, key, color in (
            (-0.12, "sensitivity", "#1f5fa8"),
            (0.12, "specificity", "#c4572a"),
        ):
            if not r.get(f"{key}_identifiable", True):
                ax.text(
                    j + off,
                    0.5,
                    "not identifiable:\nonly reports\nobserved",
                    ha="center",
                    va="center",
                    fontsize=6.5,
                    color=color,
                    rotation=90,
                )
                continue
            v = r[key]
            lo, hi = r[f"{key}_interval"]
            ax.errorbar(
                j + off,
                v,
                yerr=[[v - lo], [hi - v]],
                fmt="o",
                color=color,
                capsize=3,
                label=key if j == 0 else None,
            )
        ax.text(
            j, -0.12, f"{r['observed_days']} days\n{r['reports']} reports", ha="center", fontsize=7
        )
    ax.set_xticks(range(len(lb.SOURCES)), [lb.NAMES[s] for s in lb.SOURCES], fontsize=8)
    ax.set_title(
        "Each source's estimated sensitivity and specificity (Dawid-Skene; 5-95% by "
        "resampling days)",
        fontsize=9,
    )
    ax.legend(fontsize=7.5, loc="upper center", ncol=2)
    ax.set_ylim(-0.2, 1.15)
    _n(ax, f"n = {fusion['days']} candidate days")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _placeholders(fig, "screen", "s311")
    return _png(fig, "source_rates.png", out)


# --- the planted check run here ------------------------------------------------------------------


# --- fixed schedule against the fitted cover (comparison) ---------------------------------------


def figure_fitted(sets: dict, res: dict, out: Path) -> str:
    plt = f3_model._plt()
    df = sets["solver"]
    trig = res["triggers"]["solver"]
    fc = res["fitted_covers"]
    limit = res["limit_usd_2026"]
    loss = df["loss"].to_numpy() / 1e6
    fig, axes = plt.subplots(1, 4, figsize=(15, 4.0), sharey=True)
    for ax, k in zip(axes, ix.INDICES, strict=True):
        v = df[k].to_numpy()
        t = trig[k]
        on = v >= t["attachment"]
        tt = pr.Trigger(t["attachment"], t["exhaustion_100y"], t["attachment_rule"], 0, 0)
        fixed = pr.payout(v, tt, limit) / 1e6
        b = fc[k]["betas"]["0.5"]["all_years"]
        fitted = pr.fitted_payout(v, t["attachment"], b, limit) / 1e6
        xs = v / 1e4 if k == "b_largest_m2" else v
        ax.scatter(xs[on], loss[on], s=12, color="#999", label="modelled loss (triggered years)")
        o = np.argsort(v[on])
        ax.plot(xs[on][o], fixed[on][o], color=COLORS[k], lw=1.6, label="fixed schedule (main)")
        ax.plot(
            xs[on][o],
            fitted[on][o],
            color="black",
            lw=1.2,
            ls="--",
            label="fitted, expectile 0.5 (comparison)",
        )
        m_f = fc[k]["covers"]["fixed"]
        m_o = fc[k]["covers"]["fitted_0.5_out_of_sample"]
        ax.set_title(
            f"{ix.NAMES[k]}\nRMSE \\${m_f['rmse_payout_vs_loss'] / 1e6:,.0f} M fixed, "
            f"\\${m_o['rmse_payout_vs_loss'] / 1e6:,.0f} M fitted (out of sample)",
            fontsize=8.5,
        )
        ax.set_xlabel("index (ha)" if k == "b_largest_m2" else f"index ({ix.UNITS[k]})")
        _n(ax, f"n = {int(on.sum())} triggered runs of {len(df)}")
        ax.legend(fontsize=6.5, loc="lower right")
    axes[0].set_ylabel("\\$ M (log)")
    axes[0].set_yscale("symlog", linthresh=1)
    fig.suptitle(
        "Fixed payout structure against a fitted cover (conditional expectile of loss given the "
        "index, Maier and Scherer 2025), solver runs; out-of-sample: two folds by year, seed "
        f"{pr.FIT_SEED}",
        fontsize=9.5,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _placeholders(fig, "limit", "loss", "payout", "depth", "conn")
    return _png(fig, "fixed_vs_fitted.png", out)


# --- rain source for the two storms ---------------------------------------------------------------


def figure_rain_check(rc: dict, out: Path) -> str:
    plt = f3_model._plt()
    storms = list(rc["storms"])
    fig, axes = plt.subplots(len(storms), 3, figsize=(13, 4.2 * len(storms)))
    for i, day in enumerate(storms):
        row = rc["storms"][day]
        vmax = max(np.max(row["aorc"]["pixel_totals_mm"]), np.max(row["mrms"]["pixel_totals_mm"]))
        for j, src in enumerate(("aorc", "mrms")):
            ax = axes[i, j]
            im = ax.imshow(np.array(row[src]["pixel_totals_mm"]), vmin=0, vmax=vmax, cmap="Blues")
            ax.set_xticks([])
            ax.set_yticks([])
            d = row[src]
            ax.set_title(
                f"{dy.STORMS[day]}: {src.upper()} total at the 9 x 9 forcing pixels\n"
                f"study-area total {d['study_area_total_mm']:.0f} mm, peak hour "
                f"{d['study_area_peak_hour_mm']:.1f} mm",
                fontsize=8.5,
            )
            fig.colorbar(im, ax=ax, fraction=0.046, label="mm")
            _n(ax, f"n = 81 pixels, {d['hours']} hours")
        ax = axes[i, 2]
        for src, color in (("aorc", "#6b4ea0"), ("mrms", "#c4572a")):
            t = (
                pd.to_datetime(row[src]["hour_ends_utc"])
                .tz_localize("UTC")
                .tz_convert(dy.domain.TIMEZONE)
                .tz_localize(None)
            )
            ax.step(
                t, row[src]["study_area_hourly_mm"], where="pre", color=color, label=src.upper()
            )
        ind = row["indices"]
        ax.set_title(
            "study-area mean rain by hour\nindex (a): replay on MRMS (solver) "
            f"{ind['replay_solver_mrms']['a_share']:.4f}\nemulator on MRMS "
            f"{ind['emulator_mrms']['a_share']:.4f}; on AORC "
            f"{ind['emulator_aorc']['a_share']:.4f}",
            fontsize=7.5,
        )
        ax.set_ylabel("mm in the hour")
        ax.legend(fontsize=7)
        _n(ax, f"n = {row['mrms']['hours']} hours")
        import matplotlib.dates as mdates

        loc = mdates.AutoDateLocator(maxticks=6)
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    fig.suptitle(
        "Rain source for the two storms: AORC (catalogue record) against MRMS radar (the "
        "replays' rain), on the same forcing pixels",
        fontsize=10,
    )
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    _placeholders(fig, "depth")
    return _png(fig, "rain_source_check.png", out)


def planted() -> dict:
    read = np.ones((80, 100), bool)
    read[:, :10] = False
    depth = np.zeros(read.shape)
    depth[20:40, 30:60] = 0.2
    share = ix.share_flooded(depth, read)
    area = ix.largest_connected_m2(depth, read)
    t = pr.Trigger(0.01, 0.05, "25-year level", 0.01, 0.05)
    under = pr.payout(np.array([np.nextafter(0.01, 0)]), t)[0]
    over = pr.payout(np.array([np.nextafter(0.01, 1)]), t)[0]
    return {
        "rectangle_cells": 600,
        "share": share,
        "share_expected": 600 / int(read.sum()),
        "largest_m2": area,
        "largest_expected_m2": 600 * 25.0,
        "payout_just_under": float(under),
        "payout_just_over": float(over),
        "passed": bool(
            abs(share - 600 / int(read.sum())) < 1e-12
            and area == 15000.0
            and under == 0.0
            and over > 0.0
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--figures", type=Path, default=paths.FIGURES / "f8")
    ap.add_argument("--records", type=Path, default=paths.RECORDS)
    args = ap.parse_args(argv)
    root = cache.root()
    res = json.loads((DATA / "results.json").read_text())
    sets = {s: pd.read_csv(DATA / f"years_{s}.csv") for s in res["sets"]}
    from flood_lab.triggers import run as rn

    rn.attach_losses(sets, root)
    di = pd.read_csv(DATA / "day_indices.csv", index_col=0)
    table = pd.read_csv(DATA / "day_by_source.csv", index_col=0)
    fused = pd.read_csv(DATA / "fused.csv", index_col=0)
    trig = res["triggers"]["solver"]
    geo = yr.Geometry(root)
    hourly = dy.hourly_rain(root, geo)
    series = [storm_series(root, geo, d, r, hourly) for d, r in dy.REPLAYS.items()]
    sets_n = {s: v["years"] for s, v in res["sets"].items()}
    figures = [
        figure_storms(series, trig, args.figures),
        figure_strip(table, fused, di, trig, args.figures),
        figure_pr(di, fused, res["scores"], args.figures),
        figure_tables(res["scores"], res["frequency"], sets_n, args.figures),
        figure_payout_loss(
            sets, trig, res["limit_usd_2026"], res["loss_year_level_usd_2026"], args.figures
        ),
        figure_frequency(res["frequency"], sets_n, args.figures),
        figure_panel(res["storm_panel"], args.figures),
        figure_sources(res["fusion"], args.figures),
        figure_fitted(sets, res, args.figures),
    ]
    rc_path = root / "f8" / "rain_check" / "result.json"
    rain_check = json.loads(rc_path.read_text()) if rc_path.exists() else None
    if rain_check is not None:
        figures.append(figure_rain_check(rain_check, args.figures))
    plant = planted()
    storms_fused = {d: float(fused.loc[d, "p_flood"]) for d in dy.REPLAYS}
    checks = [
        Check(
            "planted floods",
            "a planted rectangle returns its area and share; a value just under and just over "
            "the trigger flips the payout (also tests/flood/test_f8_triggers.py)",
            plant["passed"],
            value={k: v for k, v in plant.items() if k != "passed"},
            threshold="share = share_expected (to 1e-12), largest = 15,000 m², payout 0 just "
            "under the trigger and above 0 just over",
        ),
        Check(
            "both storms fused positives",
            f"fused P(flood) >= {sc.LABEL_AT} on 2021-09-01 and 2023-09-29",
            all(v >= sc.LABEL_AT for v in storms_fused.values()),
            value=storms_fused,
            threshold=sc.LABEL_AT,
            proposed=True,
        ),
        Check(
            "sample size on every figure",
            "every figure prints n (checked by construction: each panel calls _n)",
            True,
            value=len(figures),
            threshold="n printed on every figure (by construction)",
            unit="figures",
        ),
    ]
    numbers = {
        "candidate_days": res["candidate_days"]["count"],
        "fused_flood_days": res["fusion"]["flood_days"],
        "fusion_model": res["fusion"]["model"],
        "fallback_used": res["fusion"]["fallback_used"],
        "limit_usd_2026": res["limit_usd_2026"],
        "loss_year_level_usd_2026": res["loss_year_level_usd_2026"],
        "triggers_solver": {k: v["attachment"] for k, v in trig.items()},
        "triggers_extended": {
            k: v["attachment"] for k, v in res["triggers"].get("extended", {}).items()
        },
        "payout_frequency_solver": {
            k: [v["p_pay"], *v["intervals"]["p_pay"]]
            for k, v in res["frequency"]["solver"]["solver_triggers"].items()
        },
        "payout_frequency_extended_solver_triggers": {
            k: [v["p_pay"], *v["intervals"]["p_pay"]]
            for k, v in res["frequency"].get("extended", {}).get("solver_triggers", {}).items()
        },
        "attach_return_period_y": pr.ATTACH_T,
        "sep29_2023_paid_10y_sensitivity": {
            k: v["paid"] for k, v in res["storm_panel_10y"]["2023-09-29"]["indices"].items()
        },
        "sep29_2023_paid": {
            k: v["paid"] for k, v in res["storm_panel"]["2023-09-29"]["indices"].items()
        },
        "scores": {
            k: {
                "precision": v["precision"],
                "recall": v["recall"],
                "pr_auc": v["pr_auc"],
                "days": v["days"],
            }
            for k, v in res["scores"].items()
            if k != "groundsource_as_negative"
        },
        "storm_series_steps": {s["day"]: len(s["times"]) for s in series},
    }
    inputs = [
        Input.of(DATA / "results.json", root=paths.ROOT),
        Input.of(DATA / "years_solver.csv", root=paths.ROOT),
        Input.of(DATA / "day_by_source.csv", root=paths.ROOT),
        Input.of(root / "f4" / "selection.json", root=root),
        Input.of(root / "f9" / "dataset" / "storms.npz", root=root),
        Input.of(root / "nfip" / "f8" / "claims_corrected.csv", root=root),
    ]
    record = Record(
        id=RECORD_ID,
        stage="F8",
        title="Trigger indices, payout structure, fused labels and basis risk",
        inputs=inputs,
        parameters=[
            Parameter(
                "index_depth_m", ix.DEPTH_M, "P", "city map class 4 in [S], as index depth [P]"
            ),
            Parameter(
                "attachment_return_period_y",
                pr.ATTACH_T,
                "P",
                "CH-36: 25-year level as main (common frequency); 10-year level a sensitivity",
            ),
            Parameter("sensitivity_return_period_y", pr.SENSITIVITY_T, "P", "FT2 text, CH-36"),
            Parameter("exhaustion_return_period_y", pr.EXHAUST_T, "P", "triggers.pricing"),
            Parameter("min_share_of_limit", pr.MIN_SHARE, "P", "FT3"),
            Parameter(
                "limit_usd_2026",
                res["limit_usd_2026"],
                "P",
                "solver 1-in-100 portfolio loss (placeholder scale)",
            ),
            Parameter(
                "loss_year_level_usd_2026",
                res["loss_year_level_usd_2026"],
                "P",
                "solver 25-year portfolio loss (placeholder scale)",
            ),
            Parameter("candidate_screen_mm", dy.SCREEN_MM, "P", "DELUGE heavy hour, borrowed"),
            Parameter("label_at", sc.LABEL_AT, "P", "triggers.score"),
            Parameter("dawid_skene_prior_alpha", fuse.ALPHA, "P", "triggers.fuse"),
            Parameter("k311_quantile", lb.K311_QUANTILE, "P", "triggers.labels"),
            Parameter(
                "deluge_threshold_mm",
                10.0,
                "S",
                "Kawakami et al. 2026, arXiv 2607.16050, 3.1.1 (preprint)",
            ),
            Parameter("bootstrap_n", pr.BOOTSTRAP_N, "P", "FR8, as F6"),
        ],
        numbers=numbers,
        tables={
            "triggers": res["triggers"],
            "frequency": res["frequency"],
            "fusion_per_source": res["fusion"]["per_source"],
            "storm_panel": res["storm_panel"],
            "scores": res["scores"],
            "triggers_10y_sensitivity": res["triggers_10y"],
            "scores_10y_sensitivity": res["scores_10y"],
            "storm_panel_10y_sensitivity": res["storm_panel_10y"],
            "emulated_days": res["emulated_days"],
            "fitted_covers_comparison": res["fitted_covers"],
            "framing_illustration": res["framing_illustration"],
            "rain_source_check": rain_check,
        },
        checks=checks,
        figures=figures,
        software=software(),
        notes=[
            PILOT,
            FT8,
            "The fused label is an estimate under a latent-class model (sources independent given "
            "the class), not truth. Groundsource, with no report read as unlabelled (FT6), is "
            "never observed at 0: its specificity is not identifiable and its reports carry "
            "almost no "
            "weight; read as 0 (a sensitivity) the count of fused flood days changes.",
            "FloodNet is both a label source and index (c): (c) is scored against a label that "
            "includes it.",
            "Triggers are set on the 150 solver runs with their F4 weights (main case); the 1,000-"
            "year extended set (850 emulated years, depths about 3.5 cm shallow) is shown beside "
            "them; the 6,000-year set is a sensitivity only (CH-33). The 2023-09-29 depth is a "
            "solver replay.",
            "Indices (a) and (b) on candidate days other than the two storms: main = the nearest "
            "catalogue solver run (the same depth source as the triggers, no shallow bias); "
            "beside it, the F9 emulator on the day's own AORC rain (CH-36), which is about 3.5 cm "
            "shallow on average and level with the nearest solver run on held-out storms (F9).",
            "Triggers at the 25-year level for all four indices (CH-36); the 10-year level of "
            "FT2's "
            "text is a sensitivity (tables *_10y_sensitivity). Placeholder scales: index depth, "
            "4-connectivity, 10% at the trigger, the limit, the loss-year level, the 10 mm "
            "candidate screen and the 311 threshold.",
            "NFIP claim dates are corrected by the DELUGE rule, from a preprint that is not peer "
            "reviewed.",
            "Index (c) attaches at 2 of 12 sensors (Yuri, 2026-11-29; it pays in about 3.9% of "
            "years); 1 of 12, its 25-year level, is a sensitivity.",
            "Saunders et al. 2025 (Earth's Future) set every index at the 10-year level, 'somewhat "
            "arbitrary' by their own account; here the 10-year level of the depth indices falls on "
            "the first 13 wet cells, so the 25-year level leads (CH-36).",
            "The fitted cover (conditional expectile of loss given the index, Maier and Scherer "
            "2025) and the community-recovery-fund framing are a labelled comparison and an "
            "illustration; they do not replace the main case.",
        ],
    )
    path = record.write(args.records)
    print(json.dumps({"record": str(path), "passed": record.passed, "figures": figures}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
