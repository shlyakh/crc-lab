"""The second flood page's data (Demo 2, F11b): ``site/flood/data/page2.json``.

    python -m flood_lab.page2

The page at ``site/flood/triggers/`` is read cold, with no presenter: "geospatial machine learning
for parametric flood insurance". Six sections, each with one figure and two sentences (demo plan
§8): the storm (F5), the emulator (F9), pricing a trigger (F8), one real storm (F8, FT4 and the
rain-source check), noisy labels (F8, FT5 to FT8) and how it was checked (the gallery).

Everything comes from committed files: the records under ``site/flood/tests/records/`` (``f5``,
``f8``, ``f9``), F8's ``site/flood/data/f8/results.json``, F9's ``site/flood/data/f9/scores.json``
and ``extended.json``, the facts file ``nyc-parametric-pilot``, the "Limits" sections of the F8 and
F9 reports and §5 of the prior-art survey. No number is typed here: sentences are assembled from
the numbers they state, and each caption states its limit. Figures that exist only as PNGs (the
emulator's maps, the day-by-source strip) are shown from the test gallery's copies, which
``check_site`` already holds equal to their originals; this module fails if a figure is not named
by its record.

When F9 is regenerated (the five-model ensemble, the fix of the extra years), ``just flood-page2``
rewrites this file and ``flood_lab.check_site`` fails until it is committed.

The page is a draft: ``draft`` is true and the page says so. No company is named as an audience
(requirements §1); no person of the lab is named.
"""

from __future__ import annotations

import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from lab_common.io import write_text_atomic

from . import depth_scale, paths
from .facts import load
from .page import _round, gallery_block
from .triggers import indices as tix
from .triggers import labels as tlab
from .triggers import pricing as tpr

DATA = paths.SITE / "data"
OUT = DATA / "page2.json"
F8_RESULTS = DATA / "f8" / "results.json"
F9_SCORES = DATA / "f9" / "scores.json"
F9_EXTENDED = DATA / "f9" / "extended.json"
F8_REPORT = paths.DOCS / "reports" / "F8-triggers.md"
F9_REPORT = paths.DOCS / "reports" / "F9-emulator.md"
PRIOR_ART = paths.ROOT / "docs" / "research" / "parametric-insurance-prior-art.md"
PILOT = "nyc-parametric-pilot"
#: the page's own folder, relative to which figures are addressed
PAGE_DIR = "triggers"
#: figures shown as images: the gallery's copy of a record's figure (record id, figure path)
FIGURES = {
    "emulator": ("f9", "docs/flood/figures/f9/storms.png"),
    "labels": ("f8", "docs/flood/figures/f8/strip_2016_2025.png"),
}
#: the day of FT4 and of the rain-source check
DAY = "2023-09-29"
IDA = "2021-09-01"
#: the 6,000-year sensitivity: True since F9's correction rerun (CH-39) is merged; the record must
#: then carry the note of the correction (``build`` fails otherwise). While False, the page shows
#: no number from that set.
MORE_YEARS_FIXED = True
#: the change row of the correction, and the words of the f9 record's note that state it
CORRECTION = "CH-39"
CORRECTION_NOTE = "The 1,000 catalogue years were not affected"
#: F9's model sets (record ``numbers.model_sets``): the main set and the ensemble shown beside it
MAIN_SET = "eval"
ENSEMBLE_SET = "eval-ens5"
#: the prior-art survey's "no published precedent found" lines this page cites (lead words)
NO_PRECEDENT = (
    "Scoring a flood trigger against a label",
    "A share-of-sensors",
    "A peak one-hour",
    "Carrying emulator error",
)
PH = "placeholder scale"
#: short names of the four indices for chart axes and narrow tables (the full names: indices.NAMES)
SHORT = {
    "a_share": "(a) share flooded",
    "b_largest_m2": "(b) largest flooded area",
    "c_sensors": "(c) sensors above the depth",
    "d_peak_1h_mm": "(d) peak-hour rain",
}
#: the depth of the critical success index the page leads with (the key in scores.json)
CSI_KEY = "csi_0.1"
CSI_AT = CSI_KEY.removeprefix("csi_")
#: 5-95% intervals (F8 and F9 bootstrap)
IV = f"{tpr.INTERVAL[0] * 100:g}–{tpr.INTERVAL[1] * 100:g}%"


# --- formatting (sentences only; the page formats its own tables from the numbers) -------------


def _f(x: float, d: int = 2) -> str:
    """Half-up rounding of the number as written (0.6085 -> 0.609), with thousands separators."""
    q = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"{q:,.{d}f}".replace("-", "\u2212")


def _pc(x: float, d: int = 1) -> str:
    return f"{_f(100 * x, d)}%"


def _usd_m(v: float, d: int = 1) -> str:
    return f"${_f(v / 1e6, d)} M"


def _md(text: str) -> str:
    """Markdown emphasis and code marks removed."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).strip()


def _bullets(path: Path, heading: str) -> list[str]:
    """The top-level bullets under a heading, continuation lines joined."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = lines.index(heading) + 1
    out: list[str] = []
    for line in lines[start:]:
        if line.startswith("#") or line.startswith("**") and out:
            break
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif line.startswith("  ") and out and not line.strip().startswith("- "):
            out[-1] += " " + line.strip()
    if not out:
        raise ValueError(f"no bullets under {heading!r} in {path}")
    return [_no_ids(_md(x)).replace(", below)", ")") for x in out]


