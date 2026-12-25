# Agent guide — crc-lab

Current work: a data explorer for Climate Risk Commons (CRC) data, Texas, and a hail-risk pipeline for solar
plants. Built: the explorer (source-centric, nine sources), NOAA Storm Events on H3 cells (Phase 2), hail and
gust curves (Phase 3), solar plants with value and hail exposure, reporting-bias model and radar (Phase 4),
hail impact functions v0 and loss per plant (Phase 5, 2026-11-10, awaiting review). One branch: `main`.

Since V5 (2026-11-12, `docs/validation/reports/V5-split-into-projects.md`) the site is one page per project
behind a landing page: `site/index.html` (landing; forwards addresses from before the split), `site/hail/`
("Texas hail risk": Risk, Hail evidence, Methods), `site/validation/` (assessments) with
`site/validation/explore/` ("CRC data explorer": what crc-sdk already reaches; tabs Data and About; regions
Texas, Fremont and Rhine since V8.2).
The hail tour ends on Beryl 2024 in the storm player, which is on the explorer page. Shared by the hail and
explorer pages: the map viewer and styles in `site/shared/`, the data under `site/data/`, and
`site/layers.json`, the registry of sources and layers (`groups`, `sources` with an `origin`, layers with a
`source_id`; origin `crc-lab` shows on the hail page, `crc-sdk` on the explorer). The Risk tab reads the
generated `site/data/assets/plants.json`, `plants_detail.json` and `curves.json`.

Read first:

- `docs/requirements.md` — what to build, with IDs
- `docs/implementation-plan.md` — phases, steps, and the test for "done" in each
- `docs/primers/event-sources-in-crc.md` — how event records relate to CRC's curves (Phases 2–3)

Reference clones, read-only, pinned to the versions this repo uses (see `../README.md`):

- `../upstream/crc-sdk/` (v1.3.0) — `docs/README.md` indexes every page; `docs/concepts.md` for plans, the
  canonical dataset and probability conventions; `docs/sources/crc-open.md` for the release layout;
  `crc_sdk/workflows/*.py` docstrings are the parameter reference.
- `../upstream/crc-docs/` — notebooks, pipelines, and the five end-user skills under `.agents/skills/`
  (the pattern for any skill this repo ships later; not needed for building the explorer).
- `../upstream/crc-framework-rs/` (v1.3.0) — the Rust numerical core; reference only.

Earlier scope (energy infrastructure, ERA5 layers, dependence) is in `docs/archive/` and is not current.

## State on crc-sdk 1.0.0 (2026-11-24)

The pins moved to crc-sdk 1.0.0 and crc-framework 1.0.0, a rewrite of both interfaces
(`docs/reports/u3-crc-1.0.0.md`, `docs/crc-1.0-briefing.md`), on 2026-11-26 to 1.1.0 of both
(`docs/reports/u4-crc-1.1.0.md`), on 2026-12-10 to 1.2.0 of both (`docs/reports/u5-crc-1.2.0.md`) and on
2026-12-20 to 1.3.0 of both (`docs/reports/u7-crc-1.3.0.md`; GHCNh re-run and accepted on 1.3.0 the same day,
JRC flood on 2026-12-22, the IBTrACS and NEX records still state 1.2.0; Mozambique M1 re-run on 1.3.0 on 2026-12-22).
The published validation records state 1.2.0 since Yuri accepted the staged re-runs of IBTrACS, GHCNh,
NEX (2026-12-10) and JRC flood (2026-12-12) on 2026-12-13 (`docs/validation/reports/V9-crc-1.2.0.md`);
the 1.0.0 records are kept under `site/validation/data/records/1.0.0/`. From 2026-12-12 the JRC re-run is a regression test
(profile `full`: four small boxes, unchanged publisher files used again; the Texas box only with
`--profile extended`; `docs/validation/reports/V10-jrc-regression.md`).
The source validation project is ported
for its four assessed sources; each statement describes what 1.0 does by default (nothing is fitted). The
explorer, the hail project and `lab_common/horizons.py` were ported to 1.2.0 on 2026-12-12
(`docs/reports/u6-hail-explorer-1.2.0.md`). The ERA5 and NOAA water-level drafts and
`adapters/crc/jrc_flood_011.py` still use 0.11 names: do not run them, and do not "fix" one import at a
time; each is a port. Their tests are parked in `tests/conftest.py` (`PARKED_FILES`,
`PARKED_TESTS`), and a test run prints the count. In 1.0 everything is imported from `crc_sdk` (providers
such as `JRC`, `IBTrACS`, `NEX`, `GHCNh`, `CRCOpen`; `select(area=Bounds(...))`, `read()`); the descriptions
of module paths further down this file predate the move where they name `crc_sdk.workflows`.

