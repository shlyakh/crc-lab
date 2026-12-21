# Coastal flood module at Beira (M15): the second Claude Research report checked at its sources

Date: 2026-12-21. Checked by: Opus 5.5 (subagent of the main session), for review.

Scope: the statements in `docs/research/deep-research/mozambique-coastal2-2026-12-21.md` (the report, answering
`mozambique-coastal2-research-prompts.md`) that set a model input, a validation target or a licence decision for stage
M15 of `docs/flood/mozambique_implementation_plan.md`. The report is kept unedited. It follows
`mozambique-coastal-checked.md` (here "the first note"); what that note settled is cited by its row id (E5, V14,
S2 and so on) and not read again unless something new was found.

Tags as in the first note:

- **[S]** read in the source; a quote of at most 25 words and the place are given.
- **[L]** lead: not opened at the source, with the reason.
- **[I]** an inference, made by the report or here.

"Held in part", "not confirmed", "contradicted" or "not found" is added where that is the finding. Page numbers are
PDF pages. PDFs were read as text with `pdftotext`; copies are in the session scratch folder only, not in the
repository. Water levels are labelled measured, modelled or forecast, with the datum the source gives.

How the sources were reached:

- Copernicus papers (GMD, NHESS, their supplements and landing pages), the JRC Idai report (ReliefWeb attachment), the
  DRP and the 2022 coastal-cities report (documents1.worldbank.org), the GLOSS 1998 report, Nehama et al. 2022 (MDPI
  PDF), the ICCE paper, the GDACS report pages and API, WMO, COMPASS, Weather Underground and The Watchers: live.
- Read from Internet Archive captures because the live copy failed: the World Bank Climate Risk Country Profile (live
  403; capture of 6 Dec 2025, as in the first note), the GFDRR schools assessment (live 403; capture of 11 Aug 2023),
  the C-RISE brief (host c-rise.info does not resolve; capture of 19 Feb 2026), the UNU-WIDER paper (live 403; capture
  of 2 Apr 2025).
- Metadata through APIs: Zenodo records API (5914710, 10433070, 10038190, 17107289), DataCite (GESLA-3 DOIs), the
  energydata.info CKAN API, the World Bank documents search API, the UHSLC ERDDAP (`info` and `tabledap`) and UHSLC
  station documentation files, the IOC SLMF `service.php` station list, the GitHub API (COMPASS repository tree).
- Download links were tested with HEAD or a range request of at most 1 KB. Two archive listings were read by fetching
  only the zip central directory with range requests; no data file was downloaded.

Short names:

- **Nederhoff 2024**: Nederhoff et al., GMD 17, 1789–1811, `https://gmd.copernicus.org/articles/17/1789/2024/gmd-17-1789-2024.pdf`.
- **Vertegaal 2026**: Vertegaal et al., NHESS 26, 1417–1433, `https://nhess.copernicus.org/articles/26/1417/2026/nhess-26-1417-2026.pdf`, and its supplement `…/nhess-26-1417-2026-supplement.pdf`.
- **Mester 2023**: Mester et al., NHESS 23, 3467–3485, `https://nhess.copernicus.org/articles/23/3467/2023/nhess-23-3467-2023.pdf`.
- **JRC 2019**: Probst and Annunziato, "Tropical Cyclone IDAI: analysis of the wind, rainfall and storm surge impact",
  EC-JRC, 9 April 2019, `https://reliefweb.int/attachments/45fa7fd2-c4f9-346d-b32c-c7deb07582c4/joint_research_centre_analysis_of_wind_rainfall_and_storm_surge_impact_09_april_2019.pdf`.
- **Schools 2018**: Deltares, "Multi-Hazard Risk Assessment for the Schools Sector in Mozambique", 1230818-002-ZKS-0008,
  2 May 2018, archived GFDRR PDF.
- **DRP**: World Bank / GFDRR, "Disaster Risk Profile: Mozambique", July 2019.
- **CCKP**: World Bank Group, "Climate Risk Country Profile: Mozambique" (2025), archived PDF.
- **GLOSS 1998**: Hoguane, "Information on Eastern African Sea Level – Mozambique", IOC, 1st draft November 1998,
  `https://gloss-sealevel.org/sites/gloss/files/publications/documents/mozambique_2001.pdf`.
- **Nehama 2022**: Nehama et al., J. Mar. Sci. Eng. 10, 1597, `https://www.mdpi.com/2077-1312/10/11/1597/pdf`.

