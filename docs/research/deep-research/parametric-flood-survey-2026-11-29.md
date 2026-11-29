# Parametric Flood Insurance for Urban and Pluvial Flooding: Software, Trigger Design, Basis Risk, Live Covers and Regulation (Survey as of 29 November 2026)

No published, peer-reviewed, end-to-end method yet exists for designing and validating an urban pluvial parametric trigger against noisy ground truth. The 2023 New York City pilot, the best-documented urban pluvial cover, used a proprietary blended flood-footprint trigger and, as reported by THE CITY in January 2024, did not pay for the 29 September 2023 storm.\[1\] The building blocks do exist: open-source catastrophe-model and payout-calibration code (CLIMADA, Oasis), a growing literature on optimal index-insurance design (RMSE, expectile, expected-utility and CVaR formulations), regulator guidance on basis-risk disclosure, and Bayesian and latent-class methods for fusing 311 calls, sensors and imagery. Nobody has yet joined them into a published pipeline for city-scale rainfall flooding.

## TL;DR

- **Software:** CLIMADA, with a payout and subarea module in climada_petals, is the only actively maintained open-source stack with explicit parametric payout calibration and basis-risk minimisation. Oasis LMF's Risk Explorer is a BSD-3 educational parametric-design tool covering tropical cyclone, drought and earthquake. Neither ships a pluvial or urban-flood hazard model or a trigger built from sensors or 311 reports. Africa RiskView, IRI's WIIET and the World Bank's NGDI platform are free but not open source.
- **Methods and basis risk:** Trigger design in the literature reduces to (a) choosing an index, (b) setting the attachment so that it is exceeded at a target annual frequency, and (c) fitting a step, linear or piecewise payout. The fit minimises a basis-risk loss (RMSE, asymmetric expectile loss, residual standard deviation, or hit/miss rates), sometimes under a premium budget or CVaR constraint. Every published flood validation scores basis risk against modelled damages or sparse historical loss records, not against noisy urban claims or reports.
- **Live urban covers:** These use four trigger families: on-site depth sensors (FloodFlash), modelled or observed flood-footprint extent (ICEYE in NYC, Floodbase in Fremont), area-aggregated rainfall-to-loss models (CCRIF XSR) and tide gauges (MTA). The NYC pilot (USD 1.1M maximum, 10 steps of USD 100k) did not trigger on 29 September 2023. The sponsor said its four pilot neighbourhoods "just did not experience significant flooding enough to trigger the policy." Regulators (IAIS, EIOPA) and rating agencies (AM Best) emphasise objective third-party data, independent modelling and calculation agents, and back-tested disclosure of basis risk. They prescribe no numerical basis-risk standard.

## Key Findings

1. **The pluvial trigger problem is acknowledged as unsolved by the people who built the NYC pilot.** EDF's October 2023 implementation report states that "there are no measurements that can meet all the criteria for an ideal trigger related to rainfall flooding in dense locations." It rejected all three single-source options. Rain gauges sit only at the airports and Central Park. FloodNet sensors raised concerns about resilience, redundancy and density, and had no demonstrated correlation with risk models. SAR could not capture ephemeral urban flash floods.\[2\]
2. **Basis risk is almost always measured against modelled, not observed, loss.** The CLIMADA framework, for example, defines "modeled basis risk" as damage minus payout over a probabilistic event set.\[3\] Observed-loss validation is rare and small-sample, as in the Jakarta study, which used 84 monthly observations.\[4\]
3. **Optimisation theory is mature but peril-agnostic.** Expectile-optimal payouts, NN-parameterised payoffs under expected utility, and CVaR-based contract design (which yields stop-loss shapes) are published.\[5\]\[6\] None is calibrated on urban pluvial data.
4. **Crowdsourced ground truth is biased in documented ways.** 311 reporting rates vary with demographics, as documented in Kansas City by Kontokosta & Hong (*Sustainable Cities and Society*, 2021), who classify "under- and over-reporting neighborhoods," and modelled further by Boxer, Hong, Kontokosta & Neill ("Estimating reporting bias in 311 complaint data," *Annals of Applied Statistics*, 2025). Published Bayesian corrections exist (dashcam plus VLM with Bayesian spatial smoothing; spatial under-reporting models for 311), but none has been used to score a parametric trigger.\[7\]\[8\]
5. **Machine learning appears in index construction rather than in pricing.** Examples are CNN flood-extent mapping from MODIS or SAR, ML classifiers of loss versus no loss, and NN payout functions.\[9\]\[10\]\[11\]\[12\] No published work uses a hydrodynamic emulator to generate the stochastic event set for urban pluvial trigger pricing.

## Details

### 1. Open-source software for designing, pricing or evaluating parametric covers

