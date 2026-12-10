# Citywide NYC flood cost — workshop starting point — implementation plan

**Status:** draft, reviewed by Yuri 10 Dec 2026 (decisions D-13 to D-18 in requirements §9). Nothing in it is built.
**Proposed path:** `docs/flood/citywide_implementation_plan.md`
**Read first:** `docs/flood/citywide_requirements.md`. IDs (WR-n, D-n) and sections (§n) refer to it.

## Ground rules

- Work in a short-lived branch, `flood/citywide-w`. Merge into `main` only after `just regen` and
  `just ci` pass (AGENTS.md).
- Each stage writes its tests first and ends with a short entry in `docs/flood/reports/W<n>-*.md`
  carrying a verdict: pass, fail or not judged.
- Time boxes are hard. At the limit, take the stage's cut line, write it in the report, move on.
- Paths, module names and signatures are proposals. W0 confirms them; the repo wins.
- Never invent a number (AGENTS.md). A value without a source is [P] and labelled.
- Stop and ask in the situations at the end. Do not guess.

## Schedule (Scope A, deadline Fri 11 Dec 2026, possibly Sat 12 Dec)

| Stage | Work | Time box | Cut order |
|---|---|---|---|
| W0 | Inspect the repo, confirm names | 0:30 | — |
| W1 | Rain per storm in Python, parity with `calc.js` | 2:00 | never |
| W2 | Rain and coastal per year through CRC | 2:00 | never |
| W3 | Two measures and break-even | 1:30 | 3rd |
| W4 | Table, data card, release `flood-nyc-v0.1` | 1:30 | never |
| W5 | Colab install test and notebook | 1:30 | 2nd (keep the install test) |
| W6 | Brooklyn tier join | 1:00 | never (D-17) |
| W7 | Skill draft | 1:00 | 1st |
| | **Total** | **11:00** | |
| | Minimum to submit (W0, W1, W2, W4, W6) | 7:00 | |

Suggested split: Thursday W0 to W3; Friday W6 (Brooklyn, D-17), W4 and W5; W7 if time remains.
W6 runs before W4 so the release carries the tier. Yuri rewrites the proposal text from the release
and the W-reports on Friday evening, or Saturday if the deadline moves (D-18).

## W0 — Inspect the repo (0:30)

1. Read `AGENTS.md`, `docs/flood/loss-rules.md` (BD-1 to BD-6), `page_mine.py`,
   `page_mine_coastal.py`, `risk/crc_adapter.py`, `risk/coastal_crc.py`, `risk/measures.py`,
   `risk/benefit_cost.py`, `site/flood/mine/calc.js`, `tests/flood/test_page_mine.py`.
2. Confirm: the per-building inputs in `site/flood/data/mine/b/*.json` are enough for WR-2 and WR-4,
   or name what is missing; where floor area (PLUTO `bldgarea`) comes from; how `calc.js` computes
   coastal loss, if it does; the project life and rate `benefit_cost` uses.
3. Write `docs/flood/reports/W0-inspect.md`: confirmed names, differences from the requirements.

Stop and ask if the per-building files cannot be read back into Python without rerunning the
citywide fetch.

## W1 — Rain per storm in Python, parity with `calc.js` (2:00)

**Tests first** (`tests/flood/test_citywide_engine.py`):
- a fixture of at least 500 buildings drawn deterministically (fixed seed) from the citywide records,
  stratified by occupancy group, basement Y/N and depth class 0/1/2;
- `calc.js` run through node on the same records gives the same per-storm ratio low and high, and the
  same `why` reason, as Python, within 1e-9.

**Build** `src/flood_lab/citywide/engine.py` (new subpackage; only its calls into `risk/` touch CRC):
- `read_records()`: the citywide per-building records and `curves.json`, as one DataFrame;
- `rain_per_storm(records)`: WR-2, the curve read through CRC impacts (`crc_adapter`) at the class's
  low and high depth, BD-1 to BD-6 applied as in `calc.js`;
- class 2 high depth from a single constant `CLASS2_HIGH_M` = 0.6096 m (2 ft) [P], with
  `CLASS2_HIGH_SENS_M` = 0.9144 m (3 ft) as a sensitivity (D-13).

**Done when** parity passes on the fixture and a full citywide run finishes; the report gives run time
and counts of buildings with a ratio, without one, and why.

**Cut line:** none. If parity fails on a rule, stop and ask which side is right.

## W2 — Rain and coastal per year through CRC (2:00)

**Tests first:**
- a building wet only at the Extreme scenario gets EAL equal to its damage there times 0.01 (tail
  only), to rounding;
- a building dry in every scenario gets 0;
- baseline EAL is greater than or equal to Atlas 14 sensitivity EAL for every building (higher
  probabilities give higher loss);
- coastal EAL for a sample matches `coastal_crc.ground_expectation` called directly.

**Build** in `citywide/engine.py`:
- `rain_per_year(per_storm, frequencies)`: WR-3. Each building's damage-frequency points (§6 table,
  with the zero anchor) become a CRC `QuantileCurve` on non-exceedance probability and are completed
  as in `coastal_crc.completed`; EAL is CRC's expectation. Low and high from the per-storm low and
  high. Two frequency sets, `BASELINE` and `ATLAS14`, as module constants with [S]/[P] tags and the
  source URLs of requirements §10.
- `coast_per_year(records)`: WR-4 through `coastal_crc.ground_expectation`; damage at 10, 100 and
  500 years; the VE flag carried from MC rules.

**Done when** the tests pass and the report gives citywide totals for rain (both frequency sets) and
coastal, and the ten largest per-building EALs with their inputs, for Yuri to sanity-check.

