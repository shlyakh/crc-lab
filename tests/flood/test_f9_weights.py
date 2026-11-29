"""F9: the release manifest of the emulator's weights and the checks on a download (offline)."""

from __future__ import annotations

import hashlib
import io
import json

import pytest

from flood_lab.emulator import weights


def test_manifest_names_the_release_file() -> None:
    m = weights.manifest()
    assert weights.url(m) == (
        "https://github.com/shlyakh/crc-lab/releases/download/flood-f9-emulator-v3/f9-emulator-v3.pt"
    )
    assert len(m["sha256"]) == 64 and m["bytes"] > 0
    assert (weights.MODEL_DIR / m["config"]).exists()
    assert (weights.MODEL_DIR / m["threshold"]).exists()


def _manifest(data: bytes) -> dict:
    return {
        "repository": "o/r",
        "release_tag": "t",
        "file": "w.pt",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def test_fetch_keeps_a_matching_file_and_refuses_another(tmp_path) -> None:
    data = b"weights"
    m = _manifest(data)
    seen = []

    def opener(u):
        seen.append(u)
        return io.BytesIO(data)

    path = weights.fetch(tmp_path, m, opener)
    assert path.read_bytes() == data and seen == ["https://github.com/o/r/releases/download/t/w.pt"]
    # a second call reads the verified cache, no download
    weights.fetch(tmp_path, m, opener)
    assert len(seen) == 1
    bad = dict(m, sha256="0" * 64, file="x.pt")
    with pytest.raises(ValueError):
        weights.fetch(tmp_path, bad, lambda u: io.BytesIO(data))
    assert not (tmp_path / "f9" / "model" / "x.pt").exists()
    assert not (tmp_path / "f9" / "model" / "x.pt.part").exists()


def test_install_places_member_and_threshold(tmp_path) -> None:
    w = tmp_path / "w.pt"
    w.write_bytes(b"x")
    member = weights.install(w, tmp_path, "release")
    assert (member / "best.pt").read_bytes() == b"x"
    assert json.loads((member / "config.json").read_text())["seed"] == 20261128
    assert (tmp_path / "f9" / "predict" / "release" / "threshold.json").exists()
