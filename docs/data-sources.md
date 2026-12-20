# Data source catalog

Started 2026-11-10. One row per source this project uses, has probed, or is considering. The rule from
`AGENTS.md` applies: a figure counts only once it has been checked against a download made from this repo.
"Checked" below says what was actually run; anything else is a lead, not a fact.

Licences and commercial use of the sources in use, and the open question on NLDN lightning: `docs/data-sources-licences.md` (2026-12-14).

Status: **in use** (built into a pipeline here) · **probed** (read from this repo, not built in) ·
**candidate** (from research, not yet read from here) · **not usable** (with the reason).

## Hazard and event sources

| Source | What it gives | Status | Where used | Access | Licence | Checked |
| --- | --- | --- | --- | --- | --- | --- |
| CRC Open (RiskThinking.AI) | Pre-fitted curves, 63 hazards, SSP5-8.5, H3 cells | in use | `explorer/` | crc-sdk `HazardDataset.crc_open()` | CC BY-NC 4.0 | Release `ssp585-global-2026-10-20-v1`; 8 hazards built and verified against `for_assets` |
| NOAA NCEI Storm Events (bulk CSV) | Storm reports 1950 on: type, time, size, location | in use | `storm_events/`, `curves/`, `assets/exposure.py` | NCEI directory listing | U.S. government work | 231 files, SHA-256 manifest; 166,214 Texas events |
| Storm Events copy (Earth Genome, Source Cooperative) | The same events as one GeoParquet, one point each | probed | `storm_events/compare.py` | `data.source.coop/earthgenome/storm-events-db` | not stated | Compared event by event; lags NCEI; local time without offset |
| NOAA IBTrACS v04r01 | Tropical cyclone tracks, winds, wind radii | in use | `crc_data_explorer/tracks.py` | crc-sdk `IBTrACSPlan` | U.S. government work | 91 storms crossing Texas, 30 with radii |
| NOAA CO-OPS extreme water levels | Published return levels at tide stations | in use (prototype) | `crc_data_explorer/sources.py` | crc-sdk `NOAAExtremeWaterLevelPlan` | U.S. government work | 9 of 39 Texas stations publish them |
| NOAA GHCNh stations | Hourly station temperature, fitted curves | in use (prototype) | `crc_data_explorer/sources.py` | crc-sdk `HazardDataset.ghcnh` | CC0 | 8 stations with 15 or more valid years of 40 probed |
| ERA5 (WeatherBench2 1.5° copy) | Annual hottest day 1991–2020, fitted | in use (prototype) | `crc_data_explorer/sources.py` | crc-sdk `HazardDataset.era5` | CC BY 4.0 (Copernicus) | 1,439 r4 cells |
| NOAA ISD, USGS streamflow, USDA CDL, sea-level scenarios | Station curves; gauge flows; crop classes; scenarios | probed | — | crc-sdk plans | U.S. government works | See `docs/sources-track/requirements.md` |
| CHIRPS, GloFAS | Monthly rain; flood depth rasters | probed, could not verify | — | crc-sdk | CC BY 4.0 | rasterio does not load on this Mac |
| EFAS, EDO, ECCC, HYDAT | European and Canadian sources | not usable | — | crc-sdk | — | No Texas coverage |
| MRMS radar hail (MESH) | Radar hail size, 0.01°, daily maxima | in use | `radar/mrms.py`, `radar/analysis.py` | AWS `noaa-mrms-pds`, `CONUS/MESH_Max_1440min_00.50/` | NOAA open data | 1,903 days decoded, 2020-10-15 to 2025-12-31; 2 days missing |
| NCEI Severe Weather Data Inventory, hail signatures (`nx3hail`) | Radar hail signatures per storm cell, 1995 on | in use | `radar/swdi.py` | NCEI yearly CSV | U.S. government (licence text not found) | Yearly files clipped to Texas; see `docs/research/radar-hail-sources.md` |
| MYRORSS radar reanalysis | Radar hail size (Witt MESH) 1998–2011, 0.01°, 5-minute sparse netCDF | in use (Stage R swath library) | `radar/myrorss.py`, `radar/swaths.py` | AWS `noaa-oar-myrorss-pds`, `YYYY/MM/DD/MESH/00.25/*.netcdf.gz`, streamed and cut to the Texas box, daily maximum kept | NOAA open data | Pulled 2026-12-13, card `docs/data-cards/radar/myrorss-mesh.md`; counts in report 7 |
| Iowa State MRMS archive | MRMS `MESH_Max_1440min` 2019-09-28 to 2020-10-13 | in use (Stage R hazard) | `radar/mrms_isu.py` | `mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/MESH_Max_1440min/` | NOAA product, archived by Iowa State | 363 of 382 days (file nearest 12 UTC within 60 min); card `docs/data-cards/radar/mrms-isu-mesh-max-1440min.md` |
| MRMS `MESH_Max_60min` (daytime maxima) | Hourly MESH maxima, 13:00–03:00 UTC, for the calibration pairs | in use (Stage R pairs) | `radar/daytime.py` | AWS `noaa-mrms-pds`, `CONUS/MESH_Max_60min_00.50/` | NOAA open data | Days with MESH ≥ 19 mm in the focus box, 2020-10-15 to 2025; card `docs/data-cards/radar/mrms-daytime-mesh.md` |
| GridRad-Severe hail retrievals (Zenodo 13887225) | SHI, MESH75, MESH95 on severe days 2010–2023, 1/48° | in use (Stage R era offsets) | `radar/gridrad.py` | Zenodo yearly tars, streamed (never stored), years 2010, 2011, 2020–2023 | CC BY 4.0 | Witt MESH computed as 2.54 SHI^0.5; see report 7 |
| NARR (NOAA PSL OPeNDAP) | Precipitable water, 10 m and 500 hPa wind, 32 km, 3-hourly | in use (Stage R environmental weight) | `radar/envfilter.py` | `psl.noaa.gov/thredds/dodsC/Datasets/NARR`, server-side box cut | NOAA, acknowledgement asked | 21 UTC daily, 1997–2011 and 2019–2025; card `docs/data-cards/radar/narr-environment.md` |
| WSR-88D site list (NCEI HOMR) | Radar positions and heights | in use (R11 range and beam height) | `radar/swaths.py` | `ncei.noaa.gov/access/homr/file/nexrad-stations.txt` | NOAA | 161 WSR-88D after leaving out two research radars; card `docs/data-cards/radar/nexrad-sites.md` |
| MRMS NLDN CG lightning density (AWS `noaa-mrms-pds`) | Cloud-to-ground flash density from Vaisala NLDN, 0.01°, 5-min trailing windows every minute, from 2020-10-14 21:14 UTC | in use (Stage R2, R3 lightning rule on the calibration pairs) | `radar/lightning.py` | `CONUS/NLDN_CG_005min_AvgDensity_00.00/`, only the hours of the pairs, cut to the focus box + 0.6° | NOAA open data (NODD) | MRMS real-time ingest, not Vaisala's QC archive; card `docs/data-cards/radar/nldn-lightning.md` |
| GOES GLM lightning | Flashes, full disk, from 2018 | candidate (R3) | — | AWS `noaa-goes16` | NOAA open data | ~1.6 GB a day full disk (report 7a); not used: MRMS NLDN grids serve the rule (Stage R2) |
| NOAA GHCNh hourly files, read directly (wind, gusts, METAR remarks, present weather) | Peak-wind remarks (`PK WND`), thunderstorm marks, gust groups, 2000–2025 in practice | in use | `wind/ghcnh.py`, `wind/separate.py` (Stage W) | AWS `noaa-ghcnh-pds`, `hourly/access/by-year/<year>/parquet/` | U.S. government work; NOAA asks for attribution | 87 hourly stations within 50 km of the focus box; 72 with files 1996–2025; 32 with peak-wind remarks; 22 qualify (15+ complete years); per-file SHA-256 in station manifests. crc-sdk 1.2.0's `GHCNh` offers temperature indicators only |
| NIST standardized extreme wind speed database | Per station: peaks standardized to 3-s/10 m/open, thunderstorm flags, annual maxima, ASOS and sonic dates, anemometer heights; to about 2010 | in use (check, W5) | `wind/nist.py` | `itl.nist.gov/div898/winds/NIST_TN/final_qc_data.htm`, `station_matrix_<USAF>.xlsx` | U.S. government work | About 1,180 station files listed (report 7a found only the older page with 3 Texas stations); 25 of our stations have one (19 of the 22 that qualify); annual thunderstorm maxima for the same years agree (median ratio 1.0015, 165 station-years) |
| NOAA ISD station history | USAF–WBAN–ICAO cross-reference | in use (lookup) | `wind/nist.py` | `ncei.noaa.gov/pub/data/noaa/isd-history.csv` | U.S. government work | 2.9 MB, cached with SHA-256 |
| SPC tornado database (1950–2025 actual tornadoes) | Whole tracks: rating, start and end, length, width | in use | `tornado/` (Stage T) | `spc.noaa.gov/wcm/data/1950-2025_actual_tornadoes.csv` | U.S. government work | 9.0 MB, SHA-256 in sidecar; every row a whole track (sg = 1); focus box 719 EF-era and 518 1995–2006 tracks |
| NOAA NCEI climate divisions (nClimDiv boundaries) | 344 CONUS climate divisions as polygons (NAD83) | in use | `wind/regions.py` (gust regions) | `ncei.noaa.gov/pub/data/cirs/climdiv/CONUS_CLIMATE_DIVISIONS.shp.zip` | U.S. government work | 35.5 MB zip, SHA-256 in sidecar `data/cache/climdiv/`; read 2026-12-13 |
| NIST TN 2242 (tornado hazard maps), Tables 3-19 and 3-22 | Share of path length at each local rating by maximum rating (181 tornadoes); maximum-damage width over local path width (243 tornadoes, 671 transects) | in use (parameter) | `tornado/crossing.py` (`ALONG_PATH`, `MAX_DAMAGE_WIDTH`) | NIST Technical Note 2242, pp. 127 and 135 | U.S. government work | Transcribed by the coordinator 2026-12-13; means only (SDs 0.1–0.3 per tornado); mostly pre-1981 damage maps; not regional |
| SPC Enhanced F Scale page | 3-s gust range per EF rating | in use (parameter) | `impacts/wind_v0.json` | `spc.noaa.gov/faq/tornado/ef-scale.html` | U.S. government work | Read 2026-12-13 |
| SPC hail climatology maps | Hail days per year, 1986–2015 | probed | Phase 3 by-eye check | `spc.noaa.gov/wcm/climo/` | U.S. government work | Image viewed; not ingested |

