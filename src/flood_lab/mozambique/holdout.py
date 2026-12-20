"""The 2026 hold-out (requirement FR-16; Mozambique stage M6, plan step 9).

Tuning happens on 2013 only; the January 2026 flood is held out. Every file that carries 2026
truth lies under a hold-out root (``holdout_roots``):

- the EMSR857 cache of stage M3 (``$FLOOD_CACHE/mozambique/ems/``);
- the M6 cache and site folders named ``holdout_2026`` (GFM, UNOSAT 2026, EMS extents on the
  M6 grid, their FLEXTH depth, outlines and the 2026 acquisition table);
- the M7 cache and site folders named ``holdout_2026`` (2026 flows and release cases);
- files derived from 2026 truth: the M3, M6 and M7 records and reports, the M3 score tables, the
  2026 figures of M6 and the page data under ``site/mozambique/``.

Tuning code is any module matching ``TUNING_PATTERNS`` (M8 writes them). Two guards apply to it:

- ``scan_file``: the module may not import a module that reads 2026 truth (``HOLDOUT_MODULES``;
  from this module only ``tuning_guard`` may be imported), name a hold-out path, or contain the
  year 2026;
- ``tuning_guard``: inside it, any ``open`` of a file under a hold-out root raises
  ``PermissionError`` (a Python audit hook, installed once and active only inside the context).

The scorer (M3, M9) and the page code are not tuning code: they read 2026 extents outside the
guard, as M3 already does. ``tests/flood/test_m6_holdout.py`` is the FR-16 test.
"""

from __future__ import annotations

import ast
import contextlib
import contextvars
import os
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from flood_lab import cache, paths

HOLDOUT_DIR = "holdout_2026"
#: module globs below ``src/`` that are tuning code (M8 names its modules to match)
TUNING_PATTERNS = (
    "flood_lab/mozambique/tuning*.py",
    "flood_lab/mozambique/sfincs_*.py",
    "flood_lab/mozambique/tune_*.py",
    "flood_lab/checks/m8_*.py",
)
#: modules that read 2026 truth; tuning code may not import them
HOLDOUT_MODULES = (
    "flood_lab.mozambique.ems",
    "flood_lab.mozambique.holdout",
    "flood_lab.mozambique.truth_2026",
    "flood_lab.checks.m3_chokwe_score",
    "flood_lab.checks.m6_truth_set",
    "flood_lab.checks.m7_flow_forcing",
    "flood_lab.mozambique.release_2026",
    "flood_lab.page_mozambique",
)
#: the names tuning code may import from this module: the guard, and the roots as text for the
#: same guard in a child process (the M8 builder runs in its own environment); naming a root does
#: not read it
ALLOWED_FROM_HOLDOUT = ("tuning_guard", "guard_roots")
_PATH_WORDS = re.compile(
    r"holdout_2026|mozambique/ems\b|chokwe_scores|records/m3\.json|records/m6\.json"
    r"|records/m7\.json"
)
_YEAR = re.compile(r"(?<!\d)2026(?!\d)")


def holdout_roots() -> list[Path]:
    """Every file or folder that holds 2026 truth (module docstring)."""
    site = paths.ROOT / "site"
    data = site / "flood" / "data" / "mozambique"
    records = site / "flood" / "tests" / "records"
    return [
        cache.root() / "mozambique" / "ems",
        cache.root() / "mozambique" / "m6" / HOLDOUT_DIR,
        cache.root() / "mozambique" / "m7" / HOLDOUT_DIR,
        data / "m6" / HOLDOUT_DIR,
        data / "m7" / HOLDOUT_DIR,
        data / "chokwe_scores.csv",
        data / "chokwe_scores.json",
        records / "m3.json",
        records / "m6.json",
        records / "m7.json",
        site / "mozambique",
        site / "flood" / "tests" / "figures" / "m6" / HOLDOUT_DIR,
        paths.DOCS / "figures" / "m6" / HOLDOUT_DIR,
        site / "flood" / "tests" / "figures" / "m7" / HOLDOUT_DIR,
        paths.DOCS / "figures" / "m7" / HOLDOUT_DIR,
        paths.DOCS / "reports" / "MZ3-chokwe-score.md",
        paths.DOCS / "reports" / "MZ6-satellite-truth-depth.md",
        paths.DOCS / "reports" / "MZ7-flow-forcing-envelope.md",
    ]


