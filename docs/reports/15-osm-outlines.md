# Report 15: OpenStreetMap array outlines for plants USPVDB lacks (display only)

Built 2026-12-18 on branch `solar/story`, at Yuri's word the same day ("Yes. lets add OSM"). Draft, awaiting review.

## What

65 of the 250 plants have no array polygon: they are in the EIA list and not in USPVDB v4.0 (release
`uspvdb_v4_0_20260414`), nearly all online in 2025-26. The Risk tab showed only their dot, and the plant panel said
"polygon: none yet (area estimated from capacity)". OpenStreetMap maps many of them as `power=plant` with
`plant:source=solar` and the EIA plant id in `ref:US:EIA`.

- **Snapshot** `src/crc_lab/assets/osm_outlines.py`: `python -m crc_lab.assets.osm_outlines --fetch` queries the
  Overpass API (`overpass-api.de`, User-Agent `crc-lab/1.0`) once for the Texas ways and relations with those tags,
  keeps the plants of `site/data/assets/plants.json` whose `polygon` is false, builds valid (multi)polygons with
  shapely (relations: outer and inner members merged into rings, inner rings cut out) and writes
  `src/crc_lab/assets/reference/osm_solar_outlines.geojson` (one feature per plant: asset and EIA id, the OSM
  element type, id, name, version and timestamp, the offset from the EIA position, other EIA plants on the same
  element) and the data card `osm_solar_outlines.card.json` (source, query, date fetched, licence, coverage, known
  biases). The build never fetches; without `--fetch` the module only prints the card's coverage.
- **Risk layer** `src/crc_lab/risk_layer.py`: where USPVDB has no polygon, the committed OSM outline is used,
  simplified with the same `OUTLINE_TOLERANCE_DEG` (0.0004°, about 40 m). `plants_detail.json` gains
  `outline_source` (`"USPVDB"`, `"OpenStreetMap"` or null) and, for OSM, `outline_osm` (elements, date fetched,
  licence, attribution, plants sharing the outline); the panel's polygon line reads "none in USPVDB; outline shown from
  OpenStreetMap (ODbL), area for the loss estimated from capacity". `plants.json` is unchanged: its `polygon` flag
  still means a USPVDB polygon.
- **Page** `site/hail/risk.js`: for an OSM outline the plant panel says "Outline © OpenStreetMap contributors (ODbL),
  shown only: USPVDB has no polygon, and the area used for the loss is estimated from capacity", linked to
  openstreetmap.org/copyright; the map legend names the outline's source ("Array outline (USPVDB)" or "(OpenStreetMap,
  © OpenStreetMap contributors)") and shows the row only when the plant has an outline.
- **Story**: its close-ups are chosen "among plants with a USPVDB array outline"; `page_solar.closeups` now checks
  `outline_source` so an OSM outline can never qualify. The rule and the two plants are unchanged, so the story
  carries no OSM outline and needs no attribution.

## Coverage (from the card)

| | plants | MW AC |
|---|---:|---:|
| without a USPVDB polygon | 65 | 11,946.6 |
| with an OSM outline by `ref:US:EIA` | 25 | 6,901.1 |
| drawn (outline within 5 km of the EIA position) | 22 | 5,871.1 |

- Hornet Solar (eia-65463, 600 MW) is drawn from relation 20340411 "Hornet Solar (TX)" (version 1, 2026-03-17).
- Not drawn: Delilah Solar Energy LLC (eia-63194), Samson Solar Energy (eia-63211) and Parliament Solar (eia-69320):
  their OSM outlines lie 20.1, 22.0 and 24.1 km from the EIA position. They stay in the file; which position is right
  is not checked.
- Shared outlines: relation 21411115 carries Swift Air Solar II and III (eia-68587, 68588), relation 21411114 Rockhound
  A, C and D (eia-68592 to 68594). Each of these plants shows the outline of the whole site, and its panel names the
  other plants.
- The probe of the morning counted 20 matching plants; the extra 5 are the shared ones, whose tag holds several ids
  separated by `;`.

## Licence

OpenStreetMap data, ODbL 1.0, © OpenStreetMap contributors. The attribution is shown wherever an OSM outline is shown
(plant panel and legend). The committed GeoJSON is a derived database and stays under ODbL.

## Display only

