# crc-lab task runner. `just` lists targets. G5: `just all` rebuilds every data file and the site.

set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Install the pinned environment
setup:
    uv sync --all-extras --group dev

# Offline tests, including the version-pin guard
test:
    uv run pytest -q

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
    uv run python -m data_source_check.build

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
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

# Same, then check shipped values against crc-sdk's for_assets at sampled cells
verify:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

# NOAA Storm Events: snapshot (about 400 MB, cached), Texas event table, explorer layer
storm-events:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

# Same, plus the two-source comparison report (needs the Source Cooperative copy in the cache)
storm-events-compare:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1
# Sources track: IBTrACS tracks, CO-OPS water-level stations, GHCNh station curves (network, ~10 min)
sources:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

# Hail-size and thunderstorm-gust curves from the Storm Events table, into CRC and the explorer
curves:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

# Same, plus the sensitivity note (pooling ring, start year, family) at ten cities
curves-sensitivity:
    @echo 'Awaiting the port to crc-sdk 1.0: site/data holds a frozen build made with 0.11.2 (site/data/README.md)'; exit 1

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

# Phase 5: hail loss per solar plant from the v0 impact curves (after assets, reporting-bias and radar)
impacts:
    uv run python -m crc_lab.impacts.build
    uv run python -m crc_lab.risk_layer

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
flood-nyc-release tag="flood-nyc-v0.1":
    uv run --extra flood python -m flood_lab.citywide.table --tag {{tag}} --require-clean
    @echo ""
    @echo "Built. To publish, Yuri runs (not run here):"
    @echo "gh release create {{tag}} data/release/{{tag}}/flood_nyc_buildings.parquet data/release/{{tag}}/flood_nyc_buildings.csv data/release/{{tag}}/meta.json data/release/{{tag}}/measures.csv data/release/{{tag}}/detailed_unjoined.csv data/release/{{tag}}/DATA_CARD.md --title '{{tag}}: NYC flood cost per building (screening)' --notes-file data/release/{{tag}}/DATA_CARD.md"

# NYC citywide flood: the map page's data (site/citywide/data/) from a built release (just flood-nyc-release)
flood-citywide-page *args:
    uv run --extra flood python -m flood_lab.page_citywide {{args}}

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
