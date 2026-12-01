# F8. Triggers, fused labels, basis risk

Date: 2026-11-29, revised the same day for CH-36 (25-year triggers, emulator column, placeholder scales) and CH-37 (index (c) at 2 of 12, fitted cover, rain-source check, framings) · branch `flood/f8` (from `flood/demo1-prep`) · plan F8 steps 1–6 and the visual test ·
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
| Sample size printed on every figure | **Pass.** All ten figures print n, and each names the placeholder scales it uses, in words |
| Overrun rule | **Not needed.** Dawid–Skene fitted; no index dropped; the two-of-N vote is reported beside it only |

## 1. Facts of §9 (step 1)

| Item | Outcome |
| --- | --- |
| 6, trigger form (share of a neighbourhood inundated) from Swiss Re | **Confirmed** (Swiss Re annual report page, read from the Internet Archive: the live address redirects; and Swiss Re's case study) |
| 6, structure "as a parametric derivative confirmed from Swiss Re" | **Differs as to the source.** Neither Swiss Re page uses the word "derivative" (0 matches); Swiss Re calls it a "parametric flood insurance policy". The derivative structure is stated by the sponsor's report (EDF, October 2023) and by Insurance Journal (2023-03-08). §9 item 6 reworded at Yuri's word (CH-36) |
| 6, which neighbourhoods | **Not found.** Swiss Re names boroughs as examples ("like Staten Island, Queens and Brooklyn"); EDF says four, unnamed; THE CITY reports the programme manager declined to name them |
| 6, any depth threshold | **Not found.** EDF: a flood footprint over a grid of inhabited points, a 10-step schedule of $100,000 to $1.1 million; sources and methods "not public" |
| 6, why 2023-09-29 did not pay; "no payout to date" | **As reported by the press:** THE CITY (2024-01-26) and Claims Journal (2025-03-13), quoted above. Lead from the survey, verified at the source (the survey said the manager's quotation was missing from the original site; it is in the copy fetched). A primary statement after 2023-11 was not found |
| 9, claim-date rule, not peer reviewed | **Confirmed again on 2026-11-29:** arXiv lists v1 only, no journal reference or DOI other than arXiv's own; licence CC BY 4.0 (the facts file had it "not checked") |

New facts file `nyc-parametric-pilot` (9 saved pages, sha256 each) and its card. The one fact that differed
changed only the wording of §9 item 6 (reworded under CH-36); nothing computed depends on it.

## 2. Indices and triggers (FT1, FT2)

Study area: the Brooklyn land in the square, 330,615 read cells of 5 m. Index depth 0.1016 m, the city's 4 in
class **[S]**, used as the index depth: a placeholder scale **[P]**. Edges join cells (4-connectivity, a
placeholder scale **[P]**). Code `triggers/indices.py`; definitions in `docs/algorithms.md` §30–31.

**The trigger level (CH-36, Yuri 2026-11-29).** All four indices attach at the **25-year return-period
level**, so they are compared at one frequency (FT2's common-frequency rule). FT2's "about once in ten years"
is the reported sensitivity. At 10 years the two depth indices trigger on the first wet cells (13 cells for
(a), one cell for (b)): about 12% of synthetic years wet any read cell to 0.10 m. The exhaustion point stays
at the 100-year level. In the solver set that level rests on the **10 largest weighted years** (ten T1 runs,
one year each); for (c), whose steps tie, on 16. In the 6,000-year set it rests on 60 years. Nothing
rarer is used.

Triggers, solver runs (main) and the 1,000-year set beside them, 25-year level, 5–95% bootstrap intervals
(1,000 resamples within strata, seed 20261128). In brackets, the 10-year sensitivity:

| Index | Years with a positive index, solver / extended | Attachment, **solver (main)** | Attachment, extended | Exhaustion, solver |
| --- | --- | --- | --- | --- |
| (a) share flooded | 11.5% / 12.4% | **0.00557** (0.00338 to 0.0112) (10-y: 3.93e-5) | 0.00526 | 0.0515 |
| (b) largest connected area | 11.5% / 12.4% | **1,800 m²** (1,075 to 2,525) (10-y: 25 m²) | 1,575 m² | 14,650 m² |
| (c) share of 12 sensors | 5.3% / 4.7% | **2 of 12** (a fixed rule, CH-37) (10-y and sensitivity: 1 of 12) | 2 of 12 | 10 of 12 |
| (d) peak one-hour rain | 100% | **39.52 mm** (38.0 to 41.9) (10-y: 34.28 mm) | 41.05 mm | 52.18 mm |

**What (c) does (CH-37, Yuri 2026-11-29).** Index (c) moves in steps of one sensor, so it cannot be set
exactly at a common frequency. Its 25-year level in the solver set is 1 of 12 sensors, and that step pays
in 5.3% of years. The main case therefore requires **2 of 12 sensors**, which pays in 3.9% of years
(2.9–4.9), close to once in 25. One sensor, 1 of 12, is the sensitivity: 5.3% of years, the same rule as
the 10-year sensitivity. On a real day the rule reads as a share: at least 2/12 of the sensors in service
that day.

**Why the 25-year level when Saunders et al. used 10 years.** Saunders et al. 2025 (*Earth's Future*
13(9), e2025EF005966) set every index at the 10% annual-exceedance level. They call the choice "somewhat
arbitrary (since our main goal is to compare consistently across the indices)" and note that 10% "is
common in risk financing programs" (read in the downloaded paper, §3.2.2; prior-art survey §2.7, item 1).
F8 keeps their principle, one common frequency for every index, but not their level. On this study's data
the 10-year level of the depth indices falls on the first wet cells: 13 cells for (a), one cell for (b).
About 12% of synthetic years wet any read cell to 0.10 m, so at 10 years a depth trigger is "any flooding
at all" rather than a threshold. At 25 years each depth index has a level within the flooded range.

## 3. Payout structure (FT3) and how often each index pays (Demo 2 item 3)

The payout structure **[P]** is the same for every index:
- nothing below the attachment point;
- at the attachment, 10% of the limit (a placeholder scale);
- linear in the index to the full limit at the exhaustion point;
- flat above.

**Limit** = the solver set's 1-in-100 portfolio loss, **$2,379.0 M**, a placeholder scale **[P]**, not a
contract term. Triggers are fixed on the solver set and applied unchanged to the other sets, so those sets
show what the emulator changes.

Years with a payment, % (5–95%), 25-year triggers:

| Index | Solver, 150 runs (main) | Emulator on the 150 run years | Extended, 1,000 years | 6,000 years (sensitivity) | 10-year sensitivity, solver |
| --- | --- | --- | --- | --- | --- |
| (a) share flooded | **4.0** (3.0–5.0) | 3.3 (2.5–4.2) | 3.8 (2.9–4.7) | 3.3 (3.0–3.7) | 10.5 |
| (b) largest area | **4.0** (3.0–5.0) | 2.5 (1.9–3.1) | 3.7 (2.9–4.6) | 2.8 (2.5–3.1) | 11.5 |
| (c) sensors, 2 of 12 | **3.9** (2.9–4.9) | 2.7 (2.0–3.5) | 3.6 (2.7–4.5) | 3.0 (2.7–3.4) | 5.3 (1 of 12) |
| (c) sensors, 1 of 12 (sensitivity) | 5.3 (4.1–6.4) | 3.2 | 4.7 | 3.8 | 5.3 |
| (d) peak hour | **4.0** (3.0–5.1) | 4.0 (3.0–5.1) | 4.4 (3.5–5.5) | 3.9 (3.5–4.3) | 10.4 |

Pure premium, solver set, $ M per year (5–95%), with the limit a placeholder scale:

| Index | 25-year trigger | 10-year sensitivity |
| --- | --- | --- |
| (a) | 50.7 (39.7–61.4) | 73.8 |
| (b) | 43.9 (34.4–53.4) | 70.8 |
| (c), 2 of 12 | 54.8 (41.7–67.4) | 62.3 (1 of 12) |
| (d) | 53.3 (40.3–66.6) | 96.9 |

**What the emulator changes.**
- **Like for like** (the same 150 years with emulated depths), (b) pays in 2.5% of years against 4.0%, and
  (c) in 2.7% against 3.9%. The emulated depths are shallow, about −3.5 cm on average (F9), so fewer years
  reach a fixed depth trigger.
- **In the 1,000-year set**, solver runs keep their own depths. The frequencies fall slightly, (a) 3.8% and
  (b) 3.7%, and stay inside the solver intervals, which narrow.
- **Index (d)** depends on rain only. Its 4.0% to 4.4% is the sampling of the years.
- **Set on the extended set itself**, the triggers pay in 4.0%, 4.0%, 4.7% and 4.0% of years.
- The 6,000-year set is a sensitivity only (CH-33). It uses a fixed building set and has 28 years beyond the
  emulator's training range.

## 4. Basis risk against modelled loss (money-weighted; synthetic years)

A **loss year** is one whose portfolio loss reaches the solver set's loss at the attachment's return period:
**$698.0 M** at 25 years. It is a placeholder scale **[P]**. In the 10-year sensitivity it is $31.35 M.
Solver set, per year (5–95%); definitions in `docs/algorithms.md` §31.

| Index | Paid & loss / paid, no loss / loss, unpaid (of 1,000 years) | False-negative rate | False-positive rate | Coverage ratio | Overpayment, $ M | Shortfall, $ M | RMSE payout vs loss, $ M (comparison) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| (a) | 36 / 4 / 4 | 0.10 (0–0.21) | 0.004 (0.001–0.008) | 0.56 (0.50–0.61) | 0.0 | 38.2 (30.5–46.3) | 154 |
| (b) | 32 / 8 / 8 | 0.20 (0.06–0.33) | 0.008 (0.003–0.015) | 0.46 (0.39–0.53) | 0.3 (0–0.6) | 45.3 (35.8–55.0) | 191 |
| (c), 2 of 12 | 36 / 3 / 4 | 0.10 (0–0.21) | 0.003 | 0.61 (0.52–0.69) | 1.9 | 36.0 (26.5–45.4) | 162 |
| (d) | 37 / 3 / 3 | 0.075 (0–0.17) | 0.003 (0–0.007) | 0.58 (0.49–0.67) | 3.0 (1.2–5.3) | 38.7 (30.0–46.8) | 189 |

- In the model, (a), (c) and (d) are the closest to the loss years: they miss 3 to 4 of 40. (b) misses 8
  of 40. At 1 of 12 sensors, (c) missed none but paid in 13 years without a loss year. The depth indices agree with loss partly by construction, as both come
  from the same modelled depths.
- **Coverage ratio** = expected payout in loss years / expected loss (EAL $88.9 M). It falls from 0.77–1.03 at
  10 years to 0.46–0.61 here for the four main indices (0.56, 0.46, 0.61 and 0.58 in the table of
  framings below; an earlier text gave 0.46–0.66, written before index (c) moved to 2 of 12): fewer
  years pay.
- **RMSE of payout against loss** ranks payout options in Steinmann et al. (survey §5, unverified). It is a
  labelled comparison only.
- **10-year sensitivity** (loss year $31.35 M): false-negative rates (a) 0.009, (b) 0.00, (c) 0.50, (d) 0.20;
  coverage ratios 0.83, 0.77, 0.70 and 1.03.

## 5. Labels (FT5, FT6)

- **Candidate days:** 129 complete New York days, 2016-01-01 to 2025-12-30, with an AORC hour ≥ 10 mm at
  a study-area forcing pixel (a placeholder scale **[P]**); 10–17 a year.
- **NFIP claims** (new loader `sources/nfip.py`, OpenFEMA v3, fetched 2026-11-29, asOfDate 2026-11-16).
  - 710 Kings County claims 2016–2025; the API count equals the rows received.
  - Claims are placed by block group. The geoids mix the 2010 and 2020 vintages, so each geoid is looked
    up in 2020 first, then 2010 (a placeholder rule **[P]**, accepted under CH-36). A claim is in the study area when its block group's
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
    days (a placeholder scale **[P]**).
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

Against the fused label, with solver-set triggers at the 25-year level (bootstrap over days, 1,000
resamples):

| Index | n days (flood days) | Paid | Precision | Recall | PR-AUC |
| --- | --- | --- | --- | --- | --- |
| (a) share flooded, nearest solver run (main) | 129 (9) | 2 | 1.00 (1.00–1.00) | 0.22 (0.00–0.47) | 0.28 (0.05–0.52) |
| (a), emulator on the day's rain | 129 (9) | 2 | 1.00 | 0.22 (0.00–0.47) | 0.38 (0.17–0.62) |
| (b) largest area, nearest solver run (main) | 129 (9) | 2 | 1.00 | 0.22 (0.00–0.47) | 0.28 (0.05–0.52) |
| (b), emulator on the day's rain | 129 (9) | 2 | 1.00 | 0.22 (0.00–0.47) | 0.38 (0.17–0.62) |
| (c) sensors recorded, 2 of 12 | 65 (6) | 2 | 1.00 | 0.33 (0.00–0.67) | 0.40 (0.05–0.70) |
| (c) at 1 of 12 (sensitivity) | 65 (6) | 6 | 0.33 (0.00–0.67) | 0.33 (0.00–0.67) | 0.40 |
| (d) peak hour | 129 (9) | 1 | 1.00 | 0.11 (0.00–0.33) | 0.56 (0.31–0.79) |

The 10-year sensitivity gives the same results for (a) and (b); for (c) it is the 1-of-12 row. Index (d) pays on 2 days (recall 0.22).
The emulator's (b) pays on 3 days, Henri on 2021-08-21 among them (recall 0.33). With the Groundsource
label sensitivity (13 flood days), recall falls to 0.15 for (a) and (b) and to 0.08 for (d).

**The emulator column (CH-36).** The F9 v3 model was run on the 129 candidate days' own AORC rain. On each day
it saw the 3 wettest hours, the same inputs it had for a synthetic year, and the analogue input. The run
took 2,143 s on 4 CPU threads, so the GPU training run was not disturbed. The output is under
`data/cache/flood/f8/emulated_days/`, and the weights' sha256 was checked against the manifest. The two
storms keep their solver replays in both columns.

What it shows:
- **The emulator wets the study area on 3 of 129 days.** (a) is positive on 2021-09-01 and 2023-09-29;
  (b) adds one cell (25 m²) on 2021-08-21 (Henri).
- **The nearest solver run wets it on the same two storm days only.**
- **The paid days are the same in both columns.** The higher PR-AUC of the emulator column (0.38 against
  0.28) comes from Henri's single wet cell: one flood day ranked above the dry ones.
- **On 2023-09-29 the emulator on AORC rain gives (a) 0.0025 and (b) 125 m², below the 25-year
  triggers.** The solver replay on MRMS radar rain gives 0.036 and 27,900 m², and the nearest solver run
  gives 0.0032 and 1,775 m².
- **On Ida** the emulator gives (a) 0.124 against the replay's 0.087.
- **Known bias.** The emulator's depths are about 3.5 cm shallow on average (F9, held-out storms), and
  on held-out storms it is level with copying the nearest solver run. It is trained and tested in this
  neighbourhood only (FE5).
- **Which column is main.** The nearest solver run stays main. Its depths are solver depths, the same
  source as the triggers, so it carries no shallow bias against them, and F9 found the emulator adds
  nothing measurable over it on held-out storms. The emulator column is the one that sees the day's own
  rain pattern, which is why it is kept beside.

**FT4: would each index have paid on 2023-09-29?** Figure `sep29_2023_panel.png`. These are the lab's study
area and triggers, not the pilot's contract.

| Index | Value | Trigger, 25-year (10-year sensitivity) | Paid at 25 y | Share of the limit | Paid at 10 y |
| --- | --- | --- | --- | --- | --- |
| (a) share flooded (F3 solver replay) | 0.0365 | 0.00557 (3.9e-5) | **yes** | 71% | yes |
| (b) largest connected area (replay) | 27,900 m² | 1,800 m² (25 m²) | **yes** | 100% | yes |
| (c) sensors (FloodNet recorded: 5 of 7 in service) | 0.714 | 2/12 (1/12) | **yes** | 84% | yes |
| (d) peak hour (AORC study-area mean) | 36.6 mm | 39.5 mm (34.3 mm) | **no** | 0% | yes, narrowly |

- (a) and (b) pay on the replay's depth. On the emulator's depth from AORC rain they would not.
- On Ida, (a), (b) and (d) pay the full limit. (c) pays nothing: the one sensor in service recorded no
  event.

**FT8.** This scoring method is assembled from adjacent literature, not an established practice for flood
triggers. The survey (web-sourced, unverified) found:
- reported precedents for area-share and contiguous-area triggers;
- none for a share-of-sensors index or for scoring triggers against fused labels;
- support for treating "no report" as unlabelled in work on NYC 311 under-reporting (Agostini et al.).

## 8. Visual test (figures, each with its n)

| Figure | What it shows |
| --- | --- |
| `storm_indices.png` | Each storm, the four indices through time from the replay's 30-minute water level and AORC hours, with the triggers and FloodNet's recorded share |
| `strip_2016_2025.png` | Each source as ticks, the fused probability and each index's payouts (both columns for (a) and (b)) |
| `precision_recall.png` | One PR curve per index, with a bootstrap band; the emulator column dashed |
| `two_by_two.png` | Per index: candidate days against the fused label, and solver years against loss years |
| `payout_vs_loss.png` | Payout against modelled loss per solver year |
| `payout_frequency.png` | Payout frequency by set, with intervals |
| `sep29_2023_panel.png` | FT4 |
| `source_rates.png` | Each source's sensitivity and specificity |
| `fixed_vs_fitted.png` | The fixed schedule against the fitted expectile cover per index (comparison) |
| `rain_source_check.png` | AORC against MRMS for the two storms, with index (a) from the replay and from the emulator on each rain |

All were read before the stop.

## 9. Rain source for the two storms (check, no solver run)

On 2023-09-29 the emulator on AORC rain floods the study area little, while the solver replay on MRMS radar
rain floods it widely. Code: `triggers/rain_check.py`. Figure: `rain_source_check.png`. Record:
`rain_source_check`.

**Method.**
- The two rain records are put on the solver's 9 × 9 forcing pixels the same way: for each pixel centre,
  the nearest source pixel in latitude and longitude. This is HydroMT's rule, the one the catalogue's AORC
  rain was given.
  - MRMS: the replays' own MultiSensor QPE 01H Pass2 copy at 0.01°, hour-ending stamps.
  - AORC: the catalogue's record.
- Both are compared over the hours the MRMS file covers: 29 hours for 2023-09-29, 17 for Ida.
- The emulator (F9 v3) is then run on the MRMS rain prepared exactly as a candidate day's AORC rain: the 3
  hours with the largest square-mean total, F9's scalars and the analogue input. The storm-centre offset
  is taken from AORC for the same hours, because the MRMS copy covers only the city.

| | 2023-09-29, AORC | 2023-09-29, MRMS | Ida, AORC | Ida, MRMS |
| --- | --- | --- | --- | --- |
| Study-area total, mm | 131.7 | 149.4 | 164.9 | 145.8 |
| Study-area peak hour, mm (index (d)) | 36.6 | 50.2 | 76.4 | 59.7 |
| Hour of the peak (ends, New York) | 09:00 | 09:00 | 22:00 | 22:00 |
| Largest pixel hour, mm | 42.5 | 62.9 | 88.2 | 68.5 |
| Index (a), emulator on this rain | 0.0025 | 0.0327 | 0.1235 | 0.0679 |
| Index (b), emulator on this rain, m² | 125 | 5,350 | 142,475 | 78,650 |
| Index (a), solver replay (MRMS, all hours) | | 0.0365 | | 0.0870 |

**Inside the training range.** Both MRMS storms lie inside the 105 training storms' range in square-mean
3-hour total and peak hour, so the emulator is not extrapolating:
- 2023-09-29: 81.9 mm and 46.9 mm;
- Ida: 109.3 mm and 59.6 mm;
- training range: 15.1–118.6 mm and 6.1–71.2 mm.

**Finding.**
- **2023-09-29: the gap is mostly the rain data.** In the study area, MRMS radar recorded a peak hour of
  50.2 mm where AORC has 36.6 mm, and a total 18 mm higher. The emulator on MRMS rain gives (a) 0.0327,
  close to the solver replay's 0.0365. Of the gap between the replay and the emulator on AORC (0.0340 in
  index (a)), **about 89% is the rain data** (0.0302) and **about 11% the emulator** (0.0038; this part
  also holds the hours outside the 3-hour window). The emulator's (b) on MRMS, 5,350 m², stays well below
  the replay's 27,900 m², so for (b) the emulator's share is larger.
- **Ida: AORC is the wetter record** (peak hour 76.4 against 59.7 mm), and the emulator on AORC floods more
  than the replay. The two parts have opposite signs, so the split **cannot be separated** into shares.
  The emulator on MRMS (0.0679) is 22% below the replay (0.0870), in line with its shallow bias.
- **Index (d) and the contract's rain product.** On 2023-09-29 the study-area peak hour is 36.6 mm in AORC
  and 50.2 mm in MRMS. Against the 25-year trigger (39.5 mm, set on AORC), (d) does not pay on AORC and
  would pay on MRMS. A contract on (d) must name its rain product. A trigger set on one record and read on
  another carries this difference as basis risk. The catalogue, and so the trigger, rests on AORC.

## 10. A fitted cover beside the fixed schedule (comparison)

**Method** (Maier and Scherer 2025, arXiv 2505.02607 v2, read on 2026-11-29: eq. 1 and Definition 3 for
the basis-risk loss, Remarks 2 and 4 for asymmetric least squares).
- With the squared asymmetric loss α²(S − Y)₊² + (1 − α)²(S − Y)₋², the payment that minimises expected
  basis risk is a conditional expectile of the loss given that the index triggered.
- Remark 4 fits it by linear expectile regression of loss on the index.
- Here, per index, on the solver runs that reach the trigger, with their year weights: the loss is
  regressed on the index by iteratively reweighted asymmetric least squares (`pricing.expectile_fit`).
  The payout is 0 below the trigger and the fitted line above it, floored at 0 and capped at the same
  limit, a placeholder scale.
- **Expectile level 0.5**, main comparison: over- and underpayment weigh alike (α = 0.5), which is the
  conditional mean, the RMSE-optimal fit. The buyer's preference is not known, and 0.5 makes no
  assumption about it.
- **Level 0.8**: underpayment weighs four times overpayment.
- **Out of sample:** the 150 runs are split into two folds within strata (seed 20261129). Each fold's
  payouts come from the fit on the other fold. In-sample figures are shown beside them, because an
  in-sample fit flatters itself.
- About 30 triggered runs per index.
- This is a labelled comparison; the fixed schedule stays the main case.

Solver set, per year, 5–95% by F6's bootstrap ($ M; loss year = 25-year portfolio loss, a placeholder
scale):

| Index | Cover | Pure premium | Coverage ratio | Overpayment | Shortfall | RMSE payout vs loss | Correlation | P(underpaid in a loss year) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (a) | fixed schedule (main) | 50.7 (39.7–61.4) | 0.56 (0.50–0.61) | 0.0 (0.0–0.0) | 38.2 (30.6–46.4) | 154 (130–177) | 0.96 (0.94–0.97) | 0.97 (0.92–1.00) |
| (a) | fitted 0.5, out of sample | 66.4 (52.8–80.0) | 0.70 (0.63–0.77) | 2.2 (0.4–4.0) | 24.7 (18.2–31.9) | 124 (96–149) | 0.96 (0.95–0.98) | 0.87 (0.77–0.97) |
| (a) | fitted 0.5, in sample | 66.5 | 0.70 | 2.3 | 24.7 | 124 | 0.96 | 0.87 |
| (a) | fitted 0.8, out of sample | 69.1 (54.7–83.7) | 0.73 (0.65–0.80) | 3.3 (1.1–5.7) | 23.1 (16.6–30.6) | 125 (96–149) | 0.96 (0.94–0.97) | 0.63 (0.49–0.78) |
| (b) | fixed schedule (main) | 43.9 (34.6–53.5) | 0.46 (0.39–0.53) | 0.3 (0.0–0.6) | 45.3 (35.6–55.0) | 191 (161–219) | 0.93 (0.90–0.95) | 0.95 (0.88–1.00) |
| (b) | fitted 0.5, out of sample | 66.4 (50.7–82.1) | 0.61 (0.52–0.69) | 10.4 (4.4–16.8) | 32.9 (25.3–42.5) | 182 (152–209) | 0.90 (0.86–0.94) | 0.77 (0.64–0.92) |
| (b) | fitted 0.5, in sample | 66.7 | 0.61 | 10.2 | 32.5 | 179 | 0.90 | 0.77 |
| (b) | fitted 0.8, out of sample | 78.9 (60.4–97.7) | 0.72 (0.61–0.83) | 16.8 (8.6–26.2) | 26.8 (19.6–36.5) | 190 (154–222) | 0.89 (0.85–0.92) | 0.68 (0.53–0.84) |
| (c) 2 of 12 | fixed schedule (main) | 54.8 (41.7–67.4) | 0.61 (0.52–0.68) | 1.9 (0.9–3.1) | 36.0 (26.5–45.6) | 162 (131–190) | 0.93 (0.90–0.95) | 0.75 (0.63–0.87) |
| (c) 2 of 12 | fitted 0.5, out of sample | 68.7 (53.4–82.6) | 0.74 (0.65–0.82) | 5.1 (2.5–7.7) | 25.3 (18.2–33.0) | 130 (104–153) | 0.95 (0.94–0.96) | 0.65 (0.51–0.80) |
| (c) 2 of 12 | fitted 0.5, in sample | 68.3 | 0.74 | 4.8 | 25.3 | 129 | 0.95 | 0.65 |
| (c) 2 of 12 | fitted 0.8, out of sample | 71.5 (55.8–86.1) | 0.77 (0.68–0.85) | 6.4 (3.2–9.7) | 23.8 (17.0–31.4) | 132 (106–155) | 0.95 (0.93–0.96) | 0.57 (0.43–0.73) |
| (d) | fixed schedule (main) | 53.3 (40.7–66.6) | 0.58 (0.50–0.67) | 3.0 (1.2–5.2) | 38.7 (29.9–46.7) | 189 (154–216) | 0.91 (0.88–0.94) | 0.78 (0.65–0.90) |
| (d) | fitted 0.5, out of sample | 68.7 (52.7–86.5) | 0.73 (0.64–0.82) | 8.1 (3.8–13.9) | 28.3 (21.4–35.0) | 161 (134–185) | 0.92 (0.90–0.95) | 0.45 (0.31–0.60) |
| (d) | fitted 0.5, in sample | 69.4 | 0.74 | 8.9 | 28.4 | 163 | 0.92 | 0.47 |
| (d) | fitted 0.8, out of sample | 82.0 (62.2–103.6) | 0.87 (0.74–0.99) | 18.0 (10.5–26.6) | 24.9 (18.1–31.5) | 179 (147–211) | 0.90 (0.87–0.93) | 0.38 (0.24–0.52) |

- **The fitted cover is better on most measures, at a higher pure premium.** Out of sample it raises the
  coverage ratio (0.56 → 0.70 for (a), 0.58 → 0.73 for (d)), cuts the shortfall by 27–35% and lowers
  the RMSE for (a), (c) and (d). It costs $14–23 M a year more in pure premium.
- For (b) it trades shortfall for overpayment ($10.4 M a year), and its RMSE barely moves.
- Out-of-sample and in-sample figures are close: with a two-parameter line, the fit does not flatter
  itself much here.
- **Correlation does not show underpayment** (Hartati et al. 2026, survey §2.7, item 7). Every cover has a
  payout-loss correlation of 0.89–0.96, yet the fixed schedule leaves the payout below the loss in 75–97%
  of loss years, and the fitted 0.5 cover in 45–87%. Underpayment is therefore reported beside
  correlation, as they advise.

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

- **Indices (a) and (b) on real days** other than the two replays come from the nearest solver run (main) or
  the emulator (beside it). Neither column has a paid day outside the two storms, so their scores rest on
  two storms.
- **Only nine fused flood days and 129 candidate days**, hence wide intervals. The fused label assumes
  sources independent given the class, but a storm drives calls, claims and news together.
- **Claims** are few in the study area (8 days). Policies cluster in mapped floodplains, and the date rule
  comes from a preprint.
- **Index (c)** rests on 12 sensors in the synthetic years and 1–12 in service on real days. Sensor
  positions are approximate (F5). It cannot be set at the common frequency.
- **Placeholder scales.** The money metrics depend on the limit and the loss-year level.
- **The 100-year exhaustion point rests on 10 weighted years.**
- The emulated years and days carry the emulator's error, which no interval here holds.
- AORC is the rain record of the candidate days, of index (d) and of the emulator column. FT6 names a
  radar screen, and the replays use MRMS radar.

## What a real cover would need in place of each placeholder

Each scale below is a placeholder here, named "placeholder scale" on every figure and in the record. Each
line says who would set the value in a real cover, and from what.

| Placeholder scale | Who would set it, and from what |
| --- | --- |
| Limit (here the 1-in-100 modelled portfolio loss, $2,379 M) | The buyer, from the cash it needs after a flood (grants, repairs, emergency costs); then the risk taker's capacity and price |
| Payment at the trigger (here 10% of the limit) and the linear steps | The buyer and the risk taker together, from the smallest payment worth making and the shape of the buyer's need (the New York pilot reported a 10-step schedule in $100,000 steps) |
| Trigger and exhaustion return periods (here 25 and 100 years) | The buyer, from how often it wants a payment against the premium; the risk taker prices the frequency |
| Index depth (here the city's 4 in class, 0.10 m) | The calculation agent and the buyer, from the depth at which homes in the covered area take damage (claims, surveys, building heights) and from what the data provider can measure |
| 4-connectivity of flooded cells | The calculation agent, from the resolution and processing of the flood footprint actually delivered (satellite or model), stated in the contract's index definition |
| Loss-year level (here the 25-year modelled portfolio loss) | Not a contract term: the analyst judging basis risk, from the buyer's own loss threshold (the loss at which it needs money) |
| Candidate-day screen (here an AORC hour of 10 mm) | Not a contract term: the analyst back-testing the trigger, from a rainfall record's distribution and a check that no flood day falls below it |
| 311 threshold (here above the 99th percentile of dry days) | Not a contract term: the analyst building labels, from each district's call baseline and a review of a sample of days |
| NFIP block-group vintage rule (2020, then 2010) | Not a contract term: the analyst, from FEMA's statement of which census vintage each claim's geoid uses (not found) |

## What changed with CH-36, and what got worse

- **Index (d) no longer pays on 2023-09-29.** 36.6 mm is below the 25-year trigger of 39.5 mm. Its recall
  against the fused label halves, from 0.22 to 0.11.
- **Pure premiums fall** with the rarer trigger. Solver set, (a) to (d): $50.7 M, $43.9 M, $62.3 M and
  $53.3 M, against $73.8 M, $70.8 M, $62.3 M and $96.9 M at 10 years. The $62.3 M for (c) is index (c)
  at 1 of 12 sensors, as it stood at CH-36, which is why it is the same in both lists; since CH-37 the
  main index (c) is 2 of 12 and its pure premium is $54.8 M (table "Pure premium, solver set" above).
- **Coverage ratios fall**, from 0.70–1.03 to 0.46–0.66 as written at CH-36 (0.46–0.61 for the main
  indices since CH-37, see above). **Shortfall rises**, from $18–29 M to $29–45 M
  a year. These are measured against a different loss year ($698 M instead of $31.35 M).
- **(b) misses more loss years.** Its false-negative rate is 0.20 (0.06–0.33), against 0.00 at 10 years.
- **(c) cannot sit exactly at the common frequency.** At 2 of 12 sensors it pays in 3.9% of years, against
  4.0% for the others.
- **The exhaustion point rests on 10 weighted years** of the solver set. It is unchanged, but it is now
  closer to the trigger in years.
- **The emulator column adds no new paid day.** On 2023-09-29 the emulator on AORC rain says the study area
  barely flooded, which disagrees with the solver replay on radar rain.
- **Found in passing, fixed in F9 on 2026-11-29 (`flood/f9-ens`).** In `emulator.predict.run --extra`
  (the 5,000 further years of the 6,000-year sensitivity), `Data.inputs` read the analogue's rain gap from
  the replaced scalars array: `self.scalars[run_rank - 1]` indexed an extra year, not the training storm.
  F8's emulated days avoided this by appending the days after the 1,000 catalogue rows, and are unchanged.
  F9 fixed the gap, predicted the 5,000 years again and regenerated `extended.json`. The 6,000-year column
  above is that rerun; before it, the column read 3.3, 3.0, 2.6, 3.6 and 3.9%. Every other column is
  unchanged.

## What was cut

- No new FV5 re-test of the CH-24 sighting placeholders on more storms. F8 counts 311 requests per day,
  not sightings.


## Decisions taken (Yuri, 2026-11-29; CH-36)

1. All four indices attach at the 25-year level (main); the 10-year level is a sensitivity. Done.
2. A missing news report stays unlabelled (main, 9 flood days); "counts as 0" (13 days) is a sensitivity.
   Kept.
3. The emulator runs on the 129 candidate days as a second column for (a) and (b). Done; the nearest solver
   run stays main (reason in section 7).
4. The placeholder scales are accepted as placeholders and named so in words on every figure, in the record
   and here. Done; see "What a real cover would need".
5. §9 item 6 is reworded in `requirements.md`: the derivative structure is reported by EDF and the press.
   Done.
6. The NFIP block-group rule (2020 first, then 2010) is accepted as a placeholder. Done.

## Decisions taken (Yuri, 2026-11-29; CH-37)

1. Index (c) requires 2 of 12 sensors (main); 1 of 12 is the sensitivity. Done.
2. The loss year follows the trigger's return period (the 25-year loss). Kept.
3. Added as labelled extras: the Saunders comparison (section 2), the fitted expectile cover (section 10,
   a comparison), the rain-source check (section 9) and the insured framings with an illustration
   (`F8-insured-framings.md`).

## Open for Yuri

1. **The rain product a contract on (d) would read** (section 9): AORC and MRMS differ by 13.6 mm in the
   peak hour of 2023-09-29, which decides whether (d) pays.
2. **Choose an insured framing** (`F8-insured-framings.md`).
3. **The F9 defect** in the extra years' analogue gap (section "What changed with CH-36") is fixed and the
   6,000-year sensitivity rerun (F9 report, 2026-11-29 section).


## Checks

- `uv run pytest -q tests/flood` passes, with 28 trigger tests and 17 NFIP tests for F8. The emulator-window
  test needs PyTorch and is skipped without it.
- `ruff check` and `ruff format --check` are clean.
- `python -m flood_lab.gallery` and `python -m flood_lab.page` were regenerated; the page data carries the
  gallery list.
- `tools/ci.sh` ends in "ci: all checks passed".
- Recipes:
  - `just flood-f8-fetch` (network);
  - `just flood-f8-emulated-days` (PyTorch, CPU, 2,143 s);
  - `just flood-f8-rain-check` (PyTorch, CPU, about 2 minutes);
  - `just flood-f8` (offline).
- Run time: years 100 s, numbers 45–95 s, figures and record about 60 s.
- No new Python dependency: matplotlib through `--with` as in F6 and F9, and PyTorch through the existing
  extra `emulator`.
- No solver or ESRI program was run. The five-model training run was not touched: nothing was written
  under `f9/train/` or `f9/predict/`.

## Models and tokens

| Task | Model | Tokens |
| --- | --- | --- |
| Design, contracts, indices, pricing, labels, fusion, scoring, figures, facts verdicts, report | Opus 5.5 (main session) | not available to the session |
| Primary sources for §9 items 6 and 9 | Sonnet | 91,749 |
| NFIP loader, block groups, DELUGE rule, tests, facts | Opus | 160,334 |
| Blind review of the stage | Opus | 163,151 |
| CH-36: 25-year triggers, emulator column, placeholder wording, report revision | Opus 5.5 (main session) | not available to the session |
| CH-37: index (c) at 2 of 12, fitted cover, rain-source check, framings note | Opus 5.5 (main session) | not available to the session |
