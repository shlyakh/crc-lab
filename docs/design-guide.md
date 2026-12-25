# Design guide for the crc-lab site

The rules every page under `site/` follows. An agent changing or adding a page reads this first. It grows with the
redesign started on 2026-12-01; the redesign's plan and status are at the end.

## 1. What the site is for

Three kinds of reader, three layers. Every page belongs to one layer of one project.

| Layer | Reader | Holds |
|---|---|---|
| **Analyse** | a client or consultant | pick an area or asset, see the loss, change the inputs, read the decision figure |
| **Evidence** | a sceptical reviewer | checks with verdicts, comparisons with observations and other engines, source validation |
| **Method** | a technical peer | how each step was built, parameters and limits, links to code |

- An Analyse page leads with the question, one figure and one chart. Ranges and limits sit directly under the figure.
  Requirement IDs (FD4, FS6, C-2), repository paths and source citations belong in Evidence or Method.
- Every figure on an Analyse page carries a small "How computed ↗" link into Evidence or Method. The explanation stays
  one click away and never stands between the reader and the answer.
- Exception (owner, 15 Dec 2026): the Mozambique page (`site/mozambique/`, and its story) may show the crc-sdk call in a
  collapsed "How this map was made" card, because demonstrating Climate Risk Commons is one of its purposes.
- What already holds everywhere, and does not change: every number is generated from records, never typed; limits are
  stated beside the numbers they qualify; placeholders carry [P]; drafts say Draft.

## 2. Tokens: `site/shared/tokens.css`

The one place colours, type, spacing and radii are defined.

- Every page links `tokens.css` first, then its own stylesheet, then `site-header.css`.
- A page stylesheet uses tokens and never defines a colour, font or size that a token already covers. A token only one
  page needs (the flood curve families `--fam-*`, the gallery's outcome fills `--o-*`) stays in that page's `:root`,
  with a comment saying so.
- A new colour or size needed on more than one page is added to `tokens.css`, not copied.
- Colour roles: `--accent` is for links, selection and the current page only. `--warn`, `--ok`, `--bad` mean their state
  and nothing else. Data colours: `--c0`…`--c4` (one sequential blue, five ordinal classes), `--report`, `--nodata`.
  Charts follow the `dataviz` skill.
- Type: Inter, loaded by `tokens.css`, fallback Helvetica Neue and Arial. Numbers in tables and tiles use
  `font-variant-numeric: tabular-nums`.
- Two type scales. The reading scale `--t-xs`…`--t-xxl` (12 / 13 / 15 / 18 / 24 / 34 px, body 15 px) is for redesigned
  pages; the dense scale `--f-*` (body 13 px) stays on the map pages and on pages not yet redesigned. A page uses one
  scale, never both.

## 3. Header: `site/shared/site-header.js` and `site-header.css`

Every page has the same header. A page writes only this, right after `<body>`:

```html
<header class="top" data-project="flood">
  <div class="top-right">…items of this page only (Tour button, build date, Draft badge)…</div>
</header>
<script src="<root>/shared/site-header.js"></script>
```

- `data-project` is `solar`, `hail`, `validation`, `flood`, `citywide` or `mozambique`; leave it out on the landing page.
- `site-header.js` adds the home link, the project switcher and the project's pages, and marks the current one. It
  computes relative links itself, so the same markup works at any depth and under any site root.
- Projects and their pages are listed once, in `PROJECTS` at the top of `site-header.js`. A new page is added there,
  not in any page's HTML.
- One row of `var(--top)` (44 px) on desktop. Below 760 px the project's pages move to a second row; the script writes the
  header's real height to `--top`, so panes sized from `--top` still fit.
- Generated pages (the flood test gallery, `src/flood_lab/gallery.py`) emit the same markup.
- Do not add a second header, a brand block or a per-page nav. In-page navigation (`.jump`, tab bars) sits below the
  header and is the page's own.

## 4. Analyse pages

The pattern, first built for Brooklyn flood (`site/flood/analyse/`) and the one to copy for other projects:

- Layout: the area and a ranked list on the left, the map in the middle, the chosen asset and its inputs on the right.
  Below 1100 px the asset panel goes under the map; below 760 px one column: map, asset, list.
- Above the panes, one band: the question as the heading, one sentence on the area and how to use the page, three area
  figures at most.
- It opens in a working state, on the asset the project's main page asks about, never empty.
- Data: a generator in the project's package (`flood_lab.page_analyse`) writes JSON under `site/<project>/data/`
  from the project's committed outputs. The page types no number. The calculations the page does itself (here: loss
  scaled by the value entered; break-even = avoided loss x annuity factor) are named in the page's comment, in the
  generator's docstring and on screen.