## 1. Earlier hazard work for the World Bank (question 1)

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| A1 | Deltares produced "Mozambique – Coastal Flooding Hazard Assessment" for the World Bank, contract 7180360, 2017 (L01) | [S] | Schools 2018 p. 6, footnote 4: "Deltares (2017). Mozambique - Coastal Flooding Hazard Assessment, World Bank contract number 7180360, Reference 1230818-000-ZKS-0007". p. 27, Table 4.1: coastal flood source "Deltares (2017)", current climate and 2050, return periods "10, 25, 50, 100, 250, 500, 1000". p. 28: "Coastal flood hazard is available with a resolution of 90 m for both the current climate (2010)". |
| A2 | In the schools study, coastal flooding is 43% of classroom expected annual damage (L02) | [S] held in part | Already read (first note V14, p. 3). But see A3: the authors withdrew the coastal damage figures in the same report. |
| A3 | (Added) The coastal hazard behind A2 had an elevation error; the authors say not to use its damage values | [S] | Schools 2018 p. 63: "a processing error of the coastal flood hazard was found. More specific, the underlying digital elevation model was not correct". p. 64: "This means that the AED values should not be used further." Table 4.25: schools affected at RP100, old 154, revised 5, "96%" reduction. A revised dataset exists; no public copy was found. |
| A4 | The DRP's full results are held by the GFDRR Innovation Lab (L04) | [S] | DRP p. 4: "Full results for all asset types are available from GFDRR Innovation Lab." |
| A5 | The DRP may be reproduced for non-commercial purposes only (L05) | [S] | DRP p. 2: "this work may be reproduced, in whole or in part, for noncommercial purposes as long as full attribution to this work is given." Applies to the document. |
| A6 | Sofala, Nampula and Zambezia are most affected by storm surge (L06) | [S] | Settled in the first note (V6, DRP p. 9). |
| A7 | GAR15 "East Africa coastal flood hazard", GeoTIFFs for 10 to 250 years, built on SRTM 90 m and GEBCO_08; coverage field says South Sudan (L08) | [S] held in part | World Bank Data Catalog 0038572: "This dataset has been clipped from the GAR15 storm surge model by GFDRR for inclusion into ThinkHazard!"; resources for 10, 25, 50, 100 and 250 years; inputs "terrain elevation grids at a 90 meters resolution" and GEBCO_08 at "30 arc-seconds"; "Geographical Coverage South Sudan". The resolution of the grids themselves is not stated. The energydata.info CKAN copy gives `country_code` "SSD" and `release_date` "2015". Whether Mozambique is inside the extent cannot be told from either record. |
| A8 | (Added) Do the download links work? (report: "links untested") | [S] tested: no | Every resource in both records points to `www.geonode-gfdrrlab.org`. On 21 Dec 2026 all of them returned HTTP 301 to an unrelated domain (`api22oke.com`), which answered with a Cloudflare challenge (403). WHOIS for `geonode-gfdrrlab.org`: "Creation Date: 2026-06-08". [I] The GFDRR domain has lapsed and been registered by someone else; the links must not be followed for data. The Internet Archive CDX has no capture of the `.tif` files. |
| A9 | The dataset is CC BY 4.0 (L09) | [S] | Data Catalog: "License : Creative Commons Attribution 4.0". energydata.info: `license_id` "CC-BY-4.0". The licence holds; the files cannot be obtained from the listed links (A8). |
| A10 | No public copy of the Deltares 2017 report or data (L01 notes) | not found | World Bank documents search API: 0 hits for `"coastal flooding hazard assessment" Mozambique` and for `Deltares Mozambique coastal flooding`. `publications.deltares.nl`: the home page and the URL patterns tried for 1230818 and 11205711 return 404. Absence is not proven; nothing was found. |
| A11 | Deltares did a flood and erosion hazard study for the Beira coastal protection project (L10) | [L] | nature-basedsolutions.com page returns only a script shell with no text. A14 and B6 show the study exists. |
| A12 | The Beira protection design ran 2020–2022 with a 1:50 per year protection level (L11) | [S] | Nieuwenhuis (Royal HaskoningDHV), Heineke, Letitre (Deltares), Wilms, ICCE paper, p. 1: "to obtain a 1:50 per year flood protection level"; "an intensive stakeholder engagement process throughout the project (2020-2022)". The report names Letitre as author; he is third author. |
| A13 | The 2023 World Bank coastal-cities study made flood hazard maps for each coastal city; coastal flooding dominates in Beira (L12) | [S] held in part | World Bank, "Living on the water's edge" (p. 2: "The World Bank (2022)"), p. 20, Box 2-1: "The resulting flood hazard maps are available for each coastal city in SSA. The main outputs area available upon request for each city". The maps are on request, not published. p. 36: "in other cities like Beira, Dar es Salaam, or Luanda, coastal flooding is more dominant." |
| A14 | UNU-WIDER 2013: the current 100-year storm surge at Beira is about 1.9 m; 1-in-40 years by 2050 under a medium scenario (L14) | [S] | Neumann et al., WIDER WP 2013/036, p. 1: "current 100-year storm, which is associated with a storm surge of roughly 1.9 meters, to once every 40 years". Modelled (SLOSH). Datum, p. 6: heights "above the model's reference level, the National Geodetic Vertical Datum (NGVD)". p. 7: Maputo's 100-year surge "about 1 meter". |

