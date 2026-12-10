# Citywide NYC flood cost — workshop starting point — requirements

**Status:** draft, reviewed by Yuri 10 Dec 2026 (decisions D-13 to D-20 in §9). Nothing in it is built.
**Proposed path:** `docs/flood/citywide_requirements.md`
**Companion:** `docs/flood/citywide_implementation_plan.md`
**Stage prefix:** W (workshop starting point), alongside F (rain study), C (coastal) and the my-building
rules M-n and MC-n. Stage W0 checks the naming against `docs/flood` and adjusts if needed.

---

## 1. Purpose

The Brooklyn study (`site/flood/analyse/`) is a detailed model of a 4 km square. Nobody can rebuild it
in a 75-minute workshop. The citywide my-building page (`site/flood/mine/`) covers the city, but its
dollar figures exist only in the browser (`site/flood/mine/calc.js`); `page_mine.py` says so: "Nothing
here turns a class into a depth or a loss: the page does that with the curves."

This work gives the Open Data Week 2027 workshop "What Would a Flood Cost My Building?" a starting
point that participants can extend in a notebook or with an AI coding agent:

1. One loss engine, in Python, on CRC, for every NYC building in a mapped rain or coastal flood area.
2. One published, versioned, per-building table of depth, damage, expected annual loss and the
   break-even cost of a protective measure, for residential, commercial and industrial buildings.
3. A Colab notebook and a first agent skill that read that table and call the same engine.

It answers, per building and per area: what a flood would cost, per storm and per year; and what a
protective measure is worth against that. The insurance comparison follows in Scope B (§3).

## 2. Decisions already made (7 Dec 2026)

| # | Decision |
|---|---|
| D-1 | Yuri's session is the NYC application; the CRC team's own proposal covers the framework. |
| D-2 | Heat is out of this build; one or two slides on how a NYC heat solution could be built. |
| D-3 | The page stays the front door. Two hands-on tracks, notebook and agent, on one dataset. |
| D-4 | Agent track: Yuri's own skill, `nyc-flood-building-cost`; CRC's skills added once updated to 1.x. |
| D-5 | Loss engine in Python on CRC (Rust possible later). `calc.js` stays for live edits, held to Python by a parity test. |
| D-6 | Rain frequencies: check the City's documents first, Atlas 14 as sensitivity (research done, §6). |
| D-7 | Insurance: OpenFEMA NFIP policy medians as a labelled, overridable default (Scope B). |
| D-8 | Measures: two in Scope A, more as notebook exercises. |
| D-9 | One table with a `tier` column (screening citywide, detailed in the Brooklyn study area); substations as their own asset type. |
| D-10 | Published as GitHub Release assets, Parquet plus CSV, one tag per framework update. |
| D-11 | Notebook on Colab; an install test decides whether it calls crc-sdk or reads the table only. |
| D-12 | Resubmission by Friday 11 Dec 2026 (possibly Saturday); the rest by March 2027. |

## 3. Scope

| | Content |
|---|---|
| **Scope A — by Fri 11 Dec 2026, possibly Sat 12 Dec (about 11 h of build, cut lines in the plan)** | Python engine run citywide for rain (per storm and per year) and coastal (per year); parity test against `calc.js`; two measures with break-even; the Brooklyn detailed tier joined (D-17); the table with data card as release `flood-nyc-v0.1`; Colab install test; one notebook; a first skill draft (cut first). |
| **Scope B — by March 2027** | OpenFEMA NFIP premiums and the insurance comparison; backwater valve and raised mechanicals (need a damage split, §5 WR-13); NFIP-insurable vs uninsured basement split; substations in the table; future-epoch (2050s/2080s) loss; the page reading Python values; CRC skills cross-reference; heat slides; remote dry run. |
| **Out** | River flooding; waves (still water only, VE zones flagged as understated); rain and surge dependence (shown side by side, not added); any new hydraulic model; heat computation. |

## 4. Inputs that already exist

