# MZ8a. SFINCS build and timing on a synthetic wave (stage M8, steps 1 to 3)

Generated from `site/flood/tests/records/m8a.json` (2026-12-19T14:06:46Z); do not edit.

> Independent screening study using public data. Not an official flood hazard map and not endorsed by any Mozambican authority.

**Verdict: pass.** Requirements FR-15, FR-17 (FR-16 guard); plan M8 steps 1 to 3. Steps 4 onward (2013 run, tuning, 2000 check, freeze) are not started.

## Checks

| Check | Verdict | Value | Threshold | Note |
| --- | --- | --- | --- | --- |
| synthetic_tests | pass | 0 tests failed | 0 | 22 passed in 0.53s |
| plane_normal_depth | pass | 0.0429 relative error | 0.05 (proposed) | known 0.2996 m, model 0.2868 m |
| plane_water_balance | pass | 0.00088 share of inflow | 0.01 |  |
| study_water_balance | pass | 1e-05 share of inflow | 0.01 |  |
| timing_fr15 | pass | 557.60 s | 1,200 | 20 simulated days on the 200 m grid |
| duration_within_event | pass | 480 hours | 480 |  |
| holdout_not_opened | pass | 0 paths | 0 | 3230 files opened by the builder logged |
| bed_above_floor | pass | 0 m | 0 |  |
| run_cap | pass | 2 runs | 40 |  |
| outputs_fr17 | pass | 5 rasters | 5 |  |

## What was built

- Grid: 200 m cells, 700 by 794, EPSG:32736; active 155,780, outflow boundary 129. Sub-grid pixels 25 m, 10 levels. Build 172 s.
- Terrain: the M5 corrected GLO-30 (not FABDEM); domain: the M5 polygon (Xai-Xai not included).
- Channel: burned by HydroMT-SFINCS along the M5 centreline with M5 widths, depth 6.5 m below the M5 bankfull surface (range 4 to 9 m), Manning 0.03. Bed: elefantes 76.63 to 39.21 m (0 nodes with the depth cut by the 0 m floor); limpopo 67.87 to 0.0 m (18 nodes with the depth cut by the 0 m floor).
- Roughness on land: ESA WorldCover 2021 through HydroMT-SFINCS's own class table (placeholder values).
- Weirs: 22 M5 line weirs with 825 vertices, a crest per vertex; crest range along a line median 3.0 m, largest 11.4 m. No dikes (none traced).
- Inflow points: elefantes at 32.1607 E 23.8777 S (Massingir Dam, 1182 m down the centreline); limpopo at 32.4605 E 23.5121 S (Combomune, 1012 m down the centreline). Downstream: SFINCS outflow boundary on a cut at right angles to the river.

## Timing (FR-15)

Run `t200b`: 20 simulated days of the synthetic wave in 558 s (0.46 min per simulated day), average time step 9.33 s, 8 threads, 155,909 active cells. Docker on Apple Silicon runs the amd64 image under emulation.

| Run | Purpose | Grid (m) | Days | Wall (s) | Finished | Progress (%) | Output used |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| plane | solver test: tilted plane | 100 | 1.50 | 0.61 | False | – | False |
| plane | solver test: tilted plane | 100 | 1.50 | 2.48 | True | – | True |
| t200a | timing, 200 m grid, synthetic wave | 200 | 20 | 521.13 | True | – | False |
| t200b | timing, 200 m grid, synthetic wave (replaces t200a: outflow cut fixed) | 200 | 20 | 557.63 | True | 100 | True |
| t100a | timing probe, 100 m grid (section 7 default range), stopped at 20 minutes | 100 | 20 | 1,200.26 | False | 35 | False |
| t150a | timing probe, 150 m grid, stopped at 20 minutes | 150 | 20 | 1,200.21 | False | 85 | False |

Grid choice:

- t200a (200 m): 521.13 s for 20 days (0.43 min per simulated day).
- t200b (200 m): 557.63 s for 20 days (0.46 min per simulated day).
- t100a (100 m): stopped at 1,200.26 s with 35% of the 20-day event done, so this grid cannot run the event inside 20 minutes.
- t150a (150 m): stopped at 1,200.21 s with 85% of the 20-day event done, so this grid cannot run the event inside 20 minutes.

