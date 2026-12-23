# Mozambique Floods: implementation plan

**Status:** revision of 22 Dec 2026, a draft that waits for the owner's approval, with the state of each stage as the review of that day found it (`docs/flood/reports/MZ-review-2026-12-22.md`). First issued ready for implementation on 15 Dec 2026.\
**Path:** `docs/flood/mozambique_implementation_plan.md`\
**Read first:** `docs/flood/mozambique_requirements.md`. Requirement IDs (FR-n) and section numbers (§n) refer to it.\
**Revised:** 15 Dec 2026 after review (branch `docs/mozambique-review`). 22 Dec 2026: stage states; the decisions of that day (requirements section 12, R1 to R11); M15a and the forward trial as done stages; the schools figure taken out of M15.

## Ground rules

- Each stage writes its tests first and ends with a test-gallery entry carrying a verdict: pass, fail or not judged.
- Time boxes are hard. At the limit, take the stage's cut line and move on.
- File paths, module names and signatures are proposals. Stage M0 confirms them against the repo; the repo wins.
- Stop and ask the owner in the situations listed at the end. Do not guess.
- Scope B starts only after the owner has reviewed the Scope A result.
- Tune on 2013 only. The 2026 run happens once, after the parameter hash is committed. Tuning code cannot read 2026 truth; a test enforces it.
- Every parameter is tagged sourced, inferred, placeholder or verified. Every run records versions and input hashes (§8, rule 1).
- Benchmark-only data stays in its own folder and never reaches `site/` or a commit. Since 22 Dec 2026 data under a non-commercial licence is not benchmark-only for that reason alone: it may be shipped with attribution and a licence line (requirements section 6).

## Schedule

| Stage | Work | Requirements | Time box |
| --- | --- | --- | --- |
| M0 | Inventory, CRC checks, licences, requests | FR-1 | 1:00 |
| M1 | JRC hazard for Mozambique through crc-sdk | FR-2, FR-3, FR-4 | 3:30 |
| M2 | Countrywide exposure by province | FR-4, FR-5, FR-6 | 4:00 |
| M3 | Scoring toolkit and first Chókwè score | FR-7 | 6:00 |
| M4 | Gallery, page, note | FR-8 | 2:00 |
|  | **Scope A total** |  | **16:30** |
| M5 | Domain, terrain, channel, dikes | FR-9, FR-10 | 17:00 |
| M6 | Satellite inventory, truth set, depth from extents | FR-11, FR-12 | 16:00 |
| M7 | Flow forcing, release cases, flow envelope | FR-13, FR-14 | 19:00 |
| M8 | SFINCS build, timing, tuning on 2013 | FR-15, FR-16, FR-17 | 14:00 |
| M9 | Held-out 2026 run, sensitivity, breach replay | FR-18, FR-19, FR-20 | 12:00 |
| M10 | Hazard curves into CRC, damage, impact check, event losses | FR-21 to FR-27 | 25:00 |
| M11 | Walkthroughs and the checking page | FR-28, FR-29 | 12:00 |
|  | **Scope B total** |  | **115:00** |

Proposed, not scheduled: M1b, a GloFAS v5.0 check of the JRC maps (3:00, plus 4:00 conditional), described at the end of this plan.

**State of each stage on 22 Dec 2026** (from the review; verdicts are those of the records)

