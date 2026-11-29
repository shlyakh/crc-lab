"""F11 first part: depth scale (FP7), the page's data (FP1, FP3, FP8, FM7), the FP10 re-run."""

from __future__ import annotations

import json
import re

import pandas as pd
import pytest

from flood_lab import depth_scale, page, paths
from flood_lab.risk import benefit_cost as bc
from flood_lab.risk import single_asset as sa

PAGE = paths.SITE / "data" / "page.json"


@pytest.fixture(scope="module")
def built() -> dict:
    return json.loads(page.render())


# --- FP7 ----------------------------------------------------------------------------------------


def test_depth_scale_has_the_city_classes_and_fixed_breaks() -> None:
    assert 0.1016 in depth_scale.BREAKS_M and 0.3048 in depth_scale.BREAKS_M
    assert list(depth_scale.BREAKS_M) == sorted(depth_scale.BREAKS_M)
    n = len(depth_scale.BREAKS_M)
    assert len(depth_scale.COLOURS) == len(depth_scale.TAGS) == len(depth_scale.LABELS) == n
    assert depth_scale.class_of(0.0) == -1 and depth_scale.class_of(0.05) == 0
    assert depth_scale.class_of(0.2) == 1 and depth_scale.class_of(5.0) == n - 1


def test_figure_scripts_keep_the_same_breaks() -> None:
    """Figures made before F11 carry copies; they must equal the one scale."""
    from flood_lab.checks import f3_model, f3_sites

    assert tuple(f3_model.DEPTH_BREAKS) == depth_scale.BREAKS_M[:3]
    assert tuple(f3_sites.MAP_BREAKS) == depth_scale.BREAKS_M
    assert tuple(f3_sites.MAP_COLOURS) == depth_scale.COLOURS
    f5 = (paths.ROOT / "src" / "flood_lab" / "checks" / "f5_validation.py").read_text()
    assert "BoundaryNorm([0.05, 0.1016, 0.3048, 0.6096, 99.0]" in f5


# --- the page's data ----------------------------------------------------------------------------


def test_committed_page_data_is_current(built: dict) -> None:
    assert json.loads(PAGE.read_text()) == built
    assert built["draft"] is True


def test_lead_figures_reconcile_with_f6_and_f7(built: dict) -> None:
    lead = built["sites"][built["lead"]]
    f6 = pd.read_csv(paths.SITE / "data" / "f6" / "substations.csv")
    f6 = f6[f6.LocNumber == built["lead"]].set_index("family")
    f7 = pd.read_csv(paths.SITE / "data" / "f7" / "substation_measures.csv")
    for fam, f in lead["families"].items():
        assert f["eal"] == pytest.approx(f6.loc[fam, "eal_event_table"], rel=1e-9)
        row = f7[
            (f7.LocNumber == built["lead"])
            & (f7.family == fam)
            & (f7.measure == built["question"])
            & (f7.value_level == "mid")
        ].iloc[0]
        q = f["measures"][built["question"]]
        assert q["avoided_eal"] == pytest.approx(row["avoided_eal"], rel=1e-9)
        assert q["break_even"]["0.07|main"] == pytest.approx(row["break_even_0.07_main"], rel=1e-9)


def test_breakeven_reference_points_solve_bcr_equal_one(built: dict) -> None:
    b = built["breakeven"]
    lead = built["sites"][built["lead"]]
    for key, ref in b["reference"].items():
        fam, measure, rate = key.split("|")
        rho = lead["families"][fam]["measures"][measure]["avoided_eal_per_value"]
        years = bc.LIVES[measure.split("_")[0]].main
        if rho > 0:
            got = bc.bcr(rho * ref["value_at_bcr_1"], b["default_cost"], float(rate), years)
            assert float(got) == pytest.approx(1.0, rel=1e-9)


def test_captions_state_limits_and_label_the_rate(built: dict) -> None:
    caps = built["captions"]
    for name, text in caps.items():
        if name in ("answer", "rerun"):
            continue
        assert "Limit" in text or "[P]" in text, name
    for text in [*caps.values(), *built["rate_labels"].values()]:
        for hit in re.finditer(r"3\.1%", text):
            assert "not a FEMA rate" in text[hit.start() : hit.start() + 40], text


