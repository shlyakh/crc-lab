# F8. Triggers, fused labels, basis risk

Date: 2026-11-29 · branch `flood/f8` (from `flood/demo1-prep`) · plan F8 steps 1–6 and the visual test ·
requirements FT1–FT8, §9 items 6 and 9 · record `site/flood/tests/records/f8.json` · figures
`docs/flood/figures/f8/` · data `site/flood/data/f8/` · design note `F8-design-note.md` (pushed first)

Tags: **[S]** source, **[I]** computed here, **[P]** placeholder or the lab's choice. Every number below is
**[I]** unless tagged. Money is 2026 USD and rests on the F6 main case (Nirandjan family, mid values;
substation values **[P]**). Terms (prior-art survey, `docs/research/parametric-insurance-prior-art.md`
§5, web-sourced, unverified): index, trigger, payout structure, attachment and exhaustion point, limit,
pure premium (expected payout per year), positive and negative basis risk, return-period level. F8 does
not import or depend on the upstream pull request with a parametric module.

**The New York pilot, as reported.** Swiss Re reports that payment is made when "the percentage of each
insured neighbourhood inundated by floodwaters", judged from satellite data, "exceeds a predetermined
threshold". The sponsor's report (Environmental Defense Fund, October 2023) says the product was
"executed ... as a derivative". THE CITY (Samantha Maldonado, 2024-01-26) reported that "no rainfall
event — including the Sept. 29 deluge ... — reached the level needed to trigger a payout", quoting the
programme manager that the select neighbourhoods "did not experience significant flooding enough to
trigger the policy". Claims Journal (2025-03-13) reported the policy "active in both 2023 and 2024, and so
far it has not paid out". The four neighbourhoods and the threshold are not public. The indices here are a
study of data choice on the lab's own study area, not a reconstruction of that contract or a verdict on it.

## Result against the pass rule

| Rule (plan F8) | Result |
| --- | --- |
| Planted tests: a rectangle returns its area and share; just under and just over a trigger flips the payout | **Pass.** In the record (planted grid: 600 cells, share 600/7,200, 15,000 m²; payout 0 just under, 10% of the limit just over) and in `tests/flood/test_f8_triggers.py` (22 tests, with partial overlap of unread cells, diagonal contact, NaN depth, the index depth itself) |
| Both storms appear as fused positives | **Pass.** Fused P(flood) 0.993 on 2021-09-01 and 0.998 on 2023-09-29 (threshold 0.5 **[P]**) |
| Sample size printed on every figure | **Pass.** All eight figures print n |
| Overrun rule | **Not needed.** Dawid–Skene fitted; no index dropped; the two-of-N vote is reported beside it only |

## 1. Facts of §9 (step 1)