No loss, area, exposure or value figure changes. `plants.json` regenerated equal to the committed file except
`built_at` (restored to the committed file). In `plants_detail.json` only `outline`, `outline_source`,
`outline_osm` and the polygon text differ, and only for the 22 plants; all 185 USPVDB outlines are as before.
`results.json` and `story.json` regenerate unchanged. `tests/test_risk_layer.py::test_osm_outlines_changed_no_figure`
keeps this as a test against commit `e7b50e3` (skipped where git history is missing).

## Checks

- Tests: `tests/test_risk_layer.py` (the agreement test now checks `outline_source` against the `polygon` flag; new:
  figures unchanged, reference file and card agree, relation assembly on a synthetic relation).
- `tools/smoke.mjs`: "Hornet Solar draws its OpenStreetMap outline with the attribution" (deep link
  `hail/#tab=risk&plant=eia-65463`; the `sel-outline` layer has rings, the panel and legend carry the attribution).
- `check_site`, `just regen`, `tools/ci.sh`.

## Limits

Volunteer-mapped; the footprint may include the fence line, roads and the substation rather than the arrays; not
checked against imagery; matched on `ref:US:EIA` only. The snapshot is of 2026-12-18 and is refreshed only by running
the fetcher again.

## Update 2026-12-20: far outlines in the EIA county, and the outline above the dot

Open items 2 and 3 of `docs/briefs/status-2026-12-19.md`, on Yuri's word the same day ("fix items 2 and 3").

**Far outlines (item 2).** The three outlines 20-24 km off were checked against EIA's own record (EIA-860 via
PUDL, `data/cache/eia/generators_pv_TX.parquet`) and the 2020 census tracts:

| Plant | EIA county / city | EIA lat/lon falls in | OSM outline falls in | Drawn |
|---|---|---|---|---|
| Delilah Solar Energy (eia-63194) | Red River / Bogota | Franklin | Red River | yes |
| Parliament Solar (eia-69320) | Waller / Waller | Waller (coordinates given to 3 decimals) | Waller | yes |
| Samson Solar Energy (eia-63211) | Franklin / Cunningham | Franklin | Lamar | no |

[I] For Delilah the EIA coordinates disagree with EIA's own county, and the outline lies beside Delilah Solar Energy
II (eia-63884), whose outline is 1.5 km from its EIA position. For Samson, EIA's county (Franklin) and city
(Cunningham, a town in Lamar County) disagree with each other; the outline lies about 2 km from Cunningham. Not
checked against imagery.

Rule, in `osm_outlines.place`: an outline is drawn when it lies within 5 km of the EIA position, or farther off when
the county it overlaps most is the county EIA lists for the plant. Each feature now carries `eia_county`,
`outline_county` and `drawn_because`; the card lists the far plants drawn and the one not drawn.
`python -m crc_lab.assets.osm_outlines --recheck` applies the rule to the committed snapshot without fetching (the
snapshot of 2026-12-18 is unchanged otherwise). Coverage now: 24 plants drawn, 6,651.1 MW AC.

The plant's dot, its report circle and every hail figure still use the EIA position. For Delilah and Parliament
that position is likely wrong; moving it is a rebuild of the hazard stages (not done, needs the built outputs). The
plant panel says so: "The outline lies 20 km from the plant's dot (its EIA position), in Red River County, the
county EIA lists for the plant, so the EIA coordinates are likely off; the report circle and every hail figure use
the EIA position." Selecting the plant fits the map to the report circle and the outline together.

**Outline under the dot (item 3).** Selecting a plant fits the map to its report circle (Hornet: r = 20.7 km), where a
600 MW dot (12 px plus the selection ring) covered most of the 4 km outline, which was drawn below the dots. Now the
selected plant's outline is drawn above the plant dots, its own dot shrinks to 3 px when its outline lies at the dot
(USPVDB or near OSM outlines), and the name label sits above the outline's northern edge.

**Builds.** `python -m crc_lab.risk_layer --outlines-only` refreshes only the OSM outlines in the committed
`plants_detail.json` (display only; needs no built outputs). Changed: Delilah and Parliament gain `outline`,
`outline_source`, `outline_osm` and the polygon text; the 22 earlier OSM plants gain `offset_from_eia_point_km` and
`far_in_eia_county` in `outline_osm`; nothing else. `test_osm_outlines_changed_no_figure` still passes against
`e7b50e3`. New tests: `test_osm_place_draws_far_outline_only_in_the_eia_county`,
`test_refresh_outlines_touches_only_osm_outlines`; smoke: "Hornet Solar: outline above the plant dots, small selected
dot", "Delilah Solar: far OpenStreetMap outline drawn in view, with the EIA position caveat".
