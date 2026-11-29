"""F8 numbers: triggers, payout frequency, basis risk, labels, fusion and scores (FT1-FT7).

    uv run python -m flood_lab.triggers.years    # first: the indices of every synthetic year
    uv run python -m flood_lab.triggers.run      # then: everything below, offline from the cache

Writes ``site/flood/data/f8/``: ``day_rain.csv`` (every New York day 2016-2025, AORC),
``day_indices.csv`` and ``day_by_source.csv`` (the candidate days), ``fused.csv`` (the fused
label of each candidate day) and ``results.json`` (every number of the record and the report).

**Losses.** The modelled loss of a synthetic year is the F6 main case portfolio (buildings and the
four valued substations, Nirandjan family "low", mid values, dry threshold 0.05 m): for the
solver set ``site/flood/data/f6/annual_losses.csv`` (``main__low``), for the extended sets F9's
``site/flood/data/f9/extended.json`` (``annual_totals_low``: ``extended`` and, for the 6,000
years, ``extended_more_years_fixed_buildings``, the fixed building set of CH-33).

**Placeholders [P].** The limit is the solver set's 1-in-100 portfolio loss (tools' convention);
a **loss year** is a year whose portfolio loss reaches the solver set's 25-year loss level (the
same return period as the main trigger; the 10-year sensitivity uses the 10-year loss level).
Both are placeholder scales chosen here, not terms of any contract.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab import cache, paths
from flood_lab.triggers import days as dy
from flood_lab.triggers import fuse
from flood_lab.triggers import indices as ix
from flood_lab.triggers import labels as lb
from flood_lab.triggers import pricing as pr
from flood_lab.triggers import score as sc
from flood_lab.triggers import years as yr
from lab_common.io import write_json_atomic, write_text_atomic

OUT = paths.SITE / "data" / "f8"
F6_ANNUAL = paths.SITE / "data" / "f6" / "annual_losses.csv"
F9_EXTENDED = paths.SITE / "data" / "f9" / "extended.json"
SETS = ("solver", "extended", "more_years", "emulator_on_runs")
SET_NAMES = {
    "solver": "150 solver runs (main case)",
    "extended": "1,000 years: 150 solver + 850 emulated",
    "more_years": "6,000 years: 150 solver + 5,850 emulated (sensitivity)",
    "emulator_on_runs": "emulator on the 150 run years (like for like)",
}
#: attachment at a rarer level, a sensitivity [P]
BOOT_N = pr.BOOTSTRAP_N


def years_sets(folder: Path = OUT) -> dict[str, pd.DataFrame]:
    out = {}
    for s in SETS:
        p = folder / f"years_{s}.csv"
        if p.exists():
            out[s] = pd.read_csv(p)
    return out


def attach_losses(sets: dict[str, pd.DataFrame], root: Path) -> dict[str, str]:
    """Adds ``loss`` (2026 USD) to each set; returns where each came from."""
    where = {}
    f6 = pd.read_csv(F6_ANNUAL).set_index("event_id")
    s = sets["solver"]
    s["loss"] = s["label"].map(f6["main__low"]).to_numpy()
    where["solver"] = "site/flood/data/f6/annual_losses.csv main__low"
    if F9_EXTENDED.exists():
        ext = json.loads(F9_EXTENDED.read_text())
        tot = ext["annual_totals_low"]
        labels = ext["labels"]
        if "extended" in sets:
            m = dict(zip(labels["extended"], tot["extended"], strict=True))
            sets["extended"]["loss"] = sets["extended"]["label"].map(m).to_numpy()
            where["extended"] = "site/flood/data/f9/extended.json annual_totals_low.extended"
        if "emulator_on_runs" in sets:
            m = dict(zip(labels["solver"], tot["emulator_on_runs"], strict=True))
            sets["emulator_on_runs"]["loss"] = sets["emulator_on_runs"]["label"].map(m).to_numpy()
            where["emulator_on_runs"] = "extended.json annual_totals_low.emulator_on_runs"
        if "more_years" in sets:
            with np.load(root / yr.PREDICT / "eval" / "assets_extra.npz") as z:
                x_labels = [str(v) for v in z["labels"]]
            all_labels = labels["extended"] + x_labels
            m = dict(zip(all_labels, tot["extended_more_years_fixed_buildings"], strict=True))
            sets["more_years"]["loss"] = sets["more_years"]["label"].map(m).to_numpy()
            where["more_years"] = (
                "extended.json annual_totals_low.extended_more_years_fixed_buildings"
            )
    for name, df in sets.items():
        if "loss" in df and df["loss"].isna().any():
            raise ValueError(f"{name}: {int(df['loss'].isna().sum())} years have no loss")
    return where


def tail_years(df: pd.DataFrame, k: str, t: float) -> float:
    """How many weighted years lie at or above the index's T-year level (what it rests on)."""
    w = df["weight_years"].to_numpy()
    v = df[k].to_numpy()
    x = pr.level(v, w, t)
    return float(w[v >= x].sum()) if x > 0 else float("nan")


