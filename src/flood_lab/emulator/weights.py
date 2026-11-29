"""F9: the emulator's weights as a GitHub release file, fetched and checked against their sha256.

    uv run python -m flood_lab.emulator.weights fetch      # download into the cache and install
    uv run python -m flood_lab.emulator.weights check      # verify a file already in the cache

The weights (17.5 MB) are not in git. ``docs/flood/models/f9/model.json`` names the release, the
file, its size and sha256; ``config.json`` and ``threshold.json`` beside it are the training
configuration and the wet threshold chosen on the validation storms. ``fetch`` downloads the file to
``f9/model/`` in the cache, refuses it unless size and sha256 match, and installs it as a member of
``f9/train/<tag>/member0/`` (default tag ``release``), so that

    uv run --extra flood --extra emulator python -m flood_lab.emulator.predict --tag release

predicts with it. Numpy and the standard library only; no network unless ``fetch`` is called.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import urllib.request
from pathlib import Path

from flood_lab import cache, paths

MODEL_DIR = paths.DOCS / "models" / "f9"
MANIFEST = MODEL_DIR / "model.json"


def manifest(path: Path = MANIFEST) -> dict:
    return json.loads(path.read_text())


def url(m: dict) -> str:
    return f"https://github.com/{m['repository']}/releases/download/{m['release_tag']}/{m['file']}"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(path: Path, m: dict) -> None:
    """Raise unless ``path`` has the manifest's size and sha256."""
    size = path.stat().st_size
    if size != m["bytes"]:
        raise ValueError(f"{path}: {size} bytes, the manifest says {m['bytes']}")
    got = sha256(path)
    if got != m["sha256"]:
        raise ValueError(f"{path}: sha256 {got}, the manifest says {m['sha256']}")


def cached(root: Path, m: dict) -> Path:
    return root / "f9" / "model" / m["file"]


def fetch(root: Path | None = None, m: dict | None = None, opener=urllib.request.urlopen) -> Path:
    """Download the weights (unless a verified copy is cached) and return their path."""
    root = root or cache.root()
    m = m or manifest()
    dest = cached(root, m)
    if dest.exists():
        verify(dest, m)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    try:
        with opener(url(m)) as r, tmp.open("wb") as f:
            shutil.copyfileobj(r, f)
        verify(tmp, m)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    os.replace(tmp, dest)
    return dest


def install(weights: Path, root: Path, tag: str = "release", model_dir: Path = MODEL_DIR) -> Path:
    """Copy verified weights, their config and threshold into ``f9/train/<tag>/member0/`` and the
    threshold into ``f9/predict/<tag>/`` (the threshold is not chosen again)."""
    member = root / "f9" / "train" / tag / "member0"
    member.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(weights, member / "best.pt")
    shutil.copyfile(model_dir / "config.json", member / "config.json")
    (member / "done.json").write_text(json.dumps({"from": "release"}) + "\n", encoding="utf-8")
    pred = root / "f9" / "predict" / tag
    pred.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(model_dir / "threshold.json", pred / "threshold.json")
    return member


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=("fetch", "check"))
    ap.add_argument("--tag", default="release")
    a = ap.parse_args(argv)
    root, m = cache.root(), manifest()
    if a.command == "check":
        verify(cached(root, m), m)
        print(json.dumps({"verified": str(cached(root, m)), "sha256": m["sha256"]}))
        return 0
    path = fetch(root, m)
    member = install(path, root, a.tag)
    print(json.dumps({"weights": str(path), "installed": str(member), "url": url(m)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
