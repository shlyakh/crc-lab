"""C6: coastal expected annual loss, the raise, and the combination with rain (FR-7, FR-8).

* **Coastal loss.** The C5 depth-frequency curve, completed as the rain pipeline completes its
  curves (``metrics.complete``: years rarer than the curve's end count at the end's depth, a lower
  bound), through the family's CRC impact (``Impact.expectation``), times the replacement value
  [P] of ``exposures.csv``. Curve per family: ``event_loss.substation_choice``.
* **The raise** (requirements section 6 item 5). Unprotected: equipment raised 0.9 m, the damage
  curve read at depth - 0.9 m (``f7_run.impacts_for(entries, "FM1", 0.9)``, the rain study's FM1),
  project life ``LIVES["FM1"]``. Farragut protected: wall crest from +14.0 ft to +16.95 ft NAVD88,
  a second protected transfer with the higher design level, life ``LIVES["FM2"]``. A wall crest
  does not change the depth rain leaves inside the yard, so its rain benefit is taken as 0 [P].
* **Rain only.** ``single_asset.run(site, 0.9, root)``, unchanged; its per-year losses are the
  same CRC tables (``event_loss.substation_tables`` -> ``event_loss.annual``).
* **Combination** (independent). P(wet) = 1 - (1 - p_rain)(1 - p_coast); expected annual loss is
  the sum. Tail figures: the rain catalogue's 1,000 synthetic years (each run repeated by its
  whole-number weight) paired with 1,000 coastal years: one uniform draw per year and an
  independent permutation from ``numpy.random.default_rng(SEED)``, the draws stratified (one
  per 1/1000 of annual probability, then shuffled); each draw's annual-maximum level
  is the hazard level at return period 1 / (1 - u) (inverse transform); depth through the
  transfer, loss through the impact; losses summed year by year. 1-in-T is the rain study's tools'
  convention (``metrics.tools_level``). Separate 1-in-100 losses are never added.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from flood_lab import paths
from flood_lab.coastal import datums, hazard, sites
from flood_lab.coastal import depth_frequency as df
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import coastal_crc, crc_adapter, f7_run
from flood_lab.risk import event_loss as el
from flood_lab.risk import metrics as mx

RAISE_M = 0.9
OUT_OF_SERVICE_M = (1.25, 0.5)
#: FR-8 pairing seed (requirements 6 item 9)
SEED = 20261130
TAIL_YEARS = (10, 50, 100)
#: saltwater sensitivity: rain-case damage x factor [P] (requirements 6 item 7, 12.7)
SALT_FACTORS = (0.17, 0.31, 0.80, 1.0)
SALT_DEFAULT = 0.31
RATES = {bc.FEMA_RATE: "7%", bc.SENSITIVITY_RATE: "3.1%"}
RAIN_REGRESSION = Path(__file__).resolve().parent / "data" / "rain_regression.json"
TRANSFER = paths.SITE / sites.TRANSFER_CSV
MEASURES = {
    "unprotected": ("FM1", "equipment raised 0.9 m"),
    "protected": ("FM2", "wall crest +14.0 ft to +16.95 ft NAVD88"),
}
HEADLINE_CASE = {s: ("protected" if s in df.DESIGN_LEVELS else "unprotected") for s in df.SITES}


def stress_shift_m() -> float:
    return float(datums.planning_values()["sea_level"]["stress_2050_m"])


def cost_benchmarks() -> dict[str, Any]:
    c = datums.planning_values()["cost_benchmarks"]
    return {
        "tag": c["tag"],
        "note": c["note"],
        "section": c["section"],
        "usd": dict(zip(c["names"], c["usd"], strict=True)),
        "final": list(c.get("final", [])),
    }


# --- pieces --------------------------------------------------------------------------------------


def base_impacts() -> dict[str, Any]:
    return crc_adapter.substation_impacts()


def raised_impacts() -> dict[str, Any]:
    return f7_run.impacts_for(crc_adapter.load()["substation_curves"], "FM1", RAISE_M)


def expected_ratio(dc: df.DepthCurve, impact) -> float | None:
    """Expected annual damage ratio; 0 when dry to the curve's end; None when flagged."""
    if dc.status == df.STATUS_FLAG:
        return None
    if dc.status == df.STATUS_DRY:
        return 0.0
    return coastal_crc.expectation(impact, df.law(dc))