**Cut line:** if the CRC route for rain points is not clean in 1:30, compute the trapezoid in numpy
for Scope A, label it "not yet through CRC" in the table metadata, and list the port as the first
Scope B item.

## W3 — Two measures and break-even (1:30; cut 3rd)

**Tests first:**
- `basement_fill(points)` keeps the curve's domain and sets every ratio at depths below 0 to 0;
- basement fill never raises damage at any depth; FM8 at 0.9144 m never raises damage;
- FM8 is applied only where `measures.non_residential` is true;
- break-even equals avoided EAL times `annuity_factor` at 7% and the main life.

**Build:** `basement_fill` in `risk/measures.py` beside FM1, FM2 and FM8 (same contract);
`citywide/measures.py` applies it to residential buildings with a basement and FM8 to non-residential
buildings, reruns W2's per-year path on the modified curves, and writes avoided EAL and break-even.
`measures.csv` with the two cost rows of requirements §6.

**Done when** tests pass and the report gives, per occupancy group, the count of buildings where each
measure applies and the median break-even.

**Cut line:** basement fill only.

The value used for dollars is Hazus replacement cost, not market value; the report and table say so (D-16).

## W4 — Table, data card, release (1:30)

**Tests first:** the table has every column of requirements §7 with the stated types; `bin` is
unique; every row's `release` equals the tag; every `*_usd` column is empty exactly where `value_usd`
is empty.

**Build:**
- `citywide/value.py`: WR-5 from `exposures.hazus_cost` and PLUTO floor area;
- `citywide/table.py`: joins W1 to W3 into `flood_nyc_buildings.parquet` and `.csv`, plus
  `meta.json` (tag, commit, crc-sdk and crc-framework versions, frequency sets, class 2 depth, rate and
  life, labels of requirements §8);
- a data card through `flood_lab.data_cards` (WR-12);
- `just flood-nyc-release`: builds into `data/release/flood-nyc-v0.1/`, refuses to run on a dirty
  tree, then `gh release create flood-nyc-v0.1 <files> --notes-file <card>`.

**Do not publish the release without Yuri's go.** Build the files and the release notes; Yuri
runs the last command or says to.

**Cut line:** CSV only if Parquet tooling fights back; Parquet follows in v0.2.

## W5 — Colab install test and notebook (1:30; cut 2nd, keep the install test)

1. **Install test (0:15).** `docs/flood/notebooks/colab_install_test.ipynb`: one cell, pinned
   versions from `src/lab_common/PINNED`, prints Python version, wheel or source build, and
   seconds. Yuri runs it in Colab (the agent cannot) and writes the result into the W5 report.
2. **Notebook** `docs/flood/notebooks/flood_nyc_start.ipynb`, WR-17 steps 1 to 5. Until the release
   exists, it reads the local build; the first cell switches to the release URL by tag. The
   neighborhood example is one NTA Yuri picks (default: one in Red Hook or Canarsie, both have rain
   and coastal exposure).
3. Run it top to bottom locally with `nbconvert --execute`; commit with outputs cleared.

**Cut line:** steps 1, 2 and 4 of WR-17 only.

## W6 — Brooklyn tier join (1:00; not cut, D-17; runs before W4)

**Tests first:** every study-area building in F6 `buildings.csv` either joins to exactly one BIN or
is listed with a reason; no BIN gets two detailed values; a joined building keeps its screening
columns unchanged.

**Build** `citywide/tiers.py`: join F6 detailed EAL to the table by BIN through the study's footprint
and asset keys (`assets_oed.csv`, `exposures.csv`). Report matched, unmatched and duplicate counts,
and for joined buildings the ratio of detailed to screening EAL by occupancy group: the comparison
the notebook will use.

**Cut line:** none. If more than 5% of study-area buildings do not join cleanly, stop and ask before
choosing a fallback key.

## W7 — Skill draft (1:00; cut 1st)

`.claude/skills/nyc-flood-building-cost/` in the layout of the crc-docs skills:
- `SKILL.md`: when to use; the three tasks of WR-18 with the functions and columns each uses; the
  release tag; the labels; the rule never to state a figure the table does not hold;
- `reference/columns.md` generated from the schema; `reference/rules.md` pointing to
  `loss-rules.md` and requirements §6.

Test: three prompts in Claude Code (one per task); compare each answer with the notebook; record in
the W7 report. **Cut line:** `SKILL.md` only, untested, marked draft.

## Scope B — by March 2027 (not planned in detail)

In order: rain loss through CRC if W2 took its cut; OpenFEMA premiums (WR-14); damage split and the
two further measures (WR-13); insurable share (WR-15); substations in the table; the
page reading Python values instead of computing; future-epoch loss from the 2050 and 2080 maps; skill
tested and cross-referenced with CRC's updated skills; heat slides; remote dry run by 28 Feb 2027.

## Definition of done (Scope A)

- W1, W2, W4 and W6 pass; release files built with data card; `just ci` passes on the branch.
- Every W-report written, with cut lines taken listed.
- One paragraph for the proposal, written from the reports: what is live, with counts and the
  release link; what follows by March.

## Stop and ask; do not guess

- Parity fails on a rule and it is unclear which side is right.
- A decision of requirements §9 turns out not to fit the data (say which, and what the data shows).
- A source in requirements §6 or §10 cannot be opened.
- A run needs network access the offline tests do not have.
- Before publishing a release or pushing to `main`.

## Expected shape (a prior to test, not a result)

- NPCC4 counts 30,690 buildings exposed to more than 4 in under Moderate without sea level rise, and
  206,859 under Extreme. The table's class counts should be of that order; a large difference is a
  finding to explain, not to tune away.
- Baseline rain EAL should exceed Atlas 14 EAL by roughly a factor of two (research of 7 Dec 2026).
- Most rain loss should sit in residential buildings with basements.
