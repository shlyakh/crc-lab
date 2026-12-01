# Coastal flood: stage C0 inventory

**Date:** 30 Nov 2026 (23:40 EST). **Branch:** `flood/c0`, made from `main` at `169b4c1`.
**Read with:** `coastal_requirements.md`, `coastal_implementation_plan.md`.
**Verdict:** pass. The inventory is complete and the rain-only regression reproduces.

Disclaimer: Independent screening study using public data. Not endorsed by, or based on non-public
information from, Con Edison, which is named only as the owner of the assets and as a source of public
regulatory filings.

## 1. Regression (the stage's test)

`flood_lab.risk.single_asset.run(site, 0.9, root)` on the 150-run catalogue (M = 1000 years), today:

| Site | LocNumber | Wet years | Deepest lead depth |
|---|---|---|---|
| Hudson Avenue (lead) | S-383102724 | 3.3% | 0.504 m |
| Farragut | S-339711332 | 6.7% | 0.433 m |
| Plymouth | S-383110539 | 4.2% | 0.171 m |
| Water Street | S-250386730 | 0.2% | 0.059 m |

The lead site matches the plan's figures (3.3%, 0.50 m). These four rows become the regression fixture
of FR-7.

## 2. What the repo has, against the plan's eight steps

| Step | Found | Where |
|---|---|---|
| 1. SFINCS setup | Base model, 800 × 800 cells of 5 m, EPSG:32618, sub-grid tables from 0.5 m pixels. SFINCS 2.5.0 (Docker image `deltares/sfincs-cpu:sfincs-v2.5.0-Hautacam`, linux/amd64 on an arm64 Mac). HydroMT-SFINCS 2.0.0, HydroMT 1.4.1, in a separate builder environment (`uv run --no-project`). | `src/flood_lab/hazard/sfincs_model.py`, `run_sfincs.py`; `data/cache/flood/f3/model/base/` |
| 2. Assets | Six OSM records, five kept, four named: the four of this study. Outlines are polygons. | `site/flood/data/substations.geojson`, `src/flood_lab/assets/substation_review.toml` |
| 3. Curve families | The plan's four, under the repo's names: `low` (Nirandjan), `high` (Williams max), `williams_min`, `bor`. | `src/flood_lab/curves/curves.yaml`, `envelope.py`, `risk/crc_adapter.py` |
| 4. Loss code | `event_loss.substation_tables` → `event_loss.annual` → `f7_run.component_eal`; `benefit_cost.break_even(avoided_eal, rate, years)`; measures `measures.raise_equipment`, `perimeter_wall`. Rate 7% is `benefit_cost.FEMA_RATE`. | `src/flood_lab/risk/` |
| 5. Gallery | One JSON record per check (`records.Record`, `Check.passed` true / false / none). The gallery prints "pass", "fail", "not judged". | `src/flood_lab/records.py`, `gallery.py`, `site/flood/tests/records/` |
| 6. Stage naming | Stages are `F0` to `F13`; records `f7.json`; checks `checks/f7_<slug>.py`; figures `docs/flood/figures/f7/`; reports `docs/flood/reports/F7-<slug>.md`; recipes `just flood-f7`. | `docs/flood/plan.md` |
| 7. CRC providers | crc-sdk 1.1.0 has `NOAAWaterLevels` (NOAA's published exceedance levels and annual extremes at tide stations) and `NOAASeaLevel` (projections). No surge model, no CHS. | `../upstream/crc-sdk/crc_sdk/_observed_sources.py` |
| 8. Run time | See section 4. | `data/cache/flood/f3/runs/*/run_run.json` |

## 3. Where the repo differs from the plan (the repo wins)

| Plan says | Repo has | Adopted |
|---|---|---|
| Modules `coastal/datums.py`, `coastal/hazard.py` | Package `flood_lab` with sub-packages by role | `src/flood_lab/coastal/` (`datums.py`, `hazard.py`, `boundary.py`, `sandy_replay.py`, `ladder.py`, `depth_frequency.py`, `loss.py`); tests `tests/flood/test_c<n>_*.py`; checks `checks/c<n>_<slug>.py`; records `c0.json` … `c7.json`; recipes `just flood-c<n>` |
| Families "Nirandjan, Williams min, Williams max, Bor" | The same four under other names: `low` = Nirandjan, `high` = Williams max, `williams_min`, `bor` | The repo's names. C6 tests `low` ≤ `high`. |
| `QuantileCurve.from_quantiles` | The rain pipeline calls `cf.QuantileCurve(probabilities, values)` | The constructor, as the rain pipeline does |
| "Set mask value 2 on the East River open edge" | Already there: 256 water-level cells where the square's west and north edges cross the river, eight boundary points, level held at 0 m NAVD88 | Reuse the mask and `sfincs.bnd`; only `sfincs.bzs` changes |
| Data under `data/coastal/` | Fetched data lives in `data/cache/flood/<source>/` (git-ignored); committed results in `site/flood/data/<stage>/` | Raw downloads in `data/cache/flood/coastal/`; `provenance.json` and result tables in `site/flood/data/coastal/` |
| One depth per substation, "at the site point and as the maximum over the footprint" | "Lead depth": the depth exceeded on 25 m² of the site's open ground (`at_assets.substation_depths`) | First the lead depth; replaced in C3 by level at the site less the site's ground level (question 5 below). Lead depth and the footprint maximum are stored beside it |
| Gallery sorted by stage | `_stage_key` orders `F<n>` and puts anything else last | C stages follow the F stages; no change needed |

## 4. Run time, and what it means for C2 and C3

| Run | Simulated | Wall time |
|---|---|---|
| Uniform rain, 20 runs | 1.5 to 3 h | 107 to 630 s |
| Ida replay | 18 h | 1,570 s |
| 29 Sep 2023 replay | 30 h | 1,819 s |

- A replay of 27 to 31 October 2012 with a 6-hour spin-up is about 102 simulated hours: 1.5 to 2.5 hours
  of wall time at these rates, one run.
- The river is 1.6 m deep in the model today (lidar water surface −1.62 m, boundary at 0 m). Real
  bathymetry of 10 to 15 m would cut the time step by about a factor of three.
- Nine ladder runs of that length do not fit a 2-hour box, even four at a time.

**Adopted for C2 and C3, both recorded as choices [P]:**
1. Each run covers 24 hours centred on the peak (6-hour spin-up included), not four days. The square is
   4 km wide and fills within one tide; the peak is what the transfer function reads.
2. Runs go four at a time (8 cores, 8 GB given to Docker; one run peaks near 1.1 GB).
3. CUDEM is merged under the river cells for the replay only if one timed run shows the ladder still fits.
   If not, the lidar river stays and the record says so: for a still-water level over 4 km the depth of
   the channel changes the timing of the peak by minutes, not its height.

The first replay run is the measurement. If it shows the ladder cannot fit even at five rungs, the bathtub
of C4 becomes the transfer function, labelled.

## 5. Finding before any run: three of the four sites sit above the hazard curve

Ground inside each outline, 1 m lidar, m NAVD88:

| Site | Lowest | 5th percentile | Median | Highest |
|---|---|---|---|---|
| Farragut | 2.89 (open ground; a slip at the edge reads −1.61) | 2.89 | 3.18 | 4.90 |
| Plymouth | 4.58 | 5.26 | 6.48 | 8.16 |
| Hudson Avenue | 5.42 | 6.09 | 7.12 | 9.12 |
| Water Street | 8.44 | 8.82 | 9.29 | 10.77 |

Planning levels from §12.1, CHS save point 13898 mean, shifted +0.10 m to 2026: 100-year 3.70 m,
500-year 4.85 m, 1000-year 5.37 m.

- **Water Street** is dry at the top of the ladder (5.5 m) by about 3 m. This is one of the plan's stops.
- **Hudson Avenue** is dry at the 1000-year level and barely touched at 5.5 m.
- **Plymouth** is first touched between the 250-year and 500-year levels, on its lowest corner only.
- **Farragut** is the only site the sea reaches at ordinary return periods, as the plan's prior says
  (lowest ground 2.93 m in the filing, 2.89 m in the lidar).

So the coastal result will be, in effect, a Farragut result, with the other three reported as "dry to the
1000-year cap". The requirements' opening line, that all four sites sit beside the East River and rain
alone is not a fair test, holds for Farragut and not for Water Street or Hudson Avenue. Nothing is
tuned towards the prior; the ladder decides.

## 6. Questions for the owner (the build continues on the default)

| # | Question | Default taken |
|---|---|---|
| 1 | Water Street is dry at 5.5 m (a listed stop). Keep it in the tables as "dry to the cap", or drop it from the coastal part? | Kept, shown as dry, no number invented |
| 2 | The lead site of the rain study is Hudson Avenue; the coastal lead is Farragut. Which site leads the side-by-side table? | Farragut first for coastal and combined, Hudson Avenue kept as the rain lead, both rows shown |
| 3 | 24-hour runs instead of four days (section 4). | Taken |
| 4 | CUDEM only if the timed run allows (section 4). | Taken |
| 5 | The one depth per site. Section 3 first took the rain study's lead depth (25 m² rule); stage C3 found it reads Farragut's river bank as flooding at 1.5 m. | Changed in C3: still-water level at the site less the site's ground level (5th percentile of open ground), as the requirement defines it; see `coastal_questions.md`, Q3 |
