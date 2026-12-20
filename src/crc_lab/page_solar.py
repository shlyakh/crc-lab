"""Results page of the Texas hail and wind study (plan step P1): ``site/solar/data/results.json``.

    python -m crc_lab.page_solar

The page at ``site/solar/`` leads with the study's answer: what hail and thunderstorm wind cost
the 250 utility-scale solar plants of Texas, and which measures pay to reduce it. It is an Analyse
page (``docs/design-guide.md`` §4) built from committed files only, so it builds on any clone and
in CI:

- ``docs/reports/13-statewide.data.json`` (Stage S and the night check R13): the lead figures,
  the loss by band, region and hazard, the measures statewide;
- ``docs/reports/12-measures.data.json`` (Stage M): annuity factors, sourced costs, the measures
  not valued;
- ``docs/reports/10-hail-damage-v1.data.json``, ``11-components.data.json``,
  ``9-joint-hail-wind.data.json``, ``8-radar-hail-north.data.json``,
  ``8-radar-hail-texas.data.json``, ``7w-censored-years.data.json``: one result per stage and
  the inputs' tags;
- ``site/data/assets/plants.json``: the portfolio (plants, capacity, value).

Nothing under ``data/`` is read. The page types no number: every figure, and every number inside
a sentence, is read here from those files. Two pieces of arithmetic are done here and named on the
page: the statewide break-even over 15 and 30 years is the 20-year break-even of report 13 scaled
by the ratio of the 7% annuity factors of report 12 (break-even = avoided loss x annuity factor /
capacity, linear in the factor), and "pays" means every sourced cost's upper end is below the
15-year break-even. The page is a draft until it has been reviewed.

The same run writes ``site/solar/data/story.json`` for the story at ``site/solar/story/`` (plan
Stage T): every figure the story shows, from the same inputs plus ``site/data/assets/curves.json``
(see ``story``). ``--check`` compares both files.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from lab_common import PINNED
from lab_common.io import write_text_atomic

ROOT = Path(__file__).resolve().parents[2]
OUT = Path("site/solar/data/results.json")
REPORTS = Path("docs/reports")
PLANTS = Path("site/data/assets/plants.json")
GITHUB = "https://github.com/shlyakh/crc-lab/blob/main/"

#: the project's name (decision P-a): here and in the one PROJECTS entry of site-header.js
TITLE = "Texas hail and wind risk"
QUESTION = "What do hail and wind cost Texas solar plants, and what pays to reduce it?"

#: the input files, by key
FILES = {
    "r7w": "7w-censored-years.data.json",
    "r8n": "8-radar-hail-north.data.json",
    "r8t": "8-radar-hail-texas.data.json",
    "r9": "9-joint-hail-wind.data.json",
    "r10": "10-hail-damage-v1.data.json",
    "r11": "11-components.data.json",
    "r12": "12-measures.data.json",
    "r13": "13-statewide.data.json",
}

#: what [D] means (the other tags' meanings are report 10's tag list)
TAG_D = "a decision taken by the study's owner and recorded in the plan"
#: measures shown in the main table; the rest are variants, bounds and other combinations
MAIN_MEASURES = ("M1", "M2", "M3", "M4", "M5", "M1+M2+M3+M4")
ALL_FOUR = "M1+M2+M3+M4"
LIVES = ("15", "20", "30")
#: the bands' regions in plain words
REGIONS = {"north study area": "North study area", "rest of Texas": "Rest of Texas"}
NIGHT_ANCHOR = (
    "8-sensitivity-the-night-conversion-r13-added-after-the-review-of-2026-12-16-reviewed-and-"
    "accepted-by-yuri-on-2026-12-18"
)


def report_url(name: str, anchor: str = "") -> str:
    return f"{GITHUB}docs/reports/{name}.md" + (f"#{anchor}" if anchor else "")


def money(usd: float) -> str:
    """$1,511.8 M or $45.2 B, as the reports write them."""
    if abs(usd) >= 1e10:
        return f"${usd / 1e9:,.1f} B"
    return f"${usd / 1e6:,.1f} M"


def pct(share: float, digits: int = 1) -> str:
    return f"{100 * share:.{digits}f}%"


def tag(text: str | None) -> str | None:
    """The first tag in a data file's tag text: 'P' -> '[P]', '[S] vendor' -> '[S]'."""
    if not text:
        return None
    t = text.strip()
    if t.startswith("["):
        return t[: t.index("]") + 1]
    return f"[{t[0]}]" if t[0] in "SLIPD" else None


def load(root: Path) -> dict[str, Any]:
    data = {
        k: json.loads((root / REPORTS / f).read_text(encoding="utf-8")) for k, f in FILES.items()
    }
    data["plants"] = json.loads((root / PLANTS).read_text(encoding="utf-8"))
    return data


def built_dates(d: dict[str, Any]) -> dict[str, str]:
    return {
        "r7w": d["r7w"]["built_from"],
        "r8n": d["r8n"]["built"],
        "r8t": d["r8t"]["built"],
        "r9": d["r9"]["built_at"],
        "r10": d["r10"]["built"],
        "r11": d["r11"]["built"],
        "r12": d["r12"]["built"],
        "r13": d["r13"]["built"],
        "r13_night": d["r13"]["night"]["built"],
        "plants": d["plants"]["built_at"],
    }


