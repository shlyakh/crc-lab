# Parametric Flood Insurance Frameworks: Verified Reference (2020–2026)

Nov 29, 2026 · @Yuri Shlyakhter

## Summary

No framework published between 2020 and November 2026 gives a complete urban pluvial pipeline validated against observed losses or claims. The pieces exist in three separate traditions that rarely cite each other: catastrophe-model engineering, actuarial contract theory, and earth-observation index validation.

This document consolidates the frameworks found in two literature searches. Twelve of the papers have been checked against their full text; the others rely on abstracts or the earlier survey. The search covered all flood types plus peril-agnostic frameworks, and no thesis meeting the criteria was found.

Three entries changed materially after the full-text check:

- **Wu et al. 2023 (Henan)** is weaker than first recorded. It works at province scale, sizes the payout from an estimated loss, and does not validate the trigger or payout against observed outcomes.
- **Tellman et al. 2022** uses hydrodynamic model output for Bangladesh, not satellite data. Only its Argentine series is satellite-derived.
- **Lopez & Nkameni (arXiv 2507.18240)** is a cyber-insurance paper about demand and solvency, with low transfer to flood.

The most useful methods for an urban pluvial design remain:

- **Tail-constrained optimisation:** Miki et al. 2025 jointly optimise threshold and payout, minimising expected overpayment subject to a tail-shortfall constraint.
- **Modelled basis-risk loop:** Steinmann et al. 2023 rank product options by modelled damage minus payout.
- **Sensor placement on an urban surrogate:** Cheng et al. 2026 and Tran et al. 2026 place depth sensors using an emulator of a 2D urban flood model in Detroit.

## Verification status

Twelve papers were checked against the uploaded PDFs by targeted reading of the relevant sections, not cover to cover. Every other entry carries the confidence of its source search.

| Level | Meaning | Entries |
| --- | --- | --- |
| Full text | Checked against the PDF on 29 November 2026 | Miki 2025; Hartati 2026; Chen 2026 (*Risks*); Wu 2023; Chen, Lu, Zhang & Zhu; Lopez & Nkameni 2507.18240; Cesarini 2021; Thomas 2023; Tellman 2022; Saunders 2025; Cheng 2026; Tran 2026 |
| Partial text | Introduction and setup read by the search | Lopez & Nkameni 2507.18207 |
| Abstract only | Abstract, metadata or search snippets | Louaas & Picard 2026; Gao, Yang & Liu 2024; Pabari et al. 2023; Rabehaja 2024; FSI–IAIS 2024; Pleterski 2025; ECLAC 2026; Wharton 2020 |
| Earlier survey | Carried over from the first survey, not re-read | Figueiredo 2018; Steinmann 2023; Jakarta study; Allianz Ghana and EDF New York reports; Zhang, Tan & Weng 2019; expectile papers; Vecere 2021 |

For the advance-online PDF of Chen, Lu, Zhang & Zhu, the volume and page numbers (70(7):4306–4327) could not be confirmed. Preprint publication status is unconfirmed for every arXiv and EGUsphere entry.

## Framework entries

Entries are grouped by family. Each gives what the framework does, its data, how basis risk is measured and validated, code availability, stated limitations, and how well it transfers to urban pluvial flooding.

### A. End-to-end design pipelines