def tail_ratio(dc: df.DepthCurve, impact) -> float:
    """The part of ``expected_ratio`` from years rarer than the curve's end: the completion holds
    the end's depth over the last 1 / T_end of probability, so it is (1 / T_end) r(depth at the
    end); 0 when dry to the end or flagged."""
    if dc.status != df.STATUS_WET:
        return 0.0
    return float(coastal_crc.evaluate(impact, np.array([dc.values[-1]]))[0]) / dc.t_end_y


def measure_ratios(base_dc: df.DepthCurve, measure_dc: df.DepthCurve, base_impact, impact):
    """A measure against its baseline with the years beyond the curve's end treated alike.

    The baseline counts the years rarer than the curve's end at the end's depth (a lower bound,
    nothing being known there). When the measure's curve is dry to the end while the baseline is
    wet inside it (a wall raised above the level at the curve's end), the measure is given the
    same years at the baseline's end depth: no credit is taken for years beyond the curve's end,
    and ``avoided`` is the baseline's loss from years inside the curve less the measure's.
    ``avoided_upper`` is the full credit (the measure's own curve, 0 beyond the end): the upper
    end of the range. Elsewhere both sides already hold the same end depth (the equipment raise
    reads one depth curve; a raised wall inside the curve fills to the same depth) and the two
    are equal. Ratios per unit value; None where either side is flagged."""
    r0 = expected_ratio(base_dc, base_impact)
    r1 = expected_ratio(measure_dc, impact)
    if r0 is None or r1 is None:
        return {
            k: None
            for k in (
                "baseline",
                "measure",
                "measure_full_credit",
                "avoided",
                "avoided_upper",
                "tail_baseline",
            )
        }
    tail0 = tail_ratio(base_dc, base_impact)
    m = r1
    if measure_dc.status == df.STATUS_DRY and base_dc.status == df.STATUS_WET:
        m = r1 + tail0
    return {
        "baseline": r0,
        "measure": m,
        "measure_full_credit": r1,
        "avoided": r0 - m,
        "avoided_upper": r0 - r1,
        "tail_baseline": tail0,
    }


def break_evens(avoided: float, life: bc.Life) -> dict[str, float]:
    return {
        f"{label}_{k}": bc.break_even(avoided, rate, years)
        for rate, label in RATES.items()
        for k, years in (("main", life.main), ("low", life.low), ("high", life.high))
    }


def combine_p(p_rain: float, p_coast: float) -> float:
    return 1.0 - (1.0 - p_rain) * (1.0 - p_coast)


def combine_eal(rain: float, coast: float) -> float:
    return rain + coast


#: sampling design of the coastal years (FR-8)
SAMPLING = "stratified: one draw per 1/1000 of annual probability, then shuffled"


def draws(n: int, seed: int = SEED) -> tuple[np.ndarray, np.ndarray]:
    """Stratified coastal draws: one uniform in each of the ``n`` equal strata of probability,
    ``u_i = (i + U_i) / n``, then an independent permutation pairing coastal year i with rain year
    perm[i]; both from one generator. Each draw is still uniform and independent of the rain year
    it meets; the ``n`` coastal years cover the distribution evenly."""
    rng = np.random.default_rng(seed)
    u = (np.arange(n) + rng.random(n)) / n
    perm = rng.permutation(n)
    return u, perm


