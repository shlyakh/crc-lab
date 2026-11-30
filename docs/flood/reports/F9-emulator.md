# F9. Solver emulator and extended catalogue

Date: 2026-11-29 · branch `flood/f9` (from `flood/f11a`) · plan F9 steps 1–5 and the visual test ·
requirements FE1–FE6, FR5, FR8 · record `site/flood/tests/records/f9.json` · figures
`docs/flood/figures/f9/` · data `site/flood/data/f9/` (`scores.json`, `extended.json`)

**Correction, 2026-11-29 evening (CH-39):** the 5,000 further years of the 6,000-year sensitivity had a
wrong input (the analogue's rain gap); fixed and rerun, the sensitivity's EAL is $83.51 M (was $71.54 M).
The 1,000-year main result did not move. The ensemble of five was trained and scored as a comparison;
the single model stays the main set. Section "Correction and ensemble".

Tags: **[S]** source, **[I]** computed here, **[P]** placeholder or our choice. Every result below is
**[I]**. Money is 2026 USD (V-2); the dollar figures rest on the F6 main case (placeholder substation
values **[P]**).

**FE5.** The emulator is trained and tested in one neighbourhood (the 4 km square of Williamsburg and
Greenpoint) on one solver set-up (SFINCS as frozen at F3, constant loss rate 30 mm/h). No claim is made
that it transfers to another city or another model. The held-out block tests new terrain inside the
same square only.

## Result against the pass rule

| Rule (plan F9) | Result |
| --- | --- |
| CSI at 0.1 m on held-out storms of 0.6 or better (*proposed*; kept for Demo 2, CH-33) | **Pass, narrowly: 0.614** (30 storms, cells outside the held-out block), reported with the analogue reference beside it: copying the solver run of the nearest training storm scores **0.609**. Level with copying the nearest solver run; weak on new terrain (block 0.347) |
| F6 EAL with the emulator inside the solver-only bootstrap interval, or explained | **Pass.** $85.92 M (150 solver + 850 emulated years) against $88.90 M, interval $72.6–104.9 M (Nirandjan family; all four families inside) |
| Spatial-block score reported with FE5's statement | **Reported: CSI 0.347 at 0.1 m, 0.182 at 0.3 m** on the held-out storms inside the block, where no solver run is read. Much lower than outside it |
| Overrun rule | **Applied:** one model with dropout (five passes) instead of an ensemble of five. The ensemble of five was trained and scored afterwards as a comparison (section "Correction and ensemble"); the main model set is unchanged |

**Proposed for the next version** (not applied here): beat the analogue reference by a stated margin,
e.g. CSI at 0.1 m on held-out storms ≥ analogue + 0.05 (here 0.609 + 0.05 = 0.659).

The record's verdict is "passed" on these rules. Read with the reference beside it: on held-out storms,
where the solver has run nearby storms, the emulator adds nothing measurable over the nearest solver
run; where no solver run exists (the block), it is much weaker. Its use in FE4 is therefore limited to
years whose storms resemble those already run, which the 850 unrun years of realization 1 do (none lies
outside the training range of rain), and is not a substitute for the solver on new ground.

## What was built

- `src/flood_lab/emulator/dataset.py` (numpy; `python -m flood_lab.emulator.dataset [--extra]`, 30 s) —
  the dataset under `data/cache/flood/f9/dataset/` (143 MB): static channels, the solver's forcing for
  every RainyDay year, the targets of the 150 runs, the splits and the block (algorithms.md §26).
- `src/flood_lab/emulator/train.py` (PyTorch, extra `emulator`) — the U-Net that corrects the nearest
  solver run, the stratified sampler, checkpoints every 500 steps and resume from the last (§27).
  Weights, logs and configs under `data/cache/flood/f9/train/`.
- `src/flood_lab/emulator/weights.py` — the weights as a GitHub release file (CH-33):
  `docs/flood/models/f9/model.json` names the release `flood-f9-emulator-v3`, the file
  `f9-emulator-v3.pt` (17,540,550 bytes, sha256 `07776ae9e1575fad71340ba84d7e578f17626164e033a018c2060b212314a8c1`),
  beside it `config.json` (normalisation, seed, device) and `threshold.json`. `just flood-f9-weights`
  downloads it, refuses a file of another size or sha256, and installs it as training tag `release`;
  the tests use a fake download, never the network. Until the release exists the file is at
  `data/cache/flood/f9/model/f9-emulator-v3.pt` (the push of it in git broke off three times, so it
  was never committed).
- `src/flood_lab/emulator/predict.py` (PyTorch) — every year through the model, the wet threshold chosen
  on the validation storms, asset depths of every emulated year. Predictions under
  `data/cache/flood/f9/predict/eval/` (one compressed file per year). A prediction folder holds one
  model set (`model.json`); another set goes to another folder (`--out-tag`).
- `src/flood_lab/emulator/assets.py` — F4's asset-depth rules on a whole grid in 5 ms instead of 4 s,
  equal to F4's per-run files on solver runs (test).
- `src/flood_lab/emulator/evaluate.py` — scores per split, reliability, the analogue reference (§28).
- `src/flood_lab/risk/f9_extend.py` (`python -m flood_lab.risk.f9_extend`, 40 s) — F6's event-loss tables
  and figures on the extended sets (§29).
- `src/flood_lab/hazard/base.py` — `EmulatorHazard` now reads the emulated years (it raised before):
  `get("emulator").depth("cat_r0101")` gives cell-centre depth as `SolverHazard` does.
- `src/flood_lab/checks/f9_emulator.py` — figures and the record.
- Tests: `tests/flood/test_f9_dataset.py` (terrain, splits, block, targets, bilinear rain, scores, and on
  the cache the forcing equal to the solver runs'), `test_f9_assets.py`, `test_f9_extend.py`, `test_f9_weights.py`.
- `pyproject.toml`: optional extra `emulator = ["torch==2.5.1"]` (uv.lock updated); CI's
  `uv sync --group dev --extra flood --extra radar` does not install torch (checked). Recipes
  `flood-f9-data`, `flood-f9-train`, `flood-f9-predict`, `flood-f9`, `flood-f9-weights`.

## 1. Dataset (FE1, FE2)

- **Target:** `h = zsmax − zb` on the 800 × 800 cells of 5 m; both the cell-centre depth of F3 and the
  1 m asset depths of F4 follow from it with their own rules. Wet: `h ≥ 0.05 m`.
- **Inputs (20 channels):** elevation, slope, depression depth, flow accumulation, height above nearest
  drainage, roof share, sub-grid relief, standing-water flag; rain total and peak hour per cell; six storm
  scalars (square-mean total, peak 1 h and 3 h, wet hours, storm-centre offset east and north); and the
  **analogue**, by which the network corrects the nearest solver run: the solver's `h` for the training
  storm nearest in total and peak-hour rain, its flag and the two rain gaps (§27).
- **Rain** is the solver's own: for every one of the 1,000 years the parent storm is cut with the year's
  shift as CH-26 rebuilt it and put on the forcing pixels by HydroMT's nearest-pixel rule. On the 150 runs
  this equals `f4/forcing_cover` exactly (0 mm/h difference, every pixel and hour; tested). Ten years
  needed edge pixels beyond RainyDay's domain and three a pixel outside its land mask; none is a run.
- **Not used from FE1, accepted as built (CH-33):** peak 15-minute intensity (the forcing is hourly),
  imperviousness (the solver's loss is uniform), the loss rate (constant 30 mm/h in every run, CH-16).
- **Splits:** 30 test storms (every fifth by rank from the third), 15 validation storms (early stopping
  and the wet threshold only), 105 training storms. **Held-out block:** 160 × 160 cells (800 m) at the
  square's centre, the median of the nine interior blocks by cells wet in some run; no training crop
  touches it.
- Of the 150 runs, 63 wet more than 100 cells; 87 leave the square nearly dry (CH-19, the loss rate).

## 2. Training (FE6)

| | |
| --- | --- |
| Hardware | Apple M3, 16 GB, macOS 14.5; PyTorch 2.5.1 on MPS |
| Model used (v3) | U-Net, 24 filters at the top, five levels, about 4.37 M parameters, dropout 0.1 |
| Steps, batch, crop | 6,000 steps, 12 crops of 128 × 128 cells, AdamW, one-cycle learning rate 1e-3 |
| Seed | 20261128 |
| Time | **1,107 s** training (18.5 min); prediction 611 s for 1,000 years with 5 dropout passes |
| Checkpoint kept | step 4,500 (lowest validation loss, 0.1915) |

**Three versions, chosen on the validation storms only** (CSI at 0.1 m, p ≥ 0.5, last step):

| Version | Change | Validation CSI 0.1 m |
| --- | --- | --- |
| v1 | storms drawn uniformly | 0.20 (2,500 steps; flat) |
| v2 | half of each batch from the 31 training storms that wet ≥ 1% of the cells, importance-weighted so the probabilities stay unbiased | 0.40 (two members, 6,000 steps each) |
| reference | solver run of the nearest training storm, no learning | 0.68 |
| **v3** | v2 that corrects the nearest solver run (analogue input), withheld in the block and from a quarter of the training crops | **0.59** |

The reference was computed after v2, on the validation storms, and led to v3. The test storms were read
once, for the model chosen. v1 and v2 stay in `data/cache/flood/f9/train/eval_v1/` and `eval_v2/`.

**Machine.** The laptop went to sleep twice during training (`pmset` log, 00:58 and 01:20), and
10–11 GB of swap were in use; a step then took 2–3 times as long. The runs now go
under `caffeinate -s`; resume from the last checkpoint was used once (v1 at step 1,000).

## 3. Scores (FE2)

Cell-centre depth on compared cells; CSI pooled over all storms and cells of a split.

| Split | Storms | CSI 0.1 m | CSI 0.3 m | RMSE on solver-wet cells | Bias |
| --- | --- | --- | --- | --- | --- |
| **Held-out storms** (outside block) | 30 | **0.614** | **0.497** | 0.129 m | −0.035 m |
| **Held-out block, held-out storms** | 30 | **0.347** | **0.182** | 0.138 m | −0.089 m |
| Held-out block, all storms | 150 | 0.347 | 0.206 | 0.148 m | −0.099 m |
| Validation storms | 15 | 0.584 | 0.543 | 0.121 m | −0.042 m |
| Training storms (in sample) | 105 | 0.582 | 0.497 | 0.143 m | −0.058 m |
| Reference: nearest solver run, held-out storms | 30 | 0.609 | 0.500 | 0.140 m | −0.007 m |
| Reference inside the block (reads the solver runs there) | 30 | 0.682 | 0.494 | 0.083 m | +0.007 m |

- **Per storm the CSI is low:** the median over held-out storms is 0.10 at 0.1 m. Most held-out storms
  wet few cells, and there a handful of misses or false alarms decides the score; the pooled figure is
  carried by the seven held-out storms that wet more than 1% of the cells.
- **The block** is where the emulator sees no solver output, only terrain and rain; it under-predicts
  there (bias −0.09 m) and finds 43% of the cells the solver wets to 0.1 m (1,627 of 3,776). This is the honest measure of what the
  network learned from terrain; the score outside the block leans on the analogue.
- **Asset depths, held-out storms** (F4's rules on the emulated grid): buildings wet at the wall,
  CSI 0.735 at 0.05 m and 0.642 at 0.3 m; RMSE 0.141 m over pairs wet in either; 51,109 building-storm
  pairs wet in the emulator against 47,135 in the solver at 0.05 m. Substation lead depth: mean absolute
  difference 0.007 m, largest 0.14 m.

## 4. Uncertainty and calibration (FE3)

One model with five dropout passes (the overrun rule). The wet probability is close to the solver's
frequency in every tenth: expected calibration error 0.0057 on held-out storms and 0.0015 in the block
(figure `reliability`). The wet threshold chosen on the validation storms is 0.5 (CSI there 0.586; from
0.2 to 0.7 it moves by less than 0.01). The dropout spread is written per cell (`spread`) but not yet
used in any figure: it measures disagreement between passes, not the solver's error.

## 5. The event-loss table with and without the emulator (FE4)

F6's main case (dry threshold 0.05 m, BD-1 to BD-5, CRC's impacts, mid values), portfolio of buildings
and valued substations. The solver set summed again equals F6's EAL to $0.00 in every family.

| Set (Nirandjan family) | Years | EAL | 1 in 100, CRC VaR | CVaR 99% | Buildings left out |
| --- | --- | --- | --- | --- | --- |
| Solver runs only (F6) | 150 runs, M = 1,000 | **$88.90 M** | $2,299.7 M | $3,076.3 M | 488 |
| **Extended:** 150 solver + 850 emulated | 1,000 | **$85.92 M** | $2,299.7 M | $3,076.3 M | 504 |
| Emulator only | 1,000 | $76.75 M | $2,217.5 M | $2,776.8 M | 495 |
| Emulator on the 150 run years, F4 weights | 150 | $75.44 M | $2,217.5 M | $2,776.8 M | 490 |

- **Bootstrap (FR8),** 5–95%, 1,000 resamples, seed 20261128: solver $72.6–104.9 M; extended
  $67.9–106.3 M (run years and emulated years resampled as two strata; the emulator's own error is not
  in it). All four families of the extended set lie inside the solver's interval.
- **What the emulator changes.** The extended EAL is 3.4% below the solver's. The like-for-like
  comparison (emulator on the 150 run years with their weights) is 15% below: the emulator under-predicts
  loss by 18% on the training storms and 20% on the validation storms, and over-predicts by 1.4% on the
  30 held-out storms ($15.58 M against $15.35 M of weighted loss per year). In the extended set only
  the 850 unrun years are emulated, and most of them are small storms (strata T2 and T3), so the
  under-prediction reaches the EAL weakened.
- **The tail does not move.** The 30 years of largest rainfall (stratum T1) are solver runs in both sets,
  and the 1-in-100 VaR and CVaR 99% of the extended set equal the solver's. The emulator replaces the
  stratum weights of T2 and T3 by each year's own depths.
- **16 more buildings fail** in the extended set (504 against 488 left out): emulated years wet some
  buildings with no curve (A-12) or with a BD rule failure that the solver never wet. On the **fixed
  building set** (the buildings not left out of the solver-only set stay in: 17,256 of 17,744, of which the 16,827 with a curve enter the sums; their 30 failed
  year-cases count as no loss) the EAL is the same to the cent, $85.92 M: those buildings have no
  computable loss in any year, so leaving them out changes no sum.

### More synthetic years

RainyDay was run again on the F4 storm catalogue (`CREATECATALOG` false, five realizations, same
parameters; 65 s), giving 5,000 new years: its draw differs from F4's realization (0 of 1,000 years
equal) although RainyDay seeds with 0. Their rain matches F4's in the body (median total 31–32 mm
against 31.1) but the rarest years are wetter: **28 of the 5,000 years exceed the largest training storm**
in total or peak-hour rain (0.56%), against none of F4's unrun years. In those years the emulator
extrapolates, and they are among the rarest years of any set that includes them.

All 5,000 went through the model with five dropout passes and joined the extended set: 150 solver runs
and 5,850 emulated years, each weight 1/6,000. **A labelled sensitivity only (CH-33); the main result is
the 1,000-year set above.** The figures below are those **after the correction of 2026-11-29** (CH-39,
section "Correction and ensemble" below); the first version of this report gave the defective figures,
shown here beside them.

| Set (Nirandjan family) | Years | EAL | 1 in 100, CRC VaR | CVaR 99% | 1 in 500, tools | Buildings left out |
| --- | --- | --- | --- | --- | --- | --- |
| Solver runs only (F6) | 150 runs, M = 1,000 | $88.90 M | $2,299.7 M | $3,076.3 M | $3,771.0 M | 488 |
| 150 solver + 5,850 emulated, F6's failure rule | 6,000 | **$83.51 M** (was $71.54 M) | $2,383.3 M (was $1,950.1 M) | $3,773.1 M (was $3,010.1 M) | $4,712.2 M (was $3,880.0 M) | 660 (was 781) |
| 150 solver + 5,850 emulated, **fixed building set** | 6,000 | **$83.51 M** (was $71.54 M) | $2,383.3 M | $3,773.1 M | $4,712.2 M | 488 |

- **On the fixed building set the EAL is $83.51 M, the same to the cent as under F6's rule**, and
  **inside the solver-only interval** ($72.6–104.9 M); its own bootstrap (three strata) is $74.6–93.7 M
  (was $64.0–79.4 M). On the fixed set 1,669 failed year-cases count as no loss (was 1,646); the 172
  further buildings that F6's rule drops (660 against 488) have no computable loss in any year.
- **The fall from the solver's EAL is now 6%** ($83.51 M against $88.90 M), against 3.4% for the
  1,000-year set. Before the correction it was 20%, and the first version of this report put it down to
  the emulator's like-for-like under-prediction (−15%) spread over 5,850 years: that reading is withdrawn;
  most of the fall was the defect.
- **28 of the 5,000 new years lie outside the training range** of rain (unchanged: it depends on rain
  only). **The tail lies above the solver's from about 1 in 100 years** (figure `exceedance`): the
  1-in-100 VaR is $2,383 M against $2,300 M, the 1-in-500 $4,712 M against $3,771 M. Those years lie there,
  and the emulator extrapolates in them.
- Not used for the pass rule, which is read on the 1,000-year set.

## 6. Hazard source (step 5)

`hazard.base.EmulatorHazard` (`get("emulator")`) lists the emulated years and returns the cell-centre
depth of one as `SolverHazard` does for a run, with a record naming the input and FE5. It reads numpy
files only; making them needs PyTorch.

## Limits

- One neighbourhood, one solver set-up (FE5). The block score (0.35) is the measure of transfer to new
  terrain, and it is weak.
- The emulator corrects the nearest solver run; outside the block it is level with copying that run at
  0.1 m and 0.3 m, and its depths are lower (bias −0.035 m).
- 105 training storms, of which 31 wet more than 1% of the square.
- The main set is one model (overrun rule); the dropout spread is not a calibrated error of depth. The
  ensemble of five (a comparison, below) gives a member band, which is disagreement between members, not
  the solver's error either.
- The emulated years carry the emulator's error, which no interval here holds.
- Like for like it under-predicts loss by 15% (the ensemble of five by 27%). The 6,000-year sensitivity
  is 6% below the solver's EAL after the correction of 2026-11-29.
- Rain is hourly: no 15-minute intensity.

## Decisions taken (Yuri, 2026-11-29; CH-33 in `docs/flood/changes.md`)

1. **Pass rule** kept for Demo 2 with the analogue reference beside it; "beat the analogue by a stated
   margin (e.g. +0.05)" proposed for the next version.
2. **Analogue input kept**; described as "corrects the nearest solver run".
3. **The 1,000-year extended set is the main result**; the 6,000-year set is a labelled sensitivity, on
   F6's rule and on the fixed building set, with its 28 out-of-range years stated.
4. **FE1 inputs** accepted as built.
5. **Weights** as a GitHub release file (below; created by Yuri, not by this stage).
6. **Ensemble of five** unattended on Monday night, 2026-11-30 (below).
7. **PyTorch** as the optional extra `emulator`.

## The release of the weights (to run; not run here)

From the main checkout, after flood/f9 is pushed:

```
gh release create flood-f9-emulator-v3 \
  /Users/yuri/work/crc/crc-lab/data/cache/flood/f9/model/f9-emulator-v3.pt \
  --repo shlyakh/crc-lab --target flood/f9 --prerelease \
  --title "Flood lab F9 emulator v3 weights" \
  --notes "PyTorch state dict of the F9 solver emulator v3 (U-Net that corrects the nearest solver run), step 4,500 of 6,000, trained 2026-11-29 on Apple M3 (MPS), torch 2.5.1, seed 20261128. 17,540,550 bytes, sha256 07776ae9e1575fad71340ba84d7e578f17626164e033a018c2060b212314a8c1. Config and threshold: docs/flood/models/f9/. Trained and tested in one neighbourhood; no claim that it transfers to another city or model (FE5)."
```

Then `just flood-f9-weights` on any machine fetches it, checks size and sha256, and installs it.

## Correction and ensemble (2026-11-29, evening; branch `flood/f9-ens`)

### The defect in the further years' inputs, and its fix (CH-39)

Found by the F8 build on 2026-11-29 and verified here. In `emulator.predict.run --extra`, which predicts
the 5,000 further RainyDay years, `train.Data.inputs` computed the analogue's two rain gaps as this
year's square-mean total and peak-hour rain less **row "analogue's rank − 1" of the extra years' own
scalars** (the run replaces `Data.scalars` by theirs), instead of less the analogue training storm's rain.

- **Channels:** the two gap channels (inputs 18 and 19 of 20), on every cell outside the held-out block
  (inside it the analogue is withheld and the gaps are 0). The analogue's choice, its depth and flag, and
  every other channel were right.
- **Years:** all 5,000 further years (`x<r>_r<rank>`), predicted at 02:55–03:47 on 2026-11-29 with the code
  of commit 943889b. Not the 1,000 catalogue years: there `Data.scalars` is the catalogue's, and the old
  and the fixed formula give bit-identical inputs for all 1,000 (test `test_main_years_inputs_unchanged_by_the_fix`).
- **Size,** in units of the training storms' spread (23.2 mm total, 13.6 mm peak hour): total-rain gap
  wrong by a median 0.03 (largest 2.07; above 0.5 in 128 years), peak-hour gap by a median 0.27 (largest
  2.44; above 0.5 in 1,122 years, above 1 in 393). The total gap was nearly right by chance: realization
  1's years are sorted by box total, so the row read was a year of similar total.
- **Fix:** the analogue's rain is taken from the training pool built at load time
  (`Data.pool_sc`), never from `Data.scalars`. Test `test_gap_channels_of_an_extra_year_use_the_training_storms_rain`
  builds the expected gap independently and fails on the old code; on the cache every one of the 5,000
  years is checked the same way.
- **Rerun with the single model** (v3, five dropout passes, as before): the 5,000 years, `extended.json`,
  figures, record. **The 1,000-year result did not move** (every EAL of `solver`, `extended`,
  `emulator_all`, `emulator_on_runs` and `extended_fixed_buildings` equal to the cent; the predictions of
  those years were not redone). Drawing the five dropout passes again for all 1,000 years moves the
  extended EAL by $0.02 M ($85.94 M against $85.92 M), so the change below is the fix, not the draw.

| 6,000-year sensitivity, Nirandjan family | Before (defective) | After the fix |
| --- | --- | --- |
| EAL, F6's failure rule | $71.54 M | **$83.51 M** |
| EAL, fixed building set | $71.54 M | **$83.51 M** |
| Bootstrap 5–95%, fixed set | $64.0–79.4 M | $74.6–93.7 M |
| Inside the solver-only interval ($72.6–104.9 M) | no (by $1.1 M) | **yes** |
| 1 in 100, CRC VaR / CVaR 99% | $1,950.1 M / $3,010.1 M | $2,383.3 M / $3,773.1 M |
| 1 in 500, tools | $3,880.0 M | $4,712.2 M |
| Buildings left out under F6's rule | 781 | 660 |

The other families move alike (high $72.40 → $84.54 M, Williams minimum $71.84 → $83.87 M, Bor
$71.47 → $83.43 M). **F8** read these years for its `more_years` sensitivity; it was rerun in this branch
(`triggers.years`, `triggers.run`, record f8): its 6,000-year payment frequencies are now (a) 3.3%,
(b) 2.8%, (c) 3.0%, (d) 3.9% (were 3.3, 3.0, 2.6, 3.9%); nothing else in F8 changed. F8's emulated real
days never used this code path (they are appended after the catalogue rows) and are unchanged.

### The ensemble of five

Members 0–4 (seeds 20261128 to 20261132; member 0 is the v3 model above), each the checkpoint of lowest
validation loss (steps 4,500, 5,500, 3,500, 3,500, 6,000). Prediction `f9/predict/eval-ens5/`: no dropout,
wet probability the mean of the five, wet threshold chosen on the validation storms 0.55. Each member was
also run alone on the 1,000 catalogue years (`eval-ens5-m0` … `m4`, one pass each) to give a **member
band** (lowest and highest of the five). Record `f9`, `numbers.model_sets`; figure `model_sets`.

| Held-out storms / block | Single model, 5 dropout passes (main) | Ensemble of five | Members alone (band) | Analogue reference |
| --- | --- | --- | --- | --- |
| CSI 0.1 m, held-out storms | 0.614 | **0.638** | 0.581–0.620 | 0.609 |
| CSI 0.3 m, held-out storms | 0.497 | 0.500 | 0.350–0.540 | 0.500 |
| CSI 0.1 m, held-out block | 0.347 | **0.357** | 0.315–0.402 | 0.682 (reads the solver runs there) |
| CSI 0.3 m, held-out block | 0.182 | 0.168 | 0.074–0.293 | 0.494 |
| RMSE on solver-wet cells / bias, held-out storms | 0.129 m / −0.035 m | 0.130 m / −0.036 m | | 0.140 m / −0.007 m |
| Expected calibration error, held-out storms / block | 0.0057 / 0.0015 | 0.0088 / 0.0034 | | |

| Event-loss table, Nirandjan family | Single model (main) | Ensemble of five | Members alone (band) |
| --- | --- | --- | --- |
| Extended EAL, 1,000 years (solver $88.90 M, interval $72.6–104.9 M) | $85.92 M (inside) | $83.02 M (inside; all four families inside) | $82.97–85.97 M |
| Bootstrap of the extended set | $67.9–106.3 M | $65.2–102.9 M | |
| Emulator on the 150 run years (like for like) | $75.44 M (−15%) | $65.25 M (−27%) | |
| Held-out storms, weighted loss per year (solver $15.35 M) | $15.58 M (+1.4%) | $14.25 M (−7.2%) | |
| 6,000-year sensitivity, fixed building set | $83.51 M | $74.83 M ($66.4–84.3 M) | |

**Pass rule (CH-33, unchanged):** the ensemble passes (0.638 ≥ 0.6, held-out storms) and its extended
EAL lies inside the solver interval in every family; beside the analogue reference it is +0.03 at 0.1 m,
short of the +0.05 margin proposed for the next version, and level at 0.3 m.

**Recommendation (accepted by Yuri, 2026-11-30, CH-40; the record's main set is unchanged, `eval`).** Keep the single model as
the main set for Demo 2 and show the ensemble's member band as the uncertainty beside it. Reasons:
(1) the ensemble's gains at 0.1 m (+0.024 on held-out storms, +0.010 in the block) are smaller than the
spread between its own members (0.581–0.620 and 0.315–0.402), and at 0.3 m it is level on held-out
storms and lower in the block (0.168 against 0.182), so it is not better on both the held-out storms and
the block at both depths; (2) its probabilities are less well calibrated (ECE 0.0088 against 0.0057);
(3) it under-predicts loss more, like for like −27% against −15%, and on the held-out storms −7% against
+1%, which lowers the extended EAL by $2.9 M and the 6,000-year one by $8.7 M; (4) neither beats the
analogue by the proposed margin, so neither changes what the emulator can be used for. What the ensemble
adds is a measured band: the five members alone give extended EALs of $82.97–85.97 M, a spread of
$3.0 M (3.5% of the EAL) that the single model's dropout passes do not provide.

**Machine.** Training the five members in one process slowed it about 25-fold over its lifetime (500
steps went from about 2 min to 51 min, 16–19 GB of swap in use); the coordinator restarted member 4 from
its step-5,000 checkpoint in a fresh process, which did the last 1,000 steps in 4 min. The cause was not
found (a leak that grows with the process's lifetime is suspected); the training seconds in the record
include the slow hours. The predictions therefore run in chunks of 400 new years per process
(`predict --max-new`, exit code 3 until every year is done), about 300 s per chunk throughout.

```
just flood-f9-predict eval 5 eval 0     # the single model again (member 0), beside the ensemble
just flood-f9-predict eval-ens5 0       # the ensemble of five, no dropout, 6,000 years
just flood-f9 eval-ens5                 # its tables (cache f9/extend/eval-ens5/); the record keeps eval as main
uv run --extra flood python -m flood_lab.page
```

The members alone: `python -m flood_lab.emulator.predict --tag eval --out-tag eval-ens5-m<k>
--dropout-samples 0 --members <k>` and `python -m flood_lab.risk.f9_extend --tag eval-ens5-m<k>`. The
record's main set is `risk.f9_extend.MAIN_TAG`; every other set with tables under `f9/extend/` is
reported beside it.

## Recipes and dependency

PyTorch is the optional extra `emulator = ["torch==2.5.1"]` in `pyproject.toml` (torch 2.15.0, the newest
on 2026-11-28, aborts in the backward pass on MPS under macOS 14:
`-[MPSNDArray arrayViewWithShape:strides:]: unrecognized selector`); `uv.lock` updated. The recipes use
`--extra flood --extra emulator`; matplotlib as for F6 (`--with matplotlib`). `caffeinate` is macOS only.

## Disk

Cache `data/cache/flood/f9/`: dataset 150 MB, training 267 MB (three versions, checkpoints and logs),
predictions 807 MB (6,000 years, one compressed file each), RainyDay rerun 99 MB (the catalogue is
linked, not copied). The probe predictions of v1 were deleted. Free space stayed above 26 GB.

2026-11-29 evening: the five members' training folder is 334 MB; predictions 2.2 GB in all (single
model 800 MB, ensemble 973 MB, the five members alone 530 MB); the comparison tables under `f9/extend/`
under 1 MB. The defective 5,000 years (672 MB) and the dropout redraw (134 MB) were deleted once
superseded. Free space stayed above 36 GB.

## Models and tokens

| Task | Model | Tokens |
| --- | --- | --- |
| Whole stage (design, code, training, evaluation, report) | Opus 5.5 (this agent) | not available to the agent |
| Correction (CH-39) and the ensemble of five, 2026-11-29 evening | Opus 5.5 (one agent; member 4's restart by the coordinator) | not available to the agent |
