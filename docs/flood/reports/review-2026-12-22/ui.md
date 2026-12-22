# UI review: Mozambique Floods (Story, Risk Explorer, Report) — main @ ab736bc6, 22 Dec 2026

Reviewer: UI review agent (one of three independent reviews). Nothing in the repository was changed.
All evidence is under `/private/tmp/claude-501/s/210313160402/scratchpad/review/ui/` (called `UI/` below).

## 0. How the review was done

- Site served with `python3 -m http.server 8137 --bind 127.0.0.1 --directory site` (the `serve` recipe only adds a copy
  of `docs/explainers/` into `site/explainers/`, which the Mozambique pages do not need; the landing page's two
  "Explainer" links therefore 404 on a plain server — not a Mozambique fault).
- Headless Chrome through `tools/lib-cdp.mjs`, driven by my own scripts in `UI/` (`story-shots.mjs`,
  `explorer-shots.mjs`, `misc-shots.mjs`, `extra-shots.mjs`, `a11y-probe.mjs`).
- Story: every one of the 32 steps (12 chapters) plus the cover, with "See more" opened where it exists, in both themes
  at 1440×900, 768×1024 and 390×844 (`UI/story/<theme>-<width>/`, each with `info.json` holding panel text, key text,
  visible layers and console messages per step).
- Explorer: default, every Analysis tab, a real click on the map (Here), return periods 10 and 500, every dataset group
  switched on alone, every "Future climate (trial)" dataset in every colouring, river flood at 20 years in 2100, in
  Classic at 1440/768/390 and Crazy at 1440/390 (`UI/explorer/<theme>-<width>/`, `info.json` with the Analysis text).
  Crazy at 768 was captured too (`UI/explorer/crazy-768/`).
- Report, landing page, forward page, header, keyboard, map libraries blocked: `UI/misc/`, `UI/extra/`.
- Text sizes, contrast of small text, tap targets, sideways scroll: `UI/a11y.json`.

Network: the map library (jsdelivr), the vector base map (OpenFreeMap) and the relief tiles (s3 elevation-tiles-prod)
all loaded. One relief tile was reset once (`net::ERR_CONNECTION_RESET …/terrarium/9/307/282.png`, Story Crazy 768):
a network hiccup of the tile host, not a page fault. No console error and no script exception on any page in any run.

## 1. Smoke tests (all against http://127.0.0.1:8137, output in `UI/smoke/`)

| Test | Result |
|---|---|
| `tools/smoke-mozambique.mjs` (Explorer) | **pass**: 111 checks ok, exit 0 (`UI/smoke/explorer.log`) |
| `tools/smoke-mozambique-story.mjs` | **pass**: 386 checks ok, exit 0 (`UI/smoke/story.log`) |
| `tools/smoke-mozambique-future.mjs` | **pass**: 37 checks ok, "all checks passed", exit 0 (`UI/smoke/future.log`) |
| `tools/smoke-mozambique-report.mjs` | **pass**: 31 checks ok, exit 0 (`UI/smoke/report.log`) |

The smoke tests check that the key's colours are the colours drawn; they do not check that two different key entries
can be told apart, which is where finding F3 lives.

## 2. Findings

Severity: **high** = a reader cannot reach or is misled about something central; **medium** = a real fault a reader will
meet; **low** = polish. Paths are relative to `UI/`.

### High

**F1 (high) — The landing page has no Mozambique Floods card.** `site/index.html` has cards for Brooklyn flood, NYC
citywide flood, Texas hail and wind risk and Source validation; Mozambique appears only in the header's project row.
Its meta description does not mention Mozambique either. On a phone the header row scrolls sideways and "Mozambique
Floods" is off screen, so there is no visible way in at all. Git history shows a card never existed. Design guide §7
step 5 ("one card per project, its Analyse link first").
Screens: `misc/landing-1440.png`, `misc/landing-390-menu.png`.
Do: add a card (label "Mozambique · river and sea flooding · draft", the question, "Read the story" as the main
button, then Risk Explorer and Report; a [P]/draft foot line like the others), and add Mozambique to the meta
description.

