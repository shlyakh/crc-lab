# Mozambique page redesign: generator work for Claude Code

Date: 2026-12-15
Branch: `design/mozambique-map` (worktree `wt-mozmap`)
Status: Released 16 Dec 2026, PR #6 (merge `b4807c2`); design follow-ups released the same day, PR #7 (merge
`09db209`). Live checks pass (`just mozambique-checks https://shlyakh.github.io/crc-lab/`): 75 of 75.
**Next pass (owner, 16 Dec 2026): build the v2 story from `mozambique-story-maps-design.md` (linked under "Next pass: a story told with maps").**

## Decisions taken (owner, 15 Dec 2026)

1. Reader: the general public, at publication quality. The page must also show how easy the work is with
   Climate Risk Commons (CRC), then grow into the analytical solution (exposure: people, buildings, cropland,
   infrastructure).
2. Headline number: **flooded land excluding permanent water**, at the chosen return period. Permanent water
   (25,177 km², the same at every return period: Lake Cahora Bassa, Lake Niassa, river channels) stays on the
   map and in the legend but leaves the headline. Today's 63,043 km² at 100 years overstates land flooded by
   about two thirds.
3. A familiar-area comparison next to the headline ("about the size of ..."), from a cited source.
4. "How this map was made" card under the map, collapsed by default: the CRC call used, plus proof numbers
   (one call, pixels matched against the independent reader, check date). May later shrink to a footer link.
   This is a deliberate exception to design-guide section 1 (no code on Analyse pages); record it there (D1).
5. Chókwè and Guijá: the view toggle goes; the box is drawn on the country map, clicking flies in, and the
   90 m image replaces the 1 km one by zoom level (G6, G7).
6. Exposure slots are laid out now and show [P] placeholders until stage M2 writes the numbers.
7. A scrollytelling story variant follows (`site/mozambique/story/`), as a placeholder for the later publication:
   seven chapters, light map stage with a dark title card only (G8); outside context comes later, stand-ins for now.
   Its scroll engine is written in `site/shared/scrolly/` with no crc-lab dependencies, to split out later.

Rule kept: the page types and computes no number; everything below lands in `data/meta.json` with a test.

## Generator tasks (`src/flood_lab/page_mozambique.py`, `tests/flood/test_mozambique_page.py`)

G1. **Land area per period.** Add `computed.periods.<rp>.land_km2 = area_km2 - area_in_permanent_water_km2`
    for every period. Expected from the current record: 10 → 30,547; 20 → 33,331; 50 → 36,136; 75 → 37,182;
    100 → 37,866; 200 → 39,358; 500 → 41,121 km². Test: equals the subtraction for every period and does not
    decrease with return period.

G2. **Reference area for the comparison.** Add a `reference_area` block to `meta.json`:
    `{name, km2, source_title, source_url, read_on}`, from a primary source (a national statistics office or
    the CIA World Factbook), recorded in `src/flood_lab/facts/` like the other facts. Pick a place a general
    reader knows whose area is near the 100-year land figure. Also write `ratio_100 = land_km2(100) / km2`,
    rounded to one decimal. Test: the ratio matches the two stored numbers.

G3. **CRC call for the "How this map was made" card.** Add a `crc` block:
    `{call, sdk_version, matched_pixels, compared_with, checked_on}`. `call` is the exact crc-sdk expression
    used in check 0, taken from the code that ran it (not retyped); `matched_pixels` (110,392 in check 0) comes
    from the record. Test: `matched_pixels` equals the record's value; `call` appears verbatim in the source
    that ran it.

G4. **Exposure placeholders.** Add
    `exposure: {status: "placeholder", stage: "M2", items: [{id: "people", label: "People"},
    {id: "buildings", label: "Buildings"}, {id: "cropland", label: "Cropland (ha)"},
    {id: "infrastructure", label: "Infrastructure"}]}` with no values. When M2 lands it fills `value` per
    period and flips `status`. Test: status is "placeholder" and no item carries a value while M2 is not done.

G5. Run `python -m flood_lab.page_mozambique`, the page tests and `node tools/smoke-mozambique.mjs`; commit
    the regenerated `site/mozambique/data/` in this branch.

