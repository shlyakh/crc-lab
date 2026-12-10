# W6: Brooklyn detailed tier joined by BIN

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:10 of 1:00.
**Verdict: not judged — stop-and-ask reached.** 7.1% of the study's buildings do not join by BIN, above the plan's
5% limit. The strict BIN join is built and used in the table (no fallback key chosen); the choice of a fallback is
Yuri's (options below). Cut line: none (W6 is not cut).

## What was built

- `citywide/tiers.py`: `read_detailed()` (F6 `buildings.csv`, `LocNumber` = `B-<BIN>`, equal to `lab_bin` in
  `assets_oed.csv` for all 17,744 rows) and `join(bins, detailed, city_bins)`: by BIN only; a BIN missing from the
  table or duplicated in F6 is listed with a reason, never forced. Columns `detailed_eal_usd` (F6 event-table EAL,
  2026 USD), `detailed_value_usd` (F6 mid value), `detailed_why` (F6's failure where joined without an EAL),
  `detailed_joined`, `tier` (`both` where a detailed EAL exists, else `screening`).
- Tests (`tests/flood/test_citywide_tiers.py`): every study building joins to exactly one row or is listed with
  a reason; a BIN duplicated in F6 never gets a value; on the real data the joined buildings' screening columns
  equal the engine's run on them alone. Pass.

## Counts

| | Buildings |
|---|---|
| F6 buildings | 17,744 |
| joined by BIN | 16,477 (92.9%) |
| of which with a detailed EAL (`tier = both`) | 16,228 |
| of which joined, F6 has no EAL (`detailed_why` = F6 failure) | 249 |
| not joined: BIN not in the city's building elevation table (bsin-59hv) | 1,257 |
| not joined: BIN in that table but not in the page's records | 10 |
| duplicates (a BIN twice in F6) | 0 |
| page records flagged in the study area but not in F6 | 311 (screening only) |

The 1,267 unjoined: 529 are minor structures (sheds, garages; feature code 5110), 668 have no F6 EAL, 177 an EAL
of 0, 422 an EAL above 0, together $6.36 M a year of F6's $88.78 M (7.2%). None has a placeholder BIN. They are
listed in the data card with the reason.

## Detailed against screening, joined buildings (rain only; F6 is the rain study)

Both priced at F6's own mid value, so the comparison isolates hazard and curve (dollars at the citywide value are in
W4). Screening is the baseline rain EAL, low and high.

| Group | Buildings | Detailed EAL ($/yr) | Screening low | Screening high | Detailed / low | Detailed / high | Detailed > 0 | Screening > 0 |
|---|---|---|---|---|---|---|---|---|
| residential | 14,087 | 67,180,423 | 24,884,703 | 35,622,981 | 2.70 | 1.89 | 4,501 | 922 |
| commercial | 972 | 9,237,598 | 1,695,328 | 3,608,174 | 5.45 | 2.56 | 452 | 80 |
| industrial | 523 | 2,868,352 | 688,029 | 1,471,247 | 4.17 | 1.95 | 253 | 36 |
| other | 459 | 2,083,737 | 300,345 | 901,485 | 6.94 | 2.31 | 129 | 15 |
| unknown occupancy | 143 | 945,136 | — | — | — | — | 60 | 0 |
| all with both | 16,184 | 82,315,246 | 27,568,405 | 41,603,887 | 2.99 | 1.98 | | |

The detailed model finds loss at about five times as many buildings as the map classes (the maps start at 4 in on
the ground within 10 m; the model wets buildings at shallower depths and in more storms), and about twice to three
times the dollars. This is the comparison the notebook will show.

## Stop and ask (plan W6): 7.1% do not join by BIN

Options for Yuri:
1. **Keep the strict BIN join (built, in the table now).** List the 1,267 in the data card; the detailed tier
   covers 16,228 buildings and 92.8% of F6's dollars.
2. **Add the unjoined study buildings as their own rows** (`tier = detailed`), from F6's own position, occupancy and
   value, with empty screening columns. Keeps every F6 dollar in the table; adds rows the city's table does not
   have (529 of them minor structures).
3. **Fallback key** by BBL plus nearest point to a citywide row of the same lot. Risks putting a shed's EAL on the
   main building; the plan says not to choose it without Yuri.
4. Drop minor structures from the count (they are not buildings in the city's table): 738 of 17,215 = 4.3% then
   fail, under the 5% limit; the rest as option 1.