### Medium

**F2 (medium) — In the Explorer the key is not where the map is.** The only key is inside the catalogue row of each
switched-on dataset. Switch on anything below the Hazard group (people, grids, rice, provinces, closeups,
observations) and its key is below the fold of the catalogue; nothing scrolls to it, and there is no key on the map.
At 768 and 390 the catalogue is a drawer that covers the map, so map and key can never be seen together. The status
line names the layers but gives no colours.
Screens: `explorer/classic-1440/40-ds-exposure-grid-people.png`, `explorer/crazy-390/40-ds-exposure-population.png`,
`explorer/classic-1440/51-fc-fc-loss-change.png` (loss key cut at the bottom).
Do: a small key plate on the map (the Story's MapKey component) listing the keys of the datasets switched on, or at
least scroll the catalogue to a dataset when it is switched on and pin switched-on datasets to the top.

**F3 (medium) — Two key entries share almost the same blue in Classic.** "Flooded on the map, seen dry by the
satellite" is `--c0` #459fcf and "Permanent water" is `--sea` #62b6e7: contrast 1.32:1. On The Check (Story) and the
satellite check (Explorer) a reader cannot tell a false alarm from a lake. The same pair is "under 1 m" depth against
permanent water on every depth map. Crazy draws permanent water as a dark outline and has no such clash.
Screens: `story/classic-1440/08-1-beat-7-more.png`, `story/classic-1440/03-1-beat-3.png`.
Do: give "seen dry" its own token (for instance a hatched or grey-blue `--c0` with an outline) or draw permanent water
with an edge; add a distinguishability check (ΔE or contrast between key entries) to the smoke test.

**F4 (medium) — The Future chapter's scales do not show their reference, and red changes meaning between two steps.**
Step 1 (change in the wettest day) is on a two-sided ramp but the legend has six swatches with words only at the two
ends ("over 10 mm less" … "over 60 mm more"); the 0 mm reference is said in the subtitle, not marked on the ramp
(design guide 5b). Step 2 ("how often today's 1 in 100 returns") has no numbers on its five swatches ("more often" …
"as today or rarer"). In step 1 red means *less* rain (the better case); in step 2 red means *more often* (the worse
case); and red is the design system's colour for people ("one colour has one meaning"). The report repeats both keys.
Screens: `story/classic-1440/09-1-future-1.png`, `story/classic-1440/09-2-future-1b.png`,
`story/crazy-1440/09-1-future-1.png`, `extra/report-1440-ch-future.png`.
Do: mark 0 mm on the ramp with a tick and label; label the class bounds of the shift ramp (e.g. 20 / 50 / 100 years);
choose a less-rain colour that is not the "worse" or "people" red (a brown, as in the FT model picture of 5b).

**F5 (medium) — The Story's "By decade" chapter draws CRC Open's H3 cells for the whole country.** Both steps show
the source's 6 km² cells at country zoom (depth classes, then "where 1 m spreads"). Section 5b: at country scale one
continuous surface, cells only once zoomed to a place. Status brief 4.2 lists only the Explorer group and the forward
page as still drawing cells country-wide, so this chapter is not in the known list (at this zoom the cells read as
river lines, which softens it, and the fold says how the map was made).
Screens: `story/classic-1440/10-1-decades-1.png`, `story/classic-1440/10-2-decades-2.png`.
Do: either add the chapter to brief 4.2 as a known departure, or draw the country view as a surface and switch to
cells on zoom, as 5b allows.

**F6 (medium) — A placeholder figure is a headline without [P].** Story step "The future" 5 of 5: "The Same House in
Every Cell Loses 7.8% of Its Value in an Average Year in the Climate of 2025, and 13.4% In 2100". The body says
"placeholder book", but the heading — the first thing read, and what the report and the Explorer's Future tile
("7.8% → 13.4%") carry — has no [P]. The key puts [P] only on its top class ("8 points and over [P]"), which reads as
if only that class were a placeholder. Design guide §1 ("placeholders carry [P]").
Screens: `story/classic-1440/09-5-future-4.png`, `explorer/classic-1440/10-tab-future.png`.
Do: put [P] (with its title) in the heading and on the Explorer tile, and on the key's title rather than its last class.

**F7 (medium) — Explorer "Show on the map" (Future tab) lays the future layer over today's flood depth.** It switches
on "River flood depth, future climate" in "how often" colouring for 2100 but leaves Flood depth (JRC) on: red-orange
cells over blue depth, two river-flood quantities from two sources on one map; the status line lists both.
Screen: `extra/explorer-future-show-on-map.png`.
Do: when a Future "Show on the map" is used, switch off the other hazard layers (as "Show the check on the map" already
does for the satellite check).

**F8 (medium) — "Colour by change" (and "how often") at the first period draws a blank country.** Picking "change
since 2021 to 2030" while the period slider is at 2021–2030 (the default) colours every cell "within 10 mm"; the loss
layer the same. Nothing says to move the slider.
Screens: `explorer/classic-1440/51-fc-fc-rx1day-change.png`, `explorer/classic-1440/51-fc-fc-loss-change.png`.
Do: on choosing change/shift, move the period to the last one (as "Show on the map" does), or show a line "Move the
period: at the first period there is no change".

**F9 (medium) — Explorer tab bar and toolbar hide controls without a cue.** At 1440×900 the Analysis tabs overflow
(scrollWidth 444 / 419 px) and "Method" is cut to "Meth". At 768 and 390 more tabs are hidden. On a phone the toolbar is
1139 px wide in a 390 px screen: the chosen period itself ("100") is cut, and Go to, Basemap, Reset view and Copy link
are off screen with no arrow or fade (the README says the toolbar scrolls inside itself — it does, but nothing says so).
Screens: `explorer/classic-1440/00-default.png`, `explorer/classic-390/00-default.png`, `extra/phone-explorer-toolbar-end.png`.
Do: shorten tab names or let them wrap at desktop width; add an edge fade or chevron where a bar scrolls; on a phone
scroll the period picker so the chosen period is in view, or show it as a select.

**F10 (medium) — Crazy theme: the accent fails AA for text.** `--accent` #2f7bff: white on it is 3.89:1 (Next, See the
maps, filled buttons), the accent on the panel #1a2338 is 4.02:1 (See more, links in the Explorer). Both are 15 px
regular, so 4.5:1 is needed.
Evidence: `a11y.json` (story-flood-crazy-1440, story-cover-crazy-390, explorer-crazy-1440).
Do: lighten the accent for text (e.g. #5c97ff on the panel) and darken the button fill or use dark text on it.

**F11 (medium) — Phone Story: controls overlap and the key covers the north.** When the sheet grows (See more), the
left step arrow sits over the zoom-out and the (i) attribution button; the arrows also cover place names (Beira at
The coast 2). The key plate takes about a third of the map's height, over Niassa and Cabo Delgado.
Screens: `story/classic-390/04-2-beat-4b-more.png`, `story/classic-390/10-1-decades-1-more.png`,
`story/crazy-390/07-2-coast-2.png`.
Do: move zoom and attribution to the right side on phones (the key is upper right, the arrows mid-height), or hide the
side arrows while the sheet is above "heading only"; allow the key to collapse to its title on phones.

### Low

**F12 (low) — Title Case capitalises "in" and "to" before a number.** "…Once in 41 Years by 2081 To 2090",
"…and 7.9 m In 2100", "…as Today's Once In 100", "…50,586 km² In 2100". `MozDesign.titleCase` (design.js l.61–73)
treats the last alphabetic word as the heading's last word, so a small word followed only by a number is capitalised.
Seen in Story panels, the report and its PDF. Screens: `story/classic-1440/09-2-future-1b.png`,
`story/classic-1440/10-2-decades-2.png`, `extra/report-1440-ch-decades-b.png`.
Do: count numbers as words when deciding "last".

**F13 (low) — Stale project names.** Story `<title>` "Where the Rivers Reach the Sea: Mozambique River Floods";
report `<title>` "Mozambique river floods (draft report)" and description "the Mozambique river flood story"; Explorer
description "the Mozambique river flood study"; PDF file `mozambique-river-flood-report.pdf`; the Explorer's HTML
comment. On screen everything says "Mozambique Floods", "Story", "Risk Explorer", "Report" — the stale names are in
tabs, link previews and the download name. Design guide §5 (one name per project).

**F14 (low) — Report figures: place names unreadable, credits repeated.** The map figures are the live map scaled
down; their names are about 6 px. The full credit line is repeated under every one of the ~27 figures.
Screens: `extra/report-1440-ch-future.png`, `misc/report-1440-top.png`.
Do: capture the figures at a larger name size (the `capture` mode could set `--name` sizes up), and print the credit
once per chapter or once in the annex.

**F15 (low) — Keyboard order in the Story.** From the chapter tabs, Tab goes to the map canvas and the zoom buttons
before it reaches the panel (Back, See more, Next); 16 presses from Home did not reach the panel at 1440. The arrow
keys work (← → chapters, ↑ ↓ steps, checked). Focus rings are visible on header, tabs and buttons (3 px).
Evidence: `misc/info.json` (`storyFocusChapter`).
Do: put the panel before the map in DOM order, or add a "Skip to the story" link.

**F16 (low) — Small type in the Explorer.** The period numbers in the toolbar are 10 px, the period chips ("100y") and
"Opacity" 11 px; the design system's small print is 12 px. `a11y.json` (explorer-*). Checkbox inputs are 15×15 px on a
phone (the whole label is clickable, so the tap target is the row).

**F17 (low) — Tabs and map are independent in the Explorer.** The Coast tab talks about the sea while the map keeps
showing river depth (the sea dataset is off by default); the Check tab has a "Show the check on the map" button, the
Coast tab only "Click a period". Screen: `explorer/classic-1440/10-tab-coast.png`.
Do: a "Show on the map" button at the top of the Coast tab (as Check has).

**F18 (low) — Stage IDs in reader text.** "(M2's check)" in the Story's People at risk step, "stage M2", "stage M6",
"record M3", "spurious depths masked" in the Explorer. Design guide §1: requirement IDs belong in Evidence or Method.
The Explorer is partly an evidence page, so this matters most in the Story. Screen: `story/classic-1440/04-2-beat-4b.png`.

**F19 (low) — Keys that do not say enough.** Provinces (Story and Explorer): five classes, words only at the ends
("under 25,000" … "500,000 and over"). Cropland squares: "larger is more" with no size reference. Story key on the
coast "over 2 m [P]" and Beira "over 5 m [P]": the two sea keys use different class sets without saying so.
Screens: `story/classic-1440/04-2-beat-4b.png`, `story/classic-1440/06-1-beat-6.png`, `story/classic-1440/07-3-coast-3.png`.

**F20 (low) — Here has no marker at the clicked point.** Only the 20 km square and (when a future layer is loaded) the
H3 hexagon are outlined; the point itself is not marked, and the selection stays drawn after the reader moves to
another dataset or tab. Screen: `explorer/classic-1440/20-here-chokwe-map.png`.

**F21 (low) — Two crc-sdk versions on one page.** Method says "crc-sdk 1.2.0 reads the JRC flood maps" (the M1 record)
and Future says "read through crc-sdk 1.3.0". Both are true, but a reader will see a contradiction. Add "(the version
of record M1)" next to the first.

