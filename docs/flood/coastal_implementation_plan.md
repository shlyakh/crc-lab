# Coastal flood (storm surge + tide) — implementation plan

**Status:** draft for build, 30 Nov 2026.
**Proposed path:** `docs/flood/coastal_implementation_plan.md`
**Read first:** `docs/flood/coastal_requirements.md`. Requirement IDs (FR-n) and section numbers (§n) below refer to it.

## Ground rules

- Each stage writes its tests first.
- Each stage ends with a test-gallery entry carrying a verdict: pass, fail or not judged.
- Time boxes are hard. At the limit, take the stage's cut line and move on.
- File paths, module names and function signatures here are proposals. Stage C0 confirms them against the repo's existing conventions; the repo wins.
- Stop and ask the owner in the situations listed at the end. Do not guess.

## Schedule

| Stage | Work | Time box |
|---|---|---|
| C0 | Inspect the repo | 0:45 |
| C1 | Datum harness and hazard curve | 1:45 |
| C2 | Boundary and Sandy replay | 1:15 |
| C3 | Ladder runs | 2:00 |
| C4 | Bathtub cross-check (cut first) | 0:30 |
| C5 | Depth-frequency and threshold cases | 1:00 |
| C6 | Loss, measures, combination | 1:45 |
| C7 | Gallery, page, slide | 1:00 |
| | **Scope A total** | **10:00** |
| | With C4 dropped and a 5-rung ladder | 8:40 |
| C8 | Optional coastal parametric cover | 3:00 |
| C9–C13 | Scope B, buildings parity | 26–34 h |

**Run order:** C0 → C1 → C2 → C3 → (C4) → C5 → C6 → C7 → (C8).

---

## C0 — Inspect the repo (0:45)

**Inputs:** the repo.

**Steps**
1. Find the SFINCS model setup: `sfincs.inp`, any HydroMT config, grid, mask, roughness and subgrid files. Note the SFINCS and HydroMT-SFINCS versions in use.
2. Find the asset table and the four substation records (points or polygons).
3. Find the four substation curve families (Nirandjan, Williams min, Williams max, Bor).
4. Find the pushforward → expected annual loss → break-even code and its function signatures.
5. Find the test-gallery format, including the exact verdict wording.
6. Find the stage naming used in `docs/flood` and adopt it.
7. Check whether any CRC 1.1.0 provider carries coastal or extreme-sea-level data: search the provider catalogue for "coastal", "surge", "sea level", "tide". If one does, note its resolution; it can serve only as a boundary-level cross-check.
8. Time one existing SFINCS run, to size C3.

**Files:** `docs/flood/coastal_c0_inventory.md`.

**Test:** the existing rain-only result for the lead substation reproduces (wet in 3.3% of years; deepest water 0.50 m).

**Pass:** inventory complete and the regression passes.
**Fallback:** if the regression fails, stop and ask.
**Cut:** none.

---

## C1 — Datum harness and hazard curve (1:45)

**Inputs:** NOAA CO-OPS datums for 8518750 and 8516945; CHS curves for save points 13898 and 11781; FEMA K-48 / K-49 values (§12.1).

**Steps**
1. Write `coastal/datums.py` with `to_navd88(value, datum, station="8518750", unit="ft")` and the inverse. Fetch the datums from the CO-OPS `datums` product and compare with the constants in §3.
2. Download the CHS still-water hazard curves, mean and 95% confidence limit. Confirm that 13898 is the nearest suitable save point to about 40.705 N, −73.975 W; if a nearer one exists, use it and record why.
3. Write `coastal/hazard.py` with:
   - `load_chs(save_point, conf)` returning return period versus level in m NAVD88;
   - `hazard_band()` returning low, central and high curves, each shifted +0.10 m to 2026 mean sea level, with a log-linear interpolator in return period.
4. Low curve: FEMA K-48 / K-49 four-point curves, with NOAA's gauge levels at the frequent end.

**Tests**
- FR-1 numbers: Sandy 14.06 ft MLLW → 11.29 ft NAVD88; MHHW → 2.28 ft NAVD88.
- Curves monotone.
- Compare downloaded CHS values with the planning values in §12.1. The download is authoritative; flag any difference above 0.3 ft.

**Pass:** tests pass and curves are monotone.
**Not judged:** CHS export unavailable.

**Visual:** hazard band plot with FEMA K-48, K-49, NOAA and Orton points overlaid, and a datum stick diagram.

**Fallback:** if CHS has not yielded data within 45 minutes, stop and ask the owner to export it by hand; meanwhile continue with the FEMA K-48 / K-49 curves as central.
**Cut:** drop The Battery save point.

---

## C2 — Boundary and Sandy replay (1:15)

**Inputs:** existing SFINCS model; CUDEM tile; Battery 6-minute water level, 2012-10-27 to 2012-10-31, NAVD88, metric, GMT; USGS marks; MOTF depth grid.

