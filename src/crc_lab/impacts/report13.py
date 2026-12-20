# ruff: noqa: E501
"""Report 13: statewide hail v1, composite and measures (Stage S), generated from ``docs/reports/13-statewide.data.json``.

``python -m crc_lab.impacts.report13`` collects the data file from the statewide run's outputs (git-ignored):
``docs/reports/8-radar-hail-texas.data.json`` and ``data/assets/radar_r_texas/`` (``CRC_RADAR_AREA=texas
python -m crc_lab.radar.stage_r --quick``), ``data/assets/composite_texas/summary.json`` (``composite --area
texas``) and ``data/assets/measures_texas/summary.json`` (``measures --area texas``), set beside the published
northern data files of reports 10, 11 and 12; then renders the report from the data file alone, so every number
in it is read from that file. ``--render-only`` re-renders the report from the committed data file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

import pandas as pd

from lab_common.io import write_json_atomic, write_text_atomic

DATA = Path("docs/reports/13-statewide.data.json")
REPORT = Path("docs/reports/13-statewide.md")
RADAR_DATA = Path("docs/reports/8-radar-hail-texas.data.json")
RADAR = Path("data/assets/radar_r_texas")
COMPOSITE = Path("data/assets/composite_texas/summary.json")
MEASURES = Path("data/assets/measures_texas/summary.json")
#: R13 (night-conversion sensitivity): ``crc_lab.radar.night``, ``composite --night``, ``measures --night``
NIGHT_RADAR = RADAR / "night"
COMPOSITE_NIGHT = Path("data/assets/composite_texas_night/summary.json")
MEASURES_NIGHT = Path("data/assets/measures_texas_night/summary.json")
ASSETS = Path("data/assets/solar_tx.parquet")
PUBLISHED = {
    "report10": Path("docs/reports/10-hail-damage-v1.data.json"),
    "report11": Path("docs/reports/11-components.data.json"),
    "report12": Path("docs/reports/12-measures.data.json"),
}
NORTH_BANDS = ("B1", "B2", "B3")
REGIONS = ("north", "rest")
REGION_LABEL = {
    "north": "North (study area, bands B1-B3)",
    "rest": "Rest of Texas (W, S1-S3)",
    "state": "Texas",
}
WIND_NOTE = "Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds."


def region(band: str) -> str:
    return "north" if band in NORTH_BANDS else "rest"


def rel(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or not b:
        return None
    return abs(a / b - 1)


# --- collect ---------------------------------------------------------------------------------


def mix(day: float, night: float, f: float) -> float:
    """R13: the realistic case, a share f of events with the night conversion: (1 - f) day + f night
    (exact in expectation; ``crc_lab.radar.night.mix``)."""
    from crc_lab.radar.night import mix as _mix

    return _mix(day, night, f)


def night_block(
    r13: dict[str, Any],
    v1_day: dict[str, Any],
    v1_night: dict[str, Any],
    cs_day: dict[str, Any],
    cs_night: dict[str, Any],
    ms_day: dict[str, Any],
    ms_night: dict[str, Any],
) -> dict[str, Any]:
    """R13-c: v1 hail, composite and the measures' avoided loss by region under the daytime conversion (main),
    the night conversion for every event (lower bound) and the mix at f."""
    f = float(r13["f"]["value"])

    def trio(day: float, night: float) -> dict[str, float]:
        return {"day": day, "night": night, "mix": mix(day, night, f)}

    def regions(day: dict[str, float], night: dict[str, float]) -> dict[str, dict[str, float]]:
        return {k: trio(float(day[k]), float(night[k])) for k in ("state", "north", "rest")}

    def comp(s: dict[str, Any]) -> dict[str, float]:
        return {"state": s["portfolio"]["eal_usd"]} | {
            k: s["by_region"][k]["eal_usd"] for k in REGIONS
        }

    def avoided(m: dict[str, Any]) -> dict[str, float]:
        return {"state": m["avoided_eal_usd"]} | {
            k: m["by_region"][k]["avoided_eal_usd"] for k in REGIONS
        }

    night_m = {m["id"]: m for m in ms_night["measures"]}
    return {
        "f": r13["f"],
        "night_share": r13["night_share"],
        "comparison_wendt_jirak": r13.get("comparison_wendt_jirak"),
        "conversion_day": r13["conversion_day"],
        "conversion_night": r13["conversion_night"],
        "day_check": r13["day_check"],
        "cases": r13["cases"],
        "timings_s": r13["timings_s"],
        "built": r13["built"],
        "hail_v1": regions(_by_region(v1_day["cases"]["v1"]["by_band"]), _by_region(v1_night["cases"]["v1"]["by_band"])),
        "hail_v0": regions(_by_region(v1_day["v0"]["by_band"]), _by_region(v1_night["v0"]["by_band"])),
        "composite": regions(comp(cs_day), comp(cs_night)),
        "measures": [
            {"id": m["id"], "label": m["label"], "kind": m["kind"], "avoided_eal_usd": regions(avoided(m), avoided(night_m[m["id"]]))}
            for m in ms_day["measures"]
        ],
    }  # fmt: skip


def collect_night(
    root: Path, v1: dict[str, Any], cs: dict[str, Any], ms: dict[str, Any]
) -> dict[str, Any] | None:
    """R13 block from the night run's outputs, or None when they are not built."""
    paths = (
        NIGHT_RADAR / "r13.json",
        NIGHT_RADAR / "v1_loss.json",
        COMPOSITE_NIGHT,
        MEASURES_NIGHT,
    )
    if not all((root / p).exists() for p in paths):
        return None
    r13, v1n, csn, msn = (json.loads((root / p).read_text()) for p in paths)
    return night_block(r13, v1, v1n, cs, csn, ms, msn) | {"inputs": [str(p) for p in paths]}