**F22 (low) — The report does not look like the other two pages.** Light site header, Inter, uppercase kicker
("A DATA STORY · MOZAMBIQUE FLOODS · DRAFT") — the design system says nothing is in capitals and the faces are
Archivo / Source Serif 4 / Source Sans 3. Acceptable for a print document, but say so in the design README.

**F23 (low) — Places in preparation shown as tabs.** The Check step shows tabs "January 2013 · in preparation" and
"February 2000 · in preparation" that wrap onto a second line. Labelled honestly; a line of text would be quieter.
Screen: `story/classic-1440/08-1-beat-7-more.png`.

### Checked and found right

- Theme switch: `?theme=` sets and `moz-theme` remembers it for both pages (Crazy chosen in the Story opened the Explorer
  in Crazy); the theme links keep the chapter hash (`?theme=crazy#built`).
- Every Story address `#project … #built` opens its chapter; an unknown hash opens the cover. "Start again" on the last step.
- Forward page: redirects to `../#rp=100&on=water,provlines,chokwe90,fc-rflood&tab=future&fy=2100&map=8.20/-24.6/33`.
- With the map library and tiles blocked both pages say so in plain words and keep text, figures and tables
  (`misc/explorer-no-maplib.png`, `misc/story-no-maplib.png`).
- No sideways scroll at 390 on Story, Explorer or report (`a11y.json`, report overflow 0).
- Recoloured layers match their keys in both themes (smoke test, and by eye on every step).
- Phone Explorer: a tap on the map opens the Analysis sheet on Here (`extra/phone-explorer-here-sheet.png`).
- Figures that appear on two or three pages agree:

| Quantity | Story | Explorer | Report |
|---|---|---|---|
| People on land flooded once in 100 years | 1,529,361 | 1,529,361 (Summary) | 1,529,361 |
| Land under water, 100 y | 37,866 km² ("1½ × Maryland") | 37,866 km² ("1½ × Maryland") | 37,866 km² |
| Cropland on flooded land, 100 y | 469,923 ha | 469,923 ha | 469,923 ha |
| Rice screen | 374,866 ha | 374,866 ha | 374,866 ha |
| Population | 35,744,249 | 35,744,249 | 35,744,249 |
| Provinces (Sofala … Niassa) | same 11 values | same | same |
| Sea floods, 100 y | 1,677 km², 58,472 people, 16,279 buildings, 1,469 ha | same (Coast tab) | same |
| Sea and river overlap | 967 km² both, 710 sea only (58%) | 967 / 710 | same |
| Satellite check CSI | 0.66; 96%; 33% | 0.66 (0.63–0.69); 96%; 33% | same |
| Wettest day: today's 1 in 100 returns | once in 41 years (22–105) | 1 in 41 (22 to 105) | same |
| Placeholder book loss | 7.8% → 13.4% | 7.8% → 13.4% | same |
| Deep water by decade | 32,269 → 50,586 km² | areas in Future tab | same (+57%) |

  Three different counts of river flood cells appear (17,613 in the source; 15,698 in the "how often" table; 16,367
  in the loss book) — they add up (15,698 + 1,637 + 278 = 17,613; 16,367 + 1,246 = 17,613), but no page says so in one
  place. Worth one sentence in the Future tab.