## 2. Idai validation data (question 2)

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| B1 | Nederhoff 2024 validates Idai against two high-water marks near Beira (L16) | [S] | Nederhoff 2024 p. 8, Fig. 2 caption: "Model validation also takes place at two high-water marks close to the city (signified by a purple box)". |
| B2 | Observed marks: 3.6 m in the estuary and 2.9 m on the open coast, above MSL, measured (L17) | [S] | p. 9–10: "The observed high-water marks near Beira ranged from 3.6 m within the estuary to 2.9 m a.m.s.l. at the open coast". Measured; datum "a.m.s.l.", epoch and realisation not stated. Same as first note E5. |
| B3 | SFINCS reproduced them at 3.8 and 3.0 m above MSL, modelled (L18) | [S] | p. 10: "reproduced by SFINCS at, respectively, 3.8 and 3 m a.m.s.l."; "a positive bias of the model results at the coast of ∼ 10–20 cm". Read in the final paper, not the preprint the report cites. |
| B4 | Flood extent validated against Sentinel-1, CSI 0.59, all causes (L19) | [S] | p. 9: "The model can reproduce the Sentinel-1-derived extent with a critical success index of 0.59." Same page: "we suspect that the benchmark data might be off and that the coastal flooding already receded before the Sentinel data recorded the extent." |
| B5 | The paper is CC BY 4.0 (L20) | [S] | p. 1: "This work is distributed under the Creative Commons Attribution 4.0 License." |
| B6 | (Added) Where the marks are, who surveyed them, and whether they are published | [S] | p. 7: the marks (Deltares, 2021) are "one at Praia Nova, on the western side of the city, and another one at the open-coast beach in the southeast". No coordinates, survey date or method anywhere in the paper; their position is shown only in Fig. 2c. Reference list, p. 21: "Deltares: Beira Coastal Protection Preparation study: flood hazard modelling, document number 11205711-003-ZKS-0002, 2021." So the marks come from the unpublished Beira coastal protection hazard study (A11, A12). The 5 m terrain used near Beira is also from it, p. 7: "field survey data points collected during three campaigns in November–December 2020 across Beira, locally collected lidar with a resolution of 2 m". |
| B7 | (Added) Is the SFINCS set-up or the marks dataset published with Nederhoff 2024? | [S] no | p. 21, Code and data availability: "The Python code for this method is freely available to anyone and is published on Zenodo" (doi:10.5281/zenodo.10433070). Zenodo API: "Tropical Cyclone Forecasting Framework: TC-FF", licence MIT, one file of 35,460 bytes (the cyclone ensemble code). No model set-up, terrain, marks or extent. The landing page lists no supplement. |
| B8 | The Beira tide gauge was destroyed during Idai (L21) | [S] | C-RISE, "Importance of coastal sea level monitoring for Mozambique" (archived), p. 4: "Most recently, the tide gauge at Beira was destroyed during cyclone Idai in March 2019." |
| B9 | Mester 2023 found no tide-gauge records and compared its surge only with GTSM (L22) | [S] | Mester 2023 p. 11: "there are no tide gauge records available in the region, we were only able to compare the model's surge heights to the" (continues: GTSM). p. 3: "no active tide gauge stations can be found on the coast of Beira (Beal et al., 2019), with the nearest station located in Inhambane". p. 5: no validation of GeoClaw for Idai was possible. |
| B10 | (Added) Mester 2023 data | [S] | p. 13: "Output of the flood depth algorithm, GeoClaw results, and TC Idai wind speed files can be accessed at" doi:10.5281/zenodo.10038190. Zenodo API: licence "cc-by-4.0", one file `TC_Idai_data_collection.zip`, 199,235,251 bytes (not opened). Modelled, not observed. The satellite imagery they used is not open: "Satellite imagery is used with the permission of Atmospheric and Environmental Research and African Risk Capacity." |
| B11 | Vertegaal 2026: no tide gauges for Idai; surge "estimated at 2.5 to 4.4 m" (L28) | [S] | Vertegaal 2026 p. 2: "storm surge heights estimated at 2.5 to 4.4 m" (citing JRC 2019 and WMO 2019). p. 7: "No tide gauge stations are available but our simulated coastal water levels are consistent with Probst and Annunziato (2019)". No high-water marks are used in the paper or supplement. |
| B12 | (Added) Vertegaal 2026 data and the satellite extents it used | [S] | p. 11: "The scripts and data used to set up the experiments in this study are available from Zenodo" (doi:10.5281/zenodo.17107289). That DOI is a concept DOI; the Zenodo API resolves it to record 22228372, "COMPASS repository for D1.3", v1.0.0, 2026-09-01, licence MIT. Its GitHub tag v1.0.0 holds scripts and data catalogues whose paths point to an internal drive (`root: p:/`; observation points `source_license: na`). No data files. Supplement p. 7, S1.5: extents from UNOSAT and CEMS GFM; "The critical success index is better for the UNOSAT (68 %) than for the CEMS (40 %) comparison"; "there is no flooding present in Beira for the CEMS product, even though flooding is documented". Licences of both extents not checked. |
| B13 | Area flooded by the sea in Idai | not found | Nothing new. First note E7 stands. |

