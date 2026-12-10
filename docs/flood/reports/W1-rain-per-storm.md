# W1: rain per storm in Python, parity with the page

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 2:00. **Verdict: pass.** Cut line: none taken.

## What was built

- `src/flood_lab/citywide/engine.py`: `read_records()` (the 249,900 page records and `curves.json` read back
  in 1.6 s), `rain_per_storm(records)` (WR-2), `pick` (`calc.js` `curveFor` / `coastalCurveFor`), `Ratios`
  (a depth on the ground to a damage ratio: BD-1/BD-6 dry under 0.05 m, BD-2 less first-floor height, BD-3
  below the curve, BD-4 above it; the ratio itself is CRC's `Impact.evaluate` on the Hazus curve built by
  `coastal_crc.floor_impacts`).
- Constants: `CLASS2_HIGH_M` = 0.6096 m [P] (D-13), `CLASS2_HIGH_SENS_M` = 0.9144 m [P]; `WET_M` = 0.05 m [P]
  (BD-6, the coastal and rain studies' threshold); `TIDAL_WHY` (amendment A-3).
- Per scenario: `rain_<scenario>_class`, `_tidal`, `_depth_low_m`, `_depth_high_m`, `_ratio_low`, `_ratio_high`,
  `_why`; per building `ffh_m`, `curve_id`, `soid`, `curve_why`.

## Tests (`tests/flood/test_citywide_engine.py`)

- Sample: 869 buildings drawn with seed 20261210 from the committed records: up to 25 per (occupancy group incl.
  unknown, basement Y/N, deepest class 0/1/2) and 25 each with future high tides, no first-floor height, no
  storeys, falling classes, a storm-tide save point. Every group, both basement values and classes 0, 1, 2 at
  every scenario are present (asserted).
- Parity with `calc.js` through node, within 1e-9: low ratio for every building and scenario (3,476 rows), high
  ratio for classes 0 and 1, and for class 2 the page's high is null and open-ended wherever it reads the curve
  (amendment A-4); `why` equal everywhere except where Python says `TIDAL_WHY`, where the page has `tidal`
  set, class 0 and an empty `why`. **Passes.**
- Also checked against the page: the storm-tide rows at 1 in 10, 100 and 500 years (`coastalLoss`, central)
  for every sample building with a save point, and the coastal curve picked.
- Toy-curve unit tests (offline, no data): class 2 high end at 2 ft, tidal without class is not rain, reasons in
  the page's order (first-floor height, then curve), BD-3 with and without a basement.

## Citywide run

Read 1.6 s, per storm 1.3 s (249,900 buildings, 4 scenarios).

| Scenario | Buildings with class 1 or 2 | With a ratio | Without | Why (without) | Tidal, no class |
|---|---|---|---|---|---|
| limited-current | 12,571 | 12,284 | 287 | floor height 161, floors 64, occupancy 62 | 0 |
| moderate-current | 26,015 | 25,459 | 556 | floor height 298, floors 130, occupancy 128 | 0 |
| moderate-2050 | 28,165 | 27,540 | 625 | floor height 334, floors 146, occupancy 145 | 2,983 |
| extreme-2080 | 177,090 | 173,813 | 3,277 | floor height 1,680, floors 821, occupancy 776 | 14,621 |

No building fell to "outside the curve" or "no Hazus curve". NPCC4 prior: 30,690 (Moderate) and 206,859
(Extreme) buildings exposed to more than 4 in; the map counts here are 26,015 and 177,090: the same order.

## Notes

- The page rounds the first-floor height to 0.01 ft before use (`mine.js` `setInputs`); Python does not. The
  parity test gives both sides the same height, so a page figure can differ from the table by the effect of
  at most 0.005 ft.
- Python computes a class 2 high ratio at 2 ft (D-13) that the page does not show.
