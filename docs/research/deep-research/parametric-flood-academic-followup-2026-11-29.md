# Frameworks for Parametric (Index-Based) Flood Insurance in Recent Academic Literature (2020 – November 2026): A Standalone Follow-Up Survey

The main finding is that the 2020–2026 literature has many frameworks that transfer to urban pluvial flood cover, but none provides a complete urban pluvial pipeline validated against observed losses or claims. The most useful new material comes from three directions. Tail-constrained end-to-end optimisation is the first (Miki et al. 2025, tsunami).\[1\] Satellite-index validation frameworks are the second (Thomas et al. 2023; Tellman et al. 2022; Saunders et al. 2025, all Bangladesh fluvial). The third is Bayesian optimal sensor placement on an urban 2D model surrogate (Cheng et al. 2026, Detroit).\[2\] That last one is not an insurance paper, but it is the closest available method for gap 4.

## TL;DR

- **New frameworks found (beyond the earlier list):** 21 entries are flagged NEW. Of these, 4 are pipelines (Miki et al. 2025 tsunami; the Fg earthquake grid framework, EGUsphere 2026; Chen et al. 2026 dual-parameter cat-in-a-grid; Wu et al. 2023 Henan urban flood index) and 11 are components. The components cover NN-based contract design, conditional-deductible theory, heavy-tail hybrid contracts, satellite-index validation, ML event classifiers, news-media event extraction, multi-source oracle trust, portfolio basis-risk geometry and Bayesian sensor placement. The remaining 6 are conceptual or governance frameworks.
- **Urban pluvial transfer:** only Wu et al. 2023 (Henan rainstorm, rainfall-triggered tiered payout) is urban and rainfall-driven. It validates *modelled losses* against official aggregate loss figures, not the trigger against claims. The strongest transferable *methods* are:
  - Miki et al.'s joint optimisation of threshold, payout and index under a TVaR constraint;
  - Steinmann et al.'s modelled-basis-risk loop (covered earlier);
  - Cheng et al.'s goal-oriented optimal experimental design (OED) on a neural surrogate of tRIBS-Urban.