def _no_ids(text: str) -> str:
    """Requirement IDs (FE5, FT1c, ...) removed for a reader who has not seen the requirements."""
    text = re.sub(r"^F[A-Z]\d+\w*: ", "", text)
    text = re.sub(r"\s*\((?:F[A-Z]\d+\w*(?:, )?)+\)", "", text)
    return re.sub(r"\s+([.,;])", r"\1", text)


def _between(text: str, start: str, end: str) -> str:
    """The passage of ``text`` from ``start`` to ``end`` inclusive; fails if either is missing."""
    i = text.index(start)
    j = text.index(end, i) + len(end)
    return text[i:j]


#: the lab's own people are not named on the public page (decisions are cited without a name)
LAB_PEOPLE = ("Yuri",)


def _no_person(text: str) -> str:
    """A decision's attribution, "(Yuri, 2026-11-29)", removed from a sentence."""
    names = "|".join(LAB_PEOPLE)
    return re.sub(rf"\s*\((?:{names})[^)]*\)", "", text)


def _records(root: Path) -> dict[str, dict[str, Any]]:
    folder = root / paths.RECORDS.relative_to(paths.ROOT)
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("*.json")}


def _figure(root: Path, records: dict[str, dict[str, Any]], key: str) -> dict[str, str]:
    rid, figure = FIGURES[key]
    if figure not in records[rid]["figures"]:
        raise ValueError(f"{figure} is not named by record {rid}: the gallery has no copy of it")
    inside = Path(figure).relative_to(paths.FIGURES.relative_to(paths.ROOT))
    copy = root / paths.SITE.relative_to(paths.ROOT) / "tests" / "figures" / inside
    if not copy.is_file():
        raise ValueError(
            f"the gallery copy of {figure} is missing (run `python -m flood_lab.gallery`)"
        )
    return {"src": f"../tests/figures/{inside.as_posix()}", "record": rid, "original": figure}


# --- 1. the storm (F5) --------------------------------------------------------------------------


def storm_block(f5: dict[str, Any]) -> dict[str, Any]:
    t = f5["tables"]
    marks = [
        {
            "id": str(m["hwm_id"]),
            "site": m["site_no"],
            "observed_m": m["surveyed_height_m"],
            "model_m": m["model_depth_m"],
            "error_m": m["depth_error_m"],
            "flagged": bool(m["flags"]),
        }
        for m in t["fv1_marks"]
    ]
    sensors_all = [s for s in t["fv2_sensors"] if s["storm"] == "sep29_2023"]
    sensors = [
        {
            "id": s["sensor_id"],
            "observed_m": s["measured_peak_m"],
            "model_m": s["model_depth_m"],
            "error_m": s["error_m"],
            "near_error_m": s["error_near_m"],
        }
        for s in sensors_all
        if s["recorded"]
    ]
    mk = t["fv1_summary"]["all"]
    mu = t["fv1_summary"]["unflagged"]["depth_per_mark"]
    sp = t["fv2_summary"]["sep29_2023"]
    pub = t["published_comparison"]
    stats = {
        "marks": mk["depth_per_mark"],
        "marks_sites": mk["sites"],
        "marks_unflagged": mu,
        "marks_flagged": sum(m["flagged"] for m in marks),
        "sensors": sp["at_pixel"],
        "sensors_near": sp["deepest_within_10m"],
        "sensors_in_service": sp["in_service"],
        "sensors_recorded": sp["recorded"],
        "ida_sensors_in_service": t["fv2_summary"]["ida_2021"]["in_service"],
        "ida_sensors_recorded": t["fv2_summary"]["ida_2021"]["recorded"],
        "published": pub,
    }
    m, s = stats["marks"], stats["sensors"]
    near = re.search(r"deepest modelled depth within (\d+) m", " ".join(f5["notes"]))[1]
    lede = [
        f"A hydrodynamic solver (SFINCS on a {_f(tix.CELL_AREA_M2**0.5, 0)} m grid of the lab's "
        "study area) replayed Hurricane Ida "
        f"({IDA}) and the storm of {DAY} from radar rain; its drainage allowance was calibrated "
        "once "
        "on the city's flood maps and was not tuned on the observations below.",
        f"At Ida's {m['n']} surveyed high-water marks the depth error is {_f(m['rmse_m'])} m RMSE "
        f"(bias {_f(m['bias_m'])} m), and at the {s['n']} FloodNet sensors that recorded {DAY} it "
        f"is {_f(s['rmse_m'])} m (bias {_f(s['bias_m'])} m).",
    ]
    caption = (
        f"Modelled against observed depth. Circles: Ida's {m['n']} high-water marks at "
        f"{stats['marks_sites']} sites (grey: {stats['marks_flagged']} flagged, e.g. inside a "
        f"building footprint); squares: the {s['n']} sensors that recorded {DAY} "
        f"({stats['sensors_in_service']} were in service, "
        f"{stats['sensors_in_service'] - stats['sensors_recorded']} recorded nothing). A published "
        f"model of Ida reports {_f(pub['rmse_calibrated_m'])} m after calibrating on "
        f"{pub['marks']} marks ({_f(pub['rmse_before_calibration_m'])} m before; "
        f"{pub['citation']}). "
        "Limit: a small sample clustered in two neighbourhoods; marks are phone fixes surveyed "
        f"weeks later; sensor positions are approximate, and the deepest depth within {near} m "
        "gives "
        f"a bias of {_f(stats['sensors_near']['bias_m'])} m instead of "
        f"{_f(s['bias_m'])} m. During Ida, FloodNet sensors in service: "
        f"{stats['ida_sensors_in_service']}; recording: {stats['ida_sensors_recorded']}."
    )
    return {"lede": lede, "marks": marks, "sensors": sensors, "stats": stats, "caption": caption}


