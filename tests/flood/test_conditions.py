"""Every verdict is shown with the condition behind it: lines, cards, captions, the rule."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from flood_lab import gallery, paths
from flood_lab.records import Check, Record, condition_line, number_text, numeric


def line(**check: object) -> str:
    return condition_line({"name": "c", "passed": True, **check})


def test_condition_line_states_value_limit_unit_and_verdict() -> None:
    assert (
        line(name="ground", value=2.41, threshold="2.1 ± 0.3", passed=False, unit="m")
        == "ground: measured 2.41 m, limit 2.1 ± 0.3 m: fail"
    )
    assert line(value=0, threshold=0, unit="sites") == "c: measured 0 sites, limit 0 sites: pass"
    assert line(value=12.521, threshold=[9.0, 14.0], unit="km²") == (
        "c: measured 12.52 km², limit 9 to 14 km²: pass"
    )
    assert line(value={"Farragut": 0.017, "Plymouth": 0.03}, threshold=0.1, unit="m") == (
        "c: measured Farragut 0.017, Plymouth 0.03 m, limit 0.1 m: pass"
    )
    # a text limit that names its own unit does not get it twice
    assert line(value=11.29, threshold="11.29 +- 0.01 ft", unit="ft").endswith(
        "limit 11.29 +- 0.01 ft: pass"
    )


def test_rounding_never_makes_a_value_read_as_its_limit() -> None:
    assert "measured 0.50000001, limit 0.5" in line(value=0.50000001, threshold=0.5)
    assert "measured 0.99999999, limit 1" in line(value=0.99999999, threshold=1.0, passed=False)
    assert "measured 11.28, limit 11.29" in line(value=11.2795, threshold=11.285)
    assert "measured 5.41e-16" in line(value=5.414335646491964e-16, threshold=0.001)
    assert number_text(2297442153.41) == "2,297,442,153"
    assert number_text(1000.0) == "1000" and number_text(0.0330) == "0.033"


def test_not_judged_gives_its_reason_and_missing_values_say_so() -> None:
    text = line(value=None, threshold=None, passed=None, note="no threshold in the plan")
    assert text == "c: measured not stated, limit not stated: not judged (no threshold in the plan)"
    long = line(passed=None, value=1, threshold=None, note="word " * 100)
    assert long.endswith("...)") and len(long) < 300


def test_numeric_values() -> None:
    assert numeric(0) and numeric([1.5, 2]) and numeric({"a": 1, "b": [0.1, 0.2]})
    assert not numeric(True) and not numeric("all four sites") and not numeric(None)
    assert not numeric({"a": 1, "call": "x"}) and not numeric([]) and not numeric(float("nan"))


def test_old_checks_load_and_new_fields_are_written(tmp_path: Path) -> None:
    Record(
        "t", "F0", "x", checks=[Check("a", "r", True, 1, 2, unit="m", figures=("a.png",))]
    ).write(tmp_path)
    check = json.loads((tmp_path / "t.json").read_text())["checks"][0]
    assert check["unit"] == "m" and check["figures"] == ["a.png"]
    old = {k: v for k, v in check.items() if k not in ("unit", "figures")}
    assert condition_line(old) == "a: measured 1, limit 2: pass"


@pytest.fixture
def layout(tmp_path: Path) -> gallery.Layout:
    layout = gallery.Layout(tmp_path)
    layout.records.mkdir(parents=True)
    for name in ("map.png", "bars.png"):
        figure = layout.figures / "c9" / name
        figure.parent.mkdir(parents=True, exist_ok=True)
        figure.write_bytes(b"\x89PNG fake")
    Record(
        id="c9",
        stage="C9",
        title="Mixed",
        checks=[
            Check("first ok", "r", True, 1, 2),
            Check("open one", "r", None, 3, None, note="no threshold in the plan"),
            Check("ground", "r", False, 2.41, "2.1 ± 0.3", unit="m", figures=("map.png",)),
            *(Check(f"ok {i}", "r", True, i, 10) for i in range(7)),
        ],
        figures=["docs/flood/figures/c9/map.png", "docs/flood/figures/c9/bars.png"],
        notes=["Toy."],
    ).write(layout.records)
    return layout


def card(page: str, record_id: str) -> str:
    match = re.search(rf'<article class="card" id="record-{record_id}">(.*?)</article>', page, re.S)
    assert match
    return match.group(1)


def test_card_lists_failed_then_not_judged_then_passed_folded(layout: gallery.Layout) -> None:
    text = card(gallery.render(layout), "c9")
    block = text.split("</header>")[1].split('<p class="mute small">Record')[0]
    assert block.startswith('\n<div class="conditions">')
    failed = block.index("ground: measured 2.41 m, limit 2.1 ± 0.3 m: fail")
    open_ = block.index("open one: measured 3, limit not stated: not judged (no threshold")
    passed = block.index("first ok: measured 1, limit 2: pass")
    assert failed < open_ < passed
    assert "<summary>8 conditions passed</summary>" in block
    # the full table is still there
    assert "<th>Threshold</th>" in text


def test_figure_captions_list_their_conditions(layout: gallery.Layout) -> None:
    text = card(gallery.render(layout), "c9")
    named = text.split("<b>map.png.</b>")[1].split("</figcaption>")[0]
    assert "ground: measured 2.41 m" in named and "first ok" not in named
    other = text.split("<b>bars.png.</b>")[1].split("</figcaption>")[0]
    assert "ground: measured 2.41 m" in other and "open one: measured 3" in other
    assert "8 conditions passed" in other and "first ok" not in other


def test_condition_rule() -> None:
    def doc(*checks: Check) -> dict:
        return Record("x", "F0", "x", checks=list(checks)).document()

    assert gallery.condition_faults(doc(Check("a", "r", True, 1, 2)), "x") == []
    assert gallery.condition_faults(doc(Check("a", "r", None, note="reported")), "x") == []
    assert gallery.condition_faults(doc(Check("a", "r", None, threshold="no verdict")), "x") == []
    assert gallery.condition_faults(doc(Check("a", "r", False, 1, "below 2")), "x") == []
    found = gallery.condition_faults(
        doc(
            Check("words", "r", True, "all four sites", "non-decreasing"),
            Check("nolimit", "r", True, 3, None),
            Check("silent", "r", None),
        ),
        "x",
    )
    assert found == [
        "x: check 'words' is judged without a numeric value",
        "x: check 'nolimit' is judged without a stated limit",
        "x: check 'silent' is not judged and says not why (note or threshold)",
    ]


def test_exemptions_name_existing_records_only() -> None:
    ids = {path.stem for path in paths.RECORDS.glob("*.json")}
    assert set(gallery.CONDITION_EXEMPT) <= ids
    assert all(why.strip() for why in gallery.CONDITION_EXEMPT.values())


def test_restatement_touches_check_wording_only_and_once() -> None:
    from flood_lab import restate

    for record_id in restate.RESTATEMENTS:
        document = json.loads((paths.RECORDS / f"{record_id}.json").read_text())
        assert any(n.startswith(restate.MARK) for n in document["notes"]), record_id
        assert restate.restated(document) is document  # already restated: nothing to do


def test_restatement_of_an_original_record() -> None:
    from flood_lab import restate

    original = {
        "id": "f0-solver-timing",
        "notes": ["a note"],
        "created_at": "2026-11-25T19:08:07Z",
        "numbers": {"runs": 13},
        "checks": [
            {"name": "runs_completed", "passed": True, "value": "13 of 13", "threshold": 13},
            {"name": "other", "passed": True, "value": 1, "threshold": 2},
        ],
    }
    new = restate.restated(original)
    assert new["checks"][0]["value"] == 13 and new["checks"][0]["unit"] == "runs"
    assert new["checks"][1] == original["checks"][1]
    assert [c["passed"] for c in new["checks"]] == [True, True]
    assert {k: v for k, v in new.items() if k not in ("checks", "notes")} == {
        k: v for k, v in original.items() if k not in ("checks", "notes")
    }
    assert new["notes"][0] == "a note" and new["notes"][1].startswith(restate.MARK)
    assert original["checks"][0]["value"] == "13 of 13"  # the input is not changed
    assert restate.restated(new) is new


def test_pages_carry_the_conditions_behind_c2_and_the_stage_card() -> None:
    section = json.loads((paths.SITE / "data" / "coastal" / "section.json").read_text())
    c2 = next(r for r in section["checks"] if r["stage"] == "C2")
    assert c2["verdict"] == "fail"
    assert c2["conditions"]["open"][0] == (
        "Ground at KIN-504 (section 9): measured 2.41 m NAVD88, limit 2.10 ± 0.30 m NAVD88: fail"
    )
    assert all("conditions" in f for f in section["figures"])
    page = json.loads((paths.SITE / "data" / "page.json").read_text())
    cards = [r for r in page["gallery"]["records"] if "conditions" in r]
    assert cards and all(r["conditions"]["open"] for r in cards if r["verdict"] != "pass")