## Asset sources

| Source | What it gives | Status | Where used | Access | Licence | Checked |
| --- | --- | --- | --- | --- | --- | --- |
| USPVDB v4.0 (USGS / Berkeley Lab) | Solar plants of 1 MW or more with array polygons, capacity, mounting | in use | `assets/solar.py` | `energy.usgs.gov/uspvdb` GeoJSON | Public domain | Release `uspvdb_v4_0_20260414`; 187 Texas plants, 23,033 MW AC |
| EIA-860 and EIA-860M through PUDL (Catalyst Cooperative) | Every generator of 1 MW or more: status, capacity, dates, balancing authority; solar schedule with tracking, tilt, bifacial, DC capacity | probed | — | Parquet on `s3://pudl.catalyst.coop/nightly/` | EIA: U.S. government work; PUDL: CC BY 4.0 (to confirm) | Read 2026-11-10: 251 existing Texas PV plants, 34,979 MW, against 187 in USPVDB. 66 plants (12,147 MW) are in EIA only, 61 of them online in 2025–2026. Solar schedule matched for 226 of 251 |
| NREL Annual Technology Baseline 2025 | Utility PV overnight capital cost by year | in use | `assets/value.py` | OEDI S3 CSV | NREL, attribution | 2024 OCC 1,300.56 $/kW AC; dollar year not in the file |
| National Structure Inventory (USACE) | One point per structure: occupancy, building type, values | probed | `assets/real_estate.py` | NSI API by county | to confirm | Fort Bend: 305,551 structures, $187.6 billion |
| USA Structures (FEMA / ORNL, Source Cooperative copy) | Building footprints with occupancy class | probed | `assets/real_estate.py` | GeoParquet, filter on `FIPS` | U.S. government work | Fort Bend: 265,565 footprints; 79.5% of NSI points join |
| ERCOT unit lists, queue, node mapping, 60-day output | Unit codes, zones, queue milestones, 5-minute output | candidate | — | ERCOT public API, `gridstatus` | ERCOT terms | Not read from here; research in `docs/research/solar-plant-data-sources.md` |
| Berkeley Lab Utility-Scale Solar | Verified tracking, capacity factors, cost per plant | candidate | — | `emp.lbl.gov` | LBNL | Site blocked scripted access from here (Cloudflare) |
| TransitionZero Solar Asset Mapper | Satellite-detected solar polygons, quarterly | candidate | — | TransitionZero | Non-commercial only | Not read from here |
| Cleanview, S&P, Wood Mackenzie, Enverus | Commercial repackaging with pipeline detail | not planned | — | paid | commercial | Research found no physical parameters beyond EIA |
| HIFLD Open, WRI Global Power Plant Database | Older plant lists | not usable | — | archives | — | Discontinued or unmaintained per the research |

