"""The Mozambique checks of ``flood_lab.check_site`` added after the review of 22 Dec 2026: the
coastal page data against its M15a record, and the forward trial's files, which must be present
(a missing one passed before). Offline: committed files, copied into a temporary root to break."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from flood_lab import check_site, paths
from flood_lab.mozambique import forward_country

ROOT = paths.ROOT
COASTAL = Path("site/mozambique/coastal")
FORWARD = Path("site/mozambique/forward")


def _coastal_root(tmp_path: Path) -> Path:
    """A root holding the M15a record, coastal.json and an empty stand-in for each listed image."""
    for rel in (Path(check_site.COASTAL_RECORD), COASTAL / "coastal.json"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    for image in json.loads((ROOT / COASTAL / "coastal.json").read_text())["images"]:
        (tmp_path / COASTAL / image["file"]).write_bytes(b"")
    return tmp_path


def test_committed_coastal_page_equals_its_record() -> None:
    assert check_site.coastal_mozambique_faults() == []


def test_coastal_copy_passes_then_fails_on_a_changed_figure(tmp_path: Path) -> None:
    root = _coastal_root(tmp_path)
    assert check_site.coastal_mozambique_faults(root) == []
    page_file = root / COASTAL / "coastal.json"
    page = json.loads(page_file.read_text())
    page["national"][0]["area_km2"] += 1
    page_file.write_text(json.dumps(page))
    found = check_site.coastal_mozambique_faults(root)
    assert len(found) == 1 and "coastal.json differs" in found[0] and "national" in found[0]


def test_coastal_fails_on_a_missing_image_or_file(tmp_path: Path) -> None:
    root = _coastal_root(tmp_path)
    first = json.loads((root / COASTAL / "coastal.json").read_text())["images"][0]["file"]
    (root / COASTAL / first).unlink()
    assert check_site.coastal_mozambique_faults(root) == [
        f"missing: site/mozambique/coastal/{first} (listed in coastal.json)"
    ]
    (root / COASTAL / "coastal.json").unlink()
    assert check_site.coastal_mozambique_faults(root) == [
        "missing: site/mozambique/coastal/coastal.json"
    ]


def test_decades_faults_fail_when_a_file_is_missing(tmp_path: Path) -> None:
    assert forward_country.decades_faults(tmp_path) == [
        "missing: site/mozambique/forward/data/decades.json",
        "missing: site/mozambique/forward/data/decades_cells.json",
    ]
    shutil.copy(ROOT / FORWARD / "data" / "decades.json", tmp_path / "decades.json")
    assert forward_country.decades_faults(tmp_path) == [
        "missing: site/mozambique/forward/data/decades_cells.json"
    ]


def test_forward_faults_fail_when_country_loss_is_missing(tmp_path: Path) -> None:
    for name in ("index.html", "data/forward.json", "data/loss.json", "data/country.json"):
        (tmp_path / FORWARD / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / FORWARD / name, tmp_path / FORWARD / name)
    assert check_site.forward_faults(tmp_path) == [
        "missing: site/mozambique/forward/data/country_loss.json"
    ]