## Projects in this repository

crc-lab holds separate projects. Each has its own package and page; `tests/test_projects.py` keeps the
packages apart (`crc_lab` may import `lab_common` and, since Stage R, `crc_event_loss`; `crc_data_explorer` may import `lab_common` only; `data_source_check` imports
none of them).

- **Texas hail and wind risk** (name since 2026-12-18, decision P-a2 of `docs/plan-solar-page.md`; earlier "Texas solar
  storm risk"): one project since Stage J, with three parts: Results `site/solar/`, Map and evidence `site/hail/` (tabs Risk
  and Hail evidence) and Methods (`site/hail/#tab=methods`), plus a Story (`site/solar/story/`, Stage T, 2026-12-18, draft):
  a scrolling story that teaches a reader to use the three parts; its figures are in `site/solar/data/story.json` (same
  generator); its only outside context is chapter 8 ("Past storms", reported and not modelled, and "Other asset types"),
  from the ledger `site/solar/story/sources.json` (entries checked [S]);
  checks `tools/smoke-solar-story.mjs` and `just solar-checks`; report `docs/reports/14-solar-story.md`. The results page: `site/solar/` (`index.html`, `solar.js`, `solar.css`, `data/results.json`). Data from
  `python -m crc_lab.page_solar` (in `just regen`), which reads only the committed `docs/reports/*.data.json` and
  `site/data/assets/plants.json`; checked by `python -m crc_lab.page_solar --check` (in `just site-hail` and
  `tools/ci.sh`), `tests/test_page_solar.py` and `tools/smoke-solar.mjs`. Same package as the map and evidence page. Renaming it touches `TITLE` in the generator, its `PROJECTS` entry in
  `site/shared/site-header.js` and its card in `site/index.html`.
- **Map and evidence** of Texas hail and wind risk (until 2026-12-18 the project "Texas hail risk"): package
  `src/crc_lab/`, page `site/hail/`, check `just site-hail`.
- **Texas CRC data explorer**: the map side of the validation project. Package `src/crc_data_explorer/`,
  page `site/validation/explore/`, check `just site-explorer`.
- **Shared**: `src/lab_common/` (version pins, Texas boundary and cells, atomic JSON writer, the
  horizon-file writer, site-check helpers), `site/shared/`, `site/data/`, `site/layers.json`.
