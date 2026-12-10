"""W4: place and screening value of every building in the citywide table (WR-5, D-16; amendment
A-6 of 10 Dec 2026).

Place:

* ``lat``, ``lon``: the city's building elevation table (``bsin-59hv``) that ``page_mine`` reads,
  by BIN (the first row of a BIN, as ``page_mine`` keeps it).
* ``borough``: the BBL's first digit (1 Manhattan, 2 Bronx, 3 Brooklyn, 4 Queens, 5 Staten Island).
* ``nta2020``: the 2020 Neighborhood Tabulation Area (DCP, ``9nt8-h7nd``) containing the point.

Value (``value_usd``): Hazus 7 replacement cost per square foot of the occupancy
(``assets.exposures.hazus_cost``, mid; Table 6-2, RES1 Table 6-3) [S] times the floor area,
brought from 2022 to 2026 prices (``exposures.to_2026``, CWCCIS) [S]/[P] as the Brooklyn study does.
A replacement value from unit costs, not a market value (D-16), and a screening value.

Floor area (``floor_area_sqft``): PLUTO ``bldgarea`` (gross floor area of every structure on the
lot) [S]. Where the lot holds one building of the city's elevation table (one BIN on the BBL), the
lot's area, which then includes any minor structure PLUTO counts on the lot (``numbldgs`` counts
every footprint, garages and sheds too). Where the lot holds several buildings of the city's table,
the lot's area is split by footprint area share [P] (agreed, D-20) using the cached NYC building
footprints (the Brooklyn box only) when the building's BIN has a footprint and the lot's footprints
are there; otherwise it stays empty with a reason (``value_why``). Missing occupancy, storeys for
RES1, or a zero floor area also leave it empty with a reason. A missing value leaves every dollar
column empty; the ratios stay.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from flood_lab.assets import buildings, exposures

BOROUGHS = {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}
NTA = Path("nyc-nta-2020") / "nta2020.geojson"
FOOTPRINTS = Path("nyc-building-footprints") / "footprints-box.geojson"
VALUE_SOURCE = (
    "Hazus 7 Inventory TM Table 6-2/6-3 replacement cost per ft2 (2022, mid) x PLUTO bldgarea "
    "(26v3), to 2026 USD (CWCCIS); screening value, replacement value from Hazus unit costs, "
    "not market value"
)
SPLIT_NOTE = "; lot floor area split by footprint area share [P] (agreed, D-20)"


def borough(bbl: pd.Series) -> pd.Series:
    return bbl.fillna("").astype(str).str[:1].map(BOROUGHS).fillna("")


def city_points(bes: pd.DataFrame) -> pd.DataFrame:
    """BIN -> latitude, longitude, bbl of the city table, as ``page_mine`` keys it."""
    t = bes.copy()
    t["bin"] = t["bin"].map(buildings.normal_bin)
    t = t[(t["bin"] != "") & ~t["bin"].map(buildings.is_million_bin)]
    t = t.dropna(subset=["latitude", "longitude"]).drop_duplicates("bin", keep="first")
    return t.set_index("bin")[["latitude", "longitude", "bbl"]]


def nta(lat: np.ndarray, lon: np.ndarray, path: Path) -> tuple[np.ndarray, np.ndarray]:
    """2020 NTA code and name containing each point; "" outside every NTA or without a point."""
    import geopandas as gpd

    zones = gpd.read_file(path)[["nta2020", "ntaname", "geometry"]].to_crs(4326)
    code = np.full(len(lat), "", dtype=object)
    name = np.full(len(lat), "", dtype=object)
    ok = np.isfinite(lat) & np.isfinite(lon)
    pts = gpd.GeoDataFrame(
        {"i": np.flatnonzero(ok)},
        geometry=gpd.points_from_xy(lon[ok], lat[ok]),
        crs=4326,
    )
    hit = gpd.sjoin(pts, zones, how="inner", predicate="within").drop_duplicates("i")
    code[hit["i"].to_numpy()] = hit["nta2020"].to_numpy()
    name[hit["i"].to_numpy()] = hit["ntaname"].to_numpy()
    return code, name


def footprint_shares(path: Path) -> pd.Series:
    """BIN -> its footprint's share of the footprint area of its lot (``mappluto_bbl``)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = [
        (
            buildings.normal_bin(f["properties"].get("bin") or ""),
            f["properties"].get("mappluto_bbl") or f["properties"].get("base_bbl") or "",
            float(f["properties"].get("shape_area") or 0.0),
        )
        for f in data["features"]
    ]
    t = pd.DataFrame(rows, columns=["bin", "bbl", "area"])
    t = t[(t["bin"] != "") & (t["bbl"] != "") & (t["area"] > 0)]
    t = t.groupby(["bbl", "bin"], as_index=False)["area"].sum()
    t["share"] = t["area"] / t.groupby("bbl")["area"].transform("sum")
    return t.drop_duplicates("bin", keep=False).set_index("bin")["share"]


def floor_area(
    bins: pd.Series,
    bbls: pd.Series,
    lots: pd.DataFrame,
    bins_per_lot: pd.Series,
    shares: pd.Series,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(floor area ft2, split flag, reason when empty) per building."""
    n = len(bins)
    area = np.full(n, np.nan)
    split = np.zeros(n, dtype=bool)
    why = np.full(n, "", dtype=object)
    lot_area = lots["bldgarea"].reindex(bbls.to_numpy()).to_numpy(float)
    lot_n = lots["numbldgs"].reindex(bbls.to_numpy()).to_numpy(float)  # only to tell "no lot"
    city_n = bins_per_lot.reindex(bbls.to_numpy()).fillna(0).to_numpy(float)
    share = shares.reindex(bins.to_numpy()).to_numpy(float)
    no_lot = np.isnan(lot_area) & np.isnan(lot_n)
    why[no_lot] = "lot not in PLUTO"
    zero = ~no_lot & ~(lot_area > 0)
    why[zero] = "PLUTO floor area missing or 0"
    several = ~no_lot & ~zero & (city_n > 1)
    single = ~no_lot & ~zero & ~several
    area[single] = lot_area[single]
    can = several & np.isfinite(share)
    area[can] = lot_area[can] * share[can]
    split[can] = True
    why[several & ~can] = "lot shared with other buildings; no footprint to split its floor area"
    return area, split, why


def values(
    occ: pd.Series, storeys: pd.Series, basement: pd.Series, area: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """(value in 2026 USD, reason when empty): Hazus mid cost per ft2 x floor area."""
    n = len(occ)
    out = np.full(n, np.nan)
    why = np.full(n, "", dtype=object)
    cache: dict[tuple, float | None] = {}
    for i, (o, s, b) in enumerate(zip(occ, storeys, basement, strict=True)):
        if not o:
            why[i] = "occupancy not known"
            continue
        st = None if pd.isna(s) else int(s)
        key = (o, st, b)
        if key not in cache:
            cache[key] = exposures.hazus_cost(o, st, b or "")["mid"]
        cost = cache[key]
        if cost is None:
            why[i] = "no Hazus cost for this occupancy" if o != "RES1" else "storeys not known"
            continue
        if not np.isfinite(area[i]):
            continue
        out[i] = exposures.to_2026(cost * area[i], exposures.HAZUS_QUARTER)
    return out, why
