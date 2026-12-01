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

## 3. Header: `site/shared/site-header.js` and `site-header.css`

Every page has the same header. A page writes only this, right after `<body>`:

```html
<header class="top" data-project="flood">
  <div class="top-right">…items of this page only (Tour button, build date, Draft badge)…</div>
</header>
<script src="<root>/shared/site-header.js"></script>
```

- `data-project` is `hail`, `validation` or `flood`; leave it out on the landing page.
- `site-header.js` adds the home link, the project switcher and the project's pages, and marks the current one. It
  computes relative links itself, so the same markup works at any depth and under any site root.
- Projects and their pages are listed once, in `PROJECTS` at the top of `site-header.js`. A new page is added there,
  not in any page's HTML.
- One row of `var(--top)` (44 px) on desktop. Below 760 px the project's pages move to a second row; the script writes the
  header's real height to `--top`, so panes sized from `--top` still fit.
- Generated pages (the flood test gallery, `src/flood_lab/gallery.py`) emit the same markup.
- Do not add a second header, a brand block or a per-page nav. In-page navigation (`.jump`, tab bars) sits below the
  header and is the page's own.

## 4. Writing on the page

- Plain words a client knows; say what a control does ("Show buildings", not "Toggle layer").
- One name per project: "Texas hail risk", "Source validation", "Brooklyn flood".
- Section headings are real headings, not small uppercase labels. Uppercase labels are for field and column labels.
- Explain a tag where it appears (a `title` on [P], [I], [S]), not only in a key on another page.

## 5. Checks before a design change is done

- `just ci` passes (tests, lint, the four `check_site` modules).
- The smoke tests pass against `just serve`: `node tools/smoke.mjs <out> <url>`, and `tools/smoke-validation.mjs`,
  `smoke-flood.mjs`, `smoke-flood2.mjs` with the page URL. A smoke check that encodes the old design is changed in the
  same commit as the design, and the commit message says why.
- Look at every page you changed at 1440 × 900 and at 390 × 844 (phone). The page body must not scroll sideways at
  390 px; wide tables scroll inside their own container.
- Generated pages are regenerated (`just regen`) and committed with the generator change.

## 6. Redesign plan and status

From the design review of 2026-12-01. One step at a time, each its own branch, merged into `main` after review.

| Step | What | Status |
|---|---|---|
| 1 | `tokens.css` and one header for all eight pages | done 2026-12-01, branch `design/tokens-header` |
| 2 | Brooklyn Flood Screen: the Analyse page for the flood project (`site/flood/analyse/`), from the mock-up | next |
| 3 | Lead with the answer: first screens of the flood, triggers and validation pages as question, figure, chart; IDs and sources move down a layer; type scale up for reading pages (body 15 px) | |
| 4 | Phone layouts for the hail and explorer map pages and the gallery (no sideways scroll at 390 px) | |
| 5 | Landing page as the front door: one card per project, its Analyse link first; fix out-of-date card text | |

Step 1 kept today's sizes on purpose: the map pages are dense and their smoke checks measure overlap. The larger
type scale (12 / 13 / 15 / 18 / 24 / 34 px) arrives page by page from step 3, through new tokens, not by editing pages.