## 3. Departures from the design guide and the design system

| Where | Rule | Departure |
|---|---|---|
| Landing page | Guide §7 step 5, one card per project | No Mozambique card (F1) |
| Story, By decade | Guide §5b: country scale is a surface, cells only zoomed in | H3 cells country-wide (F5) |
| Explorer, Future climate (trial) | §5b | H3 cells country-wide in every colouring — **known, status brief 4.2**, still the state on main |
| Story, The future 1 | §5b: reference marked on the legend | 0 mm stated in the subtitle, not marked (F4) |
| Story, The future 2 | §5b: scale with a stated reference | Reference given in words; classes have no values (F4) |
| Story future maps | §5b: each map carries its source | Key names quantity, period and scenario; the source (CRC Open, RiskThinking) only in the fold |
| Explorer future layers | §5b: period named on the map, with the scenario | Period only in the catalogue chip and status line; scenario only in the about note and Future tab |
| Story future 1, 2, loss, decades 2 | Design system: one colour, one meaning (people are red) | Red/orange used for "less rain", "more often", "loss rise", "joins later" (F4) |
| Story future 4, Explorer tile | Guide §1: placeholders carry [P] | Headline figure without [P] (F6) |
| Classic satellite check | Design system: one colour, one meaning | "Seen dry" and permanent water nearly the same blue (F3) |
| Headings | Design system: AP Title Case | "In 2100", "To 2090" (F12) |
| Story, Explorer | Guide §1: requirement IDs in Evidence/Method | "M2's check", "stage M6" in reader text (F18) |
| Page titles, PDF | Guide §5: one name per project | "Mozambique river flood(s)" (F13) |
| Explorer | Design system: small print 12 px | 10–11 px labels (F16) |
| Crazy theme | (WCAG AA, implied by "readable") | Accent text 3.9–4.0:1 (F10) |
| Report | Design system: nothing in capitals; its three faces | Uppercase kicker, Inter (F22) |
| Story chapters | Design README: "ten chapters", "all ten fit on one line" | Twelve chapters now; tabs still fit at 1440 (just), slideshow below 1000 px — the README count is out of date |

