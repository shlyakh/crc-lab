# Plan: a results page for the Texas hail and wind study

Date: 2026-12-18 · draft for Yuri · branch `solar/page` (worktree `wt-texas`)

## Why

The site's "Texas hail risk" page still reads like the first version (storm reports, v0, data sources). The work
of plan v2 (radar hail, wind and tornado, hail curve v1, components, measures, statewide, the night check; reports
7-13) shows only inside its Risk and Methods tabs. Results need to be shared soon. A new project page shows what the
study found, how far it has come and what a next version (V2 of the page's own study: "what could be done next")
would add.

## Proposed shape

A new project in the site header, `data-project="solar"`, at `site/solar/`. Working title
**"Texas solar storm risk"** (decision P-a).

| Page | Layer (design guide §1) | Holds |
| --- | --- | --- |
| P1 `site/solar/` "Results" | Analyse, lead with the answer | the question; the answer in one line; three figures (expected annual loss statewide, composite, avoided by the best measure); one chart (loss by region or band); the measures with break-even; ranges beside the figures (v0 comparison, night check R13); a "What was done" timeline, one row per stage with its one result and a link to its report; "Where we stand" (what is solid, what is placeholder); "What could come next" (V2 list) |
| P2 `site/solar/plant/` "A plant" (later) | Analyse | pick a plant: loss by component and hazard, the measures' break-even for that plant, the plant's hail curve |
| Method | – | no new page: links to the hail page's Methods tab, reports 7-13 and `docs/algorithms.md` |

The existing "Texas hail risk" page stays as the map and evidence page (decision P-c).

## Data

A generator `crc_lab.page_solar` writes `site/solar/data/results.json` from the committed report data files
(`docs/reports/10..13-*.data.json`, `9-joint-hail-wind.data.json`, `8-radar-hail-texas.data.json`) and
`site/data/assets/plants.json`. It reads nothing under `data/`, so the page builds on any clone (another computer,
CI). The page types no number. Registered in `check_site`, `just regen`, offline tests and a smoke test
(design guide §4, §6).

## Steps

| Step | What | Done when |
| --- | --- | --- |
| P1 | Results page, generator, header entry, landing card | page at 1440 and 390, CI, smoke test |
| P2 | Plant page | after Yuri's review of P1 |
| P3 | Relabel the hail page's card and header text so the two projects read as one study: evidence and map vs results | after P1 |

## Status (2026-12-18)

P1 built (commit on `solar/page`, not on main): page, generator `crc_lab.page_solar` (`--check` in `tools/ci.sh`),
`tests/test_page_solar.py`, `tools/smoke-solar.mjs` (17/17). CI passes. **Settled 2026-12-18:** the hail page's smoke test passes once its two hard-coded project lists include the new project. Originally: re-run
`node tools/smoke.mjs` for the hail page on a stable network. On 18 Dec it failed both with and without this branch's
`site-header.js` change, while the CDN dropped connections, so it was not settled whether the header's link fix
(links keep their fragment) breaks a hail-page check. Then Yuri's review of P1 and of P-a..P-e.

**Stage T built 2026-12-18, awaiting review** (branch `solar/story`, not pushed): `site/solar/story/` with nine chapters
over 15 steps, figures from `site/solar/data/story.json` (`crc_lab.page_solar`, checked by `--check` and six new tests),
"Story" in the header after Results, linked from Results and the landing card; chapter 8 "Past storms" is a placeholder [P]. QA at 1440, 390 and 320 px passes; `tools/smoke-solar-story.mjs` passes. Report:
`docs/reports/14-solar-story.md`. Open: T-e (illustrated version) and the research prompt for chapter 8. Added the same day at Yuri's request: two
close-ups after chapter 3 (array outline over USDA NAIP 2022 imagery via USGS The National Map; 2W Permian and Taygete,
by rules in the generator that require a plant online by 2021; panel rows are visible at both, faint at Taygete on
phones), the Texas border on chapter 6's band map, and a second chapter 8 placeholder "Other asset types" [P], report 14
§"Close-ups" and §"Texas border". 2026-12-19: "Other asset types" became two cards (ch8b, ch8c, still [P]: not modelled)
with the first outside context, ten [S] facts from `docs/research/tx-reference-assets-checked.md` in the ledger
`site/solar/story/sources.json` (dealerships, Wylie 2016, the Sanger roof as wind), ending on the order proposed in
"Beyond solar"; report 14 §"Other asset types". 2026-12-19: "Past storms" built from checked facts as two cards (ch8,
ch8a): Midway 2019, Fighting Jays and its stowed neighbours 2024, Texas Solar Nova 2025, and kWh Analytics' 6% of
incidents against 73% of losses, each a ledger entry from the [S] statements of
`docs/research/solar-story-context-checked.md`; tagged "reported, not modelled" instead of [P]; report 14 §"Past storms".

## Plant positions off a wrong EIA position (added 2026-12-20 at Yuri's request; code built, rebuild pending)

Yuri, 2026-12-20: "EIA position is known to be wrong sometimes. In those cases ... update our position to be in the
center of the solar fields and gather statistics around that point. We could still show 'incorrect' EIA position."

Check of the same day (EIA position against the plant's own outline, all 209 plants with one): the 185 USPVDB plants
all have their EIA position inside the outline; 18 OSM plants have it outside, 5 by more than 2 km, 2 by more than
5 km (Parliament 24 km, Delilah 20 km); next Rockhound A and C (2.6 km) and Sequoia 1 (2.3 km).

| # | Decision | Chosen |
| --- | --- | --- |
| E-a | Which plants | Delilah and Parliament only: no USPVDB polygon, OSM outline more than 5 km off and in the county EIA lists (Yuri, 2026-12-20) |
| E-b | Samson | left at its EIA position (EIA's county and city disagree; no imagery check) |
| E-c | New position | centroid of the outline, or the outline's point nearest to it when the centroid is outside (Parliament) |
| E-d | Map | dot at the new position; EIA position as a hollow ring joined to the dot; panel text says which is used |
| E-e | Rebuild | from the caches on this Mac, later (Yuri, 2026-12-20); until then the code waits on branch `solar/eia-positions` |

Built on the branch: `src/crc_lab/assets/positions.py` and `reference/position_corrections.json` (`--write`), applied
in the asset build after the USPVDB join; `eia_longitude`/`eia_latitude` kept in the asset table; `risk_layer` writes
`eia_position` in `plants_detail.json` for a moved plant; `osm_outlines` keeps measuring offsets from the EIA position;
the Risk tab draws the ring and link; `tests/test_positions.py`.

To finish: rebuild from caches in the order of `docs/briefs/status-2026-12-18.md` (keep the machine awake), check that
only Delilah and Parliament change (every other plant's figures equal, totals moved by their difference), smoke test,
a short report (16), merge to `main` on Yuri's yes.

## Beyond solar (added 2026-12-18 at Yuri's request; not started)

The hazard side (radar hail event sets statewide, gust and tornado curves) does not depend on the asset. New asset
classes need their own asset table, value and damage curves. Candidates:

| Asset class | What exists | What it needs |
| --- | --- | --- |
| Real estate: buildings | Fort Bend County building sources compared (NSI against USA Structures, report `4-real-estate-fort-bend.md`); building curves v0 (Swiss claims, roof) shown on Methods only; Track B of `docs/plan-radar-loss-and-buildings.md` (county asset table, hail at a building per H3 cell, loss as a range) | v1-style radar hail at buildings; wind curves for roofs; a county first, then metro areas |
| Large managed communities (master-planned communities, apartment portfolios) | Research report `docs/research/deep-research/tx-reference-assets-2026-12-18.md` (18 Dec, leads until checked in `docs/research/tx-reference-assets-checked.md`): documented hail damage at city level only (Wylie, 11 April 2016); candidates, not confirmed as damaged by any source opened: Woodbridge (Sachse/Wylie), Birmingham Farms (Wylie), Light Farms and Mustang Lakes (Celina, May 2024); no institutional apartment community of 200+ units with documented hail damage found (Chisholm Place, Plano, 2016, provisional) | community boundaries and home counts (HOA documents, county appraisal districts); NOAA Storm Events distance check per event; then the building path above per community |
| Car dealerships (new, 18 Dec) | Same report: the only asset type with asset-specific hail evidence in North Texas: named stores in Plano and McKinney (2016, 2017) with vehicle counts or dollar losses, confirmed at the source; the Manheim Dallas auction (April 2026) only in part (about 800 uncovered cars and $3 M at one wholesaler; 17,000 cars a lead); one case splits vehicles against the building | an asset model of two parts: vehicles on the lot (high value, fully exposed, insured as inventory) and the building; addresses and lot areas; a vehicle hail damage curve (research); the 2016 and 2017 Plano Parkway storms as a test of radar swath against point |
| Large plants other than solar (manufacturing, distribution centres; wind farms, gas plants, substations, battery storage) | Same report: candidates Peterbilt Denton, Walmart distribution centre Sanger, Texas Instruments Sherman, a Caterpillar plant in Grayson County, Madix Terrell; wind damage reported (Sanger roof 2025, Sherman tornado 2025), no asset-specific hail case; EIA plant list already read for solar (PUDL); substations as components in the flood lab | a NOAA 5 km distance check per plant; roof area and value (county appraisal); roof hail and wind curves; for power plants, damage curves per type and a research run |

Order to propose: buildings in one county first (data in hand); with the research of 18 December, car dealerships are
the best-evidenced new class (a reference set of 17 assets is proposed in §3 of the report: 7 dealerships, 5 communities,
5 plants), then communities and plants after the NOAA distance check. Each would be its own stage with a plan and decisions; the results page would grow one section per class.

## One project and a story (added 2026-12-18 at Yuri's request; J and T built, awaiting review)

Yuri decided on 2026-12-18 to make the results page and the old "Texas hail risk" page one project, and to add a
short story like the Mozambique one (`site/mozambique/story/`). He named the project "hail and wind risk" the same
day; this plan writes it "Texas hail and wind risk", in line with the other project names (P-a2).

### Stage J: one project (small)

| Part | Address | Was |
|---|---|---|
| Results (Analyse) | `site/solar/` (address kept) | "Texas solar storm risk" |
| Story | `site/solar/story/` (new, Stage T) | – |
| Map and evidence | `site/hail/` (address kept; tabs Risk and Hail evidence) | "Texas hail risk" |
| Methods | `site/hail/#tab=methods` | Methods tab of "Texas hail risk" |

Changes: one `PROJECTS` entry in `site/shared/site-header.js` (the `hail` entry goes; the hail page marks the
project as current), one landing card in `site/index.html` instead of two, `TITLE` in `page_solar.py`, the hail
page's title and intro say it is part of the project, the two smoke tests that list projects and cards, AGENTS.md
and the design guide. No numbers and no content move. Old addresses keep working.

### Stage T: the story

Yuri, 2026-12-18: the story teaches a reader how to use the rest of the project; no historic storms yet, a placeholder
chapter instead. Built with the skill `.claude/skills/scrolly-data-story/`: a pinned stage (map or chart) with step cards.

- **Question (title card):** what do hail and wind cost Texas solar plants, and how do you read the answer here?
- **Reader:** someone outside the project (P-b) who will go on to use Results, Map and evidence, and Methods.
- **Numbers:** only from a new `site/solar/data/story.json` written by `page_solar.py` from the committed report
  data, `plants.json` and `curves.json`. The page formats; it never computes.
- **Chapters** (each teaches one part, changes what the stage shows, and ends with a link to that part):

| # | Teaches | Stage | Data | Goes to |
|---|---|---|---|---|
| 1 | The question and the one-line answer | the 250 plants sized by value, then coloured by expected loss | plants.json, lead | – |
| 2 | Reading the lead figures and their ranges (v0, the night check) | bar chart of the three lead figures with their ranges | lead | Results |
| 3 | Finding a plant and reading its panel | the map, one plant picked and its loss shown | plants.json | Map and evidence, Risk tab |
| 4 | Why radar and not storm reports | the northern study area: loss from reports, then from radar (curve v0) | report 7–10 data | Hail evidence tab |
| 5 | How a storm becomes a loss | the v1 damage curves; scrub hail size, switch glass and stow | curves.json v1 | Methods tab |
| 6 | Where the loss sits and which part is a placeholder | bands outlined with their loss; the share by hazard with [P] marked | bands, hazards | Results |
| 7 | Reading a break-even cost | break-even of the measures over 15, 20 and 30 years at 7% | measures | Results, measures |
| 8 | Past storms (reported, not modelled; built 2026-12-19) | two cards of checked facts about storms at plants in the study; a panel naming the plants | sources.json (M, F, O, N, K entries) | – |
| 9 | What the tags mean and what comes next | [S] [L] [I] [P] [D]; the next steps | tags, next | Results, status note |

### Decisions for Yuri (J and T)

| ID | Question | Proposal |
|---|---|---|
| P-a2 | Project name | "Texas hail and wind risk" (his words "hail and wind risk", with "Texas" like the other projects); the address `/solar/` stays |
| J-a | Order | J first (one commit, small), then T; J built 2026-12-18 on branch `solar/story` |
| T-a | Chapters | the nine above (agreed in direction by Yuri 2026-12-18: teach the project, placeholder for history) |
| T-b (Yuri, 2026-12-18) | Outside context | none now; chapter 8 is a placeholder [P]; a research prompt later. 2026-12-19: built from checked facts: chapter 8 "Past storms" from the [S] statements of `docs/research/solar-story-context-checked.md` (ledger `site/solar/story/sources.json`), said on the page to be no part of the model results |
| T-c | Story data | `story.json` from `page_solar.py`, checked by `--check` and tests like `results.json` |
| T-d | Plant map data | the plants' positions and v1 loss from `site/data/assets/plants.json` (already committed) |
| T-e (Yuri, 2026-12-18) | Illustrated version | not built |
| T-f | Disk | 3.3 GB free on 18 Dec; the story adds a few MB; stills for T-e under 1 MB |

## Decisions for Yuri

| ID | Question | Proposed |
| --- | --- | --- |
| P-a (agreed 2026-12-18, Yuri) | Name | "Texas solar storm risk" (short, says asset and hazards); alternatives "Hail and wind risk to Texas solar", "Texas solar: hail and wind" |
| P-b | Audience of P1 | someone outside the project who reads one page: a client, a colleague, the CRC team; technical terms explained once |
| P-c | The old page | keep "Texas hail risk" as the map and evidence page, linked from P1; no content moved in P1 |
| P-d | Figures in the lead | v1 statewide expected annual loss, the composite, and the avoided loss of all four measures together; the night-check mix and v0 shown as ranges under them |
| P-e | "What could come next" | the weakest links of the pause note: wind and tornado damage curves (research first), hurricane wind for coastal plants, a southern size conversion, band edges and stow inputs [P], phone layout; plus the plant page (P2) |