#: index (c), main case (Yuri, 2026-11-29): pay when at least 2 of the 12 sensors are at or above
#: the index depth; its return-period level would be 1 of 12, which pays in 5.3% of years
C_MAIN_SENSORS = 2
C_SENSORS = 12


def trigger_table(
    df: pd.DataFrame, attach_t: float = pr.ATTACH_T, n: int = BOOT_N, c_rule: bool = False
) -> dict:
    """Triggers of one set. With ``c_rule`` index (c) attaches at ``C_MAIN_SENSORS`` of
    ``C_SENSORS`` sensors (a fixed rule, so its interval is that value), not at its level."""
    w = df["weight_years"].to_numpy()
    strata = df["stratum"].to_numpy()
    out = {}
    for k in ix.INDICES:
        v = df[k].to_numpy()
        t = pr.trigger(v, w, attach_t)
        if c_rule and k == "c_sensors":
            share = C_MAIN_SENSORS / C_SENSORS
            t = pr.Trigger(
                share,
                max(t.level_100y, share),
                f"{C_MAIN_SENSORS} of {C_SENSORS} sensors (Yuri, 2026-11-29); "
                f"its {attach_t:g}-year level is {t.level_attach:.4g}",
                t.level_attach,
                t.level_100y,
            )
        a, e100 = [], []
        for i, ww in pr.resamples(w, strata, n):
            a.append(
                t.attachment
                if c_rule and k == "c_sensors"
                else pr.trigger(v[i], ww, attach_t).attachment
            )
            e100.append(pr.level(v[i], ww, pr.EXHAUST_T))
        out[k] = {
            "attach_return_period_y": attach_t,
            "attachment": t.attachment,
            "attachment_rule": t.attachment_rule,
            "level_attach": t.level_attach,
            "exhaustion_100y": t.exhaustion,
            "level_100y": t.level_100y,
            "share_of_years_positive": pr.exceedance(v, w, np.nextafter(0, 1)),
            "attachment_interval": pr.interval(a),
            "exhaustion_interval": pr.interval(e100),
            "years_at_or_above_exhaustion": tail_years(df, k, pr.EXHAUST_T),
            "runs_at_or_above_exhaustion": int(
                (v >= t.level_100y).sum() if t.level_100y > 0 else 0
            ),
        }
    return out


def frequency(df: pd.DataFrame, trig: dict, limit: float, loss_level: float, n: int = BOOT_N):
    """Payout frequency, pure premium and basis risk on one set with fixed triggers."""
    w = df["weight_years"].to_numpy()
    strata = df["stratum"].to_numpy()
    loss = df["loss"].to_numpy() if "loss" in df else None
    out = {}
    for k in ix.INDICES:
        v = df[k].to_numpy()
        t = pr.Trigger(
            trig[k]["attachment"], trig[k]["exhaustion_100y"], trig[k]["attachment_rule"], 0, 0
        )
        pay = pr.payout(v, t, limit)
        main = (
            pr.money_metrics(pay, loss, w, loss_level)
            if loss is not None
            else {
                "p_pay": float(w[pay > 0].sum() / w.sum()),
                "pure_premium": float((w * pay).sum() / w.sum()),
            }
        )
        boots: dict[str, list] = {key: [] for key in main}
        for i, ww in pr.resamples(w, strata, n):
            if loss is not None:
                m = pr.money_metrics(pay[i], loss[i], ww, loss_level)
            else:
                m = {
                    "p_pay": float(ww[pay[i] > 0].sum() / ww.sum()),
                    "pure_premium": float((ww * pay[i]).sum() / ww.sum()),
                }
            for key, val in m.items():
                boots[key].append(val)
        out[k] = {**main, "intervals": {key: pr.interval(val) for key, val in boots.items()}}
    return out


