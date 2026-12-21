# Mozambique flood lab: requirements

**Status:** accepted for planning, 14 Dec 2026. Added to the repo 15 Dec 2026. Questions Q3 to Q9 in section 12 are open and run on their build defaults.\
**Path:** `docs/flood/mozambique_requirements.md`\
**Companion:** `docs/flood/mozambique_implementation_plan.md`.\
**Stage prefix:** M (Mozambique), alongside the existing F and C stages. Stage M0 checks naming against `docs/flood`; the repo wins.\
**Revised:** 15 Dec 2026 after review (branch `docs/mozambique-review`): Massingir release cases from `docs/research/mozambique-massingir-releases-checked.md`; GloFAS versions; terrain in Scope A.\
**Terms:** "stage" means a work stage (M0 to M14). The height of the river at a gauge is the *water level* (in hydrology, the gauge stage), in metres above the gauge zero; other terms follow `docs/flood/terminology.md`.

**Disclaimer, to print on every output:** Independent screening study using public data. Not an official flood hazard map and not endorsed by any Mozambican authority.

## 1. Purpose and question

The flood lab covers rain and coastal flooding in Brooklyn. This work extends it to river flooding in a data-poor country and tests the result against three observed floods at Chókwè on the Limpopo: February 2000, January 2013 and January 2026.

It answers four questions:

1. Countrywide: how many people, buildings and hectares of cropland sit inside the published river flood maps, by province and return period?
2. At Chókwè: how well does the published map match the January 2026 flood?
3. At Chókwè: does an open 2D model built from global data match the three floods better than the published map?
4. What damage does the verified model give for buildings, cropland, population and infrastructure, and how does it compare with reported losses?

The main aim is verification. Every result carries a verdict, and poor scores are published as found.

## 2. Decisions already made

- Audience: the CRC team first, then a wide public audience. Algorithms and data must be checkable; figures and walkthroughs must be publication quality.
- CRC stays the engine (section 4). Hazard enters as CRC datasets, damage through CRC impact functions.
- Fluvial hazard is staged: published return-period maps for the country, then an own 2D model for Chókwè only.
- Exposure covers buildings, cropland, population and infrastructure.
- Open, redistributable data only in the shipped pipeline. Non-commercial or on-request data is benchmark-only and kept apart.
- Present-day hazard only. Climate change is a later stage.
- Tune on 2013; use 2000 as a water-level check only; hold out 2026.
- Budget: about 16.5 hours for Scope A and about 115 hours for Scope B. Hours are estimates.

## 3. Scope

|  | Content |
| --- | --- |
| **In, Scope A (about 16.5 h)** | Stages M0 to M4. JRC river flood maps for Mozambique through crc-sdk; exposed people, buildings and cropland by province; first Chókwè score of the JRC map against the 2026 satellite extent, with uncertainty intervals; one page and gallery entries. |
| **In, Scope B (about 115 h)** | Stages M5 to M11. Chókwè SFINCS model with dikes; multi-source truth set with depth; flow forcing with a three-source envelope and five Massingir release cases; tuning on 2013 with 2000 as a water-level check; held-out 2026 run; sensitivity and dike breach replay; damage for four exposure classes; event-loss table; walkthroughs. |
| **Later, each needs its own go-ahead** | M12 machine-learning transfer benchmark. M13 multi-site event set and clustering. M14 climate storylines. See section 13. |
| **Out** | Coastal and cyclone-surge flooding; pluvial flooding in Maputo and Beira; own hydrological model of the Limpopo; dam-operation modelling beyond release cases; prediction of dike failure; forecasting; parametric triggers. |

## 4. Use of the CRC framework

CRC 1.2.0 (crc-sdk and crc-framework) holds the hazard curves, assets, damage functions and loss distributions. Hydraulics, scoring and event losses are lab code around it. Entries marked "repo" were read from `docs/flood/crc-1.0-mapping.md`, `AGENTS.md` and the source-validation files on 14 Dec 2026; entries marked "M0" must be confirmed in stage M0.

**4.1 Data that already passes through crc-sdk**

| Dataset | crc-sdk entry point | State in this repo | What Mozambique adds |
| --- | --- | --- | --- |
| JRC river flood hazard maps | `JRC(product=JRC.Product.GLOFAS).select(area=Bounds(...)).read()` | Verified pixel by pixel in five areas (Texas, Houston, Austin, Fremont, Rhine); regression test on four boxes at 1.2.0; validation tier "not assessed" (repo) | First read over an African country; first comparison of this source with an observed flood, which is validation-tier evidence for the source project. Check 0 (15 Dec 2026): a Chókwè and Guijá box read through crc-sdk 1.2.0 matches the lab's independent reader in all 110,392 pixels; maps 2.1.2, built on the GloFAS v4.0 reanalysis |
| CHIRPS monthly rainfall | `CHIRPS` | Tier 3, not used; could not run on the build Mac (repo) | Optional context for event rainfall; not required |
| ERA5 extremes | `ERA5` | Draft at crc-sdk 0.11; port to 1.x pending; do not run (repo) | Not used |
| IBTrACS cyclone tracks | `IBTrACS` | Assessed (repo) | Context only; cyclone flooding is out of scope |

