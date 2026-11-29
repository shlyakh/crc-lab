# Parametric (index-based) insurance: prior art for the flood triggers

**Status: web-sourced; unverified until checked by a second reader.**

Research note, read on 2026-11-29 (before F8). Purpose: record what already exists for the flood trigger work
in `docs/flood/requirements.md` FT1-FT8, so the lab does not reinvent it and uses the established names.
Every item below was opened on 2026-11-29 unless it is listed in section 6 ("Not verified").
**Merge of 2026-11-29 (later the same day):** two Claude Deep Research reports (`deep-research/`, kept as
received) were checked against their sources and merged: new entries are in sections 2.6, 3 and 4 with
the tags defined in 2.6, differences in section 7, the statements checked in section 8, a reading list in
section 9. Of 55 Deep Research statements checked at the source, 39 held, 15 held in part and 1 did not
hold; a further 23 statements could not be checked or were not opened (section 8, U1-U23). The reports are
leads, not sources: a statement counts only where it carries a tag **[R]** or **[R-abs]** here. `local/papers/` was
empty at the start and at the end, so no entry carries the tag "read in the downloaded paper". Where a page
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
(Crossref or Semantic Scholar record of the abstract, publisher page closed); **[D]** read in a downloaded
paper (none yet: `local/papers/` was empty); **[DR]** reported by Deep Research, not checked (reason given).
Full texts were fetched with a command-line client and searched for the passages named; none was read end
to end except where the entry says so.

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
- Miki, Chua, Suppasri, Cheng, Iwasaki, Shinozuka, Ogawa, Imamura (2025). A proposed approach towards
  minimizing basis risk in tsunami parametric insurance scheme. *npj Natural Hazards* 2:67.
  https://www.nature.com/articles/s44304-025-00127-x **[R]** (full text). Tsunami, Sendai Port; 225 scenarios;
  643 structures; threshold and payout of each structure optimised by Bayesian optimisation from a 3.0 m
  tsunami-height baseline; negative basis risk measured as TVaR at 0.999 of the shortfall, positive basis
  risk as expected overpayment (EO); the objective is to reduce EO while TVaR(0.999) stays at or below the
  value under an indemnity contract (43.5% of replacement cost for the structure shown); for that structure
  EO fell from 11.2% to 10.0%. Funded by a reinsurer; three authors are at its Japan branch (Acknowledgements
  and affiliations). The text calls the study "a starting point". Data availability points to a fragility
  dataset; no code link was found in the passages read.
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
- Cesarini, Figueiredo, Monteleone, Martina (2021), *NHESS* 21, 2379-2405, https://nhess.copernicus.org/articles/21/2379/2021/
  **[R]** (page text; abstract and introduction read): neural network and support vector machine trigger
  classifiers, Dominican Republic 2000-2019, rainfall and soil moisture; the abstract says they improved
  strongly on logistic regression.
- Tellman, Lall, Islam, Bhuyan (2022), *Earth's Future* 10(3), DOI 10.1029/2021EF002418 **[R-abs]**: the
  index is satellite fractional flooded area, bounded on 0 to 1; 2- and 4-parameter Beta distributions
  replace the GEV for return periods, with bootstrap uncertainty, in Bangladesh and the Rio Salado basin;
  pricing accounts for small-sample uncertainty. This moves the item out of section 6 (the abstract only).
- Saunders et al. (2025), *Earth's Future* 13(9), DOI 10.1029/2025EF005966 **[R-abs]**: the abstract
  states that the state-of-the-art satellite index activated on average one week earlier and with 21% lower
  uncertainty than the one used in practice, and proposes using the divergence of evidence among data
  sets to find where confidence in payouts is low.
- Thomas et al. (2023), *IEEE JSTARS* 16, 2589-2604, DOI 10.1109/JSTARS.2023.3244098 **[R-abs]**: criteria
  for judging a flood index: spatial accuracy against high-resolution imagery (F1), temporal consistency
  against river levels (Spearman rho), correlation with government damage data (R2); adapted Sentinel-1
  series F1 0.925, rho 0.752, R2 0.43. Code: https://github.com/mitchellthomas1/S1-Flood-Bangladesh, no
  licence reported by GitHub (push 2022-12-05).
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
- Chen, Escoto, Guidotti, Franco, Juan, Lemke-Verderame (2026), *Risks* 14(9):196, DOI
  10.3390/risks14090196 **[R-abs]**: dual-parameter "cat-in-a-grid" triggers (wind speed plus radius of maximum
  wind or central pressure) tested by 5-fold cross-validation on a Jamaican stochastic catalogue; three authors
  are at a reinsurance broker (Crossref affiliations).