## 3. Idai surge figure and other cyclones (question 3)

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| C1 | JRC calculated a maximum Idai surge of 4.4 m; the PDNA, citing it, says 4.5 m; unresolved (L23) | [S] held in part: both figures are in the JRC report | JRC 2019 p. 8: "4.4 m near Beira on 14 March 22:00 (UTC)", from calculations "using as input the atmospheric data of NOAA HWRF of 15 March 00:00 UTC". p. 2, the summary: "a large storm surge (calculations: up to 4.5 m) affected this area". Modelled surge only, p. 9: "JRC storm surge calculations don't include wave, tide and river effects." Not observed, p. 9: "cannot be confirmed by the sea level measurements, since there are no stations available in the area." No datum is stated; the report does not name the model (the first note, E3, has HyFlux2 from Eilander 2023a). [I] 4.4 m is the specific value, at a stated place and time; 4.5 m is the rounded summary of the same run. Use 4.4 m. |
| C2 | Couasnon et al. quote 4.4 m from JRC (L23 source) | [S] | NHESS preprint nhess-2019-205, p. 1: "there are no observations of sea levels freely available; maximum storm surge of 4.4 m were calculated for this location". |
| C3 | WMO: surge "estimated at 2.5 m"; landfall a few hours after high tide (L24) | [S] | WMO via ReliefWeb, 15 Mar 2019: "storm surge estimated at 2.5m height affected the region"; "The worst-case scenario was narrowly avoided owing mostly to the few hours delay of landfall compared to high tide." Method and datum not stated. [I] Probably the same real-time JRC estimate as the ECHO flash of the same day (first note E1, 2.5 m); not confirmed. |
| C4 | RSMC La Réunion forecast 4 m at Beira, 7–8 m at the Pungwe mouth (L26) | [S] news | Weather Underground, 14 Mar 2019: "the city can expect a storm surge of 13 feet (4 meters)". Forecast, relayed by news; the RSMC bulletin was not opened. |
| C5 | Tidal range at Beira on 14 March 2019 about 2 m (L27) | [S] news | Same article: "The difference between high tide and low tide on Thursday is about 6 feet (2 meters)". From tide tables via news. |
| C6 | GDACS: Freddy maximum surge 0.6 m, 21 Feb (L29) | [S] | GDACS report page: "Maximum storm surge 0.6 m (21 Feb 17:00 UTC)". The same page lists RSMC 0.3 m and HWRF, GFS and ECMWF 0.7 m. Modelled; datum not stated; the 21 Feb time is near Madagascar, as the report says. |
| C7 | ERCC map: Freddy surge classes up to 1–1.5 m (L30) | [L] | Map image; not opened (low priority, sets no parameter). |
| C8 | RSMC forecast 2–2.5 m near Quelimane for Freddy (L31) | [S] news | The Watchers, 11 Mar 2023: "A surge estimated between 2 to 2.5 meters (6.5 to 8.2 feet) is possible near the landing zone at Quelimane". Forecast. |
| C9 | COMPASS: Freddy's coastal surge about 0.3 m (L32) | [S] | COMPASS story: "Though coastal storm surge reached only about 0.3 m". Basis (measured or modelled) not stated. |
| C10 | GDACS: Chido 0.4 m at Miquindane (L33) | [S] | GDACS ECMWF page: "The maximum Storm surge height is 0.4m in Miquindane , Mozambique . This height is estimated for 15 Dec 2024 04:15 UTC". Modelled. |
| C11 | GDACS: Jude maximum surge 0.5 m (L35) | [S] | GDACS report page: "Maximum storm surge 0.5 m (10 Mar 00:00 UTC)". Modelled. |
| C12 | GDACS GFS bulletin 18: Beira 0.3 m during Jude (L36) | [S] | GDACS GFS bulletin 18 page: "13 Mar 2025 00:00 Beira Mozambique 0.3". Modelled. |
| C13 | GDACS: Gezani maximum surge 0.6 m (L38) | [S] | GDACS report page: "Maximum storm surge 0.6 m (10 Feb 23:00 UTC)". Modelled. |
| C14 | WMO relayed a forecast surge up to 1 m in Inhambane for Gezani (L39) | [S] | WMO news, 13 Feb 2026: "a storm surge of up to 1 meter, according to the forecasts." Forecast. |

