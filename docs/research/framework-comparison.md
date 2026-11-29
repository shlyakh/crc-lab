# Climate Risk Commons and other open risk frameworks: a sourced comparison

Research note, 2026-11-29 (Demo 1). Web-sourced; cells not tested here are unverified until checked.

The note compares CRC (crc-sdk 1.1.0 and crc-framework 1.1.0, RiskThinking) with thirteen other risk
frameworks. Every cell carries one tag:

- **tested here**: a test or report in this repository, named in the list under the table (`T` ids);
- **read at the source**: a page, file or repository opened on 2026-11-29, with its URL and version
  (ids by framework, e.g. `CL3`);
- **not checked**: nothing was read for it, so the cell says nothing;
- **reported by the Deep Research report, not checked**: a statement taken from the Deep Research
  report described in §10 whose source was not opened or did not say it; it is a lead, not evidence.

How the reading was done. CRC was read in the local reference clones at tag v1.1.0 (crc-sdk,
crc-framework-rs) and crc-docs at commit 5f61ee7 (2026-11-24); releases newer than the pins were
listed with `git ls-remote` on 2026-11-29. The other frameworks were read by three research agents
on 2026-11-29 (repository files at the release tag where one exists, documentation pages, licence
files, release pages and PyPI). The main session re-opened the claims marked ✓ in the source lists
and found them as stated. A statement "none found" means that the places named were searched; it is
not a proof of absence. Wording is neutral; nothing here is a grade or a ranking.

Earlier comparisons in this repository, which this note does not redo: `docs/research/event-loss-prior-art.md`
(CLIMADA, Oasis LMF, OpenQuake: event-loss conventions, read at code on 2026-11-27),
`docs/crc-event-loss-for-reviewers.md` §6–8, `docs/flood/event-loss-extension.md`,
`docs/flood/requirements.md` D3, D7 and the table of cross-check engines (§3), the install trials in
`docs/flood/reports/F0-derisk.md` and the Hazus / FAST curves in `docs/flood/loss-rules.md` C-1.
Two points in the earlier notes need a correction; they are in §8.

## 1. Versions read

| Framework | Version read | Release date | Group |
|---|---|---|---|
| CRC: crc-sdk, crc-framework | 1.1.0 and 1.1.0 (1.2.0 pre-releases exist) | 2026-11-26 | subject |
| CLIMADA (`climada_python`) | 6.2.0 | 2026-11-06 | event-loss engines |
| Oasis LMF (`oasislmf`) | 2.5.10 | 2026-11-26 | event-loss engines |
| OpenQuake engine | 3.26.2 (3.27.0 is the development line) | 2026-07-23 | event-loss engines |
| Delft-FIAT, with HydroMT-FIAT | 0.4.0 (docs read on the 1.0.0rc1 line); HydroMT-FIAT 0.5.10 | 2025-10-28 | flood tools |
| FloodAdapt (`flood-adapt`) | 1.1.13 | 2026-07-02 | flood tools |
| Hazus (FEMA) | 7.2 | June 2026 (two dates, see HZ1) | flood tools |
| FAST (FEMA) | 0.0.7 (GitHub; repository no longer updated) | 2021-03-17 | flood tools |
| OS-Climate physrisk (`physrisk-lib`) | 1.11.3 | 2026-11-27 | climate finance |
| RiskScape (New Zealand) | 1.14.0 | 2026-07-02 | national and multi-hazard (desk research) |
| CAPRA (CAPRA-GIS) | 2.4.0 | 2018-08-23 | national and multi-hazard (desk research) |
| InaSAFE | 5.0.x (last GitHub release 5.0.3) | 2021-11-02 | national and multi-hazard (desk research) |
| HazImp (Geoscience Australia) | 1.4.5 | 2026-09-28 | national and multi-hazard (desk research) |
| RiskChanges | 2.1.0 | 2022-06-14 | national and multi-hazard (desk research) |

Inclusion. No second climate-finance physical-risk tool with an open repository and documentation
was found (searched: GitHub and the web; proprietary services were not considered). InaSAFE, HazImp
and RiskChanges were the national or multi-hazard tools found with a primary repository and docs
that could be opened. Excluded: Geoscience Australia's EQRM (repository archived in 2016), TCRM (a
cyclone hazard model, not a risk framework), the World Bank's MOVER (repository not found).

## 2. Summary (shown on the Demo 1 page)

The page's table is generated from this table by `python -m flood_lab.comparison`; a test fails when
`site/flood/data/comparison.json` differs from it. The references are defined under Tables 1–4.

<!-- comparison-summary:start -->
| Framework | Purpose | Hazard data shipped | Loss statistics | Adaptation and cost-benefit | Licence (code; data) |
|---|---|---|---|---|---|
| CRC 1.1.0 | Climate-risk data access, hazard curves at assets, impacts, VaR and CVaR [read CR1] | CRC Open: 63 hazards, SSP5-8.5; readers for 17 public providers [read CR2, CR4] | VaR as lower quantile, CVaR, mean of one law; no event-loss table, no AEP/OEP [tested T1, T2, T6] | None in the docs read [read CR1, CR5] | AGPL-3.0-or-later; CRC Open CC BY-NC 4.0 [read CR8, CR4] |
| CLIMADA 6.2.0 | Climate risk assessment and adaptation appraisal [read CL1] | Data API: 8,667 active datasets, among them hazard sets [read CL2] | Expected annual impact; per-event exceedance curve [read CL6] | Measures; cost-benefit ratio per measure [read CL8] | GPL-3.0; data API CC BY 4.0 [read CL9, CL2] |
| Oasis LMF 2.5.10 | Building and running catastrophe models, (re)insurance [read OA1] | None with the toolkit; models from providers [read OA2] | AAL, AEP, OEP, TVaR; return period = periods / rank [tested T1] | None found [read OA7] | BSD-3-Clause; exchange schemas CC0-1.0 [read OA8, OA5] |
| OpenQuake 3.26.2 | Seismic hazard and risk [read OQ1] | Demos only; GEM models separate [read OQ2] | Average losses; AEP and OEP curves, none beyond effective time [read OQ6] | Retrofit benefit-cost ratio [read OQ8] | AGPL-3.0; GEM models CC BY-SA or CC BY-NC-SA [read OQ9, OQ2] |
| Delft-FIAT 0.4.0 | Flood damage and risk calculation core [read DF1] | None; user flood maps [read DF2] | Damage per event; expected annual damage [read DF5] | None in FIAT [read DF2] | MIT; HydroMT-FIAT GPL-3.0 [read DF6] |
| FloodAdapt 1.1.13 | Flood adaptation planning around SFINCS and Delft-FIAT [read FA1] | None; a demo database [read FA1] | Expected annual damage, also equity-weighted [read FA3] | Measures; benefits, BCR, NPV, IRR [read FA6] | LICENSE GPL-3.0, PyPI classifier CC0 [tested T4] |
| Hazus 7.2 | FEMA loss estimation: flood, hurricane, earthquake (US) [read HZ1] | Flood: user depth grids; a national building inventory [read HZ2, HZ4] | Loss per return period; AAL from 3 or more return periods [read HZ2] | None found [read HZ3] | Licence text not found [not checked] |
| FAST 0.0.7 | Building-level flood loss by the Hazus method [read FS1] | None; user depth raster [read HZ5] | Loss per building; AAL (factsheet) [read HZ5] | None documented [read FS1] | GPL-3.0 [read FS1] |
| physrisk 1.11.3 | Asset-level physical climate risk for finance [read PR1] | Inventory of 50 hazard resources, licences per resource [read PR2] | AAL, AEP, OEP in the methodology [read PR3] | Aim stated; no cost-benefit module found [read PR1, PR3] | Apache-2.0; data per resource [read PR6, PR2] |
| RiskScape 1.14.0 | Multi-hazard risk processing engine (NZ) [read RS1] | None found [read RS1] | Event-loss tables, AEP, AAL [read RS2] | Not checked [not checked] | AGPL-3.0, "for research purposes only" [read RS4] |
| CAPRA-GIS 2.4.0 | Probabilistic disaster-risk platform [read CA1] | None found [read CA2] | PML curve [read CA3] | "Probabilistic cost-benefit ratio" [deep research, not checked] | None on ecapra.org; a 2011 presentation says Apache 2.0 or BSD [read CA1, CA6] |
| InaSAFE 5.0 | Impact scenarios for disaster planning, QGIS plugin [read IS1] | None shipped [read IS1] | Not checked [not checked] | Not checked [not checked] | GPL-3.0 [read IS1] |
| HazImp 1.4.5 | Natural-hazard impact assessment [read HI1] | Test data only [read HI1] | Loss ratio per asset, by region [read HI5] | None in the docs [read HI7] | AGPL-3.0 [read HI1] |
| RiskChanges 2.1.0 | Multi-hazard decision support for risk-reduction alternatives [read RC1] | Not checked [not checked] | Expected annual impact from 3 or more return periods [read RC2] | Cost-benefit (NPV, BCR) and cost-effectiveness [read RC1] | CC BY-NC-SA 3.0 [read RC3] |
<!-- comparison-summary:end -->