- Hartati, Effendie, Susyanto, Suryanto (2026), EGUsphere egusphere-2026-2681 **[R]** (preprint page, posted
  2026-08-24, under review for NHESS, CC BY 4.0): grid-based earthquake pricing in which a basis-risk vector
  feeds back into the contract before the premium is set. Abstract only; earthquake.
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
- Wu, Zheng, Chen, Huang, Hu, Duan (2023), *Sustainability* 15(15):11639, DOI 10.3390/su151511639
  **[R-abs]**: 2021 Henan rainstorm; water extent from NDWI, pixel-based loss model, rainfall-triggered
  three-tier compensation; modelled loss CNY 110.20 billion "consistent with the official data (accuracy at
  least 90%)", R2 = 0.98. It checks aggregate loss, not the trigger against claims.
- CCRIF XSR 3.0 annex, https://www.ccrif.org/sites/default/files/riskprofiles/XSR3.0_Annex1_r1.pdf **[R]**
  (pp. 1-4 of the text): a "Covered Area Rainfall Event" needs an aggregation period (12 and 24 hours in the
  Caribbean example), a rainfall depth (example 40 mm in 12 hours) and an area threshold (example 15% of all
  1 km exposure cells above the intensity); a modelled "Rainfall Index Loss" is then computed per cell and
  compared with the attachment point. The closest published precedent to an area-share rainfall trigger.
- Allianz and partners (August 2024), Ghana parametric flood solution technical report, PDF **[R]**
  (summary): two products designed, an excess-rainfall one and a "flood footprint" one from satellite radar;
  the team recommends the footprint product; "a blueprint for the design and operation of parametric urban
  flooding insurance".
- Cheng, Tran, Dong, Whitaker, Bergt, Ziker, Ivanov, Huan (2026), arXiv:2608.21182 **[R]** (PDF text): single-
  sensor placement by expected information gain on a tRIBS-Urban model of a 1.9 km2 domain in Detroit
  (11-12 August 2014), 2,576 candidate nodes, neural-network surrogate trained on 200 simulations
  (root-mean-square error "of order 10^-2 m" at two displayed times), observation error 0.05 m. Result:
  point-depth targets favour nearby sensors, regional-average and regional-maximum targets can favour
  distant ones. No insurance stage; data on request.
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

Each line names the source and its tag. A search that found nothing is not proof that nothing exists: the
searches were a few queries each, by this agent and by the two Deep Research runs, in English, on the open web.

**Established terms to use**
- "Parameter or index", "trigger" (the threshold), "payout structure" (FSI Table 1). The lab's four indices are
  indices; thresholds at about once in ten years are triggers; the schedule is the payout structure.
- "Positive" and "negative basis risk" (Milliman; IAIS 2018 paragraph 68 says "adverse" and "positive"). "Modelled
  basis risk" for payout minus modelled damage over a synthetic event set (CLIMADA code, 2.6).
- "Shortfall" (payout below the modelled loss) and "expected overpayment" (Miki et al. 2025; AM Best 2017).
- "Attachment point" and "exhaustion point" for the minimum and maximum of a linear schedule (CLIMADA tutorial).
- "Retrospective testing" or "back-testing" on past events (Milliman; IAIS 2018 paragraph 138 describes testing
  "how the product would have performed based on actual past experience").
- "Probability of catastrophic basis risk" and "catastrophic performance ratio" (Morsink et al. 2016);
  "threat score, probability of detection, false alarm ratio" (`climateinsurance`).