**CLIMADA core (climada_python)**
- URL: https://github.com/CLIMADA-project/climada_python; docs at https://climada-python.readthedocs.io/
- Licence: GNU GPL v3; the climada_python GitHub README states "GNU General Public License Version 3, 29 June 2007," and conda-forge lists it as GPL-3.0-only.
- Last release: v6.2.0. The ReadTheDocs page is dated 6 Nov 2026, and the Zenodo record (https://zenodo.org/records/24011346) is dated 2026-11-06.\[13\]\[14\] Older PyPI snapshots list 6.1.0 (30 Sep 2025); whether 6.2.0 is on PyPI was not verified.\[15\]
- What it does: probabilistic impact modelling (hazard × exposure × impact function), cost-benefit analysis of adaptation, and uncertainty and sensitivity analysis.\[13\]\[16\]\[17\]\[18\]
- Inputs: a Hazard event set (intensity per centroid per event, with event frequencies), Exposures (point or gridded values, e.g. LitPop) and impact functions. The CLIMADA Data API supplies global hazard and exposure layers, including river flood, but no urban pluvial set.
- EIOPA runs a GUI wrapper, the CLIMADA-App, with a new version released June 2026 (EIOPA open-source tools page: https://www.eiopa.europa.eu/tools-and-data/open-source-tools-modelling-and-management-climate-change-risks_en). \[19\]

**climada_petals: parametric and cat-bond engine**
- URL: https://github.com/CLIMADA-project/climada_petals; PyPI at https://pypi.org/project/climada-petals/
- Last release: 6.2.0, released 15 Jun 2026 (PyPI; changelog at https://climada-petals.readthedocs.io/en/stable/misc/CHANGELOG.html). \[18\]\[20\] The development docs are labelled 6.2.1-dev.\[18\]\[21\]\[22\]\[23\]
- Licence: presumed GPL-3.0 like core; not verified.
- What it does: the `climada_petals.engine.cat_bonds` package, documented in the dev docs, provides the following:
  - `Subareas`, with `from_resolution()` and `from_geodataframe()`, which partitions the covered area.
  - `SubareaCalculations`, with `index_stat`, `initial_guess` and `create_pay_vs_dam()`.
  - `calc_payout()`, which turns a per-subarea index (e.g. a hazard-intensity percentile) into payouts.
  - `SingleCountryBondSimulation`, for bond loss and return simulation.\[23\]\[24\]
- The CAT-bond tutorial (https://climada-petals.readthedocs.io/en/latest/tutorial/climada_engine_CATBonds.html) calibrates trigger thresholds per subarea to minimise basis risk.\[25\]
- Inputs: CLIMADA Hazard, Exposures, impact functions, and a subarea resolution or GeoDataFrame.
- Not verified: whether `cat_bonds` ships in the 6.2.0 release or only in dev.
- A third-party repository (marc272/parametric-insurance-design, PR #210, merged 8 Nov 2026: https://github.com/marc272/parametric-insurance-design/pull/210) reports unfiled issues. These include `calc_payout` truncating an integer-typed index and a coverage check in `Subareas.from_geodataframe` that never fires.\[26\] These are unverified, low-authority observations. The same repo is pre-release (0.1.0.dev0, not on PyPI as of 2026-11-01 per its PR #116).\[27\]

**CLIMADA parametric framework paper code**
- Paper: Steinmann, C.B., Guillod, B.P., Fairless, C. et al. (2023), "A generalized framework for designing open-source natural hazard parametric insurance," *Environment Systems and Decisions*, https://doi.org/10.1007/s10669-023-09934-x (https://link.springer.com/article/10.1007/s10669-023-09934-x). \[28\]
- Code: https://github.com/CLIMADA-project/climada_papers/tree/main/archive/202303_parametric_insurance_framework, per the climada_papers README.\[28\]
- What it does: a hazard-agnostic pipeline, demonstrated in "two stylized parametric insurance case studies, targeting tropical cyclones in Mozambique and winter storms in France," both covering hospitals. It designs index options, calibrates payouts and quantifies basis risk as damage minus payout. Options are ranked by RMSE over probabilistic events (the authors also discuss a binary hit-or-miss criterion and RMSF, but favour RMSE for its "focus on events causing large impacts"), and perturbed tracks are used to estimate basis-risk uncertainty.
- The paper distinguishes design, temporal and spatial basis risk.\[29\]

**Oasis LMF: OasisLMF package (MDK)**
- URL: https://github.com/OasisLMF/OasisLMF; PyPI at https://pypi.org/project/oasislmf/
- Licence: BSD-3-Clause, per PyPI and the GitHub organisation page.\[30\]\[31\]
- Last release: 2.5.10, published 26 Nov 2026 according to the subagent's reading of GitHub releases.\[32\] Earlier releases were 2.5.8 (29 Sep 2026) and 2.5.0 (Feb 2026; Python-only, ORD output, OED v5).\[33\]\[34\]
- What it does: runs catastrophe models end-to-end, from keys lookup to ground-up, insured and reinsurance losses (GUL, IL, RIL). Its financial module handles layers, deductibles and limits.\[31\]\[35\]
- Inputs: OED exposure, accounts and reinsurance files, plus a model's hazard footprints, vulnerability and lookup.\[36\]
- Oasis has no native parametric-trigger module. A parametric payout can be emulated with a custom vulnerability ("damage = payout(index)") and financial terms; this is our characterisation, not a documented feature.

**Oasis Risk Explorer (IDF / Oasis / Maximum Information)**
- URL: https://oasislmf.github.io/RiskExplorer/; source at https://github.com/OasisLMF/RiskExplorer
- Licence: BSD-3-Clause.\[37\]
- Last release: not verified. Issue activity runs to July 2025, v1 launched in 2022, and v2 (adding the weather index) was presented in April 2024.\[38\]\[39\]
- What it does: an educational, guided workflow for parametric cover design. Steps run from hazard and exposure to payout terms, simulation, and event and loss analysis.\[37\]
- Perils: tropical cyclone (IBTrACS historical or stochastic tracks), a drought weather index and earthquake.\[37\] Flood is not covered.

**OpenQuake engine (GEM)**
- URL: https://github.com/gem/oq-engine
- Licence: GNU Affero General Public License v3, per the gem/oq-engine GitHub README ("The OpenQuake Engine is released under the GNU Affero Public License 3").
- Last release: 3.26.2 is marked "Latest" (3.26.0 was released 13 Jul 2026). The LTS line is 3.23.5 (24 Sep 2026).\[40\]\[41\]\[42\]\[43\]
- What it does: seismic hazard and risk; ShakeMap-to-ground-motion conversion.\[40\]
- Relevance: no native parametric-trigger feature was found. It is relevant only as the template for an independent hazard calculation engine, and it does not cover flood.

**World Bank / GFDRR**
- No official open-source parametric pricing tool was found.
- **SMART** ("A Statistical, Machine learning framework for parametric Risk Transfer"), funded by the GFDRR Disaster Risk Financing Challenge Fund. Final report: https://www.gfdrr.org/sites/default/files/SMART_Final_report_corrected.pdf. Code: https://github.com/luigicesarini/SMART (licence and releases not verified).\[11\]\[44\] It frames trigger design as supervised classification of loss versus no loss from hazard variables. It addresses "ad-hoc parametric trigger rules" and "the lack of robust evaluation methods," and covers flood and drought cases.\[11\]
- **GFDRR/CCDR-tools** (GPL-3.0) and **ThinkHazard** (GPL-3.0) are risk-screening tools, not parametric design tools.\[45\]\[46\]
- The World Bank's **Next Generation Drought Index** platform (with ESA and IRI) is a login-gated design tool and is not open source.\[47\]

**CCRIF SPC**
- No code is released. The XSR (excess rainfall) model is documented in methodology annexes (XSR 2.0, 2.5 and 3.0: https://www.ccrif.org/sites/default/files/riskprofiles/XSR3.0_Annex1_r1.pdf) and in per-event briefings.\[48\]\[49\] These documents describe the trigger mechanics well enough to re-implement them conceptually (see §4).

**African Risk Capacity: Africa RiskView**
- Not open source. It is free but proprietary under ARC's Software Licence Agreement, with IP retained by ARC and access limited to signatories.\[50\]\[51\]\[52\]
- Inputs: satellite rainfall, a FAO WRSI drought index, vulnerability profiles and per-district response costs.
- River-flood and tropical-cyclone modules exist.\[53\]\[54\] The current version was not verified.

**Agricultural weather-index tools whose methods carry over**
- **IRI/Columbia WIIET** (http://wiiet.iri.columbia.edu/WIIET/) is a free, login-gated tool for designing, pricing and evaluating rainfall-index contracts. It includes a rainfall simulator and a contract-evaluation module that compares payouts with loss years.\[55\]\[56\] Licence and source were not found.
- **ACRE** was not researched; to our knowledge it is a commercial intermediary, not a tool.

**Software takeaway:** for pluvial work, CLIMADA petals' subarea and payout calibration is the closest reusable component. The user must supply the urban pluvial hazard set (from a 2D hydrodynamic model or emulator), exposure, and the ground-truth loss proxy.

### 2. Published methods for trigger design

Notation: I is the index, L the loss, P(I) the payout, a the attachment, e the exhaustion and M the limit.

**Choice of index (flood):**
- **Rainfall.** Accumulated over a window, aggregated over an area, or used as a modelled loss index (CCRIF RIL). Vecere et al.'s SPEED model (*Int. J. Disaster Risk Reduction*, 2021) detects flood events for index insurance from satellite precipitation (https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741). \[48\]\[57\]\[58\]
- **Observed flooded area or fraction from satellites.** Cloud to Street / Floodbase: CNN flood mapping with F1 0.78 ± 0.068 across biomes, used for zip-code triggers in Louisiana (AGU Fall Meeting 2021, https://ui.adsabs.harvard.edu/abs/2021AGUFMNH14B..05C/abstract). \[12\]
- **Depth at a point.** FloodFlash sensors.\[59\]
- **Tide gauge height.** The MTA cat bond (Wharton Cat Bond Primer, 2021: https://impact.wharton.upenn.edu/wp-content/uploads/2023/08/Cat-Bond-Primer-July-2021.pdf). \[60\]
- **Multi-index or compound indices.** Bangladesh and Thailand rainfall plus streamflow, where multiple triggers reduced basis risk (AGU 2017, https://ui.adsabs.harvard.edu/abs/2017AGUFM.H13O..08H/abstract). \[61\] Jakarta rainfall × duration × affected neighbourhood units (RW) with a GEV/GPD plus C-vine copula; the optimal trigger was rainfall > 175 mm, duration > 2.5 days and > 120 RWs, giving claim probability 3.5% ± 1.2% and "basis risk of 18%" (Statistika, https://doi.org/10.29313/statistika.v25i2.8247). \[4\]
- A 2026 review in *Water*, "A Review of Trigger Index Construction Methods for Index-Based Flood Insurance" (https://doi.org/10.3390/w18111274), classifies indices into cumulative precipitation, rainfall–loss/probability-based, multi-source and ML-based.\[62\]

**Setting thresholds to a target frequency:**
- With F_A the CDF of the annual maximum of I, the attachment for return period T is a = F_A⁻¹(1 − 1/T). The exhaustion is set similarly at T_e.
- Floodbase's AGU 2022 abstract (https://ui.adsabs.harvard.edu/abs/2022AGUFMGC15G0533D/abstract) does exactly this. A CNN extracts daily water from more than 20 years of MODIS. The annual-maximum flooded area per unit is fitted to a distribution, and thresholds are set "to pay out at the desired frequency."\[10\]
- Guy Carpenter used catastrophe models for the NYC pilot to estimate the frequency of different-sized flood events in the pilot neighbourhoods. It benchmarked the models against historical floods, then traded trigger frequency against premium (EDF, Oct 2023).\[2\]
- The Bangladesh/Thailand study used stepwise and logistic regression to identify trigger levels for specified loss return periods.\[61\]

**Payout functions:**
- Step (binary): P(I) = M·1{I ≥ a}.
- Linear (layer): P(I) = M·min(1, max(0, (I − a)/(e − a))).
- Multi-step (piecewise constant): P(I) = Σₖ Δₖ·1{I ≥ aₖ}. In NYC, k = 1…10 with Δₖ = USD 100k, giving a USD 1.1M maximum. The EDF report says it uses "a 10-step trigger that increases in increments of $100,000 up to a maximum payout of $1.1 million." It adds that the footprint is overlaid on a grid of inhabited points, and "a greater number of grid points would fall within the footprint leading to an increase in the payout."\[2\]
- Modelled-loss with attachment: CCRIF pays a fraction of the modelled loss (RIL) above the attachment point, up to the exhaustion.\[63\]\[64\]
- Optimal non-parametric shapes are covered below.

**Optimisation of cover terms:**
- **Least-squares basis risk:** min_P E[(L − P(I))²] subject to (1 + λ)E[P(I)] ≤ B. The unconstrained optimum is P*(I) = E[L | I]. The CLIMADA framework (Steinmann et al. 2023) uses RMSE ranking.\[29\]
- **Asymmetric (expectile) basis risk:** "Expectiles as basis risk-optimal payment schemes in parametric insurance" (arXiv 2505.02607, 2025; https://arxiv.org/pdf/2505.02607) defines basis risk with a weight α ∈ (0,1) on negative basis risk (payout < loss) relative to positive basis risk. Its loss is E[α((L − P)₊)² + (1 − α)((P − L)₊)²]. The optimum is the conditional α-expectile of L given I, which generalises the RMSE criterion.\[6\] A follow-up, "Optimal basis risk weighting in expectile-based parametric insurance" (arXiv 2604.21372, April 2026), treats the choice of α.
- **Expected utility under a premium constraint:** Zhang, Tan & Weng, "Index Insurance Design" (*ASTIN Bulletin* 49(2), 2019), measures basis risk as the standard deviation of residual risk L − P + π. In a rice-yield example with temperature and precipitation indices, it reports that "our optimal index insurance significantly outperforms linear-type index insurance contracts in terms of basis risk reduction," and that bivariate indices reduce basis risk further. "Integrated Design for Index Insurance" (*North American Actuarial Journal*, 2026; https://www.tandfonline.com/doi/abs/10.1080/10920277.2026.2648974) finds the premium level by a further one-dimensional optimisation.
- **NN-parameterised payoffs:** the Springer review chapter "Index-based Insurance Design for Climate and Weather Risk Management" (https://link.springer.com/content/pdf/10.1007/978-3-031-80574-5_2.pdf) surveys VaR and CVaR objectives and NN payout optimisation.\[65\]
- **CVaR objectives:** "Monopoly Pricing of Weather Index Insurance" (arXiv 2512.01623, Dec 2025) solves a bilevel insurer–farmer problem with NN and CNN payoffs. Under the farmer's CVaR, the optimal index contract "consistently exhibits a stop-loss structure," consistent with Cai et al. (2008) for indemnity. "Resilience-Oriented Parametric Insurance Design for Power Systems" (arXiv 2608.15023, Aug 2026) jointly designs triggers and tiered payouts to minimise a weighted sum of actuarial premium, expected restoration cost and CVaR₀.₉ of energy not supplied, with an explicit premium cap Π̄.\[5\]\[66\]\[67\]
- **Under binding budget:** "When Indemnity Insurance Fails: Parametric Coverage under Binding Budget and Risk Constraints" (arXiv 2512.21973, Dec 2025).
- **Probabilistic triggers:** Figueiredo et al. (2018), "A probabilistic paradigm for the parametric insurance of natural hazards" (*Risk Analysis*; https://empslocal.ex.ac.uk/people/staff/dbs202/publications/2018/figueiredoetal.pdf), replaces deterministic binary triggers with logistic regression P(loss | I), demonstrated on Jamaican rainfall flooding.\[68\]

### 3. Basis risk: definitions, metrics and measurement

**Definitions:**
- **Basis risk:** the mismatch between payout and loss, BR = L − P (Steinmann et al. 2023).\[29\]
- **The IAIS split:** "adverse" basis risk (loss without adequate payout) versus "positive/perverse" basis risk (payout without loss). The IAIS Issues Paper on Index-based Insurances (June 2018: https://www.iais.org/uploads/2022/01/180618-Issues-Paper-on-Index-based-Insurances-particularly-in-Inclusive-Insurance-Markets.pdf) notes that "the response to positive basis risk is less clear."\[69\]
- **Components:** design, spatial and temporal basis risk (Steinmann et al. 2023).\[29\] The FSI-IAIS Insights No 62 (Dec 2024: https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf) lists model accuracy, temporal granularity and misalignment of terms with the risk profile as contributing factors.\[70\]

**Metrics in use:**
- **Continuous:** RMSE or MSE of L − P; standard deviation of residual risk; correlation between P and L; asymmetric expectile loss; expected retained loss E[(L − P)₊].
- **Binary / confusion-matrix:** with event y = 1{L > ℓ} and trigger ŷ = 1{I ≥ a}, the false-negative rate P(ŷ = 0 | y = 1) is adverse basis risk and the false-positive rate P(ŷ = 1 | y = 0) is perverse basis risk.\[71\] Probabilistic triggers can also be scored with Brier or log scores (Figueiredo et al. 2018).\[68\]\[72\]
- **Tail:** "Parametric insurance for extreme risks" (arXiv 2301.07776) shows that heavy-tailed losses and weak tail dependence between I and L leave large residuals for severe claims, even when the variance fit is good.\[73\] A 2026 multivariate tail-dependence paper (arXiv 2605.25766) uses the probability that some sites exceed while the regional trigger does not as a "severe basis risk" diagnostic.\[74\]
- **Rating-agency scoring:** AM Best's "Gauging the Basis Risk of Catastrophe Bonds" (19 Dec 2017: https://www3.ambest.com/ambv/ratingmethodology/openpdf.aspx?ubcr=1&ri=1501) computes a basis-risk score and capital-effectiveness ratios. It explicitly scores the degree of independent peril-modeller involvement.\[75\]

**How studies measure it against losses or claims:**
- The CLIMADA framework compares payouts with modelled damages across a probabilistic set. Its authors note that validation against real damage data is needed.\[29\]
- The Jakarta study uses historical event records from 2014–2020.\[4\]
- The Bangladesh and Thailand studies fit logistic regression against historical loss years.\[61\]
- Cloud to Street scores the flood map, not the payout, against labelled imagery.\[12\]
- For NYC, Guy Carpenter "benchmarked catastrophe models with independent estimates of significant historic floods to determine hypothetical recovery" (EDF 2023).\[2\] The quantitative results are not public.
- No published urban pluvial study scores a trigger against 311 calls, NFIP or private claims, or sensor records.

### 4. How existing urban and pluvial flood parametric covers define their triggers (as reported)

**New York City pilot (CNYCN / Swiss Re / Guy Carpenter / ICEYE / EDF / MOCEJ / SBP), 2023**
- Structure: CNYCN purchased the policy from Swiss Re Corporate Solutions with a maximum of USD 1.1M. Incepted 1 Feb 2023 with a 12-month term, as reported by Swiss Re's case study (https://www.swissre.com/our-business/public-sector-solutions/case-studies/united-states-new-york-city-flood-cover.html) and Insurance Journal (8 Mar 2023, https://www.insurancejournal.com/news/east/2023/03/08/711441.htm). \[76\]\[77\]
- Trigger as reported by Swiss Re: "the percentage of each insured neighbourhood inundated by floodwaters is determined and if the percentage exceeds the agreed threshold, a payment is issued."\[77\]
- Trigger as reported by EDF (Oct 2023): ICEYE builds an event flood footprint by blending SAR, ground sensors ("including FloodNet, if available") and social-media photos and videos. The footprint is overlaid on a grid of inhabited points in four pilot neighbourhoods and pays in 10 steps of USD 100k. The four neighbourhoods were chosen by overlaying the city's "extreme" (1% annual) stormwater flood map with residential units and income.\[2\]
- ICEYE's press release (7 Mar 2023, PR Newswire) says its information determines "overall flood extent as well as flood depth at an individual building level," and that Swiss Re uses it to establish whether the threshold is met.\[76\]\[78\]
- Process caveats in the EDF report:
  - The trigger is not continuously monitored. CNYCN must formally request an assessment.
  - Swiss Re pays ICEYE from the premium, so the measurement "is not entirely an independent measurement, creating a concern about financial conflict."
  - The methodology is not public.
  - Regulators required an indemnity workaround: a "claw back provision" for unused funds.\[2\]
- Reporting conflicts:
  - The New York Fed describes the cover as "parametric insurance coverage for excess rainfall and storm surge events." EDF describes it as rainfall-related flooding only.\[79\]\[80\]
  - Household grant size is reported as "up to $15,000" (Swiss Re), "$5,000 to $15,000" (Marketplace) and an estimated "$5k–$10k" (EDF logic model).\[2\]\[77\]\[81\]
- **29 September 2023 storm:** THE CITY (26 Jan 2024; retrieved via https://www.thecityreporter.nyc/2024/01/26/rainfall-floods-insurance-pilot-payouts/, a page whose full text we could not fetch) reported the following. "no rainfall event — including the Sept. 29 deluge that soaked the city with 8.65 inches of rain at Kennedy Airport … — reached the level needed to trigger a payout." It quoted CNYCN programme manager Theodora Makris: "our select neighborhoods just did not experience significant flooding enough to trigger the policy."\[1\]
- Later reporting: Marketplace (23 Oct 2024) said "there has not been a qualifying storm since the pilot program began." Claims Journal (13 Mar 2025) reported the policy "was active in both 2023 and 2024, and so far it has not paid out."\[81\]\[82\]
- **Not verified:** the computed footprint fraction for 29 September 2023, whether ICEYE was formally asked to produce a footprint, the step thresholds, the premium, and whether the policy was renewed after 2024.

**FloodFlash (UK and US commercial)**
- An on-site ultrasonic depth sensor is installed on an external wall. The client chooses up to three trigger depths, measured from ground level at the sensor, with a payout for each.\[83\]\[84\]\[85\]
- Claims are paid after "basic checks to confirm a flood has impacted that area," usually within 48 hours. Sources: FloodFlash, https://floodflash.co/us/how-ff-works-us/; FinTech Times interview.\[83\]\[86\]
- FloodFlash's own blog argues that satellite and model depth estimates carry uncertainty "upwards of 30-40cm." This is a vendor claim.\[87\]
- Isleton, California was reported by Parametric Insurer (cited in The Insurer, 12 Mar 2025) to be purchasing a USD 2.5M FloodFlash policy underwritten by Munich Re.\[88\]

**Fremont, California (Floodbase; brokers Alliant / Amwins), September 2024**
- Reported trigger: "A single, connected area of flooding over 0.58 square miles anywhere within the city would trigger a minimum payout of $200,000." Floodbase estimated a USD 710,000 payout had the cover existed in 2017. Source: The Insurer, 12 Mar 2025, https://www.theinsurer.com/parametric-insurer/news/fremont-california-adopts-parametric-insurance-for-flood-risks-2025-03-12/. \[88\]
- Floodbase states it uses satellite imagery and ground measurements. Governing describes AI synthesis of satellite, stream gauge, sensor, hydrologic-model and rainfall data.\[88\]\[89\]
- Claims Journal (13 Mar 2025) gives "1 inch of water on the ground" only as a generic example.\[82\]
- No payout had been reported as of the March 2025 coverage.\[90\]\[91\] Later status was not verified.

**CCRIF XSR (sovereign; covers flood and flash flood from rainfall)**
- Hazard: multiple rainfall estimates (CMORPH and WRF ensemble members in XSR 3.x) downscaled to a grid.\[48\]\[92\]
- A **Covered Area Rainfall Event (CARE)** occurs when aggregate rainfall over an aggregation period exceeds the Rainfall Event Threshold in more than an Active Exposure Cell Percentage of exposure grid cells.\[92\]
- A modelled **Rainfall Index Loss (RIL)** is then computed. The policy pays if the RIL is at or above the attachment point.\[48\]\[49\]
- Endorsements: the **Localized Event Trigger** and the **Wet Season Trigger** (for antecedent saturation). CCRIF 2024 workshop: https://www.ccrif.org/sites/default/files/2024-cari-reg-workshop/Day2/Day2-Session2-PolicyEndorsements.pdf. \[93\]
- Example: Haiti's 17–19 Sep 2025 CARE briefing reported no payout under the Wet Season Trigger, and the LET did not identify a localized event (https://www.ccrif.org/sites/default/files/publications/eventreports/20250926_CCRIF_XSR_EventBriefing_HTI_CARE_17-19Sep2025_Final.pdf). \[92\]

**Ghana urban flooding (Allianz / Insurance Development Forum project; technical report Aug 2024)**
- Two designs were developed: a traditional excess-rainfall product and a "flood footprint product (FFP)," described as "a blueprint for the design and operation of parametric urban flooding insurance." Source: https://www.allianz.com/content/dam/onemarketing/azcom/Allianz_com/sustainability/Project-C5.23-ISF-Ghana-Parametric-Flood-Solution-Technical-Report-ForPublication.pdf. \[94\]
- Placement status not verified.

**MTA New York (cat bond, coastal surge)**
- Trigger: water height at selected tidal gauges chosen for correlation with subway flooding.\[2\] Renewed in 2017 and 2020 (Wharton primer).\[60\]

**Italy, Conferenza Episcopale Italiana (Generali, Floodbase)**
- A vendor blog (blits.ai) claims this nationwide parametric flood cover "triggered and paid out during heavy rainfall in Northern Italy in 2025."\[95\] This is a low-quality secondary source, and we could not verify it with a sponsor or press source.

### Table: trigger types

| Trigger type | Data source | Advantages | Known failure cases / weaknesses (as reported) |
|---|---|---|---|
| Point sensor depth | On-site ultrasonic sensor (FloodFlash); city networks (FloodNet) | Directly at the asset; mm-level accuracy (FloodNet validation in *Water Resources Research*, 2024); fast\[96\] | Point measurement only. NYC team cited sensor resilience in severe weather, lack of redundancy, no correlation study with risk models, and unknown required density and placement (EDF 2023)\[2\] |
| Rain gauge / gridded rainfall | NOAA gauges; satellite (CMORPH); NWP (WRF, GFS) | Objective, continuous, public, long records | Gauges unrepresentative of neighbourhoods (NYC had only airports and Central Park); rainfall–flood relation nonlinear; antecedent saturation (CCRIF added a Wet Season Trigger); localized events missed (CCRIF added a LET) |
| Rainfall → modelled loss (RIL) | Rainfall plus exposure plus vulnerability (CCRIF XSR) | Closer to loss; sovereign-scale track record | Model error; country-aggregated loss can miss localized urban floods; opaque to beneficiaries |
| Satellite flood extent / fraction | MODIS, VIIRS, Sentinel-1, commercial SAR (Floodbase, Cloud to Street, ICEYE) | Observes inundation directly; scalable; long MODIS history for frequency fitting | Cloud cover (optical); revisit timing misses short peaks; SAR fails in dense urban areas. EDF: "not yet capable of measuring flash flooding in dense urban environments"\[2\] |
| Blended / modelled flood footprint | SAR + sensors + social media + models (ICEYE NYC); hydrologic models + AI (Floodbase) | Best available proxy for pluvial extent in dense cities | Non-public methodology; calculation agent paid by risk taker; on-request rather than continuous; NYC pilot did not pay on 29 Sep 2023 despite citywide impacts\[1\]\[2\] |
| Tide / stream gauge | NOAA tide gauges (MTA); stream gauges | Independent, continuous, long record | Irrelevant to pluvial flooding; inland flood basis risk |
| Compound multi-index | Rainfall × duration × affected-area counts (Jakarta) | Lower reported basis risk (18% in Jakarta)\[4\] | Needs administrative impact data (affected RWs), which is not instantaneous or fully objective |

### 5. Machine-learning flood models or emulators in trigger design or pricing

- **CNN flood mapping as the index itself.** Cloud to Street (AGU 2021: F1 0.78 ± 0.068)\[12\] and Floodbase (AGU 2022: daily CNN water extraction over more than 20 years of MODIS, used to fit annual-maximum distributions and set thresholds). InsTech (Parametric Post No. 52) reports Floodbase's model supports "fractional flooded area" triggers.\[10\]\[97\]
- **ML loss-classification triggers.** GFDRR SMART treats the trigger as a supervised classifier P(loss | hazard).\[44\] "A Hybrid Machine Learning Framework for Predicting Hurricane Losses in Parametric Insurance with Highly Imbalanced Data" (*Algorithms*, 2026, https://doi.org/10.3390/a19010015) keeps a linear model as the deployable, transparent trigger, which illustrates the interpretability constraint.\[11\]\[98\]
- **NN payout functions and pricing.** Monopoly pricing with CNN payoffs (arXiv 2512.01623); the Bayesian neural network framework (arXiv 2209.05307); federated learning of a common index across heterogeneous insureds (arXiv 2601.12178, Jan 2026).\[5\]\[99\]\[100\]
- **Review.** The 2026 *Water* review states that ML, copula-based and probabilistic indices "generally improve the consistency between trigger indices and actual losses." It proposes ML for dynamic thresholds and zoning; these are proposals, not deployed results.\[62\]
- **Urban flood nowcasting with ML.** Farahmand, Xu and Mostafavi built a spatial-temporal graph deep learning model using sensors, 311 reports, Twitter and telemetry (*Scientific Reports*, 2023; arXiv 2111.08450).\[101\]\[102\] It is not designed for insurance.
- **Gap.** We found no published work that uses a surrogate or emulator of a 2D hydrodynamic urban pluvial model to generate a stochastic event set for pricing an urban trigger, or to compute a modelled-footprint trigger in real time.

### 6. Noisy and crowdsourced flood reports as ground truth, and fusion methods

**Sources and their documented biases**
- **FloodNet** (Mydlarz et al., *Water Resources Research*, 2024: https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2023WR036806). The paper reports 87 sensors installed, accuracy "within a few millimeters" against a staff gauge, and that 74% of non-flood events were "blips" that its filters remove.\[96\] It notes that 311 and community reports require an observer and "rarely include flood depth readings."\[103\]
- **311 bias.** BayFlood (Franchi, Garg, Ju, Pierson; *Nature Communications*, 2026, https://www.nature.com/articles/s41467-026-75938-1; PMC13522533) does three things. It uses zero-shot VLM classification of dashcam images plus a small human-labelled set. It fits a Bayesian spatial model with 311 counts and elevation as covariates. It reports demographic biases in 311 reporting and flooded tracts missed by 311, sensors and stormwater maps.\[104\] The paper puts 100,150 people in tracts with no indicator of flood risk from any of those methods.\[7\]\[105\]
- **Under-reporting correction.** "A Bayesian Spatial Model to Correct Under-Reporting in Urban Crowdsourcing" (arXiv 2312.11754) separates the reporting process from the true-incident process using a spatial graph over census tracts. It was applied to 311 street-flood reports after Ida (Sept 2021), Henri (Aug 2021) and **Tropical Storm Ophelia (Sept 2023)**, the 29 September 2023 event.\[8\]
- **Sensor siting with 311.** The USDOT/BTS-hosted report "Developing a Framework to Optimize FloodNet Sensor Deployments Around NYC" (https://rosap.ntl.bts.gov/view/dot/68526/dot_68526_DS1.pdf) compares 311 data with stormwater maps.\[106\]
- **Community reporting products.** NY Sea Grant / Cornell (Oct 2025) combine FloodNet, 311 and MyCoast into neighbourhood flood reports (https://news.cornell.edu/stories/2025/10/ground-truth-flood-monitoring-tool-gives-nys-residents-voice). \[107\]\[108\]

**Statistical fusion methods**
- **Latent-class / Dawid–Skene.** The true flood state is latent; each source m has a confusion matrix A_m, and sources are conditionally independent given the truth. The parameters are estimated by EM (Dawid & Skene 1979), spectral initialisation plus EM (Zhang et al., NeurIPS 2014), or Bayesian variants (IBCC; used for crowdsourced disaster damage labels in arXiv 2111.03693).\[109\]\[110\]\[111\]
- In a parametric context, the sources might be 311, sensors, news, claims and SAR. Each source's sensitivity and specificity, and the event-level posterior P(flooded | reports), could be estimated without gold labels. This posterior could then replace L in the binary basis-risk metrics. **This application is our suggestion. We found no paper that applies latent-class models to score a parametric trigger.**
- The conditional-independence assumption is likely violated, since 311 and social media share population-driven reporting. Spatial and demographic covariates (as in BayFlood) or dependent latent-class extensions would be needed.
- **Vine copulas linking social media to environmental variables:** arXiv 2104.01869.\[112\]
- **Remote plus social sensing fusion:** Akhtar et al., *AI Magazine* 2024 (R² = 0.78 against official impact data for Pakistan 2022); *Communications Earth & Environment* 2026, China Weibo plus GSMaP.\[113\]\[114\]

### 7. What regulators, rating agencies and actuarial bodies require

- **IAIS (2018 Issues Paper).** It distinguishes adverse from positive basis risk. As minimum guidance for supervisors, it suggests back-test scenario-based illustrations and a summary of how the product would hypothetically have performed historically. It favours clear disclosure of basis risk to clients.\[69\]\[115\]
- **FSI-IAIS Insights No 62 (Dec 2024).** Basis risk, product complexity and regulatory barriers limit adoption. Triggers "closely aligned with actual losses" are crucial. Payout structures can be fixed, proportional or incremental.\[70\]
- **EIOPA.** Its staff paper on business-interruption insurability (https://www.eiopa.europa.eu/system/files/2023-09/EIOPA-21-046_eiopa-staff-paper-on-measures-to-improve-insurability.pdf) states "the simpler the parametric trigger, the less likely it is that it will coincide with the real losses" and calls for triggers "both objective (to counter moral hazard) and relevant (to limit basis risk)." Its Feb 2024 staff paper addresses the demand side of the NatCat protection gap.\[116\]\[117\]
- **US state-law constraints (EDF 2023).** Insurance must indemnify and the policyholder needs an insurable interest. The workarounds are "proof of loss" (e.g. Jumpstart earthquake microinsurance in CA, OR and WA, which uses a text attestation), Puerto Rico's waiver for microinsurance, and NYC's claw-back clause.\[2\]
- **Rating agencies.** AM Best (2017) scores the basis risk of non-indemnity cat bonds. It gives more credit when an independent peril modeller performs the analysis and verifies inputs. If "basis risk analysis is done wholly by the sponsor with no input from an independent peril modeler," it gives the lowest score. It requests a basis-risk exhibit for all parametric cat bonds (AM Best, "Rating Natural Catastrophe Bonds").\[75\]\[118\]
- **Calculation agents.** In cat bonds, a *reporting agent* determines event parameters and a *calculation agent* determines whether thresholds are met (CETEx policy report, Feb 2025). Verisk describes acting as independent calculation agent. Barrieu, Braun & Makariou (2024, LSE) rate parametric triggers as very high on transparency, very high on basis risk, fast to settle and low on statutory acceptance.\[119\]\[120\]\[121\]
- **Not verified:** a Captive Insurance Times feature claims that New York's Assembly Bill A10344, signed in December 2024, defines parametric products and requires trigger documentation and audit trails. It also claims an EIOPA Opinion of November 2024 on parametric oversight.\[122\] We found no primary text for either claim.
- We also found no actuarial standard of practice (e.g. an ASOP or IFoA guidance) specific to parametric trigger validation.

## Open gaps (no published method found)

1. **Validated urban pluvial trigger.** No peer-reviewed study validates a city-scale pluvial trigger against observed losses or claims. The NYC trigger remains proprietary and, to date, has no payout events.
2. **Ground truth from noisy reports for basis-risk scoring.** No published use of latent-class or Dawid–Skene-type fusion of 311, sensors, news and claims to build event-level loss labels for estimating trigger false-positive and false-negative rates.
3. **Hydrodynamic emulators for pricing.** No published ML emulator of urban 2D flood models used to generate stochastic pluvial event sets or real-time modelled-footprint triggers with quantified emulator error passed through to basis risk.
4. **Sensor-network design for triggers.** No published method for optimal density and placement of depth sensors to minimise basis risk for an areal (neighbourhood) cover. EDF flags this as an open question.\[2\]
5. **Non-continuous, on-request triggers.** No published analysis of the operational basis risk (missed requests, latency, agent conflict) introduced by footprint triggers that must be commissioned.
6. **Pluvial hazard in open-source stacks.** Neither CLIMADA nor Oasis distributes an urban pluvial hazard set or a parametric template for it. Open benchmark datasets pairing urban rainfall, depth and loss are lacking.
7. **Quantitative regulatory standard.** Regulators require disclosure and back-testing but publish no threshold metric. There is no agreed metric (RMSE, false-negative rate, expectile loss) for "acceptable" basis risk.
8. **Bias-aware evaluation.** Methods exist to measure demographic reporting bias in 311 data, but none incorporates it into the equity of parametric payouts or trigger calibration.

## Caveats

- Licences for CLIMADA core (GPL-3.0) and OpenQuake (AGPL-3.0) are confirmed from their GitHub READMEs; the climada_petals licence was not re-confirmed in this session. Release information for Risk Explorer and Africa RiskView was not verified. Whether the petals `cat_bonds` module ships in 6.2.0 is unconfirmed.
- The THE CITY article on the 29 September 2023 non-payment was read only via search snippet; the site blocked automated fetch. Its quote is consistent with the later Marketplace (Oct 2024) and Claims Journal (Mar 2025) reports.\[81\]\[82\]
- Product details are reported strictly as published by the named sponsors and press. Vendor marketing (FloodFlash and Floodbase blogs, blits.ai) is labelled as such, and none has been independently audited.
- Several cited works are arXiv preprints (2025–2026) and not yet peer reviewed.
- No vendor is recommended; mentions are descriptive.

## Sources

1. [Fickle Rainfall Floods Leave NYC Insurance Pilot With No Payouts](https://www.thecityreporter.nyc/2024/01/26/rainfall-floods-insurance-pilot-payouts/)
2. <https://www.edf.org/sites/default/files/2023-11/Harnessing%20Risk%20Transfer%20Report%20Final.pdf>
3. [A generalized framework for designing open-source natural hazard parametric insurance](https://link.springer.com/article/10.1007/s10669-023-09934-x)
4. [Integration of Extreme Value Models and Vine Copula for Urban Flood Parametric Insurance Premium](https://doi.org/10.29313/statistika.v25i2.8247)
5. [Monopoly Pricing of Weather Index Insurance](https://arxiv.org/html/2512.01623)
6. [Expectiles as basis risk-optimal payment schemes in parametric insurance](https://arxiv.org/pdf/2505.02607)
7. [Improving flood detection with large-scale dashboard camera data - PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC13522533/)
8. [A Bayesian Spatial Model to Correct Under-Reporting in Urban Crowdsourcing](https://arxiv.org/pdf/2312.11754)
9. [(PDF) Index-based Insurance Design for Climate and Weather Risk Management: A Review](https://www.researchgate.net/publication/390411426_Index-based_Insurance_Design_for_Climate_and_Weather_Risk_Management_A_Review)
10. [Medium Resolution Data and Deep Learning Unlock Parametric Flood Insurance - ADS](https://ui.adsabs.harvard.edu/abs/2022AGUFMGC15G0533D/abstract)
11. [The Disaster Risk Financing Challenge Fund SMART A Statistical, Machine](https://www.gfdrr.org/sites/default/files/SMART_Final_report_corrected.pdf)
12. [Developing a Parametric Flood Insurance Trigger using Multiple Satellite Sensors in Louisiana - ADS](https://ui.adsabs.harvard.edu/abs/2021AGUFMNH14B..05C/abstract)
13. [Welcome to CLIMADA! — CLIMADA 6.2.0 documentation](https://climada-python.readthedocs.io/)
14. [CLIMADA Core Python Package](https://zenodo.org/records/24011346)
15. [climada](https://security.snyk.io/package/pip/climada)
16. [CLIMADA documentation](https://climada-python.readthedocs.io/_/downloads/en/v6.0.0/pdf/)
17. [Welcome to CLIMADA! — CLIMADA 6.1.1-dev documentation](https://climada-python.readthedocs.io/en/latest/)
18. [climada-petals](https://pypi.org/project/climada-petals/)
19. [Open-source tools for the modelling and management of climate change risks - European Insurance and Occupational Pensions Authority](https://www.eiopa.europa.eu/tools-and-data/open-source-tools-modelling-and-management-climate-change-risks_en)
20. [CLIMADA Petals Python Package](https://zenodo.org/records/20708543)
21. [Changelog — climada\_petals 6.2.0 documentation](https://climada-petals.readthedocs.io/en/stable/misc/CHANGELOG.html)
22. [Changelog — climada\_petals 6.2.1-dev documentation](https://climada-petals.readthedocs.io/en/latest/misc/CHANGELOG.html)
23. [climada\_petals.engine package — climada\_petals 6.2.1-dev documentation](https://climada-petals.readthedocs.io/en/latest/climada_petals/climada_petals.engine.html)
24. [Software documentation per package — climada\_petals 6.2.1-dev documentation](https://climada-petals.readthedocs.io/en/latest/climada_petals/climada_petals.html)
25. [CAT Bond Tutorial — climada\_petals 6.2.1-dev documentation](https://climada-petals.readthedocs.io/en/latest/tutorial/climada_engine_CATBonds.html)
26. [\[MAR-311\] \[K-12\] Spike: the CLIMADA facts the module design rests on (Data API hazards, years, scale, the MSE route) by marc272 · Pull Request #210 · marc272/parametric-insurance-design · GitHub](https://github.com/marc272/parametric-insurance-design/pull/210)
27. [\[MAR-164\] Rewrite the READMEs around the two core ideas and the current status by marc272 · Pull Request #116 · marc272/parametric-insurance-design · GitHub](https://github.com/marc272/parametric-insurance-design/pull/116)
28. [GitHub - CLIMADA-project/climada\_papers · GitHub](https://github.com/CLIMADA-project/climada_papers)
29. [(PDF) A generalized framework for designing open-source natural hazard parametric insurance](https://www.researchgate.net/publication/373629006_A_generalized_framework_for_designing_open-source_natural_hazard_parametric_insurance)
30. [Oasis Loss Modelling Framework · GitHub](https://github.com/OasisLmf)
31. [oasislmf · PyPI](https://pypi.org/project/oasislmf/)
32. [Release Release 2.5.10 · OasisLMF/OasisLMF · GitHub](https://github.com/OasisLMF/OasisLMF/releases/tag/2.5.10)
33. [oasislmf · PyPI](https://pypi.org/project/oasislmf/2.5.0/)
34. [Oasis Insight Newsletter, February 2026](https://oasislmf.org/news/oasis-newsletter-february-2026)
35. [OASIS FINANCIAL MODULE](https://oasislmf.org/application/files/2016/1832/6318/OasisFinancialModule_v2020.pdf)
36. [oasislmf 2.5.6 on PyPI - Libraries.io - security & maintenance data for open source software](https://libraries.io/pypi/oasislmf)
37. [The Oasis Risk Explorer — Risk Explorer](https://oasislmf.github.io/RiskExplorer/)
38. [GitHub · Where software is built](https://github.com/OasisLMF/RiskExplorer/issues)
39. [Oasis Insight Conference - London 25 April 2024 Insurance Development Forum](https://oasislmf.org/application/files/2717/1520/3452/240425_1345_Updates_from_IDF.pdf)
40. [Releases · gem/oq-engine · GitHub](https://github.com/gem/oq-engine/releases)
41. [openquake.engine · PyPI](https://pypi.org/project/openquake.engine/3.23.5/)
42. [/pkgs/windows/oq-engine/](https://downloads.openquake.org/pkgs/windows/oq-engine/)
43. [Release Notes — OpenQuake Engine devel. (3.26.0) documentation](https://docs.openquake.org/oq-engine/master/manual/release-notes/index.html)
44. [GitHub - luigicesarini/SMART: Repository of the code developed during the SMART project.](https://github.com/luigicesarini/SMART)
45. [GitHub - GFDRR/CCDR-tools: Geoanalytics for climate and disaster risk screening · GitHub](https://github.com/GFDRR/CCDR-tools)
46. [GitHub - GFDRR/thinkhazard: ThinkHazard! · GitHub](https://github.com/GFDRR/thinkhazard)
47. [IRI](https://iri.columbia.edu/news/improving-risk-indicators-introducing-the-next-generation-drought-index-project/)
48. [PHOTO CREDIT: MINUSTAH The CCRIF Excess Rainfall (XSR) Model and XSR Product](https://www.ccrif.org/sites/default/files/riskprofiles/XSR3.0_Annex1_r1.pdf)
49. [The CCRIF Excess Rainfall (XSR) Model and XSR Product](https://www.ccrif.org/sites/default/files/publications/XSR_CRP_Annex1_XSR2.0_Model.pdf)
50. [Africa RiskView: Introduction](https://www.africanriskcapacity.org/2016/10/31/africa-riskview-introduction/)
51. [Africariskview](https://africariskview.org/content/license-en.html?v=8dd89f11-eb15-4710-a626-9fd8bdaf1b2a)
52. [Africa RiskView](https://www.arc.int/africa-riskview)
53. [AFRICA RISKVIEW SOFTWARE SUITE](https://www.arc.int/sites/default/files/2021-09/Africa-RiskView-Software-brochure.pdf)
54. [Africa RiskView: Methodology](https://arc.int/news/africa-riskview-methodology)
55. [Weather Index Insurance Education Tool User Guide](http://wiiet.iri.columbia.edu/WIIET/UserGuide/en_US/UserGuide.html)
56. [3\. WIIET Exercise 3: Moving from Initial Pricing to Market Pricing — Index Insurance Sample Educational Tools 2.0.0 documentation](https://wiiedu.iri.columbia.edu/materials/updated_educationalMat/html/wiiet/wiiet_initialtomarketpricing_Web.html)
57. [1 Satellite Precipitation–based Extreme Event Detection for Flood](https://discovery.ucl.ac.uk/id/eprint/10161613/1/Vecere_et_al.pdf)
58. [Satellite precipitation–based extreme event detection for flood index insurance - ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741)
59. [Made to measure: why FloodFlash chose IoT sensors to power our parametric insurance cover - FloodFlash Commercial Flood Insurance](https://floodflash.co/made-to-measure-why-floodflash-chose-iot-sensors-to-power-our-parametric-cover/)
60. [Cat Bond Primer](https://impact.wharton.upenn.edu/wp-content/uploads/2023/08/Cat-Bond-Primer-July-2021.pdf)
61. [A Strategy for a Parametric Flood Insurance Using Proxies - NASA/ADS](https://ui.adsabs.harvard.edu/abs/2017AGUFM.H13O..08H/abstract)
62. [A Review of Trigger Index Construction Methods for Index-Based Flood Insurance](https://doi.org/10.3390/w18111274)
63. [Understanding CCRIF](https://www.ccrif.org/sites/default/files/publications/technical-materials/Understanding_CCRIF_March_2015.pdf)
64. [CCRIF SPC](https://www.cepal.org/sites/default/files/events/files/use_of_geo-spatial_technologies_-_case_study_ccrif_spc.pdf)
65. [Chapter 2 Index-based Insurance Design for Climate and Weather Risk Management: A Review](https://link.springer.com/content/pdf/10.1007/978-3-031-80574-5_2.pdf)
66. [Monopoly Pricing of Weather Index Insurance](https://arxiv.org/pdf/2512.01623)
67. [Resilience-Oriented Parametric Insurance Design for Power Systems Under Extreme Weather](https://arxiv.org/pdf/2608.15023)
68. [A Probabilistic Paradigm for the Parametric Insurance of ...](https://empslocal.ex.ac.uk/people/staff/dbs202/publications/2018/figueiredoetal.pdf)
69. [Issues Paper on Index-based Insurances](https://www.iais.org/uploads/2022/01/180618-Issues-Paper-on-Index-based-Insurances-particularly-in-Inclusive-Insurance-Markets.pdf)
70. [FSI Insights on policy implementation No 62 Uncertain waters: can parametric](https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf)
71. [Basis risk parametric](https://apexinsurancebrokers.co.uk/wiki/basis-risk-parametric/)
72. [Managing Basis Risks in Weather Parametric Insurance: A Quantitative Study of Diversification and Key Influencing Factors](https://arxiv.org/pdf/2409.16599)
73. [Parametric insurance for extreme risks: the challenge of properly covering severe claims](https://arxiv.org/pdf/2301.07776)
74. [Measuring multivariate maximal tail dependence](https://arxiv.org/pdf/2605.25766)
75. [Gauging the Basis Risk of Catastrophe Bonds December 19, 2017](https://www3.ambest.com/ambv/ratingmethodology/openpdf.aspx?ubcr=1&ri=1501)
76. [New York City Launches Parametric Flood Program With Insurance, Tech Firms](https://www.insurancejournal.com/news/east/2023/03/08/711441.htm)
77. [Assisting the city of New York to help vulnerable communities recover faster](https://www.swissre.com/our-business/public-sector-solutions/case-studies/united-states-new-york-city-flood-cover.html)
78. [ICEYE natural catastrophe solutions support the development of the NYC parametric flood pilot program](https://www.prnewswire.com/news-releases/iceye-natural-catastrophe-solutions-support-the-development-of-the-nyc-parametric-flood-pilot-program-301764726.html)
79. [FLOODING IMPACTS ON HOUSEHOLD FINANCES](https://www.newyorkfed.org/medialibrary/media/outreach-and-education/climate/flooding-impacts-on-household-finances-insights-from-focus-groups-in-new-york-city)
80. [Harnessing Community Insurance: Lessons from an Innovative Post-Flood Assistance Program in NYC - Market Forces](https://blogs.edf.org/markets/2023/11/02/harnessing-community-insurance-lessons-from-nycs-innovative-post-flood-assistance-program/)
81. [Could NYC's community-based flood insurance be a model? - Marketplace](https://www.marketplace.org/story/2024/10/23/ny-nonprofit-is-piloting-community-based-flood-insurance-could-it-be-a-model)
82. [A California City Is Pioneering Urban-Scale Insurance for Climate Disasters](https://www.claimsjournal.com/news/national/2025/03/13/329435.htm)
83. [How FloodFlash are Bringing Parametric Insurance into the Mainstream](https://thefintechtimes.com/how-floodflash-are-bringing-parametric-insurance-into-the-mainstream/)
84. [How FF works US - FloodFlash Commercial Flood Insurance](https://floodflash.co/us/how-ff-works-us/)
85. [Home](https://floodflash.co/)
86. [Parametric Flood Insurance](https://ukgbc.org/resources/parametric-flood-insurance/)
87. [Of sensors, stats & parametric satellites](https://floodflash.co/satellite-data-in-parametric-insurance/)
88. [Fremont, California adopts parametric insurance for flood risks](https://www.theinsurer.com/parametric-insurer/news/fremont-california-adopts-parametric-insurance-for-flood-risks-2025-03-12/)
89. [How AI Helped a California City Insure Against Flood Risk](https://www.governing.com/resilience/how-ai-helped-a-california-city-insure-against-flood-risk)
90. [Floodbase](https://www.floodbase.com/case-studies/a-bay-area-city-pioneers-urban-scale-insurance-for-climate-disasters)
91. [U.S. Municipalities are battling growing flood risk with innovative insurance solutions](https://www.instech.co/knowledge-centre/u-s-municipalities-are-battling-growing-flood-risk-with-innovative-insurance-solutions/)
92. [Covered Area Rainfall Event (17/09/2025 to 19/ ...](https://www.ccrif.org/sites/default/files/publications/eventreports/20250926_CCRIF_XSR_EventBriefing_HTI_CARE_17-19Sep2025_Final.pdf)
93. [Session 2: Interrogating the Policy Endorsements for TC](https://www.ccrif.org/sites/default/files/2024-cari-reg-workshop/Day2/Day2-Session2-PolicyEndorsements.pdf)
94. [Technical Report August 2024](https://www.allianz.com/content/dam/onemarketing/azcom/Allianz_com/sustainability/Project-C5.23-ISF-Ghana-Parametric-Flood-Solution-Technical-Report-ForPublication.pdf)
95. [AI parametric insurance claims triggers](https://www.blits.ai/ai-use-cases/parametric-claims-triggering)
96. [FloodNet: Low‐Cost Ultrasonic Sensors for Real‐Time Measurement of Hyperlocal, Street‐Level Floods in New York City - Mydlarz - 2024 - Water Resources Research - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2023WR036806)
97. [Modelled hazard data for parametric triggers](https://www.instech.co/knowledge-centre/modelled-hazard-data-for-parametric-triggers-the-parametric-post-issue-52/)
98. [A Hybrid Machine Learning Framework for Predicting Hurricane Losses in Parametric Insurance with Highly Imbalanced Data](https://doi.org/10.3390/a19010015)
99. [Federated Learning for the Design of Parametric Insurance Indices under Heterogeneous Renewable Production Losses](https://arxiv.org/pdf/2601.12178)
100. [Data-driven Parametric Insurance Framework Using Bayesian Neural Networks](https://arxiv.org/html/2209.05307)
101. [1 A Spatial-temporal Graph Deep Learning Model for Urban Flood Nowcasting](https://arxiv.org/pdf/2111.08450)
102. [Urban Incident Prediction with Graph Neural Networks: Integrating Government Ratings and Crowdsourced Reports](https://arxiv.org/pdf/2506.08740)
103. [FloodNet: Low‐Cost Ultrasonic Sensors for Real‐Time ...](https://repository.library.noaa.gov/view/noaa/68675/noaa_68675_DS1.pdf)
104. [Bayesian Modeling of Zero-Shot Classificationsfor Urban Flood Detection](https://arxiv.org/html/2503.14754v1)
105. [Improving flood detection with large-scale dashboard camera data](https://www.nature.com/articles/s41467-026-75938-1)
106. [Developing a Framework to Optimize Floodnet Sensor ...](https://rosap.ntl.bts.gov/view/dot/68526/dot_68526_DS1.pdf)
107. [‘Ground truth’: Flood monitoring tool gives NYS residents a voice](https://news.cornell.edu/stories/2025/10/ground-truth-flood-monitoring-tool-gives-nys-residents-voice)
108. [NYC Flood Data](https://seagrant.sunysb.edu/floodinfonyc/)
109. [Disaster mapping from satellites: damage detection with crowdsourced point](https://arxiv.org/pdf/2111.03693)
110. [Learning From Crowdsourced Noisy Labels: A Signal Processing Perspective](https://arxiv.org/pdf/2407.06902)
111. [Spectral Methods meet EM: A Provably Optimal Algorithm for Crowdsourcing](https://proceedings.neurips.cc/paper_files/paper/2014/file/700c82b01b20a5e3e160dab2e511c48a-Paper.pdf)
112. [Social Media Integration of Flood Data: A Vine Copula-Based Approach](https://arxiv.org/pdf/2104.01869)
113. [A combination of social media and satellite data improves flood monitoring in China](https://www.nature.com/articles/s43247-026-03403-4)
114. [Fusing remote and social sensing data for flood impact mapping - Akhtar - 2024 - AI Magazine - Wiley Online Library](https://onlinelibrary.wiley.com/doi/10.1002/aaai.12196)
115. [Issues Paper on Index-based Insurances](https://www.iais.org/uploads/2022/01/171116-Draft-Issues-Paper-on-Index-Based-Insurances.pdf)
116. [eiopa staff paper on measures to improve the insurability of](https://www.eiopa.europa.eu/system/files/2023-09/EIOPA-21-046_eiopa-staff-paper-on-measures-to-improve-insurability.pdf)
117. [Annual Report 2023](https://www.eiopa.europa.eu/document/download/3bc0b36b-d143-4315-b7d6-9d8dbb29e8c2_en?filename=eiopa-annual-report-2024.pdf&amp=&prefLang=it)
118. [Additional Information Rating Natural Catastrophe Bonds Analytical Contact](https://www3.ambest.com/ambv/ratingmethodology/openpdf.aspx?ubcr=1&ri=1039)
119. [Policy report February 2025 Financing the unpredictable: What role could](https://cetex.org/wp-content/uploads/2025/02/Financing-the-unpredicatable_sovereign-catastrophe-bonds_disaster-risk-management.pdf)
120. [Barrieu, Pauline , Braun, Alexander & Makariou, Despoina (2024) Catastrophe](https://researchonline.lse.ac.uk/id/eprint/128353/1/Handbook_of_Insurance_CatastropheBonds_Barrieu_Braun_Makariou.pdf)
121. [Modeling Fundamentals: So You Want to Issue a Cat Bond](https://www.verisk.com/blog/modeling-fundamentals-so-you-want-to-issue-a-cat-bond/)
122. [Captive Insurance Times feature article](https://www.captiveinsurancetimes.com/specialistfeatures/specialistfeature.php?specialist_id=451&navigationaction=features&newssection=features)
