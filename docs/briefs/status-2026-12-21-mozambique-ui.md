# Mozambique pages: state on 21 Dec 2026 and what is still open

For whoever works on Mozambique next, on either computer. It follows
[status-2026-12-20-mozambique-ui.md](status-2026-12-20-mozambique-ui.md), which describes the redesign itself.
This note says what is on `main`, what is being changed now, and each item that is still open, with enough detail
to pick one up without the earlier conversation.

Two computers work on the project. The **pages computer** does the Story, the Explorer, the report and present-day
coastal flooding. The **projections computer** does forward projections with CRC Open and owns the generator
`src/flood_lab/page_mozambique.py` and the pages under `site/mozambique/forward/`.

## 1. What is on `main` (50f827b)

| Pull request | What it brought |
|---|---|
| #18 | Story (sideways chapters, zoomable map) and Explorer (map workbench) in place of the old pages |
| #20 | Present-day coastal screening, stage M15a: Story chapter "The coast", Explorer group "Sea flood (screening)" and tab "Coast" |
| #19 | Report generator: `just mozambique-report` writes `site/mozambique/report/` (HTML and PDF) from the story and data files |
| #21 | Design guide section 5b: how maps of future projections are drawn |
| #22 | Story in Sandy Tayts's design (see section 2) |

## 2. The Story's design, and its credit

The Story's look and layout are by Sandy Tayts (https://sandy.tayts.com), brought in from her copy of this
repository at its commit 0f653be. Our chapters and text were kept. The design system is in
`design/mozambique-story/`, and a design change is made there first.

What it changed for anyone adding to the Story:

- **One panel over the map**, with Back, "n of m" and Next, and one "See more". The cards no longer sit in a column
  beside the map. The owner had asked on 20 Dec for cards beside the map "for now"; her layout puts them back over
  it, and he accepted the design as a whole.
- **Two themes**, Classic and Crazy, chosen with `?theme=` and remembered under the key `moz-theme`.
- **A blue relief base map** drawn from Mapzen terrain tiles on `s3.amazonaws.com/elevation-tiles-prod`. The smoke
  tests ignore console errors from that host.
- **Data layers are recoloured in the browser** to the theme's palette, so a new layer needs its colours in the
  tokens of both themes, not only a PNG.
- **Credit line** in the story and the report: "Story design: Sandy Tayts", linked to her site. The port commit's
  co-author line uses the GitHub no-reply address of the account that owns her copy.

Not taken from her copy: her single-project header, the site opening on the story, her change to `pages.yml`, the
illustrated page, the UK area comparisons, and a map that cannot be zoomed.

## 3. In progress on the pages computer

Branch `ui/mozambique-explorer-design`: the Explorer in the same design. Scope:

- Her tokens, fonts, bars and theme switch on the Explorer, with the workbench layout kept (catalogue, map, Analysis).
- The relief base map as the Explorer's default, the other base maps still offered.
- The same dataset colours as the Story, with matching legends.
- A phone pass (390 px and 768 px wide).
- The Summary tab's area comparison from the US reference areas in `site/mozambique/story/areas.json`, in place of
  the Netherlands from `meta.reference_area`. The generator and `meta.json` are not changed.
- What the two pages share is now in `site/mozambique/design.css` (tokens of both themes, header, theme switch) and
  `site/mozambique/design.js` (theme choice, recolouring of the data images, the relief base map). `story.css` and
  `story.js` use them; a new layer's colours go in `design.css`.
- An Explorer address without `base=` now opens on the relief map.

**It will collide with pull request #23** (`flood/story-future`, the Story chapter "The future", from the
projections computer): both change `site/mozambique/mozambique.js` and `site/mozambique/story/story.js`, and #23
regenerates the report. Whichever merges second rebases and regenerates the report. Section 6 lists the files.

## 4. Open items

### 4.1 Explorer datasets that need the generator (projections computer, or agree first)

None of these is started. Each needs `page_mozambique.py` to write more, so they belong with whoever owns the
generator. The three marked * would improve the Explorer most.

1. \* People and cropland per province for every return period. Only 100 years exists, so the Provinces tab cannot
   follow the period.
2. \* The 20 km grid in full. Squares under 200 people or 40 ha are left out, and cropland exists for 100 years only.
3. Buildings on the 20 km grid and per province (national only today).
4. District boundaries (COD-AB ADM2) with figures per district.
5. \* Depth in metres per 1 km cell, as a value-encoded image, in place of four colour classes. A click on the map
   could then give a depth.
