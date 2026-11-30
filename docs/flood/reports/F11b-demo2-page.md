# F11b. The Demo 2 page, first draft

Date: 2026-11-29 · branch `flood/demo2-page` (from `main` at 159b9f1) · demo plan §1 and §8,
demo status §3 · page `site/flood/triggers/` · data `site/flood/data/page2.json` (`just flood-page2`,
`python -m flood_lab.page2`) · smoke `tools/smoke-flood2.mjs` · tests `tests/flood/test_f11b_page2.py`

The page is for Friday 2026-12-04: a link read cold, with no presenter, on geospatial machine learning
for parametric flood insurance. It says DRAFT. No company is named as an audience and no person of the
lab is named (the generator refuses to write a file that does).

## How it is built

- **Pattern of the Demo 1 page.** `flood_lab.page2` writes `site/flood/data/page2.json` from committed
  files only: the records `f5`, `f8`, `f9`; F8's `site/flood/data/f8/results.json` (and
  `years_solver.csv`, `sensors_synthetic.csv` for two counts); F9's `scores.json` and `extended.json`;
  the facts file `nyc-parametric-pilot`; the "Limits" sections of the F8 and F9 reports; §5 of
  `docs/research/parametric-insurance-prior-art.md`. Sentences are assembled from the numbers they
  state; no number is typed in the HTML or JS. Rounding in sentences is half-up on the number as
  written (0.6085 reads 0.609, as in CH-33); the page's JS rounds the same way.
- **Shared helpers.** The chart and format helpers of `site/flood/flood.js` moved to
  `site/flood/charts.js` (an ES module both pages import); `plot` gained square dots and a dot radius.
  The Demo 1 page is otherwise unchanged: it has no link to this page (removed at the coordinator's
  word, 2026-11-29: Demo 1 is on Tuesday and this page is unreviewed). Its tests and smoke pass.
- **Figures.** Four charts are drawn live with the shared `plot` (storm scatter, calibration, payout
  frequency, the day against its triggers); section 6 shows the check records as cards. Two
  figures that exist only as PNGs (F9's six held-out storms; F8's day-by-source strip) are shown from the test gallery's copies
  (`../tests/figures/...`), which `check_site` already holds equal to their originals; `page2.build`
  fails if the record no longer names the figure or the copy is missing. No copy step of its own was
  needed, so nothing from `flood/demo1-assets` is used.
- **Currency.** `flood_lab.check_site` (run by `tools/ci.sh`) now also fails when a Demo 2 page file is
  missing or `page2.json` differs from what the generator writes. `just regen` runs `flood_lab.page2`.
  F9's ensemble and the fix of the extra years (branch `flood/f9-ens`, 7856395) are merged in
  (second pass, below).

## What each section shows

