# Parametric (index-based) insurance: prior art for the flood triggers

**Status: web-sourced; unverified until checked by a second reader.**

Research note, read on 2026-11-29 (before F8). Purpose: record what already exists for the flood trigger work
in `docs/flood/requirements.md` FT1-FT8, so the lab does not reinvent it and uses the established names.
Every item below was opened on 2026-11-29 unless it is listed in section 6 ("Not verified").
**Merge of 2026-11-29 (later the same day):** three Claude Deep Research reports (`deep-research/`, kept as
received) were checked against their sources and merged. Pass 1 opened the sources of the first two reports
(sections 2.6, 3, 4; table C in section 8). Pass 2 read twelve PDFs that Yuri placed in `local/papers/` and checked
the third report ("verified reference") against them (section 2.7; table P in 8b); entries carry the tag
**read in the downloaded paper (p. N)**. Other tags: **[R]** read at the source, **[R-abs]** abstract record only,
**[DR]** reported by Deep Research, not checked. Over both passes **117 Deep Research statements were checked:
95 held, 20 held in part, 2 did not hold**; 20 more could not be checked or were not opened (section 8, table U,
less three settled by the PDFs). The reports are leads, not sources: a statement counts only where it carries a
tag here. Differences are in section 7, a reading list in section 9. Where a page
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

### 2.6 Added from the Deep Research reports

Tags (read 2026-11-29): **[R]** read at the source; **[R-abs]** read at the source, abstract record only
(Crossref or Semantic Scholar record of the abstract, publisher page closed); **[D]** read in the downloaded paper (p. N), used in 2.7 and 8b (`local/papers/` was
empty during the first pass); **[DR]** reported by Deep Research, not checked (reason given).
Full texts were fetched with a command-line client and searched for the passages named; none was read end
to end except where the entry says so.

Entries for twelve papers that Yuri later downloaded (Miki, Cesarini, Tellman, Saunders, Thomas, Chen et al. in
*Risks*, Hartati, Wu, Cheng, and three more) were removed here and rewritten from the PDFs in 2.7.

**Trigger design and basis-risk methods with a formula or code**

- Steinmann et al. (2023) code: https://github.com/CLIMADA-project/climada_papers (directory
  `archive/202303_parametric_insurance_framework`: `functions.py`, `main_script.py`, two case-study
  notebooks) **[R]**. The repository reports no licence (GitHub API, push 2025-11-19). `functions.py`
  `RMSE_payouts` ranks each payout option by the square root of the mean squared error between the modelled
  impact per event and the option's payout per event; `main_script.py` picks the option with the smallest
  value. This is the whole selection rule in the code: a table of (payout, loss) per event is enough. The paper's
  text (types of basis risk, the discussion of a hit-or-miss criterion) was not opened (Springer login,
  ResearchGate 403): **[DR]**.
- CLIMADA Petals licence and release: GPL-3.0 (GitHub API); `climada_petals/engine/cat_bonds` is present at
  tag v6.2.0 (published 2026-06-15) with `subarea_calculations.py`, `subareas.py`, `premium_class.py` **[R]**.
  This settles two points the Deep Research survey left open.
- Maier, Scherer (2025), arXiv:2505.02607, PDF text **[R]**: with an asymmetrically weighted squared error on
  positive and negative deviations, the basis-risk-minimising payment is a conditional expectile of the loss
  given the triggering event; Remark 2 says it can be fitted by asymmetric least-squares regression.
  Examples in the paper are cyber and area-yield crop insurance. A fixed linear schedule can be compared with
  this fit on any (index, loss) table.
- AM Best (2017-12-19), Gauging the Basis Risk of Catastrophe Bonds, methodology PDF **[R]** (pp. 1-5 read):
  basis risk of non-indemnity bonds is scored from the probability of "shortfall" (payout below the modelled
  company loss), expressed as a share of principal, in an exhibit "requested for all parametric catastrophe
  bonds"; a 1-to-5 metric, weighted 10%, for the involvement of an independent peril modeller (1 if fully
  engaged and verifying inputs, 5 if the analysis is "wholly by the sponsor"). This is a rating-agency
  criterion on trigger basis risk (it replaces the "not found" of section 4).
- Figueiredo et al. (2018), *Risk Analysis*, author PDF at
  https://empslocal.ex.ac.uk/people/staff/dbs202/publications/2018/figueiredoetal.pdf **[R]** (abstract
  and first page): trigger as logistic regression of loss on index, Jamaican flooding 1998-2016 with gridded
  precipitation. Gives P(loss | index) instead of a yes/no trigger.
- Gao, Yang, Liu (2024), arXiv:2409.16599 **[R]** (PDF text, section on threshold regression): in 500 simulated
  tests the portfolio basis risk rises with the ratio of site-to-station distance to hazard-footprint radius
  up to a threshold value of 0.85 (R2 = 0.821) and falls beyond it (R2 = 0.388). The ratio is the quantity to
  watch for sensor spacing against storm-cell size; it is a simulation result for generic weather hazards.
- Boonen, Li (2025), arXiv:2512.01623 **[R]** (PDF text): the abstract names a "convex distortion risk
  measure"; the text states that the optimal contract under the farmer's CVaR "consistently exhibits a
  stop-loss structure" and cites Cai et al. (2008).
- Lopez, Nkameni (2025), arXiv:2507.18207 and arXiv:2507.18240; Lopez, Thomas (2023), arXiv:2301.07776;
  Huang, Ma (2026), arXiv:2608.15023 **[R-abs]** (arXiv listing records): hybrid indemnity-plus-parametric
  cover for heavy tails; index insurance under demand and solvency constraints; large claims against the
  parameter; a three-tier wind-index contract with a CVaR term (CVaR at 0.90 of energy not supplied).
- Water 2026 review, DOI 10.3390/w18111274 (Zhou, Qin, Zheng, Huang) **[R-abs]**: the abstract says
  inundation-area indices "generally show stronger consistency with actual losses at urban scales" and
  precipitation indices suit large regions because they trigger fast; future work named: multi-dimensional
  indices, dynamic thresholds.

**Urban and pluvial triggers, sensors, emulators**

- Mulawarman Awaloedin (2025), Integration of extreme value models and vine copula for urban flood parametric
  insurance premium, *Statistika* 25(2), DOI 10.29313/statistika.v25i2.8247 **[R-abs]**: 84 monthly
  observations of Jakarta floods 2014-2020; rainfall (GEV), duration (GPD) and affected neighbourhood
  units (RW) joined by a C-vine Gumbel copula; the "optimal trigger" is rainfall above 175 mm, duration above
  2.5 days and above 120 RW, with claim probability 3.5% (plus or minus 1.2%) and "a basis risk of 18%".
  Single author; the abstract gives no comparison trigger.
- CCRIF XSR 3.0 annex, https://www.ccrif.org/sites/default/files/riskprofiles/XSR3.0_Annex1_r1.pdf **[R]**
  (pp. 1-4 of the text): a "Covered Area Rainfall Event" needs an aggregation period (12 and 24 hours in the
  Caribbean example), a rainfall depth (example 40 mm in 12 hours) and an area threshold (example 15% of all
  1 km exposure cells above the intensity); a modelled "Rainfall Index Loss" is then computed per cell and
  compared with the attachment point. The closest published precedent to an area-share rainfall trigger.
- Allianz and partners (August 2024), Ghana parametric flood solution technical report, PDF **[R]**
  (summary): two products designed, an excess-rainfall one and a "flood footprint" one from satellite radar;
  the team recommends the footprint product; "a blueprint for the design and operation of parametric urban
  flooding insurance".
- Farahmand, Xu, Mostafavi (2021 arXiv:2111.08450; *Scientific Reports* 2023, DOI 10.1038/s41598-023-32548-x
  by the Semantic Scholar record) **[R-abs]**: spatial-temporal graph network for urban flood nowcasting from
  physics-based and human-sensed features. Not an insurance paper.
- Mydlarz et al. (2024), FloodNet, *Water Resources Research*, DOI 10.1029/2023WR036806 **[R-abs]**: 87
  sensors installed across the five boroughs at the time of writing.
- EDF (2023-11), Harnessing risk transfer, https://www.edf.org/sites/default/files/2023-11/Harnessing%20Risk%20Transfer%20Report%20Final.pdf
  **[R]** (PDF text, pp. 9-16 read): see section 3, New York row.
- Floodbase and Cloud to Street AGU abstracts (CNN flood extent from MODIS, thresholds set at a target payout
  frequency; F1 0.78): **[DR]**, the ADS pages return no text to the client.

**Noisy and crowdsourced labels, fusion**

- Agostini, Pierson, Garg (2024), arXiv:2312.11754 **[R]** (PDF text): the model is fitted to 311 reports
  after Hurricane Ida and also run for Hurricane Henri (August 2021) and Tropical Storm Ophelia (September
  2023), pooled features.
- Franchi, Garg et al. (2026), BayFlood, *Nature Communications*, https://www.nature.com/articles/s41467-026-75938-1
  **[R]** (page text; abstract and introduction): a vision-language model labels 1,440,184 dashboard-camera
  images; a Bayesian model combines them with other evidence; it finds flooded areas missed by existing
  methods "home to 100,150 people", biases in 311 reporting, and sites for new flood sensors.
- Kontokosta, Hong (2021), *Sustainable Cities and Society* 64, DOI 10.1016/j.scs.2020.102503 **[R-abs]**:
  Kansas City 311 complaint behaviour; classifies under- and over-reporting neighbourhoods. Boxer, Hong,
  Kontokosta, Neill (2025), *Annals of Applied Statistics* 19, DOI 10.1214/24-aoas2003 **[R-abs]**: a latent
  variable model of under-reporting, applied to heating and hot-water complaints in New York 311, not flooding.
- Pabari et al. (2023), arXiv:2312.14943 **[R]** (PDF text): 39,777 news articles; on a held-out 880 annotated
  articles the F1 is 77.7 for keywords and 93.6 for BERT (Table 1); news time series correlate with satellite
  inundated area at Spearman 0.70; dataset published per the abstract (not located).
- Kuzin, Isupova (2021), arXiv:2111.03693 **[R-abs]**: methods to aggregate inconsistent volunteer damage marks
  to train a detector. The abstract does not name a latent-class model.
