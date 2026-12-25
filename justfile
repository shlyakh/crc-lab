# crc-lab task runner. `just` lists targets. G5: `just all` rebuilds every data file and the site.

set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Install the pinned environment
setup:
    uv sync --all-extras --group dev

# Offline tests, including the version-pin guard
test:
    uv run pytest -q -n auto

# crc_event_loss against Oasis LMF's EP tables (BSD-3; P-6 of docs/research/event-loss-prior-art.md).
# Not a project dependency: it brings numba and about 40 other packages; first run compiles ~25 s.
event-loss-crosscheck:
    uv run --with oasislmf==2.5.10 pytest -q tests/event_loss

# Every check the pages workflow runs (tools/ci.sh; the workflow calls the same script). Run before merging into main.
ci:
    bash tools/ci.sh

# Rebuild every generated file that is committed and checked by `just ci`, offline
regen:
    uv run python -m flood_lab.data_cards
    uv run --extra flood --with matplotlib python -m flood_lab.checks.asset_schematics
    uv run python -m flood_lab.gallery
    uv run python -m flood_lab.comparison
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.coastal_slide
    uv run --extra flood python -m flood_lab.page2
    uv run --extra flood python -m flood_lab.page_about
    uv run --extra flood python -m flood_lab.page_analyse
    uv run --extra flood python -m flood_lab.page_mozambique
    uv run --extra flood python -m flood_lab.mozambique.story_future
    uv run --extra flood python -m flood_lab.mozambique.story_surfaces
    uv run python -m crc_lab.page_solar
    uv run python -m data_source_check.build
    uv run python -m data_source_check.validation_tier --report-only

# Validation tier of the source values (plan-validation-tier.md §4): checks on the regression runs'
# caches, one record per source in site/validation/data/validation/, report V11
# (just validation-tier [--only <source>] [--cache <folder>] | --report-only)
validation-tier *args:
    uv run python -m data_source_check.validation_tier {{args}}

# Run tools/ci.sh before every push of main from this clone (.githooks/pre-push); undo: git config --unset core.hooksPath
hooks:
    git config core.hooksPath .githooks

# Lint and format check
lint:
    uv run ruff check src tests
    uv run ruff format --check src tests

# Fix lint and formatting in place
fix:
    uv run ruff check --fix src tests
    uv run ruff format src tests

# Releases of crc-sdk and crc-framework newer than the pins, with notes (network; changes nothing)
upstream-check *flags:
    uv run python tools/upstream.py check {{flags}}

# Move one pin to the next release: clone tag, hand-written versions, changelog row, uv lock and sync (--dry-run first)
upstream-bump package version *flags:
    uv run python tools/upstream.py bump {{package}} {{version}} {{flags}}

# Upstream names our code uses that the installed crc-sdk or crc-framework no longer has (offline; exit 1 if any)
upstream-surface:
    uv run python tools/crc_surface.py check

# After a pin move, in minutes: names we use that are gone, offline tests, quick staged re-runs (network)
release-check:
    uv run python tools/crc_surface.py check
    -uv run pytest -q
    uv run python -m data_source_check.monitor --rerun --profile quick

# Our findings probed against crc-sdk 1.0 in a throwaway environment (never the project's; network unless --offline):
# just v1-probes 1.0.0a1 1.0.0a2 [--only <id>] [--list] [--offline]; report in docs/reports/v1-probes-<sdk>.md
v1-probes sdk_version framework_version *flags:
    uv run --no-project --python 3.12 --prerelease allow \
        --with "crc-sdk[zarr,raster,netcdf]=={{sdk_version}}" \
        --with "crc-framework=={{framework_version}}" \
        --with "rasterio<1.5.2; sys_platform == 'darwin'" \
        python -B tools/probes/v1/run.py {{flags}}

# Rebuild every explorer data file from CRC Open and the Census boundary (needs the network)
data:
    uv run python -m crc_data_explorer.build

# Same, then check shipped values against crc-sdk's evaluate at sampled cells
verify:
    uv run python -m crc_data_explorer.build --verify

# NOAA Storm Events: snapshot (about 400 MB, cached), Texas event table, explorer layer
storm-events:
    uv run python -m crc_lab.storm_events.build

# Same, plus the two-source comparison report (needs the Source Cooperative copy in the cache)
storm-events-compare:
    uv run python -m crc_lab.storm_events.build --compare
# Sources track: CO-OPS water-level stations, GHCNh station curves, ERA5, JRC (network); IBTrACS tracks
# stop on a crc-sdk 1.2 gap (docs/reports/u6-hail-explorer-1.2.0.md): pass --only to choose builders
sources:
    uv run python -m crc_data_explorer.sources --verify

# Hail-size and thunderstorm-gust curves from the Storm Events table, into CRC and the explorer
curves:
    uv run python -m crc_lab.curves.build

# Same, plus the sensitivity note (pooling ring, start year, family) at ten cities
curves-sensitivity:
    uv run python -m crc_lab.curves.build --sensitivity

# Solar plants (USPVDB), replacement value (NREL ATB), hail exposure by local report density
assets:
    uv run python -m crc_lab.assets.build

# Same, plus the exposure sensitivity note
assets-sensitivity:
    uv run python -m crc_lab.assets.build --sensitivity

# First reporting-bias correction for hail reports: population and roads (report 5)
reporting-bias:
    uv run python -m crc_lab.assets.reporting_bias

# Radar hail: MRMS daily maxima (needs the 'radar' extra), hail signatures 1995 on, plant table, source comparison
radar:
    uv run --extra radar python -m crc_lab.radar.mrms
    uv run python -m crc_lab.radar.swdi
    uv run python -m crc_lab.radar.build
    uv run python -m crc_lab.radar.compare_cells