# --- 2. the emulator (F9) -----------------------------------------------------------------------


def emulator_block(
    f9: dict[str, Any], scores: dict[str, Any], ext: dict[str, Any], figure: dict[str, str]
) -> dict[str, Any]:
    n = f9["numbers"]
    sc = scores["scores"]
    an = n["analogue_baseline"]
    params = {p["name"]: p["value"] for p in f9["parameters"]}
    ds = n["dataset"]
    runs, years = ds["runs"], ds["synthetic_years"]
    rows = [
        {
            "split": "Held-out storms (outside the block)",
            "storms": sc["test"]["storms"],
            "emulator": {
                k: sc["test"][k] for k in ("csi_0.1", "csi_0.3", "rmse_wet_m", "bias_wet_m")
            },
            "copy": an["test"],
            "copy_label": "copy the nearest solver run",
        },
        {
            "split": "Held-out block (new terrain), held-out storms",
            "storms": sc["block"]["storms"],
            "emulator": {
                k: sc["block"][k] for k in ("csi_0.1", "csi_0.3", "rmse_wet_m", "bias_wet_m")
            },
            "copy": an["block"],
            "copy_label": "nearest solver run, read inside the block (not a fair "
            "reference: the emulator sees no solver output there)",
        },
        {
            "split": "Validation storms (model choice)",
            "storms": sc["val"]["storms"],
            "emulator": {
                k: sc["val"][k] for k in ("csi_0.1", "csi_0.3", "rmse_wet_m", "bias_wet_m")
            },
            "copy": None,
            "copy_label": "",
        },
    ]
    test, block, copy = sc["test"][CSI_KEY], sc["block"][CSI_KEY], an["test"][CSI_KEY]
    res = ext["results"]
    boot = n["bootstrap_eal"]
    eal = {
        "solver": res["solver"]["families"]["low"]["eal"],
        "solver_interval": boot["solver"]["low"],
        "extended": res["extended"]["families"]["low"]["eal"],
        "extended_interval": boot["extended"]["low"],
        "like_for_like": res["emulator_on_runs"]["families"]["low"]["eal"],
    }
    hw = n["hardware"]
    train_s = sum(n["training_seconds"].values())
    lede = [
        f"A U-Net was trained on the solver's maximum-depth maps of {ds['splits']['train']} "
        "synthetic storms to give each storm year the solver did not run its own depth map; it "
        "corrects the depth map of the nearest solver run (the training storm closest in total and "
        "peak-hour rain), so it fills the gaps of the catalogue and does not replace the solver.",
        f"On {sc['test']['storms']} held-out storms it scores a critical success index of "
        f"{_f(test, 3)} at {CSI_AT} m, level with copying the nearest solver run ({_f(copy, 3)}); "
        f"on a held-out block of new terrain it scores {_f(block, 3)}, which is weak.",
    ]
    caption = (
        f"{len(n['six_storms'])} held-out storms, from small to large: solver depth, emulator "
        "depth and their "
        "difference (red: emulator shallower), the held-out block dashed, in the lab's depth "
        f"classes. Limit: {_no_ids(scores['fe5'])}"
    )
    rel = [r for r in sc["test"]["reliability"]]
    rel_caption = (
        "Calibration on the held-out storms: the emulator's probability that a cell is wet at "
        f"{CSI_AT} m, binned, against the share of those cells the solver wets; on the diagonal "
        "the "
        f"probability means what it says (expected calibration error {_f(sc['test']['ece'], 4)}). "
        f"Limit: the probability comes from {params['dropout_samples']} dropout passes of one "
        "model, not an ensemble; it is not a calibrated error of depth, and most cells sit in the "
        "lowest bin."
    )
    more = more_years_block(f9, ext) if MORE_YEARS_FIXED else None
    if more:
        sensitivity = (
            f"Sensitivity, {more['years']:,} years ({runs} solver runs and "
            f"{more['years'] - runs:,} emulated, on a fixed set of buildings): expected annual "
            "loss "
            f"{_usd_m(more['eal'], 2)} (bootstrap {_usd_m(more['interval'][0])} to "
            f"{_usd_m(more['interval'][1])}), "
            f"{'inside' if more['inside_solver'] else 'outside'} the solver runs' interval "
            f"({_usd_m(eal['solver_interval'][0])} to {_usd_m(eal['solver_interval'][1])}). "
            f"Limit: an earlier figure of this sensitivity was withdrawn for an input defect "
            f"({CORRECTION}) and recomputed; the {years:,}-year result did not change. Its rarest "
            "years include storms beyond the emulator's training range of rain."
        )
    else:
        sensitivity = (
            "Sensitivity with 5,000 further synthetic years: being recomputed. A defect in the "
            "analogue input of those extra years was found in F8; no figure from that set is "
            "shown until F9 reruns it."
        )
    return {
        "lede": lede,
        "figure": figure,
        "caption": caption,
        "rows": rows,
        "reliability": rel,
        "reliability_caption": rel_caption,
        "ece": sc["test"]["ece"],
        "fe5": _no_ids(scores["fe5"]),
        "runs": runs,
        "years": years,
        "unrun_years": years - runs,
        "splits": ds["splits"],
        "members": n["members"],
        "hardware": hw,
        "torch": f9["software"].get("torch_used") or f9["software"].get("torch"),
        "training_seconds": train_s,
        "prediction_seconds": n["prediction"]["seconds"],
        "steps": params["steps"],
        "eal": eal,
        "more_years_fixed": MORE_YEARS_FIXED,
        "more_years": more,
        "models": models_block(f9),
        "sensitivity": sensitivity,
        "csi_pass": params["csi_pass"],
    }


