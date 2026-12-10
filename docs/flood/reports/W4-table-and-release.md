# W4: table, data card, release files flood-nyc-v0.1

Date: 2026-12-10. Branch `flood/citywide-w`. Time: about 0:25 of 1:30. **Verdict: pass (files built; not
published).** Cut line not taken: Parquet and CSV both written. The release is not created: `just
flood-nyc-release` builds and prints the `gh release create` command for Yuri (amendment A-8).

## What was built

- `sources/citywide.py`: `fetch_pluto_area` / `read_pluto_area` (amendment A-6). Query: NYC Open Data `64uk-42ks`,
  `$select=bbl,bldgarea,numbldgs,version`, `$order=bbl`, pages of 200,000; 858,312 rows, all version 26v3 (as the
  cached table the page read), fetched 2026-12-10, 5 pages into `data/cache/flood/nyc-pluto/citywide-area/` with
  `query.json` (address, rows, bytes, sha256 of each page; first page sha256 11b57dbbd901…). The sha256 list is
  also in the release `meta.json`.
- `citywide/value.py`: place (lat/lon from the city table `bsin-59hv` by BIN; borough from the BBL's first digit;
  NTA 2020 by point-in-polygon on `nyc-nta-2020/nta2020.geojson`) and value (Hazus mid cost per ft² × PLUTO
  `bldgarea`, 2022 → 2026 USD as the Brooklyn study does; lot split by footprint share [P] inside the Brooklyn
  box only).
- `citywide/table.py`: `COLUMNS` (requirements §7 plus the extra columns listed in W1–W3 and W6), `build`,
  `write` (atomic), `meta.json`, `measures.csv`, `detailed_unjoined.csv`, `DATA_CARD.md`.
  `python -m flood_lab.citywide.table [--fetch] [--require-clean]`; ~2 min (rain 11 s, storm tide 63 s,
  measures 28 s).
- `data_cards.release_card(meta, columns)`: the data card (and release notes) from `meta.json` with the repo's
  `cell` escaping, its own marker line so the facts-card generator never touches it. It lives in the release
  folder, not in `docs/flood/data-cards/` (it depends on the cache, which `just regen` must not).
- `just flood-nyc-release [tag]`: refuses a dirty tree (`--require-clean`, tracked files), builds into
  `data/release/<tag>/` (now git-ignored), prints the publish command.
- Tests (`tests/flood/test_citywide_table.py`): every §7 column with its kind; a dollar twin for every ratio
  column; on the built table: kinds, `bin` unique, `release` = tag on every row, every `*_usd` empty where
  `value_usd` is empty and exactly where value or ratio is empty (except `detailed_*_usd`, from F6); value and
  floor-area rules on toy lots; the skill's generated `columns.md` is current. Pass.

Files (release `flood-nyc-v0.1`): Parquet 32.7 MB, CSV 244.7 MB, 249,900 rows, 117 columns.

## A rule changed while building

PLUTO `numbldgs` counts every footprint on a lot, garages and sheds too. Using it to decide "shared lot" left
66,051 buildings without a value; the rule is now "several BINs of the city's elevation table on the BBL" (the
definition behind the 21,276 of W0), and a lot with one such building takes the lot's whole floor area (which can
include a garage's). Value then exists for 227,821 buildings.

## Key counts

| | Buildings |
|---|---|
| in the table | 249,900 (Brooklyn 102,452; Queens 90,622; Staten Island 30,846; Bronx 18,049; Manhattan 7,931) |
| rain EAL figure (ratio) | 246,544 (102,518 above 0); without 3,356: floor height 1,732, floors 823, occupancy 801 |
| storm tide: near FEMA areas / with figure | 92,991 / 87,904; without 5,087: ground not measured 3,440, floors 852, occupancy 795 |
| value | 227,821 (2,452 split by footprint share); without 22,079: shared lot outside the Brooklyn box 18,665, occupancy 2,280, PLUTO floor area 0 or missing 1,060, RES1 storeys 74 |
| no NTA (point outside every NTA polygon) | 122 |
| tier both / screening | 16,228 / 233,672 |

## Citywide totals ($ a year, 2026 USD, buildings with a value)

| | Total |
|---|---|
| Rain, baseline, low to high (class 2 to 2 ft) | 331,978,885 to 506,683,117 |
| Rain, baseline, high with class 2 to 3 ft | 632,771,625 |
| Rain, Atlas 14, low to high | 228,495,171 to 348,206,251 |
| Storm tide, central (bathtub upper bound) | 544,207,746 |
| Storm tide, CHS 95% limit | 2,374,203,723 |
| Brooklyn detailed tier (F6), joined buildings | 82,416,619 |

By group (rain low / high; storm tide): residential 317.7 M / 468.5 M; 397.0 M. Commercial 10.5 M / 27.2 M; 105.8 M.
Industrial 1.6 M / 4.3 M; 34.5 M. Other 2.2 M / 6.7 M; 7.0 M. Most rain loss sits in residential buildings (96%),
as the expected shape said.

## Measures in dollars (W3 continued)

Median break-even (7%, main life [P]) over buildings where the measure avoids rain loss (baseline, low end):

| Measure | Group | In scope | Avoided rain EAL > 0 | Median break-even ($) |
|---|---|---|---|---|
| Basement fill (30 years [P]) | residential | 177,913 | 70,332 | 7,553 |
| Dry floodproofing 3 ft (20 years [P]) | commercial | 11,072 | | 12,452 |
| | industrial | 4,583 | | 17,223 |
| | other | 2,598 | | 27,332 |
| | all non-residential | 18,253 | 3,328 | 14,209 |

Against storm tide (separately, never added): median break-even 2,040 (fill, 54,100 homes) and 9,027 (dfp3ft,
4,994 buildings). Published fill cost: $8,500 to $30,000 per home (FloodHelpNY): the median home with rain loss
breaks even just under the low end.

## Detailed against screening at the citywide value

At the citywide value (not F6's), detailed / screening rain EAL for joined buildings: residential 3.2 (low) and 2.3
(high); commercial 41.6 and 15.0; industrial 10.0 and 4.3; other 8.4 and 2.4. The large commercial ratio comes
from the value: F6 prices commercial buildings with NSI values and footprint × storeys, the citywide table with
PLUTO floor area of the lot (empty where the lot is shared outside the box). W6 gives the comparison at F6's own
value (commercial 5.5 and 2.6).

## For Yuri

- Publish with the printed command when you are ready; the notebook reads the release by URL in Colab and the
  local build elsewhere (W5).
- `meta.json` `detailed_tier` and the data card state the Brooklyn study buildings not joined (D-19): 1,267 of
  17,744 (7.1%), 738 of 17,145 without minor structures (4.3%), holding $6.36 M a year of F6's $88.78 M.
- The release was built from commit recorded in `meta.json`; rebuild with `just flood-nyc-release` after merging.
