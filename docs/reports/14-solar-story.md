# Report 14: the story of Texas hail and wind risk (plan Stage T)

Built 2026-12-18 on branch `solar/story` (close-ups of two plants added the same day), after Stage J. Draft, awaiting Yuri's review. Plan:
`docs/plan-solar-page.md`, "One project and a story".

## What was built

- **Page** `site/solar/story/` (`index.html`, `story-text.html` with the words, `story.js`, `story.css`), on the shared
  engine `site/shared/scrolly/` (not edited). A dark title card (the question, the headline figure, the 250 plants as
  dots sized by value), then nine chapters over 15 steps, then "Where to go from here" with the three parts.
- **Numbers** `site/solar/data/story.json`, written by `python -m crc_lab.page_solar` (function `story`) from the same
  committed inputs as `results.json` plus `site/data/assets/curves.json`. Each block carries a `source` field; the
  page shows [P] for a figure whose block has none or whose value is missing. `--check` now compares both files and
  checks the story's four page files. Six new tests in `tests/test_page_solar.py`; the "types no figure" test also
  covers the story's three files.
- **Header and links**: "Story" after Results in the project's pages (`site/shared/site-header.js`); a link near the top
  of Results ("New to the project? A short story shows how to read it"); a line on the landing card under Analyse.
- **Checks**: `tools/smoke-solar-story.mjs`; `tools/smoke-solar.mjs` gained two checks (the header's four pages, the
  story link). `just solar-checks` runs the copy linter, the scroll QA and both smoke tests, like `mozambique-checks`.
  Neither smoke test is in `tools/ci.sh` (needs a browser and a server, as for `smoke-solar` before).
- Not built: the illustrated version (T-e), `sources.json` (no outside context, so no ledger; added 2026-12-19, see below).

## Chapters, stage and the figures shown

The page computes no figure. Arithmetic done in the generator, named here: the north's share of the loss
(`where.top_region_share` = region loss / state loss), the ratios of radar to report loss in the north
(`north.ratio_radar_to_reports`, `north.ratio_radar_to_corrected`), the placeholder share (wind + tornado shares),
and which plant, band and single measure are largest. The page's only arithmetic is layout (bar lengths, circle sizes,
axis ticks, the title card's projection) and the colour class of a plant against `plants.json`'s own breaks.

| Ch. | Step(s) | Stage | Figures (story.json field) | Goes to |
|---|---|---|---|---|
| title | – | dots of the plants | `headline.value` (composite, from report 13), `portfolio.plants` | – |
| 1 | value, loss | map: plants sized by value, then coloured by v1 hail loss | `portfolio.plants`, `portfolio.value_usd`, `portfolio.mw`, `lead.figures.0.value`, `answer.text`, `plants.breaks_musd` | – |
| 2 | lead | chart: three lead figures with their ranges | `lead.figures[*].value`, `.ranges[*].value` | Results |
| 3 | plant | map: the plant with the largest v1 loss, ringed | `pick.*` (name, county, mw, value_usd, v1_usd, v1_ratio, v1_100_usd, comp_usd) | Risk tab, `#tab=risk&plant=<id>` |
| 3 (close-ups, added 18 Dec at Yuri's request) | close-high, close-south | map at plant scale (about zoom 14 to 15): one plant's USPVDB array outline (yellow) over USGS The National Map aerial imagery; the plant circles hidden | `closeups.high.*`, `closeups.south.*` (name, county, band, mw, year, mount, glass, value_usd, v1_usd, v1_ratio, outline, rings, focus), `closeups.outline_tolerance_m` | Risk tab, `#tab=risk&plant=<id>` |
| 4 | north-reports, north-radar | map: the 146 northern plants coloured by report loss, then by radar loss (curve v0), same classes | `north.reports_eal_usd`, `.reports_corrected_eal_usd`, `.radar_v0_eal_usd`, `.ratio_*`, `.synthetic_years`, `.report_years` | Hail evidence tab |
| 5 | curve main, stow, glass | chart: damage curve v1; hail-size slider; stow chances; glass classes | `curves.plant`, `.d_mm`, `.stow_chances`, `.module_cost_share`, `.stow_tilt_deg` | Methods tab |
| 6 | bands, hazards | map: band boxes labelled with their loss; chart: loss by hazard and by region | `where.top_region_share`, `.top_band`, `.bands[*].eal_usd`, `.hazards[*]`, `.hail_share`, `.placeholder_share` | Results #where |
| 7 | measures | chart: break-even of the main measures at 15, 20, 30 years with sourced costs | `measures.rows[*].break_even_c_per_w_ac`, `.costs`, `.paying`, `.top_single`, `.rate` | Results #measures |
| 8 | past (ch8, ch8a) | panel naming the plants of the past storms, "reported, not modelled" (placeholder [P] until 2026-12-19) | none (ledger entries only) | – |
| 9 | standing, next | tags and their meanings; the inputs by tag; the next steps | `tags.meanings`, `standing`, `next.items` | Results #stand, #next, status note |

Values as built (data of 2026-12-18): composite $1,652.6 M a year; v1 hail $1,511.8 M; north from storm reports
$68.8 M, corrected $271.6 M, radar (v0) $621.9 M; largest plant Hornet Solar (TX), $37.9 M a year; 77% of the loss in
the north study area, band B1 the largest; hail 91%, wind and tornado 9.3% [P]; M2 and M4 cost less than their
break-even over 15 years; M4 has the highest single-measure break-even.

## Close-ups of two plants (added 2026-12-18, imagery changed the same day)

Two map steps after chapter 3 at Yuri's request ("a couple of zoomed in views of solar plants with panel outlines").

- **Imagery**: USDA NAIP through USGS The National Map, `USGSNAIPPlus` ImageServer, requested as a MapLibre raster
  source on `exportImage` (bbox in EPSG:3857, 256 px tiles, JPEG), credited "Imagery: USDA NAIP 2022 via USGS The
  National Map". The year comes from the service's catalogue: a query of its `Year` field at both chosen plants (and at
  Aktina) on 2026-12-18 returned 2022 for the primary image tiles (`m_3210260_nw_13_060_20220926` at 2W Permian,
  `m_3110355_se_13_060_20220518` at Taygete). The first version used `USGSImageryOnly`, which showed bare or graded
  ground at both plants then chosen. `exportImage` renders each tile on request, so the close-ups take several seconds
  to fill; a tile the service fails to render comes back without CORS headers (seen once in three smoke runs).