def simulate_coastal(u, tr, cv, dc: df.DepthCurve, impact, value: float) -> dict[str, Any]:
    """Depth and loss in each coastal year from its uniform draw (inverse transform)."""
    u = np.asarray(u, float)
    n = len(u)
    if dc.status == df.STATUS_FLAG:
        return {
            "depth": np.full(n, np.nan),
            "loss": np.full(n, np.nan),
            "beyond_end": 0,
            "below_curve": 0,
            "below_curve_wet": 0,
        }
    with np.errstate(divide="ignore"):
        t = 1.0 / (1.0 - u)
    below = t < cv.return_period_y[0]
    beyond = t > dc.t_end_y
    inside = ~below & ~beyond
    depth = np.zeros(n)
    levels = np.minimum(np.asarray(cv.level(t[inside]), float), tr.top_m)
    depth[inside] = [tr.depth(float(z)) for z in levels]
    lowest = float(cv.levels_shifted_m[0])
    wet_below = tr.depth(min(lowest, tr.top_m)) > 0
    if wet_below:
        depth[below] = np.nan
    depth[beyond] = dc.values[-1]
    loss = coastal_crc.evaluate(impact, np.nan_to_num(depth)) * value
    loss[np.isnan(depth)] = np.nan
    return {
        "depth": depth,
        "loss": loss,
        "beyond_end": int(beyond.sum()),
        "below_curve": int(below.sum()),
        "below_curve_wet": int(below.sum()) if wet_below else 0,
    }


def stratified_se(values) -> float:
    """Standard error of the mean of one draw per equal stratum, by the collapsed-strata
    estimator (adjacent strata paired: var = sum (y_2k - y_2k+1)^2 / n^2); conservative."""
    y = np.asarray(values, float)
    n = len(y) - len(y) % 2
    d = y[0:n:2] - y[1:n:2]
    return float(math.sqrt(np.sum(d**2)) / len(y))


def expand_years(labels, weights, values) -> dict[str, Any]:
    w = np.asarray(weights, float)
    if not np.allclose(w, np.round(w), rtol=0, atol=1e-9):
        raise ValueError("run weights are not whole numbers of years")
    k = np.round(w).astype(int)
    ids = [f"{lab}/{i}" for lab, n in zip(labels, k, strict=True) for i in range(n)]
    return {"ids": ids, "values": np.repeat(np.asarray(values, float), k)}


def one_in(values, years: float) -> float:
    v = np.asarray(values, float)
    return mx.tools_level(v, np.full(len(v), 1.0 / len(v)), years)


def rain_exceed(pairs, x: float) -> float:
    """P(depth > x) from the rain card's [value, P(X > value)] pairs."""
    below = [p for v, p in pairs if v <= x + 1e-12]
    return float(below[-1]) if below else 1.0


def rain_depth_at(pairs, years: float) -> float:
    """Tools' 1-in-T depth: the largest value whose P(X >= value) reaches 1/T."""
    best = float(pairs[0][0])
    for (_, p_prev), (x, _) in zip(pairs, pairs[1:], strict=False):
        if p_prev >= (1.0 / years) * (1 - 1e-9):
            best = float(x)
    return best


def _oos(dc: df.DepthCurve, x: float, raise_m: float = 0.0) -> dict[str, Any]:
    return df.out_of_service(dc, x, raise_m)


def fmt_p(entry: dict[str, Any] | float | None) -> str:
    if isinstance(entry, dict):
        if entry.get("p") is not None:
            return f"{entry['p']:.6g}"
        if entry.get("below") is not None:
            return f"<{entry['below']:.4g}"
        return "flagged"
    return "" if entry is None else f"{entry:.6g}"


# --- coastal (cache-free) ------------------------------------------------------------------------