- Ansell, Dalla Valle (2021), arXiv:2104.01869 **[R-abs]**: vine-copula integration of social-media and
  flood data.

### 2.7 The twelve downloaded papers

Added in a second pass on 2026-11-29. Yuri placed these PDFs in `local/papers/` (git-ignored; not copied
here). Each was identified from its own first page, its text extracted with `pdftotext`, and its abstract,
methods, results and limits read. Every statement in this subsection carries the tag **read in the downloaded
paper (p. N)**, where N is the page of the PDF file; quotations are short. They replace the abstract-only
entries for the same papers in 2.6 and in section 6. Formulas are given by the names the papers use; none
was checked by re-computation.

1. **Saunders, Tellman, Benami, Anchukaitis, Hossain, Bennett, Islam, Giezendanner (2025). Sensitivity to
   data choice for index-based flood insurance.** *Earth's Future* 13(9), e2025EF005966,
   DOI 10.1029/2025EF005966. *What:* a simulated programme in Bangladesh, 20 monsoon seasons (2004-2023, p. 4),
   on five data sets: CHIRPS pentad rainfall, river height, a national inundation model, and two MODIS
   water-extent products (threshold method and a machine-learning method) (p. 5, Table 2 on p. 12).
   *Trigger:* for every index the payout threshold x* is the 10% annual exceedance level (10-year return
   period) of the annual maximum of the index, "somewhat arbitrary (since our main goal is to compare
   consistently across the indices)"; payout once per year at most (p. 10). Sensitivity from 5 to 100 years
   is in the supporting information (p. 5). *Measures:* accuracy as the years paid, timeliness as the
   date of activation, uncertainty as s_pexc, the spread (2.5th to 97.5th percentile) of the exceedance
   probability at x* from 10,000 bootstrap draws of the 20 annual maxima, entered in the price R = P p_exc
   + k P s_pexc + f1 + f2 P (Eq. 3, p. 10; adopted from Tellman et al.); agreement as the pairwise Jaccard
   similarity of the binary vectors of paid years, S = sum x_i x_j / sum max(x_i, x_j), averaged over pairs
   (Eqs. 5-6, p. 11). *Result:* at national scale river height and both satellite indices paid in 2004 and
   2007, rainfall in 2007 only (with 2009 and 2019), the inundation model in 2007, 2017 and 2020; mean
   Jaccard 0.47 nationally and 0.06 to 0.83 by division (p. 12); s_pexc 0.20 (newer satellite index) against
   0.26 (index used in practice) nationally (Table 2). The abstract's "21% lower uncertainty" (p. 1) is a
   summary; the two Table 2 pairs differ by about 23%. *Limits (p. 19):* no cumulative indices, one static
   threshold for all indices, no household losses; "data with higher spatial resolution does not inherently
   provide a more accurate characterization of hazard conditions". Data deposited (Saunders 2024, CyVerse,
   DOI 10.25739/96jc-vm09, reference list); no code stated in the data statement.
2. **Tellman, Lall, Islam, Bhuyan (2022). Regional index insurance using satellite-based fractional flooded
   area.** *Earth's Future* 10(3), e2021EF002418, DOI 10.1029/2021EF002418. *What:* the index is the annual
   maximum of the fraction of a spatial unit flooded; because it lies in [0, 1] the GEV is "not appropriate"
   (p. 6) and 2- and 4-parameter Beta distributions are fitted by maximum likelihood with a bootstrap
   (p. 6-8, R packages ExtDist, ExtRemes, VGAM). *Contract:* a single threshold at the exceedance probability
   p_exc with a fixed payout P; price R = P p_exc + k P s_pexc + f1 + f2 P with k = 5, f1 = USD 100,000,
   f2 = 0.06 as examples (Eq. 1, p. 5). *Data:* **Bangladesh is a national hydrodynamic-model series
   (FFWC, MIKE 11), 1975-2019, not a satellite series (p. 9)**; only the Rio Salado series is MODIS-derived,
   2001-2016 (p. 9-10). Example contracts: USD 100 million triggering at 0.09 of the Argentine basin, USD
   200 million at 0.4 or 0.5 of Bangladesh (p. 11). *Result:* the Beta-based uncertainty price grows with the
   threshold; goodness of fit alone should not choose the distribution (abstract, p. 1; p. 14-15). *Limits:*
   short record; non-stationarity from adaptation and climate (p. 17), with damage per flooded fraction in
   Bangladesh falling over time (Table 1, p. 9). No loss-based basis-risk metric. Data on HydroShare (p. 17).
3. **Thomas, Tellman, Osgood, DeVries, Islam, Steckler, Goodman, Billah (2023). A framework to assess remote
   sensing algorithms for satellite-based flood index insurance.** *IEEE JSTARS* 16, 2589-2604, DOI
   10.1109/JSTARS.2023.3244098. *What:* six criteria for a satellite flood index; four from Benami et al.
   (externally observable and trustworthy, timely payment, a record of at least 15 years, match to losses) and
   two the authors add (p. 2). *Measures:* spatial accuracy as F1 and bias against four PlanetScope flood events
   (p. 8-10), temporal consistency as Spearman correlation with 42 river gauges (p. 3, 10), damage correlation
   as R2, p-value and RMSE against government reported flooded area in 15 unions. *Result:* adapted
   Sentinel-1 series F1 average 0.925, rho average 0.752, R2 = 0.43 (p = 0.01, RMSE 0.10) against 0.29 for an
   earlier Sentinel-1 algorithm; the MODIS correlation (0.37) disappears (R2 = 0.03) when two cloud-obscured
   unions are removed (p. 11). *Limits:* Sentinel-1 has no 15-year record (sufficient frequency only from
   2017) so premiums cannot be priced from it (p. 12); results "may not be suitable for dense urban floods,
   flash floods, or rapidly decreasing storm surges" because of building occlusion and double-bounce (p. 13);
   damage data are areas, not money, and "subject to political influence" (p. 13). Code at GitHub
   (`mitchellthomas1/S1-Flood-Bangladesh`; no licence file reported by GitHub), data at OSF.
4. **Cesarini, Figueiredo, Monteleone, Martina (2021). The potential of machine learning for weather index
   insurance.** *Nat. Hazards Earth Syst. Sci.* 21, 2379-2405, DOI 10.5194/nhess-21-2379-2021. *What:* the
   trigger is a binary classifier of flood days (and drought) from rainfall and soil moisture; neural network
   and support vector machine against a logistic regression baseline; thousands of configurations, with
   oversampling and SMOTE for imbalance (p. 9). *Data:* six satellite or reanalysis rainfall data sets
   and soil moisture for the Dominican Republic, 2000-2019 (p. 4, 12); the event catalogue merges EM-DAT,
   DesInventar and ReliefWeb and keeps "only events reported by more than one source" (p. 12). *Measures:*
   precision, sensitivity, specificity, false-alarm rate, F1 = 2 precision sensitivity /(precision +
   sensitivity), ROC and precision-sensitivity curves with their areas (Tables 4-5, p. 11-12). *Result:* for
   floods, 156 flood days against 5,516 non-flood days (about 35 : 1, p. 15); best F1 0.57 (neural network),
   0.55 (SVM), 0.43 (logistic regression) (Table 7, p. 16); the paper says Figures 10a and b "shed a light on the inaccuracy of the ROC curve" for
   this imbalanced problem and relies on the precision-sensitivity curve instead (p. 16). *Limits:* label
   quality and the information supplied (abstract, p. 1).