G6. **Chókwè land per period.** Add `computed.periods.<rp>.chokwe_land_km2`: area of wet 90 m pixels inside the
    Chókwè and Guijá box, excluding permanent water, from the same pixel areas used for the country figure.
    Test: does not decrease with return period; a hand-computed pixel area matches.

G7. **Flood years for the Chókwè note.** Add `chokwe_events: [2000, 2013, 2026]` taken from the event list the
    requirements and plan already use (one place, not retyped in the generator). Test: matches that list.

G8. **Dark hero image for the story.** One extra PNG, `story_hero_country_rp100.png` (country view, 100-year),
    drawn with a palette tinted for a dark basemap; its colours defined as tokens beside the others, not in the
    page. Only the story's title card uses it; every live chapter uses the shared light palette.
    Test: palette entries match the dark tokens; size and bounds match the country image.

## Doc task

D1. Add one line to `docs/design-guide.md` section 1: the Mozambique page may show the CRC call in a collapsed
    "How this map was made" card, because demonstrating CRC is one of its purposes.

## Note for the page side

The page reads `land_km2`, `reference_area`, `crc` and `exposure` if present and falls back to today's
fields if not, so the page work and the generator work can land in either order.


## Release to production (16 Dec 2026)

Owner's request: roll the redesign into production. Do the steps in order; stop and ask the owner only if a test
fails for a reason this file does not explain. Nothing here is committed yet.

### R1. What the design session changed (review, then commit as the first commit)

| File | Change |
|---|---|
| `site/mozambique/index.html`, `mozambique.css`, `mozambique.js` | Map page rebuilt map-first: floating panel (question, headline, clickable return-period bar chart, Chókwè, exposure [P]), legend and layers bottom right, "How this map was made", limits and sources below the map; phone: map first, panel as a sheet. The "Where to look" toggle is gone: the Chókwè box is clickable and the 90 m layers take over by zoom. Reads the G1-G7 fields when present, falls back otherwise. Links to the story. |
| `site/mozambique/story/index.html`, `story.css`, `story.js` | New scrolling story, seven chapters over a pinned live map, same data files as the map page, no typed numbers (every figure is a `<span data-n>`). Text in [square brackets] is a stand-in for outside context (owner: add researched, sourced context later). |
| `site/shared/scrolly/` (`scrolly.js`, `scrolly.css`, `maplibre-stage.js`, `README.md`) | Framework-free scroll engine, no crc-lab imports, to be split out into its own repo after this ships. Method credited to StanAlt/interactivedatastory (MIT). |
| `site/shared/site-header.js` | Mozambique project gains a second page, "Story" (`mozambique/story/`). |
| `tools/smoke-mozambique.mjs` | Two checks changed for the new layout: layer dates are checked in `#sources`, and the Chókwè view is reached with `#to-chokwe` (plus a check that the panel says so). |

Suggested commit: `mozambique: map-first page, scroll story, shared scrolly engine`.

### R2. Generator work: G1-G8 and D1 above

One commit per task or one for all, as you prefer. After G5 the page shows land-only figures, the comparison, the
CRC call and the Chókwè area without any page change; check that with the smoke tests in R4.
G2 detail added: also write `periods.<rp>.reference_ratio` for every period (the page shows the comparison at
every return period when it exists, and only at 100 years from `ratio_100` otherwise).
G8: the story reads `meta.story_hero` (file name under `data/`); without it the story brightens the normal
100-year image with a CSS filter.

### R3. A smoke test for the story: `tools/smoke-mozambique-story.mjs`

Copy the shape of `tools/smoke-mozambique.mjs` (same Chrome/CDP harness, default URL
`http://127.0.0.1:8000/mozambique/story/`) and check:
1. `document.body.dataset.ready === "1"`; the header marks "Mozambique river flood" and "Story".
2. Every `[data-n]` span is filled (no empty one), and the hero figure equals `land_km2` (or `area_km2` before G1) of
   the default period, formatted en-GB.
3. Seven chapters: `.scrolly-step` count is 8 (chapter 2 has three steps); `#bars button` count is 7.
4. Scroll each step to the middle of the screen: `document.body.dataset.step` follows 0..7 in order, and
   `window.__mozambiqueStory.state` matches the step's `data-rp`/`data-view`.