def coastal_table(band: hazard.HazardBand, source: str, curves_band: dict | None = None):
    """Every site x case x hazard source x family x value level from committed data."""
    transfers = sites.load_transfers(TRANSFER, source)
    exposures = el.read_exposures()
    choice = el.substation_choice(exposures)
    values = exposures.set_index("LocNumber")
    base, raised = base_impacts(), raised_impacts()
    curves_band = band.curves if curves_band is None else curves_band
    dcs, raised_dcs, rows = {}, {}, []
    for site, name in df.SITES.items():
        for case, tr in df.cases(site, transfers[site]).items():
            for src, cv in curves_band.items():
                kw = {"site": site, "hazard_source": src, "transfer_source": source}
                dc = df.depth_curve(tr, cv, case=case, name=name, cap_y=band.cap_y, **kw)
                dcs[(site, case, src)] = dc
                kind, label = MEASURES[case]
                if case == "protected":
                    tr_r = transfers[site].protected(df.RAISED_DESIGN_LEVEL_M)
                    dr = df.depth_curve(
                        tr_r, cv, case="protected_raised", name=name, cap_y=band.cap_y, **kw
                    )
                    raised_dcs[(site, case, src)] = dr
                    oos_r = {x: _oos(dr, x) for x in OUT_OF_SERVICE_M}
                else:
                    dr = dc
                    oos_r = {x: _oos(dc, x, RAISE_M) for x in OUT_OF_SERVICE_M}
                oos_b = {x: _oos(dc, x) for x in OUT_OF_SERVICE_M}
                life = bc.LIVES[kind]
                for fam in el.FAMILIES:
                    cid = choice[site][fam]
                    impact = base[cid] if case == "protected" else raised[cid]
                    mr = measure_ratios(dc, dr, base[cid], impact)
                    for level in el.VALUE_LEVELS:
                        value = float(values.loc[site, f"value_{level}_usd_2026"])

                        def usd(key, mr=mr, value=value):
                            return None if mr[key] is None else mr[key] * value

                        e0, e1, av, av_up = (
                            usd(k) for k in ("baseline", "measure", "avoided", "avoided_upper")
                        )
                        tail = usd("tail_baseline")
                        rows.append(
                            {
                                "site": site,
                                "name": name,
                                "case": case,
                                "hazard_source": src,
                                "transfer_source": source,
                                "family": fam,
                                "curve_id": cid,
                                "value_level": level,
                                "value_usd": value,
                                "status": dc.status,
                                "p_wet": dc.p_wet,
                                "p_wet_below": dc.p_wet_below,
                                "t_end_y": dc.t_end_y,
                                "end_bound": ", ".join(dc.end_bound),
                                "depth_100y_m": dc.depths[100],
                                "depth_500y_m": dc.depths[500],
                                "eal": e0,
                                "eal_beyond_curve_end": tail,
                                "tail_share": (None if not e0 else tail / e0),
                                "eal_raised": e1,
                                "eal_raised_full_credit": usd("measure_full_credit"),
                                "avoided": av,
                                "avoided_upper": av_up,
                                "measure_dry_to_end": dr.status == df.STATUS_DRY
                                and dc.status == df.STATUS_WET,
                                "measure": f"{kind}: {label}",
                                "life_y": [life.main, life.low, life.high],
                                **{
                                    f"break_even_{k}": v
                                    for k, v in break_evens(av or 0.0, life).items()
                                },
                                **{
                                    f"break_even_upper_{k}": v
                                    for k, v in break_evens(av_up or 0.0, life).items()
                                },
                                "oos": {
                                    f"{x:g}": {"baseline": oos_b[x], "raised": oos_r[x]}
                                    for x in OUT_OF_SERVICE_M
                                },
                                "flags": "; ".join(dc.flags + dr.flags),
                            }
                        )
    return {"curves": dcs, "raised": raised_dcs, "rows": rows, "transfers": transfers}


# --- rain (needs the cache) ----------------------------------------------------------------------


def rain_figures(root: Path, site_ids) -> dict[str, dict[str, Any]]:
    from flood_lab.risk import single_asset

    out = {}
    life = bc.LIVES["FM1"]
    for site in site_ids:
        card = single_asset.run(site, RAISE_M, root)
        pairs = card["depth"]["exceedance"]
        fams = card["families"]
        eal = {f: {lv: v["eal_baseline"] for lv, v in fams[f]["levels"].items()} for f in fams}
        avoided = {f: {lv: v["avoided_eal"] for lv, v in fams[f]["levels"].items()} for f in fams}
        out[site] = {
            "wet_share_of_years": card["depth"]["wet_share_of_years"],
            "max_lead_depth_m": card["depth"]["max_lead_m"],
            "exceedance": pairs,
            "eal": eal,
            "avoided": avoided,
            "break_even": {
                f: {lv: break_evens(a, life) for lv, a in avoided[f].items()} for f in fams
            },
            "depth_100y_m": rain_depth_at(pairs, 100),
            "depth_500y_m": rain_depth_at(pairs, 500),
            "oos": {
                f"{x:g}": {
                    "baseline": rain_exceed(pairs, x),
                    "raised": rain_exceed(pairs, x + RAISE_M),
                }
                for x in OUT_OF_SERVICE_M
            },
            "hazus_outage": card["outage"],
        }
    return out