6. People at 90 m for the whole country (today only in the place close-ups).
7. A river-basin layer.
8. The 2000 and 2013 satellite outlines and their scores (stage M6), and the satellite check at more return periods.
9. Roads and health sites on flooded land ("not computed" in M2).
10. A data card per layer that the page can read (resolution, CRS, no-data value).
11. Forward projections: arrived in part, as the Explorer group "Future climate (trial)" and pull request #23.

One rule to keep in mind: the generator deletes every file in `site/mozambique/data/` that it did not write, and its
page check fails on unlisted files. Page data from another stage goes in a folder of its own, as
`site/mozambique/coastal/` does.

### 4.2 Future projections as a coloured map (design guide 5b)

The owner's requirement of 21 Dec, in `docs/design-guide.md` section 5b: at country or regional scale a projection
is one continuous shaded surface clipped to the country, with a two-sided scale about a stated reference for a
change. H3 cells are for detail once the reader has zoomed to a place.

- Pull request #23 already draws its first step this way.
- Still drawn as H3 cells country-wide: the Explorer group "Future climate (trial)" and the page
  `site/mozambique/forward/`. Both change at their next update; neither is started.

### 4.3 Present-day coast: open points of M15a

Report: `docs/flood/reports/MZ15a-coastal-screening.md`. Record: `site/flood/tests/records/m15a.json`.

- Land that the river map counts as permanent water is not counted as sea-flooded. The report gives the area left out.
- The two published maps disagree widely in the Beira box, so the result there is a range and not one figure.
- No water level could be derived from either map, so the Cyclone Idai high-water marks are quoted and not compared.
- Forward projections of the sea are for the projections computer, with CRC Open. Not started.

### 4.4 The detailed coastal model at Beira (M15)

Not started, and not to be started without the owner's word. It waits for M7 to M10 and for a research run. The
prompt for that run, `docs/research/mozambique-coastal2-research-prompts.md`, is on the branch
`docs/mozambique-coastal2-research` (commit 7e3fdd4), pushed to GitHub on 21 Dec and not merged. The owner runs the
prompt in Claude Research; its statements are leads until checked at their sources.

### 4.5 River model stages M7 and M8

Both are open pull requests and neither is merged: #16 (M7: flow forcing, release cases, flow envelope) and #17 (M8
steps 1 to 3: scripted SFINCS build and timing). They wait on the owner's decisions, including the operating rule
for the Elefantes inflow, not on more work.

### 4.6 Smaller things

- **Report after any story change.** The report is generated from the story. Run `just mozambique-report` again
  after a chapter is added or the design changes, and commit `site/mozambique/report/`. It renders the Classic theme.
- **Header list in the smoke tests.** `tools/smoke-mozambique-story.mjs` and the report's test expect the exact list
  of Mozambique pages in the header. Adding a page means updating both.
- **Deploys.** The pages workflow cancels a running deploy when a newer push to `main` arrives. Two merges close
  together publish once, from the second.

## 5. Decisions the owner has made (do not reopen without him)

- Two pages, named Story and Explorer; the Explorer keeps a layout of its own.
- No circles for people; the flood extent is shown over the population map.
- Area comparisons use US places only.
- No illustrated article page.
- Present-day coast here from published maps; the future sea on the projections computer.
- Nothing is merged to `main` without his go, and nothing is sent to upstream CRC before he has reviewed it.

## 6. Files both computers may edit

`site/mozambique/story/story-text.html`, `story-text.js`, `story.js`, `story.css`, `site/mozambique/mozambique.js`,
`mozambique.css`, `site/mozambique/design.css`, `design.js`, `site/shared/site-header.js`, `tools/smoke-mozambique-story.mjs`, `tools/smoke-mozambique.mjs`,
`site/mozambique/report/` (generated), `docs/flood/mozambique_implementation_plan.md`,
`docs/flood/mozambique_requirements.md`. Push often; the second to merge rebases.

## 7. Checks before a merge

`just regen`, commit what changed, then `just ci`. For the pages, against `just serve`: `just mozambique-checks`
(the copy check and the four smoke tests: `tools/smoke-mozambique.mjs`, `smoke-mozambique-story.mjs`,
`smoke-mozambique-report.mjs` and, since 22 Dec 2026, `smoke-mozambique-future.mjs`). There is no
`smoke-mozambique-forward.mjs`: the old forward page only forwards to the Risk Explorer, and the future smoke test
checks that.