def fitted_covers(
    df: pd.DataFrame, trig: dict, limit: float, loss_level: float, n: int = 500
) -> dict:
    """The fixed schedule against the fitted cover (conditional expectile of loss given the index,
    Maier and Scherer 2025), per index, on one set's years with their weights. The fitted cover is
    a labelled comparison. Out of sample: the years are split into two folds within strata (seed
    ``pr.FIT_SEED``); each fold's payouts come from the fit on the other fold's triggered years.
    In-sample figures are given beside, as an in-sample fit flatters itself."""
    w = df["weight_years"].to_numpy()
    strata = df["stratum"].to_numpy()
    loss = df["loss"].to_numpy()
    fold = pr.two_folds(strata)
    out: dict = {"folds": {"seed": pr.FIT_SEED, "years_in_fold_1": int(fold.sum())}}
    for k in ix.INDICES:
        v = df[k].to_numpy()
        t = trig[k]
        tt = pr.Trigger(t["attachment"], t["exhaustion_100y"], t["attachment_rule"], 0, 0)
        on = v >= t["attachment"]
        covers = {"fixed": pr.payout(v, tt, limit)}
        betas = {}
        for g in pr.EXPECTILE_LEVELS:
            b_all = pr.expectile_fit(v[on], loss[on], w[on], g)
            covers[f"fitted_{g:g}_in_sample"] = pr.fitted_payout(v, t["attachment"], b_all, limit)
            oos = np.zeros_like(v)
            fold_betas = []
            for f in (0, 1):
                train = on & (fold != f)
                if train.sum() == 0:
                    b = (0.0, 0.0)
                else:
                    b = pr.expectile_fit(v[train], loss[train], w[train], g)
                fold_betas.append(b)
                test = fold == f
                oos[test] = pr.fitted_payout(v[test], t["attachment"], b, limit)
            covers[f"fitted_{g:g}_out_of_sample"] = oos
            betas[f"{g:g}"] = {
                "all_years": b_all,
                "fold_0_fit_on_1": fold_betas[0],
                "fold_1_fit_on_0": fold_betas[1],
            }
        res = {}
        for name, pay in covers.items():
            m = pr.money_metrics(pay, loss, w, loss_level)
            boots: dict[str, list] = {key: [] for key in m}
            if not name.endswith("in_sample"):
                for i, ww in pr.resamples(w, strata, n):
                    for key, val in pr.money_metrics(pay[i], loss[i], ww, loss_level).items():
                        boots[key].append(val)
            res[name] = {
                **m,
                "intervals": {key: pr.interval(val) for key, val in boots.items() if val},
            }
        out[k] = {"covers": res, "betas": betas, "triggered_runs": int(on.sum())}
    return out


def candidate_days(root: Path, geo: yr.Geometry) -> tuple[pd.DataFrame, pd.DataFrame]:
    hourly = dy.hourly_rain(root, geo)
    daily = dy.day_rain(hourly, geo.pixel_w)
    return daily, dy.candidates(daily)


def fusion(table: pd.DataFrame, n: int = fuse.BOOTSTRAP_N) -> dict:
    x = table[list(lb.SOURCES)].to_numpy(float)
    f = fuse.fit(x)
    b = fuse.bootstrap(x, n=n)
    x_neg = x.copy()
    j = lb.SOURCES.index("groundsource")
    x_neg[:, j] = np.nan_to_num(x_neg[:, j])
    fn = fuse.fit(x_neg)
    vote = fuse.vote(x)
    zeros = {s: int((x[:, k] == 0).sum()) for k, s in enumerate(lb.SOURCES)}
    ones = {s: int((x[:, k] == 1).sum()) for k, s in enumerate(lb.SOURCES)}
    per_source = {
        s: {
            # a source never seen at 0 (or at 1) has a rate the data cannot identify: the value is
            # set by the smoothing and the other sources (review of 2026-11-29)
            "specificity_identifiable": zeros[s] > 0,
            "sensitivity_identifiable": ones[s] > 0,
            "observed_days": int((~np.isnan(x[:, k])).sum()),
            "reports": int(np.nansum(x[:, k])),
            "sensitivity": float(f.se[k]),
            "sensitivity_interval": b["se"][k],
            "specificity": float(f.sp[k]),
            "specificity_interval": b["sp"][k],
            "groundsource_as_negative": {
                "sensitivity": float(fn.se[k]),
                "specificity": float(fn.sp[k]),
            },
        }
        for k, s in enumerate(lb.SOURCES)
    }
    fused = pd.DataFrame(
        {
            "p_flood": f.posterior,
            "p_low": [p[0] for p in b["posterior"]],
            "p_high": [p[1] for p in b["posterior"]],
            "p_flood_groundsource_as_negative": fn.posterior,
            "vote_two_of_n": vote.astype(int),
        },
        index=table.index,
    )
    return {
        "model": (
            "Dawid-Skene, two classes, EM, add-one smoothing of every rate (MAP under Beta(2,2))"
        ),
        "fallback_used": False,
        "days": int(len(x)),
        "prior": f.prior,
        "prior_interval": b["prior"],
        "iterations": f.iterations,
        "log_likelihood": f.log_likelihood,
        "bootstrap": {"n": b["n"], "seed": b["seed"]},
        "per_source": per_source,
        "flood_days": int((f.posterior >= sc.LABEL_AT).sum()),
        "flood_days_groundsource_as_negative": int((fn.posterior >= sc.LABEL_AT).sum()),
        "flood_days_vote": int(vote.sum()),
        "agreement_with_vote": int(((f.posterior >= sc.LABEL_AT) == vote).sum()),
        "fused": fused,
    }


