"""FA1: one substation as three components (control house, switchgear, transformers), and the
two rules that give each component its own depth-damage curve (CH-11, requirements FA1-FA5).

A component has a height above ground, a share of the site's value and a curve. No source read
for this lab gives per-component substation curves (FA5), so the curves are placeholders
**[P]**, made from the site's single curve of FR2 by a stated rule, never fitted to the
single-curve result. The value shares are derived from MISO unit costs, an assumption **[P]**.

* **Heights.** Switchgear 3 ft (0.9144 m) above grade: footnote 2 of Hazus-MH 2.1 Flood Technical
  Manual Table 7.9, p. 7-20 ("Assumes electrical switch gear is located 3-feet above grade.")
  **[S]** (facts file ``hazus-flood-functions``, fact ``hazus21_table_7_9_substations``, read at
  the original on 2026-11-28 after a second reader found it); Nirandjan et al. 2024 section 3.1.1
  report it as 0.91 m, a rounding. Control house at 0 m: the same table's comment, "Control room
  damaged starting at 0 feet" **[S]**, read as a floor at grade **[P]**. Transformers at 0 m
  **[P]**: no source gives their height; Hazus 7 lists the equipment height of every substation
  class as 0 ft (Inventory TM Table 9-13), which is a site figure, not a transformer's.
* **Value shares (accepted by Yuri, 2026-11-28).** From MISO's MTEP24 unit costs and an assumed
  equipment list (``component_shares``): an **assumption, MISO Midcontinent unit costs, not a New
  York provider** **[P]**. Equal thirds **[P]** stay as a sensitivity (``SHARE_SETS``). The
  results of a one-component measure scale with its share and are also shown over 0 to 1.
* **Rule FA-R1, "shared" (main rule, accepted by Yuri on 2026-11-28).** Every component
  carries the site's single curve of its family, on depth above ground, unchanged. The single
  curve already describes a substation with its equipment where FEMA put it (switchgear at
  3 ft), so the heights are not applied a second time. Value-weighted, the components give back
  the single curve exactly (shares sum to 1).
* **Rule FA-R2, "Hazus equation 9-1" (sensitivity).** Every component carries the single curve
  read at depth minus the component's height, as Hazus reads a utility component's damage
  ("depth minus equipment height", Flood TM Eq. 9-1, p. 9-3 to 9-4, for the utility components
  Hazus analyses; Hazus does not analyse substations) **[S]** for the rule, applied here by
  analogy **[P]**. It counts the switchgear's height on top of a curve that already contains it,
  so it does not recombine; the difference is reported, with that cause (FA3).

A measure on one component (FA4) is FM1 on that component's curve only:
``measures.raise_equipment(curve, delta)``; raising the whole site raises all three.

numpy only; no crc import (the CRC route is in ``fa_run``).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from flood_lab.risk import component_shares as cs
from flood_lab.risk import measures


@dataclass(frozen=True)
class Component:
    name: str
    label: str
    height_m: float
    height_tag: str
    height_source: str
    share: float
    share_tag: str


#: Hazus-MH 2.1 Flood TM Table 7.9 footnote 2: 3 ft above grade [S]
SWITCHGEAR_HEIGHT_FT = 3.0
SWITCHGEAR_HEIGHT_M = SWITCHGEAR_HEIGHT_FT * 0.3048
EQUAL_SHARE = 1.0 / 3.0
_MISO = cs.shares(cs.MAIN)
#: value shares by set: "miso" (main, accepted 2026-11-28) and "equal" (sensitivity) [P]
SHARE_SETS: dict[str, dict[str, float]] = {
    "miso": dict(_MISO),
    "equal": {"control_house": EQUAL_SHARE, "switchgear": EQUAL_SHARE, "transformers": EQUAL_SHARE},
}
MAIN_SHARES = "miso"
SHARE_SET_NAMES = {
    "miso": "MISO MTEP24 unit costs (" + cs.ASSUMPTION_LABEL + ")",
    "equal": "equal thirds (sensitivity)",
}
SHARE_SOURCES = {
    "miso": "MISO MTEP24 unit costs x assumed 138 kV equipment list (component_shares.MAIN); "
    + cs.ASSUMPTION_LABEL,
    "equal": "equal shares, the rule with nothing read on the split (sensitivity)",
}
SHARE_SOURCE = SHARE_SOURCES[MAIN_SHARES]

_HEIGHTS = (
    (
        "control_house",
        "control house",
        0.0,
        "P",
        "Hazus-MH 2.1 Flood TM Table 7.9 comment: 'Control room damaged starting at 0 feet' [S]; "
        "read as a floor at grade [P]",
    ),
    (
        "switchgear",
        "switchgear",
        SWITCHGEAR_HEIGHT_M,
        "S",
        "Hazus-MH 2.1 Flood TM Table 7.9 footnote 2 (p. 7-20): 'Assumes electrical switch gear is "
        "located 3-feet above grade.' (read at the original; Nirandjan et al. 2024 s. 3.1.1 "
        "print 0.91 m)",
    ),
    (
        "transformers",
        "transformers",
        0.0,
        "P",
        "no source; Hazus 7 Inventory TM Table 9-13 gives 0 ft equipment height for the whole "
        "substation classes",
    ),
)


def components_for(share_set: str = MAIN_SHARES) -> tuple[Component, ...]:
    """The three components with the value shares of ``share_set`` (all shares [P])."""
    sh = SHARE_SETS[share_set]
    return tuple(Component(n, lab, h, ht, hs, sh[n], "P") for n, lab, h, ht, hs in _HEIGHTS)


COMPONENTS: tuple[Component, ...] = components_for(MAIN_SHARES)
NAMES = tuple(c.name for c in COMPONENTS)
RULES = ("shared", "eq9_1")
RULE_NAMES = {
    "shared": "FA-R1 shared curve (main)",
    "eq9_1": "FA-R2 Hazus Eq. 9-1, depth minus height",
}
#: FA4: raise heights, metres, the F7 FM1 heights [P]
RAISE_M = measures.FM1_HEIGHTS_M
#: FA3: recombination tolerance, relative to the single-curve loss per synthetic year (absolute
#: below 1 USD): rounding of three products against one [P]
RECOMBINE_RTOL = 1e-12

Points = list[tuple[float, float]]


def by_name(name: str) -> Component:
    for c in COMPONENTS:
        if c.name == name:
            return c
    raise KeyError(name)


def check_shares(components: Sequence[Component] = COMPONENTS) -> None:
    total = sum(c.share for c in components)
    if abs(total - 1.0) > 1e-12 or any(c.share < 0 for c in components):
        raise ValueError(f"component shares must be non-negative and sum to 1, got {total}")


def component_curves(
    single: Sequence[Sequence[float]],
    rule: str,
    components: Sequence[Component] = COMPONENTS,
) -> dict[str, Points]:
    """Each component's curve from the site's single curve (depth above ground) by ``rule``."""
    base = [(float(x), float(y)) for x, y in single]
    if rule == "shared":
        return {c.name: list(base) for c in components}
    if rule == "eq9_1":
        return {c.name: measures.raise_equipment(base, c.height_m) for c in components}
    raise ValueError(f"unknown rule {rule!r}; expected one of {RULES}")


def with_raise(curves: dict[str, Points], target: str, delta: float) -> dict[str, Points]:
    """FA4: FM1 by ``delta`` on one component (``target`` its name) or on all (``"site"``)."""
    if target != "site" and target not in curves:
        raise KeyError(target)
    return {
        k: (measures.raise_equipment(v, delta) if target in ("site", k) else list(v))
        for k, v in curves.items()
    }


def collapsed(curves: dict[str, Points], components: Sequence[Component] = COMPONENTS) -> Points:
    """The value-weighted sum of the component curves as one table on the union of their knots.

    Exact for curves that are linear between knots and share one domain: the sum of
    piecewise-linear functions is linear between consecutive knots of the union. This is how a
    composite asset that sees one intensity can be sent to CRC today as one ``Impact.tabulated``
    (the proposal note, FA5); the component losses are then no longer separate.
    """
    import numpy as np

    check_shares(components)
    arrays = {k: np.array(v, float) for k, v in curves.items()}
    ends = {(float(a[0, 0]), float(a[-1, 0])) for a in arrays.values()}
    if len(ends) != 1:
        raise ValueError(f"component curves cover different domains: {sorted(ends)}")
    knots = np.unique(np.concatenate([a[:, 0] for a in arrays.values()]))
    total = np.zeros_like(knots)
    for c in components:
        a = arrays[c.name]
        total += c.share * np.interp(knots, a[:, 0], a[:, 1])
    return [(float(x), float(y)) for x, y in zip(knots, total, strict=True)]
