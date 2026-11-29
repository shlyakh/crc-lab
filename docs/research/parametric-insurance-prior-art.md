# Parametric (index-based) insurance: prior art for the flood triggers

**Status: web-sourced; unverified until checked by a second reader.**

Research note, read on 2026-11-29 (before F8). Purpose: record what already exists for the flood trigger work
in `docs/flood/requirements.md` FT1-FT8, so the lab does not reinvent it and uses the established names.
Every item below was opened on 2026-11-29 unless it is listed in section 6 ("Not verified"). Where a page
was a summary of a paper rather than the paper, the entry says so. GitHub facts (licence, last push, latest
release) come from the GitHub REST API (`gh api repos/...`) on 2026-11-29. Licence statements for code are
what the repository metadata reports, not a legal review. Page text was read through a fetch tool that
returns a summary of the page; quotations are therefore short and should be re-checked against the page.

## 1. Open-source code

### 1.1 Inside or beside the risk frameworks

| Item | URL | Licence | Last release / push | What it does | Data expected |
|---|---|---|---|---|---|
| CLIMADA Petals, `engine/cat_bonds` | https://github.com/CLIMADA-project/climada_petals (directory `climada_petals/engine/cat_bonds`; tutorial https://climada-petals.readthedocs.io/en/stable/tutorial/climada_engine_CATBonds.html) | GPL-3.0 | release v6.2.0, 2026-06-15; push 2026-11-27 | Parametric sovereign cat-bond tooling: divides exposed area into subareas, calibrates payout functions ("optimizing trigger thresholds to minimize basis risk" in the tutorial's log), simulates losses over a 1,000-year event set, prices premiums by three methods, compares single-country, multi-country and pooled structures. Trigger is a statistic of hazard intensity per subarea (tutorial uses the 60th percentile or the mean). Payout is linear between an attachment point and an exhaustion point. | Tropical-cyclone or earthquake event sets, LitPop exposure grids, impact functions, optional subarea GeoDataFrame. Tropical cyclone and earthquake only in the tutorial; no flood example seen. |
| CLIMADA core (`climada_python`) | https://github.com/CLIMADA-project/climada_python | GPL-3.0 | release v6.2.0, 2026-11-06; push 2026-11-27 | The repository front page does not mention parametric insurance. The `climada/engine` directory holds `calibration_opt.py`, `cost_benefit.py`, `impact_calc.py` and others (file names only; contents not read). | n/a |
| Steinmann, Guillod, Fairless, Bresch (2023) framework in CLIMADA | citation in 2.2; https://ideas.repec.org/a/spr/envsyd/v43y2023i4d10.1007_s10669-023-09934-x.html | not found | not found | Framework to design parametric covers and quantify basis risk, implemented in CLIMADA, tested on tropical cyclones (Mozambique) and winter storms (France). The abstract says data and code are open. The code location was not found (see 6). | Hazard, exposure and impact-function data as in CLIMADA |
| Oasis Risk Explorer | https://github.com/OasisLMF/RiskExplorer (page: https://oasislmf.github.io/RiskExplorer) | BSD-3-Clause | push 2026-08-14 | Educational tool by the Insurance Development Forum with Oasis and Maximum Information. A guided workflow shows how data choices change estimated parametric payouts. Hazards: tropical cyclone, drought weather index, earthquake. Not flood. | Built-in data for selected locations |
| Oasis LMF | https://github.com/OasisLMF/OasisLMF | BSD-3-Clause | release 2.5.10, 2026-11-26 | A search for parametric trigger support in its documentation found nothing. Not a trigger-design tool as far as found. | n/a |
| OpenQuake engine | https://github.com/gem/oq-engine | AGPL-3.0 | release v3.26.2, 2026-07-23 | A search found no parametric trigger-design module. A 2026 preprint on earthquake parametric pricing says OpenQuake supports event-based risk (not read). | n/a |

### 1.2 World Bank, GFDRR, CCRIF, ARC