def more_years_block(f9: dict[str, Any], ext: dict[str, Any]) -> dict[str, Any]:
    """The 6,000-year sensitivity on the fixed building set (F9, after the correction)."""
    notes = " ".join(f9["notes"])
    if CORRECTION not in notes or CORRECTION_NOTE not in notes:
        raise ValueError(f"record f9 does not state the correction {CORRECTION}: keep it unshown")
    res = ext["results"]["extended_more_years_fixed_buildings"]
    boot = f9["numbers"]["bootstrap_eal"]
    eal = res["families"]["low"]["eal"]
    lo, hi = boot["solver"]["low"]
    return {
        "years": res["years"],
        "eal": eal,
        "interval": boot["extended_more_years_fixed_buildings"]["low"],
        "inside_solver": lo <= eal <= hi,
        "fixed_building_set": res["fixed_building_set"],
        "correction": CORRECTION,
    }


def models_block(f9: dict[str, Any]) -> dict[str, Any]:
    """The main model set, the ensemble beside it (a comparison) and the members' band (lowest and
    highest of the members run alone), with the analogue reference, from ``numbers.model_sets``."""
    ms = f9["numbers"]["model_sets"]
    main, ens = ms[MAIN_SET], ms[ENSEMBLE_SET]
    if not main["main"] or ens["main"]:
        raise ValueError(f"model sets: expected {MAIN_SET} main and {ENSEMBLE_SET} a comparison")
    band = ens["band"]
    an = f9["numbers"]["analogue_baseline"]
    keys = ("csi_0.1", "csi_0.3")
    out = {
        "main": {
            "label": main["label"],
            "scores": {s: {k: main["scores"][s][k] for k in keys} for s in ("test", "block")},
            "eal_extended": main["eal"]["extended"]["low"],
        },
        "ensemble": {
            "label": ens["label"],
            "scores": {s: {k: ens["scores"][s][k] for k in keys} for s in ("test", "block")},
            "eal_extended": ens["eal"]["extended"]["low"],
            "eal_interval": ens["eal_interval"]["extended"]["low"],
        },
        "band": {
            "members": len(band["members"]),
            "scores": {s: {k: band["scores"][s][k] for k in keys} for s in ("test", "block")},
            "eal_extended": band["eal_extended"]["low"],
        },
        "reference": {s: {k: an[s][k] for k in keys} for s in ("test", "block")},
        "solver_eal": main["eal"]["solver"]["low"],
        "solver_interval": main["eal_interval"]["solver"]["low"],
    }
    n = out["band"]["members"]
    out["caption"] = (
        f"Critical success index at {CSI_AT} m: the main model (one model, dropout passes), the "
        f"band of the {n} members of an ensemble each run alone (lowest to highest), the ensemble "
        "of the five as a comparison, and the reference of copying the nearest solver run. Limit: "
        "the band is disagreement between members, not the solver's error; the ensemble is shown "
        "as a comparison, and the single model stays the main set (CH-40); inside the held-out "
        "block the reference reads the solver runs there, which the emulator does not see."
    )
    return out


# --- 3. pricing a trigger (F8) ------------------------------------------------------------------


def _metrics(m: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "p_pay",
        "pure_premium",
        "coverage_ratio",
        "expected_shortfall",
        "expected_overpayment",
        "false_negative_rate",
        "false_positive_rate",
        "paid_and_loss",
        "paid_no_loss",
        "unpaid_loss",
        "p_underpayment_in_loss_years",
        "correlation_payout_loss",
        "rmse_payout_vs_loss",
    )
    return {k: m[k] for k in keys} | {"intervals": {k: m["intervals"].get(k) for k in keys}}


def placeholders(r: dict[str, Any]) -> list[dict[str, str]]:
    """Every placeholder scale of F8, named in words with its value (CH-36, item 4)."""
    cd = r["candidate_days"]
    lab = r["labels"]
    return [
        {
            "name": "limit",
            "value": f"{_usd_m(r['limit_usd_2026'])}, the solver runs' 1-in-100 "
            "modelled portfolio loss, not a contract term",
        },
        {
            "name": "payment at the trigger",
            "value": f"{_pc(r['payout_structure']['min_share_of_limit'], 0)}"
            " of the limit, rising linearly to the full limit at the exhaustion point",
        },
        {
            "name": "exhaustion point",
            "value": f"the {r['payout_structure']['exhaustion'].split(' ')[0]} level of each index",
        },
        {
            "name": "index depth",
            "value": f"{_f(r['index_depth_m'], 4)} m (one of the city's flood-map "
            "depth classes) for indices (a), (b) and (c)",
        },
        {"name": "4-connectivity", "value": "flooded cells joined by their edges for index (b)"},
        {
            "name": "loss-year level",
            "value": f"{_usd_m(r['loss_year_level_usd_2026'])}, the "
            f"{_f(r['attach_return_period_y'], 0)}-year modelled portfolio loss, used to judge "
            "basis risk",
        },
        {
            "name": "candidate-day screen",
            "value": f"an AORC hour of {_f(cd['screen_mm'], 0)} mm at a study-area pixel",
        },
        {
            "name": "311 threshold",
            "value": f"more than {_f(lab['k311'], 0)} requests in a day, the "
            f"99th percentile of {lab['dry_days']:,} dry days",
        },
    ]


