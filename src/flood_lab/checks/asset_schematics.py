"""Demo 1: coarse side views of the two asset classes, a substation and a building.

    uv run --extra flood --with matplotlib python -m flood_lab.checks.asset_schematics

Offline. Two elevations, each marked "schematic, not to scale; not the real site's layout":

* the lead substation as three subsystems (control house, switchgear on its base, transformers)
  with the Ida replay depth, the deepest catalogue depth, the out-of-service depth, the demo's
  raise as a ghost outline and the value shares (MISO-based, an assumption; equal thirds as the
  sensitivity);
* one worked example building (one the blind hand recomputation of F6 verified): ground,
  basement, first floor, the water at the wall, the dry threshold (BD-6), where the Hazus curve is
  read (BD-2, BD-3) and dry floodproofing as a ghost line.

No number is typed in the drawing code. ``spec`` reads every height, share, depth and threshold
from the committed data files and from constants in the code (``components``, ``measures``,
``catalogue``, ``benefit_cost``) and names each source in ``SOURCES``; ``flood_lab.page`` puts the
same spec on the page, so the drawing and the page cannot disagree. Box sizes, widths and
positions are drawing geometry, not data; only the heights of the lines and of the bottoms of the
boxes are data, and each carries its value as a label.

Writes PNG and SVG to ``docs/flood/figures/assets/`` and copies them to
``site/flood/figures/assets/``, where the page loads them (the gallery's own folder,
``site/flood/tests/figures/``, holds only the figures a record names). ``flood_lab.check_site``
fails when a copy differs. The files carry no timestamp, so a rerun on the same inputs rewrites
the same bytes.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from flood_lab import depth_scale, paths
from flood_lab.hazard import catalogue
from flood_lab.risk import building_depth, measures
from flood_lab.risk import component_shares as cshares
from flood_lab.risk import components as comp

REL = "docs/flood/figures/assets"
OUT = paths.ROOT / REL
#: where the page loads the figures from (below ``site/flood/``)
SITE_REL = "figures/assets"
SITE_OUT = paths.SITE / SITE_REL
NAMES = {"substation": "substation_schematic", "building": "building_schematic"}
FORMATS = ("png", "svg")
#: the worked example building is an ordinary one, chosen by a stated rule (Yuri, 2026-11-29,
#: second version): value route ``nsi``; in the loss sums; the most common occupancy and curve
#: among the wet buildings of the mechanism that carries most of the buildings' expected annual
#: loss (``site/flood/data/f6/building_mechanisms.json``); a 1-in-100 wall depth within
#: ``EXAMPLE_DEPTH_BAND`` times the median of the buildings wet in that year; a first-floor
#: height within ``EXAMPLE_FFH_BAND`` of the class median; a 1-in-100 loss above zero; wet in at
#: least ``EXAMPLE_MIN_WET_RUNS`` runs; of these, the one nearest the median expected annual
#: loss of the wet buildings in the sums.
EXAMPLE_ROUTE = "nsi"
EXAMPLE_FFH_BAND = 0.2  # [P] relative to the class median
EXAMPLE_DEPTH_BAND = (0.8, 1.25)  # [P] times the median 1-in-100 wall depth of wet buildings
EXAMPLE_MIN_WET_RUNS = 5  # [P]
MECHANISMS_FILE = Path("site") / "flood" / "data" / "f6" / "building_mechanisms.json"
EXAMPLE_RULE = (
    f"value route {EXAMPLE_ROUTE} (a sourced value); in the loss sums; the most common "
    "occupancy and curve among the wet buildings of the mechanism that carries most of the "
    "buildings' expected annual loss; 1-in-100 wall depth within "
    f"{EXAMPLE_DEPTH_BAND[0]:g} to {EXAMPLE_DEPTH_BAND[1]:g} times the median of the buildings "
    "wet in that year; first-floor height within "
    f"{100 * EXAMPLE_FFH_BAND:.0f}% of the class median; 1-in-100 loss above zero; wet in at "
    f"least {EXAMPLE_MIN_WET_RUNS} catalogue runs; of these, the one nearest the median "
    "expected annual loss of wet buildings in the sums"
)
STAMP = "schematic, not to scale; not the real site's layout"
FT = 0.3048
CURVES = Path("src") / "flood_lab" / "curves" / "curves.yaml"

#: where each drawn number comes from (the page shows these beside the figures)
SOURCES = {
    "substation": {
        "site": "site/flood/data/f7/metrics.json: lead.id, the lead-asset rule",
        "component heights": "flood_lab.risk.components (_HEIGHTS, SWITCHGEAR_HEIGHT_M), "
        "as written to site/flood/data/fa/components.csv",
        "value shares": "site/flood/data/fa/components.csv (MISO-based, main; equal thirds, "
        "sensitivity), derived by flood_lab.risk.component_shares",
        "Ida replay depth": "site/flood/data/f7/metrics.json: lead.ida_lead_depth_m",
        "deepest catalogue depth": "site/flood/data/f7/metrics.json: "
        "lead.catalogue_max_lead_depth_m",
        "out-of-service depth": "site/flood/data/f7/metrics.json: outage_threshold "
        "(benefit_cost.FUNCTIONAL_DEPTH_M + OUT_MARGIN_M)",
        "raise": "flood_lab.risk.measures.FM1_HEIGHTS_M, the largest (the demo's question)",
    },
    "building": {
        "building": "chosen by the rule in asset_schematics.EXAMPLE_RULE from "
        "site/flood/data/f6/buildings.csv, exposures.csv and building_mechanisms.json",
        "first-floor height, basement, value, curve": "site/flood/data/exposures.csv",
        "water at the wall, 1 in 100": "site/flood/data/f6/buildings.csv: depth_100y_point",
        "dry threshold (BD-6)": "flood_lab.hazard.catalogue.WET_M (= f6 metrics dry_threshold_m)",
        "curve's lowest point (BD-3)": "src/flood_lab/curves/curves.yaml, the curve's first point",
        "where the curve is read": "flood_lab.risk.building_depth.curve_depth (BD-1 to BD-5)",
        "dry floodproofing": "flood_lab.risk.measures.FM8_HEIGHT_M (FM8, main case)",
    },
}


# --- the numbers --------------------------------------------------------------------------------


def _curve(root: Path, curve_id: str) -> dict[str, Any]:
    import yaml

    with open(root / CURVES, encoding="utf-8") as f:
        curves = yaml.safe_load(f)
    return next(c for c in curves["building_curves"] if c["id"] == curve_id)


def substation_spec(root: Path = paths.ROOT) -> dict[str, Any]:
    data = root / "site" / "flood" / "data"
    f7 = json.loads((data / "f7" / "metrics.json").read_text())
    rows = pd.read_csv(data / "fa" / "components.csv")
    lead = f7["lead"]["id"]
    main = rows[rows.shares == comp.MAIN_SHARES].set_index("component")
    equal = rows[rows.shares == "equal"].set_index("component")
    components = []
    for c in comp.COMPONENTS:
        r = main.loc[c.name]
        if abs(float(r["height_m"]) - c.height_m) > 1e-9 or abs(r["share"] - c.share) > 1e-9:
            raise ValueError(f"fa/components.csv disagrees with components.py for {c.name}")
        components.append(
            {
                "name": c.name,
                "label": c.label,
                "height_m": c.height_m,
                "height_tag": c.height_tag,
                "share": float(r["share"]),
                "share_equal": float(equal.loc[c.name, "share"]),
                "value_mid_usd_2026": float(r["value_usd_2026"]),
            }
        )
    out = f7["outage_threshold"]
    return {
        "site": lead,
        "name": f7["site_names"][lead],
        "components": components,
        "share_label": cshares.ASSUMPTION_LABEL,
        "ida_depth_m": f7["lead"]["ida_lead_depth_m"][lead],
        "max_depth_m": f7["lead"]["catalogue_max_lead_depth_m"][lead],
        "outage_depth_m": out["outage_depth_m"],
        "functional_depth_ft": out["functional_depth_m"] / FT,
        "out_margin_ft": out["out_margin_m"] / FT,
        "raise_m": max(measures.FM1_HEIGHTS_M),
        "switchgear_height_ft": comp.SWITCHGEAR_HEIGHT_FT,
        "catalogue": {"runs": f7["catalogue"]["runs"], "M": f7["catalogue"]["M"]},
    }


def select_example(root: Path = paths.ROOT) -> dict[str, Any]:
    """The worked example building by ``EXAMPLE_RULE``; its id, the candidates and the class."""
    data = root / "site" / "flood" / "data"
    mech = json.loads((root / MECHANISMS_FILE).read_text())
    dominant = max(mech["mechanisms"], key=lambda k: mech["mechanisms"][k]["share"])
    b = pd.read_csv(data / "f6" / "buildings.csv")
    x = pd.read_csv(data / "exposures.csv", low_memory=False).set_index("LocNumber")
    b = b.join(x[["route", "occupancy"]], on="LocNumber")
    in_sums = b[b.failure.isna() & b.curve_id.notna()]
    wet = in_sums[in_sums.eal_event_table > 0]
    median_eal = float(wet.eal_event_table.median())
    wet100 = in_sums[in_sums.depth_100y_point >= catalogue.WET_M]
    median_d100 = float(wet100.depth_100y_point.median())
    lowest = {c: float(_curve(root, c)["points"][0][0]) for c in wet.curve_id.unique()}
    on_curve = wet.depth_100y_point - wet.ffh_m >= wet.curve_id.map(lowest)
    member = {
        "curve_no_basement": (wet.basement == "N"),
        "curve_basement": (wet.basement == "Y") & on_curve,
        "bd3_floor": (wet.basement == "Y") & ~on_curve,
    }[dominant]
    dom = wet[member & (wet.route == EXAMPLE_ROUTE)]
    occupancy, curve_id = dom.groupby(["occupancy", "curve_id"]).size().idxmax()
    cls = dom[(dom.occupancy == occupancy) & (dom.curve_id == curve_id)]
    ffh_median = float(cls.ffh_m.median())
    lo, hi = (f * median_d100 for f in EXAMPLE_DEPTH_BAND)
    c = cls[
        ((cls.ffh_m - ffh_median).abs() <= EXAMPLE_FFH_BAND * ffh_median)
        & cls.depth_100y_point.between(lo, hi)
        & (cls.loss_100y_point > 0)
        & (cls.runs_read >= EXAMPLE_MIN_WET_RUNS)
    ]
    if c.empty:
        raise ValueError("no building meets the example rule")
    pick = c.assign(gap=(c.eal_event_table - median_eal).abs()).sort_values(["gap", "LocNumber"])
    return {
        "id": str(pick.LocNumber.iloc[0]),
        "candidates": len(c),
        "mechanism": dominant,
        "mechanism_label": mech["mechanisms"][dominant]["label"],
        "mechanism_share": mech["mechanisms"][dominant]["share"],
        "class_occupancy": str(occupancy),
        "class_curve": str(curve_id),
        "class_buildings": len(cls),
        "class_ffh_median_m": ffh_median,
        "wet_buildings": len(wet),
        "median_wet_eal_usd": median_eal,
        "median_wet_depth_100y_m": median_d100,
        "depth_band_m": [lo, hi],
        "rule": EXAMPLE_RULE,
    }


def building_spec(root: Path = paths.ROOT) -> dict[str, Any]:
    data = root / "site" / "flood" / "data"
    f6 = json.loads((data / "f6" / "metrics.json").read_text())
    selection = select_example(root)
    loc = selection["id"]
    b = pd.read_csv(data / "f6" / "buildings.csv").set_index("LocNumber").loc[loc]
    x = pd.read_csv(data / "exposures.csv", low_memory=False).set_index("LocNumber").loc[loc]
    if abs(f6["dry_threshold_m"] - catalogue.WET_M) > 1e-12:
        raise ValueError("F6's dry threshold is not catalogue.WET_M")
    curve = _curve(root, str(x["curve_id"]))
    points = [(float(d), float(r)) for d, r in curve["points"]]
    lowest, highest = points[0][0], points[-1][0]
    depth = float(b["depth_100y_point"])
    at, case = building_depth.curve_depth(
        [depth], [float(x["ffh_m"])], [str(x["basement"])], lowest, highest
    )
    read_at = None if pd.isna(at[0]) else float(at[0])
    ratio = None
    if read_at is not None:
        import numpy as np

        ratio = float(np.interp(read_at, [p[0] for p in points], [p[1] for p in points]))
    return {
        "id": loc,
        "selection": selection,
        "route": str(x["route"]),
        "occupancy": str(x["occupancy"]),
        "storeys": int(x["storeys"]),
        "ffh_m": float(x["ffh_m"]),
        "ffh_source": str(x["ffh_source"]),
        "basement": str(x["basement"]),
        "value_mid_usd_2026": float(x["value_mid_usd_2026"]),
        "value_tag": str(x["value_tag"]),
        "value_substitute": bool(x["value_substitute"]),
        "value_source": str(x["value_source"]),
        "curve_id": str(x["curve_id"]),
        "curve_source": str(curve["source"]).split(", ")[-1],
        "curve_note": str(curve["note"]).split("(")[-1].rstrip(")"),
        "curve_lowest_m": lowest,
        "curve_lowest_ft": lowest / FT,
        "ratio_at_lowest": points[0][1],
        "eal_usd": float(b["eal_event_table"]),
        "depth_100y_m": depth,
        "loss_100y_usd": float(b["loss_100y_point"]),
        "depth_500y_m": float(b["depth_500y_point"]),
        "loss_500y_usd": float(b["loss_500y_point"]),
        "runs_read": int(b["runs_read"]),
        "runs": int(b["runs_read"] + b["runs_no_loss"] + b["runs_failed"]),
        "depth_above_floor_m": depth - float(x["ffh_m"]),
        "read_at_m": read_at,
        "ratio_100y": ratio,
        "case": building_depth.Case(int(case[0])).name,
        "dry_threshold_m": catalogue.WET_M,
        "floodproof_m": measures.FM8_HEIGHT_M,
    }


def _m(v: float, d: int = 2) -> str:
    return f"{v:.{d}f} m".replace("-", "−")


def _ft(v: float) -> str:
    return f"{v:g} ft".replace("-", "−")


def captions(sub: dict[str, Any], bld: dict[str, Any]) -> dict[str, str]:
    shares = ", ".join(f"{c['label']} {100 * c['share']:.1f}%" for c in sub["components"])
    sg = next(c for c in sub["components"] if c["name"] == "switchgear")
    return {
        "substation": (
            f"{sub['name']} as three subsystems, in a side view. Switchgear on its "
            f"{sub['switchgear_height_ft']:g} ft ({_m(sg['height_m'], 4)}) base [S] (Hazus-MH "
            "2.1 Table 7.9, footnote 2); control house at ground level, damaged from 0 ft [S] (the "
            "same table); transformers at ground level [P]. Water: the Ida replay "
            f"({_m(sub['ida_depth_m'], 3)}) and the deepest of {sub['catalogue']['runs']} "
            f"catalogue storms ({_m(sub['max_depth_m'], 3)}), as lead depth [P]. Out of "
            f"service above {_m(sub['outage_depth_m'])} [S, caveated]. Ghost outline: the "
            f"{_m(sub['raise_m'], 1)} raise [P]. Value shares {shares} [P] "
            f"({sub['share_label']}); equal thirds as the "
            "sensitivity. Limit: schematic, not to scale; not the real site's layout; one depth "
            "for the whole site, and no sourced curve for any subsystem."
        ),
        "building": (
            f"Building {bld['id']} ({bld['occupancy']}, {bld['storeys']} "
            f"storey{'s' if bld['storeys'] != 1 else ''}, "
            f"{'a basement' if bld['basement'] == 'Y' else 'no basement'}), an ordinary building "
            f"chosen by a stated rule ({bld['selection']['candidates']} candidates), of the kind "
            "that carries most of the buildings' loss here: "
            f"{bld['selection']['mechanism_label']}, "
            f"{100 * bld['selection']['mechanism_share']:.1f}% of their expected annual loss. "
            f"First floor {_m(bld['ffh_m'])} above ground ({bld['ffh_source']}). Water at the wall "
            f"in the 1-in-100 year {_m(bld['depth_100y_m'], 3)} (the median of buildings wet in "
            f"that year is {_m(bld['selection']['median_wet_depth_100y_m'], 3)}), so the depth "
            f"above first floor is {_m(bld['depth_above_floor_m'])} (BD-2) and the Hazus curve "
            + (
                f"is read there, damage ratio {bld['ratio_100y']:.4f}. "
                if bld["read_at_m"] is not None
                else "is not read. "
            )
            + "A building with a basement whose water stays below the curve's start (−4 ft) is "
            "read at that point instead (BD-3, a placeholder rule [P]). Dry below "
            f"{bld['dry_threshold_m']:g} m (BD-6) [P]. Ghost line: dry floodproofing "
            f"{bld['floodproof_m']:g} m above the first floor [P] (FM8). Limit: schematic, not to "
            "scale (heights below 0.5 m are stretched); not the real site's layout."
        ),
    }


def spec(root: Path = paths.ROOT) -> dict[str, Any]:
    sub, bld = substation_spec(root), building_spec(root)
    return {
        "substation": sub,
        "building": bld,
        "sources": SOURCES,
        "captions": captions(sub, bld),
        "stamp": STAMP,
        "files": {k: {f: f"{SITE_REL}/{n}.{f}" for f in FORMATS} for k, n in NAMES.items()},
    }


# --- drawing ------------------------------------------------------------------------------------

# page tokens (site/flood/flood.css): ink, ink-2, mute, rules, the [P] tag colour, the outage red
INK, INK2, MUTE, RULE, WARN, BAD = "#0b0b0b", "#52514e", "#6f6d68", "#c3c2b7", "#b45309", "#b42318"
GROUND = "#8c7b62"
#: component colours as in the FA figures (``checks/fa_components.py``)
COMPONENT_COLOURS = {"control_house": "#2a78d6", "switchgear": "#eb6834", "transformers": "#1baf7a"}
FONT = 15
SMALL = 13


def _water(depth: float) -> str:
    return depth_scale.COLOURS[max(depth_scale.class_of(depth), 0)]


def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": FONT,
            "svg.hashsalt": "flood-asset-schematics",
            "svg.fonttype": "path",
        }
    )
    return plt


def _stamp(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=FONT + 3, fontweight="bold", color=INK, pad=26)
    ax.text(
        0,
        1.012,
        STAMP,
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=SMALL,
        color=WARN,
        style="italic",
    )
    ax.set_axis_off()


def _hline(ax, y, x0, x1, colour, label, side="right", dash="-", lw=2.0, dy=0.0, weight="normal"):
    ax.plot([x0, x1], [y, y], color=colour, lw=lw, ls=dash, solid_capstyle="butt", zorder=4)
    if label:
        x = x1 + 0.15 if side == "right" else x0 - 0.15
        ax.text(
            x,
            y + dy,
            label,
            ha="left" if side == "right" else "right",
            va="center",
            fontsize=FONT,
            color=colour if colour not in (RULE,) else INK2,
            fontweight=weight,
        )


def draw_substation(s: dict[str, Any]):
    from matplotlib.patches import Rectangle

    plt = _plt()
    fig, ax = plt.subplots(figsize=(11, 6.4))
    comps = {c["name"]: c for c in s["components"]}
    # drawing geometry (not data): x position, width and height of each subsystem's box; the box
    # bottoms are data (the component heights)
    boxes = {
        "control_house": (0.0, 2.3, 0.8),
        "switchgear": (3.0, 2.0, 0.45),
        "transformers": (5.8, 2.3, 0.7),
    }
    left, right = -0.4, 8.5
    xc, wc, hc = boxes["control_house"]
    top = max(comps[k]["height_m"] + h for k, (_, _, h) in boxes.items()) + s["raise_m"]
    deep, ida = s["max_depth_m"], s["ida_depth_m"]
    # ground and water up to the deepest catalogue depth
    ax.add_patch(Rectangle((left, -0.55), right - left, 0.55, color=GROUND, alpha=0.18, lw=0))
    ax.add_patch(
        Rectangle((left, 0), right - left, deep, color=_water(deep), alpha=0.22, lw=0, zorder=1)
    )
    ax.plot([left, right], [0, 0], color=GROUND, lw=3, zorder=5)
    for k, (x, w, h) in boxes.items():
        c = comps[k]
        y0 = c["height_m"]
        if y0 > 0:  # the base the equipment stands on
            ax.add_patch(
                Rectangle(
                    (x + 0.3, 0),
                    w - 0.6,
                    y0,
                    facecolor="#e7e5df",
                    edgecolor=INK2,
                    lw=1.2,
                    hatch="///",
                    zorder=2,
                )
            )
            ax.text(
                x + w / 2,
                y0 * 0.68,
                f"base {s['switchgear_height_ft']:g} ft ({_m(y0)}) [S]",
                ha="center",
                va="center",
                fontsize=SMALL,
                color=INK,
                zorder=6,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 2},
            )
        ax.add_patch(
            Rectangle(
                (x, y0),
                w,
                h,
                facecolor=COMPONENT_COLOURS[k],
                alpha=0.9,
                edgecolor=INK,
                lw=1.4,
                zorder=3,
            )
        )
        # ghost outline: the same box after the raise
        ax.add_patch(
            Rectangle(
                (x, y0 + s["raise_m"]),
                w,
                h,
                fill=False,
                edgecolor=INK2,
                lw=1.5,
                ls=(0, (4, 3)),
                zorder=3,
            )
        )
        # name and value share under the ground line
        ax.text(
            x + w / 2,
            -0.15,
            c["label"],
            ha="center",
            va="center",
            fontsize=FONT,
            color=INK,
            fontweight="bold",
            zorder=6,
        )
        ax.text(
            x + w / 2,
            -0.38,
            f"{100 * c['share']:.1f}% of value [P]",
            ha="center",
            va="center",
            fontsize=FONT,
            color=INK,
            zorder=6,
        )
    ax.text(
        xc + wc / 2,
        hc * 0.75,
        "damage from\n0 ft [S]",
        ha="center",
        va="center",
        fontsize=SMALL - 1,
        color="white",
        fontweight="bold",
        zorder=6,
    )
    # the raise arrow, left of the control house
    xr = xc - 0.25
    ax.annotate(
        "",
        xy=(xr, hc + s["raise_m"]),
        xytext=(xr, hc),
        arrowprops={"arrowstyle": "-|>", "color": INK2, "lw": 1.8},
    )
    ax.text(
        xr - 0.12,
        hc + s["raise_m"] * 0.55,
        f"raise {_m(s['raise_m'], 1)} [P]\ndashed: after\nthe raise",
        ha="right",
        va="center",
        fontsize=SMALL,
        color=INK2,
    )
    # depth lines: Ida (label left), deepest (label right), out of service (label right)
    _hline(
        ax,
        ida,
        left,
        right,
        _water(ida),
        f"Ida 2021 replay {_m(ida, 3)}",
        side="left",
        dash=(0, (5, 3)),
        dy=-0.04,
    )
    _hline(
        ax,
        deep,
        left,
        right,
        _water(deep),
        f"deepest of {s['catalogue']['runs']} storms {_m(deep, 3)}",
        dy=0.04,
    )
    _hline(
        ax,
        s["outage_depth_m"],
        left,
        right,
        BAD,
        f"out of service above {_m(s['outage_depth_m'])}\n[S, caveated]",
        dash=(0, (2, 2)),
        lw=1.8,
    )
    ax.text(
        left,
        -0.75,
        f"Value shares [P]: {s['share_label']}.\nSensitivity: equal thirds "
        f"({100 * s['components'][0]['share_equal']:.1f}% each).",
        fontsize=SMALL,
        color=WARN,
        va="top",
    )
    ax.set_xlim(left - 2.2, right + 0.1)
    ax.set_ylim(-1.15, top + 0.08)
    _stamp(ax, f"Substation: {s['name']} as three subsystems")
    return fig


def draw_building(b: dict[str, Any]):
    from matplotlib.patches import Polygon, Rectangle

    plt = _plt()
    fig, ax = plt.subplots(figsize=(11, 6.4))
    ffh, d, t, fp = b["ffh_m"], b["depth_100y_m"], b["dry_threshold_m"], b["floodproof_m"]
    lo_ft = _ft(b["curve_lowest_ft"])

    def y(v: float) -> float:
        """Heights are not to scale: the first half metre is stretched so that a few
        centimetres can be told apart; the order of every level is kept."""
        return 6.0 * v if v <= 0.5 else 3.0 + (v - 0.5) * 2.0

    # drawing geometry (not data): widths, the roof, the basement's depth
    x0, x1 = 0.9, 5.0
    left, right = -4.6, 11.0
    top = max(y(ffh + fp), y(d)) + 2.2
    base = -1.6 if b["basement"] == "Y" else 0.0
    ax.add_patch(Rectangle((left, -1.9), right - left, 1.9, color=GROUND, alpha=0.18, lw=0))
    ax.add_patch(Rectangle((x1, 0), right - x1, y(d), color=_water(d), alpha=0.35, lw=0, zorder=1))
    ax.plot([x1, right], [y(d), y(d)], color=depth_scale.COLOURS[2], lw=2.2, zorder=4)
    ax.plot([left, right], [0, 0], color=GROUND, lw=3, zorder=5)
    ax.text(left, -0.1, "ground", va="top", fontsize=SMALL, color=GROUND)
    ax.add_patch(
        Rectangle(
            (x0, min(base, 0)),
            x1 - x0,
            top - min(base, 0),
            facecolor="#f1f0ec",
            edgecolor=INK,
            lw=1.6,
            zorder=2,
        )
    )
    ax.add_patch(
        Polygon(
            [(x0 - 0.15, top), ((x0 + x1) / 2, top + 0.9), (x1 + 0.15, top)],
            closed=True,
            facecolor="#e1e0d9",
            edgecolor=INK,
            lw=1.6,
            zorder=2,
        )
    )
    if b["basement"] == "Y":
        ax.add_patch(
            Rectangle(
                (x0, base), x1 - x0, -base, facecolor="#e1e0d9", edgecolor=INK, lw=1.6, zorder=2
            )
        )
        ax.text(
            (x0 + x1) / 2,
            base / 2,
            "basement",
            ha="center",
            va="center",
            fontsize=FONT,
            color=INK2,
            zorder=6,
        )
    else:
        ax.text(
            (x0 + x1) / 2,
            -0.9,
            "no basement",
            ha="center",
            va="center",
            fontsize=FONT,
            color=INK2,
            zorder=6,
        )
    ax.plot([x0, x1], [y(ffh), y(ffh)], color=INK, lw=3.2, zorder=5)
    ax.text(
        x0 - 0.15,
        y(ffh),
        f"first floor {_m(ffh)} [S]",
        ha="right",
        va="center",
        fontsize=FONT,
        color=INK,
        fontweight="bold",
    )
    # where the curve starts: 4 ft below the first floor (below ground for a low floor)
    low_level = ffh + b["curve_lowest_m"]
    if low_level > 0:
        ax.plot([x0, x1], [y(low_level), y(low_level)], color=INK2, lw=1.8, ls=(0, (2, 2)))
        ax.text(
            (x0 + x1) / 2,
            y(low_level) + 0.07,
            f"Hazus curve starts ({lo_ft})",
            ha="center",
            va="bottom",
            fontsize=SMALL,
            color=INK2,
            zorder=6,
        )
    # the dry threshold (left of the house)
    ax.plot([x0 - 1.2, x0], [y(t), y(t)], color=WARN, lw=1.8, ls=(0, (3, 2)), zorder=6)
    ax.text(
        x0 - 1.3,
        y(t),
        f"dry below {_m(t)} (BD-6) [P]",
        ha="right",
        va="center",
        fontsize=SMALL,
        color=WARN,
    )
    # dry floodproofing: sealed from the first floor up to H above it (FM8), a ghost line
    xg = x1 + 0.08
    ax.plot(
        [xg, xg], [y(ffh), y(ffh + fp)], color=INK2, lw=3.5, ls=(0, (1.5, 1.5)), alpha=0.6, zorder=5
    )
    ax.plot([xg, xg + 0.4], [y(ffh + fp), y(ffh + fp)], color=INK2, lw=1.4, ls=(0, (2, 2)))
    ax.text(
        xg + 0.5,
        y(ffh + fp),
        f"dry floodproofing, {_m(fp, 1)} above the first floor [P] (ghost)",
        va="center",
        fontsize=SMALL,
        color=INK2,
    )
    ax.text(
        x1 + 0.35,
        y(d) + 0.08,
        f"water at the wall, 1 in 100: {_m(d, 3)}",
        ha="left",
        va="bottom",
        fontsize=FONT,
        color=INK,
        fontweight="bold",
        zorder=6,
    )
    # where the curve is read (BD-2): depth above first floor
    xa = x1 + 0.35
    if b["case"] == "READ" and b["read_at_m"] == b["curve_lowest_m"]:
        read = (
            f"depth above first floor (BD-2): {_m(d)} − {_m(ffh)} = "
            f"{_m(b['depth_above_floor_m'])}\nbelow {lo_ft}, basement: read at {lo_ft} "
            f"(BD-3) [P], damage {100 * b['ratio_at_lowest']:g}% of value"
        )
    elif b["case"] == "READ":
        read = (
            f"depth above first floor (BD-2): {_m(d)} − {_m(ffh)} = "
            f"{_m(b['depth_above_floor_m'])}\nread on the Hazus curve: damage "
            f"{100 * b['ratio_100y']:.1f}% of value"
        )
    else:
        read = f"depth above first floor (BD-2): {_m(b['depth_above_floor_m'])}, {b['case']}"
    ax.text(xa, y(ffh + fp) + 0.6, read, va="bottom", fontsize=SMALL, color=INK, linespacing=1.4)
    ax.text(
        right,
        -1.8,
        "heights stretched below 0.5 m so that centimetres show",
        fontsize=SMALL - 1,
        color=MUTE,
        ha="right",
        va="bottom",
        style="italic",
    )
    ax.set_xlim(left - 0.1, right + 0.1)
    ax.set_ylim(-1.95, top + 1.0)
    _stamp(ax, f"Building {b['id']}: one worked example")
    return fig


def _save(fig, name: str) -> list[Path]:
    plt = _plt()
    written = []
    for fmt in FORMATS:
        buffer = io.BytesIO()
        meta = {"Software": None} if fmt == "png" else {"Date": None, "Creator": None}
        fig.savefig(
            buffer,
            format=fmt,
            dpi=110,
            metadata=meta,
            facecolor="white",
            bbox_inches="tight",
            pad_inches=0.15,
        )
        for folder in (OUT, SITE_OUT):
            path = folder / f"{name}.{fmt}"
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_suffix(f".{fmt}.part")
            part.write_bytes(buffer.getvalue())
            part.replace(path)
        written.append(OUT / f"{name}.{fmt}")
    plt.close(fig)
    return written


def main() -> int:
    s = spec()
    written = _save(draw_substation(s["substation"]), NAMES["substation"])
    written += _save(draw_building(s["building"]), NAMES["building"])
    for path in written:
        print(f"wrote {path.relative_to(paths.ROOT)} (copy in site/flood/{SITE_REL}/)")
    return 0


def copies_faults(root: Path = paths.ROOT) -> list[str]:
    """Each schematic exists in docs/ and its page copy has the same bytes."""
    found = []
    for name in NAMES.values():
        for fmt in FORMATS:
            original = root / REL / f"{name}.{fmt}"
            copy = root / "site" / "flood" / SITE_REL / f"{name}.{fmt}"
            if not original.is_file():
                found.append(f"missing: {REL}/{name}.{fmt} (run `just flood-assets-figures`)")
            elif not copy.is_file() or copy.read_bytes() != original.read_bytes():
                found.append(f"stale: site/flood/{SITE_REL}/{name}.{fmt} differs from {REL}")
    return found


if __name__ == "__main__":
    sys.exit(main())