- **Source validation** (started 2026-11-11): explores, verifies and validates the data sources of a
  climate-risk framework, crc-sdk first. Package `src/data_source_check/` (`core/` record format,
  inventory and comparison, `reference/` independent readers, `adapters/crc/` the only code that calls
  crc-sdk, `assessments/` one module per assessed source, `sources/crc_sdk/` one TOML file per source
  with its transformation statement, plus `findings.toml`), docs `docs/validation/` (`method.md`,
  `requirements.md` with IDs V1..., `plan.md`, generated `inventory.md` and `sources/<id>.md`,
  `reports/V<n>-*.md`, `references/` texts that are cited, each with checksum and passages: SR 26-2, NASA's NEX v2 note), page `site/validation/` (data
  and `data/records/<id>.json` committed), tests `tests/validation/`, `just validation` (offline
  rebuild), `just validation-assess <id>` (live run; caches under `data/cache/validation/`),
  `tools/smoke-validation.mjs`. Assessed so far: IBTrACS (V1), GHCNh (V2), JRC flood (V8; accepted onto the
  page as an unreviewed draft on 2026-11-17 at Yuri's word), NEX-GDDP-CMIP6 (V3; its
  temperature recipes failed at crc-sdk 0.11.1 and are checked from 0.11.2).
  Monitoring (V4): `just validation-monitor` (HEAD requests; writes `docs/validation/monitoring.md`),
  `just validation-monitor-rerun` (stages a re-run), `just validation-accept <id>` (a person publishes
  it); `.github/workflows/validation-monitor.yml` runs weekly once pushed and never commits.
  Drafts (V6): the skill `.claude/skills/draft-source-assessment/` drafts an unassessed source;
  `just validation-brief <id>`, `just validation-draft <id>` (records to `data/cache/validation/drafts/`,
  never the page), `just validation-draft-check <id>` (gate), `just validation-draft-accept <id>` (a
  person publishes); notes in `docs/validation/drafts/`.
  JRC flood, GloFAS and EFAS (V8, plan of 2026-11-17, three stages): Stage 1 drafted `jrc-flood`
  (`docs/validation/reports/V8.1-jrc-flood-verification.md`; findings CRC-013
  to CRC-022 entered by the drafter at Yuri's request, see `method.md` §7); Stages 2 (map layers,
  regions) and 3 (FEMA, gauges, Harvey marks) followed at his go the same day: Stage 2 report
  `V8.2-jrc-flood-regions-and-maps.md` (regions `texas`, `fremont`, `rhine` in `site/layers.json`,
  opt-in by the explorer page only; `build_jrc` in `crc_data_explorer/sources.py`; review maps and
  by-area summary in `assessments/jrc_flood_areas.py`, `just validation-maps`; a draft is read
  with `just validation-draft-preview <id>`); Stage 3 report `V8.3-jrc-flood-outside-evidence.md`
  (`evidence/` fetchers for FEMA zones, USGS peaks and Harvey marks; `assessments/jrc_flood_evidence.py`;
  `comparisons` in a record carry numbers and limits and never an outcome); Stage 4 report
  `V8.4-explorer-layers-origins-findings.md` (a source with many cell layers is picked through Area,
  Show and Layer: layers name `group`, `what`, `provenance` and, for a finding's layer, `finding`;
  `provenances` and `whats` in `site/layers.json`; tags are opt-in by the explorer page); report
  `V8.5-summaries-and-map-links.md` (each source file states `adds` and `compared` for the summary that
  opens its assessment; tables, charts and comparisons may carry `map` links to explorer layers; published
  2026-11-17 as unreviewed drafts at Yuri's word). Probes behind findings:
  `tools/probes/jrc_flood_probes.py`. rasterio is held below 1.5.2 on macOS (`pyproject.toml`).
  Rules of its own: `core/` and `reference/` never import crc-sdk; the package imports nothing from
  `crc_lab`; the page and reports are generated from records, never typed; findings are worded neutrally
  (documented, observed, consequence) with no grades; an assessment is a draft until Yuri signs it;
  nothing is reported upstream until Yuri has reviewed the draft in `local/upstream-review.md`
  (git-ignored); phases V0 to V7 each end with a report and a stop.
- **Upstream contributions**: docs only (`docs/reports/u<n>-*.md`, `docs/plan-upstream-storm-events.md`);
  the code lives in `~/work/crc/forks/crc-sdk`. Nothing is pushed or opened upstream without Yuri's go.

## Rules

- Site design: before changing or adding any page under `site/`, read `docs/design-guide.md` (tokens in
  `site/shared/tokens.css`, the one header from `site/shared/site-header.js`, the Analyse / Evidence / Method layers,
  and the checks a design change must pass).
- Work one phase at a time. Stop after each phase for review. Write a short report in `docs/reports/`.
- Never invent a number. If a data source cannot be reached, say so and stop.
- Research (owner, 16 Dec 2026). A quick search for a known paper, dataset or licence page is done in the session.
  Anything more, such as an exhaustive search, a question with no obvious source, or facts that set a model input,
  goes to Claude Research. To do that:
  1. Write a self-contained prompt in `docs/research/<project>-<topic>-research-prompts.md`, with what is known,
     what is needed, and the rule that each statement comes with a URL and a short quote.
  2. The owner runs it. The report is saved unedited as `docs/research/deep-research/<project>-<topic>-<date>.md`
     and listed in that folder's README.
  3. The statements that set a parameter are checked at their sources in a `docs/research/<topic>-checked.md` note
     before use. Until then each one is a lead.
  Do not replace this with a long web search of your own. Skills that write interactive stories or blogs
  (`.claude/skills/scrolly-data-story/`) do no research themselves. A story's own figures come from the project's
  data files. Its outside context (history, places, background) comes only from a Claude Research report, checked
  at the source, with one fact per entry in the story's ledger (`sources.json`). A sentence with no checked ledger
  entry is not published.
- Pin `crc-sdk` and `crc-framework`; record versions in every output. Log upstream changes in `CHANGELOG-upstream.md`.
  Released versions only, one release at a time: `just upstream-check` lists what is newer than the pins,
  `just upstream-bump <package> <version>` moves one (`tools/upstream.py`), `just release-check` gives the first
  look in minutes (names that are gone, offline tests, quick staged re-runs), and `docs/upstream-updates.md`
  is the checklist that follows, including what happens to each finding.
- Every dataset gets a data card: source, date fetched, licence, coverage, known biases.
- Map sources carry `added` and `updated` dates in `site/layers.json`: run `just stamp-updated` before committing new map
  data (design guide §5a).
- Curves built from storm reports say so: an empty cell may be unobserved.
- Label cell-level results "regional screening" (a cell is about 253 km²).
- Licences: crc-* code is AGPL-3.0-or-later; CRC Open data is CC BY-NC 4.0 (non-commercial, with attribution);
  NOAA and USGS data ask for attribution.
- Write outputs atomically (temp file, then `os.replace`). English everywhere.
- Damage curves: hail impact functions v0 are specified in `docs/requirements-hail-impact-v0.md` and built
  as Phase 5 (`src/crc_lab/impacts/`); every number there carries a source tag, and placeholders stay labelled as placeholders.

## Layout

- `docs/` — requirements, plan, reports (one per phase), primers, explainers, archive; `docs/research/` holds
  background research (web-sourced, unverified until checked; e.g. `solar-plant-data-sources.md`)
- `src/lab_common/` — `texas.py` (boundary, cells, `write_json_atomic`), `horizons.py` (one JSON per horizon
  from a canonical Parquet), `site.py` (site-check helpers), `PINNED`
- `src/crc_data_explorer/` — data build of the Texas data explorer: `catalog.py` (E1), `hazards.py`
  (CRC Open hazards, `for_assets` check), `build.py` (`python -m crc_data_explorer.build`), `check_site.py`
- `src/crc_lab/storm_events/` — `plan.py` (S1 snapshot), `parse.py` (S2), `geometry.py` (S3 cells),
  `table.py` (S4 event table + data card), `compare.py` (S5), `explorer_layer.py` (S6),
  `build.py` (`python -m crc_lab.storm_events.build [--compare]`)
- `src/crc_data_explorer/sources.py`, `tracks.py` — files built through crc-sdk under `site/data/sources/`
  (IBTrACS tracks with wind radii, CO-OPS, GHCNh, ERA5 baseline)
- `src/crc_lab/curves/` — `annual_maxima.py` (C1), `fit.py` (C2 pooling, C3 `from_table`, cards, `for_assets`
  checks), `sensitivity.py`, `build.py` (`python -m crc_lab.curves.build [--sensitivity] [--verify]`)
- `src/crc_lab/assets/` — `solar.py` (USPVDB asset table), `value.py` (NREL ATB cost, `reference/`),
  `osm_outlines.py` (OpenStreetMap outlines for plants USPVDB lacks, display only; `--fetch` once, committed in
  `reference/osm_solar_outlines.geojson` with a card; drawn within 5 km of the EIA position or in the EIA county,
  `--recheck` re-applies that rule; `python -m crc_lab.risk_layer --outlines-only` refreshes just the outlines in
  `plants_detail.json` without built outputs; ODbL, report 15),
  `exposure.py` (hail at the asset by local report density), `real_estate.py` (Fort Bend comparison),
  `build.py` (`python -m crc_lab.assets.build [--sensitivity]`)
- `src/crc_lab/radar/` — `mrms.py` (MRMS hail size grid), `swdi.py` (NEXRAD hail signatures 1995 on), `analysis.py`,
  `build.py`, `compare_cells.py` (four-source hail days per cell); `src/crc_lab/decisions.py` (decisions document)
- `src/crc_lab/impacts/` — Phase 5: `hail_v0.json` (the spec's parameters), `hail_curves.py` (the four v0 curves; numpy only,
  no crc imports, liftable into crc-sdk), `annual.py` (events to a year's damage ratio, capped), `crc_adapter.py`
  (tabulated `ImpactExpression`s), `build.py` (`just impacts`: loss per plant, report 5, plant panel fields)
- Stage CA: `src/crc_lab/assets/components.py` + `components.json` (a plant as components: value shares, hazards,
  downtime tiers), `src/crc_lab/impacts/composite.py` (`just components`: loss by component and hazard per simulated
  year, lost revenue; report 11 via `report11.py`); Stage M: `measures.py` + `measures.json` (`just measures`: avoided loss and
  break-even cost of resilience measures against the composite; `benefit_cost.py` copied from the flood lab, CA-f; report 12 via
  `report12.py`); Stage S: `CRC_RADAR_AREA=texas` (whole state, north's calibration and bands plus `SOUTH_BANDS`), `--area texas` for
  composite and measures, report 13 via `report13.py` (`just statewide`)
- `docs/algorithms.md` (every calculation: formula, averaging, parameters, weakness; update it when an algorithm
  changes), `docs/plan-radar-loss-and-buildings.md` (draft plan for Phases 7 and 8);
  `src/crc_lab/assets/regional.py` (bias correction per region, the third basis)
- `docs/handover-plan.md` (state at the pause of 2026-11-11, where CRC is used, upstream candidates, next stages)
- `docs/open-questions.md` (questions waiting for Yuri), `docs/plan-explorer-next.md` (explorer plan, draft)
- `docs/hail-data-processing.md`, `docs/decisions.md`, `docs/data-sources.md` — how hail is processed, what was
  chosen and why, and every data source
- `docs/sources-track/` — requirements and plan for the other crc-sdk sources (probes in `tools/probes/`)
- `site/` — static pages, no build step: `index.html` + `landing.css` (landing), `hail/` (`index.html`, `hail.js`
  shell, `risk.js` + `charts.js` Risk tab, `methods.js`, `demo.js` the tour), `validation/` (assessments page) and
  `validation/explore/` (`index.html`, `explore.js` shell, `about.js`, `tour.js` the tour's last part), `shared/`
  (`tokens.css` colours and type, `site-header.js` + `site-header.css` the header of every page, `style.css` the map pages, `sources.css`, `util.js`, `sources.js` + `views/` the map viewer used by Hail
  evidence and Texas data), `layers.json` (registry), `sources.json` (hand-written catalogue);
  `site/next/index.html` only forwards old links
- `site/citywide/` — "NYC citywide flood": the city map (neighbourhood layers, buildings and flood maps at street
  zoom); data from `python -m flood_lab.page_citywide` (`just flood-citywide-page`, needs a built release),
  smoke test `tools/smoke-citywide.mjs`. The my-building page stays at `site/flood/mine/` and belongs to this project
- `site/mozambique/forward/` — "Future climate (trial)", the forward trial's page for the Chókwè area (draft, 20 Dec
  2026; plan `docs/flood/mozambique_forward_crcopen_cdt_plan.md`): CRC Open river flood and rain by period on the
  H3 cells they are stored on, and a paired annual loss run on a placeholder book. Data from
  `python -m flood_lab.mozambique.page_forward` and `python -m flood_lab.risk.forward_loss` (both need the trial's
  cache `data/cache/flood/mozambique/forward/`, so neither is in `just regen`); crc-sdk calls in
  `flood_lab/sources/crc_forward.py`. Since 21 Dec 2026 the page itself only forwards to the Risk Explorer, which
  shows the trial (datasets "Future climate (trial)" and the Future tab); the data files stay here
  Whole country (same day, draft): `data/country.json` (`python -m flood_lab.mozambique.forward_country`) and
  `data/country_loss.json` (`python -m flood_lab.risk.forward_loss_country`, province by province because crc-sdk
  limits the work and memory of one loss run) hold the same quantities per H3 cell for the country. They are shown
  by the Explorer (`site/mozambique/explorer/`, the engineering display) as the dataset group "Future climate (trial)",
  loaded when first switched on; smoke test `tools/smoke-mozambique-future.mjs`. The findings note
  `docs/flood/mozambique_forward_trial_findings.md` is generated by `python -m flood_lab.mozambique.forward_findings`
  The story's chapter "The future" (21 Dec 2026) reads `data/story_future.json` and `data/story_rain_change.png`, written
  by `python -m flood_lab.mozambique.story_future` from the committed trial files (in `just regen`; checked by
  `flood_lab.check_site`): a rain surface for the country (design guide 5b), the source's river flood in the south, and the
  provinces by the rise of the placeholder loss. After a change to the story, regenerate the report
  (`node tools/mozambique-report.mjs`)
  The project is "Mozambique Floods" and its map page the "Risk Explorer" since 21 Dec 2026 (owner). `country.json`
  also holds coastal flood (`crc:cflood`) and, per cell and period, the return period at which the first period's
  100-year level returns (`shift`; statement in `forward_country`)
  The story's chapter "By decade" (21 Dec 2026) reads `data/decades.json` and, once the map is made,
  `data/decades_cells.json` (both from `forward_country`, which needs the cache): river flood depth class per cell for
  seven return periods and nine climates, and where the cells at 1 m or deeper [P] spread
  The Risk Explorer reads the same two files (21 Dec 2026): its river flood dataset follows the toolbar's return period,
  with the colouring "where 1 m or deeper spreads", a grid of one cell's depth classes in Here and the areas in the
  Future tab. The project's link in the header opens the Outlook (owner, 24 Dec 2026; it was the Story, now named
  "Full Story" in the header). The Risk Explorer is at `site/mozambique/explorer/` since 24 Dec 2026 (`index.html`,
  `mozambique.js`, `mozambique.css`; it was the folder's own page until then); `site/mozambique/index.html` forwards to
  the Outlook, or to the Explorer when the address carries an Explorer state (`#rp=…`, an old link).
  Mozambique Floods is published as a site of its own since 24 Dec 2026 (owner): https://shlyakh.github.io/mozambique-floods/,
  the Pages site of the repository `shlyakh/mozambique-floods`, which holds only the built site. The pages are still
  written and tested here, in `site/mozambique/`. `tools/build-mozambique-site.py site <dir>` assembles the site (the
  folder as the root, `shared/` with the tokens and the header, which runs alone through `window.CRC_SOLO`);
  `tools/publish-mozambique-site.sh` pushes it, run by the pages workflow on a push to `main` with the secret
  `MOZAMBIQUE_SITE_DEPLOY_KEY`; `just mozambique-site` builds and checks it locally (`tools/smoke-mozambique-site.mjs`).
  On the crc-lab site the project is not in the header of the other projects (`site:` in `site-header.js`), its
  landing card links to the new site, and the workflow publishes forwarding stubs at the old `mozambique/…` addresses
  (`build-mozambique-site.py stubs`, on a copy of `site/`). Served locally (`just serve`) the pages are as before.
  `site/mozambique/outlook/` — the Outlook, "Future Climate of Mozambique" (24 Dec 2026, draft): a short story that
  moves on by itself, a deck of the Full Story's steps (`<template id="deck">` in its `index.html`; engine, words and
  data are the Full Story's, `story/story.js` in deck mode); smoke test `tools/smoke-mozambique-outlook.mjs`.
  Both stories and the Risk Explorer open on the Crazy map unless the reader chose the Classic map (24 Dec 2026), and
  every map of a change between two climates uses the tokens `--chg-*` (teal less, sand little, red more)
  The stories draw the forward trial's river and coastal flood depths as smooth drawings of the source's cells, not as
  hexagons (owner, 24 Dec 2026; design guide 5b): the images and `surfaces.json` under `site/mozambique/forward/data/surfaces/`,
  written by `python -m flood_lab.mozambique.story_surfaces` from the committed `decades_cells.json` and `country.json`
  (in `just regen`; checked by `flood_lab.check_site`). The south for "The future", the coast round Beira, and one image
  for each return period and climate of "By decade". The Risk Explorer keeps the cells. The Outlook tells the recent
  floods in one paragraph of its cover (same day) and one slide, the 2026 flood at Chókwè as a satellite saw it (25 Dec 2026)
- `site/solar/` — "Texas hail and wind risk", the results page of the Texas hail and wind study (lead figures, loss by
  band, measures with break-even, stages, inputs, next steps); data from `python -m crc_lab.page_solar`, smoke test
  `tools/smoke-solar.mjs`; `site/solar/story/` the project's story (`index.html`, `story-text.html` the words,
  `story.js`, `story.css`; engine `site/shared/scrolly/`), data `site/solar/data/story.json` from the same generator,
  smoke test `tools/smoke-solar-story.mjs`
- `site/flood/analyse/` — the flood project's Analyse page (pick an asset, enter a value, read loss and break-even);
  data from `python -m flood_lab.page_analyse` (`just flood-analyse`), smoke test `tools/smoke-analyse.mjs`
- `src/crc_lab/risk_layer.py` — the Risk tab's data files (plants with measures and class breaks: v1 radar loss first
  since S-e, v0 from reports and v0 on the radar events as the comparison, the composite; report circles and
  outlines, damage curves v1 and v0 as values); run by `just impacts`, needs `just statewide` and `just components texas`
- `tools/smoke.mjs` (`node tools/smoke.mjs <out dir> [url] [width] [height] [--no-demo]`; `url` is the site root; it
  covers the hail page, the explorer page, the landing page and old addresses), `tools/record-demo.mjs` —
  headless Chrome smoke test and tour recorder; `site/data/` is generated and git-ignored except `sources/`,
  `assets/` and `hail_compare/`
- `tests/` — pytest, offline; `test_pins.py` guards the pins, `test_explorer.py` the build helpers,
  `test_storm_events.py` the parser and cells on `tests/fixtures/` (a fixed 2024 sample), `test_curves.py`
  the annual maxima and pooling on a synthetic event table
- `justfile` — `just data`, `just verify`, `just storm-events`, `just storm-events-compare`, `just curves`,
  `just curves-sensitivity`, `just site` (= `site-hail`, `site-explorer`, `site-validation`), `just all`, `just serve`, `just up`, `just test`, `just lint`
- `Dockerfile`, `Caddyfile`, `compose.yaml` — one container serving `site/` (E8); `.github/workflows/pages.yml`

Explorer conventions: curves are evaluated in Python at return periods 2–500 years and shipped as values
plus raw parameters; the page never re-implements a curve. Texas cells are those intersecting the state
polygon. Browser libraries are pinned by URL in `index.html` (h3-js before deck.gl; MapLibre as ESM).

## Releases and branches

- One branch: `main`. Side work happens in short-lived branches and is merged; no long-lived preview branches.
- `site/demo.webm` is re-recorded after each major release (`node tools/record-demo.mjs <work dir> <url>` against
  `just serve`), not on every change.
- Everything under `site/data/` is committed. Since the port of 2026-12-12 it is built with crc-sdk 1.2.0,
  except `site/data/sources/`, still the 0.11.2 build (`site/data/README.md`). The pages workflow rebuilds
  the explorer hazards, the Storm Events layer and the hail and gust curves on deploy; the last two through
  `tools/pages-storm-events.sh`, which gives each a time limit (15 and 10 minutes) and, when either fails or runs
  out of time, publishes the committed copies under `site/data/storm-events/` and `site/data/hazards/` with a warning
  on the run (NOAA served the runner slowly on 2026-12-20). The build job stops at 60 minutes.
- Source groups in `site/layers.json`: "Reached through crc-sdk" and "Experimental new sources" (second).

## Task runner: why `just`

Recipes live in `justfile` and are run with [`just`](https://github.com/casey/just), a command runner.
It was added in Phase 0 (2026-11-10) by the agent, to give requirement G5 ("one command rebuilds
everything") a home; the choice over `make` was not discussed then and is written down here on 2026-11-17.

- Why not `make`: the recipes are named commands, not files to rebuild, so `make`'s timestamp logic is
  unused; recipes take arguments (`just validation-assess ibtracs`); `just` alone lists every recipe with
  its comment; no tab rule and no `.PHONY`.
- Cost: `make` is preinstalled and `just` is not. Install it with `uv tool install rust-just`
  (`brew install just` tried to compile from source on macOS 14 and failed).
- It is optional: every recipe is a `uv run ...` line that can be typed directly, and the GitHub
  workflows and the Dockerfile do not call `just`. Replacing it with `make` would be a mechanical change.

## Checks

```sh
just test     # uv run pytest -q
just lint     # uv run ruff check src tests && uv run ruff format --check src tests
```

Before anything is merged into `main`: `just regen` (rebuilds every generated, committed file: flood data
cards and gallery, validation inventory), commit what changed, then `just ci`. `just ci` runs
`tools/ci.sh`, the same script the pages workflow runs, so a pass locally is a pass on GitHub. `just hooks`
(once per clone) makes a push of `main` run it first. When the workflow fails, fix the cause in
`tools/ci.sh` or the generator, not one test at a time.

The validation monitor (`.github/workflows/validation-monitor.yml`) is separate: it fails on purpose when
an assessment is stale (a publisher file changed, or a framework release listed in
`src/data_source_check/revalidate.toml` is installed). Yuri re-validates selected releases only
(2026-11-28): any other release leaves an assessment current, and the monitor and the page say which
version it was assessed on. The fix for a stale assessment is a staged re-run and Yuri's acceptance
(`just validation-monitor-rerun`, `just validation-accept <id>`), never a change to the check.