Known behaviour of the JRC provider that this work must handle (repo findings register):

| Finding | Behaviour | Requirement that handles it |
| --- | --- | --- |
| CRC-023-JRC | A pixel with one depth, or a depth that falls at a longer return period, gets no row | FR-2 counts dropped pixels per tile |
| CRC-024-JRC | A box outside coverage returns nothing and reports success | FR-2 checks coverage independently |
| CRC-019-JRC | The publisher's permanent-water mask is not read | FR-3 reads masks from the publisher's files with the lab's independent reader |
| CRC-022-JRC | Each pixel becomes a polygon in a Python loop; 600,000 cells took 99 s | FR-2 reads the country in tiles and aggregates per tile |

**4.2 Data this work brings into CRC through its own-data recipes**

| New content | CRC call | Stage |
| --- | --- | --- |
| Chókwè depth-frequency curves from SFINCS return-period runs | `Dataset.from_raster` (one GeoTIFF per non-exceedance probability; every cell non-decreasing first) | M10 |
| Buildings, crop parcels or cells, roads, bridges, power and health assets | `Assets` (WGS84 points) | M2, M10 |
| Damage curves: JRC Africa, Englhardt classes, Metuge cases, infrastructure curves | `Impact.tabulated`; tables must reach the largest depth met | M10 |
| Damage at known event depths | `Impact.evaluate` | M10 |
| Expected annual damage and damage distribution per asset | `QuantileCurve.complete`, `Impact.expectation`, `Impact.pushforward` | M10 |
| Loss distribution, exceedance curve, VaR and CVaR | `Distribution.empirical` and its statistics | M10 |
| Observed flood extents and structure lines | `Layer.from_table` (shown and joined, not evaluated) | M3, M6 |
| Flow and water-level series | `Observations.from_table` | M7 |

**4.3 What stays outside CRC**

| Function | Where it lives | Reason |
| --- | --- | --- |
| Hydraulic simulation | `flood_lab` with SFINCS | CRC holds results, not solvers |
| Event losses for 2000, 2013 and 2026 | `crc_event_loss` (lab extension) | CRC 1.x has no event set or event-loss table (repo) |
| Extent and depth scoring, bootstrap intervals | `flood_lab` checks | CRC gives no interval on a result (repo) |
| Damage that depends on two inputs (rice: depth and duration) | Lab code that reduces to a damage ratio per asset, then `Impact` for the rest | `Impact.tabulated` takes one input; a two-input impact is an M0 check |
| River flow reanalyses (GloFAS v4.0 and v5.0, GRRR, GEOGLOWS) | Lab fetchers; annual maxima and return levels through `Observations.from_table` and CRC's fit | crc-sdk 1.2.0 serves discharge only from USGS and HYDAT gauges (checked 15 Dec 2026) |

**4.4 What this work could add to CRC upstream**

- A Mozambique region for the data explorer, as Texas, Fremont and the Rhine were added.
- A validation-tier record for the JRC flood source against the 2026 flood.
- New entries in the findings register if the JRC provider misbehaves on a country-sized read.
- A reusable recipe for bringing a SFINCS return-period stack and its event set into CRC.
- Candidate proposals, not commitments: a two-input impact function; a river-discharge source.

## 5. Functional requirements

**Scope A**

| ID | Stage | Requirement | Acceptance criterion |
| --- | --- | --- | --- |
| FR-1 | M0 | Inventory of repo conventions and CRC calls needed; licence page read for every source in section 6; requests sent for benchmark-only data. | Inventory file complete; existing JRC and Brooklyn regressions pass unchanged. |
| FR-2 | M1 | Read the JRC maps for Mozambique through the crc-sdk `JRC` provider at 10, 20, 50, 75, 100, 200 and 500 years, in tiles. | National boundary covered; dropped pixels counted per tile; an empty tile is confirmed against the publisher's coverage; existing JRC regression unchanged. |
| FR-3 | M1 | Record GloFAS and JRC map versions. The publisher's files stand at 2.1.2 (README of 12 Jan 2026), built on the GloFAS v4.0 reanalysis, and crc-sdk 1.2.0 reads that version (check 0, 15 Dec 2026). No map built on GloFAS v5.0 has been published. Read the permanent-water and spurious-depth layers from the publisher's files with the independent reader. | Every count is reported with and without the spurious-depth mask. |
| FR-4 | M1, M2 | A data card for every source, in the `flood_lab.facts` format, with licence read from the primary page. | A licence conflict is recorded as "differs", not resolved by assumption. |
| FR-5 | M2 | Countrywide exposure by province and return period: people, buildings and cropland, in depth bands 0 to 0.5 m, 0.5 to 1 m, 1 to 2 m and over 2 m. Rice-growing cells where the map depth implies full submergence are flagged; this is a depth-only screen, because the published maps carry no duration. | Province totals sum to national; population total within 5% of the national total INE projects for the same year (named in the data card); a hand-computed 1 km cell matches. |
| FR-6 | M2 | Cross-check infrastructure exposure against the Nirandjan global exposure and risk database. | Ratio table produced; "not judged" if the licence does not allow use. |
| FR-7 | M3 | First Chókwè score of the JRC maps against the EMSR857 delineation, inside mapped areas only, permanent water excluded, by the protocol in section 8. A simple terrain-fill baseline (height above the nearest river cell, with the water level set to match the observed flooded area) is scored on the same footprint. | Scores for all seven return periods with 95% intervals; best-matching return period named; terrain-fill score reported beside them; scoring code passes synthetic tests. |
| FR-8 | M4 | Gallery entry per stage with a verdict; one page with a province map and a Chókwè model-versus-satellite map as static PMTiles. | Site check passes; disclaimer and limitations printed. |