# Stage R pulls (report 7): population tiles, MYRORSS 1998-2011 stream-and-cut (hours; resumable), MRMS from
# Iowa State 2019-09-28 to 2020-10-13, daytime MESH for the pairs, NARR environment, GridRad-Severe overlap years
radar-r-pull:
    uv run python -m crc_lab.radar.popmask --fetch
    uv run python -m crc_lab.radar.myrorss
    uv run --extra radar python -m crc_lab.radar.mrms_isu
    uv run --extra radar python -m crc_lab.radar.daytime
    uv run python -m crc_lab.radar.envfilter --first 2019 --last 2025
    uv run python -m crc_lab.radar.envfilter --first 1997 --last 2011
    uv run python -m crc_lab.radar.gridrad

# Stage R statewide re-pulls (decision of 2026-12-13, run at night): daytime MRMS on days with MESH >= 19 mm
# anywhere in Texas, GridRad-Severe cut to Texas. MYRORSS, Iowa State, AWS daily and NARR already cover Texas.
radar-r-pull-texas:
    uv run --extra radar python -m crc_lab.radar.daytime --box texas --workers 4
    uv run python -m crc_lab.radar.gridrad --box texas

# Stage R lightning (R3): NLDN CG density for the hours of the calibration pairs (~25 min, ~25 MB)
radar-r-lightning:
    uv run --extra radar python -m crc_lab.radar.lightning --workers 8

# Stage R build (report 7): mask, pairs, conversion and skill, swath catalogue, environment weights, transposed
# event set, loss per plant through crc_event_loss, validation R10, data cards (after radar-r-pull and impacts)
radar-r:
    uv run python -m crc_lab.radar.stage_r
    uv run python -m crc_lab.radar.report7

# Stage R in the northern-Texas study area (after radar-r-pull-texas and radar-r-lightning-north): report 8
radar-r-north:
    CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r
    CRC_RADAR_AREA=north uv run python -m crc_lab.radar.report8

# NLDN lightning for the study area's calibration hours (its own cache, data/cache/nldn-north)
radar-r-lightning-north:
    CRC_RADAR_AREA=north uv run python -m crc_lab.radar.lightning --workers 8

# Phase 5: hail loss per solar plant from the v0 impact curves (after assets, reporting-bias and radar);
# risk_layer also reads the statewide v1 loss and composite (after statewide, components texas)
impacts:
    uv run python -m crc_lab.impacts.build
    uv run python -m crc_lab.risk_layer

# Stage W: station gusts from GHCNh (network on first run; ~350 MB cache), NIST check, fits, Storm Events MG/EG
wind:
    uv run python -m crc_lab.wind.build --fetch

# Stage T: SPC tornado tracks (9 MB, cached), Weibull widths and lengths, crossing probability per plant
tornado:
    uv run python -m crc_lab.tornado.build

# Indicative yearly damage ratio from the v0 wind curves (after wind and tornado)
wind-indicative:
    uv run python -m crc_lab.wind.indicative

# Hail page layers for convective wind (gust reports per cell, gust stations) from data/wind; files committed
wind-site:
    uv run python -m crc_lab.wind.site_layer

# Tornado crossing per plant on the hail page (site/data/tornado/ and its registry entries; after `just tornado --extent texas --centred`)
tornado-site:
    uv run python -m crc_lab.tornado.site_layer

# Stage J: joint (MESH, gust) events, stow cases and the J4 check, report 9 (after wind and radar-r-north; offline)
joint:
    uv run python -m crc_lab.joint.build

# Stage J layer on the hail page: hail with strong wind per gust station (site/data/joint/, registry entries)
joint-site:
    uv run python -m crc_lab.joint.site_layer

# Date each map source in site/layers.json by the last change of its data files (git; run before committing new map data)
stamp-updated *flags:
    uv run python tools/stamp_updated.py {{flags}}

# Stage V: hail damage v1 beside v0 on the study-area event set, report 10 (after joint; runs Stage R north, ~15 min)
hail-v1:
    CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r
    uv run python -m crc_lab.impacts.report10

# Stage CA: plants as components, loss by component and hazard, lost revenue, report 11 (after hail-v1, tornado --extent texas --centred, wind-indicative; seconds).
# area=texas: the statewide run (after radar-r-texas), into data/assets/composite_texas/ for report 13
components area="north":
    uv run python -m crc_lab.impacts.composite --area {{area}}

# Stage M: resilience measures against the CA composite, avoided loss and break-even cost, report 12 (after radar-r-north with the measure cases, and components; about a minute).
# area=texas: the statewide run (after components texas), into data/assets/measures_texas/ for report 13
measures area="north":
    uv run python -m crc_lab.impacts.measures --area {{area}}

# Stage S: Stage R for the whole state with the north's calibration and bands, v0 and every v1 case per band, no
# sensitivities (after radar-r-north, whose files are the reproduction check's reference, and joint)
radar-r-texas:
    CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.stage_r --quick

# Stage S: statewide hail v1, composite and measures, report 13 (radar-r-texas, components texas, measures texas)
statewide: radar-r-texas
    uv run python -m crc_lab.impacts.composite --area texas
    uv run python -m crc_lab.impacts.measures --area texas
    uv run python -m crc_lab.impacts.report13

# R13: night-conversion sensitivity (after statewide; ~10 min). Night share f, then the band event sets again with the
# night fit on every event into data/assets/radar_r_texas/night/, composite and measures into *_texas_night/, report 13 §8
r13-night:
    CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.night
    uv run python -m crc_lab.impacts.composite --area texas --night
    uv run python -m crc_lab.impacts.measures --area texas --night
    uv run python -m crc_lab.impacts.report13