Runs counted toward the cap of 40: 2.

## Checks in numbers

- Tilted plane: Manning depth 0.2996 m, model 0.2868 m; balance residual -8.79e-04 of the inflow.
- Timing run balance: inflow 1.167e+10 m³, outflow 9.261e+09 m³, stored 2.405e+09 m³, residual share -1.23e-05.
- Outputs (FR-17): maximum depth 16.20 m; maximum velocity 7.95 m/s; longest hours above 0.1, 0.5, 1.0 m {'0.1': 480.0, '0.5': 480.0, '1': 480.0} against an event of 480 h; area deeper than each threshold (km²) {'0.1': 2283.123125, '0.5': 1970.683125, '1': 1633.284375}. Rasters in the cache under `mozambique/m8/outputs/`.

![m8_synthetic_wave](../figures/m8/m8_synthetic_wave.png)

![m8_timing_outputs](../figures/m8/m8_timing_outputs.png)

## What M8 step 4 needs next

- The owner's go for step 4, and the 2013 GloFAS v5.0 files (still downloading); the Elefantes forcing for 2013 by the Q14 rule against DNA bulletin 038.
- A real event window: time per simulated day above scales the run; a window longer than the synthetic event needs the same check against 20 minutes.
- Decisions on the proposals of the channel-geometry and dike notes (macro-channel widths, depth tuning range, dike trace and 3.5 m height); until then the channel uses M5 widths and no dikes are modelled.
- The downstream boundary: normal depth (section 7) instead of SFINCS's outflow boundary, if the owner wants the default.
- Tuning ranges are logged: channel depth 4 to 9 m, channel Manning 0.014 to 0.043; floodplain roughness and dike crest offset ranges still to be set.

## Parameters

