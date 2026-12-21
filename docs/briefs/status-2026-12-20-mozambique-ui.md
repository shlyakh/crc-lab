# Mozambique pages: redesign of 20 Dec 2026 (for the session adding forward projections)

Branch `ui/mozambique-redesign` (from `main` 877e2cc). Two computers work on Mozambique at once: this branch changes
the pages only; the forward projections are built on the other computer. This note says what changed and where the
two can collide.

## What changed

- **Two pages** (owner, 20 Dec 2026): **Story** (`site/mozambique/story/`) and **Explorer** (`site/mozambique/`, the
  former "Flood map"). The earlier illustrated article of stills is removed, with its capture recipe and `?still=1`.
  (A second kind of illustrated article, an outside text shown paragraph by paragraph beside the map, was built and
  removed the same day at the owner's word: commits 659675a and its revert.)
- **Explorer:** a map workbench with its own stylesheet: a toolbar (return period, go to a place, basemap), a
  catalogue of 21 datasets on the left with legends, opacity and sources, the map, and an Analysis panel on the
  right (Summary, Here, Provinces, Places, Check, Tables with CSV, Method). A click on the map reads the depth
  class, the 20 km square's people and cropland and the province. The address holds the whole view.
- **Story:** one screen. Headline cards in a column on the left, the map in the centre and right (the cards do not
  float over the map); the map can be zoomed and dragged in every chapter. A chapter shows a few headline cards; a
  headline sets the map, and "…" opens its text. The chapter on the observed floods at Chókwè is removed (owner: the
  check chapter shows that flood better); the cover and nine chapters remain. Chapters step sideways: arrows, the
  left and right keys, a swipe, the chapter strip; each has an address (`#flood`, `#places`, ...). The wheel zooms
  the map and never steps a chapter.
- **Text file:** `story-text.html` is now `<section class="chapter" data-chapter data-title>` holding
  `<article class="item" data-place data-layer data-rp>`; what is inside `<div class="more">` is folded.
  `story-text.js` gives `T.chapters()` (no `steps()`, no `part()`, no `?places=long`).
- **No circles of people.** The `people-cells` layer is not drawn; "People at risk" shows the flood extent over the
  1 km population map. The generator still writes `people_in_flood_cells_rp*.geojson`; the pages no longer read them.
- **Areas by comparison:** `<span data-area="which:unit">` is filled from `site/mozambique/story/areas.json`
  (UK and US reference areas, each read at its source: `docs/research/mozambique-area-comparisons-checked.md`).
- **Last chapter:** "Built with one call to Climate Risk Commons", the call from `meta.crc.call` shown at once.

## For the projections work

- This branch does **not** touch `src/flood_lab/`, `site/mozambique/data/meta.json` or `layers.json`. Add fields
  there freely; the pages read only the fields they read today.
- To put projections in the story, add a chapter to `story-text.html` (a `<section class="chapter">` with one item
  per headline) and, for a new map layer, an entry in `SHOW` and `CHIP` in `story.js`. A figure is a `data-n` or
  `data-v` span filled in `story-text.js`; no number is typed.
- Files both sides may edit: `story-text.html`, `story-text.js`, `story.js`, `mozambique.js`,
  `docs/flood/mozambique_implementation_plan.md`, `docs/flood/mozambique_requirements.md`. Whoever merges second
  rebases; push often.
- Checks: `just mozambique-checks` (copy linter and both smoke tests against `just serve`).

## Datasets the Explorer could use next (they need the generator, so they are for the projections side or later)

1. People and cropland per province for every return period (only 100 years exists, so the Provinces tab cannot
   follow the period).
2. The 20 km grid in full: squares under 200 people or 40 ha are not in the files; cropland exists for 100 years only.
3. Buildings on the 20 km grid and per province (national only now).
4. District boundaries (COD-AB ADM2) with figures per district.
5. Depth in metres per 1 km cell (a value-encoded image) instead of four colour classes.
6. People at 90 m for the whole country (now only in the place close-ups).
7. A river-basin layer.
8. The 2000 and 2013 satellite outlines and their scores (stage M6); the satellite check at more return periods.
9. Roads and health sites on flooded land ("not computed" in M2).
10. A data card per layer (resolution, CRS, no-data value) that the page can read.
11. **Forward projections**, as a chapter of the story and a dataset in the Explorer.

## Later on 20 Dec: coastal screening and a generated report (two open pull requests)

- **Split of the coastal work.** Present-day coastal flooding is done on this computer from published maps (stage
  M15a, branch `flood/coastal-screening`). Forward projections of the sea follow on the other computer with CRC Open.
  The detailed Beira model (M15) is unchanged and still waits for M7 to M10 and the research brief
  `docs/research/mozambique-coastal2-research-prompts.md` (branch `docs/mozambique-coastal2-research`).
- **M15a.** `just flood-m15a`; code `src/flood_lab/mozambique/coastal.py` and `coastal_sources.py`, record
  `site/flood/tests/records/m15a.json`, report `docs/flood/reports/MZ15a-coastal-screening.md`. Page data is in
  `site/mozambique/coastal/`, a folder of its own, because `page_mozambique` removes every file in
  `site/mozambique/data/` that it did not write. The Story has a chapter "The coast" and the Explorer a group
  "Sea flood (screening)" and a tab "Coast"; both pages work without `coastal.json`.
- **Open points of M15a.** Land in the river map's permanent water is not counted (the report gives the areas); the
  two published maps disagree widely at Beira; no water level could be derived, so the Idai high-water marks are
  quoted and not compared.
- **Report.** Branch `ui/mozambique-report`: `just mozambique-report` writes `site/mozambique/report/` (HTML and PDF)
  from the story and the data files. It was generated before the coast chapter; run it again after both merge.
- **Header checks.** Each branch's story smoke test expects its own list of header pages. Whichever merges second
  needs the list in `tools/smoke-mozambique-story.mjs` (and the report's test) brought up to date.
