# Coastal flood, Scope B: buildings (stages C9 to C13)

**Date:** 1 Dec 2026. **Branch:** `flood/c9`, made from `main` at `a45584d`.
**Read with:** `coastal_requirements.md`, `coastal_implementation_plan.md` (Scope A, stages C0 to C7,
and the five-row table this plan expands), `coastal_questions.md`.
**Target:** all five stages before Demo 2 (Fri 4 Dec 2026). Nothing is merged into `main` without the
owner's go.

Disclaimer: Independent screening study using public data. Not endorsed by, or based on non-public
information from, Con Edison, which is named only as the owner of the assets and as a source of public
regulatory filings.

## What Scope B adds

Scope A put storm tide (still water, no waves) beside rain for the four substations. Scope B does the
same for the buildings of the 4 km square: depth at each building for each still-water level, a coastal
loss for each synthetic year, and rain plus coastal together, with the same measures the rain study
reports for buildings (expected annual loss, VaR, CVaR).

## Decisions taken on 1 Dec 2026 (owner)

| # | Decision | Alternative, recorded for later |
|---|---|---|
| D1 | All five stages before Friday. | C12 and C13 after the demo. |
| D2 | Two more ladder rungs, 6.0 and 6.5 m, run on 1 Dec. | none |
| D3 | Coastal year losses come from one annual-maximum still-water level per synthetic year, drawn from the hazard curve. | The CHS storm set with rates (see "Future improvements"). |
| D4 | Damage curves: Hazus as FAST assigns them with flood type "CoastalA"; salt water as a sensitivity. | USACE NACCS prototype curves as a second family (see "Future improvements"). |
| D5 | Foreshore rule [P] (owner, 1 Dec 2026, restart of C10): for coastal depth at a building, wall-band pixels whose ground lies below the foreshore level are not read, as the rain route does not read cells holding water from the start. Foreshore level: NOAA's 99% annual-exceedance still-water level at The Battery (the 1.01-year point of `hazard_band().low_noaa_used`), read from the data at 2026 sea level with the band's shift. A building whose band has no readable pixel left joins a named "not read" group. Applied in C9 (transfer functions, wetting levels, Sandy, bathtub) and so in C10. Rule D-1 alone is kept in the table as a comparison. | (a) Rule D-1 unchanged (the foreshore read as the building's ground, Q37). (b) The substation-style depth, the band's median wet water level less its median ground: carried through C10 as a sensitivity, one district figure per source. (c) A low percentile of the band's ground, as Scope A takes the 5th percentile of a site's open ground (Q3). (d) Only foreshore pixels connected to the river at that level. |
| D7 | Coastal depth rule [P] (owner, 1 Dec 2026, after D5 changed little): depth at a building = the still-water level at the building less the **median ground of its wall band**, floored at 0. Band: the rain route's readable pixels of the 2 m band (outside every footprint, not in a cell mostly under roofs, not in a cell holding water from the start) with D5's foreshore cut applied. Level at the building: the highest of the solver's peak levels on the band pixels at least 0.05 m deep (not their median: a courtyard filling through a sill puts a lower, separate water body in some bands on the 6.5 m rung and the median then falls as the sea rises); a band only partly reached is wet only when that level exceeds the median ground by the dry threshold. This is not the rain study's rule for the same buildings: rain and coastal building depths are not the same measure, and the page must say so, as it does for the substations (C13). The deepest pixel with the foreshore cut (D5) and rule D-1 alone stay beside it as comparisons (columns, one figure, one row of district figures). | The deepest band pixel with the foreshore cut (D5, the rule before D7); rule D-1 alone (the rain study's); the median wet level instead of the highest; the median ground without the foreshore cut (the record counts the buildings this changes). |
| D6 | A fourth hazard source for buildings only [P] (owner, 1 Dec 2026): "central, gauge below 10 years", NOAA's gauge exceedance levels at The Battery below 10 years (the series the low source uses, shifted to 2026 the same way) joined to the CHS mean from 10 years up. The band's three sources stay as C1 built them; `hazard_band()`, C5, C6 and the page do not change. C10 reports all four; tables name "central, gauge below 10 years" first because it agrees with the observed record at the frequent end (a default ordering [P]). The difference between the two central sources is the gauge-against-surge-model disagreement at frequent levels, not a refinement. Which is the headline for buildings is the owner's call. | The CHS mean alone (the substations' central source); a curve fitted to the gauge's annual maxima over the whole range; the low source. |
| D8 | C10's year table (`coastal_year_losses.csv`) writes each year's still-water level at full precision instead of six significant figures, so that a reader of the table reproduces C10 (owner, 1 Dec 2026; coastal_questions.md Q54). Loss figures do not change; C12's control "C10 recomputed from its year table's levels" keeps its limit. | Levels at six significant figures, with the control failing and its cause stated (C12 before D8). |
| D9 | A fifth hazard source for buildings only [P] (owner, 1 Dec 2026; Q53): "gauge record alone (GEV on The Battery's annual maxima, 1927 to 2025)", stage C8's GEV (`parametric.record_rows`, `sea_level_trend`, `at_sea_level`, `fit_gev`) on the annual maxima brought to 2026 sea level along the gauge's own trend, at every return period from 1.01 years (the gauge-based sources' first point) to 1,000 years (the central curve's last); years outside are held at the end levels as for every source (`buildings_loss.gauge_record_curve`). Carried through C10, C11 and C12. The district's coastal figure for buildings is given as a **range across the central readings**, from the gauge record alone to the CHS mean, generated from the numbers; no reading is a headline, and D6's default ordering is replaced. | One headline central source (D6's open question); the gauge curve only below 10 years (D6). |
| D10 | A per-building override file for the coastal stages (owner, 1 Dec 2026; Q51): `src/flood_lab/coastal/data/building_overrides.csv` (building id, field `ffh_m` or `storeys`, value, unit, source title, publisher and date, URL, date read, who entered it, note). C10 applies it after reading the exposures and records every override applied (C12 applies it the same way); a row without its source and URL, an unknown building id, field or unit is refused; the rain study and `exposures.csv` are not touched. The file starts with no rows: no primary source for any building has been read yet. | Overrides in the exposure step F6 (would move rain figures too). |

## Defaults taken without asking (say if any is wrong)

- ~~Depth at a building: the rain study's rule D-1, the deepest readable 1 m pixel in a 2 m band
  around the walls (`hazard.at_assets.building_wall_depths`).~~ Replaced on 1 Dec 2026 by D7: the
  level at the building less the median ground of its wall band (foreshore cut of D5 applied); the
  rain study keeps D-1.
- First-floor heights, basements and the "BD" rules, replacement values and the list of buildings left
  out: as the rain study has them (`risk.building_depth`, `risk.event_loss.building_cases`,
  `assets/exposures`).
- No protected case for buildings: no flood-defence record for the district's buildings was found.
- Rain and coastal are independent year by year, as in Scope A.
- The Oasis cross-check uses the rain study's route (`oasislmf==2.5.10`, our own curves).
- A stage starts when the previous stage's checks pass. A listed stop that has a stated fallback goes on
  with the fallback, flagged in `coastal_questions.md`.

## Rules for every stage

- Tests first. One gallery record per stage (`site/flood/tests/records/c9.json` … `c13.json`).
- Every judged check carries a measured number, a limit and a unit; every unjudged check says why.
- No number is typed: results are read from data. Assumptions carry `[P]`.
- Rain results must not change. The rain regression of C0 (`coastal/data/rain_regression.json`) and
  the rain building totals on the page are checked at the end of every stage.
- ~~Coastal and rain depths at a building are the same measure (rule D-1).~~ Since D7 they are not:
  rain keeps rule D-1 (deepest band pixel), coastal uses the band's median ground. The page must say
  so, as it does for the substations (C13).
- Calls into `crc_framework` or `crc_sdk` live under `src/flood_lab/risk/`.
- The solver is not run except for the two rungs of D2.

## Stage table

| Stage | Work | Hours (plan) |
|---|---|---|
| C9 | Depth at each building for each ladder rung; transfer function per building | 8 to 10 |
| C10 | Coastal damage curves; coastal year-loss table | 6 to 8 |
| C11 | Rain plus coastal year-loss table; VaR, CVaR | 4 to 6 |
| C12 | Oasis LMF cross-check | 5 to 6 |
| C13 | Gallery, page section, write-up | 3 to 4 |

**Run order:** C9 → C10 → C11 → C12 → C13.

---

## C9: building transfer functions

**Goal:** for each building and each rung, the depth at its walls; from these, a function from peak
still-water level to depth, per building.

**Inputs:** the saved water-level raster (`zsmax.tif`) of each ladder run in
`data/cache/flood/coastal/runs/ladder_NNN/` (nine rungs of Scope A, 1.5 to 5.5 m, and the two of D2);
the 1 m terrain and building footprints of F1; the Sandy replay run.

**Steps**
1. Inventory, before code: how the rain study turns a run into building depths (`at_assets.run_assets`,
   `masked_depth`), which footprint set it uses, how many buildings it reads (the page gives 17,744, of
   which 16,827 in the sums), and what each "left out" reason is. Write it into the C9 record's notes.
2. For each rung, depth on the 1 m grid by the rain study's own function, then the wall-band depth per
   building. Store a table: building, rung, depth, wet pixels in the band.
2a. Decisions D5 and D7: the band read without the pixels whose ground lies below the foreshore
   level, and depth at the building as the level there less the band's median ground (D7, the
   rule). The deepest pixel with the cut (D5) and rule D-1 alone are stored as comparison columns.
   The record defines the rule (`numbers.depth_rule`), states what the foreshore cut and the choice
   of level change, the buildings still wet at the lowest rung with their band's ground, and the
   lowest wetting levels.
3. Transfer function per building: depth against peak level, linear between wet rungs, 0 below the
   wetting level. Between the last dry and the first wet rung depth rises one for one with the
   level from the wetting level to the first wet rung's own depth (Q48, decided 1 Dec 2026), as
   below the lowest rung; where that would wet the dry rung, the linear interpolation between the
   two rungs is kept there and counted. The first rule (linear from the dry rung) stays as a
   comparison row in C10. Store the wetting level (first level with depth above the dry threshold of 0.05 m) by
   interpolation between the last dry and first wet rung.
4. Above the top rung nothing is extrapolated; a hazard level above it is held at the top rung and
   counted (the high source's 1,000-year level is 6.03 m, inside 6.5 m).
5. Sandy: building depths from the replay run by the same rule.
6. Extent check: the model's wet area at the levels nearest the City's 1% and 0.2% annual-chance
   floodplains, against those floodplains (NYC "Sea Level Rise Maps" / FEMA preliminary FIRM as
   published on NYC Open Data; the fetch is a Sonnet agent's job, official address only). The hazard
   levels to compare at are the low source's (FEMA preliminary) 100- and 500-year levels from C1.
7. Bathtub cross-check on buildings, as C4 did for the substations.

**Tests (written first):** depth does not fall as the peak rises, for every building; a building dry at
the top rung has no wetting level; interpolation returns the rung value at a rung; the table is the same
on a second run.

**Pass:** depth is monotone in the peak for every building (limit: 0 buildings with a fall above
0.01 m); no building read has a wetting level below the foreshore level (D5; limit 0); the 3.5 m rung and the Sandy replay agree at buildings wet in both (median difference within
0.10 m of the difference of the peaks, as C3); hit rate against each floodplain at least 0.7 **[P]**,
proposed.
**Not judged:** the floodplain comparison if the City's layers cannot be fetched from an official
address; the rungs of D2 if they have not finished ("nine of eleven rungs").
**Stop and ask:** more than 1% of buildings non-monotone; the count of buildings read differs from the
rain study's by more than the "left out" list explains.

**Visual:** map of wetting level per building; histogram of wetting levels with the hazard curve's
10-, 100- and 1,000-year levels marked; count of buildings wet per rung, solver against bathtub.

**Cut:** step 7; then step 6 (kept as "not judged").

---

## C10: coastal damage curves and the coastal year-loss table

**Goal:** a loss per building per synthetic year from storm tide.

**Steps**
1. Curves (D4). Assign each building its structure curve as the rain study does
   (`curves.hazus.assign_structure_curve`, FAST's lookup), with FAST's coastal A-zone table
   (`Building_DDF_CoastalA_LUT_Hazus4p0.csv`, already in `data/cache/flood/hazus-flood-functions/fast/`)
   where it has a row for the building's occupancy, storeys and basement, and the riverine table
   otherwise. Facts read from FEMA's sources on 1 Dec 2026, to be confirmed against the files in the
   cache before use: the coastal tables hold residential occupancies only (RES1 to RES6); FAST switches
   table only for residential occupancies; the Hazus 7.0 manual (Tables 5-3 and 5-4) says all other
   occupancies use the same default functions for riverine and coastal flooding, and that the A-zone
   functions for RES1 of two or more storeys are the riverine FIA ones.
2. Record how many buildings, and how much value, change curve between rain and coastal. If the curve
   library the rain study uses (the SPHERE copy) lacks a function the coastal table names, stop.
3. Depth to the curve: first-floor and basement rules as rain (`risk.building_depth.curve_depth`).
4. Year-loss table (D3): 1,000 synthetic years. One annual-maximum level per year, by the stratified
   draws of C6 (same seed, same pairing with the rain years), from the central curve; the same for the
   low and high sources and for D6's "central, gauge below 10 years" (buildings only). Depth by D7;
   the district figure is also given by the deepest pixel with the foreshore cut (D5) and by rule
   D-1 alone, one comparison row each.
4a. The ten largest contributors for each central source and the old top three, read from the
   repository and cache only (exposures, MapPLUTO lot, footprint, band ground, water mask): one
   line each on what the data says it is, and flags for anything that is not an ordinary building
   on land. Nothing is excluded. Level → depth at each building (C9) → damage ratio → loss. All buildings see
   the same level in a year.
5. Years rarer than the curve's end are held at the end's level; the share of the loss that comes from
   them is printed, as for the substations. Years more frequent than a curve's first return period
   are held at its first level, as built (Q39, decided 1 Dec 2026).
6. Salt water, sensitivity only: coastal damage ratios divided by 0.31, 0.17 and 0.8 (requirements
   §12.7), capped at 1, labelled "from an expert elicitation on transit assets, not on buildings"
   **[P]**.
7. The V-zone table, once, as an upper comparison for the residential share; not a result.
8. Sandy: loss by the same curves at the replay's depths, shown beside any public figure the facts
   files already hold for the district; none is fetched for this.

**Tests:** the return levels of the drawn years reproduce the hazard curve (the plan's check); a
building's loss does not fall as the level rises; loss is 0 below its wetting level; the table is
reproducible; the expected annual loss from the table equals the one integrated from each building's
depth-frequency curve through CRC (`cf.QuantileCurve`, as C5 and C6) within sampling tolerance.

**Pass:** drawn return levels inside the CHS 95% limit at 10, 50, 100, 500 years; table against CRC
integration within 1% of the total **[P]**, proposed; every building in the rain sums is in the coastal
sums or in a named "left out" group; no building in the sums wets below the foreshore level (D5).
**Numbers (not judged):** buildings wet in more than half of the synthetic years per source, with
their share of the loss; the district's Sandy loss at the replay's depths; coastal against rain
district loss side by side; the top 1% and 10% shares and the ten largest contributors for the two
central sources. The "no curve" stop is judged on the district's value; the share among buildings
the water reaches is shown, not judged (Q36, decided 1 Dec 2026).
**Stop and ask:** a coastal function is missing from the library; more than 5% of value has no curve.

**Visual:** exceedance curve of the district's coastal building loss with the four sources; map of
expected annual loss per building for the two central sources side by side; the four hazard sources
at the frequent end with the foreshore level; table "curve changed between rain and coastal".

**Cut:** steps 7 and 8.

---

## C11: rain plus coastal for buildings

**Steps**
1. Add the two year-loss tables year by year (independent pairing, as FR-8).
2. Expected annual loss, VaR and CVaR at the rain study's levels, by the rain study's functions
   (`risk.metrics.figures`, `bracket_figures`), for rain, coastal and combined, three hazard sources.
3. Which buildings carry the coastal loss: share of loss by the top 1% and 10% of buildings; split by
   occupancy and by basement case.
4. The same side-by-side table as the substations, for buildings as a class.

**Tests:** combined expected annual loss equals the sum of the two (to rounding); rain-only figures
equal the rain study's published ones; combined VaR is not below either part's VaR at the same level.

**Pass:** sum rule within 1 USD per million; rain figures unchanged (difference 0).
**Stop and ask:** any rain figure differs from the page's.

**Visual:** three exceedance curves on one chart; the side-by-side table.

**Cut:** step 3.

---

## C12: Oasis LMF cross-check

**Steps**
1. Find how the rain study checks its event-loss code against Oasis (`tests/event_loss`, the
   `justfile` recipe that runs them with `oasislmf==2.5.10`) and reuse that route.
2. Build the coastal footprint for Oasis: events are the synthetic years' levels (or the rungs with
   rates, whichever the rain route takes), intensity is depth at each building; vulnerability is the
   curves of C10; exposure is the rain study's OED export.
3. Run ground-up loss; compare expected annual loss and the exceedance table with C10's.

**Pass:** expected annual loss within 5% (the plan's rule); the reason for any difference is stated
(binning of depth and damage is the expected one).
**Not judged:** if Oasis cannot be installed or run on this machine within two hours of trying; the
record says what was tried.

**Cut:** the whole stage to "not judged", with the reason, if C9 to C11 are late on Thursday.

---

## C13: gallery, page, write-up

**Steps**
1. Records C9 to C12 in the gallery, with the conditions shown in numbers.
2. A "Buildings" block in the page's coastal section and on the About page: the side-by-side table,
   three figures, limitations.
3. Report `docs/flood/reports/C9-C13-coastal-buildings.md`, generated from the data.
4. Architecture diagram updated: the coastal lane now reaches buildings.
5. `coastal_questions.md` updated; `just regen`, `just ci`.

**Pass:** every stage has a verdict; no number on the page differs from the data; rain regression
unchanged.

---

## Stop and ask; do not guess

- A rain figure changes.
- More than 1% of buildings have a depth that falls as the level rises.
- A coastal damage function named by FAST's table is missing from the curve library.
- A result would need a level above the top rung (6.5 m) or beyond the hazard curve's end to be
  estimated instead of held.
- The City's floodplain layers are only available from an unofficial copy.

## Future improvements (recorded on 1 Dec 2026 with D3 and D4)

| What the present choice gives up | What it would take |
|---|---|
| Storm identities and several storms in a year: one annual maximum per year means a year with two damaging surges counts once. | The CHS storm set (synthetic tropical and extratropical storms with rates) at the save point; its export may not automate. |
| A shared storm for rain and surge: the two are drawn independently, so years in which one storm brings both are too rare in the table and the joint tail (VaR, CVaR of the sum) is understated. | Joint events: surge and rainfall from the same storms (for example the storm set's tracks driving a rain model), or an empirical dependence between annual maxima at The Battery and in the rain record. |
| Levels beyond 1,000 years are held at the 1,000-year level. | A hazard source that goes further, or a stated tail model with its own uncertainty. |
| Waves, and the damage they do near the bulkhead (V-zone conditions). | A wave model or FEMA's wave-height zones; V-zone functions for the buildings inside them. |
| Curves made for this coast: Hazus has coastal functions for small residential buildings only; apartment blocks and commercial buildings keep riverine curves. | USACE NACCS physical depth-damage functions (2015: minimum, most likely, maximum by building prototype) as a second family. The report must be downloaded in a browser (the Corps' site refuses scripts), and each building needs a prototype. |
| Salt against fresh water is a single factor from transit assets. | Building-specific salt-water evidence; FEMA's Risk MAP expert curves (Hazus 7.0 manual §5.4.1.2.2) if they are published in usable form. |
| Buildings behind private or planned defences are treated as open to the river. | A defence inventory for the district. |