## Reference and boundary data

| Source | What it gives | Status | Where used | Licence | Checked |
| --- | --- | --- | --- | --- | --- |
| Census cartographic boundaries (state, county, 2024) | Texas outline, county polygons | in use | `lab_common/texas.py`, `storm_events/geometry.py` | Public domain | 254 Texas counties |
| NWS public forecast zones (`z_16ap26`) | Zone polygons for zone-located events | in use | `storm_events/geometry.py` | U.S. government work | 298 Texas zones; 1,694 events carry retired zone codes |
| OpenFreeMap / OpenMapTiles / OpenStreetMap | Basemap | in use | `site/` | ODbL data, attribution | — |
| OpenStreetMap solar power plants (Overpass API) | Outlines of Texas `power=plant` + `plant:source=solar` ways and relations tagged `ref:US:EIA`, for plants USPVDB has no polygon for; map display only, no figure uses them | in use (display only) | `assets/osm_outlines.py`, `risk_layer.py`, Risk tab | ODbL 1.0, "© OpenStreetMap contributors" shown with the outline | Fetched once 2026-12-18 into `src/crc_lab/assets/reference/osm_solar_outlines.geojson` (card beside it): 192 elements; 25 of the 65 plants without a USPVDB polygon matched, 22 drawn (5,871.1 of 11,946.6 MW AC), 3 not drawn (outline 20-24 km from the EIA position); report 15 |
| Census 2020 tract populations and TIGER 2024 primary and secondary roads | Covariates of the reporting-bias model | in use | `assets/reporting_bias.py` | Census Bureau | Public domain | See `docs/reports/5-reporting-bias.md` for files and checksums |
| GHS-POP R2023A, epoch 2020, 1 km (JRC) | Population per 1 km cell (Mollweide) | in use (Stage R population mask) | `radar/popmask.py` | CC BY 4.0 | Tiles R5_C9, R5_C10, R6_C9, R6_C10 read 2026-12-13; card `docs/data-cards/radar/ghs-pop-2020.md` |
| GPWv4 gridded population (SEDAC) | Population density, 30 arc-seconds, 2000–2020 | candidate | planned, `docs/plan-hail-exposure.md` | Open, per its DOI page (research) | Not yet read from this repo |
| Census TIGER/Line roads | Road network for a reporting-bias covariate | in use (first attempt) | `assets/reporting_bias.py` | Public domain | `tl_2024_48_prisecroads.zip` read 2026-11-10: 102,802 km of primary and secondary road in the Texas cells |
| Census 2020 tract boundaries and tract populations | Population per tract for a reporting-bias covariate | in use (first attempt) | `assets/reporting_bias.py` | Public domain | `cb_2020_48_tract_500k.zip` and `CenPop2020_Mean_TR48.txt` read 2026-11-10: 6,884 tracts, 29,145,505 people. The Census API needs a key and was not used |

## What the solar research changes

Source: `docs/research/solar-plant-data-sources.md` (PR 4), checked here against PUDL on 2026-11-10.

- **EIA is the fuller list.** It holds 64 more Texas plants and half again the capacity of USPVDB, nearly all
  built in 2025–2026. USPVDB remains the only source of array polygons.
- **The join key works.** `eia_id` in USPVDB matches `plant_id_eia` for 185 of 187 plants.
- **EIA carries hail-relevant parameters** USPVDB lacks or only partly has: single-axis tracking flag, tilt,
  bifacial flag, crystalline or thin-film material, DC capacity.
- **Dates disagree.** Fighting Jays is 2016 in USPVDB and June 2022 in EIA. The build year decides the glass
  class in the hail impact draft, so the source of the date matters.
- **Five balancing authorities.** 237 plants are in ERCOT; 14 are in El Paso Electric, SPP, MISO or another
  area and will not appear in ERCOT reports.

Suggested order if these are built: EIA through PUDL as the plant list, USPVDB joined for polygons, ERCOT only
when unit output or grid attributes are needed.