def pricing_block(r: dict[str, Any], bias: float, years: Any, sensors: Any) -> dict[str, Any]:
    idx = list(tix.INDICES)
    ex_years = r["triggers"]["solver"]["a_share"]["years_at_or_above_exhaustion"]
    att = {i: r["triggers"]["solver"][i]["attachment"] for i in idx}
    triggered = [int((years[i] >= att[i]).sum()) for i in idx]
    level = tpr.EXPECTILE_LEVELS[0]
    trig = {
        s: {
            i: {
                k: r["triggers"][s][i][k]
                for k in (
                    "attachment",
                    "attachment_interval",
                    "exhaustion_100y",
                    "share_of_years_positive",
                )
            }
            | {"attachment_rule": _no_person(r["triggers"][s][i]["attachment_rule"])}
            for i in idx
        }
        for s in ("solver", "extended")
    }
    sets = ["solver", "emulator_on_runs", "extended"] + (["more_years"] if MORE_YEARS_FIXED else [])
    freq = {s: {i: _metrics(r["frequency"][s]["solver_triggers"][i]) for i in idx} for s in sets}
    covers = {
        i: {
            "fixed": _metrics(r["fitted_covers"][i]["covers"]["fixed"]),
            "fitted": _metrics(
                r["fitted_covers"][i]["covers"][f"fitted_{tpr.EXPECTILE_LEVELS[0]:g}_out_of_sample"]
            ),
        }
        for i in idx
    }
    s = freq["solver"]
    lo = min(s[i]["p_pay"] for i in idx)
    hi = max(s[i]["p_pay"] for i in idx)
    t = _f(r["attach_return_period_y"], 0)
    lede = [
        f"Four candidate indices are each given a trigger at their {t}-year level on the "
        f"{r['sets']['solver']['years']} solver runs, and one payout schedule: "
        f"{_pc(r['payout_structure']['min_share_of_limit'], 0)} of the limit at the trigger, "
        f"rising to the full limit at the {_f(tpr.EXHAUST_T, 0)}-year level.",
        f"From the solver runs alone each pays in {_pc(lo)} to {_pc(hi)} of years; the "
        f"{r['sets']['extended']['years']:,}-year set, where the emulator fills the unrun years, "
        "keeps the same triggers and narrows the intervals, and like for like the emulator's "
        "shallow depths make fewer years reach a depth trigger.",
    ]
    caption = (
        f"Share of years in which each index pays, with {IV} bootstrap intervals, triggers set on "
        f"the solver runs ({t}-year level) and applied unchanged to each set. Limit: "
        f"{r['sets']['solver']['years']} solver runs carry the main case; the exhaustion point "
        f"rests on the {_f(ex_years, 0)} largest weighted years; the emulated years carry the "
        f"emulator's error (depths {_f(-100 * bias, 1)} cm shallow on average on held-out storms), "
        f"which no interval holds. The {r['sets']['more_years']['years']:,}-year set is a "
        + (
            "sensitivity (drawn last), recomputed after an input defect "
            f"({CORRECTION}); the {r['sets']['extended']['years']:,}-year set did not change."
            if MORE_YEARS_FIXED
            else "sensitivity being recomputed and is not drawn."
        )
    )
    money_caption = (
        "Money-weighted basis risk on the solver runs. A loss year is one whose modelled "
        "portfolio "
        f"loss reaches the loss-year level ({PH}); coverage ratio = expected payout in loss years "
        "/ "
        "expected loss; shortfall and overpayment are a year's expected payout below and above the "
        f"loss. Limit: every dollar figure scales with the limit ({PH}) and the loss-year level "
        f"({PH}); loss and index come from the same modelled depths for (a) to (c), so they agree "
        "partly by construction."
    )
    covers_caption = (
        f"The fixed schedule against a fitted cover: the conditional expectile (level {level:g}, "
        "the "
        "conditional mean) of loss given the index, fitted by asymmetric least squares on the "
        "triggered solver runs and scored out of sample on two folds. Limit: a labelled "
        f"comparison on {min(triggered)} to {max(triggered)} triggered runs per index; the fixed "
        "schedule stays the main case; "
        f"capped at the same limit ({PH})."
    )
    return {
        "lede": lede,
        "indices": [
            {"id": i, "name": tix.NAMES[i], "short": SHORT[i], "unit": tix.UNITS[i]} for i in idx
        ],
        "sensors": int(len(sensors)),
        "sets": {k: r["sets"][k]["name"] for k in sets},
        "set_order": sets,
        "triggers": trig,
        "frequency": freq,
        "covers": covers,
        "placeholders": placeholders(r),
        "limit_usd": r["limit_usd_2026"],
        "loss_year_usd": r["loss_year_level_usd_2026"],
        "attach_return_period_y": r["attach_return_period_y"],
        "exhaust_return_period_y": tpr.EXHAUST_T,
        "min_share": r["payout_structure"]["min_share_of_limit"],
        "caption": caption,
        "money_caption": money_caption,
        "covers_caption": covers_caption,
    }


