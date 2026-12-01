"""V5: the projects in this repository keep to themselves, and each one's site check runs."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
SITE = SRC.parent / "site"
#: package -> the other packages of this repository it may import
ALLOWED = {
    "lab_common": set(),
    "crc_event_loss": set(),
    "crc_lab": {"lab_common"},
    "crc_data_explorer": {"lab_common"},
    "data_source_check": set(),
    "flood_lab": {"lab_common", "crc_event_loss"},
}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = {
        (n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
    }
    names |= {
        a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    }
    return names


@pytest.mark.parametrize("package", sorted(ALLOWED))
def test_packages_import_only_what_they_may(package: str) -> None:
    others = set(ALLOWED) - {package} - ALLOWED[package]
    for path in (SRC / package).rglob("*.py"):
        assert not _imports(path) & others, f"{path} imports {_imports(path) & others}"


def test_every_registry_layer_belongs_to_one_project_check() -> None:
    registry = json.loads((SITE / "layers.json").read_text())
    origins = {s["origin"] for s in registry["sources"]}
    assert origins == {"crc-lab", "crc-sdk"}  # the two origins the site checks cover


def test_layer_check_reports_a_missing_file(tmp_path: Path) -> None:
    from lab_common.site import missing_files, missing_layer_files

    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "manifest.json").write_text(json.dumps({"horizons": [2050]}))
    (tmp_path / "data" / "a.json").write_text("{}")
    registry = {
        "sources": [{"id": "s1", "origin": "crc-sdk"}, {"id": "s2", "origin": "crc-lab"}],
        "layers": [
            {"id": "outline", "kind": "geojson", "file": "data/a.json"},
            {"id": "cells", "kind": "h3-cells", "source_id": "s1", "file": "data/c/{horizon}.json"},
            {"id": "pts", "kind": "points", "source_id": "s2", "file": "data/a.json"},
            {"id": "lost", "kind": "points", "source_id": "nobody", "file": "data/a.json"},
        ],
    }
    (tmp_path / "layers.json").write_text(json.dumps(registry))
    missing, count = missing_layer_files(tmp_path, "crc-sdk")
    assert count == 2  # the outline and the cells; the crc-lab layer is the other project's
    assert missing == ["data/c/2050.json", "source entry for layer lost (nobody)"]
    missing, count = missing_layer_files(tmp_path, "crc-lab")
    assert count == 2 and missing == ["source entry for layer lost (nobody)"]
    assert missing_files(tmp_path, ("layers.json", "nope.css")) == ["nope.css"]


SHARED_DESIGN = ("shared/tokens.css", "shared/site-header.js", "shared/site-header.css")


@pytest.mark.parametrize("project", ["crc_lab", "crc_data_explorer"])
@pytest.mark.parametrize("removed", SHARED_DESIGN)
def test_site_check_reports_a_missing_shared_design_file(
    project: str, removed: str, tmp_path: Path, monkeypatch, capsys
) -> None:
    """The shared tokens and header (docs/design-guide.md) are in every project's file list."""
    import importlib
    import shutil

    check = importlib.import_module(f"{project}.check_site")
    # the registry layers are checked by test_layer_check_reports_a_missing_file
    monkeypatch.setattr(check, "missing_layer_files", lambda site, origin: ([], 0))
    video = json.loads((SITE / "layers.json").read_text()).get("demo", {}).get("video")
    for name in check.SHARED + check.FILES + ((video,) if video else ()):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SITE / name, tmp_path / name)
    assert check.main(tmp_path) == 0
    (tmp_path / removed).unlink()
    assert check.main(tmp_path) == 1
    assert f"missing: {removed}" in capsys.readouterr().out


def test_pages_forward_old_addresses() -> None:
    landing = (SITE / "index.html").read_text()
    assert "validation/explore/" in landing and '"hail/"' in landing and "hashchange" in landing
    assert "location.replace(EXPLORER" in (SITE / "hail" / "hail.js").read_text()
    assert "location.replace(HAIL" in (SITE / "validation" / "explore" / "explore.js").read_text()
    assert 'location.replace("../"' in (SITE / "next" / "index.html").read_text()