| Input | Where |
|---|---|
| Per-building record: BIN, BBL, location, depth class per stormwater scenario, curve inputs (occupancy, storeys, basement, first-floor height) | `src/flood_lab/page_mine.py` → `site/flood/data/mine/b/*.json`, `meta.json` |
| FAST curve assignment and Hazus curves, depth-class ranges `CLASS_DEPTH_M` | `page_mine.py`, `site/flood/data/mine/curves.json` |
| Coastal: FEMA preliminary area, save point per building, NACCS still-water curves | `src/flood_lab/page_mine_coastal.py`, `site/flood/data/mine/coastal/` |
| Curves as CRC impacts | `src/flood_lab/risk/crc_adapter.py`, `risk/coastal_crc.py` (`floor_impacts`, `expectation`, `ground_expectation`) |
| Measures as curve modifications | `src/flood_lab/risk/measures.py` (`dry_floodproof` FM8, `perimeter_wall` FM2, `raise_equipment` FM1) |
| Break-even and benefit-cost | `src/flood_lab/risk/benefit_cost.py` (`annuity_factor`, `break_even`, `Life`) |
| Building rules BD-1 to BD-6 | `docs/flood/loss-rules.md` |
| Browser calculation to match | `site/flood/mine/calc.js` (`curveFor`, `ratioAt`, `lossRows`) |
| Brooklyn per-building EAL (detailed tier) | F6 `buildings.csv`, read by `src/flood_lab/page_analyse.py` |

The repo wins over this table wherever they differ (W0 checks).

## 5. Functional requirements

### Engine

- **WR-1 One engine.** All per-building damage, loss and break-even figures come from Python through
  the existing CRC route (`crc_adapter`, `coastal_crc`). No new curve code outside `risk/`, and only
  `sources/` and `risk/` import crc-framework (existing rule FG1).
- **WR-2 Rain per storm.** For each building and each of the four stormwater scenarios: depth class,
  depth range (low, high) from `CLASS_DEPTH_M`, damage ratio range by BD-1 to BD-6, and a reason when
  a rule makes the value unavailable (as `calc.js` does).
- **WR-3 Rain per year.** Expected annual damage ratio per building, low and high, by integrating
  damage over annual exceedance probability with the frequencies of §6. Baseline and Atlas 14
  sensitivity are both written.
- **WR-4 Coastal per year.** Expected annual damage ratio per building from its save point's
  still-water curve less ground, through `coastal_crc.ground_expectation` (rules MC-1 to MC-5). Damage
  at 1-in-10, 1-in-100 and 1-in-500 years as on the page.
- **WR-5 Value and dollars.** Dollar figures are ratio × replacement value. Value per building from
  the Hazus replacement cost per square foot by occupancy (`assets/exposures.py`, `hazus_cost`) times
  floor area from PLUTO, labelled with its source and as a screening value. Where floor area or
  occupancy is missing, the dollar columns are empty and the ratio stays.
- **WR-6 Parity.** A test runs `calc.js` (through node, as `tests/flood/test_page_mine.py` already
  does) and the Python engine on a fixed sample of at least 500 buildings covering every occupancy
  group, both basement values and every depth class. Per-storm ratios agree within 1e-9. A mismatch
  fails the build; the fix goes into whichever side is wrong, never into the test.

### Measures

- **WR-7 Two measures in Scope A**, each a curve modification sent to CRC by the same route as the
  baseline (the `measures.py` contract: same domain, curve changes, depth never changes):
  - **Basement fill** (residential with a basement): damage at depths below the first floor set to 0.
    New function in `measures.py` beside FM1, FM2, FM8.
  - **Dry floodproofing / shields to 3 ft** (non-residential only, `measures.non_residential`):
    existing FM8 `dry_floodproof` at height 0.9144 m.
- **WR-8 Break-even.** Per building and measure: avoided expected annual loss and break-even cost
  (`benefit_cost.break_even`) at FEMA's 7% rate and the main project life in `Life`, both stated in
  the table's metadata. Measure costs are not assumed in the table (as `f7-assumptions.md`); a
  separate `measures.csv` lists published cost ranges with source and year for display (§6).

### Table and publication

- **WR-9 Schema** as §7. One row per building (and per substation in the Brooklyn tier, if done).
- **WR-10 Tier.** `tier = screening` for every building. Buildings in the Brooklyn study area also
  carry the detailed EAL from F6 in their own columns, `tier = both` (D-17, in Scope A). Buildings
  that do not join cleanly by BIN are listed in the data card with the reason; the join is never
  forced.
- **WR-11 Release.** Parquet and CSV attached to a GitHub Release tagged `flood-nyc-v0.1`, with the
  data card and `measures.csv`. The files are not committed to git. Building the release is one
  command (`just flood-nyc-release`), which refuses to run with uncommitted changes and records the
  commit, crc-sdk and crc-framework versions, and the rules versions in `meta.json`.
- **WR-12 Data card** in the repo's format (`docs/flood/data-cards/`, generated by
  `flood_lab.data_cards`): sources, date built, licences, coverage, counts by tier and occupancy
  group, known biases (§8).

### Later (Scope B, listed so A does not block them)