def test_flow_diagram_has_every_node_and_edge_of_the_source(built: dict) -> None:
    text = page.FLOW.read_text()
    key = set(re.findall(r'^\s*(K\d+)\["', text, re.M))
    ids = set(re.findall(r'^\s*(\w+)\["', text, re.M)) - {g["id"] for g in built["flow"]["groups"]}
    ids -= key | {"KEY"}
    assert ids <= set(built["flow"]["nodes"])
    arrows = len(re.findall(r"^\s*\w+ (?:-->|-\.->) \w+$", text, re.M))
    assert len(built["flow"]["edges"]) == arrows
    assert all(n["class"] for n in built["flow"]["nodes"].values())
    assert {"T1", "T2", "V2"} <= {k for k, n in built["flow"]["nodes"].items() if "not_built" in n}


def test_limits_are_read_from_requirements(built: dict) -> None:
    assert len(built["limits"]) >= 5
    assert any("crc_event_loss" in x for x in built["limits"])


def test_the_finding_equals_the_f2_record_and_the_events_table(built: dict) -> None:
    rec = json.loads((paths.RECORDS / f"{page.FINDING_RECORD}.json").read_text())
    f = built["finding"]
    assert f["changed"] == rec["numbers"]["events_whose_local_day_is_not_the_gmt_date"] == 824
    assert f["events"] == rec["numbers"]["events"]
    assert any(c["name"] == page.FINDING_FAULT and c["passed"] for c in rec["checks"])
    table = pd.read_csv(paths.SITE / "data" / page.FINDING_EVENTS)
    gmt_date = table["start_utc"].str.slice(0, 10)
    assert int((gmt_date != table["local_day"]).sum()) == f["changed"]
    ida = table[table["local_day"] == f["ida"]["local_day"]]
    assert len(ida) == f["ida"]["events"]
    assert set(ida["start_utc"].str.slice(0, 10)) == {f["ida"]["gmt_date"]}
    assert f["ida"]["gmt_date"] > f["ida"]["local_day"]
    assert page.STAGE_CARDS == ("f3-model",)
    assert "no depth" in built["captions"]["finding"]


def test_rerun_record_is_not_part_of_the_page_data(built: dict) -> None:
    assert page.RERUN_RECORD not in {r["id"] for r in built["gallery"]["records"]}


# --- FP10 ---------------------------------------------------------------------------------------


def test_bracket_takes_the_neighbouring_heights() -> None:
    f7 = {0.0: 0.0, 0.3: 10.0, 0.9: 20.0}
    assert sa.bracket(0.6, f7) == (10.0, 20.0)
    assert sa.bracket(0.2, f7) == (0.0, 10.0)
    assert sa.bracket(1.5, f7) == (20.0, float("inf"))
    assert sa.bracket(0.3, f7) == (10.0, 10.0)


def test_committed_rerun_card_matches_its_record_and_passed() -> None:
    card = json.loads(sa.CARD.read_text())
    record = json.loads((paths.RECORDS / f"{sa.RECORD_ID}.json").read_text())
    assert record["passed"] is True
    assert record["numbers"]["site"] == card["site"]
    assert record["numbers"]["height_m"] == card["height_m"]
    assert record["numbers"]["seconds"] < sa.BUDGET_S
    f6 = pd.read_csv(sa.F6_SUBSTATIONS)
    f6 = f6[f6.LocNumber == card["site"]].set_index("family")
    for fam, f in card["families"].items():
        assert f["levels"]["mid"]["eal_baseline"] == pytest.approx(
            f6.loc[fam, "eal_event_table"], rel=sa.REPRODUCE_RTOL
        )
        assert 0 <= f["levels"]["mid"]["avoided_eal"] <= f["levels"]["mid"]["eal_baseline"] + 1e-6