| Name | Value | Tag | Source |
| --- | --- | --- | --- |
| solver | SFINCS v2.5.0 (deltares/sfincs-cpu:sfincs-v2.5.0-Hautacam, linux/amd64 under emulation) | S | src/flood_lab/facts/sfincs-release.toml |
| builder | HydroMT-SFINCS 2.0.0, sub-grid mode | S | src/flood_lab/facts/sfincs-release.toml |
| crs | EPSG:32736 | I | UTM 36S, the grid of the M6 extents (mozambique.extents) |
| cell_m | 200.0 | I | fixed by the timing runs of this stage (FR-15): 100 m and 150 m were stopped at 20 minutes before the end of the event; requirements section 7 gives 50 to 100 m with 'coarser if timing fails' |
| subgrid_pixel_m | 25.0 | P | about the GLO-30 pixel (28 by 31 m here) |
| subgrid_levels | 10 | P | HydroMT-SFINCS default |
| terrain | M5 corrected GLO-30 (m5_terrain_corrected.tif), not FABDEM | S | MZ5 report; FABDEM excluded by licence (owner, M5) |
| domain | M5 domain polygon; Xai-Xai not included | S | MZ5 report (owner's decision, M5) |
| channel_width | M5 SWORD max_width per node | I | MZ5 report; the macro-channel widths of docs/research/mozambique-channel-geometry-checked.md are a proposal not yet accepted |
| channel_depth_m | 6.5 | P | midpoint of the logged range; docs/research/mozambique-channel-geometry-checked.md |
| channel_depth_range_m | [4.0, 9.0] | S | docs/research/mozambique-channel-geometry-checked.md, items 9 and 11 (banks 4 to 9 m above the channel bottom) |
| bed_floor_m | 0.0 | S | docs/research/mozambique-channel-geometry-checked.md, hard check (a): burned bed above 0 m |
| bed_rule | M5 bankfull surface less the depth, cut at the floor (never shallower than 4 m), running minimum downstream; Elefantes clipped to the main-stem bed at the confluence | I | replaces M5's uniform-flow depth (owner's M5 review) |
| manning_channel | 0.03 | S | docs/research/mozambique-channel-geometry-checked.md, item 8 (Mazzoleni et al. 2020) |
| manning_channel_range | [0.014, 0.043] | S | docs/research/mozambique-channel-geometry-checked.md, items 8, 10, 11 |
| manning_land | ESA WorldCover 2021 classes through HydroMT-SFINCS's table esa_worldcover_mapping.csv (tree 0.12, shrub 0.05, grass 0.034, crop 0.037, built 0.1, bare 0.023, water 0.02, wetland 0.035) | P | builder's default table; no literature source named in the package |
| manning_fallback | 0.04 | P | HydroMT-SFINCS default manning_land |
| weirs | M5 structures decided 'line weir'; crest per vertex = highest terrain within 45.0 m, vertices every half cell | I | owner's M5 review: a crest per vertex, read along the line |
| weir_par1 | 0.6 | P | HydroMT-SFINCS default weir coefficient |
| dikes | none: no dike alignment is traced (M5); the ARA-Sul trace and 3.5 m height of docs/research/mozambique-dikes-checked.md are proposals for the owner | I | MZ5 report |
| inflow_points | Combomune (Limpopo) and below Massingir (Elefantes), M7's points snapped to the first M5 centreline node and moved 1000 m down it | I | M7 POINTS via mozambique.domain |
| downstream_boundary | SFINCS outflow boundary (mask 3) on a cut at right angles to the river 1500 m above the last centreline node | I | requirements section 7 default is normal depth; SFINCS's outflow boundary is used for the timing run and is an item for step 4 |
| outflow_cut | {'back_from_last_node_m': 1500.0, 'cross_section_above_cut_m': 600.0, 'half_length_m': 25000.0, 'polygon_depth_m': 30000.0, 'valley_direction_base_m': 25000.0} | P | geometry of the outflow boundary and of the cross-section that measures outflow |
| inflow_inset_m | 1000.0 | P | inflow points moved down the centreline so they fall in active cells |
| advection_viscosity_coriolis | 1, 1, 1 (HydroMT-SFINCS defaults) | P | builder defaults |
| dtmapout_s | 3600.0 | P | duration resolution of one hour |
| event_days | 20.0 | P | synthetic event length; time per simulated day is reported so step 4 can scale to the real window |
| wave_form | Q = base + (peak - base) (t/tp exp(1 - t/tp))^k | I | gamma-shaped synthetic wave, labelled synthetic |
| wave_peak_day | 6.0 | P | synthetic |
| wave_shape_k | 3.0 | P | synthetic |
| limpopo_peak_m3s | 10000.0 | P | synthetic; inside the 2000 range of reported values at Chókwè, 9,214 to 19,967 (MZ7 report) |
| elefantes_peak_m3s | 5000.0 | P | synthetic; between the checked 2013 daily outflow 1,270 and the 2000 inflow 15,800 (MZ7 report) |
| limpopo_base_m3s | 133.0 | S | MZ5 report, GEOGLOWS v2 mean flow at Combomune |
| elefantes_base_m3s | 91.5 | S | MZ5 report, GEOGLOWS v2 mean flow below Massingir |
| duration_thresholds_m | [0.1, 0.5, 1.0] | S | requirements FR-17 |
| balance_limit | 0.01 | S | plan M8 test |
| time_limit_s | 1200 | S | requirements FR-15 |
| run_cap | 40 | S | requirements section 10 |
| plane | {'cell_m': 100.0, 'hours': 36.0, 'judge_from_m': 5000.0, 'judge_to_m': 15000.0, 'length_m': 20000.0, 'manning': 0.03, 'q_total_m3s': 200.0, 'slope': 0.0005, 'sources': 20, 'tolerance': 0.05, 'width_m': 2000.0} | P | solver test geometry; tolerance on depth is a placeholder |

## Notes

- Water deeper than 5 m covers 359 km²; the most of it, 63 km², lies in the box 33.4 to 33.5 E, 24.5 to 24.6 S. If that is beside the downstream cut, water may be collecting against the closed domain edge (or filling the low valley the Changane joins by); not examined here, an item for step 4 with the downstream boundary.
- The largest velocity, 7.95 m/s, is at 32.528 E 23.774 S, 112 m from the limpopo centreline where the M5 width is 63 m; the median over wet cells is 0.30 m/s. Narrow M5 widths (SWORD's 42 m nodes) are an open item of the channel-geometry note.
- The timing run is driven by a synthetic wave, not by any real flood; its maps are screening outputs of a timing run, not a flood map.
- No 2013 run, no tuning and nothing for the held-out flood: those are M8 step 4 onward and wait for the owner.
- Dikes: none in the model (no alignment traced in M5).