**A1. Miki et al. 2025, tsunami basis-risk optimisation** ([npj Natural Hazards 2:67](https://doi.org/10.1038/s44304-025-00127-x); peer-reviewed; full text checked)

- **What it does:** optimises payment threshold and payout per structure by Bayesian optimisation, starting from a commercial 3.0 m tsunami-height trigger. It compares tide-gauge height, offshore wave-gauge height and on-land inundation depth as indices.
- **Data:** 225 Japan Trench earthquake scenarios and 643 port structures at Sendai Port, with fragility functions and replacement costs.
- **Basis risk:** negative basis risk is the tail value-at-risk of shortfall at the 0.999 level; positive basis risk is expected overpayment. The objective minimises expected overpayment subject to the parametric tail shortfall not exceeding that of an indemnity policy (10% deductible, 50% limit).
- **Results:** expected overpayment falls 60.9% on average across the portfolio. For one illustrative structure it falls from 11.2% to 10.0% of replacement cost.
- **Pricing:** premium is a linear proxy on expected loss only.
- **Validation:** modelled losses only.
- **Code:** none offered; the fragility dataset is public. The paper declares no competing interests, although three authors are at Swiss Re.
- **Limitations (authors):** results rest on synthetic losses and may not reflect real claims; uncertainty terms are assumed spatially independent.
- **Urban pluvial transfer:** High for the method, low for the hazard module.

**A2. Hartati et al. 2026, traceable grid-based earthquake pricing** ([EGUsphere preprint](https://doi.org/10.5194/egusphere-2026-2681); preprint under review; full text checked)

- **What it does:** runs four modules on a 1° × 1° grid: annual hazard, a simulated grid loss table (20,000 draws), contract calibration, and a basis-risk check fed back before the premium is set.
- **Contract:** a piecewise-linear payout attaching at a 10% annual probability and exhausting at 2%, capped at the 95th-percentile loss.
- **Data:** USGS catalogue for Indonesia, 1925–2025 (84,774 events, 623 active grids); exposure allocated from provincial output.
- **Basis risk:** a five-part vector: bias, mean absolute error, loss–payout correlation, expected underpayment, and probability of underpayment. Loss and payout are computed from the same draw.
- **Pricing:** premium is loaded expected payout plus a tail loading; the ratio of premium to expected payout sits in a 5.87–6.13 band.
- **Validation:** modelled only. The authors state it is not backtested against historical losses.
- **Code:** Python and two Colab notebooks, with a Zenodo deposit pending and a temporary Drive mirror. It depends on OpenQuake 3.18.0. No software licence is stated.
- **Limitations (authors):** coarse exposure proxy, generic vulnerability curve, no backtesting.
- **Urban pluvial transfer:** Medium. The basis-risk feedback and auditability ideas carry over; the grid is far too coarse.

**A3. Chen et al. 2026, dual-parameter cat-in-a-grid** ([Risks 14(9):196](https://doi.org/10.3390/risks14090196); peer-reviewed; full text checked)

- **What it does:** adds a second storm parameter (radius of maximum wind or central pressure) to a wind-speed trigger, either by stratifying events or with a bivariate cubic polynomial loss function.
- **Data:** a proprietary stochastic catalogue for Jamaica (10,000 years, 143,490 events, 1.9% with positive loss).
- **Basis risk:** R², root mean squared error and mean absolute error against modelled loss under 5-fold cross-validation, plus exceedance-probability curves.
- **Validation:** modelled loss, plus an illustrative check on six historical storms where all models overestimate the largest events.
- **Code:** models available on request; the catalogue is not public. Three authors are at Guy Carpenter.
- **Limitations (authors):** one catalogue, one country; cubic polynomials may miss tail nonlinearity.
- **Urban pluvial transfer:** Medium. Intensity plus a second shape parameter maps onto rainfall intensity plus duration or extent.

**A4. Wu et al. 2023, Henan tiered compensation** ([Sustainability 15(15):11639](https://doi.org/10.3390/su151511639); peer-reviewed; full text checked)

- **What it does:** estimates flood loss per pixel from a water index, then applies a rainfall trigger of 50 mm in 24 hours with tiered compensation by rainfall level.
- **Scale:** prefecture-level cities across Henan Province for the July 2021 rainstorm, not within a city.
- **Data:** MODIS (MOD09A1) imagery, elevation data, and daily rainfall from 116 stations for 1970–2021.
- **Payout:** the estimated loss is the input to the payout function, so rainfall sets the tier and the loss model sets the amount.
- **Validation:** estimated provincial loss (CNY 110.20 billion) is within 10% of the official figure. The reported R² of 0.98 compares modelled compensation with a benchmark of 30% of losses; it is not a test against observed outcomes. No official per-city flooded-area data were available.
- **Pricing:** none.
- **Code:** data on request.
- **Limitations (authors):** one water-extraction method only; policyholder behaviour and premium expectations not considered.
- **Urban pluvial transfer:** Medium. It is rainfall-triggered, but aggregate and unvalidated at trigger level.

**A5. Steinmann et al. 2023, CLIMADA framework** ([Environment Systems and Decisions](https://link.springer.com/article/10.1007/s10669-023-09934-x); peer-reviewed; earlier survey)

- **What it does:** a peril-agnostic pipeline covering all five stages, ranking product options by the root mean squared error of modelled damage minus payout.
- **Code:** open source within CLIMADA.
- **Limitations:** modelled basis risk only; no urban pluvial hazard set.
- **Urban pluvial transfer:** Medium to High.

**A6. Figueiredo et al. 2018, probabilistic trigger** ([Risk Analysis 38:2400–2414](https://empslocal.ex.ac.uk/people/staff/dbs202/publications/2018/figueiredoetal.pdf); peer-reviewed; lineage paper, earlier survey)

- **What it does:** replaces deterministic triggers with a modelled probability of loss given the index.
- **Urban pluvial transfer:** Medium. It needs an urban loss-event record.

**A7. Jakarta compound trigger** ([Statistika](https://doi.org/10.29313/statistika.v25i2.8247); peer-reviewed; earlier survey)

- **What it does:** combines rainfall, duration and affected neighbourhood counts with extreme-value models and a vine copula; includes pricing with a 20% loading.
- **Validation:** 84 monthly observations, 2014–2020; reported basis risk of 18%.
- **Urban pluvial transfer:** High in peril terms, on a short record.

**A8. Allianz Ghana and EDF New York reports** ([Ghana technical report](https://www.allianz.com/content/dam/onemarketing/azcom/Allianz_com/sustainability/Project-C5.23-ISF-Ghana-Parametric-Flood-Solution-Technical-Report-ForPublication.pdf); [EDF report](https://www.edf.org/sites/default/files/2023-11/Harnessing%20Risk%20Transfer%20Report%20Final.pdf); institutional; earlier survey)

- **What they do:** document two urban flood designs, an excess-rainfall product and a flood-footprint product.
- **Urban pluvial transfer:** High.

### B. Optimal contract and payout theory

**B1. Chen, Lu, Zhang & Zhu, neural-network index insurance** ([Management Science](https://doi.org/10.1287/mnsc.2023.4902); peer-reviewed; full text checked)

- **What it does:** embeds a neural network inside an expected-utility maximisation to learn the payout as a function of many weather indices, with premium and subsidy analysis.
- **Data:** county-level corn production for Illinois (84 counties over 94 years, 7,869 county-years) and 72 weather indices.
- **Basis risk:** compared with piecewise-linear, quadratic and cubic contracts against observed yield losses. The selected network (three hidden layers of 64, 64 and 16 neurons) improves utility by 14.35% in the test sample.
- **Code:** data files and online appendices in the journal supplement.
- **Urban pluvial transfer:** Medium. It needs a loss panel, which urban pluvial work lacks.

**B2. Louaas & Picard 2026, optimal design under dependent basis risk** ([Geneva Risk and Insurance Review 51:173–200](https://doi.org/10.1057/s10713-026-00113-x); peer-reviewed; abstract only)

- **What it does:** characterises the optimal contract when basis risk depends on the index, yielding a deductible conditioned on observable parameters.
- **Urban pluvial transfer:** Medium. Pluvial basis risk depends strongly on local drainage and topography.

**B3. Lopez & Nkameni, hybrid indemnity plus parametric layer** ([arXiv 2507.18207](https://arxiv.org/abs/2507.18207); preprint; partial text)

- **What it does:** calibrates a parametric layer above an indemnity limit for heavy-tailed losses, using a criterion based on the ratio of compensation to loss.
- **Data:** United States tornado losses.
- **Urban pluvial transfer:** Medium, for layered municipal programmes.

**B4. Lopez & Nkameni, index insurance under demand and solvency constraints** ([arXiv 2507.18240](https://arxiv.org/abs/2507.18240); preprint; full text checked)

- **What it does:** models the choice between index and indemnity cover under exponential utility, derives conditions for portfolio solvency through a bound on ruin probability, and proposes a hybrid product in which the index does not apply when basis risk is too high.
- **Data:** a synthetic database of 10,000 cyber business-interruption claims, [published on GitHub](https://github.com/dnkameni/cyber_cloud_interruption) (licence not checked).
- **Limitations (authors):** exponential utility is a simplification; the example illustrates the method and is not a demand estimate.
- **Urban pluvial transfer:** Low to Medium. It addresses viability, not trigger design.

**B5. Expectile payment schemes** ([arXiv 2505.02607](https://arxiv.org/abs/2505.02607); [arXiv 2604.21372](https://arxiv.org/abs/2604.21372); preprints; earlier survey)

- **What they do:** show that conditional expectiles of loss given the index are optimal under an asymmetric quadratic basis-risk loss, and treat the choice of weighting.
- **Urban pluvial transfer:** Medium to High. Peril-agnostic, but needs a conditional loss model.

**B6. Zhang, Tan & Weng 2019 and its 2026 extension** (*ASTIN Bulletin* 49(2); [North American Actuarial Journal 2026](https://www.tandfonline.com/doi/abs/10.1080/10920277.2026.2648974); peer-reviewed; earlier survey)

- **What they do:** utility-based optimal index design under a premium constraint, the root of the contract-theory line.
- **Urban pluvial transfer:** Medium.

### C. Index construction and validation

**C1. Cesarini et al. 2021, machine learning for weather index insurance** ([NHESS 21:2379–2405](https://doi.org/10.5194/nhess-21-2379-2021); peer-reviewed; full text checked)

- **What it does:** treats the trigger as a binary classifier of flood and drought events, comparing neural networks and support vector machines with logistic regression.
- **Data:** six satellite rainfall datasets and reanalysis soil moisture for the Dominican Republic, 2000–2019.
- **Ground truth:** an event catalogue built from several disaster databases. Only events reported by more than one source were kept.
- **Basis risk:** classification error. Best flood F1 is 0.57 for the neural network and 0.55 for the support vector machine, against 0.43 for logistic regression.
- **Code:** none stated; input datasets are public.
- **Urban pluvial transfer:** Medium to High. The approach suits events labelled from reports or claims, subject to label noise.

**C2. Thomas et al. 2023, assessing remote sensing algorithms** ([IEEE JSTARS 16:2589–2604](https://doi.org/10.1109/JSTARS.2023.3244098); peer-reviewed; full text checked)

- **What it does:** sets six criteria for a satellite flood index: a consistent time series, timely payments, a record of at least 15 years, spatial accuracy, temporal consistency, and correlation with damage.
- **Data:** Sentinel-1 radar (10 m, roughly weekly) and MODIS for Bangladesh; PlanetScope imagery, river levels and government damage data as references.
- **Basis risk:** three proxies. The adapted algorithm scores F1 of 0.925 for spatial accuracy, rank correlation of 0.752 with river levels, and R² of 0.43 against damage data from 15 unions.
- **Code:** [GitHub repository](https://github.com/mitchellthomas1/S1-Flood-Bangladesh), with no licence file observed.
- **Limitations (authors):** the Sentinel-1 record is too short to price from.
- **Urban pluvial transfer:** Medium. The criteria carry over; radar struggles with shallow, short-lived urban ponding.

**C3. Tellman et al. 2022, fractional flooded area** ([Earth's Future 10(3)](https://doi.org/10.1029/2021EF002418); peer-reviewed; full text checked)

- **What it does:** fits bounded Beta distributions (two and four parameters) to annual maximum fractional flooded area, with bootstrap uncertainty, and prices a contract including a loading for that uncertainty.
- **Data:** for Bangladesh, national hydrodynamic model output for 1975–2019; for the Rio Salado basin in Argentina, a MODIS series for 2001–2016. Data are [on HydroShare](https://www.hydroshare.org/resource/aafd32f20dbe4d09bddfd8cdd8fb6061/).
- **Basis risk:** no loss-based metric. It treats uncertainty in the exceedance probability as the source of basis risk it addresses.
- **Code:** R packages are named; no repository is given.
- **Limitations (authors):** nonstationarity from climate change and adaptation.
- **Urban pluvial transfer:** Medium. Bounded-index statistics suit a fraction-of-cells-flooded index.

**C4. Saunders et al. 2025, sensitivity to data choice** ([Earth's Future 13(9)](https://doi.org/10.1029/2025EF005966); peer-reviewed; full text checked)

- **What it does:** runs a simulated index programme for Bangladesh on five candidate datasets: gridded rainfall, river height, modelled inundation, and two satellite water-extent products.
- **Data:** 20 monsoon seasons, national scale and eight divisions. Data are [on CyVerse](https://doi.org/10.25739/96jc-vm09).
- **Basis risk:** accuracy, timeliness and uncertainty of payouts, with agreement between indices measured by the Jaccard coefficient.
- **Results:** river-height and satellite indices paid in both extreme years (2004, 2007); rainfall paid in one. The newer satellite index paid about one week earlier with 21% lower uncertainty.
- **Validation:** against known extreme years, not household losses.
- **Urban pluvial transfer:** Medium. The multi-index comparison is reusable for gauge, radar, sensor and modelled-footprint triggers.

**C5. Pabari et al. 2023, flood events from news media** ([arXiv 2312.14943](https://arxiv.org/abs/2312.14943); preprint; abstract only)

- **What it does:** builds a corpus of 39,777 Bangladeshi news articles and classifies flood reports; the best classifier reaches F1 of 93.6.
- **Urban pluvial transfer:** Medium to High as a data source. It builds a report stream, not a fusion model.

**C6. Rabehaja et al. 2024, multiple sources of truth** ([IEEE Transactions on Services Computing](https://researchers.mq.edu.au/en/publications/a-blockchain-based-approach-for-parametric-insurance-under-multip/); peer-reviewed; abstract only)

- **What it does:** aggregates several trigger data feeds through trust scores.
- **Urban pluvial transfer:** Medium.

**C7. Vecere et al. 2021, satellite precipitation event detection** ([IJDRR](https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741); peer-reviewed; earlier survey)

- **What it does:** detects flood events from satellite rainfall with combined thresholds, for the Philippines.
- **Urban pluvial transfer:** Medium. Rainfall-based but coarse.

### D. Basis-risk structure

**D1. Gao, Yang & Liu 2024, diversification and basis risk** ([arXiv 2409.16599](https://arxiv.org/abs/2409.16599); preprint; abstract only)

- **What it does:** simulates portfolios of station-triggered contracts and relates basis risk to the ratio of exposure–station distance to hazard-footprint radius, with a turning point at 0.85.
- **Basis risk:** binary disagreement between payout and loss, against simulated losses.
- **Urban pluvial transfer:** High conceptually. The ratio governs gauge or sensor density for small convective cells.

### E. Monitoring-network design

**E1. Cheng et al. 2026, sensor placement by optimal experimental design** ([arXiv 2608.21182](https://arxiv.org/abs/2608.21182); preprint; full text checked)

- **What it does:** ranks 2,576 candidate sensor sites by expected information gain, comparing learning about model parameters with learning about specified flood predictions.
- **Data:** a 1.9 km² domain in Warren, metropolitan Detroit, for the August 2014 storm, with a neural-network surrogate of the tRIBS-Urban model.
- **Key result:** point-depth targets favour nearby sites; regional-average and regional-maximum targets can favour distant ones.
- **Limitations (authors):** one event, one sensor, six uncertain parameters with rainfall fixed.
- **Code:** data on request.
- **Urban pluvial transfer:** High. Setting the target to a contract's payout statistic would make this a basis-risk-oriented method; the paper does not do so.

**E2. Tran et al. 2026, inundation monitoring and forecasting** ([Journal of Hydrology 674:135520](https://www.sciencedirect.com/science/article/pii/S0022169426006177); peer-reviewed; full text checked)

- **What it does:** generates 200 stochastic rainfall scenarios, runs them through tRIBS-Urban, trains a vision-transformer surrogate, and places up to 10 sensors to reconstruct the inundation map.
- **Data:** the same 1.9 km² Warren domain; radar rainfall, 36 rain gauges and 0.6 m lidar.
- **Accuracy:** surrogate error of about 0.15 m at 1 to 12 hour lead times.
- **Limitations (authors):** a synthetic study with no field inundation observations; rainfall forecasts are assumed known.
- **Urban pluvial transfer:** High. It is the closest found to a stochastic pluvial event set with an emulator, with no insurance content.

### F. Conceptual and governance frameworks

**F1. FSI–IAIS Insights No. 62** ([December 2024](https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf); institutional working paper; abstract only)

- **What it does:** describes trigger, index and payout as the three design elements and discusses basis risk qualitatively. It gives no quantitative standard.

**F2. Pleterski 2025, legal and governance pathways** ([Sustainability 17(21):9643](https://www.mdpi.com/2071-1050/17/21/9643); peer-reviewed review; abstract only)

- **What it does:** proposes narrow pilots with publicly sourced triggers, version-controlled calculations, pre-tested basis-risk disclosures and auditable settlements, for Slovenia and Croatia.

**F3. ECLAC 2026, Caribbean flood and drought framework** ([ECLAC report](https://www.cepal.org/en/publications/90295-designing-parametric-flood-and-drought-insurance-framework-caribbean-farmers-and); institutional report; abstract only)

- **What it does:** designs a dual trigger for excess rain (a hurricane affecting the country and rainfall above a confidence bound) with risk ceded to a catastrophe bond.

**F4. Wharton 2020, parametric microinsurance proof of concept** ([Wharton Risk Center report](https://impact.wharton.upenn.edu/wp-content/uploads/2023/07/Proof-of-Concept-report-2020.pdf); working paper; abstract only)

- **What it does:** proposes an aggregator that buys the policy and disburses to low-income households, treating basis risk as an equity issue.

## Comparison matrix

Only Hartati 2026 and the Jakarta study cover all five stages including pricing, and neither is validated against claims. Stage columns show ✔ covered, ◐ partial, – absent. Validation shows what payouts or indices were tested against.

| Framework | Type | Peril and place | Index | Threshold | Payout | Pricing | Validated against | Code or data | Urban pluvial transfer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Miki 2025 | Pipeline | Tsunami, Sendai | ✔ | ✔ | ✔ | ◐ | Modelled loss | Fragility data public; no code | High (method) |
| Hartati 2026 | Pipeline | Earthquake, Indonesia | ✔ | ✔ | ✔ | ✔ | Modelled loss | Python and Colab; deposit pending | Medium |
| Chen 2026 (*Risks*) | Pipeline | Cyclone, Jamaica | ✔ | ✔ | ✔ | – | Modelled loss; six historical storms | On request; catalogue proprietary | Medium |
| Wu 2023 | Pipeline | Rainstorm, Henan cities | ✔ | ✔ | ✔ | – | Aggregate official loss (loss model only) | Data on request | Medium |
| Steinmann 2023 | Pipeline | Cyclone; peril-agnostic | ✔ | ✔ | ✔ | ◐ | Modelled loss | Open source (CLIMADA) | Medium to High |
| Figueiredo 2018 | Pipeline | Multi-hazard | ✔ | ✔ | ✔ | ◐ | Modelled events | Not verified | Medium |
| Jakarta study | Pipeline | Urban flood, Jakarta | ✔ | ✔ | ✔ | ✔ | Event records, 2014–2020 | Not verified | High |
| Allianz Ghana; EDF New York | Implementation reports | Urban flood | ✔ | ✔ | ✔ | ◐ | Modelled loss; historical events | Not verified | High |
| Chen, Lu, Zhang & Zhu | Component | Weather and crops, Illinois | ✔ | ◐ | ✔ | ✔ | Observed yield loss | Data in journal supplement | Medium |
| Louaas & Picard 2026 | Component | Generic | – | ◐ | ✔ | ◐ | Theory | None | Medium |
| Lopez & Nkameni 2507.18207 | Component | Tornado, United States | ◐ | ✔ | ✔ | ◐ | Observed losses | Not verified | Medium |
| Lopez & Nkameni 2507.18240 | Component | Cyber business interruption | – | – | ◐ | ✔ | Synthetic claims | GitHub dataset | Low to Medium |
| Expectile papers | Component | Generic | – | – | ✔ | ◐ | Theory | Not verified | Medium to High |
| Cesarini 2021 | Component | Flood and drought, Dominican Republic | ✔ | ✔ | – | – | Multi-source event catalogue | Inputs public; no code | Medium to High |
| Thomas 2023 | Component | Fluvial, Bangladesh | ✔ | – | – | – | Imagery, river levels, damage in 15 unions | GitHub, no licence | Medium |
| Tellman 2022 | Component | Fluvial, Bangladesh and Argentina | ✔ | ✔ | ◐ | ✔ | None (statistical uncertainty) | HydroShare data | Medium |
| Saunders 2025 | Component | Fluvial, Bangladesh | ✔ | ✔ | ◐ | – | Extreme years 2004 and 2007 | CyVerse data | Medium |
| Pabari 2023 | Component | Flood, Bangladesh | ◐ | – | – | – | None (correlation with radar extent) | Dataset released; licence not verified | Medium to High (data) |
| Rabehaja 2024 | Component | Generic | ◐ | ✔ | ◐ | – | None | Not verified | Medium |
| Vecere 2021 | Component | Flood, Philippines | ✔ | ✔ | – | – | Event list | Not verified | Medium |
| Gao, Yang & Liu 2024 | Component | Weather, generic | – | ◐ | – | – | Simulated loss | Not verified | High (concept) |
| Cheng 2026 | Component | Urban pluvial, Detroit | – | – | – | – | None (information gain) | Data on request | High |
| Tran 2026 | Component | Urban pluvial, Detroit | – | – | – | – | None (synthetic) | Public inputs; no code | High |
| FSI–IAIS 2024 | Conceptual | Natural catastrophe | ◐ | ◐ | ◐ | – | None | Not applicable | Medium |
| Pleterski 2025 | Conceptual | Flood and earthquake, Slovenia and Croatia | ◐ | – | – | – | None | Not applicable | Medium |
| ECLAC 2026 | Conceptual | Flood and drought, Caribbean | ✔ | ✔ | ◐ | ◐ | None | None identified | Low to Medium |
| Wharton 2020 | Conceptual | Disasters, United States | – | – | ◐ | ◐ | None | Not applicable | Medium to High |

## Lineage

The frameworks fall into three traditions that rarely cite each other, plus a recent urban-monitoring line. An urban pluvial framework needs all of them, and no paper found combines them.

| Tradition | Builds-on chain | What it contributes |
| --- | --- | --- |
| Catastrophe-model engineering | Figueiredo 2018 → Steinmann 2023 → CLIMADA payout engine; Figueiredo 2018 → Cesarini 2021 → the World Bank-funded SMART framework; probabilistic hazard assessment → Miki 2025 and Hartati 2026; cat-in-a-box and cat-in-a-grid → Chen 2026 | Event sets, modelled basis risk, threshold calibration |
| Actuarial contract theory | Zhang, Tan & Weng 2019 → Chen, Lu, Zhang & Zhu; → the 2026 integrated-design paper; → Lopez & Nkameni; Louaas & Picard 2026, cited by the expectile papers | Optimal payout shapes, demand, solvency |
| Earth-observation index validation | Tellman 2022 → Thomas 2023 → Saunders 2025, with Pabari 2023 feeding the same line | Index choice, record-length limits, timeliness |
| Urban monitoring | Tran 2026 → Cheng 2026 | Surrogate flood models and sensor placement |

Three cross-links were confirmed in the full texts. Chen 2026 cites Steinmann 2023, Miki 2025 and Gao et al. as context for trigger design. Lopez & Nkameni cite Cesarini 2021 and Chen, Lu, Zhang & Zhu. Saunders 2025 adopts its bootstrap uncertainty method from Tellman 2022.

## Gap mapping

None of the eight open gaps from the first survey is fully addressed. Sensor placement (gap 4) has the most concrete progress; gaps 6 and 8 have almost none.

| Gap | Partial contributions | What is still missing |
| --- | --- | --- |
| 1. Urban pluvial trigger validated against observed losses or claims | Jakarta study (affected-neighbourhood counts); Wu 2023 (rainfall trigger, loss model checked against one aggregate figure) | Any test of trigger or payout against claims or household losses |
| 2. Latent-class fusion of noisy reports for ground truth | Cesarini 2021 (events kept only if reported by more than one source); Thomas 2023 (convergence of evidence); Saunders 2025 (agreement between indices); Pabari 2023 (news as a source); Rabehaja 2024 (trust-weighted feeds) | A probabilistic model estimating each source's error rates |
| 3. Emulator of an urban 2D model for event sets or real-time footprints | Tran 2026 (200 stochastic rainfall scenarios, vision-transformer surrogate); Cheng 2026 (neural surrogate) | Scenarios beyond one storm setting; emulator error carried through to basis risk |
| 4. Sensor density and placement to minimise basis risk | Cheng 2026 (single sensor, by information gain); Tran 2026 (up to 10 sensors, for map reconstruction); Gao, Yang & Liu 2024 (distance-to-footprint ratio); Miki 2025 (effect of observation-point location) | Placement targeted at a contract's payout statistic |
| 5. Operational basis risk of on-request footprint triggers | Thomas 2023 (timeliness and record-length criteria); Saunders 2025 (payout timing differs by weeks between indices) | Analysis of missed requests, latency and agent conflict |
| 6. Open urban pluvial hazard set or benchmark | Steinmann 2023 (open stack, no pluvial set); Thomas 2023 and Pabari 2023 (public code or data, fluvial) | An open dataset pairing urban rainfall, depth and loss |
| 7. Quantitative regulatory standard for basis risk | Miki 2025 (tail shortfall no worse than indemnity); Hartati 2026 (recalibrate when the basis-risk vector exceeds a threshold; segmentation rule); FSI–IAIS 2024 and Pleterski 2025 (disclosure) | A metric and threshold adopted by any regulator |
| 8. Bias-aware payout equity | Pleterski 2025 (fairness safeguards); Wharton 2020 (aggregator model) | Reporting bias carried into calibration or payout |

Five further gaps emerged from the framework search:

1. **No joint optimisation for flood.** Index, threshold and payout are jointly optimised under a tail constraint for tsunami (Miki 2025), with no flood analogue found.
2. **No standard basis-risk metric.** Frameworks use binary disagreement, root mean squared error, tail shortfall plus expected overpayment, compensation-to-loss ratio, a five-part vector, and proxy scores. Results are not comparable.
3. **Record length against resolution.** High-resolution sensors lack the 15-year history needed for pricing, and no framework splices short fine records with long coarse ones.
4. **Validation stops at extreme years or aggregate losses.** Household and asset-level outcomes are absent even in the strongest index studies.
5. **Weak reproducibility.** Of the twelve papers checked in full, only Thomas 2023 links a code repository, and it has no licence file. Hartati 2026 promises a deposit; Lopez & Nkameni publish a dataset only.

## Corrections log

The full-text check on 29 November 2026 changed three entries materially and filled in details for the others. Thomas 2023 and Cheng 2026 were confirmed as first recorded.

| Entry | Earlier record | What the full text shows |
| --- | --- | --- |
| Wu 2023 | Urban flood; optical imagery; R² of 0.98 as model fit; rated High for peril | Province-scale across prefecture-level cities; MODIS imagery; R² compares modelled compensation with a 30%-of-loss benchmark; payout sized from estimated loss; rating lowered to Medium |
| Tellman 2022 | Satellite inundation series for both regions | Bangladesh series is hydrodynamic model output for 1975–2019; only the Rio Salado series is MODIS (2001–2016); data on HydroShare |
| Lopez & Nkameni 2507.18240 | Contents unverified; unrated | Cyber business interruption; demand under exponential utility, solvency conditions and a hybrid product; synthetic dataset on GitHub; rated Low to Medium |
| Hartati 2026 | Code not verified; validation target unclear | Python and Colab code with deposit pending; five-part basis-risk vector; piecewise-linear payout; explicitly not backtested |
| Chen 2026 (*Risks*) | Validated against modelled loss only | Also an illustrative check on six historical storms; catalogue proprietary; models on request |
| Saunders 2025 | 21% figure from a search snippet; data deposit not verified | 21% confirmed in the version of record; data on CyVerse |
| Cesarini 2021 | F1 reported without values | Flood F1 of 0.57, 0.55 and 0.43 by method; labels require more than one reporting source |
| Chen, Lu, Zhang & Zhu | Data and code not verified | 84 counties over 94 years; 72 weather indices; data files in the journal supplement |
| Miki 2025 | Only the single-structure result recorded | Portfolio-average reduction in expected overpayment of 60.9%; premium is a linear proxy; no code |
| Tran 2026 | Cited only as the parent of Cheng 2026 | Now its own entry: 200 stochastic rainfall scenarios, a surrogate, and multi-sensor placement |

## Still unverified

One paper from the priority list is still unread in full: Louaas & Picard 2026, which is paywalled. The items below remain open.

**Papers still to obtain**

- [ ] Louaas & Picard 2026, for the conditional-deductible result under dependent basis risk
- [ ] Figueiredo et al. 2018, the lineage paper, not re-read since the first survey
- [ ] THE CITY article of 26 January 2024 on the New York pilot, read only as a search snippet
- [ ] The original cat-in-a-box paper; Miki 2025 and Cesarini 2021 both cite Franco (2010), *Earthquake Spectra* 26:983–998
- [ ] Franco et al. 2024 and Escoto et al. 2025, the cat-in-a-grid papers that Chen 2026 extends
- [ ] Giezendanner et al. 2023, the satellite fusion method behind the newer index in Saunders 2025

**Facts not confirmed**

- Publication status of the arXiv and EGUsphere preprints.
- Volume and pages of Chen, Lu, Zhang & Zhu; the checked PDF is the 2023 advance-online version.
- Software licences: none is stated for the Hartati code, the Thomas repository or the Lopez & Nkameni dataset.
- Supplementary materials for Miki 2025 (per-structure thresholds and payouts) and Tran 2026 were not read.
- Abstract-only entries (Gao, Yang & Liu; Pabari; Rabehaja; the four conceptual frameworks) keep the detail recorded by the search.
- No thesis meeting the framework criteria was found; a university-repository search has not been done.

## References

Entries marked † were checked against the full text on 29 November 2026. Author lists for unmarked entries come from the searches.

**Pipelines**

- † Miki, Y., Chua, C.T., Suppasri, A., Cheng, A.-C., Iwasaki, T., Shinozuka, Y., Ogawa, T., Imamura, F. (2025). A proposed approach towards minimizing basis risk in tsunami parametric insurance scheme. *npj Natural Hazards* 2:67. [doi:10.1038/s44304-025-00127-x](https://doi.org/10.1038/s44304-025-00127-x)
- † Hartati, Effendie, A.R., Susyanto, N., Suryanto, W. (2026). A traceable grid-based framework for earthquake parametric insurance pricing: methodology and case studies in Indonesia. EGUsphere preprint, discussion started 24 August 2026. [doi:10.5194/egusphere-2026-2681](https://doi.org/10.5194/egusphere-2026-2681)
- † Chen, W., Escoto, M., Guidotti, R., Franco, G., Juan, A.A., Lemke-Verderame, L. (2026). Dual-parameter extensions of the cat-in-a-grid approach for tropical cyclone parametric insurance. *Risks* 14(9):196. [doi:10.3390/risks14090196](https://doi.org/10.3390/risks14090196)
- † Wu, Z., Zheng, X., Chen, Y., Huang, S., Hu, W., Duan, C. (2023). Urban flood loss assessment and index insurance compensation estimation by integrating remote sensing and rainfall multi-source data: a case study of the 2021 Henan rainstorm. *Sustainability* 15(15):11639. [doi:10.3390/su151511639](https://doi.org/10.3390/su151511639)
- Steinmann, C.B., Guillod, B.P., Fairless, C., Bresch, D.N. (2023). A generalized framework for designing open-source natural hazard parametric insurance. *Environment Systems and Decisions*. [doi:10.1007/s10669-023-09934-x](https://link.springer.com/article/10.1007/s10669-023-09934-x)
- Figueiredo, R. et al. (2018). A probabilistic paradigm for the parametric insurance of natural hazards. *Risk Analysis* 38:2400–2414. [Author PDF](https://empslocal.ex.ac.uk/people/staff/dbs202/publications/2018/figueiredoetal.pdf)
- Integration of extreme value models and vine copula for urban flood parametric insurance premium. *Statistika*. [doi:10.29313/statistika.v25i2.8247](https://doi.org/10.29313/statistika.v25i2.8247)
- Allianz and Insurance Development Forum (2024). Ghana parametric flood solution: technical report. [PDF](https://www.allianz.com/content/dam/onemarketing/azcom/Allianz_com/sustainability/Project-C5.23-ISF-Ghana-Parametric-Flood-Solution-Technical-Report-ForPublication.pdf)
- Environmental Defense Fund (2023). Harnessing risk transfer: New York City implementation report. [PDF](https://www.edf.org/sites/default/files/2023-11/Harnessing%20Risk%20Transfer%20Report%20Final.pdf)

**Contract theory**

- † Chen, Z., Lu, Y., Zhang, J., Zhu, W. (2023, advance online). Managing weather risk with a neural network-based index insurance. *Management Science*. [doi:10.1287/mnsc.2023.4902](https://doi.org/10.1287/mnsc.2023.4902)
- Louaas, A., Picard, P. (2026). On the design of optimal parametric insurance. *The Geneva Risk and Insurance Review* 51:173–200. [doi:10.1057/s10713-026-00113-x](https://doi.org/10.1057/s10713-026-00113-x)
- Lopez, O., Nkameni, D. Combination of traditional and parametric insurance: calibration method based on the optimization of a criterion adapted to heavy tail losses. [arXiv:2507.18207](https://arxiv.org/abs/2507.18207)
- † Lopez, O., Nkameni, D. (version 3, 17 February 2026). Index insurance under demand and solvency constraints. [arXiv:2507.18240](https://arxiv.org/abs/2507.18240)
- Expectiles as basis risk-optimal payment schemes in parametric insurance. [arXiv:2505.02607](https://arxiv.org/abs/2505.02607)
- Optimal basis risk weighting in expectile-based parametric insurance. [arXiv:2604.21372](https://arxiv.org/abs/2604.21372)
- Zhang, J., Tan, K.S., Weng, C. (2019). Index insurance design. *ASTIN Bulletin* 49(2).
- Integrated design for index insurance (2026). *North American Actuarial Journal*. [Link](https://www.tandfonline.com/doi/abs/10.1080/10920277.2026.2648974)

**Index construction and validation**

- † Cesarini, L., Figueiredo, R., Monteleone, B., Martina, M.L.V. (2021). The potential of machine learning for weather index insurance. *Natural Hazards and Earth System Sciences* 21:2379–2405. [doi:10.5194/nhess-21-2379-2021](https://doi.org/10.5194/nhess-21-2379-2021)
- † Thomas, M., Tellman, E., Osgood, D.E., DeVries, B., Islam, A.S., Steckler, M.S., Goodman, M., Billah, M. (2023). A framework to assess remote sensing algorithms for satellite-based flood index insurance. *IEEE JSTARS* 16:2589–2604. [doi:10.1109/JSTARS.2023.3244098](https://doi.org/10.1109/JSTARS.2023.3244098)
- † Tellman, B., Lall, U., Islam, A.K.M.S., Bhuyan, M.A. (2022). Regional index insurance using satellite-based fractional flooded area. *Earth's Future* 10, e2021EF002418. [doi:10.1029/2021EF002418](https://doi.org/10.1029/2021EF002418)
- † Saunders, A., Tellman, B., Benami, E., Anchukaitis, K., Hossain, S., Bennett, A., Islam, A.K.M.S., Giezendanner, J. (2025). Sensitivity to data choice for index-based flood insurance. *Earth's Future* 13, e2025EF005966. [doi:10.1029/2025EF005966](https://doi.org/10.1029/2025EF005966)
- Pabari et al. (2023). Flood event extraction from news media to support satellite-based flood insurance. [arXiv:2312.14943](https://arxiv.org/abs/2312.14943)
- Rabehaja, T., Pal, S., Hill, A., Hitchens, M. (2024). A blockchain-based approach for parametric insurance under multiple sources of truth. *IEEE Transactions on Services Computing*. [Link](https://researchers.mq.edu.au/en/publications/a-blockchain-based-approach-for-parametric-insurance-under-multip/)
- Vecere, A. et al. (2021). The SPEED satellite-precipitation event detection model for flood index insurance (exact title not confirmed). *International Journal of Disaster Risk Reduction*. [Link](https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741)

**Basis-risk structure and monitoring**

- Gao, H., Yang, S., Liu, X. (2024). Managing basis risks in weather parametric insurance: a quantitative study of diversification and key influencing factors. [arXiv:2409.16599](https://arxiv.org/abs/2409.16599)
- † Cheng, C., Tran, V.N., Dong, J., Whitaker, S., Bergt, S., Ziker, J., Ivanov, V.Y., Huan, X. (2026). Matching urban flood sensor placement to monitoring objectives using Bayesian optimal experimental design. [arXiv:2608.21182](https://arxiv.org/abs/2608.21182)
- † Tran, V.N., Alexander, G.A., Huan, X., Cheng, C., Dominguez, F., Jewett, B., Gray, K., Kim, J., Wright, D.B., Ivanov, V.Y. (2026). Designing an inundation monitoring and real-time urban flood forecasting system: a synthetic study. *Journal of Hydrology* 674:135520. [Link](https://www.sciencedirect.com/science/article/pii/S0022169426006177)

**Conceptual and governance**

- Financial Stability Institute and IAIS (2024). Uncertain waters: can parametric insurance help bridge NatCat protection gaps? FSI Insights No. 62. [PDF](https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf)
- Pleterski, N. (2025). Parametric insurance for sustainable disaster risk finance: legal, data, and governance pathways in Slovenia and Croatia. *Sustainability* 17(21):9643. [Link](https://www.mdpi.com/2071-1050/17/21/9643)
- McLean, S., Charles, D., Serville, D. (2026). Designing a parametric flood and drought insurance framework for Caribbean farmers and agricultural SMEs. ECLAC. [Link](https://www.cepal.org/en/publications/90295-designing-parametric-flood-and-drought-insurance-framework-caribbean-farmers-and)
- Wharton Risk Management and Decision Processes Center (2020). Can parametric microinsurance improve the financial resilience of low-income households in the United States? [PDF](https://impact.wharton.upenn.edu/wp-content/uploads/2023/07/Proof-of-Concept-report-2020.pdf)

**Data and code deposits**

- Thomas et al. code: [github.com/mitchellthomas1/S1-Flood-Bangladesh](https://github.com/mitchellthomas1/S1-Flood-Bangladesh)
- Tellman et al. data: [HydroShare](https://www.hydroshare.org/resource/aafd32f20dbe4d09bddfd8cdd8fb6061/)
- Saunders (2024) Bangladesh flood data: [doi:10.25739/96jc-vm09](https://doi.org/10.25739/96jc-vm09)
- Lopez & Nkameni synthetic cyber dataset: [github.com/dnkameni/cyber\_cloud\_interruption](https://github.com/dnkameni/cyber_cloud_interruption)
- Miki et al. fragility dataset: [doi:10.21979/N9/OTZMT1](https://doi.org/10.21979/N9/OTZMT1)