The GDACS API (`gdacsapi/api/cyclonesurge/getdetails`) also gives a whole-track maximum for each forcing model, and
these differ from the summary figures above: Freddy 0.48 to 0.74 m, Chido 0.44 to 0.92 m, Jude 0.64 to 0.79 m, Gezani
1.11 to 1.12 m. All are modelled by the same JRC system with different weather inputs. None of these figures is a
measurement.

## 4. Sea level at the coast (question 4)

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| D1 | CCKP: 0.24 m by 2050 and 0.75 m by 2100, SSP3-7.0, relative to 1995–2014 (L41) | [S] | Settled (first note S2, CCKP p. 19). |
| D2 | The profile's footnote points to the NASA tool at 20°S, 35°E; that this point gave 0.24 / 0.75 m is inferred (L42) | [S] held in part | CCKP p. 20, footnote 15: "NASA Sea Level Projection tool at 20°S, 35°E". It is attached to the sentence ending "0.5 m during the second half of the 21st century with respect to the 1995–2014 baseline" (p. 19–20), the 0.3 m / 0.5 m threshold sentence. The 0.24 / 0.75 m sentence carries no footnote. Figure 8's caption says "Data from NASA" with footnote 14, which is a link titled "What are low confidence scenarios?". The report's reading is right; the point behind 0.24 / 0.75 m stays unstated (first note S4 stands). |
| D3 | 18 cm (13–25) from 2020 to 2050 (L43) | [S] | Settled (S2). |
| D4 | 69 cm (51–94) from 2020 to 2100 (L44) | [S] | Settled (S2). |
| D5 | IEA: 0.21 / 0.24 m by 2050, 0.48 / 0.72 m by 2100 (L46) | not checked | Not in the priority list. |
| D6 | AR6 projections require citing AR6 WG1 chapter 9, FACTS and the dataset version; licence not seen (L48) | [S] | Zenodo API, record 5914710 (concept 5914709), version 20210809: licence field "cc-by-4.0". Description: "users of the projections are obligated to cite chapter 9 of Working Group 1 contribution to the the IPCC Sixth Assessment Report", plus the FACTS paper and the dataset version. |
| D7 | (Added) How values at Beira and Quelimane could be read | [S] file list; [I] method | Record 5914710 holds `ar6-regional-confidence.zip` (9,243,771,601 bytes). Its central directory, read by range request, lists `regional/confidence_output_files/medium_confidence/ssp{119,126,245,370,585}/total_ssp*_medium_confidence_values.nc`, 71–75 MB each. [I] Zenodo answers range requests (HTTP 206 seen), so each of these files can be fetched alone, and the nearest grid cells read without the 9 GB archive. Whether the files hold 1° grid points near Beira (about 19.8°S, 34.8°E) and Quelimane, or PSMSL gauge points, was not checked. |

