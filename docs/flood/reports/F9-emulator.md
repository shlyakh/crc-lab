# F9. Solver emulator and extended catalogue

Date: 2026-11-29 · branch `flood/f9` (from `flood/f11a`) · plan F9 steps 1–5 and the visual test ·
requirements FE1–FE6, FR5, FR8 · record `site/flood/tests/records/f9.json` · figures
`docs/flood/figures/f9/` · data `site/flood/data/f9/` (`scores.json`, `extended.json`)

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
| CSI at 0.1 m on held-out storms of 0.6 or better (*proposed*) | **Pass, narrowly: 0.614** (30 storms, cells outside the held-out block). A reference with no learning, the solver run of the nearest training storm by rain, scores **0.609** on the same cells: the emulator is level with it, not better (below) |
| F6 EAL with the emulator inside the solver-only bootstrap interval, or explained | **Pass.** $85.92 M (150 solver + 850 emulated years) against $88.90 M, interval $72.6–104.9 M (Nirandjan family; all four families inside) |
| Spatial-block score reported with FE5's statement | **Reported: CSI 0.347 at 0.1 m, 0.182 at 0.3 m** on the held-out storms inside the block, where no solver run is read. Much lower than outside it |
| Overrun rule | **Applied:** one model with dropout (five passes) instead of an ensemble of five |

The record's verdict is "passed" on these rules. Read with the reference beside it: on held-out storms,
where the solver has run nearby storms, the emulator adds nothing measurable over the nearest solver
run; where no solver run exists (the block), it is much weaker. Its use in FE4 is therefore limited to
years whose storms resemble those already run, which the 850 unrun years of realization 1 do (none lies
outside the training range of rain), and is not a substitute for the solver on new ground.

## What was built

- `src/flood_lab/emulator/dataset.py` (numpy; `python -m flood_lab.emulator.dataset [--extra]`, 30 s) —
  the dataset under `data/cache/flood/f9/dataset/` (143 MB): static channels, the solver's forcing for
  every RainyDay year, the targets of the 150 runs, the splits and the block (algorithms.md §26).
- `src/flood_lab/emulator/train.py` (PyTorch) — the U-Net, the stratified sampler, checkpoints every 500
  steps and resume from the last (§27). Weights, logs and configs under `data/cache/flood/f9/train/`;
  the model used (`f9-emulator-v3.pt`, 17.5 MB, sha256 `07776ae9…`) is in
  `data/cache/flood/f9/model/`, and its `config.json` (normalisation, seed, device) and `threshold.json`
  are committed in `docs/flood/models/f9/`. The weights were committed first, but three pushes of
  that commit broke off (`send disconnect: Broken pipe`), so they were taken out of the unpushed
  commits and stay in the cache.
- `src/flood_lab/emulator/predict.py` (PyTorch) — every year through the model, the wet threshold chosen
  on the validation storms, asset depths of every emulated year. Predictions under
  `data/cache/flood/f9/predict/eval/` (one compressed file per year).
- `src/flood_lab/emulator/assets.py` — F4's asset-depth rules on a whole grid in 5 ms instead of 4 s,
  equal to F4's per-run files on solver runs (test).
- `src/flood_lab/emulator/evaluate.py` — scores per split, reliability, the analogue reference (§28).
- `src/flood_lab/risk/f9_extend.py` (`python -m flood_lab.risk.f9_extend`, 40 s) — F6's event-loss tables
  and figures on the extended sets (§29).
- `src/flood_lab/hazard/base.py` — `EmulatorHazard` now reads the emulated years (it raised before):
  `get("emulator").depth("cat_r0101")` gives cell-centre depth as `SolverHazard` does.
- `src/flood_lab/checks/f9_emulator.py` — figures and the record.
- Tests: `tests/flood/test_f9_dataset.py` (terrain, splits, block, targets, bilinear rain, scores, and on
  the cache the forcing equal to the solver runs'), `test_f9_assets.py`, `test_f9_extend.py`.

## 1. Dataset (FE1, FE2)

- **Target:** `h = zsmax − zb` on the 800 × 800 cells of 5 m; both the cell-centre depth of F3 and the
  1 m asset depths of F4 follow from it with their own rules. Wet: `h ≥ 0.05 m`.
- **Inputs (20 channels):** elevation, slope, depression depth, flow accumulation, height above nearest
  drainage, roof share, sub-grid relief, standing-water flag; rain total and peak hour per cell; six storm
  scalars (square-mean total, peak 1 h and 3 h, wet hours, storm-centre offset east and north); and the
  **analogue**: the solver's `h` for the training storm nearest in total and peak-hour rain, its flag and
  the two rain gaps (§27).
- **Rain** is the solver's own: for every one of the 1,000 years the parent storm is cut with the year's
  shift as CH-26 rebuilt it and put on the forcing pixels by HydroMT's nearest-pixel rule. On the 150 runs
  this equals `f4/forcing_cover` exactly (0 mm/h difference, every pixel and hour; tested). Ten years
  needed edge pixels beyond RainyDay's domain and three a pixel outside its land mask; none is a run.
- **Not used from FE1:** peak 15-minute intensity (AORC and RainyDay are hourly), imperviousness (no
  land-cover source in the lab; the solver's loss is uniform), the constant loss rate (the same in every
  run). For Yuri: accept, or name a land-cover source for a later stage.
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
| **v3** | v2 plus the analogue as input, withheld in the block and from a quarter of the training crops | **0.59** |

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
  buildings with no curve (A-12) or with a BD rule failure that the solver never wet.

### More synthetic years

RainyDay was run again on the F4 storm catalogue (`CREATECATALOG` false, five realizations, same
parameters; 65 s), giving 5,000 new years: its draw differs from F4's realization (0 of 1,000 years
equal) although RainyDay seeds with 0. Their rain matches F4's in the body (median total 31–32 mm
against 31.1) but the rarest years are wetter: **28 of the 5,000 years exceed the largest training storm**
in total or peak-hour rain (0.56%), against none of F4's unrun years. In those years the emulator
extrapolates, and they are among the rarest years of any set that includes them.