## 3. Purpose, hazard data, hazard representation

**Table 1.**

| Framework | Purpose and audience | Hazard data it ships, provenance, licences | How hazard is represented |
|---|---|---|---|
| CRC 1.1.0 | Data access, canonical datasets, numerical laws and impacts for climate-risk calculations; "everyday climate-risk questions" [read CR1, CR4] | CRC Open (pre-fitted curves, 63 hazards, SSP5-8.5, H3 cells); 17 public providers; each resource records licence, attribution, retrieval time, checksum [read CR2, CR3, CR4] | Curves per location: quantile knots under an annual-probability declaration, or a fitted law; no event-set type in the API contracts [read CR5, CR7] |
| CLIMADA 6.2.0 | Climate risk assessment and adaptation-option appraisal; researchers, policymakers, businesses [read CL1] | Data API: 8,667 active datasets, all CC BY 4.0, among them tropical cyclone, river flood, earthquake, wildfire, winter storm, hail [read CL2] | Event set on centroids: sparse intensity matrix, a frequency per event; historical and synthetic events [read CL3] |
| Oasis LMF 2.5.10 | Toolkit to develop, test and run catastrophe models (ground-up, insured, reinsurance); mainly the (re)insurance market [read OA1] | None with the toolkit; models come from providers; example models (PiWind, a toy UK windstorm, BSD-2-Clause) [read OA2] | Footprint: per event and area-peril, a probability distribution over intensity bins; events mapped to periods, optional period weights [read OA3] |
| OpenQuake 3.26.2 | Seismic hazard, risk and decision-making tools; GEM Foundation and collaborators [read OQ1] | Demos only; GEM models are separate: Mosaic of 36 hazard models, global hazard map v2026.1 (CC BY-NC-SA 4.0 data; commercial use by licence) [read OQ2] | Source models with logic trees; hazard curves and maps (classical); stochastic event sets and ground-motion fields (event-based); scenarios [read OQ3] |
| Delft-FIAT 0.4.0 | Flood damage and risk calculation core for rasters and vector assets; model building in HydroMT-FIAT [read DF1] | None; user flood maps, e.g. from SFINCS [read DF2] | Depth or water-level grids per event; for risk, one band per return period [read DF2] |
| FloodAdapt 1.1.13 | Decision support for flood adaptation planning (GUI and Python API) around SFINCS and Delft-FIAT; not for engineering design [read FA1] | None: no baseline SFINCS or FIAT models; a Charleston demo database "for educational purposes only" [read FA1, FA2] | SFINCS runs per event; a probabilistic event set with frequencies gives return-period depth maps, log-linear in return period [read FA3] |
| Hazus 7.2 | FEMA GIS-based loss estimation for flood, hurricane and earthquake in the US [read HZ1] | Flood: depth grids must be imported by the user since 7.0; hurricane through HURREVAC; data licences not stated in pages read [read HZ2] | User depth grid per scenario; annualised loss needs three or more return periods [read HZ3] |
| FAST 0.0.7 | Building-level flood loss with the Hazus flood method and the user's own inventory [read FS1] | None; a user depth raster (.tiff, feet) [read HZ5] | One depth grid per run; annualised loss from three or more return-period grids (factsheet) [read HZ5] |
| physrisk 1.11.3 | Library for physical climate risk at assets and the benefit of resilience measures [read PR1] | Inventory of 50 hazard resources (WRI Aqueduct floods, JRC and 4TU river flood, Copernicus wind, others), on AWS ASDI; licences per resource, 8 marked "Commercial" [read PR2] | Gridded indicators, mostly return-period maps per scenario and year, turned into exceedance probabilities; an event-based approach is also described [read PR3] |
| RiskScape 1.14.0 | Spatial data-processing engine for multi-hazard risk to people, buildings, infrastructure [read RS1] | None found; user layers [read RS1] | User hazard layers; probabilistic models through event-loss tables (event-based, weighted, hazard-based); scenarios [read RS2] |
| CAPRA-GIS 2.4.0 | Platform of software, methods and training for probabilistic disaster-risk assessment; started 2008 (CEPREDENAC, UN ISDR, IDB, World Bank) [read CA1] | None found; hazard modules per peril, some pages "under construction" [read CA2] | Grid hazard files (`.ame`) of scenarios with frequencies of occurrence [read CA3] |
| InaSAFE 5.0 | Disaster impact scenarios for planning, preparedness and response (Indonesia BNPB, Australia, World Bank) [read IS1] | None shipped per README; eight hazard types defined [read IS2] | Hazard layers classified into hazard classes [read IS2] |
| HazImp 1.4.5 | Natural-hazard impact assessment (Geoscience Australia) [read HI1] | Test data only, "should not be considered as realistic" [read HI1] | One hazard raster, e.g. wind speed [read HI2] |
| RiskChanges 2.1.0 | Multi-hazard decision support to compare risk-reduction alternatives, now and in future [read RC1] | Not checked [not checked] | Hazard layers for at least three return periods per hazard [read RC2] |

Sources for Table 1 (all read 2026-11-29):