def rain_years(root: Path, site_ids) -> dict[str, Any]:
    """Each site's rain loss (mid value) per family in each of the catalogue's synthetic years,
    and whether the year is wet, from the same CRC tables as ``single_asset.run``."""
    from flood_lab.hazard import catalogue
    from flood_lab.risk import single_asset

    cat = el.read_catalogue(root)
    exposures = el.read_exposures()
    out: dict[str, Any] = {"sites": {}}
    for site in site_ids:
        lead = single_asset.read_lead(root, cat, site)
        one = exposures[exposures["LocNumber"] == site]
        tables = el.substation_tables(
            cat,
            one,
            lead[:, None],
            [site],
            dry_below_m=catalogue.WET_M,
            value_column="value_mid_usd_2026",
        )
        per = {}
        for fam in el.FAMILIES:
            a = el.annual(tables[fam])
            if tuple(a.years.year_ids) != tuple(cat.labels):
                raise ValueError("annual losses are not in catalogue order")
            per[fam] = expand_years(cat.labels, cat.weights, a.components[site])["values"]
        wet = expand_years(cat.labels, cat.weights, (lead >= catalogue.WET_M).astype(float))
        out["sites"][site] = {"loss": per, "wet": wet["values"] > 0}
        out["ids"] = wet["ids"]
    out["weights_whole"] = True
    out["runs"] = len(cat.labels)
    out["m"] = cat.m
    return out


# --- combination ---------------------------------------------------------------------------------