Owner decisions respected: two pages named Story and Risk Explorer (plus the generated Report); no circles for people
(1 km squares everywhere); area comparisons are US places only (Maryland, Delaware, Rhode Island, Manhattan, New York
City); no illustrated article page.

## 4. How to use it (as it really behaves)

### 4.1 Shared
- Header (site-header.js): crc-lab home, the five projects, and for Mozambique Floods its pages **Story · Risk Explorer ·
  Report**. The project link opens the Story. At ≤1240 px only the current project shows; ≤1000 px the pages move to a
  second row; on a phone in the Story the header steps aside once a chapter is open.
- Theme switch "Classic map / Crazy map" (Story and Explorer header): reloads the page with `?theme=classic|crazy`,
  keeps the hash; remembered in `localStorage["moz-theme"]` for both pages. Report is always Classic.
- "Draft" badge on Story and Explorer.

### 4.2 Story `site/mozambique/story/`
- Address: `?theme=classic|crazy`; `#<chapter>` with chapters `project, people, flood, exposed, places, fields, coast,
  check, future, decades, limits, built`; no hash = cover.
- Cover: title, the headline figure (people on land flooded once in 100 years), "See the maps", a how-to line (wider
  screens), the not-official note on the foot bar. The map behind cycles through the country maps (6 s each, 2 s melt);
  holds still with reduced motion.
- Navigation: Home (house) returns to the cover; chapter tabs above 1000 px (marks under each name = its steps, lit up
  to the current one), otherwise a slideshow "4 of 12 — name ▾" with ‹ › and a drop-down list; Back / "n of m" / Next
  under the words; thin ‹ › arrows at the map's sides do the same; Next on the last step of a chapter opens the next
  chapter, last step offers "Start again". Keys: ← → / PageUp PageDown = chapter, ↑ ↓ = step; sideways swipe on the panel
  = chapter.
- Panel: chapter name, (Try this), heading = the finding, words, "See more"/"See less". On a phone the sheet shows the
  heading only: See more → See even more → See less.
