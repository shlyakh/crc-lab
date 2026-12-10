# W0: inspect the repo for the citywide table

Date: 2026-12-10. Branch `flood/citywide-w` (from `main` at b1d4e38; crc-sdk 1.2.0, crc-framework 1.2.0).
Time: about 0:10 of 0:30. **Verdict: pass** (the per-building files read back into Python in 0.6 s without a fetch).

## Confirmed names

| Plan name | Repo | Note |
|---|---|---|
| per-building records | `site/flood/data/mine/b/*.json` (committed) | 249,900 buildings, dict keyed by BIN. Keys: `c` (class per scenario, order of `meta.json` `scenarios`: limited-current, moderate-current, moderate-2050, extreme-2080), `t` (future high tides per scenario, only when any: 18,001 records), `bbl`, `zg`, `zf` (feet NAVD88; 0 = not measured), `sg`, `occ`, `cls`, `st`, `stl`, `bs`, `bsp`, `fz`, `fzz`, `bfe`, `sp`, `spd`, `sa` |
| `CLASS_DEPTH_M` | `page_mine.CLASS_DEPTH_M`, `curves.json` `class_depth_m` = {"1": [0.1016, 0.3048], "2": [0.3048, null]} | class 2 high is open-ended on the page (`openEnded`) |
| `calc.js` | `site/flood/mine/calc.js`: `curveFor`, `ratioAt`, `lossRows`, `coastalCurveFor`, `coastalLoss` | `coastalLoss` sums a trapezoid over 1/T on the 62-point `grid_y` plus the cap's tail, central and high |
| CRC impacts | `risk/crc_adapter.impact`, `risk/coastal_crc.floor_impacts`, `ratios`, `quantile_curve`, `completed`, `expectation`, `ground_expectation` | |
| coastal ground curve | `coastal/buildings_loss.ground_points` (rules folded into a depth-above-ground curve) | used with `ground_expectation` as C10 does |
| measures | `risk/measures.dry_floodproof` (FM8, `FM8_HEIGHT_M` = 0.9 [P]), `non_residential` | basement fill is new |
| break-even | `risk/benefit_cost.annuity_factor`, `break_even`, `FEMA_RATE` = 0.07 [S], `LIVES` FM1 Life(30,15,50), FM2 Life(50,30,50), FM8 Life(20,15,30), all [P] | |
| value | `assets/exposures.hazus_cost` (2022 $/ft², Table 6-2/6-3 [S]) and `to_2026` (V-2, CWCCIS, `HAZUS_QUARTER` 4Q22 [P]) | |
| Brooklyn tier | `site/flood/data/f6/buildings.csv` (17,744 rows, `LocNumber` = `B-<BIN>` or `S-...`), `assets_oed.csv` (`lab_bin`), `exposures.csv` | |
| data card | `flood_lab.data_cards` builds cards from `src/flood_lab/facts/*.toml` | |
| package rule | `tests/flood/test_package_rules.py` (FG1): only `sources/` and `risk/` import crc | `citywide/` keeps to it |

## Per-building inputs: enough for WR-2 and WR-4, not for WR-5 or the place columns

- WR-2 (rain per storm): class, occupancy, storeys, basement and first-floor height (`zf - zg`) are all there.
  Counts: occupancy 247,620; storeys 245,612; basement 249,900 (Y 179,673, N 70,227); ground and floor not
  measured (0) for 4,823.
- WR-4 (coastal): `fz`, `fzz`, `bfe`, `sp` on 92,991 records; save-point levels in `site/flood/data/mine/coastal/`.
- Missing: floor area (no `bldgarea` in the cached PLUTO, which holds only bbl, bldgclass, numbldgs, numfloors,
  unitsres, bsmtcode, version), lat/lon, borough, NTA. Sources: PLUTO `bldgarea` fetched from NYC Open Data
  64uk-42ks (amendment 6); lat/lon from the city's building elevation table that `page_mine` reads
  (`sources.citywide.read_bes`, cached); borough from the BBL's first digit; NTA 2020 from
  `data/cache/flood/nyc-nta-2020/nta2020.geojson` (262 NTAs, all five boroughs; covers the city).