def _by_region(by_band: dict[str, float]) -> dict[str, float]:
    out = dict.fromkeys(REGIONS, 0.0)
    for b, v in by_band.items():
        out[region(b)] += float(v)
    out["state"] = out["north"] + out["rest"]
    return out


def collect(root: Path) -> dict[str, Any]:
    r = json.loads((root / RADAR_DATA).read_text())
    v1 = json.loads((root / RADAR / "v1_loss.json").read_text())
    cs = json.loads((root / COMPOSITE).read_text())
    ms = json.loads((root / MEASURES).read_text())
    pub = {k: json.loads((root / p).read_text()) for k, p in PUBLISHED.items()}
    plants = pd.read_parquet(root / RADAR / "plant_loss_v1.parquet")
    where = pd.read_parquet(root / ASSETS, columns=["asset_id", "latitude", "longitude"])
    plants = plants.merge(where, on="asset_id", how="left")
    plants["region"] = plants["band"].map(region)

    # hail: v0 and every case of report 10 (the M cases are in measures), by region, against report 10
    r10 = pub["report10"]["loss"]
    hail = {"v0": _by_region(v1["v0"]["by_band"]) | {"published_north": r10["v0"]["eal_usd"]}}
    for name, c in v1["cases"].items():
        if name.startswith("M"):
            continue
        hail[name] = _by_region(c["by_band"]) | {
            "published_north": r10["cases"].get(name, {}).get("eal_usd")
        }
    for h in hail.values():
        h["north_relative_difference"] = rel(h["north"], h["published_north"])

    def plant_block(df: pd.DataFrame) -> dict[str, Any]:
        return {
            "plants": int(len(df)),
            "value_usd": float(df["value_usd"].sum()),
            "v0_eal_usd": float(df["v0_eal_usd"].sum()),
            "v1_eal_usd": float(df["v1_eal_usd"].sum()),
        }

    groups = {
        "region": {reg: plant_block(g) for reg, g in plants.groupby("region")}
        | {"state": plant_block(plants)},
        "region_mounting": {
            f"{reg}|{'tracker' if t else 'fixed'}": plant_block(g)
            for (reg, t), g in plants.groupby(["region", "tracker"])
        },
        "region_glass": {
            f"{reg}|{gl}": plant_block(g)
            for (reg, gl), g in plants.groupby(["region", "glass_class"])
        },
    }
    outside_north_of_31 = plants[(plants["region"] == "rest") & (plants["latitude"] >= 31.0)]

    # composite, against report 11
    r11 = pub["report11"]["portfolio"]
    composite = {
        "built": cs["built"],
        "wind_scope": cs.get("wind_scope"),
        "state": cs["portfolio"],
        "by_region": cs["by_region"],
        "by_band": cs["by_band"],
        "by_mounting": cs["by_mounting"],
        "by_glass": cs["by_glass"],
        "component_eal_usd": cs["component_eal_usd"],
        "hail_only_check": {
            k: cs["hail_only"][k] for k in ("stage_r_cap_v1_eal_usd", "v1_loss_json_v1_eal_usd")
        },
        "published_north": {
            "eal_usd": r11["eal_usd"],
            "by_hazard": r11["by_hazard"],
            "lost_revenue_eal_usd": r11["lost_revenue_eal_usd"],
        },
    }
    composite["north_relative_difference"] = rel(
        cs["by_region"]["north"]["eal_usd"], r11["eal_usd"]
    )

    # measures, against report 12
    pub12 = {m["id"]: m for m in pub["report12"]["measures"]}
    measures = []
    for m in ms["measures"]:
        p = pub12.get(m["id"], {})
        measures.append({
            "id": m["id"], "label": m["label"], "kind": m["kind"], "applies": m["applies"],
            "plants_applicable": m["plants_applicable"], "eal_base_usd": m["eal_base_usd"],
            "avoided_eal_usd": m["avoided_eal_usd"], "avoided_share_of_base": m["avoided_share_of_base"],
            "break_even_c_per_w_ac_7pct_20y": m["break_even_c_per_w_ac"]["7pct"]["20"],
            "plants_negative": m["plants_negative"],
            "by_region": {k: {x: v[x] for x in ("plants_applicable", "eal_base_usd", "avoided_eal_usd", "avoided_share_of_base", "plants_negative")} | {"break_even_c_per_w_ac_7pct_20y": v["break_even_c_per_w_ac"]["7pct"]["20"]} for k, v in m["by_region"].items()},
            "published_north_avoided_eal_usd": p.get("avoided_eal_usd"),
        })  # fmt: skip
        measures[-1]["north_relative_difference"] = rel(
            m["by_region"].get("north", {}).get("avoided_eal_usd"), p.get("avoided_eal_usd")
        )

    prof = r["hail_profile"]
    return {
        "built": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "label": "regional screening; reviewed by Yuri 2026-12-16",
        "inputs": {
            "radar_data": str(RADAR_DATA),
            "radar_built": r["built"],
            "v1_loss": str(RADAR / "v1_loss.json"),
            "v1_loss_built": v1["built"],
            "composite": str(COMPOSITE),
            "composite_built": cs["built"],
            "measures": str(MEASURES),
            "measures_built": ms["built"],
            "published": {k: str(p) for k, p in PUBLISHED.items()},
            "versions": v1["versions"],
        },  # fmt: skip
        "plants": groups["region"],
        "event_set": {k: r["event_set"][k] for k in ("domain", "synthetic_years", "mrms_years")},
        "loss_domain_boxes": r.get("loss_domain_boxes"),
        "bands": r["band_table"],
        "band_buffer_deg": r["bands"]["buffer_deg"],
        "profile": {
            "measure": prof["measure"],
            "years": prof["years"],
            "south": prof["by_longitude_south"],
            "far_west": prof["by_longitude_far_west"],
        },
        "outside_north_of_31": {
            "plants": int(len(outside_north_of_31)),
            "by_band": {
                str(k): int(v) for k, v in outside_north_of_31["band"].value_counts().items()
            },
            "lon_range": [
                float(outside_north_of_31["longitude"].min()),
                float(outside_north_of_31["longitude"].max()),
            ]
            if len(outside_north_of_31)
            else None,
            "lat_range": [
                float(outside_north_of_31["latitude"].min()),
                float(outside_north_of_31["latitude"].max()),
            ]
            if len(outside_north_of_31)
            else None,
        },  # fmt: skip
        "hail": hail,
        "hail_groups": groups,
        "composite": composite,
        "measures": measures,
        "measures_base": {
            k: ms["base"][k]
            for k in ("plants", "value_usd", "capacity_ac_mw", "eal_usd", "by_hazard")
        },
        "calibration": r["calibration"],
        "north_reproduction": r["north_reproduction"],
        "s_a_check": r["s_a_check"],
        "timings_s": r["timings_s"],
        "night": collect_night(root, v1, cs, ms),
    }


