# Chókwè forward-looking flood: CRC Open first, then CDT Express (trial plan)

Status: reviewed and revised 20 Dec 2026 from the owner's draft of the same day (`mozambique_forward_crcopen_cdt_plan.md`,
written for Claude Code). The owner's answers of 20 Dec are under "Decisions". Branch `flood/forward-trial`.
Stack: crc-sdk 1.3.0, crc-framework 1.3.0 (the pins on `main`).

## Goal

Find out, with evidence, what CRC Open and CDT Express can say about how river flood risk at Chókwè changes in the
future, and how far each can carry the Mozambique work. This is a short trial, not the forward-looking layer itself.
It comes before stage M14 of `mozambique_implementation_plan.md` (climate storylines by change factors on the lab's
own model): the trial's verdict says whether M14's research on other sources is still needed.

**Today (part A, 1 to 2 hours):** a notebook that shows what CRC Open gives at Chókwè for
river flood and heavy rain, beside the JRC present-day maps. **Later (part B):** the paired loss run, CDT Express and
the findings note.

## Decisions (owner, 20 Dec 2026)

| # | Question | Answer |
| --- | --- | --- |
| T-a | What is shown today | A notebook (`docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb`), committed with its outputs |
| T-b | Scope today | Inventory, metadata, the test of change between windows, return levels at test points, and the JRC present-day comparison |
| T-c | Variables | `crc:rflood` and `crc:rx1day`. Proposed addition, cheap: `crc:rx5day` (five-day rain is closer to a river flood driver); dropped on the owner's word |
| T-d | Where | Branch `flood/forward-trial`, pushed to GitHub as a backup; not merged, the site does not change |
| T-e | Readers | Written so that a reader can check it: exact calls, release id and checksum stated; ends with questions for RiskThinking, the publisher of CRC Open. No audience is named (requirements NFR-6, kept by the owner on 22 Dec 2026) |
| T-f | Test points | Picked by the assistant from the repo's data and shown on a map in the notebook for correction |
| T-g | If river flood does not change between windows | Report it with the numbers and continue with rain |
| T-h | CDT Express | The owner will add the key; no CDT call today |

## What the review found (before any run)

1. **CRC Open already says what `rflood` is.** Its own label, read on 20 Dec 2026 for the Chókwè box (release
   `ssp585-global-2026-11-30-dataset2-v1`): "River flood depth; depth capped at zero before fitting and on evaluation.
   Curves connect WRI return-period depths across models, so their quantiles are annual return levels.
   Scenario-compatible SSP585-labelled curves; not independently fitted SSP585 projections." So the draft's key check
   (projected or relabelled) starts from a stated answer. The trial's job is to show what that means in numbers at
   Chókwè: do the depths differ between windows, by how much, and what do "WRI" and "across models" stand for. The
   third outcome the draft did not list is likely: *taken from another model's projections (WRI Aqueduct), not fitted
   by CRC*.
2. **`rflood` lists 16 series for the box; every other variable lists 14.** Record which windows these are; ask why.
3. **Flood ids.** `crc:rflood`, `crc:rx1day` and `crc:rx5day` are listed for the box. `crc:cflood` and `crc:inundation`
   are checked in step A1 and recorded as present or absent.
4. **No historical baseline in CRC Open.** The earliest window is 2021 to 2030, so every change is a change inside
   SSP5-8.5, as the draft says. A change from historical climate needs CDT Express or another source.
5. **Cell size.** The draft says H3 resolution 5 (about 250 km²); the lab's Texas files from the same release are
   written at resolution 7. Step A1 reads the resolution from the data and the notebook states it.
6. **The present-day reference is the JRC maps, not GloFAS itself.** `JRC` in crc-sdk reads JRC global river flood
   maps 2.1.2, which are built on GloFAS v4.0; stage M1 checked this read at Chókwè. The notebook names them so. The
   JRC cache is not on this Mac: the box is read again (minutes for a box this size; the whole country took hours).
7. **Time.** The draft's 8 hours covered stages 1 to 3. Part A below is the 1 to 2 hour cut: its stage 1 and a
   reduced stage 2. The loss run (stage 3) and CDT (stage 4) are part B.
8. **Repo rules that apply.** No number is typed: the notebook prints what a small module computes
   (`src/flood_lab/mozambique/forward_trial.py`, with tests). Placeholders are labelled [P]. CRC Open is CC BY-NC 4.0:
   every figure and table carries "CRC Open, SSP5-8.5, release id" and the attribution. Paths follow the repo: cache
   under `data/cache/flood/mozambique/forward/` (git-ignored), test points in `src/flood_lab/mozambique/reference/`.
