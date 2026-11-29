# F8. Triggers, fused labels, basis risk

Date: 2026-11-29, revised the same day for CH-36 (25-year triggers, emulator column, placeholder scales) · branch `flood/f8` (from `flood/demo1-prep`) · plan F8 steps 1–6 and the visual test ·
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
| Sample size printed on every figure | **Pass.** All eight figures print n, and each names the placeholder scales it uses, in words |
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
one year each). In the 6,000-year set it rests on 60 years. Nothing rarer is used.

Triggers, solver runs (main) and the 1,000-year set beside them, 25-year level, 5–95% bootstrap intervals
(1,000 resamples within strata, seed 20261128). In brackets, the 10-year sensitivity:

| Index | Years with a positive index, solver / extended | Attachment, **solver (main)** | Attachment, extended | Exhaustion, solver |
| --- | --- | --- | --- | --- |
| (a) share flooded | 11.5% / 12.4% | **0.00557** (0.00338 to 0.0112) (10-y: 3.93e-5) | 0.00526 | 0.0515 |
| (b) largest connected area | 11.5% / 12.4% | **1,800 m²** (1,075 to 2,525) (10-y: 25 m²) | 1,575 m² | 14,650 m² |
| (c) share of 12 sensors | 5.3% / 4.7% | **1 of 12** (1 to 2 of 12) (10-y: 1 of 12) | 1 of 12 | 10 of 12 |
| (d) peak one-hour rain | 100% | **39.52 mm** (38.0 to 41.9) (10-y: 34.28 mm) | 41.05 mm | 52.18 mm |

**What (c) does.** Its 25-year level exists in the solver set: 1 of 12 sensors. That one step pays in 5.3% of
years, more often than once in 25. The next step, 2 of 12 sensors, pays in 3.9% of years, just short of
once in 25 (4.0%). In
the emulator-on-runs and 6,000-year sets its 25-year level is 0, and the smallest positive value is used.
Index (c) is therefore at the same trigger under both levels, and it cannot be put exactly at a common
frequency.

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
| (a) share flooded | **4.0** (3.0–5.0) | 3.3 (2.5–4.2) | 3.8 (2.9–4.7) | 3.3 (2.9–3.6) | 10.5 |
| (b) largest area | **4.0** (3.0–5.0) | 2.5 (1.9–3.1) | 3.7 (2.9–4.6) | 3.0 (2.6–3.3) | 11.5 |
| (c) sensors | **5.3** (4.2–6.4) | 3.2 (2.4–4.1) | 4.7 (3.7–5.7) | 3.6 (3.3–4.0) | 5.3 |
| (d) peak hour | **4.0** (3.0–5.1) | 4.0 (3.0–5.1) | 4.4 (3.5–5.5) | 3.9 (3.5–4.3) | 10.4 |

Pure premium, solver set, $ M per year (5–95%), with the limit a placeholder scale:

| Index | 25-year trigger | 10-year sensitivity |
| --- | --- | --- |
| (a) | 50.7 (39.7–61.4) | 73.8 |
| (b) | 43.9 (34.4–53.4) | 70.8 |
| (c) | 62.3 (49.5–74.9) | 62.3 |
| (d) | 53.3 (40.3–66.6) | 96.9 |

**What the emulator changes.**
- **Like for like** (the same 150 years with emulated depths), (b) pays in 2.5% of years against 4.0%, and
  (c) in 3.2% against 5.3%. The emulated depths are shallow, about −3.5 cm on average (F9), so fewer years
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
| (c) | 40 / 13 / 0 | 0.00 | 0.014 (0.006–0.022) | 0.66 (0.58–0.73) | 2.2 (1.0–3.4) | 28.8 (21.3–36.5) | 133 |
| (d) | 37 / 3 / 3 | 0.075 (0–0.17) | 0.003 (0–0.007) | 0.58 (0.49–0.67) | 3.0 (1.2–5.3) | 38.7 (30.0–46.8) | 189 |

- In the model, (a) and (d) are the closest to the loss years. (c) never misses a 25-year loss year but pays in
  13 more years. (b) misses 8 of 40. The depth indices agree with loss partly by construction, as both come
  from the same modelled depths.
- **Coverage ratio** = expected payout in loss years / expected loss (EAL $88.9 M). It falls from 0.77–1.03 at
  10 years to 0.46–0.66 here: fewer years pay.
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
| (c) sensors, recorded | 65 (6) | 6 | 0.33 (0.00–0.67) | 0.33 (0.00–0.67) | 0.40 (0.05–0.70) |
| (d) peak hour | 129 (9) | 1 | 1.00 | 0.11 (0.00–0.33) | 0.56 (0.31–0.79) |

The 10-year sensitivity gives the same results for (a), (b) and (c). Index (d) pays on 2 days (recall 0.22).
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
| (c) sensors (FloodNet recorded: 5 of 7 in service) | 0.714 | 1/12 (1/12) | **yes** | 86% | yes |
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
  $53.3 M, against $73.8 M, $70.8 M, $62.3 M and $96.9 M at 10 years.
- **Coverage ratios fall**, from 0.70–1.03 to 0.46–0.66. **Shortfall rises**, from $18–29 M to $29–45 M
  a year. These are measured against a different loss year ($698 M instead of $31.35 M).
- **(b) misses more loss years.** Its false-negative rate is 0.20 (0.06–0.33), against 0.00 at 10 years.
- **(c) cannot sit at the common frequency.** Its trigger stays at 1 of 12 sensors, paying in 5.3% of
  years against 4.0% for the others.
- **The exhaustion point rests on 10 weighted years** of the solver set. It is unchanged, but it is now
  closer to the trigger in years.
- **The emulator column adds no new paid day.** On 2023-09-29 the emulator on AORC rain says the study area
  barely flooded, which disagrees with the solver replay on radar rain.
- **Found in passing, not fixed (F9's code).** In `emulator.predict.run --extra` (the 5,000 further years
  of the 6,000-year sensitivity), `Data.inputs` reads the analogue's rain gap from the replaced scalars
  array: `self.scalars[run_rank - 1]` indexes an extra year, not the training storm. The gap channel of
  those 5,000 emulated years is therefore wrong. F8's emulated days avoid this by appending the days
  after the 1,000 catalogue rows. It touches only the labelled 6,000-year sensitivity. A fix and a rerun
  are F9's to make.

## What was cut

- The conditional-expectile payout of Maier and Scherer was not built.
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

## Open for Yuri

1. **Index (c)** cannot be put exactly at the common frequency: one sensor pays in 5.3% of years, two in
   3.9%. Keep one sensor (as built), or require two?
2. **The loss year now follows the trigger** (the 25-year loss, $698 M). Keep it, or keep the 10-year loss
   for the basis-risk table?
3. **The F9 defect** in the extra years' analogue gap (section "What changed with CH-36") needs a fix and a
   rerun in F9 before the 6,000-year sensitivity is shown.


## Checks

- `uv run pytest -q tests/flood` passes, with 23 trigger tests and 17 NFIP tests for F8. The emulator-window
  test needs PyTorch and is skipped without it.
- `ruff check` and `ruff format --check` are clean.
- `python -m flood_lab.gallery` and `python -m flood_lab.page` were regenerated; the page data carries the
  gallery list.
- `tools/ci.sh` ends in "ci: all checks passed".
- Recipes:
  - `just flood-f8-fetch` (network);
  - `just flood-f8-emulated-days` (PyTorch, CPU, 2,143 s);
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
