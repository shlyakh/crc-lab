# Independent code review: PR #16 (flood/m7) and PR #17 (flood/m8)

Reviewer: Opus 5.5 subagent, 22 Dec 2026. Branches read at origin/flood/m7 = 355f6669 and origin/flood/m8 = de41b22e,
against origin/main = ab736bc6. Nothing in the repository was changed; branches were exported to
`/private/tmp/claude-501/s/210313160402/scratchpad/review/pr16` and `.../pr17`.

## 1. Merge state

- #17 is stacked on #16: flood/m8 contains every #16 commit (up to 355f6669) plus three of its own
  (9cd2fa83, 71851654, de41b22e). Merging #17 merges #16 too.
- `git merge-tree --write-tree origin/main origin/flood/m7`: conflicts only in generated files
  `site/flood/data/page.json`, `site/flood/data/page2.json`, `site/flood/tests/index.html`. For flood/m8 also
  `site/flood/data/about.json`. Requirements, plan, justfile, pyproject.toml and uv.lock merge as text.
  Resolve by taking main's versions and running `just regen`, not by picking hunks; check `uv lock --check` after
  the text merge of uv.lock (#16 adds cdsapi; main moved crc-sdk/crc-framework to 1.3.0 and added pytest-xdist).
- Main changed since the branch point (f6489579): crc pins 1.2.0 → 1.3.0 (20 Dec), coastal M15a, forward trial,
  story/Explorer pages. Nothing on main is undone by the branches except the three/four generated files.
  The M7 and M8a records state crc-framework 1.2.0; the M7 return levels were fitted on 1.2.0.
- Tests run (main's environment, crc-framework 1.3.0, branch sources): `test_m7_flows.py` 20 passed, 1 skipped
  (network, `FLOOD_M7_NETWORK=1`); with `test_m8_sfincs.py` and `test_m6_holdout.py` on flood/m8: 49 passed,
  1 skipped. So the fitting code survives the 1.3.0 move; the published numbers were not re-run on 1.3.0.

## 2. Findings, most severe first

### H1. The checked note behind Q14 and most M7 reference figures is not in the repository (#16)
- Files: `src/flood_lab/checks/m7_flow_forcing.py` lines 158-161 (`M7_CHECKED = "docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research)"`), used at lines 184-214, 280-312, 1150ff; `src/flood_lab/mozambique/release_2026.py` lines 55-62 (the 8,000 m³/s on 14 Jan anchor).
- The note does not exist on origin/main, flood/m7 or flood/m8; branch `docs/mozambique-m7-research` is not on origin;
  commit 832185d is unknown to the clone. Confirmed (`git cat-file`, `git rev-parse`).
- Numbers that rest only on it: 8,000 m³/s on 14 Jan 2026 (the only figure Q14 tests for 2026), DNA bulletin 038's
  1,200 and 1,270 m³/s (the figures that switch 2013 to release figures), IWMI Table 4.4 (all values), Combomune 1988
  3,363 m³/s, the v5.0 reservoir statements (R1-8, R3-14, R3-15) and the GloFAS threshold method (R3-12/13).
  (15,800 m³/s is in `mozambique-massingir-releases-checked.md` item 9, so that one is covered.)
- Scenario: the owner's Q14 decision, recorded in the requirements, cites figures a reader of main cannot check;
  under AGENTS.md's research rule they are leads until a checked note is committed.
- Fix: commit the checked note (and its deep-research report and README line) into #16, or tag the figures [L].
- Severity high; confidence confirmed.

### H2. Burned channel bed at Chókwè lies about 11 m below the checked anchor (#17)
- Files: `src/flood_lab/checks/m8_sfincs_build.py` lines 59-63, 420-475 (`channel_lines`), `sfincs_setup.channel_bed`.
- Recomputed from `site/flood/data/mozambique/m5_channel_nodes.csv` with the branch rule: at the node nearest Chókwè
  (33.014 E, 24.512 S) the M5 bankfull surface is 22.44 m, so the bed is 15.94 m; near Guijá 24.26 → 17.76 m;
  Combomune 74.37 → 67.87 m. The channel-geometry note gives the Chókwè low channel about 27 m and Guijá about 22 m
  (LiDAR, item 2), E35 24 m (DNA) or 30 masl (IWMI), Combomune 78/85 m, and proposes check (b): bed at Chókwè and Guijá
  at or just below those bands. The PR implements only check (a) (bed above 0 m), which passes at exactly 0.0 m.
- Datums are unstated, so part of the gap may be datum; 5-11 m is larger than any plausible EGM2008 offset.
  The bankfull surface is GLO-30 over a sand macro channel, likely already near bed level, so subtracting 6.5 m may
  double-count depth.
- Scenario: an over-deep channel carries too much flow, lowering levels and shrinking extents at Chókwè; tuning
  depth inside 4-9 m cannot remove an offset in the surface itself.
- Fix: add check (b) and the "read GLO-30 at each anchor and log the difference" step from the note before step 4;
  report the offsets in the MZ8a record.
- Severity high (model input); confidence recomputed, with the datum caveat.

### H3. Q14 for 2026 is judged on one rising-limb day; v5.0's Elefantes peak comes 3 to 4 days early (#16)
- Files: `m7_flow_forcing.py` lines 280-284 (`ELEFANTES_DAYS`, a single 2026 day) and 603-640 (`elefantes_forcing`).
- The rule as recorded: "within a factor of 2 of every checked figure". The code compares only 14 Jan (8,238 against
  8,000). From the held-out table `site/flood/data/mozambique/m7/holdout_2026/m7_hydrographs_2026.csv`, v5.0 at the
  Elefantes cell: 11 Jan 6,985; 12 Jan 12,779 (its peak); 15 Jan 10,355; 16 Jan 10,043; 21 Jan 2,708. The other [S]
  figures (10,000 on 15 Jan, about 3,000 on 21 Jan) are also within a factor of 2, so the outcome holds. But the timing is
  not tested: v5.0 peaks on 12 Jan against a reported peak on 15-16 Jan, and the M7 peak-date check skips the Elefantes.
- Scenario: the held-out 2026 run is forced with a wave about 3-4 days early on the Elefantes. That shifts
  arrival at Chókwè and the timing against the 2026 satellite truth. The verification result can be wrong for
  reasons unrelated to the model.
- Fix: add every [S] 2026 figure to `ELEFANTES_DAYS`, add a peak-timing test for the Elefantes against 15-16 Jan, and
  put the 12 Jan peak in front of the owner.
- Severity high; confidence confirmed (recomputed from the branch's CSV).

### M1. The runtime hold-out guard cannot see C-level opens; M8 reads rasters and NetCDF through C (#17, pre-existing design)
- Files: `holdout.py` `_hook` (Python `open` audit events only); `sfincs_builder.py` lines 15-18 say so.
  rasterio/GDAL and netCDF4 open files in C and raise no audit event.
- `holdout_not_opened` (m8_sfincs_report.py line 463) checks the logged Python opens, the spec inputs and the docker
  mount. It does not show that nothing else was read.
- Related: `ewds_fetch.read_cube(held_out=True)` and `m7_fetch.glofas_series(held_out=True)` load the 2026 GRIBs
  and JSON. Neither module is in `HOLDOUT_MODULES`, and the static scan does not flag `held_out=True`.
- Scenario: M8 step 4 tuning code imports `ewds_fetch` to build the 2013 forcing and passes `held_out=True`; the
  scan passes and the guard may not fire.
- Fix: in `scan_source`, flag `held_out=True` and `ewds_fetch`/`m7_fetch` held-out calls in tuning modules. In
  tuning code, open rasters through a wrapper that checks `is_holdout` first.
- Severity medium; confidence: read carefully (whether cfgrib uses Python `open` is a suspicion).

### M2. `guard_roots` widens the allowed list (#17)
- `holdout.py` (flood/m8) lines 58-61 and 96-99; used by `m8_sfincs_build.py` line 50.
- Exactly what it allows: tuning code may now import `guard_roots()`, the hold-out roots as absolute path strings.
  It reads nothing itself. TUNING_PATTERNS also gains `flood_lab/mozambique/sfincs_*.py`, which tightens rather
  than widens.
- Risk: the static scan bans hold-out path words so that tuning code cannot build those paths; `guard_roots` hands
  them over. Combined with M1, a tuning module can now reach a hold-out file without ever naming it.
- I found no read of 2026 truth in the current M8 code.
- Fix: let the guard pass the roots to the child process itself, for example
  `tuning_guard().child_env()` writing `FLOOD_HOLDOUT_ROOTS`, so tuning code never receives the list.
- Severity medium; confidence: read carefully.

### M3. Generated test page and page data carry 2026 numbers outside the hold-out roots (#16 extends a main pattern)
- `site/flood/tests/index.html` renders the full M7 record: combined_2026, the release cases, 2026 peaks, and the
  holdout_2026 figures. main does the same for M6. Neither file is a hold-out root, and the scan does not ban the name.
- Fix: add `site/flood/tests/index.html` to `holdout_roots()` (it is generated, so tuning code has no need to read
  it) or render hold-out records without numbers.
- Severity medium; confidence confirmed.

### M4. FR-15 timing is shown only for a 20-day synthetic event; the 2000 window needs about 28 minutes (#17)
- MZ8a: 557.6 s for 20 days, 27.9 s per simulated day. The event windows in `satellite.EVENTS` are 2000 = 60 days,
  2013 = 37 days and 2026 = 18 days. Scaled linearly: 2000 takes about 1,673 s (28 min, over the 1,200 s limit) and
  2013 about 1,032 s (17 min).
- The synthetic peaks total 15,000 m³/s. The 2026 cases reach about 16,000 (v5 Chókwè) to 35,000 (v4 Combomune
  plus the 17,000 release case); higher depth and velocity shorten the time step.
- `timing_fr15` passes. The report notes the window issue but the verdict does not.
- Fix: time the longest real window and the heaviest 2026 case before fixing the grid, or let the window for 2000
  be shortened as a decision.
- Severity medium; confidence: recomputed (linear scaling assumed).

### M5. The downstream boundary departs from the requirements, and the model ponds at the downstream edge (#17)
- `m8_sfincs_build.py` lines 553-585 and the builder at line 128: a SFINCS outflow boundary (mask 3). Requirements
  section 7 default: normal depth (note slope 0.00025). MZ8a: 359 km² deeper than 5 m, 63 km² of it in
  33.4-33.5 E / 24.5-24.6 S, near the cut; depth maximum 16.2 m.
- Fix: implement normal depth, or have the owner accept outflow. Then rerun the timing and check where the 63 km² is.
- Severity medium; confidence read carefully.

### M6. Channel widths are M5's SWORD widths (10% at 42 m, median 94 m); the note's macro channel is 325-600 m (#17)
- Gives 7.95 m/s next to a 63 m reach. It is a model input that tuning (depth and n only) cannot fix.
- The decision sits with the owner (note proposal). Labelled [I] in the parameters.
- Severity medium; confidence read carefully.

### M7. The requirements contradict themselves after Q14 (#16)
- Q14 (requirements line 314) makes v5.0 the 2026 Elefantes forcing. FR-13 and the section 7 row "Elefantes branch:
  Three release cases; central 14,000" are unchanged.
- Scenario: M9 builds the 2026 run from section 7.
- Fix: amend FR-13 and section 7 to say v5.0, with the cases as sensitivity runs.
- Severity medium; confidence confirmed.

### M8. No dikes are modelled, but FR-16 tunes a "dike crest offset" (#17)
- MZ8a: "No dikes (none traced)". Only the 22 M5 line weirs are built.
- Weir crest = the maximum GLO-30 value within 45 m of each vertex (`weir_lines`, `CREST_HALF_M`), which is biased
  upward on a noisy surface model and also closes any channel the line crosses. The M5 `crest_m` is read but unused.
- Fix: an owner decision on the dike trace (`mozambique-dikes-checked.md` proposal). Add the crest bias to the
  logged tuning range.
- Severity medium; confidence read carefully (bias is a suspicion).

### L1. Return-level table ships fits the PR calls unusable (#16)
- `site/flood/data/mozambique/m7/m7_return_levels.csv` holds the v5.0 Elefantes GEV values (100-year 178,080, 90%
  high 1,351,504 m³/s) with no flag. Today nothing consumes them: `fr21_pairs` is "not defined", and no code on
  either branch reads the CSV or `fr21_pairs`.
- The Elefantes maxima are regulated releases, so a single GEV is the wrong model; this is not a record-length
  problem.
- Fix: add `usable`/`stopped_by_fallback` columns, or leave the Elefantes rows out.
- Severity low; confidence confirmed.

### L2. FR-14 is incomplete (#16)
- GloFAS's published v5.0 thresholds are "not read in M7" (line 1312).
- v5.0 holds October to April only, so annual maxima ignore May to September and `in_season_share` is 1 by
  construction.
- Severity low.

### L3. Q13 compares unlike products (#16)
- For 2026, v4.0 is Open-Meteo's day-one forecast (no v4.0 reanalysis held); v5.0 is the consolidated reanalysis.
- Combomune on 15 Jan: v4 18,322 against v5 5,590; Chókwè 28,378 against 16,087.
- The label is correct. The decision should be made knowing the products differ.

### L4. Day alignment and the hourly forcing in step 4 (#16/#17)
- The v5.0 day is the GRIB `time`, the start of the 24 h mean: correct.
- The day convention of the Open-Meteo v4 copy is not checked against EWDS.
- When step 4 turns daily means into SFINCS forcing, each mean should sit at 12:00 UTC of its day, or the forcing
  is shifted by half a day. The release anchors are at 12:00 UTC (14:00 local).

### L5. `channel_bed` floor (#17)
- `channel_bed` puts the bed below the floor when the surface is below `min_depth` (clip lower bound). It is not
  triggered now (no node has a surface below 4 m); the record check would catch it.

### L6. Reproducibility (#17)
- Only hydromt-sfincs==2.0.0 is pinned in the builder environment; its dependencies float.
- The SFINCS image is pinned by tag; the digest is recorded but not enforced.
- Inputs come from the M5 cache. The timing ran under Rosetta, and the machine is not in the record.
- FR-15 "reproduces from a clean clone" was not demonstrated.

### L7. Tests (both)
- Offline tests cover the pure helpers only. No test runs HydroMT or SFINCS.
- `duration_within_event` passes by construction (the `Duration` class cannot exceed the event).
- The FR-17 "one cell checked by hand" is missing.
- `test_synthetic_forcing_peaks_in_checked_range` checks a constant against a range.
- The M7 network test is skipped offline.

## 3. Numbers with no checked source and no placeholder label
- All M7 figures citing `mozambique-m7-research-checked.md` (H1).
- `release_2026.RESERVOIR_MM3` is tagged [L], which is correct.
- M8 parameters are tagged S/I/P throughout. Synthetic wave values are [P] and labelled synthetic. Base flows
  are [S] from MZ5.
- `CHANNEL_DEPTH_M` 6.5 is [P] inside the sourced 4-9 m range. WorldCover roughness is [P].

## 4. Plan "done" tests
- M7: the test (continuous, non-negative, peaks inside windows) passes, applied as "within 5 days".
  Partly done: step 5 (GloFAS thresholds not read), step 7 (FR-21 pairs not defined), step 8 (no gauge data).
  The verdict "not judged" is honest.
- M8 (steps 1-3 only): balance within 1% passes on the plane and the timing run. "No 2026 file opened" only for
  Python opens (M1). The freeze and hash do not apply yet.
  Not done: FR-15 clean-clone reproduction and real-window timing, and FR-17's hand-checked cell.

## 5. Owner decisions
1. Commit the M7 checked note, or treat Q14's 2013/2026 inputs as leads (H1).
2. Accept the 2026 Elefantes forcing from v5.0 despite its 12 Jan peak, or use the release cases as the base (H3).
3. Q13: v4.0 or v5.0 for the 2026 Limpopo, knowing v4 2026 is a forecast and is 3x higher at Combomune (L3).
4. FR-21 pairs: what replaces the unusable Elefantes fits (release statistics, a reservoir rule, GRRR).
5. 2013 Elefantes forcing: how to build a hydrograph from two daily means (1,200 and 1,270 m³/s).
6. Grid: accept 200 m, coarser than section 7's 50-100 m, after timing the 60-day 2000 window (M4).
7. Downstream boundary: outflow or normal depth at 0.00025 (M5).
8. Channel: macro-channel widths and the bed anchors before tuning (H2, M6).
9. Dikes: trace the town dike, or drop "dike crest offset" from FR-16 (M8).
10. `guard_roots` and the guard's C-level gap (M1, M2).

## 6. Verdicts
- #16: merge after fixes. Commit the checked note (H1); extend Q14 to every [S] 2026 figure plus a timing check
  (H3); align FR-13 and section 7 (M7); flag the unusable fits (L1); regenerate the conflicting files.
- #17: not ready for step 4; mergeable as steps 1-3 after fixes. Add the bed anchor check (H2); time the real
  windows (M4); replace `guard_roots` with a guard-owned child environment (M2); then the owner decisions 6-9.
  Merge after #16.