9. **The M14 research prompt** (`docs/research/mozambique-climate-storylines-research-prompts.md`, branch
   `flood/m14-research`) is parked until this trial's verdict.

## Ground rules (kept from the draft)

- Open data in the pipeline, commercial as benchmark, except CDT Express, which is approved for use inside this
  project's pipeline. Before any CDT output is committed, check the CDT Express terms; until then raw pulls stay in a
  git-ignored cache and only derived tables and figures are committed, with attribution.
- Every CRC Open number is labelled "SSP5-8.5" and carries the release id and sha256.
- **Stop and report, do not work around**, if `data.riskthinking.ai` is unreachable, `crc:rflood` is missing, or (part
  B) no CDT key is available. No other variable is called river flood.
- Exact ids and enums (`CRCOpen.Scenario.SSP585`, variable ids from `inspect()`).

## Study area

- Box: `Bounds(west=32.6, south=-24.9, east=33.4, north=-24.3)`; Chókwè town about 33.01° E, 24.53° S.
- Test points (`reference/chokwe_test_points.csv`: `asset_id, longitude, latitude, kind, picked_from`): the town
  centre; four points on the Limpopo channel through the district, from the M5 channel line; two in the irrigation
  scheme; one upland control away from the river. Each row says where it was picked from.

## Part A: today (time box 1:45)

| Step | Work | Minutes | Output |
| --- | --- | --- | --- |
| A0 | Module skeleton, test points with a map, cache folder | 10 | `forward_trial.py`, `chokwe_test_points.csv` |
| A1 | Inventory: `CRCOpen().select(area=box).inspect()`; every series (variable, scenario, window, unit, release, sha256); which flood-like ids exist; listed count against the advertised 63; the H3 resolution | 15 | `chokwe_crcopen_inventory.csv`, inventory table |
| A2 | Metadata of `rflood`, `rx1day`, `rx5day`: probability meaning, window, ensemble, unit, provenance, the return-period support | 10 | metadata table, quoted |
| A3 | **Change between windows:** read the three variables over the box, every window; per cell, return levels at 2, 5, 10, 25, 50, 100, 250, 500 years; per variable, the share of cells with any change and the largest relative change of the 100-year level; how many cells are dry in every window | 20 | table and one figure (100-year level by window, one line per cell) |
| A4 | Return levels at the test points, every window, with failure codes and out-of-support warnings kept | 10 | `chokwe_return_levels.parquet` (source, variable, window, point or cell, return period, value) |
| A5 | JRC present-day: read the box through `JRC`, evaluate the same points, and aggregate the JRC pixels to the CRC Open cells (maximum, mean of wet pixels, wet share) so the comparison is like for like | 20 | comparison table; figure: return-period curves at Chókwè town, one line per window plus JRC |
| A6 | Notebook text: what each figure can and cannot show (inside SSP5-8.5 only; JRC against CRC Open differs in source, cell size and method, so it is not a climate signal); the verdict per variable; questions for RiskThinking | 15 | the notebook, run top to bottom |
| A7 | Tests, lint, commit with explicit paths, push the branch | 5 | branch on GitHub |

**Order if time runs short:** A1 to A4 are the core. A5 is cut first (the notebook then says the JRC comparison is
pending), then `rx5day`.

**Tests** (`tests/flood/test_mozambique_forward_trial.py`, offline, on synthetic curves): the change-between-windows
function reports no change for identical curves and the right share and size for changed ones; the aggregation of
pixels to cells matches a hand-computed case; the test points file has the kinds the plan lists.

**Verdict wording per variable**, from A2 and A3 together:

| Verdict | When |
| --- | --- |
| Projected | levels differ between windows, and the metadata says the curves are fitted per window from climate model output |
| Taken from another model's projections | levels differ between windows, and the metadata points to an outside product (WRI for `rflood`) |
| Same in every window | levels identical or nearly so |
| Unclear | anything else; becomes a question for RiskThinking |

**Questions for RiskThinking, drafted before the run and updated by it:** how `rflood` is made from the WRI depths
(which WRI release, which models, how years map to windows, what "connect across models" does); why it has 16
series; whether lower pathways or a historical baseline exist or are planned; the cell resolution and how a depth for
a cell of that size should be read at a town; whether `cflood` and `inundation` exist for Mozambique.

## Examples reused from the crc-docs notebooks (owner, 20 Dec 2026)