# Study-area outlines on the hail page (focus box and D1; site/data/assets/study_area.geojson)
study-area:
    uv run python -m crc_lab.study_area

# The decisions document with its charts (after all builds)
decisions:
    uv run python -m crc_lab.decisions

# Source validation project: inventory, findings and page data from the installed crc-sdk (no network)
validation:
    uv run python -m data_source_check.build

# Source validation: assess one source against its publisher (network; then rebuilds the page data)
validation-assess source:
    uv run python -m data_source_check.build {{source}} --live

# Source validation: has a publisher file or the framework changed since each assessment? (network)
validation-monitor:
    uv run python -m data_source_check.monitor

# Source validation: also re-run what is stale into a staging folder (does not publish)
validation-monitor-rerun *flags:
    uv run python -m data_source_check.monitor --rerun {{flags}}

# Source validation: publish a staged re-run after reading docs/validation/monitoring.md
validation-accept source:
    uv run python -m data_source_check.monitor --accept {{source}}

# Source validation: what the inventory knows about an unassessed source, for whoever drafts its assessment
validation-brief source:
    uv run python -m data_source_check.draft brief {{source}}

# Source validation: run a drafted assessment into the draft folder (never the page); add --live by hand to download
validation-draft source:
    uv run python -m data_source_check.build {{source}} --draft

# Source validation: is a draft complete? (deterministic gate)
validation-draft-check source:
    uv run python -m data_source_check.draft check {{source}}

# Source validation: read a draft as the page would show it, from a throwaway copy of the site (http://127.0.0.1:8772/validation/)
validation-draft-preview source:
    uv run python -m data_source_check.draft preview {{source}}
    python3 -m http.server 8772 --bind 127.0.0.1 --directory data/cache/validation/drafts/preview/site

# Source validation: the per-cell review maps of the JRC flood findings, for the map explorer (from the caches)
validation-maps:
    uv run python -m data_source_check.assessments.jrc_flood_areas --maps

# Source validation: a person publishes a complete draft's records
validation-draft-accept source:
    uv run python -m data_source_check.draft accept {{source}}

# Check that the static site is complete, project by project
site: site-hail site-explorer site-validation site-flood

# Texas hail risk: page files and the layers of origin crc-lab
site-hail:
    uv run python -m crc_lab.check_site
    uv run python -m crc_lab.page_solar --check

# Texas CRC data explorer (under the validation project): page files and the layers of origin crc-sdk
site-explorer:
    uv run python -m crc_data_explorer.check_site

# Source validation: the assessments page and its records
site-validation:
    uv run python -m data_source_check.check_site

# Everything: all data, then site
all: data storm-events curves assets sources site