5. With the map up: at chapter 4 `depth-chokwe` is visible and `depth-country` hidden; at chapter 2's last step the
   depth image is the 500-year file.
6. `#limits li` count equals `meta.limitations.length`; `#sources li` count equals the number of distinct sources.
7. No sideways scroll at 390 px; at 390 px the active card's top is below half the viewport height.
8. No console messages or script errors; no lab person named (same regex as the map page's test).
Screenshots: hero, chapter 3 and chapter 6 at 1440 px; chapter 3 at 390 px.

### R4. Run everything, from the worktree

```
python -m flood_lab.page_mozambique
pytest tests/flood/test_mozambique_page.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory site &
node tools/smoke-mozambique.mjs /tmp/smoke-moz
node tools/smoke-mozambique-story.mjs /tmp/smoke-moz-story
# the shared header changed for every page: also run the other page smokes, each with the server URL as needed
for t in smoke smoke-validation smoke-flood smoke-citywide; do node tools/$t.mjs /tmp/smoke-$t http://127.0.0.1:8000/; done
```

Look at the screenshots, not only the exit codes. Known and expected until G1-G8 land: [P] markers.

Since the design follow-ups (16 Dec 2026), one recipe runs the Mozambique release checks against a served site root:
`just mozambique-checks http://127.0.0.1:8000/ /tmp/mozambique-checks` (or the live root
`https://shlyakh.github.io/crc-lab/`). It runs the copy linter of the scrolly-data-story skill on both pages' HTML and
scripts, the scroll QA `tools/qa-scrolly-mozambique.mjs` on the story at 1440 x 1000, 390 x 844 and 320 x 780 (fails on
sideways scroll, console errors, or a card taller than 75% of the screen or cut off at the top), and both smoke tests.

### R5. Ship

1. Commit R2-R4 on `design/mozambique-map`; open a PR to `main` titled "Mozambique: map-first page and scroll story";
   in the body, list R1's table, the G tasks done, and the smoke results.
2. Merge (owner approves the PR); Pages republishes `site/`.
3. Check the live pages load and pass: run both smoke tests against
   `https://shlyakh.github.io/crc-lab/mozambique/` and `https://shlyakh.github.io/crc-lab/mozambique/story/`.
4. Update this file's status line to "Released <date>, PR #<n>".

### Open after release (not blocking)

- ~~Outside context for the story (chapters 1 and 4) with a source ledger, replacing the [bracketed] stand-ins.~~
  Dropped 16 Dec 2026 (owner): the story tells only what the lab built, with no fresh research. The two stand-ins and
  the `?draft=1` flag are removed, and the skill's research ledger is deleted.
- The story's satellite comparison (chapter 4) waits for stage M3; exposure tiles wait for M2.
- Split `site/shared/scrolly/` into its own repo once the story has shipped.
- The map setup code is duplicated in `mozambique.js` and `story/story.js`; factor it into one shared file when next touched.

## Found at the release review (16 Dec 2026), for the next design pass

From the live screenshots at 1440 and 390 px. Not fixed; the owner continues the UI work.

1. Story, scrolled views: an empty band about 44 px high at the top of the screen. The stage is offset by the
   header height, but the header scrolls away (seen at 1440 and 390 px).
   Two causes found 16 Dec 2026: (a) `--scrolly-top` is set to the header height in `story/story.css`, but the
   header scrolls away, so it should be 0; (b) `site/shared/scrolly/scrolly.css` gives the first step `min-height:
   90svh` (100svh on phones), so with the first step at mid-screen the stage has not reached its sticky position
   yet: delete both `.scrolly-step:first-child` rules (fixed the same way in the scrolly-data-story skill).
2. Chókwè and Guijá at 90 m (map page and story chapter 6): the depth image ends in a hard straight edge at the
   box's east side (33.5° E) while the flood plainly continues, which reads as a data edge. Options: draw the box
   outline at that zoom, keep the 1 km country layer visible outside the box, or soften the edge.
   **Done 16 Dec 2026 (owner chose the second option):** the generator writes `country_frame_*` images (the country
   images with the box's cells cleared); both pages show them beneath the 90 m images, the dashed box stays, and the
   legend and chip say "90 m inside, about 1 km outside".
3. Map page at 390 px: the headline figure is below the fold; the first screen shows only the map, the disclaimer
   (three lines) and the "Overview" pill (three lines over the map). Consider a sheet peek that shows the
   headline, and a shorter pill on phones.
4. Bracketed stand-ins (hero, chapters 1 and 4: "[Context, sourced later: ...]") are visible on the public story.
   Either source them or hide stand-ins outside a draft flag.
5. Exposure note: about 90 words in one paragraph under the tiles (map page and story chapter 7). Split into a
   one-line caption plus a "Limits of these counts" disclosure, or move the caveats beside each tile.
6. "Look closer" (map page) still says later stages model Chókwè; stage M3 has now scored the JRC maps against
   the 18 Jan 2026 satellite outline (MZ3). Data for a satellite comparison (story chapter 4) exists: score table
   `site/flood/data/mozambique/chokwe_scores.json` and the hits, misses and false alarms map
   `docs/flood/figures/m3/m3_outcomes_2216.png`; the generator would need to carry them into `meta.json`.
   **Done 16 Dec 2026:** `meta.satellite` (scores with intervals, terrain-fill baseline, paired difference, from the M3
   record) and `satellite_outcomes_2216.png` (M3's outcome map re-spaced to Mercator rows); the story's chapter 4 has a
   second step that shows it in place of the depth layers, and "Look closer" states it in one sentence.

7. Story at 320 x 780 (live site, checked 16 Dec 2026 in the browser): the chapter 6 card is 836 px tall, so its top
   is cut off under the header (card top at -36 px); chapter 7 is 710 px and chapter 5 is 601 px, covering nearly all
   of the map. Not seen at 390 px. Fix: split chapter 5's limits over two steps, shorten chapter 6 on phones (move the
   paragraph after the tiles into "Show the code"), and let a card taller than about 60% of the viewport scroll inside
   itself. Found with StanAlt's `qa-scrolly.cjs` (item 8).

### From a review of StanAlt/interactivedatastory's build phases (16 Dec 2026)

Its copy linter (`scripts/check-copy.mjs`) passes on the story as it was on 15 Dec; its scroll QA
(`scripts/qa-scrolly.cjs`) runs on the story unchanged, given `--stages ".scrolly" --steps ".scrolly-step"`, and
found item 7. Worth adopting (MIT; credit in the file header):

8. **Scroll QA at three widths.** Add `qa-scrolly` (or the same loop in `tools/smoke-mozambique-story.mjs`): scroll
   every step to mid-screen and screenshot at 1440 x 1000, 390 x 844 and 320 x 780; fail on sideways scroll or console
   errors; also fail when an active card is taller than the viewport.
9. **Copy linter in the checks**, on `site/mozambique/story/index.html` and `story.js` (and on any outside-context
   text when item 4 is done): banned words, em dashes, "it's not X, it's Y", runs of three short sentences.
10. **Chapter text structure:** each chapter gets a figure caption (definitions, period, what the figure does not
    show, then "Source:") and a "Try this" line that tells the reader what to do ("Click the 500 bar and watch the
    Zambezi delta").
11. **"Read the chart values"**: a small table under the return-period bars (story chapter 3 and the map page), for
    screen readers and for readers who want the numbers.
12. **Animated title card from real data:** cycle the hero image through the return periods; plays on its own,
    stops for good on the first pointer, key or scroll input, pauses off-screen; under reduced motion, instant steps
    and a visible Pause button.
13. **Social image** (1200 x 630, `og:image`) for the story and the map page, built by the generator from the hero
    image and the headline figure, with its own template (not Acadia's).

## Next pass: design follow-ups (owner, 16 Dec 2026)

The owner handed the follow-ups above to Claude Code. Work on a new branch from `main` (for example
`design/mozambique-followups`), in this order, one commit per numbered group. Stop and ask the owner only where a
step says so.

0. **Install the skill.** `tools/scrolly-data-story/` is a stack-neutral skill for scroll stories. It was written in
   the design session from StanAlt/interactivedatastory (MIT) and the Mozambique story. Move it to
   `.claude/skills/scrolly-data-story/` (empty folders for it may already exist; the design session could not write
   inside `.claude/`), keep `LICENSE-interactivedatastory` with it, and read its `SKILL.md`. Its scripts are used
   below. Delete `tools/scrolly-data-story/` after the move.
1. **The empty band (item 1).** Set `--scrolly-top: 0px` in `site/mozambique/story/story.css`; delete both
   `.scrolly-step:first-child` rules in `site/shared/scrolly/scrolly.css` (the skill's copy of the engine already
   has this fix, version 0.1.1: copy its `scrolly.css` and `scrolly.js` over the site's if nothing else differs).
2. **Cards that do not fit (item 7).** Split chapter 5's limits over two steps; on phones move chapter 6's
   paragraph after the tiles into "Show the code"; shorten chapter 7's exposure note (item 5 does this). Done when
   `qa-scrolly` (step 3) reports no card over 75% of the screen at 320 x 780.
3. **Checks (items 8 and 9).** Run the skill's `scripts/qa-scrolly.cjs` against the story at its three default
   sizes, and `scripts/check-copy.mjs` on `site/mozambique/story/index.html`, `story.js` and
   `site/mozambique/index.html`, `mozambique.js`. Wire both into the same place the smoke tests run (a `just`
   recipe or the R4 commands) so they run before every release. Add a `copy-rules.json` only if a word needs
   allowing; say which and why in the commit.
4. **Map page on phones (items 3 and 5).** A sheet "peek" that shows the headline figure on the first screen at
   390 px; a one-line "Overview" pill on phones; the exposure note as a one-line caption plus a "Limits of these
   counts" disclosure, on both pages.
5. **Story text structure (items 10 and 11).** Each chapter card gets a figure caption (definitions, period, what
   the figure does not show, "Source:") and a "Try this" line; add a "Read the chart values" table under the
   return-period bars on both pages. All numbers from `meta.json`, as now.
6. **Animated title card (item 12).** Cycle the title-card image through the return periods (the generator writes
   one dark-palette image per period, extending G8); plays on its own, stops for good on the first input, pauses
   off-screen; under reduced motion, instant steps and a Pause button.
7. **Social images (item 13).** The generator writes a 1200 x 630 PNG per page (title, headline figure from
   `meta.json`, the hero image); both pages get `og:image`, `og:title`, `og:description` and
   `twitter:card=summary_large_image`.
8. **Stand-ins (item 4): ask the owner** whether to hide `[Context, sourced later: ...]` stand-ins behind a draft
   flag now or keep them visible until the context is researched (the skill's `references/research-ledger.md` is
   the method for that research). Do not research or invent the context in this pass.
9. **Release** as in R4 and R5: regenerate, page tests, both smoke tests, `qa-scrolly` at three widths, copy check,
   read the screenshots; PR to `main`; merge only when the owner approves; then run the checks against the live
   URLs and update the status line at the top of this file.


**Done 16 Dec 2026**, PR #7 (merge `09db209`). Steps 0 to 8 as written, with three deviations:
- The social images carry no text, because no font library is installed.
- The scroll QA (`tools/qa-scrolly-mozambique.mjs`) drives Chrome over CDP instead of Playwright.
- The skill is tracked through a `.gitignore` exception.

Left over:
- At 320 px:
  - Chapter 7's card covers 74% of the screen and the second satellite step 73%, against a 75% limit.
  - The stage pill reaches the + button.
  - Chapter 7's button sits below the fold.
- The dark hero and social images colour lakes (Lake Malawi, Cahora Bassa) in depth colours.
- "Look closer" still says "Later stages… model the floods here in detail".

## Next pass: a story told with maps (owner, 16 Dec 2026)

**Design answers (Claude Design, 16 Dec 2026):** `mozambique-story-maps-design.md`, beside this file, with the
frames on the design canvas "Mozambique flood story frames", page "v2 · a story told with maps". Build from that
document; it refines G9 to G15. Owner's rule, refined 17 Dec 2026: the story skill does no research itself. Outside context, such as beat 6's
rice facts, comes from the Claude Research report `docs/research/deep-research/mozambique-story-context-2026-12-17.md`,
checked at its sources, as entries in `site/mozambique/story/sources.json`.

### Why

The owner's reading of the live story: "it zooms in and out, map does not change that much." Eleven of the
thirteen steps show the same blue depth layer, at one of two zooms, the country or Chókwè. The other two show the
satellite comparison. The story says what is exposed (chapter 7), but
only in numbers. The maps never show where people and crops are, and that is the point of the whole study.

This pass is for **Claude Design first**: shape the chapters, the look of the new layers and the transitions. Then
**Claude Code** builds the generator layers and the checks. The data below already exists; it needs no new source.

### The arc (a proposal to shape, not a spec)

Each step should change what the map shows, not only where it looks.

| # | Beat | Map shows | View | New layer? |
|---|---|---|---|---|
| 1 | **It happened, three times.** February 2000, January 2013, January 2026 at Chókwè | The three observed flood outlines over the town and fields, one per step or overlaid | Chókwè | 2026 exists (M3); 2000 and 2013 come from M6 (see below) |
| 2 | **Where people live** | Population density, the whole country | Country | yes: population |
| 3 | **Where the rivers flood** | JRC depth, one return period (today's chapter 2, brief) | Country | no |
| 4 | **Where the two meet** | Only flooded land, coloured by people living in it; the rest of the country fades out | Country | yes: people in flooded land |
| 4b | The province tally | Province outlines shaded by people in flooded land, with bars | Country | yes: province shading |
| 5 | **Three places, three reasons** | Zoom to each hot spot with people and depth together | Hot spot | yes: per-place views |
| 6 | **The fields** | Cropland, then cropland inside the flood zone; at Chókwè the irrigation scheme with the 2026 outline on top | Country, then Chókwè | yes: cropland |
| 7 | **How good is the map?** | Satellite comparison (hits, misses, false alarms) | Chókwè | no (exists) |
| 8 | Limits, method, the crc-sdk call | as today, compressed | | no |

The return-period story (today's chapter 3: a rarer flood reaches more land) can live inside beat 4, as people in
flooded land per return period. That makes the bars more telling than area alone.

**Hot spots (beat 5) are picked by the generator from the data, never typed.** For example, take the three largest
clusters of people in flooded land at the 100-year period, at most one per river basin, and record the rule in
`meta.json`. The M2 province table points to Sofala, Zambézia, Tete and Gaza as the top four (people in flooded land
at 100 years: 525,018; 351,354; 212,419; 192,017; Mozambique 1,529,361). Which places inside them come out
is unknown until the layer is built; do not write captions for Beira, the Zambezi delta or anywhere else before
then. Chókwè stays in as the place with the satellite check, whatever the ranking says.

### Checked against the skill's `references/scrollytelling.md` (16 Dec 2026)

The skill has a new rule, written after this pass's "Why": every step changes what the stage shows, not only the
camera. The arc above follows it. The other rules add these points:

- **Chapters:** the skill asks for 5 to 7. Beat 8 (limits, method, the crc-sdk call) becomes plain text after the
  stage, with no map step. That leaves seven mapped beats.
- **One interaction per chapter**, each different:
  - Beat 1: switch between events (before and after on one camera).
  - Beat 2: none; the layer fades in.
  - Beat 4: scrub the return period.
  - Beat 4b: click a province bar.
  - Beat 5: fly between the hot spots.
  - Beat 6: cropland, then cropland in the flood zone, on one camera.
  - Beat 7: swap the model layer for the outcome layer.
- **One colour, one meaning, for the whole story.** Write the legend before drawing:
  - observed flood outlines (beats 1 and 7) look different from modelled depth (beats 3 to 5);
  - population and cropland each get a colour that is not the depth blue.
- **Label models as models.** GHSL population is modelled, and so is JRC depth; the satellite outlines are
  observed. Each caption says which.
- **Detail views keep the coarse layer outside them**, as Chókwè does now (item 2): each hot spot at 90 m sits over
  the 1 km layer, never a hard edge.
- **A chip on the stage names each new state**, for example "people in flooded land · 1 in 100 years · whole
  country".
- **No outside context.** Place names and every caption come from the generator's data and the project's own
  documents.

### The three observed floods (owner, 16 Dec 2026: "all 3 flood events on the map")

The study tests its model against three floods at Chókwè: February 2000, January 2013 and January 2026
(requirements §1). All three belong on the map, starting with beat 1. Beat 7, "How good is the map?", can then score
the JRC map against each event that has an outline, not only 2026.

What exists and what does not, as of 16 Dec 2026:

| Event | Outline | Water level at Chókwè (requirements §14) | Source of the outline |
|---|---|---|---|
| January 2026 | Yes: EMS product 2216 (18 Jan 2026), used in M3 | | Copernicus EMS EMSR857 |
| January 2013 | Not yet: stage M6 builds it | 9.8 m against 10 m in 2000 (Lusa via RTP) | Candidates (requirements §6): Landsat, ASTER, MODIS, Copernicus EMS or UNOSAT or Charter products |
| February 2000 | Not yet: stage M6 builds it | about 10 m | Candidates: the Radarsat-1 extent published in the 2014 NHESS paper, MODIS (from late February), the Global Flood Database |

Rules for showing them:
- Each outline states its sensor, its date and how many days it is from the flood peak. An image taken days after the
  peak shows less water than the peak did, and the caption says so.
- Each outline also states how much of the Chókwè domain it covers. A partial outline is drawn as partial, with its
  coverage edge, never filled in.
- Sources stay separate (FR-11): where an event has two outlines, they are not merged into one.
- An event with no usable outline after M6 is shown as "no satellite outline found" with its water level, not
  dropped quietly.
- The three outlines sit on today's terrain and dikes. The page says the town and the fields have changed since
  2000.
- Scoring the JRC map against 2000 and 2013 is display only. The 2013 outline is the model's tuning event in M8, and
  nothing on the page feeds back into tuning.

Order of work:
- The design can start now with 2026 and placeholders for the other two.
- G15 (outlines for 2000 and 2013, with their metadata in `meta.json`) waits for M6.
- If the page work runs ahead of M6, the story ships with 2026 only and the two events marked "outline in
  preparation" behind the draft flag.

### Data that exists (M2, stage `m2`, record `site/flood/tests/records/m2.json`)

The data sits on the JRC 3 arc-second grid (about 90 m) for the whole country. It is cached in the main checkout,
`/Users/yuri/work/crc/crc-lab/data/cache/flood/mozambique/m2/`. From another worktree, set
`FLOOD_CACHE=/Users/yuri/work/crc/crc-lab/data/cache/flood`.

| File | What | Notes for the reader |
|---|---|---|
| `ghsl.npz` | GHSL 2025 population per pixel | Modelled, not counted: a census spread over built-up land |
| `buildings.npz` | Open Buildings v3 count per pixel | No footprints north of the Cabo Delgado border cell (a source gap, MZ2) |
| `worldcover.npz` | WorldCover 2021 cropland hectares per pixel | Cropland class only; does not separate rice or irrigated fields |
| `exposure_1km.tif` | The three, summed to about 1 km | A good base for country-view images |
| `people_in_water_rp100.pmtiles` | People in flooded land, 100 years, in classes | Built in M2 for this purpose and never shown |
| `site/flood/data/mozambique/province_exposure.{csv,json}` | People, buildings and cropland by province, return period and depth band | Committed; the source for beat 4b |

`site/mozambique/data/provinces.geojson` already has the outlines.

### Generator work (Claude Code, after the design is settled)

- G9. Population image for the country view (dark and light palette as needed), with class edges in `layers.json`.
- G10. People in flooded land, one image per return period (or the default period only, if the design does not
  animate it), plus totals per period in `meta.json` from the M2 record.
- G11. Province shading from `province_exposure.json`, for the default period, with values in `meta.json`.
- G12. Hot spots: the selection rule, each place's bounds, people and cropland in flooded land, and a 90 m image of
  people and depth for each, in `meta.json` and `layers.json`.
- G13. Cropland image (country), and cropland inside the flood zone; at Chókwè, at 90 m.
- G15. The 2000 and 2013 outlines from M6's truth set, as images in the Chókwè view. With each in `meta.json`: the
  source, sensor, date, days from the peak, and the share of the domain covered. Also each event's score against
  the JRC map where M6 gives an outline. Blocked until M6.
- G14. Tests: each image's totals equal the M2 record's, within rounding; the hot-spot rule is reproducible; no
  number on the page that is not in `meta.json`.
- The existing rules hold:
  - Every figure comes from `meta.json`, and the page computes nothing.
  - Cell-level results say "screening".
  - New outputs get data cards only if a new source comes in; none is planned.

### Built (story v2, branch `design/mozambique-story-v2`, 16 Dec 2026)

Spec: `mozambique-story-maps-design.md`. Generator: `src/flood_lab/mozambique/story_layers.py`, called by
`page_mozambique.build()`; every share and count on the page comes from `meta.json` (`story`).

- Totals: people and cropland in flooded land, clipped to the country, equal the M2 record (`spurious_masked`) at
  every period; `meta.json` `story.checks` holds both numbers, and the build stops if they differ.
- Hot spots: the province stands in for the river basin in the design's "one per basin" rule, because the lab
  has no basin layer (open question). The rule and its result are in `meta.json` `story.hotspots`.
- Rice: FAO WaPOR's 2025 rice map of the Chókwè scheme is open data (data card
  `fao-wapor-rice-chokwe-2025`; its licence is stated two ways, see the card). Beat 6 compares the screen
  with it there; the country-wide screen keeps the wording "possible rice fields", with no rice total in a heading.
- Dropped at the owner's word: beat 6's outside context and the research ledger. Days from peak for the 2026
  outline are still [P] in beat 1.

### Questions for Claude Design

1. Colour: people and depth on one map. Bivariate, or people only inside the flood outline? It must read in light
   and dark and for colour-blind readers.
2. How the country fades in beat 4: dim outside flooded land, or draw only flooded pixels?
3. Opening on the real 2026 flood (beat 1) instead of the title card: keep the animated title card before it, or
   replace it?
4. Hot-spot transitions: fly between them, or cut?
5. Phone layout for beats with two layers.

### Owner decisions still open

- Should the map page get the same layers (population, people in flooded land, cropland) as switches, or should
  they stay in the story only? Asked 16 Dec 2026; not answered yet.
- A rice or irrigated-field map would sharpen beat 6. The owner offered to find one (MZ2 lists the requirements);
  without it, beat 6 says "cropland" and nothing narrower.

### Release

As in step 9 of the previous pass:
- PR to `main`, merged only when the owner approves.
- `just mozambique-checks` against the local site and then the live one.
- New smoke checks: each beat shows its own layer, and the hot-spot numbers match `meta.json`.

## Future tasks (owner, 16 Dec 2026)

Left over from the design follow-ups (PR #7). Not scheduled; take them with the next pass, or on their own.

| # | Task | For | Notes |
|---|---|---|---|
| F1 | Story at 320 px: the stage pill reaches the + button | Claude Design | Done in story v2: the pill stops short of the buttons and ends in an ellipsis |
| F2 | Story at 320 px: chapter 7's button sits below the fold | Claude Design | Still open in story v2: the "Explore the flood map" button comes into view only as the last card scrolls up |
| F3 | Story at 320 px: chapter 7's card covers 74% of the screen and the second satellite step 73%, against a 75% limit | Claude Design | Done in story v2: beat 7 is split in two and the colour sentence that repeated the key is gone; the tallest card at 320 px is 69% |
| F4 | Social images (`social_map.png`, `social_story.png`) carry no title or headline figure | Claude Design, then Claude Code | Text needs a font in the generator, which is a new dependency (a font library or a bundled font file): ask the owner first |
| F5 | Map page "Look closer" still says "Later stages… model the floods here in detail" | Claude Design (copy) | M3 has scored the JRC maps; say what is done and what M5 to M9 add |
| F6 | The dark hero and social images colour lakes (Lake Malawi, Cahora Bassa) as flood depth | Claude Code (generator) | Done in story v2: permanent water is drawn in `--water-dark`, its own palette index, and a test checks it |
| F7 | The map setup code is duplicated in `mozambique.js` and `story/story.js` | Claude Code | Already under "Open after release"; one shared file |