- Lots with several buildings: 21,276 buildings share a BBL. The cached footprints
  (`data/cache/flood/nyc-building-footprints/footprints-box.geojson`) cover only the Brooklyn study box
  (22,960 footprints): outside it, a shared lot's floor area cannot be split by footprint and the value stays
  empty with a reason (amendment 6).

## Checks of the facts given

- Class counts per scenario (0/1/2): limited 237,329 / 6,543 / 6,028; moderate-current 223,885 / 13,522 /
  12,493; moderate-2050 221,735 / 14,467 / 13,698; extreme-2080 72,810 / 74,022 / 103,068.
- 935 buildings have classes that fall with severity over (limited, moderate-current, extreme-2080).
- Future high tides: 0, 0, 3,328, 18,001 per scenario; with a class as well at the same scenario: 0, 0, 345, 3,380.
- CRC probe: `QuantileCurve([0.5, 0.8, 0.9, 0.99], [0, 0, 0, d])` completed with `metrics.complete` and read
  through `Statistic.MEAN` gives 0.055·d, the §6 trapezoid plus tail; 23 µs a building, so the citywide run
  through CRC is cheap.

## Differences from the requirements, and decisions (amendments of 10 Dec 2026, Yuri)

| # | Decision | Tag |
|---|---|---|
| A-1 | W2 test: a building wet only at Extreme gets EAL = d × (0.5 × 0.09 + 0.01) = 0.055·d under §6 (trapezoid plus tail), not 0.01·d as the plan said. | rule |
| A-2 | Classes that fall with severity: the per-year integration uses the running maximum over Limited → Moderate → Extreme; per-storm columns stay as mapped; flag `rain_class_carried`. | [P] |
| A-3 | Future high tides are not a rain depth: they add nothing to rain loss; where the class is 0 and the flag is set, `_why` = "future high tides (tidal); see coastal". `calc.js` uses the class whatever the tidal flag (the page notes the tidal flooding is not in the estimate), so Python matches it per storm where a class is mapped. | rule |
| A-4 | Class 2 high depth: Python uses `CLASS2_HIGH_M` = 0.6096 m [P] (D-13), 0.9144 m as sensitivity; the page stays open-ended. Parity compares low ratios and `why` for all classes, high ratios for class 1, and asserts the page's class 2 high is open-ended. | [P] |
| A-5 | Rain frequency curves go through `risk/` only (a new function in `risk/`); `citywide/` never imports crc. | rule |
| A-6 | PLUTO `bldgarea` fetched from 64uk-42ks into a new cache folder; shared lots split by footprint area share [P] where the cached footprints join by BIN, else empty with a reason; lat/lon from the city table, borough from the BBL, NTA by spatial join. | [P] for the split |
| A-7 | Basement fill project life Life(30, 15, 50) [P], "same as FM1; pending Yuri's reading of the BCA Reference Guide". | [P] |
| A-8 | W4 builds the release files and notes; `just flood-nyc-release` prints the `gh release create` command and does not run it. | rule |
| A-9 | W5: Yuri runs the Colab install test; the agent writes it and runs the main notebook locally. | rule |

Decision D-20 (Yuri, 10 Dec 2026, after the build; requirements §9): every placeholder introduced in W0–W4 is
agreed as a placeholder and stays labelled [P]: class 2 high end 0.6096 m (0.9144 m sensitivity), the 0.5 AEP
anchor, the 0.01 tail, the running maximum of classes (A-2), the running maximum of a measure's damage (W3), the
basement-fill curve (W3), `FILL_LIFE` Life(30, 15, 50) (A-7; the note on Yuri's reading of the BCA Reference Guide
stays, since the placeholder is agreed, not a source) and the footprint-area share (A-6).

Other notes:
- FM8 at 3 ft: the citywide measure uses 0.9144 m (3 ft exactly, D-15), not `FM8_HEIGHT_M` = 0.9 m.
- First-floor height: the page rounds it to 0.01 ft before use (`mine.js` `setInputs`); Python uses
  `(zf - zg) × 0.3048` unrounded. The parity test feeds both sides the same height.
- Coastal per year: WR-4 asks for CRC's `ground_expectation` (continuous in depth between grid points); the page
  sums a trapezoid of damage at grid points. They differ slightly; W2 reports the difference and keeps CRC's.
