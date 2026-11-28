"""FA1: one substation as three components (control house, switchgear, transformers), and the
two rules that give each component its own depth-damage curve (CH-11, requirements FA1-FA5).

A component has a height above ground, a share of the site's value and a curve. No source read
for this lab gives per-component substation curves or value shares (FA5), so the shares and the
curves are placeholders **[P]**; the curves are made from the site's single curve of FR2 by a
stated rule, never fitted to the single-curve result.

* **Heights.** Switchgear at 0.91 m above ground: the assumption FEMA (2013, Hazus flood model
  technical manual) built its substation curve on, as Nirandjan et al. 2024 section 3.1.1 report
  it ("electrical switch gear is located at a height of 0.91 m a.g.l.") **[S]** (facts file
  ``substation-curves-nirandjan``, fact ``section_3_1_1``; the Hazus manual itself was not read).
  Control house at 0 m: the same passage, "damage to the control room starts at the onset of the
  flood" **[S]**, read as a floor at grade **[P]**. Transformers at 0 m **[P]**: no source gives
  their height; Hazus 7 lists the equipment height of every substation class as 0 ft (Inventory
  TM Table 9-13, facts file ``hazus-flood-functions``), which is a site figure, not a transformer's.
* **Value shares.** One third each **[P]**: with nothing read on the split, equal shares are the
  rule. The results of a one-component measure scale with its share and are also shown over the
  whole range 0 to 1.
* **Rule FA-R1, "shared" (main case).** Every component carries the site's single curve of its
  family, on depth above ground, unchanged. The single curve already describes a substation with
  its equipment where FEMA put it (switchgear at 0.91 m), so the heights are not applied a second
  time. Value-weighted, the components give back the single curve exactly (shares sum to 1).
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


#: FEMA 2013 via Nirandjan et al. 2024 section 3.1.1 [S] (facts substation-curves-nirandjan)
SWITCHGEAR_HEIGHT_M = 0.91
EQUAL_SHARE = 1.0 / 3.0
SHARE_SOURCE = "no source read gives a split; equal shares [P]"

COMPONENTS: tuple[Component, ...] = (
    Component(
        "control_house",
        "control house",
        0.0,
        "P",
        "FEMA 2013 via Nirandjan et al. 2024 s. 3.1.1: control-room damage starts at flood onset "
        "[S]; read as a floor at grade [P]",
        EQUAL_SHARE,
        "P",
    ),
    Component(
        "switchgear",
        "switchgear",
        SWITCHGEAR_HEIGHT_M,
        "S",
        "FEMA 2013 via Nirandjan et al. 2024 s. 3.1.1: 'electrical switch gear is located at a "
        "height of 0.91 m a.g.l.' (Hazus manual not read; no second reader)",
        EQUAL_SHARE,
        "P",
    ),
    Component(
        "transformers",
        "transformers",
        0.0,
        "P",
        "no source; Hazus 7 Inventory TM Table 9-13 gives 0 ft equipment height for the whole "
        "substation classes",
        EQUAL_SHARE,
        "P",
    ),
)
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
