# Mozambique forward trial: what CRC Open gives at Chókwè and across the country

Draft for review, generated 2026-12-20 by `python -m flood_lab.mozambique.forward_findings`. crc-sdk 1.3.0, crc-framework 1.3.0; CRC Open release `ssp585-global-2026-11-30-dataset2-v1` (CC-BY-NC-4.0, attribution RiskThinking). Plan: `docs/flood/mozambique_forward_crcopen_cdt_plan.md`. Pages: [Chókwè close-up](https://shlyakh.github.io/crc-lab/mozambique/forward/) and the Explorer's "Future climate (trial)" datasets.

The question of the trial: can CRC Open, read through crc-sdk, say how river flood and
heavy rain change at Chókwè as the climate warms, and what would that change cost?

## 1. What could not be read

- **One pathway only.** Every series that names a scenario names ssp585. The earliest period starts in 2021: there is no historical baseline and no lower pathway, so a change can only be read inside this one pathway.
- **Cells without a value.** 51 of the 485 river flood cells return no value at some of the return periods [2, 5, 10, 25, 50, 100, 250, 500] in some year (query_outside_support: 273 rows, source_unavailable: 16 rows).
- **Loss runs.** 56 of those 485 cells could not enter the loss run: 45 have no depth at some probability in some year, and crc-sdk refused 11 ("completion cannot replace an already supplied endpoint").
- **CDT Express** was not queried (no key yet), so nothing here is compared with a second projection.

## 2. What CRC Open lists, and the verdict per variable

For the Chókwè box (32.6, -24.9, 33.4, -24.3) the release lists 859 series of 62 variables.

| Variable | Stored on | Periods | Change between periods | Verdict |
| --- | --- | --- | --- | --- |
| `crc:rflood` | H3 resolution 7, 485 cells of about 5.8 km² | 16 (2025 … 2100) | 485 of 485 cells change; at 100 years 363 higher in the last period, 1 lower | **Taken from another model's projections** |
| `crc:rx1day` | H3 resolution 5, 33 cells of about 285.7 km² | 14 (2021 to 2030 … 2086 to 2095) | 33 of 33 cells change; at 100 years 33 higher in the last period, 0 lower | **Unclear** |
| `crc:rx5day` | H3 resolution 5, 33 cells of about 285.7 km² | 14 (2021 to 2030 … 2086 to 2095) | 33 of 33 cells change; at 100 years 33 higher in the last period, 0 lower | **Unclear** |

CRC Open's own description of `crc:rflood`: "River flood depth; depth capped at zero before fitting and on evaluation. Curves connect WRI return-period depths across models, so their quantiles are annual return levels. Scenario-compatible SSP585-labelled curves; not independently fitted SSP585 projections." The rain variables' labels ('Annual maximum 1-day precipitation.' for `crc:rx1day`) do not say how the curve of a period is fitted, hence "Unclear" by the plan's wording: the levels do change.

## 3. Return levels at Chókwè (100 years)

| Climate of | 2025 | 2030 | 2040 | 2050 | 2060 | 2070 | 2080 | 2090 | 2100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| River flood depth in the town's cell (m) | 1.68 | 1.76 | 2.06 | 2.56 | 3.25 | 4.13 | 5.21 | 6.47 | 7.93 |

JRC present-day map in the same cell: 2.78 m mean of the flooded 93 m pixels, 7.09 m deepest pixel.

Across the box at 100 years, CRC Open 2025 against JRC: 322 cells wet in both, 322 only in JRC, 42 only in CRC Open; where both are wet the median depth is 1.29 m (CRC Open) against 2.39 m (JRC mean of flooded pixels); rank correlation 0.47. The two differ in model, cell size and method; their difference is not a climate signal.

Rain in the town's cell: the 100-year wettest day runs from 144 to 226 mm across the periods, and 6 of the 13 steps between overlapping periods go down.

![River flood depth by cell, first year](figures/forward-trial/chokwe-first-year.png)
![River flood depth by cell, last year](figures/forward-trial/chokwe-last-year.png)

## 4. What the change would cost: paired loss runs

crc-sdk's `LossRun` (new in 1.3.0) on a placeholder book [P]: one residential building at the centre of each of 429 river flood cells, each insured for USD 100,000, no deductible. Damage: crc-framework's built-in inundation model, Africa, residential. 20,000 trials, seed 20261027, secondary uncertainty beta, cv 0.3; every year paired with 2025 (same draws). All figures are percentages of the book's insured value.

| Climate of | Average year | Change since 2025 (points) | Once in 10 years | Once in 100 years |
| --- | --- | --- | --- | --- |
| 2025 | 9.32% |  | 15.82% | 23.78% |
| 2030 | 9.59% | +0.26 ± 0.00 | 16.14% | 24.13% |
| 2040 | 10.67% | +1.35 ± 0.00 | 17.74% | 26.12% |
| 2050 | 12.49% | +3.17 ± 0.01 | 20.51% | 29.41% |
| 2060 | 14.82% | +5.50 ± 0.01 | 23.99% | 33.96% |
| 2070 | 17.53% | +8.21 ± 0.02 | 28.01% | 38.74% |
| 2080 | 20.99% | +11.67 ± 0.03 | 33.19% | 45.42% |
| 2090 | 23.41% | +14.09 ± 0.03 | 36.35% | 48.40% |
| 2100 | 26.23% | +16.90 ± 0.04 | 40.22% | 52.55% |

Other seeds move the average-year figure by at most 0.244 points. **The change is the result; the level is not a loss estimate**: every building is given the one depth of its cell, with no dikes and no raised floors, and the book has equal value everywhere.

![Loss by year for the placeholder book](figures/forward-trial/chokwe-loss.png)

## 5. The whole country

The same reads for the country's bounding box: 17,613 river flood cells and 2,673 rain cells have their centre inside a province. They are in the Explorer as "Future climate (trial)" datasets, one hexagon per cell.

The loss run for the country uses the same placeholder book (16,367 buildings; 1,246 cells left out). crc-sdk refuses a loss run whose estimated work or memory is over a fixed limit, so the country was run province by province and split further where needed: 26 runs in all. Average-year losses add up across runs; once-in-N-years losses do not, so they are given only for provinces that ran as one piece.

| Province | Buildings | Runs | Average year, 2025 | Average year, 2100 | Change (points) |
| --- | --- | --- | --- | --- | --- |
| Cabo Delgado | 1,352 | 2 | 10.7% | 17.2% | +6.4 |
| Cidade de Maputo | 14 | 1 | 8.1% | 11.7% | +3.6 |
| Gaza | 1,965 | 4 | 7.4% | 20.6% | +13.2 |
| Inhambane | 1,429 | 2 | 3.7% | 6.8% | +3.1 |
| Manica | 622 | 1 | 10.4% | 14.8% | +4.4 |
| Maputo | 1,063 | 2 | 9.4% | 17.3% | +7.9 |
| Nampula | 1,439 | 2 | 8.2% | 9.7% | +1.5 |
| Niassa | 1,640 | 2 | 10.3% | 16.2% | +5.9 |
| Sofala | 2,488 | 4 | 9.4% | 13.1% | +3.7 |
| Tete | 1,635 | 2 | 6.1% | 10.3% | +4.3 |
| Zambézia | 2,720 | 4 | 5.3% | 10.1% | +4.9 |
| **Country** | 16,367 | 26 | 7.8% | 13.4% | +5.6 |

Country, average year by climate: 2025 7.77%, 2030 7.72%, 2040 8.32%, 2050 9.31%, 2060 9.99%, 2070 10.59%, 2080 11.33%, 2090 12.16%, 2100 13.36%. The figure is below 2025's in 2030: the release's depths do not rise everywhere. Other seeds move a province's average-year figure by at most 0.154 points. The whole run took about 35 minutes on a laptop; reading and evaluating the hazard for the country takes under a minute.

![The Explorer with CRC Open's river flood cells](figures/forward-trial/explorer-cells.png)

## 5b. How often today's level returns, and coastal flood

For each cell, the level that comes once in 100 years in the source's first period is looked up on the curve of the last period; the return period it has there is the figure (read at a grid of return periods from 2 to 500 years and interpolated, nothing extrapolated). The source has no historical baseline, so its first period stands for today.

| Variable | Periods | Cells with a figure | Median, years | 5th to 95th percentile | More often | Less often | No flood today | No value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `crc:rflood` | 2025 → 2100 | 15,698 | 15 | 3 to 84 | 15,092 | 599 | 1,637 | 278 |
| `crc:rx1day` | 2021 to 2030 → 2081 to 2090 | 2,673 | 41 | 22 to 105 | 2,517 | 152 | 0 | 0 |
| `crc:rx5day` | 2021 to 2030 → 2081 to 2090 | 2,673 | 40 | 23 to 123 | 2,431 | 234 | 0 | 0 |
| `crc:cflood` | 2025 → 2100 | 899 | 2 | 2 to 24 | 899 | 0 | 0 | 651 |

`crc:cflood` (coastal flood depth) is in the same release: 1,550 cells of H3 resolution 7 have their centre inside a province, and 656 of them have no value at some return period or year. CRC Open describes it as: "Coastal flood depth; depth capped at zero before fitting and on evaluation. Curves connect WRI return-period depths across models, so their quantiles are annual return levels. Scenario-compatible SSP585-labelled curves; not independently fitted SSP585 projections." In 802 of the 899 cells with a figure, today's level returns once in 2 years or more often in 2100: the coastal curves are flat, so a small rise moves them a long way. It is in the Risk Explorer as a dataset and in the story as one step; it has not been compared with the present-day coastal maps of stage M15a, and no loss was run on it.

## 6. What this means for M14 (the lab's reading, for the owner to decide)

- CRC Open does give a change in river flood at Chókwè, and crc-sdk turns it into a paired loss change in seconds. As a demonstration of the framework it works end to end.
- As evidence of climate change at Chókwè it is not enough on its own: its publisher says the river flood curves are not independently fitted projections, there is one pathway and no baseline, and the cell depth cannot be compared directly with a 90 m map.
- So the trial does not yet answer whether M14 needs an ISIMIP-based change on the lab's own model. The CDT Express step (B2) and the answers to the questions below decide that.

## 7. Questions for RiskThinking

1. **How is `crc:rflood` made?** Which WRI release, years and models; how a curve for each listed year is obtained from them; and what "scenario-compatible, not independently fitted" means for a user who needs a change from today.
2. **The rise through the century** is smooth and almost everywhere upward. Is that WRI's signal or a trend through it? Is 2100 inside WRI's range?
3. **Baseline and pathways.** Is a historical baseline, or a pathway other than SSP5-8.5, available or planned for the flood variables?
4. **Reading a cell.** What does the depth of a resolution 7 cell stand for: a mean over the cell, over its flooded part, or a maximum?
5. **Cells with narrow support** (51 of 485 here). What should a user do at common return periods there?
6. **Probability 1.** Some river flood curves return infinity at non-exceedance probability 1, so `LossRun` needs a `TailCompletion`; with one, some cells are refused with "completion cannot replace an already supplied endpoint". What is the intended recipe for CRC Open flood curves?
7. **The limits of a loss run** ("estimated simulation work … exceeds work_limit=10000000000"; "estimated simulation memory … exceeds memory_limit=536870912"). The work depends on how the buildings sit, not only on how many there are. How are they estimated, can they be raised, and what is the intended way to run a country so that once-in-N-years losses are available for all of it?
8. **`crc:cflood`** is listed for this inland box. What is it here?
9. **Coastal flood (`crc:cflood`).** The same wording as for river flood ("not independently fitted"). Which sea-level rise and which years are behind the curve of each listed year, and why do so many coastal cells have no value at common return periods?
10. **Return period of today's level.** We read how often the first period's 100-year level returns in a later period from your curves. Is that a use you would support for `rflood` and `cflood`, given how the curves are made?