| Item | Outcome |
| --- | --- |
| 6, trigger form (share of a neighbourhood inundated) from Swiss Re | **Confirmed** (Swiss Re annual report page, read from the Internet Archive: the live address redirects; and Swiss Re's case study) |
| 6, structure "as a parametric derivative confirmed from Swiss Re" | **Differs as to the source.** Neither Swiss Re page uses the word "derivative" (0 matches); Swiss Re calls it a "parametric flood insurance policy". The derivative structure is stated by the sponsor's report (EDF, October 2023) and by Insurance Journal (2023-03-08). The pilot is described here with both passages; §9 is Yuri's to reword |
| 6, which neighbourhoods | **Not found.** Swiss Re names boroughs as examples ("like Staten Island, Queens and Brooklyn"); EDF says four, unnamed; THE CITY reports the programme manager declined to name them |
| 6, any depth threshold | **Not found.** EDF: a flood footprint over a grid of inhabited points, a 10-step schedule of $100,000 to $1.1 million; sources and methods "not public" |
| 6, why 2023-09-29 did not pay; "no payout to date" | **As reported by the press:** THE CITY (2024-01-26) and Claims Journal (2025-03-13), quoted above. Lead from the survey, verified at the source (the survey said the manager's quotation was missing from the original site; it is in the copy fetched). A primary statement after 2023-11 was not found |
| 9, claim-date rule, not peer reviewed | **Confirmed again on 2026-11-29:** arXiv lists v1 only, no journal reference or DOI other than arXiv's own; licence CC BY 4.0 (the facts file had it "not checked") |

New facts file `nyc-parametric-pilot` (9 saved pages, sha256 each) and its card. The one fact that differs
stops only the wording "confirmed from Swiss Re"; nothing computed depends on it.

## 2. Indices and triggers (FT1, FT2)

Study area: the Brooklyn land in the square, 330,615 read cells of 5 m. Index depth 0.1016 m (the city's
4 in class **[S]**, used as index depth **[P]**). Code `triggers/indices.py`; definitions in
`docs/algorithms.md` §30–31.

Triggers (attachment point = 10-year return-period level, tools' convention; exhaustion = 100-year level
**[P]**), with 5–95% bootstrap intervals (1,000 resamples within strata, seed 20261128):

| Index | Years with a positive index, solver / extended | Attachment, **solver (main)** | Attachment, extended (comparison) | Exhaustion, solver |
| --- | --- | --- | --- | --- |
| (a) share flooded | 11.5% / 12.4% | **3.93e-5** (13 cells) (3.0e-6 to 6.1e-5) | 3.33e-5 (3.0e-6 to 8.8e-5) | 0.0515 |
| (b) largest connected area | 11.5% / 12.4% | **25 m²** (one cell) (25 to 25) | 25 m² | 14,650 m² |
| (c) share of 12 sensors | 5.3% / 4.7% | **1 of 12** (10-year level is 0, so the smallest positive value) | 1 of 12 | 10 of 12 |
| (d) peak one-hour rain | 100% | **34.28 mm** (30.0 to 37.1) | 32.89 mm (30.7 to 34.4) | 52.18 mm |

- **At once in ten years the two depth indices trigger on the first wet cells.** Only about 12% of
  synthetic years wet any read cell to 0.10 m (F4: about 12% of years have an hour above the 30 mm/h loss
  rate). A 10-year trigger on depth is therefore "any flooding at all". The 25-year level is reported as a
  sensitivity: (a) 0.0056, (b) 1,800 m², (c) 1 of 12, (d) 39.5 mm; with it each depth index pays in 4.0%
  of years.
- (c) cannot reach once in ten years: the 12 sensors see water in 5.3% of years.
- **Tail level used.** The exhaustion point is the 100-year level. In the solver set it rests on the 30
  runs of stratum T1, each one year; the 100-year level is set by about the 10 largest years. Nothing rarer
  is used.

## 3. Payout structure (FT3) and how often each index pays (Demo 2 item 3)

Payout **[P]**, the same for every index: 0 below the attachment; 10% of the limit at it; linear to the
full limit at the exhaustion; flat above. Limit = the solver set's 1-in-100 portfolio loss, **$2,379.0 M**
**[P]** (a scale, not a contract term). Triggers are fixed on the solver set and applied unchanged to the
others, so the extended sets show what the emulator changes.

Years with a payment, % (5–95%):

| Index | Solver, 150 runs (main) | Emulator on the 150 run years | Extended, 1,000 years | 6,000 years (sensitivity) |
| --- | --- | --- | --- | --- |
| (a) share flooded | **10.5** (7.4–14.3) | 9.6 (7.3–12.6) | 9.6 (8.2–11.1) | 9.3 (8.6–9.9) |
| (b) largest area | **11.5** (8.5–15.3) | 13.2 (9.9–16.9) | 12.4 (10.8–14.1) | 12.3 (11.7–13.0) |
| (c) sensors | **5.3** (4.2–6.4) | 3.2 (2.4–4.1) | 4.7 (3.7–5.7) | 3.6 (3.3–4.0) |
| (d) peak hour | **10.4** (7.1–14.2) | 10.4 (7.1–14.2) | 8.9 (7.6–10.3) | 7.8 (7.2–8.4) |

Pure premium, $ M per year (5–95%), solver: (a) 73.8 (60.6–87.8), (b) 70.8 (58.8–83.5), (c) 62.3
(49.5–74.9), (d) 96.9 (76.5–119.1); extended: 72.0, 73.1, 61.4, 97.0.

**What the emulator changes.**
- Like for like (the same 150 years, emulated depths): (a) pays slightly less often, (b) slightly more,
  and (c) much less (3.2% against 5.3%): the emulator is shallow at the sensors (F9 bias −0.035 m).
- In the extended set the intervals narrow (1,000 years instead of 150 runs standing for them); the
  frequencies stay inside the solver intervals. (d) depends on rain only: its change (10.4% → 8.9%) is the
  sampling of the years, not the emulator.
- Set on the extended set itself, the triggers give 10.0, 12.4, 4.7 and 10.0%.
- The 6,000-year set is a sensitivity only (CH-33): fixed building set, 28 years beyond the emulator's
  training range of rain.

## 4. Basis risk against modelled loss (money-weighted; synthetic years)

A **loss year** is one whose portfolio loss reaches the solver set's 10-year loss, $31.35 M **[P]**. Solver
set, per year (5–95%). Definitions in `docs/algorithms.md` §31.

| Index | False-negative rate | False-positive rate | Coverage ratio | Expected overpayment, $ M | Expected shortfall, $ M | RMSE payout vs loss, $ M (comparison) |
| --- | --- | --- | --- | --- | --- | --- |
| (a) | 0.009 (0–0.031) | 0.000 | 0.83 (0.76–0.91) | 7.0 (2.1–12.9) | 22.1 (16.9–27.5) | 120 |
| (b) | 0.000 | 0.010 (0.003–0.018) | 0.77 (0.70–0.87) | 9.9 (4.8–16.4) | 28.0 (20.7–35.2) | 152 |
| (c) | 0.50 (0.29–0.64) | 0.000 | 0.70 (0.63–0.77) | 2.2 (1.0–3.4) | 28.8 (21.3–36.5) | 133 |
| (d) | 0.20 (0.03–0.37) | 0.021 (0.002–0.052) | 1.03 (0.89–1.20) | 26.2 (14.0–40.3) | 18.3 (12.4–23.6) | 171 |

- Two-by-two of the solver years (of 1,000): (a) paid and loss 105, paid without loss 0, loss unpaid 1;
  (b) 106, 9, 0; (c) 53, 0, 53; (d) 85, 19, 21 (figure `two_by_two.png`).
- In the model the depth indices track the modelled loss almost exactly. Both are computed from the same
  depths, so this agreement is built in, not evidence. The rain index pays in 1.9% of years without a loss
  year and misses 2.1%. The sensor index misses half of the loss years.
- Coverage ratio = expected payout in loss years / expected loss (EAL $88.9 M). It exceeds 1 for (d)
  because the limit **[P]** is large against the EAL.
- RMSE of payout against loss is the ranking used by Steinmann et al. (survey §5, unverified). It is shown
  as a labelled comparison only, not a rule. The conditional-expectile payout of Maier and Scherer was not
  built.

## 5. Labels (FT5, FT6)

- **Candidate days:** 129 complete New York days, 2016-01-01 to 2025-12-30, with an AORC hour ≥ 10 mm at
  a study-area forcing pixel **[P]**; 10–17 a year.
- **NFIP claims** (new loader `sources/nfip.py`, OpenFEMA v3, fetched 2026-11-29, asOfDate 2026-11-16).
  - 710 Kings County claims 2016–2025; the API count equals the rows received.
  - Claims are placed by block group. The geoids mix the 2010 and 2020 vintages, so each geoid is looked
    up in 2020 first, then 2010 **[P]**. A claim is in the study area when its block group's
    representative point lies inside it: 83 claims (65 of cause 4).
- **DELUGE claim-date rule** (Kawakami et al. 2026, arXiv 2607.16050, a preprint, **not peer reviewed**).
  Kept / moved / dropped:

  | Claims | Kept | Moved | Dropped |
  | --- | --- | --- | --- |
  | Kings, all causes (709 judged) | 70.5% | 15.2% | 14.2% |
  | Kings, cause 4 | 77.5% | 16.2% | 6.3% |
  | Study area, cause 4 (65) | 90.8% | 7.7% | 1.5% |
  | The paper: 81.1 / 12.9 / 6.0 (claims of cause 4 in 100 US cells, 2017–2022) | 81.1% | 12.9% | 6.0% |

  The three study-area claims dated 2021-09-02 move to 2021-09-01. After the rule, 8 days carry a claim in
  the study area.
- **Other sources.**
  - 311: 5,918 requests in the study area (6,041 rows; legacy twins dropped). 2016–2019 come from
    `76ig-c548`, 2020 on from `erm2-nwe9`. Positive above 6 requests, the 99th percentile of 1,373 dry
    days **[P]**.
  - FloodNet: defined on 65 days (no sensor in service before 2020).
  - Storm Events: Flash Flood, Flood and Heavy Rain in Kings County or zone 75 **[P]**; 31 events. Coastal
    Flood was dropped after the review.
  - Groundsource: places centred in the study area (50); no report = unlabelled (FT6).
- **Data cards:** new `census-block-groups` and `nyc-parametric-pilot`. Updated: `nfip-redacted-claims`,
  `nyc-311` (the 2016–2019 dataset), `noaa-storm-events` (16 new files) and `deluge-claim-date-rule`.

## 6. Fusion (step 5)

Two-class Dawid–Skene on 129 days × 5 sources. EM converged in 114 iterations; every rate is add-one
smoothed (MAP under Beta(2,2)). Intervals come from 1,000 resamples of the days. **The fused label is an
estimate under the model's assumptions** (sources independent given the class), not truth.

| Source | Days observed / reports | Sensitivity (5–95%) | Specificity (5–95%) |
| --- | --- | --- | --- |
| NFIP claims (date rule) | 129 / 6 | 0.45 (0.10–0.72) | 0.98 (0.96–0.99) |
| 311 requests | 129 / 39 | 0.84 (0.70–0.92) | 0.75 (0.69–0.90) |
| FloodNet | 65 / 16 | 0.47 (0.21–0.76) | 0.77 (0.68–0.90) |
| Storm Events | 129 / 10 | 0.70 (0.23–0.86) | 0.97 (0.95–0.99) |
| Groundsource | 12 / 12 | 0.90 (0.82–0.94) | **not identifiable**: no report is unlabelled, so it is never seen at 0 |

- Prior P(flood day) = 0.090 (0.054–0.268).
- **Nine fused flood days** at P ≥ 0.5: 2016-07-25, 2017-06-19, 2020-07-10, 2021-08-21, 2021-08-22,
  2021-09-01, 2022-12-23, 2023-09-29 and 2025-10-30.
- **Sensitivity of the label:** read as 0, a missing Groundsource report gives 13 flood days, and
  Groundsource's specificity becomes 0.99. Most of the spread between 9 and 13 comes from this one
  choice. The two-of-N vote gives 18 days and agrees with the fused label on 120 of 129.

## 7. Scores (FT7) and the 2023-09-29 panel (FT4)

Against the fused label, with solver-set triggers (bootstrap over days, 1,000 resamples):

| Index | n days (flood days) | Paid | Precision | Recall | PR-AUC |
| --- | --- | --- | --- | --- | --- |
| (a) share flooded | 129 (9) | 2 | 1.00 (1.00–1.00) | 0.22 (0.00–0.47) | 0.28 (0.05–0.52) |
| (b) largest area | 129 (9) | 2 | 1.00 | 0.22 (0.00–0.47) | 0.28 (0.05–0.52) |
| (c) sensors, recorded | 65 (6) | 6 | 0.33 (0.00–0.67) | 0.33 (0.00–0.67) | 0.40 (0.05–0.70) |
| (d) peak hour | 129 (9) | 2 | 1.00 | 0.22 (0.00–0.47) | 0.56 (0.31–0.79) |

- **How (a) and (b) are read on real days.** On real days other than the two storms they come from the
  analogue, the catalogue solver run nearest in rain, not from a model of that day. On 2023-09-29 the
  analogue gives (a) 0.0032 against the replay's 0.036. Index (c) is FloodNet's own record. FloodNet is
  also a label source, but refitting without it leaves (c)'s scores unchanged (review).
- **Only the two named storms reach the depth and rain triggers.** Seven fused flood days are missed by
  every index except (c). With the Groundsource sensitivity label (13 flood days), recall falls to 0.15.

**FT4: would each index have paid on 2023-09-29?** (figure `sep29_2023_panel.png`; the lab's study area
and triggers, not the pilot's contract)

| Index | Value | Trigger | Paid | Share of the limit |
| --- | --- | --- | --- | --- |
| (a) share flooded (F3 solver replay) | 0.0365 | 3.9e-5 | **yes** | 74% |
| (b) largest connected area (replay) | 27,900 m² | 25 m² | **yes** | 100% |
| (c) sensors (FloodNet recorded: 5 of 7 in service) | 0.714 | 1/12 | **yes** | 86% |
| (d) peak hour (AORC study-area mean) | 36.6 mm | 34.3 mm (interval 30.0–37.1) | **yes**, narrowly | 22% |

- On Ida, for comparison: (a), (b) and (d) pay the full limit. (c) pays nothing: the one sensor in service
  recorded no event.
- The (d) answer for 2023-09-29 lies inside the trigger's own interval, so it is not robust.

**FT8.** This scoring method is assembled from adjacent literature, not an established practice for flood
triggers. The survey (web-sourced, unverified) found:
- reported precedents for area-share and contiguous-area triggers;
- none for a share-of-sensors index or for scoring triggers against fused labels;
- support for treating "no report" as unlabelled in work on NYC 311 under-reporting (Agostini et al.).

## 8. Visual test (figures, each with its n)

| Figure | What it shows |
| --- | --- |
| `storm_indices.png` | Each storm, the four indices through time from the replay's 30-minute water level and AORC hours, with the triggers and FloodNet's recorded share |
| `strip_2016_2025.png` | Each source as ticks, the fused probability and each index's payouts |
| `precision_recall.png` | One PR curve per index, with a bootstrap band |
| `two_by_two.png` | Per index: candidate days against the fused label, and solver years against loss years |
| `payout_vs_loss.png` | Payout against modelled loss per solver year |
| `payout_frequency.png` | Payout frequency by set, with intervals |
| `sep29_2023_panel.png` | FT4 |
| `source_rates.png` | Each source's sensitivity and specificity |

All were read before the stop.

## Review before the stop

A fresh Opus agent reviewed the code diff blind. It found no error in the arithmetic, time zones, grid
orientation, masks, joins or thresholds. It checked these against the cache: the return-period rule
equals F6's, weights and strata match, emulated grids are not flipped, the AORC day assignment is right,
the DELUGE window and the strict "exceeds" hold, and EM recovers known rates.

| Finding | Done |
| --- | --- |
| Groundsource's specificity (0.136) is set by the smoothing, not by the data | Marked "not identifiable" in the record, the figure and this report; the 9-versus-13 sensitivity is stated |
| The prior was described as Beta(1,1); the update is add-one (MAP under Beta(2,2)) | Wording corrected; no number moves |
| Two Coastal Flood days (October 2019) were counted as rain-flood reports | Storm Events restricted to Flash Flood, Flood and Heavy Rain **[P]**; the flood days stay 9 and no score changes |
| FloodNet is both a label source and index (c) | Stated; refitted without it, (c)'s scores are unchanged |

## Limits

- **Indices (a) and (b) on real days** other than the two replays come from the analogue run. Their
  scores rest on two storms.
- **Only nine fused flood days and 129 candidate days**, hence wide intervals. The fused label assumes
  sources independent given the class; a storm drives calls, claims and news together.
- **Claims** are few in the study area (8 days). Policies cluster in mapped floodplains. The date rule
  comes from a preprint.
- **Index (c)** rests on 12 sensors (synthetic) and 1–12 in service (real days). Sensor positions are
  approximate (F5).
- **The depth indices' 10-year triggers sit at one or a few cells.** A trigger meant to pay once in ten
  years pays on any flooding at all.
- **The limit and the loss-year level are scales [P].** The money metrics depend on them.
- The emulated years carry the emulator's error, which no interval here holds.
- AORC is the rain record of the candidate days and of index (d); FT6 names a radar screen.

## What was cut

- The emulator was not run on real candidate days: the analogue stands in.
- The conditional-expectile payout of Maier and Scherer was not built.
- No new FV5 re-test of the CH-24 sighting placeholders on more storms. F8 counts 311 requests per day,
  not sightings.

## Decisions for Yuri

1. **§9 item 6 wording.** The derivative structure is stated by the sponsor's report and the press, not by
   Swiss Re. Reword §9 (change log)?
2. **Depth-index triggers at once in ten years** fall on the first wet cells. Keep FT2's 10 years and say
   so, or move the depth indices to a rarer attachment (the 25-year level is reported)?
3. **Groundsource, no report = unlabelled** (FT6) leaves its specificity unidentifiable: 9 fused flood
   days, against 13 when no report counts as 0. Keep FT6 as the main case?
4. **Real-day depth for (a) and (b):** the analogue (as built), or run the emulator on the 129 candidate
   days' AORC rain (about 2 minutes of prediction, after tonight's training)?
5. **Scales [P]:** the limit (1-in-100 loss), the loss-year level (10-year loss), the index depth (4 in),
   the 10 mm candidate screen, the 311 threshold (99th percentile of dry days) and 4-connectivity.
6. **Mixed geoid vintages in NFIP v3** (2010 and 2020 in the same years): the 2020-then-2010 lookup is
   the lab's rule.

## Checks

- `uv run pytest -q tests/flood`: 690 passed, 5 skipped (F8: 22 trigger tests, 17 NFIP tests).
- `ruff check` and `ruff format --check` are clean. `python -m flood_lab.gallery` and
  `python -m flood_lab.page` were regenerated (the page data carries the gallery list).
- `tools/ci.sh`: see the commit.
- Recipes: `just flood-f8-fetch` (network) and `just flood-f8` (offline). Run time: years 151 s, numbers
  75 s, figures and record about 60 s.
- No new Python dependency; matplotlib through `--with`, as in F6 and F9.
- No solver or ESRI program was run.

## Models and tokens

| Task | Model | Tokens |
| --- | --- | --- |
| Design, contracts, indices, pricing, labels, fusion, scoring, figures, facts verdicts, report | Opus 5.5 (main session) | not available to the session |
| Primary sources for §9 items 6 and 9 | Sonnet | 91,749 |
| NFIP loader, block groups, DELUGE rule, tests, facts | Opus | 160,334 |
| Blind review of the stage | Opus | 163,151 |