def lead(d: dict[str, Any]) -> list[dict[str, Any]]:
    r13 = d["r13"]
    night = r13["night"]
    state = r13["plants"]["state"]
    comp = r13["composite"]["state"]
    four = next(m for m in r13["measures"] if m["id"] == ALL_FOUR)
    four_night = next(m for m in night["measures"] if m["id"] == ALL_FOUR)["avoided_eal_usd"]
    f = night["f"]["value"]
    mix = f"night mix ({pct(f)} of hail events at night)"
    bound = "lower bound, all hail at night"
    return [
        {
            "id": "v1",
            "label": "Hail: expected loss a year",
            "value": state["v1_eal_usd"],
            "note": (
                f"{pct(state['v1_eal_usd'] / state['value_usd'])} of the plants' value; hail "
                "damage curve v1"
            ),
            "ranges": [
                {"label": "hail damage curve v0, same radar events", "value": state["v0_eal_usd"]},
                {"label": mix, "value": night["hail_v1"]["state"]["mix"], "tag": "[I]"},
                {"label": bound, "value": night["hail_v1"]["state"]["night"], "tag": "[I]"},
            ],
            "how": {
                "label": "How computed",
                "href": report_url("13-statewide", "2-hail-loss-statewide-v0-and-the-v1-cases-s3"),
            },
        },
        {
            "id": "composite",
            "label": "Hail, wind and tornado",
            "value": comp["eal_usd"],
            "note": (
                f"{pct(comp['eal_usd'] / comp['value_usd'])} of value; the wind and tornado "
                "parts rest on placeholder curves"
            ),
            "tag": "[P]",
            "ranges": [
                {"label": mix, "value": night["composite"]["state"]["mix"], "tag": "[I]"},
                {"label": bound, "value": night["composite"]["state"]["night"], "tag": "[I]"},
            ],
            "how": {
                "label": "How computed",
                "href": report_url("13-statewide", "4-composite-stage-ca-statewide"),
            },
        },
        {
            "id": "avoided",
            "label": "Avoided by four measures",
            "value": four["avoided_eal_usd"],
            "note": (
                f"{pct(four['avoided_share_of_base'])} of the loss of hail, wind and tornado; "
                "M1 to M4 computed together, not summed"
            ),
            "ranges": [
                {"label": mix, "value": four_night["state"]["mix"], "tag": "[I]"},
                {"label": bound, "value": four_night["state"]["night"], "tag": "[I]"},
            ],
            "how": {
                "label": "How computed",
                "href": report_url("13-statewide", "5-measures-stage-m-statewide"),
            },
        },
    ]


def bands(d: dict[str, Any]) -> list[dict[str, Any]]:
    comp = d["r13"]["composite"]["by_band"]
    rows = []
    for b in d["r13"]["bands"]:
        c = comp[b["band"]]
        west, south, east, north = b["core"]
        rows.append(
            {
                "band": b["band"],
                "region": REGIONS[b["region"]],
                "lon": [west, east],
                "lat": [south, north],
                "edges_tag": tag(b["edges_tag"]),
                "plants": c["plants"],
                "value_usd": c["value_usd"],
                "eal_usd": c["eal_usd"],
                "v1_hail_usd": b["v1_eal_usd"],
                "by_hazard": c["by_hazard"],
                "share_of_value": c["eal_usd"] / c["value_usd"],
            }
        )
    return rows


def regions(d: dict[str, Any]) -> dict[str, Any]:
    r13 = d["r13"]
    out = {}
    for key, label in (("north", "North study area"), ("rest", "Rest of Texas")):
        c = r13["composite"]["by_region"][key]
        out[key] = {
            "label": label,
            "plants": c["plants"],
            "value_usd": c["value_usd"],
            "eal_usd": c["eal_usd"],
            "share_of_value": c["eal_usd"] / c["value_usd"],
            "v1_hail_usd": r13["plants"][key]["v1_eal_usd"],
            "by_hazard": c["by_hazard"],
        }
    return out


def hazards(d: dict[str, Any]) -> list[dict[str, Any]]:
    by = d["r13"]["composite"]["state"]["by_hazard"]
    p11 = d["r11"]["parameters"]["hazards"]
    total = sum(by.values())
    return [
        {
            "id": "hail",
            "label": "Hail",
            "eal_usd": by["hail"],
            "share": by["hail"] / total,
            "tag": None,
            "note": "radar event set, damage curve v1",
        },
        {
            "id": "wind",
            "label": "Thunderstorm wind",
            "eal_usd": by["wind"],
            "share": by["wind"] / total,
            "tag": tag(p11["wind"]["tag"]),
            "note": "thunderstorm gusts only; no hurricane wind",
        },
        {
            "id": "tornado",
            "label": "Tornado",
            "eal_usd": by["tornado"],
            "share": by["tornado"] / total,
            "tag": tag(p11["tornado"]["tag"]),
            "note": "tracks of the EF era crossing the plant",
        },
    ]


def lost_revenue(d: dict[str, Any]) -> dict[str, Any]:
    lr = d["r11"]["lost_revenue"]
    dt = d["r11"]["parameters"]["downtime"]
    return {
        "eal_usd": d["r13"]["composite"]["state"]["lost_revenue_eal_usd"],
        "north": {
            "eal_usd": lr["eal_usd"],
            "low_usd": lr["eal_usd_days_x0.5"],
            "high_usd": lr["eal_usd_days_x1.5"],
        },
        "days_factors": dt["days_factors"]["value"],
        "days_tag": tag(dt["days_factors"]["tag"]),
        "price_usd_per_mwh": dt["price_usd_per_mwh"]["value"],
        "price_tag": tag(dt["price_usd_per_mwh"]["tag"]),
        "how": {"label": "How computed", "href": report_url("11-components")},
    }


