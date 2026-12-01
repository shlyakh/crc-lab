"""The flood project's Analyse page data (design step 2): ``site/flood/data/analyse/``.

    python -m flood_lab.page_analyse

The page at ``site/flood/analyse/`` is the product view of the flood work: pick a building or a
substation, see its expected annual loss, its loss in a 1-in-100-year rain and the depth at its
wall, enter a value, and read the break-even cost of a measure. Two files:

- ``area.json``: the study area outline, the area totals (F6 ``metrics.json``), the four
  substations with their losses per curve family (F6 ``substations.csv``), the modelled measures
  of the sites that have them (F7, through ``page.json``), discount rates, measure lives, the
  labels of the occupancy classes, and a ``reference`` that the tests and the smoke test compare
  with the loss page's break-even.
- ``buildings.json``: one row per building in the loss sums (F6 ``buildings.csv``, positions from
  ``assets_oed.csv``, occupancy and storeys from ``exposures.csv``).

No number is typed here. The page scales a loss with the value the reader enters (loss is a damage
ratio times the value) and multiplies an avoided annual loss by an annuity factor
(``risk.benefit_cost.annuity_factor``); both are stated on the page. The page is a draft.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from lab_common.io import write_text_atomic

from . import paths
from .page import FAMILIES, _round
from .risk import benefit_cost as bc

DATA = paths.SITE / "data"
OUT = DATA / "analyse"
#: site, family and raise whose break-even the reference reproduces (the loss page's question)
REFERENCE = ("S-383102724", "bor", "FM1_h0.9")

#: Hazus occupancy classes in plain words (Hazus Inventory Technical Manual, occupancy classes)
OCCUPANCY = {
    "RES1": "Single-family home",
    "RES2": "Manufactured home",
    "RES3A": "Apartment building, 2 units",
    "RES3B": "Apartment building, 3–4 units",
    "RES3C": "Apartment building, 5–9 units",
    "RES3D": "Apartment building, 10–19 units",
    "RES3E": "Apartment building, 20–49 units",
    "RES3F": "Apartment building, 50+ units",
    "RES4": "Hotel",
    "RES5": "Dormitory",
    "RES6": "Nursing home",
    "COM1": "Shop",
    "COM2": "Warehouse",
    "COM3": "Personal and repair services",
    "COM4": "Offices",
    "COM5": "Bank",
    "COM6": "Hospital",
    "COM7": "Medical office",
    "COM8": "Entertainment and recreation",
    "COM9": "Theatre",
    "COM10": "Parking garage",
    "IND1": "Heavy industry",
    "IND2": "Light industry",
    "IND3": "Food, drugs and chemicals",
    "IND4": "Metals and minerals processing",
    "IND5": "High technology",
    "IND6": "Construction",
    "AGR1": "Agriculture",
    "REL1": "Place of worship",
    "GOV1": "Government offices",
    "GOV2": "Emergency services",
    "EDU1": "School",
    "EDU2": "College or university",
}
BUILDING_COLUMNS = (
    "id", "lat", "lon", "occ", "storeys", "basement", "ffh_m", "value", "value_tag",
    "eal", "d10", "d100", "d500", "l10", "l100", "l500",
)  # fmt: skip


#: columns the page draws as numbers: a blank in one would be written as null (buildings) or NaN
#: (substations) and drawn as 0, so the generator stops instead
REQUIRED = (
    "value_mid_usd_2026",
    "depth_10y_point", "depth_100y_point", "depth_500y_point",
    "loss_10y_point", "loss_100y_point", "loss_500y_point",
)  # fmt: skip


def require_values(table: pd.DataFrame, name: str) -> None:
    """Fail on the first row with a blank depth, loss or value, naming the row and the column."""
    for column in REQUIRED:
        blank = table.index[table[column].isna()]
        if len(blank):
            raise ValueError(
                f"{name}: row {table.at[blank[0], 'LocNumber']} has no {column} "
                f"({len(blank)} row(s) blank in that column)"
            )


def _num(x: Any, digits: int) -> float | None:
    return None if pd.isna(x) else round(float(x), digits)


def buildings(data: Path) -> dict[str, Any]:
    b = pd.read_csv(data / "f6" / "buildings.csv")
    b = b[b.eal_event_table.notna()]
    require_values(b, "site/flood/data/f6/buildings.csv")
    oed = pd.read_csv(data / "assets_oed.csv", usecols=["LocNumber", "Latitude", "Longitude"])
    exp = pd.read_csv(
        data / "exposures.csv", usecols=["LocNumber", "occupancy", "storeys", "value_tag"]
    )
    b = b.merge(oed, on="LocNumber", how="left").merge(exp, on="LocNumber", how="left")
    missing = b[b.Latitude.isna() | b.occupancy.isna()]
    if len(missing):
        raise ValueError(f"{len(missing)} buildings in the loss sums have no position or occupancy")
    rows = [
        [
            r.LocNumber,
            _num(r.Latitude, 6),
            _num(r.Longitude, 6),
            r.occupancy,
            None if pd.isna(r.storeys) else int(r.storeys),
            r.basement if isinstance(r.basement, str) else None,
            _num(r.ffh_m, 2),
            _num(r.value_mid_usd_2026, 0),
            r.value_tag,
            _num(r.eal_event_table, 2),
            _num(r.depth_10y_point, 3),
            _num(r.depth_100y_point, 3),
            _num(r.depth_500y_point, 3),
            _num(r.loss_10y_point, 0),
            _num(r.loss_100y_point, 0),
            _num(r.loss_500y_point, 0),
        ]  # fmt: skip
        for r in b.itertuples()
    ]
    return {
        "generated_by": "python -m flood_lab.page_analyse",
        "columns": list(BUILDING_COLUMNS),
        "rows": rows,
    }


def substations(data: Path, page: dict[str, Any]) -> list[dict[str, Any]]:
    s = pd.read_csv(data / "f6" / "substations.csv")
    require_values(s, "site/flood/data/f6/substations.csv")
    oed = pd.read_csv(
        data / "assets_oed.csv",
        usecols=["LocNumber", "Latitude", "Longitude", "lab_voltage_kv", "lab_substation_kind"],
        dtype={"lab_substation_kind": str},
    )
    s = s.merge(oed, on="LocNumber", how="left")
    lives = {kind: v.main for kind, v in bc.LIVES.items()}
    out = []
    for loc, g in s.groupby("LocNumber", sort=False):
        first = g.iloc[0]
        site = page["sites"].get(loc)
        fams = {}
        for r in g.itertuples():
            fam: dict[str, Any] = {
                "eal": float(r.eal_event_table),
                "loss_rp": {t: float(getattr(r, f"loss_{t}y_point")) for t in ("10", "100", "500")},
            }
            if site:
                modelled = site["families"][r.family]["measures"]
                fam["measures"] = {
                    m["id"]: {
                        "avoided_eal_per_value": modelled[m["id"]]["avoided_eal_per_value"],
                        "life_y": lives[m["id"].split("_")[0]],
                    }
                    for m in page["measures"]
                }
            fams[r.family] = fam
        out.append(
            {
                "id": loc,
                "name": str(first["name"]).removesuffix(" Substation"),
                "lat": float(first.Latitude),
                "lon": float(first.Longitude),
                "kv": float(first.lab_voltage_kv),
                "kind": str(first.lab_substation_kind),
                "value_mid": float(first.value_mid_usd_2026),
                "values": site["values"] if site else None,
                "value_note": site["value_note"] if site else None,
                "depth_rp": {t: float(first[f"depth_{t}y_point"]) for t in ("10", "100", "500")},
                "families": fams,
            }
        )
    return out


def area(root: Path = paths.ROOT) -> dict[str, Any]:
    data = root / DATA.relative_to(paths.ROOT)
    page = json.loads((data / "page.json").read_text(encoding="utf-8"))
    metrics = json.loads((data / "f6" / "metrics.json").read_text(encoding="utf-8"))
    outline = json.loads((data / "study_area.geojson").read_text(encoding="utf-8"))
    main = metrics["results"]["main"]
    b = pd.read_csv(data / "f6" / "buildings.csv", usecols=["eal_event_table"])
    subs = substations(data, page)
    ref_site = next((s for s in subs if s["id"] == REFERENCE[0]), None)
    if ref_site is None:
        raise ValueError(
            f"reference site {REFERENCE[0]} is not in site/flood/data/f6/substations.csv"
        )
    ref = ref_site["families"][REFERENCE[1]]["measures"][REFERENCE[2]]
    lab_ref = page["sites"][REFERENCE[0]]["families"][REFERENCE[1]]["measures"][REFERENCE[2]]
    if not outline.get("features"):
        raise ValueError("site/flood/data/study_area.geojson has no feature")
    feature = outline["features"][0]
    shape = feature["geometry"]
    return _round(
        {
            "generated_by": "python -m flood_lab.page_analyse",
            "draft": True,
            "software": page["software"],
            "currency": page["currency"],
            "sources": {
                "losses": "site/flood/data/f6/buildings.csv, substations.csv, metrics.json (F6)",
                "measures": "site/flood/data/page.json (F7, the two sites that have measures)",
                "positions": "site/flood/data/assets_oed.csv, exposures.csv",
                "annuity": "flood_lab.risk.benefit_cost.annuity_factor",
            },
            "outline": [
                [[round(x, 6), round(y, 6)] for x, y in ring] for ring in shape["coordinates"]
            ],
            "area_km2": feature["properties"]["area_km2_utm18n"],
            "families": [f for f in page["families"] if f["id"] in FAMILIES],
            "family_default": REFERENCE[1],
            "return_periods": metrics["return_periods"],
            "totals": {
                "buildings_in_sums": main["buildings_in_sums"],
                "buildings_eal": main["buildings_eal"],
                "buildings_value": main["buildings_value_in_sums"],
                "buildings_with_loss_over_1_usd": int((b.eal_event_table > 1).sum()),
                "eal": {f: main["families"][f]["eal"] for f in FAMILIES},
                "loss_100": {f: main["families"][f]["levels"]["100"]["var_crc"] for f in FAMILIES},
            },
            "measures": page["measures"],
            "rates": page["rates"],
            "rate_labels": page["rate_labels"],
            "lives": {
                k: {"main": v.main, "low": v.low, "high": v.high} for k, v in bc.LIVES.items()
            },
            "occupancy": OCCUPANCY,
            "substations": subs,
            "reference": {
                "site": REFERENCE[0],
                "family": REFERENCE[1],
                "measure": REFERENCE[2],
                "rate": 0.07,
                "life_y": ref["life_y"],
                "break_even_mid": lab_ref["break_even"]["0.07|main"],
                "annuity": bc.annuity_factor(0.07, ref["life_y"]),
            },
        }
    )


def render(root: Path = paths.ROOT) -> dict[str, str]:
    """The two files as text, by name."""
    data = root / DATA.relative_to(paths.ROOT)
    return {
        "area.json": json.dumps(area(root), indent=1, sort_keys=True, ensure_ascii=False) + "\n",
        "buildings.json": json.dumps(buildings(data), separators=(",", ":"), ensure_ascii=False)
        + "\n",
    }


def main() -> int:
    for name, text in render().items():
        write_text_atomic(OUT / name, text)
        print(f"Flood Analyse page: wrote {(OUT / name).relative_to(paths.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