def scores(di: pd.DataFrame, fused: pd.DataFrame, trig: dict) -> dict:
    flood = (fused["p_flood"] >= sc.LABEL_AT).to_numpy()
    cols = {
        "a_share": "a_share",
        "b_largest_m2": "b_largest_m2",
        "c_sensors": "c_sensors_observed",
        "d_peak_1h_mm": "d_peak_1h_mm",
        "c_sensors_modelled": "c_sensors",
        "a_share_emulated": "a_share_emulated",
        "b_largest_m2_emulated": "b_largest_m2_emulated",
    }
    cols = {k: c for k, c in cols.items() if c in di and di[c].notna().any()}
    out = {}

    def key_of(name: str) -> str:
        return {"c_sensors_modelled": "c_sensors"}.get(name, name.removesuffix("_emulated"))

    for name, col in cols.items():
        key = key_of(name)
        out[name] = sc.score(di[col].to_numpy(float), trig[key]["attachment"], flood)
        out[name]["column"] = col
    # the same with the label of the sensitivity (Groundsource no-report as 0)
    flood_n = (fused["p_flood_groundsource_as_negative"] >= sc.LABEL_AT).to_numpy()
    out["groundsource_as_negative"] = {
        name: sc.score(
            di[col].to_numpy(float),
            trig[key_of(name)]["attachment"],
            flood_n,
            n=200,
        )
        for name, col in cols.items()
    }
    return out


def storm_panel(di: pd.DataFrame, trig: dict, limit: float) -> dict:
    """FT4 (and Ida beside it): would each index have paid, and how much of the limit."""
    out = {}
    for day in dy.REPLAYS:
        if day not in di.index:
            out[day] = {"candidate": False}
            continue
        r = di.loc[day]
        row = {"candidate": True, "depth_from": r["depth_from"], "indices": {}}
        for k in ix.INDICES:
            col = "c_sensors_observed" if k == "c_sensors" else k
            v = float(r[col])
            t = trig[k]
            tt = pr.Trigger(t["attachment"], t["exhaustion_100y"], t["attachment_rule"], 0, 0)
            pay = float(pr.payout(np.array([v]), tt, 1.0)[0]) if np.isfinite(v) else float("nan")
            row["indices"][k] = {
                "value": v,
                "attachment": t["attachment"],
                "exhaustion": t["exhaustion_100y"],
                "paid": bool(np.isfinite(v) and v >= t["attachment"]),
                "payout_share_of_limit": pay,
            }
        row["indices"]["c_sensors"]["modelled"] = float(r["c_sensors"])
        row["indices"]["c_sensors"]["sensors_in_service"] = int(r["sensors_in_service"])
        row["indices"]["c_sensors"]["sensors_above_depth"] = int(r["sensors_above_depth"])
        for k in ("a_share", "b_largest_m2"):
            row["indices"][k]["analogue_value"] = float(r[f"{k}_analogue"])
            if f"{k}_emulated_on_aorc" in r:
                # the emulator on the day's AORC rain, shown beside; the column keeps the replay
                row["indices"][k]["emulated_value"] = float(r[f"{k}_emulated_on_aorc"])
        row["analogue_run"] = r["analogue_run"]
        out[day] = row
    return out


def emulated_info() -> dict:
    from flood_lab.triggers import emulated_days as ed

    p = cache.root() / ed.OUT / "info.json"
    if not p.exists():
        return {"available": False}
    info = json.loads(p.read_text())
    return {"available": True, **{k: v for k, v in info.items() if k != "windows_utc_hour_end"}}