5. **Wu, Zheng, Chen, Huang, Hu, Duan (2023). Urban flood loss assessment and index insurance compensation
   estimation by integrating remote sensing and rainfall multi-source data: a case study of the 2021 Henan
   rainstorm.** *Sustainability* 15(15), 11639, DOI 10.3390/su151511639. *What:* flood loss per pixel from
   NDWI water extraction on MODIS MOD09A1 imagery (p. 4-5); a rainfall trigger, **50 mm in 24 hours** per
   city, with four rainfall levels and a three-tier payout (p. 6, 10); the unit is each prefecture-level city of
   the province. *Measures:* estimated loss CNY 110.20 billion against the official figure ("accuracy at least
   90%", p. 1); the "R2 = 0.98" compares the model's compensation with a benchmark of 30% of disaster
   losses from international insurance data (p. 12). *Limits (p. 14):* one water-extraction method; behaviour
   and premium expectations not considered. No test of the trigger against claims; no premium derivation.
6. **Miki, Chua, Suppasri, Cheng, Iwasaki, Shinozuka, Ogawa, Imamura (2025). A proposed approach towards
   minimizing basis risk in tsunami parametric insurance scheme.** *npj Natural Hazards* 2:67, DOI
   10.1038/s44304-025-00127-x. *What:* 225 earthquake-tsunami scenarios, 643 port structures, each with its
   own threshold THR and payout PYO (a single step, not a linear schedule), chosen by Bayesian optimisation
   (p. 3, 10-12). *Measures:* ground-up loss from inundation depth through vulnerability functions;
   shortfall and overpayment per scenario as distributions of l - x (Eqs. 11-12, p. 10); negative basis risk
   as TVaR at 0.999 of shortfall (Eq. 17, p. 11); positive basis risk as expected overpayment EO given any
   rupture (Eq. 19, p. 12), with premium taken as linear in expected loss (Eq. 18); problem: minimise
   EO(THR, PYO) subject to TVaR_P(THR, PYO) no greater than TVaR_I under an indemnity contract with 10%
   deductible and 50% limit (Eqs. 20-23, p. 12). A multi-index trigger pays only when both indices exceed
   their thresholds (Eq. 10, p. 10). *Result:* mean EO across structures from 12.0% to 5.0% of replacement
   cost, an average reduction of 60.9% (p. 4, 6); with the index at a point behind the seawall mean EO is
   0.5%, offshore wave gauge 8.6%, two gauges together 2.3% (an 81.4% reduction) (p. 5-6); a single structure:
   11.2% to 10.0% with TVaR(0.999) = 43.5% (p. 3-4). *Limits (p. 7):* synthetic losses, not claims; deterministic
   vulnerability functions; aleatoric terms assumed independent; the index behind the seawall has no
   instrument. Three authors are at a reinsurer's branch (p. 1); data statement gives a fragility data set, no
   code (p. 12).
7. **Hartati, Effendie, Susyanto, Suryanto (2026). A traceable grid-based framework for earthquake parametric
   insurance pricing.** EGUsphere preprint egusphere-2026-2681, under review for NHESS, CC BY 4.0, DOI
   10.5194/egusphere-2026-2681. *What:* four modules per 1-degree grid: hazard from a Gutenberg-Richter fit,
   a Monte Carlo grid loss table (N = 20,000), a contract by inverting the local annual exceedance
   probability, and a basis-risk vector (p. 1-2). *Contract:* payout linear between an activation at annual
   probability pA = 0.10 and exhaustion at pX = 0.02, capped at the 95th-percentile loss (p. 8). *Measures:*
   D = L - Y; the basis-risk vector BR = (Bias, MAE, rho(L, Y), EU, p_under) with EU the expected
   underpayment and p_under = Pr(L > Y) (p. 9). *Result:* correlation 0.88 to 0.96 but p_under 91.9% to 97.9%
   (p. 12): "high correlation alone does not guarantee adequate protection"; premium over expected payout
   5.87 to 6.13 (p. 1, 15). *Limits:* "not formally backtested against historical insurance loss data" (p. 17).
   Python and two notebooks "deposited in a Zenodo archive [DOI: to be assigned]" with a temporary Drive
   mirror; OpenQuake 3.18.0; no software licence stated (p. 25).
8. **Chen, Escoto, Guidotti, Franco, Juan, Lemke-Verderame (2026). Dual-parameter extensions of the
   cat-in-a-grid approach for tropical cyclone parametric insurance.** *Risks* 14(9), 196, DOI
   10.3390/risks14090196. *What:* loss as a function of maximum wind speed plus a second parameter (radius of
   maximum wind or central pressure), either stratified or as a bivariate cubic polynomial (Section 2). *Data:*
   10,000 simulated years, 143,490 events, 2,698 (1.9%) with positive loss (p. 7); proprietary catalogue (p. 16).
   *Measures:* R2, RMSE and MAE under 5-fold cross-validation, four training modes (raw, raw-clean, raw-IQR,
   binned), plus a check on six historical storms (p. 4-7, 14). *Result:* best model MWS + RMW stratified, test
   R2 0.574 against 0.545 for wind speed alone; MWS + MCP adds little because it is collinear with wind
   speed; multivariable models fall below the baseline when trained on binned data (p. 10-12); all models
   overestimate losses of the historical storms (p. 14). *Limits:* one catalogue and country; models on request
   (p. 16). It cites Steinmann et al. (2023), Miki et al. (2025) and Gao et al., the last as *Geneva Papers on
   Risk and Insurance* 51, 84-111 (p. 3 and reference list).
9. **Chen, Lu, Zhang, Zhu (2023, advance online 28 August 2023). Managing weather risk with a neural
   network-based index insurance.** *Management Science*, DOI 10.1287/mnsc.2023.4902 (volume 70(7), 4306-4327
   per Crossref, not on this PDF). *What:* a neural network maps a high-dimensional weather vector to the payout
   inside an expected-utility problem with a budget constraint (p. 1-9). *Data:* county-level Illinois corn
   yields 1925-2018, 84 counties x 94 years = 7,869 county-years, a 72-dimensional weather index matrix (p. 7).
   *Result:* the selected network (hidden layers of 64, 64 and 16 neurons) raises farmers' utility by 14.35%
   in the test sample against piecewise-linear contracts, and its payoff is "very close to a conventional
   indemnity-based insurance with a deductible" (p. 3). Data files and appendices in the journal supplement
   (p. 1).
10. **Lopez, Nkameni (v3, 17 February 2026). Index insurance under demand and solvency constraints.**
    arXiv:2507.18240. *What:* demand for index cover under exponential utility, a bound on the ruin probability,
    and a hybrid of index and indemnity cover; the example is business interruption from cyber attacks (p. 1-2,
    15). *Data:* a synthetic database of 10,000 claims, github.com/dnkameni/cyber_cloud_interruption (p. 15).
    No flood content; cites Cesarini et al. (2021) and Chen et al. (2023) (p. 1-2).
11. **Cheng, Tran, Dong, Whitaker, Bergt, Ziker, Ivanov, Huan (2026). Matching urban flood sensor placement to
    monitoring objectives using Bayesian optimal experimental design.** arXiv:2608.21182v1 (21 August 2026).
    *What:* one sensor among 2,576 candidate nodes of a tRIBS-Urban model of a 1.9 km2 domain in Warren
    (Detroit), 11-12 August 2014, with a neural-network surrogate trained on 200 runs of six uncertain
    parameters (p. 3, 21). *Measures:* expected information gain (EIG), the mutual information between an
    observation and the quantity of interest, for parameters (PO-OED) or for predictions (GO-OED), with
    observation error sigma = 0.05 m (p. 5). *Result:* point-depth targets favour nearby sensors;
    regional-average and regional-maximum targets can favour distant ones (p. 1, 13); weighted multi-point
    targets keep similar patterns but different top sites (p. 13). *Limits (p. 17):* one event, one forcing,
    a single sensor; the surrogate is checked at two displayed times (RMSE of order 10^-2 m, p. 21). No
    insurance content; data on request (p. 17).
12. **Tran, Alexander, Huan, Cheng, Dominguez, Jewett, Gray, Kim, Wright, Ivanov (2026). Designing an
    inundation monitoring and real-time urban flood forecasting system: a synthetic study.** *Journal of
    Hydrology* 674, 135520, DOI 10.1016/j.jhydrol.2026.135520 (accepted 15 April 2026, CC BY). *What:* 200
    stochastic rainfall scenarios (return periods of the rainfall about 48 to 100 years, p. 9) through
    tRIBS-Urban on the same Warren domain, 10 m grid of 121 x 156 cells (p. 9); sensor sites chosen by
    principal components and a Karhunen-Loeve expansion, with at most 10 sensors, and "two expansion modes,
    corresponding to two observation points" judged sufficient (p. 7, 10); a spatio-temporal vision
    transformer as a surrogate for 1 to 12 hour forecasts, trained on 180 events and tested on 20 (p. 9).
    *Result:* RMSE and absolute error about 0.15 m and KGE above 0.75; forecasts improved by 20 to 50% when
    inundation observations are added (p. 1, 16). *Limits:* rainfall taken as known (p. 8); no k-fold
    cross-validation (p. 9); sites chosen purely by spatial correlation can be places with almost no flooding
    (p. 16); tRIBS-Urban checked against flood evidence collected from internet sources at six locations (p. 7)
    and the sensor "observations" are synthetic. No insurance content.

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

Added 2026-11-29 from the Deep Research reports, after reading the sources:

- **New York pilot, what the sponsors' own report says** (EDF, "Harnessing risk transfer", 2023-11, PDF text
  **[R]**, printed pages 13-16). The team considered three single sources and chose none: NOAA rain gauges
  (only at the airports and in Central Park, judged not to represent the pilot neighbourhoods); FloodNet depth
  sensors (concerns about resilience to severe weather, lack of redundancy, "the lack of research around how
  well the sensors correlated with existing risk models", limited funds to add sensors; "open questions of the
  density of the needed sensor network and optimal sensor placement"); and satellite imagery (optical blocked by
  cloud; radar "could not solely be relied on due to the ephemeral nature of flooding"). The chosen trigger
  is a blended flood footprint: ICEYE combines SAR, ground sensors "(including FloodNet, if available)" and
  social-media photos and videos; the footprint "will be overlaid on a grid representing inhabited areas in
  the pilot neighbourhoods", and more grid points inside the footprint raise the payout. Payment is in 10
  steps of USD 100,000 to a maximum of USD 1.1 million. The trigger "is not something continually
  monitored": the centre must ask for the footprint; the footprint provider is paid from the premium, which
  the report says makes it "not entirely an independent measurement, creating a concern about financial
  conflict"; the data and methods are not public. "As of writing, there are no measurements that can meet
  all the criteria for an ideal trigger related to rainfall flooding in dense locations." Catastrophe models
  were used to estimate the frequency of different sizes of flood in the neighbourhoods and benchmarked against
  independent estimates of past floods; the frequency of recovery was traded against cost. To meet
  indemnity rules the contract has a "claw back provision" for funds not used as grants. The 1% annual
  ("extreme") stormwater map was used to choose neighbourhoods (footnote vi).
- **Did it pay for 2023-09-29?** As reported by Samantha Maldonado, THE CITY, 2024-01-26 (read at
  https://www.thecityreporter.nyc/2024/01/26/rainfall-floods-insurance-pilot-payouts/ **[R]**): the pilot "has not made a
  payout almost a year after it launched", and "no rainfall event, including the Sept. 29 deluge that soaked
  the city with 8.65 inches of rain at Kennedy Airport and floods throughout the boroughs, reached the level
  needed to trigger a payout." The quotation of the programme manager, "While we saw impact citywide, our
  select neighborhoods just did not experience significant flooding enough to trigger the policy", is in the
  republication by Context (Thomson Reuters Foundation), https://www.context.news/climate-risks/as-climate-disasters-rise-new-york-tests-fast-insurance-payouts
  **[R]**; it is not in the copy of the article fetched from the original site. The same reporter notes the
  team was considering changes to the payout criteria for the second year. Later: Claims Journal (Bloomberg
  text), 2025-03-13, https://www.claimsjournal.com/news/national/2025/03/13/329435.htm **[R]**: the policy
  "was active in both 2023 and 2024, and so far it has not paid out." Neighbourhoods were not named by the
  programme. The step threshold, the computed footprint share for 2023-09-29 and any renewal were not found;
  Marketplace (2024-10-23) returned 403 **[DR]**.
- **Fremont**: Bloomberg text (Claims Journal 2025-03-13 and Floodbase repost): payout starts when flooding
  is observed in a contiguous area of at least 0.58 square miles anywhere in the city's 78 square miles of
  land; "$200,000 payout that could increase with worse flooding"; with the policy in 2017 the city "would
  have received more than $710,000, Floodbase estimates"; "there hasn't been a rain event yet that threatened
  to trigger a payout." **[R]**
- **Sovereign precedent for an area-share rainfall trigger**: CCRIF XSR (section 2.6). **Urban product
  design**: Ghana technical report, Aug 2024 (section 2.6).
- **A case where a satellite-based threshold failed**: FSI Insights 62, footnote 35: in a pilot scheme in
  Nagaland, India, "despite heavy rainfall and floods, no payouts were triggered because the threshold was
  set too high"; an investigation found the satellite data used to set thresholds "differed significantly
  from ground reality and data from the India Meteorological Department" (cites Sirur (2024), not opened)
  **[R]**.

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
- Rating agencies: a first search found no criteria on parametric triggers; AM Best's 2017 methodology for parametric catastrophe bonds was found later (below). S&P, Fitch and Moody's: not found.

Added 2026-11-29 after reading the sources:

- **Rating agency.** AM Best, Gauging the Basis Risk of Catastrophe Bonds (2017-12-19): see 2.6. It scores
  the probability of shortfall and the role of an independent peril modeller; it states no numerical limit
  in the pages read. This replaces the earlier "not found" for AM Best; S&P, Fitch and Moody's remain not
  found.
- **IAIS Issues Paper on Index-based Insurances (June 2018)**, https://www.iais.org/uploads/2022/01/180618-Issues-Paper-on-Index-based-Insurances-particularly-in-Inclusive-Insurance-Markets.pdf
  **[R]** (PDF text): paragraph 68, "Compared to adverse basis risk, the response to positive basis risk is
  less clear" (concern that more positive basis risk makes the product look like something other than
  insurance); paragraph 138, "the least cost prohibitive option to test the level of basis risk may well be to
  investigate how the product would have performed based on actual past experience", usable in discussions
  with supervisors.