- **WR-13 Damage split.** Backwater valve and raised mechanicals need the share of basement damage
  due to sewer backup and to equipment. No source in the repo gives it; a placeholder share must be
  labelled [P].
- **WR-14 Insurance.** NFIP Redacted Policies v3 (`https://www.fema.gov/api/open/v3/NfipPolicies`),
  NYC's five counties, policies in force on a snapshot date, median `policyCost` and
  `fullRiskPremium` by ZIP × rated flood zone × occupancy × basement type; joined to the table as a
  default the user can override.
- **WR-15 Insurable share.** Basement damage split into NFIP-insurable items and uninsured finishes
  and contents.

### Tracks

- **WR-16 Colab install test.** A one-cell test installs the pinned crc-sdk and crc-framework in a
  fresh Colab runtime and times it. Result recorded in the report: installs in under 60 s, or not.
- **WR-17 Notebook** `docs/flood/notebooks/flood_nyc_start.ipynb`, runnable top to bottom on Colab:
  1. load release `flood-nyc-v0.1` by tag and print its version line;
  2. pick a neighborhood (2020 NTA) and total losses per year by occupancy group, with the count of
     buildings without a figure;
  3. compare baseline and Atlas 14 rain frequencies;
  4. apply one measure and read break-even;
  5. an exercise cell: add a measure of your own.
  If WR-16 passes, step 4 calls the engine through crc-sdk; if not, it reads the table's
  precomputed columns and says why.
- **WR-18 Skill** `nyc-flood-building-cost` (cut first): a folder in the layout of the crc-docs
  skills, with `SKILL.md` and reference files, covering three tasks: look up a building (address or
  BIN), total an area, test a measure. It names the release tag, the functions to call and the
  checks to run, and tells the agent never to state a figure the table does not hold. Tested with
  three plain prompts in Claude Code, answers compared with the notebook.

## 6. Rules and numbers

**Rain frequencies (research of 7 Dec 2026; sources in §10).**