def measures(d: dict[str, Any]) -> dict[str, Any]:
    r12, r13 = d["r12"], d["r13"]
    af = r12["annuity_factors"]["7pct"]
    night = {m["id"]: m["avoided_eal_usd"]["state"] for m in r13["night"]["measures"]}
    published = {m["id"]: m for m in r12["measures"]}
    rows = []
    for m in r13["measures"]:
        p = published[m["id"]]
        be20 = m["break_even_c_per_w_ac_7pct_20y"]
        be = {life: be20 * af[life] / af["20"] for life in LIVES}
        costs = [
            {
                "low": c["c_per_w_ac"][0],
                "high": c["c_per_w_ac"][1],
                "tag": tag(c["tag"]),
                "source": c["source"],
            }
            for c in (p["costs"] or [])
        ]
        rows.append(
            {
                "id": m["id"],
                "label": m["label"],
                "kind": m["kind"],
                "main": m["id"] in MAIN_MEASURES,
                "applies": m["applies"],
                "plants_applicable": m["plants_applicable"],
                "what": p["what"],
                "tag": p["tag"],
                "avoided_eal_usd": m["avoided_eal_usd"],
                "share_of_base": m["avoided_share_of_base"],
                "base_eal_usd": m["eal_base_usd"],
                "night_mix_usd": night[m["id"]]["mix"],
                "break_even_c_per_w_ac": be,
                "costs": costs,
                "pays": all(c["high"] < be["15"] for c in costs) if costs else None,
            }
        )
    rate = r12["parameters"]["rates"]["main"]
    return {
        "rate": rate["label"],
        "rate_tag": tag(rate["tag"]),
        "lives": [int(x) for x in LIVES],
        "lives_tag": tag(r12["parameters"]["lives_years"]["tag"]),
        "annuity_factors": {life: af[life] for life in LIVES},
        "unit": "US cents per W AC",
        "rows": rows,
        "not_valued": [
            {"id": m["id"], "label": m["label"], "reason": m["reason"]} for m in r12["not_valued"]
        ],
        "how": {
            "label": "How computed",
            "href": report_url("13-statewide", "5-measures-stage-m-statewide"),
        },
    }


def same_order(night: list[dict[str, Any]]) -> bool:
    """Do the single measures rank the same by day and as the night mix?"""
    singles = [m for m in night if m["kind"] == "single"]
    day = sorted(singles, key=lambda m: -m["avoided_eal_usd"]["state"]["day"])
    mix = sorted(singles, key=lambda m: -m["avoided_eal_usd"]["state"]["mix"])
    return [m["id"] for m in day] == [m["id"] for m in mix]


def timeline(d: dict[str, Any], built: dict[str, str]) -> list[dict[str, Any]]:
    r8n, r9, r10, r11, r12, r13 = d["r8n"], d["r9"], d["r10"], d["r11"], d["r12"], d["r13"]
    loss10 = r10["loss"]
    v1n, v0n = loss10["cases"]["v1"]["eal_usd"], loss10["v0"]["eal_usd"]
    case_eals = [c["eal_usd"] for c in loss10["cases"].values()]
    variants = d["r7w"]["variants"]["as_built"]
    port = r11["portfolio"]
    singles = [m for m in r12["measures"] if m["kind"] == "single"]
    m_north = max(singles, key=lambda m: m["avoided_eal_usd"])
    mrms = r9["samples"]["mrms"]["cases"]
    night = r13["night"]
    s = r13["plants"]
    order = (
        "the measures keep their order"
        if same_order(night["measures"])
        else "the measures change order"
    )
    return [
        {
            "stage": "R",
            "name": "Radar hail",
            "result": (
                f"A radar hail event set of {r8n['event_set']['synthetic_years']:,} simulated "
                "years for the "
                f"{len(r8n['loss']['per_plant'])} plants of the northern study area: "
                f"{money(r8n['bands']['radar_eal_usd'])} "
                f"a year with hail curve v0, against {money(r8n['loss']['reports_eal_usd'])} from "
                "storm reports as "
                f"reported and {money(r8n['loss']['reports_corrected_eal_usd'])} corrected for "
                "reporting bias."
            ),
            "report": {"title": "Report 8", "href": report_url("8-radar-hail-north")},
            "built": built["r8n"],
        },
        {
            "stage": "W, T",
            "name": "Thunderstorm wind and tornado",
            "result": (
                f"Gust curves from {variants['stations']} weather stations "
                f"({variants['station_years']:,} station-years); "
                "a tornado crosses a plant in "
                f"{r11['tornado_check']['plant_years_with_crossing']:,} of "
                f"{r11['lost_revenue']['plant_years']:,} simulated plant-years."
            ),
            "report": {"title": "Report 7w", "href": report_url("7w-wind-tornado")},
            "built": built["r7w"],
        },
        {
            "stage": "J",
            "name": "Hail and wind together",
            "result": (
                f"In {pct(mrms['wind_first']['leaves_hail_stow_at_37_3mph']['share'])} of "
                f"{mrms['hail_stow_events']:,} "
                "radar hail events near a gust station the gust reached 37.3 mph, enough to take a "
                "tracker out of "
                "hail stow under a wind-first rule; in "
                f"{pct(mrms['hail_first']['gust_at_or_above_vde_67mph']['share'])} "
                "it reached 67 mph."
            ),
            "report": {"title": "Report 9", "href": report_url("9-joint-hail-wind")},
            "built": built["r9"],
        },
        {
            "stage": "V",
            "name": "Hail damage curve v1",
            "result": (
                f"Northern study area: {money(v1n)} a year with v1 against {money(v0n)} with v0 "
                f"({v1n / v0n:.2f}×); the v1 cases run from {money(min(case_eals))} to "
                f"{money(max(case_eals))}."
            ),
            "report": {"title": "Report 10", "href": report_url("10-hail-damage-v1")},
            "built": built["r10"],
        },
        {
            "stage": "CA",
            "name": "A plant as components",
            "result": (
                f"Northern study area: {money(port['eal_usd'])} a year, of which hail "
                f"{money(port['by_hazard']['hail'])}, "
                f"thunderstorm wind {money(port['by_hazard']['wind'])} [P], tornado "
                f"{money(port['by_hazard']['tornado'])} [P]; "
                f"lost revenue {money(port['lost_revenue_eal_usd'])} a year on its own line."
            ),
            "report": {"title": "Report 11", "href": report_url("11-components")},
            "built": built["r11"],
        },
        {
            "stage": "M",
            "name": "Measures",
            "result": (
                f"Northern study area: the largest single measure, {m_north['id']} "
                f"({m_north['label'].lower()}), avoids "
                f"{money(m_north['avoided_eal_usd'])} a year; break-even "
                f"{m_north['break_even_c_per_w_ac']['7pct']['20']:.2f} c/W AC at 7% over 20 years."
            ),
            "report": {"title": "Report 12", "href": report_url("12-measures")},
            "built": built["r12"],
        },
        {
            "stage": "S",
            "name": "Statewide",
            "result": (
                f"{s['state']['plants']} plants worth {money(s['state']['value_usd'])}: hail "
                f"{money(s['state']['v1_eal_usd'])} "
                f"a year (rest of Texas {money(s['rest']['v1_eal_usd'])}); hail, wind and tornado "
                f"{money(r13['composite']['state']['eal_usd'])}."
            ),
            "report": {"title": "Report 13", "href": report_url("13-statewide")},
            "built": built["r13"],
        },
        {
            "stage": "R13",
            "name": "Hail at night",
            "result": (
                f"Night share {night['f']['value']:.3f}: hail "
                f"{money(night['hail_v1']['state']['mix'])} a year as the mix "
                f"(lower bound {money(night['hail_v1']['state']['night'])}); {order}. The main "
                "case stays daytime."
            ),
            "report": {"title": "Report 13 §8", "href": report_url("13-statewide", NIGHT_ANCHOR)},
            "built": built["r13_night"],
        },
    ]