# Serve the site locally (http://127.0.0.1:8000)
serve:
    mkdir -p site/explainers && cp docs/explainers/*.html docs/explainers/README.md site/explainers/
    python3 -m http.server 8000 --bind 127.0.0.1 --directory site

# Serve the site from one container (http://127.0.0.1:8080)
up:
    docker compose up --build

# Flood lab: the gallery and data cards are complete and match what the generators write now
site-flood:
    uv run python -m flood_lab.check_site

# Flood lab: data cards from the reviewed source facts (src/flood_lab/facts/)
flood-facts:
    uv run python -m flood_lab.data_cards

# Flood citywide W4: build the table, meta, card and measures of a release into data/release/<tag>/
# (refuses a dirty tree; ~2 min). It never publishes: it prints the command for Yuri to run.
flood-nyc-release tag="flood-nyc-v0.2":
    uv run --extra flood python -m flood_lab.citywide.table --tag {{tag}} --require-clean
    @echo ""
    @echo "Built. To publish, Yuri runs (not run here):"
    @echo "gh release create {{tag}} data/release/{{tag}}/flood_nyc_buildings.parquet data/release/{{tag}}/flood_nyc_buildings.csv data/release/{{tag}}/meta.json data/release/{{tag}}/measures.csv data/release/{{tag}}/detailed_unjoined.csv data/release/{{tag}}/DATA_CARD.md --title '{{tag}}: NYC flood cost per building (screening)' --notes-file data/release/{{tag}}/DATA_CARD.md"

# Flood validation B2a: plausibility checks of a release (invariants and screens, plan-validation-tier.md
# section 5); e.g. `just flood-validate-b2a --release data/release/flood-nyc-v0.1`. Writes the record
# v-plausibility.json and, git-ignored, the flagged rows and a summary in data/cache/flood/validation/b2a/
flood-validate-b2a *args:
    uv run --extra flood python -m flood_lab.checks.v_plausibility {{args}}

# Flood validation B2b: what-if analysis of a release (basement fill above the floor, storm-tide onset,
# two tiers, wet-only neighbourhood screen, sensitivity table; plan-validation-tier.md 5.4, 5.5). Re-runs
# the builder's engine with one assumption changed; never changes the release. E.g. `just
# flood-validate-b2b --release data/release/flood-nyc-v0.1 [--maps-cache <flood cache>]`. Writes the
# record v-sensitivity.json and, git-ignored, CSVs and a summary in data/cache/flood/validation/b2b/
flood-validate-b2b *args:
    uv run --extra flood python -m flood_lab.checks.v_sensitivity {{args}}

# Flood validation B3: plausibility of Brooklyn's own outputs F6 to F9 (plan-validation-tier.md §7),
# read from the committed site/flood/data and, if present, F6's event-loss table in the cache. Writes
# the record v-brooklyn.json and, git-ignored, flagged items and a summary in
# data/cache/flood/validation/b3/. `--no-event-losses` reads the committed files only
flood-validate-b3 *args:
    uv run --extra flood python -m flood_lab.checks.v_brooklyn {{args}}

# Flood validation B4: outcomes analysis of a release against NFIP claims, 311 flooding requests and the
# City's Sandy inundation zone (plan-validation-tier.md §5.6; no retuning); e.g. `just flood-validate-b4
# --release data/release/flood-nyc-v0.1 [--fetch] [--maps-cache <flood cache>] [--bes-cache <flood cache>]`.
# Downloads to data/cache/flood/b4/; writes the record v-outcomes.json and, git-ignored, CSVs, a GeoJSON
# of hits and misses and a summary in data/cache/flood/validation/b4/
flood-validate-b4 *args:
    uv run --extra flood python -m flood_lab.checks.v_outcomes {{args}}

# NYC citywide flood: the map page's data (site/citywide/data/) from a built release (just flood-nyc-release)
flood-citywide-page *args:
    uv run --extra flood python -m flood_lab.page_citywide {{args}}

# Forward trial: data of the Chókwè forward-scenario page (site/mozambique/forward/) from the trial's cache
flood-mozambique-forward-page *args:
    uv run --extra flood python -m flood_lab.mozambique.page_forward {{args}}

# Forward trial B1: paired annual loss runs (crc-sdk LossRun) on CRC Open river flood at Chókwè, for the same page
flood-mozambique-forward-loss *args:
    uv run --extra flood python -m flood_lab.risk.forward_loss {{args}}

# Forward trial, whole country: CRC Open river flood and rain per H3 cell for the Explorer (site/mozambique/forward/data/country.json)
flood-mozambique-forward-country *args:
    uv run --extra flood python -m flood_lab.mozambique.forward_country {{args}}

# Forward trial, whole country: the paired loss runs by province (country_loss.json); about 35 minutes
flood-mozambique-forward-country-loss *args:
    caffeinate -i uv run --extra flood python -m flood_lab.risk.forward_loss_country {{args}}

# The story's chapter "The future": its data file and rain map, from the forward trial's committed files (--check compares)
flood-mozambique-story-future *args:
    uv run --extra flood python -m flood_lab.mozambique.story_future {{args}}

# The stories' smooth maps of the forward trial's flood depths, drawn from the committed cell files (--check compares)
flood-mozambique-story-surfaces *args:
    uv run --extra flood python -m flood_lab.mozambique.story_surfaces {{args}}

# Forward trial B3: the findings note (docs/flood/mozambique_forward_trial_findings.md) from the trial's records
flood-mozambique-forward-findings *args:
    uv run --extra flood python -m flood_lab.mozambique.forward_findings {{args}}

# Mozambique river flood: the map page's data (site/mozambique/data/) from the cached JRC tiles and the M1 record
flood-mozambique-page *args:
    uv run --extra flood python -m flood_lab.page_mozambique {{args}}

# Mozambique Floods: release checks of the Risk Explorer, the Full Story, the Outlook, the report and the Explorer's
# future-climate datasets: the copy linter and the five smoke tests (1440, 390 and 320 px); url is a served site root (`just serve`)
# or the live site; screenshots go to `out`
mozambique-checks url="http://127.0.0.1:8000/" out="/tmp/mozambique-checks":
    #!/usr/bin/env bash
    set -u
    root="{{url}}"; root="${root%/}/"
    fail=0
    node .claude/skills/scrolly-data-story/scripts/check-copy.mjs site/mozambique/story/index.html site/mozambique/story/story.js site/mozambique/story/story-text.html site/mozambique/story/story-text.js site/mozambique/explorer/index.html site/mozambique/explorer/mozambique.js site/mozambique/outlook/index.html tools/mozambique-report.mjs || fail=1
    node tools/smoke-mozambique.mjs "{{out}}/smoke-map" "${root}mozambique/explorer/" || fail=1
    node tools/smoke-mozambique-story.mjs "{{out}}/smoke-story" "${root}mozambique/story/" || fail=1
    node tools/smoke-mozambique-outlook.mjs "{{out}}/smoke-outlook" "${root}mozambique/outlook/" || fail=1
    node tools/smoke-mozambique-report.mjs "{{out}}/smoke-report" "${root}" || fail=1
    node tools/smoke-mozambique-future.mjs "{{out}}/smoke-future" "${root}mozambique/explorer/" || fail=1
    if [ "$fail" -ne 0 ]; then echo "mozambique-checks: a check failed (see above)"; exit 1; fi
    echo "mozambique-checks: all passed; read the screenshots in {{out}}"

# Mozambique Floods as a site of its own: build it into `out`/mozambique-floods, serve it under that path as GitHub
# Pages does, and run its smoke test; nothing is published (that is tools/publish-mozambique-site.sh, run by the
# pages workflow on a push to main)
mozambique-site out="/tmp/mozambique-site" port="8010":
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf "{{out}}/pages" && mkdir -p "{{out}}/pages"
    python3 tools/build-mozambique-site.py site "{{out}}/pages/mozambique-floods" --url https://shlyakh.github.io/mozambique-floods/
    python3 -m http.server {{port}} --bind 127.0.0.1 --directory "{{out}}/pages" >/dev/null 2>&1 &
    server=$!; trap 'kill $server' EXIT; sleep 1
    node tools/smoke-mozambique-site.mjs "{{out}}/smoke" "http://127.0.0.1:{{port}}/mozambique-floods/"
    echo "mozambique-site: built and checked in {{out}}/pages/mozambique-floods"

# Mozambique Floods: the report (site/mozambique/report/: index.html, report.css, fig/, the PDF) generated from the
# story and the data files; url is a served site root (`just serve`)
mozambique-report url="http://127.0.0.1:8000/":
    node tools/mozambique-report.mjs --url "{{url}}"

# Texas hail and wind risk: checks of the results page and the story: copy linter, scroll QA at 1440, 390 and 320 px
# and both smoke tests; url is a served site root (`just serve`) or the live site; screenshots go to `out`
solar-checks url="http://127.0.0.1:8000/" out="/tmp/solar-checks":
    #!/usr/bin/env bash
    set -u
    root="{{url}}"; root="${root%/}/"
    fail=0
    node .claude/skills/scrolly-data-story/scripts/check-copy.mjs site/solar/story/index.html site/solar/story/story.js site/solar/story/story-text.html || fail=1
    QA_IGNORE=openfreemap node .claude/skills/scrolly-data-story/scripts/qa-scrolly.mjs "{{out}}/qa-scrolly" "${root}solar/story/" --figures "#chart-box" || fail=1
    node tools/smoke-solar.mjs "{{out}}/smoke-solar" "${root}solar/" || fail=1
    node tools/smoke-solar-story.mjs "{{out}}/smoke-story" "${root}solar/story/" || fail=1
    if [ "$fail" -ne 0 ]; then echo "solar-checks: a check failed (see above)"; exit 1; fi
    echo "solar-checks: all passed; read the screenshots in {{out}}"

# Flood citywide W5: open the workshop notebook locally with the engine (Jupyter Lab, repo environment)
flood-nyc-notebook:
    uv run --extra flood --group dev jupyter lab docs/flood/notebooks/flood_nyc_start.ipynb

# Flood lab F6: exposures (PLUTO and Hazus substitutes; --fetch asks the PLUTO API), CH-31
flood-exposures *flags:
    uv run --extra flood python -m flood_lab.assets.exposures {{flags}}

# Flood lab F6: event-loss table, CRC risk figures, brackets, bootstrap (~4 min), then the figures and gallery
flood-f6:
    uv run --extra flood python -m flood_lab.risk.metrics
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f6_risk
    uv run python -m flood_lab.gallery

# Flood lab F7: measures, outage, break-even benefit-cost (writes site/flood/data/f7/)
flood-f7:
    uv run --extra flood python -m flood_lab.risk.f7_run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f7_measures
    uv run python -m flood_lab.gallery

# Flood lab FA: component prototype, Hudson Avenue as three components (writes site/flood/data/fa/)
flood-fa:
    uv run --extra flood python -m flood_lab.risk.fa_run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.fa_components
    uv run python -m flood_lab.gallery

# Flood lab C0: coastal inventory and the rain-only regression
flood-c0:
    uv run --extra flood python -m flood_lab.checks.c0_inventory
    uv run python -m flood_lab.gallery

# Mozambique M1: JRC river flood maps through crc-sdk in 0.5 degree pieces, with the independent
# reader on every tile (fetches what the cache lacks when the JRC server answers; else reads the
# local copy). Pass e.g. `--area gaza` or `--pieces 5`.
flood-m1 *args:
    uv run --extra flood python -m flood_lab.checks.m1_jrc_hazard {{args}}
    uv run python -m flood_lab.gallery

# Mozambique M2: exposure by province (GHSL people, Open Buildings, WorldCover cropland) on the JRC
# maps. Fetch first with `just flood-m2 --fetch ghsl,buildings,worldcover` (chunks, raw files deleted)
flood-m2 *args:
    uv run --extra flood python -m flood_lab.checks.m2_exposure {{args}}
    uv run python -m flood_lab.gallery

# Mozambique M15a: present-day coastal flooding from published maps (Aqueduct whole coast, Deltares at Beira),
# screening; land, people, buildings, cropland, sea against river, coastal.json. `--fetch` first (about 420 MB)
flood-m15a *args:
    uv run --extra flood python -m flood_lab.checks.m15a_coastal {{args}}
    uv run python -m flood_lab.gallery

# Mozambique M3: the JRC maps scored against the EMSR857 extents at Chókwè (CSI, hit rate, false
# alarm ratio, bias, FSS; block bootstrap), with a GLO-30 terrain-fill baseline. `--fetch` first
flood-m3 *args:
    uv run --extra flood python -m flood_lab.checks.m3_chokwe_score {{args}}
    uv run python -m flood_lab.gallery

# Mozambique M5: Chókwè domain, GLO-30 corrected for trees and buildings, SWORD channel sized from the
# GEOGLOWS 2-year flow, OSM structures with a DEM embankment detector. `--fetch` first (about 3.5 GB)
flood-m5 *args:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.m5_domain_terrain {{args}}
    uv run python -m flood_lab.gallery

# Mozambique M6: satellite inventory for 2000, 2013 and 2026, one extent layer per source (EMSR857, GFM,
# UNOSAT, lab Landsat water maps; the Global Flood Database benchmark-only), the JRC GSW permanent-water
# mask, and FLEXTH depth from each extent (called from the cache). `--fetch` first (about 1 GB)
flood-m6 *args:
    uv run --extra flood --with matplotlib --with opencv-python-headless==5.1.0.95 --with astropy==8.0.3 python -m flood_lab.checks.m6_truth_set {{args}}
    uv run python -m flood_lab.gallery

# FABDEM as a local reference only (licence CC BY-NC-SA 4.0; never published): GLO-30, corrected terrain
# and FABDEM in 0.25 x 0.25 degrees around Chókwè. Needs `just flood-m5` first and the archive in the
# cache (`--fetch`, 841 MB); writes only to local/mozambique/fabdem/ of the main checkout
flood-m5-fabdem-local *args:
    uv run --extra flood --with matplotlib python -m flood_lab.mozambique.fabdem_local {{args}}

# Flood lab C1: coastal datum harness and hazard band (offline; reads src/flood_lab/coastal/data/)
flood-c1:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c1_hazard
    uv run python -m flood_lab.gallery

# Flood lab C2: Sandy replay (one solver run; read again if already run), then its check
flood-c2:
    uv run --extra flood python -m flood_lab.coastal.run_levels replay
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c2_sandy_replay
    uv run python -m flood_lab.gallery

# Flood lab C3: the ladder of storm-tide runs (solver; rungs already run are read), then its check (writes c4 too)
flood-c3:
    uv run --extra flood python -m flood_lab.coastal.run_levels ladder
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c3_ladder
    uv run python -m flood_lab.gallery

# Flood lab C5: coastal depth-frequency curves and threshold cases
flood-c5:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c5_depth_frequency
    uv run python -m flood_lab.gallery

# Flood lab C6: coastal loss, the raise, and the combination with rain (writes site/flood/data/coastal/)
flood-c6:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c6_loss
    uv run python -m flood_lab.gallery

# Flood lab C7: provenance (needs the coastal cache), the page's coastal section, the slide, the check; then gallery and both pages
flood-c7:
    uv run python -m flood_lab.gallery
    uv run --extra flood python -m flood_lab.coastal_provenance
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.coastal_slide
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c7_page
    uv run python -m flood_lab.gallery
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.page2

# Flood lab C8 (optional): parametric cover on The Battery's annual maximum (table rebuilt from the NOAA cache when present), then gallery and both pages
flood-c8:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c8_parametric
    uv run python -m flood_lab.gallery
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.page2

# Flood lab coastal: the re-run after the ladder, no solver run (C3 check, C5, C6, then C7 with gallery, page, page2)
flood-coastal:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c3_ladder
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c5_depth_frequency
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c6_loss
    just flood-c7

# Flood lab C9: building transfer functions from the finished ladder rungs (re-run as rungs finish); then gallery and both pages
flood-c9:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c9_buildings
    uv run python -m flood_lab.gallery
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.page2

# Flood lab C10: coastal damage curves and the coastal year-loss table for buildings (reads C9's
# committed transfer functions; re-run after `just flood-c9` has read further rungs); then the
# gallery and both pages' generated listings
flood-c10:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c10_buildings_loss
    uv run python -m flood_lab.gallery
    uv run --extra flood python -m flood_lab.page
    uv run --extra flood python -m flood_lab.page2

# Flood lab C11: rain plus coastal for buildings, year by year (reads C10's coastal year table and
# the rain study's event-loss table in the cache; re-run after `just flood-c10`); then the gallery
flood-c11:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.c11_buildings_combined
    uv run python -m flood_lab.gallery

# C12: C10's coastal building loss run again through Oasis LMF (the rain study's route: oasislmf
# 2.5.10 in an isolated environment, not a project dependency); re-run after `just flood-c10`
flood-c12:
    uv run --extra flood --with matplotlib --with oasislmf==2.5.10 python -m flood_lab.checks.c12_oasis_crosscheck
    uv run python -m flood_lab.gallery

# C12's tests that need Oasis (skipped in `just test`)
flood-c12-test:
    uv run --with oasislmf==2.5.10 pytest -q tests/flood/test_c12_oasis_run.py

# Flood lab: rebuild the gallery of visual tests from the committed records, offline
flood-checks:
    uv run python -m flood_lab.gallery

# Flood lab F0: the CRC 1.0.0 calls on toy data; area scoring from the cache; facts from the reviewed drafts
flood-f0:
    uv run python tools/flood/f0_crc_calls.py --timing
    uv run python tools/flood/accept_facts.py
    uv run python -m flood_lab.checks.f0_area
    uv run --with matplotlib python -m flood_lab.checks.f0_area_maps
    uv run python -m flood_lab.data_cards
    uv run python -m flood_lab.gallery

# Flood lab F1: terrain for the study square from the cached USGS tile; the 5 m grid; the study area outline
flood-f1-terrain:
    uv run python -m flood_lab.terrain

# Flood lab F1: SFINCS grid and sub-grid tables on the real terrain, in the builder's own environment
flood-f1-grid:
    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' python src/flood_lab/hazard/real_grid.py --cache data/cache/flood

# Flood lab F1: the terrain record and its figures
flood-f1-check:
    uv run --with matplotlib python -m flood_lab.checks.f1_terrain

# Flood lab F1: substations, buildings and the asset table, with the record and its figures
flood-f1-assets:
    uv run --with matplotlib python -m flood_lab.checks.f1_assets

# Flood lab F2: loaders against their second readers, the CRC layer and observations, the primer's figures; offline
flood-f2:
    uv run --with matplotlib python -m flood_lab.checks.f2_sources
    uv run --with matplotlib python -m flood_lab.checks.f2_primer
    uv run python -m flood_lab.data_cards
    uv run python -m flood_lab.gallery

# Flood lab F2: export the Limited Flood map through ESRI's library (tools/flood/limited_flood_map/README.md)
flood-limited-map:
    uv run python tools/flood/limited_flood_map/export.py

# Flood lab F3: the SFINCS model of the square (pits filled, buildings raised, boundaries, sub-grid), in the builder's environment
flood-f3-base:
    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' --with scipy python src/flood_lab/hazard/sfincs_model.py base --cache data/cache/flood

# Flood lab F3: rain for a replay from the hourly radar file (storm = ida_2021 | sep29_2023; tref UTC "YYYYmmdd HHMMSS")
flood-f3-forcing storm tref hours:
    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' --with scipy python src/flood_lab/hazard/sfincs_model.py replay-forcing data/cache/flood/f3/mrms/{{storm}}.nc data/cache/flood/f3/forcing/{{storm}}.nc --tref "{{tref}}" --hours {{hours}}

# Flood lab F3: a queue of solver runs, one after another, resumable (hours; run it under caffeinate)
flood-f3-batch queue:
    caffeinate -i python3 tools/flood/f3_batch.py {{queue}}

# Flood lab F3 follow-up: maps and depths at the two lead substation sites
flood-f3-sites:
    uv run --with matplotlib python -m flood_lab.checks.f3_sites
    uv run python -m flood_lab.gallery

# Flood lab F3: the record and figures of the solver stage, from the runs in the cache; offline
flood-f3:
    uv run --with matplotlib python -m flood_lab.checks.f3_model
    uv run --with matplotlib python -m flood_lab.checks.f3_sites
    uv run python -m flood_lab.gallery

# Flood lab F3: the solver's lowest level per cell, from any finished run of the base (the comparison leaves out cells below the start level)
flood-f3-zb run="data/cache/flood/f3/runs/mod_q30":
    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' --with scipy python src/flood_lab/hazard/sfincs_model.py export-zb {{run}} data/cache/flood/f3/model/zb_5m.tif

# Flood lab F4: annual maximum 1-, 3- and 6-hour rainfall per AORC pixel (evidence for the domain)
flood-f4-ams:
    uv run --no-project --python 3.12 --with numpy --with numcodecs --with zarr python -I tools/flood/f4_aorc_ams.py --years 2002-2025
    uv run python -m flood_lab.hazard.domain_choice

# Flood lab F4: AORC v1.1 Zarr to RainyDay daily input over domain B
flood-f4-aorc-input:
    caffeinate -i uv run --no-project --python 3.12 --with numpy --with numcodecs --with zarr --with netcdf4 python -I src/flood_lab/hazard/aorc_rainyday.py convert --lat 39.3 41.6 --lon -75.6 -71.8 --years 2002-2025 --out data/cache/flood/f4/rainyday/input_B --workers 3

# Flood lab F4: run RainyDay on a parameter file, then read its output into tables
flood-f4-rainyday params log:
    caffeinate -i uv run python -m flood_lab.hazard.rainyday_run run {{params}} --log {{log}}

flood-f4-rainyday-read out:
    uv run python -m flood_lab.hazard.rainyday_run read {{out}} --box 40.6865 40.7230 -73.9882 -73.9403

# Flood lab F4: forcing and solver queue from a scenario selection
flood-f4-queue selection queue:
    python3 tools/flood/f4_queue.py {{selection}} {{queue}}

# Flood lab F4: run a queue into data/cache/flood/f4/runs/ (resumable)
flood-f4-batch queue:
    FLOOD_RUNS=data/cache/flood/f4/runs caffeinate -i python3 tools/flood/f3_batch.py {{queue}}

# Flood lab About page (site/flood/about/): its data and the two Mermaid sources, the diagrams drawn as PNG and SVG, copies for the page
flood-about:
    uv run --extra flood python -m flood_lab.page_about
    cd docs/flood/figures/diagrams && for f in about-architecture coastal-stages; do mmdc -i "$f.mmd" -o "$f.png" -w 1400 -s 2 -b white && mmdc -i "$f.mmd" -o "$f.svg" -w 1400 -b white; done
    uv run --extra flood python -m flood_lab.page_about

# Flood lab: redraw the diagrams (Mermaid sources in docs/flood/figures/diagrams/*.mmd) as PNG
flood-diagrams:
    cd docs/flood/figures/diagrams && for f in *.mmd; do mmdc -i "$f" -o "${f%.mmd}.png" -s 2 -b white; done

# Flood lab F4: status of the catalogue batch (add --watch 60 to refresh)
flood-f4-status *flags:
    python3 tools/flood/f4_status.py {{flags}}

# Flood lab F4: status of the rerun with the rain covering the square (CH-26)
flood-f4-status-cover *flags:
    FLOOD_RUNS=data/cache/flood/f4/runs_cover python3 tools/flood/f4_status.py {{flags}}

# Flood lab F4: run-on sensitivity on a 5 km model (square + 500 m ring); build, run, analyse, compare
flood-f4-ring-base:
    uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' --with scipy python src/flood_lab/hazard/sfincs_ring.py base --cache data/cache/flood

flood-f4-ring-batch:
    FLOOD_RUNS=data/cache/flood/f4/ring/runs caffeinate -i python3 tools/flood/f3_batch.py data/cache/flood/f4/ring/queue_ring.json
    for d in data/cache/flood/f4/ring/runs/ring_*/; do uv run --no-project --python 3.12 --with hydromt-sfincs==2.0.0 --with 'rasterio<1.5.2; sys_platform == "darwin"' --with scipy python src/flood_lab/hazard/sfincs_ring.py analyse "$d"; done