| Scenario | Baseline AEP (City labels) | Sensitivity AEP (Atlas 14, Central Park, interpolated) |
|---|---|---|
| Zero-damage anchor | 0.5 (2-year) [P] | 0.5 [P] |
| Limited 1.77 in/hr, current sea level | 0.20 (DEP's 5-year storm) [S] | about 0.14 (about 7-year) [S, interpolated] |
| Moderate 2.13 in/hr, current sea level | 0.10 (10-year, 2021 Plan, NPCC4) [S] | about 0.055 (about 18-year) [S, interpolated] |
| Extreme 3.66 in/hr, 2080 sea level | 0.01 tail, flagged conservative [P] (D-14) | 0.01 tail, flagged conservative [P] (D-14) |

- Moderate with 2050 sea level is not used for present-day loss.
- The Extreme map includes 2080s sea level and the composite modelling method; as the 1% tail it is a
  conservative stand-in, flagged in every output.
- Integration: trapezoidal over AEP between points, plus the last point's damage times its AEP as the
  tail, through CRC (`QuantileCurve` and completion as in `coastal_crc`), not a hand sum.
- Depth classes: class 1 is 4 in to 1 ft. Class 2 is "1 ft or more"; its high end is 2 ft [P]
  with 3 ft as a sensitivity (D-13).

**Measure costs for display (`measures.csv`, Scope A rows only).**

| Measure | Range | Unit | Source, year |
|---|---|---|---|
| Basement fill with flood vents | $8,500 to $30,000 | per home | FloodHelpNY, current |
| Dry floodproofing, flood shields | $24 (wood) to $77 (metal) | per sq ft of opening | FEMA 259, 2001, inflate and label indicative |

## 7. Table schema (`flood_nyc_buildings`)

| Column | Meaning |
|---|---|
| `bin`, `bbl`, `lat`, `lon`, `borough`, `nta2020` | Keys and place |
| `occupancy`, `occupancy_group` (residential, commercial, industrial, other), `storeys`, `basement`, `ffh_m`, `curve_id` | Curve inputs with a `*_source` column each |
| `floor_area_sqft`, `value_usd`, `value_source` | Screening value (WR-5) |
| `rain_<scenario>_class`, `rain_<scenario>_ratio_low`, `_high`, `_why` | Per storm, four scenarios |
| `rain_eal_ratio_low`, `_high`; `rain_eal_ratio_low_atlas14`, `_high_atlas14` | Per year, two frequency sets |
| `coast_area`, `coast_zone`, `coast_save_point`, `coast_eal_ratio`, `coast_ratio_10`, `_100`, `_500`, `coast_ve_flag` | Coastal |
| `*_usd` twins of every ratio column | Ratio × value, empty where value is |
| `measure_fill_avoided_eal_usd`, `measure_fill_break_even_usd`; `measure_dfp3ft_avoided_eal_usd`, `measure_dfp3ft_break_even_usd` | Measures (WR-7, WR-8) |
| `tier`, `detailed_eal_usd` | WR-10 |
| `release` | The tag, on every row |

## 8. Non-functional

- Never invent a number. Every number in code or table metadata carries [S] (sourced) or [P]
  (placeholder) as in the rest of `docs/flood`.
- Every output names crc-sdk and crc-framework versions and the release tag.
- Labels on every output: "Screening estimate from public data. Rain and storm tide only; no river
  flooding; still water, no waves. Not a quote, an appraisal or insurance advice." Plus the notes
  of D-14 (conservative 1% tail) and D-16 (replacement value, not market value).
- Atomic writes (`write_text_atomic`), offline tests, `just ci` passes before merge.
- Licences in the data card: NYC Open Data terms; FEMA and NOAA attribution; Hazus via FAST
  (public domain); no CRC Open data is used in Scope A.
- The table must not include anything that identifies a person: buildings only.

## 9. Decisions of 10 Dec 2026 (Yuri)

| # | Question | Decision |
|---|---|---|
| D-13 | Class 2 upper depth ("1 ft or more" on the maps) | High end 2 ft (0.6096 m) [P]; 3 ft (0.9144 m) as a sensitivity. |
| D-14 | Extreme-2080 map as the present-day 1% tail | Accepted. Flagged on every output: "conservative; this map includes 2080s sea level and the City's composite modelling method." |
| D-15 | Measures in Scope A | Basement fill and dry floodproofing to 3 ft. Moving equipment out of the basement moves to Scope B (WR-13). |
| D-16 | Building value | Hazus replacement cost per square foot times PLUTO floor area. Accepted, noted on every output: "replacement value from Hazus unit costs, not market value." |
| D-17 | Brooklyn detailed tier | In Scope A, worked on Friday (W6 is no longer cut). |
| D-18 | Deadline | Friday 11 Dec 2026, possibly Saturday 12 Dec; plan for Friday. |
| D-19 | Brooklyn tier: 7.1% of the study's buildings do not join by BIN (W6) | Option d: minor structures are left out of the count for the 5% limit (4.3% then), both shares stated; the strict BIN join stays; the missing buildings are listed in `detailed_unjoined.csv`, with their count, reasons and F6 dollars in the data card and `meta.json`, never forced onto another building. |
| D-20 | Placeholders introduced in W0–W4 | Agreed as placeholders (they stay labelled [P]; agreed, not sourced): class 2 high end 0.6096 m with 0.9144 m as sensitivity; zero-damage anchor at AEP 0.5; Extreme map as the 0.01 tail; running maximum of classes over severity; running maximum of a measure's damage over severity; the basement-fill curve (no damage below the first floor); basement-fill life Life(30, 15, 50), still pending Yuri's reading of the BCA Reference Guide (the placeholder is agreed, not the source); footprint-area share to split a shared lot's floor area. |

## 10. Sources

- NYC Stormwater Resiliency Plan, May 2021: https://www.bers.nyc.gov/assets/orr/pdf/publications/stormwater-resiliency-plan.pdf
- NYC Stormwater Flood Maps: https://data.cityofnewyork.us/d/9i7c-xyvv
- DEP Council testimony, 26 Apr 2024: https://www.nyc.gov/assets/dep/downloads/pdf/whats-new/testimony/flooding-stormwater-infrastructure-testimony-042624.pdf
- DEP Council testimony, Oct 2025: https://www.nyc.gov/site/dep/news/102225/new-york-city-council-committee-environmental-protection-resiliency-waterfronts-stormwater
- NPCC4 Flooding interim report (Atlas 14 table for Central Park): https://climateassessment.nyc/wp-content/uploads/2024/05/NPCC4_FloodingInterimR3.pdf
- Olsen et al. 2015, expected annual damage in pluvial risk: https://doi.org/10.3390/w7010255
- NFIP Redacted Policies v3: https://www.fema.gov/openfema-data-page/nfip-redacted-policies-v3
- FloodHelpNY retrofits: https://floodhelpny.org/en/flood-retrofits
- FEMA 259 unit costs as reproduced by STC Planning: https://www.stcplanning.org/wp-content/uploads/2020/09/FProof_10_Financial_Considerations.pdf