def item(
    what: str,
    value: str,
    entry: dict[str, Any] | None = None,
    *,
    tg: str | None = None,
    source: str = "",
) -> dict[str, Any]:
    return {
        "what": what,
        "value": value,
        "tag": tg or tag(entry.get("tag") if entry else None),
        "source": source or (entry.get("source", "") if entry else ""),
    }


def standing(d: dict[str, Any]) -> dict[str, Any]:
    p10, p11, p12 = d["r10"]["parameters"], d["r11"]["parameters"], d["r12"]["parameters"]
    r8t, r13 = d["r8t"], d["r13"]
    es = r8t["event_set"]
    agree = r8t["lightning_agreement"]
    ball = p10["impact_physics"]["reference_ball"]
    dt = p11["downtime"]
    stow = p10["p_stow"]
    t_need = stow["time_needed_min"]
    solid = [
        item(
            "Radar hail event set",
            f"{es['synthetic_years']:,} simulated years from {es['library_swaths']:,} radar hail "
            "swaths",
            tg="[I]",
            source="MRMS, MYRORSS and GridRad-Severe radar; frequency from the MRMS years only "
            "(report 8)",
        ),
        item(
            "Lightning check of radar hail",
            f"two lightning sources agree on {pct(agree['agreement'], 2)} of {agree['pixels']:,} "
            "radar pixels",
            tg="[S]",
            source="NLDN and GOES GLM (report 8 §2b)",
        ),
        item(
            "Hail test energy of a module",
            f"{ball['diameter_mm']} mm ice ball at {ball['speed_ms']} m/s",
            ball,
        ),
        item(
            "Module glass strength",
            "hail stress tests of current modules",
            p10["glass_classes"]["glass_glass_2_0"],
        ),
        item(
            "Angled impacts",
            "the elastic model underestimates by "
            f"{pct(p10['inelastic']['at_75_deg']['value'], 0)} at 75°",
            p10["inelastic"]["at_75_deg"],
        ),
        item("Discount rate", p12["rates"]["main"]["label"], p12["rates"]["main"]),
        item(
            "Plant output and price",
            f"capacity factor {dt['capacity_factor']['value']}, "
            f"${dt['price_usd_per_mwh']['value']}/MWh",
            dt["price_usd_per_mwh"],
        ),
    ]
    placeholder = [
        item(
            "Wind damage curves",
            "one curve for trackers, one for fixed tilt",
            p11["hazards"]["wind"],
        ),
        item("Tornado damage", "one damage ratio per EF class", p11["hazards"]["tornado"]),
        item(
            "Hazards independent",
            "hail, wind and tornado drawn independently",
            p11["hazards"]["independence"],
        ),
        item(
            "Band edges",
            f"{len(r13['bands'])} bands of longitude",
            tg=tag(r13["bands"][0]["edges_tag"]),
            source="edges read off the radar hail profile (report 8 §5, report 13 §1)",
        ),
        item(
            "Stow tilt", f"{p10['stow']['stow_tilt_deg']['value']}°", p10["stow"]["stow_tilt_deg"]
        ),
        item(
            "Stow direction",
            "uniform: the face's direction to the wind unknown",
            p10["stow"]["direction"],
        ),
        item(
            "Time needed to stow",
            f"{t_need['value']} min (range {t_need['range'][0]} to {t_need['range'][1]})",
            t_need,
        ),
        item("Trackers that reach stow", f"{stow['actuation']['value']}", stow["actuation"]),
        item("Stow alert", "NWS warnings", stow["main_trigger"]),
        item(
            "Module share of plant value",
            f"{p10['module_cost_share']['value']}",
            p10["module_cost_share"],
        ),
        item("Days out after damage", "tiers by damage ratio", dt["days_factors"]),
        item(
            "Lives of the measures",
            " / ".join(str(x) for x in p12["lives_years"]["value"]) + " years",
            p12["lives_years"],
        ),
    ]
    return {"solid": solid, "placeholder": placeholder}


