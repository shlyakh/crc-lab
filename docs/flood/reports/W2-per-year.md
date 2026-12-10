# W2: rain and storm tide per year through CRC

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:15 of 2:00. **Verdict: pass.** Cut line not taken:
rain goes through CRC (no numpy trapezoid).

## What was built

- `risk/rain_frequency.py` (new; only `risk/` imports crc, FG1): `expected_annual_ratio(aeps, ratios)` builds
  a CRC `QuantileCurve` of damage ratio on non-exceedance `1 - AEP` (`coastal_crc.quantile_curve`), completes it
  as the lab does (`coastal_crc.completed`) and reads CRC's mean (`Statistic.MEAN`); `expected_annual_ratios`
  sends each distinct row once.
- `risk/coastal_crc.py`: `completed_from_supplied` and `grid_ground_expectation`. The page's storm-tide grid starts
  at the 1-year level (non-exceedance 0); where that level is above the ground, CRC refuses a completion that
  replaces the supplied endpoint (`ValueError: completion cannot replace an already supplied endpoint`), so the
  supplied value is kept as the lower end. Elsewhere it is exactly `ground_expectation` (test).
- `citywide/engine.py`: `rain_per_year(storm, frequencies)` (WR-3) and `coast_per_year(records)` (WR-4).
  `BASELINE` and `ATLAS14` are module constants, each point tagged [S]/[P] with its source URL (requirements §6,
  §10). Extra columns: `rain_eal_ratio_high_class2_3ft` (class 2 high at 3 ft, D-13 sensitivity),
  `coast_eal_ratio_high` (CHS 95% limit), `coast_curve_id`, `coast_curve_table`, `coast_bfe_ft`, `coast_why`.

## Tests (added to `tests/flood/test_citywide_engine.py`)

- Wet only at Extreme: EAL = 0.055·d (amendment A-1; Atlas 14: 0.5 × 0.045 + 0.01 = 0.0325·d).
- Dry in every scenario: 0, with no reason.
- Four points by hand: the trapezoid plus tail.
- Falling classes carried forward (A-2): (2, 1, ·, 1) integrates as (2, 2, ·, 2); per-storm class stays mapped.
- Baseline ≥ Atlas 14 for every sample building, low and high (869 buildings).
- Storm tide per year equals `coastal_crc.ground_expectation` called directly on every sample building that is dry
  at 1 year (to 1e-12).
All pass.

## Citywide figures (ratios; dollars in W4 once value exists)

Run times: per year 8.2 s, storm tide 66 s.

| Column | Buildings with a figure | Of which > 0 | Sum of ratios (building-equivalents a year) |
|---|---|---|---|
| `rain_eal_ratio_low` (baseline) | 246,544 | 102,518 | 596.5 |
| `rain_eal_ratio_high` (baseline, class 2 to 2 ft) | 246,544 | 116,716 | 893.1 |
| `rain_eal_ratio_high_class2_3ft` | 246,544 | 122,285 | 1,101.9 |
| `rain_eal_ratio_low_atlas14` | 246,544 | 102,518 | 414.2 |
| `rain_eal_ratio_high_atlas14` | 246,544 | 116,716 | 619.9 |
| `coast_eal_ratio` (central) | 87,904 of 92,991 coastal | 81,322 | 644.7 |
| `coast_eal_ratio_high` (95% limit) | 87,904 | | 2,444.9 |

- Rain without a figure: 3,356 (floor height not known 1,732, floors 823, occupancy 801). Carried classes: 935.
- Storm tide without a figure: 5,087 (ground not measured 3,440, floors 852, occupancy 795). VE zone: 438 buildings.
- **Baseline / Atlas 14 = 1.44** (low and high), not the "roughly two" of the expected shape. A finding, not
  tuned: the Extreme point (AEP 0.01, with tail) is the same in both sets and carries most of the loss (177,090
  buildings are wet only there or there too), which dilutes the difference of the two frequent points.
- Page-style storm-tide sum (trapezoid of damage at grid points, as `calc.js`) against CRC's (continuous in depth
  between grid points): 645.1 vs 644.7; largest difference per building 0.010; median relative difference 0.37%.

## Ten largest per-building EALs, for a sanity check

Rain (baseline low): all RES1, one storey, basement, class 2 at every scenario, first floor 2.6 to 9.8 cm above
ground (curve 704): EAL low 0.105 to 0.110, high 0.129 to 0.134, Atlas 14 low 0.096 to 0.101. BINs 3098633,
5050017, 4220380, 5053844, 4220373, 4220372, 4220376, 5080953, 4220378, 4220379 (six in one Queens block,
BBL 4103470xxx).

Storm tide (central): Staten Island east shore and Broad Channel; ground 2.3 to 3.4 ft NAVD88, no basement,
zone AE; damage 1.0 at 1 in 10 years for most. EAL 0.55 to 0.84 (central), 0.97 to 1.0 (95% limit). BINs 5050457
(0.845), 5105891, 5054097, 5105722, 5054527, 5054520, 4458228, 5091503, 5105696, 5105769. **For Yuri:** these are
the bathtub's upper bound (MC-3: no walls, no time for water to travel); the east-shore buildings sit behind
the post-Sandy berms and dunes that the rule ignores. A total-loss ratio above 0.5 a year is not credible as a
loss and is labelled an upper bound in the table.