- **Which plants, by rule** (`CLOSEUP_RULES` in `page_solar.py`; both rules now require the plant to be online by
  2021, the year before the imagery, `CLOSEUP_ONLINE_BY`): (1) the largest expected hail loss a year (v1) among plants
  with a USPVDB array outline: 2W Permian Solar Project Hybrid (Andrews County, band B1, 420 MW, online 2021, $28.1 M a
  year, 5.1% of value); (2) the largest plant by capacity in a southern band (S1 to S3) with an outline: Taygete Energy
  Project LLC (Pecos County, band S1, 255 MW, online 2021, $11.6 M a year, 3.5% of value, 57 outlined parts). Chapter 3's
  own plant, Hornet Solar (TX), has no outline in `plants_detail.json` (65 of the 250 plants have none).
- **Outlines** are copied from `site/data/assets/plants_detail.json` (USPVDB, simplified in `risk_layer.py` by
  `OUTLINE_TOLERANCE_DEG`, shown as about 40 m). The view frames the largest outlined part.
- **What the imagery shows (read from screenshots at 1440 and 390 px):** at 2W Permian, dark blocks of panel rows fill the
  outlines, with access roads between them, at both widths. At Taygete, the rows show as fine light lines on pale
  ground inside the outlines: clear at 1440 px, faint at 390 px and 320 px. The captions say what is seen and nothing more.
- Checks: smoke checks for the outline over the imagery, plants hidden, tiles loaded (waiting up to 60 s), the plant's
  centre in the top half at 390 px, the links, the NAIP source and its credit; the test
  `test_story_closeups_follow_their_rules` applies both rules with the year limit.

## Texas border and a second placeholder (added 2026-12-18)

- Chapter 6's band map draws the state border: the hail page's `site/data/texas.geojson` (TIGER cartographic boundary),
  simplified again in the generator (`texas_border`, 0.03 degrees, parts under 0.01 square degrees dropped) to two rings
  and 263 points in `story.json` (`border`). Test `test_story_border_is_the_hail_pages_texas`.
- Chapter 8 has a second card, "Other asset types" [P], after "Past storms": the study covers utility-scale solar plants
  only, and other assets (industrial plants, car dealerships, real estate including large managed communities) are not
  studied yet. No numbers and no outside facts. Replaced the next day by the cards below.

## Other asset types: the first outside context (added 2026-12-19)

At Yuri's request, chapter 8's "Other asset types" gives the evidence that makes other assets candidates, from the
research of 18 December (`docs/research/deep-research/tx-reference-assets-2026-12-18.md`), using only the statements
tagged [S] in the "Usable in the story" list of `docs/research/tx-reference-assets-checked.md`. The cards keep [P]:
these assets are not modelled. "Past storms" (ch8) is unchanged.