def next_steps(d: dict[str, Any]) -> list[dict[str, str]]:
    r13 = d["r13"]
    by = r13["composite"]["state"]["by_hazard"]
    total = r13["composite"]["state"]["eal_usd"]
    sa = r13["s_a_check"]
    cases = d["r10"]["loss"]["cases"]
    away, v1n = cases["v1, stow faces away from the wind"]["eal_usd"], cases["v1"]["eal_usd"]
    south = sa["south_no_lightning"]["median_ratio_report_to_mesh"]
    north = sa["north_no_lightning"]["median_ratio_report_to_mesh"]
    return [
        {
            "what": "Wind and tornado damage curves",
            "why": (
                f"They are placeholders [P] and carry {money(by['wind'] + by['tornado'])} of "
                f"the {money(total)} a year ({pct((by['wind'] + by['tornado']) / total)}). "
                "A research run comes first, as it did for hail."
            ),
        },
        {
            "what": "Hurricane wind for coastal plants",
            "why": (
                "The gust curves hold thunderstorm gusts only, so the wind loss of coastal "
                "plants leaves out tropical cyclones."
            ),
        },
        {
            "what": "A size conversion for the south",
            "why": (
                "One radar-to-size conversion, fitted in the north, is used statewide. "
                "Southern reports run smaller: the median ratio of reported to radar size is "
                f"{south:.3f} in the south against {north:.3f} in the north."
            ),
        },
        {
            "what": "Band edges and stow inputs",
            "why": (
                "Placeholders [P] that move the answer: with every stow face turned away from "
                "the wind, the hail loss of the northern study area falls from "
                f"{money(v1n)} to {money(away)} a year."
            ),
        },
        {
            "what": "A page for one plant",
            "why": (
                "Pick a plant and read its loss by component and hazard, its hail curve and "
                "each measure's break-even."
            ),
        },
        {
            "what": "Map pages on a phone",
            "why": "The map and evidence page is built for a desktop screen.",
        },
    ]


def build(root: Path = ROOT) -> dict[str, Any]:
    d = load(root)
    built = built_dates(d)
    r13 = d["r13"]
    totals = d["plants"]["totals"]
    comp = r13["composite"]["state"]
    four = next(m for m in r13["measures"] if m["id"] == ALL_FOUR)
    table = measures(d)
    paying = [m["id"] for m in table["rows"] if m["main"] and m["pays"]]
    costed = [m["id"] for m in table["rows"] if m["main"] and m["costs"]]
    cost_clause = (
        f"; the two with a sourced cost ({' and '.join(costed)}) cost less than their break-even "
        "over 15 years"
        if costed and paying == costed
        else ""
    )
    answer = (
        f"About {money(comp['eal_usd'])} a year for the {totals['plants']} plants "
        f"({pct(comp['eal_usd'] / totals['value'])} of their {money(totals['value'])} value), "
        f"{pct(comp['by_hazard']['hail'] / comp['eal_usd'], 0)} of it from hail. Four measures "
        "together "
        f"would avoid {pct(four['avoided_share_of_base'], 0)} of it{cost_clause}."
    )
    lead_figures = lead(d)
    return {
        "generated_by": "python -m crc_lab.page_solar",
        "title": TITLE,
        "question": QUESTION,
        "answer": answer,
        "label": "regional screening",
        "draft": True,
        "data_as_of": max(built.values())[:10],
        "built": built,
        "versions": dict(PINNED),
        "versions_in_reports": r13["inputs"]["versions"],
        "inputs": [f"docs/reports/{f}" for f in FILES.values()] + [PLANTS.as_posix()],
        "portfolio": {
            "plants": totals["plants"],
            "mw": totals["mw"],
            "value_usd": totals["value"],
            "area": d["r8t"]["area_label"],
        },
        "lead": lead_figures,
        "reference": {
            "what": "hail, expected loss a year statewide (v1)",
            "id": lead_figures[0]["id"],
            "value": lead_figures[0]["value"],
        },
        "bands": bands(d),
        "where_how": {
            "label": "How computed",
            "href": report_url("13-statewide", "4-composite-stage-ca-statewide"),
        },
        "regions": regions(d),
        "hazards": hazards(d),
        "lost_revenue": lost_revenue(d),
        "measures": table,
        "timeline": timeline(d, built),
        "standing": standing(d),
        "next": next_steps(d),
        "tags": {**d["r10"]["parameters"]["tags"], "[D]": TAG_D},
        "links": {
            "map": "../hail/",
            "methods": "../hail/#tab=methods",
            "algorithms": f"{GITHUB}docs/algorithms.md",
            "plan": f"{GITHUB}docs/implementation-plan-hail-wind-v2.md",
            "status": f"{GITHUB}docs/briefs/status-2026-12-18.md",
        },
    }