flood-f4-ring:
    uv run --with matplotlib python -m flood_lab.checks.f4_ring

# Flood lab F5 (first part): the Ida replay against the USGS high-water marks (FV1) and FloodNet
# sensors (FV2), with the second readers of the marks and the MRMS window (FS4); offline
flood-f5:
    uv run --with matplotlib python -m flood_lab.checks.f5_validation
    uv run python -m flood_lab.gallery

# Flood lab F5 (second part): the Jamaica Bay map overlap (FV3) and who saw the flood (FV5);
# offline from the cache (add --fetch-311 to fetch the 311 rows again first)
flood-f5-who-saw *args:
    uv run --with matplotlib python -m flood_lab.checks.f5_who_saw {{args}}
    uv run python -m flood_lab.gallery

# Flood lab F11: the draft page's data (site/flood/data/page.json) from committed outputs
flood-page:
    uv run --extra flood python -m flood_lab.page

# Flood lab Demo 1: the framework comparison's summary table for the page (site/flood/data/comparison.json)
flood-comparison:
    uv run python -m flood_lab.comparison

# Flood lab Demo 1: how the buildings' loss arises (BD-3 floor, curve with or without basement) and wall-depth percentiles; needs the F4 per-run cache
flood-building-mechanisms:
    uv run --extra flood python -m flood_lab.risk.building_mechanisms