- "Aggregation period", "rainfall depth" and "area threshold" for a rainfall trigger that needs a share of
  cells above an intensity (CCRIF XSR); "return-period level" (NatPar; the F8 design note's own convention).
- "Cat-in-a-box" and "cat-in-a-grid" for triggers on a hazard measured inside a box or grid cell (Chen et
  al. 2026 abstract); the lab's study-area indices are of the box kind.
- "Independent peril modeller" and "calculation agent" for who computes the index (AM Best 2017; EDF 2023
  p. 15 on a footprint provider paid from the premium).

**Methods the lab could adopt, with the source**
1. Rank payout options by the root of the mean squared difference between payout and loss per year, with
   year weights (Steinmann et al. code, `RMSE_payouts`, 2.6). Apply it to each index and to the schedule's
   limit and minimum share. Needs only the (index, loss) table per synthetic year.
2. Fit the conditional expectile of loss given the index by asymmetric least squares (Maier and Scherer,
   Remark 2) at several weights on negative versus positive basis risk, and compare with the fixed linear
   schedule of FT3. Output: how far the lab's schedule is from the expectile-optimal one for each index.
3. Report expected overpayment and the tail value-at-risk of the shortfall, and constrain the second by a
   reference contract (Miki et al.): minimise expected overpayment subject to shortfall tail risk no worse
   than an indemnity-type contract. With about 1,000 weighted years, TVaR at 0.999 rests on a handful of years;
   a lower level would need to be chosen and stated (the lab's inference, not the paper's).
4. A probabilistic trigger: logistic regression of "loss year" on the index, scored with a Brier or log score
   next to the hit and miss table (Figueiredo et al. 2018; classifier triggers in Cesarini et al. 2021).
5. Compare triggers from different data by the years each one pays and by timing, and use disagreement as a
   diagnostic (Saunders et al. 2025: "divergence of evidence"). For the four lab indices: overlap of paid
   years (Jaccard) and a list of years where only one pays.
6. For bounded share indices (a) and (c), a Beta fit with bootstrap for the return-period level, and carry the
   uncertainty of the attachment into the premium (Tellman et al. 2022, abstract). The lab's empirical weighted
   level plus the stratified bootstrap of F6 does the same job without a parametric form; the Beta is a check.
7. Sensor spacing against storm-cell size: the ratio of distance to footprint radius, with a change in
   behaviour near 0.85 in simulation (Gao et al. 2024). For index (c), the ratio of the spacing of the 12
   study-area sensors to the radius of the modelled flood patches can be computed from the lab's own maps.
8. Choose which sensors to count by the quantity the payout depends on: for a regional-average target the
   best sites differ from the best sites for a point target (Cheng et al. 2026). With the F9 emulator as the
   surrogate, "share of sensors above depth" could be compared with "area share above depth" as targets.
9. A shortfall exhibit: the probability that payout falls short of loss, as a share of the limit, tabulated
   by return period of loss (AM Best exhibit named in 2.6). Cheap to produce from the same table.
10. Rainfall conditions in two parts, a depth over an aggregation period and an area share, then a modelled
   index loss (CCRIF XSR); index (d) could be offered in a second form with an area-share condition, using
   AORC pixels, as a sensitivity.
11. Labels: Dawid-Skene (1979) for per-source error rates; a latent spatial model for under-reporting
   (Agostini et al. 2024, on New York 311 data including Ophelia, September 2023); documented demographic bias
   in 311 (Kontokosta and Hong 2021; Boxer et al. 2025 on heating complaints); text classification of news
   with a stated test F1 (Pabari et al. 2023, 93.6 for BERT against 77.7 for keywords on 880 test articles) as
   the model for reporting Groundsource's accuracy; aggregation of inconsistent volunteer marks (Kuzin and
   Isupova 2021). The first two are applied by the lab to flood-day labels; the others are context for the
   limits to state.
12. Regulatory framing in the write-up: the claim that a trigger was tested against past events (IAIS 2018
   paragraph 138) and the disclosure of positive basis risk (paragraph 68); the New York statutory wording
   "measured and reported by a state or federal government agency" (A10344, 4) as a question to put to a
   lawyer if the study is ever used for a product, not a finding.

**Where the lab's approach has no published precedent found**
A search that found nothing is not proof of absence; each line says what was opened.
- Scoring a flood trigger against a label fused from noisy and crowdsourced sources by a latent-class model.
  The note, and both Deep Research reports, found none; the closest opened are Agostini et al. (latent
  spatial under-reporting, no insurance), BayFlood (labels from images plus a Bayesian model, no insurance),
  Pabari et al. (news labels for satellite index insurance, no fusion model) and Thomas et al. (scores an index
  against government damage data and river levels, informally "convergence of evidence").
- A share-of-sensors index (FT1c) as a trigger: none found. Closest: Cheng et al. on which sensors to
  place for an area target, and Gao et al. on spacing.
- A peak one-hour rainfall index for an urban cover: CCRIF uses aggregation periods of 12 to 72 hours in its
  annex; the Henan paper's rainfall trigger value is only reported by Deep Research (U8); no urban cover with
  an hourly threshold was found.
- A common return period for thresholds across different indices, followed by one payout schedule for all:
  none found.
- A depth-model emulator whose error is carried through to basis risk: Cheng et al. use a neural surrogate for
  sensor choice and report its error at two times only; no insurance paper was found that does it.
- Scoring a flood trigger against observed claims at urban scale: the New York pilot has not paid (THE CITY
  2024-01-26; Claims Journal 2025-03-13) and its footprint share and thresholds are not public; the Henan and
  Jakarta papers check aggregate loss or a small event record.