- **FSI Insights 62** at the IAIS address https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf
  **[R]**: payouts "can include fixed, proportional and incremental"; the Chilean regulator's consultation on
  a parametric framework closed 4 November 2024; real-time sensors are mentioned as automatic claim triggers
  in general terms. A statement that respondents use on-site depth sensors for floods was not found in the
  text searched.
- **EIOPA** staff paper on measures to improve insurability (2023), https://www.eiopa.europa.eu/system/files/2023-09/EIOPA-21-046_eiopa-staff-paper-on-measures-to-improve-insurability.pdf
  **[R]**: "The simpler the parametric trigger, the less likely it is that it will coincide with the real
  losses incurred by policyholders (basis risk)" (paragraph 40) and a call for triggers "both objective (to
  counter moral hazard) and relevant (to limit basis risk)" (paragraph 119). Both sit in a discussion of
  pandemic business-interruption cover, not flood.
- **New York Insurance Law, bill A10344 (2023-2024)**, text served at https://legislation.nysenate.gov/pdf/bills/2023/A10344
  **[R]** (3 pages). It adds a definition: "insurance against the occurrence of a weather-related event, such
  as windstorm, flood, snow, wildfire, tornado, cyclone, or earthquake, where the indemnification is based on
  the proximity and magnitude of the event as measured and reported by a state or federal government
  agency", and a section 3416 requiring two disclosures (not a substitute for property or flood insurance;
  a mortgagee or loss payee may not accept the policy). The text read contains no requirement to document
  triggers or keep audit trails. That this text was signed in December 2024 is reported in law-firm pages
  seen only as search results (not opened); the version served may differ from the enacted chapter.
  Whether a trigger measured by a city sensor network, a satellite company or a model falls under "a state or
  federal government agency" is a legal question not answered here.
- **Insurer and quasi-regulatory practice in the sponsors' report** (EDF 2023, p. 15-16): US insurance must
  indemnify and the policyholder needs an insurable interest; the pilot used a claw-back clause.

## 5. What this means for F8

Each line names the source and its tag. A search that found nothing is not proof of absence: the searches were
a few queries each, by this agent and by the Deep Research runs, in English, on the open web. "(table)" means a
quantity computed on the lab's (index, loss) table per synthetic year (weighted years, four indices, one
payout schedule); "(days)" means computed on the 129 candidate days with fused labels.

**Established terms to use**
- "Parameter or index", "trigger" (the threshold), "payout structure" (FSI Table 1). The lab's four indices are
  indices; thresholds at about once in ten years are triggers; the schedule is the payout structure.
- "Positive" and "negative basis risk" (Milliman; IAIS 2018 paragraph 68 says "adverse" and "positive"; Miki et
  al. 2025 p. 2 define negative basis risk as the shortfall borne by the policyholder). "Modelled basis risk" for
  payout minus modelled damage over a synthetic event set (CLIMADA code, 2.6).
- "Shortfall" and "expected overpayment" (Miki et al. 2025, p. 2-4; AM Best 2017); "expected underpayment" and
  the probability of underpayment (Hartati et al. 2026, p. 9).
- "Attachment point" and "exhaustion point" (CLIMADA tutorial); Hartati et al. call them "activation" and
  "exhaustion" at annual probabilities pA and pX (p. 8).
- "Convergence of evidence" (Thomas et al. 2023, p. 13) and "divergence of evidence" (Saunders et al. 2025, p. 1)
  for agreement and disagreement between imperfect data sets.
- "Retrospective testing" or "back-testing" on past events (Milliman; IAIS 2018 paragraph 138).
- "Probability of catastrophic basis risk", "catastrophic performance ratio" (Morsink et al. 2016); "threat score,
  probability of detection, false alarm ratio" (`climateinsurance`); precision, sensitivity, specificity, false-alarm
  rate and F1 (Cesarini et al. 2021, Tables 4-5).
