# Report 13: statewide hail v1, composite and measures (Stage S)

Branch `hail/next` · **reviewed and accepted by Yuri on 2026-12-16**, built 2026-12-18 · **regional screening**. Every number is read from `docs/reports/13-statewide.data.json`, written by `python -m crc_lab.impacts.report13` from the statewide run's outputs (`CRC_RADAR_AREA=texas`; `docs/reports/8-radar-hail-texas.data.json`, `data/assets/radar_r_texas/v1_loss.json`, `data/assets/composite_texas/summary.json`, `data/assets/measures_texas/summary.json`) and the published data files of reports 10, 11 and 12. Plan: `docs/plan-statewide.md` (decisions S-a to S-e agreed by Yuri on 2026-12-16). Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. Wind and tornado curves are placeholders [P]. Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds.

## In short

- **Plants**: 250 ($45.2 B): the study area's 146 ($30.3 B) and 104 in the rest of Texas ($15.0 B), each in exactly one of 7 bands of longitude (§1).
- **Hail, radar event sets** (expected annual loss): v1 $1,511.8 M statewide (north $1,165.2 M, rest $346.6 M); v0 $812.5 M (north $621.9 M, rest $190.6 M).
- **Composite** (hail v1, thunderstorm wind [P], tornado [P]): $1,652.6 M statewide, north $1,279.5 M, rest $373.1 M. Wind is convective only (S-c).
- **Measures**: the largest single one, M4 (thicker glass at repowering: 3.2/2.0 glass-glass), avoids $1,261.7 M a year statewide (north $968.3 M, rest $293.4 M); all in §5.
- **The north is unchanged**: its 146 plants keep their bands and event sets; largest relative difference from the study area's own run: per-plant v0 0, per-plant v1 0, a case's total 0; against the published reports: cases 2.2e-16, composite 0, measures 0 (§7).
- **S-a check** (not a refit): 306 southern pairs with MESH >= 19 mm and a report, no lightning rule; 59.2% of their reports lie at or below the northern conversion's median (northern pairs without lightning 50.1%, with lightning 50.1%) (§6).
- **Night conversion** (R13, §8, a sensitivity; the main case stays daytime, R-e): v1 statewide $1,511.8 M by day, $1,049.2 M with the night fit on every event (lower bound), $1,385.2 M at the measured night share f = 0.274; composite $1,652.6 M, $1,199.7 M, $1,528.6 M.

## 1. Bands (S-b)

The study area keeps its three bands (report 8 §5) with the same plants; the other plants take bands read from the MRMS profile (MRMS pixels with daily MESH >= 29 mm (<= 127 mm) per km² per year, MRMS eras, 6.20 years), box means by 1 degree of longitude. Each band's swaths are those centred in its core box + 1° (clipped to the radar caches' box), transposed over the core box + 1°. Edges [P].

| Band | Region | Core box (W, S, E, N) | Swath domain | MRMS rate in the core | Plants | Value | v0 EAL | v1 EAL | Edges |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B1 | north study area | -103.1, 31, -99, 36.5 | -104.1, 30, -98, 37 | 0.270 | 59 | $15.1 B | $323.3 M | $602.1 M | [P] report 8 §5 |
| B2 | north study area | -99, 31, -96, 36.5 | -100, 30, -95, 37 | 0.225 | 66 | $9.7 B | $226.6 M | $419.8 M | [P] report 8 §5 |
| B3 | north study area | -96, 31, -93.5, 36.5 | -97, 30, -93, 37 | 0.104 | 21 | $5.5 B | $72.1 M | $143.4 M | [P] report 8 §5 |
| W | rest of Texas | -106.65, 29, -104, 32 | -107, 28, -103, 33 | 0.025 | 11 | $0.9 B | $5.3 M | $9.7 M | [P] Stage S, hail_profile |
| S1 | rest of Texas | -104, 25.8, -99, 32 | -105, 25.5, -98, 33 | 0.208 | 20 | $4.2 B | $68.3 M | $124.5 M | [P] Stage S, hail_profile |
| S2 | rest of Texas | -99, 25.8, -97, 31 | -100, 25.5, -96, 32 | 0.112 | 46 | $3.8 B | $61.4 M | $109.8 M | [P] Stage S, hail_profile |
| S3 | rest of Texas | -97, 25.8, -93.5, 31 | -98, 25.5, -93, 32 | 0.053 | 27 | $6.1 B | $55.6 M | $102.5 M | [P] Stage S, hail_profile |
| All | | | | | 250 | $45.2 B | $812.5 M | $1,511.8 M | |