| Section | Figure | Beside it | Source |
| --- | --- | --- | --- |
| Opening | none | three sentences and the one-line result | generated from the sections |
| 1 The storm | modelled against observed depth: Ida's 11 marks (5 flagged, grey), the 5 sensors that recorded 2023-09-29 | errors as tiles (marks 0.21 m RMSE, unflagged 0.18 m, sensors 0.19 m; the published model's 0.20 m after calibration) | record `f5` |
| 2 The emulator | F9 `storms.png` (solver, emulator, difference; six held-out storms) | tiles: CSI 0.614 against 0.609 for copying the nearest solver run; block 0.347; training 18.4 min on Apple M3; 10.2 min to fill 850 years; EAL solver against extended set with intervals. Live calibration plot (ECE). Score table (held-out storms, block, validation) with the reference beside. FE5 statement as the caption's limit. 6,000-year sensitivity: one line, "being recomputed", no number | `scores.json`, `extended.json`, record `f9` |
| 3 Pricing a trigger | share of years each index pays, with intervals: solver runs (main), the emulator on the 150 run years, the 1,000-year set | triggers at the 25-year level with intervals and the extended set's triggers; money-weighted basis risk (paid/unpaid shares, false-negative rate, coverage ratio, shortfall, overpayment, pure premium, underpaid share); fixed schedule against the fitted expectile cover (out of sample); the eight placeholder scales listed, each named "placeholder scale" | `results.json` |
| 4 One real storm | each index on 2023-09-29 as a multiple of its trigger (log): main case, nearest solver run, emulator on AORC and on MRMS, (d) on MRMS, the exhaustion point | table: value, trigger, paid, share of the limit; the pilot as its sponsors and the press reported it (Swiss Re, EDF; THE CITY with its reporter named; Claims Journal), and what is not public | `results.json`, record `f8` (rain-source check), facts `nyc-parametric-pilot` |
| 5 Noisy labels | F8 `strip_2016_2025.png` (each source, fused probability, paid days) | per-source sensitivity and specificity with intervals (Groundsource's specificity "not identifiable"); precision, recall and PR-AUC per index with days and flood days; FT8 statement; the four "no published precedent found" lines, stated as a search result | `results.json`, record `f8`, prior-art §5 |
| 6 How it was checked | the three records behind the page as cards with each check's verdict | gallery link; 22 records and 38 sources | gallery |
| Limits | | the F9 report's 7 limits and the F8 report's 9, as written there (requirement IDs dropped) | reports |

The opening as generated:

> This draft shows a neural flood model built and tested for one Brooklyn neighbourhood (Williamsburg
> and Greenpoint) and tied to the payout of a parametric flood cover. A hydrodynamic solver ran 150
> synthetic storm years and two real storms; a U-Net trained on those runs gives the other 850 years of
> a 1,000-year set their own depth maps; four trigger indices are priced on both and scored against
> flood days labelled from five noisy sources. Each section has one figure and two sentences; every
> number is read from the lab's committed check records and data files, and each figure states its
> limit.
>
> **Result:** on held-out storms the emulator is level with copying the nearest solver run (critical
> success index 0.614 against 0.609); triggers set on the solver runs pay in 3.9% to 4.0% of years; on
> 2023-09-29, 3 of 4 indices would have paid, and the rain index (unpaid) turns on which rain record
> the contract names.

## What is not built, and why

- **No storm player** (as asked).
- **The 10-year sensitivity, and the 1-of-12 sensor rule** are left
  to the report and the gallery, to keep one main case per figure.
- **Insured framings** (`F8-insured-framings.md`) are not on the page: the main case (limit = the
  modelled 1-in-100 portfolio loss, a placeholder scale) is shown, and the framing is open (below).
- **Phone reading.** No sideways page scroll at 390 px. The wide tables scroll inside their own box,
  and the two PNG figures are small on a phone; each links to its full-size image.

## Second pass: the corrected F9 figures and the ensemble (2026-11-29)

`origin/flood/f9-ens` (7856395) merged without conflict; the generated files were regenerated, not
hand-merged.

- **The 6,000-year sensitivity is drawn** (`page2.MORE_YEARS_FIXED = True`; `build` fails unless the f9
  record states the correction, CH-39). In section 2 a sensitivity line gives its expected annual loss on
  the fixed building set with its bootstrap interval and whether it lies inside the solver runs'
  interval ($83.51 M, $74.6 M to $93.7 M, inside $72.6 M to $104.9 M), and says that an earlier figure was
  withdrawn for an input defect (CH-39) and that the 1,000-year result did not change. In section 3 its
  payment frequencies are a fourth, grey series ((a) 3.3%, (b) 2.8%, (c) 3.0%, (d) 3.9%), labelled a
  sensitivity. All read from `extended.json`, `results.json` and the f9 record.
- **Model uncertainty in section 2:** a live chart of CSI at 0.1 m on held-out storms and on the
  held-out block: the main single model, the band of the five members run alone (lowest to highest),
  the ensemble as a comparison and the analogue reference; and a table that adds the 1,000-year
  expected annual loss (main $85.9 M; members $83.0–86.0 M; ensemble $83.0 M; solver runs $88.9 M with
  its interval). The single model stays main and the table says the ensemble is "not the main model;
  open choice". From the f9 record's `numbers.model_sets`.
- **Seen in the data, for Yuri:** (1) the ensemble's CSI on held-out storms (0.638) lies above its
  highest member (0.620); expected of an average of members, but it means the band does not bracket the
  ensemble. (2) The ensemble's like-for-like loss is 27% below the solver's against 15% for the single
  model, so its 1,000-year EAL is lower ($83.0 M) although its CSI is higher. (3) F8's 6,000-year
  frequency for (b) moved from 3.0% to 2.8% and (c) from 2.6% to 3.0%; (a) and (d) are unchanged.

## Decisions for Yuri

1. **Which insured framing the page leads with** (`F8-insured-framings.md`): (1) a community recovery
   fund, the New York pilot's form, index (a); (2) a city emergency-response cover, Fremont's form,
   index (b); (3) an owner's or utility's loss cover on the lab's loss table, index (a) or (d). The page
   shows F8's main case, which is closest to (3), and names no framing.
2. **Which rain product index (d) reads** (AORC, on which the trigger and the catalogue rest, or MRMS
   radar). On 2023-09-29 it decides whether (d) pays (36.6 against 50.2 mm against a 39.5 mm trigger).
   The page shows AORC as the main case and MRMS beside it, and states the choice as open.
3. **Names on a public page.** The pilot's press report is cited with its reporter (THE CITY, Samantha
   Maldonado), as asked; the programme manager quoted in that article is not named. Papers are cited
   by author (e.g. Kasaei et al. 2025 in section 1). Both follow "no person of the lab named"; confirm
   that outside authors and reporters may be named.
4. **Main model set** (F9's recommendation: keep the single model; the page shows it so).
5. **The held-out block's reference** (0.682) is printed with the note "not a fair reference: the
   emulator sees no solver output there". Keep it, or drop the column for the block row?
6. **Expected annual loss tiles in section 2** ($88.9 M solver, $85.9 M with the emulator's years):
   keep as "what the emulator changes in money", or leave loss to the Demo 1 page?
7. **Link from the Demo 1 page:** none for now; add one after Demo 2 is reviewed?

## Checks

- `tools/smoke-flood2.mjs`: 38 checks pass (34 of the first pass, 4 for the second) (six sections in order, each with two sentences, a figure
  and a caption that states a limit; DRAFT; every element that shows a placeholder scale names it in
  words; the dots drawn equal `page2.json` for the storm scatter, the calibration bins, the payout
  frequencies and the day's indices; paid/unpaid per index; no person of the lab named; no sideways
  scroll at 390 px; no console messages).
- `tools/smoke-flood.mjs` (Demo 1): all 51 checks pass after the merge of main (6b8ad3c) and the move of
  the helpers.
- `tests/flood/test_f11b_page2.py`: 11 tests.
- `tools/ci.sh` ends in "ci: all checks passed".

## Models and tokens

| Task | Model | Tokens |
| --- | --- | --- |
| Whole stage: reading F5/F8/F9, generator, page, smoke test, screenshots, report | Opus 5.5 (one agent, no subagents) | not available to the session |
