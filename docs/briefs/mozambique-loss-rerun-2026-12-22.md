# Mozambique future loss: what to rerun on the projections computer

Written on 22 Dec 2026, after the review in
[MZ-review-2026-12-22.md](../flood/reports/MZ-review-2026-12-22.md). For whoever has the forward trial's cache
(`data/cache/flood/mozambique/forward/`), which the pages computer does not. The owner decided the same day: rerun on
a finer probability grid, and until then the published loss figures carry a line saying they are biased upward.

The detail behind every point is in
[review-2026-12-22/code-forward.md](../flood/reports/review-2026-12-22/code-forward.md), findings F1 to F8. The
reviewer's scripts are not in the repository; the method is described there well enough to repeat.

## 1. Why

The loss run is given damage at ten probability ranks (`PROBABILITIES` in `src/flood_lab/risk/forward_loss.py`,
line 54): 0, 0.5, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998, 0.999. Between them the curve is a straight line. From
rank 0 to 0.5 that puts damage on every rank wherever the 2-year depth is above zero, which is usual on a river cell.

The reviewer recomputed the expected damage for the 429 cells of the Chókwè book with 2,000 ranks, from the damage
curve tabulated in `loss.json`:

| Year | Published | 2,000 ranks |
|---|---|---|
| 2025 | 9.32% | 8.42% |
| 2050 | 12.49% | 11.42% |
| 2100 | 26.23% | 24.39% |
| Change 2025 to 2100 | +16.90 points | +15.96 points |

The same calculation on ten ranks gives 9.38%, 12.56% and 26.36%, so it reproduces the published method. The
tabulated curve stands in for the built-in damage model, so the rerun's figures will differ a little from the
2,000-rank column. The country run uses the same grid; its +5.59 points and the province ranking were not
recomputed.

## 2. What to change before the rerun

1. **A denser grid at the low ranks** (`forward_loss.py` line 54). For example 0.1 steps from 0.1 to 0.9, then the
   present upper ranks. Choose the grid by rerunning Chókwè until the 2025 and 2100 loss cost stop moving in the
   second decimal, and record that test in the output. Watch `work_limit`: more ranks mean more work per run, and
   the country run already splits by province for that reason.
2. **Take rank 0.0 out of the grid, or stop completing the lower end** (`forward_loss.py` line 131,
   `TailCompletion(lower=0.0, upper=1.0)`). With both, crc-framework refuses every cell whose damage at rank 0 is
   above zero ("completion cannot replace an already supplied endpoint", `_distribution.py` line 1074). That is why
   11 cells at Chókwè and 319 across the country are refused. It is our setting, not a fault of the source.
3. **Do not drop a cell from every year for one year's fault.** About 575 of the 1,246 cells left out of the country
   book are left out because of 2080 alone (337 with no value that year, 238 with a flat curve). Leave a cell out of
   the year that fails, and write the count per year. The paired comparison then needs one fixed set of cells for
   the two years compared: state which.
4. **Write the provenance into both loss files** (`forward_loss.py` lines 330 to 383, `forward_loss_country.py`
   lines 184 to 218): the CRC Open release id and checksum, the licence (CC BY-NC 4.0) and attribution, and in
   `country_loss.json` also the damage model, the simulation settings (trials, seed, tail completion, the grid) and
   the terms. `ft.provenance(dataset)` already exists for the other files.
5. **Pin the release and select the scenario** (`sources/crc_forward.py` lines 36 to 49). "SSP5-8.5" is typed into
   every output today; if a later release adds a pathway, two would mix under that label. Add a check that the four
   files carry the same release id.

## 3. What to fix in the same pass (same cache, same files)

- **Means over one set of cells** (`forward_country.py` lines 440 to 443 and 214 to 233). Province means and the
  shift statistics skip missing values cell by cell, so each period averages a different sample: coastal flood has
  565 cells with no value in 2025 and none in 2030. Average over cells with a value in every kept period, or write
  the count beside each mean.
- **Report the 2080 oddity.** 860 cells are wet at 100 years in 2080 only, on curves that are constant at a few
  centimetres, and 679 cells have no value that year against about 190 in others. `cells_wet` in `decades.json`
  jumps by about 700 in 2080. Put the per-year counts of missing and flat cells in `country.json` and in the
  findings note.
- **Keep the diagnostics**: `matched_assets` (now only in `DataFrame.attrs`, `forward_trial.py` line 138), counts by
  failure code in `country.json`, the loss run's own report.
- **`shift_of`** tests for a missing value before it tests for zero (`forward_country.py` line 140): a cell dry
  today with a gap later counts as "no value".

## 4. The findings note

`forward_findings.py`, to change before anything is sent to RiskThinking:

- **Question 6** (lines 433 to 436) asks about "infinity at probability 1" and the refusal. The refusal comes from
  point 2 above. Reword it to ask about the flat 2080 curves and the cells with no value in 2080.
- "generated 2026-12-20" is the build date of `forward.json`, while the note holds data of 21 Dec (line 102).
- "about 35 minutes" and "in seconds" are typed, with no source: measure them in the run or remove them.
- "Same draws" is not what the code does. It uses separate secondary streams, as crc-sdk documents; say that.
- The standard error prints as "± 0.00": show enough digits.
- The coastal median "2" should read "2 or less". Questions 8 and 9 repeat each other.
- Add the disclaimer the other reports carry, and correct the "Chókwè close-up" link.
- NFR-6 is kept (owner, 22 Dec): the note and the trial's plan name no company as their audience.

## 5. Order of work

1. Changes of section 2, with tests: the grid test of point 1, a test that no cell is refused for a positive damage
   at rank 0, a test that both files carry the provenance block.
2. `python -m flood_lab.risk.forward_loss`, then `python -m flood_lab.mozambique.forward_country`, then
   `python -m flood_lab.risk.forward_loss_country`.
3. `python -m flood_lab.mozambique.story_future` (in `just regen`; needs no cache), then
   `python -m flood_lab.mozambique.forward_findings`.
4. Read the new figures against the old ones and write both in the report of the rerun. The Story's headline ("The
   same house in every cell loses 7.8% … and 13.4% in 2100"), the Risk Explorer's tile and the province ranking
   will change.
5. `just serve`, then `just mozambique-report`; commit `site/mozambique/report/`.
6. `just regen`, `just ci`, `just mozambique-checks` and `node tools/smoke-mozambique-future.mjs`.
7. Remove the "biased upward" line from the pages once the new figures are in.

## 6. Until the rerun

The pages computer adds one line to the Story's loss step, the Risk Explorer's loss dataset and the Method tab:
the loss figures come from a run on ten probability ranks and are biased upward, by about a tenth at Chókwè, and
are being rerun. That line is not yet on the pages; it is the next small change there.

## 7. Not known

- Whether a denser grid meets crc-sdk's work and memory limits for the larger provinces without a finer split.
- How much the country figures move. Only Chókwè was recomputed.
- Whether the 2080 oddity is in the CRC Open release or arises on reading it. It is a question for RiskThinking,
  and it replaces the present question 6.