def test_page_check_passes_and_catches_a_stale_file(tmp_path, monkeypatch) -> None:
    from flood_lab import check_site

    assert check_site.page_faults() == []
    real = PAGE.read_text()
    monkeypatch.setattr(page, "render", lambda root=paths.ROOT: real + " ")
    assert any("page.json differs" in f for f in check_site.page_faults())


# --- Demo 1: two asset classes ------------------------------------------------------------------


def test_asset_classes_equal_the_data_files(built: dict) -> None:
    a = built["assets"]
    x = pd.read_csv(paths.SITE / "data" / "exposures.csv", low_memory=False)
    summary = json.loads((paths.SITE / "data" / "exposures_summary.json").read_text())
    f6 = json.loads((paths.SITE / "data" / "f6" / "metrics.json").read_text())
    b = x[x.asset_type == "building"]
    assert a["buildings"]["count"] == len(b) == summary["buildings"]
    for r in a["buildings"]["routes"]:
        rows = b[b.route == r["route"]]
        assert r["count"] == len(rows) == summary["by_route"][r["route"]]
        assert r["value_total"] == pytest.approx(rows.value_mid_usd_2026.sum(), rel=1e-9)
        assert r["value_total"] == pytest.approx(
            summary["value_mid_total_usd_2026_by_route"][r["route"]], rel=1e-8
        )
    assert sum(r["count"] for r in a["buildings"]["routes"]) == len(b)
    main = f6["results"]["main"]
    assert a["buildings"]["in_sums"] == main["buildings_in_sums"]
    assert a["buildings"]["left_out"] == main["buildings_left_out"]
    assert sum(a["buildings"]["left_out_by_reason"].values()) == main["buildings_left_out"]
    assert a["buildings"]["with_curve"] == summary["buildings_with_curve"]
    s = x[x.asset_type == "substation"]
    assert a["substations"]["count"] == len(s) == summary["substations"]
    assert a["substations"]["in_sums"] == f6["failures"]["substations"]["with_value_and_curve"]
    assert a["substations"]["kept"] == a["substations"]["count"] - len(a["substations"]["removed"])
    left = {r["id"] for r in a["substations"]["left_out"]} | {
        r["id"] for r in a["substations"]["removed"]
    }
    assert left == set(f6["failures"]["substations"]["without"])
    idx = x.set_index("LocNumber")
    for c in a["substations"]["value_classes"]:
        assert c["tag"] == "P"
        for level in ("low", "mid", "high"):
            vals = {
                float(idx.loc[loc, f"value_{level}_usd_2026"])
                for loc, name in json.loads(
                    (paths.SITE / "data" / "f7" / "metrics.json").read_text()
                )["site_names"].items()
                if name in c["sites"]
            }
            assert len(vals) == 1 and vals.pop() == pytest.approx(c[level], rel=1e-9)


def test_building_loss_mechanisms_sum_to_the_committed_total(built: dict) -> None:
    mech = json.loads((paths.SITE / "data" / "f6" / "building_mechanisms.json").read_text())
    f6 = json.loads((paths.SITE / "data" / "f6" / "metrics.json").read_text())
    shares = [m["share"] for m in mech["mechanisms"].values()]
    assert sum(shares) == pytest.approx(1.0, abs=1e-9)
    assert sum(m["eal_usd"] for m in mech["mechanisms"].values()) == pytest.approx(
        f6["results"]["main"]["buildings_eal"], rel=1e-8
    )
    assert mech["eal_total_usd"] == pytest.approx(f6["results"]["main"]["buildings_eal"], rel=1e-8)
    assert mech["buildings_in_sums"] == f6["results"]["main"]["buildings_in_sums"]
    p = mech["wet_building_years"]["percentiles_m"]
    assert mech["wet_building_years"]["dry_threshold_m"] <= p["50"] <= p["90"] <= p["99"]
    assert built["assets"]["buildings"]["mechanisms"] == mech