## 5. Tide gauges and tides (question 5)

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| E1 | Nehama 2022, Table 1: Beira record from IOC SLMF, day 50 of 2002 to end of 2003, "Datum" 3.57; paper CC BY 3.0 (L49) | [S] held in part; licence contradicted | Nehama 2022 p. 5, Table 1: "Beira −19.82 34.83 50/2002–365/2003 5222 3.57 IOC SLMF". The paper is CC BY 4.0, not 3.0, p. 1: "Creative Commons Attribution (CC BY) license (https://creativecommons.org/licenses/by/4.0/)". "5222" is the satellite-tracks column, not a count. |
| E2 | Maputo record: IOC SLMF, 2002–2004, "Datum" 2.17 (L50) | [S] | Table 1: "Maputo −25.97 32.57 1/2002–366/2004 570,146 2.17 IOC SLMF". |
| E3 | Inhambane record: UHSLC, 2011, "Datum" 5.31 (L51) | [S] | Table 1: "Inhambane −23.87 35.38 66/2011–365/2011 5,146,222 5.31 UHSLC". |
| E4 | Beira and Inhambane records too short or inconsistent for validation (L52) | [S] | p. 1: "No altimetry data could be validated for Inhambane and Beira stations due to lack of consistent and sufficiently long tide gauge records." |
| E5 | What the "Datum" column means | not confirmed | The caption defines only columns 4 and 5: "Column 4: time interval used for validation in Julian day/year format. Column 5: satellite tracks that lie within 300 km from TG location." The text says the data are "referenced to Chart Datum" (UHSLC) and "similarly referenced to Chart Datum" (IOC). The "Datum" values are not explained anywhere in the paper. Do not use them as chart datum relative to MSL. |
| E6 | UHSLC holds research-quality hourly data for Maputo, id 190, versions A and B, on station zero; years not captured (L54) | [S] | ERDDAP `global_hourly_rqds`: "Maputo,190,A,mapu,station zero,-26.1667,32.7" and "Maputo,190,B,mapu,station zero,-25.975,32.57". UHSLC quality reports: 190A "Span of data : 01 Jan 1974 - 31 Dec 1974" (contributor Instituto Hidrografico, Lisbon); 190B "Span of data : 30 Jun 1981 - 31 Dec 1986" (contributor INAHINA), with gaps 1982–1983 and 1985; "All heights have been referred to the station tide staff zero which is linked to fixed bench marks". The first and last rows of the hourly CSV files agree. |
| E7 | (Added) Which Mozambican stations UHSLC holds | [S] | ERDDAP, research quality, country Mozambique: Antonio Enes 191, Inhambane 900, Maputo 190, Nacala 193, Pemba 192, all "station zero". Fast delivery: Inhambane 900 and Pemba 192 only. No Beira and no Quelimane. |
| E8 | UHSLC terms "not found" (report) | [S] | ERDDAP dataset attribute `license`: "The data may be used and redistributed for free but is not intended for legal use, since it may contain inaccuracies." [I] This is ERDDAP's standard wording, set on UHSLC's own server; no Mozambique-specific notice was seen (the legacy portal shows one only for South African data). |
| E9 | PSMSL lists Beira (1888) as metric-only; years not captured (L55) | [S] | PSMSL station 1888: "WARNING: METRIC STATION THIS IS NOT RESEARCH QUALITY DATA. USE WITH EXTREME CAUTION."; "Time span of data: 1996 – 2000 Completeness (%): 67"; "Beira is an historic station. Last data 2000." Data authority INAHINA. |
| E10 | PSMSL Maputo (986): 1961–2001, 40% complete, historic, MN1 benchmark destroyed 1999; float replaced by radar in 2007 (L56) | [S]; radar [L] | PSMSL station 986: "Time span of data: 1961 – 2001 Completeness (%): 40"; "MN1 Benchmark destroyed 1999 during harbour works, and replaced by MN23 nearby."; "Maputo is now an historic station. Last data 2001." Also "RLR(1967) is 10.9m below BM MN1". The 2007 radar statement is from a GLOSS 2007 report not opened. |
| E11 | PSMSL terms "not checked" (report) | [S] | No licence on the station, obtaining or referencing pages. Referencing page: "we ask that you reference the last paper describing the data set, as well as the data set itself." |
| E12 | INAHINA benchmarks are referred to chart datum (L58) | [S] | GLOSS 1998 p. 10: "All the benchmarks are fixed and referred to the Chart Datum (zero hydrographic)." p. 11, Table 2-2: Beira MN1, 1968, IHP, "9.018" m; also SUNP11 8.789, NP19 8.014, MN4 7.943, MN5 7.978 m. The document is a "1st draft, November 1998" (p. 1). |
| E13 | Beira gauge, OTT R20, fishing harbour, 1995 (L59) | [S] | GLOSS 1998 p. 4, Table 2-1: "Beira Beira fishing harbour OTT R20 20102 1995 No". |
| E14 | Quelimane gauge 13–14 nautical miles up the Rio dos Bons Sinais (L60) | [S] | p. 9: "The city is located at about 13-14 nautical miles up the River dos Bons Sinais". |
| E15 | Mean spring range near Beira harbour about 6.4 m (L61) | [S] | p. 8: "The mean tidal range near Beira Harbour during the spring is about 6.4 m (Brinca et al., 1982)". A range, so no datum needed. |
| E16 | HAT 6.6 m in northern Sofala Bay (L62) | [S] | p. 8: "JCI Limited (1998) has estimated 6.6 m for the Highest Astronomical Tide for the northern part of Sofala Bay." Datum not stated. [I] A HAT is usually given above chart datum; the source does not say so. |
| E17 | Maputo Bay spring range about 3 m (L63) | [S] | p. 6: "The tides are semi-diurnal, with an appreciated diurnal inequality, about 3 metres during the spring tides." |
| E18 | (Added) Chart datum relative to mean sea level at Beira | not found | GLOSS 1998 gives benchmark heights above chart datum but no relation of chart datum to MSL. PSMSL has no RLR for Beira (metric only); UHSLC has no Beira record; Nehama's "Datum" column is undefined (E5). |
| E19 | Beira's M2 amplitude 1.81 m, the largest on the coast (L64) | [L] | ResearchGate page behind a login wall; no other copy was named. Nederhoff 2024 Appendix A (p. 18) calibrates tides at Beira but gives no M2 value. |
| E20 | GESLA-3 Part 1 is CC BY 4.0; Part 2 CC BY-NC 4.0 (L65) | [S] | DataCite, Part 1 (10.5285/d21a496a-a48e-…): rights "creative commons attribution 4.0 international license"; description: "These data are made available under the creative commons CC-BY 4.0 license." Part 2 (…a48f-…): "These data are made available under the creative commons BY-NC 4.0 license."; its providers are City of Venice, Zagreb and CMEMS only. Part 1's providers include UHSLC and GLOSS. The BODC catalogue pages returned an empty page shell. |
| E21 | GESLA-3 records carry their contributors' licences (L67) | [L] | Wiley returned 403 to the PDF; not opened. |
| E22 | (Added) Is any Mozambican station in GESLA-3? | [L] | `www.gesla.org` fails TLS verification here (incomplete certificate chain, also with the certifi bundle); no Internet Archive capture of the station list was found. [I] If any Mozambican records are in GESLA-3, they would come from UHSLC (E7) and fall in Part 1; not checked. |
| E23 | IOC SLMF is CC BY-NC 4.0, from VLIZ IMIS dataset 6704 (L69) | [S] | VLIZ IMIS dataset 6704: "This dataset is licensed under a Creative Commons Attribution-NonCommercial 4.0 International License"; citation doi:10.14284/482; "Other conditions might be applicable by contacting the relevant data originators." INAHINA is listed as "data provider". |
| E24 | (Added) Which Mozambican stations the IOC facility lists today | [S] | IOC `service.php?query=stationlist&showall=all`: codes `beir` (Beira, listed at −19.494, 34.5, status 3, created "2026-07-01"), `inha` (Inhambane, "Station removed for harbour constructions") and `pemba`. No Maputo entry. Status 3 is not explained. [I] A Beira entry created in July 2026 may be a new gauge; not checked. |
| E25 | (Added) Quelimane gauge "nothing found" (report) | [S] | C-RISE p. 4: "only five of these (Maputo, Inhambane, Pemba, Nacala and Quelimane) are currently operational" (brief of about 2021). So a Quelimane gauge operated recently, but no archive opened here holds its data (E7, E9, E24). |

