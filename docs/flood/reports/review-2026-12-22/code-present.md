# Independent code review: the Mozambique present-day pipeline

Repository `/Users/yuri/work/crc/crc-lab`, branch `main`, commit `ab736bc6`. Review only: nothing in the repository was changed.

**Scope.** `src/flood_lab/page_mozambique.py` and `src/flood_lab/mozambique/*`, excluding the forward files (`forward_*`, `page_forward`, `story_future`).

**Helpers read** as far as they were needed:
- `checks/m2_exposure.py` (`setup`, `read_mask`)
- `checks/m15a_coastal.py` (`read_aqueduct`, `tally`, `beira`, `write_page`, `main`)
- `checks/m3_chokwe_score.py` (outcome map)
- `reference/jrc_maps.py` (`as_depths`, `_mask`)
- `net.py`, `check_site.py` (Mozambique part), `lab_common/io.py`, `tools/ci.sh`

**Delegation.** The M5 and M6 modules (`domain`, `terrain`, `channel`, `sword`, `structures`, `fabdem_local`, `m5_fetch`, `m6_fetch`, `satellite`, `flexth`, `holdout`, `pmtiles_layer`) were reviewed by a sub-agent on Opus. Its findings are folded in below and marked **[M5/M6 agent]**.

Scripts are in `/private/tmp/claude-501/s/210313160402/scratchpad/review/py-present/`:
- `beira_tie.py` checks grid ties at Beira.
- `jrc_zeros.py` was meant to count JRC depths ≤ 0. It could not run because the JRC tiles are not in this checkout's cache.
- `m56/` holds the sub-agent's scripts.

## 1. Test and lint results

| Command | Result |
|---|---|
| `uv run pytest tests/flood -q -k mozambique` | 119 passed, 1 skipped, 1370 deselected (3.9 s) |
| The M1, M2, M3, M5, M6, M15a and FABDEM tests plus `test_mozambique_page.py` (none of them match `-k mozambique`) | 194 passed (2.3 s) |
| M5/M6 test files (sub-agent) | 58 passed |
| `uv run ruff check src/flood_lab` | All checks passed |
| `page_mozambique.faults()` and `check_site.forward_faults()` on the committed data, read-only | `[]` and `[]` |

**What `-k mozambique` misses.** It skips `test_m1_*`, `test_m2_exposure`, `test_m3_chokwe`, `test_m5_domain`, `test_m6_*`, `test_m15a_coastal` and `test_fabdem_local`, because those names do not contain "mozambique". `just test` and `tools/ci.sh` do run them.

**Parked tests.** Three files are parked in `tests/conftest.py`: the ERA5, NOAA water-level and JRC 0.11 validation drafts. None of them is a Mozambique test. The one skip is `test_dates_rule_follows_git`, skipped only when git is missing (or by `-k`).

**The cache in this checkout.** The JRC tiles, the M2 cache (`ghsl.npz`, `worldcover.npz`), the EMS zip and the coastal maps are all absent from this checkout's cache. The cache holds only `cod-ab`, `forward` and a stub `jrc`. So `page_mozambique.main` prints "skipped" and nothing was rebuilt. Every figure below was cross-checked from committed records and data files.

## 2. Cross-checks recomputed from committed files