def guard_roots() -> list[str]:
    """The hold-out roots as absolute paths, for a guard in a child process."""
    return [os.path.abspath(os.fspath(r)) for r in holdout_roots()]


def _inside(path: Path, roots: Sequence[Path]) -> bool:
    p = os.path.abspath(os.fspath(path))
    for r in roots:
        root = os.path.abspath(os.fspath(r))
        if p == root or p.startswith(root.rstrip(os.sep) + os.sep):
            return True
    return False


def is_holdout(path: Path, roots: Sequence[Path] | None = None) -> bool:
    return _inside(path, holdout_roots() if roots is None else roots)


# ---------------------------------------------------------------------------- runtime guard
_ACTIVE: contextvars.ContextVar[tuple[Path, ...] | None] = contextvars.ContextVar(
    "flood_lab_holdout", default=None
)
_INSTALLED = False


def _hook(event: str, args: tuple[object, ...]) -> None:
    if event != "open":
        return
    roots = _ACTIVE.get()
    if not roots or not args:
        return
    target = args[0]
    if isinstance(target, (str, bytes, os.PathLike)) and not isinstance(target, int):
        name = os.fsdecode(target)
        if _inside(Path(name), roots):
            raise PermissionError(f"FR-16: tuning code may not read 2026 truth: {name}")


@contextlib.contextmanager
def tuning_guard(roots: Sequence[Path] | None = None) -> Iterator[None]:
    """Inside, opening a file under a hold-out root raises ``PermissionError``."""
    global _INSTALLED
    if not _INSTALLED:
        sys.addaudithook(_hook)
        _INSTALLED = True
    token = _ACTIVE.set(tuple(holdout_roots() if roots is None else roots))
    try:
        yield
    finally:
        _ACTIVE.reset(token)


# ---------------------------------------------------------------------------- static scan
@dataclass(frozen=True)
class Violation:
    file: str
    line: int
    kind: str  # hold-out import, hold-out path, year 2026
    text: str


def _held_module(name: str) -> bool:
    return any(name == m or name.startswith(m + ".") for m in HOLDOUT_MODULES)


def scan_source(source: str, name: str) -> list[Violation]:
    """What in ``source`` would let tuning code reach 2026 truth."""
    out: list[Violation] = []
    tree = ast.parse(source, filename=name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if _held_module(alias.name):
                    out.append(Violation(name, node.lineno, "hold-out import", alias.name))
        elif isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
            for alias in node.names:
                full = f"{mod}.{alias.name}"
                if mod == "flood_lab.mozambique.holdout":
                    if alias.name not in ALLOWED_FROM_HOLDOUT:
                        out.append(Violation(name, node.lineno, "hold-out import", full))
                elif _held_module(mod) or _held_module(full):
                    out.append(Violation(name, node.lineno, "hold-out import", full))
    for i, line in enumerate(source.splitlines(), start=1):
        if _PATH_WORDS.search(line):
            out.append(Violation(name, i, "hold-out path", line.strip()))
        if _YEAR.search(line):
            out.append(Violation(name, i, "year 2026", line.strip()))
    return out


def scan_file(path: Path) -> list[Violation]:
    return scan_source(path.read_text(encoding="utf-8"), str(path))


def tuning_modules(src: Path) -> list[Path]:
    found: set[Path] = set()
    for pattern in TUNING_PATTERNS:
        found.update(src.glob(pattern))
    return sorted(found)