**Scope B**

| ID | Stage | Requirement | Acceptance criterion |
| --- | --- | --- | --- |
| FR-9 | M5 | Terrain model of the Chókwè domain from an open DEM, with a burned channel and dikes, canals and the Macarretane barrage as line structures. | Structure table with source and crest level, estimates tagged as placeholders; cross-profiles show each dike above the floodplain. |
| FR-10 | M5 | Detect embankments automatically from the DEM and reconcile with the hand-traced structures. | Table of structures found by both, by one only, and the decision for each. |
| FR-11 | M6 | Inventory every satellite acquisition over the domain for the three flood windows (radar, optical and altimetry; section 6), with acquisition times plotted against the hydrograph. Build the truth set for 2000, 2013 and 2026 from all usable ones, with sources kept separate: EMSR857, Copernicus Sentinel-1 flood monitoring, NISAR and SWOT where they cover Chókwè, and historical extents. | An acquisition table per event with sensor, time, coverage and usability; at least one extent per event in the domain, else that event is "not judged" for extent; each source has a data card. |
| FR-12 | M6 | Depth raster from each extent (FLEXTH) and a published permanent-water mask. | Depth raster per event that has an extent; the DEM used is recorded. |
| FR-13 | M7 | Flow hydrographs for 2000 and 2013 from the GloFAS v5.0 reanalysis (1980 to 2025). For January 2026 the Limpopo flow comes from GloFAS v4.0 or v5.0; both are considered and the choice is deferred (Q13). An Elefantes branch carries three Massingir release cases for 2026, peaking on 15 to 16 January at 10,000, 14,000 (central) and 17,000 m³/s, tagged "inferred from official statements", with 15,000 m³/s as an optional sensitivity run. Each case follows the reported points: about 8,000 m³/s on 14 Jan, 5,000 on 18 Jan, 6,500 on 19 Jan, about 3,000 on 21 Jan. No case is held at its peak for days. | Peaks and dates tabulated beside reported values; the case used by each run, and the GloFAS version of each hydrograph, are in provenance. |
| FR-14 | M7 | Flow envelope at Combomune from GloFAS, Google GRRR and GEOGLOWS, with return-period flows. | Annual maxima and return levels per source with intervals; record length and distribution stated; GloFAS's published v5.0 thresholds, which are adjusted for discharge trends, shown beside the lab's fit on unadjusted maxima; an unobtainable source is "not judged". |
| FR-15 | M8 | SFINCS model built by script, with a timed run. | One event run takes under 20 minutes on the owner's laptop; build reproduces from a clean clone. |
| FR-16 | M8 | Tuning on 2013 only: roughness, channel depth, dike crest offset. The 2000 flood is run once with the tuned set as a water-level and extent check, and is not tuned on. | Tuned values and ranges logged; a test proves no 2026 file is read. |
| FR-17 | M8 | Flood duration per cell (time above 0.1, 0.5 and 1.0 m) and maximum flow velocity per cell. | Duration never exceeds event length; one cell checked by hand. |
| FR-18 | M9 | One held-out run of January 2026. The frozen parameter set and its hash are committed before the model is run on 2026. | Verdict by section 8, published whatever it is; the hash commit precedes the first model run on 2026. |
| FR-19 | M9 | Sensitivity runs: the low and high release cases (and 15,000 m³/s if run), dike crest ±0.5 m, roughness low and high, channel depth low and high. | Error-budget figure shows the change in extent score, peak level and loss for each. |
| FR-20 | M9 | Dike breach replay: one extra 2026 run with observed breaches opened at their observed place and time. | Each breach listed with its source; "not judged" if none can be located; the FR-18 verdict stays that of the no-breach run. |
| FR-21 | M10 | Return-period runs at 10, 20, 50 and 100 years from the FR-14 GloFAS return levels, brought into CRC as depth-frequency curves, plus one independent-peaks run at 100 years as a sensitivity. The 100-year flow is labelled extrapolated, because it is more than twice the 46-year record. | Every cell non-decreasing; a hand-checked cell matches; curves are CRC objects. |
| FR-22 | M10 | Building damage with three curve families: JRC Africa, material classes, and Mozambique-specific best and worst cases. | The spread between families is reported with every loss figure; values tagged as placeholders. |
| FR-23 | M10 | Crop damage: rice by depth, duration and growth stage; maize from the JRC curve with a duration sensitivity. | Crop calendar and prices tagged as placeholders; a hand-computed hectare matches. |
| FR-24 | M10 | Infrastructure damage for roads, bridges, power assets and health facilities from a published curve database. | Each curve cites its entry; assets with no fitting curve stay as counts by depth band. |
| FR-25 | M10 | People affected by depth band. | Counts by district for each event. |
| FR-26 | M10 | Impact check against every reported source for 2026 (INGD, IFRC, FAO, government), each with its definition. | Modelled-to-reported ratio and verdict per row; conflicting figures shown side by side. |
| FR-27 | M10 | Event-loss table for the three events in the `crc_event_loss` format. | Totals equal the FR-22 to FR-24 sums. |
| FR-28 | M11 | Four explainer pages (data, model, verification, damage) and an animated 2026 inundation with its hydrograph. | Every figure carries source and verdict; a fresh-eyes review note is filed per page. |
| FR-29 | M11 | A "how it was checked" page: models used, intended use, known limits, independent checks. | One entry per protocol rule in section 8, linked to evidence. |