- **CR1** crc-sdk v1.1.0 `README.md`, `docs/README.md` (https://github.com/RiskThinking/crc-sdk/tree/v1.1.0); crc-framework-rs v1.1.0 `README.md` (https://github.com/RiskThinking/crc-framework-rs/tree/v1.1.0).
- **CR2** crc-sdk v1.1.0 `docs/sources.md` (provider table: `CRCOpen` and 17 public providers; asset inputs; confidence intervals).
- **CR3** crc-sdk v1.1.0 `docs/data-licences.md` ("Unknown facts remain absent; there is no invented default license or attribution").
- **CR4** crc-docs `README.md` and `llms.txt`, commit 5f61ee7 (2026-11-24), https://github.com/RiskThinking/crc-docs ("CRC Open (free pre-fitted climate curves, 63 hazards, SSP5-8.5, CC BY-NC 4.0)"; "Companies and assets" ❌ for CRC Open).
- **CR5** crc-framework-rs v1.1.0 `docs/python.md` (laws, `QuantileCurve` "interpolates linearly in probability between supplied knots", "do not implicitly fit, extrapolate, or clamp"; statistics; impacts; `compute_risk`).
- **CR7** crc-sdk v1.1.0 `crc_sdk/contracts/api/public-api.json` and crc-framework-rs v1.1.0 `python/crc_framework/contracts/api/public-api.json`: no event-set or event-loss type (the only `Event` is the enum of counted day events such as `frost_day`); `AGENTS.md` and `CLAUDE.md` in both repositories.
- **CL1** CLIMADA v6.2.0 `README.md`, https://github.com/CLIMADA-project/climada_python/blob/v6.2.0/README.md.
- **CL2** CLIMADA data API, https://climada.ethz.ch/data-api/v2/dataset/?status=active&limit=100000 (licence field of every active dataset "Attribution 4.0 International (CC-BY-4.0)").
- **CL3** CLIMADA v6.2.0 `climada/hazard/base.py`.
- **OA1** OasisLMF 2.5.10 `README.md`, https://github.com/OasisLMF/OasisLMF/blob/2.5.10/README.md; https://oasislmf.org/.
- **OA2** OasisLMF 2.5.10 `docs/source/explanation/Oasis-models.rst`; https://oasislmf.org/community/model-providers ("more than 18 suppliers covering over 90 models"); https://github.com/OasisLMF/OasisPiWind.
- **OA3** OasisLMF 2.5.10 `docs/source/reference/Oasis-model-data-formats.rst`.
- **OQ1** oq-engine v3.26.2 `README.md`, https://github.com/gem/oq-engine/blob/v3.26.2/README.md.
- **OQ2** https://hazard.openquake.org/gem/models/mosaic; https://globalquakemodel.org/product/global-seismic-hazard-map; https://www.globalquakemodel.org/licensing; `LICENSE.txt` of https://github.com/gem/global_exposure_model and https://github.com/gem/global_vulnerability_model (CC BY-NC-SA 4.0).
- **OQ3** oq-engine v3.26.2 `doc/user-guide/workflows/event-based-psha.rst`, `doc/user-guide/configuration-file/classical-psha-config.rst`.
- **DF1** Delft-FIAT `docs/info/index.qmd` and `AGENTS.md` ✓ on `main` (the 1.0.0rc1 line; the 0.4.0 docs differ, e.g. CSV curve files were removed), https://github.com/Deltares/Delft-FIAT.
- **DF2** Delft-FIAT `docs/user_guide/data/hazard.qmd` (`main`).
- **FA1** FloodAdapt `docs/index.qmd` (`main`), https://github.com/Deltares/FloodAdapt.
- **FA2** FloodAdapt `docs/getting_started.qmd` (`main`).
- **FA3** FloodAdapt `docs/2_technical_docs/RiskScenario.qmd` (`main`).
- **HZ1** Hazus 7.2 release notes, https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus_7-2-release-notes.pdf ("Release Date: June 3, 2026"; FEMA's release-notes listing gives June 5, 2026).
- **HZ2** Hazus 7.0 release notes, via https://www.fema.gov/flood-maps/tools-resources/flood-map-products/hazus/release-notes ("Users can no longer run a Hazus flood scenario where Hazus will generate the depth grid").
- **HZ3** Hazus 7.0 Flood Model Technical Manual (June 2025), https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-fltm_06272025_0.pdf.
- **HZ5** FEMA FAST factsheet (February 2022), https://www.fema.gov/sites/default/files/documents/fema_flood-assessment-structure-tool.pdf.
- **FS1** FAST `README.md` and `LICENSE`, https://github.com/nhrap-hazus/FAST (frozen at 0.0.7; "This github repository is no longer receiving updates").
- **PR1** physrisk `README.md`, https://github.com/os-climate/physrisk.
- **PR2** OS-Climate hazard inventory, https://raw.githubusercontent.com/os-climate/hazard/main/src/inventories/hazard/inventory.json (50 resources; licence field counted per resource).
- **PR3** physrisk `methodology/PhysicalRiskMethodology.tex` (`main`; the readthedocs page https://physrisk.readthedocs.io/en/latest/methodology.html did not render).
- **RS1** https://engine-docs.sites.riskscape.nz/intro/overview.html (1.14.0); https://riskscape.org.nz/.
- **RS2** https://engine-docs.sites.riskscape.nz/advanced/probabilistic.html.
- **CA1** https://ecapra.org/about-us.
- **CA2** https://ecapra.org/topics/hazard-climate-change and the other hazard topic pages.
- **CA3** CAPRA-GIS user manual (2009), https://ecapra.org/sites/default/files/user-manual/User%20Manual%20CAPRA-GIS%20-%20%28eng%29.pdf.
- **IS1** https://github.com/inasafe/inasafe (`README`, `LICENSE.txt`, `metadata.txt`, `develop`); https://inasafe.org.
- **IS2** InaSAFE `safe/definitions/hazard.py`, `safe/definitions/exposure.py` (`develop`).
- **HI1** https://github.com/GeoscienceAustralia/hazimp (`README`, `LICENCE` ✓, release v1.4.5).
- **HI2** HazImp `docs/user_guide.rst` (`master`).
- **RC1** https://sdss-documentation.readthedocs.io/en/latest/general_intro.html.
- **RC2** https://sdss-documentation.readthedocs.io/en/latest/methodology_risk.html.

## 4. Vulnerability, exposure, loss statistics

**Table 2.**

| Framework | Vulnerability / impact functions | Exposure model | Loss statistics and their conventions |
|---|---|---|---|
| CRC 1.1.0 | `Impact` linear, sigmoid, tabulated, binned; evaluate, expectation, pushforward; 14 built-in RiskThinking models (one retired) with stated input facts [read CR5, CR6] | `Assets` table: unique id, point, H3 or WKB location, retained columns; CSV, Parquet or DuckDB SQL; no exposure data shipped [read CR2, CR4] | VaR is the lower quantile (no interpolation), CVaR counts a boundary atom in part, mean; one law at a time; no event-loss table, AEP or OEP [tested T1, T2, T6] |
| CLIMADA 6.2.0 | Tabulated impact functions (mean damage degree × percentage of assets affected, by intensity); Emanuel 2011 cyclone sets, European storm functions [read CL4] | GeoDataFrame with required `value` and `geometry`; optional deductible and cover; LitPop exposure through the data API [read CL5] | Expected annual impact (`aai_agg`, per exposure `eai_exp`); per-event exceedance curve, return period = 1 / cumulative frequency; `calc_freq_curve` linear (deprecated), `interpolate()` log-log with NaN outside; no TVaR found [read CL6] |
| Oasis LMF 2.5.10 | Discrete damage distributions per intensity bin (vulnerability file and damage-bin dictionary), supplied by each model [read OA4] | Open Exposure Data (OED): location, account, reinsurance files [read OA5] | AAL, AEP and OEP with TVaR (TCE); return period = periods / rank (weighted: 1 / cumulative weight), linear between ranks, levels beyond the periods dropped; TVaR unweighted in the weighted routine [tested T1] |
| OpenQuake 3.26.2 | Mean loss ratio by intensity with a coefficient of variation (lognormal or Beta), or a discrete probability mass; fragility and consequence models [read OQ4] | NRML metadata plus asset CSV files; cost types structural, nonstructural, contents, business interruption; GEM global exposure model separate [read OQ5] | Average losses; aggregate loss curves EP, OEP, AEP; return period = effective time / rank, interpolated in log return period, NaN beyond effective time; no TVaR found [read OQ6] |
| Delft-FIAT 0.4.0 | Damage-fraction curves (NetCDF), linear interpolation, no extrapolation, 1D and depth-duration 2D; none shipped; HydroMT-FIAT reads Hazus and JRC curves [read DF3] | Vector file with object type, elevation, curve and maximum-value columns; raster exposure in beta; HydroMT-FIAT builds it from NSI or OpenStreetMap [read DF4] | Damage per asset and event; expected annual damage by log-linear integration over return periods; no AEP/OEP or TVaR found [read DF5] |
| FloodAdapt 1.1.13 | Those of the site's FIAT model; floodproofing sets damage to zero up to its height [read FA4] | The site's Delft-FIAT exposure (buildings, roads); buyout and elevation edit it [read FA4] | Expected annual damage, the area under the damage-frequency curve; equity-weighted variant; no AEP/OEP or TVaR found [read FA3] |
| Hazus 7.2 | Library of depth-damage functions by occupancy, foundation, storeys and zone; sources FEMA BCAR, Risk MAP, USACE [read HZ3] | Aggregated Baseline Inventory per Census block (2020 Census, NSI 2022); user-supplied flood inventory not supported in 7.0 [read HZ4] | Dollar loss per block and occupancy per return period; AAL by Riemann sums over 3 or more return periods; no AEP/OEP or TVaR found [read HZ2] |
| FAST 0.0.7 | Hazus depth-damage functions by occupancy, first-floor height, foundation, storeys; tables from the Hazus 4.0 database, identical to SPHERE's for every curve used here [tested T5] | User CSV, one row per structure (occupancy, cost, storeys, foundation, first-floor height, coordinates) [read FS1] | Dollar loss and debris per building; AAL "the mean value of a loss exceedance probability distribution" (factsheet) [read HZ5] |
| physrisk 1.11.3 | Vulnerability matrices (intensity bins to impact bins) or mean curves with Beta or truncated-Gaussian spread; JRC, Hazus, Eberenz curves [read PR4] | Assets by location and type (real estate, power generation, others); none shipped; schema not read [read PR5] | Methodology defines AAL, AEP and OEP; exceedance probability = 1 / return period; TVaR not found in the methodology [read PR3] |
| RiskScape 1.14.0 | User-written Python functions, called per row; no curve library found [read RS3] | Any spatial layer, loaded through bookmarks; held in memory for indexing [read RS1] | AEP and AAL from event-loss tables; rank convention not checked [read RS2] |
| CAPRA-GIS 2.4.0 | Vulnerability function files; their form was not read [read CA3] | ESRI shapefiles with attribute data [read CA3] | PML curve window; definitions not read [read CA3] |
| InaSAFE 5.0 | Not checked [not checked] | Population, roads, structures, places, land cover [read IS2] | Not checked [not checked] |
| HazImp 1.4.5 | NRML 0.5 curves: lognormal, Weibull or piecewise linear [read HI3] | CSV: id, coordinates, vulnerability id, replacement value [read HI4] | Loss ratio per asset; mean, minimum, maximum by region; no AAL or AEP found [read HI5] |
| RiskChanges 2.1.0 | Shared database of physical vulnerability curves and qualitative indicators [read RC1] | Several asset types in PostGIS; schema not read [read RC1] | Expected annual impact ("Dutch method") from losses at several return periods [read RC2] |

Sources for Table 2 (all read 2026-11-29; earlier ids above):

- **CR6** crc-framework-rs v1.1.0 `docs/measurements.md` (published models and their input facts), `docs/releases.md` ("calibration facts the RiskThinking science team confirmed"), `python/crc_framework/_impacts.py` (`BuiltinImpact`, 14 members, `HOT_DAYS` retired).
- **T1** `tests/event_loss/test_oasis_crosscheck.py` (oasislmf 2.5.10; `test_ranked_losses_and_return_periods`, `test_interpolated_return_periods`, `test_tvar_equal_weights_agrees`, `test_tvar_with_period_weights_differs_as_explained`); results in `docs/crc-event-loss-for-reviewers.md` §5 and §8.
- **T2** `tests/flood/test_crc_calls.py` (`test_loss_statistics_of_a_sample_equal_numpy`: CRC's quantile equals numpy's `inverted_cdf`, CVaR equals the mean of the top 10 of 1,000).
- **T5** `docs/flood/loss-rules.md` C-1 and C-2 (CH-29): FAST's Hazus 4.0 tables and SPHERE's copy agree for every curve used.
- **T6** `docs/crc-event-loss-for-reviewers.md` §1 and `docs/flood/event-loss-extension.md` §1 (CRC 1.1.0 has no type for an event set or a loss per event and asset; `compute_risk` adds independent two-state outcomes); `tests/event_loss/` (19 hand-worked tests).
- **CL4** CLIMADA v6.2.0 `climada/entity/impact_funcs/base.py`, `trop_cyclone.py`, `storm_europe.py`.
- **CL5** CLIMADA v6.2.0 `climada/entity/exposures/base.py` (`vars_oblig = ["value", "geometry"]`).
- **CL6** CLIMADA v6.2.0 `climada/engine/impact.py` l. 767–805 ✓ (`calc_freq_curve`: `np.interp`, a `DeprecationWarning` for user return periods) and l. 2334–2404 ✓ (`ImpactFreqCurve.interpolate`, `log_frequency=True`, NaN outside the range); `CHANGELOG.md`.
- **OA4** OasisLMF 2.5.10 `docs/source/explanation/sampling-methodology.rst`; `docs/source/tutorials/data/example_model/vulnerability.csv`.
- **OA5** https://github.com/OasisLMF/ODS_OpenExposureData (v5.0.0; licence note: data, metadata and schema CC0, code and docs BSD-3-Clause).
- **OQ4** oq-engine v3.26.2 `doc/user-guide/inputs/vulnerability-models-inputs.rst`.
- **OQ5** oq-engine v3.26.2 `doc/user-guide/inputs/exposure-models-inputs.rst`; `openquake/commonlib/oqvalidation.py`.
- **OQ6** oq-engine v3.26.2 `openquake/risklib/scientific.py` l. 1526–1576 ✓ (`losses_by_period`: "On the right of the interval they have NaN values; on the left zero values"; `numpy.log(rperiods)`); `oqvalidation.py` (`aggregate_loss_curves_types`).
- **DF3** Delft-FIAT `docs/user_guide/data/vulnerability.qmd` (`main`); HydroMT-FIAT v0.5.10 `docs/data/hazus.rst`, `docs/data/jrc.rst`, https://github.com/Deltares/hydromt_fiat.
- **DF4** Delft-FIAT `docs/user_guide/data/exposure.qmd` (`main`); HydroMT-FIAT v0.5.10 `docs/data/national_structure_inventory.rst`, `docs/data/openstreetmap.rst`.
- **DF5** Delft-FIAT `src/fiat/method/ead.py` (`main`).
- **FA4** FloodAdapt `docs/2_technical_docs/EventScenario.qmd` (`main`).
- **HZ4** Hazus 7.0 Inventory Technical Manual (June 2025), https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-invtm_06272025_1.pdf.
- **PR4** physrisk `docs/user_guide/vulnerability/vulnerability_functions.rst` (`main`).
- **PR5** physrisk `docs/getting_started/` notebooks (`main`).
- **RS3** https://engine-docs.sites.riskscape.nz/reference/python/python.html.
- **HI3** HazImp `docs/vulnerability.rst` (`master`).
- **HI4** HazImp `docs/exposure.rst` (`master`).
- **HI5** HazImp `docs/aggregate.rst` (`master`).

## 5. Uncertainty, adaptation and cost-benefit

**Table 3.**

| Framework | Uncertainty treatment | Adaptation measures and cost-benefit |
|---|---|---|
| CRC 1.1.0 | Hazard as a whole law; pushforward gives a damage distribution; published confidence intervals kept as separate evidence; fit records with diagnostics; no logic trees or damage sampling in the docs read [read CR2, CR5] | None in the docs read [read CR1, CR5] |
| CLIMADA 6.2.0 | `unsequa`: global uncertainty and sensitivity analysis (SALib) over hazard, exposure and impact-function inputs; damage itself not sampled [read CL7] | Measures change hazard, impact functions or exposure; `CostBenefit` gives discounted benefit and a cost-benefit ratio per measure; risk transfer; measure module moved to `_legacy_measures` in 6.2.0 [read CL8] |
| Oasis LMF 2.5.10 | Monte Carlo sampling of damage (and of hazard intensity in `gulmc`), with group, peril and partial correlation; no logic-tree module found [read OA6] | None found in the docs (searched for cost-benefit, adaptation, mitigation) [read OA7] |
| OpenQuake 3.26.2 | Epistemic logic trees, enumerated or sampled, with quantiles across realisations; vulnerability CoVs sampled; `asset_correlation` 0 or 1 [read OQ7] | `classical_bcr`: retrofit benefit-cost ratio per asset over its life expectancy; no event-based variant [read OQ8] |
| Delft-FIAT 0.4.0 | None found in the user guide [read DF1] | None in FIAT; measures need their own flood maps [read DF2] |
| FloodAdapt 1.1.13 | None: "uncertainty bands are not provided with the damage estimates" [read FA5] | Hydraulic, green and building measures; present-value benefits, BCR, NPV, IRR from four scenario runs [read FA6] |
| Hazus 7.2 | None: "Hazus does not compute uncertainties in the loss estimates" [read HZ3] | None found in the documents read [read HZ3] |
| FAST 0.0.7 | None found in the README or the factsheet [read FS1] | None documented [read FS1] |
| physrisk 1.11.3 | Hazard and vulnerability uncertainty, an epistemic prior over asset types, copula correlation (methodology) [read PR3] | Benefit of measures named as an aim; no cost-benefit module found in the methodology [read PR1] |
| RiskScape 1.14.0 | Not checked [not checked] | Not checked [not checked] |
| CAPRA-GIS 2.4.0 | Not checked [not checked] | A "probabilistic cost-benefit ratio" evaluation [deep research, not checked] |
| InaSAFE 5.0 | Not checked [not checked] | Not checked [not checked] |
| HazImp 1.4.5 | Permutation of vulnerability curves per region over N iterations, with quantiles [read HI6] | None in the documentation list [read HI7] |
| RiskChanges 2.1.0 | Not checked [not checked] | Cost-benefit (NPV, BCR, maintenance cost) and cost-effectiveness of alternatives [read RC1] |

Sources for Table 3 (all read 2026-11-29; earlier ids above):

- **CL7** CLIMADA v6.2.0 `climada/engine/unsequa/input_var.py` l. 351–380; https://climada-python.readthedocs.io/en/stable/user-guide/climada_engine_unsequa.html.
- **CL8** CLIMADA v6.2.0 `climada/engine/cost_benefit.py`, `climada/entity/_legacy_measures/base.py`, `CHANGELOG.md`; https://climada-python.readthedocs.io/en/stable/user-guide/climada_engine_CostBenefit.html.
- **OA6** OasisLMF 2.5.10 `docs/source/explanation/sampling-methodology.rst`, `docs/source/explanation/correlation.rst`, `oasislmf/pytools/introducing_gulmc.md`.
- **OA7** OasisLMF 2.5.10 `docs/source/` (text search).
- **OQ7** oq-engine v3.26.2 `openquake/commonlib/oqvalidation.py` (`number_of_logic_tree_samples`, `quantiles`, `asset_correlation`: "Accepts only the values 1 (full correlation) and 0 (no correlation)", `ignore_covs`).
- **OQ8** oq-engine v3.26.2 `doc/user-guide/workflows/refrofit-benefit-cost.rst`; `ALL_CALCULATORS` in `oqvalidation.py`.
- **FA5** FloodAdapt `docs/1_user_guide/output/index.qmd` (`main`).
- **FA6** FloodAdapt `docs/1_user_guide/measures/index.qmd`, `docs/2_technical_docs/BenefitCalc.qmd` (`main`).
- **HI6** HazImp `docs/permutation.rst` (`master`).
- **HI7** HazImp, the file list of `docs/` (`master`).

## 6. Licence, governance, maturity; how a script or an agent drives it

**Table 4.**

| Framework | Licence, governance, release cadence, maturity | How a script or an AI agent drives it |
|---|---|---|
| CRC 1.1.0 | AGPL-3.0-or-later (both packages); CRC Open CC BY-NC 4.0; RiskThinking; public launch 2026-11-17; nine releases 0.9.0 to 1.1.0 between 2026-10-27 and 2026-11-26; 1.2.0 pre-releases [read CR8, CR4, CR9] | Python (and JS/WASM for reading laws); `public-api.json` and JSON schemas as contracts, checked against the built wheel; `AGENTS.md` in each repository; `llms.txt` and five skills in crc-docs; an MCP server for RiskThinking's licensed CDT [read CR7, CR4] |
| CLIMADA 6.2.0 | GPL-3.0; data CC BY 4.0; ETH Zürich and contributors; a release every 6 to 14 months; since 2017 [read CL9] | Python library (conda-forge), no CLI entry point; data API over REST with a Python client; no `AGENTS.md` or `llms.txt` found; `AI_POLICY.md`: pull requests with an LLM co-author are not merged [read CL10] |
| Oasis LMF 2.5.10 | BSD-3-Clause; Oasis Loss Modelling Framework Ltd, a not-for-profit company; from 2026 a new release line every two years, monthly patches to the last three stable lines; since 2018 [read OA8, OA10] | Python package and `oasislmf` CLI; REST API in OasisPlatform; contracts: OED and ORD schemas, model file formats; no `AGENTS.md` or `llms.txt` found [read OA9] |
| OpenQuake 3.26.2 | AGPL-3.0; GEM Foundation, a non-profit; several releases a year, LTS line 3.23; since 2010 [read OQ9] | `oq` CLI, Python, WebUI and REST API; `job.ini` with NRML or CSV inputs, HDF5 datastore; `AGENTS.md` on `master` (developer style guide); `AI_POLICY.md` declines contributions submitted autonomously by agents [read OQ10] |
| Delft-FIAT 0.4.0 | MIT; HydroMT-FIAT GPL-3.0; Deltares; 0.3.2 (2025-05), 0.4.0 (2025-10), 1.0.0rc1 (2026-11-19) [read DF6] | Python API, `fiat` CLI, TOML settings validated by pydantic; `AGENTS.md` in Delft-FIAT and HydroMT-FIAT; no `llms.txt` found [read DF7] |
| FloodAdapt 1.1.13 | LICENSE file GPL-3.0, PyPI classifier CC0; Deltares; installs and imports headless, its example database could not be fetched (F0) [tested T4] | Python API and a Windows GUI; needs a site database and SFINCS and FIAT executables; no `AGENTS.md` or `llms.txt` found [read FA7] |
| Hazus 7.2 | Licence text not found in the pages read [not checked] | GUI inside ArcGIS Pro (Spatial Analyst for flood), Windows only; exports CSV, GDB, GeoJSON; no script interface found [read HZ1] |
| FAST 0.0.7 | GPL-3.0; FEMA Hazus team; last GitHub release 2021, repository no longer updated, newer copy said to be on FEMA's MSC [read FS1] | Desktop GUI in a conda environment; no CLI or API documented; no agent docs in the root listing [read FS1] |
| physrisk 1.11.3 | Apache-2.0; OS-Climate, moving to FINOS governance; three releases in November 2026; since 2021 [read PR6] | Python library; REST service in `physrisk-api` (Apache-2.0); no `AGENTS.md` or `llms.txt` in the root [read PR7] |
| RiskScape 1.14.0 | AGPL-3.0, distributed "for research purposes only", other terms by contact; Earth Sciences New Zealand; 14 releases since 2022-02 [read RS4] | CLI; models as pipelines in plain-text INI files with Python functions; a Jupyter guide; no agent docs in the docs index; no public repository found [read RS1] |
| CAPRA-GIS 2.4.0 | No licence statement found on ecapra.org; a 2011 CAPRA presentation states "Open Source Apache 2.0 or BSD"; site run by Universidad de los Andes since 2016; last dated release 2018 [read CA1, CA4, CA6] | Windows desktop GIS; no CLI or API documentation found [read CA4] |
| InaSAFE 5.0 | GPL-3.0; last GitHub release 2021-11-02, commits to 2026-10 [read IS1] | QGIS plugin; scripting interface not checked; no agent docs in the root [read IS1] |
| HazImp 1.4.5 | AGPL-3.0; Geoscience Australia; v1.4.5 2026-09-28; since 2012 [read HI1] | CLI with a YAML configuration, MPI for parallel runs, Python by passing a dictionary; no agent docs in the root [read HI2] |
| RiskChanges 2.1.0 | CC BY-NC-SA 3.0 (LICENSE file of the code); last release 2022-06-14 [read RC3] | Web application on Python; desktop library RiskChangesDesktop (MIT); interface not checked [read RC4] |

Sources for Table 4 (all read 2026-11-29; earlier ids above):

- **CR8** crc-sdk and crc-framework-rs `LICENSE`, `pyproject.toml` (`AGPL-3.0-or-later`); tags in the reference clones (crc-sdk v0.9.0 2026-10-27, v0.9.1, v0.10.0, v0.11.0, v0.11.1, v0.11.2, v1.0.0 2026-11-24, v1.0.1, v1.1.0 2026-11-26); `git ls-remote` of both repositories on 2026-11-29 (crc-sdk v1.2.0a1–a3, crc-framework-rs v1.2.0-alpha.1–4); PyPI `crc-sdk` 1.1.0, uploaded 2026-11-26.
- **CR9** RiskThinking press release, 2026-11-17, https://www.eznewswire.com/newsroom/riskthinking-ai-open-source-climate-risk-engine-noncommercial ("The Climate Risk Commons software is released under AGPL-3.0-or-later"; "The CRC Open dataset is licensed under CC BY-NC 4.0"); GitHub releases of crc-sdk (v1.0.0 2026-11-24, v1.0.1 2026-11-25, v1.1.0 2026-11-26, v1.2.0a1 2026-11-27, v1.2.0a2 and a3 2026-11-28; pull request #87 "Release crc-sdk 1.2.0a1" merged 2026-11-27) and of crc-framework-rs (v1.0.1 and v1.1.0 2026-11-26, v1.2.0-alpha.1 to alpha.4 2026-11-27 and 28), via `gh api`.
- **T4** `docs/flood/reports/F0-derisk.md` l. 249–280 (install trials: oasislmf 2.5.9 with PiWind runs; flood-adapt 1.1.13 installs and imports, LICENSE GPL-3.0 against PyPI's CC0, the example database refused an anonymous request, Delft-FIAT 0.2.1 did not install natively).
- **CL9** CLIMADA v6.2.0 `LICENSE`; https://github.com/CLIMADA-project/climada_python/releases; PyPI `climada` 6.2.0 ✓ (2026-11-06).
- **CL10** CLIMADA v6.2.0 `pyproject.toml`, `AI_POLICY.md` ✓; https://climada-python.readthedocs.io/llms.txt (404).
- **OA8** OasisLMF 2.5.10 `LICENSE`, `README.md`; https://github.com/OasisLMF/OasisLMF/releases; PyPI `oasislmf` 2.5.10 ✓ (2026-11-26); https://oasislmf.org/.
- **OA10** Oasis Insight Newsletter, 10 February 2026, https://oasislmf.org/news/oasis-newsletter-february-2026 ("we're adjusting our release cadence to once every two years"; 2.5.0 is Python-only, ORD-only, OED version 5).
- **OA9** https://github.com/OasisLMF/OasisPlatform (`README`); OasisLMF repository root and `docs/`; https://oasislmf.github.io/llms.txt (404).
- **OQ9** oq-engine v3.26.2 `LICENSE`, `README.md`; https://github.com/gem/oq-engine/releases; PyPI `openquake.engine` 3.26.2 ✓ (2026-07-23).
- **OQ10** oq-engine v3.26.2 `doc/api-reference/rest-api.rst`; `AGENTS.md` ✓ and `AI_POLICY.md` ✓ on `master`; https://docs.openquake.org/llms.txt (404); https://github.com/gem/oq-irmt-qgis.
- **DF6** Delft-FIAT `LICENSE` ✓ (MIT); HydroMT-FIAT licence as GitHub reports it (GPL-3.0); https://github.com/Deltares/Delft-FIAT/releases; PyPI `delft-fiat` 0.4.0 ✓ (2025-10-28).
- **DF7** Delft-FIAT and HydroMT-FIAT `AGENTS.md` (`main`); `llms.txt` (404 on both documentation sites).
- **FA7** FloodAdapt `docs/3_api_docs/index.qmd`, `DEVELOPER_GUIDE.md`, repository tree (`main`); `LICENSE` ✓ and PyPI `flood-adapt` 1.1.13 ✓.
- **PR6** physrisk `LICENSE` ✓ (Apache-2.0), `README.md` ("in the process of transitioning to the FINOS governance framework"); https://www.finos.org/press/finos-join-forces-os-open-source-climate-sustainability-esg; PyPI `physrisk-lib` 1.11.3 ✓ (2026-11-27).
- **PR7** https://github.com/os-climate/physrisk-api; physrisk root listing.
- **RS4** https://engine-docs.sites.riskscape.nz/general/LICENSE.html ✓; https://engine-docs.sites.riskscape.nz/intro/downloads.html.
- **CA4** https://ecapra.org/topics/capra-gis (CAPRA-GIS V2.4.0, update date 2018-08-23; "Works on Microsoft® Windows® XP SP3 or higher").
- **RC3** https://github.com/RiskChanges/RiskChanges `LICENSE` ✓ and releases.
- **CA6** "CAPRA Software, Probabilistic Risk Assessment, ERN", presentation (PDF created 2011-12-02), https://myololobuckert213913653.s3.amazonaws.com/documentation/capra-probabilistic-risk-assessment/CAPRA_Salgado_M.pdf ✓ ("License: Open Source Apache 2.0 or BSD"; not on an official CAPRA host).
- **RC4** https://github.com/RiskChanges/RiskChangesDesktop.

Counts. Of the 140 cells in Tables 1–4 (14 frameworks × 10 columns), the test
`tests/flood/test_comparison.py` counts the tags; at the time of writing: 4 tested here, 125 read
at the source, 10 not checked, 1 reported by the Deep Research report (§10). The tested cells are the CRC loss conventions, Oasis LMF's loss
statistics, the FAST curves and FloodAdapt's licence; every other cell rests on reading.

## 7. What this build found CRC lacked, and what was built to close it

Only from this repository's reports. Nothing below has been sent upstream.

1. **Event losses.** CRC 1.1.0 has no type for an event set or a loss per event and asset; its only
   portfolio sum, `compute_risk`, adds independent two-state outcomes (`docs/flood/event-loss-extension.md`
   §1). Built: `crc_event_loss` (`src/crc_event_loss/`): `EventSet` with weighted synthetic years or
   annual rates, `EventLossTable`, year sums (AEP basis) and largest events (OEP basis), Euler shares
   of VaR and CVaR, full-dependence and independence brackets. Every risk figure is still CRC's
   (`Distribution`, `quantile`, CVaR). Checked by 19 hand-worked tests and against Oasis LMF 2.5.10
   (`tests/event_loss/test_oasis_crosscheck.py`), with three explained differences
   (`docs/crc-event-loss-for-reviewers.md` §5). Related open upstream work: crc-framework-rs pull request
   #27 (a copula route) and crc-sdk pull request #47 (an annual-loss artifact), both unreleased.
2. **Composite assets.** `Assets` has one row per asset with unique ids and no parent; there is no
   arithmetic on impacts (weighted sum, input shift), no per-component intensity, no per-component and
   per-asset output together, and no measure type (`docs/flood/composite-assets-proposal.md`). Built:
   components as separate exposures summed by `crc_event_loss`, recombining to 2e-16 relative per
   synthetic year; an equipment height as a shifted `Impact.tabulated`; a collapsed whole-asset table
   that is exact when components see the same depth (`docs/flood/reports/FA-components.md`). The
   measures of F7 (raise, wall, floodproofing) are modified CRC impacts, and the benefit-cost
   arithmetic is in `flood_lab` (`docs/flood/reports/F7-measures.md`).
3. **No retry on a dropped connection.** A download is one `urlopen` call; remote rasters are opened
   without GDAL's retry options; a dropped connection ends the read. Met with JRC, NOAA and NASA
   (`docs/reports/crc-1.0.0-issues/README.md` §14, `tools/repro/crc_no_retry.py`). Built: retries
   around single requests in this repository's own adapters (`src/data_source_check/adapters/crc/nex.py`,
   `ghcnh.py`); the request upstream is a bounded retry on transport errors, not yet opened.
4. **The 1-in-T quantile convention.** At q = 1 − 1/T, CRC's lower quantile is one rank below the
   loss the catastrophe tools report when 1/T is a whole number of years' mass: with 1,000 equal
   years CRC's 1-in-100 is the 11th largest annual loss, Oasis LMF and OpenQuake give the 10th. Both
   are valid quantiles at an atom. `crc_event_loss` reports CRC's figure and the tools' figure beside
   it, labelled; whether CRC should offer the other convention is question 1 for its reviewers
   (`docs/crc-event-loss-for-reviewers.md` §8; observed in `test_oasis_crosscheck.py`).

## 8. What the other tools do that CRC does not

Sourced statements, as read; "CRC" means the 1.1.0 docs and API contracts read for this note (CR1–CR8).

- **Event sets and event-loss tables.** CLIMADA holds events with a frequency each (CL3); Oasis LMF
  holds footprints and maps events to periods with optional weights (OA3); OpenQuake generates
  stochastic event sets (OQ3); RiskScape builds event-loss tables (RS2). CRC holds curves per location.
- **AEP, OEP and TVaR tables.** Oasis LMF writes them in its Open Results Data tables (T1, OA1);
  OpenQuake writes AEP and OEP curves (OQ6); physrisk's methodology defines both (PR3).
- **Damage uncertainty within an event.** Oasis LMF samples damage from bins, with correlation
  options (OA6); OpenQuake samples vulnerability coefficients of variation (OQ7).
- **Epistemic uncertainty and sensitivity.** OpenQuake: logic trees with quantiles across
  realisations (OQ7). CLIMADA: `unsequa` global uncertainty and sensitivity analysis (CL7). HazImp:
  permutation of curves (HI6).
- **Adaptation and cost-benefit.** CLIMADA `CostBenefit` (CL8); FloodAdapt benefits, BCR, NPV, IRR
  (FA6); OpenQuake `classical_bcr` (OQ8); RiskChanges cost-benefit and cost-effectiveness (RC1).
- **Insurance and reinsurance terms.** Oasis LMF's financial module (OED terms for direct insurance
  and reinsurance, `docs/source/explanation/financial-module.rst` at 2.5.10); OpenQuake reinsurance
  losses for event-based risk (`doc/user-guide/workflows/reinsurance.rst` at 3.26.2); CLIMADA exposures
  carry deductible and cover (CL5).
- **Exposure standards and shipped exposure.** Oasis LMF's OED, with CC0 schemas (OA5); Hazus's
  national Aggregated Baseline Inventory (HZ4); CLIMADA's LitPop exposure in its data API (CL2); GEM's
  global exposure model (OQ2). CRC Open ships no companies or assets (CR4).
- **Hazard event sets under an attribution licence.** CLIMADA's data API lists every active dataset
  under CC BY 4.0, among them synthetic tropical-cyclone sets (CL2). CRC Open is CC BY-NC 4.0 (CR4).
- **Impact-function calibration.** CLIMADA has a calibration module (`climada/util/calibrate/`,
  Bayesian and scipy optimisers, at 6.2.0).
- **A hydrodynamic event chain.** FloodAdapt prepares, runs and post-processes SFINCS and Delft-FIAT
  for compound events and probabilistic event sets (FA1, FA3).
- **Depth-duration curves and area extraction.** Delft-FIAT reads 2D curves and can take the hazard
  over a polygon's area (DF3, DF4).
- **Equity weighting.** FloodAdapt computes an equity-weighted expected annual damage (FA3).
- **Graphical interfaces.** Hazus (ArcGIS Pro), FAST, FloodAdapt, InaSAFE (QGIS), CAPRA-GIS (HZ1,
  FS1, FA7, IS1, CA4). CRC is a library.
- **A server interface.** OasisPlatform's REST API (OA9), OpenQuake's WebUI and REST API (OQ10),
  `physrisk-api` (PR7).
- **Use by insurance supervisors.** EIOPA's CLIMADA-App "combines a user-friendly interface with
  the open-source catastrophe model CLIMADA"; a version of June 2026 computes "non-additive metrics,
  such as return period losses, at EEA level" (CL11). The IAIS Natural Catastrophes Assessment Tool
  was "Developed by CLIMADA Technologies", with LitPop exposure and a tropical-cyclone product that is
  "proprietary" but "built using the open-source CLIMADA software" (CL12). No use of CRC by a
  supervisor was found.
- **Years of use.** OpenQuake since 2010, CLIMADA since 2017, Oasis LMF since 2018 (OQ9, CL9, OA8);
  CRC's history in its repository starts in July 2026 (CR8).

Sources for this section, beyond the tables (read 2026-11-29):

- **CL11** EIOPA, "Open-source tools for the modelling and management of climate change risks", https://www.eiopa.europa.eu/tools-and-data/open-source-tools-modelling-and-management-climate-change-risks_en ✓.
- **CL12** IAIS, "Technical Documentation, IAIS Natural Catastrophes Assessment Tool" (November 2024), https://www.iais.org/uploads/2024/11/IAIS-Natural-Catastrophes-Assessment-Tool-Technical-Documentation.pdf ✓.

Corrections to earlier notes in this repository (found while reading for this note; the earlier
files are left as they are):

- **OpenQuake version.** `docs/research/event-loss-prior-art.md` and
  `docs/crc-event-loss-for-reviewers.md` §6 name OpenQuake "3.27.0". 3.27.0 is the development version
  on `master` (the online manual says "devel. (3.27.0)"); the latest release is 3.26.2 (2026-07-23,
  GitHub and PyPI). The conventions cited (`losses_by_period`, NaN beyond the effective time) are the
  same at 3.26.2 (OQ6).
- **CLIMADA interpolation.** Both files say CLIMADA's return-period loss is interpolated "log-log".
  At 6.2.0, `Impact.calc_freq_curve(return_per)` uses `np.interp`, which is linear in return period
  and impact and holds the end values outside the range, and is deprecated for this use; log-log is
  the default of the newer `ImpactFreqCurve.interpolate()`, which gives NaN outside the observed range
  (CL6). The "beyond the catalogue: —" cell for CLIMADA therefore depends on which call is used.

## 9. Yuri's five reasons for choosing CRC, and the evidence

| Reason | Evidence found | Where the evidence is thin |
|---|---|---|
| Open data with provenance | Every resource records licence, attribution, retrieval time and checksum, and unknown terms stay absent (CR3). Tested here: four public sources read through crc-sdk agree value by value with independent readers, 0 differences, on 1.0.0; the provenance findings (GHCNh attributed to CO-OPS, NEX licence not recorded) were fixed in 1.0.1 from this repository's pull requests (`docs/reports/crc-1.0.0-issues/README.md`, `docs/reports/u4-crc-1.1.0.md`) | CRC Open, the pre-fitted release, is CC BY-NC 4.0 (non-commercial) (CR4), and "the inputs behind the release are not public" (`src/data_source_check/sources/crc_sdk/crc-open.toml`); it has not been assessed here. Thirteen of the 17 providers have not been assessed. CLIMADA's data API offers hazard sets under CC BY 4.0 (CL2) |
| A probabilistic core | Typed laws (`Distribution`, `QuantileCurve`) that do not extrapolate or clamp, an explicit annual-probability declaration, impacts with declared input and output measurements, statistics that keep atoms (CR5, CR6). Tested here: quantile and CVaR conventions against numpy and against Oasis LMF (T1, T2); refused intensities reach the event-loss table as failures (T6) | No event set, AEP/OEP or event-loss table (T6); the 1-in-T convention differs by one rank from the catastrophe tools (§7.4); a Gumbel quantile fit converged or not by number format (issues README §13); no damage sampling or logic trees (Table 3); the built-in impacts state their input facts, but the docs read cite no calibration data beyond "the RiskThinking methodology" (CR6) |
| A young, shapeable project | Repository created 2026-07-23, public launch 2026-11-17 (CR9); nine releases in the month to 1.1.0 (CR8). This repository's pull requests #53–#56 were released in 1.0.1 and its issues #57–#59 answered in 1.1.0 (pull requests #62–#64), within days (`docs/reports/u4-crc-1.1.0.md`) | 1.0 rewrote both interfaces, and this repository's explorer and hail project are still unported (`AGENTS.md`, `docs/reports/u3-crc-1.0.0.md`). No governance or contribution file was found at the repository roots (only `AGENTS.md`, `CLAUDE.md`, `.all-contributorsrc`). The proposals of §7 are not yet sent, so their reception is unknown |
| Built for agents | `AGENTS.md` and `CLAUDE.md` in crc-sdk and crc-framework-rs; `public-api.json` named "authoritative" and checked against the built wheel; JSON schemas for every artifact format; `llms.txt` and five skills in crc-docs; an MCP server for CDT (CR7, CR4). Of the others, only Delft-FIAT and HydroMT-FIAT carry an `AGENTS.md` for their own code (DF7), and OpenQuake one for developers on `master` (OQ10) | The five skills answer everyday hazard questions; none covers losses, events or portfolios. The MCP server is for CDT, RiskThinking's licensed product (CR4). No measurement of how well agents work with CRC was found or made; this repository's experience of building with agents is not a test |
| Supported and validated by RiskThinking | Releases with changes asked for here within days (u4 report); built-in impact models whose calibration facts "the RiskThinking science team confirmed" (CR6) | No published validation report of CRC Open or of the built-in impact models was found in the docs read. crc-docs calls CDT's impacts "industry-validated", which is a statement by the publisher about its licensed product, not evidence read (CR4). Commercial support terms were not checked |

## 10. Differences from the Deep Research report

Yuri ran the same question through Claude Deep Research ("Open Frameworks for Physical Climate and
Natural-Hazard Risk Assessment: A Technical Comparison (as of 29 November 2026)", about 6,700 words;
kept outside the repository). It was used as a list of leads, not as a source: a statement of it
enters the tables above only where the page it cites, or a primary source, was opened here and says
it. 32 of its statements were checked on 2026-11-29: 20 held, 3 held in part, 6 did not hold, and 3
could not be confirmed.

Did not hold, or held in part:

| Deep Research report | Read here |
|---|---|
| crc-sdk's latest release is v1.0.0 (24 Nov 2026); 1.0.1 and 1.2.0a1 "may or may not have produced published tags" | v1.0.1 (2026-11-25) and v1.1.0 (2026-11-26) are releases, v1.2.0a1 to a3 pre-releases (2026-11-27 and 28); PyPI's latest is 1.1.0 (CR8, CR9) |
| CRC's API: `HazardDataset.crc_open()...for_assets(...)`, outputs `value_rp100 = impact(hazard_rp100)`, schema 1.3, `TabulatedDistribution.ppf`, `crc_sdk.schema` | These are 0.x names; its sources are the PyPI pages of crc-sdk 0.8.0 and 0.9.0a1. crc-sdk 1.0 replaced them (`docs/migration-v1.md`: providers such as `CRCOpen`, one row per asset and query value "instead of `value_rp25`, `value_rp100`") |
| crc-docs states a "current reproducible baseline" of crc-sdk 0.7.1 / crc-framework 0.2.5 | Not in crc-docs `README.md` at 5f61ee7 or on `main` today |
| CRC has "no independent validation yet" | This repository compared four sources read through crc-sdk with independent readers value by value (0 differences, 1.0.0) and reported 15 observations (T3). It is not peer-reviewed, and CRC Open itself was not assessed (§9) |
| Oasis LMF's latest release is 2.5.8 (September 2026) | 2.5.10, 2026-11-26 (OA8) |
| OpenQuake: adaptation and cost-benefit "not found"; the retrofit calculator's status "not verified" | `classical_bcr` is documented at 3.26.2 (OQ8) |
| Delft-FIAT: "open issue #205" (curves extrapolated below the first depth point) and "open issue #208" (EAD pairs coefficients with damages in reverse order) | Both are closed as completed (2026-10-30 and 2026-10-11, `gh api`); whether a release carries the fixes was not checked (the latest release, 0.4.0, predates both) |
| Hazus 7.2 release notes dated 5 June 2026 | FEMA's listing says 5 June; the release-notes PDF says "Release Date: June 3, 2026" (HZ1) |
| "Regulator-built tooling (EIOPA's CLIMADA-App, IAIS NatCat tool)" | The EIOPA app is "developed by EIOPA" (CL11); the IAIS tool is "Developed by CLIMADA Technologies", partly on a proprietary product (CL12) |

Could not be confirmed:

- CRC has "the most explicit agent-facing tooling of any framework here": a comparison, not checked
  as such. Its list of CRC's files holds (`AGENTS.md`, `CLAUDE.md`, `llms.txt`, `.agents/skills`, a
  `.mcp.json` whose one server is RiskThinking's CDT Express); Delft-FIAT and HydroMT-FIAT also carry
  an `AGENTS.md` (DF7).
- "Only CLIMADA has documented regulator-built tooling": not searched for the other frameworks.
- CAPRA's "probabilistic cost-benefit ratio": its source (a thesis record at upcommons.upc.edu) was not
  opened; tagged as reported in Table 3 and the summary.

Held (20): CRC's public launch on 2026-11-17 (CR9); crc-framework 1.0.0 on 2026-11-24 and 1.1.0 on
2026-11-26; crc-sdk 1.0.0 on 2026-11-24; pull request #87 "Release crc-sdk 1.2.0a1" merged 2026-11-27;
CRC's agent files as listed; single-digit GitHub stars (crc-sdk 5); no event-set AEP/OEP in CRC
(T6); CLIMADA's `calc_freq_curve` uses `np.interp`, which holds the end values (CL6); OpenQuake's
`losses_by_period`: log interpolation, zero below eff_time/E, NaN beyond eff_time (OQ6); EIOPA's
CLIMADA-App release of June 2026 with non-additive metrics and new perils (CL11); the IAIS tool by
CLIMADA Technologies (CL12); Oasis's two-year release cadence from 2026 (OA10); OpenQuake 3.26.2
(2026-07-23) and LTS 3.23.5 (PyPI, 2026-09-24); CAPRA's "Open Source Apache 2.0 or BSD" in the
presentation it cites (CA6); Delft-FIAT 0.4.0 (2025-10-28) and 1.0.0rc1 (2026-11-19); physrisk 1.11.3
(2026-11-27); RiskScape 1.14.0 (2026-07-02) under the AGPL "for research purposes"; CAPRA-GIS 2.4.0
(2018-08-23); FloodAdapt 1.1.13 (2026-07-02).

The 1-in-T conventions, side by side:

| Engine | Deep Research report | This repository |
|---|---|---|
| CRC | Return-period outputs are the impact at the hazard's return level; no loss return levels | Agrees for evaluation queries. For a loss distribution, CRC's VaR at q = 1 − 1/T is the lower quantile, one rank below the catastrophe tools' figure when 1/T is a whole number of years' mass (T1, `docs/crc-event-loss-for-reviewers.md` §8 question 1); the report does not cover this |
| Oasis LMF | Period-based EPT; "the precise interpolation rule between empirical ranks was not verified" | Tested with oasislmf 2.5.10: return period of rank k is 1 / cumulative weight (periods / k when equal), linear interpolation between ranks, levels beyond the periods dropped, TVaR unweighted in the weighted routine (T1) |
| OpenQuake | eff_time / k, log interpolation, 0 below, NaN above | Agrees (OQ6; `docs/research/event-loss-prior-art.md`) |
| CLIMADA | Cumulative frequency, linear `np.interp`, clamped ends | Agrees with this note (CL6). It disagrees with the earlier notes of this repository, which say "log-log" (§8, corrections) |
