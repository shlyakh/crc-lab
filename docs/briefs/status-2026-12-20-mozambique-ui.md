# Mozambique pages: redesign of 20 Dec 2026 (for the session adding forward projections)

Branch `ui/mozambique-redesign` (from `main` 877e2cc). Two computers work on Mozambique at once: this branch changes
the pages only; the forward projections are built on the other computer. This note says what changed and where the
two can collide.

## What changed

- **Two displays** (owner, 20 Dec 2026): **Story** (`site/mozambique/story/`) and **Explorer** (`site/mozambique/`,
  the former "Flood map"). The illustrated article is removed, with its capture recipe and `?still=1`.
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