Plants outside the study area north of 31 N: 12 (all west of its edge at 103.1 W, 31.15-31.98 N, 103.11-106.43 W): 2 in S1, 10 in W. None lies north of 36.5 N or east of 93.5 W.

Profile south of 31 N (25.8-31 N) and in the far west (31-32 N), pixels >= 29 mm per km² per year:

| Longitude | 107-106 W | 106-105 W | 105-104 W | 104-103 W | 103-102 W | 102-101 W | 101-100 W | 100-99 W | 99-98 W | 98-97 W | 97-96 W | 96-95 W | 95-94 W | 94-93 W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| South of 31 N | 0.007 | 0.006 | 0.009 | 0.072 | 0.216 | 0.250 | 0.249 | 0.207 | 0.117 | 0.106 | 0.050 | 0.051 | 0.056 | 0.062 |
| 31-32 N | 0.013 | 0.022 | 0.071 | 0.209 | 0.241 |  |  |  |  |  |  |  |  |  |

Box means take in the parts of each box outside Texas (Mexico, the Gulf, New Mexico), as the north's profile did; west of 104 W the radar beam is high over the mountains and part of the low rate may be coverage, not climate [I].

## 2. Hail loss statewide: v0 and the v1 cases (S.3)

Each plant's loss on its band's event set (10,000 synthetic years, the same seed as the north's); north = bands B1-B3, rest = W and S1-S3. The study area's published figure (report 10) beside its part here.

| Case | Texas | North | Rest | North, report 10 | Relative difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| v0 | $812.5 M | $621.9 M | $190.6 M | $621.9 M | 0 |
| v1 | $1,511.8 M | $1,165.2 M | $346.6 M | $1,165.2 M | 2.2e-16 |
| v1, wind first (trigger 37.3 mph) | $2,006.4 M | $1,546.4 M | $460.0 M | $1,546.4 M | 0 |
| v1, elastic (no inelastic correction) | $1,189.1 M | $915.1 M | $274.0 M | $915.1 M | 0 |
| v1, inelastic read as x3.2 at 75° | $2,131.6 M | $1,647.4 M | $484.2 M | $1,647.4 M | 2.2e-16 |
| v1, calm (no wind) | $1,164.9 M | $892.8 M | $272.1 M | $892.8 M | 1.1e-16 |
| v1, stow faces away from the wind | $685.2 M | $528.3 M | $156.9 M | $528.3 M | 0 |
| v1, stones drift at half the gust | $1,264.4 M | $971.3 M | $293.0 M | $971.3 M | 1.1e-16 |
| v1, momentum instead of energy | $1,397.4 M | $1,074.9 M | $322.5 M | $1,074.9 M | 0 |
| v1, vendor alert (Xweather) | $1,254.7 M | $966.9 M | $287.7 M | $966.9 M | 0 |
| v1, MRMS MESH alert | $1,665.6 M | $1,283.9 M | $381.7 M | $1,283.9 M | 0 |
| v1, 18 min needed to stow | $1,694.9 M | $1,306.4 M | $388.4 M | $1,306.4 M | 0 |
| v1, gusts of all eras | $1,487.5 M | $1,146.2 M | $341.3 M | $1,146.2 M | 0 |
| v1, v0's stow chance 0.8 | $1,467.9 M | $1,131.4 M | $336.5 M | $1,131.4 M | 0 |

## 3. By region, mounting and glass

| Region | Group | Plants | Value | v0 EAL | v1 EAL | v1 as % of value |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| north | fixed | 20 | $0.9 B | $18.3 M | $29.9 M | 3.28% |
| north | tracker | 126 | $29.3 B | $603.6 M | $1,135.3 M | 3.87% |
| rest | fixed | 13 | $0.1 B | $1.7 M | $2.2 M | 1.83% |
| rest | tracker | 91 | $14.9 B | $188.9 M | $344.4 M | 2.32% |
| north | glass_backsheet_3.2 | 45 | $5.0 B | $25.6 M | $70.8 M | 1.41% |
| north | glass_glass_2.0 | 101 | $25.2 B | $596.3 M | $1,094.5 M | 4.34% |
| rest | glass_backsheet_3.2 | 34 | $1.3 B | $5.3 M | $13.1 M | 0.99% |
| rest | glass_glass_2.0 | 70 | $13.6 B | $185.3 M | $333.5 M | 2.44% |
| North (study area, bands B1-B3) | all | 146 | $30.3 B | $621.9 M | $1,165.2 M | 3.85% |
| Rest of Texas (W, S1-S3) | all | 104 | $15.0 B | $190.6 M | $346.6 M | 2.31% |
| Texas | all | 250 | $45.2 B | $812.5 M | $1,511.8 M | 3.34% |

## 4. Composite (Stage CA) statewide

Hail v1 on modules, thunderstorm wind [P] on modules and racking, tornado [P] on every exposed component, each component capped at its value a year (report 11). The study area's plants keep the wind and tornado draws they have in report 11 (their seeds do not depend on the other plants); the others draw their own.

| Region | Plants | Value | Hail | Thunderstorm wind [P], convective only | Tornado [P] | Composite EAL | 1-in-100, sum of plants | Lost revenue (separate) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| North (study area, bands B1-B3) | 146 | $30.3 B | $1,154.6 M | $108.9 M | $16.0 M | $1,279.5 M | $9,721.5 M | $18.4 M |
| Rest of Texas (W, S1-S3) | 104 | $15.0 B | $344.9 M | $25.4 M | $2.8 M | $373.1 M | $4,080.5 M | $5.2 M |
| Texas | 250 | $45.2 B | $1,499.4 M | $134.4 M | $18.8 M | $1,652.6 M | $13,802.0 M | $23.6 M |
| North, report 11 | | | $1,154.6 M | $108.9 M | $16.0 M | $1,279.5 M | | $18.4 M |

Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds.

By band and by mounting:

| Group | Plants | Value | Hail | Thunderstorm wind [P], convective only | Tornado [P] | Composite EAL |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | 59 | $15.1 B | $595.4 M | $78.7 M | $4.4 M | $678.5 M |
| B2 | 66 | $9.7 B | $416.3 M | $24.7 M | $5.5 M | $446.5 M |
| B3 | 21 | $5.5 B | $142.9 M | $5.5 M | $6.1 M | $154.6 M |
| S1 | 20 | $4.2 B | $123.7 M | $9.9 M | $0.3 M | $133.9 M |
| S2 | 46 | $3.8 B | $109.1 M | $6.4 M | $0.7 M | $116.2 M |
| S3 | 27 | $6.1 B | $102.3 M | $6.7 M | $1.8 M | $110.8 M |
| W | 11 | $0.9 B | $9.7 M | $2.4 M | $0.1 M | $12.2 M |
| fixed | 33 | $1.0 B | $31.1 M | $0.0 M | $0.8 M | $31.9 M |
| tracker | 217 | $44.2 B | $1,468.4 M | $134.4 M | $18.0 M | $1,620.7 M |
| glass_backsheet_3.2 | 79 | $6.3 B | $83.8 M | $24.4 M | $1.4 M | $109.6 M |
| glass_glass_2.0 | 171 | $38.9 B | $1,415.6 M | $110.0 M | $17.4 M | $1,543.0 M |

Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds.

## 5. Measures (Stage M) statewide

Each measure is a hail case on the same band event sets inside the composite, with the same wind and tornado draws as the base (report 12). Base: $1,652.6 M for 250 plants (34,779 MW AC). Break-even: present value at 7% over 20 years of the avoided loss, over the AC capacity of the plants the measure applies to; not a recommendation.

| ID | Measure | Plants it applies to | Avoided EAL, Texas | North | Rest | North, report 12 | % of base, Texas | % of base, rest | Break-even c/W AC, Texas | Rest |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | Stow with the wind behind it | 217 | $696.8 M | $534.8 M | $161.9 M | $534.8 M | 42.2% | 43.4% | 21.72 | 15.02 |
| M1 bound | M1 upper bound: every stow face fully away from the wind | 250 | $815.0 M | $627.1 M | $187.9 M | $627.1 M | 49.3% | 50.4% | 24.83 | 17.29 |
| M2 | Steeper hail stow 60° to 75° (new build) | 217 | $348.8 M | $266.8 M | $82.0 M | $266.8 M | 21.1% | 22.0% | 10.87 | 7.61 |
| M3 | More reliable stow: vendor alert | 217 | $249.8 M | $192.0 M | $57.7 M | $192.0 M | 15.1% | 15.5% | 7.79 | 5.36 |
| M3 p0.95 | More reliable stow: stow chance 0.95 | 217 | $256.1 M | $196.9 M | $59.2 M | $196.9 M | 15.5% | 15.9% | 7.98 | 5.49 |
| M4 | Thicker glass at repowering: 3.2/2.0 glass-glass | 171 | $1,261.7 M | $968.3 M | $293.4 M | $968.3 M | 76.3% | 78.6% | 44.70 | 29.62 |
| M4 4.0 | Thicker glass at repowering: 4.0 mm (sensitivity) | 171 | $1,377.1 M | $1,055.5 M | $321.6 M | $1,055.5 M | 83.3% | 86.2% | 48.79 | 32.46 |
| M5 | Keep the hail-first rule (against wind first) | 217 | $459.8 M | $351.8 M | $108.1 M | $351.8 M | 21.8% | 22.5% | 14.33 | 10.02 |
| M1+M2 | M1 + M2 | 217 | $860.8 M | $658.7 M | $202.1 M | $658.7 M | 52.1% | 54.2% | 26.83 | 18.75 |
| M1+M3 | M1 + M3 (vendor alert) | 217 | $1,115.2 M | $857.1 M | $258.0 M | $857.1 M | 67.5% | 69.2% | 34.76 | 23.93 |
| M2+M4 | M2 + M4 | 227 | $1,320.9 M | $1,014.7 M | $306.2 M | $1,014.7 M | 79.9% | 82.1% | 40.43 | 28.38 |
| M1+M2+M3+M4 | M1 + M2 + M3 (vendor alert) + M4 | 227 | $1,466.7 M | $1,129.1 M | $337.6 M | $1,129.1 M | 88.7% | 90.5% | 44.89 | 31.29 |

Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds. Measures change hail only; wind enters through the component cap.

## 6. S-a check: the northern conversion against southern pairs

Pairs built as the north's (daytime MRMS maximum per H3 r6 unit and day against the largest daytime Storm Events hail report) in the 621 masked units of Texas outside the study area (22,436 km²), without the lightning rule (no lightning is pulled there, S-d). Nothing is refitted: the shares below say where the southern reports fall against the northern conversion's quantile lines at their MESH; if the conversion described them, each share would be near its level. The southern fit is shown for comparison only.

| Pairs | Pairs (unit-days) | MESH >= 19 mm with a report | MESH without a report | Report without MESH | Report p10 / p50 / p90, mm | MESH p50, mm | Median report / MESH | Share at or below the northern q0.1 / 0.25 / 0.5 / 0.75 / 0.9 |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Rest of Texas, no lightning | 218,592 | 306 | 2,594 | 93 | 23.9 / 25.4 / 50.8 | 37.2 | 0.888 | 8% / 14% / 59% / 83% / 92% |
| North, no lightning | 149,410 | 627 | 3,053 | 222 | 25.4 / 31.8 / 63.5 | 34.1 | 1.028 | 8% / 11% / 50% / 75% / 90% |
| North, lightning (the fit's pairs) | 149,410 | 627 | 2,879 | 222 | 25.4 / 31.8 / 63.5 | 34.1 | 1.028 | 8% / 11% / 50% / 75% / 90% |

In the north the lightning rule removes no pair with a report (627 hits with and without it); it removes only MESH without a report, so the two northern rows agree in every share.

Size at MESH (mm, quantiles 0.1 / 0.25 / 0.5 / 0.75 / 0.9) of the northern conversion and, for comparison only, of fits to each pair set:

| MESH, mm | Rest of Texas, no lightning | North, no lightning | North, lightning (used) |
| ---: | --- | --- | --- |
| 25 | 21.9 / 25.4 / 26.4 / 32.7 / 43.8 | 21.9 / 25.4 / 28.3 / 37.7 / 48.9 | 21.9 / 25.4 / 28.3 / 37.7 / 48.9 |
| 38 | 23.3 / 25.4 / 32 / 41.9 / 54.6 | 23.6 / 25.4 / 35.1 / 47.3 / 59.1 | 23.6 / 25.4 / 35.1 / 47.3 / 59.1 |
| 51 | 24.3 / 25.4 / 36.6 / 50 / 63.8 | 24.8 / 25.4 / 40.9 / 55.5 / 67.5 | 24.8 / 25.4 / 40.9 / 55.5 / 67.5 |
| 64 | 25 / 25.4 / 40.7 / 57.2 / 72 | 25.4 / 25.8 / 45.9 / 62.7 / 74.9 | 25.4 / 25.8 / 45.9 / 62.7 / 74.9 |
| 76 | 25.4 / 25.6 / 44 / 63.4 / 78.8 | 25.4 / 26.6 / 50.1 / 68.9 / 81 | 25.4 / 26.6 / 50.1 / 68.9 / 81 |
| 102 | 25.4 / 26.7 / 50.4 / 75.6 / 92.1 | 25.4 / 28 / 58.3 / 80.8 / 92.5 | 25.4 / 28 / 58.3 / 80.8 / 92.5 |
| 127 | 25.4 / 27.6 / 55.7 / 86.2 / 103.4 | 25.4 / 29.1 / 65.2 / 91 / 102.2 | 25.4 / 29.1 / 65.2 / 91 / 102.2 |

## 7. Calibration and the north

The statewide run takes its calibration in the northern Texas study area 31-36.5 N 93.5-103.1 W (`area.CAL_CORE`): the pairs, the conversion, the lightning cache (main source glm), the environmental filter and the domains D0-D2 of the era map and the weights are the north's. Conversion equal to `data/assets/radar_r_north/conversion.json`: True; filter coefficients equal to the north's data file: True.

North reproduction against `data/assets/radar_r_north` (the study area's own run): 146 plants (reference 146), same bands: True; largest relative difference per plant v0 0, v1 0; 22 cases, largest relative difference of a case total 0; within 1e-9: True. The band event sets depend only on the band's library (swaths centred in the band's domain), the calibration, the band's plants and the seed; the statewide catalogue window holds the same swaths in those domains.

## 8. Sensitivity: the night conversion (R13; added after the review of 2026-12-16, reviewed and accepted by Yuri on 2026-12-18)

The main case keeps the daytime conversion for every hour (decision R-e), so reports 10-12 and the Risk and Methods tabs do not change. Here the statewide band event sets are run once more with the conversion fitted on the night pairs (report 7 §13.3) applied to every event: the same catalogue, libraries, seed, placements, MESH perturbations and probability levels u, only the conversion swapped (`crc_lab.radar.night`, built 2026-12-17). That is the lower bound "all hail at night" [I]. The realistic case is the mix (1 − f) × day + f × night, exact in expectation since each event would take one conversion or the other; f is the night share of significant swaths [I].

**f**: in the MRMS years with daytime files (2020-10-15 to 2025-12-31), a pixel-day with MESH >= 19 mm is a night pixel when its 24-hour MESH (12-12 UTC) exceeds its daytime MESH (12:00-03:00 UTC), as the night pairs define it; a swath (8-connected, >= 4 pixels, cut to the box) is a night swath when its largest pixel is. Both are lower bounds on night hail (a pixel whose night peak stayed below its day peak counts as day).

| Box | Days | Night swaths | Night pixel-days >= 19 mm | Night share >= 29 mm | Night share >= 51 mm | Days left out: missing hours / no daytime file |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| North (study area, 31-36.5 N, 93.5-103.1 W) | 1,010 | 7,610 of 25,380 (30.0%) | 538,896 of 1,881,944 (28.6%) | 25.1% | 22.7% | 4 / 0 |
| Texas (25.8-36.5 N, 93.5-106.65 W) | 1,364 | 13,074 of 47,765 (27.4%) | 901,304 of 3,338,753 (27.0%) | 24.4% | 23.5% | 8 / 0 |

Used: **f = 0.274**, the statewide share of swaths (13,074 of 47,765) [I]: an event of the event set is one swath, and the plants are statewide; the north (the calibration area) gives 30.0% of swaths, and the pixel-day shares are 27.0% statewide and 28.6% in the north. Wendt & Jirak find about 40% of significant MESH at night [S] (report 7 §13.3); their window and definition differ from ours, which is a lower bound.

**Night fit beside the day fit** (size at MESH, mm, quantiles 0.1 / 0.25 / 0.5 / 0.75 / 0.9; day 627 pairs, night 110 pairs, from 1195 unit-days with night MESH >= 19 mm and 180 with a night report):

| MESH, mm | Day (main, R-e) | Night (R13) |
| ---: | --- | --- |
| 25 | 21.9 / 25.4 / 28.3 / 37.7 / 48.9 | 20.5 / 25.4 / 26.1 / 31 / 45.4 |
| 38 | 23.6 / 25.4 / 35.1 / 47.3 / 59.1 | 23.7 / 25.4 / 30.9 / 40.5 / 52.2 |
| 51 | 24.8 / 25.4 / 40.9 / 55.5 / 67.5 | 25.4 / 26.1 / 34.8 / 48.9 / 57.5 |
| 64 | 25.4 / 25.8 / 45.9 / 62.7 / 74.9 | 25.4 / 28.2 / 38.1 / 56.6 / 62 |
| 76 | 25.4 / 26.6 / 50.1 / 68.9 / 81 | 25.4 / 29.9 / 40.8 / 63.2 / 65.7 |
| 102 | 25.4 / 28 / 58.3 / 80.8 / 92.5 | 25.4 / 33 / 46 / 72.5 / 76.4 |
| 127 | 25.4 / 29.1 / 65.2 / 91 / 102.2 | 25.4 / 35.6 / 50.2 / 77.9 / 87.9 |

With 110 night pairs the night fit is a check, not a replacement: it bounds the effect, it does not take the daytime conversion's place.

**Hail, composite and measures** (expected annual loss; mix at f = 0.274). v1 statewide: $1,511.8 M by day, $1,049.2 M at night (-30.6%), $1,385.2 M mixed.

| Quantity | Texas, day | Texas, night | Texas, mix | North, day | North, night | North, mix | Rest, day | Rest, night | Rest, mix |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hail v1 | $1,511.8 M | $1,049.2 M | $1,385.2 M | $1,165.2 M | $806.4 M | $1,067.0 M | $346.6 M | $242.8 M | $318.2 M |
| Hail v0 (comparison) | $812.5 M | $489.6 M | $724.1 M | $621.9 M | $374.1 M | $554.1 M | $190.6 M | $115.5 M | $170.1 M |
| Composite (hail v1, wind [P], tornado [P]) | $1,652.6 M | $1,199.7 M | $1,528.6 M | $1,279.5 M | $929.0 M | $1,183.6 M | $373.1 M | $270.7 M | $345.1 M |

Avoided loss of the measures (each on the same events, inside the composite):

| Measure | Texas, day | Texas, night | Texas, mix | North, day | North, night | North, mix | Rest, day | Rest, night | Rest, mix |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 (single) | $696.8 M | $510.7 M | $645.8 M | $534.8 M | $390.9 M | $495.4 M | $161.9 M | $119.7 M | $150.4 M |
| M1 bound (bound) | $815.0 M | $573.3 M | $748.9 M | $627.1 M | $440.1 M | $575.9 M | $187.9 M | $133.1 M | $172.9 M |
| M2 (single) | $348.8 M | $244.8 M | $320.3 M | $266.8 M | $187.0 M | $244.9 M | $82.0 M | $57.8 M | $75.4 M |
| M3 (single) | $249.8 M | $189.7 M | $233.3 M | $192.0 M | $145.5 M | $179.3 M | $57.7 M | $44.2 M | $54.0 M |
| M3 p0.95 (variant) | $256.1 M | $194.5 M | $239.2 M | $196.9 M | $149.2 M | $183.8 M | $59.2 M | $45.3 M | $55.4 M |
| M4 (single) | $1,261.7 M | $948.9 M | $1,176.1 M | $968.3 M | $727.3 M | $902.3 M | $293.4 M | $221.7 M | $273.8 M |
| M4 4.0 (sensitivity) | $1,377.1 M | $996.3 M | $1,272.8 M | $1,055.5 M | $762.6 M | $975.3 M | $321.6 M | $233.7 M | $297.5 M |
| M5 (single) | $459.8 M | $350.7 M | $430.0 M | $351.8 M | $268.2 M | $328.9 M | $108.1 M | $82.5 M | $101.1 M |
| M1+M2 (combination) | $860.8 M | $593.6 M | $787.7 M | $658.7 M | $453.3 M | $602.5 M | $202.1 M | $140.3 M | $185.2 M |
| M1+M3 (combination) | $1,115.2 M | $819.1 M | $1,034.1 M | $857.1 M | $627.5 M | $794.3 M | $258.0 M | $191.6 M | $239.9 M |
| M2+M4 (combination) | $1,320.9 M | $974.0 M | $1,226.0 M | $1,014.7 M | $747.0 M | $941.4 M | $306.2 M | $227.0 M | $284.6 M |
| M1+M2+M3+M4 (combination) | $1,466.7 M | $1,032.8 M | $1,347.9 M | $1,129.1 M | $793.4 M | $1,037.2 M | $337.6 M | $239.4 M | $310.7 M |

Check: the daytime conversion run again on bands B3, W, S3 (59 plants, 826 plant-cases) gives the main run's year losses exactly: True (largest relative EAL difference 0); the night run's band libraries equal the main run's. Cases run at night: 14 (v0, v1 and the measures' cases). Run time 12 min (night_share 4 s, night_fit 4 s, catalogue 146 s, environment 5 s, day_check 108 s, night_bands 481 s). Thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds.

## 9. Limits

- **One conversion statewide** [D] S-a: the MESH-to-size conversion fitted on northern, lightning-confirmed pairs is applied to the south (§6 is a check, not a correction).
- **Tropical cyclones out** [D] S-c: thunderstorm wind is convective only: tropical cyclones are not in the gust fits (S-c), so coastal plants' wind loss leaves out hurricane winds. Most exposed: band S3 (the coast, Houston) and the Lower Valley.
- **Wind and tornado** [P]: the v0 curves and the 0.40 : 0.15 split are placeholders, as in report 11; the composite's draws are independent of hail [P].
- **Gust given hail** (v1's stow cases) is Stage J's, from the study area's swaths and stations, applied statewide [I].
- **Band edges** [P], from box means that include pixels outside Texas; the environmental weights are fitted in the north and applied to southern swaths [I].
- The one-domain run over the whole state (domain L_D1) is a comparison only: the state is not homogeneous in hail frequency; the plants' loss is their band's.
- Report 8's sensitivities were not run statewide (`--quick`); the size-conversion range of report 12 is the north's.
- Regional screening: a cell is about 253 km²; plant losses are screening values, not a site assessment. After this review the Risk tab shows v1, with v0 as the comparison (S-e).

## 10. Rebuild

```sh
CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r   # the study area first (its files are the reproduction check's reference)
CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.stage_r --quick   # 15 min here; data/assets/radar_r_texas/, docs/reports/8-radar-hail-texas.data.json, docs/data-cards/radar-texas/
uv run python -m crc_lab.impacts.composite --area texas   # data/assets/composite_texas/
uv run python -m crc_lab.impacts.measures --area texas    # data/assets/measures_texas/
uv run python -m crc_lab.impacts.report13                 # this report and its data file
```

§8 (R13) needs, before `report13`, `just r13-night`: `CRC_RADAR_AREA=texas uv run python -m crc_lab.radar.night` (data/assets/radar_r_texas/night/), `composite --area texas --night` and `measures --area texas --night` (data/assets/composite_texas_night/, measures_texas_night/); without them §8 says it was not run.

`just statewide` runs the last four. Timings of the statewide Stage R run (s): pairs 120, conversion_and_skill 2, night_check 4, catalogue 100, environment 4, s_a_check 6, simulation 201, loss 8, bands 478.