## Count

73 statements: 63 [S], 5 [L] (A11, C7, E19, E21, E22), 3 not found (A10, B13, E18), 1 not confirmed (E5), 1 not
checked (D5). Inferences [I] are marked inside rows (A8, C1, C3, D7, E8, E16, E22, E24); none stands alone. By
table: question 1, 14 (12 [S], 1 [L], 1 not found); question 2, 13 (12 [S], 1 not found); question 3, 14 (13 [S],
1 [L]); question 4, 7 (6 [S], 1 not checked); question 5, 25 (20 [S], 3 [L], 1 not found, 1 not confirmed). Of the
[S] rows, four hold in part (A2, A7, A13, D2), one holds in part with a contradicted detail (E1, licence CC BY 4.0, not
3.0), one is a held-in-part settlement of the report's open point (C1), and A8 shows that the report's recommended
open layer cannot be downloaded. Three rest on news (C4, C5, C8) and one gives no basis (C9). 12 rows were added
here, marked "(Added)".

## The four open points

1. **Coordinates of the Idai marks.** Not published. Nederhoff 2024 gives only words ("Praia Nova, on the western side
   of the city" and "the open-coast beach in the southeast") and a map box (B6). No supplement, no data statement, no
   dataset (B7). The marks come from Deltares 2021, "Beira Coastal Protection Preparation study: flood hazard
   modelling", 11205711-003-ZKS-0002, which is not public. Vertegaal 2026 does not use them (B11, B12).
2. **4.4 or 4.5 m.** Both are in the JRC report itself: 4.4 m near Beira at 14 March 22:00 UTC (p. 8) and "up to
   4.5 m" in the summary (p. 2). Modelled surge only, HWRF forcing, no tide, waves or river, no datum, no observation
   to confirm it (C1). Use 4.4 m, labelled "modelled surge (JRC), excluding tide".
3. **GAR15 links.** They do not work. All point to `geonode-gfdrrlab.org`, which now redirects to an unrelated
   domain; the domain was registered on 8 June 2026 (A8). Licence CC BY 4.0 holds (A9); coverage of Mozambique cannot
   be told from metadata (A7).
4. **Chart datum against MSL at Beira.** Not found in any source opened (E18). The GLOSS report gives benchmark
   heights above chart datum only (E12); Nehama's "Datum" column is undefined (E5).

## What this changes in stage M15

Proposals for the owner, by the plan's own headings. The plan is not edited here.

- **Why.** Drop or qualify the schools argument ("for schools the sea is the larger driver nationally (43% against
  37%, V14)"). The authors found an elevation error in that coastal hazard and wrote that its damage values "should
  not be used further" (A3). The other reasons (V1, V2, V9, V11, V12) are unaffected. Add, if wanted, the 2022 World
  Bank coastal-cities finding that coastal flooding dominates in Beira (A13), with UNU-WIDER's modelled 1.9 m
  100-year surge as context (A14).
- **Step 2, data.**
  - Do not plan on the GAR15 grids as a cross-check: they cannot be obtained, and the listed host must not be used
    (A8). If a cross-check is wanted, COAST-RP against Benito 2024 or Eilander 2023b is enough.
  - Tide gauges: no gauge record covers Idai (B8, B9, B11). Beira has PSMSL metric data 1996–2000, "not research
    quality" (E9), and IOC data 2002–2003 under CC BY-NC 4.0 (E1, E23). Neither meets the plan's "open and
    redistributable" rule for a published input, and neither is long enough to fit anything (E4). Proposal: take the
    tide from GTSM/CoDEC, and use the Beira spring range of about 6.4 m (E15) only as a check of order, never as an
    input. Maputo (UHSLC 190, free use and redistribution, E6, E8) is far from Beira and is not needed.
  - Add two candidate validation layers, each with a licence check first: the UNOSAT and CEMS GFM Idai extents used by
    Vertegaal 2026 (B12), and Mester 2023's modelled Idai flood depths (CC BY 4.0, B10) as a model-to-model
    comparison, labelled modelled.
- **Step 4, the Idai check.**
  - The two marks have no coordinates (point 1). Proposal: compare each with the range of modelled maximum levels
    along its described stretch (the Praia Nova shoreline; the south-eastern open beach), state that the positions
    are approximate, and report the range rather than a single cell value.
  - Their datum is "a.m.s.l." with no epoch (B2). Keep the module in MSL and do not mix in chart-datum figures (E12,
    E16, E18).
  - Satellite extents under-record coastal flooding at Beira: Nederhoff suspected the water had receded before the
    Sentinel-1 pass (B4), and the CEMS product shows no flooding in Beira at all (B12). The extent check should
    therefore weigh the estuary and the river flooding, not the city's coast.
  - JRC's 4.4 m is a surge-only model value (C1). It can be compared with the module's surge component at the same
    place and time, not with the total water level or the marks.
  - Pass criterion: "Idai marks reproduced within the stated error of the terrain (0.43 m)" stays, with the location
    caveat above written into the verdict. For reference, Nederhoff's model was 0.1–0.2 m high at both marks (B3).
  - A request to Deltares or the World Bank for the marks' coordinates and the 2021 report is an outside contact and
    is the owner's decision.
- **Step 7, sea-level rise.** The CCKP figures stay "national, location not stated" (D2). Proposal: replace them with
  AR6 medium-confidence values at the grid cell nearest Beira, read from the per-SSP `total_ssp*_medium_confidence_values.nc`
  files (about 72 MB each, fetchable alone, CC BY 4.0 with the three required citations; D6, D7). If this is not
  done, keep the current wording.
- **Before it starts.** The research prompt the plan asks for has now been run and checked. What remains is under
  "Still open"; none of it blocks a start, because the module can run on COAST-RP, GTSM/CoDEC and DeltaDTM with the
  two marks as approximate targets.

## Still open

For a next prompt, a data download or the owner:

1. Coordinates, survey date, method and datum of the two Idai marks, and whether the Deltares 2021 Beira study
   (11205711-003-ZKS-0002) can be obtained. Only the authors or the World Bank can answer; an outside contact.
2. The licences of the UNOSAT and CEMS GFM Idai flood extents (B12), and the contents of Mester's
   `TC_Idai_data_collection.zip` (199 MB, CC BY 4.0, B10).
3. AR6 values at Beira and Quelimane: download the five `total_ssp*_medium_confidence_values.nc` files, check which
   points lie nearest, and record medians and 17th–83rd percentiles for 2050 and 2100 (D7).
4. Chart datum relative to MSL at Beira and Quelimane, and spring and neap ranges, from INAHINA tide tables or the
   Admiralty Tide Tables (E15–E18). Also the meaning of Nehama's "Datum" column (E5).
5. Whether the IOC facility's Beira entry created on 1 July 2026 is a new gauge, and if so its data and terms (E24).
   And the Quelimane gauge reported operational about 2021 (E25): who holds its data.
6. Whether any Mozambican station is in GESLA-3, and under which part (E22).
7. Whether the revised Deltares 2017 coastal hazard (A3) or the GAR15 East Africa grids (A7, A8) exist anywhere else,
   for example behind ThinkHazard. Low priority: neither is needed for the module.
8. The M2 amplitude at Beira (E19), from a source that can be opened.

## Not checked

L46 (IEA sea-level figures), L30 (ERCC map), and the report's sections 3 and 4 (dataset table and recommendations) as
a whole; their individual claims are covered by the rows above where they set an input.
