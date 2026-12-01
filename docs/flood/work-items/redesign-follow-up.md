# Site redesign: things to do after the merge of 1 Dec 2026

Date: 2026-12-01

Status: work item, not started

## Summary

The site redesign (one tokens file and one header for all pages, the Analyse page for Brooklyn flood,
the landing page as front door, and the flood pages leading with the answer) was merged into `main` at
`9b82edc` on 1 Dec 2026 before a demo. The automated checks passed, but two code reviews found problems
that were not fixed, and one problem was reported by the owner on the live site and not reproduced.
This file lists what is left, most urgent first.

## 1. Reported on the live site, not reproduced

**The pictures on the triggers page are empty** (`site/flood/triggers/`, reported by the owner at about
12:15 and again after a reload without the cache). In a headless Chrome against the live site at 12:10
every chart was drawn and both image figures were served. Not yet known: the browser, and whether all
figures or only some are empty. To check, in this order:

1. Which browser and which figures. Safari was not tested at all; every smoke test runs in Chrome.
2. A mismatched pair of files from the cache. Scripts and styles have fixed names and are served with a
   10-minute lifetime, so after a deployment a browser can hold the new HTML with the old `triggers.js`
   (item 2 below).
3. The two image figures (`fig-emulator`, `fig-labels`) load lazily, and their `src` is set by the
   script. Check that they load when scrolled to, in Safari and Firefox.
4. The figure "Solver, emulator and difference on held-out storms" itself. At page width its panels for
   the small storms hold a few hundred pale cells in a white square and read as empty boxes. If this is
   what was meant, the fix is in the figure (darker lowest class, or a crop to the wet area), not the page.

## 2. Files change under visitors after a deployment

Every script and stylesheet keeps its name across deployments and is cached for 10 minutes. A page
whose HTML and script changed together can run the old script on the new HTML and draw nothing. Add a
version to the addresses of scripts, styles and data files at build time (for example the commit id as
a query string, written by the generator and checked by `check_site`).

## 3. Review findings not fixed before the merge

From the reviews of `design/flood-analyse` and `design/landing-and-answer` (read from the code; none was
confirmed by running the page).

| Where | Problem | What a user sees |
|---|---|---|
| `site/shared/site-header.js`, `fit()` | The header's measured height is written into the variable the header is sized from. | After a phone-width view is widened the header stays two rows tall until reload. |
| `site/shared/site-header.css` | Between about 761 and 1,000 px the header does not wrap and its scrollbar is hidden. | On a tablet in portrait the Draft badge and the last links fall off the right edge. Estimated from text widths, not measured. |
| `site/flood/analyse/analyse.js`, `num` | Typed values are parsed by removing everything except digits and dots. | "80m" or "8e7" as a replacement value becomes 80 or 87 and every figure shows "$0". |
| `site/flood/analyse/analyse.js`, `detail()` | Every change handler rebuilds the whole panel. | A click on another control straight after typing is lost; tabbing drops focus. |
| `site/flood/analyse/analyse.js`, `draw()` and `nearest()` | Substations are drawn but left out of hit-testing when a building filter is on. | Under "Homes" the substation squares cannot be clicked. |
| `site/flood/analyse/analyse.css`, `#map` | `touch-action: none` and one tracked pointer. | On a phone the map blocks page scrolling and cannot be pinched. |
| `site/shared/tokens.css` | Inter is loaded from Google Fonts by `@import` on every page. | A render-blocking outside request; offline, the smoke tests' "no console errors" check fails. |
| `site/flood/flood.css`, `site/shared/tokens.css` | The flood heading size and the muted text colour changed with the move to shared tokens. | Headings are 20 px where they were 22 px; muted text is darker on four pages. Decide and record it in the design guide. |
| `site/flood/analyse/analyse.js`, `index.html` | Counts are typed ("1,000 synthetic years", "5 m", "150 flood-model runs"). | Breaks the design guide's rule that no number is typed. Read them from `area.json`. |
| `site/flood/analyse/analyse.css` | Accent colour on a figure, literal colours and sizes, no "How computed" link on the top figures, uppercase labels as headings. | Four rules of `docs/design-guide.md`. |
| `site/flood/analyse/analyse.js`, `money()` | The unit is chosen before rounding. | $999,600 prints as "$1000k". |
| `src/flood_lab/check_site.py`, `analyse_faults` | Three error types from the generator are not caught. | A missing site or column gives a traceback, not the fault message. |
| `src/lab_common/site.py`, `SHARED` | `tokens.css`, `site-header.js` and `site-header.css` are not in the site checks' file lists. | A missing shared file passes `just ci`. |
| `site/flood/analyse/analyse.js` | A missing depth, loss or value would be drawn as 0. | None today (no such rows); guard in the generator. |
| `src/flood_lab/page_analyse.py`, from `exposures.csv` | Three buildings have 1,900, 318 and 212 storeys; 13 have a negative first-floor height. | Older than the redesign; the new page shows them. Fix in the exposure step (see also the pier-lot check of coastal stage C10). |

Fixed before the merge: the typed verdict "Only if it is cheap" in the loss page's one-line answer (it
now states the condition from the data), and the 34 px question heading on phones.

## 4. The answer line should be generated

The loss page's one-line answer is assembled in `flood.js`. Move it into `flood_lab.page` beside
`captions.answer`, with a test, and decide whether it should give the per-site answers of
`docs/briefs/study-answers.md` (no at three sites; at Farragut it depends on the wall).

## 5. Tests that pin wording

Before any page's first screen is rewritten, read `redesign-wording-tests.md` in this folder. Note that
`just ci` does not run the browser smoke scripts: run each page's smoke script by hand before merging.

## 6. Order of the next merges

1. The fixes of items 1 to 3, on the design branch or a branch from `main`.
2. The remaining design steps (first screens of the triggers and source-validation pages), one branch
   per page. The design branches in the main checkout must take in `main` first: it holds the merge and
   the two fixes.
3. Coastal stages C9 and C10 into the gallery, after the pier-lot check; they regenerate the gallery page.
4. The coastal buildings block (C13) into the redesigned loss page.

## 7. Documents

Two briefs read as system description and could move to `docs/system-description/` or get a fuller
version there: `docs/briefs/how-crc-is-used.md` and `docs/briefs/crc-event-loss.md`.