- **Gaps:** none of the eight open gaps is fully closed.
  - Partial progress: gap 4 (sensor placement: Cheng et al. 2026, Miki et al. 2025), gap 3 (an NN surrogate of an urban 2D model exists, but its error is not propagated to basis risk), gap 5 (satellite revisit and timeliness effects in Saunders et al. 2025 and Thomas et al. 2023), and gap 7 (Miki's "basis-risk TVaR ≤ indemnity residual" constraint is a candidate quantitative acceptability criterion, but no regulator has adopted one).
  - No progress: gaps 2, 6 and 8.

## Scope, method and verification status

- **Search coverage:** 18 web searches plus targeted full-text fetches (arXiv, Nature/npj, MDPI, EGUsphere, NHESS), and one delegated deep-dive on the Bangladesh satellite-index papers.
- **Inclusion rule:** a paper is included if it presents a reusable design workflow or stage (pipeline or component), or a policy, governance or regulatory framework (conceptual). Pure flood-hazard or ML-flood-mapping papers with no insurance link are excluded. The one exception is Cheng et al. 2026, included because it directly addresses gap 4.
- **Status labels:** peer-reviewed / preprint / thesis / working paper (WP) / institutional report.
- **Flags:** "NEW" or "covered in earlier survey".
- **What could not be verified (summary):**
  - The full text of several Wiley (Earth's Future) and IEEE papers could not be fetched. Those entries rely on abstracts, author blogs, accepted-manuscript snippets and a sub-search.
  - Code licences are confirmed only where a repository page was read.
  - Publication status of arXiv preprints is unconfirmed unless stated.
  - No PhD/MSc thesis meeting the framework criterion surfaced within the search budget. This is a coverage gap of this survey, not evidence of absence.

---

## Family A — End-to-end probabilistic design pipelines (hazard → index → trigger → payout → basis risk → price)

### A1. Figueiredo et al. 2018 — lineage (covered in earlier survey)
1. Figueiredo, R. et al., "A probabilistic paradigm for the parametric insurance of natural hazards", *Risk Analysis* 38, 2400–2414 (2018).\[3\] Peer-reviewed. **Covered in earlier survey**; admitted as lineage.
2. Type: pipeline (conceptual-probabilistic).
3. Peril: multi-hazard; flood motivation.
4. Stages: index choice, probabilistic trigger definition, payout; treats the loss-triggering event probabilistically rather than deterministically.
5. Data: hazard model output, loss/event records.
6. Basis risk: probabilistic mismatch between triggered payouts and loss events; validated against modelled events.
7. Code: not verified.
8. Urban pluvial: **Medium**. The probabilistic trigger concept transfers, but it needs an urban loss-event record.
9. Limitations: not re-read for this survey.

### A2. Steinmann et al. 2023 CLIMADA framework (covered in earlier survey)
1. Steinmann, C.B. et al., "A generalized framework for designing open-source natural hazard parametric insurance", *Environment Systems and Decisions* (2023), https://link.springer.com/article/10.1007/s10669-023-09934-x. \[4\] Peer-reviewed. **Covered in earlier survey.**
2. Type: pipeline.
3. Peril: tropical cyclone case; peril-agnostic design.
4. Stages: all five. Product options are ranked by modelled basis risk (Damage − Payout) across probabilistic events, with RMSE of modelled basis risk as the selector. It distinguishes design, temporal and other basis-risk types.\[5\]\[6\]
5. Data: CLIMADA hazard sets, exposure, impact functions.
6. Basis risk: modelled only (no observed-loss validation).
7. Code: CLIMADA (open source).
8. Urban pluvial: **Medium–High**. The architecture transfers directly, but CLIMADA lacks an urban pluvial hazard set (gap 6).
9. Limitations: results reflect modelled, not observed, basis risk.

### A3. Miki et al. 2025 — tsunami basis-risk optimisation (NEW)
1. Miki, Y., Chua, C.T., Suppasri, A., Cheng, A.-C., Iwasaki, T., Shinozuka, Y., Ogawa, T., Imamura, F., "A proposed approach towards minimizing basis risk in tsunami parametric insurance scheme", *npj Natural Hazards* 2:67, published 21 July 2025. https://doi.org/10.1038/s44304-025-00127-x. Peer-reviewed, open access. **NEW.** Three co-authors are affiliated with Swiss Re International SE, Japan Branch.\[1\]\[7\]
2. Type: pipeline.
3. Peril and geography: tsunami (coastal inundation); 643 port structures at Sendai Port, Japan; 225 Japan Trench earthquake-tsunami scenarios in a probabilistic tsunami risk assessment (PTRA).\[1\]
4. Stages:
   - Index choice: tsunami height at gauges vs on-land inundation depth, and multiple indices.\[1\]\[8\]
   - Threshold and payout: optimised per structure by Bayesian optimisation, starting from a commercial 3.0 m tsunami-height baseline.\[1\]
   - Pricing: indirect, through expected overpayment.
   - Validation: risk curves for no mitigation, parametric and indemnity.\[1\]
5. Data: PTHA scenario set, numerical inundation simulations, structure inventory, fragility/loss functions, replacement costs.
6. Basis risk:
   - Negative basis risk is measured as TVaR₀.₉₉₉ of shortfall; positive basis risk as expected overpayment (EO).\[1\]
   - Objective: minimise EO subject to TVaR₀.₉₉₉(shortfall) ≤ residual risk under a Japanese-style indemnity structure (10% deductible, 50% limit).\[1\]
   - Aleatoric uncertainty is incorporated explicitly.\[1\]
   - Validated against modelled ground-up loss only.
   - For one illustrative structure, EO fell from 11.2% to 10.0% of replacement cost while the TVaR constraint held.\[1\]
7. Code: not stated in the sections read; not verified.
8. Urban pluvial: **High (method) / Low (hazard)**. The constrained bi-objective formulation and index-selection comparison transfer directly to depth-based pluvial covers. The PTRA hazard module does not.
9. Limitations (authors): positioned as a "starting point"; earlier studies had not jointly optimised index, threshold and payout; relies on simulated losses.\[1\]\[9\]

### A4. Fg — traceable grid-based earthquake parametric pricing framework (NEW)
1. Hartati, Effendie, A.R., Susyanto, N., Suryanto, W. (author list from EGUsphere search snippets; Universitas Gadjah Mada affiliation not checked for all authors), "A traceable grid-based framework for earthquake parametric insurance pricing: methodology and case studies in Indonesia", EGUsphere preprint egusphere-2026-2681. Received 12 May 2026, posted 24 Aug 2026, open for discussion until 5 Oct 2026, under review for NHESS. https://doi.org/10.5194/egusphere-2026-2681. CC BY 4.0. Preprint. **NEW.**
2. Type: pipeline.
3. Peril and geography: earthquake; Indonesia; 1°×1° grid.\[10\]
4. Stages, in sequence on one spatial unit:
   - (i) Annual hazard from Gutenberg–Richter recurrence with the Boore–Atkinson 2008 GMPE.\[10\]
   - (ii) A Grid Loss Table from Monte Carlo simulation (N = 20,000).\[10\]
   - (iii) Contract calibration by local annual-exceedance-probability (AEP) inversion.\[10\]
   - (iv) A basis-risk vector fed back into the contract *before* the premium is set.\[10\]
   - The premium Π_g is a deterministic function of four catalogue inputs.\[10\]
5. Data: earthquake catalogue parameters, GMPE, vulnerability assumptions.
6. Basis risk: a grid-level vector used as design feedback rather than a post-hoc diagnostic.\[10\] Validation targets beyond modelled loss are not verified from the abstract.
7. Code: not verified.
8. Urban pluvial: **Medium**. The "basis risk as pre-pricing feedback" and grid-traceability ideas transfer; 1° cells are far too coarse for urban pluvial cover.
9. Limitations (authors, abstract): national probabilistic seismic hazard assessment (PSHA) gives one value per return period, not full annual distributions. A very-low-hazard grid never reaches the trigger, which the authors turn into a segmentation criterion between parametric and indemnity cover.\[10\] Full text not read.

### A5. Chen et al. 2026 — dual-parameter cat-in-a-grid (NEW)
1. Chen, W., Escoto, M., Guidotti, R., Franco, G., Juan, A.A., Lemke-Verderame, L., "Dual-Parameter Extensions of the Cat-in-a-Grid Approach for Tropical Cyclone Parametric Insurance", *Risks* 14(9):196, published 29 Aug 2026. https://doi.org/10.3390/risks14090196. Peer-reviewed (MDPI), CC BY. **NEW.** Three co-authors are affiliated with a reinsurance broker (Guy Carpenter).\[11\]
2. Type: pipeline (trigger and loss-function design within cat-in-a-grid).
3. Peril and geography: tropical cyclone; Jamaica; large stochastic catalogue.\[11\]
4. Stages:
   - Index: maximum wind speed (MWS) plus a secondary parameter, either radius of maximum wind (RMW) or minimum central pressure (MCP).\[11\]
   - Two integration strategies: stratified (separate MWS loss functions per stratum of the secondary parameter) or multivariable (a bivariate polynomial loss function).\[11\]
   - Validation: 5-fold cross-validation under four training-data strategies.\[11\]
5. Data: stochastic TC catalogue with modelled losses.
6. Basis risk: predictive accuracy against modelled loss. RMW helps under most strategies; MCP adds little because it is strongly correlated with MWS.\[11\]
7. Code: not verified.
8. Urban pluvial: **Medium**. "Primary intensity plus a secondary shape or extent parameter" maps naturally onto rainfall intensity plus duration or areal extent for pluvial cover.
9. Limitations (authors): the multivariable model underperforms the baseline under binned training, so results depend on the training strategy.\[11\]

### A6. Wu et al. 2023 — urban flood index insurance tiered compensation (UFITIC), Henan (NEW)
1. Wu, Z., Zheng, X., Chen, Y., Huang, S., Hu, W., Duan, C., "Urban Flood Loss Assessment and Index Insurance Compensation Estimation by Integrating Remote Sensing and Rainfall Multi-Source Data: A Case Study of the 2021 Henan Rainstorm", *Sustainability* 15(15):11639, published 27 July 2023. https://doi.org/10.3390/su151511639. Peer-reviewed (MDPI), CC BY.\[12\] **NEW.**
2. Type: pipeline (loss estimation → rainfall trigger → tiered payout).
3. Peril and geography: urban pluvial/rainstorm flooding; Henan Province, China, July 2021.
4. Stages:
   - Index: rainfall.
   - Trigger: 50 mm/24 h.
   - Payout: a three-tier payout.\[12\]
   - Loss: estimated from a Normalized Difference Water Index (NDWI) water-body extraction and a pixel-based flood loss model.\[12\]
   - Pricing: no premium derivation identified.
5. Data: optical remote sensing (NDWI), rainfall observations, pixel-level loss model.\[12\]
6. Basis risk: no explicit basis-risk metric. Estimated losses (CNY 110.20 billion) are compared with official data (accuracy ≥ 90%); the model fit reports R² = 0.98. Total modelled compensation is CNY 24,137 million.\[12\]
7. Code: not identified.
8. Urban pluvial: **High (peril) / Medium (method)**. It is the only NEW entry that is urban and rainfall-triggered. However, it validates aggregate losses rather than trigger performance against claims, and optical NDWI is weak under cloud and in dense urban fabric.
9. Limitations: not extracted from full text (only the abstract and metadata were read).

### A7. Jakarta compound trigger (EVT + C-vine copula) (covered in earlier survey)
1. "Integration of Extreme Value Models and Vine Copula for Urban Flood Parametric Insurance Premium", *Statistika*, https://doi.org/10.29313/statistika.v25i2.8247. Peer-reviewed. **Covered in earlier survey.**
2. Type: pipeline.
3. Peril: urban flood; DKI Jakarta; 84 monthly observations, 2014–2020.\[13\]
4. Stages:
   - Index: generalised extreme value (GEV) distribution for rainfall, generalised Pareto (GPD) for duration, and a Gumbel C-vine on rainfall, duration and affected neighbourhood units (RW).
   - Trigger: rainfall > 175 mm, duration > 2.5 days and > 120 RW.
   - Pricing: 20% loading.\[13\]
5. Data: event records with affected-unit counts.
6. Basis risk: 18% (as reported).\[13\]
7. Code: not verified.
8. Urban pluvial: **High** in peril terms; short record.
9. Limitations: small sample.

### A8. Institutional urban implementations (covered in earlier survey)
The Allianz/IDF Ghana (GAMA) technical report (August 2024) and the EDF October 2023 New York City implementation report are **covered in earlier survey**. Both are institutional reports. The Ghana report designs an excess-rainfall (XSR) product and a satellite-radar flood footprint product (FFP), with attachment and exhaustion chosen from government return-period and basis-risk requirements.\[14\] Urban pluvial transfer: **High**.

---

## Family B — Optimal contract and payout-function theory (component frameworks)

### B1. Zhang, Tan & Weng 2019 and "Integrated Design for Index Insurance" (NAAJ 2026) (covered in earlier survey)
Peer-reviewed; utility-based optimal index design. Urban pluvial: **Medium** (peril-agnostic theory).

### B2. Chen, Lu, Zhang & Zhu 2024 — neural-network-based index insurance (NEW)
1. Chen, Z., Lu, Y., Zhang, J., Zhu, W., "Managing Weather Risk with a Neural Network-Based Index Insurance", *Management Science* 70(7):4306–4327 (2024).\[15\] Author PDF: https://chenzhanhui.people.ust.hk/Chen_Lu_Zhang_Zhu_MS.pdf. Peer-reviewed. **NEW.**
2. Type: component (payout-function / index-mapping design).
3. Peril and geography: weather risk to corn yield; Illinois.\[16\]
4. Stages: index mapping and payout function jointly, by embedding a neural-network optimisation inside an expected-utility maximisation (the appendix gives an algorithm to solve for the optimal policy); pricing through premium and subsidy analysis.
5. Data: weather indices, yield losses.
6. Basis risk: the authors report reduced basis risk and higher utility relative to piecewise-linear contracts, against observed yield losses.\[17\]
7. Code: not verified.
8. Urban pluvial: **Medium**. The "learn the payout map from multi-feature hazard data under a utility objective" approach transfers if a claims or loss panel exists, which is exactly what gap 1 lacks.
9. Limitations (authors, as summarised): reported robustness checks across network structures; the selected network has three hidden layers.\[16\] Full limitations not extracted.

### B3. Louaas & Picard 2026 — optimal parametric insurance under dependent basis risk (NEW)
1. Louaas, A., Picard, P., "On the design of optimal parametric insurance", *The Geneva Risk and Insurance Review* 51:173–200, published 24 March 2026. https://doi.org/10.1057/s10713-026-00113-x. Peer-reviewed. **NEW.**\[18\]
2. Type: component (theory of payout and deductible structure).
3. Peril: generic.
4. Stages: payout design. It characterises the optimal contract when the parameter vector and basis risk are *not* independent. Conditioning the deductible on observable parameters yields an optimal indemnity-like structure (a conditional deductible).
5. Data: none (theory plus simulation).
6. Basis risk: analytical. Under dependent basis risk, the link between absolute risk aversion and demand breaks down because of the interaction between risk aversion and prudence. Optimal coverage can rise and then fall with risk aversion.\[18\]
7. Code: none.
8. Urban pluvial: **Medium**. It is directly relevant because pluvial basis risk is strongly dependent on the index (local drainage and topography).
9. Limitations: full text paywalled; only the abstract-level material was read.

### B4. Expectile payment schemes (covered in earlier survey)
arXiv 2505.02607 (conditional expectiles of the true loss as basis-risk-optimal payments, with a quadratic weighting of deviations) and arXiv 2604.21372 (optimal weighting α of negative vs positive basis risk). Preprints, **covered in earlier survey**. Urban pluvial: **Medium–High** (peril-agnostic; needs a conditional loss model).

### B5. Lopez & Nkameni — hybrid capped-indemnity + parametric layer for heavy-tailed losses (NEW)
1. Lopez, O., Nkameni, D., "Combination of traditional and parametric insurance: calibration method based on the optimization of a criterion adapted to heavy tail losses", arXiv 2507.18207 (version dated 18 Feb 2026).\[19\] Preprint; publication status not verified. **NEW.**
2. Type: component (payout design for the upper layer).
3. Peril: heavy-tailed catastrophe losses; empirical case on US tornado losses.\[19\]
4. Stages: payout function for the parametric layer above an indemnity limit, calibrated from covariates available immediately after the event, with a two-step procedure for tail data scarcity.\[19\]
5. Data: loss records with event covariates.
6. Basis risk: a criterion based on the *ratio* of compensation to loss rather than their difference, chosen so that it stays well-defined when E[Y] may be infinite under Pareto tails (P(Y>t) = l(t)·t^(−1/γ)). Convergence rates are proved; it is validated on simulations and real tornado data and outperforms a capped indemnity contract.\[19\]
7. Code: not verified.
8. Urban pluvial: **Medium**. It suits layered municipal programmes (indemnity for attritional losses, parametric for the tail).
9. Limitations (authors): data scarcity in the tail motivates the two-step procedure.\[19\]

### B6. Lopez & Nkameni — index insurance under demand and solvency constraints (NEW)
1. Lopez, O., Nkameni, D., "Index insurance under demand and solvency constraints", arXiv 2507.18240 (2025).\[3\] Preprint. **NEW.**
2. Type: component (contract design under constraints).
3–9. Only the title, authorship and citation context were verified. Contents, data, code and limitations could not be verified within the search budget. Urban pluvial: **unrated**.

### B7. Other covered contract-theory items (covered in earlier survey)
arXiv 2301.07776 (extreme risks; extreme-flood illustration); arXiv 2512.21973 (constant per-event payment as the most conservative design; flood motivating example);\[3\] arXiv 2512.01623 (monopoly pricing); arXiv 2608.15023 (power systems); arXiv 2605.25766 (regional multi-site sea-level trigger; "two sites exceed, third does not" as a severe-basis-risk diagnostic).

---

## Family C — Index/trigger construction and validation (EO, ML, multi-source)

### C1. Vecere et al. 2021 SPEED (covered in earlier survey)
*IJDRR* (2021), https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741. Peer-reviewed. Covered. Satellite-precipitation event detection with combined thresholds (cells, duration), Philippines.\[20\] Urban pluvial: **Medium** (rainfall-based; coarse satellite resolution).

### C2. Cesarini et al. 2021 — ML for weather index insurance (NEW; academic antecedent of the covered GFDRR SMART framework)
1. Cesarini, L., Figueiredo, R., Monteleone, B., Martina, M.L.V. (authors as given in the reference list of arXiv 2409.16599), "The potential of machine learning for weather index insurance", *NHESS* 21(8):2379–2405, published 11 Aug 2021. https://doi.org/10.5194/nhess-21-2379-2021. Peer-reviewed, open access. **NEW** as a paper. The SMART framework built on this line of work was covered earlier.
2. Type: component (trigger-as-classifier).\[21\]
3. Peril and geography: flood and drought; Dominican Republic, 2000–2019.\[21\]
4. Stages: index and trigger, learned as binary event classification (neural network and support vector machine, SVM), with thousands of configurations explored.\[21\]
5. Data: rainfall, soil moisture and other environmental variables; historical event records.\[21\]
6. Basis risk: framed as classification error (F1 score reported). Validated against reported historical events; ML beat logistic-regression baselines.\[21\]
7. Code: not verified.
8. Urban pluvial: **Medium–High**. The trigger-as-classifier approach transfers directly to 311/claims-labelled pluvial events, subject to label noise (gap 2).
9. Limitations (authors, abstract): performance depends on the information supplied; more input variables improved results.\[21\]

### C3. Thomas et al. 2023 — framework to assess remote sensing algorithms for flood index insurance (NEW)
1. Thomas, M., Tellman, E., Osgood, D.E., DeVries, B., Islam, A.K.M.S., Steckler, M.S., Goodman, M., Billah, M., "A Framework to Assess Remote Sensing Algorithms for Satellite-Based Flood Index Insurance", *IEEE JSTARS* 16:2589–2604 (2023).\[22\] doi 10.1109/JSTARS.2023.3244098. Peer-reviewed, open access. **NEW.**\[23\]\[24\]
2. Type: component (index validation framework, "convergence of evidence").\[25\]
3. Peril and geography: fluvial/monsoon flooding; Bangladesh.\[22\]\[25\]
4. Stages: index choice and validation. It sets six requirements for an index-insurance trigger:\[22\]
   - (i) a consistent time series;
   - (ii) timely payments;
   - (iii) a historical record longer than 15 years;
   - (iv) spatial accuracy;
   - (v) temporal consistency;
   - (vi) correlation with damage.
5. Data: Sentinel-1 SAR (10 m, roughly weekly), MODIS, PlanetScope imagery, river water levels, government damage data.\[26\]\[27\]
6. Basis risk: proxied by three metrics, each against its own reference:\[27\]
   - spatial accuracy against PlanetScope (F1);
   - temporal consistency against river levels (Spearman ρ);
   - correlation with government damage data (R²).
   - The adapted Sentinel-1 algorithm scored F1avg = 0.925, ρavg = 0.752, R² = 0.43, outperforming earlier Sentinel-1 and MODIS algorithms.\[28\]
7. Code: https://github.com/mitchellthomas1/S1-Flood-Bangladesh (Google Earth Engine Python scripts).\[22\]\[25\]\[29\] **No licence file** was observed, so default copyright applies.
8. Urban pluvial: **Medium**. The six-criterion validation template transfers well. SAR, however, struggles with shallow, short-lived urban ponding and building layover.
9. Limitations (authors): Sentinel-1's record is shorter than the 15 years needed to build a historical risk distribution and price premiums.\[26\]

### C4. Tellman et al. 2022 — regional index insurance from satellite fractional flooded area (NEW)
1. Tellman, B., Lall, U., Islam, A.K.M.S., Bhuyan, M.A., "Regional Index Insurance Using Satellite-Based Fractional Flooded Area", *Earth's Future* 10(3), e2021EF002418, first published 11 March 2022. https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021EF002418. Peer-reviewed. **NEW.**\[30\]\[31\]
2. Type: component (index distribution and pricing).
3. Peril and geography: fluvial flooding; Bangladesh (national) and the Rio Salado basin, Argentina.\[32\]
4. Stages:
   - Index: annual maximum fractional flooded area in a spatial unit.
   - Trigger: set at exceedance probabilities of that index.
   - Pricing: an industry-style approach accounting for small-sample uncertainty.\[30\]
   - Distribution: because the index is bounded on [0,1], 2- and 4-parameter Beta distributions replace the GEV, fitted by maximum likelihood with bootstrap uncertainty.\[30\]\[33\]
5. Data: satellite inundation time series (MODIS-era).
6. Basis risk: not a loss-based basis-risk metric. Uncertainty in return-period estimation is propagated to the premium.
7. Code: analysis in R; availability not confirmed.
8. Urban pluvial: **Medium**. Bounded-index statistics transfer to "fraction of city cells above depth d" indices.
9. Limitations (authors): short satellite record; the 4-parameter Beta is recommended, with the 2-parameter Beta acceptable when the bound is near 1.\[33\]

### C5. Saunders et al. 2025 — sensitivity to data choice for index-based flood insurance (NEW)
1. Saunders, A., Tellman, B., Benami, E., Anchukaitis, K., Hossain, S., Bennett, A., Islam, A.K.M.S., Giezendanner, J., "Sensitivity to Data Choice for Index-Based Flood Insurance", *Earth's Future* 13(9), e2025EF005966. Published 11 Sept 2025; preprint on ESSOAr 24 Jan 2025. https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2025EF005966. \[34\]\[35\] Peer-reviewed. **NEW.**\[36\]\[37\]
2. Type: component (comparative index-selection framework).
3. Peril and geography: monsoon flooding; Bangladesh, national and 8 divisions, 20 monsoon seasons 2004–2023.\[34\]\[38\]
4. Stages: index choice and threshold (payout thresholds from each dataset's annual maxima), simulated payouts, validation. Five candidate datasets:\[35\]\[39\]
   - CHIRPS gridded precipitation;
   - Flood Forecasting and Warning Centre (FFWC) river height;
   - FFWC modelled inundation;
   - state-of-practice MODIS surface-water extent;\[39\]
   - state-of-the-art Sentinel-1 + MODIS fusion (CNN-LSTM, 500 m, 8-day).\[40\]
5. Data: as above.
6. Basis risk: index accuracy, timeliness and uncertainty in payout likelihood; agreement between indices measured with the Jaccard coefficient. Validated against known extreme flood years (2004, 2007), *not* against household losses:\[34\]\[41\]\[42\]
   - river-height and satellite indices triggered in both extreme years, precipitation in only one;\[43\]
   - in the version of record, the state-of-the-art index triggered on average one week earlier with 21% lower uncertainty than the satellite index used in practice (the ESSOAr preprint reported 18%; the 21% figure is from a Wiley search snippet, full text not fetched).
7. Code/data: Data Availability Statement not retrieved; repository and licence **not verified**.
8. Urban pluvial: **Medium**. The multi-index comparison is directly reusable for comparing rain gauge, radar, sensor and modelled-footprint triggers. The datasets are fluvial-scale.
9. Limitations (authors, via blog and abstract): the programme is simulated; there is no household-welfare validation; error is higher at finer spatial scales; payout timing differed by weeks to months even between indices from the same instrument.\[34\]\[40\]

### C6. News-media flood event extraction to support satellite index insurance (NEW)
1. Pabari, Tellman, Karamanolakis, Thomas, Mauerman, Wu, Lall, Tedesco, Steckler, Colosio, Osgood, Braun, de Bruijn, Islam (mostly Columbia University), "Flood Event Extraction from News Media to Support Satellite-Based Flood Insurance", arXiv 2312.14943 (December 2023). Preprint; publication venue not verified. **NEW.**
2. Type: component (ground-truth / event-record construction).
3. Peril and geography: flooding; Bangladesh.\[44\]
4. Stages: validation data. It publishes a corpus of 39,777 news articles from 10 outlets (2000–2020) and divisional inundated-area estimates from satellite radar. Keyword models are inadequate (F1 = 77.7); a context-based BERT classifier scored best (F1 = 93.6).
5. Data: news corpus, SAR inundated area.
6. Basis risk: not computed. News-derived time series correlate with satellite inundated area (Spearman ρ = 0.70).\[45\]
7. Code/data: dataset released per the abstract; licence not verified.
8. Urban pluvial: **Medium–High as a data source**. News and 311 text are among the noisy report streams that gap 2 would fuse; this paper builds a source, not a fusion model.
9. Limitations: incomplete event databases and cloud-limited optical sensors motivate the work; reporting bias is not modelled.\[45\]

### C7. Rabehaja et al. 2024 — trust-based multi-source-of-truth framework (NEW)
1. Rabehaja, T., Pal, S., Hill, A., Hitchens, M., "A blockchain-based approach for parametric insurance under multiple sources of truth", *IEEE Transactions on Services Computing* (2024). https://researchers.mq.edu.au/en/publications/a-blockchain-based-approach-for-parametric-insurance-under-multip/. \[46\] Peer-reviewed. **NEW.**
2. Type: component (trigger-data adjudication).
3. Peril: generic parametric (rainfall, wind, modelled loss thresholds).\[46\]
4. Stages: trigger evaluation and settlement, aggregating several data sources through trust scores instead of a single oracle.\[6\]\[46\]\[47\]
5. Data: multiple hazard data feeds.
6. Basis risk: not quantified against losses.
7. Code: not verified.
8. Urban pluvial: **Medium**. It is relevant to multi-sensor urban triggers, but trust weighting is not latent-class inference.
9. Limitations: abstract-level only.

### C8. Other covered ML/statistical index builders (covered in earlier survey)
arXiv 2209.05307 (Bayesian NN); arXiv 2601.12178 (federated learning); Hybrid ML hurricane-loss framework (Algorithms 2026); BayFlood (Nature Communications 2026) and arXiv 2312.11754; Water 2026 review (doi 10.3390/w18111274); Springer review chapter on index-based insurance design.

---

## Family D — Basis-risk structure, portfolio and spatial geometry (component)

### D1. "Managing Basis Risks in Weather Parametric Insurance: A Quantitative Study of Diversification and Key Influencing Factors" (NEW)
1. Gao, H. (China Agricultural Reinsurance Co.), Yang, S., Liu, X. (Peking University), arXiv 2409.16599 (September 2024). Preprint. **NEW.** A threshold regression puts the turning point of the distance/footprint-radius ratio at 0.85. Below it, basis risk is positively correlated with the ratio (R² = 0.821); above it, the correlation is negative.
2. Type: component (basis-risk analytics).
3. Peril: weather hazards (generic, with station-based triggers).
4. Stages: validation and portfolio design, by Monte Carlo simulation of diversified contract portfolios. Basis risk for contract i in year j is binary: BR = 1 when the payout and loss indicators disagree.\[48\]
5. Data: simulated hazard footprints, station locations, exposures.
6. Basis risk:
   - portfolio basis risk and its volatility fall as the number of contracts grows;
   - basis risk follows deterministic patterns in the ratio of exposure–station distance to hazard-footprint radius;
   - event severity does not significantly affect basis risk.\[48\]\[49\]
   - Validated against simulated losses only.
7. Code: not verified.
8. Urban pluvial: **High (conceptually)**. The distance-to-footprint-radius ratio is exactly the quantity that governs gauge or sensor density for convective cells with radii of a few km (gap 4).
9. Limitations: simulation-based; the binary metric ignores severity mismatch.

---

## Family E — Monitoring-network design relevant to triggers (component; not insurance-specific)

### E1. Cheng et al. 2026 — urban flood sensor placement by Bayesian OED (NEW)
1. Cheng, C., Tran, V.N., Dong, J., Whitaker, S., Bergt, S., Ziker, J., Ivanov, V.Y., Huan, X., "Matching Urban Flood Sensor Placement to Monitoring Objectives Using Bayesian Optimal Experimental Design", arXiv 2608.21182 (2026). Preprint. **NEW.** It builds on Tran et al., *Journal of Hydrology* 674:135520 (2026), an inundation-monitoring and real-time urban forecasting synthetic study.\[2\]
2. Type: component (sensor-placement / network design).
3. Peril and geography: urban pluvial; a 1.9 km² Warren domain, metropolitan Detroit, during the 11–12 August 2014 storm.\[2\]
4. Stages:
   - Monitoring design only; no insurance stages.
   - Model and surrogate: a tRIBS-Urban 2D hydrologic–hydrodynamic model on a 2,576-node mesh built from 0.6 m LiDAR, emulated by a deep neural network (5 × 256, trained on 200 simulations, field RMSE about 10⁻² m).\[2\]
   - Uncertainty: six uncertain soil and infiltration parameters.\[2\]
   - Criteria: parameter-oriented EIG, I(Θ;Y|ξ), estimated by nested Monte Carlo, and goal-oriented EIG, I(Z;Y|ξ), estimated by a Barber–Agakov variational lower bound with normalizing flows.\[2\]
   - Targets Z: point depths, joint and weighted points, regional-average depths, and regional-maximum vectors at 1, 2 and 5 h lead times.\[2\]
   - Observation model: Y = ĥ + ε, ε ~ N(0, 0.05² m²).\[2\]
5. Data: LiDAR, building footprints, the historical precipitation forcing, OpenStreetMap features for feasibility screening.\[2\]
6. Basis risk: none. The key result for insurance is that regional-average targets favour *non-local* sensor sites, while point targets favour nearby ones.\[2\]
7. Code/data: data available on request; code not stated.\[2\]
8. Urban pluvial: **High**. Setting Z to the contract's payout-relevant statistic (e.g., area-mean depth over the covered zone) would turn this into a basis-risk-oriented placement method. That substitution is not done in the paper.
9. Limitations (authors): single event, single sensor, six-parameter uncertainty (precipitation fixed); the surrogate is validated only at displayed times; rankings need repeated calculations to check stability.\[2\]

---

## Family F — Conceptual, governance, regulatory and disaster-risk-finance frameworks

### F1. FSI–IAIS Insights No. 62 (NEW)
1. Financial Stability Institute (BIS) & IAIS, "Uncertain waters: can parametric insurance help bridge NatCat protection gaps?", FSI Insights on policy implementation No. 62, December 2024. https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf. \[50\] Institutional working paper. **NEW.**\[50\]
2. Type: conceptual (supervisory).
3. Peril: NatCat, with flood examples.
4. Stages: describes three design elements (trigger, index, payout); payout structures may be fixed, proportional or incremental.\[50\]
5–6. Basis risk is discussed qualitatively; sources include model accuracy and outdated models. Industry respondents report on-site depth sensors for flood and calibration against historical losses.\[50\] No quantitative standard is given.\[50\]
7. Code: n/a.
8. Urban pluvial: **Medium** (supervisory context only).
9. Limitations: survey-based; no metric threshold. It notes a Chilean regulator (CMF) consultation on parametric insurance that closed 4 November 2024.\[50\]

### F2. Pleterski 2025 — legal, data and governance pathways (Slovenia and Croatia) (NEW)
1. Pleterski, N., "Parametric Insurance for Sustainable Disaster Risk Finance: Legal, Data, and Governance Pathways in Slovenia and Croatia", *Sustainability* 17(21):9643 (2025).\[51\] https://www.mdpi.com/2071-1050/17/21/9643. Peer-reviewed (review). **NEW.**
2. Type: conceptual (legal, governance and disaster-risk-finance).
3. Peril and geography: floods (August 2023, Slovenia) and earthquakes (2020, Croatia).
4. Stages: frames parametric cover strictly as a complement to indemnity. Proposes narrowly scoped pilots with:\[52\]
   - verifiable, publicly sourced triggers;
   - version-controlled calculations;
   - pre-tested basis-risk disclosures;
   - reversible, auditable settlements with human oversight.
5–6. Basis risk is handled through disclosure and dispute-resolution safeguards; the paper notes cat-in-a-box and cat-in-a-grid layouts for spatial basis risk. Not quantitative.\[52\]
7. Code: n/a.
8. Urban pluvial: **Medium** (governance template transfers).
9. Limitations: no quantitative design. It reviews the New York statute (A10344/S9420, Insurance Law § 3416 disclosures).\[52\]

### F3. ECLAC — parametric flood and drought framework for Caribbean farmers and agricultural SMEs (NEW)
1. McLean, S., Charles, D., Serville, D. (ECLAC), "Designing a parametric flood and drought insurance framework for Caribbean farmers and agricultural SMEs: case studies of Belize and Saint Vincent and the Grenadines" (87 pp.). https://www.cepal.org/en/publications/90295-designing-parametric-flood-and-drought-insurance-framework-caribbean-farmers-and. Institutional report, published 3 September 2026 in the series "Studies and Perspectives – ECLAC Subregional Headquarters for The Caribbean" (from search snippets of CEPAL pages; not fetched). **NEW.**
2. Type: conceptual (meso-level risk layering with blockchain execution).
3. Peril: excess rain (flood) and deficit rain (drought).
4. Stages:
   - Excess-rain trigger is dual: a hurricane must affect the country *and* rainfall must exceed the upper bound of a 95% confidence interval.
   - Drought trigger mirrors this with an El Niño declaration.
   - Risk is ceded to a catastrophe bond issued by a special purpose vehicle (SPV) programmed with the same triggers.\[53\]
5–6. No basis-risk quantification identified.
7. Code: not identified.
8. Urban pluvial: **Low–Medium**. The dual-trigger gating idea transfers; the agricultural framing does not.
9. Limitations: not extracted.

### F4. Wharton Risk Center — parametric microinsurance proof of concept (NEW)
1. "Can Parametric Microinsurance Improve the Financial Resilience of Low-Income Households in the United States? A Proof-of-Concept Examination", Wharton Risk Management and Decision Processes Center report (2020). https://impact.wharton.upenn.edu/wp-content/uploads/2023/07/Proof-of-Concept-report-2020.pdf. \[54\] Working paper / institutional report. A journal version appears to exist, but its venue was not verified.\[55\] **NEW.**
2. Type: conceptual (distribution and equity design).
3. Peril: disasters including flood; United States.
4. Stages: delivery model. An aggregator (for example a community organisation) buys the policy and disburses to households. Basis risk is managed by aggregator post-disaster review and clear communication.\[54\]\[55\]
5–6. Basis risk is treated as an equity issue for vulnerable households; not quantified.\[54\]
7. Code: n/a.
8. Urban pluvial: **Medium–High (equity design)**. It is directly relevant to gap 8 framing, but has no metric.
9. Limitations: proof-of-concept only.

---

## Lineage pre-2020 and non-framework context (not scored)
- **AGU 2017 abstract, "A Strategy for a Parametric Flood Insurance Using Proxies"** (Bangladesh and Thailand). Index selection, then stepwise and logistic regression for trigger levels by return period, then performance measures. It reports that multiple rainfall + streamflow triggers reduced basis risk relative to single triggers.\[56\] This is the conceptual ancestor of C5's multi-index comparison. Conference abstract only.
- **Cat-in-a-box / cat-in-a-grid typology** (cited by A5 and F2) is the lineage for A5. The typology paper itself was not retrieved.

---

## Taxonomy and lineage

Builds-on relations (→ = "is built on by"; [c] = covered in earlier survey):
- **Cat-model engineering:** Figueiredo 2018 [c] → Steinmann 2023 [c] → climada_petals cat_bonds [c]; Figueiredo 2018 → Cesarini 2021 → GFDRR SMART [c]; PTRA/PSHA + basis-risk optimisation → Miki 2025 (tsunami) and Fg 2026 (earthquake); cat-in-a-box/grid typology → Chen et al. 2026 *Risks*, from the same group as the Hybrid ML hurricane paper [c].
- **Contract theory:** Zhang, Tan & Weng 2019 [c] → Chen, Lu, Zhang & Zhu 2024; → Integrated Design NAAJ 2026 [c]; → Lopez & Nkameni 2025/26. Louaas & Picard 2026 is cited by the expectile line 2505.02607 → 2604.21372 [c].
- **EO index validation (Bangladesh):** AGU 2017 proxies → Tellman 2022 → Thomas 2023 → Saunders 2025; news-media extraction 2023 feeds the same line. SPEED 2021 [c], Wu 2023 (Henan) and Jakarta [c] form a rainfall-trigger line.
- **Urban monitoring:** Tran et al. 2026 *J. Hydrol.* → Cheng et al. 2026.
- **Standalone:** arXiv 2409.16599 (portfolio geometry); governance items FSI–IAIS 2024, Pleterski 2025, ECLAC, Wharton, Rabehaja 2024.

The lineage shows three separate traditions that rarely cite each other:
- **Catastrophe-model engineering:** Figueiredo → Steinmann → Miki and Fg.
- **Actuarial and economic contract theory:** Zhang/Tan/Weng → Chen et al. 2024, Lopez & Nkameni, Louaas & Picard, expectiles.
- **Earth-observation index validation:** Tellman → Thomas → Saunders.

An urban pluvial framework needs all three, and no paper found combines them.

---

## Comparison matrix

Legend: ✔ covered; ◐ partial; – absent. Validation target: Mod = modelled loss; Obs = observed or official loss; Ev = event list / extreme years; Clm = claims; None.

| Framework | Type | Status | Flag | Peril / place | Index | Threshold | Payout | Pricing | Basis-risk validation | Code / licence | Urban pluvial |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Figueiredo 2018 | Pipeline | Peer-rev. | Covered (lineage) | Multi | ✔ | ✔ | ✔ | ◐ | Mod | n.v. | Medium |
| Steinmann 2023 | Pipeline | Peer-rev. | Covered | TC, generic | ✔ | ✔ | ✔ | ◐ | Mod | CLIMADA open | Med–High |
| Miki 2025 | Pipeline | Peer-rev. | NEW | Tsunami, Sendai | ✔ | ✔ (BayesOpt) | ✔ | ◐ (EO) | Mod (TVaR/EO) | n.v. | High (method) |
| Fg 2026 | Pipeline | Preprint | NEW | EQ, Indonesia | ✔ | ✔ (AEP) | ✔ | ✔ | Mod (feedback) | n.v. | Medium |
| Chen et al. 2026 (Risks) | Pipeline | Peer-rev. | NEW | TC, Jamaica | ✔ | ✔ | ✔ | – | Mod (5-fold CV) | n.v. | Medium |
| Wu et al. 2023 (Henan) | Pipeline | Peer-rev. | NEW | Urban rainstorm, China | ✔ | ✔ (50 mm/24 h) | ✔ (3-tier) | – | Obs (aggregate loss) | n.i. | High (peril) |
| Jakarta EVT–copula | Pipeline | Peer-rev. | Covered | Urban flood, Jakarta | ✔ | ✔ | ✔ | ✔ | Ev/Obs | n.v. | High |
| Chen, Lu, Zhang, Zhu 2024 | Component | Peer-rev. | NEW | Weather–crop, Illinois | ✔ | ◐ | ✔ | ✔ | Obs (yield) | n.v. | Medium |
| Louaas & Picard 2026 | Component | Peer-rev. | NEW | Generic | – | ◐ | ✔ | ◐ | Theory | n/a | Medium |
| Lopez & Nkameni (2507.18207) | Component | Preprint | NEW | Tornado, US | ◐ | ✔ | ✔ | ◐ | Obs (losses) | n.v. | Medium |
| Lopez & Nkameni (2507.18240) | Component | Preprint | NEW | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | n.v. | Unrated |
| Expectiles (2505.02607, 2604.21372) | Component | Preprint | Covered | Generic | – | – | ✔ | ◐ | Theory | n.v. | Med–High |
| Cesarini 2021 NHESS | Component | Peer-rev. | NEW | Flood/drought, DR | ✔ | ✔ (classifier) | – | – | Ev (F1) | n.v. | Med–High |
| Thomas 2023 JSTARS | Component | Peer-rev. | NEW | Fluvial, Bangladesh | ✔ | – | – | – | Obs (gov. damage R²), Ev | GitHub, no licence | Medium |
| Tellman 2022 | Component | Peer-rev. | NEW | Fluvial, BD/Argentina | ✔ | ✔ (EP) | ◐ | ✔ | None (stat. uncertainty) | n.v. | Medium |
| Saunders 2025 | Component | Peer-rev. | NEW | Fluvial, Bangladesh | ✔ (5 sets) | ✔ | ◐ (simulated) | – | Ev (2004/2007) | n.v. | Medium |
| News-media extraction 2023 | Component | Preprint | NEW | Flood, Bangladesh | ◐ | – | – | – | None (ρ vs SAR) | dataset; lic. n.v. | Med–High (data) |
| Rabehaja 2024 | Component | Peer-rev. | NEW | Generic | ◐ | ✔ (adjudication) | ◐ | – | None | n.v. | Medium |
| arXiv 2409.16599 | Component | Preprint | NEW | Weather, generic | – | ◐ | – | – | Mod (binary) | n.v. | High (concept) |
| Cheng et al. 2026 OED | Component | Preprint | NEW | Urban pluvial, Detroit | – | – | – | – | None (EIG) | on request | High |
| SPEED 2021 | Component | Peer-rev. | Covered | Flood, Philippines | ✔ | ✔ | – | – | Ev | n.v. | Medium |
| FSI–IAIS 2024 | Conceptual | Inst. WP | NEW | NatCat | ◐ | ◐ | ◐ | – | None | n/a | Medium |
| Pleterski 2025 | Conceptual | Peer-rev. | NEW | Flood/EQ, SI/HR | ◐ | – | – | – | None | n/a | Medium |
| ECLAC Caribbean | Conceptual | Inst. report | NEW | Flood/drought | ✔ | ✔ (dual) | ◐ | ◐ (cat bond) | None | n.i. | Low–Med |
| Wharton microinsurance | Conceptual | WP | NEW | Disasters, US | – | – | ◐ | ◐ | None | n/a | Med–High |
| Allianz Ghana / EDF NYC | Conceptual/impl. | Inst. report | Covered | Urban flood | ✔ | ✔ | ✔ | ◐ | Mod/Ev | n.v. | High |

n.v. = not verified; n.i. = none identified; n/a = not applicable.

---

## Gap-mapping table (eight gaps from the earlier survey)

● fully addressed; ◐ partly; ○ not at all. Only frameworks with at least one ◐ are listed; all others score ○ on every gap.

| Framework | G1 urban pluvial trigger vs observed losses/claims | G2 latent-class fusion of noisy reports | G3 ML emulator of urban 2D model, error → basis risk | G4 optimal sensor density/placement | G5 operational basis risk of non-continuous footprints | G6 open urban pluvial hazard set / benchmark | G7 quantitative regulatory basis-risk standard | G8 bias-aware payout equity |
|---|---|---|---|---|---|---|---|---|
| Wu et al. 2023 (Henan) | ◐ (urban rainfall trigger; losses vs official totals, not claims) | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| Jakarta EVT–copula [covered] | ◐ (affected-RW counts) | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| Miki 2025 | ○ | ○ | ○ | ◐ (index/observation-point location effect) | ○ | ○ | ◐ (TVaR ≤ indemnity residual as acceptability rule) | ○ |
| Cheng et al. 2026 | ○ | ○ | ◐ (NN surrogate of tRIBS-Urban; error not propagated) | ◐ (single-sensor EIG; not payout-targeted) | ○ | ○ | ○ | ○ |
| arXiv 2409.16599 | ○ | ○ | ○ | ◐ (distance/footprint-radius law) | ○ | ○ | ○ | ○ |
| Thomas 2023 | ○ | ◐ (convergence of evidence across sources, informal) | ○ | ○ | ◐ (revisit, record length, timeliness criteria) | ◐ (code public, no licence; fluvial) | ○ | ○ |
| Saunders 2025 | ○ | ◐ (multi-index agreement, Jaccard) | ○ | ○ | ◐ (payout timing differs by weeks between indices) | ○ | ○ | ○ |
| News-media extraction 2023 | ○ | ◐ (creates a noisy-report source; no fusion model) | ○ | ○ | ○ | ◐ (public text dataset; not urban pluvial) | ○ | ○ |
| Rabehaja 2024 | ○ | ◐ (trust-weighted multi-source oracle) | ○ | ○ | ○ | ○ | ○ | ○ |
| FSI–IAIS 2024 | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (supervisory framing, no metric) | ○ |
| Pleterski 2025 | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (pre-tested basis-risk disclosure) | ◐ (fairness safeguards) |
| Wharton microinsurance | ○ | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (aggregator model for low-income households) |
| Fg 2026 | ○ | ○ | ○ | ○ | ○ | ○ | ◐ (parametric vs indemnity segmentation rule) | ○ |
| Steinmann 2023 [covered] | ○ | ○ | ○ | ○ | ○ | ◐ (open stack, no pluvial set) | ○ | ○ |

**Reading of the gap table:**
- No gap is fully closed.
- Gaps 2, 6 and 8 remain essentially open. The partial marks come from data sources, trust weighting or qualitative safeguards, not from probabilistic fusion, an open urban benchmark or bias-propagating calibration.
- Gap 4 has the most concrete methodological progress. Combining Cheng et al.'s goal-oriented EIG (with Z set to the payout statistic) and the distance/footprint-ratio result of arXiv 2409.16599 gives a ready-made research design.

### New gaps identified in this pass
9. **No joint optimisation of index, threshold and payout under a tail constraint for any flood peril.** Miki et al. do it for tsunami, and Fg feeds basis risk back into pricing for earthquakes; no flood analogue was found.\[1\]\[10\]
10. **The basis-risk metric is not standardised across frameworks.** Metrics in use include binary disagreement (2409.16599), RMSE of the difference (Steinmann), TVaR of shortfall plus expected overpayment (Miki), compensation/loss ratio (Lopez & Nkameni), F1/ρ/R² proxies (Thomas), and accuracy/timeliness/uncertainty (Saunders). Results are not comparable, which also blocks gap 7.
11. **Record-length versus resolution trade-off.** High-resolution sensors (Sentinel-1, IoT depth gauges) lack the more-than-15-year history needed for pricing (Thomas et al.). No framework formally splices short high-resolution and long coarse records for urban indices.
12. **Validation stops at "extreme years" or aggregate official losses.** Household and asset-level outcomes are absent even in the strongest EO frameworks (Saunders et al.), and fluvial work shows the same scarcity of loss data as urban work.\[34\]
13. **Reproducibility reporting is weak.** Most NEW frameworks do not state a code repository or licence; the one public repository found (Thomas et al.) has no licence file.

---

## Caveats and verification log
- **Full text read:** Cheng et al. arXiv 2608.21182; Lopez & Nkameni arXiv 2507.18207 (introduction and setup); Miki et al. 2025 (first pages, including the objective and constraint).
- **Abstract, metadata, snippets or secondary sources only:** Louaas & Picard 2026 (paywalled); Chen et al. 2024 *Management Science*; Thomas 2023; Tellman 2022; Saunders 2025 (Wiley and IEEE blocked; sub-search used the author blog, a university news release and the accepted manuscript); Fg 2026 (abstract only); Chen et al. 2026 *Risks* (abstract); Wu et al. 2023 (abstract); FSI–IAIS; Pleterski; ECLAC; Wharton; Rabehaja.
- **Unconfirmed:**
  - publication status of arXiv 2507.18207, 2507.18240, 2409.16599, 2312.14943 and 2608.21182;
  - the journal venue of the Wharton proof-of-concept;
  - author lists for Fg 2026, arXiv 2312.14943 and the ECLAC report are taken from search snippets, not fetched pages; the Cesarini 2021 list is taken from a citing paper's reference list;
  - Saunders et al.'s Data Availability Statement. The 21% uncertainty reduction (version of record) vs 18% (preprint) comes from a Wiley search snippet, not the fetched full text.
- **Industry co-authorship:** Miki et al. (Swiss Re) and Chen et al. 2026 (Guy Carpenter) have industry co-authors.\[1\]\[11\] Commercial interests should be considered when reading claims about specific trigger choices.
- **Out of scope:** commercial sensor-trigger products are excluded as frameworks; supervisory material (FSI–IAIS) confirms on-site depth sensors are used in flood parametric practice.\[50\]
- **Theses:** none retrieved within budget; a dedicated university-repository search is the obvious next step.

## Sources

1. <https://www.nature.com/articles/s44304-025-00127-x.pdf>
2. [Matching Urban Flood Sensor Placement to Monitoring Objectives Using Bayesian Optimal Experimental Design](https://arxiv.org/pdf/2608.21182)
3. [When Indemnity Insurance Fails: Parametric Coverage under Binding Budget and Risk Constraints](https://arxiv.org/pdf/2512.21973)
4. [Application of parametric insurance in principle‐compliant and innovative ways](https://ideas.repec.org/a/bla/rmgtin/v23y2020i2p121-150.html)
5. [A generalized framework for designing open-source natural hazard parametric insurance](https://link.springer.com/article/10.1007/s10669-023-09934-x)
6. [(PDF) A generalized framework for designing open-source natural hazard parametric insurance](https://www.researchgate.net/publication/373629006_A_generalized_framework_for_designing_open-source_natural_hazard_parametric_insurance)
7. [A proposed approach towards minimizing basis risk in tsunami parametric insurance scheme](https://www.scilit.com/publications/0bb9c6511c2aa09b806029d4b81c5a3f)
8. [A new wave in disaster financing: Parametric insurance for tsunami damage](https://phys.org/news/2025-08-disaster-parametric-tsunami.html)
9. [A proposed approach towards minimizing basis risk in tsunami parametric insurance scheme](https://www.nature.com/articles/s44304-025-00127-x)
10. [A traceable grid-based framework for earthquake parametric insurance pricing: methodology and case studies in Indonesia](https://egusphere.copernicus.org/preprints/2026/egusphere-2026-2681/)
11. <https://www.mdpi.com/2227-9091/14/9/196>
12. [Urban Flood Loss Assessment and Index Insurance Compensation Estimation by Integrating Remote Sensing and Rainfall Multi-Source Data: A Case Study of the 2021 Henan Rainstorm](https://doi.org/10.3390/su151511639)
13. [Integration of Extreme Value Models and Vine Copula for Urban Flood Parametric Insurance Premium](https://doi.org/10.29313/statistika.v25i2.8247)
14. [Technical Report August 2024](https://www.allianz.com/content/dam/onemarketing/azcom/Allianz_com/sustainability/Project-C5.23-ISF-Ghana-Parametric-Flood-Solution-Technical-Report-ForPublication.pdf)
15. [Division of Finance](https://www.ntu.edu.sg/business/academic-divisions/finance/our-research)
16. [Managing Weather Risk with a Neural Network-Based Index Insurance \* Abstract](https://chenzhanhui.people.ust.hk/Chen_Lu_Zhang_Zhu.pdf)
17. [Managing Weather Risk with a Neural Network-Based Index Insurance](https://www.semanticscholar.org/paper/Managing-Weather-Risk-with-a-Neural-Network-Based-Chen-Lu/e00e804613ac05f23bca20a3239e53506586fb41)
18. [On the design of optimal parametric insurance](https://link.springer.com/article/10.1057/s10713-026-00113-x)
19. <https://arxiv.org/pdf/2507.18207>
20. [Satellite precipitation–based extreme event detection for flood index insurance - ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S2212420921000741)
21. [NHESS - The potential of machine learning for weather index insurance](https://nhess.copernicus.org/articles/21/2379/2021/)
22. [(PDF) A Framework to Assess Remote Sensing Algorithms for Satellite-Based Flood Index Insurance](https://www.researchgate.net/publication/368437762_A_framework_to_assess_remote_sensing_algorithms_for_satellite-based_flood_index_insurance)
23. [A Framework to Assess Remote Sensing Algorithms for Satellite-Based Flood Index Insurance - University of Arizona](https://experts.arizona.edu/en/publications/a-framework-to-assess-remote-sensing-algorithms-for-satellite-bas/)
24. [(PDF) SAR-based dynamic information retrieving of the Beijing-Tianjin-Hebei flood-inundation happened in July 2023, North China](https://www.researchgate.net/publication/381962455_SAR-based_dynamic_information_retrieving_of_the_Beijing-Tianjin-Hebei_flood-inundation_happened_in_July_2023_North_China)
25. [A framework to assess remote sensing algorithms for ...](https://ieeexplore.ieee.org/ielaam/4609443/9973430/10042166-aam.pdf)
26. [A Framework to Assess Remote Sensing Algorithms for Satellite-Based Flood Index Insurance](https://ieeexplore.ieee.org/document/10042166/)
27. [IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing (Jan 2023)](https://doaj.org/article/eb038b67b48b4831b24ed89e432fa83e)
28. [(PDF) Inferring the past: a combined CNN-LSTM deep learning framework to fuse satellites for historical inundation mapping](https://www.researchgate.net/publication/370442860_Inferring_the_past_a_combined_CNN-LSTM_deep_learning_framework_to_fuse_satellites_for_historical_inundation_mapping)
29. [GitHub - mitchellthomas1/S1-Flood-Bangladesh: Repository housing data creation tools for running Sentinel-1 flood algorithm for index insurnace applications described in Thomas et al. (In Review) · GitHub](https://github.com/mitchellthomas1/S1-Flood-Bangladesh)
30. [Regional Index Insurance Using Satellite‐Based Fractional Flooded Area - Tellman - 2022 - Earth's Future - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/abs/10.1029/2021EF002418)
31. [Regional Index Insurance Using Satellite-Based Fractional Flooded Area - University of Arizona](https://experts.arizona.edu/en/publications/regional-index-insurance-using-satellite-based-fractional-flooded/)
32. [Regional Index Insurance using Satellite-based Fractional Flooded Area](https://essopenarchive.org/doi/full/10.1002/essoar.10510437.1)
33. [Regional Index Insurance Using Satellite‐Based Fractional Flooded Area - Tellman - 2022 - Earth's Future - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2021EF002418)
34. [Sensitivity to Data Choice for Index‐Based Flood Insurance - Saunders - 2025 - Earth's Future - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2025EF005966)
35. [Sensitivity to Data Choice for Index-Based Flood Insurance](https://d197for5662m48.cloudfront.net/documents/publicationstatus/242528/preprint_pdf/595d99888c3d7f42fd95c070819b868a.pdf)
36. [Sensitivity to Data Choice for Index-Based Flood Insurance](https://essopenarchive.org/doi/full/10.22541/essoar.173775731.13508335/v1)
37. [Dr. Beth Tellman](https://sciprofiles.com/profile/1125912?amp=&amp=)
38. [Study Shows Flood Insurance Depends on Data Analysis](https://wrrc.arizona.edu/news/study-shows-flood-insurance-depends-data-analysis)
39. [Sensitivity to Data Choice for Index‐Based Flood Insurance - Saunders - 2025 - Earth's Future - Wiley Online Library](https://doi.org/10.1029/2025EF005966)
40. [New publication on data choice for index-based flood insurance](https://alex-saunders00.github.io/data-choice-index-based-flood-insurance/)
41. [Sensitivity to Data Choice for Index‐Based Flood Insurance Alex Saunders1](https://agupubs.onlinelibrary.wiley.com/doi/pdfdirect/10.1029/2025EF005966)
42. [Alex SAUNDERS](https://www.researchgate.net/profile/Alex-Saunders-12)
43. [Sensitivity to Data Choice for Index‐Based Flood Insurance - Saunders - 2025 - Earth's Future - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2025EF005966?af=R)
44. [Max Mauerman on alphaXiv](https://www.alphaxiv.org/@max-mauerman)
45. [Flood Event Extraction from News Media to Support Satellite-Based Flood Insurance](https://arxiv.org/pdf/2312.14943)
46. [A blockchain-based approach for parametric insurance under multiple sources of truth - Macquarie University](https://researchers.mq.edu.au/en/publications/a-blockchain-based-approach-for-parametric-insurance-under-multip/)
47. [InsureConnect: Blockchain and Digital Identity for the Property Insurance Market](https://arxiv.org/pdf/2605.02824)
48. [(PDF) Managing Basis Risks in Weather Parametric Insurance: A Quantitative Study of Diversification and Key Influencing Factors](https://www.researchgate.net/publication/384364286_Managing_Basis_Risks_in_Weather_Parametric_Insurance_A_Quantitative_Study_of_Diversification_and_Key_Influencing_Factors)
49. [Managing Basis Risks in Weather Parametric Insurance: A Quantitative Study of Diversification and Key Influencing Factors](https://arxiv.org/pdf/2409.16599)
50. [FSI Insights on policy implementation No 62 Uncertain waters: can parametric](https://www.iais.org/uploads/2024/12/FSI-IAIS-Insights-on-parametric-insurance.pdf)
51. [A Review of Trigger Index Construction Methods for Index-Based Flood Insurance](https://doi.org/10.3390/w18111274)
52. [Parametric Insurance for Sustainable Disaster Risk Finance: Legal, Data, and Governance Pathways in Slovenia and Croatia](https://www.mdpi.com/2071-1050/17/21/9643)
53. [Designing a parametric flood and drought insurance framework for Caribbean farmers and agricultural SMEs: case studies of Belize and Saint Vincent and the Grenadines](https://www.cepal.org/en/publications/90295-designing-parametric-flood-and-drought-insurance-framework-caribbean-farmers-and)
54. [Parametric Microinsurance Report - Wharton Impact](https://impact.wharton.upenn.edu/wp-content/uploads/2023/07/Proof-of-Concept-report-2020.pdf)
55. [(PDF) Can Parametric Microinsurance Improve the Financial Resilience of Low-Income Households in the United States?: A Proof-of-Concept Examination](https://www.researchgate.net/publication/353584853_Can_Parametric_Microinsurance_Improve_the_Financial_Resilience_of_Low-Income_Households_in_the_United_States_A_Proof-of-Concept_Examination)
56. [A Strategy for a Parametric Flood Insurance Using Proxies - NASA/ADS](https://ui.adsabs.harvard.edu/abs/2017AGUFM.H13O..08H/abstract)