## 6. Data requirements

Shipped sources must be open and redistributable. A source ships only after its data card shows the licence confirmed from the primary page. Benchmark-only sources sit in a separate folder that is never committed or published.

| Source | Use | Licence position | Stage |
| --- | --- | --- | --- |
| [JRC / CEMS-GloFAS river flood hazard maps v2.1](https://data.jrc.ec.europa.eu/dataset/Jrc-Floods-Floodmapgl_rp50y-Tif) | Hazard, country and Chókwè baseline | Conflict: CC BY 4.0 on the JRC catalogue, ODbL on the [EU portal](https://data.europa.eu/data/datasets/jrc-floods-floodmapgl_rp50y-tif?locale=en) and in the publisher's README (A02); work to ODbL, record both and ask JRC | M1 |
| [Copernicus EMS EMSR857](https://data.europa.eu/data/datasets/f3b5a55c-c935-5a99-a567-35cf076290bc?locale=en) | 2026 extent | Free with attribution; confirm | M3, M6 |
| Copernicus Sentinel-1 flood monitoring archive | Extents since 2015 | Expected open; confirm | M6 |
| NISAR, SWOT river products (NASA) | 2026 extent under vegetation; water levels | Open; check coverage of Chókwè in January 2026 | M6 |
| Global Flood Database, 2014 NHESS Radarsat extent, NASA ASTER 2013 | 2000 and 2013 extents | Check each; digitising may be needed | M6 |
| [FLEXTH code (JRC)](https://nhess.copernicus.org/articles/24/2817/2024/nhess-24-2817-2024-assets.html) | Depth from extents | Open code; confirm licence | M6 |
| Google Inundation History or JRC Global Surface Water | Permanent-water mask | Confirm | M6 |
| Google Open Buildings v3 | Buildings | CC BY 4.0 or ODbL at the user's choice; take CC BY 4.0; check coverage | M2 |
| WorldPop or GHSL | Population | Not verified; confirm in M0 | M2 |
| ESA WorldCover | Cropland | Not verified; confirm in M0 | M2 |
| COD-AB boundaries via HDX | Provinces, districts | Not verified; confirm in M0 | M2 |
| [HOT / OSM flood-area mapping, January 2026](https://geo.btaa.org/catalog/a5c814cf-a98b-479d-a679-d390e325bf59) and OSM | Roads, bridges, health sites, canals, dikes | ODbL, share-alike | M5, M10 |
| Copernicus GLO-30 DEM | Terrain; the terrain-fill baseline in M3 | Open; a surface model, needs vegetation and building correction | M3, M5 |
| GloFAS v5.0 reanalysis (1980 to 2025) and GloFAS v4.0 (operational in January 2026) | Flow forcing | Open with attribution; confirm wording | M7 |
| Google GRRR discharge reanalysis | Second flow source | CC BY 4.0 per Google pages; no licence file confirmed at source | M7 |
| GEOGLOWS retrospective streamflow | Third flow source | Not verified | M7 |
| [JRC global depth-damage functions](https://publications.jrc.ec.europa.eu/repository/bitstream/JRC105688/global_flood_depth-damage_functions__10042017.pdf) | Building and crop curves | Open report; Africa has no commerce or infrastructure curves | M10 |
| [Englhardt et al. 2019](https://nhess.copernicus.org/articles/19/1703/2019/); Metuge district curves (IJDRR 2024) | Building curves by material | Parameters from papers; confirm each | M10 |
| [Rice damage models, NHESS 26:925](https://nhess.copernicus.org/articles/26/925/2026/) | Crop loss | Open-access paper | M10 |
| [Nirandjan et al. 2024 curve database](https://nhess.copernicus.org/articles/24/4341/2024/) | Infrastructure curves | Check the Zenodo licence field | M10 |
| [IFRC update citing INGD](https://reliefweb.int/report/mozambique/mozambique-flood-2026-dref-operation-update-1-mdrmz027), [FAO recovery plan](https://openknowledge.fao.org/items/27e5110c-df4b-4650-b604-295e0c9c94c1), government assessment | Reported 2026 impacts | Public reports; cite, do not redistribute tables | M10 |
| [Fathom Global 3.0](https://datacatalog.worldbank.org/search/dataset/0065654/fathom-3-0-free-of-charge-non-commercial-use-high-resolution-country-flood-maps-including-climate-scenarios), FABDEM, FathomDEM, MERIT-Hydro, Google Flood Forecasting API | Comparators | Non-commercial or on request: **benchmark-only** | Optional |

**Satellite sources to explore for the truth set (FR-11)**

| Source | Type | Events it can cover | Licence position |
| --- | --- | --- | --- |
| Sentinel-1 | C-band radar | 2026 | Open |
| NISAR | L-band radar, sees water under vegetation | 2026, if frames cover Chókwè | Open |
| Sentinel-2, Landsat | Optical | 2013 (Landsat), 2026; cloud permitting | Open |
| MODIS, VIIRS | Coarse optical, daily | 2000 (MODIS, from late February), 2013, 2026 | Open |
| ASTER | Optical | 2013 | Open; confirm |
| Radarsat-1 | C-band radar | 2000 | Extent as published in the 2014 NHESS paper; raw data access to confirm |
| SWOT | Water-surface elevation | 2026 | Open |
| ALOS-2 and other L-band archives | L-band radar | 2026, possibly 2013 for earlier missions | Not verified |
| Copernicus EMS, UNOSAT and International Charter products | Analyst-made extents from the above | 2013, 2026 | Free with attribution; confirm each |
| Commercial high-resolution imagery | Optical | 2026 | **Benchmark-only** |

Rules:

- Reported 2026 discharges are not used for calibration; no official peak has been published. Every 2026 figure is a statement attributed to an official in the press; `docs/research/mozambique-massingir-releases-checked.md` gives each one's source.
- 9,600 m³/s is the main spillway's capacity at a reservoir level of about 127 m (AIM, no source named), not the dam's capacity. 22,000 m³/s is DNGRH's estimate of the combined flow below the Elefantes confluence (about 15,000 from Massingir plus the Limpopo's own flow), never a release.
- Plausibility checks at Chókwè, not boundary conditions: combined flow below 22,000 m³/s (DNGRH via INGD, 15 Jan) and above 11,000 m³/s (TVM, 16 Jan, a lead); peak water level of almost 10 m, and about 8.5 m on 21 Jan (DNGRH, 21 Jan). If GloFAS gives a main-stem flow far below 7,000 to 12,000 m³/s on 15 to 16 Jan, check GloFAS before the release case.
- Flow is not calibrated on a stage-discharge relation near 10 m: overbank flow and dike breaches make water level a weak guide to flow at that height.
- Further reported values from the context report (`docs/research/deep-research/mozambique-story-context-2026-12-17.md`), checked at source in `docs/research/mozambique-story-context-checked.md`: the 2000 peak flow at Chókwè is uncertain (9,214 m³/s in Dgedge 2022 is contradicted within the paper; other sources give 12,973 and an estimate of 19,967 m³/s); a 5-year flood at E-35 of 3,639 m³/s; 9.8 m at Chókwè on 23 January 2013; a staff gauge reading only to 10 m at the Macarretane weir; 13 m in Chókwè district in 2000 (a thesis citing WMO 2012); in 2026 the Xai-Xai dike ruptured and breaches were reported in the Chókwè irrigation scheme, none placed in the town's river dike. For the M10 impact check in Chókwè district: 88% flooded (2,258 km²); 170,000 affected (district administrator) against 39,500 (UNICEF); INE projection of 240,560 people for 2024. How each is used is in the plan, M7 step 9, M8 step 7 and M10 step 8.
- DNGRH alert levels are reference values: Chókwè 5.00 m, Combomune 4.50 m, Xai-Xai 4.30 m ([DNGRH bulletin 56, 2017](https://university.open.ac.uk/technology/mozambique/sites/www.open.ac.uk.technology.mozambique/files/files/BHN_056_25%2001%202017.pdf)).
- Every extract from a moving source (GloFAS, GRRR) is pinned by version and date.

## 7. Modelling assumptions (default, then alternative)

| Topic | Default | Alternative |
| --- | --- | --- |
| Solver | SFINCS with HydroMT-SFINCS, sub-grid mode | LISFLOOD-FP only if SFINCS fails its timing box |
| Domain | Combomune and the Massingir tailwater to below Chókwè and Guijá | Extend to Xai-Xai if one run stays inside the box |
| Grid | 50 to 100 m with sub-grid tables from 30 m terrain | Coarser if timing fails |
| Channel | Rectangular; width from satellite river-width data; depth from a 2-year bankfull flow | Tuned depth within a logged range |
| Dikes | Line weirs at crest levels estimated from DEM ridges | Surveyed levels if obtained |
| Downstream boundary | Normal depth | Fixed level if the domain reaches the coast |
| Upstream flow | GloFAS v5.0 at Combomune | GRRR and GEOGLOWS as the envelope |
| Elefantes branch | Three release cases; central 14,000 m³/s (DNGRH, 21 Jan 2026) | ARA-Sul's Massingir operating log (levels and gate openings) if obtained |
| Tuning | Manual, at most 12 runs | Bayesian calibration on flood extents if manual tuning does not converge |
| Local rain | Not modelled | Rain on grid for 2026 as a sensitivity run |
| Building curves | Three families side by side | Regional curves if found |
| Replacement values | Low-to-high placeholder range per class | Sourced unit costs if found |

**Added at review, 14 Dec 2026**

| Topic | Default | Alternative |
| --- | --- | --- |
| Flows for return-period runs (FR-21) | Limpopo and Elefantes inflows at the same return period, peaking together | An independent-peaks case as a sensitivity run; a joint model is a later-stage item |
| January 2026 Limpopo flow | Operational GloFAS product for the event window | Google or GEOGLOWS near-real-time flow if GloFAS is unavailable |
| Terrain and dikes for 2000 and 2013 | Today's terrain and structures for all three events | Remove structures known to be built after the event, if dated records are found |
| Changane tributary | Not modelled; it joins below Chókwè | Added as an inflow if the domain is extended to Xai-Xai (Q6) |
| Hazard classes for comparison with published work | Depth classes below 0.6 m, 0.6 to 1.0 m, 1.0 to 3.5 m and above 3.5 m, as in Mathe and Persson 2026 | The FR-5 depth bands only |

## 8. Verification protocol and verdict rules

**Protocol**

1. **Version pinning.** Every run records solver, crc-sdk and dataset versions and input hashes. Every parameter is tagged sourced, inferred, placeholder or verified, using the repo's existing tags.
2. **Split.** Tune on 2013 only; 2000 is a check, not a tuning event. Commit the frozen parameter set and its hash before the model is run on 2026. The 2026 extent is used in Scope A to score the published JRC map only; tuning code cannot read it. Outputs say the 2026 run is held out from tuning, not unseen by the developer. A later change is a new version whose 2026 score is labelled "not held out".
3. **Several truth sets.** Score against each observed source separately and never merge them. Report the spread as observation uncertainty.
4. **Masking.** Exclude permanent water, no-data and radar shadow from every score, and publish the mask.
5. **Scores.** Hit rate, false alarm ratio, CSI and bias per event, plus fractions skill score at window sizes of 1 to 64 cells with the skilful scale marked.
6. **Uncertainty on scores.** 95% intervals from a spatial block bootstrap of 1,000 resamples. A claim that one model beats another needs a paired bootstrap.
7. **Water levels and depth.** Report error and bias against depth rasters from extents and against any satellite or gauge levels.
8. **Baselines.** Every score is shown beside the JRC map and a simple terrain-fill baseline.
9. **Losses.** Modelled values are compared with each reported source in a table that states each definition. A ratio outside 0.5 to 2 is explained, not tuned away.
10. **Return periods.** Each estimate states record length, distribution and an interval. Anything beyond twice the record length is labelled extrapolated.
11. **Sensitivity.** One-at-a-time ranges for roughness, channel depth, dike breach on or off, and Massingir release, for extent score and loss.
12. **Reproducibility.** One command rebuilds every figure from open inputs. Benchmark-only data is listed separately and kept out.
13. **Disclosure.** The final page lists models used, intended use, known limits and independent checks done.

**Verdict rules** (decided 14 Dec 2026; see Q1 and Q2)

- **Baseline:** the JRC map at its best-matching return period, on the same footprint and mask. The return period is chosen against the same 2026 extent, which favours the baseline, so the extent test is conservative by design.
- **Extent pass (2026, held out):** better than the baseline by paired bootstrap, with bias between 0.7 and 1.4, against the primary truth source chosen by the rule below. CSI is reported beside the published range of 0.45 to 0.7 for global models on large African rivers, with no fixed threshold.
- **Extent fail:** either condition missed. A fail is published with the error budget.
- **Level check:** modelled peak at the Chókwè gauge within 1.0 m of about 10 m for 2000 and 2013; "not judged" unless the gauge zero elevation is found.
- **Impact pass:** modelled-to-reported ratio between 0.5 and 2.0 for each quantity.
- **Not judged:** truth data missing, unverifiable, or covering less than 20% of the domain.
- **Scope A score (FR-7):** reported with no pass or fail; it is the baseline.

**Choice of the primary truth source for 2026**

1. All satellite sources are explored and scored; the primary source only decides the verdict.
2. The choice is made after the parameter set is frozen and before any 2026 score is computed.
3. Sources are ranked on written criteria: closeness of acquisition to the flood peak, share of the domain covered, and suitability for flooded vegetation and built-up areas. The ranking table is committed.
4. Agreement with the model is never a criterion.
5. Scores against every other source are published beside the primary one.
6. A later change of primary source is allowed, and the result is then labelled "chosen after scoring".

## 9. Outputs

- Province table and map of exposed people, buildings and cropland by return period.
- Chókwè score table: JRC baseline and model, per event and per truth source, with intervals.
- Depth, duration and velocity rasters per event; depth-frequency curves as CRC datasets; PMTiles.
- Damage tables per exposure class with curve-family spread; event-loss table for the three events.
- Error-budget figure, three-flood comparison maps, animated 2026 inundation.
- Gallery entries with verdicts, data cards, `provenance.json`, the "how it was checked" page.

## 10. Non-functional requirements

- Reproducible from a clean clone; random steps seeded; downloads cached with checksums.
- Hazard and impact objects are CRC 1.2.0 objects; no extrapolation beyond the 500-year map or the largest modelled flow.
- Package boundaries in `tests/test_projects.py` stay intact; existing regressions unchanged.
- Benchmark-only data never enters `site/` or a committed file; a test checks this.
- Every figure carries its source and a verdict.
- No company is named as an audience or customer in any document or page.
- Each stage writes its tests first and ends with a gallery entry.
- SFINCS runs are capped at 40 in Scope B. The cap counts runs whose output is used; a run repeated after a code fix replaces the one it fixes.

## 11. Limitations to print

- The published maps assume no flood protection and cover rivers draining 500 km² or more.
- Dike levels at Chókwè are estimated, not surveyed. Dike failure is not predicted; observed 2026 breaches are replayed only where they could be located.
- No official 2026 peak discharge exists; dam releases are cases, not measurements.
- Satellite extents are snapshots at overpass time and miss water under vegetation and between buildings.
- Damage curves for Africa rest on few sources; three families are shown for that reason.
- Replacement values, crop calendar and prices are placeholders.

- The 2000 and 2013 floods are simulated on today's terrain, dikes and exposure. Their losses are "as if the flood happened today", not reconstructions. The GloFAS v5.0 reanalysis also holds every reservoir at its early-2026 state for the whole record, so the 2000 and 2013 hydrographs do not reproduce the dam conditions of those years.
- Two GloFAS versions are in play. The JRC maps are built on the v4.0 reanalysis; the 2000 and 2013 model runs and the return-period flows use v5.0; the version for the 2026 run is open (Q13). Return-period flows of the model therefore differ from those behind the JRC map.
- The Massingir release cases rest on statements in the press, attributed to officials; no gauged outflow series has been published.
- Return-period hazard at Chókwè assumes the Limpopo and Elefantes peak together.
- The developer has seen the 2026 satellite extent before tuning; the hold-out is enforced in code, not by blindness.

## 12. Open questions for the owner (with build defaults)

| # | Question | Build default |
| --- | --- | --- |
| Q1 | Are the section 8 thresholds acceptable? | Decided 14 Dec 2026: relative verdict against the baseline, no fixed CSI threshold |
| Q2 | Which truth source is primary for the 2026 verdict? | Decided 14 Dec 2026: chosen by written criteria after the parameter freeze (section 8); all sources explored |
| Q3 | Building source: Google Open Buildings alone, or merged with OSM? | Google Open Buildings; OSM for infrastructure only |
| Q4 | Population grid: WorldPop or GHSL? | Decided 15 Dec 2026: GHSL GHS-POP 2025 (R2023A) for M2, because WorldPop's file server refused every connection on 15 Dec from two networks; WorldPop to be retried later as a cross-check. GHSL's licence wording differs between sources and must be settled before anything ships |
| Q5 | Where the code and page live | A `flood_lab/mozambique/` subpackage and a new page; M0 confirms |
| Q6 | Should the domain reach Xai-Xai? | No, unless timing allows |
| Q7 | Will the owner request data from DNGRH, ARA-Sul or the irrigation scheme operator? Most useful: ARA-Sul's Massingir operating log for 10 to 31 Jan 2026 with the spillway and Fusegate rating curves; DNGRH's national hydrological bulletins for the same days (Combomune, Chókwè, Macarretane, Sicacate, Xai-Xai). | Build proceeds without it |
| Q8 | Will the owner request Fathom's non-commercial maps as a benchmark? | Not used |
| Q9 | Should a Mozambique region be added to the data explorer in Scope A? | No; proposed under section 4.4 |

| # | Question added at review | Build default |
| --- | --- | --- |
| Q10 | Should 2013 be the main tuning event, with 2000 used for water level only? Satellite truth for 2000 is thin and the terrain has changed most since then. | Decided 14 Dec 2026: yes, 2013 is the tuning event and 2000 a water-level check |
| Q11 | Will the owner contact the authors of Mathe and Persson 2026 for the ARA-Sul gauge series at Pafuri, Chókwè and Massingir and for their model layers? Decided 14 Dec 2026: yes, the owner will contact them. Their data is "available on request". Ask also for the gauge zero elevation at Chókwè, which the level check needs. | Build proceeds without it |

| Q12 | Can JRC flood maps built on GloFAS v5.0 be used? None was found on 15 Dec 2026; the owner is checking. | Maps 2.1.2 (on v4.0) through crc-sdk. If a v5.0-based release appears, M1 records it and stops to ask: crc-sdk 1.2.0 refuses any release other than 2.1.2. Flows are not compared between GloFAS versions for now (decided 15 Dec 2026 as "not right now", not as a rule); the comparison is proposed as M1b in the implementation plan |

| Q13 | Which GloFAS version drives the January 2026 run, v4.0 or v5.0? v5.0 has much more data for Mozambique (more gauges in its calibration and more reservoirs modelled); whether its reanalysis covers January 2026 is to be confirmed on the Early Warning Data Store. | Decision deferred (15 Dec 2026); both are considered. Must be decided before the M8 parameter freeze |

## 13. Deferred and later items

| Item | Stage | Estimated hours | Status |
| --- | --- | --- | --- |
| Fathom map as a second baseline | M3, M9 | 1.5 | Could; needs Q8 |
| LISFLOOD-FP cross-check of the 2013 replay | M9 | 6 | Could |
| Groundsource occurrence check by district and year | M10 | 4 | Could |
| Scan-statistics test for a flood-rich period at Chókwè | M10 | 3 | Could |
| ML transfer: pretrained satellite segmentation on 2026 scenes; thresholding inundation baseline; emulator trained on M8 runs, graph-network first | M12 | 50 to 55 | Later |
| Multi-site event set by conditional exceedance on reanalysis flow; pooled reforecasts for the tail; AEP and OEP curves; optional Oasis-format export | M13 | 60 to 70 | Later |
| Climate storylines with stated disagreement between projections | M14 | 15 to 25 | Later; steps in the plan, not started |
| Coastal flooding and its damage at Beira and the Púnguè and Búzi mouths, then Quelimane (research checked 18 Dec 2026: smaller than river floods nationally, the largest flood risk around Beira) | M15 | not sized | Later; steps in the plan, after M10 |
| Probabilistic dike breach with fragility functions | after M9 | not sized | Later; needs geotechnical data |

Coastal screening (M15a, 20 Dec 2026): present-day coastal flooding from published maps only, the coastal
counterpart of FR-2 to FR-5. Main map WRI Aqueduct Floods (coastal, historical, no subsidence) for the whole coast,
Deltares Global Flood Maps as a second opinion at Beira; land inside COD-AB ADM0 without JRC permanent water; people,
buildings and cropland counted as in FR-5; the sea map compared with the JRC river map at 100 years and never added to
it into one probability; sea depth classes of 0.5, 1 and 2 m are placeholders; each map has a data card; results are
labelled screening. It does not replace M15 (the Beira model with damage), which keeps its row in section 13. Spec
`docs/flood/work-items/mozambique-coastal-screening.md`, report `docs/flood/reports/MZ15a-coastal-screening.md`.

## 14. Evidence used to set these requirements

| Event | Evidence |
| --- | --- |
| February 2000 | Water level about 10 m at Chókwè; peak discharge estimates from about 9,200 to 12,973 m³/s ([FAO profile](https://openknowledge.fao.org/server/api/core/bitstreams/15f369d0-8fb3-4091-bf06-60d40f311348/content), [UEM thesis](http://monografias.uem.mz/jspui/handle/123456789/1821)) |
| January 2013 | Water level 9.8 m against 10 m in 2000 ([Lusa via RTP](https://www.rtp.pt/noticias/mundo/nivel-da-agua-do-rio-limpopo-proximo-das-historicas-cheias-de-2000-em-mocambique_n622307)); about 9,000 m³/s at Macarretane |
| January 2026 | Chókwè and Guijá submerged 15 to 16 January. Massingir: the six main-spillway gates open and the 14 Fusegates of the auxiliary spillway reported tipped (a lead). Releases attributed to officials: about 10,000 m³/s (minister, 15 Jan), about 15,000 (DNGRH via INGD, 15 Jan), about 14,000 "in the last eight days" (DNGRH, 21 Jan); 17,000 from STV via AIM (16 Jan). About 22,000 m³/s is the combined flow below the confluence. Peak water level at Chókwè almost 10 m. Sources and quotes: `docs/research/mozambique-massingir-releases-checked.md`; no gauged series published |

| 2026 quantity, national | INGD via IFRC, 19 Mar 2026 | Other source |
| --- | --- | --- |
| People affected | 724,131 |  |
| Houses affected | 201,411, of which 183,866 flooded |  |
| Crops lost | over 440,000 ha | INGD via Lusa, 23 Feb: 288,016 ha lost; government assessment: 73,695 ha total loss |
| Roads and bridges | over 880 km and 228 bridges | Roads agency: about 8,000 km affected |
| Agrifood damage |  | FAO: USD 486 million |

District figures for Chókwè are an M10 lookup. The paper list behind this document is in `docs/research/mozambique-flood-literature.md`.

**Closest prior work: [Mathe and Persson 2026](https://doi.org/10.1016/j.ejrh.2026.103668)** (read in full, text only; maps not inspected)

| Aspect | Mathe and Persson 2026 | This work |
| --- | --- | --- |
| Area | Pafuri to Xai-Xai, with Massingir and Changane inflows | Combomune and Massingir tailwater to below Chókwè |
| Hydraulics | HEC-RAS 2D, 500 m mesh on a 12.5 m ALOS-PALSAR DEM; no dikes described | SFINCS at 50 to 100 m with sub-grid terrain and dikes as structures |
| Period | Late century (2065 to 2099) under RCP 4.5 and 8.5 only | Present day; climate is a later stage |
| Flows | HYPE driven by regional climate models; 100-year flows from 5,178 to 128,630 m³/s across models | Reanalysis flow from three sources, with intervals |
| Checked against | Gauge hydrographs for two events (results name 1972 and 1981, R² 0.86 and 0.77; the methods section names 2006 and 2007) | Satellite extents and depth for 2000, 2013 and 2026, with 2026 held out |
| Impact | Hectares of land cover per hazard class | Damage in money for buildings, crops and infrastructure; people affected; checked against reported losses |
| Reproducibility | Data on request; HEC-RAS and MATLAB | Open data and code, one-command rebuild |

What it contributes here: the velocity and duration outputs in FR-17, the depth classes for a like-for-like comparison, proof that ARA-Sul gauge series exist for Pafuri, Chókwè and Massingir, and a table of projected flows for the climate stage.