def test_building_loss_mechanisms_reproduce_from_the_runs() -> None:
    """Recompute the split from the F4 per-run files where the cache is present."""
    from flood_lab.risk import building_mechanisms as bm
    from flood_lab.risk import event_loss as el

    root = el.root_default()
    if not (root / el.SELECTION).is_file() or not (root / el.BUILDINGS_DETAIL).is_file():
        pytest.skip("F4 per-run cache not present")
    got = bm.compute(root)
    mech = json.loads(bm.OUT.read_text())
    for k, m in mech["mechanisms"].items():
        assert got["mechanisms"][k]["eal_usd"] == pytest.approx(m["eal_usd"], rel=1e-8)
    for q, v in mech["wet_building_years"]["percentiles_m"].items():
        assert got["wet_building_years"]["percentiles_m"][q] == pytest.approx(v, rel=1e-8)


def test_example_building_meets_its_rule_and_equals_f6(built: dict) -> None:
    from flood_lab.checks import asset_schematics as sch

    ex = built["assets"]["example"]
    sel = ex["selection"]
    data = paths.SITE / "data"
    b = pd.read_csv(data / "f6" / "buildings.csv").set_index("LocNumber")
    x = pd.read_csv(data / "exposures.csv", low_memory=False).set_index("LocNumber")
    row, xr = b.loc[ex["id"]], x.loc[ex["id"]]
    mech = json.loads((data / "f6" / "building_mechanisms.json").read_text())["mechanisms"]
    assert sel["mechanism"] == max(mech, key=lambda k: mech[k]["share"])
    # the rule, item by item
    assert (
        xr["route"] == sch.EXAMPLE_ROUTE and not xr["value_substitute"] and xr["value_tag"] == "S"
    )
    assert xr["occupancy"] == sel["class_occupancy"] and row["curve_id"] == sel["class_curve"]
    if sel["mechanism"] == "curve_no_basement":
        assert xr["basement"] == "N"
    assert abs(row["ffh_m"] - sel["class_ffh_median_m"]) <= (
        sch.EXAMPLE_FFH_BAND * sel["class_ffh_median_m"]
    )
    in_sums = b[b.failure.isna() & b.curve_id.notna()]
    median_d100 = in_sums[in_sums.depth_100y_point >= ex["dry_threshold_m"]].depth_100y_point
    assert sel["median_wet_depth_100y_m"] == pytest.approx(median_d100.median())
    lo, hi = sch.EXAMPLE_DEPTH_BAND
    assert lo * median_d100.median() <= row["depth_100y_point"] <= hi * median_d100.median()
    assert pd.isna(row["failure"]) and row["loss_100y_point"] > 0
    assert row["runs_read"] >= sch.EXAMPLE_MIN_WET_RUNS and sel["candidates"] >= 1
    # the page's figures are F6's and exposures.csv's
    assert ex["eal_usd"] == pytest.approx(row["eal_event_table"], rel=1e-9)
    assert ex["loss_100y_usd"] == pytest.approx(row["loss_100y_point"], rel=1e-9)
    assert ex["ffh_m"] == pytest.approx(xr["ffh_m"]) and ex["basement"] == xr["basement"]
    assert ex["value_mid_usd_2026"] == pytest.approx(xr["value_mid_usd_2026"], rel=1e-9)
    assert (
        ex["dry_threshold_m"]
        == json.loads((data / "f6" / "metrics.json").read_text())["dry_threshold_m"]
    )