| Check | Result |
|---|---|
| `m2.json`: the 11 provinces' sum against the ADM0 row and the national row, both variants, people, buildings and cropland | Equal to about 1e-9 |
| `m2.json`: depth bands sum to each province total | Equal |
| `m2.wet_pixels_adm0` (M2 raster rule), `m1.reader_country.with_depth` and `meta.computed.periods.*.wet_pixels` | Identical for all 7 periods |
| `meta.json` `reference_ratio` (land ÷ CBS 33,626 km²) | Correct at every period (0.9 / 1.0 / 1.1 / 1.1 / 1.1 / 1.2 / 1.2) |
| `land_km2 = area_km2 − area_in_permanent_water_km2` | Holds |
| `story.provinces`: top four 1,280,808 ÷ national 1,529,361 | 0.837, "more than four in five", correct |
| `story.provinces` `province_sum` (1,529,362) against `national` (1,529,361) | Differs by one person of rounding |
| `story.people.by_period` (`total`, `record`, `shown + dropped`) and `cropland` | Reconcile with M2 within the rounding allowance |
| `site/mozambique/coastal/coastal.json` against `m15a_coastal.page_data(m15a.json)`, recomputed | Equal. The 12 images on disk are exactly those the record lists. |
| Beira grid: the Deltares 90 m centres lie exactly on the 30″ Aqueduct edges and on the 3″ JRC edges | Confirmed by `beira_tie.py` (the record's `edge_distance_cells.aqueduct_columns` is 5e-12) |
| `area_in_permanent_water_km2` | 25,177 km² at every return period, against 25,192 km² of permanent water inside ADM0. The JRC gives a depth on almost every permanent-water pixel, so the land figure is the only meaningful one. |

## 3. Findings, most severe first

Severity: **H** means a published number or map is or can be wrong; **M** medium; **L** low. Confidence: **C** confirmed by running or recomputing; **R** read carefully; **S** suspicion.

### F1. The clean-up loop deletes any file in the `--out` folder (M, R)
**Where:** `page_mozambique.py:1170-1173` (`keep = set(written)`; `p.unlink()` for every other file), reachable through `main(--out)` at `:1868`.

**Failing scenarios:**
- `just flood-mozambique-page --out site/mozambique` deletes `index.html`, `mozambique.js`, `mozambique.css`, `design.css` and `design.js`.
- `--out .` deletes every top-level file of the repository (`pyproject.toml`, `justfile`, `AGENTS.md` and so on).
- In the default folder it also deletes any data card or README placed there, although AGENTS.md asks for a data card per dataset. The page check then cannot report it, because the check fails on unlisted files.

The deletion is silent and has no dry run.

**Smallest fix:** delete only files that the previous `layers.json` or `meta.json["bytes"]` listed, or that match the generator's own name patterns (`*_rp*.png`, `*.geojson` and so on). Refuse an `--out` folder that has no `layers.json` with `"page": "mozambique"`, unless the folder is empty.

### F2. A failed build leaves a half-written page that the site check passes (M, R)
**Where:** `page_mozambique.py:855-1168`.

Images are written as soon as they are computed: country, Chókwè, hero and frame images from line 870, `provinces.geojson` at 910. Only afterwards does `build_story` need the M2 cache (`story_layers.npz_memmap(m2_folder()/"ghsl.npz")`), the EMS zip (`sl.ems_2216()`) and the M3 outcome figure, and only after those are `layers.json` and `meta.json` written.

**Failing scenario:** a machine holds the JRC tiles (which pass the `main` guard at `:1871`) but not the 12 GB M2 cache. The build raises `FileNotFoundError` inside `build_story`. By then the new depth PNGs have replaced the committed ones, while `meta.json` and `layers.json` are still the old ones. Sizes and palettes are unchanged, so `faults()` still passes, and the reference cell count only catches a change in the 100-year image.

**Smallest fix:** check every input before the first write (M2 `npz`, EMS zip, M3 figure, rice files). Better still, write into a sibling staging folder and swap folders at the end.

### F3. Code changes can drift from the committed page data without any failure (M, R)
**Where:** `page_mozambique.py:1865-1877` and `faults` at `:1741`. `main` skips without failing when the tiles are absent, and they are absent from every clone without the cache, including CI. `faults()` checks the data's internal consistency and its agreement with M1 and M2, but never compares it with the code's constants.

**Failing scenario:** someone changes `EDGES`, `CELL`, `WATER_SHARE`, `CHOKWE`, `PEOPLE_MIN`, `CROP_MIN_HA`, `POP_EDGES` or `story_layers.BIG`. Then `just regen` and `just ci` both pass, and the page keeps publishing figures and legends made with the old values. Only `test_legend…` hard-codes `[1, 3, 10]`.

**Smallest fix:** in `faults()`, compare `meta["parameters"]` and `story.people.min_people`, `cropland.min_ha`, `population.edges` and `hotspots.parameters` with the current constants.

### F4. Wet means "any finite depth" in M1, M2 and the page, but "depth > 0" in M5 (M, S)
**Where:** `reference/jrc_maps.py:317-323` (`as_depths` keeps 0 and negative values as depths); `page_mozambique.classify` puts 0 m in class 1, "under 1 m"; `exposure.Tally.add` counts a pixel as in water when its depth is finite. The M5 domain uses `isfinite & depth > 0` (`m5_domain_terrain.py:252`), while its published `jrc_rp100_extent` (`:1380`) and `fabdem_local._wet100` (`:252`) use `isfinite` only **[M5/M6 agent]**.

**Failing scenario:** if the publisher's tiles hold finite zeros (common in GloFAS-derived maps at the extent edge), every published area, wet-pixel count, people, building and cropland figure, and the 1 km images, counts dry pixels as flooded, and M5 disagrees with them.

I could not count zeros because the tiles are not in this checkout's cache. Running `py-present/jrc_zeros.py` on a machine that has them settles it.

**Smallest fix:** one helper `wet(depth) = isfinite & depth > 0`, used everywhere, plus a line in the M1 record giving the count of finite depths ≤ 0.

### F5. Nothing checks the committed `coastal.json` against its record (M, C)
**Where:** `check_site.py` (`mozambique_faults` covers only `site/mozambique/data/`) and `tools/ci.sh`. `test_m15a_coastal.py::test_page_data_is_self_describing_and_ordered` builds from a synthetic record in `tmp_path`. `coastal.json` is read by `mozambique.js`, `story.js` and the report.

**Current state:** consistent; I recomputed it and it is equal.

**Failing scenario:** someone hand-edits `m15a.json` or `coastal.json`, or changes `page_data`, without rerunning `--page-only`. The published coastal figures then drift silently. The M15a writer also deletes no stale files, so a dropped period would leave an orphan PNG. And `m15a.json` has `passed: null`, because the `water_level` check is `None`; the page shows that as is.

**Smallest fix:** add to `flood_lab.check_site` an offline comparison `page_data(record) == coastal.json`, plus a check of the PNG list against `numbers.images`. Both are pure functions and cost milliseconds.

### F6. The headline area does not apply the spurious-depth mask, while the people and cropland figures do (M, R)
**Where:**
- `page_mozambique.country_grid` (`:451-458`): `area_km2`, `land_km2`, `reference_ratio`, `wet_cells_1km`, the depth images and the extent layer all include pixels in the publisher's spurious-depth mask.
- `exposure()` (`:616`) and the whole story use `EXPOSURE_VARIANT = "spurious_masked"`, and M3's score on the page uses it too.

**Failing scenario:** one page shows "37,866 km² of land, 1.1 × the Netherlands" (spurious depths included) next to "1,529,361 people" (spurious depths excluded). These are two definitions of "flooded land". The difference is small for people (0.3 %), but the area difference is never computed or stated.

**Smallest fix:** compute `area_km2` for both variants. Either publish the masked one or state the variant in `computed.how`.

### F7. The satellite score is chosen against one variant and the outcome map drawn from the other (L-M, R)
**Where:** `page_mozambique.satellite()` (`:676`) takes `best["spurious_masked"]`. The image is M3's `m3_outcomes_2216.png`, drawn from `best_model = models[(best["all_depths"]["period"], "all_depths")]` (`m3_chokwe_score.py:642-673`).

Both are RP10 today, with identical scores. If the variants ever disagree, the page would print one period's scores over the other period's map.

**Also on the page:** "best-matching return period: 10". The ten-year period is the shortest offered, and CSI falls steadily from 0.657 at RP10 to 0.635 at RP500, with bias above 1.4 at every period. So "best" is a boundary of the search, not a match. The interval does not account for choosing the best of seven.

**Smallest fix:**
- Raise when `best[EXPOSURE_VARIANT]["period"] != best["all_depths"]["period"]`, or draw the outcome map for the page's variant.
- Say "the shortest period offered (10 years) scores best; the map is wetter than observed at every period".

### F8. A transient network failure permanently drops a WorldCover tile (M, R)
**Where:** `exposure_sources.run_raster_classes` (`:336-340`). `net.reachable` returns False on any error (time-out, 5xx, DNS), and the tile is then saved in the ledger as `missing`, which marks it done for good. `checks/m2_exposure.py` counts missing tiles as read ("a WorldCover tile the server does not hold counts as read").

**Failing scenario:** an S3 hiccup during `--fetch worldcover` removes a 3° × 3° tile of cropland from every published cropland figure and rice-screen hectare. `sources_complete` still passes, and the only trace is `chunks_missing_on_server`. Today that list is empty.

**Smallest fix:** record a tile as missing only on an HTTP 404 or 403. On any other failure, raise or retry, and do not record it.

### F9. M2 and the page are not independent checks of each other (L-M, R)
**Where:** `story_layers.check_totals`, which raises when a story total differs from M2, and the page's "equals the M2 record" statements. M2 (`checks/m2_exposure.setup`), M15a and the story all use `page_mozambique.Mosaic`, `exposure.rasterize_regions` and the same npz aggregates. So their agreement proves the arithmetic is consistent, not that it is correct. Only the wet-pixel count has an independent reader (M1).

**Missing tests:**
- `country_grid`, `box_grid`, `Mosaic.read` across tile seams, `_row_areas` and `_inside` have no unit tests.
- `country_pass`, `check_totals`, `window_flooded`, `rice_check` and `chokwe_screen` have none either.
- `exposure.Tally` and `to_cells` are tested only on synthetic arrays in `test_m2_exposure`.

`build()` never runs in a test, because it needs the cache.

**Smallest fix:** a synthetic two-tile mosaic fixture (two small GeoTIFFs written to `tmp_path`) and an ADM0 polygon, then `country_grid` and `box_grid` checked against a hand count. That includes a pixel centre on the seam and a pixel centre on the ADM0 edge.

### F10. The publisher's depth classes, M2's bands and the sea classes all differ, and the hot-spot images mix two of them (L-M, R)
**Where:**
- Map and hot-spot images: `EDGES = (1, 3, 10)`, the publisher's classes (`page_mozambique.py:153`).
- People, buildings and cropland: `BAND_EDGES = (0.5, 1, 2)` (FR-5, `exposure.py:42`).
- Sea: `SEA_EDGES` and `DISPLAY_EDGES = (0.5, 1, 2, 5)` (placeholders, labelled).
- Rice screen: 1.0 m (placeholder, labelled).
- Requirements §8: (0.6, 1.0, 3.5) for comparisons.

All are labelled, but a reader of the story sees "under 1 m" on the river map and "under 0.5 m" on the sea map in the same chapter. Each threshold is defined once per module, so nothing drifts. This is a presentation risk, not a computation error.

**Fix:** state the two schemes side by side in the legend notes, or draw the river map in the FR-5 bands where exposure is discussed.

### F11. Beira's water-mask lookup has no tie rule (L, C)
**Where:** `checks/m15a_coastal.py:259-260`: `np.floor((lon90 - mosaic.left)/mosaic.dx)` with no `TIE`. Every Deltares 90 m centre lies exactly on a JRC pixel edge; `beira_tie.py` confirms the fractional part is 0. Today floor goes east and south consistently, the same way `coastal.TIE` does. But an origin off by 1e-12 in a tile's GeoTIFF would shift the permanent-water mask by one 90 m pixel along whole rows or columns, and the Beira land, CSI and depth figures would move.

**Fix:** use `coastal.CoarseGrid(...).col_of/row_of`, which carry the `TIE`.

### F12. Wet means "any depth > 0" for the coastal maps, down to 0.1 mm (L, S)
**Where:** `coastal.sea_depth` (`:141`). Beira's minimum depths are 0.0001 m (Deltares 90 m), 0.0006 m (Deltares 1 km) and 0.0098 m (Aqueduct). They are counted as flooded land, people and buildings. How much area sits under 1 to 5 cm is unknown, because the coastal cache is absent.

**Fix:** report the area under 0.05 m in the record. A cut-off would need a source and should be labelled [P].

### F13. `net.fetch` checks only file size, and one error path raises the wrong exception (L, R)
**Where:**
- `net.py:85`: after `part.unlink()`, the error message calls `part.stat()`, which raises `FileNotFoundError` and hides the size-mismatch message.
- `net.held` (`:64`) compares only the size with the sidecar, never the sha256, so a same-size corruption of a cached tile is used silently.
- `urlopen(timeout=…)` is a per-read time-out, so a server trickling bytes never ends the download.
- `boundary.load` (`:108-110`) never refetches `package_show.json` even with `--live`, so a COD-AB update is invisible. `pick_resource` takes "the smallest file with geometry", so if HDX adds a smaller file, a different boundary is read with no warning.

**Fix:**
- Compute the size before unlinking.
- Add an optional sha256 check in `held`, for example under `--verify`.
- Make `--live` refetch the listing and pin the resource name in the record.

### F14. Hot-spot province and name can disagree (L, R)
**Where:** `page_mozambique.py:1464-1466`. The "one per province" rule uses `by_province` (argmax), while the name uses `argmax(by_district[1:])`, whose province part can differ for a cell that straddles a border; the Zambezi is the Sofala and Zambézia border.

If a cell's people lie in no district, `argmax` of zeros returns district 0, which gives a wrong name with no error.

**Fix:** take the district only among those of the chosen province, and raise when the district weights are all 0.

### F15. `rice_check` treats every pixel as valid when the FAO land-cover file has no nodata (L, S)
**Where:** `story_layers.py:491`: `(lc != lc_nodata)` with `lc_nodata = None` gives True everywhere, so the "scheme" becomes the whole raster extent and `scheme_km2`, `fao_rice_ha` and the shares change. The current output, 539 km², looks plausible, so the file probably has nodata today.

**Fix:** raise when `src.nodata is None`.

### F16. The hold-out guard can be bypassed (M, C) [M5/M6 agent]
**Where:** `holdout.py:83-113` and `:143-166`. The audit hook sees only Python `open`, so all of the following get past it:
- GDAL reads (`rasterio`, `pyogrio`, `/vsizip/`), which is how every EMS, GFM and UNOSAT truth file is read;
- symlinks and case variants, because paths are compared with `abspath` rather than `realpath`;
- threads, because the contextvar is not inherited;
- relative and dynamic imports, which the source scan does not see.

No tuning module exists yet, so nothing exploits this today.

**Fix:** compare with `realpath` and `normcase`, wrap `rasterio.open` and `pyogrio.read_*` inside the guard, and flag relative and dynamic imports.

### F17. A truncated Overpass answer is cached as complete (M, R) [M5/M6 agent]
**Where:** `m5_fetch.py:53-84`. When Overpass hits its time-out it returns HTTP 200 with `"remark": "runtime error…"` and only part of the data. That answer is saved with a sidecar and reused forever. This feeds `m5_structures.csv` (dikes and roads).

**Fix:** reject an answer whose `remark` contains "error".

### F18. The FABDEM leak guard runs after the writes and does not scan the tables (L-M, R) [M5/M6 agent]
**Where:** `m5_domain_terrain.py:1990-2000`. The record and the report are written first, and only then is `leaks` called. Tables are not scanned. M5 does not read FABDEM today.

### F19. Smaller M5/M6 points (L) [M5/M6 agent]
- The burned channel width and the detector lengths use one isotropic pixel size of about 29.5 m, but the pixels are 30.9 × 28.2 m, an error of up to ±4.6 %.
- Structure lines are joined across gaps in the domain.
- `SWORD_MD5` is declared but never checked.
- STAC paging stops at 50 pages without saying so, and CMR ignores `CMR-Hits`.
- The FLEXTH floor depth (`wd == 10`) is hard-coded.
- The FLEXTH margin only adds NaN terrain.
- The 2-year flow includes the January 2026 flood year (an FR-16 concern).
- The cap `MAX_DEPTH_M = 30` is published as a depth maximum.

### F20. Rebuilds are never byte-identical, and other robustness points (L, R)
- `meta.json` carries `built_at` and `seconds`, and `git_dates` stamps "today" whenever the tree is dirty, so every rebuild changes committed files.
- Binary `put` (`:864-866`) leaves `*.png.tmp` behind on a crash. The page check would at least flag it.
- `Mosaic.__init__` (`:356`) compares `dx` across tiles but never `dy`.
- `m15a_coastal.setup` (`:103-119`) does not repeat M2's check that the spurious-depth mask is on the depth grid.
- `story_layers` comment `:67` says a 1 km cell is "about 84 ha". At 18°S it is about 99 ha (1,019 m × 968 m). It is a comment only, but `CROP_EDGES` were sized from it.
- `province_block`'s note says the province sum "differs a little" from the national figure. The two are equal by construction to 1e-9 (M2 check `provinces_sum_to_national`).
- The GHSL national population is 35,744,249 against INE's 34,090,466. That is +4.85 % against a 5 % tolerance (FR-5): it passes with little margin.

### F21. Constants that set a published figure with no source tag (L)
These are documented in the design note (`docs/flood/work-items/mozambique-story-maps-design.md` §3), but carry no [P] tag in the code or in `meta.json`:
- `WATER_SHARE = 0.5` (which 1 km cells show as water)
- `PEOPLE_MIN = 200` and `CROP_MIN_HA = 40` (which set `shown` and `dropped`)
- `HOTSPOTS = 3` and `MARGIN = 1`
- `PROVINCE_EDGES`, `POP_EDGES`, `CROP_EDGES`
- `CHOKWE = (32.5, -25, 33.5, -24)` (sets `chokwe_land_km2` and the Chókwè people and cropland)

These are display choices, not model inputs. The sea classes and the rice depth are correctly labelled placeholders, and the Netherlands area comes from a facts file.

**Fix:** tag them P or I in `meta.parameters`, as M2's parameter list already does.

## 4. What the tests really assert

- **`test_mozambique_page.py` (44 tests).** It checks the committed data against the committed records: equality of copied numbers, PNG sizes and palettes, rounding rules, monotonic growth with return period, and a hand recount of the Chókwè land from the committed PNGs. These are good regression guards for the data files. They cannot catch a computation error that is consistent across M1, M2 and the page (F9), and they never run `build()`.
- **Trivially passing or weak tests:**
  - `test_rice_screen…` asserts only `0 ≤ share ≤ 1` and `screen ≤ cropland`.
  - `test_hotspot_images…` asserts only `(index ≥ 5).any()`.
  - **[M5/M6 agent]** `test_real_tuning_modules_hold_no_2026_reference` passes because no tuning module exists yet.
- **Untested** (no unit test at all):
  - page and mosaic: `country_grid`, `box_grid`, `Mosaic.read` seams, `_row_areas`;
  - story layers: `country_pass`, `check_totals`, `window_flooded`, `rice_check`, `chokwe_screen`, `place_index`, `coverage_line`, `npz_memmap`, `load_adm2`;
  - page check and clean-up: `story_faults` (only indirectly through `faults`), the deletion loop;
  - M2 sources: `exposure_sources.run_*` (resume and missing paths);
  - M15a and the network: `m15a_coastal.tally` and `beira`, `boundary.load`, `net.fetch` errors;
  - **[M5/M6 agent]** `share_on_grid`, `height_on_grid`, `terrain_grid`, `m5_fetch.overpass`, STAC paging, the guard's GDAL and symlink cases.

## 5. Data-flow map (for the mind map)

```
NETWORK -> CACHE (data/cache/flood/mozambique/, sidecar per file; net.fetch)
  boundary.py                COD-AB (HDX) -> cod-ab/*.zip, package_show.json
  jrc_files.py               JRC GloFAS maps v2 -> jrc/RP*/<tile>_RP*_depth.tif, Permanent_WaterBodies, Spurious_Depths
  exposure_sources.py        GHSL 2025, Open Buildings v3, WorldCover 2021 -> m2/{ghsl,buildings,worldcover}.npz (raw deleted)
  ems.py                     Copernicus EMSR857 -> ems/products/.../*.zip, activation json
  coastal_sources.py         Aqueduct (whole) + Deltares 1 km (whole) / 90 m (Beira window) -> coastal/
  m5_fetch.py, m6_fetch.py, satellite.py, terrain_fill.TILE_URL   GLO-30, SWORD, GEOGLOWS, OSM, WorldCover, GLAD, GFM, UNOSAT, Landsat, GSW

STAGE CHECKS (checks/*) -> RECORDS site/flood/tests/records/*.json, reports docs/flood/reports/MZ*.md, figures
  M1 m1_jrc_hazard (+pieces, jrc_files, boundary)            -> m1.json (wet pixels, versions, crc-sdk box)
  M2 m2_exposure (+exposure, exposure_sources, pmtiles_layer) -> m2.json (people/buildings/cropland by period, province, band; rice screen)
  M3 m3_chokwe_score (+ems, terrain_fill, extents)          -> m3.json, docs/flood/figures/m3/m3_outcomes_2216.png, site/flood/data/mozambique/
  M5 m5_domain_terrain (+domain, terrain, channel, sword, structures) -> m5.json, site/flood/data/mozambique/m5_*; fabdem_local -> local/ only
  M6 m6_truth_set (+satellite, extents, flexth, holdout)    -> m6.json, site/flood/data/mozambique/m6/
  M15a m15a_coastal (+coastal, coastal_sources)             -> m15a.json, site/mozambique/coastal/{coastal.json, coastal_*.png}

PAGE GENERATOR (just regen; skipped without JRC tiles)
  page_mozambique.build (+story_layers; reads tiles, M2 npz cache, EMS zip, m1/m2/m3.json, M3 figure, tokens.css, facts)
    -> site/mozambique/data/: country_*/chokwe_* PNGs, *_water, *_frame_*, story_hero_*, provinces.geojson,
       population/extent/rice/hotspot/observed PNGs, people_in_flood_cells_rp*.geojson, crop_in_flood_cells_rp100.geojson,
       coverage_2026.geojson, satellite_outcomes_2216.png, social_*.png, layers.json, meta.json   (deletes all else)

READERS
  site/mozambique/index.html + mozambique.js (Risk Explorer)  <- data/layers.json, meta.json, PNG/GeoJSON; coastal/coastal.json
  site/mozambique/story/ (story.js, story-text.*)             <- data/meta.json (story block), images; coastal/coastal.json
  tools/mozambique-report.mjs -> site/mozambique/report/      <- the pages
  forward_country / story_future                              <- data/provinces.geojson, country grid bounds

CHECKS
  flood_lab.check_site.mozambique_faults -> page_mozambique.faults (data/ only; not coastal/)   in tools/ci.sh
  tests/flood/test_mozambique_page.py, test_m*_*.py                                               in just test / ci
```

## 6. What I would fix first

1. **F1, F2, F3:** a safe clean-up, a staged write, and a check of the constants in `faults()`. Each is a few lines and removes the ways the page can be silently wrong or destroyed.
2. **F4:** count JRC zeros once on a machine with the tiles, then unify the wet rule.
3. **F5:** add the `coastal.json` check to `check_site`.
4. **F6, F7:** state or unify the variant of the headline area, and reword "best-matching period".
5. **F8:** only a 404 marks a tile missing.
6. **F16, F17** (M5/M6): before any tuning work starts.
