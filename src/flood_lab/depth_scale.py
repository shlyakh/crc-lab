"""The one depth colour scale of the flood lab (requirement FP7).

Fixed class breaks in metres of inundation depth, with the city's two map classes among them,
and one colour per class. The page (``site/flood/``) reads them from ``site/flood/data/page.json``,
which ``flood_lab.page`` writes from this module; figures should import them from here.

Breaks:

* 0.05 m — a cell is wet at 0.05 m or more [P] (requirements §5; ``domain.WET_M``);
* 0.1016 m (4 in) and 0.3048 m (1 ft) — the NYC Stormwater Flood Maps' classes [S];
* 0.6096 m (2 ft) — added for the substation sites in F3 (``f3_sites.MAP_BREAKS``) [P].

Colours: four steps of matplotlib's sequential "Blues", as ``f3_sites.MAP_COLOURS`` [P]. Below the
first break a cell is dry and is not coloured. Percentile breaks (the hail project's
``risk_layer.class_breaks``) are not used.

Figures made before F11 keep copies of these values (``checks/f3_model.py``,
``checks/f3_sites.py``, ``checks/f5_validation.py``); ``tests/flood/test_f11_page.py`` holds them
equal to this module.
"""

from __future__ import annotations

#: class breaks, metres: wet, 4 in, 1 ft, 2 ft
BREAKS_M = (0.05, 0.1016, 0.3048, 0.6096)
#: one colour per class at or above each break
COLOURS = ("#c6dbef", "#6baed6", "#2171b5", "#08306b")
#: tag of each break: [P] our choice, [S] the city's map classes
TAGS = ("P", "S", "S", "P")
LABELS = (
    "0.05 to 0.1016 m (wet to 4 in)",
    "0.1016 to 0.3048 m (4 in to 1 ft)",
    "0.3048 to 0.6096 m (1 ft to 2 ft)",
    "0.6096 m or more (2 ft or more)",
)


def class_of(depth_m: float) -> int:
    """Class index: -1 below the first break (dry), else the last break at or below the depth."""
    k = -1
    for i, b in enumerate(BREAKS_M):
        if depth_m >= b:
            k = i
    return k


def as_json() -> dict:
    return {
        "breaks_m": list(BREAKS_M),
        "colours": list(COLOURS),
        "tags": list(TAGS),
        "labels": list(LABELS),
        "below_first": "dry (below 0.05 m): not coloured",
    }