def _hand_ratio(depth: float, ffh: float, basement: str, pts: list) -> float:
    """BD-1 to BD-6 by hand, as the blind F6 notebook does: dry below 0.05 m; depth above first
    floor; below the curve's first point a basement reads that point; linear between points."""
    if depth < 0.05:
        return 0.0
    at = depth - ffh
    if at < pts[0][0]:
        if basement != "Y":
            return 0.0
        at = pts[0][0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if x0 <= at <= x1:
            return y0 + (at - x0) * (y1 - y0) / (x1 - x0)
    raise ValueError("above the curve")


def test_example_building_by_hand(built: dict) -> None:
    """Depth at the wall -> depth above first floor -> curve read -> ratio x value, from the
    committed files only, equals F6's 1-in-100 and 1-in-500 losses."""
    import yaml

    ex = built["assets"]["example"]
    x = pd.read_csv(paths.SITE / "data" / "exposures.csv", low_memory=False).set_index("LocNumber")
    xr = x.loc[ex["id"]]
    row = pd.read_csv(paths.SITE / "data" / "f6" / "buildings.csv").set_index("LocNumber")
    row = row.loc[ex["id"]]
    curves = yaml.safe_load((paths.ROOT / "src/flood_lab/curves/curves.yaml").read_text())
    pts = next(c["points"] for c in curves["building_curves"] if c["id"] == xr["curve_id"])
    for t in (100, 500):
        ratio = _hand_ratio(row[f"depth_{t}y_point"], xr["ffh_m"], xr["basement"], pts)
        loss = ratio * xr["value_mid_usd_2026"]
        assert loss == pytest.approx(row[f"loss_{t}y_point"], rel=1e-9, abs=1e-6), t
    assert ex["ratio_100y"] == pytest.approx(
        _hand_ratio(row["depth_100y_point"], xr["ffh_m"], xr["basement"], pts), rel=1e-9
    )


def test_example_building_eal_by_hand_from_the_runs(built: dict) -> None:
    """EAL by hand from the per-run wall depths in the cache (as the blind notebook reads them);
    skipped where the cache is absent (CI on GitHub)."""
    import numpy as np
    import yaml

    f4 = paths.CACHE / "f4"
    detail = paths.CACHE / "assets" / "buildings_detail.csv"
    if not (f4 / "selection.json").is_file() or not detail.is_file():
        pytest.skip("F4 per-run cache not present")
    import geopandas as gpd

    footprints = paths.CACHE / "nyc-building-footprints" / "footprints-box.geojson"
    if not footprints.is_file():
        pytest.skip("footprints not in the cache")
    ex = built["assets"]["example"]
    xr = (
        pd.read_csv(paths.SITE / "data" / "exposures.csv", low_memory=False)
        .set_index("LocNumber")
        .loc[ex["id"]]
    )
    doitt = int(pd.read_csv(detail).set_index("LocNumber").loc[ex["id"], "detail_doitt_id"])
    fp = gpd.read_file(footprints).to_crs("EPSG:32618")
    fp = fp[fp.geometry.notna() & ~fp.geometry.is_empty]
    study = gpd.read_file(paths.SITE / "data" / "study_area.geojson").to_crs("EPSG:32618")
    inside = fp.geometry.representative_point().within(study.geometry.union_all())
    ids = fp[inside.to_numpy()].doitt_id.astype(int).to_numpy()
    (col,) = np.flatnonzero(ids == doitt)
    curves = yaml.safe_load((paths.ROOT / "src/flood_lab/curves/curves.yaml").read_text())
    pts = next(c["points"] for c in curves["building_curves"] if c["id"] == xr["curve_id"])
    runs = json.loads((f4 / "selection.json").read_text())
    total = 0.0
    for r in runs:
        d = float(np.load(f4 / "frequency_cover" / "per_run" / f"{r['label']}.npz")["walls"][col])
        total += r["weight"] * _hand_ratio(d, xr["ffh_m"], xr["basement"], pts)
    eal = total * xr["value_mid_usd_2026"] / sum(r["weight"] for r in runs)
    assert eal == pytest.approx(ex["eal_usd"], rel=1e-6)


def test_component_split_equals_fa_and_one_component_is_its_share(built: dict) -> None:
    c = built["assets"]["components"]
    fa = json.loads((paths.SITE / "data" / "fa" / "metrics.json").read_text())
    shares = fa["share_sets"][fa["main_shares"]]
    assert {x["name"]: x["share"] for x in c["components"]} == pytest.approx(shares, rel=1e-9)
    assert sum(shares.values()) == pytest.approx(1.0)
    for x in c["components"]:
        assert x["share_equal"] == pytest.approx(1 / 3)
    for r in c["recombination"]:
        assert r["eal_whole"] == pytest.approx(r["eal_single"], rel=c["tolerance"])
        assert r["max_rel_difference"] <= c["tolerance"]
    for r in c["raises"]:
        if r["target"] != "site":
            assert r["share_of_site"] == pytest.approx(shares[r["target"]], rel=1e-9)
    assert "by construction" in built["captions"]["components"]
    assert "one depth per site" in built["captions"]["components"]


def test_schematics_use_the_data_and_their_copies_are_current(built: dict) -> None:
    from flood_lab.checks import asset_schematics as sch
    from flood_lab.risk import benefit_cost as bc2
    from flood_lab.risk import components as comp

    s = built["assets"]["schematics"]
    f7 = json.loads((paths.SITE / "data" / "f7" / "metrics.json").read_text())
    sub = s["substation"]
    assert sub["site"] == built["lead"]
    assert sub["ida_depth_m"] == built["sites"][built["lead"]]["ida_lead_depth_m"]
    assert sub["max_depth_m"] == pytest.approx(
        f7["lead"]["catalogue_max_lead_depth_m"][built["lead"]]
    )
    assert sub["outage_depth_m"] == pytest.approx(bc2.OUTAGE_DEPTH_M)
    assert sub["raise_m"] == float(built["question"].split("_h")[1])
    heights = {c["name"]: c["height_m"] for c in sub["components"]}
    assert heights["switchgear"] == pytest.approx(comp.SWITCHGEAR_HEIGHT_M, abs=1e-9)
    for key in ("substation", "building"):
        assert sch.STAMP in s["stamp"]
        assert "not to scale" in s["captions"][key] and "Limit" in s["captions"][key]
        for f in s["files"][key].values():
            assert (paths.SITE / f).is_file(), f
    assert sch.copies_faults() == []
    # no number typed in the drawing code: every float literal there is drawing geometry
    src = (paths.ROOT / "src" / "flood_lab" / "checks" / "asset_schematics.py").read_text()
    for bad in ("0.9144", "0.415", "0.504", "1.2496", "3.844", "0.05,", "0.3729", "0.2089"):
        assert bad not in src, bad


def test_assets_captions_name_no_person_and_label_the_rate(built: dict) -> None:
    text = json.dumps(built["assets"], ensure_ascii=False) + json.dumps(built["captions"])
    assert "Yuri" not in text
    for hit in re.finditer(r"3\.1%", text):
        assert "not a FEMA rate" in text[hit.start() : hit.start() + 40]


def test_comparison_table_equals_its_file(built: dict) -> None:
    doc = json.loads(page.COMPARISON.read_text())
    c = built["assets"]["comparison"]
    assert c is not None and len(c["rows"]) == len(doc["rows"]) == 14
    assert c["columns"] == doc["columns"] and c["columns"][0] == "Framework"
    assert c["tags"] == doc["tags"] and c["tested_tag"] in c["tags"]
    for got, row in zip(c["rows"], doc["rows"], strict=True):
        assert got["framework"] == row["framework"]
        assert [(x["text"], x["tag"]) for x in got["cells"]] == [
            (x["text"], x["tag"]) for x in row["cells"]
        ]
    assert any(x["tag"] == c["tested_tag"] for r in c["rows"] for x in r["cells"])
    cap = built["captions"]["comparison"]
    assert cap.startswith("Limit: cells not tested here") and "no ranking is intended" in cap


def test_comparison_hook_reads_the_file_when_present(tmp_path) -> None:
    assert page.comparison_block(tmp_path / "comparison.json") is None
    tags = ["tested here", "read at the source"]
    doc = {
        "columns": ["Framework", "Purpose"],
        "rows": [{"framework": "CRC", "cells": [{"text": "x", "tag": tags[0], "refs": ["T1"]}]}],
        "tags": tags,
        "source": "docs/research/framework-comparison.md",
        "note": "n",
    }
    path = tmp_path / "comparison.json"
    path.write_text(json.dumps(doc))
    got = page.comparison_block(path)
    assert got["rows"] == [{"framework": "CRC", "cells": [{"text": "x", "tag": tags[0]}]}]
    assert got["source"] == doc["source"] and got["tested_tag"] == "tested here"
    doc["rows"][0]["cells"][0]["tag"] = "other"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        page.comparison_block(path)
    path.write_text(json.dumps({"rows": []}))
    with pytest.raises(ValueError):
        page.comparison_block(path)