The notebook follows the published examples where one exists, and says so in a comment on each cell that does.
Read from `../upstream/crc-docs` at `db5aa98` (16 Dec 2026), cloned on this Mac on 20 Dec.

| Step | Example | What is taken from it | What differs here |
| --- | --- | --- | --- |
| A0 | `notebooks/sources/crc_open_hazards.ipynb`, cells 2 and 6 | the setup (`Runtime(cache=Cache.reuse(...))`, plotly defaults), sites as an `Assets` table with `asset_id`, `longitude`, `latitude`, the `Bounds` box | the cache path; the Chókwè points come from a file with a `kind` column |
| A1 | same, cell 4 ("Discover what the release offers") | `release.inspect(runtime=...).series` turned into an inventory table and grouped by variable and scenario | `select(area=box)` first; release id, sha256 and the H3 resolution added; saved as CSV |
| A2 | same, cell 13 ("Provenance and reuse") | `evaluation.metadata.source`: release id, sha256, licence, attribution | the variable's label and probability meaning are quoted beside it |
| A3 | `notebooks/how_hard_will_it_rain.ipynb`, cells 11 to 15 ("Ask CRC Open") | one curve per period from `source.evaluate(...).return_periods(...)`, periods labelled from `inspect()`; the figure with one thin line per period; the spread between periods by return period | every cell of the box and not one city; the test is "does it change at all", per variable; `rflood` beside rain |
| A4 | `crc_open_hazards.ipynb`, cells 8 and 11 | `select(periods=...).evaluate(Assets(...)).return_periods(...).read()`; `report.counts.matched_assets` and the count of `failure` rows; the pivot by window; the 100-year level in every window as a line chart | all windows; eight return periods; the result is saved as parquet |
| A5 | `notebooks/sources/jrc_global_flood_hazard.ipynb`, cells 4 and 6 | `JRC(product=JRC.Product.GLOFAS).select(area=...)`, `write(...)`, published return periods read from the curve knots, every pixel queried at chosen return periods with its failures counted | the Chókwè box; the same test points evaluated |
| A5, cells | `notebooks/sources/flood_risk_by_province.ipynb`, cells 3 and 7 | pixels aggregated to H3 cells (`depth_by_cell`) and the hexagon map (`Choroplethmap` over `h3.cell_to_boundary`) | the resolution is CRC Open's; maximum, mean of wet pixels and wet share per cell, and two maps side by side (JRC aggregated, CRC Open) |
| B2 | `how_hard_will_it_rain.ipynb`, cells 20 and 21 ("Ask CDT") | the CDT call: `velo_sdk.api.APIClient`, `/v4/climate/metrics/exposure` with `risk_factor`, `pathway` (`historic`, `ssp126`, `ssp245`, `ssp585`), `horizon`, `return_periods`; the key from `RISKTHINKING_API_KEY` | the river flood risk factor (its exact name is checked first); the points and horizons of this plan |

Not reused: `cmip6_rx1day_projection.ipynb` and `era5_historical_baseline.ipynb` (other sources; candidates for a rain
baseline if the owner asks for one).

## Part A2: a small page for the Chókwè area (owner, 20 Dec 2026)

Asked for after the notebook: show how the once-in-100-years map changes every 10 years, and show the H3 cells the
projections are stored on.

- Page `site/mozambique/forward/` (`index.html`, `forward.js`, `forward.css`), data `data/forward.json` from
  `python -m flood_lab.mozambique.page_forward` (`just flood-mozambique-forward-page`), which reads the trial's cache.
- Each hexagon is one CRC Open cell as stored: river flood at H3 resolution 7, rain at resolution 5. A period slider
  stops every 10 years (every period on request); cells are coloured by level or by change since the first period;
  the JRC present-day map can be shown per cell or as its 90 m image underneath; a click gives a cell's series.
- Published as a draft for review at the owner's word (20 Dec 2026): in the site header as "Future climate (trial)",
  checked by `check_site.forward_faults` (files exist, the two data files agree on the cells), marked `noindex`.
  Not in `just regen`: both data files need the trial's cache. Tests `tests/flood/test_mozambique_page_forward.py`;
  smoke test `node tools/smoke-mozambique-forward.mjs <out> <url>`.

## B1 as run (20 Dec 2026)

`python -m flood_lab.risk.forward_loss` (`just flood-mozambique-forward-loss`) writes
`site/mozambique/forward/data/loss.json`; the page shows it as a section below the map and as a fifth map layer.
Differences from the B1 text below, and why:

- River flood has single years, not windows: the first year (2025) is the baseline, and each of 2030, 2040 ... 2100
  is paired with it.
- The book is one placeholder building [P] per river flood cell (429 of 485 cells), not the eight test points, so
  the loss can be mapped on the same cells as the hazard. 45 cells are left out because their curve gives no depth
  at some probability in some year, 11 because `LossRun` refused them ("completion cannot replace an already
  supplied endpoint").
- The damage curve is crc-framework's built-in inundation model (Africa, residential). The lab sets no damage number.
- `AnnualLossSpec` defaults: 20,000 trials, seed 20261027; two more seeds for 2025, 2050 and 2100.
- The curves give infinity at probability 1 for some cells, so the grid stops at 0.999 with
  `TailCompletion(lower=0, upper=1)`.

Scale, measured the same day: the whole country's `crc:rflood` (26,219 cells in the bounding box) reads in about
13 s and evaluates in about 10 s. `LossRun` has a work limit: 2,000 buildings at 20,000 trials ran in about 2 s;
8,000 buildings were refused ("estimated simulation work 48087945999 exceeds work_limit=10000000000").

## Whole country and findings note, as run (20 Dec 2026)

Asked for by the owner for the same day: the country's map, the country's loss, the findings note (B3); H3 cell data
goes on the engineering display (the Explorer), not on a page of its own.

- `python -m flood_lab.mozambique.forward_country` (`just flood-mozambique-forward-country`) reads the three
  variables for the country's bounding box and writes `site/mozambique/forward/data/country.json`: the
  once-in-100-years level per cell and period, for the cells whose centre is in a province.
- `python -m flood_lab.risk.forward_loss_country` (`just flood-mozambique-forward-country-loss`, about 35 minutes)
  runs the B1 loss run province by province on the same placeholder book and writes `country_loss.json`. crc-sdk
  refuses a run over its work limit or its memory limit ("estimated simulation memory 711110800 bytes exceeds
  memory_limit=536870912"), so a refused book is split in two by latitude until every piece runs. Average-year
  losses and their paired change add up over pieces; once-in-N-years losses are given only for a province that ran
  as one piece, and not for the country.
- The Explorer shows both files as the dataset group "Future climate (trial)" (river flood, wettest day, wettest
  5 days, average yearly loss), one hexagon per CRC Open cell, with a period slider and colouring by level or by
  change; the Here tab names the cell under a point. The files load when a dataset is first switched on.
  Smoke test `node tools/smoke-mozambique-future.mjs <out> <url>`; tests
  `tests/flood/test_mozambique_forward_country.py`.
- B3: `python -m flood_lab.mozambique.forward_findings` (`just flood-mozambique-forward-findings`) writes
  `docs/flood/mozambique_forward_trial_findings.md` from the trial's records; its figures are screenshots from the
  two smoke tests, copied to `docs/flood/figures/forward-trial/`. Not done: B2 (CDT Express), and a data card for
  CRC Open in the flood lab's format.

## The story's chapter "The future" (owner, 21 Dec 2026)

Asked for after the country files: a chapter in the Mozambique story from what the trial found. Decisions: hazard and
loss; a rain surface for the country and flood cells at Chókwè; content only, with the story's existing design
components.

- `python -m flood_lab.mozambique.story_future` (`just flood-mozambique-story-future`, in `just regen`) reads the
  committed trial files and writes `site/mozambique/forward/data/story_future.json` and `story_rain_change.png`.
- Four steps, between "The check" and "Limits": the change in the once-in-100-years wettest day, 2081 to 2090 against
  2021 to 2030, as one surface clipped to the country on a two-sided scale about zero (design guide 5b; the surface is
  a drawing of the H3 resolution 5 cell values, and the step says how it is made); river flood depth on the source's
  cells round Chókwè in the climate of 2025, then of 2100; the provinces shaded by the rise of the average year's loss
  on the placeholder book. The limits are listed in the last step, the publisher's own description of the river flood
  curves in the third.
- River flood is not drawn as a surface: it has values only along rivers. For the whole country it stays on cells in
  the Explorer.
- Without `story_future.json` the story drops the chapter. The report is regenerated from the story.

## Risk Explorer, the return period of today's level, coastal flood (owner, 21 Dec 2026)

Decisions: the project is "Mozambique Floods" and its map page "Risk Explorer"; the trial's own page forwards to the
Risk Explorer; all four parts are built on the story's branch.

- **Folded in.** `site/mozambique/forward/index.html` only forwards (its page code and smoke test are removed; the
  data files stay). The Risk Explorer's Analysis panel has a Future tab: the return periods below, the loss on the
  placeholder book by year and province, the Chókwè figures, the limits.
- **How often today's 1 in 100 returns.** `forward_country` evaluates every curve at `SHIFT_GRID` and writes, per
  cell and period, the return period at which the period's curve reaches the first period's 100-year level
  (`shift`; statement in the module). In the Risk Explorer it is a third "Colour by" choice and a column of the Here
  tab; in the story it is a step with the rain as a country surface, and a sentence of the Chókwè step.
- **Coastal flood.** `crc:cflood` is a fourth variable of `forward_country` (classes are this study's choice [P]):
  a dataset of the Risk Explorer, one step of the story (the cells of the Beira box in the last year), a paragraph
  and two questions in the findings note. Not done: a comparison with the M15a present-day maps, a loss run on
  coastal depth, CDT Express.
- The story's chapter keeps to five steps (the story's rule): the two Chókwè steps became one.

## Part B: after the demo (each needs the owner's go)

- **B1 (draft's stage 3), paired loss change with `LossRun`**, only where a variable changes between windows. The test
  points as a toy book with one placeholder value [P], one depth-damage curve, baseline 2021 to 2030 against 2046 to
  2055 and 2081 to 2090, `AnnualLossSpec(trials=20_000, seed fixed)`, `future.compare(baseline)`, a convergence check
  with two more seeds. If `rflood` does not change, no loss run: a change in loss from it would be an artefact.
- **B2 (draft's stage 4), CDT Express**, once the key is in `RISKTHINKING_API_KEY`. River flood at the same points (and
  one Xai-Xai point for coastal flood as a preview): historical baseline plus SSP1-2.6, SSP2-4.5 and SSP5-8.5, around
  2030, 2050 and 2080. Canonical datasets with `Dataset.from_quantiles`, one per pathway and period. Rerun B1 against
  the CDT historical baseline. Cross-checks: CDT historical against JRC; CDT SSP5-8.5 against CRC Open `rflood` per
  window; sign and size of change across pathways; flag a factor of 2 in the 100-year depth. Terms of use checked
  before anything from CDT is committed.
- **B3 (draft's stage 5), findings note** `docs/flood/mozambique_forward_trial_findings.md`, two pages plus figures:
  what could not be read, first; inventory and verdicts; return-level and loss tables with every number labelled; what
  it means for M14 (is CDT with CRC Open as a cross-check enough at Chókwè's scale, or is an ISIMIP-based change on
  the lab's own model still needed); the questions for RiskThinking.

## Out of scope for this trial

The lab's own hydraulic model, ISIMIP change factors, coastal modelling at Xai-Xai, Fathom data, real exposure
layers, the web page. These follow from the B3 verdict.

### Graphs of the return period, and step arrows (21 Dec 2026)

- `country.json` holds `shift_by_period` per variable: for each period, the median and the 5th to 95th percentile over
  the cells of how often the first period's 100-year level returns (`forward_country.shift_by_period`).
- The Risk Explorer draws it on the Future tab, one graph per quantity on a log axis, and draws the same graph for the
  clicked cell on the Here tab.
- The story has two thin arrows at the sides of the map that do what Back and Next do; the pager under the words moves
  with the height of a step, the arrows do not.
- The story's last screen states the crc-sdk version of the M1 record (`site/flood/tests/records/m1.json`, 1.2.0, 15 Dec
  2026). It changes when M1 is run again on 1.3.0, which needs the JRC cache (`data/cache/flood/mozambique/jrc/`).

### The story's chapter "By decade" (21 Dec 2026)

- `forward_country` also writes `decades.json` (summary) and `decades_cells.json` (every river flood cell: its depth
  class for each of the seven return periods of the JRC maps and each of the nine climates, and how it stands to the
  footprint). The footprint is the cells at 1 m or deeper, a display choice [P]: at this cell size the wet edge hardly
  moves, the depth inside it does. `decades_faults` (in `flood_lab.check_site`) checks the two files against each other.
- The chapter has two steps that share a picker (return period, climate): the depth map, and the map of where the
  footprint spreads, with the cells that reach 1 m coloured by when. A chart under See more gives the footprint's area
  by climate for each return period. The cells are loaded apart from the story's start.
- Not done: the same for coastal flood; a depth other than 1 m on the page; the picker in the Risk Explorer (it has the
  period slider and the 100-year level only).