# --- render ----------------------------------------------------------------------------------


def night_short(n: dict[str, Any] | None) -> list[str]:
    """The R13 line of "In short" (none when the night run is not built)."""
    if not n:
        return []
    v, c = n["hail_v1"]["state"], n["composite"]["state"]
    return [
        f"- **Night conversion** (R13, §8, a sensitivity; the main case stays daytime, R-e): v1 statewide {money(v['day'])} by day, "
        f"{money(v['night'])} with the night fit on every event (lower bound), {money(v['mix'])} at the measured night share f = {n['f']['value']:.3f}; "
        f"composite {money(c['day'])}, {money(c['night'])}, {money(c['mix'])}."
    ]


def night_section(n: dict[str, Any] | None) -> list[str]:
    """§8, R13: the night-conversion sensitivity (lower bound and the mix at f)."""
    head = [
        "## 8. Sensitivity: the night conversion (R13; added after the review of 2026-12-16, reviewed and accepted by Yuri on 2026-12-18)",
        "",
    ]
    if not n:
        return head + [
            "Not run: the night run's outputs (`just r13-night`) were not found when this report was built.",
            "",
        ]
    f = n["f"]["value"]
    sh = n["night_share"]["boxes"]
    dc, nc = n["conversion_day"], n["conversion_night"]
    np_info = nc.get("night_pairs", {})
    chk = n["day_check"]

    def share_row(k: str, label: str) -> str:
        b = sh[k]
        return (
            f"| {label} | {b['days']:,} | {b['night_swaths']:,} of {b['swaths']:,} ({pct(b['share_swaths'])}) | "
            f"{b['night_pixels']:,} of {b['pixels']:,} ({pct(b['share_pixels'])}) | {pct(b['share_pixels_ge29'])} | {pct(b['share_pixels_ge51'])} | "
            f"{b['days_with_missing_hours']} / {b['days_without_daytime_file']} |"
        )

    def trio_row(label: str, t: dict[str, dict[str, float]]) -> str:
        return (
            f"| {label} | "
            + " | ".join(
                f"{money(t[k]['day'])} | {money(t[k]['night'])} | {money(t[k]['mix'])}"
                for k in ("state", "north", "rest")
            )
            + " |"
        )

    cols = "| {} | Texas, day | Texas, night | Texas, mix | North, day | North, night | North, mix | Rest, day | Rest, night | Rest, mix |"
    rule = "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    basis = n["f"]["basis"]
    used = sh[basis[0]]
    v1 = n["hail_v1"]["state"]
    return head + [
        "The main case keeps the daytime conversion for every hour (decision R-e), so reports 10-12 and the Risk and Methods tabs do not change. "
        "Here the statewide band event sets are run once more with the conversion fitted on the night pairs (report 7 §13.3) applied to every event: "
        "the same catalogue, libraries, seed, placements, MESH perturbations and probability levels u, only the conversion swapped "
        f"(`crc_lab.radar.night`, built {n['built'][:10]}). That is the lower bound \"all hail at night\" [I]. "
        "The realistic case is the mix (1 − f) × day + f × night, exact in expectation since each event would take one conversion or the other; "
        "f is the night share of significant swaths [I].",
        "",
        f"**f**: in the MRMS years with daytime files ({n['night_share']['period'][0]} to {n['night_share']['period'][1]}), a pixel-day with MESH >= 19 mm is a night pixel when its "
        "24-hour MESH (12-12 UTC) exceeds its daytime MESH (12:00-03:00 UTC), as the night pairs define it; a swath (8-connected, >= 4 pixels, cut to the box) "
        "is a night swath when its largest pixel is. Both are lower bounds on night hail (a pixel whose night peak stayed below its day peak counts as day).",
        "",
        "| Box | Days | Night swaths | Night pixel-days >= 19 mm | Night share >= 29 mm | Night share >= 51 mm | Days left out: missing hours / no daytime file |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        share_row("north", "North (study area, 31-36.5 N, 93.5-103.1 W)"),
        share_row("texas", "Texas (25.8-36.5 N, 93.5-106.65 W)"),
        "",
        f"Used: **f = {f:.3f}**, the statewide share of swaths ({used['night_swaths']:,} of {used['swaths']:,}) [I]: an event of the event set is one swath, "
        f"and the plants are statewide; the north (the calibration area) gives {pct(sh['north']['share_swaths'])} of swaths, and the pixel-day shares are "
        f"{pct(sh['texas']['share_pixels'])} statewide and {pct(sh['north']['share_pixels'])} in the north. "
        "Wendt & Jirak find about 40% of significant MESH at night [S] (report 7 §13.3); their window and definition differ from ours, which is a lower bound.",
        "",
        f"**Night fit beside the day fit** (size at MESH, mm, quantiles 0.1 / 0.25 / 0.5 / 0.75 / 0.9; day {dc['pairs']} pairs, night {nc['pairs']} pairs, "
        f"from {np_info.get('unit_days_with_night_mesh', '-')} unit-days with night MESH >= 19 mm and {np_info.get('unit_days_with_night_report', '-')} with a night report):",
        "",
        "| MESH, mm | Day (main, R-e) | Night (R13) |",
        "| ---: | --- | --- |",
        *[
            f"| {m} | {' / '.join(f'{x:g}' for x in dc['size_at_mesh'][m])} | {' / '.join(f'{x:g}' for x in nc['size_at_mesh'][m])} |"
            for m in dc["size_at_mesh"]
        ],
        "",
        f"With {nc['pairs']} night pairs the night fit is a check, not a replacement: it bounds the effect, it does not take the daytime conversion's place.",
        "",
        f"**Hail, composite and measures** (expected annual loss; mix at f = {f:.3f}). v1 statewide: {money(v1['day'])} by day, {money(v1['night'])} at night "
        f"({pct(v1['night'] / v1['day'] - 1) if v1['day'] else '-'}), {money(v1['mix'])} mixed.",
        "",
        cols.format("Quantity"),
        rule,
        trio_row("Hail v1", n["hail_v1"]),
        trio_row("Hail v0 (comparison)", n["hail_v0"]),
        trio_row("Composite (hail v1, wind [P], tornado [P])", n["composite"]),
        "",
        "Avoided loss of the measures (each on the same events, inside the composite):",
        "",
        cols.format("Measure"),
        rule,
        *[trio_row(f"{m['id']} ({m['kind']})", m["avoided_eal_usd"]) for m in n["measures"]],
        "",
        f"Check: the daytime conversion run again on bands {', '.join(chk['bands'])} ({chk['plants']} plants, {chk['plant_cases_compared']} plant-cases) gives the main run's "
        f"year losses exactly: {chk['year_losses_equal']} (largest relative EAL difference {sci(chk['max_relative_eal_difference'])}); the night run's band libraries equal the main run's. "
        f"Cases run at night: {len(n['cases'])} (v0, v1 and the measures' cases). Run time {sum(n['timings_s'].values()) / 60:.0f} min ("
        + ", ".join(f"{k} {v:,.0f} s" for k, v in n["timings_s"].items())
        + "). " + WIND_NOTE,
        "",
    ]  # fmt: skip