# ---------------------------------------------------------------------------------------------
# The story (plan Stage T): site/solar/story/, a scrolling story that teaches a reader to use
# Results, Map and evidence, and Methods. Its figures are all in story.json, read here from the
# same committed inputs plus site/data/assets/curves.json; the page formats them and computes
# nothing. Arithmetic done here, named in the story: the shares of the loss by region, the
# ratio of radar to storm-report loss in the north, the class of each plant (plants.json's own
# breaks), and which band and measure are largest.

STORY_OUT = Path("site/solar/data/story.json")
STORY_QUESTION = (
    "What do hail and wind cost Texas solar plants, and how do you read the answer here?"
)
CURVES = Path("site/data/assets/curves.json")
#: the glass classes of the v1 curves, as the Methods tab names them (site/hail/methods.js)
GLASS_LABELS = {
    "glass_glass_2_0": "2.0 mm glass-glass (plants from 2021)",
    "glass_backsheet_3_2": "3.2 mm glass, backsheet (older plants)",
    "glass_glass_3_2_2_0": "3.2/2.0 mm glass-glass (thicker glass, measure M4)",
    "glass_glass_4_0": "4.0 mm glass (measure M4, sensitivity)",
}
#: v1 stow directions in plain words
DIRECTIONS = {
    "uniform": "any direction to the wind",
    "sheltered_side": "sheltered side to the wind",
    "away": "face turned away from the wind",
}
#: the plant fields the story's map reads, in the order of each row
PLANT_FIELDS = ["id", "name", "lon", "lat", "value_usd", "v1_usd", "band"]
NORTH_FIELDS = ["id", "reports_eal_usd", "reports_corrected_eal_usd", "radar_v0_eal_usd"]
PLANTS_DETAIL = Path("site/data/assets/plants_detail.json")
#: plants.json's two glass classes, as the Risk tab names them (site/hail/risk.js)
PLANT_GLASS = {
    "glass_glass_2.0": "2.0 mm glass-glass",
    "glass_backsheet_3.2": "3.2 mm glass, backsheet",
}
#: the close-ups' imagery: USDA NAIP through USGS The National Map's exportImage; Year is the
#: field the service's catalogue gives for the images at both chosen plants (query of 2026-12-18)
NAIP = {
    "tiles": (
        "https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage"
        "?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=256,256&format=jpg&f=image"
    ),
    "attribution": "Imagery: USDA NAIP 2022 via USGS The National Map",
    "year": 2022,
    "maxzoom": 18,
}
#: a close-up plant came online by this year, so it was built before the imagery was taken
CLOSEUP_ONLINE_BY = NAIP["year"] - 1
#: the two close-up views of chapter 3 and the rule that picks each one
#: the two close-up views of chapter 3 and the rule that picks each one
CLOSEUP_RULES = {
    "high": (
        "the largest expected hail loss a year (v1) among plants with a USPVDB array outline"
        f" and online by {CLOSEUP_ONLINE_BY}"
    ),
    "south": (
        "the largest plant by capacity in a southern band (S1 to S3) with a USPVDB array outline"
        f" and online by {CLOSEUP_ONLINE_BY}"
    ),
}
#: the Texas border the hail page draws (lab_common.texas.write_geojson), simplified again here
TEXAS_GEOJSON = Path("site/data/texas.geojson")
BORDER_TOLERANCE_DEG = 0.03


def texas_border(path: Path) -> list[list[list[float]]]:
    """The state's outer rings, simplified to about 3 km, islands under about 100 km² dropped."""
    import shapely

    geom = shapely.geometry.shape(json.loads(path.read_text())["features"][0]["geometry"])
    parts = [g for g in getattr(geom, "geoms", [geom]) if g.area > 0.01]
    rings = []
    for g in parts:
        s = g.simplify(BORDER_TOLERANCE_DEG, preserve_topology=True)
        rings.append([[round(x, 3), round(y, 3)] for x, y in s.exterior.coords])
    return rings


def _ring_area(ring: list[list[float]]) -> float:
    """Shoelace area in square degrees: only used to choose the largest ring to frame."""
    return (
        abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True)))
        / 2
    )


def _bounds(rings: list[list[list[float]]]) -> list[list[float]]:
    xs = [c[0] for r in rings for c in r]
    ys = [c[1] for r in rings for c in r]
    return [[min(xs), min(ys)], [max(xs), max(ys)]]


def closeups(plants: list[dict[str, Any]], detail: dict[str, Any]) -> list[dict[str, Any]]:
    """Two plants at plant scale with their array outlines (risk_layer.py, about 40 m)."""
    # the rule names USPVDB outlines: an OpenStreetMap outline (display only) never qualifies
    outlined = [
        p
        for p in plants
        if detail.get(p["id"], {}).get("outline")
        and detail[p["id"]].get("outline_source", "USPVDB") == "USPVDB"
        and p["year"] <= CLOSEUP_ONLINE_BY
    ]
    high = max(outlined, key=lambda p: (p["v1_usd"], p["id"]))
    south = max(
        (p for p in outlined if p["band"].startswith("S")), key=lambda p: (p["mw"], p["id"])
    )
    out = []
    for key, p in (("high", high), ("south", south)):
        rings = detail[p["id"]]["outline"]
        largest = max(rings, key=_ring_area)
        out.append(
            {
                "key": key,
                "rule": CLOSEUP_RULES[key],
                "id": p["id"],
                "name": p["name"],
                "county": p["county"],
                "band": p["band"],
                "mw": p["mw"],
                "year": p["year"],
                "mount": p["mount"],
                "glass": PLANT_GLASS.get(p["glass"], p["glass"]),
                "thin_film": p["thin_film"],
                "value_usd": p["value"],
                "v1_usd": p["v1_usd"],
                "v1_ratio": p["v1_ratio"],
                "outline": rings,
                "rings": len(rings),
                "bounds": _bounds(rings),
                "focus": _bounds([largest]),
                "link": f"../../hail/#tab=risk&plant={p['id']}",
            }
        )
    return out