def combined_rows(coastal: dict, rain: dict) -> list[dict[str, Any]]:
    """Long rows: rain, coastal and combined per site x case x hazard source x family x level."""
    rows = []
    for r in coastal["rows"]:
        site, fam, lv = r["site"], r["family"], r["value_level"]
        rn = rain[site]
        base = {k: r[k] for k in ("site", "name", "case", "hazard_source", "transfer_source")}
        base |= {"family": fam, "value_level": lv}
        rain_av_this = rn["avoided"][fam][lv] if r["case"] == "unprotected" else 0.0
        kind = MEASURES[r["case"]][0]
        life = bc.LIVES[kind]
        rain_row = {
            **base,
            "hazard": "rain",
            "p_wet": rn["wet_share_of_years"],
            "depth_100y_m": rn["depth_100y_m"],
            "eal": rn["eal"][fam][lv],
            "eal_raised": rn["eal"][fam][lv] - rn["avoided"][fam][lv],
            "avoided": rn["avoided"][fam][lv],
            "avoided_upper": rn["avoided"][fam][lv],
            "tail_share": None,
            "measure": "FM1: equipment raised 0.9 m",
            **{f"break_even_{k}": v for k, v in rn["break_even"][fam][lv].items()},
            **{f"break_even_upper_{k}": v for k, v in rn["break_even"][fam][lv].items()},
            "oos": rn["oos"],
            "flags": "",
        }
        coast_row = {**base, "hazard": "coastal", **{k: r[k] for k in r if k not in base}}
        coast_row["p_wet"] = (
            r["p_wet"]
            if r["status"] == df.STATUS_WET
            else ({"below": r["p_wet_below"]} if r["status"] == df.STATUS_DRY else None)
        )
        comb_eal = None if r["eal"] is None else combine_eal(rn["eal"][fam][lv], r["eal"])
        comb_raised = (
            None
            if r["eal_raised"] is None
            else combine_eal(rn["eal"][fam][lv] - rain_av_this, r["eal_raised"])
        )
        comb_av = None if comb_eal is None else comb_eal - comb_raised
        comb_av_up = None if r["avoided_upper"] is None else rain_av_this + r["avoided_upper"]
        if r["status"] == df.STATUS_WET:
            p_comb: Any = combine_p(rn["wet_share_of_years"], r["p_wet"])
        elif r["status"] == df.STATUS_DRY:
            p_comb = {
                "at_least": rn["wet_share_of_years"],
                "below": combine_p(rn["wet_share_of_years"], r["p_wet_below"]),
            }
        else:
            p_comb = None
        oos = {}
        for x, v in r["oos"].items():
            oos[x] = {}
            for which in ("baseline", "raised"):
                pr = (
                    rn["oos"][x][which]
                    if (which == "baseline" or kind == "FM1")
                    else (rn["oos"][x]["baseline"])
                )
                c = v[which]
                if c["p"] is not None:
                    oos[x][which] = combine_p(pr, c["p"])
                elif c["below"] is not None:
                    oos[x][which] = {"at_least": pr, "below": combine_p(pr, c["below"])}
                else:
                    oos[x][which] = None
        comb_row = {
            **base,
            "hazard": "combined",
            "p_wet": p_comb,
            "depth_100y_m": None,
            "eal": comb_eal,
            "eal_raised": comb_raised,
            "avoided": comb_av,
            "avoided_upper": comb_av_up,
            "tail_share": (None if not comb_eal else (r["eal_beyond_curve_end"] or 0.0) / comb_eal),
            "measure": coast_row["measure"]
            + ("; rain: the same raise" if kind == "FM1" else "; rain: no benefit from a wall [P]"),
            **{f"break_even_{k}": v for k, v in break_evens(comb_av or 0.0, life).items()},
            **{f"break_even_upper_{k}": v for k, v in break_evens(comb_av_up or 0.0, life).items()},
            "oos": oos,
            "flags": r["flags"],
        }
        rows += [rain_row, coast_row, comb_row]
    return rows


def simulate(coastal: dict, band_curves: dict, years: dict, seed: int = SEED) -> dict[str, Any]:
    """FR-8 tail figures per site x case x hazard source x family at the mid value."""
    n = len(years["ids"])
    u, perm = draws(n, seed)
    base = base_impacts()
    exposures = el.read_exposures().set_index("LocNumber")
    choice = el.substation_choice(el.read_exposures())
    out = []
    for (site, case, src), dc in coastal["curves"].items():
        tr = df.cases(site, coastal["transfers"][site])[case]
        cv = band_curves[src]
        rain_site = years["sites"][site]
        value = float(exposures.loc[site, "value_mid_usd_2026"])
        for fam in el.FAMILIES:
            impact = base[choice[site][fam]]
            sim = simulate_coastal(u, tr, cv, dc, impact, value)
            rain_loss = rain_site["loss"][fam][perm]
            rain_wet = rain_site["wet"][perm]
            coast = sim["loss"]
            comb = rain_loss + coast
            analytic = expected_ratio(dc, impact)
            row = {
                "site": site,
                "name": df.SITES[site],
                "case": case,
                "hazard_source": src,
                "family": fam,
                "years": n,
                "beyond_end_draws": sim["beyond_end"],
                "below_curve_draws": sim["below_curve"],
                "below_curve_wet_draws": sim["below_curve_wet"],
                "coastal_eal_analytic": None if analytic is None else analytic * value,
                "coastal_eal_simulated": float(np.mean(coast)),
                "coastal_eal_simulated_se": float(np.std(coast, ddof=1) / math.sqrt(n)),
                "coastal_eal_simulated_se_stratified": stratified_se(coast),
                "rain_eal_years": float(np.mean(rain_loss)),
                "combined_eal_simulated": float(np.mean(comb)),
                "p_wet_simulated_combined": float(np.mean(rain_wet | (sim["depth"] > 0))),
                "p_wet_simulated_coastal": float(np.mean(sim["depth"] > 0)),
                "p_wet_analytic_combined": (
                    combine_p(float(np.mean(rain_wet)), dc.p_wet)
                    if dc.status == df.STATUS_WET
                    else float(np.mean(rain_wet))
                ),
            }
            for t in TAIL_YEARS:
                row[f"rain_1in{t}"] = one_in(rain_loss, t)
                row[f"coastal_1in{t}"] = one_in(coast, t)
                row[f"combined_1in{t}"] = one_in(comb, t)
            out.append(row)
    return {
        "rows": out,
        "seed": seed,
        "sampling": SAMPLING,
        "years": n,
        "note": (
            f"{n:,} synthetic years: about {n // 100} years lie beyond 1-in-100, so the 1-in-100 "
            "figures rest on about ten years each"
        ),
    }