- Map: zoom/drag allowed; "Reset the map" appears after moving; key plate upper right; (i) attribution.
- Chapters and steps (32): The project (3: study in three stages; river flood extent; the sea floods too) · Who lives
  where (1: people per km²) · Where rivers flood (1: depth, 100 y) · People at risk (2: flood extent over people;
  provinces bar chart — click a bar to outline the province, "Read the values" table) · Places (5: the three places
  overview, Quelimane, Marromeu, Mutarara 90 m close-ups, Chókwè and Guijá) · The fields (4: cropland squares; rice
  screen; rice screen at Chókwè vs FAO; rice screen with observed water) · The coast (5: sea flood 100 y; sea vs river;
  Beira Aqueduct; Beira Deltares 90 m; read it as a first look) · The check (1: map 10 y vs satellite 18 Jan 2026, tabs
  for 2026 / 2013 and 2000 "in preparation", figures) · The future (5: change in wettest day (surface); how often today's
  1 in 100 returns (surface); Chókwè river depth 2100 (H3 cells); coast round Beira 2100 (H3 cells); placeholder book
  loss by province) · By decade (2: deep-water area with return-period buttons 10–500 and a year slider 2025–2100;
  where ≥1 m spreads by 2100) · Limits (1) · Built with CRC (2: the crc-sdk call; data and credits, "Open the Risk
  Explorer", design credit).

### 4.3 Risk Explorer `site/mozambique/`
- Layout: toolbar, catalogue (left), map, Analysis (right), status line under the map ("On the map: … · Basemap: …").
  ≤900 px both sides are drawers with Close (and Escape); ≤760 px Analysis is a bottom sheet; a tap on the map opens it
  on Here.
- Toolbar: Datasets (toggle catalogue) · "Risk Explorer" · **Flood once in ‹ 10 20 50 75 100 200 500 › years** (sets
  every dataset marked "100y"; ← → move it) · Go to a place… (Whole country, Chókwè and Guijá 90 m, Beira (sea flood);
  the three places; the 11 provinces) · Basemap (Blue relief default, Streets, Sentinel-2 satellite 2016, Plain) · Reset
  view · Copy link (copies the address with the whole state) · Analysis (toggle).
- Address hash (all optional): `rp` (10…500), `on` (comma list of dataset keys), `op` (`key:0-100` opacities), `tab`,
  `table`, `sea` (sea map period 2…1000), `base` (relief|streets|satellite|plain), `prov` (province name, outlined), `at`
  (lng,lat picked point), `fy` (climate period start year), `fmode` (change|shift|spread; level when absent), `map`
  (zoom/lat/lng); plus `?theme=`. Default on: `depth, water, chokwe90, provlines, osm-roads, osm-places, osm-buildings`.
- Catalogue (filter box; each row: checkbox, period chip, (i) about with source, resolution, dates, licence, caveats;
  when on: key, opacity slider):
  - Hazard: `depth` Flood depth (follows period); `water` Permanent water; `extent` Flood extent; `chokwe90` Chókwè and
    Guijá 90 m box.
  - Sea flood (screening): `sea` whole coast (its own "Sea map once in … years" select, default "as the toolbar"; says
    when no sea map exists for the toolbar's period; drawn as dots below zoom 8); `sea-beira-aq`, `sea-beira-d1`,
    `sea-beira-d90` Beira maps (100 y, "Zoom to Beira").
  - Future climate (trial), loaded on first use: `fc-rflood` river flood depth (follows period; "Flood once in" select;
    colour by level / change / how often today's 1 in N returns / where 1 m spreads), `fc-rx1day` wettest day,
    `fc-rx5day` wettest 5 days, `fc-cflood` coastal flood depth, `fc-loss` average yearly loss, placeholder book; each
    with a Period slider (2025…2100 or 2021–2030…2081–2090) and "Colour by". All drawn as H3 cells.
  - Exposure: `population` people per km²; `grid-people` people on flooded land, 20 km grid (follows period);
    `grid-crop` cropland, 20 km grid (100 y); `rice` rice screen (100 y); `rice90` rice screen at Chókwè 90 m; `provfill`
    provinces by people (100 y); `closeups` place close-ups 90 m (100 y).
  - Observations: `satellite` satellite check (map 10 y); `observed` observed water 18 Jan 2026; `coverage` edge of the
    satellite image.
  - Reference: `provlines`, `provnames`, `rings` (places circled), `osm-rivers`, `osm-roads`, `osm-places`,
    `osm-buildings`.
- Analysis tabs:
  - **Summary**: for the toolbar's period — land under water, people, buildings, cropland, land in the Chókwè box, wet
    1 km squares; US area comparison with source link; four bar charts by period (click a bar = set period); "Across the
    country" tiles; limits; CSV.
  - **Here** (click the map): coordinates; depth class at every period (1 km and, in the Chókwè box, 90 m); people per
    km²; the 20 km square's people by period and cropland; sea map at the point (and Beira maps); province with rank and
    "Outline it"; place box; Future climate: the H3 cell's value per period and how often today's 1 in 100 returns.
  - **Provinces**: sortable table (100 y only), click a province to outline and fly; CSV.
  - **Places**: three places and Chókwè; click to fly and switch on close-ups; how the places were picked.
  - **Check**: satellite check at Chókwè (CSI with range, hit/miss shares, bias, terrain-only comparison), "Show the check
    on the map", floods 2026 / 2013, 2000 (in preparation), rice screen against FAO.
  - **Coast**: sea flood by return period 2…1000 (click a period to draw it), provinces 100 y, sea against river, Beira
    three maps and pairwise agreement; CSVs.
  - **Future**: release, pathway, crc-sdk version; three tiles (1 in 41; 1 in 15; 7.8% → 13.4% [placeholder book]); "How
    often today's 1 in 100 returns" table with "Show on the map" per quantity; graphs; areas by decade; loss by province.
  - **Tables**: picker of 19 tables (periods, provinces, places, grid, check, events, rice, coast ×5, versions, parameters,
    how computed, record M1, checks, sources, files) with Download CSV / Copy CSV.
  - **Method**: build date, size, the crc-sdk call and its check, versions, how each figure is computed, parameters,
    sources, design credit.

### 4.4 Report `site/mozambique/report/`
Generated from the Story: title, headline figure, "Download PDF" (`mozambique-river-flood-report.pdf`), links to the
Story and the Risk Explorer, contents, the 12 chapters with every step's words, figures (map captures in Classic) with
keys and notes, and an Analysis annex of the Explorer's tables. Static; no controls besides links.

### 4.5 Forward `site/mozambique/forward/`
Redirects at once to the Risk Explorer at Chókwè, river flood future climate 2100, Future tab. Its `data/` holds the
trial's files the Explorer and Story read.

## 5. What to fix first

1. F1 landing card (small change, the front door).
2. F6 [P] on the placeholder-book headline and tile (honesty of figures; small change).
3. F3 the Classic "seen dry" vs permanent-water colour (the check is the study's credibility step).
4. F2 a key on the Explorer map (biggest usability gain; phone and tablet especially).
5. F4 reference and class values on the future keys; a non-red colour for "less rain".
6. F7 and F8 in the Future workflow (Show on the map clears the hazard layers; change/shift jumps to the last period).
7. F9 tab bar and phone toolbar cues; F11 phone overlaps.
8. F10 Crazy accent contrast.
9. F5 decide By decade: surface at country scale, or list it with 4.2 as known.
10. F12 Title Case, F13 names, then the low items.

## 6. What I could not check

- Real touch devices, iOS Safari, Firefox and screen readers: only headless Chrome with touch emulation. Screen-reader
  output (live regions, tab roles) was read from the markup, not heard.
- The PDF was not opened page by page (only its existence and the report smoke test's checks).
- Story "See more" text for steps whose fold opens automatically was captured as text, not every fold as a picture.
- Slow-network loading states (no throttling run); only the "map library blocked" error state was tested.
- Whether the 2026 satellite check's light-blue areas on the Classic map are "seen dry" or permanent water pixel by
  pixel — the point of F3 is that a reader cannot tell either.
