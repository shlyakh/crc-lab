# F8 design note: trigger indices, payout structure, labels and scoring

Date: 2026-11-29 · branch `flood/f8` (from `flood/demo1-prep`) · requirements FT1–FT8 · plan F8 ·
status: design stable; results in the stage report `F8-triggers.md`.

Written early so that a reviewer can set it beside the upstream pull request with a parametric
module. F8 does not import or depend on that pull request (`crc_sdk.parametric`, an unmerged draft
on crc-sdk 0.11.1); everything below is built in `flood_lab`. Tags: **[S]** source, **[I]**
computed here, **[P]** placeholder or the lab's choice.

Terms follow the prior-art survey (`docs/research/parametric-insurance-prior-art.md` §5, web-sourced,
**unverified**): *index*, *trigger*, *payout structure*, *attachment point* and *exhaustion point*,
*limit*, *pure premium* (expected payout per year), *positive* and *negative basis risk*,
*return-period level*.

## 1. Indices (FT1)

All four are computed for the study area (the Brooklyn land in the 4 km square, 12.52 km²) on the
330,615 cells of 5 m that the depth model reads (`calibration.Frame.compared`: no roof, pit, mapped
water or standing water). Code: `src/flood_lab/triggers/indices.py`.

| Index | Definition | Precedent (as reported) |
| --- | --- | --- |
| (a) share flooded | read cells with depth ≥ 0.1016 m / read cells | New York pilot: "the percentage of each insured neighbourhood inundated" (Swiss Re, facts `nyc-parametric-pilot`) |
| (b) largest connected flooded area | largest edge-connected (4-neighbour **[P]**) group of read cells ≥ 0.1016 m, m² | City of Fremont's policy (FT1; The Insurer, 2025-03-12) |
| (c) share of FloodNet sensors above the depth | synthetic years: the 12 study-area sensors in service on 2025-12-31, not tidally influenced **[P]**, modelled depth at the sensor's cell (nearest read cell within 10 m **[P]**); real days: the sensors in service that day, their recorded peak | none found (survey) |
| (d) peak one-hour rainfall | largest hour of the study-area mean rain, mm; forcing pixels weighted by their bilinear share of the study area's cells | general mentions only (survey) |

Index depth 0.1016 m: the city's shallow map class (4 in) **[S]**, used as the index depth **[P]**.
The pilot's own depth threshold was not found in any primary source (facts `nyc-parametric-pilot`).

## 2. Year sets and triggers (FT2)

| Set | Years | Depth | Weights | Role |
| --- | --- | --- | --- | --- |
| `solver` | 150 F4 catalogue runs (CH-26) | solver | F4 block weights, sum M = 1,000 | **main case** (Yuri, 2026-11-29) |
| `extended` | 1,000 (150 solver + 850 emulated) | solver on run years, F9 emulator elsewhere | 1 each | comparison; emulated depths about 3.5 cm shallow (F9) |
| `more_years` | 6,000 (+5,000 further RainyDay years, emulated) | as above | 1 each | labelled sensitivity only (CH-33); 28 years beyond the training range |
| `emulator_on_runs` | the 150 run years, emulated | emulator | F4 weights | like-for-like check of the emulator |

