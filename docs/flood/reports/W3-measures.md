# W3: two measures and break-even

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 1:30. **Verdict: pass.** Cut line not taken
(both measures built).

## What was built

- `risk/measures.basement_fill(points)` beside FM1, FM2 and FM8 (same contract: same domain, the curve changes,
  never the depth): ratio 0 below the first floor, the baseline from it up, one `STEP_M` step at 0 [P] (WR-7 as
  written; no source gives a filled building's curve).
- `citywide/measures.py`: `MEASURES` (fill: residential RES1–RES6 with a basement, life `FILL_LIFE` =
  Life(30, 15, 50) [P], "same as FM1; pending Yuri's reading of the BCA Reference Guide" (A-7); dfp3ft: FM8
  `dry_floodproof` at `DFP_HEIGHT_M` = 0.9144 m (3 ft, D-15), reading "zero", non-residential only
  (`measures.non_residential`), life `LIVES["FM8"]` = Life(20, 15, 30) [P]); `run()` modifies every curve of
  `curves.json`, reruns W1–W2 for the buildings in scope and returns avoided rain EAL ratio (baseline
  frequencies, low and high) and avoided storm-tide EAL ratio (central), never added together; `annuity()` =
  `annuity_factor(0.07, main life)`: fill 12.409, dfp3ft 10.594. `MEASURE_COSTS` / `costs_csv()` give the two
  display rows of requirements §6 (`measures.csv`); the FEMA 259 row is 2001 prices, labelled indicative and not
  inflated.
- **New rule [P]:** FM8 "zero" drops the curve at the first floor, so a deeper class can read less damage than a
  shallower one, which CRC's quantile curve refuses. For the measure's per-year integration the damage is carried
  forward over severity as a running maximum (`engine.rain_per_year(carry_damage=True)`), flagged per building
  (`measure_dfp3ft_damage_carried`): 188 buildings. Fill is monotone; it never binds there.

## Tests (`tests/flood/test_citywide_measures.py`)

- `basement_fill` keeps the domain of every curve in `curves.json` (and a toy), ratio 0 at every depth below
  0 − `STEP_M`, the baseline from 0 up.
- Neither basement fill nor FM8 at 0.9144 m raises damage at any depth (4,001 depths per curve).
- FM8 only for non-residential; fill only for residential with a basement; empty occupancy in neither.
- Break-even = avoided EAL × `annuity_factor(0.07, main life)`.
- On 3,000 random buildings: avoided ≥ 0, never above the baseline EAL, empty outside the scope.
All pass.

## Citywide (run 27 s)

Value in dollars comes in W4; here the break-even is a share of the building's replacement value (buildings with
avoided rain EAL > 0, baseline frequencies, 7%, main life).

| Measure | Group | Buildings in scope | Avoided rain EAL > 0 | Median break-even / value, low | high | Avoided storm-tide EAL > 0 |
|---|---|---|---|---|---|---|
| Basement fill | residential | 177,913 | 71,474 | 0.027 | 0.040 | 55,603 |
| Dry floodproofing 3 ft | commercial | 11,072 | 3,193 | 0.026 | 0.051 | 4,038 |
| | industrial | 4,583 | 643 | 0.031 | 0.057 | 2,180 |
| | other | 2,598 | 392 | 0.020 | 0.044 | 679 |

Medians in dollars per occupancy group are in the W4 report.
