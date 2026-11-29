"""FA1: value shares of the three substation components from MISO's MTEP24 unit costs.

**Assumption: MISO Midcontinent unit costs, not a New York provider.** MISO is a system
operator in the Midcontinent; its guide prices outdoor transmission substations on greenfield
assumptions. Con Edison's area substations differ (indoor gear, 27 kV and 13 kV low sides,
urban sites). The shares below are therefore an assumption **[P]** built from sourced unit costs
**[S]** and an assumed equipment list **[P]**; equal thirds stay as a sensitivity.

Every unit cost and quantity is copied from the MISO Transmission Cost Estimation Guide for
MTEP24 (facts file ``substation-cost-sources``, facts ``miso_mtep24_*``, each with the table and
page); ``tests/flood/test_fa_components.py`` checks that every row quoted here appears verbatim
in the fact's passage.

Rule (stated, not fitted):

* **Equipment list [P]** for a 138 kV area substation like Hudson Avenue: MISO's own new
  substation template at 138 kV (Table 3.2-5, 6 positions; Table 3.2-4 for 4), read as 2 line
  and 4 transformer positions, breaker-and-a-half bus; 4 power transformers of 93 MVA each, the
  design of Con Edison's Idlewild area substation (fact ``cost_coned_idlewild_2023``: "four 93
  MVA, 138 kV/27 kV transformers"), applied to Hudson Avenue by analogy.
* **Mapping.** Control house: control enclosure (with its battery, communication, station
  service and foundation), relay panels, control cable, conduit and cable trench. Switchgear:
  circuit breakers, disconnect switches, bus supports and fittings, voltage transformers (each
  with its own foundation, as the guide prices it). Transformers: power transformers at the
  guide's $/MVA (foundation and installation included).
* **Allocated pro rata** to the three direct costs: site work, access road, deadend structures,
  land, project management, A&G, engineering, contingency and AFUDC. A pro-rata allocation
  leaves the shares equal to the ratios of the direct costs, so these items do not move them.
* **Price year.** All unit costs come from one guide with one dollar basis and one stated
  escalation rate (5%), so the dollar year cancels in the ratios exactly; the shares are then
  applied to the site's 2026 value. Whether relative prices of transformers and other equipment
  moved differently after 2024 is not in the guide (the MTEP26 guide escalates "most cost
  categories" at 4%; its workbook was not opened).
* **Not in the guide** (said, not filled in): a 138/27 kV transformer (the lowest low-side
  class is 69 kV; the 138 to 69 kV figure, $5,050/MVA, stands in **[P]**); the 27 kV feeder
  switchgear of an area substation (lowest class 69 kV). The main case leaves the feeder
  switchgear out; ``low_side_feeders`` adds feeder positions priced at the 69 kV column as a
  stand-in **[P]**, as a sensitivity only.

numpy-free; no crc import.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

FACTS_FILE = "substation-cost-sources"
ASSUMPTION_LABEL = "assumption: MISO Midcontinent unit costs, not a New York provider"
ARRANGEMENTS = ("ring", "baah", "db")
ARRANGEMENT_NAMES = {"ring": "ring bus", "baah": "breaker-and-a-half", "db": "double-breaker"}

# --- unit costs, MTEP24 (USD, the guide's dollar basis) ------------------------------------
# Each row: (fact, label as quoted, the four cells 69 / 115 / 138 / 161 kV as printed).
Row = tuple[str, str, tuple[str, str, str, str]]
YARD = "miso_mtep24_yard_unit_costs"
TRAFO = "miso_mtep24_power_transformer"
CONTROL = "miso_mtep24_control_unit_costs"
QTY = "miso_mtep24_substation_quantities"
COMMON = "miso_mtep24_common_costs"

UNIT_ROWS: dict[str, tuple[Row, ...]] = {
    # Table 2.3-2, PDF p. 24
    "circuit_breaker": (
        (YARD, "Material cost", ("$47,491", "$59,364", "$62,332", "$65,300")),
        (YARD, "Installation cost", ("$8,905", "$9,498", "$10,092", "$10,685")),
        (YARD, "Jumpers, conduit, wiring, grounding", ("$9,498", "$10,685", "$11,873", "$14,247")),
        (YARD, "Foundation cost", ("$5,600", "$7,001", "$8,245", "$10,423")),
    ),
    # Table 2.3-3, PDF p. 24
    "disconnect_switch": (
        (YARD, "Material cost", ("$11,873", "$14,841", "$17,809", "$20,778")),
        (YARD, "Installation cost", ("$7,124", "$8,311", "$9,498", "$10,685")),
        (YARD, "Jumpers, and grounding", ("$4,749", "$5,343", "$5,936", "$7,124")),
        (YARD, "Steel stand material cost", ("$3,892", "$4,541", "$5,189", "$6,487")),
        (YARD, "Steel stand installation cost", ("$4,476", "$5,222", "$5,968", "$7,460")),
        (YARD, "Foundation cost", ("$5,289", "$6,534", "$8,090", "$10,112")),
    ),
    # Table 2.3-4, PDF p. 25
    "bus_support": (
        (YARD, "Material cost", ("$6,827", "$8,548", "$9,855", "$10,359")),
        (YARD, "Installation cost", ("$8,193", "$10,258", "$11,825", "$12,431")),
        (YARD, "Steel stand material cost", ("$2,595", "$3,243", "$3,892", "$4,541")),
        (YARD, "Steel stand installation cost", ("$2,984", "$3,730", "$4,476", "$5,222")),
        (YARD, "Foundation cost", ("$4,822", "$6,067", "$7,466", "$9,334")),
    ),
    # Table 2.3-5, PDF p. 25
    "voltage_transformer": (
        (YARD, "Material cost", ("$23,745", "$26,714", "$29,682", "$32,651")),
        (YARD, "Installation cost", ("$2,375", "$2,671", "$2,969", "$3,265")),
        (YARD, "Jumpers, conduit, wiring, grounding", ("$7,124", "$8,014", "$8,905", "$10,685")),
        (YARD, "Steel stand material cost", ("$3,243", "$3,503", "$3,697", "$3,892")),
        (YARD, "Steel stand installation cost", ("$3,730", "$4,029", "$4,252", "$4,476")),
        (YARD, "Foundation cost", ("$2,800", "$3,578", "$4,200", "$5,289")),
    ),
    # Table 2.3-9, PDF p. 28
    "control_enclosure": (
        (CONTROL, "Material and installation cost", ("$356,182",) * 4),
        (CONTROL, "Battery and battery charger", ("$118,727",) * 4),
        (CONTROL, "Communication equipment", ("$118,727",) * 4),
        (CONTROL, "Station service power", ("$130,600",) * 4),
        (CONTROL, "Foundation cost", ("$28,001",) * 4),
    ),
    # Table 2.3-10, PDF p. 28
    "relay_panel": (
        (CONTROL, "Material cost", ("$22,262", "$27,752", "$34,727", "$39,180")),
        (CONTROL, "Installation cost", ("$44,523", "$55,505", "$69,456", "$78,360")),
    ),
    # Table 2.3-11, PDF p. 29, per 1,000 ft
    "control_cable_1000ft": (
        (CONTROL, "Material cost per 1,000 feet", ("$3,562",) * 4),
        (CONTROL, "Installation cost per 1,000 feet", ("$5,936",) * 4),
    ),
    # Table 2.3-12, PDF p. 29, per 1,000 ft
    "conduit_1000ft": (
        (CONTROL, "Material cost per 1,000 feet", ("$3,562",) * 4),
        (CONTROL, "Installation cost per 1,000 feet", ("$47,491",) * 4),
    ),
    # Table 2.3-13, PDF p. 29, per foot
    "cable_trench_ft": (
        (CONTROL, "Material cost per foot", ("$59",) * 4),
        (CONTROL, "Installation cost per foot", ("$237",) * 4),
    ),
    # Table 2.2-1 angled deadend, PDF p. 11 (the guide prices a substation deadend so)
    "deadend": (
        (COMMON, "Material", ("$52,930", "$59,676", "$63,568", "$70,314")),
        (COMMON, "Installation", ("$79,395", "$89,515", "$95,352", "$105,471")),
        (COMMON, "Hardware", ("$9,430", "$11,002", "$11,788", "$13,359")),
        (COMMON, "Foundation", ("$23,334", "$25,668", "$31,112", "$33,446")),
    ),
}
#: Table 2.3-7, PDF p. 26: row "138 kV", columns 69 / 115 / 138 / 161 kV ($/MVA)
TRANSFORMER_ROW: Row = (TRAFO, "138 kV", ("$5,050", "$5,050", "$6,880", "$5,606"))
#: the 138 kV to 69 kV entry stands in for 138/27 kV, which the guide does not price [P]
TRANSFORMER_COLUMN = 0
#: Table 2.3-1 (level ground, per acre) and the access road (per mile), PDF p. 23 [S]
SITE_WORK_PER_ACRE = 403_539.0
ACCESS_ROAD_PER_MILE = 593_636.0
#: PDF p. 7: project management 5.5%, A&G 1.5%, engineering etc. 3% of project cost [S]
OVERHEAD = 0.055 + 0.015 + 0.03
#: Tables 4.2-1/4.2-2 footnote; AFUDC on project cost plus contingency, PDF p. 6 [S]
CONTINGENCY = 0.30
AFUDC = 0.075
COLUMN = {"69": 0, "115": 1, "138": 2, "161": 3}


def money(cell: str) -> float:
    return float(cell.replace("$", "").replace(",", ""))


def unit_cost(item: str, kv: str = "138") -> float:
    """Sum of an item's rows in one voltage column (material, installation, foundation...)."""
    return sum(money(cells[COLUMN[kv]]) for _, _, cells in UNIT_ROWS[item])