All 5,000 went through the model (3,110 s with five dropout passes) and joined the extended set:
150 solver runs and 5,850 emulated years, each weight 1/6,000.

| Set (Nirandjan family) | Years | EAL | 1 in 100, CRC VaR | CVaR 99% | 1 in 500, tools | Buildings left out |
| --- | --- | --- | --- | --- | --- | --- |
| Solver runs only (F6) | 150 runs, M = 1,000 | $88.90 M | $2,299.7 M | $3,076.3 M | $3,771.0 M | 488 |
| 150 solver + 5,850 emulated | 6,000 | **$71.54 M** | $1,950.1 M | $3,010.1 M | $3,880.0 M | 781 |

- **The EAL falls outside the solver's interval** ($72.6–104.9 M), by $1.1 M; its own bootstrap (three
  strata) is $64.0–79.4 M. Two causes, neither a property of the storms: the emulator under-predicts
  loss (−15% like for like, above), and now carries 5,850 of 6,000 years instead of 850 of 1,000; and
  **293 more buildings are left out of every sum** (781 against 488), since a building without a curve
  (A-12) or with a failed BD rule is dropped once any year wets it, and more years wet more of them. The
  two cannot be separated in this table; F6's rule for such buildings (question 5 of the F6 report)
  decides how much of the fall is the second cause.
- **The tail rises beyond 1 in 500** (figure `exceedance`): the years exceeding the training range lie
  there, and the emulator extrapolates in them.
- Not used for the pass rule, which is read on the 1,000-year set. Whether to report the 6,000-year set
  is decision 3.

## 6. Hazard source (step 5)

`hazard.base.EmulatorHazard` (`get("emulator")`) lists the emulated years and returns the cell-centre
depth of one as `SolverHazard` does for a run, with a record naming the input and FE5. It reads numpy
files only; making them needs PyTorch.

## Limits

- One neighbourhood, one solver set-up (FE5). The block score (0.35) is the measure of transfer to new
  terrain, and it is weak.
- The emulator's skill outside the block rests on the analogue; it is level with the nearest solver run
  at 0.1 m and 0.3 m, and its depths are lower (bias −0.035 m).
- 105 training storms, of which 31 wet more than 1% of the square.
- No ensemble (overrun rule); the dropout spread is not a calibrated error of depth.
- The emulated years carry the emulator's error, which no interval here holds.
- More years leave more buildings out of the sums (F6's failure rule), which lowers EAL by itself.
- Rain is hourly: no 15-minute intensity.

## Decisions for Yuri

1. **Accept the pass with the reference beside it?** CSI 0.614 meets the proposed 0.6, but the nearest
   solver run gives 0.609 with no learning. A stricter rule would be "better than the analogue by a
   stated margin" or a rule on the block.
2. **The analogue input (v3).** It makes the emulator depend on solver runs of similar storms; without it
   (v2) validation CSI was 0.40. Keep it, or ask for the network alone?
3. **Use of emulated years.** Only for the unrun years of realization 1 (the extended set, inside the
   interval), or also the 5,000 further years (EAL $71.5 M, outside it, with 293 more buildings left
   out and 28 storms beyond the training range)?
4. **FE1 inputs not used** (15-minute intensity, imperviousness, loss rate): accept.
5. **Weights:** the model (17.5 MB) is in the cache only, since the push of it failed three times; put it
   in git (or Git LFS, or a release asset) if the page or a second machine needs it.
6. **Ensemble:** five members of v3 take about 95 min of training on this laptop; worth doing before
   Demo 2?

## Recipe and dependency lines (not edited here)

PyTorch is not in the project environment and was used through `uv run --with torch==2.5.1` only
(torch 2.15.0, the newest, aborts in the backward pass on MPS under macOS 14:
`-[MPSNDArray arrayViewWithShape:strides:]: unrecognized selector`). Proposed for `pyproject.toml`: an
optional extra `emulator = ["torch==2.5.1"]`; matplotlib as for F6 (`--with matplotlib`).

```
# Flood lab F9: emulator dataset, training, prediction, extended event-loss table, check
flood-f9-data:
    uv run --extra flood python -m flood_lab.emulator.dataset
    uv run --extra flood python -m flood_lab.emulator.dataset --extra
flood-f9-train:
    caffeinate -s -i uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.train --members 0
flood-f9-predict:
    caffeinate -s -i uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.predict --dropout-samples 5
    caffeinate -s -i uv run --extra flood --with torch==2.5.1 python -m flood_lab.emulator.predict --dropout-samples 5 --extra
flood-f9:
    uv run --extra flood python -m flood_lab.risk.f9_extend
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f9_emulator
    uv run python -m flood_lab.gallery
```

(`caffeinate` is macOS only; without it a closed lid stops the run, which resumes from its last
checkpoint when started again.)

## Disk

Cache `data/cache/flood/f9/`: dataset 150 MB, training 267 MB (three versions, checkpoints and logs),
predictions 807 MB (6,000 years, one compressed file each), RainyDay rerun 99 MB (the catalogue is
linked, not copied). The probe predictions of v1 were deleted. Free space stayed above 26 GB.

## Models and tokens

| Task | Model | Tokens |
| --- | --- | --- |
| Whole stage (design, code, training, evaluation, report) | Opus 5.5 (this agent) | not available to the agent |