# --- 4. one real storm ---------------------------------------------------------------------------


def _pilot(root: Path) -> list[dict[str, str]]:
    """The New York pilot, as its sponsors and the press reported it (facts
    ``nyc-parametric-pilot``): passages quoted from the facts file, with who said it; the cover's
    own terms are not public."""
    src = load(root / paths.FACTS.relative_to(paths.ROOT) / f"{PILOT}.toml")
    f = {x.name: x for x in src.facts}
    swiss = _between(f["identifier"].passage, "the percentage of each insured", "issue a payment")
    deriv = _between(f["release"].passage, "we ultimately executed", "as a derivative")
    steps = _between(f["depth_threshold"].passage, "a 10-step trigger", "$1.1 million")
    city = _between(f["coverage_time"].passage, "no rainfall event", "trigger a payout")
    later = _between(f["coverage_time"].observed, "The policy was active", "not paid out")
    who_city = re.search(
        r"THE CITY, (Samantha Maldonado), datePublished (\d{4}-\d\d-\d\d)",
        f["coverage_time"].passage,
    )
    who_later = re.search(r"\(Claims Journal, (\d{4}-\d\d-\d\d)\)", f["coverage_time"].observed)
    if not (who_city and who_later):
        raise ValueError(f"{PILOT}: the press reports' bylines or dates were not found")
    return [
        {
            "who": "Swiss Re, Annual Report 2023 (the risk taker)",
            "text": f"“{swiss}”.",
            "url": f["identifier"].source_url,
        },
        {
            "who": "Environmental Defense Fund, report of October 2023 (a sponsor)",
            "text": f"“{deriv}”, with “{steps}”.",
            "url": f["release"].source_url,
        },
        {
            "who": f"THE CITY, {who_city[1]}, {who_city[2]} (press)",
            "text": f"“{city}”.",
            "url": f["coverage_time"].source_url,
        },
        {"who": f"Claims Journal, {who_later[1]} (press)", "text": f"“{later}”.", "url": ""},
        {
            "who": "Not public",
            "text": "the four neighbourhoods, the threshold and the depth that "
            "counts as inundated (sponsor's report and the press; facts file " + PILOT + ").",
            "url": "",
        },
    ]


def storm_day_block(root: Path, r: dict[str, Any], f8: dict[str, Any]) -> dict[str, Any]:
    panel = r["storm_panel"][DAY]["indices"]
    rc = f8["tables"]["rain_source_check"]["storms"][DAY]
    rows = []
    for i in tix.INDICES:
        p = panel[i]
        row = {
            "id": i,
            "name": tix.NAMES[i],
            "short": SHORT[i],
            "value": p["value"],
            "attachment": p["attachment"],
            "exhaustion": p["exhaustion"],
            "paid": p["paid"],
            "share_of_limit": p["payout_share_of_limit"],
        }
        if i in ("a_share", "b_largest_m2"):
            row["nearest_run"] = p["analogue_value"]
            row["emulator_aorc"] = rc["indices"]["emulator_aorc"][i]
            row["emulator_mrms"] = rc["indices"]["emulator_mrms"][i]
        if i == "c_sensors":
            row["modelled"] = p["modelled"]
            row["sensors_in_service"] = p["sensors_in_service"]
            row["sensors_above_depth"] = p["sensors_above_depth"]
        if i == "d_peak_1h_mm":
            row["mrms"] = rc["mrms"]["study_area_peak_hour_mm"]
        rows.append(row)
    split = rc["split_a_share"]
    rain = {
        "aorc_peak_mm": rc["aorc"]["study_area_peak_hour_mm"],
        "mrms_peak_mm": rc["mrms"]["study_area_peak_hour_mm"],
        "aorc_total_mm": rc["aorc"]["study_area_total_mm"],
        "mrms_total_mm": rc["mrms"]["study_area_total_mm"],
        "rain_share": split["rain_share"],
        "emulator_share": split["emulator_share"],
        "separable": split["separable"],
    }
    paid = [x for x in rows if x["paid"]]
    d = next(x for x in rows if x["id"] == "d_peak_1h_mm")
    lede = [
        f"On {DAY}, {len(paid)} of the "
        f"{len(rows)} indices would have paid at their {_f(r['attach_return_period_y'], 0)}-year "
        f"triggers in the lab's study area; the rain index would not, because its peak hour was "
        f"{_f(d['value'], 1)} mm in AORC, the rain record the trigger was set on, against a "
        f"{_f(d['attachment'], 1)} mm trigger.",
        f"The radar record (MRMS) has {_f(rain['mrms_peak_mm'], 1)} mm in the same hour, so the "
        "index pays on one rain product and not on the other; and of the gap between the solver "
        "replay and the emulator on AORC rain that day, about "
        f"{_pc(rain['rain_share'], 0)} is the rain data and {_pc(rain['emulator_share'], 0)} the "
        "emulator.",
    ]
    caption = (
        f"Each index on {DAY} as a multiple of its trigger (1 = the trigger; log scale). Black: "
        "the "
        "main case (indices (a), (b) on the solver's replay of the storm with radar rain; (c) the "
        "sensors that recorded; (d) AORC rain). Coloured: the nearest solver run, the emulator on "
        "AORC rain and on MRMS rain, and (d) read on MRMS. Limit: the lab's own study area, "
        f"indices and triggers ({PH}s: index depth, 4-connectivity, payment at the trigger), not "
        "the pilot's contract and not a verdict on it; one storm."
    )
    return {
        "lede": lede,
        "rows": rows,
        "rain": rain,
        "caption": caption,
        "pilot": _pilot(root),
        "day": DAY,
    }