**Steps**
1. Merge CUDEM bathymetry under the existing lidar for the river cells. Check the seam.
2. Set mask value 2 on the East River open edge. Place boundary points in water deeper than about −5 m where the domain allows.
3. Write the boundary files (`sfincs.bnd`, `sfincs.bzs`) with HydroMT-SFINCS `setup_waterlevel_forcing`, or the equivalent in the version found in C0.
4. Keep building footprints blocking flow, as in the rain model. Turn rain forcing off.
5. Run the replay with a 6-hour spin-up.
6. Pull the STN marks inside the domain. Verify KIN-504, KIN-604 and KIN-605 against §12.2. Check whether KIN-510 falls inside the domain. Do not use KIN-724.
7. Sample the MOTF depth grid at each substation and compute the extent hit rate.
8. Record the modelled Sandy depth at each of the four substations.

**Files:** `coastal/sandy_replay.py`; `data/coastal/sandy_hwm.csv`.

**Tests**
- Boundary peak is 11.29 ft NAVD88 ± 0.01.
- Ground check at KIN-504 (§9).

**Verdict:** by the rules in §9.

**Visual:** peak-depth map with marks and residuals, MOTF extent outline, and the four substations.

**Known pitfall:** bulkheads, pier decks and the Navy Yard dry docks are not represented correctly in bare-earth lidar. If the replay floods too early along the pierhead, burn the bulkhead crest into the grid as a line and record that it was done.

**Fallback:** a connected bathtub at the observed mark level.
**Cut:** skip the MOTF extent score and mark it not judged.

---

## C3 — Ladder runs (2:00)

**Inputs:** the C2 boundary setup; the Sandy hydrograph shape.

**Steps**
1. Build the ladder hydrograph: take the observed Sandy water-level series as the shape and rescale it so its total peak equals the target level. The targets are total still-water levels, tide included. Do not add tide on top.
2. Run 9 peaks: 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0 and 5.5 m NAVD88.
3. For each run store the maximum depth at each substation, both at the site point and as the maximum over the site footprint.
4. Save the maximum-depth rasters; Scope B reuses them.
5. Write `transfer_functions.csv`: peak level versus depth per substation.

**Tests**
- Depth is non-decreasing with peak at every site.
- At the first wet rung, depth ≈ peak − ground within ±0.3 m.
- The 3.5 m rung is consistent with the Sandy replay (peak 3.44 m).

**Pass:** all tests pass and no site is wet below its first wetting level.

**Visual:** depth-versus-peak curve per substation.

**Fallback and cut:** 5 peaks (2.0, 3.0, 3.5, 4.0, 5.0 m); saves about 0:50.

---

## C4 — Bathtub cross-check (0:30; cut first)

**Steps:** flood all cells below each ladder level that are connected to the river on the 1 m lidar; read depth at each substation.

**Pass:** SFINCS depth ≤ bathtub depth + 0.10 m at each site. Flag any site where SFINCS exceeds the bathtub by more than 0.2 m.

**Visual:** the two transfer curves overlaid per site.

---

## C5 — Depth-frequency and threshold cases (1:00)

**Inputs:** C1 hazard band; C3 transfer functions.

**Steps**
1. Write `transfer(site, case)` returning a monotone function from still-water level to depth.
   - Unprotected: the C3 transfer function.
   - Protected (Farragut only, DL = 4.27 m NAVD88): depth is 0 below DL, and the C3 transfer function at or above DL.
2. Compose with each hazard curve (low, central, high) to get depth at 2, 5, 10, 25, 50, 100, 250, 500 and 1000 years.
3. Represent dry years as an exact point mass at depth 0, with P(dry) = 1 − 1 / T_wet, where T_wet is the return period at which water first reaches the asset.
4. Build the CRC object with `QuantileCurve.from_quantiles`, exactly as the rain pipeline does. Stop at 1000 years or the top of the ladder, whichever comes first.

**Tests**
- FR-6: P(wet) equals the hazard exceedance at the wetting level to ±1e-6.
- Farragut protected: P(wet) equals the exceedance probability at 4.27 m.
- Curves monotone; nothing beyond 1000 years or the ladder top.

**Files:** `coastal_depth_curves.json`.

**Visual:** depth-frequency per site, both cases, with the rain curve overlaid.

**Cut:** central source only.

---

## C6 — Loss, measures, combination (1:45)

**Inputs:** C5 curves; four curve families; replacement values [P]; 7% rate.

**Steps**
1. Reuse the existing pushforward → expected annual loss → break-even code unchanged.
2. Run four curve families × two out-of-service depths (1.25 m, 0.5 m) × the threshold cases.
3. Apply the raise:
   - unprotected: depth − 0.9 m;
   - Farragut protected: DL raised from 4.27 m to 5.17 m.
4. Combine with rain per FR-8. Seed 20261130. Use the same 1,000 year IDs as the rain set, paired by an independent shuffle; sample the coastal annual maximum per year by inverse transform from the hazard curve.
5. Saltwater sensitivity [P]: rain-case damage × 0.31 (range 0.17–0.80), coastal unchanged.
6. Print the cost benchmarks from §12.6 beside the break-even figures.

**Tests**
- FR-7: rain-only numbers unchanged.
- FR-8: analytic P(wet) matches simulation; combined expected annual loss equals the sum.
- Expected annual loss is non-negative and ordered (Williams min ≤ Williams max).
- Break-even is 0 where the expected annual loss is 0.

