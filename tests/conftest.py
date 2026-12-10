"""Tests parked until their code is ported to crc-sdk 1.x.

crc-sdk 1.0 removed every module the 0.x code imported. The validation project is ported source by
source; the explorer and the hail project follow. A parked test is not collected, and every run
ends with the count of what is parked, so the list cannot be forgotten. Remove an entry when its
code runs on the pinned version.
"""

from __future__ import annotations

from pathlib import Path

import pytest

HERE = Path(__file__).parent

#: whole test files whose subject still imports removed crc-sdk modules
PARKED_FILES = {
    "test_curves.py": "hail curves: crc_sdk.fitting, HazardDataset.from_table",
    "test_explorer.py": "explorer: crc_sdk.connectors, CRC Open through HazardDataset",
    "test_risk_layer.py": "hail risk layer: reaches crc_lab.curves.fit",
    "test_sources.py": "explorer sources: HazardDataset, IBTrACSPlan, NOAAExtremeWaterLevelPlan",
    "test_storm_events.py": "storm events: crc_sdk.geometry.vector.polyfill_wkb",
    "validation/test_data_source_check_era5.py": "draft assessment, not yet ported",
    "validation/test_data_source_check_jrc_flood_011.py": (
        "the 0.11 assessment (fitted curves), kept as the previous version"
    ),
    "validation/test_data_source_check_noaa_water_levels.py": "draft assessment, not yet ported",
}
#: single tests in files that otherwise run
PARKED_TESTS = {
    "test_impacts.py::test_crc_expressions_match_the_callables": "crc_sdk.impacts.ImpactExpression",
    "test_impacts.py::test_plant_parameters_follow_year_and_mounting": "reaches crc_lab.curves.fit",
    "test_crc_surface.py::test_real_repository_uses_only_names_the_installed_upstream_has": (
        "true again when every project is ported"
    ),
}
#: assessment tests that encode crc-sdk 1.1.0 behaviour which 1.2.0 changed on purpose:
#: IBTrACS returns an agency's own points at its own position, GHCNh sets aside an unusable
#: station-year. Yuri deferred re-validation to a later release (2026-12-10, likely 1.3);
#: restore these when IBTrACS and GHCNh are re-run. Keyed by file, then test name.
AWAITING_REVALIDATION = {
    "validation/test_data_source_check_ghcnh.py": {
        "test_assessment_confirms_every_check_on_the_constructed_files": "GHCNh, crc-sdk 1.2.0",
    },
    "validation/test_data_source_check_ibtracs.py": {
        "test_assessment_confirms_every_step_on_the_excerpt": "IBTrACS, crc-sdk 1.2.0",
        "test_a_wrong_reference_rule_ends_as_differs": "IBTrACS, crc-sdk 1.2.0",
        "test_every_step_of_the_statement_is_borne_by_a_check_or_says_why": (
            "IBTrACS, crc-sdk 1.2.0"
        ),
    },
}


def pytest_ignore_collect(collection_path: Path) -> bool | None:
    try:
        relative = collection_path.relative_to(HERE).as_posix()
    except ValueError:
        return None
    return True if relative in PARKED_FILES else None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        relative = Path(str(item.fspath)).relative_to(HERE).as_posix()
        name = item.name.split("[")[0]
        reason = PARKED_TESTS.get(f"{relative}::{name}")
        if reason:
            item.add_marker(pytest.mark.skip(reason=f"awaiting the 1.0 port: {reason}"))
        elif revalidate := AWAITING_REVALIDATION.get(relative, {}).get(name):
            item.add_marker(pytest.mark.skip(reason=f"awaiting re-validation: {revalidate}"))


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    missing = [name for name in PARKED_FILES if not (HERE / name).exists()]
    terminalreporter.write_line(
        f"awaiting the 1.0 port: {len(PARKED_FILES)} test files and {len(PARKED_TESTS)} tests "
        "not run (tests/conftest.py)" + (f"; listed but absent: {missing}" if missing else "")
    )
    terminalreporter.write_line(
        f"awaiting re-validation after a crc-sdk release: "
        f"{sum(map(len, AWAITING_REVALIDATION.values()))} tests not run (tests/conftest.py)"
    )