def transformer_per_mva() -> float:
    return money(TRANSFORMER_ROW[2][TRANSFORMER_COLUMN])


# --- quantities, Tables 3.2-4 and 3.2-5 at 138 kV (ring / breaker-and-a-half / double-breaker)
QTY_ROWS: dict[int, dict[str, tuple[str, str]]] = {
    4: {
        "land_acre": ("Land required (acre)", "2.0/2.5/3.0"),
        "access_road_mile": ("Access road (mile)", "1/1/1"),
        "circuit_breaker": ("Circuit breakers (each)", "4/6/8"),
        "disconnect_switch": ("Disconnect switches (each)", "8/12/16"),
        "voltage_transformer": ("Voltage transformers (set of 3)", "4/6/6"),
        "bus_support": ("Bus support, bus, and fittings (3-phase)", "12/14/16"),
        "deadend": ("Deadend structure", "4/4/4"),
        "control_enclosure": ("Control enclosure", "1/1/1"),
        "relay_panel": ("Relay panel(s)", "6/8/10"),
    },
    6: {
        "land_acre": ("Land required (acre)", "2.5/3.1/3.8"),
        "access_road_mile": ("Access road (mile)", "1/1/1"),
        "circuit_breaker": ("Circuit breakers", "6/9/12"),
        "disconnect_switch": ("Disconnect switches (each)", "12/18/24"),
        "voltage_transformer": ("Voltage transformers (set of 3)", "6/8/8"),
        "bus_support": ("Bus support, bus, and fittings (3-phase)", "14/16/20"),
        "deadend": ("Deadend structure", "6/6/6"),
        "control_enclosure": ("Control enclosure", "1/1/1"),
        "relay_panel": ("Relay panel(s)", "8/11/14"),
    },
}
#: cable trench (foot) / conduit (10 feet) / control cable (100 feet) at 138 kV, one value for
#: all three arrangements
WIRING: dict[int, tuple[float, float, float]] = {4: (200, 300, 400), 6: (300, 450, 600)}
#: Table 4.2-2 at 138 kV, $M, with contingency and AFUDC (fact cost_miso_mtep24_substation)
TABLE_4_2_2_138: dict[int, dict[str, float]] = {
    4: {"ring": 9.1, "baah": 11.0, "db": 12.7},
    6: {"ring": 11.6, "baah": 14.2, "db": 16.8},
}

