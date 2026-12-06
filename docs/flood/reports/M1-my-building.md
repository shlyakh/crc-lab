# M1: "my building" lookup page

Date: 2026-12-06. Branch `flood/my-building`. Brief: `docs/flood/my-building-brief.md` (revision 2). Status: built,
not reviewed; not merged.

## What was built

- Page `site/flood/mine/` ("What would a flood cost my building?"), in the header as "My building".
- Data build `python -m flood_lab.page_mine` (`just flood-mine`, `--fetch` asks the API first), sources
  `flood_lab.sources.citywide` (the building elevation table and PLUTO, citywide, a few columns each).
- Tests `tests/flood/test_page_mine.py` (offline, in CI), hand-run network check `tools/smoke-mine.mjs`,
  `check_site.mine_faults` (files present, shard list matches the files).

Steps of the brief: 1 address to record, 2 class per building, 3 inputs and loss, 4 export, 5 clean-up, and from 6
the 311 line all shipped. No step took its fallback. The map of step 6 was not built.

## What the data turned out to hold

- Stormwater maps: one feature class per scenario, field `Flooding_Category`, codes 1, 2 and 3 (3 only in the 2050 and
  2080 scenarios), EPSG:2263; the Limited map is read from the export already in the cache. 145,975 single polygons in
  the 2080 map.
- Building elevation table: 861,876 rows fetched 2026-12-06; 3 have a placeholder BIN (2000000, 3000000, 5000000, each
  on an unrelated building) and are not keyed; no duplicate BINs.
- Counts within 10 m, buildings (class 1 / class 2 / future high tides): Limited current 6,543 / 6,028 / 0; Moderate
  current 13,522 / 12,493 / 0; Moderate 2050 14,467 / 13,698 / 3,328; Extreme 2080 74,022 / 103,068 / 18,001.
- 206,464 buildings written (any class or tides in some scenario, or in the study area: 16,785), 1,198 files,
  28 MB, at most 124 KB a file.

## Rules on the page

M-1 to M-4 in `page_mine`'s docstring; the curve rules are the Brooklyn study's BD-1..BD-4 and BD-6. Class 1 is read
at 4 in and 1 ft on the ground and shown as a range; class 2 at 1 ft and shown as "at least".

## Corrections to the brief

- The building elevation table already had a data card (`nyc-building-elevation-subgrade`); the brief said one was
  needed. The card describes the Brooklyn box and a sample; the citywide fetch of today is recorded in
  `citywide/query.json` in the cache but not yet in the card.
- PLUTO is fetched citywide and the curve inputs are computed in advance, so the page asks PLUTO nothing live.
- Building class, floors and basement follow `assets.exposures` A-2 to A-5, with two simplifications: without
  footprints, a "single building" lot is `numbldgs == 1`, and on a lot with several buildings every building takes
  the floors of the tallest (flagged on the page).

## Open for Yuri

- Merge, which puts the page on GitHub Pages; 28 MB of data files enter `main`.
- Whether the Analyse page drops "Draft, not reviewed" (kept).
- The address search service has no data card (it is a service, nothing from it is kept); a note or a card.
- The building elevation table's CSV export answered with `Deprecation` and `Sunset: 22 Dec 2026` headers
  (probe of 2026-12-06); unclear what is being retired.
- The gallery's seven records without a verdict: f1-assets, f5, f5-who-saw, f6, c10, c8, c9.
- The second flood page (`page2.py`) still says "Every stage writes a check record"; not changed.
