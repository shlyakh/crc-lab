# F11, first part. The flood page (draft)

Date: 2026-11-28 · branch `flood/f11a` (from `flood/fa` at 71a0264) · plan row 7 of "Until 4 December" ·
requirements FP1, FP3, FP6–FP10, FM7, D14 and §15 · page `site/flood/` · record
`site/flood/tests/records/f11-rerun.json` · screenshots and walk-through `docs/flood/figures/f11/`

The page is a **draft** and says so in its header, in a banner under it, on the landing card and in its
footer. It is not deployed from this branch and nothing went to `main`.

## What was built

- `src/flood_lab/page.py` (`python -m flood_lab.page`) writes `site/flood/data/page.json` from committed
  files only: `site/flood/data/f6/`, `f7/`, `exposures.csv`, `assets_oed.csv`, the records, the facts
  files, the requirements' flow diagram (`docs/flood/figures/diagrams/requirements-flow.mmd`, read for its
  subgraphs, nodes, edges and classes) and the bullets of requirements §10. No number is typed: captions
  are assembled from the numbers they describe and the constants of `benefit_cost` and `measures`; the
  one statistic computed here (the lead depth's exceedance per site) is CRC's
  `Distribution.discrete(...).exceedance`, called through `risk/single_asset.exceed` so that only `risk/`
  calls CRC (FG1).
- `src/flood_lab/depth_scale.py` (FP7): breaks 0.05 [P], 0.1016 [S], 0.3048 [S], 0.6096 m [P] and four
  "Blues" colours, the values of `f3_sites.MAP_BREAKS`/`MAP_COLOURS`. The page reads them from
  `page.json`. The figure scripts of F3–F5 keep their own copies (not rewired, so no committed figure
  changed); a test holds the copies equal to this module.
- `src/flood_lab/risk/single_asset.py` (FP10, below).
- `site/flood/index.html`, `flood.js`, `flood.css`: static, no build step, no browser library (every chart
  is plain SVG, so nothing needs pinning). Reads `data/page.json`, `data/f11/rerun.json` and
  `tests/records/f11-rerun.json`. Address state in the fragment (`#site=…&measure=…&family=…`);
  `?demo=1` runs the walk-through.
- `src/flood_lab/check_site.py`: `main()` (which `tools/ci.sh` already runs) now also fails when a page
  file is missing, `page.json` differs from what `flood_lab.page` writes now, or the FP10 card and its
  record disagree. `faults()` is unchanged (its tests build synthetic roots without a page).
- `tools/smoke-flood.mjs` (FP9), `tools/record-flood.mjs` (a copy of `record-demo.mjs` with a 240 s
  limit instead of 60 s and the flood page as default), `tests/flood/test_f11_page.py` (12 tests).
- Landing page: a third project card and header link, "Flood loss", marked draft (D14: the link comes in
  F11). `tools/smoke.mjs`'s landing check now expects the three cards and the word "draft".

## What the page shows, in Demo 1's order

| Section | Exhibit | Content | Source |
| --- | --- | --- | --- |
| The question | E1 | "Should Hudson Avenue be raised by 0.9 m?" and the generated answer: loss with and without the raise, the break-even cost over the life range and over the FD4 value range; limit paragraph | `f6/substations.csv`, `f7/substation_measures.csv` |
| Lead-asset card | E1 | Asset switch (Hudson Avenue, Farragut), measure toggles (raise 0.3 m, raise 0.9 m, wall 1.2 m, all [P]), curve-family selector. Tiles: deepest catalogue depth, Ida replay depth, share of wet years, EAL range, avoided EAL, break-even at 7%, outage probability. Charts: depth frequency on the FP7 classes; damage-curve envelope (four families plus the selected measure); loss exceedance before and after. Box "Results that need no replacement value" (damage as share of value, avoided share a year). Table per family: EAL, loss at 1 in 10/100/500 (tools' convention), avoided EAL, break-even at 7% (15–50 y), at 3.1% (not a FEMA rate), across the value range. Outage line | F6, F7 |
| Loss curves | E1 | Exceedance before and after for both substations (selected family and raise) and for the study area's buildings under FM8 0.9 m ("zero" reading), all and non-residential | `f7/metrics.json` → `exceedance` |
| Break-even | E2, FM7 | BCR against replacement value (log–log) at a measure cost set by a slider (default $1.00 M, the middle of F7's cost axis, labelled "axis value, not an estimate"); 7% solid, 3.1% dashed and labelled "not a FEMA rate"; FD4 range shaded; mid value marked; BCR = 1 line and the two break-even values marked; 15–50 y life band at 7%. Table per family: avoided loss per dollar of value (needs no value), value at BCR = 1 at 7% with the life range, at 3.1%, position against the FD4 range, BCR at mid value | `f7/metrics.json` → `fm7_grid`, `benefit_cost` |
| What CRC did | E6 | The requirements §3 flow redrawn in four columns with its colours (green CRC 1.0, teal the extension, grey flood_lab, orange solver, blue sources); hover lights a node's edges; triggers (F8) and the emulator (F9) dashed as "not built yet" | `requirements-flow.mmd` |
| Live re-run | E9 | The last FP10 card (site, height, EAL, avoided, break-even per family) beside the command and its record's five checks with badges | `f11/rerun.json`, record `f11-rerun` |
| How it was checked | E3, E4 | Counts of records by verdict and of sources by level; links to the F3 calibration and F5 marks cards in the gallery; one row per source with facts confirmed / differ / not checked and the level ("facts confirmed", "facts checked", "values recomputed by an independent reader") | records, facts files |
| Footer | FP8 | The nine limits of requirements §10 as written there, tags, money basis, depth classes, versions | requirements §10 |

Every figure caption states its limit (FP8; held by a test and by the smoke script). Dollar figures on a
placeholder are shown as ranges over the four families and carry [P]. 3.1% appears only with "not a FEMA
rate" (test and smoke check, which reads every occurrence on the rendered page). Results that need no
replacement value are shown apart (FM7). Measure cost: none is assumed; the slider's value is labelled as an
axis value. Project life is named on the view with its tag and the life band shows how far the ratio
moves; how far the break-even *value* moves across life is the "…across life 15–50 y" column.

Not shown from FM7's text: a sweep for measure cost as such (no cost source exists; the slider is the
sweep).

## FP10: the single-asset re-run

```
uv run --extra flood python -m flood_lab.risk.single_asset --height 0.6            # lead, Hudson Avenue
uv run --extra flood python -m flood_lab.risk.single_asset --site S-339711332 --height 0.45
```

Same route as F6 and F7, cut to one site: the 150 catalogue runs' lead depth at that site (the per-run
files are opened for `site_lead` only), the dry threshold, one CRC event-loss table per family on a
one-row exposure table, FM1 as a modified table to CRC, the extension's yearly sums, CRC's mean, the
benefit-cost arithmetic of `benefit_cost`, for 4 families × 3 value levels × with and without. It writes
`site/flood/data/f11/rerun.json` (the card the page shows), the record `f11-rerun`, and regenerates the
gallery. Needs the cache (`data/cache/flood/f4/`).

**Timing** (clock from the module's first line, before its imports, to the card written):

| Run | To the card | Wall clock with `uv run` |
| --- | --- | --- |
| Hudson Avenue, 0.9 m (first run of the session) | 0.56 s | 12.3 s (uv checked the environment) |
| Hudson Avenue, 0.6 m | 1.5–2.3 s | 1.6 s |
| Hudson Avenue, 0.2 m / 1.5 m | 1.1 s / 1.2 s | 1.2 s / 1.3 s |
| Farragut, 0.45 m | 3.4 s | 4.4 s |

Well under the minute of FP10. The committed card is Hudson Avenue at 0.6 m, a height F7 did not run.

**Record `f11-rerun` checks** (all pass at 0.6 m, 0.3 m, 0.9 m, 0.2 m, 1.5 m and Farragut 0.45 m):

| Check | Rule | Result (0.6 m) |
| --- | --- | --- |
| baseline reproduces F6 | EAL without measure, mid value, four families = `f6/substations.csv` `eal_event_table`, rel. 1e-9 | pass (largest difference $4.7e-7) |
| baseline reproduces F7 | every family and value level = `f7/substation_measures.csv` `eal_baseline` | pass (12 cases) |
| avoided loss agrees with F7 | at an F7 height equal (rel. 1e-9); otherwise between F7's neighbouring heights | pass (between 0.3 and 0.9 m) |
| no year's loss rises (FM6) | ≤ F7's allowance $1e-6 | pass ($0) |
| re-run under a minute | < 60 s | pass |

A first version of the bracket check failed at 0.6 m on CSV rounding (F7's CSV keeps 12 digits); the
comparison now uses the same relative tolerance as the equality.

## Pass table

| Item | Result |
| --- | --- |
| `python -m flood_lab.gallery`, `python -m flood_lab.page` regenerated and committed | done |
| `env -u VIRTUAL_ENV bash tools/ci.sh` | "ci: all checks passed" on commit 4442bb6 |
| pytest (inside `tools/ci.sh`, extras flood and radar) | 933 passed, 5 skipped; parked count unchanged (8 files, 3 tests) |
| ruff check and format | pass |
| `tools/smoke-flood.mjs` against `python -m http.server` from `site/` | 29 checks, all pass; screenshots `docs/flood/figures/f11/flood-{1440,asset,flow,390}.png` |
| `tools/smoke.mjs` (hail, explorer, landing; `--no-demo`) | pass after its landing check was updated for the third card |
| Break-even marks on the page equal the points computed in Python (`benefit_cost.bcr`) | pass, 7% and 3.1%, rel. 1e-6 (smoke) and 1e-9 (test) |
| No sideways scroll at 390 px | pass |
| FP10 under a minute, record passes | pass (above) |
| Walk-through recorded (headless Chrome + ffmpeg, `node tools/record-flood.mjs <work dir> <url>/flood/`) | `docs/flood/figures/f11/walkthrough.webm`, 153.8 s, 3.6 MB, 3,946 frames. Recorded just before one caption change (the break-even caption then read "Measure height and life: assumption pending Yuri's reading …"; the page now reads "Project life: assumption pending a reading …", so the public page names no person). Not re-recorded: the disk was full (3.1 GB free on the data volume) after the first recording's frames |

## Not built (later parts of F11)

- FP2 storm player (no "plays one storm" in the smoke script), FP4 panels other than loss exceedance
  (design storm against catalogue, basis risk, who saw the flood, engine agreement, emulator), FP5
  printable one-pager per substation (the F7 one-pager is a report, not on the page), the FA component
  prototype (E8) on the page, E5 (the finding Yuri chooses), E7's design note and interface on the page.
- FP1's registration in `site/layers.json` (a flood heading, origin `crc-lab`): the page has no map
  layer yet, and `layers.json` has one writer (plan, "Who does what" 5).
- Plan F11 step 4 (`site-flood` recipe and `pages.yml`) and step 5 (README, AGENTS.md, docs/index.md).
- Rewiring the F3–F5 figure scripts to `depth_scale` (would regenerate committed figures from the cache).

## Decisions for Yuri

1. **Demo answer wording.** The page's answer is generated: "removes all of the modelled loss, and that
   loss is small … pays only if it costs less than $128.5k to $2.91 M over 30 years [P], $94.3k to
   $3.23 M over 15 to 50 years, and $19.9k to $18.79 M across the placeholder range of replacement
   values." (Same numbers as F7 question 3.) Keep, or reword before rehearsal?
2. **E4 stage card.** The calibration card `f3-model` shows **fail** in the gallery (as does `f4` and
   `f0-area-candidates`). The page links both F3 and F5 cards; pick one for minutes 4–9.
3. **Default measure cost** on the break-even view: $1.00 M (middle of F7's cost axis, labelled "axis value,
   not an estimate"). Keep, or start from another axis value?
4. **Landing link.** Added now, marked draft (D14 says "in F11"). It goes live only when merged and deployed.
5. **The FP10 card in `main`.** The committed card is 0.6 m. A live re-run on the day rewrites the card,
   the record and the gallery in the working tree; `flood_lab.check_site` stays green after any re-run
   (the card and record are rewritten together; `page.json` does not depend on them).

## Lines to add (not edited here)

justfile:

```
# Flood lab F11: the page's data, and the FP10 single-asset re-run (H = raise height, m)
flood-page:
    uv run --extra flood python -m flood_lab.page
flood-rerun H SITE="S-383102724":
    uv run --extra flood python -m flood_lab.risk.single_asset --site {{SITE}} --height {{H}}
site-flood:
    uv run --extra flood python -m flood_lab.check_site
```

and `uv run --extra flood python -m flood_lab.page` in `just regen` after the gallery. `tools/ci.sh` needs
no line: it already runs `python -m flood_lab.check_site`, which now checks the page. Plan step 4 also
names `.github/workflows/pages.yml`, which calls `tools/ci.sh`, so nothing more is needed there.

## Models and run time

All of this stage (design, code, page, smoke, report) by Opus 5.5 in one agent session, no sub-agents;
tokens not visible to the session. The plan's blind review of the diff by a fresh agent was not done
here (for the coordinator).