# Flood lab Demo 1: side views of the two asset classes (substation, worked example building), docs and page copies
flood-assets-figures:
    uv run --extra flood --with matplotlib python -m flood_lab.checks.asset_schematics

# Flood lab F11b: the Demo 2 page's data (site/flood/data/page2.json) from committed records and F8/F9 outputs
flood-page2:
    uv run --extra flood python -m flood_lab.page2

# Flood lab, Analyse page (design step 2): one file of the area and substations, one of the buildings
flood-analyse:
    uv run --extra flood python -m flood_lab.page_analyse

# Flood "my building" page data: rain class and storm tide per building, map tiles (--fetch downloads the sources first)
flood-mine *args:
    uv run --extra flood python -m flood_lab.page_mine {{args}}
    uv run --extra flood python -m flood_lab.page_mine_map

# Flood lab FP10: re-run F6 and F7 for one substation and one raise height (metres), card and record
flood-rerun H SITE="S-383102724":
    uv run --extra flood python -m flood_lab.risk.single_asset --site {{SITE}} --height {{H}}

# Flood lab F9: emulator dataset from the F4 runs (and the extra RainyDay years)
flood-f9-data:
    uv run --extra flood python -m flood_lab.emulator.dataset
    uv run --extra flood python -m flood_lab.emulator.dataset --extra