def story(root: Path = ROOT, results: dict[str, Any] | None = None) -> dict[str, Any]:
    """Every figure the story shows, each block with the file it comes from."""
    d = load(root)
    res = results if results is not None else build(root)
    curves = json.loads((root / CURVES).read_text(encoding="utf-8"))
    plants = d["plants"]
    measure = next(m for m in plants["measures"] if m["id"] == "v1_usd")
    rows = [
        [p["id"], p["name"], p["lon"], p["lat"], p["value"], p["v1_usd"], p["band"]]
        for p in plants["plants"]
    ]
    pick = max(plants["plants"], key=lambda p: p["v1_usd"])
    src_plants = PLANTS.as_posix()
    src13 = f"docs/reports/{FILES['r13']}"
    src8 = f"docs/reports/{FILES['r8n']}"

    # chapter 4: the northern study area, loss from storm reports against radar (curve v0)
    r8n = d["r8n"]
    reports = {p["asset_id"]: p for p in r8n["loss"]["per_plant"]}
    radar = {p["asset_id"]: p for p in r8n["bands"]["per_plant"]}
    north_rows = [
        [
            k,
            reports[k]["reports_eal_usd"],
            reports[k]["reports_corrected_eal_usd"],
            radar[k]["radar_eal_usd"],
        ]
        for k in reports
    ]
    north_reports = r8n["loss"]["reports_eal_usd"]
    north_corrected = r8n["loss"]["reports_corrected_eal_usd"]
    north_radar = r8n["bands"]["radar_eal_usd"]

    # chapter 5: damage curves v1
    v1 = curves["v1"]
    main = v1["main"]
    stow = v1["stow_chances"]

    # chapter 6: where the loss sits
    regions_ = res["regions"]
    state_eal = sum(r["eal_usd"] for r in regions_.values())
    top_region = max(regions_, key=lambda k: regions_[k]["eal_usd"])
    top_band = max(res["bands"], key=lambda b: b["eal_usd"])
    hz = {h["id"]: h for h in res["hazards"]}
    placeholder_share = sum(h["share"] for h in res["hazards"] if h["tag"] == "[P]")

    # chapter 7: break-even of the main measures
    ms = res["measures"]
    main_rows = [m for m in ms["rows"] if m["main"]]
    singles = [m for m in main_rows if m["kind"] == "single"]
    top_single = max(singles, key=lambda m: m["break_even_c_per_w_ac"]["20"])
    paying = [m["id"] for m in main_rows if m["pays"]]
    costed = [m["id"] for m in main_rows if m["costs"]]

    lead_by = {f["id"]: f for f in res["lead"]}
    from crc_lab.risk_layer import OUTLINE_TOLERANCE_DEG  # heavy imports: only for the story

    detail = json.loads((root / PLANTS_DETAIL).read_text(encoding="utf-8"))
    close = closeups(plants["plants"], detail)
    return {
        "generated_by": "python -m crc_lab.page_solar",
        "title": res["title"],
        "question": STORY_QUESTION,
        "draft": res["draft"],
        "label": res["label"],
        "data_as_of": res["data_as_of"],
        "versions": res["versions"],
        "inputs": res["inputs"]
        + [CURVES.as_posix(), PLANTS_DETAIL.as_posix(), TEXAS_GEOJSON.as_posix()],
        "answer": {"text": res["answer"], "source": "site/solar/data/results.json (answer)"},
        "portfolio": {**res["portfolio"], "source": src_plants},
        "lead": {"figures": res["lead"], "source": src13},
        "headline": {
            "what": lead_by["composite"]["label"],
            "value": lead_by["composite"]["value"],
            "tag": lead_by["composite"].get("tag"),
            "source": src13,
        },
        "plants": {
            "fields": PLANT_FIELDS,
            "rows": rows,
            "breaks_musd": measure["breaks"],
            "measure": measure["label"],
            "periods": plants["periods"],
            "source": src_plants,
        },
        "pick": {
            "id": pick["id"],
            "name": pick["name"],
            "county": pick["county"],
            "lon": pick["lon"],
            "lat": pick["lat"],
            "mw": pick["mw"],
            "year": pick["year"],
            "mount": pick["mount"],
            "glass": pick["glass"],
            "band": pick["band"],
            "value_usd": pick["value"],
            "v1_usd": pick["v1_usd"],
            "v1_ratio": pick["v1_ratio"],
            "v1_100_usd": pick["v1_100_usd"],
            "v0r_usd": pick["v0r_usd"],
            "comp_usd": pick["comp_usd"],
            "why": "the plant with the largest expected hail loss a year (v1)",
            "source": src_plants,
        },
        "closeups": {
            "plants": close,
            "high": close[0],
            "south": close[1],
            # risk_layer.py simplifies the outlines by this many degrees; a degree of latitude is
            # about 111 km, so this is the tolerance in metres, rounded to 10 m
            "outline_tolerance_m": int(round(OUTLINE_TOLERANCE_DEG * 111_320, -1)),
            "online_by": CLOSEUP_ONLINE_BY,
            "imagery": NAIP,
            "source": f"{src_plants}, {PLANTS_DETAIL.as_posix()}",
        },
        "north": {
            "label": r8n["area_label"],
            "plants": len(north_rows),
            "value_usd": r8n["loss"]["portfolio_value_usd"],
            "fields": NORTH_FIELDS,
            "rows": north_rows,
            "reports_eal_usd": north_reports,
            "reports_corrected_eal_usd": north_corrected,
            "radar_v0_eal_usd": north_radar,
            "ratio_radar_to_reports": north_radar / north_reports,
            "ratio_radar_to_corrected": north_radar / north_corrected,
            "synthetic_years": r8n["event_set"]["synthetic_years"],
            "mrms_years": r8n["event_set"]["mrms_years"],
            "report_years": plants["periods"]["reports"],
            "source": src8,
        },
        "curves": {
            "d_mm": curves["d_mm"],
            "main": main,
            "stow_chances": stow,
            "main_stow_index": stow.index(main["p_stow"]),
            "glass": [
                {"id": k, "label": GLASS_LABELS.get(k, k), "tag": tag(g["tag"])}
                for k, g in v1["glass"].items()
            ],
            "directions": [{"id": k, "label": DIRECTIONS.get(k, k)} for k in v1["directions"]],
            "plant": v1["plant"],
            "stow_tilt_deg": v1["stow_tilt_deg"],
            "module_cost_share": v1["module_cost_share"],
            "curve_id": v1["curve_id"],
            "as_of": v1["as_of"],
            "source": CURVES.as_posix(),
        },
        "border": {
            "rings": texas_border(root / TEXAS_GEOJSON),
            "tolerance_deg": BORDER_TOLERANCE_DEG,
            "source": TEXAS_GEOJSON.as_posix(),
        },
        "where": {
            "bands": res["bands"],
            "regions": regions_,
            "top_region": top_region,
            "top_region_share": regions_[top_region]["eal_usd"] / state_eal,
            "top_band": top_band["band"],
            "hazards": res["hazards"],
            "hail_share": hz["hail"]["share"],
            "placeholder_share": placeholder_share,
            "source": src13,
        },
        "measures": {
            "rate": ms["rate"],
            "rate_tag": ms["rate_tag"],
            "lives": ms["lives"],
            "lives_tag": ms["lives_tag"],
            "unit": ms["unit"],
            "rows": [
                {
                    k: m[k]
                    for k in (
                        "id",
                        "label",
                        "kind",
                        "avoided_eal_usd",
                        "break_even_c_per_w_ac",
                        "costs",
                        "pays",
                    )
                }
                for m in main_rows
            ],
            "top_single": top_single["id"],
            "paying": paying,
            "costed": costed,
            "source": f"{src13}, docs/reports/{FILES['r12']}",
        },
        "tags": {"meanings": res["tags"], "source": f"docs/reports/{FILES['r10']}"},
        "standing": {**res["standing"], "source": "site/solar/data/results.json (standing)"},
        "next": {"items": res["next"], "source": "site/solar/data/results.json (next)"},
        "links": {
            "results": "../",
            "results_where": "../#where",
            "results_measures": "../#measures",
            "results_stand": "../#stand",
            "results_next": "../#next",
            "risk": "../../hail/#tab=risk",
            "plant": f"../../hail/#tab=risk&plant={pick['id']}",
            "evidence": "../../hail/#tab=evidence",
            "methods": "../../hail/#tab=methods",
            "status": res["links"]["status"],
            "algorithms": res["links"]["algorithms"],
        },
    }