**Files:** `substation_coastal_results.csv`.

**Visual:** expected-annual-loss bars for rain, coastal and combined; headline table.

**Cut:** drop the 0.5 m sensitivity from the figure (keep it in the table); move the combination to a footnote.

---

## C7 — Gallery, page, slide (1:00)

**Steps**
1. Write gallery entries for C0–C6 with verdicts.
2. Add a "Coastal (surge + tide)" section to the flood page.
3. Write the content for one slide: headline, the rain / coastal / combined table for the four substations, the hazard band figure, limitations from §10, and the disclaimer.
4. Complete `data/coastal/provenance.json`.

**Pass:** every figure carries source, vintage and verdict; the disclaimer is on the page and the slide.

**Cut:** none.

---

## C8 — Optional coastal parametric cover (3:00)

Run only when Scope A is done. It is a separate cover from the rain indices; do not blend them.

**Steps**
1. Index: The Battery annual-maximum water level, NAVD88, from the gauge record since 1920.
2. Fit a GEV to the annual maxima. Read the 25-year and 100-year levels. Cross-check against the CHS Battery save point and state the difference; the gauge-only fit is known to sit low in the tail.
3. Payout: linear from the 25-year level to the 100-year level. Limit = the four sites' 1-in-100 coastal loss [P].
4. Back-test every year since 1920 and list the years that pay. Candidates to look for are Sandy 2012, Donna 1960, December 1992, Irene 2011 and November 1950. Compute their levels from the record; do not hard-code them.
5. Basis risk against the modelled coastal loss years, for both threshold cases: loss years missed, and payments with no loss.
6. Loss-aligned variant: attachment at the water level where modelled substation loss begins. This matters for the protected case, where a wall makes the loss a step while the index is continuous.
7. Note the effect of a named-storm condition (the December 1992 nor'easter would not pay).
8. Sensitivity: a two-gauge index with Kings Point.

**Pass:** the back-test is reproducible.
**Not judged:** gauge gaps of more than 2 years.

**Visual:** back-test bar chart of annual maxima against the trigger and exhaustion levels; basis-risk table.

**Cut:** drop Kings Point.

---

## Scope B — buildings parity (later, 26–34 h)

| Stage | Work | Check | Hours |
|---|---|---|---|
| C9 | Building transfer functions from the saved ladder rasters (add rungs to 6.5 m); 2 m wall-band sampling as for rain; first-floor heights and basements | Monotone per building; extent compared with the City's 1% and 0.2% floodplains | 8–10 |
| C10 | Coastal building damage curves (Hazus coastal A-zone or USACE NACCS functions); coastal year-loss table by annual-maximum sampling or the CHS storm set with rates | Event-set return levels reproduce the CHS curve within its 95% limit | 6–8 |
| C11 | Combined rain + coastal year-loss table; VaR / CVaR | Combined expected annual loss equals the sum of the two | 4–6 |
| C12 | Oasis LMF 2.5.10 cross-check with the coastal footprint | Expected annual loss within 5% | 5–6 |
| C13 | Gallery and write-up | All checks carry a verdict | 3–4 |

Scope B reuses the datum harness, hazard curve, boundary setup, ladder rasters and Sandy validation from Scope A. Before C10, check whether FEMA FAST accepts a coastal flood type and identify the exact curve IDs; neither was verified in the research.

---

## Definition of done (Scope A)

- C0–C3 and C5–C7 have verdicts.
- The headline table is complete for the four sites, the threshold cases and the four curve families.
- The rain regression is unchanged.
- `data/coastal/provenance.json` is complete.
- The disclaimer and the limitations are on the page and the slide.

## Stop and ask; do not guess

- The datum check fails by more than 0.01 ft.
- The rain regression changes.
- The Sandy replay fails any §9 threshold.
- A verified mark ID, location or elevation differs from §12.2.
- The CHS export cannot be automated.
- Any substation is dry at 5.5 m or wet below 1.5 m.
- Any result would need extrapolation beyond 1000 years.
- One SFINCS run takes long enough that the ladder cannot fit its time box.

## Expected shape of the result (a prior to test, not a result)

- Farragut's lowest ground is +9.6 ft (2.93 m). The other three sites' ground comes from lidar.
- Sandy-level water (about 3.4 m) should wet the low parts of the square: mark KIN-504 shows 1.34 m of water on ground at 2.10 m.
- Unprotected, Farragut's low point is reached at roughly the 50-year level. The 1.25 m out-of-service depth there needs about 13.7 ft NAVD88 (4.18 m), which lies between the 100-year and 500-year levels.
- Farragut protected should stay dry until 4.27 m, around or beyond the 100- to 500-year range depending on the source, and then fill at once.
- Coastal flooding is likely rarer than rain flooding at the frequent end but far deeper in the tail, so coastal expected annual loss is likely to exceed the rain figure at the deepest site.
- The break-even cost of the raise is likely to move up from the rain-only $94k–$3.2 M towards the range of real wall projects ($1–25 M).

If the build contradicts this prior, report the difference; do not tune towards it.