# Resumable from data/cache/flood/f9/train/<TAG>/; a finished member is skipped; torch 2.5.1 on MPS.
# Flood lab F9: train emulator members (the ensemble of five: just flood-f9-train "0 1 2 3 4")
flood-f9-train MEMBERS="0" TAG="eval":
    caffeinate -s -i uv run --extra flood --extra emulator python -m flood_lab.emulator.train --members {{MEMBERS}} --tag {{TAG}}

# All 6,000 years with the members of TAG into f9/predict/<OUT>/, about 1 h; DROPOUT 5 passes, 0 for an ensemble.
# MEMBERS: member numbers to use (default all trained; the single model: just flood-f9-predict eval 5 eval 0).
# Flood lab F9: predict every year (the ensemble: just flood-f9-predict eval-ens5 0)
flood-f9-predict OUT="eval" DROPOUT="5" TAG="eval" MEMBERS="":
    caffeinate -s -i uv run --extra flood --extra emulator python -m flood_lab.emulator.predict --tag {{TAG}} --out-tag {{OUT}} --dropout-samples {{DROPOUT}} --members {{MEMBERS}}
    caffeinate -s -i uv run --extra flood --extra emulator python -m flood_lab.emulator.predict --tag {{TAG}} --out-tag {{OUT}} --dropout-samples {{DROPOUT}} --members {{MEMBERS}} --extra