def money(x: float | None) -> str:
    if x is None:
        return "-"
    return f"{'−' if x < 0 else ''}${abs(x) / 1e6:,.1f} M"


def bn(x: float) -> str:
    return f"${x / 1e9:,.1f} B"


def pct(x: float | None, d: int = 1) -> str:
    return "-" if x is None else f"{100 * x:.{d}f}%"


def sci(x: float | None) -> str:
    if x is None:
        return "-"
    return "0" if x == 0 else f"{x:.1e}"


def render(d: dict[str, Any], data_path: Path) -> str:
    P, H, C, B = d["plants"], d["hail"], d["composite"], d["bands"]
    nr, cal, sa = d["north_reproduction"], d["calibration"], d["s_a_check"]
    v1, v0 = H["v1"], H["v0"]
    singles = [m for m in d["measures"] if m["kind"] == "single"]
    top = max(singles, key=lambda m: m["avoided_eal_usd"])
    south, north_nl = sa["south_no_lightning"], sa.get("north_no_lightning")
    north_main = sa.get("north_main")
    hz = ("hail", "wind", "tornado")
    rows_cases = [(k, v) for k, v in H.items()]
    max_case_diff = max((v["north_relative_difference"] or 0.0) for v in H.values())
    max_meas_diff = max((m["north_relative_difference"] or 0.0) for m in d["measures"])
    ow = d["outside_north_of_31"]
    w: list[str] = []
    w += [
        "# Report 13: statewide hail v1, composite and measures (Stage S)",
        "",
        f"Branch `hail/next` · **reviewed and accepted by Yuri on 2026-12-16**, built {d['built'][:10]} · **regional screening**. Every number is read from `{data_path}`, "
        "written by `python -m crc_lab.impacts.report13` from the statewide run's outputs (`CRC_RADAR_AREA=texas`; "
        f"`{d['inputs']['radar_data']}`, `{d['inputs']['v1_loss']}`, `{d['inputs']['composite']}`, `{d['inputs']['measures']}`) "
        "and the published data files of reports 10, 11 and 12. Plan: `docs/plan-statewide.md` (decisions S-a to S-e agreed by Yuri on 2026-12-16). "
        "Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. "
        "Wind and tornado curves are placeholders [P]. " + WIND_NOTE,
        "",
        "## In short",
        "",
        f"- **Plants**: {P['state']['plants']} ({bn(P['state']['value_usd'])}): the study area's {P['north']['plants']} ({bn(P['north']['value_usd'])}) "
        f"and {P['rest']['plants']} in the rest of Texas ({bn(P['rest']['value_usd'])}), each in exactly one of {len(B)} bands of longitude (§1).",
        f"- **Hail, radar event sets** (expected annual loss): v1 {money(v1['state'])} statewide (north {money(v1['north'])}, rest {money(v1['rest'])}); "
        f"v0 {money(v0['state'])} (north {money(v0['north'])}, rest {money(v0['rest'])}).",
        f"- **Composite** (hail v1, thunderstorm wind [P], tornado [P]): {money(C['state']['eal_usd'])} statewide, "
        f"north {money(C['by_region']['north']['eal_usd'])}, rest {money(C['by_region']['rest']['eal_usd'])}. Wind is convective only (S-c).",
        f"- **Measures**: the largest single one, {top['id']} ({top['label'][0].lower() + top['label'][1:]}), avoids {money(top['avoided_eal_usd'])} a year statewide "
        f"(north {money(top['by_region']['north']['avoided_eal_usd'])}, rest {money(top['by_region']['rest']['avoided_eal_usd'])}); all in §5.",
        f"- **The north is unchanged**: its {nr['plants']} plants keep their bands and event sets; largest relative difference from the study area's own run: per-plant v0 "
        f"{sci(nr.get('v0_max_relative_difference'))}, per-plant v1 {sci(nr.get('v1_plant_max_relative_difference'))}, a case's total {sci(nr.get('cases_max_relative_difference'))}; "
        f"against the published reports: cases {sci(max_case_diff)}, composite {sci(C['north_relative_difference'])}, measures {sci(max_meas_diff)} (§7).",
        f"- **S-a check** (not a refit): {south['hits']:,} southern pairs with MESH >= 19 mm and a report, no lightning rule; "
        f"{pct(south['share_at_or_below_conversion']['0.5'])} of their reports lie at or below the northern conversion's median "
        + (
            f"(northern pairs without lightning {pct(north_nl['share_at_or_below_conversion']['0.5'])}, "
            if north_nl
            else "("
        )
        + (
            f"with lightning {pct(north_main['share_at_or_below_conversion']['0.5'])})"
            if north_main
            else ")"
        )
        + " (§6).",
        *night_short(d.get("night")),
        "",
        "## 1. Bands (S-b)",
        "",
        f"The study area keeps its three bands (report 8 §5) with the same plants; the other plants take bands read from the MRMS profile "
        f"({d['profile']['measure']}, {d['profile']['years']:.2f} years), box means by 1 degree of longitude. Each band's swaths are those centred "
        f"in its core box + {d['band_buffer_deg']:g}° (clipped to the radar caches' box), transposed over the core box + 1°. Edges [P].",
        "",
        "| Band | Region | Core box (W, S, E, N) | Swath domain | MRMS rate in the core | Plants | Value | v0 EAL | v1 EAL | Edges |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
        *[
            f"| {b['band']} | {b['region']} | {', '.join(f'{x:g}' for x in b['core'])} | {', '.join(f'{x:g}' for x in b['domain'])} | "
            f"{b['rate_ge29_per_km2_year']:.3f} | {b['plants']} | {bn(b['value_usd'])} | {money(b['v0_eal_usd'])} | {money(b['v1_eal_usd'])} | {b['edges_tag']} |"
            for b in B
        ],
        f"| All | | | | | {sum(b['plants'] for b in B)} | {bn(sum(b['value_usd'] for b in B))} | {money(sum(b['v0_eal_usd'] for b in B))} | {money(sum(b['v1_eal_usd'] or 0 for b in B))} | |",
        "",
        f"Plants outside the study area north of 31 N: {ow['plants']} (all west of its edge at 103.1 W"
        + (
            f", {ow['lat_range'][0]:.2f}-{ow['lat_range'][1]:.2f} N, {-ow['lon_range'][1]:.2f}-{-ow['lon_range'][0]:.2f} W"
            if ow["lat_range"]
            else ""
        )
        + "): "
        + ", ".join(f"{v} in {k}" for k, v in sorted(ow["by_band"].items()))
        + ". None lies north of 36.5 N or east of 93.5 W.",
        "",
        f"Profile south of 31 N ({d['profile']['south']['lat'][0]:g}-{d['profile']['south']['lat'][1]:g} N) and in the far west "
        f"({d['profile']['far_west']['lat'][0]:g}-{d['profile']['far_west']['lat'][1]:g} N), pixels >= 29 mm per km² per year:",
        "",
        "| Longitude | "
        + " | ".join(
            f"{-x['lon_from']:g}-{-x['lon_to']:g} W" for x in d["profile"]["south"]["rows"]
        )
        + " |",
        "| --- | " + " | ".join("---:" for _ in d["profile"]["south"]["rows"]) + " |",
        "| South of 31 N | "
        + " | ".join(f"{x['rate']:.3f}" for x in d["profile"]["south"]["rows"])
        + " |",
        "| 31-32 N | "
        + " | ".join(
            next(
                (
                    f"{y['rate']:.3f}"
                    for y in d["profile"]["far_west"]["rows"]
                    if y["lon_from"] == x["lon_from"]
                ),
                "",
            )
            for x in d["profile"]["south"]["rows"]
        )
        + " |",
        "",
        "Box means take in the parts of each box outside Texas (Mexico, the Gulf, New Mexico), as the north's profile did; west of 104 W the radar "
        "beam is high over the mountains and part of the low rate may be coverage, not climate [I].",
        "",
        "## 2. Hail loss statewide: v0 and the v1 cases (S.3)",
        "",
        f"Each plant's loss on its band's event set ({d['event_set']['synthetic_years']:,} synthetic years, the same seed as the north's); "
        "north = bands B1-B3, rest = W and S1-S3. The study area's published figure (report 10) beside its part here.",
        "",
        "| Case | Texas | North | Rest | North, report 10 | Relative difference |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {k} | {money(v['state'])} | {money(v['north'])} | {money(v['rest'])} | {money(v['published_north'])} | {sci(v['north_relative_difference'])} |"
            for k, v in rows_cases
        ],
        "",
        "## 3. By region, mounting and glass",
        "",
        "| Region | Group | Plants | Value | v0 EAL | v1 EAL | v1 as % of value |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {k.split('|')[0]} | {k.split('|')[1]} | {g['plants']} | {bn(g['value_usd'])} | {money(g['v0_eal_usd'])} | {money(g['v1_eal_usd'])} | {pct(g['v1_eal_usd'] / g['value_usd'], 2)} |"
            for part in ("region_mounting", "region_glass")
            for k, g in sorted(d["hail_groups"][part].items())
        ],
        *[
            f"| {REGION_LABEL[k]} | all | {g['plants']} | {bn(g['value_usd'])} | {money(g['v0_eal_usd'])} | {money(g['v1_eal_usd'])} | {pct(g['v1_eal_usd'] / g['value_usd'], 2)} |"
            for k, g in d["hail_groups"]["region"].items()
        ],
        "",
        "## 4. Composite (Stage CA) statewide",
        "",
        "Hail v1 on modules, thunderstorm wind [P] on modules and racking, tornado [P] on every exposed component, each component capped at its value a year "
        "(report 11). The study area's plants keep the wind and tornado draws they have in report 11 (their seeds do not depend on the other plants); "
        "the others draw their own.",
        "",
        "| Region | Plants | Value | Hail | Thunderstorm wind [P], convective only | Tornado [P] | Composite EAL | 1-in-100, sum of plants | Lost revenue (separate) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {REGION_LABEL[k]} | {g['plants']} | {bn(g['value_usd'])} | "
            + " | ".join(money(g["by_hazard"][h]) for h in hz)
            + f" | {money(g['eal_usd'])} | {money(g['loss_1_in_100_usd_sum'])} | {money(g['lost_revenue_eal_usd'])} |"
            for k, g in list(C["by_region"].items()) + [("state", C["state"])]
        ],
        f"| North, report 11 | | | {' | '.join(money(C['published_north']['by_hazard'][h]) for h in hz)} | {money(C['published_north']['eal_usd'])} | | {money(C['published_north']['lost_revenue_eal_usd'])} |",
        "",
        WIND_NOTE,
        "",
        "By band and by mounting:",
        "",
        "| Group | Plants | Value | Hail | Thunderstorm wind [P], convective only | Tornado [P] | Composite EAL |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {k} | {g['plants']} | {bn(g['value_usd'])} | "
            + " | ".join(money(g["by_hazard"][h]) for h in hz)
            + f" | {money(g['eal_usd'])} |"
            for part in ("by_band", "by_mounting", "by_glass")
            for k, g in C[part].items()
        ],
        "",
        WIND_NOTE,
        "",
        "## 5. Measures (Stage M) statewide",
        "",
        f"Each measure is a hail case on the same band event sets inside the composite, with the same wind and tornado draws as the base (report 12). Base: "
        f"{money(d['measures_base']['eal_usd'])} for {d['measures_base']['plants']} plants ({d['measures_base']['capacity_ac_mw']:,.0f} MW AC). "
        "Break-even: present value at 7% over 20 years of the avoided loss, over the AC capacity of the plants the measure applies to; not a recommendation.",
        "",
        "| ID | Measure | Plants it applies to | Avoided EAL, Texas | North | Rest | North, report 12 | % of base, Texas | % of base, rest | Break-even c/W AC, Texas | Rest |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {m['id']} | {m['label']} | {m['plants_applicable']} | {money(m['avoided_eal_usd'])} | {money(m['by_region']['north']['avoided_eal_usd'])} | "
            f"{money(m['by_region']['rest']['avoided_eal_usd'])} | {money(m['published_north_avoided_eal_usd'])} | {pct(m['avoided_share_of_base'])} | "
            f"{pct(m['by_region']['rest']['avoided_share_of_base'])} | "
            f"{'-' if m['break_even_c_per_w_ac_7pct_20y'] is None else format(m['break_even_c_per_w_ac_7pct_20y'], '.2f')} | "
            f"{'-' if m['by_region']['rest']['break_even_c_per_w_ac_7pct_20y'] is None else format(m['by_region']['rest']['break_even_c_per_w_ac_7pct_20y'], '.2f')} |"
            for m in d["measures"]
        ],
        "",
        WIND_NOTE + " Measures change hail only; wind enters through the component cap.",
        "",
        "## 6. S-a check: the northern conversion against southern pairs",
        "",
        f"Pairs built as the north's (daytime MRMS maximum per H3 r6 unit and day against the largest daytime Storm Events hail report) in the {sa['units']} "
        f"masked units of Texas outside the study area ({sa['units_area_km2']:,.0f} km²), without the lightning rule (no lightning is pulled there, S-d). "
        "Nothing is refitted: the shares below say where the southern reports fall against the northern conversion's quantile lines at their MESH; "
        "if the conversion described them, each share would be near its level. The southern fit is shown for comparison only.",
        "",
        "| Pairs | Pairs (unit-days) | MESH >= 19 mm with a report | MESH without a report | Report without MESH | Report p10 / p50 / p90, mm | MESH p50, mm | Median report / MESH | Share at or below the northern q0.1 / 0.25 / 0.5 / 0.75 / 0.9 |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |",
        *[
            f"| {lab} | {s['pairs']:,} | {s['hits']:,} | {s['mesh_without_report']:,} | {s['report_without_mesh']:,} | "
            f"{s['report_mm_quantiles']['0.1']:g} / {s['report_mm_quantiles']['0.5']:g} / {s['report_mm_quantiles']['0.9']:g} | {s['mesh_mm_quantiles']['0.5']:g} | "
            f"{s['median_ratio_report_to_mesh']:.3f} | "
            + " / ".join(pct(v, 0) for v in s["share_at_or_below_conversion"].values())
            + " |"
            for lab, s in (
                ("Rest of Texas, no lightning", south),
                ("North, no lightning", north_nl),
                ("North, lightning (the fit's pairs)", north_main),
            )
            if s
        ],
        "",
        *(
            [
                f"In the north the lightning rule removes no pair with a report ({north_nl['hits']} hits with and without it); it removes only MESH without a report, so the two northern rows agree in every share.",
                "",
            ]
            if north_nl
            and north_main
            and north_nl["hits"] == north_main["hits"]
            and north_nl["share_at_or_below_conversion"]
            == north_main["share_at_or_below_conversion"]
            else []
        ),
        "Size at MESH (mm, quantiles 0.1 / 0.25 / 0.5 / 0.75 / 0.9) of the northern conversion and, for comparison only, of fits to each pair set:",
        "",
        "| MESH, mm | "
        + " | ".join(
            lab
            for lab, s in (
                ("Rest of Texas, no lightning", south),
                ("North, no lightning", north_nl),
                ("North, lightning (used)", north_main),
            )
            if s and s.get("own_fit_for_comparison")
        )
        + " |",
        "| ---: | "
        + " | ".join(
            "---"
            for lab, s in (("a", south), ("b", north_nl), ("c", north_main))
            if s and s.get("own_fit_for_comparison")
        )
        + " |",
        *(
            [
                f"| {m} | "
                + " | ".join(
                    " / ".join(f"{x:g}" for x in s["own_fit_for_comparison"]["size_at_mesh"][m])
                    for s in (south, north_nl, north_main)
                    if s and s.get("own_fit_for_comparison")
                )
                + " |"
                for m in south["own_fit_for_comparison"]["size_at_mesh"]
            ]
            if south.get("own_fit_for_comparison")
            else []
        ),
        "",
        "## 7. Calibration and the north",
        "",
        f"The statewide run takes its calibration in the {cal['label']} (`area.CAL_CORE`): the pairs, the conversion, the lightning cache "
        f"(main source {cal.get('lightning_main')}), the environmental filter and the domains D0-D2 of the era map and the weights are the north's. "
        f"Conversion equal to `{cal['conversion_file']}`: {cal.get('conversion_equal')}; filter coefficients equal to the north's data file: {cal.get('env_filter_equal')}.",
        "",
        f"North reproduction against `{nr['reference']}` (the study area's own run): {nr['plants']} plants (reference {nr.get('plants_reference')}), same bands: {nr.get('same_bands')}; "
        f"largest relative difference per plant v0 {sci(nr.get('v0_max_relative_difference'))}, v1 {sci(nr.get('v1_plant_max_relative_difference'))}; "
        f"{nr.get('cases_compared')} cases, largest relative difference of a case total {sci(nr.get('cases_max_relative_difference'))}; within 1e-9: {nr.get('within_1e-9')}. "
        "The band event sets depend only on the band's library (swaths centred in the band's domain), the calibration, the band's plants and the seed; "
        "the statewide catalogue window holds the same swaths in those domains.",
        "",
        *night_section(d.get("night")),
        "## 9. Limits",
        "",
        "- **One conversion statewide** [D] S-a: the MESH-to-size conversion fitted on northern, lightning-confirmed pairs is applied to the south (§6 is a check, not a correction).",
        f"- **Tropical cyclones out** [D] S-c: {WIND_NOTE[0].lower() + WIND_NOTE[1:]} Most exposed: band S3 (the coast, Houston) and the Lower Valley.",
        "- **Wind and tornado** [P]: the v0 curves and the 0.40 : 0.15 split are placeholders, as in report 11; the composite's draws are independent of hail [P].",
        "- **Gust given hail** (v1's stow cases) is Stage J's, from the study area's swaths and stations, applied statewide [I].",
        "- **Band edges** [P], from box means that include pixels outside Texas; the environmental weights are fitted in the north and applied to southern swaths [I].",
        "- The one-domain run over the whole state (domain L_D1) is a comparison only: the state is not homogeneous in hail frequency; the plants' loss is their band's.",
        "- Report 8's sensitivities were not run statewide (`--quick`); the size-conversion range of report 12 is the north's.",
        "- Regional screening: a cell is about 253 km²; plant losses are screening values, not a site assessment. After this review the Risk tab shows v1, with v0 as the comparison (S-e).",
        "",
        "## 10. Rebuild",
        "",
        "```sh",
        "CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r   # the study area first (its files are the reproduction check's reference)",
        f"CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.stage_r --quick   # {sum(d['timings_s'].values()) / 60:.0f} min here; data/assets/radar_r_texas/, {d['inputs']['radar_data']}, docs/data-cards/radar-texas/",
        "uv run python -m crc_lab.impacts.composite --area texas   # data/assets/composite_texas/",
        "uv run python -m crc_lab.impacts.measures --area texas    # data/assets/measures_texas/",
        "uv run python -m crc_lab.impacts.report13                 # this report and its data file",
        "```",
        "",
        "§8 (R13) needs, before `report13`, `just r13-night`: `CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.night` (data/assets/radar_r_texas/night/), "
        "`composite --area texas --night` and `measures --area texas --night` (data/assets/composite_texas_night/, measures_texas_night/); without them §8 says it was not run.",
        "",
        "`just statewide` runs the last four. Timings of the statewide Stage R run (s): "
        + ", ".join(f"{k} {v:,.0f}" for k, v in d["timings_s"].items())
        + ".",
        "",
    ]
    return "\n".join(w)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--data", type=Path, default=DATA)
    p.add_argument("--report", type=Path, default=REPORT)
    p.add_argument("--render-only", action="store_true", help="re-render from the data file")
    a = p.parse_args(argv)
    if not a.render_only:
        write_json_atomic(a.root / a.data, collect(a.root), indent=1, default=str)
    d = json.loads((a.root / a.data).read_text())
    write_text_atomic(a.root / a.report, render(d, DATA))
    print(f"wrote {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