No open-source trigger-design or pricing code from the World Bank, GFDRR, CCRIF or African Risk Capacity was
found. Searches ("World Bank GFDRR parametric insurance open source tool trigger design basis risk github")
returned briefs and a GFDRR challenge-fund bid document that names missing trigger evaluation methods as a
cause of basis risk; no repository. The GFDRR brief page (https://www.gfdrr.org/en/publication/parametric-insurance-brief)
returned HTTP 403 and is in section 6. The only World Bank-related code route found is CLIMADA's cat-bond
module above, whose tutorial uses World Bank-style sovereign bond examples and an "IBRD" premium method.

### 1.3 Index insurance in agriculture and small repositories

| Item | URL | Licence | Last push | What it does | Data expected |
|---|---|---|---|---|---|
| `climateinsurance` (R) | https://github.com/klimalez/climate-insurance | none stated (GitHub metadata) | 2023-04-13 | Designs index-based cover from yield and index data and reports performance: threat score, probability of detection, false alarm ratio, Pearson correlation, relative hedging effectiveness. Suggested citation Eltazarov et al. 2023, DOI 10.1080/20964471.2023.2196830 (from the README). | Yearly yield and yearly index values; optional crop price and strike quantile |
| `Parametric-Rainfall-Deficit-Insurance` | https://github.com/KavyaThakar/Parametric-Rainfall-Deficit-Insurance | MIT | 2026-11-02 | Per the search description: Streamlit and SciPy app with a grid search of contract parameters against a soil-water deficit proxy. Repository not opened beyond metadata. | Rainfall / soil-water series |
| `parametric-risk-toolkit` | https://github.com/Manojksen/parametric-risk-toolkit | MIT | 2026-09-23 | Python crop-insurance pipeline on synthetic data: weather index construction, dataset selection scored on event capture, burn-cost pricing. Description from GitHub metadata. | Synthetic |
| `paramRisk` | https://github.com/nilesh7757/paramRisk | MIT | 2026-10-28 | Python engine for parametric climate cover in India with a Monte Carlo VaR/TVaR module (from the search description; not opened further). | not checked |
| `cyclone-parametric-insurance-mozambique` | https://github.com/leandroManjate/cyclone-parametric-insurance-mozambique | MIT | v1.0.1, 2026-10-03 | Reproducibility materials for a study of multi-hazard and machine-learning cyclone triggers (GitHub description). | not checked |

These four small repositories are recent, single-author or small-team, and were identified from metadata and
search descriptions. None was run. They are listed as existing, not as endorsed. No Python package for
weather-index contract optimisation with an established user base was found.

## 2. Published methods

### 2.1 Trigger design: index, threshold, payout function

- Garcia Ocampo, D., Lopez Moreira, C. (2024). *Uncertain waters: can parametric insurance help bridge NatCat
  protection gaps?* FSI Insights on policy implementation No 62, BIS Financial Stability Institute with IAIS,
  2 Dec 2024. https://www.bis.org/fsi/publ/insights62.pdf (PDF read via pdftotext). Defines three design
  elements: the parameter or index, the trigger (the threshold the index must meet), and the payout
  structure (para 17, Table 1). Based on a survey of 12 supervisors and 7 market participants; non-agricultural
  products for households and SMEs.
- Zhang, J., Tan, K. S., Weng, C. (2019). Index insurance design. *ASTIN Bulletin* 49(2), 491-523.
  DOI 10.1017/asb.2019.5 (https://www.cambridge.org/core/product/identifier/S0515036119000059/type/journal_article,
  abstract read). Proves existence and uniqueness of an expected-utility-optimal contract; the optimal indemnity
  can be highly nonlinear and non-monotonic in the index, and beat linear-type contracts on basis risk in a
  rice-yield example.
- Maier, M. J., Scherer, M. (2025). Expectiles as basis risk-optimal payment schemes in parametric insurance.
  arXiv:2505.02607 (v2, 11 Nov 2025). https://arxiv.org/abs/2505.02607. Under an asymmetrically weighted squared
  error, the basis-risk-minimising payment is a conditional expectile of the loss given a triggering event;
  regression makes it implementable. Follow-up: Maier, Scherer (2026), Optimal basis risk weighting in
  expectile-based parametric insurance, arXiv:2604.21372 (23 Apr 2026), https://arxiv.org/abs/2604.21372, chooses
  the weight by maximising expected utility. The first 100,000 characters of the follow-up were read; the
  search summary said piecewise linear schemes are examined, which I did not confirm in the text read.
- Assa, H. (2026). NatPar: Natural Parametric Modeling. arXiv:2608.24871 (25 Aug 2026).
  https://arxiv.org/abs/2608.24871 (abstract only; the PDF would not decode). Reports parametric contracts with
  catastrophe-model metrics (average annual loss, EP/AEP/OEP curves, return-period levels) plus two-sided
  basis-exceedance diagnostics (BEP+/-).
- Lopez, O., Nkameni, D. (2025, rev. 2026). Combination of traditional and parametric insurance: calibration
  method based on the optimization of a criterion adapted to heavy tail losses. arXiv:2507.18207.
  https://arxiv.org/abs/2507.18207 (abstract). Hybrid contract; parametric part designed by optimising a
  heavy-tail criterion; real-data study on US tornado losses.
- CLIMADA Petals cat-bond tutorial (see 1.1): linear payout between attachment and exhaustion points, threshold
  calibration to minimise basis risk.

### 2.2 Basis-risk definitions and metrics

- Milliman, Provines, A. (2 Sep 2025). Parametric insurance solution for public entities.
  https://www.milliman.com/en/insight/parametric-insurance-solution-public-entities. Positive basis risk: the
  trigger is met and the payout exceeds the loss. Negative basis risk: a loss occurs and the trigger is not met.
  Recommends retrospective testing of a trigger on past events.
- Morsink, K., Clarke, D. J., Mapfumo, S. (2016). How to measure whether index insurance provides reliable
  protection. World Bank Policy Research Working Paper 7744. https://openknowledge.worldbank.org/handle/10986/24825
  (read through the GOV.UK record, https://www.gov.uk/research-for-development-outputs/how-to-measure-if-index-insurance-provides-reliable-protection,
  15 Nov 2016, because the World Bank page returned 403). Two kinds of reliability (insured-peril and
  production-smoothing) and two indicators for each: probability of catastrophic basis risk and catastrophic
  performance ratio. Agricultural, but defined for any index tied to losses.
- Jensen, N. D., Barrett, C. B., Mude, A. G. (2016). Index insurance quality and basis risk: evidence from
  northern Kenya. *American Journal of Agricultural Economics* 98(5), 1450-1469. DOI 10.1093/ajae/aaw046
  (abstract via https://ideas.repec.org/a/oup/ajagec/v98y2016i5p1450-1469..html). Eight seasons of household
  panel data; the livestock index cut covariate-risk exposure from high-loss events by 63% on average, but
  insured households kept about 69% of their original high-loss risk.
- Elabed, G., Bellemare, M., Carter, M., Guirkinger, C. (2013). Managing basis risk with multiscale index
  insurance. *Agricultural Economics* 44(4-5), 419-431 (record: https://econpapers.repec.org/RePEc:bla:agecon:v:44:y:2013:i:4-5:p:419-431;
  the record gives no DOI or abstract; the abstract content below is from a search summary, not the page).
  Two indices with separate thresholds (individual-area and cooperative-level).
- `climateinsurance` (1.3) reports threat score, probability of detection, false alarm ratio and relative
  hedging effectiveness: contingency-table measures applied to an index.
- Gao, H., Yang, S., Liu, X. (2024). Managing basis risks in weather parametric insurance. arXiv:2409.16599.
  https://arxiv.org/abs/2409.16599. Monte Carlo study: portfolio basis risk and its volatility fall as contracts
  are added; the spatial relation of insured site, station and disaster footprint matters.

### 2.3 Optimisation of cover terms (budget, CVaR-type)

- Avanzi, B., Falden, D. K., Steffensen, M. (2025, v6 12 Jun 2026). When indemnity insurance fails: parametric
  coverage under binding budget and risk constraints. arXiv:2512.21973. https://arxiv.org/abs/2512.21973.
  Mean-variance framework with fixed costs, loadings and strict budget limits; parametric cover can give higher
  welfare when budgets bind.
- Boonen, T. J., Li, W., Quan, Z. (2025). Monopoly pricing of weather index insurance. arXiv:2512.01623.
  https://arxiv.org/abs/2512.01623. Leader-follower game; the farmer minimises a convex distortion risk
  measure; neural-network payoffs, CNN designs give smoother payoffs and less basis risk. The abstract does
  not mention CVaR by name (a search summary did; not confirmed).
- Zhang et al. (2019) and Maier and Scherer (2025) above are the optimisation results found. No source read
  combines a CVaR objective, a premium budget and a piecewise linear payout in one model (a search for it
  returned none).

### 2.4 Validation of triggers against losses or claims

- Saunders, A., Tellman, B., Benami, E., Anchukaitis, K., Hossain, S., Bennett, A., Islam, A. K. M. S.,
  Giezendanner, J. (2025). Sensitivity to data choice for index-based flood insurance. *Earth's Future* 13(9),
  e2025EF005966. DOI 10.1029/2025EF005966 (abstract via https://experts.arizona.edu/en/publications/sensitivity-to-data-choice-for-index-based-flood-insurance/).
  Five data sources in a simulated Bangladesh programme over 20 years; in the two most severe floods (2004,
  2007) river-height and satellite indices both triggered, rainfall in one; recommends examining where datasets
  disagree.
- Vinaykumar, A., Kamasani, P. (2026). ALTIS: automated loss triage and impact scoring from Sentinel-1 SAR for
  property-level flood damage assessment. arXiv:2603.13803. https://arxiv.org/abs/2603.13803. Calibrates
  depth-damage relations against flood-insurance claims; preliminary Harvey analysis; end-to-end validation
  stated as in progress.
- Kawakami, Y., Cayan, D., Liu, D., Ma, K.-L., Corringham, T. (2026). DELUGE. arXiv:2607.16050 (17 Jul 2026).
  https://arxiv.org/abs/2607.16050, PDF read (section 3.1.1). Not peer reviewed as far as the page shows. The
  claim-date rule recorded in FT5 is confirmed against the text: daily maximum hourly AORC rainfall at the claim
  location, 10 mm threshold, accept as reported, otherwise move within d-3 to d+3, otherwise discard; 81.1%
  accepted, 12.9% shifted, 6.0% discarded.
- Milliman (above): retrospective testing on historical events.
- Thomas, M., Tellman, E., Colosio, P., Tedesco, M., Steckler, M. S. (abstract, Columbia, file dated 2020).
  Cloud-free flood mapping for index insurance in northern Bangladesh. Sentinel-1 gave F1 = 0.92 against
  Sentinel-2 for one April 2017 flood over 7.4 km^2, passive microwave F1 = 0.63; "preliminary results".
  Source: https://www.ldeo.columbia.edu/sites/default/files/u1748/Thomas_Abstract_1.pdf (PDF text extracted).

### 2.5 Noisy or crowdsourced labels

- Dawid, A. P., Skene, A. M. (1979). Maximum likelihood estimation of observer error-rates using the EM
  algorithm. *Applied Statistics (JRSS C)* 28(1), 20-28. DOI 10.2307/2346806
  (https://ideas.repec.org/a/bla/jorssc/v28y1979i1p20-28.html). Estimates each observer's error rates without a
  known true response.
- Agostini, G., Pierson, E., Garg, N. (2024). A Bayesian spatial model to correct under-reporting in urban
  crowdsourcing. *Proc. AAAI* 38(20), 21888-21896. arXiv:2312.11754. https://arxiv.org/abs/2312.11754. Latent
  indicator per location with spatial correlation, applied to New York 311 storm-flooding reports; unreported
  events cannot be told from events that did not happen.
- Google Research (2026-03-12). Introducing Groundsource.
  https://research.google/blog/introducing-groundsource-turning-news-reports-into-data-with-gemini/. 2.6 million
  flood events, 150+ countries, 2000 on; manual review: 60% accurate in location and timing, 82% accurate
  enough for practical analysis; unreported events likely missing. The post does not state a licence; the
  Zenodo record (DOI 10.5281/zenodo.18647053) returned 403.

I found no source that applies a latent-class model to flood labels in order to score an insurance trigger.

## 3. How urban and pluvial flood covers define triggers (as reported)

Reported by sponsors, vendors or the press, not checked against policy wordings unless stated.

| Cover | Reported by, URL, date | Trigger form |
|---|---|---|
| New York City pilot (Swiss Re Corporate Solutions, Guy Carpenter, ICEYE, Center for NYC Neighborhoods) | Swiss Re case study, https://www.swissre.com/our-business/public-sector-solutions/case-studies/united-states-new-york-city-flood-cover.html (undated; pilot incepted 2023-02-01); Insurance Journal, https://www.insurancejournal.com/news/east/2023/03/08/711441.htm, 2023-03-08 | Share of each insured neighbourhood inundated; payment if the share exceeds a threshold in the derivative contract. Flood extent from satellite data, real-time sensors and social media (Swiss Re); ICEYE also estimates building-level depth (Insurance Journal). Up to USD 1.1 million; grants up to USD 15,000. The threshold value is not reported on either page. |
| City of Fremont, California (Floodbase, Amwins) | Floodbase repost of Bloomberg (Leslie Kaufman, 2025-03-11), https://www.floodbase.com/case-studies/a-bay-area-city-pioneers-urban-scale-insurance-for-climate-disasters | Flooding observed in a contiguous area of at least 0.58 square miles within the city's 78 square miles of land; USD 200,000 payout that could increase with worse flooding. Single source for the figure. |
| Fremont, second report | Insurance Business (Gia Snape, produced in partnership with Amwins; page date 2026-05-18), https://www.insurancebusinessmag.com/us/news/catastrophe/inside-the-ai-technology-redefining-flood-insurance-575625.aspx | Pays automatically when flooding across the city reaches predefined thresholds based on historical flood events. No values given. |
| Amwins California public-sector programme (Floodbase) | Amwins product page, https://www.amwins.com/products/atmospheric-river-flood-insurance-program (undated; footer 2026) | Presence of water measured hourly within a municipal boundary, no equipment installed; payout when the amount of flooding exceeds a threshold. |
| FloodFlash (sensor, commercial properties) | FC&S analysis of the policy by Christine G. Barlow, 2023-03-20, https://www.propertycasualty360.com/fcs/2023/03/20/floodflash-parametric-insurance-policy-analysis-insuring-agreement-sensor-premium-1-4/ | Sensor at the premises records water depth every 5 minutes; triggered when depth is at or above a trigger depth in the schedule; each trigger depth is a separate claim. (Search summary, not the page: policy pays the lesser of loss and scheduled amount.) |
| Accra, Ghana (Allianz, UNICEF) | Allianz, Ivana Kovacevic, 2024-10-02, https://www.allianz.com/en/mediacenter/news/articles/241002-empowering-vulnerable-populations-allianz-parametric-insurance.html | Satellite-based "Flood Footprint" cover; a basic excess-rainfall cover as fallback. Thresholds not given. |
| South African cities (study) | Insurance Journal / Bloomberg, Antony Sguazzin, 2025-08-04, https://www.insurancejournal.com/news/international/2025/08/04/834394.htm | Study commissioned by National Treasury with the World Bank, run by AXA Climate; the article describes cover that pays at "a certain level of rainfall" in general terms. No product exists yet in the article. |
| SEADRIF flood monitoring (Southeast Asia) | ESA EO4Society, 2021-07-12, https://eo4society.esa.int/2021/07/12/operational-eo-based-flood-disaster-risk-financing/ | Sentinel-1 flood extent combined with models to estimate affected people per country; "can be used to activate a parametric insurance". In operation since February 2021. |
| Swiss Re flood product description | https://corporatesolutions.swissre.com/alternative-risk-transfer/parametric-solutions/flood.html (undated; footer 2026) | Lists as trigger parameters: water or surge elevation at a gauge or in an area of interest, excess precipitation, flooded area, number of flooded locations; data from riverine, rainfall and tidal gauges, satellite-derived and modelled flood footprints. |
| Swiss Re Public Sector Solutions | Michel, A., Lemcke, G., 2026-03-24, https://www.swissre.com/our-business/public-sector-solutions/insights/future-of-parametric-flood-insurance.html | Argues for multi-source data (IoT sensors, satellite, models) because a single source "may create new vulnerabilities". |

## 4. What regulators and others say a trigger needs

- IAIS and BIS FSI (2 Dec 2024), https://www.bis.org/fsi/publ/insights62.pdf (page numbers are the PDF's paragraphs):
  - Table 1: the parameter is an "objective measure" reported by an independent third party (neither insured
    nor insurer) and correlated to the insured loss; key criteria are fortuitous, readily available from an
    independent reporting agency, and modellable.
  - Footnote 41: index characteristics are objectivity, correlation to the hazard, fortuitousness,
    modellability, availability and timeliness; "independently verified".
  - Para 41-42: industry assures data by source verification, auditing and compliance checks; peer review by
    independent experts is the least used method.
  - Para 45: supervisory checks vary; some authorities review technical notes and actuarial reports to validate
    the correlation between the index and insured losses.
  - Para 50: some authorities require insurers to disclose their trigger calculations.
  - Para 58: majority cited clear criteria for payout eligibility; none of the respondents reported regular
    third-party audits.
  - Para 61: no respondent reported using external audits as part of assessing products.
- Clyde & Co (2018-04-20), https://www.clydeco.com/en/reports/2018/04/parametric-insurance-closing-the-protection-gap:
  "Insurance regulators are understandably keen to see that basis risk is minimised"; insurable interest
  requirements differ by jurisdiction (South Africa and India are given as examples).
- NAIC, as reported by NCSL (Suzanne Weiss, 2025-01-15), https://www.ncsl.org/resources/details/parametric-insurance-can-offer-prompt-payout-when-disaster-strikes:
  an NAIC assistant director said a white paper, possibly with regulatory guidance, was planned for early
  2025. Whether it was published was not found.
- Milliman (2025-09-02): triggers should be "independently and objectively measurable" (an actuary's statement,
  not a regulator's).
- ICEYE (2023-05-05), https://www.iceye.com/blog/data-certainty-for-parametric-insurance: a vendor page; it does
  not address independence or auditability.
- Rating agencies (AM Best, S&P, Fitch, Moody's): a search found no criteria on parametric triggers. Not found.

## 5. What this means for F8

**Established terms to use**
- "Parameter or index", "trigger" (the threshold), "payout structure" (FSI Table 1). The lab's four indices are
  indices; thresholds at about once in ten years are triggers; the schedule is the payout structure.
- "Positive" and "negative basis risk" (Milliman); "downside basis risk" appears in agricultural work.
- "Attachment point" and "exhaustion point" for the minimum and maximum of a linear schedule (CLIMADA tutorial).
- "Retrospective testing" or "back-testing" of a trigger on past events (Milliman, FSI para 43-44 as summarised).
- "Probability of catastrophic basis risk" and "catastrophic performance ratio" (Morsink et al. 2016) as named
  indicators; "threat score, probability of detection, false alarm ratio" for contingency-table scoring
  (`climateinsurance`).
- AEP and OEP, and "return-period level", as used by NatPar; a trigger frequency of once in ten years is a
  10-year return period of the index.
- "Parametric index" versus "pure parametric" (fixed payout) in Maier and Scherer.

**Methods the lab could adopt**
- Expectile payout (Maier and Scherer): a way to derive a payout schedule from losses; the lab's schedule is
  fixed linear (FT3), so this would be a comparison, not a replacement.
- Optimal-contract comparison (Zhang et al.) as the benchmark for how much a linear schedule gives up.
- Comparing several data sources for one trigger (Saunders et al.) matches the four-index design.
- Reporting an index against claims or labels with the Morsink indicators, in addition to ROC-type scores.
- Contiguous-area and area-share triggers have commercial precedent (NYC pilot, Fremont, Amwins programme).
- A sensor-depth trigger has commercial precedent (FloodFlash, per-premises sensor), but at one premises, not
  a share of an area's sensors.

**Gaps and where the approach is unusual**
- Label fusion for trigger scoring: no precedent found. The parts exist separately: Dawid-Skene (1979); latent
  under-reporting models for 311 data (Agostini et al.); Groundsource news-derived labels with stated accuracy;
  claim-date correction by rainfall (DELUGE). The assembly is the lab's own.
- Reporting estimated sensitivity and specificity per label source, and treating "no report" as unlabelled
  (FT6): the under-reporting literature says no-report cannot be told from no-event, which supports the choice,
  but no insurance source read does the same.
- A share-of-sensors index (FT1c): no reported cover found.
- A one-hour peak-rain index (FT1d): rainfall triggers are mentioned in general terms (Swiss Re, Allianz as
  fallback, South Africa study) but no urban cover with a stated hourly-rain threshold was found.
- No source read sets thresholds at a common frequency across different indices and then pays on one schedule;
  the cat-bond tutorial calibrates thresholds to basis risk instead.
- Regulators in the FSI survey did not report validating triggers against labels from noisy sources; they
  review technical notes and actuarial reports.
- No open-source code was found for flood trigger design. The closest is CLIMADA Petals (tropical cyclone and
  earthquake; GPL-3.0, so conventions only, as with the earlier note).

## 6. Not verified

- Steinmann et al. (2023) full text and code location: https://link.springer.com/article/10.1007/s10669-023-09934-x
  redirected to a login; the IDEAS record has the abstract only and no code link. A repository
  `dturgelnm/CLIMADA_PARAMETRIC` (no licence, push 2025-05-01) turned up in a GitHub search; I did not open it
  and do not know whether it is related.
- Tellman, Lall, Islam, Bhuyan (2022), Regional index insurance using satellite-based fractional flooded area,
  *Earth's Future* 10(3), DOI 10.1029/2021EF002418: known only from a search summary. The Arizona repository and
  DOAJ pages returned 403; `essopenarchive.org` returned 403.
- Elabed et al. (2013) DOI and abstract: the record had neither.
- World Bank PRWP 7744 on openknowledge.worldbank.org: 403; read through GOV.UK instead.
- GFDRR parametric insurance brief: 403. CGIAR/IWMI flood-extent trigger document
  (https://cgspace.cgiar.org/rest/bitstreams/181185/retrieve): HTTP 400. The statement that it uses a
  Sentinel-1 extent trigger comes from a search summary only and is not used above.
- The Insurer (2025-03-12) report on Fremont cited in FT1: not opened. Descartes Underwriting flood page
  (https://descartesunderwriting.com/solutions/flood-na): 403. Reports.swissre.com NYC page: redirected to
  Swiss Re's investor pages; the case-study page above was read instead.
- Zenodo record of Groundsource (licence, columns): 403.
- PwC Switzerland (2024) and WTW (2023) basis-risk papers, the CAS digital article on Jamaica and the 2026
  Indonesian earthquake preprint: found in search results, not opened; not cited as sources.
- NAIC white paper: not found. Rating-agency criteria: not found. OpenQuake and Oasis parametric trigger
  documentation: searched, nothing found; absence in one search is not proof.
- `climateinsurance` licence: GitHub metadata reports none; the README does not state one. The four small
  repositories in 1.3 were identified from metadata and search descriptions; contents not inspected.
- Search-engine summaries produced some of the leads above; where a claim is only from a summary, the entry says
  so. All numbers in tables come from pages or PDFs opened on 2026-11-29.