- Precedent for the modelled-footprint trigger as an independent measure: the pilot's own report calls the
  footprint provider "not entirely an independent measurement"; AM Best scores independent modeller
  involvement; no published audit of such a trigger was found.
- A numerical regulatory standard for trigger quality: none found (FSI; IAIS 2018; EIOPA; A10344 text). The
  earlier "none" for rating agencies is withdrawn for AM Best (cat bonds).
- Open code for flood trigger design: CLIMADA Petals (GPL-3.0) has the payout and subarea machinery, with
  tropical-cyclone and earthquake examples; the Steinmann code has no licence stated; the SMART repository
  (Dominican Republic case, per its README) reports no licence and was last pushed 2024-05-09.

## 6. Not verified

- Steinmann et al. (2023) full text: https://link.springer.com/article/10.1007/s10669-023-09934-x redirected to a
  login and ResearchGate returned 403. The code location was found on 2026-11-29 (section 2.6). A repository
  `dturgelnm/CLIMADA_PARAMETRIC` (no licence, push 2025-05-01) turned up in a GitHub search; I did not open it
  and do not know whether it is related.
- Tellman, Lall, Islam, Bhuyan (2022), *Earth's Future* 10(3), DOI 10.1029/2021EF002418: the abstract was read
  on 2026-11-29 through Crossref (section 2.6); the full text (Wiley, Arizona, DOAJ, `essopenarchive.org`)
  returned 403.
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

**Items from the Deep Research reports not checked** (reason in section 8, table U): U1, U2, U3, U4, U5, U6, U7, U8, U9, U10, U11, U12, U13, U14, U15, U16, U17, U18, U19, U20, U21, U22, U23.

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
| U7 | A | Thomas et al.: six requirements, 15-year record | IEEE full text HTTP 418 |
| U8 | A | Wu et al.: trigger 50 mm in 24 h | MDPI HTTP 403 |
| U9 | A | Chen, Lu, Zhang, Zhu 2024 (Management Science): neural-network index insurance, Illinois | not opened |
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

## 9. Reading list for Yuri

"Opened" means the text was fetched and searched for the passages named, not read end to end, unless it says
"abstract only". `local/papers/` held no PDFs when this was written (checked at the start and the end).

| # | Paper | Why | How far read |
|---|---|---|---|
| 1 | EDF (2023), Harnessing risk transfer: the New York pilot report | The only first-hand account of an urban pluvial trigger and why single sources were rejected | Opened; printed pages 9-16 read |
| 2 | Steinmann et al. (2023), generalized framework, CLIMADA (code in `climada_papers`) | The selection rule (RMSE of payout against loss) the lab can reuse as is | Code read; paper not opened (login) |
| 3 | Maier and Scherer (2025), expectiles as basis-risk-optimal payments | A way to derive the payout schedule from the (index, loss) table, to compare with FT3 | Opened; abstract and Remark 2 read |
| 4 | Miki et al. (2025), tsunami basis-risk optimisation, *npj Natural Hazards* | Overpayment against tail shortfall with a reference contract; inundation-depth indices | Opened; method and results passages read |
| 5 | Saunders et al. (2025), sensitivity to data choice | Comparing several data sets for one trigger, timing and disagreement | Abstract only |
| 6 | Cheng et al. (2026), flood sensor placement by Bayesian design (Detroit) | Which sensors to use depends on the payout-relevant target; urban surrogate model | Opened; design and appendix passages read |
| 7 | Agostini, Pierson, Garg (2024), under-reporting in urban crowdsourcing | "No report" is not "no event"; New York 311 flood reports including 2023-09-29 | Opened; abstract and storm passages read |
| 8 | Franchi, Garg et al. (2026), BayFlood | A 311 bias result, plus images as an independent flood signal | Opened; abstract and introduction read |
| 9 | Gao, Yang, Liu (2024), basis risks in weather parametric insurance | Distance to footprint-radius ratio for sensor or station spacing | Opened; threshold-regression passage read |
| 10 | Figueiredo et al. (2018), probabilistic paradigm for parametric insurance | Probability of loss given index instead of a yes or no | Abstract and first page |
| 11 | AM Best (2017), Gauging the basis risk of catastrophe bonds | A rating agency's view of a trigger's shortfall and independent modelling | Opened; pages 1-5 read |
| 12 | Cesarini et al. (2021), machine learning for weather index insurance | Trigger as a classifier scored by F1 | Opened; abstract and introduction read |