- **Ledger** `site/solar/story/sources.json` (format of the skill's `references/context-ledger.md`): 10 entries, one
  per fact, all checked `S`, each with the original URL and `checked_in` pointing to the checked note: D1, D2, D3,
  D4a, D4b (dealerships), C1, C2, C3 (Wylie), P1, P1N (Sanger roof, and NOAA's wind cause). Page titles were read from
  the pages on 2026-12-19; the CBS page's title did not load, so its title is taken from the address (said in its notes).
- **Two cards** instead of one, because one card was 106% of the screen at 390 px and 142% at 320 px: ch8b
  (dealerships) and ch8c (communities, large plants, what comes next, worded after the plan's "Beyond solar" order).
  Each sentence of outside context is a `<span data-src>` with its ledger ids; each card lists its sources under
  "Sources" (filled by `story.js` from the ledger). The stage shows a [P] panel naming the three asset kinds.
- Left out, as the checked note says: Manheim's 17,000 cars (lead), the eight-to-one split of vehicles and building
  (the project's own arithmetic), Woodbridge and Birmingham Farms as damaged (not confirmed), the NWS's $300M+ (lead),
  event 511635 as the Denton 4.25 in hail (contradicted). The Subaru dollar figures carry no month (the note's date
  conflict). No map: the cards show no places.
- Checks: `test_story_context_comes_from_checked_ledger_entries` (every id resolves, every entry `S`, every number in
  a context sentence is in its entries' claim or value); the typed-figure test skips context spans; three smoke checks
  (each `data-src` id resolves to an `S` entry, all sit in the two asset cards, the cards list the 10 sources).

## Past storms: checked facts (added 2026-12-19)

Chapter 8 "Past storms" is no longer a placeholder. It is built only from statements tagged [S] in
`docs/research/solar-story-context-checked.md` (the Claude Research report of 18 December, checked at its sources).

- **Ledger**: 17 new entries in `site/solar/story/sources.json`, ids as in the checked note: M1, M2, M3, M4a, M4b, M4c
  (Midway, May 2019), F1, F2, F4 (Fighting Jays, 15-16 March 2024), O1, O2, O3 (Old 300, Cutlass I and II), N1, N2, N3, N4
  (Texas Solar Nova, 5 June 2025), K1 (kWh Analytics, hail 6% of loss incidents, 73% of losses). Page titles read from
  the pages on 2026-12-19; the three PDFs' titles are taken from the file or report name (said in their notes).
- **Two cards** (ch8, ch8a), both on the stage view `past`, which now names the plants instead of showing [P]. The
  kicker carries a tag "reported, not modelled" (title: not modelled by this project), and the second card says the
  losses are not part of the study's model results; each card lists its sources.
- Midway's loss is given as the range of the reported figures ($70 to $85 million), as the note asks; its capacity is
  the EIA 182 MW. Nova's damage is "fewer than 200 modules", attributed to the owner and the tracker maker.
- Left out: [L] and unconfirmed statements (685,000 modules, the $50M sub-limit, 1,097,778 modules, the 52% of the US,
  EF-2, Pioneer Solar, 17 GW); GCube's $58.4 million average; the 5-inch hail near Lubbock (not at the plants). Also
  left out for card height: F3 (local TV, "thousands of panels"), GCube's 54% and 1.4%, broker premiums, test
  standards and the wind cases (Lake Placid, Old 300's gusts). A first version was 81% of the screen at 320 px.
- Checks: the smoke test now expects ledger ids in the four chapter 8 cards, four source lists, and "Past storms"
  without [P] but tagged not modelled; `test_story_context_comes_from_checked_ledger_entries` covers the new spans.

## [P] still visible

- "Other asset types" (ch8b, ch8c), until other assets are modelled; their facts are sourced. "Past storms" (ch8,
  ch8a) carries no [P] since 2026-12-19: its facts are sourced and it is tagged "reported, not modelled".
- Tags carried over from the data: the composite headline [P] (wind and tornado curves), module cost share [P], stow
  tilt [P], band edges [P], wind and tornado [P] in chapter 6, the placeholder inputs listed in chapter 9.
- No figure on the page shows [P] for a missing field (the smoke test checks all 39 `data-n` are filled).

## QA

- Copy linter (`check-copy.mjs`): clean on the three story files.
- `qa-scrolly.mjs` (20 screenshots per width since the two asset cards: 19 steps and the chart): 1440 x 1000, 390 x 844 and 320 x 780 each with
  no sideways scroll, no console errors, every card fits (the first run failed at 320 px on chapter 1's second card,
  605 px; shortened).
- `tools/smoke-solar-story.mjs`: 52 checks passed (48 before the asset cards, 47 before the NAIP change, 39 before the close-ups), map and imagery loaded, 0 imagery tile errors in the last run. `tools/smoke-solar.mjs`: 19 checks passed.
- Checked only by reading screenshots: the map framing and colours of each map step, legibility of the band labels,
  the curve and bar charts at each width, the title card at 1440 and 390. Fixed from them: a class clash that
  stacked the measure labels, chart labels too small on phones (the curve is now drawn at the box's width), the
  map's zoom buttons over the charts, a heading that claimed more than the data show (chapter 9).
- Not verified: the story against the live site (not pushed); screen readers; the "Try this" actions on the hail page
  beyond the link landing (the plant address is checked by `tools/smoke.mjs`).

## Open questions for Yuri

- T-e: an illustrated version, as for Mozambique, after this review.
- Chapter 8: past storms built 2026-12-19 from the checked note; whether to add the wind cases or GCube's shares in a
  third card.
- Chapter 3 picks the plant with the largest v1 hail loss; another rule (largest value, a named plant) is a one-line
  change in the generator.