- "Aggregation period", "rainfall depth", "area threshold" (CCRIF XSR); "return-period level" (the F8 design
  note's convention); "cat-in-a-box" and "cat-in-a-grid" (Chen et al. 2026).
- "Independent peril modeller" and "calculation agent" (AM Best 2017; EDF 2023 p. 15).

**What each downloaded paper gives F8** (all read in the downloaded paper; pages in 2.7)

| Paper | A metric or method the lab could compute | Effect on the "no precedent" list |
|---|---|---|
| Saunders 2025 | (table) One threshold at a common 10-year level for indices of different kinds, payout at most once a year (p. 10); the spread s_pexc of the exceedance probability from 10,000 bootstrap draws and the price R = P p + k P s + f1 + f2 P (p. 10); the Jaccard similarity of the sets of paid years between indices, Eqs. 5-6 (p. 11). The lab's four indices can be compared this way, and its weighted bootstrap gives s_pexc. | A common return period across different indices now has a precedent (rainfall, river height, satellite, model). One schedule applied identically is still not found: the paper pays a single step. |
| Tellman 2022 | (table) Annual maxima of a bounded share index fitted by a Beta distribution with bootstrap, to carry sampling uncertainty into the price (p. 5-8). The lab's index (a) is zero in about 88% of synthetic years (F8 design note), so a plain Beta does not fit; a mixture with a mass at zero would be the lab's own step. | Fractional flooded area of a unit as the index has a published analogue at regional scale (country, basin; model output and MODIS). At urban scale only the New York pilot, not published in detail. |
| Thomas 2023 | (days) Rank correlation of a daily index with FloodNet depth ("temporal consistency"), F1 against a reference ("spatial accuracy"), correlation with damage reports (p. 8-11). | None. Confirms that radar-based flood indices "may not be suitable for dense urban floods, flash floods" (p. 13) and that damage data are areas, not money. |
| Cesarini 2021 | (days) Precision, sensitivity, F1 and the precision-sensitivity curve, with the paper's warning that the ROC curve misleads at a 35 : 1 imbalance (p. 15-16): supports PR-AUC in FT7. A logistic regression of label on index as a baseline classifier (Table 7: F1 0.43 against 0.57 for a network). A label rule "reported by more than one source" (p. 12) is the two-of-N vote the lab holds as its fallback. | Label noise: a simple multi-source rule has a precedent; a latent-class model does not. |
| Wu 2023 | None to compute; a design example: a per-city 24-hour rainfall trigger of 50 mm with tiers (p. 10). | Confirms the absence of a trigger tested against claims: the check is against an aggregate loss and a benchmark of 30% of losses (p. 12). No hourly rainfall trigger. |
| Miki 2025 | (table) Expected overpayment EO = E[max(payout - loss, 0)] and the tail value-at-risk of the shortfall (Eqs. 17, 19); minimise EO over threshold and payout subject to the shortfall tail being no worse than a reference contract with deductible and limit (Eqs. 20-21); an "and" rule over two indices (Eq. 10), for example (d) and (a); an index at the asset against one far from it (mean EO 0.5% against 8.6%, p. 5). With about 1,000 weighted years a 0.999 level rests on a handful of years: use a lower level and say so. | A modelled index at an unmonitored point (a synthetic observation point behind the seawall, p. 5-6) is a precedent for a modelled-footprint trigger and states its practical weakness (no instrument). Not urban pluvial. |
| Hartati 2026 | (table) Five measures on D = L - Y per year: bias, MAE, correlation, expected underpayment, probability of underpayment (p. 9); loss and payout from the same draw (the lab's years already pair them). Linear payout between 10% and 2% annual probability with a cap at the 95th-percentile loss (p. 8), close to FT3 (10-year attachment, 100-year exhaustion). Correlation 0.88-0.96 coexists with underpayment in 92-98% of draws (p. 12), which argues for reporting underpayment beside correlation. | None for floods (earthquake, not backtested). |
| Chen 2026 (Risks) | (table) Fit loss on the index and a second parameter (duration or extent for rainfall) by 5-fold cross-validation over synthetic years; R2, RMSE, MAE; training on raw events against binned ones changed the ranking (p. 10-12). Only 1.9% of events had loss (p. 7), as 12% of the lab's years have flooding. | None for floods. |
| Chen, Lu, Zhang, Zhu 2023 | (table) A learned payout map is compared with a piecewise-linear contract by expected utility (p. 3); the lab has no utility function, so only the observation that the optimal payoff approaches an indemnity contract with a deductible (p. 3) carries over. | None. |
| Lopez and Nkameni | None (cyber; demand and solvency). | None. |
| Cheng 2026 | (table or days) Mutual information between a candidate sensor's depth and a regional target: with the 150 solver runs and the F9 emulator one can estimate how well the 12 sensors determine the mean depth over the study area, and whether nearer or farther sensors carry it (p. 13). | Sensor-share index (FT1c): still no insurance precedent; a non-insurance method for choosing sensors for an area target exists. |
| Tran 2026 | (days or table) Accuracy of a surrogate of an urban 2D model against the model: RMSE, KGE and absolute error by lead time (p. 16), on 20 test events with rainfall return periods of 48 to 100 years (p. 9); two observation points reproduced the depth maps well (p. 10). To compare with the lab's emulator (F9: about 3.5 cm shallow). | Urban 2D-model emulators exist (Tran, Cheng), so an ML flood emulator alone is not new; none was found passing emulator error into a trigger price. |

**Methods the lab could adopt, with the source** (additional to the table above)
1. Rank payout options by the root of the mean squared difference between payout and loss per year, with year
   weights (Steinmann et al. code, `RMSE_payouts`, 2.6). Apply it to each index and to the limit and minimum
   share of the schedule. Needs only the (index, loss) table.
2. Fit the conditional expectile of loss given the index by asymmetric least squares (Maier and Scherer, Remark 2)
   at several weights on negative against positive basis risk and compare with the linear schedule of FT3.
3. A probabilistic trigger: logistic regression of "loss year" on the index, scored with a Brier or log score next
   to the hit and miss table (Figueiredo et al. 2018; Cesarini et al. 2021, Table 7).
4. A shortfall exhibit: the probability that payout falls short of loss, as a share of the limit, by return period of
   loss (the AM Best exhibit named in 2.6).
5. Sensor spacing against storm-cell size: the ratio of distance to footprint radius, with a change in behaviour
   near 0.85 in simulation (Gao et al. 2024, published as *Geneva Papers* 51, 84-111); for index (c) compute the
   spacing of the 12 sensors against the radius of the modelled flood patches.
6. Rainfall in two conditions, a depth over an aggregation period and an area share, then a modelled index loss
   (CCRIF XSR); index (d) could be offered in a second form with an area-share condition as a sensitivity.
7. Labels: Dawid-Skene (1979) for per-source error rates; a latent spatial model for under-reporting (Agostini et
   al. 2024, which includes the September 2023 storm); documented demographic bias in 311 (Kontokosta and Hong
   2021; Boxer et al. 2025 on heating complaints); text classification of news with a stated F1 (Pabari et al. 2023:
   93.6 for BERT against 77.7 for keywords on 880 test articles) as the model for reporting Groundsource's
   accuracy. The first two are applied by the lab; the others set limits to state.
8. Regulatory framing in the write-up: back-testing on past events (IAIS 2018 paragraph 138) and disclosure of
   positive basis risk (paragraph 68); the New York wording "measured and reported by a state or federal
   government agency" (A10344, 4) as a question for a lawyer if the study were ever used for a product.

**Where the lab's approach has no published precedent found**
A search that found nothing is not proof of absence; each line says what was opened.
- Scoring a flood trigger against a label fused from noisy and crowdsourced sources by a latent-class model.
  Nearest opened: Cesarini et al. (events kept if reported by more than one source), Thomas et al. ("convergence
  of evidence", informal), Saunders et al. (agreement between indices), Agostini et al. and BayFlood (no
  insurance), Pabari et al. (news labels, no fusion model). None estimates per-source error rates.
- A share-of-sensors index (FT1c) as a trigger: none found. Cheng et al. and Tran et al. choose sensors for an area
  target and for map reconstruction, without insurance.
- A peak one-hour rainfall index for an urban cover: CCRIF uses aggregation periods of 12 to 72 hours; Wu et al.
  use 50 mm in 24 hours (p. 10); no hourly threshold found.
- One linear payout schedule applied identically to indices of different kinds: Saunders et al. use a common
  10-year threshold across five indices (so a common frequency is no longer in this list) but pay a single step;
  Hartati et al. use a linear schedule on one index per grid.
- Carrying emulator error into basis risk: urban emulators exist (Tran et al., Cheng et al.); none was found in an
  insurance calculation.
- A fractional flooded area index at urban scale: Tellman et al. (regional scale) and the New York pilot (not
  published in detail).
- Scoring a flood trigger against observed claims at urban scale: the New York pilot has not paid (THE CITY
  2024-01-26; Claims Journal 2025-03-13); Wu et al. check an aggregate loss; Thomas et al. use reported flooded
  area in 15 unions; Saunders et al. use extreme years.
- An independent audit of a modelled-footprint trigger: the pilot's own report calls the provider "not entirely an
  independent measurement"; AM Best scores independent modeller involvement; no published audit found.
- A numerical regulatory standard for trigger quality: none found. Authors' own design rules exist (Miki et al.:
  shortfall tail no worse than an indemnity contract; Hartati et al.: fixed activation and exhaustion
  probabilities) but no regulator adopts them in anything read.
- Open code for flood trigger design: CLIMADA Petals (GPL-3.0) has the machinery; the Steinmann code, the SMART
  repository (last push 2024-05-09) and the Thomas repository state no licence; Hartati's code is not yet
  deposited (p. 25).

## 6. Not verified

- Steinmann et al. (2023) full text: https://link.springer.com/article/10.1007/s10669-023-09934-x redirected to a
  login and ResearchGate returned 403. The code location was found on 2026-11-29 (section 2.6). A repository
  `dturgelnm/CLIMADA_PARAMETRIC` (no licence, push 2025-05-01) turned up in a GitHub search; I did not open it
  and do not know whether it is related.
- Tellman, Lall, Islam, Bhuyan (2022): read in the downloaded paper on 2026-11-29 (section 2.7); no longer unverified.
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
- NAIC white paper: not found. Rating-agency criteria: AM Best's 2017 methodology was found later (section 4); S&P, Fitch and Moody's not found. OpenQuake and Oasis parametric trigger
  documentation: searched, nothing found; absence in one search is not proof.
- `climateinsurance` licence: GitHub metadata reports none; the README does not state one. The four small
  repositories in 1.3 were identified from metadata and search descriptions; contents not inspected.
- Search-engine summaries produced some of the leads above; where a claim is only from a summary, the entry says
  so. All numbers in tables come from pages or PDFs opened on 2026-11-29.

**Items from the Deep Research reports not checked** (reason in section 8, table U; U7, U8 and U9 were settled by the downloaded papers, see P35-P37, P43 and P56-P58): U1, U2, U3, U4, U5, U6, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23.
Still to obtain, named in the verified-reference report and not opened: Franco (2010) on cat-in-a-box triggers, the earlier cat-in-a-grid papers by Franco et al. and Escoto et al., Giezendanner et al. (2023) behind the newer satellite index in Saunders et al.

## 7. Differences from the Deep Research reports

Where a Deep Research statement disagreed with its source or with this note, as found on 2026-11-29. IDs
refer to section 8.

1. **New York bill A10344 (C44).** The survey passes on a magazine claim that the bill "defines parametric
   products and requires trigger documentation and audit trails". The bill text at legislation.nysenate.gov
   has a definition (the event "as measured and reported by a state or federal government agency") and two
   disclosures; it has no documentation or audit-trail duty. The report itself said it found no primary text.
2. **Rating agencies (C40).** This note said no rating-agency criteria on parametric triggers were found. The
   survey's AM Best 2017 methodology exists and was read; it scores shortfall probability and independent
   modeller involvement for parametric catastrophe bonds. The note's statement is corrected in section 4.
3. **Steinmann et al. code and Petals (C34, C35).** This note could not find the code location; the survey gives
   it and it is right. The survey called the Petals licence "presumed" and left open whether `cat_bonds` is in
   release 6.2.0; GitHub reports GPL-3.0 and the module is in the v6.2.0 tag.
4. **New York report wording (C8, C10).** The survey says SAR "could not capture" urban flash floods and that
   the footprint is overlaid on "a grid of inhabited points". The report says radar "could not solely be relied
   on" and "a grid representing inhabited areas".
5. **Fremont figures (C13, C14).** The survey attributes "minimum payout of $200,000" and USD 710,000 to
   The Insurer (page not readable, HTTP 401). The same wording is in the Bloomberg text (Claims Journal,
   Floodbase repost): a payout of USD 200,000 "that could increase", and "more than $710,000, Floodbase
   estimates". "Minimum" is the survey's word.
6. **THE CITY article (C1, C2).** The survey says the article was read only through a search snippet and could
   not be fetched. It was fetched. The programme manager's quotation is not in the copy on the original site
   but is in a republication by Context.
7. **arXiv 2605.25766 (C45).** The survey describes it as a regional multi-site trigger paper using the chance
   that some sites exceed while the regional trigger does not. Its abstract is about a tail-dependence measure,
   with a basis-risk application to sea-level maxima in England; the diagnostic was not seen.
8. **EIOPA quotations (C43).** Exact, but both are from the pandemic business-interruption discussion; the
   survey gives them as general regulator views on triggers.
9. **FSI Insights 62 (C42).** The survey says respondents report on-site depth sensors for floods; the text
   searched mentions sensors in general and "real-time sensors" for automatic claims. The same text has a
   flood-pilot failure (Nagaland, footnote 35) that neither report mentions.
10. **Jakarta basis risk (C25).** The survey's trigger table lists "lower reported basis risk (18% in Jakarta)"
    as an advantage of compound triggers. The abstract reports 18% for its chosen trigger and compares it with
    no other trigger.
11. **Flags in the academic follow-up.** It marks as NEW several items this note already held before the merge
    (Saunders et al. 2025, Gao et al. 2024, Lopez and Nkameni 2507.18207, FSI Insights 62), and it describes
    Thomas et al. and Tellman et al. from abstracts and snippets; the abstract records agree with its numbers.
12. **Counts that agreed.** Saunders "21% lower uncertainty" (follow-up: from a snippet) is in the published
    abstract; the FloodNet sensor count of 87, Pabari et al.'s 39,777 articles and the Gao et al. 0.85 threshold
    agree with the sources.

Second pass (2026-11-29), after reading twelve downloaded papers and the third report ("verified
reference", V; the follow-up is A, the first survey S). IDs refer to section 8b.

13. **Tellman et al. 2022 (A, P26).** A says the satellite inundation series covers Bangladesh and the Rio Salado
    basin, MODIS era. The paper (p. 9) says Bangladesh is hydrodynamic-model output for 1975-2019 and only the
    Argentine series is MODIS (2001-2016). V is right. This note's entry in 2.6 (from the abstract) said
    "satellite-based" for both and is replaced by 2.7.
14. **Wu et al. 2023 (A, V, P44).** A reads "R2 = 0.98" as a model fit and rates the peril "High"; V says the R2
    compares modelled compensation with a benchmark of 30% of disaster losses and rates it "Medium". The paper
    (p. 12) supports V. The 50 mm in 24 hours trigger, a lead in A and V, is the authors' own choice (p. 10); the
    unit is a prefecture-level city, in a province-wide study (p. 6).
15. **Saunders et al. 2025 (A, V, P32).** Both give "21% lower uncertainty"; the abstract does (p. 1), but Table 2
    (p. 12) gives pairs that differ by about 23%. Neither report mentions that every index in the paper is
    thresholded at the same 10-year level and pays once a year (p. 10), which matters for FT2.
16. **Thomas et al. 2023 (V, P35).** "Six criteria" is right in number; four are adopted from Benami et al. and two are
    the authors' (p. 2). The statement that Sentinel-1 lacks a 15-year record is the authors' own (p. 12).
17. **Tran et al. 2026 (V, P21, P22).** "Up to 10 sensors" is the cap (p. 7); the paper concludes that two
    observation points reproduce the map (p. 10). "No field inundation observations" is true of the sensor data
    (synthetic) but the model was checked against flood evidence from internet sources at six locations (p. 7).
18. **Chen, Lu, Zhang, Zhu (V, A, P58).** V could not confirm the volume and pages; A gave 70(7):4306-4327 (2024).
    Crossref confirms A. The PDF is the advance-online version.
19. **Gao et al. (V, A, O2).** Both treat arXiv:2409.16599 as a preprint; Chen et al. 2026 (p. 3, reference list)
    and Crossref show it published in *Geneva Papers on Risk and Insurance* 51, 84-111.
20. **Reproducibility claim (V, P62).** "Only Thomas links a code repository": Lopez and Nkameni link a data
    repository, and Hartati et al. promise a deposit with no DOI yet (p. 25). Held in part.
21. **THE CITY (V, O4).** V lists the article as "read only as a search snippet"; it was fetched in full in the
    first pass (C1, C2).
22. **A and V rate "urban pluvial transfer" per paper** (High, Medium, and so on). These are judgements, not
    statements of fact, and were not scored here.

## 8. Deep Research statements checked

Verdicts: held (the source says it), held in part (the source says part of it, or says it with a limit
stated), not held. Report: S = survey, A = academic follow-up. Read 2026-11-29.

| ID | Report | Statement | Source and tag | Verdict |
|---|---|---|---|---|
| C1 | S | NYC pilot did not pay for 2023-09-29; no storm reached the level (THE CITY, 2024-01-26) | thecityreporter.nyc page, [R] | held |
| C2 | S | Quote: select neighbourhoods "just did not experience significant flooding enough to trigger the policy" | Context republication, [R]; not in the copy from the original site | held |
| C3 | S | Claims Journal 2025-03-13: policy active 2023 and 2024, "so far it has not paid out" | claimsjournal.com, [R] | held |
| C4 | S | EDF: "there are no measurements that can meet all the criteria for an ideal trigger" | EDF PDF p.15, [R] | held |
| C5 | S | EDF: 10-step trigger, USD 100,000 steps, USD 1.1 million maximum | EDF PDF p.15, [R] | held |
| C6 | S | EDF: rain gauges only at the airports and Central Park | EDF PDF p.13, [R] | held |
| C7 | S | EDF: FloodNet concerns (resilience, redundancy, no research on correlation with risk models); open questions on density and placement | EDF PDF p.13-14, [R] | held |
| C8 | S | EDF: SAR "could not capture" ephemeral urban flash floods | EDF PDF p.14, [R]: it says SAR could not "solely be relied on" and that radar capture in urban areas is difficult | held in part |
| C9 | S | EDF: ICEYE blends SAR, ground sensors (FloodNet if available) and social-media photos | EDF PDF p.14, [R] | held |
| C10 | S | EDF: footprint overlaid on a "grid of inhabited points" | EDF PDF p.14, [R]: "a grid representing inhabited areas" | held in part |
| C11 | S | EDF: formal request needed; provider paid from premium (conflict concern); methods not public | EDF PDF p.14-15, [R] | held |
| C12 | S | EDF: indemnity workaround by a claw-back clause | EDF PDF p.16, [R] | held |
| C13 | S | Fremont: 0.58 square miles contiguous flooding, 78 square miles, USD 200,000 that could increase | Claims Journal / Floodbase repost of Bloomberg, [R]; the attribution to The Insurer was not checked (HTTP 401) | held in part |
| C14 | S | Fremont: USD 710,000 estimated payout had the cover existed in 2017 | Same pages, [R]: "more than $710,000, Floodbase estimates" | held in part |
| C15 | S | Fremont: no payout reported as of March 2025 | Same pages, [R]: no rain event yet threatened to trigger a payout | held |
| C16 | A | Miki et al. 2025: 225 scenarios, 643 structures, Bayesian optimisation from a 3.0 m baseline, TVaR 0.999 constraint, EO 11.2% to 10.0%, three Swiss Re co-authors | npj Natural Hazards page, [R] | held |
| C17 | A | Cheng et al. 2026: Detroit, 1.9 km2, 2,576 nodes, surrogate trained on 200 runs, regional targets favour distant sensors, data on request | arXiv PDF, [R] | held |
| C18 | A | BayFlood: vision-language model on dashcam images plus Bayesian model with 311 counts; 100,150 people; 311 demographic bias | Nature Communications page, [R] | held |
| C19 | S | Agostini et al.: NYC 311 flood reports after Ida, also Henri and Ophelia (September 2023) | arXiv PDF, [R] | held |
| C20 | A | Pabari et al.: 39,777 articles; F1 77.7 keywords and 93.6 BERT; Spearman 0.70 | arXiv PDF, [R] (abstract says 40,000 articles) | held |
| C21 | A | Gao et al.: threshold ratio 0.85, R2 0.821 below it | arXiv PDF, [R] | held |
| C22 | S | Boonen et al.: optimal contract under CVaR is stop-loss | arXiv PDF, [R] | held |
| C23 | S | Kontokosta and Hong 2021: 311 bias, Kansas City, under- and over-reporting neighbourhoods | Crossref/Semantic Scholar abstract, [R-abs] | held |
| C24 | S | Boxer, Hong, Kontokosta, Neill 2025, Annals of Applied Statistics: reporting-bias model for 311 | Crossref abstract, [R-abs]: heating and hot-water complaints, not flooding | held |
| C25 | S | Jakarta EVT-copula: 84 observations, trigger 175 mm, 2.5 days, 120 RW, claim probability 3.5%, basis risk 18% | Crossref abstract, [R-abs] | held |
| C26 | A | Tellman et al. 2022: Beta distributions for bounded fractional flooded area, bootstrap, Bangladesh and Rio Salado | Crossref abstract, [R-abs] | held |
| C27 | A | Saunders et al. 2025: five data sets, extreme years 2004 and 2007, 21% lower uncertainty | Crossref abstract, [R-abs] | held |
| C28 | A | Thomas et al. 2023: F1 0.925, rho 0.752, R2 0.43; six requirements incl. 15-year record; code without licence | Semantic Scholar abstract [R-abs]; GitHub API; the six requirements were not seen (IEEE 418) | held in part |
| C29 | A | Cesarini et al. 2021: Dominican Republic 2000-2019, NN and SVM, better than logistic regression | NHESS page, [R] | held |
| C30 | A | Wu et al. 2023: Henan, three-tier payout, CNY figures, R2 0.98; trigger 50 mm in 24 h | Crossref abstract, [R-abs]; the 50 mm / 24 h value is not in the abstract | held in part |
| C31 | A | Chen et al. 2026 (Risks): dual-parameter cat-in-a-grid, 5-fold CV, Jamaica; three Guy Carpenter co-authors | Crossref abstract and affiliations, [R-abs] | held |
| C32 | S | Water 2026 review classifies indices into cumulative precipitation, rainfall-loss, multi-source and ML-based | Crossref abstract, [R-abs]: it describes an evolution from single hazard indicators to coupled indices; the four-way list was not seen | held in part |
| C33 | A | Rabehaja et al. 2024: trust-based multi-source framework, blockchain | Macquarie record, [R-abs] | held |
| C34 | S | Steinmann code at climada_papers/archive/202303_parametric_insurance_framework; RMSE ranking | GitHub, [R]; no licence reported | held |
| C35 | S | Petals: GPL-3.0; `cat_bonds` in release 6.2.0 (2026-06-15) | GitHub API, [R] | held |
| C36 | S | SMART: trigger design as supervised classification; GFDRR final report quotes | GitHub README, [R]: Dominican Republic, machine learning; no licence, push 2024-05-09; report PDF 403 | held in part |
| C37 | S | CCRIF XSR: area, depth and aggregation-period conditions, then a modelled Rainfall Index Loss; wet-season and localized-event endorsements | XSR 3.0 annex, [R]: first part seen; endorsements not checked | held in part |
| C38 | S | Ghana report: excess-rainfall and flood-footprint products, "blueprint", August 2024 | Allianz PDF, [R] | held |
| C39 | S | Figueiredo et al. 2018: logistic-regression probabilistic trigger, Jamaican rainfall flooding | Author PDF, [R] (abstract) | held |
| C40 | S | AM Best 2017: shortfall exhibit for parametric cat bonds; lowest score if analysis wholly by the sponsor | AM Best PDF, [R] | held |
| C41 | S | IAIS 2018: positive basis risk response "less clear"; back-test illustration | IAIS PDF paragraphs 68 and 138, [R] | held |
| C42 | S | FSI-IAIS 62: payout structures fixed, proportional, incremental; depth sensors for flood among respondents | IAIS PDF, [R]: first part found; depth sensors for flood not found | held in part |
| C43 | S | EIOPA staff paper: "the simpler the parametric trigger..."; triggers "both objective ... and relevant" | EIOPA PDF paragraphs 40 and 119, [R]: quotations exact; both concern pandemic business interruption | held in part |
| C44 | S | New York A10344 (signed December 2024) defines parametric products and requires trigger documentation and audit trails | Bill text, [R]: a definition and two disclosures; no documentation or audit-trail duty in the text read | not held |
| C45 | S | arXiv 2605.25766: regional multi-site trigger, "some sites exceed while the regional trigger does not" as a severe basis-risk diagnostic | arXiv record, [R-abs]: a tail-dependence paper with a basis-risk application to sea-level maxima in England; the diagnostic was not seen | held in part |
| C46 | S | Farahmand et al.: urban flood nowcasting, Scientific Reports 2023, arXiv 2111.08450 | Semantic Scholar and arXiv records, [R-abs] | held |
| C47 | S | FloodNet: 87 sensors installed; accuracy within millimetres; 74% of non-flood events are blips | Crossref abstract, [R-abs]: 87 sensors only; the other two figures not seen (Wiley 403) | held in part |
| C48 | S | Kuzin and Isupova (arXiv 2111.03693): Bayesian classifier combination for crowdsourced damage labels | arXiv record, [R-abs]: aggregation of inconsistent marks; no named method in the abstract | held in part |
| C49 | S | Maier and Scherer: conditional expectile of the loss with weight on negative basis risk | arXiv PDF, [R] | held |
| C50 | A | Wharton proof-of-concept report: aggregator model, basis risk as an equity issue | Wharton PDF, [R] (table of contents and basis-risk passage) | held |
| C51 | A | Hartati et al. 2026 (EGUsphere): grid-based earthquake pricing, under review at NHESS, CC BY | EGUsphere page, [R] (abstract) | held |
| C52 | S | Huang and Ma 2026: three-tier contract, CVaR 0.9, explicit premium cap | arXiv record, [R-abs]: CVaR at 0.90 seen; premium cap not in the abstract | held in part |
| C53 | A | Lopez and Nkameni (two papers) and Lopez and Thomas: hybrid heavy-tail cover; demand and solvency constraints; large claims | arXiv records, [R-abs] | held |
| C54 | A | Ansell and Dalla Valle: vine copula for social-media and flood data | arXiv record, [R-abs] | held |
| C55 | S | Pleterski 2025: pilots with verifiable public triggers, version-controlled calculations, pre-tested basis-risk disclosure | Crossref abstract, [R-abs] | held |

Counts: 55 checked; 39 held, 15 held in part, 1 not held.

Not checked or not opened, **[DR]**: 23 statements.

| ID | Report | Statement | Reason |
|---|---|---|---|
| U1 | S | Marketplace 2024-10-23: "no qualifying storm since the pilot began" | HTTP 403 |
| U2 | S | The Insurer 2025-03-12 on Fremont | HTTP 401 (the same figures were read in the Bloomberg text) |
| U3 | S | Floodbase AGU 2022: CNN on 20+ years of MODIS, thresholds set to pay at the desired frequency | ADS page returns no text |
| U4 | S | Cloud to Street AGU 2021: F1 0.78 +/- 0.068, Louisiana zip codes | ADS page returns no text |
| U5 | S | AGU 2017 Bangladesh and Thailand: stepwise and logistic regression, multiple triggers reduce basis risk | ADS page returns no text |
| U6 | S | SMART final report text ("ad-hoc parametric trigger rules") | gfdrr.org HTTP 403 |
| U7 | A | Thomas et al.: six requirements, 15-year record | resolved in the second pass (settled by P35, P37) |
| U8 | A | Wu et al.: trigger 50 mm in 24 h | resolved in the second pass (settled by P43) |
| U9 | A | Chen, Lu, Zhang, Zhu 2024 (Management Science): neural-network index insurance, Illinois | resolved in the second pass (settled by P56-P57) |
| U10 | A | Louaas and Picard 2026: dependent basis risk, conditional deductible | no abstract in Crossref; paywall |
| U11 | S | Zhang et al. NAAJ 2026; Springer review chapter; hybrid ML hurricane losses (Algorithms 2026); Bayesian NN (arXiv 2209.05307) contents | not opened (Bayesian NN and federated-learning papers seen as arXiv titles only) |
| U12 | S | Signing of A10344 in December 2024; EIOPA Opinion of November 2024 (Captive Insurance Times) | signing seen only in search results; the other claim not searched |
| U13 | A | ECLAC Caribbean framework (September 2026) | not fetched |
| U14 | A | Tran et al. 2026, Journal of Hydrology 674:135520 | not fetched |
| U15 | S | FloodFlash blog (30-40 cm depth uncertainty); Isleton USD 2.5 million cover | not opened |
| U16 | S | blits.ai claim about an Italian cover paying in 2025 | not opened (the Deep Research report itself rates it low quality) |
| U17 | S | New York Fed description of the pilot; grant sizes in Marketplace and the EDF logic model | not opened |
| U18 | S | Barrieu, Braun, Makariou 2024; Verisk; CETEx report on calculation agents | not opened |
| U19 | S | marc272 repository pull-request claims about Petals | not opened (the report calls them low authority) |
| U20 | S | Akhtar et al. 2024; Communications Earth and Environment 2026 (remote and social sensing) | not opened |
| U21 | S | EIOPA CLIMADA-App June 2026; Africa RiskView, WIIET, NGDI licences | not opened |
| U22 | S | Steinmann paper text: design, temporal, spatial basis risk; RMSE preferred to hit-or-miss | Springer login; ResearchGate 403 |
| U23 | A | Steinmann-lineage items marked "covered earlier" (Figueiredo beyond its abstract, SPEED, Allianz/EDF) beyond what is in section 2.6 | not re-read |

## 8b. Statements checked against the downloaded papers (second pass)

Report: N this note, S survey, A academic follow-up, V verified-reference report. Pages are the PDF's. The verdict
is on the statement as the report made it. C28 and C30 of section 8 are superseded by P35 to P38 and P43 to P46 and are
not counted twice in the totals.

| ID | Report | Statement | Source and tag | Verdict |
|---|---|---|---|---|
| P1 | A V | Miki: 225 scenarios, 643 structures at Sendai Port | read in the downloaded paper (p. 3) | held |
| P2 | A V | Miki: threshold and payout per structure by Bayesian optimisation from a 3.0 m baseline | read in the downloaded paper (p. 3, 12) | held |
| P3 | A V | Miki: negative basis risk = TVaR 0.999 of shortfall, positive = expected overpayment; minimise EO subject to TVaR no worse than indemnity (10% deductible, 50% limit) | read in the downloaded paper (p. 3, 12; Eqs. 20-21) | held |
| P4 | N A V | Miki: one structure EO 11.2% to 10.0%, TVaR 43.5% | read in the downloaded paper (p. 3-4) | held |
| P5 | V | Miki: expected overpayment falls 60.9% on average | read in the downloaded paper (p. 4, 6): mean EO 12.0% to 5.0%; 60.9% is the average of per-structure reductions | held |
| P6 | V | Miki: premium a linear proxy on expected loss | read in the downloaded paper (p. 12; Eq. 18) | held |
| P7 | V | Miki: modelled losses only; aleatoric terms assumed spatially independent | read in the downloaded paper (p. 7) | held |
| P8 | V | Miki: no code; fragility data public | read in the downloaded paper (p. 12) | held |
| P9 | A V | Miki: three authors at a reinsurer's branch; no competing interests declared | read in the downloaded paper (p. 1, 14) | held |
| P10 | A | Miki: tide-gauge height, offshore wave gauge and on-land inundation depth compared as indices | read in the downloaded paper (p. 5-6) | held |
| P11 | N A V | Cheng: Warren, Detroit, 1.9 km2, August 2014, 2,576 candidates, surrogate trained on 200 runs (5 x 256) | read in the downloaded paper (p. 2-3, 21) | held |
| P12 | A | Cheng: observation error normal with 0.05 m | read in the downloaded paper (p. 5) | held |
| P13 | N A V | Cheng: point targets favour nearby sensors, regional average and maximum targets can favour distant ones | read in the downloaded paper (p. 1, 13) | held |
| P14 | V | Cheng: limits one event, one sensor, six uncertain parameters, rainfall fixed | read in the downloaded paper (p. 17) | held |
| P15 | A | Cheng: surrogate error of order 10^-2 m, checked at displayed times only | read in the downloaded paper (p. 21) | held |
| P16 | A V | Cheng: data on request, code not stated | read in the downloaded paper (p. 17) | held |
| P17 | N V | Cheng and Tran: no insurance content; no payout-statistic target | read in the downloaded paper (whole text searched for "insurance": no hit) | held |
| P18 | V | Tran: 200 stochastic rainfall scenarios through tRIBS-Urban; vision-transformer surrogate | read in the downloaded paper (p. 1, 7-9) | held |
| P19 | V | Tran: 1.9 km2 Warren, radar rainfall, 36 gauges, 0.6 m lidar | read in the downloaded paper (p. 7) | held |
| P20 | V | Tran: error about 0.15 m at 1-12 h lead times | read in the downloaded paper (p. 1, 16): RMSE and AE about 0.15 m, KGE above 0.75 | held |
| P21 | V | Tran: places up to 10 sensors to reconstruct the map | read in the downloaded paper (p. 7, 10): maximum 10; two expansion modes, two observation points, judged sufficient | held in part |
| P22 | V | Tran: synthetic study with no field inundation observations | read in the downloaded paper (p. 7, 16): sensor data are synthetic; the model was checked against internet-sourced flood evidence at six locations | held in part |
| P23 | V | Tran: rainfall forecasts assumed known | read in the downloaded paper (p. 7-8) | held |
| P24 | V A | Tellman: 2- and 4-parameter Beta on annual maximum fractional flooded area, bootstrap, premium with an uncertainty term | read in the downloaded paper (p. 1, 5-8) | held |
| P25 | V | Tellman: Bangladesh series is hydrodynamic model output 1975-2019; only Rio Salado is MODIS (2001-2016) | read in the downloaded paper (p. 9-10) | held |
| P26 | A | Tellman: satellite inundation time series for both regions | read in the downloaded paper (p. 9): Bangladesh is model output (FFWC MIKE 11) | not held |
| P27 | V | Tellman: data on HydroShare; R packages named, no repository | read in the downloaded paper (p. 8, 17) | held |
| P28 | V | Tellman: limit is non-stationarity; no loss-based metric | read in the downloaded paper (p. 17; Table 1 p. 9 shows damage by flooded fraction) | held |
| P29 | V A | Saunders: five data sets, 20 seasons 2004-2023, national and eight divisions | read in the downloaded paper (p. 1, 4-5) | held |
| P30 | V A | Saunders: river height and satellite indices paid in 2004 and 2007, rainfall in one | read in the downloaded paper (p. 12; Table 2) | held |
| P31 | V | Saunders: agreement measured by the Jaccard coefficient | read in the downloaded paper (p. 11; Eqs. 5-6) | held |
| P32 | V A | Saunders: newer satellite index about a week earlier and 21% lower uncertainty | read in the downloaded paper (p. 1, 12): abstract says 21%; Table 2 pairs 0.20/0.26 and 0.17/0.22 differ by about 23% | held in part |
| P33 | V | Saunders: validated against extreme years, not household losses | read in the downloaded paper (p. 4, 19) | held |
| P34 | V | Saunders: bootstrap uncertainty adopted from Tellman; data on CyVerse | read in the downloaded paper (p. 10; reference list p. 23) | held |
| P35 | V A | Thomas: six criteria including a record of at least 15 years | read in the downloaded paper (p. 2-3): four from Benami et al., two added by the authors | held in part |
| P36 | V A | Thomas: F1 0.925, rho 0.752, R2 0.43 against damage data from 15 unions | read in the downloaded paper (p. 1, 11): p = 0.01, RMSE 0.10 | held |
| P37 | V A | Thomas: Sentinel-1 record too short to price from | read in the downloaded paper (p. 12): sufficient frequency only from 2017 | held |
| P38 | V A | Thomas: code on GitHub, no licence file | read in the downloaded paper (p. 13): the repository is named; the licence status is from the GitHub API | held |
| P39 | V | Thomas: radar struggles with shallow, short-lived urban ponding | read in the downloaded paper (p. 13): results "may not be suitable for dense urban floods, flash floods" | held |
| P40 | V | Cesarini: flood F1 0.57 (NN), 0.55 (SVM), 0.43 (logistic regression) | read in the downloaded paper (p. 16; Table 7) | held |
| P41 | V | Cesarini: events kept only if reported by more than one source | read in the downloaded paper (p. 12) | held |
| P42 | V A | Cesarini: six rainfall data sets plus soil moisture, Dominican Republic 2000-2019; ML beats logistic regression | read in the downloaded paper (p. 1, 4, 12) | held |
| P43 | V | Wu: trigger 50 mm in 24 h | read in the downloaded paper (p. 10) | held |
| P44 | V A | Wu: R2 = 0.98 | read in the downloaded paper (p. 12): modelled compensation against a benchmark of 30% of losses; A called it a model fit | held in part |
| P45 | V | Wu: MODIS MOD09A1, 116 stations, province scale across prefecture-level cities | read in the downloaded paper (p. 3-4, 6) | held |
| P46 | V | Wu: one water-extraction method; premium expectations not considered; no pricing | read in the downloaded paper (p. 14) | held |
| P47 | V | Chen et al. (Risks): 10,000 years, 143,490 events, 1.9% positive loss | read in the downloaded paper (p. 7) | held |
| P48 | V A | Chen et al. (Risks): R2, RMSE, MAE under 5-fold cross-validation; six historical storms, models overestimate | read in the downloaded paper (p. 4-7, 14) | held |
| P49 | A | Chen et al. (Risks): radius of maximum wind helps, central pressure adds little, multivariable falls below baseline when binned | read in the downloaded paper (p. 10-12): test R2 0.574 against 0.545 | held |
| P50 | V | Chen et al. (Risks): models on request, catalogue proprietary, three Guy Carpenter authors; cites Steinmann, Miki, Gao | read in the downloaded paper (p. 3, 16) | held |
| P51 | V | Hartati: linear between pA = 0.10 and pX = 0.02, cap at the 95th-percentile loss | read in the downloaded paper (p. 8) | held |
| P52 | V | Hartati: five-part basis-risk vector | read in the downloaded paper (p. 9) | held |
| P53 | V A | Hartati: USGS 1925-2025, 84,774 events, 623 grids, N = 20,000, loading ratio 5.87-6.13 | read in the downloaded paper (p. 1, 15) | held |
| P54 | V A | Hartati: not backtested | read in the downloaded paper (p. 17) | held |
| P55 | V | Hartati: Python and two Colab notebooks, Zenodo deposit pending, OpenQuake 3.18.0, no software licence | read in the downloaded paper (p. 25) | held |
| P56 | V | Chen, Lu, Zhang, Zhu: network 64-64-16, utility +14.35% in the test sample | read in the downloaded paper (p. 3) | held |
| P57 | V | Chen, Lu, Zhang, Zhu: 84 counties x 94 years = 7,869 county-years; 72 weather indices; data files in the supplement | read in the downloaded paper (p. 1, 7) | held |
| P58 | V A | Chen, Lu, Zhang, Zhu: volume and pages 70(7):4306-4327 | the PDF is the advance-online version (28 August 2023); Crossref gives 70(7), 4306-4327, July 2024 [R-abs]: A right, V's doubt settled | held |
| P59 | V | Lopez and Nkameni 2507.18240: cyber business interruption, exponential utility, ruin bound, hybrid product | read in the downloaded paper (p. 1-2, 15) | held |
| P60 | V | Lopez and Nkameni: 10,000 synthetic claims on GitHub; cites Cesarini and Chen et al. | read in the downloaded paper (p. 1-2, 15) | held |
| P61 | V | Saunders adopts Tellman's bootstrap; Lopez cites Cesarini; Chen cites Steinmann, Miki, Gao (cross-links) | read in the downloaded papers (as P34, P50, P60) | held |
| P62 | V | Of the twelve papers only Thomas links a code repository | read in the downloaded papers: Lopez links a data repository, Hartati's code deposit is not yet assigned (p. 25) | held in part |

Counts: 62 statements; 55 held, 6 held in part, 1 not held.

Other statements of the verified-reference report, opened at their own sources:

| ID | Report | Statement | Source and tag | Verdict |
|---|---|---|---|---|
| O1 | V | Louaas and Picard 2026, Geneva Risk and Insurance Review 51:173-200 | Crossref record [R-abs] | held |
| O2 | V | Gao, Yang and Liu is an arXiv preprint (abstract only) | Crossref: published as Geneva Papers on Risk and Insurance 51, 84-111 (online 2025-08-19), DOI 10.1057/s41288-025-00360-5; the status is out of date | held in part |

Counts: 2 statements; 1 held, 1 held in part.

## 9. Reading list for Yuri

The twelve downloaded papers are listed first, then four others from the earlier pass. "Sections read" gives the
parts read for this note (abstract, methods, results, limits unless stated); none of the supplementary files was
available. Only Miki et al. were read through the whole main text. `local/papers/` held these 12 PDFs when
checked for the second pass.

| # | Paper | Why for F8 | How far read |
|---|---|---|---|
| 1 | Miki et al. (2025), tsunami basis-risk optimisation, *npj Natural Hazards* | Overpayment against tail shortfall with a reference contract; index at the asset against far away; "and" rule on two indices | Main text read in full (p. 1-12); supplement not available |
| 2 | Saunders et al. (2025), sensitivity to data choice, *Earth's Future* | Common 10-year threshold across five indices of different kinds; Jaccard agreement; bootstrap price of uncertainty | Sections read: abstract, 3.2-3.3, 4.1, Table 2, 5.2 |
| 3 | Hartati et al. (2026), grid-based earthquake pricing, EGUsphere | Five basis-risk measures on loss minus payout; linear schedule at fixed probabilities; honest "not backtested" | Sections read: abstract, contract, basis-risk module, results, validation limits, availability |
| 4 | Tellman et al. (2022), fractional flooded area, *Earth's Future* | The published analogue of an area-share index; Beta fit and price of sampling uncertainty | Sections read: abstract, introduction, 1.1, 2.1-2.3, data, limits |
| 5 | Cesarini et al. (2021), machine learning for index insurance, *NHESS* | Trigger as classifier; PR curve against ROC at 35 : 1; "more than one source" label rule | Sections read: abstract, 2.4, flood results, Table 7 |
| 6 | Chen et al. (2026), dual-parameter cat-in-a-grid, *Risks* | Second index parameter by cross-validation; positive loss in 1.9% of events | Sections read: abstract, data, cross-validation design, results, limits |
| 7 | Thomas et al. (2023), assessing remote-sensing algorithms, *IEEE JSTARS* | Criteria and metrics for an index against imperfect references; stated limits for urban floods | Sections read: abstract, criteria, validation methods, results, limits |
| 8 | Cheng et al. (2026), sensor placement by Bayesian design (Detroit), arXiv | Which sensors matter depends on the target quantity; urban surrogate | Sections read: abstract, introduction, 4.3.2, discussion; the information-gain estimators were not studied |
| 9 | Tran et al. (2026), inundation monitoring and forecasting, *J. Hydrology* | Urban 2D-model emulator with stated accuracy; two observation points | Sections read: abstract, case study, sensor placement, results, limits |
| 10 | Wu et al. (2023), Henan rainstorm, *Sustainability* | The only urban rainfall-triggered design with tiers; shows what "validation" means there | Sections read: abstract, trigger and tiers, validation, limits |
| 11 | Chen, Lu, Zhang, Zhu (2023), neural-network index insurance, *Management Science* | Learned payout approaches an indemnity contract with a deductible; needs a loss panel and utility | Sections read: abstract, introduction, data; model sections not read |
| 12 | Lopez and Nkameni (2026), index insurance under demand and solvency, arXiv | Low: cyber, demand and solvency | Sections read: abstract, introduction, data example |
| 13 | EDF (2023), Harnessing risk transfer (the New York pilot) | The only first-hand account of an urban pluvial trigger | Pages 9-16 read |
| 14 | Steinmann et al. (2023) code and paper | Selection rule by RMSE of payout against loss | Code read; paper not opened |
| 15 | Maier and Scherer (2025), expectiles | Payout schedule from the (index, loss) table | Abstract and Remark 2 |
| 16 | Agostini, Pierson, Garg (2024), under-reporting in 311 | "No report" is not "no event"; includes 2023-09-29 | Abstract and storm passages |