# --- 5. noisy labels -----------------------------------------------------------------------------


def no_precedent(path: Path = PRIOR_ART) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    head = "**Where the lab's approach has no published precedent found**"
    i = lines.index(head)
    caveat = lines[i + 1].strip()
    items = []
    for line in lines[i + 2 :]:
        if line.startswith("## "):
            break
        if line.startswith("- ") and line[2:].startswith(NO_PRECEDENT):
            items.append(
                _no_ids(_md(re.split(r"(?<=[.:])\s", line[2:], maxsplit=1)[0])).rstrip(":.")
            )
    if len(items) != len(NO_PRECEDENT):
        raise ValueError(f"{path.name}: expected {len(NO_PRECEDENT)} lines, found {len(items)}")
    return {"caveat": _md(caveat), "items": items, "source": str(path.relative_to(paths.ROOT))}


def labels_block(r: dict[str, Any], f8: dict[str, Any], figure: dict[str, str]) -> dict[str, Any]:
    fu = r["fusion"]
    per = fu["per_source"]
    sources = [
        {
            "id": s,
            "name": tlab.NAMES[s],
            "observed_days": per[s]["observed_days"],
            "reports": per[s]["reports"],
            "sensitivity": per[s]["sensitivity"],
            "sensitivity_interval": per[s]["sensitivity_interval"],
            "specificity": per[s]["specificity"] if per[s]["specificity_identifiable"] else None,
            "specificity_interval": per[s]["specificity_interval"]
            if per[s]["specificity_identifiable"]
            else None,
        }
        for s in tlab.SOURCES
    ]
    cols = [
        ("a_share", "nearest solver run (main)"),
        ("a_share_emulated", "emulator on the day's rain"),
        ("b_largest_m2", "nearest solver run (main)"),
        ("b_largest_m2_emulated", "emulator on the day's rain"),
        ("c_sensors", "recorded"),
        ("d_peak_1h_mm", "AORC"),
    ]
    scores = []
    for col, how in cols:
        s = r["scores"][col]
        base = col.removesuffix("_emulated")
        scores.append(
            {
                "column": col,
                "index": base,
                "name": tix.NAMES[base],
                "how": how,
                **{
                    k: s[k]
                    for k in (
                        "days",
                        "flood_days",
                        "days_paid",
                        "precision",
                        "recall",
                        "pr_auc",
                        "precision_interval",
                        "recall_interval",
                        "pr_auc_interval",
                    )
                },
            }
        )
    ft8 = next(n for n in f8["notes"] if n.startswith("FT8"))
    ft8 = _no_ids(re.split(r"\. The prior-art survey", ft8)[0] + ".")
    cd = r["candidate_days"]
    lede = [
        f"There is no clean record of which days flooded, so {fu['days']} candidate rain days "
        f"({cd['first'][:4]}–{cd['last'][:4]}) are labelled from five noisy sources (flood "
        "insurance claims, 311 calls, FloodNet sensors, NOAA Storm Events and news) by a "
        "latent-class "
        f"model (Dawid–Skene) that estimates each source's error rates, giving {fu['flood_days']} "
        "fused flood days.",
        f"Each index is then scored against that label: every index that paid, paid on a fused "
        f"flood day (precision {_f(min(x['precision'] for x in scores), 2)}), but none found more "
        f"than {_pc(max(x['recall'] for x in scores), 0)} of them (recall), so a trigger set for "
        "rare years misses most of the days people report as floods.",
    ]
    caption = (
        f"Candidate days {cd['first'][:4]}–{cd['last'][:4]}: each source's reports, the fused "
        "probability of a flood day and the days each index would have paid. Limit: the fused "
        f"label is an estimate under the model's assumption that sources are independent given the "
        f"day, not truth; with only {fu['flood_days']} fused flood days the intervals are wide; "
        f"counting a missing news report as 'no flood' instead of unlabelled gives "
        f"{fu['flood_days_groundsource_as_negative']} flood days. Candidate-day screen and 311 "
        f"threshold are {PH}s."
    )
    return {
        "lede": lede,
        "figure": figure,
        "caption": caption,
        "sources": sources,
        "scores": scores,
        "prior": fu["prior"],
        "prior_interval": fu["prior_interval"],
        "flood_days": fu["flood_days"],
        "flood_days_groundsource_as_negative": fu["flood_days_groundsource_as_negative"],
        "flood_days_vote": fu["flood_days_vote"],
        "days": fu["days"],
        "ft8": ft8,
        "no_precedent": no_precedent(),
    }


# --- 6. how it was checked; limits; the opening --------------------------------------------------


def checks_block(root: Path, records: dict[str, dict[str, Any]]) -> dict[str, Any]:
    g = gallery_block(root)
    stages = ("f5", "f8", "f9")
    cards = [c for c in g["records"] if c["id"] in stages]
    lede = [
        f"Every stage writes a check record with its rules, its numbers and a verdict, and every "
        f"source a facts file read from its publisher: {len(g['records'])} records and "
        f"{len(g['sources'])} sources are in the test gallery.",
        "The three records behind this page are listed below; the gallery shows each with its "
        "figures and the rules it was judged by.",
    ]
    caption = (
        "The check records behind this page, with their verdicts. Limit: a pass means the stage's "
        "own rules held (planted faults caught, second readers agreeing, sample sizes printed); "
        "model against observation is reported, not judged, and nothing here was reviewed outside "
        "the lab."
    )
    return {
        "lede": lede,
        "records": len(g["records"]),
        "sources": len(g["sources"]),
        "cards": cards,
        "caption": caption,
        "checks": {
            s: [{"name": c["name"], "passed": c["passed"]} for c in records[s]["checks"]]
            for s in stages
        },
    }