| Stage | State | Waits on |
| --- | --- | --- |
| M0 | Done 15 Dec. No gallery entry | |
| M1 | Pass, 15 Dec, on crc-sdk 1.2.0 | A run on 1.3.0, which needs the JRC cache |
| M2 | Not judged, 15 Dec. FR-6 cut | A rice map; the Nirandjan cross-check; a WorldPop retry |
| M3 | Pass, 16 Dec | |
| M4 | Done 16 Dec. No gallery entry | The owner's sign-off of Scope A, which this plan asks for before Scope B, is not recorded |
| M5 | Not judged, merged 16 Dec. No dike traced; channel too deep at the owner's review | The dike line and channel depth from the checked research notes, applied in M8 |
| M6 | Pass, merged 17 Dec | |
| M7 | In pull request #16, not merged. Verdict not judged | R1 (the research note) and R2 (every checked 2026 figure and the peak date); the FR-21 pairs are undefined |
| M8 | Steps 1 to 3 in pull request #17, not merged, stacked on #16. Tuning and freeze not started | #16 first; R3 (timing of the real windows) and R4 (the town dike); Q6, Q13; then the owner's go for step 4 |
| M9, M10, M11 | Not started | M8 |
| M1b | Proposal, not approved | Q12 |
| M12, M13 | Named in requirements section 13 only. They have no plan yet: the requirements give one line each, not enough to write steps and a test | The owner's go, then a plan |
| M14 | Later, not started | M10; the route (research prompt, CDT Express, or answers to the trial's questions) is undecided |
| M15a | Built 20 Dec, not judged. Report `docs/flood/reports/MZ15a-coastal-screening.md` | |
| M15 | Later, not started; research checked and merged | M10; sizing with the owner |
| Forward trial | Parts A, B1 and B3 done 20 and 21 Dec; B2 (CDT Express) not done. Findings `docs/flood/mozambique_forward_trial_findings.md` | R6 (the loss run again on a finer grid); a key for B2 |

**Run order:** M0 → M1 → M2 → M3 → M4 → owner review → M5 → M6 → M7 → M8 → parameter freeze → M9 → M10 → M11. M6 and M7 do not depend on each other and may be swapped.

---

## M0: Inventory, CRC checks, licences, requests (1:00)

**Steps**

1. Read `docs/flood/crc-1.0-mapping.md` and the findings register; confirm each call in requirements §4 still behaves as recorded at crc-sdk 1.2.0.
2. Check whether `Impact` accepts two inputs. If not, record that rice loss reduces to a ratio in lab code (§4.3).
3. Check whether any crc-sdk provider serves river discharge for Mozambique.
4. Find the SFINCS and HydroMT-SFINCS versions, the sub-grid setup, the gallery and data-card formats, `provenance.json`, the page generators and the `crc_event_loss` types.
5. GloFAS versions: v5.0 became operational on 9 Dec 2026, so January 2026 is covered by v4.0; confirm on the Early Warning Data Store pages. Test one download each of the v5.0 reanalysis and of v4.0 for January 2026, at Combomune.
6. Read the licence page of every §6 source marked "confirm" or "not verified"; record each.
7. Check one file of each Scope A source downloads from this environment, GLO-30 terrain for the Chókwè domain included (M3 baseline). First fix the lab's HTTPS reads: Python's standard library on the build Mac lacks the root certificate the JRC servers use (GlobalSign Root R46), so the lab's independent reader and the validation monitor cannot reach JRC; use the `certifi` bundle, as crc-sdk's `requests` does. Check 0 (15 Dec 2026) ran with `SSL_CERT_FILE` set to it.
8. Draft the request messages for the owner to send: Fathom non-commercial maps; the Mathe and Persson gauge series, model layers and the Chókwè gauge zero; ARA-Sul's Massingir operating log and rating curves; DNGRH's national hydrological bulletins for 10 to 31 Jan 2026 (Q7, Q11).
9. Confirm stage naming, package location and page location.

**Files:** `docs/flood/mozambique_m0_inventory.md`.\
**Test:** the existing JRC regression and the Brooklyn rain regression pass unchanged.\
**Pass:** inventory complete, both regressions pass, every Scope A source reachable.\
**Fallback:** a Scope A source unreachable or not open: stop and ask.\
**Cut:** step 3.

## M1: JRC hazard for Mozambique through crc-sdk (3:30)

**Steps**

1. Tests first: tiles cover the national boundary; seven return periods present; dropped-pixel count per tile equals the independent reader's count on one test tile.
2. Time one tile through the `JRC` provider and record peak memory. Check 0 read the Chókwè and Guijá box (110,392 pixels with a depth) in 46 s at 520 MB peak, about 0.5 GB per 100,000 pixels; a country read in one piece will not fit in 16 GB. Read in pieces of at most 1 million pixels with a depth. Extrapolate to the country; if over 90 minutes, or if any piece peaks above 8 GB, take the fallback.
3. Read the country in tiles, cached with checksums; aggregate per tile and discard polygons.
4. For any empty tile, check the publisher's coverage with the independent reader (finding CRC-024).
5. Read the permanent-water and spurious-depth layers from the publisher's files (finding CRC-019); build both masks.
6. Record the JRC map version and the GloFAS version behind it (2.1.2 on the v4.0 reanalysis, as of 15 Dec 2026). Confirm crc-sdk still serves 2.1.2, the publisher's current version.
7. Data cards for JRC, EMSR857 and COD-AB; record the JRC licence conflict as "differs".

**Pass:** tests pass; cards complete; timing and peak memory recorded.\
**Fallback (expected):** if the provider is too slow or too large, read the country with the independent reader, run the provider on Gaza province and a random sample of tiles, and report the pixel-level agreement between the two.\
**Cut:** the 75-year and 200-year maps.

## M2: Countrywide exposure by province (4:00)

**Steps**

1. Tests first: a hand-computed 1 km cell; province totals sum to national; population total within 5% of the published figure.
2. Load population, building footprints and cropland, each with a data card.
3. For each return period and depth band, count people, buildings and cropland hectares per province, with and without the spurious-depth mask.
4. Coverage check: flag provinces where footprints per person fall under half the national median.
5. Screening rule for rice-growing areas: mark cells where the map depth implies full submergence; duration is not available at this stage and the output says so.
6. Cross-check infrastructure exposure for Gaza and Chókwè against the Nirandjan database, if its licence allows.
7. Write the province table and a national PMTiles layer.

**Pass:** tests pass; coverage check reported.\
**Fallback:** footprints missing for a province: report people and cropland only there, labelled.\
**Cut first:** step 6; then depth bands (wet or dry only).

## M3: Scoring toolkit and first Chókwè score (6:00)

**Steps**

1. Tests first, on synthetic fields with known answers: hit rate, false alarm ratio, CSI, bias, fractions skill score, block bootstrap and paired bootstrap.
2. Build the scoring module once, for reuse in M9: masks in, scores with intervals out, one truth source at a time.
3. Download the EMSR857 delineations that cover Chókwè and Guijá; record product IDs and acquisition times.
4. Rasterise to the JRC grid; apply the permanent-water mask; restrict to mapped areas of interest.
5. Score all seven return periods; plot CSI against return period; name the best match. Build a terrain-fill baseline from GLO-30 terrain (height above the nearest river cell, water level set to match the observed flooded area) and score it on the same footprint. The terrain here is uncorrected; the vegetation and building correction comes in M5.
6. Fractions skill score at window sizes of 1 to 64 cells; mark the skilful scale.
7. Map of hits, misses and false alarms.

**Pass:** score table with intervals and map produced. No pass or fail threshold; this is the baseline.\
**Fallback:** no EMSR857 product over Chókwè: use the nearest product in the lower Limpopo and say so.\
**Cut:** window sizes above 16 cells.

## M4: Gallery, page, note (2:00)

**Steps**

1. Gallery entries for M0 to M3.
2. One page: province map with a return-period selector; Chókwè comparison map; score table; disclaimer and §11 limitations.
3. A one-page note for the owner: headline numbers, what surprised, what Scope B should change, and the measured crc-sdk read time.

**Pass:** site check passes; note filed.\
**Cut:** the return-period selector.

---

## M5: Domain, terrain, channel, dikes (17:00)

**Steps**

1. Fix and record the domain polygon (§7).
2. Build terrain from Copernicus GLO-30; apply and document a vegetation and building correction.
3. Derive the river centreline and widths; size the channel from a 2-year flow, following the reasoning of Neal et al. 2021 where width and slope allow.
4. Trace dikes, main canals, road embankments and the Macarretane barrage from OSM and imagery.
5. Run a DEM-based embankment detector (relative elevation, slope, curvature); reconcile with step 4 in the structure table.
6. Assign crest levels from DEM ridges; tag each as placeholder.
7. Map the old channels described by Spaliviero et al. 2014 and check they appear in the terrain.
8. Cross-profiles across each dike and the channel.
9. If benchmark terrain is present, plot the difference; never ship it.

**Test:** every structure has a source and a decision; profiles show dikes above the floodplain; the channel is continuous.\
**Pass:** test passes.\
**Fallback:** dikes not visible in the DEM: carry two variants, with and without a uniform 2 m dike.\
**Cut:** step 7, then step 9.

## M6: Satellite inventory, truth set, depth from extents (16:00)

**Steps**

1. Inventory every acquisition over the domain for the three flood windows, from the §6 satellite table: sensor, time, coverage, cloud, access.
2. Plot acquisition times against the M7 hydrographs once those exist; until then against reported peak dates.
3. 2026: EMSR857 products; Copernicus Sentinel-1 flood monitoring; own water maps from NISAR and Sentinel-2 where usable; SWOT water levels.
4. 2013: Landsat, MODIS, the Global Flood Database and the ASTER scene of 25 January; any analyst-made extents.
5. 2000: the published Radarsat-1 extent, the Global Flood Database and MODIS.
6. Keep each source as its own layer with its own data card. Do not merge.
7. Build and publish the permanent-water mask.
8. Run FLEXTH on each extent for a depth raster; record the DEM used.
9. Put all 2026 layers where tuning code cannot read them; add the FR-16 test.

**Pass:** acquisition table per event; at least one extent per event in the domain.\
**Fallback:** an event with no extent is "not judged" for extent and used for level only.\
**Cut:** own NISAR and Sentinel-2 water maps; then MODIS for 2013.

## M7: Flow forcing, release cases, flow envelope (19:00)

**Steps**

1. Extract GloFAS v5.0 daily flow at Combomune and on the Elefantes below Massingir for the 2000 and 2013 windows; note whether Massingir is in the v5 reservoir list. Record the GloFAS version on every hydrograph.
2. Extract the January 2026 Limpopo flow from both GloFAS v4.0 and v5.0 where each covers it (M0 step 5); the version used is decided under Q13 before the M8 parameter freeze.
3. Build the 2026 Elefantes branch as three cases peaking on 15 to 16 January at 10,000, 14,000 and 17,000 m³/s, and optionally 15,000 m³/s. Since Q14 (owner, 19 Dec 2026) these are the sensitivity runs; the 2026 run itself is forced by GloFAS v5.0 on the Elefantes. Before that is relied on, test v5.0 against every checked 2026 figure and against the reported date of the peak (R2, 22 Dec 2026). Shape each from the reported points: about 1,000 m³/s on 12 Jan, 8,000 on 14 Jan, the peak, 5,000 on 18 Jan, 6,500 on 19 Jan, about 3,000 on 21 Jan, then 1,000 to 3,000 to month-end. Do not hold a peak for days. Tag each "inferred from official statements" (requirements §6).
4. Extract Google GRRR and GEOGLOWS flow at the same points, if reachable and licensed; pin version and date.
5. Fit return levels per source with intervals; state record length and distribution; label extrapolations. Show GloFAS's published trend-adjusted v5.0 thresholds beside the lab's fit.
6. Tabulate peaks and dates beside reported values for each event; flag disagreements. For 2026, compare the Combomune flow plus each release case with the combined-flow checks of §6 (11,000 to 22,000 m³/s below the confluence on 15 to 16 Jan).
7. Define the return-period inflow pairs for FR-21: 10, 20, 50 and 100 years from the GloFAS return levels, same return period on both branches, and one independent-peaks case at 100 years. Label the 100-year flow as extrapolated. Before M10, review with the owner whether to also run the GRRR and GEOGLOWS return levels (up to eight more runs).
8. If the gauge series requested in M0 has arrived, compare it with all three sources.
9. Reported flows and levels to add to the step 6 table, as leads from the context report (`docs/research/deep-research/mozambique-story-context-2026-12-17.md`). Use each only once `docs/research/mozambique-story-context-checked.md` marks it read at its source:
   - 2000 peak flow at Chókwè: the sources disagree. Dgedge (2022) gives 9,214 m³/s for Chókwè in one place and for Xai-Xai in another, so it is not used as the Chókwè peak (checked: contradicted). Other values are an estimate of 19,967 m³/s at Chókwè and 12,973 m³/s in the Sinate thesis abstract. Tabulate all three beside the GloFAS 2000 peak as a range, not a target;
   - a 5-year flood at gauge E-35 (Chókwè) of 3,639 m³/s (a UEM/WaterNet working paper), against the lab's fitted 5-year level;
   - 2013 level at Chókwè of 9.8 m on 23 January (not stated to be the peak);
   - 2026 crest at Chókwè reported without a date: record it as undated and do not use it to time the hydrograph;
   - a staff gauge that reads only to 10 m is at the Macarretane weir, not at E-35. A thesis gives 13 m in Chókwè district in 2000 (cited to WMO 2012).

**Test:** hydrographs are continuous and non-negative; peak dates fall inside the reported flood windows.\
**Pass:** test passes; envelope table produced.\
**Fallback:** GloFAS misses an event peak by more than 5 days or a factor of 2: stop and ask.\
**Cut:** GEOGLOWS; then GRRR.

## M8: SFINCS build, timing, tuning on 2013 (14:00)

**Steps**

1. Scripted build with HydroMT-SFINCS in sub-grid mode: grid, sub-grid tables, roughness from land cover, structures from M5, boundaries from M7.
2. Time one run; fix the grid so one event run takes under 20 minutes on the owner's laptop.
3. Write depth, duration above 0.1, 0.5 and 1.0 m, and maximum velocity for every run.
4. Run 2013 with defaults; score against each 2013 truth source.
5. Tune channel depth, floodplain roughness and dike crest offset within logged ranges, at most 12 runs. Before this step (owner, 22 Dec 2026): the Chókwè town dike is traced from `docs/research/mozambique-dikes-checked.md` (R4), and the real 2000 and 2013 windows are timed on the grid as built, so that grid and time limit are decided on measured figures (R3).
6. If manual tuning does not converge, consider Bayesian calibration on binary flood extents (Balbi and Lallemant 2023) within the same run cap.
7. Run 2000 once with the tuned set; report level and extent as a check. Compare levels at Chókwè with the reported values in M7 step 9 (the 10 m gauge ceiling, 9.8 m on 23 January 2013).
   Dikes, from the checked note: the Xai-Xai dike ruptured in 2026. In the Chókwè irrigation scheme breaches were reported (district administrator, INIR, O País), but none is placed in the river dike that protects the town. The breach replay (M9 step 7) uses these reports as leads to locate breaches in the scheme; Xai-Xai is revisited with Q6.
8. Freeze the parameter set; commit it with its hash.

**Test:** mass balance closes within 1%; no 2026 file is opened; frozen parameters lie inside their ranges.\
**Pass:** tests pass and the hash commit exists.\
**Fallback:** 2013 does not reach CSI 0.40 after tuning: stop and ask before M9.\
**Cut:** step 6.

## M9: Held-out 2026 run, sensitivity, breach replay (12:00)

**Steps**

1. Rank the 2026 truth sources by the written criteria in §8 and commit the ranking table.
2. Run January 2026 once with the frozen set and the Elefantes forcing of Q14 (GloFAS v5.0, subject to R2).
3. Score against each truth source with the M3 toolkit; score the JRC and terrain-fill baselines on the same footprint; compare by paired bootstrap.
4. Report depth error against the FLEXTH rasters and level error against any SWOT or gauge levels.
5. Apply the §8 verdict rules and record the result as found.
6. Sensitivity runs: the low and high release cases (and 15,000 m³/s if built), dike crest ±0.5 m, roughness low and high, channel depth low and high.
7. Breach replay, only after step 5: locate breaches from before-and-after imagery or official records, open each at its observed time, rerun once, score beside the no-breach run. "Not judged" if none can be located.
8. Error-budget figure for extent score, peak level and loss.

**Pass:** verdict recorded and figure produced, whatever the verdict.\
**Fallback:** none. Do not retune after seeing the 2026 score.\
**Cut:** roughness sensitivity.

## M10: Hazard curves into CRC, damage, impact check, event losses (25:00)

Work in this order; the cut line removes from the end.

**Steps**

1. Tests first: a hand-computed building, hectare and road segment; a non-decreasing check on every cell.
2. Return-period runs at the four M7 inflow pairs, with the independent-peaks run reported as a sensitivity and not loaded; apply a running maximum per cell; load with `Dataset.from_raster`.
3. Assets: buildings, population cells, crop cells, roads, bridges, power and health sites as `Assets`.
4. Buildings: three curve families as `Impact.tabulated`; expected annual damage and per-event damage; report the spread.
5. People affected by depth band and district for each event. Also tabulate hectares per land-cover class in the Mathe and Persson depth classes (§7), for the comparison in M11.
6. Crops: rice by depth, duration and growth stage; maize with a duration sensitivity; calendar and prices tagged as placeholder.
7. Infrastructure: curves from the Nirandjan database; assets with no fitting curve stay as counts.
8. Impact check: one row per quantity and per source, with definition, ratio and verdict; district figures for Chókwè and Guijá looked up here. Values for Chókwè district, read at source (`docs/research/mozambique-story-context-checked.md`):
   - flooded share of the district 88% and 2,258 km² (the administrator). These two disagree: 2,258 km² is 91.6% of INE's 2,466 km². Compare against the modelled 2026 extent clipped to the district;
   - people affected 170,000 (district administrator) against 39,500 (UNICEF): keep both rows with their definitions; they differ by a factor of 4;
   - population denominator: INE projection 240,560 for 2024 (243,544 for 2025), cross-checked with the GHSL population inside the district.
9. Event-loss table for the three events in the `crc_event_loss` format; loss distribution through `Distribution.empirical` where an annual view is shown.

**Pass:** tests pass; ratio table complete; event-loss totals equal the damage sums.\
**Fallback:** only national figures exist: compare shares and mark "not judged".\
**Cut:** power assets; then bridges; then the maize duration sensitivity.

## M11: Walkthroughs and the checking page (12:00)

**Steps**

1. The four explainer pages are replaced (owner, 22 Dec 2026) by the Story, the Risk Explorer and the report, which exist (FR-28, FR-30, FR-31). What M11 adds to them: chapters on the model, the verification and the damage, once M8 to M10 give results.
2. Three-flood comparison maps; animated 2026 inundation with hydrograph and satellite acquisition times; loss breakdown with curve-family spread.
3. The "how it was checked" page: one entry per §8 protocol rule, linked to evidence; the comparison with Mathe and Persson 2026.
4. Fresh-eyes review of each page; file the note and fix what it finds.
5. Update `AGENTS.md`, the flood plan index and the release notes; propose the upstream items of §4.4 as a short note.

**Pass:** site check passes; review notes filed.\
**Cut:** the animation.

## M14 (later, not started): Climate storylines for Chókwè (15:00 to 25:00)

Added 17 Dec 2026 at the owner's request; not to be worked on until the owner starts it. It runs after M10. It reuses the frozen M8 model and the M10 chain, and changes only the inflows.

**Steps**

1. Research first, through Claude Research under the research rule. Questions:
   - Which open sources give projected Limpopo and Elefantes flows or change factors for annual maxima: Mathe and Persson 2026 (HYPE driven by regional climate models, RCP 4.5 and 8.5, 2065 to 2099), ISIMIP global hydrology runs, or GloFAS or other climate-driven runs?
   - Which emissions scenarios, periods and models does each cover, and under which licence?
   Check the report at its sources before any value sets an input.
2. Choose two or three storylines, for example a mid-century and a late-century period under a middle and a high scenario. Spell out the disagreement between models rather than averaging it away (Mathe and Persson report 100-year flows from 5,178 to 128,630 m³/s across models).
3. Change factors: apply each storyline's change in annual-maximum flow to the M7 return-period flows on both branches. Keep the present-day Massingir operating rule, and label it as an assumption.
4. Rerun the M10 return-period runs per storyline with the frozen M8 parameters. Load the results into CRC as depth-frequency curves next to the present-day ones; every cell must be non-decreasing.
5. Rerun damage and people affected per storyline. Report each against present day, as a range across models, never as one number.
6. Page: a short "what changes later this century" chapter, with the disagreement shown and the method stated.

**Test:** the present-day storyline (change factor 1) reproduces the M10 curves exactly; curves are non-decreasing; no change factor comes from an unchecked source.\
**Pass:** curves and damage for each storyline, with the range across models.\
**Fallback:** if no open source gives flow changes for the Limpopo, stop and ask; do not derive them from rainfall alone without the owner's decision.\
**Cut:** the page chapter; then the second scenario.


## Forward trial (done 20 and 21 Dec 2026, a trial): future climate from CRC Open

A stage of its own beside the M stages, with its own plan: `docs/flood/mozambique_forward_crcopen_cdt_plan.md`.
Requirements FR-34 and FR-35. Done: part A (the notebook `docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb`), B1
(the paired loss run on a placeholder book, Chókwè and country) and B3 (the findings note
`docs/flood/mozambique_forward_trial_findings.md`), then the country files, the Story chapters "The future" and "By
decade" and the Risk Explorer's Future tab. Not done: B2, CDT Express, which waits for a key. The trial has no gallery
entry. Its generators need the cache `data/cache/flood/mozambique/forward/` and are outside `just regen`, except
`story_future`.

Open after the review of 22 Dec 2026: the loss run is repeated on a finer probability grid on the projections
computer, and until then the loss figures carry a line that they are biased upward (R6); the loss files are to state
release, licence and attribution; the findings note's question on refused cells is to be reworded, because the
refusal comes from this run's settings.

## M15a (built 20 Dec 2026, screening): Coastal flooding today, from published maps

State: built, verdict not judged, requirement FR-33. Open points are in the report: land the river map counts as
permanent water is not counted; the two maps disagree widely at Beira; no water level could be derived.

A screening stage beside M15, not part of it; M15 below stays as written. It reads two published coastal maps instead
of building a model: WRI Aqueduct Floods (coastal, historical baseline, no subsidence, about 1 km, nine return periods)
for the whole coast, and Deltares Global Flood Maps (MERIT-DEM, sea level 2018, 1 km and 90 m) as a second opinion at
Beira. It counts land, people, buildings and cropland on the sea-flooded land with M2's grid and rules, compares the
sea map with the JRC river map at 100 years (compared, not added), measures how far the two maps agree at Beira
(critical success index), and states that neither file gives a water level to set against the Idai marks (E5). Spec:
`docs/flood/work-items/mozambique-coastal-screening.md`; code `flood_lab.mozambique.coastal`, `coastal_sources` and
`flood_lab.checks.m15a_coastal` (`just flood-m15a`); record `m15a.json`; report
`docs/flood/reports/MZ15a-coastal-screening.md`; page data `site/mozambique/coastal/coastal.json`. Its sea depth classes
(0.5, 1, 2 m) are placeholders. Forward projections of the same maps follow on the other computer with CRC Open.

## M15 (later, not started): Coastal flooding and its damage, Beira first (not sized)

Added 18 Dec 2026 at the owner's request ("lets first find out if it is an issue"), and written out the same day once
the research came back: the owner asked to plan coastal damage work beside the river work. Evidence:
`docs/research/mozambique-coastal-checked.md` (40 of 50 statements read at source).

**Why.** Nationally coastal flooding is smaller than river flooding: the World Bank profile models about US$70 million
a year of surge damage to buildings against about US$500 million for river floods (V1, V2; different hazard models,
so an order of magnitude only). Locally it is not: around Beira and the Púnguè and Búzi estuary mouths the sea is the
largest flood risk (V11, V12); the five worst of 11,845 synthetic cyclones in Benito et al. 2024 all land near Beira
(V9). An earlier argument from a schools study is taken out (22 Dec 2026): its authors withdrew the coastal damage
values behind it (`docs/research/mozambique-coastal2-checked.md`, A2 and A3). Chókwè needs no coastal input
(V18, inference); Xai-Xai is at most a boundary sensitivity (V23).

**Scope.** A coastal module for Beira and the Púnguè and Búzi mouths: hazard and damage, with the tools of M7 to M10
(SFINCS, CRC `Dataset.from_raster`, the same asset tables and damage functions). Quelimane second, without
validation data. Not in scope: the whole coast, wave run-up, erosion.

**Steps**

1. Tests first: a still-water test where a fixed sea level floods exactly the cells below it; a storm tide series
   whose peak equals the COAST-RP return level at its point; damage in a hand-computed building at a coastal depth.
2. Data, each with a data card: COAST-RP v2 storm tide return levels (CC BY 4.0, D1); CoDEC or GTSM tide and
   non-cyclone surge (CC BY 4.0, D3, D4); DeltaDTM v1.1 terrain below 10 m (CC BY 4.0, D6; not FABDEM); the Idai
   high-water marks (Nederhoff 2024, E5) and a Sentinel-1 extent for validation. Tide-gauge records only if their
   terms allow (D8).
3. Model: a SFINCS domain around Beira, forced at sea by storm-tide hydrographs and upstream by GloFAS flows on the
   Púnguè and Búzi (as in M7). Compound runs, sea alone and river alone, so the share of each driver is reported.
4. Check against Idai 2019: the two high-water marks (2.9 m above mean sea level on the open coast, 3.6 m in the
   estuary) and the satellite extent; Idai came at neap tide (E6), so also a spring-tide variant as a what-if.
5. Return-period maps (storm tide plus river) loaded into CRC; a running maximum per cell, as in M10.
6. Damage: buildings, people, cropland and roads with the M10 damage functions; expected annual damage and the Idai
   event loss; the sea's share and the river's share side by side, and set against the World Bank national figures
   (V1, V2) as a check of order, not a target.
7. Sea-level rise as a what-if: the storm-tide maps raised by the CCKP projections (0.24 m by 2050 and 0.75 m by
   2100 under SSP3-7.0, S2); the location of that projection is not known (S4), so it is labelled national.
8. Story: a coastal chapter, Beira at Idai, built like the Chókwè chapters; every outside fact through the ledger.

**Pass:** tests pass; Idai marks reproduced within the stated error of the terrain (DeltaDTM MAE 0.43 m) or the miss
explained; damage table by driver complete.\
**Fallback:** COAST-RP does not resolve the Pungwe mouth: use the nearest coastal point and say so.\
**Cut:** Quelimane; then the sea-level what-if; then roads.\
**Before it starts:** a research prompt for the open questions in the checked note (the Deltares 2017 coastal
hazard data, the raw Idai marks, tide-gauge terms) and a sizing with the owner. It follows M10, so that the damage
functions exist.

---

## Definition of done

**Scope A**

- M0 to M4 have gallery entries. Open on 22 Dec 2026: M0 and M4 have none.
- The owner has reviewed the Scope A result (ground rules). Open on 22 Dec 2026: the review is not recorded anywhere.
- Province table and Chókwè baseline score with intervals are on the page.
- Data cards exist for every source used.
- Existing regressions unchanged.

**Scope B**

- M5 to M11 have verdicts.
- The parameter-hash commit precedes the first model run on 2026.
- The 2026 held-out verdict is published with the error budget.
- The impact ratio table is complete.
- Every §8 protocol rule has evidence linked from the checking page.
- `provenance.json` is complete; no benchmark-only data is in `site/` or a commit.

## Stop and ask; do not guess

- A Scope A source is unreachable, or its licence page does not allow redistribution.
- An existing regression changes.
- The JRC provider returns no data, a different version, or cannot finish the country inside its box and the fallback also fails.
- No EMSR857 product covers Chókwè.
- No operational flow product covers January 2026.
- GloFAS misses an event peak by more than 5 days or a factor of 2.
- One SFINCS run exceeds its time box at the coarsest acceptable grid.
- 2013 does not reach CSI 0.40 after tuning.
- Anything would require running the model on 2026 before the hash commit, or retuning after it.
- A reported figure used in requirements §14 cannot be found at its source.
- The run cap of 40 would be exceeded.

## Expected shape of the result (a prior to test, not a result)

- The JRC map will over-predict extent where dikes held and under-predict where they breached.
- The best-matching JRC return period for 2026 will be at or above 100 years.
- The 2026 score will be most sensitive to the Elefantes release case and to dike crest levels.
- Scores will differ between satellite sources by as much as between model variants.
- Modelled affected population will exceed reported counts, because reports count people registered or assisted.

---

## Proposed addition, not approved: M1b, GloFAS v5.0 check of the JRC maps (3:00, plus 4:00 if part 2 runs)

**Status:** proposal of 15 Dec 2026 for the owner's decision. Not in the schedule or the totals above. Q12 (15 Dec 2026) deferred comparing flows between GloFAS versions ("not right now", not a rule); this stage is that comparison. If accepted, it needs a new FR and a Q12 update in the requirements.

**Why.** The JRC maps 2.1.2 are built on the GloFAS v4.0 reanalysis, and no JRC map built on v5.0 has been published or announced (searched 15 Dec 2026: JRC catalogue, JRC download folder and changelog, CEMS wiki, CEMS talks of Sep and Dec 2025). The countrywide result (M1, M2) labels JRC maps by v4.0 return periods. The Chókwè model (M7 to M10) uses v5.0 return levels. Rebuilding the global maps on v5.0 is out of scope: the JRC method runs LISFLOOD-FP at points every 2 km on every river above 500 km², for 7 return periods. This stage instead measures how far the v4.0 return periods differ from v5.0 in Mozambique. Where they differ, it relabels the JRC scenarios by their v5.0 return period, with no hydraulic runs.

**Part 1: does v5.0 change the answer? (3:00)**

1. Tests first: annual maxima from a synthetic daily series; a fitted return level matches a hand computation; v4.0 and v5.0 extracts share the same grid cell (both 0.05°).
2. Download annual maxima of daily discharge from both reanalyses on the common period 1980 to 2025, for the Mozambique bounding box, from the Early Warning Data Store. Pin version and download date.
3. Check points: Combomune, the Elefantes below Massingir, Chókwè, Xai-Xai, and the largest gauged or named reaches on the Zambezi, Save, Búzi, Púnguè, Licungo and Rovuma (one cell each, chosen on the drainage network by upstream area; record the cell and its upstream area for both versions).
4. Fit the same distribution to both versions with CRC's fit (as in FR-14), on unadjusted maxima. Do not use GloFAS's published v5.0 thresholds here, because they are trend-adjusted. Show them beside the fit as context only.
5. For each point, tabulate the v4.0 and v5.0 flows at 10, 20, 50, 100 and 500 years, the ratio v5/v4 with intervals, and the v5.0 return period of each v4.0 flow ("the JRC 100-year map is a v5.0 *n*-year map here").
6. Note where reservoir modelling changed between versions (Massingir, Cahora Bassa, Kariba upstream). v5.0 models many more reservoirs, so a large ratio below a dam is expected and is not an error.

**Decision rule (proposed, owner to confirm).** If every ratio at 10 to 100 years lies within the fit's 90% interval, or within ±15% where the interval is narrower, the countrywide result keeps the v4.0 labels and states that they are consistent with v5.0 at the checked points. Otherwise part 2 runs for the river systems that fail.

**Part 2: relabel the JRC scenarios by v5.0 return period (4:00, only if part 1 fails somewhere)**

1. Tests first: relabelling is the identity where v4.0 and v5.0 flows are equal; relabelled depth never decreases with return period in any cell (FR-21 rule).
2. Map each JRC river reach to its GloFAS cell, and so to its river system from part 1. Use the coarsest assignment that holds: one shift per river system, not per pixel.
3. For each failing system, assign each JRC map its v5.0 return period from the part 1 table. Interpolate depth between the bracketing JRC maps (in log return period) to produce depths at the standard return periods.
4. Write the relabelled maps as a lab product, never as a JRC release: own data card, the JRC licence carried over (ODbL, see requirements §6), "derived from JRC 2.1.2 by return-period relabelling to GloFAS v5.0" in provenance. crc-sdk still reads only 2.1.2. The lab reads the relabelled rasters as its own files.
5. Rerun the M2 province table for the affected provinces only. Show v4.0-labelled and v5.0-relabelled exposure side by side.
6. Rescore the M3 Chókwè comparison with the relabelled maps. Report whether the best-matching return period moves.

**Pass:** part 1 table with intervals produced, and the decision written down. If part 2 runs: tests pass, both exposure tables shown.\
**Fallback:** the v4.0 reanalysis is no longer downloadable for the full period (it is a legacy version produced for 10 months after 9 Dec 2026): use the check points' v4.0 return levels from any pinned earlier extract, or stop and ask.\
**Cut:** the northern rivers (Licungo, Rovuma); then part 2 step 6.\
**Limitation to print if part 2 runs:** relabelling changes which flood a map stands for, not its shape. The inundated area still comes from v4.0-era hydrographs and JRC's terrain and channels. Where v5.0 changes flood volume or duration, not just peak, the relabelled map is an approximation.

**Where it would sit:** after M1, before M2, in Scope A. Part 1 can also run at any later stage stop. If it waits until after M2, M2 is rerun only for the provinces part 2 touches.
