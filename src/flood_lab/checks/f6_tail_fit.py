"""F6 sensitivity figure: the empirical exceedance curve beside three GPD tails (CH-41).

    uv run --extra flood --with matplotlib python -m flood_lab.checks.f6_tail_fit

Offline. Reads ``site/flood/data/f6/tail_fit.json`` (written by
``python -m flood_lab.risk.tail_fit``) and draws ``docs/flood/figures/f6/tail_fit.png``. No
record: the sensitivity is not on the web page or in the gallery.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from flood_lab import paths
from flood_lab.checks import f3_model
from flood_lab.checks.f6_risk import BLUE, INK, INK2, ORANGE, PURPLE, _style, storms_text

DATA = paths.SITE / "data" / "f6" / "tail_fit.json"
COLOURS = (ORANGE, PURPLE, "#1baf7a")


def draw(result: dict, out: Path) -> Path:
    plt = f3_model._plt()
    figure, axis = plt.subplots(figsize=(10, 6))
    boot = result["bootstrap"]
    lo, hi = (int(100 * q) for q in boot["interval_quantiles"])
    band_t = [float(t) for t in boot["empirical_band_var_crc"]]
    band = np.array(list(boot["empirical_band_var_crc"].values())) / 1e6
    axis.fill_between(
        band_t,
        band[:, 0],
        band[:, 1],
        step="post",
        color=BLUE,
        alpha=0.15,
        lw=0,
        label=f"empirical, bootstrap {lo}–{hi}% (CRC VaR)",
    )
    pts = np.array(result["plot"]["points"])
    axis.plot(
        1 / pts[:, 1],
        pts[:, 0] / 1e6,
        "o",
        ms=3.5,
        color=BLUE,
        label="empirical, each run at 1 / P(L ≥ x) (tools)",
    )
    for colour, (key, fit) in zip(COLOURS, result["fits"].items(), strict=False):
        curve = np.array([c for c in fit["curve"] if c[1] is not None], float)
        axis.plot(
            curve[:, 0],
            curve[:, 1] / 1e6,
            "-",
            color=colour,
            lw=1.6,
            label=(
                f"GPD above u at {100 * float(key):g}% of years: {fit['runs_above']} runs, "
                f"ξ = {fit['shape']:.2f}"
            ),
        )
        axis.axhline(fit["u"] / 1e6, color=colour, lw=0.6, ls=":")
        ivs = boot["fits"][key]["crc"]["return_levels"]
        for t, iv in ivs.items():
            if iv is None:
                continue
            x = fit["return_levels"][t] / 1e6
            axis.errorbar(
                float(t) * (1 + 0.04 * (list(result["fits"]).index(key) - 1)),
                x,
                yerr=[[x - iv[0] / 1e6], [iv[1] / 1e6 - x]],
                color=colour,
                capsize=3,
                lw=1,
            )
    for t, e in result["empirical"].items():
        if e.get("var_crc") is not None:
            axis.plot(float(t), e["var_crc"] / 1e6, "s", ms=5, mfc="none", color=INK)
    axis.plot([], [], "s", ms=5, mfc="none", color=INK, label="empirical 1 in T, CRC VaR")
    axis.set_xscale("log")
    axis.set_xlim(5, 1200)
    top = max(
        float(pts[:, 0].max()),
        *(fit["return_levels"]["1000"] or 0 for fit in result["fits"].values()),
    )
    axis.set_ylim(0, 1.15 * top / 1e6)
    axis.set_xlabel("Return period, years (log)")
    axis.set_ylabel("Annual portfolio loss, million 2026 USD")
    cat = result["catalogue"]
    axis.set_title(
        "Sensitivity (CH-41): GPD tails beside the empirical exceedance curve; the empirical "
        f"figures stay the main result\n{storms_text(cat['runs'], int(cat['M_synthetic_years']))};"
        f" bars: GPD {lo}–{hi}% at 100 and 500 y (CRC refits at the maximum)",
        fontsize=9,
        color=INK,
    )
    axis.text(
        0.99,
        0.02,
        "Limit: few runs above each threshold; losses are bounded by terrain and exposure.\n"
        "Method sensitivity, not a better estimate. Bars reaching above the axis are cut.",
        transform=axis.transAxes,
        ha="right",
        va="bottom",
        fontsize=7,
        color=INK2,
    )
    axis.legend(fontsize=7, frameon=False, loc="upper left")
    _style(axis)
    figure.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".png.part")
    figure.savefig(
        part, format="png", dpi=f3_model.DPI, metadata={"Software": None}, facecolor="white"
    )
    part.replace(out)
    plt.close(figure)
    return out


def main() -> int:
    result = json.loads(DATA.read_text(encoding="utf-8"))
    path = draw(result, paths.ROOT / result["plot"]["figure"])
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