def render_story(root: Path = ROOT, results: dict[str, Any] | None = None) -> str:
    return json.dumps(story(root, results), indent=1, ensure_ascii=False) + "\n"


def render(root: Path = ROOT) -> str:
    return json.dumps(build(root), indent=1, ensure_ascii=False) + "\n"


#: the page's files; results.json is also compared with what `render` writes now
PAGE_FILES = (
    "solar/index.html",
    "solar/solar.js",
    "solar/solar.css",
    "solar/data/results.json",
    "solar/story/index.html",
    "solar/story/story-text.html",
    "solar/story/story.js",
    "solar/story/story.css",
    "solar/story/sources.json",
    "solar/data/story.json",
)
#: what `render` raises on a missing or malformed input
RENDER_ERRORS = (KeyError, ValueError, StopIteration, FileNotFoundError, TypeError, IndexError)


def faults(root: Path = ROOT) -> list[str]:
    """The page's files exist and results.json is what the generator writes now."""
    site = root / "site"
    found = [f"missing: site/{name}" for name in PAGE_FILES if not (site / name).is_file()]
    if found:
        return found
    try:
        results = build(root)
        texts = {
            OUT: json.dumps(results, indent=1, ensure_ascii=False) + "\n",
            STORY_OUT: render_story(root, results),
        }
    except RENDER_ERRORS as error:
        return [
            f"solar: cannot be generated from committed files ({type(error).__name__}: {error})"
        ]
    for out, text in texts.items():
        if (root / out).read_text(encoding="utf-8") != text:
            found.append(
                f"stale: {out.as_posix()} differs from what "
                "`python -m crc_lab.page_solar` writes now"
            )
    return found


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    """Write results.json and story.json; with --check (CI, ``just site-hail``) only compare."""
    if "--check" in (sys.argv[1:] if argv is None else argv):
        found = faults(root)
        for fault in found:
            print(fault)
        if not found:
            print(f"{TITLE}: results page and story complete and current")
        return 1 if found else 0
    results = build(root)
    write_text_atomic(root / OUT, json.dumps(results, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}")
    write_text_atomic(root / STORY_OUT, render_story(root, results))
    print(f"wrote {STORY_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
