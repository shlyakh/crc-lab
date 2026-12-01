"""C10: what the data in the repository says about the buildings that carry the coastal loss.

No imagery and no network: the exposure table (NSI or PLUTO route, occupancy, storeys, value and
how each was derived), MapPLUTO's lot (building class, land use, address, year built, buildings on
the lot), NYC's footprint (area, roof height, year) and C9's masks (cells holding water from the
start, the wall band's ground). ``flags`` names anything that suggests a footprint should not be
read as an ordinary building on land; nothing is excluded here.
"""

from __future__ import annotations

from typing import Any

#: MapPLUTO land use codes (PLUTO data dictionary)
LANDUSE = {
    "01": "one and two family",
    "02": "multi-family walk-up",
    "03": "multi-family elevator",
    "04": "mixed residential and commercial",
    "05": "commercial and office",
    "06": "industrial and manufacturing",
    "07": "transportation and utility",
    "08": "public facilities and institutions",
    "09": "open space and outdoor recreation",
    "10": "parking facilities",
    "11": "vacant land",
}
#: MapPLUTO building classes that name a structure at or over the water
WATER_CLASSES = {"T2": "pier, dock or bulkhead (PLUTO class T2)", "T1": "airport (PLUTO T1)"}
#: a footprint this share or more of whose pixels lie on cells holding water from the start
FOOTPRINT_WATER_SHARE = 0.05
#: a wall band this share or more of whose pixels lie on such cells
BAND_WATER_SHARE = 0.25
#: a footprint this close to such cells "touches" the water, m
TOUCH_M = 2.0


def _landuse(code: Any) -> str:
    if code is None or str(code) in ("", "nan", "None"):
        return "land use not given"
    c = str(code).split(".")[0].zfill(2)
    return LANDUSE.get(c, f"land use {c}")


def reading(row: dict[str, Any]) -> str:
    """One line from the data: occupancy and its source, the lot's class, land use, address and
    year, storeys and their source, and how the value was derived."""
    year = row.get("pluto_yearbuilt")
    year_s = f"built {int(year)}" if year not in (None, "", 0) and year == year else "year n/a"
    return (
        f"{row.get('occupancy', '?')} ({row.get('occupancy_source', '?')}); lot "
        f"{row.get('pluto_bldgclass') or '?'} ({_landuse(row.get('pluto_landuse'))}), "
        f"{row.get('pluto_address') or 'no address'}, {year_s}; "
        f"{row.get('storeys', '?'):g} storeys ({row.get('storeys_source', '?')}); value: "
        f"{row.get('value_source', '?')}"
    )


def flags(row: dict[str, Any], *, two_year_level_m: float) -> list[str]:
    """What suggests the footprint is not an ordinary building on land; [] when nothing does."""
    out = []
    cls = str(row.get("pluto_bldgclass") or "")
    if cls in WATER_CLASSES:
        out.append(f"lot is a {WATER_CLASSES[cls]}")
    elif str(row.get("pluto_landuse") or "").split(".")[0].zfill(2) == "07":
        out.append("lot's land use is transportation and utility")
    n = row.get("lot_footprints")
    if n is not None and n == n and int(n) > 1:
        out.append(
            f"lot holds {int(n)} footprints: lot attributes describe a campus, not this building"
        )
    src = str(row.get("storeys_source") or "")
    if "roof height" in src:
        out.append(f"storeys derived from roof height ({src})")
    if row.get("value_substitute") and "cost" in str(row.get("value_source", "")).lower():
        out.append("value derived from Hazus cost per area x footprint x storeys, not observed")
    fw = float(row.get("footprint_share_on_water_cells") or 0.0)
    if fw >= FOOTPRINT_WATER_SHARE:
        out.append(f"{fw:.0%} of the footprint lies over water cells (water from the start)")
    bw = float(row.get("band_share_on_water_cells") or 0.0)
    if bw >= BAND_WATER_SHARE:
        out.append(f"{bw:.0%} of the wall band lies on water cells (not read)")
    dist = row.get("distance_to_water_m")
    if dist is not None and dist == dist and float(dist) <= TOUCH_M:
        out.append("footprint touches the water cells (bulkhead or pier edge)")
    g = row.get("band_ground_median_m")
    if g is not None and g == g and float(g) <= two_year_level_m + 0.25:
        out.append(
            f"band median ground {float(g):.2f} m, within 0.25 m of the 2-year level "
            f"({two_year_level_m:.2f} m)"
        )
    return out