COMPONENT_OF = {
    "circuit_breaker": "switchgear",
    "disconnect_switch": "switchgear",
    "bus_support": "switchgear",
    "voltage_transformer": "switchgear",
    "control_enclosure": "control_house",
    "relay_panel": "control_house",
    "control_cable_1000ft": "control_house",
    "conduit_1000ft": "control_house",
    "cable_trench_ft": "control_house",
    "power_transformer_mva": "transformers",
}
COMMON_ITEMS = (
    "site work",
    "access road",
    "deadend structures",
    "land",
    "overheads",
    "contingency",
    "AFUDC",
)


@dataclass(frozen=True)
class EquipmentList:
    """An assumed 138 kV area substation [P]. ``low_side_feeders``: 27 kV feeder positions, each
    one breaker, two disconnect switches and one relay panel at the guide's 69 kV column (the
    guide prices nothing below 69 kV) [P stand-in]; 0 in the main case."""

    positions: int = 6
    arrangement: str = "baah"
    transformers: int = 4
    mva_each: float = 93.0
    low_side_feeders: int = 0


MAIN = EquipmentList()
MAIN_NOTES = {
    "positions": "6 at 138 kV, MISO Table 3.2-5 template, read as 2 line + 4 transformer "
    "positions [P]",
    "arrangement": "breaker-and-a-half bus [P] (MISO's own assumption for the AC substation of a "
    "converter station, s. 2.4; Con Edison's Eastern Queens is a double ring)",
    "transformers": "4 x 93 MVA [P], Con Edison's Idlewild area-substation design "
    "(cost_coned_idlewild_2023), applied by analogy",
    "transformer_cost": "$5,050/MVA, Table 2.3-7 138 kV to 69 kV, standing in for 138/27 kV "
    "(not in the guide) [P]",
    "low_side_feeders": "0: the 27 kV feeder switchgear is not priced by the guide (lowest class "
    "69 kV); left out of the main case, a sensitivity adds it at 69 kV unit costs [P]",
}


