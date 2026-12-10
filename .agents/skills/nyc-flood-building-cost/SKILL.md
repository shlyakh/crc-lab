---
name: nyc-flood-building-cost
description: Tells New Yorkers, building owners and workshop participants what a rain or storm-tide flood could cost a building in New York City, per storm and per year, and what a protective measure (basement fill, dry floodproofing to 3 ft) is worth against it, from the published per-building table flood-nyc-v0.1. Use when someone asks about flood cost, flood damage or flood risk for an NYC address, BIN, neighborhood (NTA) or borough, or whether a flood measure pays off.
---

# NYC flood cost per building (draft, untested)

**Status: draft for the Open Data Week 2027 workshop. Not yet tested with prompts.**

The person asking may not be an expert. Give a short, honest answer: one headline
sentence, one small table, and the label below. Every figure you state must be a
value of the table (or a sum or median of its values that you computed and show).

## The data

Release `flood-nyc-v0.1` of crc-lab (GitHub release assets; until published, the
local build in `data/release/flood-nyc-v0.1/`):

- `flood_nyc_buildings.parquet` (or `.csv`): one row per building; columns in
  `reference/columns.md`;
- `meta.json`: versions, frequencies, parameters, labels, counts;
- `measures.csv`: published cost ranges of the two measures (display only);
- `DATA_CARD.md`: sources, licences, known biases.

Load with pandas: `pd.read_parquet(<release URL or local path>)`. Print the
version line first: `meta["release"]`, `meta["commit"]`, crc-sdk and
crc-framework versions.

## Task 1: look up a building

1. Get a BIN. If the person gives an address, find its BIN with NYC's geosearch
   (`https://geosearch.planninglabs.nyc/v2/search?text=<address>`, field
   `addendum.pad.bin`); if that is not reachable, ask for the BIN.
2. `row = table[table.bin == BIN]`. No row means the City's stormwater maps and
   FEMA's flood areas do not reach the building: say so; it does not mean no risk.
3. Per storm: `rain_<scenario>_class` (0 none, 1 4 in to 1 ft, 2 1 ft or more),
   `rain_<scenario>_ratio_low/_high` and their `_usd` twins, `_why` when empty.
   Per year: `rain_eal_low_usd` to `rain_eal_high_usd` (baseline),
   `rain_eal_low_atlas14_usd` (sensitivity); storm tide `coast_eal_usd`,
   `coast_10_usd`, `coast_100_usd`, `coast_500_usd`; `coast_ve_flag`.
4. If `value_usd` is empty, give ratios (share of value) and `value_why`.
5. If `tier == "both"`, add the detailed Brooklyn model's `detailed_eal_usd`.

## Task 2: total an area

Filter by `nta2020` (2020 NTA code), `nta2020_name` or `borough`; group by
`occupancy_group`; sum `rain_eal_low_usd`, `rain_eal_high_usd`, `coast_eal_usd`.
Always give the count of buildings without a figure and why (`rain_eal_why`,
`value_why`, `coast_why`). Never add rain and storm tide.

## Task 3: test a measure

Columns `measure_fill_*` (basement fill: residential with a basement) and
`measure_dfp3ft_*` (dry floodproofing to 3 ft: non-residential). Break-even cost =
avoided expected annual loss × annuity factor at 7% over the project life
(`meta["measures"][m]["annuity_factor"]`; lives are placeholders [P]). Compare
with `measures.csv` ranges; any cost below break-even gives a benefit-cost ratio
above 1. For a measure of the person's own, see the notebook
`docs/flood/notebooks/flood_nyc_start.ipynb`, step 5; with the crc-lab checkout,
`flood_lab.risk.measures` and `flood_lab.citywide.measures` run the engine.

## Checks before answering

- The row's `release` equals the tag you loaded.
- A figure you state appears in the table or is a sum/median you computed from it.
- Empty means "not available", never zero.

## Label (always include)

"Screening estimate from public data. Rain and storm tide only; no river
flooding; still water, no waves. Not a quote, an appraisal or insurance advice."
Add when relevant: the 1% rain storm is the City's Extreme map with 2080s sea
level (conservative); values are Hazus replacement values, not market values;
storm tide is an upper bound (no walls); in zone VE waves are left out.

## Rules

- Never invent or guess numbers. Never state a figure the table does not hold.
- Name the sources: NYC Stormwater Flood Maps, FEMA preliminary flood maps,
  USACE Coastal Hazards System, Hazus via FEMA FAST, NYC PLUTO; crc-lab release
  `flood-nyc-v0.1`.
- Rules and their sources: `reference/rules.md`.
