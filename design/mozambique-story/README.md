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

- Two design systems, picked by the switch in the page's header ("Classic map", "Crazy map"; `?theme=classic` or `?theme=crazy`):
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

- `site/mozambique/story/`: the interactive story. `index.html` the page, `story-text.html` the words (filled by
  `story-text.js` from the data files), `story.js` the cover, the map and the steps, `story.css` the tokens of
  `design-system/tokens.json` and the layout. `preview.png` is the picture a link to the story shows.
- `site/mozambique/`: the Explorer, where the reader turns the layers on and off. `site/mozambique/report/`: the report
  generated from the story (`tools/mozambique-report.mjs`), with the Classic map's figures.
- `site/mozambique/data/` and `site/mozambique/coastal/`: the map images and figures, from
  `python -m flood_lab.page_mozambique` and the coastal stage. The images carry the colours of
  `site/shared/tokens.css`; the story repaints them in its own in the browser.
- Live: https://shlyakh.github.io/crc-lab/mozambique/story/

## Checks

- `node tools/smoke-mozambique-story.mjs <out dir> <url of the story>`: the story at every screen size, in both maps.
- Screens are looked at above 1024, 601 to 1024 and under 600 px before a change is called done.
- `preview.png` is taken again when the cover changes: the cover in Classic map, 1200 × 630, in headless Chrome.