def quantity(positions: int, arrangement: str, item: str) -> float:
    cell = QTY_ROWS[positions][item][1]
    return float(cell.split("/")[ARRANGEMENTS.index(arrangement)])


def quantities(eq: EquipmentList) -> dict[str, float]:
    if eq.positions not in QTY_ROWS:
        raise ValueError(
            f"MISO prints new-substation templates for 4 and 6 positions only, not {eq.positions}"
        )
    if eq.arrangement not in ARRANGEMENTS:
        raise ValueError(f"unknown arrangement {eq.arrangement!r}")
    q = {
        k: quantity(eq.positions, eq.arrangement, k)
        for k in (
            "circuit_breaker",
            "disconnect_switch",
            "voltage_transformer",
            "bus_support",
            "control_enclosure",
            "relay_panel",
        )
    }
    trench, conduit10, cable100 = WIRING[eq.positions]
    q["cable_trench_ft"] = trench
    q["conduit_1000ft"] = conduit10 * 10 / 1000
    q["control_cable_1000ft"] = cable100 * 100 / 1000
    q["power_transformer_mva"] = eq.transformers * eq.mva_each
    return q


def direct_costs(eq: EquipmentList) -> dict[str, float]:
    """Direct cost per component, USD of the guide's year: each item's count x unit cost."""
    q = quantities(eq)
    out = {"control_house": 0.0, "switchgear": 0.0, "transformers": 0.0}
    for item, n in q.items():
        unit = transformer_per_mva() if item == "power_transformer_mva" else unit_cost(item)
        out[COMPONENT_OF[item]] += n * unit
    if eq.low_side_feeders:
        f = eq.low_side_feeders
        out["switchgear"] += f * (
            unit_cost("circuit_breaker", "69") + 2 * unit_cost("disconnect_switch", "69")
        )
        out["control_house"] += f * unit_cost("relay_panel", "69")
    return out


