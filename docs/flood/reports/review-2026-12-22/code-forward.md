# Independent code review: Mozambique forward ("future climate") trial

Repository `/Users/yuri/work/crc/crc-lab`, branch main, commit ab736bc6. Reviewer: subagent (Opus 5.5). Nothing in the
repository was changed; scripts used are in `/private/tmp/claude-501/s/210313160402/scratchpad/review/py-forward/`.

## 0. Test and lint results, reference used

- `uv run pytest tests/flood -q -k "mozambique and (forward or future)"`: **40 passed, 1 skipped** (the skip is
  `test_c12_oasis_run.py`, no `oasislmf`; unrelated, picked up by the `-k` filter), 2.5 s.
- `uv run ruff check src/flood_lab`: **All checks passed.**
- crc-sdk reference: the local clone `/Users/yuri/work/crc/upstream/crc-sdk` is **checked out at 1.2.0** (23 commits
  behind `origin/main`). It has no `docs/insurance.md`, so `LossRun` is not documented in the working tree. The
  installed package is 1.3.0. I read the 1.3.0 docs and `public-api.json` with `git show origin/main:…` and did not
  change the checkout. The brief's `docs/concepts.md` and `docs/sources/crc-open.md` do not exist in 1.2.0 or 1.3.0.
  The material is in `docs/evaluation.md` (probability conventions), `docs/sources.md` ("Discover a CRC Open
  release") and `docs/insurance.md`. I also read the installed `crc_framework/_distribution.py` for
  `TailCompletion`.

## 1. Findings, most severe first

### F1. Ten-rank probability grid inflates the loss level by about 11 % and the paired change by about 1 point — HIGH (the change is "the result")
- `src/flood_lab/risk/forward_loss.py:54` (`PROBABILITIES = (0.0, 0.5, 0.8, …, 0.999)`). Used by `loss_run` (:117) for
  Chókwè and for every province piece in `forward_loss_country`.
- The loss run only knows damage at these ten non-exceedance ranks. Between them, the framework's quantile curve is
  linear in rank. Between rank 0 and 0.5 (return period 1 to 2 years) this puts damage on every "every other year"
  rank wherever the 2-year depth is above zero. River flood cells usually have a positive 2-year depth.
- Recomputed (`grid_bias.py`, read-only). Per book cell at Chókwè, expected annual damage = ∫ damage(depth(p)) dp,
  using `loss.json`'s tabulated damage curve and the same tail completion to 1. The ten-rank grid was compared with
  2,000 ranks. Secondary uncertainty and correlation do not change the mean.

  | year | 10 ranks (my calculation) | published `loss_cost_pct` | 2,000 ranks |
  |---|---|---|---|
  | 2025 | 9.38 % | 9.32 % | 8.42 % |
  | 2050 | 12.56 % | 12.49 % | 11.42 % |
  | 2100 | 26.36 % | 26.23 % | 24.39 % |
  | change 2025→2100 | +16.98 pts | +16.90 pts | **+15.96 pts** |

  The ten-rank column reproduces the published figures, which confirms that the method matches. The finer grid
  lowers the level by 10 to 11 % and the change by about 1 point (6 %). The country run uses the same grid, so its
  +5.59 points and the province ranking carry the same kind of bias. I did not rerun them (that needs the loss run).
- Confidence: confirmed by recomputation, with the tabulated damage curve standing in for the built-in model.
- Smallest fix: a denser grid in the low ranks, for example 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, …
  Check `work_limit`: the province split already handles refusals. Or state the discretisation in every output as a
  stated bias.

### F2. `TailCompletion(lower=0)` with rank 0 in the grid refuses cells; the question sent to RiskThinking blames the source — MEDIUM
- `forward_loss.py:131` together with `PROBABILITIES[0] == 0.0`. `crc_framework/_distribution.py:1074` raises "completion
  cannot replace an already supplied endpoint" when `q[0] == 0 and policy.lower != x[0]`. In other words, any cell
  with damage above zero at rank 0 is refused.
- Recomputed: the 11 cells refused at Chókwè are exactly the readable cells with depth > 0 at p = 0 in some year.
  Seven of them, and most of the rest, are curves that are **flat at a few centimetres in 2080 only**. One
  (`h3:879725c29ffffff`) is genuinely wet every year in 2040 to 2055. So 319 cells across the country leave the book
  for every year because of one year.
- `forward_findings.py:433-436` (question 6) asks RiskThinking about "infinity at probability 1" and the refusal
  message. The refusal comes from the lab's own `lower=0` and the rank-0 query, not from the infinite top. The
  question as worded would mislead the publisher.
- Confidence: confirmed (framework source and recount).
- Fix: drop 0.0 from the grid (the lower completion then adds the 0 endpoint itself), or keep it and do not complete
  the lower end. Reword question 6 to ask about the flat 2080 curves (F3).

### F3. A 2080 anomaly in the source is not reported, and it moves several published counts — MEDIUM
- `country.json` river flood, by kept year:
  - Cells wet at 100 years only in that year, with both neighbours dry: 2030: 55, 2050: 362, **2080: 860**.
  - Cells with no value: about 190 in most years, **679 in 2080**.
  - The cached curves of these cells are constant in 2080 (for example 0.0437 m at every rank).
- Effects:
  - `decades.json` `cells_wet` jumps by about 700 in 2080 at every return period (for example 100 years: 15,868 →
    16,811 → 15,835).
  - About 575 of the 1,246 cells left out of the country loss book are left out only because of 2080: 337 have no
    value in 2080 alone and 238 are refused flat cells.
  - The province means for 2080 are taken over a different set of cells (F5).
- Neither the findings note nor the questions mention it. Confidence: confirmed by recount (cache and committed
  JSON). Fix: report it in the note and in `country.json` (per-year missing and flat counts). Ask RiskThinking. In the
  loss runs, consider leaving a cell out only for the year that fails.

### F4. The loss outputs carry no source, release, licence or attribution — MEDIUM
- `forward_loss.py:330-383` (`loss.json`) and `forward_loss_country.py:184-218` (`country_loss.json`) have
  `versions` and `scenario`, but no `crc_open` block: no release id or sha256, no licence (CC BY-NC 4.0) and no
  attribution.
- `country_loss.json` also omits the damage model, the simulation spec (trials, seed, tail completion, probability
  grid) and the terms. Only `loss.json` has them, and the two were built from different caches.
- This breaks AGENTS "pin and record versions" and the crc-sdk rule "record licence, attribution …".
- Fix: add `ft.provenance(dataset)` and the `simulation`/`damage` blocks to both files. The country file can also
  record `baseline.metadata.run_id` per piece.

### F5. Province means and per-period shift statistics are taken over a different set of cells in each period — MEDIUM
- `forward_country.py:440-443`: `frame.groupby("province").mean()` skips missing values cell by cell. Cells with no
  value per kept period:
  - river flood: 181, 224, 191, 341, 180, 193, **679**, 203, 199;
  - coastal flood: **565**, 0, 2, 0, 209, 201, 109, 313, 436.
- So the coastal mean "in 2025" covers about 985 cells and the 2030 mean covers 1,550. Read side by side, the means
  imply a change that is partly a change of sample.
- The same applies to `shift_by_period` (:214-233): coastal cells counted per period run 984 → 931 → … → 899.
- Fix: average over the cells that have a value in every kept period, or write the count per period beside each
  mean.

### F6. Release not pinned and scenario not selected; "SSP5-8.5" is typed — MEDIUM (robustness of a published label)
- `crc_forward.py:36-49` uses `CRCOpen()`, which follows the current pointer, and `.select(area, variables)` with no
  `scenarios=`.
- `forward_country.py:507`, `page_forward.py:215`, `forward_loss*.py` write `"scenario": "SSP5-8.5"` as a constant.
  `ft.levels` labels every row "CRC Open (SSP5-8.5)" (`forward_trial.py:126`).
- If the cache folder is lost (`Cache.reuse` pins only what it first recorded), a regeneration reads whatever release
  is current. If that release adds a second pathway:
  - rows of both pathways share `period_id`, and the last one wins in `variable_block` (:433-435);
  - `pivot_table(aggfunc="first")` (:178) picks one at random;
  - all files stay labelled SSP5-8.5.

  No check compares the release ids of `forward.json`, `country.json`, `loss.json` and `country_loss.json` (today
  all are `ssp585-global-2026-11-30-dataset2-v1` where recorded).
- Fix: `CRCOpen(release=…)` with the recorded reference and `select(scenarios=CRCOpen.Scenario.SSP585)`. Read the
  scenario label from the series. Add a check that the release ids are equal.

### F7. Diagnostics and missing-data counts dropped — MEDIUM-LOW
- `forward_trial.py:138` stores `matched_assets` in `DataFrame.attrs` and never writes it.
- `country.json` gives only `cells_without_value`, with no breakdown by failure code. The cache shows
  `scientific_exclusion`, `query_outside_support` (coastal support is often only ranks [0.996, 0.999], 250 to 1,000
  years) and `source_unavailable`.
- The LossRun execution report (counts, warnings) is not kept. Only the refusal reasons are.
- The JRC `source_no_data` and `unmapped_depth_as_zero` notes are not recorded in `forward.json`.
- Fix: write the per-variable failure counts by code, and `report.counts`, into each file.

### F8. Findings note: unchecked, typed numbers, a wrong date, misleading wording — MEDIUM-LOW
- `forward_findings.py:102`: "generated {forward['built_at'][:10]}" prints `forward.json`'s build date (2026-12-20),
  but the note also holds sections 5 and 5b from `country.json` (built 2026-12-21). Use the generation date and
  list each input's `built_at`.
- `:334-336` "about 35 minutes … under a minute" and `:405` "in seconds" are typed figures with no source. The
  "never invent a number" rule applies.
- `:225` "paired with 2025 (same draws)": the code uses `secondary_stream` 0 for the baseline and 1 for later years,
  which is the documented recipe (`docs/insurance.md`: shared primary ranks, separate secondary draws). So "same
  draws" is wrong. Say "same primary draws".
- `:244`: the standard error is printed with 2 decimals, so the table shows "± 0.00" (true value 0.0027).
- `:372-373`: the coastal median "2" and "2 to 24" are censored at the grid end. The note should say "2 or less", as
  the Explorer does.
- `:398` "the coastal curves are flat, so a small rise moves them a long way" is the lab's interpretation, and the
  data does not obviously support "small". Sample cell: the 100-year level goes from 0.93 m to 1.89 m, and the
  2-year level in 2100 is 1.54 m.
- Questions 8 and 9 repeat each other; question 8 is stale.
- No test or `check_site` check compares the note with the JSON. Today it matches (§3).

### F9. `check_site` gaps: committed trial files can drift or disappear unnoticed — LOW-MEDIUM
- `check_site.py:389-402`:
  - If `country_loss.json` is missing, the story and decades checks are silently skipped (and `story_future`, which
    is in `just regen`, would then crash).
  - `decades_faults` returns `[]` when both decades files are missing (`forward_country.py:380`).
  - `forward.json`, `loss.json` and `country.json` are only checked for equal cell sets. Their numbers are checked by
    the tests' invariants, not regenerated (by design: cache).
  - `forward_faults` runs only when every earlier check passed (:415).
- Fix: require the decades files and `country_loss.json` explicitly. Add a release-id equality check and a findings
  note "figures still present in the JSON" check.

### F10. The label, and with it a verdict, depends on a CSV written only by the notebook — LOW
- `page_forward.py:118-125`: `label_of` reads `chokwe_crcopen_inventory.csv`, which only
  `docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb` writes. If the file is missing, `label` is null and
  `forward_findings.verdict` (:45-51) silently turns river flood's "Taken from another model's projections" into
  "Unclear".
- `forward_country` already reads `dataset.metadata.spec.variables[0].label`. Use that in `page_forward` too.

### F11. `shift_of` checks for missing values before checking for zero — LOW
- `forward_country.py:140-143`: a cell dry today (100-year level 0) whose later curve has a gap is counted
  "without a value", not "dry today". One of 300 sampled cells. The module statement lists both rules without an
  order. Fix: test `today <= 0` first, or state the order.

### F12. Depth classes and displayed values disagree at rounding — LOW
- `decades()` classes unrounded depths (`forward_country.py:299`). `country.json` shows depths rounded to 3 decimals
  (:435).
- At 100 years, 337 of 158,517 cell-periods disagree: a cell shows 0.0 but is class 1, or shows 2.0 but is class 2.
- Fix: class the rounded value.

### F13. Smaller points — LOW
- `km2_deep` sums whole H3 cell areas whose centre is inside a province, and is labelled "km² of cells". About 1.9 %
  of the 100-year 2025 footprint lies outside the outlines (`border.py`).
- Per-cell loss values carry Monte Carlo and book noise. The same cell differs by up to 0.87 points (2025) and 1.12
  points (2100) between the Chókwè and country runs, yet the cells are shown to 0.1 %.
- `story_future.py:80` LIMITS types "about 6 km²", "about 290 km²" and "90 m", while the module says "the story types
  none". Read them from `cell_area_km2`.
- `story_future.py:53-58`: a change of exactly 0 falls in "up to 10 mm more" (the test asserts this, so it is
  intended). `share_of_land_by_class` counts 0.02° pixels, not area: pixel area varies by about 10 % from north to
  south.
- `page_forward.py:180`: `pixel_m` 93 is the north–south size. East–west is about 84 m at Chókwè, yet the note says
  "93 m pixels".
- `forward_country.main` writes the decades files and then `country.json`, each atomically but not as a set.
- In `decades()`, `join_code` would give two-character codes with 11 or more periods. `decades_faults` would catch
  this through the lengths.
- `chokwe_block` takes the median as `known[len//2]` (the upper median when the count is even; exact now, with 363).

## 2. Recomputations (all read-only)

| Check | Result |
|---|---|
| Return-period conventions | **OK**. `return_periods(T)` uses `q = 1 − 1/T` for the upper tail (docs/evaluation.md). JRC knots `round(1/(1−p))` treat p as non-exceedance. Loss `PROBABILITIES` are non-exceedance. A query outside the stored support returns null (`query_outside_support`), is kept as None and is never extrapolated. |
| `shift` (`shift_check.py`, `shift_cmp.py`) | 300 random river flood cells, evaluated again from the cache at 20 return periods with my own log-RP interpolation: **299/300 agree** (the other is F11). 300 coastal cells: **300/300**. No non-monotone or flat crossing in the sample. |
| `decades.json` from `decades_cells.json` (`decades_check.py`) | `km2_deep`, `cells_deep`, `cells_wet` reproduced **exactly** for all 7 return periods × 9 years. `same_size_in_the_last` is consistent (100-year → 20, 200-year → 50 …). |
| Province split of the country | 17,613 = sum of the province cells. No cell centre is in two provinces. The 2 holes in the provinces' union (34.6–34.8 E, 12.0 S) are Likoma and Chizumulu (Malawi), so leaving out their 9 cells is correct. |
| `country_loss.json` | Province average-year losses sum to the country's to the cent. `loss_cost_pct` recomputed equal for all 9 years. Layer mean 7.769 % → 13.363 % matches. Left out: 1,246 = 927 unreadable + 319 refused. |
| `loss.json` | Book 429 + 56 = 485. Layer mean = book loss cost (the test). The change is the difference of the averages. |
| Province ranking (story) | Reproduced: Gaza +13.23, Maputo +7.86, Cabo Delgado +6.44, Niassa +5.88 … Nampula +1.50. Rain: Gaza +78.4 mm first, Sofala +16.2 last. |
| Chókwè against country | `forward.json` values are identical to `country.json` for all 485/33/33 cells in the shared years, with the same release id. Town 1.676 → 7.931 m; shift 3.1 years. |
| `story_future.json` | `story_future.faults()` passes (current). The rain figures follow from the cells (the test). |
| Province means in `country.json` | Within rounding (≤ 0.0005 m, ≤ 0.05 mm), but see F5. |
| Findings note against the JSON | Sections 4, 5 and 5b match the current `loss.json`, `country_loss.json` and `country.json` figure for figure. Sections 1 to 3 come from the cache (not rerun, since that writes nothing but needs the full Chókwè evaluation). Their cell counts match `forward.json`. |
| Pairing | Same spec and seed in every year, stream 0 for the baseline and 1 for later years, `compare(baseline)`: this matches the crc-sdk 1.3.0 recipe. Province pieces keep one book for all years. Seed spread ≤ 0.244 (Chókwè) and 0.154 (province). |

## 3. Tests: what they assert, and gaps
- Good: `shift_of` cases (rise, fall, beyond both grid ends, flat, zero, None, log interpolation); `pieces` split by
  latitude; `decades_faults` on the committed pair; `story_future.faults` (a real regeneration check from committed
  inputs); committed-file invariants (sums, lengths, placeholder flags, licence in `forward.json`).
- Trivial or self-referential:
  - `book.buildings + cells_left_out == cells` in `test_committed_loss_adds_up` holds by construction
    (`forward_loss_country.py:194`).
  - `test_committed_reference_matches_the_cells` compares a file with itself.
  - `same_size_in_the_last <= return_period` only bounds the value.
- No test for:
  - `decades()`, including `km2_deep` (recomputed here);
  - `shifts()`, the pivot wiring;
  - `variable_block` (the province means, F5);
  - `run_all`'s restart after a refusal;
  - `year_row` (the standard error, `share_of_trials_higher`);
  - `province_run` aggregation and the seed spread;
  - `forward_findings` (none at all);
  - provenance in `loss.json`/`country_loss.json` (absent, F4);
  - the probability grid's effect (F1).
- `crc_forward.py` has no test (acceptable; thin wrappers, which matched `public-api.json` for `LossRun` and
  `CRCOpen`).

## 4. Data flow (for the mind map)

```
crc-sdk 1.3.0 ── sources/crc_forward.py (runtime, CRCOpen.select().write, JRC GLOFAS, Dataset.open, evaluate)
│
├─ CACHE data/cache/flood/mozambique/forward/            (Chókwè box 32.6–33.4 E, 24.3–24.9 S)
│    rflood/rx1day/rx5day.parquet, jrc_chokwe.parquet, cache/ (Cache.reuse)
│    chokwe_crcopen_inventory.csv, chokwe_return_levels.parquet  ← written only by notebook MZ-forward-crcopen-chokwe.ipynb
│  ├─ mozambique/page_forward.py      → forward/data/forward.json   [cache]  (Explorer Future tab; story_future; findings)
│  ├─ risk/forward_loss.py            → forward/data/loss.json      [cache]  (Explorer "Here"/Future; story_future; findings)
│  └─ mozambique/forward_findings.py  → docs/flood/mozambique_forward_trial_findings.md [cache + all 4 JSON]
│
├─ CACHE …/forward/country/  rflood/rx1day/rx5day/cflood.parquet, cache/   (country bbox from site/mozambique/data/layers.json)
│  ├─ mozambique/forward_country.py   → forward/data/country.json, decades.json, decades_cells.json  [cache]
│  │      country.json  → Explorer dataset group "Future climate (trial)" (site/mozambique/mozambique.js), story_future, findings
│  │      decades.json  → story chapter "By decade" (story-text.js, story.js), Explorer Future tab
│  │      decades_cells.json → Explorer river-flood-by-return-period layer and "Here" grid
│  └─ risk/forward_loss_country.py    → forward/data/country_loss.json [cache; province by province]
│         → Explorer loss layer, story_future, findings
│
└─ mozambique/story_future.py (NO cache; in `just regen`; checked by check_site via faults())
       reads country.json, forward.json, loss.json, country_loss.json, provinces.geojson, coastal/coastal.json
       → story_future.json, story_rain_change.png, story_rain_shift.png → story chapter "The future"
check_site.forward_faults: files exist, equal cell sets (forward↔loss, country↔country_loss), story_future current, decades pair consistent.
Regeneration order: (notebook) → page_forward → forward_loss → forward_country → forward_loss_country → story_future → forward_findings
```
