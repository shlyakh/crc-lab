# Mozambique flood story: design

Everything about the design of the Mozambique river flood story is in this folder. The story itself is in
`site/mozambique/story/`.

## Credits

The design system, the UX research and the story's look and layout are the work of
[Sandy Tayts](https://sandy.tayts.com). They were brought in from her copy of this repository at commit
`0f653be` (21 Dec 2026): this folder as she wrote it, then her tokens, type, cover, map style, panel, key, tabs and
slideshow, See more, the three screens, the Classic map / Crazy map switch and the link preview, laid over the story's
own words, chapters and data.

What was adapted here, after her copy was taken (18 Dec 2026, before the story was rebuilt as chapters of steps):

- The story has ten chapters, not eight: "The coast" and "Built with CRC" were added, and each step is one item of
  `story-text.html`. Above 1000 px they are tabs where all ten fit on one line, the slideshow otherwise.
- The sea's flood has colours of its own: a violet ramp in Classic map, a gold one in Crazy map (`sea-1` to `sea-5`).
- The reader can zoom and drag the map (the owner's choice); "Reset the map" returns to the step's view. Her rule
  "the reader cannot drag or zoom" is not taken.
- The header is the site's shared header, with every project and the Mozambique pages, set on the deep bar by the
  story's own stylesheet; the switch between the two maps sits in it. Where it does not fit on one line it shows only the current project,
  as on a phone.
- Area comparisons name US places (`site/mozambique/story/areas.json`), not UK ones.
- The words that name a colour of the map follow the map chosen (`data-colour` in `story-text.html`; the Crazy map's
  words are in `design-system-crazy/tokens.json`).
- Not taken: the illustrated article, the site opening on the story, and the header that hides the other projects.

## What is where

- Two design systems, picked by the switch in the page's header ("Classic map", "Crazy map"; `?theme=classic` or `?theme=crazy`).
  A reader who has chosen neither gets the Crazy map (owner, 24 Dec 2026; it was the Classic map); the choice is remembered:
  - `design-system-crazy/`: Crazy map, black with electric blue, loud data colours, larger headings. Its `tokens.json`
    lists only what differs from Classic map; everything else is Classic map's.
- `design-system/`: Classic map, the design system and brand book. Every design change is made here first, then in the page.
  - `README.md`: the rules (colour, type, the cover, the map, the panel, moving through the story, the three screens,
    words, icons, the link preview).
  - `tokens.json`: every colour, size, gap, type style and time, with what each is for.
  - `components/<name>/`: one folder per part of the page (Cover, StoryPanel, MapKey, Tabs, ChapterSlideshow, Home,
    Buttons, Bars, MapNames, PeriodPicker), each with a `README.md` and a `preview.html`.
  - `screens/`: pictures of the story as she built it (eight chapters, 20 Dec 2026), at 1440, 820 and 390 px.
  - `winners.md`: the award-winning map stories the design learns from.
  - `design-system.json`: the file the Claude design-system viewer reads.
- `ux-research/`: the UX research canvas (who reads the story, three profiles, three journeys, the outcomes).
  - `Main.dc.html`, `Profile-1..3.dc.html`, `Journey-1..3.dc.html`, `Outcomes.dc.html`: the boards.
  - `canvas.json`: how the boards lie on the canvas. `pics/`: the pictures on them.

## The story and its maps

- Two stories (owner, 24 Dec 2026). The **Full Story** is `site/mozambique/story/`. The **Outlook**, "Future Climate
  of Mozambique", is `site/mozambique/outlook/`: a short story that moves on by itself, and the page the project's link
  in the header opens. It is a deck of the Full Story: `outlook/index.html` holds a `<template id="deck">` with its own
  cover and the steps it takes (`<article data-take="<id>">`), and loads the Full Story's `story.js`, `story-text.js`,
  `story-text.html` and data, so no figure and no sentence is written twice. Its cover tells the floods of 2000, 2013
  and 2026 in one paragraph over the map of flooded land (the latest flood only on a phone); its slides: the 2026 flood
  at Chókwè as a satellite saw it (one slide of "Recent floods", owner, 25 Dec 2026); the five steps of "The future" after its reference; the two of "By decade";
  then the reference ("What this projection is") and "Built with CRC" with a link to the Full Story. What the deck adds
  to the stylesheet is `outlook/outlook.css`; how it plays is in `design-system/README.md`, "Moving through the story".

- `site/mozambique/story/`: the interactive story. `index.html` the page, `story-text.html` the words (filled by
  `story-text.js` from the data files), `story.js` the cover, the map and the steps, `story.css` the story's own sizes and
  layout; the tokens of `design-system/tokens.json` it shares with the Explorer are in `site/mozambique/design.css`. `preview.png` is the picture a link to the story shows.
- `site/mozambique/explorer/`: the Explorer, where the reader turns the layers on and off (there since 24 Dec 2026;
  `site/mozambique/index.html` now forwards to the Outlook, or to the Explorer when the address carries a state). `site/mozambique/report/`: the report
  generated from the story (`tools/mozambique-report.mjs`), with the Classic map's figures.
- `site/mozambique/data/` and `site/mozambique/coastal/`: the map images and figures, from
  `python -m flood_lab.page_mozambique` and the coastal stage. The images carry the colours of
  `site/shared/tokens.css`; the story repaints them in its own in the browser.
- Live: https://shlyakh.github.io/mozambique-floods/ (a site of its own since 24 Dec 2026; the Full Story is `story/`)

### Changes after the port (owner, 21 Dec 2026)

- **Chapter name in the panel.** Each step shows its chapter's name above the headline, in the heading face and the
  accent colour (`.item::before`), so the panel says which chapter the reader is in.
- **Current tab.** The current chapter's tab has a lit field under its name (`--here`), besides its lit marks.
- **River against sea.** On the one map that sets the river flood beside the sea's flood (The Coast, step 2), the
  river extent is drawn in the full blue `--c2`, not the faint `--c0`, which is close to the colour of the sea. The
  key names the two: "Land the sea floods, by depth" and "Land the rivers flood".
- **`c0` greyer (review of 22 Dec 2026).** In the Classic map `c0` was #459fcf, which could not be told from the
  `sea` (#62b6e7, the colour of permanent water) on the satellite check: "Flooded on the map, seen dry by the
  satellite" against "Permanent water", contrast 1.32 to 1. `c0` is now the grey-blue #6d8fa8 (contrast 1.52 to 1 and
  CIE76 ΔE 21 against the sea, about what `c1` has; ΔE 22 against `c1`, was 14). Only that token changed; the Crazy
  map's `c0` (#00e5ff on the navy sea) had no such clash.

- **A dataset's reference** (22 Dec 2026). The chapter The Future opens with a step that states what its figures rest
  on, as a list (`dl.reference`): source, dataset version, scenario, member or statistic, variable, horizon, baseline.
  A chapter may now have six steps, where five was the most.

## The Explorer (workbench)

The Explorer (`site/mozambique/explorer/`: `index.html`, `mozambique.js`, `mozambique.css`, since 24 Dec 2026) is the other Mozambique page: a workbench where the reader turns datasets on and off,
reads figures and tables and copies them. Since 21 Dec 2026 it is drawn in this design, with the same tokens, so the two
pages read as one family; it keeps its own layout and behaviour. A design change is made here first, then in both pages.

- Shared, one copy for both pages: `site/mozambique/design.css` holds the tokens of both designs (colours, faces; the
  Crazy map's as overrides), the shared header on the `deep` bar and the switch between the two maps, and the compact
  header (one project up to 1240 px, the pages on a second row up to 1000 px). `site/mozambique/design.js` holds the
  switch (`?theme=classic|crazy`, remembered in `localStorage` as `moz-theme`, one choice for both pages), the repainting
  of the map images in the design's colours, Title Case for headings, the country's outline and the relief. The sizes
  only the story needs (cover, panel, key, names on the map, times) stay in `story.css`.
- Toolbar: a `deep` bar under the header: Datasets, the page's name, the period picker (PeriodPicker, at the bar's scale:
  a line of marks filled with `here` up to the period chosen, the chosen one underlined), Go to, the basemap, Reset view,
  Copy link, Analysis. An open side's button is the one filled button of the bar.
- Catalogue (left): a `deep` head with its heading and the filter; groups of datasets on `panel`, with Archivo headings
  in Title Case; a dataset switched on lies on `hover`, with its key (the colours drawn, as MapKey: permanent water in the
  colour of the `sea`), its opacity and its (i) note.
- Map: the blue relief of the story is the default basemap (the country in relief from Mapzen Terrain Tiles, its
  neighbours in `neighbour`, the sea in `sea`, names in `name` on `halo`); Streets, the Sentinel-2 satellite and Plain
  stay as choices. The data layers are the story's images repainted the same way, so a dataset has the same colours on
  both pages and the key shows the colours drawn. The 20 km grids, provinces and the sea's dots take the same tokens.
- Analysis (right): tabs on a `deep` bar (Tabs: the current one marked by a line of `here`, not bold), then the panel:
  Archivo headings in Title Case, Source Sans 3 for figures, tables and notes, Source Serif 4 only for running prose (the
  Method tab). Figures are tiles with a thin `line` above; small bar charts start at zero in the river's blue, the chosen
  period underlined; buttons are outlined (Buttons). Only headings are bold; nothing is in capitals.
- Up to 900 px the two sides are drawers over the map with a Close of their own (and Escape), and the toolbar is one row
  that scrolls inside itself with Datasets and Analysis held at its ends; up to 760 px Analysis is a sheet at the foot of
  the screen with the map in view above it. Every control there is at least 40 px.
- The Summary says the land under water by comparison with a US place from `site/mozambique/story/areas.json`, by the
  story's own rule (`sizeOf` in `story-text.js`), with the reference's source linked.
- The Method tab credits the design: "Design: Sandy Tayts", linked to https://sandy.tayts.com.
- Not used on the Explorer: the cover, the chapters, the slideshow and See more; the Crazy map's larger headings (the
  workbench keeps its dense scale).
- Check: `node tools/smoke-mozambique.mjs <out dir> <url of the Explorer>`, which covers the switch and its memory, the
  faces, the relief, the key against the colours drawn in both designs, the phone and the tablet.

## Checks

- `node tools/smoke-mozambique-story.mjs <out dir> <url of the story>`: the story at every screen size, in both maps.
- `node tools/smoke-mozambique-outlook.mjs <out dir> <url of the Outlook>`: the deck, its play, Pause and its holds.
- Screens are looked at above 1024, 601 to 1024 and under 600 px before a change is called done.
- `preview.png` is taken again when the cover changes: the cover in Classic map, 1200 × 630, in headless Chrome.