def run(root: Path | None = None) -> dict:
    root = root or cache.root()
    t0 = time.perf_counter()
    sets = years_sets()
    if "solver" not in sets:
        raise FileNotFoundError("run flood_lab.triggers.years first")
    loss_from = attach_losses(sets, root)
    sw = sets["solver"]["weight_years"].to_numpy()
    limit = pr.level(sets["solver"]["loss"].to_numpy(), sw, pr.EXHAUST_T)
    # the loss year has the same return period as the attachment (placeholder scale [P])
    loss_level = pr.level(sets["solver"]["loss"].to_numpy(), sw, pr.ATTACH_T)
    loss_level_10y = pr.level(sets["solver"]["loss"].to_numpy(), sw, pr.SENSITIVITY_T)
    triggers = {s: trigger_table(df, c_rule=True) for s, df in sets.items()}
    triggers_10y = {s: trigger_table(df, pr.SENSITIVITY_T, n=200) for s, df in sets.items()}
    freq = {}
    for s, df in sets.items():
        freq[s] = {
            "solver_triggers": frequency(df, triggers["solver"], limit, loss_level),
            "own_triggers": frequency(df, triggers[s], limit, loss_level, n=200),
            "solver_triggers_10y": frequency(
                df, triggers_10y["solver"], limit, loss_level_10y, n=200
            ),
        }
    fitted = fitted_covers(sets["solver"], triggers["solver"], limit, loss_level)
    from flood_lab.triggers import framings

    framing = framings.illustration(root, sets["solver"], triggers["solver"])
    # index (c) at 1 of 12 sensors, its 25-year level: the sensitivity of the main 2-of-12 rule
    c_one = trigger_table(sets["solver"], n=200)
    for s, df in sets.items():
        freq[s]["c_one_of_12"] = frequency(df, c_one, limit, loss_level, n=200)["c_sensors"]
    geo = yr.Geometry(root)
    daily, cand = candidate_days(root, geo)
    di = dy.day_indices(root, geo, cand, sets["solver"])
    labels = lb.build(root, cand, daily, di)
    table = labels.pop("table")
    fz = fusion(table)
    fused = fz.pop("fused")
    sco = scores(di, fused, triggers["solver"])
    sco_10y = scores(di, fused, triggers_10y["solver"])
    panel = storm_panel(di, triggers["solver"], limit)
    panel_10y = storm_panel(di, triggers_10y["solver"], limit)
    OUT.mkdir(parents=True, exist_ok=True)
    write_text_atomic(
        OUT / "day_rain.csv", daily.loc["2016-01-01":"2025-12-30"].to_csv(float_format="%.4g")
    )
    write_text_atomic(OUT / "day_indices.csv", di.to_csv(float_format="%.6g"))
    write_text_atomic(OUT / "day_by_source.csv", table.to_csv(float_format="%.6g"))
    write_text_atomic(OUT / "fused.csv", fused.to_csv(float_format="%.6g"))
    results = {
        "generated_by": "flood_lab.triggers.run",
        "sets": {
            s: {
                "name": SET_NAMES[s],
                "years": int(len(df)),
                "weight_sum": float(df["weight_years"].sum()),
            }
            for s, df in sets.items()
        },
        "loss_from": loss_from,
        "limit_usd_2026": limit,
        "loss_year_level_usd_2026": loss_level,
        "loss_year_level_10y_usd_2026": loss_level_10y,
        "attach_return_period_y": pr.ATTACH_T,
        "sensitivity_return_period_y": pr.SENSITIVITY_T,
        "payout_structure": {
            "attachment": f"{pr.ATTACH_T:g}-year level (FT2)",
            "exhaustion": f"{pr.EXHAUST_T:g}-year level [P]",
            "min_share_of_limit": pr.MIN_SHARE,
            "limit": "solver set's 1-in-100 portfolio loss, tools' convention [P]",
        },
        "index_depth_m": ix.DEPTH_M,
        "triggers": triggers,
        "triggers_10y": triggers_10y,
        "fitted_covers": fitted,
        "framing_illustration": framing,
        "frequency": freq,
        "candidate_days": {
            "count": int(len(cand)),
            "first": dy.FIRST_DAY,
            "last": dy.LAST_DAY,
            "screen_mm": dy.SCREEN_MM,
            "per_year": {k: int(v) for k, v in cand.groupby(cand.index.str[:4]).size().items()},
        },
        "labels": labels,
        "fusion": fz,
        "scores": sco,
        "scores_10y": sco_10y,
        "storm_panel": panel,
        "storm_panel_10y": panel_10y,
        "emulated_days": emulated_info(),
        "seconds": round(time.perf_counter() - t0, 1),
    }
    write_json_atomic(OUT / "results.json", results, indent=1, default=float)
    return results


def main() -> int:
    r = run()
    print(
        json.dumps(
            {
                "seconds": r["seconds"],
                "candidate_days": r["candidate_days"]["count"],
                "flood_days": r["fusion"]["flood_days"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