- The generator writes a `reference` value that the tests and the smoke test reproduce through the page (here: the
  loss page's break-even for Hudson Avenue).
- Each figure has a "How … ↗" link into the Evidence or Method page that explains it. Placeholder and inferred inputs
  carry [P] or [I] with a `title` that says what it means.
- The page sets `document.body.dataset.ready = "1"` and exposes a small `window.__<page>` object for its smoke test.
- Registered in `check_site` (files exist, data current), in `just regen`, with offline tests and a smoke test.

## 5. Writing on the page

- Plain words a client knows; say what a control does ("Show buildings", not "Toggle layer").
- One name per project: "Texas hail and wind risk" (results, map and evidence, methods), "Source validation", "Brooklyn flood",
  "NYC citywide flood", "Mozambique Floods" (river and coastal; until 21 Dec 2026 "Mozambique river flood").
- Section headings are real headings, not small uppercase labels. Uppercase labels are for field and column labels.
- Explain a tag where it appears (a `title` on [P], [I], [S]), not only in a key on another page.

## 5a. Dates on map sources

- Each map source in `site/layers.json` carries `added` (its data first committed) and `updated` (its data last
  changed), as `YYYY-MM-DD`. `just stamp-updated` (`tools/stamp_updated.py`) writes both from git; run it before
  committing new map data. A page manifest of its own (`site/citywide/`, a new page) uses the same two keys.
- The map viewer shows them in plain words: "updated 15 Dec" in the source list's grey line, and "Data added
  13 Dec 2026, updated 15 Dec 2026." at the end of the source's blurb (en-GB day, short month, year, UTC).

## 5b. Maps of future projections (owner, 21 Dec 2026)

When a page shows the impact of future projections, it shows it on the map.

- **At country or regional scale: a coloured map.** One continuous shaded surface clipped to the country, as in a
  published climate map. Not hexagons, squares with gaps or dots, and not a table or bars in place of the map.
- **Exception: river flood stays on the source's cells (owner, 22 Dec 2026).** River flood has values only along
  rivers, so a surface would paint land between them that the source says nothing about. It is drawn on the source's
  H3 cells at country scale too, with cells that have no value left empty. Rain and loss, which have a value
  everywhere, are surfaces at country scale.
- **In a story, flood cells are drawn with their edges rounded (owner, 24 Dec 2026).** The Outlook and the Full Story
  of Mozambique Floods show river and coastal flood as a smooth drawing of the cells that have a value, not as
  hexagons: each cell's depth class, its edges rounded, cut to the country
  (`flood_lab.mozambique.story_surfaces`). The reason for the exception above still holds, so the drawing follows the
  cells and paints no land between rivers; it is a little wider than the cells; the page says so, and the data
  file records by how much. Every figure still comes from the cell values. The Risk Explorer, the engineering display,
  keeps the cells.
- **Hexagonal (H3) cells are for detail.** They show the values a source is stored on when the reader has zoomed to a
  place, especially for flood. They are not the country view. A page may change from the surface to the cells as the
  reader zooms in. Every figure still comes from the cell values; the surface is a drawing of them, and the page says
  how it was made.
- **The scale has a stated reference.** A change is drawn on a two-sided ramp centred on the reference (today's value,
  or the national average), and the reference is marked on the legend. A level is drawn on a one-sided ramp where more
  is darker.
- **The period is named on the map** ("2070 to 2099"), with the scenario.
- **Outlines and few names on top:** province or district outlines over the surface, and a handful of place names.
- **Exposure at the same extent.** Assets, people or cropland are shown beside the projected hazard as a second map
  of the same area, or over it, so the reader sees where the two meet.
- **Each map carries** a title that says the finding, one line with the quantity, unit and period, and its source.

The two pictures the owner gave as the model: a slide of California with the assets on one map and a projected hazard
for 2070 to 2099 beside it as a smooth yellow to dark red field under county outlines; and a Financial Times map of
China's average monthly rainfall, a smooth field on a brown to blue ramp centred on the national average, which is
marked on the legend. The pictures are not in the repository.

Applies to new and updated pages of every project. State on 22 Dec 2026 for Mozambique Floods: the forward trial's
page now only forwards to the Risk Explorer. The Risk Explorer's group "Future climate (trial)" still draws H3 cells
for the whole country for rain and loss; those change to surfaces at its next update. Its river flood stays on cells
under the exception above. Since 24 Dec 2026 the stories' river and coastal flood maps (the south, Beira, and the
chapter "By decade") are rounded drawings of the cells.

## 6. Checks before a design change is done

- `just ci` passes (tests, lint, the four `check_site` modules).
- The smoke tests pass against `just serve`: `node tools/smoke.mjs <out> <url>`, and `tools/smoke-validation.mjs`,
  `smoke-flood.mjs`, `smoke-flood2.mjs`, `smoke-analyse.mjs`, `smoke-solar.mjs`, `smoke-solar-story.mjs` with the page URL. A smoke check that encodes the old design is changed in the
  same commit as the design, and the commit message says why.
- Look at every page you changed at 1440 × 900 and at 390 × 844 (phone). The page body must not scroll sideways at
  390 px; wide tables scroll inside their own container.
- Generated pages are regenerated (`just regen`) and committed with the generator change.

## 7. Redesign plan and status

From the design review of 2026-12-01. One step at a time, each its own branch, merged into `main` after review.

| Step | What | Status |
|---|---|---|
| 1 | `tokens.css` and one header for all eight pages | done 2026-12-01, branch `design/tokens-header` |
| 2 | Analyse page for Brooklyn flood (`site/flood/analyse/`, `flood_lab.page_analyse`, `tools/smoke-analyse.mjs`) | done 2026-12-01, branch `design/flood-analyse` |
| 3 | Lead with the answer: the question, a one-line answer and three figures open the page; the generated full answer follows; reading type scale for the flood pages. Done 2026-12-01 for the flood loss and triggers pages (branch `design/landing-and-answer`); the source validation page is still to do | partly done |
| 4 (next) | Phone layouts for the hail and explorer map pages and the gallery (no sideways scroll at 390 px) | |
| 5 | Landing page as the front door: one card per project, its Analyse link first; fix out-of-date card text | done 2026-12-01, branch `design/landing-and-answer` |

Step 1 kept today's sizes on purpose: the map pages are dense and their smoke checks measure overlap. The larger
type scale (12 / 13 / 15 / 18 / 24 / 34 px) arrives page by page from step 3, through new tokens, not by editing pages.