**Return-period level** at T years: the largest index value x with P(I ≥ x) ≥ 1/T, P from the
year weights (the tools' convention of F4 and F6). **Trigger = attachment point** = the 10-year
level. When fewer than 10% of years have a positive index, the 10-year level is 0; a trigger at 0
would pay every year, so the attachment becomes the smallest positive value and that index pays
less often than once in ten years (stated per index). Code: `triggers/pricing.py`.

Triggers as built **[I]** (solver main case; extended beside it):

| Index | Years with a positive index (solver / extended) | Attachment, solver | Attachment, extended | Exhaustion (100-year level), solver |
| --- | --- | --- | --- | --- |
| (a) share flooded | 11.5% / 12.4% | 3.93e-5 (13 cells, 325 m²) | 3.33e-5 (11 cells) | 0.0515 |
| (b) largest connected area | 11.5% / 12.4% | 25 m² (one cell) | 25 m² | 14,650 m² |
| (c) share of sensors | 5.3% / 4.7% | 1 of 12 sensors (10-year level is 0) | 1 of 12 | 10 of 12 |
| (d) peak one-hour rain | all years | 34.28 mm | 32.90 mm | 52.18 mm |

Consequence, stated: at about once in ten years the two area indices trigger on the first few wet
cells. Only about 12% of synthetic years have an hour wetter than the 30 mm/h constant loss rate
(F4), so a 10-year trigger on depth sits at the edge of any flooding. A 25-year attachment is
reported as a sensitivity **[P]**.

## 3. Payout structure (FT3) [P]

The same for every index, in return-period terms: nothing below the attachment point; at the
attachment `MIN_SHARE` = 10% of the limit **[P]**; linear in the index to the full limit at the
exhaustion point (the 100-year level **[P]**); flat above. The **limit** is a placeholder scale
**[P]**, set to the solver set's modelled 1-in-100 portfolio loss (F6 main case, Nirandjan family,
tools' convention) so that payout and loss are on one scale. **Pure premium** = expected payout per
year.

## 4. Labels and fusion (FT5, FT6)

- **Candidate days** **[P]**: complete New York days 2016-01-01 to 2025-12-30 on which some forcing
  pixel with study-area weight has an AORC hour ≥ 10 mm (the DELUGE "heavy hour"): 129 days.
- **Day-by-source table** (`triggers/labels.py`; 1, 0 or missing): NFIP claims of cause 4 after the
  DELUGE claim-date rule, placed by block group (new loader `sources/nfip.py`); 311 flooding-related
  requests (twins paired) above the 99th percentile of dry days **[P]**; FloodNet any event (missing
  when no sensor was in service); Storm Events Flash Flood, Flood and Heavy Rain events in Kings County or zone 75 **[P]**; Groundsource
  places centred in the study area, **no report = missing** (FT6), with "no report = 0" as a
  sensitivity.
- **Fusion** (`triggers/fuse.py`): two-class Dawid–Skene, EM with add-one smoothing of each rate (MAP under Beta(2, 2))
  **[P]**, intervals by resampling days. Per-source sensitivity and specificity with 5–95% intervals.
  The fused label is an estimate under the model's assumptions (independence given the class), not
  truth. Fallback (overrun rule): a two-of-N vote, used only if the model fails.

## 5. Scoring (FT4, FT7, FT8)

- **Real days** (candidate days): an index "pays" when it reaches the solver-set trigger. Index (d)
  from AORC; (c) as FloodNet recorded it; (a) and (b) from the frozen solver replay for the two
  storms (`ida_q30`, `sep_q30`) and, on other days, from the **analogue** (the catalogue solver run
  nearest in largest 3-hour total and peak hour, the reference F9 measured beside the emulator).
  Precision, recall and PR-AUC (average precision) against the fused label (posterior ≥ 0.5 **[P]**),
  bootstrap over days; sample size printed on every figure.
- **Synthetic years**: two-by-two of paid against loss year (portfolio loss ≥ its 10-year level
  **[P]**), weighted by years; positive and negative basis risk; false-negative rate at that loss
  level and false-positive rate; coverage ratio = expected payout in loss years / expected loss;
  expected overpayment E[max(payout − loss, 0)] and expected shortfall E[max(loss − payout, 0)],
  reported apart; intervals by F6's stratified bootstrap (1,000 resamples, seed 20261128).
- **FT4 panel**: would each index have paid on 2023-09-29.
- **FT8**: the scoring method is assembled from adjacent literature (survey: area-share and
  contiguous-area triggers have reported precedents; none found for a share-of-sensors index or for
  scoring triggers against fused labels; treating "no report" as unlabelled has support in work on
  NYC 311 under-reporting, Agostini et al.). Unverified survey, cited as such.

## 6. Files

- Code: `src/flood_lab/triggers/` (`rain.py`, `indices.py`, `years.py`, `pricing.py`, `days.py`,
  `labels.py`, `fuse.py`, `score.py`, `fetch.py`), `src/flood_lab/sources/nfip.py`,
  `src/flood_lab/checks/f8_triggers.py`.
- Data: `site/flood/data/f8/` (`years_<set>.csv`, `sensors_synthetic.csv`, `day_by_source.csv`,
  `day_indices.csv`, `results.json`); record `site/flood/tests/records/f8.json`; figures
  `docs/flood/figures/f8/`.
- Facts: `nyc-parametric-pilot` (new; §9 item 6), `deluge-claim-date-rule` (§9 item 9),
  `nfip-redacted-claims` (F8 fetch), `census-block-groups` (new), `nyc-311` (2016–2019 dataset).