def shares(eq: EquipmentList = MAIN) -> dict[str, float]:
    """Value shares: direct cost ratios (pro-rata common costs leave them unchanged)."""
    d = direct_costs(eq)
    total = sum(d.values())
    return {k: v / total for k, v in d.items()}


def rebuild_table_4_2_2(positions: int, arrangement: str) -> dict[str, float]:
    """Consistency check of the reading: MISO's Table 4.2-2 figure (positions only, no power
    transformer) against the unit costs x quantities, plus site work, access road, deadends,
    overheads, contingency and AFUDC as the guide states them; land left out (no New York
    entry in Table 2.1)."""
    eq = EquipmentList(positions, arrangement, transformers=0, mva_each=0.0)
    d = direct_costs(eq)
    site = (
        quantity(positions, arrangement, "land_acre") * SITE_WORK_PER_ACRE
        + quantity(positions, arrangement, "access_road_mile") * ACCESS_ROAD_PER_MILE
        + quantity(positions, arrangement, "deadend") * unit_cost("deadend")
    )
    project = (sum(d.values()) + site) * (1 + OVERHEAD)
    total = project * (1 + CONTINGENCY) * (1 + AFUDC)
    printed = TABLE_4_2_2_138[positions][arrangement] * 1e6
    return {"rebuilt_usd": total, "printed_usd": printed, "ratio": total / printed}


def sweep() -> list[dict]:
    """One-at-a-time sweep around ``MAIN`` [P]: positions and arrangement (MISO's six templates),
    transformer count and size, and low-side feeders at the 69 kV stand-in."""
    cases: list[tuple[str, EquipmentList]] = [("main", MAIN)]
    for p in (4, 6):
        for a in ARRANGEMENTS:
            if (p, a) != (MAIN.positions, MAIN.arrangement):
                cases.append(
                    (
                        f"{p} positions, {ARRANGEMENT_NAMES[a]}",
                        replace(MAIN, positions=p, arrangement=a),
                    )
                )
    for n in (2, 3, 5):
        cases.append((f"{n} transformers", replace(MAIN, transformers=n)))
    for mva in (45.0, 65.0, 120.0, 150.0):
        cases.append((f"{mva:g} MVA each", replace(MAIN, mva_each=mva)))
    for f in (17, 50):
        cases.append((f"{f} low-side feeders (69 kV stand-in)", replace(MAIN, low_side_feeders=f)))
    rows = []
    for label, eq in cases:
        s = shares(eq)
        rows.append(
            {
                "case": label,
                "positions": eq.positions,
                "arrangement": eq.arrangement,
                "transformers": eq.transformers,
                "mva_each": eq.mva_each,
                "low_side_feeders": eq.low_side_feeders,
                **{f"direct_{k}": v for k, v in direct_costs(eq).items()},
                **{f"share_{k}": v for k, v in s.items()},
            }
        )
    return rows


def mva_curve(total_mva: list[float]) -> dict[str, dict[str, list[float]]]:
    """Shares over the installed transformer MVA (4 units, any size) for each of MISO's six
    templates; for the share figure."""
    out = {}
    for p in (4, 6):
        for a in ARRANGEMENTS:
            vals = {"control_house": [], "switchgear": [], "transformers": []}
            for t in total_mva:
                s = shares(EquipmentList(p, a, transformers=4, mva_each=t / 4))
                for k in vals:
                    vals[k].append(s[k])
            out[f"{p}|{a}"] = vals
    return out