# From predictions PRED; the record's main set is f9_extend.MAIN_TAG, any other PRED is a comparison
# (its table in the cache, f9/extend/<PRED>/). TAG is kept for old calls: model.json names the members.
# Flood lab F9: extended event-loss table, figures, record, gallery (ensemble: just flood-f9 eval-ens5 eval)
flood-f9 PRED="eval" TAG="eval":
    uv run --extra flood python -m flood_lab.risk.f9_extend --tag {{PRED}}
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f9_emulator
    uv run python -m flood_lab.gallery

# Checks size and sha256 (docs/flood/models/f9/model.json); then: just flood-f9-predict release 5 release
# Flood lab F9: fetch the emulator's weights from the GitHub release and install them as tag "release"
flood-f9-weights:
    uv run python -m flood_lab.emulator.weights fetch

# Flood lab F8: the label downloads (311 2016-2025, Storm Events 2016-2025) and the NFIP claims; network, cached
flood-f8-fetch:
    uv run --extra flood python -m flood_lab.triggers.fetch
    uv run --extra flood python -m flood_lab.sources.nfip

# CPU, 4 threads (a GPU training run is not disturbed); about 35 min; resumable; writes data/cache/flood/f8/emulated_days/
# Flood lab F8: the F9 v3 emulator on the 129 candidate days (the second column for indices (a) and (b))
flood-f8-emulated-days:
    uv run --extra flood --extra emulator python -m flood_lab.triggers.emulated_days

# CPU; AORC against the replays' MRMS on the forcing pixels; the emulator on MRMS rain (two storms, about 2 min)
# Flood lab F8: rain-source check for 2023-09-29 and Ida (writes data/cache/flood/f8/rain_check/)
flood-f8-rain-check:
    uv run --extra flood --extra emulator python -m flood_lab.triggers.rain_check

# Flood lab F8: indices of every synthetic year, triggers, labels, fusion, scores, figures, record, gallery
flood-f8:
    uv run --extra flood python -m flood_lab.triggers.years
    uv run --extra flood python -m flood_lab.triggers.run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f8_triggers
    uv run python -m flood_lab.gallery
