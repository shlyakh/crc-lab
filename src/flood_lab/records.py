"""The flood lab's record format (requirement FG2).

Every check writes one JSON record: what went in (with checksums), the software that ran, the
parameters with their source tags, the numbers produced and whether each rule passed. Pages and
reports are generated from records and never typed.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
import re
import textwrap
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from typing import Any

from lab_common.io import write_json_atomic

SCHEMA = "flood_lab/0.1"
#: source tags of requirements section 4
TAGS = ("S", "I", "P", "V")
#: outcomes of a comparison or a fact, as in docs/validation/method.md
OUTCOMES = ("confirmed", "differs", "not checked", "not applicable")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def software(*extra: str) -> dict[str, str]:
    """Versions of the pinned CRC packages, Python and any other distribution named."""
    found = {"python": platform.python_version()}
    for name in ("crc-sdk", "crc-framework", *extra):
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = "not installed"
    return found


@dataclass(frozen=True)
class Input:
    path: str
    sha256: str
    bytes: int
    url: str = ""

    @classmethod
    def of(cls, path: Path, *, root: Path, url: str = "") -> Input:
        return cls(str(path.relative_to(root)), sha256_file(path), path.stat().st_size, url)


@dataclass(frozen=True)
class Parameter:
    name: str
    value: Any
    tag: str
    source: str = ""

    def __post_init__(self) -> None:
        if self.tag not in TAGS:
            raise ValueError(f"tag must be one of {TAGS}, got {self.tag!r}")
        if self.tag == "S" and not self.source:
            raise ValueError(f"parameter {self.name!r} is tagged [S] and names no source")


@dataclass(frozen=True)
class Check:
    """One rule with its verdict. ``proposed`` marks a threshold that is a starting value.

    A judged check (``passed`` True or False) states a numeric ``value`` (a number, or a small
    list or mapping of numbers) and a ``threshold`` (a number, a range, or a short exact
    statement); ``unit`` names the unit of both. An unjudged check (``passed`` None) says why in
    ``note`` or ``threshold``. ``figures`` names (by file name) the record's figures the check
    bears on. Records written before ``unit`` and ``figures`` existed load without them.
    """

    name: str
    rule: str
    passed: bool | None
    value: Any = None
    threshold: Any = None
    proposed: bool = False
    note: str = ""
    unit: str = ""
    figures: tuple[str, ...] = ()


@dataclass
class Record:
    id: str
    stage: str
    title: str
    inputs: list[Input] = field(default_factory=list)
    parameters: list[Parameter] = field(default_factory=list)
    numbers: dict[str, Any] = field(default_factory=dict)
    tables: dict[str, Any] = field(default_factory=dict)
    checks: list[Check] = field(default_factory=list)
    figures: list[str] = field(default_factory=list)
    software: dict[str, str] = field(default_factory=software)
    notes: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool | None:
        """True when every rule passed; None when a rule could not be judged; else False."""
        verdicts = [check.passed for check in self.checks]
        if any(verdict is False for verdict in verdicts):
            return False
        if any(verdict is None for verdict in verdicts):
            return None
        return True

    def document(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            **asdict(self),
            "passed": self.passed,
            "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def write(self, folder: Path) -> Path:
        path = folder / f"{self.id}.json"
        write_json_atomic(
            path, self.document(), indent=1, separators=(",", ": "), sort_keys=True, default=str
        )
        return path


VERDICT_WORDS = {True: "pass", False: "fail", None: "not judged"}
#: how many entries of a list or mapping a condition line shows before "and n more"
SHOWN_ITEMS = 8
#: characters of a note shown as the reason of a check that was not judged
REASON_CHARS = 220


def is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def numeric(value: Any) -> bool:
    """A number, or a non-empty list or mapping whose entries are all numeric (nesting allowed)."""
    if is_number(value):
        return math.isfinite(value)
    if isinstance(value, list | tuple):
        return bool(value) and all(numeric(v) for v in value)
    if isinstance(value, Mapping):
        return bool(value) and all(numeric(v) for v in value.values())
    return False


def stated_limit(threshold: Any) -> bool:
    """A numeric threshold, a non-empty statement, or a mapping of either."""
    if isinstance(threshold, Mapping):
        return bool(threshold) and all(stated_limit(v) for v in threshold.values())
    return numeric(threshold) or (isinstance(threshold, str) and bool(threshold.strip()))


def number_text(x: float, digits: int = 4, min_decimals: int = 0) -> str:
    """A number with ``digits`` significant figures (and at least ``min_decimals`` decimals below
    10,000); integers and large numbers in full."""
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return f"{x:,}" if abs(x) >= 10_000 else str(x)
    if not math.isfinite(x):
        return str(x)
    if x == int(x) and abs(x) < 1e15:
        whole = int(x)
        return f"{whole:,}" if abs(whole) >= 10_000 else str(whole)
    size = abs(x)
    if size >= 10_000:
        return f"{x:,.0f}"
    if size < 1e-3:
        mantissa, exponent = f"{x:.{max(digits - 2, 1)}e}".split("e")
        if "." in mantissa:
            mantissa = mantissa.rstrip("0").rstrip(".")
        return f"{mantissa}e{exponent}"
    decimals = max(digits - 1 - math.floor(math.log10(size)), min_decimals, 0)
    text = f"{x:.{decimals}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def _distinct(x: float, against: list[float], min_decimals: int = 0) -> str:
    """``x`` rounded so that it never reads equal to, or on the other side of, a limit."""
    for digits in range(4, 16):
        text = number_text(x, digits, min_decimals)
        shown = float(text.replace(",", ""))
        if all(
            (shown == limit) == (x == limit) and (shown < limit) == (x < limit) for limit in against
        ):
            return text
    return repr(x)


NUMBER = re.compile(r"[-+]?\d+(?:\.(\d+))?")


def _limits(threshold: Any) -> list[float]:
    """The numbers of a limit, also those written in a statement ("2.10 ± 0.30")."""
    if is_number(threshold):
        return [float(threshold)]
    if isinstance(threshold, list | tuple) and all(is_number(t) for t in threshold):
        return [float(t) for t in threshold]
    if isinstance(threshold, str):
        return [float(m.group(0)) for m in NUMBER.finditer(threshold)]
    return []


def _decimals(threshold: Any) -> int:
    """One more decimal than the finest number written in a statement limit, else 0."""
    if not isinstance(threshold, str):
        return 0
    found = [len(m.group(1) or "") for m in NUMBER.finditer(threshold)]
    return max(found) + 1 if found and max(found) else 0


def shown(
    value: Any, against: list[float] | None = None, *, limit: bool = False, min_decimals: int = 0
) -> str:
    """A value as plain text: ranges "1.80 to 2.40", mappings "Farragut 0.017, Plymouth 0.030"."""
    against = against or []
    if value is None or value == "":
        return "not stated"
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "yes" if value else "no"
    if is_number(value):
        return (
            _distinct(value, against, min_decimals)
            if against
            else number_text(value, min_decimals=min_decimals)
        )
    if isinstance(value, list | tuple):
        if not value:
            return "none"
        if limit and len(value) == 2 and all(is_number(v) for v in value):
            return f"{shown(value[0])} to {shown(value[1])}"
        items = [
            f"[{shown(v, against, min_decimals=min_decimals)}]"
            if isinstance(v, list | tuple)
            else shown(v, against, min_decimals=min_decimals)
            for v in value[:SHOWN_ITEMS]
        ]
        more = f" and {len(value) - SHOWN_ITEMS} more" if len(value) > SHOWN_ITEMS else ""
        return ", ".join(items) + more
    if isinstance(value, Mapping):
        if not value:
            return "none"
        keys = list(value)
        items = []
        for key in keys[:SHOWN_ITEMS]:
            inner = value[key]
            text = shown(inner, against, limit=limit, min_decimals=min_decimals)
            if isinstance(inner, Mapping | list | tuple) and not (
                limit and isinstance(inner, list | tuple) and len(inner) == 2
            ):
                text = f"({text})"
            items.append(f"{key} {text}")
        more = f" and {len(keys) - SHOWN_ITEMS} more" if len(keys) > SHOWN_ITEMS else ""
        return ", ".join(items) + more
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def _reason(note: str) -> str:
    note = " ".join(note.split())
    if len(note) <= REASON_CHARS:
        return note
    cut = note[:REASON_CHARS].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + " ..."


def condition_line(check: Mapping[str, Any], *, reason: bool = True) -> str:
    """One check as one sentence: what was measured, against what limit, and the verdict.

    The one wording used by the gallery cards, figure captions and the pages, so a verdict is
    never shown without the condition behind it. Reads a check as stored in a record
    (a mapping with ``name``, ``value``, ``threshold``, ``passed`` and optionally ``unit`` and
    ``note``). Numbers are rounded to four significant figures unless that would make a value
    read equal to its limit, or on the other side of it; a check that was not judged ends with
    its reason (the note) when it has one.
    """
    unit = f" {check['unit']}" if check.get("unit") else ""
    value, threshold = check.get("value"), check.get("threshold")
    verdict = VERDICT_WORDS[check.get("passed")]
    if reason and check.get("passed") is None and str(check.get("note", "")).strip():
        verdict += f" ({_reason(str(check['note']))})"
    if (
        isinstance(value, Mapping)
        and isinstance(threshold, Mapping)
        and value
        and set(value) == set(threshold)
    ):
        pairs = []
        for key in value:
            v, t = value[key], threshold[key]
            t_unit = unit if not isinstance(t, str) or t.rstrip()[-1:].isdigit() else ""
            v_text = shown(v, _limits(t), min_decimals=_decimals(t))
            pairs.append(f"{key} {v_text}{unit}, limit {shown(t, limit=True)}{t_unit}")
        return f"{check['name']}: measured " + "; ".join(pairs) + f": {verdict}"
    limit_text = shown(threshold, limit=True)
    limit_unit = unit if threshold not in (None, "") and not isinstance(threshold, str) else ""
    if isinstance(threshold, str) and unit and threshold.rstrip()[-1:].isdigit():
        limit_unit = unit
    value_unit = unit if value not in (None, "") and not isinstance(value, str) else ""
    return (
        f"{check['name']}: measured "
        f"{shown(value, _limits(threshold), min_decimals=_decimals(threshold))}{value_unit}, "
        f"limit {limit_text}{limit_unit}: {verdict}"
    )


def _as_mapping(check: Any) -> Mapping[str, Any]:
    return asdict(check) if isinstance(check, Check) else check


def verdict_caption(
    checks: list[Any], figure: str = "", *, width: int = 175, label: str = "Verdict"
) -> list[str]:
    """The verdict line printed inside a figure, with the condition(s) that decided it, wrapped.

    A fail lists the failed conditions; not judged lists the conditions not judged; a pass says
    how many conditions passed and lists those that name ``figure`` (a file name), if any.
    """
    found = [_as_mapping(c) for c in checks]
    failed = [c for c in found if c.get("passed") is False]
    open_ = [c for c in found if c.get("passed") is None]
    if failed:
        text = f"{label}: fail. Failed: " + "; ".join(condition_line(c) for c in failed) + "."
        if open_:
            text += f" Not judged: {len(open_)}."
    elif open_:
        text = (
            f"{label}: not judged. "
            + "; ".join(condition_line(c, reason=False) for c in open_)
            + "."
        )
    else:
        named = [c for c in found if figure and figure in (c.get("figures") or ())]
        text = f"{label}: pass, {len(found)} of {len(found)} conditions."
        if named:
            text += " " + "; ".join(condition_line(c) for c in named) + "."
    return textwrap.wrap(text, width)