def limits(root: Path) -> list[dict[str, Any]]:
    f9 = _bullets(root / F9_REPORT.relative_to(paths.ROOT), "## Limits")
    if not MORE_YEARS_FIXED:
        f9 = [
            x + " (That sensitivity is being recomputed.)" if "6,000-year" in x else x for x in f9
        ]
    return [
        {"from": "The emulator (F9)", "items": f9},
        {
            "from": "Triggers and labels (F8)",
            "items": _bullets(root / F8_REPORT.relative_to(paths.ROOT), "## Limits"),
        },
    ]


def opening(page: dict[str, Any]) -> dict[str, Any]:
    em, pr, sd = page["emulator"], page["pricing"], page["storm_day"]
    test = em["rows"][0]
    lo = min(v["p_pay"] for v in pr["frequency"]["solver"].values())
    hi = max(v["p_pay"] for v in pr["frequency"]["solver"].values())
    paid = sum(r["paid"] for r in sd["rows"])
    rain_name = "the rain index" + (
        "" if next(r for r in sd["rows"] if r["id"] == "d_peak_1h_mm")["paid"] else " (unpaid)"
    )
    sentences = [
        "This draft shows a neural flood model built and tested for one Brooklyn neighbourhood "
        "(Williamsburg and Greenpoint) and tied to the payout of a parametric flood cover.",
        f"A hydrodynamic solver ran {em['runs']} synthetic storm years and two real storms; a "
        f"U-Net trained on those runs gives the other {em['unrun_years']:,} years of a "
        f"{em['years']:,}-year set their own depth maps; four trigger indices are priced on both "
        "and scored against flood days labelled from five noisy sources.",
        "Each section has one figure and two sentences; every number is read from the lab's "
        "committed check records and data files, and each figure states its limit.",
    ]
    result = (
        f"Result: on held-out storms the emulator is level with copying the nearest solver run "
        f"(critical success index {_f(test['emulator']['csi_0.1'], 3)} against "
        f"{_f(test['copy']['csi_0.1'], 3)}); triggers set on the solver runs pay in "
        f"{_pc(lo)} to {_pc(hi)} of years; on {sd['day']}, {paid} of {len(sd['rows'])} indices "
        f"would have paid, and {rain_name} turns on which rain record the contract names."
    )
    # the answer in three figures beside the opening (design step 3), the same numbers as the result
    figures = [
        {
            "label": "Neural model's skill on held-out storms",
            "value": _f(test["emulator"]["csi_0.1"], 3),
            "note": f"critical success index; copying the nearest solver run scores "
            f"{_f(test['copy']['csi_0.1'], 3)}",
        },
        {
            "label": "Triggers pay",
            "value": f"{_pc(lo)} to {_pc(hi)}",
            "note": "of years, set on the solver runs",
        },
        {
            "label": f"On {sd['day']}",
            "value": f"{paid} of {len(sd['rows'])}",
            "note": f"indices would have paid; {rain_name} turns on the rain record named",
        },
    ]
    return {"sentences": sentences, "result": result, "figures": figures}


# --- the whole file ------------------------------------------------------------------------------


def build(root: Path = paths.ROOT) -> dict[str, Any]:
    records = _records(root)
    data = root / DATA.relative_to(paths.ROOT)
    r = json.loads((data / "f8" / "results.json").read_text(encoding="utf-8"))
    scores = json.loads((data / "f9" / "scores.json").read_text(encoding="utf-8"))
    ext = json.loads((data / "f9" / "extended.json").read_text(encoding="utf-8"))
    page: dict[str, Any] = {
        "generated_by": "python -m flood_lab.page2",
        "draft": True,
        "software": records["f8"]["software"],
        "sources": {
            "f5": "site/flood/tests/records/f5.json",
            "f8": "site/flood/data/f8/results.json, site/flood/tests/records/f8.json",
            "f9": "site/flood/data/f9/scores.json, extended.json, site/flood/tests/records/f9.json",
        },
        "depth_scale": depth_scale.as_json(),
        "storm": storm_block(records["f5"]),
        "emulator": emulator_block(records["f9"], scores, ext, _figure(root, records, "emulator")),
        "pricing": pricing_block(
            r,
            scores["scores"]["test"]["bias_wet_m"],
            pd.read_csv(data / "f8" / "years_solver.csv"),
            pd.read_csv(data / "f8" / "sensors_synthetic.csv"),
        ),
        "storm_day": storm_day_block(root, r, records["f8"]),
        "labels": labels_block(r, records["f8"], _figure(root, records, "labels")),
        "checks": checks_block(root, records),
        "limits": limits(root),
    }
    page["opening"] = opening(page)
    return _round(page)


def render(root: Path = paths.ROOT) -> str:
    text = json.dumps(build(root), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    for name in LAB_PEOPLE:
        if name in text:
            raise ValueError(f"page2.json would name {name}: the public page names no lab person")
    return text


def main() -> int:
    write_text_atomic(OUT, render())
    print(f"Flood page 2: wrote {OUT.relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