# --- sensitivities -------------------------------------------------------------------------------


def saltwater(rain: dict, coastal: dict) -> list[dict[str, Any]]:
    """Rain damage x factor, coastal unchanged; headline case, central source, mid value."""
    out = []
    for r in coastal["rows"]:
        if r["value_level"] != "mid" or r["hazard_source"] != "central":
            continue
        if r["case"] != HEADLINE_CASE[r["site"]] and r["site"] != df.FARRAGUT:
            continue
        rn = rain[r["site"]]["eal"][r["family"]]["mid"]
        row = {"site": r["site"], "name": r["name"], "case": r["case"], "family": r["family"]}
        for f in SALT_FACTORS:
            row[f"rain_x{f:g}"] = rn * f
            row[f"combined_x{f:g}"] = None if r["eal"] is None else rn * f + r["eal"]
        out.append(row)
    return out


def stress_label(shift_on_1992_m: float, baseline_m: float) -> str:
    on_2026 = shift_on_1992_m - baseline_m
    return (
        f"stress line: central CHS curve at +{shift_on_1992_m:.2f} m on its 1992 sea level, which "
        f"is +{on_2026:.2f} m on the 2026 baseline; the requirement does not say which baseline "
        "its 0.41 m refers to [P]"
    )


def stress(band: hazard.HazardBand, source: str) -> list[dict[str, Any]]:
    """The requirement's 2050 stress, +16 in (0.41 m), read both ways, since it does not name its
    baseline: the central curve at +0.41 m on its own (1992) sea level (+0.31 m on 2026), and at
    +0.51 m on 1992 (+0.41 m on 2026). One labelled line per reading, site and case; the avoided
    loss of the raise under the same rule as the main table."""
    stress = stress_shift_m()
    out = []
    for shift in (stress, round(stress + band.shift_m, 6)):
        label = stress_label(shift, band.shift_m)
        cv = band.central.shifted(shift).renamed(label)
        table = coastal_table(band, source, curves_band={"central_stress": cv})
        for (site, case, _), dc in table["curves"].items():
            rows = [
                r
                for r in table["rows"]
                if r["site"] == site and r["case"] == case and r["value_level"] == "mid"
            ]
            out.append(
                {
                    "site": site,
                    "name": df.SITES[site],
                    "case": case,
                    "shift_on_1992_m": shift,
                    "shift_on_2026_m": round(shift - band.shift_m, 6),
                    "label": label,
                    "status": dc.status,
                    "p_wet": dc.p_wet,
                    "p_wet_text": df.p_wet_text(dc),
                    "depth_100y_m": dc.depths[100],
                    "t_end_y": dc.t_end_y,
                    "end_bound": ", ".join(dc.end_bound),
                    "t_end_note": (
                        "the shifted curve reaches the ladder's top before 1000 years; T_end falls"
                        if df.BOUND_LADDER in dc.end_bound
                        else ""
                    ),
                    "eal_mid": {r["family"]: r["eal"] for r in rows},
                    "tail_share_mid": {r["family"]: r["tail_share"] for r in rows},
                    "avoided_mid": {r["family"]: r["avoided"] for r in rows},
                    "avoided_upper_mid": {r["family"]: r["avoided_upper"] for r in rows},
                }
            )
    return out
