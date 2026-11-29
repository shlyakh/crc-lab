# Open Frameworks for Physical Climate and Natural-Hazard Risk Assessment: A Technical Comparison (as of 29 November 2026)

The eleven frameworks fall into three families that do different jobs. The first is event-set catastrophe-loss engines that compute period-based AEP/OEP curves from a finite stochastic catalogue: Oasis LMF, OpenQuake, CAPRA, and RiskScape in probabilistic mode. The second is per-location hazard-curve/distribution frameworks that propagate return-period maps or fitted distributions through damage functions: Climate Risk Commons (CRC), OS-Climate physrisk, and Delft-FIAT in risk mode. CLIMADA sits between the two families: it uses event sets with per-event frequencies and has built-in adaptation cost-benefit.\[1\] The third is deterministic or scenario flood-impact and planning tools: FEMA Hazus/FAST and Deltares FloodAdapt. No published study benchmarks more than one of the open multi-hazard engines against another on identical inputs, so the comparison below rests on documentation, release notes and code-level conventions rather than on independent validation.

## TL;DR

- **Conventions differ at the core.** Oasis LMF and OpenQuake define 1-in-T losses empirically from period/event loss tables over a finite simulated time span: Oasis through ORD EPT/PSEPT tables with AEP/OEP, TVaR and period weights; OpenQuake through `losses_by_period` with log-interpolation inside (eff_time/E, eff_time). CLIMADA derives return periods from cumulative event frequencies (`np.cumsum(frequency)`) with linear interpolation via `np.interp`. CRC instead stores a fitted or tabulated probability law per H3 cell. Its portfolio `value_rpT` outputs are impact(hazard_rpT), not loss return levels, and it has no event-set AEP/OEP machinery that I could verify.
- **CRC is the newest and fastest-moving.** It launched publicly on 17 November 2026.\[2\] crc-framework reached v1.0.0 on 24 November 2026 and v1.1.0 on 26 November 2026,\[3\]\[4\] and crc-sdk reached v1.0.0 on 24 November 2026, with a 1.2.0a1 prerelease PR merged on 27 November 2026.\[5\]\[6\] It has the most explicit agent-facing tooling of any framework here: AGENTS.md/CLAUDE.md, llms.txt, AI "skills", an MCP config, JSON-Schema-validated numerical documents, and per-dataset licence/checksum provenance.\[7\] Its community footprint is very small (single-digit GitHub stars) and it has no independent validation yet.\[8\]
- **Maturity and validation sit mostly with the older tools.** OpenQuake (v3.26.2, July 2026; LTS 3.23.5, September 2026), Oasis LMF (2.5.8, September 2026), CLIMADA (6.2.0, docs dated 6 November 2026), Hazus (7.2, June 2026) and RiskScape (1.14.0, July 2026) are all actively released.\[9\]\[10\] Only CLIMADA has documented regulator-built tooling (EIOPA's CLIMADA-App, IAIS NatCat tool).\[11\]\[12\] CAPRA-GIS has not been released since v2.4.0 (August 2018).\[13\]

## Key Findings

1. **Loss-statistic conventions are the main technical difference.**
   - Oasis's ORD Exceedance Probability Table reports "VaRs and TVaRs of maximum and aggregate event losses in a period".\[14\] Here OEP is based on the maximum event loss per period and AEP on the aggregate loss per period.\[15\]
   - Oasis offers four EP variants:
     - full uncertainty: all samples treated as repeat years;
     - per-sample "wheatsheaf" (PSEPT);
     - wheatsheaf mean: the average across samples of the loss at each return period;
     - sample-mean losses.
   - Optional period weights are applied in both the leccalc (EP) and aalcalc (AAL) calculations.
   - OpenQuake computes the T-year loss by sorting the E event losses and assigning empirical periods eff_time/k. It then log-interpolates at the requested return period and returns zero below eff_time/E and NaN above eff_time, explicitly refusing "the temptation to extrapolate".\[16\]
   - CLIMADA exposes `aai_agg` (average impact per 1/frequency_unit), `eai_exp` (per-exposure expected impact) and `calc_freq_curve(return_per)`, which "use[s] impact's frequencies if not provided".\[17\]
2. **CRC's object model is a distribution per location, not an event set.**
   - Canonical hazard rows key on an unsigned H3 `cell_index` and carry parameters for Fitted, Hurdle, PointMass or Tabulated distributions.\[18\]
   - Schema 1.3 metadata records `probability_semantics` and `source_return_period_convention` (`one_minus_inverse` or `poisson`), together with licence, attribution, retrieval time, checksum and fit provenance.\[19\]
   - The SDK documents that `value_rp100 = impact(hazard_rp100)`, i.e. the return period identifies the hazard event, not the loss. Users are pointed to the framework's distribution interface for the risk-analysis interpretation.\[18\]
   - Portfolio aggregation produces VaR/CVaR, under explicit binary-outcome and independence assumptions in the reference skill.\[7\]
3. **Cost-benefit of adaptation is built in only in CLIMADA, CAPRA and FloodAdapt, and partly in Delft-FIAT's toolbox.**
   - CLIMADA's cost-benefit metrics include `tot_climate_risk`, `benefit` and `cost_ben_ratio`.\[20\]
   - CAPRA advertises "probabilistic cost-benefit ratio" evaluation.\[21\]
   - FloodAdapt has a benefit-analysis module (bug-fixed in v1.1.13).\[22\]
   - Delft-FIAT's companion fiat_toolbox adds equity-weighted risk metrics.\[23\]
   - I could not verify an adaptation-measure or cost-benefit module in CRC, Oasis, OpenQuake, physrisk, RiskScape or FAST.
4. **Head-to-head evidence is thin.** The only quantitative multi-model comparison found involving listed tools is Hazus vs FAST vs HEC-FIA (Frontiers in Environmental Science, 2021).\[24\] The other comparisons are qualitative reviews (GFDRR 2014; IDB 2025) or single-engine validations.\[25\]\[26\]

## Details by framework

### 1. Climate Risk Commons (CRC): crc-sdk, crc-framework-rs, crc-docs (RiskThinking)

**Repository state (inspected 29 Nov 2026):**

| Repository | Commits | Stars | Forks | Agent files | Releases |
|---|---|---|---|---|---|
| crc-sdk | 140 | 4 | 2 | AGENTS.md, CLAUDE.md | v1.0.0a1 (23 Nov 2026), v1.0.0a2 (24 Nov 2026), v1.0.0 (24 Nov 2026); PR #60 "Release crc-sdk 1.0.1" merged 25 Nov 2026; PR #87 "Release crc-sdk 1.2.0a1" merged 27 Nov 2026 (requires crc-framework>=1.1,<2) |
| crc-framework-rs | 55 | 3 | 1 | AGENTS.md, CLAUDE.md, THIRD_PARTY_NOTICES.md | v0.3.0a1 and v0.3.0 (7 Oct 2026), v0.4.0 (19 Oct), v0.5.0 (26 Oct), v0.5.3 (27 Oct), v1.0.0 (24 Nov), v1.1.0 (26 Nov 2026); PyPI shows crc-framework 1.1.0; PR #46 prepares 1.2.0-alpha.2 (merge date not verified) |
| crc-docs | 81 | 2 | 2 | .agents/skills, .claude, .mcp.json, llms.txt, AGENTS.md | No tagged releases observed |

- One crc-sdk PR is open.\[8\]
- The crc-docs search snippet states a "current reproducible baseline" of crc-sdk 0.7.1 / crc-framework 0.2.5.\[7\] This conflicts with the v1.x tags and is probably stale text; I could not confirm which baseline the current README asserts.
- A companion `cdt-express-mcp` repository is referenced for the commercial Climate Digital Twin.\[7\]

**Purpose and users.**
- crc-sdk is meant to "fetch open climate-hazard data, fit it into one canonical curve format, and evaluate asset portfolios at return periods".\[27\]
- crc-framework is the "Rust computation core with official Python and JavaScript/WebAssembly bindings". It "turns hazard distributions into comparable impact microscores, scenario branches, and portfolio-level VaR/CVaR risk metrics".\[28\]\[29\]
- The launch press release (EZ Newswire, 17 Nov 2026) targets "banks, insurers, asset managers, and regulators" and positions CRC as "a common standard … to compare sources side by side".\[2\] That is promotional language. A Climate AI Nordics repost (26 Aug 2026) calls it "the world's first true stochastic climate physical-risk system", a marketing claim I could not verify.\[30\]

**Hazard data and licences.**
- "CRC Open" provides 63 pre-fitted hazards under SSP5-8.5 and is licensed CC BY-NC 4.0. Other pathways are "on request", and all pathways are available only in the commercial CDT.\[7\]
- The SDK has adapters for JRC EFAS/GloFAS river flood, JRC EDO soil-moisture drought, ERA5 extremes, CMIP6 and NEX-GDDP-CMIP6, NOAA ISD/GHCNh and ECCC IDF stations, USGS, CHIRPS, IBTrACS, HYDAT, NOAA water levels and sea level, OS-Climate Zarr rasters, USDA CDL and Fields of The World. Users can also bring their own tables, Zarr or rasters.\[8\]
- "Every canonical file records its source licence and attribution."\[8\]
- CRC Open Dataset 2.0 is served from a public pointer (`data.riskthinking.ai/crc-open/_CURRENT.json`) with checksum-pinned files (PR #50, 24 Nov 2026).\[31\]

**Hazard representation.**
- Hazard is stored as fitted parametric, hurdle (zero-inflated), point-mass, tabulated, or `no_data` laws per H3 cell. The tabulated form (schema 1.2) uses `curve_probabilities`/`curve_values` with `linear_probability` interpolation.\[19\]
- The caller must choose the distribution family. For zero-heavy hazards the caller must also supply a `HurdleFitPolicy`, and "the SDK does not infer an exact point mass from sparse knots".\[8\]
- crc-framework 1.0 separates evidence from laws: a `QuantileCurve` holds what a source published, and a `Distribution` is a complete law. Completing a curve is "an explicit, recorded step".\[3\]
- `exceedance`, `mass` and `cdf(inclusive=...)` handle point masses, and `statistics` reports infinite or undefined moments rather than a number.\[3\]
- The quick start shows that `TabulatedDistribution.from_return_periods(...)` followed by `.ppf(0.99)` gives the 100-year level.\[28\] This is consistent with a non-exceedance probability of 1 − 1/T.
- Fitting uses typed specifications and a `FitRecord` "lists every candidate tried and why the winner was chosen". The documented options include L-moments and censoring.\[3\]\[32\]

**Vulnerability and impact.**
- Built-in "CRC generic impact functions" are provided, or users bring their own. An impact-function JSON schema was published as v1.0.0 in crc-framework v0.5.0 (26 Oct 2026).\[7\]\[33\]
- v1.0.0 claims damage functions "push hazard distributions through exactly, including decreasing and step functions, with typed measurements and units".\[3\]
- v1.1.0 "establish[ed] calibration facts for seven built-in impact models", retired the hot-days model, and requires wildland-urban-interface input for fire-weather damage.\[4\]
- A reviewer note on the 1.0.0-alpha.1 PR flagged that `Impact.expectation` was exact-only, so sigmoid and clamped-linear functions over parametric/hurdle laws failed.\[34\] I could not verify whether this was resolved before 1.0.0.

**Exposure.**
- Exposure is user-supplied point assets (asset_id, longitude, latitude as Arrow tables).\[8\]
- Agricultural layers are available (USDA CDL pixels, FTW field polygons). The SDK warns that these "are not … acreage, yield, or financial exposure".\[19\]
- Company and asset data are available only in the commercial CDT.\[7\]

**Loss statistics.**
- Portfolio evaluation at return periods gives impact at the hazard quantile, with the documented `value_rp100 = impact(hazard_rp100)` semantics.\[18\]
- The framework provides portfolio VaR/CVaR. The reference portfolio skill states its "explicit binary outcomes and independence assumptions".\[7\]
- I found no AAL, AEP/OEP event-set curves, or event-weight handling in CRC documentation. The schema's `source_return_period_convention` (`one_minus_inverse` vs `poisson`) records how a source's T maps to probability. The exact formulas behind those labels were not verified from the ADR text.

**Uncertainty.**
- Schema 1.3 can tag `probability_semantics` as `projection_uncertainty` or `estimate_confidence`. It also records `ensemble` metadata (single_member/pooled, models, members, downscaling, bias adjustment) and fit diagnostics.\[19\]
- I found no documented Monte Carlo or secondary-uncertainty sampling of vulnerability.

**Adaptation and cost-benefit.** Not found in documentation.

**Licence, governance, funding.**
- crc-sdk and crc-framework are AGPL-3.0-or-later. Parts of the numerical code derive from SciPy and Cephes.\[28\]\[35\]
- CRC Open data is CC BY-NC 4.0.\[8\]
- CRC is "stewarded by RiskThinkingFoundation; contributed by RiskThinking.AI, Toronto". riskthinking.org describes "the not-for-profit that holds" the specification and reference implementation.\[35\]\[36\]
- Seven contributors are listed, all apparently RiskThinking staff (inferred from the contributor list, not verified).\[8\]
- Release cadence in Oct–Nov 2026 was several tags per week.\[33\]\[37\]\[38\]\[39\]\[40\]
- Community channels are a Discord server and GitHub issues.\[7\]

**Agent/script drivability.**
- The API uses lazy, immutable builders (`HazardDataset.crc_open().for_area(...).hazards([...]).horizons([...])`). `explain()` performs no I/O, and the plan then calls `materialize()` or `for_assets(...)`.\[8\]
- Columnar contracts are defined in `crc_sdk.schema` and Pydantic types in `crc_sdk.types`. crc-framework 1.0 provides "typed numerical/scientific JSON documents" validated "against the same JSON Schemas" in Python and JavaScript, plus a `release.json` ledger.\[3\]\[19\]\[34\]
- Agent-facing files are llms.txt, AGENTS.md, CLAUDE.md, `.agents/skills/*/SKILL.md` and `.mcp.json`.\[7\]
- Pipelines write a `summary.json` "with a plain-language answer and full provenance".\[7\]
- Datasets record "source, licence, attribution, retrieval time and checksum".\[7\]

**Independent validation.** None found. No peer-reviewed paper, benchmark or regulatory use was located.

### 2. CLIMADA (ETH Zürich)

- **Version.**
  - Core docs show "Version 6.2.0", dated 6 Nov 2026; the "latest" dev docs show 6.1.1-dev (4 Sep 2026).\[9\]\[41\]
  - climada_petals 6.2.0 was released on 15 Jun 2026 and added a multi-country optimised CAT-bond module.\[42\]\[43\]
- **Purpose and users.** CLIMADA is "a free and open-source software framework for climate risk assessment and adaptation option appraisal" for "researchers, policymakers, and businesses". It is "primarily developed and maintained by the Weather and Climate Risks Group at ETH Zürich".\[9\]
- **Hazard.**
  - Hazard is represented as event sets with per-event frequencies: `Hazard` centroids × events, with `frequency_unit`.
  - Petals adds a TC rainfield model (physics-based "TCR" and R-CLIPER), Copernicus download and IBTrACS v4.1.\[44\]\[45\]
  - A per-dataset licence inventory for the CLIMADA Data API was not verified in this research.
- **Vulnerability.** Impact functions are held as an `ImpactFuncSet` (intensity–MDD/PAA curves); equality methods were added in a recent release.\[45\] The full form and user workflow were not re-verified here.
- **Exposure.** `Exposures` is a GeoDataFrame. LitPop is used in the IAIS NatCat tool (subagent finding from the IAIS technical documentation, Nov 2024).\[11\]
- **Loss statistics.**
  - `eai_exp` is the "expected impact for each exposure within a period of 1/frequency_unit".\[46\]
  - `aai_agg` is the "average impact within a period of 1/frequency_unit (aggregated)".\[46\]
  - `calc_freq_curve(return_per)` gives the "impact exceedance frequency curve", using the impact's frequencies if none are provided.\[47\]
  - Per the CLIMADA 6.1.0 source (`climada/engine/impact.py`), `calc_freq_curve` sorts events by `at_event` in descending order, computes `exceed_freq = np.cumsum(frequency)`, and interpolates linearly with `interp_imp = np.interp(return_per, ifc_return_per, ifc_impact)`; `np.interp` clamps to the end values rather than returning NaN outside the range, whereas `local_exceedance_impact` defaults to "linear interpolation on log-log scale". No OEP/AEP distinction was found. CLIMADA's curve is built from event impacts and frequencies, not from simulated years.
- **Uncertainty.** `climada.engine.unsequa` samples input variables for exposure, impact functions and hazard. It computes `aai_agg`, return-period impacts (default rp = [5, 10, 20, 50, 100, 250]), `eai_exp` and `at_event` per sample, plus cost-benefit metrics.\[48\]
- **Adaptation and cost-benefit.** Built in: CostBenefit metrics `tot_climate_risk`, `benefit`, `cost_ben_ratio`, `imp_meas_present`, `imp_meas_future`.\[20\]
- **Licence and governance.** GNU GPL v3 (per Aznar-Siguan & Bresch 2019, via the subagent).\[1\]\[49\] Run by ETH Zürich. Release cadence from observed versions is roughly two to three minor releases per year.
- **Agent drivability.** Python API, ReadTheDocs. No agent-specific documentation found.
- **Validation and use.**
  - EIOPA released a new CLIMADA-App version in June 2026. It supports "non-additive metrics, such as return period losses, at EEA level", and adds coastal flood, earthquake and wildfire perils.\[12\]
  - The CLIMADA-App was launched with ETH on 16 May 2023, and EIOPA's June 2023 Financial Stability Report used CLIMADA for flood risk.\[50\]\[51\]\[52\]
  - The IAIS Natural Catastrophes Assessment Tool (Nov 2024) was built by CLIMADA Technologies.\[11\]
  - EIOPA's protection-gap dashboard uses vendor models, not CLIMADA (subagent, secondary source).\[53\]

### 3. Oasis LMF

- **Version.**
  - oasislmf 2.5.0 was released on 8 Feb 2026, the latest PyPI release is dated 29 Sep 2026 (2.5.8 per the GitHub releases), and OasisPlatform 2.5.9 followed on 30 Oct 2026.
  - 2.5.0 moved to a "Python-only codebase by removing all ktools (C++) dependencies", went "ORD-only", and added "full support for OED version 5".\[54\]
  - Oasis states: "Starting in 2026, we're adjusting our release cadence to once every two years".\[54\] Monthly patch releases continue on the 2.5.x line.
- **Purpose.** An "open source platform for developing, deploying and executing catastrophe models".\[55\] Oasis is model-agnostic.
- **Hazard.**
  - The framework does not ship hazard. Models supply event footprints. Example models are OasisModels ("for use in demonstrations and testing") and OasisPiWind ("Toy UK windstorm model", BSD-2-Clause).\[56\]
  - Event occurrence is mapped to numbered periods through `occurrence.bin`, which is required for period-based outputs.\[57\]
- **Vulnerability.** Supplied by the model as discretised damage distributions (the `vulnerability` and `damagebin` files referenced in 2.5.9 release notes). Secondary uncertainty is sampled: profiling shows "about 75% of gulmc CPU is now loss sampling".\[58\]
- **Exposure.** OED (Open Exposure Data); ODS_OpenExposureData's latest release is 5.0.0.\[59\]
- **Loss statistics.**
  - ORD tables include SPLT/QPLT/MPLT period loss tables, EPT and PSEPT. EPT gives "exceedance probabilities for VARs and TVaRs of maximum and aggregate event losses in a period".\[14\]
  - The EP variants are:
    - Full Uncertainty: "calculation across all samples (treating the samples effectively as repeat years) – this is the most accurate of all the single EP Curves".\[60\]
    - Wheatsheaf: per sample.
    - Wheatsheaf mean: "average the loss at each return period of the Per Sample EPT".\[60\]
    - Sample mean: loss for a year using the sample event mean.\[60\]
  - Each variant comes as OEP, OEPTVaR, AEP and AEPTVaR.\[61\]
  - Period weights come from optional `periods.bin` "for weighting the periods in the calculation" in leccalc and aalcalc. User return periods come from `returnperiods.bin`. With period weights, return periods smaller than the lowest calculated one "yield losses of 0".\[57\]\[62\]
  - The precise interpolation rule between empirical ranks was not verified for the 2.5.x Python (lecpy) implementation.
- **Uncertainty.** Primary uncertainty comes from the event/period catalogue; secondary uncertainty from sampling vulnerability and hazard-intensity distributions. Outputs are per sample (sidx) and full-uncertainty.
- **Adaptation and cost-benefit.** Not found.
- **Licence and governance.** BSD-3-Clause. The OasisLMF repository has 172 stars and 75 forks (updated 10 Nov 2026).\[56\] Oasis LMF is a not-for-profit "founded in 2012" and "collectively owned by close to 40 of the world's leading insurers, reinsurers, brokers and financial institutions" (undated Oasis press release on oasislmf.org); its LinkedIn profile cites "close to 30" owners plus "over 100" associate members and states "Only full Members pay membership fees", and it launched with €2.8m of Climate-KIC funding (phys.org, Feb 2014).
- **Agent drivability.** Python package with CLI and REST platform (OasisPlatform). OED/ORD provide machine-readable schemas. No agent-specific documentation found.
- **Validation and use.** ORD "was initially developed during the Lloyd's Lab innovation project (Cohort 3) in 2019".\[14\] Physrisk's methodology explicitly models itself on Oasis's design.\[63\] No independent loss benchmark was found.

### 4. OpenQuake engine (GEM)

- **Version.**
  - 3.26.2 was released on 23 Jul 2026, and the LTS line is at 3.23.5 (24 Sep 2026).\[10\]
  - 3.26 "is the minimum version able to run the 2026 release of GEM's Global Seismic Hazard and Risk Models".\[64\] It represents "four months of work involving over 320 pull requests".\[65\]
- **Purpose.** Seismic hazard and risk; hazardlib also contains liquefaction and lateral-spread GMPEs (3.25 notes).\[66\]
- **Hazard.**
  - Source models plus GMPE logic trees.
  - Classical PSHA produces hazard curves and maps.
  - Event-based PSHA produces stochastic event sets and ground-motion fields.
  - Scenario calculators handle single ruptures.
  - GEM's global models are a separate product; their licence was not verified here.
- **Vulnerability.** Vulnerability and fragility functions are supplied as user input. A taxonomy mapping file can carry "nontrivial weights" (a classical_risk bug in this area was fixed in 3.25).\[66\]
- **Exposure.** NRML/CSV exposure with taxonomy strings (details not re-verified).
- **Loss statistics.**
  - `eff_time = investigation_time × ses_per_logic_tree_path` (× number of realizations when sampling).\[67\]\[68\]
  - `losses_by_period` sorts the E losses, assigns periods `eff_time / k` (k = E…1), and log-interpolates loss against log(period). The result "works only if … eff_time/E < return_period < eff_time". Return periods that are too short give 0; return periods beyond eff_time give NaN.\[16\]\[69\]
  - A loss curve "is just an array of PMLs, one for each return period".\[16\]
  - Realization weights feed the statistics builders (`LossCurvesMapsBuilder(…, weights, …)`).\[67\]
  - `risk_investigation_time` defaults to 1, so average annual losses are reported.\[69\]
  - TVaR was not verified in the documentation.
- **Uncertainty.** Epistemic uncertainty is handled through logic-tree realizations with weights, giving mean and quantile statistics. Aleatory uncertainty comes from the GMPE sigma and vulnerability coefficients of variation.
- **Adaptation and cost-benefit.** Not found. Historically there was a retrofit benefit-cost calculator, but its 2026 status was not verified.
- **Licence and governance.** GEM Foundation. The licence is AGPL-3.0: the gem/oq-engine GitHub README states "The OpenQuake Engine is released under the GNU Affero Public License 3", and GEM's product page adds "There are no restrictions on the use (commercial or otherwise) of the compiled versions." GEM runs an openquake-users mailing list, and each minor release takes about four months.
- **Agent drivability.** Python API, `oq` CLI, `job.ini` configuration, a WebUI/REST interface, and HDF5 datastore outputs with CSV exporters. No agent-specific docs found.
- **Validation.**
  - Mosca (BGS OR/19/038, 2019) compared M3C with OpenQuake and found outputs "in excellent agreement".\[70\]
  - Pagani et al. (2014, *SRL* 85(3)) validated hazard curves against FRISK88M and the USGS NSHMP code.\[71\]
  - These comparisons are not with the other frameworks listed here.

### 5. Delft-FIAT (Deltares)

- **Version.**
  - The latest release on PyPI and GitHub is v0.4.0 (28 Oct 2025), which improved the CLI/settings and renamed settings keys such as `model.type` and `model.risk`.\[72\]\[73\]
  - PR #248 "Release prep: 1.0.0rc1" was merged into `release/1.0.x` on 19 Nov 2026.\[74\] A 1.0.0 final release was not observed.
- **Purpose.** "A fast, free, Python-based tool … to rapidly assess direct economic impacts to buildings, utilities, and roads for user-input flood maps". It uses "the unit-loss method".\[75\]\[76\]\[77\]\[78\]
- **Hazard.** User-supplied flood maps.\[78\] Delft-FIAT "does not come with exposure or hazard data – these must be supplied by the user" (IDF catrisktools record, undated).\[75\]
- **Vulnerability.** Depth-damage curves.\[78\] Open issue #205 (10 Aug 2026) reports that "curves are extrapolated below the first depth point", producing negative damages.\[79\]
- **Exposure.** Geometry ("geom") and grid model types, with buildings, utilities and roads. HydroMT-FIAT builds models.
- **Loss statistics.** Risk mode computes expected annual damage (EAD) from return-period maps.\[78\] Open issue #208 (18 Sep 2026): "EAD pairs return-period coefficients with damages in reverse order (geom model)".\[79\] The integration rule was not verified from documentation.
- **Uncertainty.** None documented in the sources found.
- **Adaptation.** Delft-FIAT is used inside FloodAdapt.\[80\] fiat_toolbox (v0.1.23, 19 Feb 2026) adds aggregated metrics, equity weights and "equity weighted risk metrics".\[23\]
- **Licence.** MIT: the Deltares/Delft-FIAT LICENSE file reads "MIT License, Copyright (c) 2023 Deltares", and pyproject.toml and conda-forge delft_fiat 0.4.0 both list MIT. interTwin's Delft-FIAT page instead lists "GNU GPL v3", a conflict that is unresolved; hydromt_fiat is GPL-3.0 and fiat_toolbox is MIT.
- **Agent drivability.** Python API and CLI with a TOML settings file (`-d/--set-entry` overrides). PyPI publishes provenance attestations from GitHub Actions.\[72\]\[73\]
- **Validation.** None found.

### 6. FloodAdapt (Deltares)

- **Version.**
  - GitHub (Deltares-research) shows v1.1.13 (2 Jul 2026), which fixed a "benefit analysis crash" among other things.\[22\]
  - The Deltares download page lists v1.0.2 (2 Dec 2025) under GNU GPL v3.0, Windows-only.\[81\]
  - The interTwin project page lists the licence as MIT.\[80\] This conflicts with the Deltares page and is unresolved.
- **Purpose.** "A decision-support tool … to advance and accelerate flooding-related adaptation planning", designed around "decision-making needs at the community level". The official open-source launch was on 2 Dec 2025.\[82\]\[83\]
- **Hazard and vulnerability.** SFINCS compound flood modelling ("surge, rainfall, and river discharge") combined with Delft-FIAT damage modelling.\[82\]
- **Adaptation.** Scenario combinations of events, future conditions and "adaptation strategies", plus a benefit analysis module.\[83\] The specific CBA formulas were not verified.
- **Community.** 18 stars and 2 forks on GitHub.\[22\]
- **Use.** The FloodAdapTT project in Trinidad and Tobago validated the tool against the October 2018 Port of Spain flood (Climate Analytics).\[84\] Use cases also include Charleston (Destination Earth poster).\[85\]

### 7. Hazus and FAST (FEMA)

- **Hazus versions and platform.**
  - Hazus 7.2 Release Notes are dated 5 Jun 2026; the release "currently supports earthquake, hurricane and flood analysis only".\[86\]
  - Hazus 7.1 followed on 3 Sep 2025 and 7.0 on 20 Nov 2024.\[86\]
  - Hazus 6.1 downloads ended on 3 Mar 2026. Tsunami is "not yet available" in the Pro versions.\[87\]\[88\]
  - Hazus requires ArcGIS Pro.\[88\]
  - FEMA is "building toward the future of OpenHazus, a web-based version" (Disaster Recovery Journal, 2024).\[89\] This is a future plan, not a release.
- **Data and outputs.** Hazus uses "inventory information (buildings, infrastructure, and population), hazard extent and intensity data and damage functions".\[87\] Hazus 7.0 added "multi-return period depth grids and dynamic Average" annualised loss (FEMA improvements guide, June 2026).\[90\]
- **Licence.** Hazus is freely distributed but not open source (GFDRR 2014 review, via the subagent).
- **FAST.**
  - GPL-3.0, at nhrap-hazus/FAST: 40 stars, 10 forks, last updated 30 Mar 2022, with no tagged release observed.\[91\]\[92\]
  - Inputs are a structure CSV and a flood-depth GeoTIFF in feet. It applies Hazus depth-damage functions per building and was later updated "to include Average Annualized Loss calculation functionality".\[93\]\[94\]\[95\]
  - FEMA describes FAST as an "open source alternative to the flood modeling capabilities in Hazus".\[94\]
- **Validation.** Mostafiz et al. (2021) compared Hazus, FAST and HEC-FIA (see the head-to-head list). FEMA used Hazus for P-2429 (2026), its national hurricane wind risk study.\[87\]

### 8. OS-Climate physrisk

- **Version.** v1.11.3 was released on 27 Nov 2026.\[96\] The v1.10.x line ran through Oct 2026; v1.10.6 (26 Oct) moved flood hazards to "JBA 'global test' dataset" and improved downtime drill-down.\[97\]
- **Licence and governance.** Apache-2.0 under OS-Climate (Linux Foundation), with Joe Moorhouse as lead maintainer. It is a "Physical climate risk calculation engine", with example physrisk-api and physrisk-ui projects.\[98\]\[99\]
- **Methodology** (from "Physical Climate Risk Methodology", draft dated Oct 2025, via the subagent):
  - The design is modelled on Oasis.\[63\]
  - Hazard is either event-based or a per-location return-period curve. AEP is taken as 1/T, with a Poisson variant also given.\[63\]
  - Vulnerability is a conditional impact distribution given intensity, held as a discrete matrix, with Beta heuristics when only mean and spread are known.\[63\]
  - Each asset's impact distribution is the convolution of the hazard bins with the vulnerability matrix.\[63\]
  - Return-period maps carry no spatial correlation, so portfolio tails need event footprints or a correlation heuristic of 0%, 100% or an estimated average.\[63\]
- **Other features.** Release notes cite a fix to "portfolio semi-standard deviation to average over all years" (v1.10.1) and support for "one damage and one disruption curve per event per hazard" (v1.10.2).\[100\]\[101\]
- **Data licences.** Some inventory hazard layers are commercially restricted (third-party source, unverified).\[102\]
- **Not verified.** Adaptation/CBA, agent documentation and independent validation.

### 9. RiskScape (New Zealand)

- **Version.** v1.14.0 was built on 2 Jul 2026, following v1.13.0 (21 Apr 2026) and v1.12.0 (4 Feb 2026), so releases come roughly quarterly. v1.14.0 supports "loading multiple vector hazard-layers dynamically" and moved Docker images to Ubuntu 24.04 with Python 3.12.\[103\]\[104\]
- **Purpose.** "An open-source, geospatial data-processing application used for multi-hazard risk analysis", backed by Earth Sciences New Zealand (formerly GNS Science and NIWA). It is separate from the hosted RiskScape Platform.\[105\]\[106\]
- **Modelling.** Users write "model pipelines". Functions can be coded in Python (CPython or Jython). It supports "deterministic and probabilistic risk calculations" and aims to "calculate expected impacts from hazard events and quantify their uncertainties".\[106\]\[107\] RiskScape ships no global hazard data; users load OGC formats.\[106\]
- **Licence.** AGPL ("free download for research purposes"). Requires Java 17.\[103\]\[106\]
- **Not verified.** Specific AEP/OEP/TVaR conventions and adaptation/CBA. The engine paper, Paulik R., Horspool N., Woods R., Griffiths N., Beale T., Magill C., Wild A., Popovich B., Walbran G. and Garlick R., "RiskScape: a flexible multi-hazard risk modelling engine", *Natural Hazards* 119(2):1073–1090 (Nov 2023; online 22 Sep 2022), DOI 10.1007/s11069-022-05593-4, describes several probabilistic modes.

### 10. CAPRA (ERN-AL / World Bank / IDB / UNISDR)

- **Version.** CAPRA-GIS v2.4.0 (64-bit, updated 23 Aug 2018) is the latest found; no newer release was located.\[13\]\[108\]
- **Modules.**
  - Hazard: CRISIS, ERN-Hurricane, ERN-Flood, ERN-Landslide and others.\[109\]\[110\]
  - Vulnerability: ERN-Vulnerability v2.0.0, with an XML `.fvu` format.\[111\]
  - Risk: CAPRA-GIS.\[109\]
  - Financial: CAPRA-GIS Financial.\[109\]
- **Licence.** "Open Source Apache 2.0 or BSD".\[110\]
- **Outputs.** "Exceedance probability curve, expected annual loss and probable maximum loss", plus "probabilistic cost-benefit ratio" and risk-transfer design.\[21\]
- **Use.** Country risk profiles for GAR-2011 (Colombia, Mexico, Nepal) and Latin American disaster risk management.\[21\]

### 11. Other candidates (not assessed)

Reviews list NIST IN-CORE and InaSAFE alongside these tools (IDB 2025 via the subagent).\[25\] I did not research their current release state, so they are excluded rather than assessed.

## Comparison table

| | CRC | CLIMADA | Oasis LMF | OpenQuake | Delft-FIAT | FloodAdapt | Hazus / FAST | physrisk | RiskScape | CAPRA |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 Purpose | Canonical hazard curves + portfolio metrics | Climate risk + adaptation appraisal | Cat model platform | Seismic hazard/risk | Flood unit-loss impact | Flood adaptation planning DSS | US multi-hazard loss / building flood loss | Asset-level physical climate risk | Multi-hazard pipeline engine | Probabilistic multi-hazard risk |
| 2 Hazard data | CRC Open (63 hazards, SSP5-8.5, CC BY-NC) + ERA5/CMIP6/JRC/station adapters | Event sets (data API; licences not verified) | Model-supplied; toy PiWind | Source models/GMPEs; GEM models | User-supplied | SFINCS-generated | FEMA inventories/hazard; user depth grids | Inventory incl. JBA test flood | User-supplied | ERN hazard modules |
| 3 Representation | Fitted/hurdle/tabulated law per H3 cell | Event set + frequencies | Event footprints + occurrence periods | Classical curves; stochastic event sets | Return-period maps / events | Event scenarios | Return-period depth grids | RP curves or events | Deterministic/probabilistic layers | Stochastic event sets |
| 4 Vulnerability | Built-in generic + JSON-schema impact functions | ImpactFuncSet curves | Model-supplied damage distributions | User vuln/fragility | Depth-damage curves | Via Delft-FIAT | Hazus DDFs | Conditional distribution matrices | User Python functions | ERN-Vulnerability (.fvu) |
| 5 Exposure | User points; agri layers | Exposures/LitPop | OED v5 | NRML/CSV | Geom/grid | Via FIAT | Hazus inventory / structure CSV | Asset lists | OGC vector | CAPRA exposure |
| 6 Loss stats | impact(hazard_rpT); VaR/CVaR | aai_agg, eai_exp, freq curve | AAL, AEP/OEP + TVaR, 4 EP variants, period weights | losses_by_period, log-interp, AAL | EAD | Not verified | AAL (FAST) | Impact distributions; portfolio measures | Not verified | EP curve, EAL, PML |
| 7 Uncertainty | Metadata semantics, ensembles, fit records | unsequa | Secondary sampling, per-sample | Logic-tree weights, quantiles | Not found | Not found | Not found | Vulnerability distributions | Stated, not detailed | Stochastic |
| 8 Adaptation/CBA | Not found | Yes (CostBenefit) | Not found | Not verified | Toolbox equity metrics | Yes (benefit analysis) | Not found | Not found | Not found | Yes |
| 9 Licence / latest | AGPL-3.0+; sdk 1.0.0 (24 Nov 2026), framework 1.1.0 (26 Nov 2026) | GPL-3.0; 6.2.0 (Nov 2026) | BSD-3; 2.5.8 (Sep 2026) | AGPL-3.0; 3.26.2 (Jul 2026) | MIT (interTwin lists GPL-3.0); 0.4.0 (Oct 2025), 1.0.0rc1 prep | GPL-3.0 vs MIT conflict; 1.1.13 (Jul 2026) | Freeware / FAST GPL-3.0; Hazus 7.2 (Jun 2026) | Apache-2.0; 1.11.3 (27 Nov 2026) | AGPL; 1.14.0 (Jul 2026) | Apache/BSD; v2.4.0 (2018) |
| 10 Agent/script | Lazy builders, JSON Schemas, llms.txt, skills, MCP, provenance | Python API | CLI/REST, OED/ORD | CLI/REST, HDF5 | CLI/TOML | Python/GUI | GUI / Python script | Python lib + API | CLI pipelines, API | Windows GUI |
| 11 Validation | None found | EIOPA, IAIS, GMD | Lloyd's Lab ORD | BGS, SRL 2014 | None found | FloodAdapTT case | Frontiers 2021 | None found | None found | GAR 2011 |

## Published head-to-head comparisons

1. Mostafiz, Friedland et al. (2021), "Comparison of Neighborhood-Scale, Residential Property Flood-Loss Assessment Methodologies", *Frontiers in Environmental Science* 9:734294, DOI 10.3389/fenvs.2021.734294.
   - Compares Hazus, FAST and HEC-FIA.\[95\]\[112\]
   - Median losses did not differ significantly across the models, but the depth-damage function choice drove significant content-loss differences at every return period tested (10–500 yr).\[24\]
2. GFDRR/World Bank (July 2014), "Understanding Risk: Review of Open Source and Open Access Software Packages Available to Quantify Risk from Natural Hazards".
   - A qualitative review of 82 screened packages, including OpenQuake, CAPRA, RiskScape and Hazus.\[113\]
   - It predates CLIMADA and Oasis.
3. IDB (September 2025), "Review of Methods and Software Tools for Disaster Risk Assessment".
   - A qualitative comparison of CAPRA, CLIMADA, IN-CORE, HAZUS, InaSAFE, RiskScape and Oasis.\[25\]
4. Central Bank of Trinidad and Tobago (April 2025), WP03/2025 "Climate-Conditioned Catastrophe Models".
   - A descriptive review of Oasis LMF and CLIMADA.\[114\]
5. World Bank (2023), "Physical Climate Risk Assessment: Practical Lessons…"
   - Discusses CLIMADA and Oasis qualitatively.\[115\]
6. Aznar-Siguan & Bresch (2019), "CLIMADA v1", *Geoscientific Model Development* 12:3085–3097.
   - Validation tables compare CLIMADA TC losses with GAR 2015 (which uses CAPRA) and other references.\[1\]
7. Mosca (2019), BGS OR/19/038, and Pagani et al. (2014), *SRL*.
   - OpenQuake against other hazard codes; not against the frameworks listed here.\[70\]\[71\]
8. Meiler et al. (2022), *Nature Communications* 13:6156.
   - An intercomparison of TC hazard sets within CLIMADA, not between frameworks.\[116\]

No quantitative benchmark was found that includes CRC, Delft-FIAT, physrisk, RiskScape or Oasis against another framework. No CLIMADA-vs-OpenQuake earthquake loss comparison was found.

## What each framework does that the others do not (from the evidence gathered)

- **CRC**
  - Stores a full probability law per H3 cell, including hurdle and point-mass handling, in a versioned Arrow/Parquet contract. Each dataset carries explicit probability semantics and return-period convention metadata.\[19\]
  - Its Rust core is shared across Python and JS/WASM, with one set of JSON Schemas for both.\[3\]
  - Ships agent skills, llms.txt and an MCP configuration as first-class artefacts.\[7\]
- **CLIMADA**
  - Integrated adaptation cost-benefit together with global uncertainty and sensitivity analysis (unsequa).
  - Regulator-built front-ends (EIOPA, IAIS).\[11\]\[12\]
  - A CAT-bond optimisation module in Petals.\[42\]
- **Oasis LMF**
  - Industry-standard OED/ORD formats.
  - Four EP variants (full uncertainty, wheatsheaf, wheatsheaf mean, sample mean) with OEP/AEP and TVaR, and period weighting.
  - Financial-module outputs for insured losses.
- **OpenQuake**
  - Full PSHA logic-tree machinery with weighted realizations.
  - Runs GEM's 2026 global seismic hazard and risk models.\[65\]
  - An explicit no-extrapolation rule for return-period losses.
- **Delft-FIAT**: Fast unit-loss flood impact on geometry and grid models, with equity-weighted metrics in its toolbox.
- **FloodAdapt**: Couples a compound-flood hydrodynamic model (SFINCS) to impact and benefit analysis in a planner-facing GUI.
- **Hazus/FAST**: The authoritative US building inventories and depth-damage functions, used in FEMA national studies.\[117\]
- **physrisk**
  - Convolves return-period hazard bins with non-parametric vulnerability matrices.\[63\]
  - Supports separate damage and disruption (downtime) curves per hazard.
- **RiskScape**
  - User-defined pipeline language with embedded Python functions.
  - A hosted platform companion.
- **CAPRA**: An integrated Latin American multi-hazard suite with probabilistic cost-benefit and risk-transfer design.\[118\] It is no longer actively released.

## Caveats

- **Web search budget.** The budget ran out before I could verify several items from primary sources:
  - CLIMADA's data licences;
  - Oasis 2.5.x lecpy interpolation;
  - Delft-FIAT's EAD integration rule;
  - RiskScape's probabilistic loss conventions;
  - Hazus 7.2's AAL method;
  - CRC's ADR text defining `one_minus_inverse`/`poisson`.
  These are marked "not verified" above.
- **CRC release state.** CRC's release state changed daily in late November 2026, and the 1.0.1 and 1.2.0a1 PRs may or may not have produced published tags. Check PyPI before pinning. The crc-docs "baseline 0.7.1/0.2.5" text conflicts with the v1.x tags.
- **Marketing language.** The CRC press release and reposts use promotional terms ("first of its kind", "world's first true stochastic"), which are not independent assessments.\[2\]\[30\] The press-release headline "Free for Noncommercial Use" refers to CRC Open data (CC BY-NC 4.0); the software itself is AGPL-3.0-or-later and permits commercial use under its terms.\[2\]\[35\]
- **Subagent findings.** Some author lists and the physrisk methodology came via the subagent, which flagged one author list as partly from memory.
- **Wording.** Wording is neutral by design. Nothing here ranks or recommends the frameworks.

## Sources

1. [1 CLIMADA](https://gmd.copernicus.org/preprints/gmd-2018-338/gmd-2018-338.pdf)
2. [RiskThinking.ai Launches Open-Source Climate Risk Engine Free for Noncommercial Use Worldwide](https://www.eznewswire.com/newsroom/riskthinking-ai-open-source-climate-risk-engine-noncommercial)
3. [Release v1.0.0 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v1.0.0)
4. [Release v1.1.0 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v1.1.0)
5. [Release crc-sdk 1.2.0a1 by woozyking · Pull Request #87 · RiskThinking/crc-sdk · GitHub](https://github.com/RiskThinking/crc-sdk/pull/87)
6. [Release v1.0.0 · RiskThinking/crc-sdk · GitHub](https://github.com/RiskThinking/crc-sdk/releases/tag/v1.0.0)
7. [GitHub - RiskThinking/crc-docs](https://github.com/RiskThinking/crc-docs)
8. [GitHub - RiskThinking/crc-sdk](https://github.com/RiskThinking/crc-sdk)
9. [Welcome to CLIMADA! — CLIMADA 6.2.0 documentation](https://climada-python.readthedocs.io/en/stable/)
10. [openquake.engine · PyPI](https://pypi.org/project/openquake.engine/3.23.5/)
11. [Technical Documentation IAIS Natural Catastrophes Assessment Tool](https://www.iais.org/uploads/2024/11/IAIS-Natural-Catastrophes-Assessment-Tool-Technical-Documentation.pdf)
12. [Open-source tools for the modelling and management of climate change risks - European Insurance and Occupational Pensions Authority](https://www.eiopa.europa.eu/tools-and-data/open-source-tools-modelling-and-management-climate-change-risks_en)
13. [CAPRA-GIS](https://ecapra.org/es/topics/capra-gis)
14. [ORD - Open Results Data - Oasis LMF Documentation](https://oasislmf.github.io/sections/ORD.html)
15. [Apparatuses, methods, and systems for providing a risk evaluation product builder user interface](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7844528)
16. [Event Based Damage and Risk — OpenQuake Engine devel. (3.27.0) documentation](https://docs.openquake.org/oq-engine/master/manual/user-guide/outputs/event-based-risk-outputs.html)
17. [climada.engine package — CLIMADA 6.1.0 documentation](https://climada-python.readthedocs.io/en/v6.1.0/api/climada/climada.engine.html)
18. [crc-sdk · PyPI](https://pypi.org/project/crc-sdk/0.8.0/)
19. [crc-sdk](https://pypi.org/project/crc-sdk/0.9.0a1/)
20. [climada.engine.uncertainty package — climada 2.1.1 documentation](https://climada-python.readthedocs.io/en/v2.1.1/climada/climada.engine.uncertainty.html)
21. [ec1cca9c d80c 43a0 9ed8 eac69b80685a](https://upcommons.upc.edu/entities/publication/ec1cca9c-d80c-43a0-9ed8-eac69b80685a)
22. [Releases · Deltares-research/FloodAdapt · GitHub](https://github.com/Deltares-research/FloodAdapt/releases)
23. [GitHub - Deltares/fiat\_toolbox · GitHub](https://github.com/Deltares/fiat_toolbox)
24. [Table 1 from Comparison of Neighborhood-Scale, Residential Property Flood-Loss Assessment Methodologies](https://www.semanticscholar.org/paper/Comparison-of-Neighborhood-Scale,-Residential-Mostafiz-Friedland/a84b9f3b11d7fbbe225b5150e7bcc2e9efa84b25/figure/1)
25. [Review of Methods and Software Tools for Disaster Risk Assessment](https://publications.iadb.org/en/review-methods-and-software-tools-disaster-risk-assessment)
26. [Understanding Risk - Review of Open Source and Open Access Software Packages Available to Quantify Risk from Natural Hazards](https://www.gfdrr.org/en/publication/understanding-risk-review-open-source-and-open-access-software-packages-available)
27. [GitHub - marc272/crc-sdk · GitHub](https://github.com/marc272/crc-sdk)
28. [GitHub - RiskThinking/crc-framework-rs](https://github.com/RiskThinking/crc-framework-rs)
29. [crc-framework · PyPI](https://pypi.org/project/crc-framework/1.1.0/)
30. [Climate Change AI Community: The world’s first true stochastic climate physical-risk system goes open source. - Climate AI Nordics](https://climateainordics.com/external/2026-08-26-stochastic-climate-risk-system/)
31. [Document the published CRC Open Dataset 2.0 release by woozyking · Pull Request #50 · RiskThinking/crc-sdk · GitHub](https://github.com/RiskThinking/crc-sdk/pull/50)
32. [crc-sdk · PyPI](https://pypi.org/project/crc-sdk/0.11.2/)
33. [Release v0.5.0 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v0.5.0)
34. [V1 Framework Release by ChrisHampu · Pull Request #24 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/pull/24)
35. [Climate Risk Commons docs](https://climateriskcommons.org/)
36. [Climate Risk Commons](https://riskthinking.org/)
37. [Release v0.5.3 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v0.5.3)
38. [Release v0.3.0a1 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v0.3.0a1)
39. [Release v0.3.0 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v0.3.0)
40. [Release v0.4.0 · RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs/releases/tag/v0.4.0)
41. [Welcome to CLIMADA! — CLIMADA 6.1.1-dev documentation](https://climada-python.readthedocs.io/en/latest/)
42. [Changelog — climada\_petals 6.2.0 documentation](https://climada-petals.readthedocs.io/en/stable/misc/CHANGELOG.html)
43. [climada-petals · PyPI](https://pypi.org/project/climada-petals/)
44. [Changelog — climada\_petals 6.2.1-dev documentation](https://climada-petals.readthedocs.io/en/latest/misc/CHANGELOG.html)
45. [Releases · CLIMADA-project/climada\_python · GitHub](https://github.com/climada-project/climada_python/releases)
46. [climada.engine package — CLIMADA 4.0.1 documentation](https://climada-python.readthedocs.io/en/v4.0.1/climada/climada.engine.html)
47. [climada.engine package — climada 1.4.0 documentation](https://climada-python.readthedocs.io/en/v1.4.2/climada/climada.engine.html)
48. [climada.engine.unsequa package — CLIMADA 6.1.0 documentation](https://climada-python.readthedocs.io/en/stable/api/climada/climada.engine.unsequa.html)
49. [Intercomparison of regional loss estimates from global synthetic tropical cyclone models - PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9579140/)
50. [Marie Scholer Méndez - European Insurance and Occupational Pensions Authority (EIOPA)](https://www.linkedin.com/in/marie-scholer-m%C3%A9ndez-67985b4a/)
51. [Introductory remarks to the public event on Opening the world of catastrophe models - European Insurance and Occupational Pensions Authority](https://www.eiopa.europa.eu/introductory-remarks-public-event-opening-world-catastrophe-models-2023-05-16_en)
52. [EIOPA launches CLIMADA-App for climate change risk modelling](https://www.lexisnexis.co.uk/legal/news/eiopa-launches-climada-app-for-climate-change-risk-modelling)
53. [EIOPA : Natural Catastrophes & Insurance Protection](https://www.addactis.com/blog/eiopa-natural-catastrophes-insurance-protection/)
54. [Oasis Insight Newsletter, February 2026](https://oasislmf.org/news/oasis-newsletter-february-2026)
55. [Oasis Loss Modelling Framework](https://oasislmf.org/)
56. [Oasis Loss Modelling Framework · GitHub](https://github.com/oasislmf)
57. [ktools/docs/md/DataConversionComponents.md at master · OasisLMF/ktools · GitHub](https://github.com/OasisLMF/ktools/blob/master/docs/md/DataConversionComponents.md)
58. [Release Release 2.5.9 · OasisLMF/OasisPlatform · GitHub](https://github.com/OasisLMF/OasisPlatform/releases/tag/2.5.9)
59. [Releases · OasisLMF/ODS\_OpenExposureData · GitHub](https://github.com/OasisLMF/ODS_OpenExposureData/releases)
60. [oasislmf.pytools.lec.aggreports.aggreports - Oasis LMF Documentation](https://oasislmf.github.io/OasisLMF/autoapi/oasislmf/pytools/lec/aggreports/aggreports/index.html)
61. [oasislmf.pytools.lec.data - Oasis LMF Documentation](https://oasislmf.github.io/OasisLMF/autoapi/oasislmf/pytools/lec/data/index.html)
62. [Write Exceedance Probability Table (EPT) and Per Sample Exceedance Probability Table (PSEPT) by hchagani-oasislmf · Pull Request #195 · OasisLMF/ktools · GitHub](https://github.com/OasisLMF/ktools/pull/195)
63. [Physical Climate Risk Methodology Joe Moorhouse∗ Mariem Bouchaala† Davide Ferri](https://physrisk.readthedocs.io/en/latest/_downloads/d9f6239a9af2a4e1ffc4bcbd8b6ce2fb/PhysicalRiskMethodology.pdf)
64. [Release notes v3.20 — OpenQuake Engine 3.26.2 documentation](https://docs.openquake.org/oq-engine/manual/latest/release-notes/whats-new-3.20.html)
65. [Openquake](https://docs.openquake.org/oq-engine/3.26/manual/_sources/release-notes/whats-new-3.26.md.txt)
66. [Release notes v3.25 — OpenQuake Engine 3.26.2 documentation](https://docs.openquake.org/oq-engine/manual/latest/release-notes/whats-new-3.25.html)
67. [openquake.risklib package — openquake 3.4.0 documentation](https://docs.openquake.org/oq-engine/3.4/openquake.risklib.html)
68. [openquake.risklib package — openquake 2.6.0 documentation](https://docs.openquake.org/oq-engine/2.6/openquake.risklib.html)
69. [Computing loss curves and confidence intervals · Issue #2845 · gem/oq-engine · GitHub](https://github.com/gem/oq-engine/issues/2845)
70. [Comparing seismic hazard software packages : M3C vs. OpenQuake - NERC Open Research Archive](https://nora.nerc.ac.uk/id/eprint/523963/)
71. [(PDF) OpenQuake Engine: An Open Hazard (and Risk) Software for the Global Earthquake Model](https://www.researchgate.net/publication/265843096_OpenQuake_Engine_An_Open_Hazard_and_Risk_Software_for_the_Global_Earthquake_Model)
72. [delft-fiat · PyPI](https://pypi.org/project/delft-fiat/)
73. [Releases · Deltares/Delft-FIAT · GitHub](https://github.com/Deltares/Delft-FIAT/releases)
74. [Release prep: 1.0.0rc1 by dalmijn · Pull Request #248 · Deltares/Delft-FIAT · GitHub](https://github.com/Deltares/Delft-FIAT/pull/248)
75. [Delft-FIAT - IDF](https://catrisktools.oasishub.co/record/delft-fiat)
76. [Delft-FIAT: A fast and flexible flood impact assessment tool](https://www.deltares.nl/en/software-and-data/products/delft-fiat-flood-impact-assessment-tool)
77. [(PDF) Delft-FIAT: An open-source flood impact analysis tool](https://www.researchgate.net/publication/327111498_Delft-FIAT_An_open-source_flood_impact_analysis_tool)
78. [D7.1 Report on requirements and thematic modules definition ...](https://documents.egi.eu/public/RetrieveFile?docid=3955&filename=interTwin+D7.1+V1+Public+Final.pdf&version=2)
79. [Issues · Deltares/Delft-FIAT · GitHub](https://github.com/Deltares/Delft-FIAT/issues)
80. [Thematic Module: FloodAdapt - interTwin project](https://www.intertwin.eu/article/thematic-module-floodadapt)
81. [FloodAdapt - Software Downloads](https://download.deltares.nl/floodadapt)
82. [GitHub - Deltares-research/FloodAdapt · GitHub](https://github.com/Deltares-research/FloodAdapt)
83. [FloodAdapt launch - Open-source flood risk and adaptation planning support - Delft Software Days](https://softwaredays.deltares.nl/-/floodadapt-launch-2025)
84. [New “FloodAdapt” Tool Developed To Strengthen Adaptation Planning And…](https://climateanalytics.org/news-and-events/news/new-floodadapt-tool-set-developed-to-strengthen-adaptation-planning-and-disaster-management-in-the-caribbean)
85. [www.deltares.nl WP3: Demonstrator FloodAdapt WP1: ...](https://destination-earth.eu/wp-content/uploads/2023/06/Towards-a-generic-adaptation-modelling.pdf)
86. [Hazus Release Notes](https://www.fema.gov/flood-maps/tools-resources/flood-map-products/hazus/release-notes)
87. [Hazus](https://www.fema.gov/flood-maps/products-tools/hazus)
88. [FEMA Flood Map Service Center](https://msc.fema.gov/portal/resources/hazus)
89. [FEMA Transitions to ArcGIS Pro with Hazus 7.0 Release for Hurricane and Flood Modeling • Disaster Recovery Journal](https://drj.com/industry_news/fema-transitions-to-arcgis-pro-with-hazus-7-0-release-for-hurricane-and-flood-modeling/)
90. [FEMA Hazus Software Update FEMA’s Hazus Software: Latest](https://www.fema.gov/sites/default/files/documents/fema_hazus_arcgis-pro-improvements.pdf)
91. [FEMA Natural Hazards Risk Assessment Program](https://github.com/nhrap-hazus)
92. [FEMA Natural Hazards Risk Assessment Program](https://github.com/orgs/nhrap-hazus/repositories)
93. [FEMA Hazus Team Releases New and Updated Risk Assessment Tools - WaterISAC](https://www.waterisac.org/fema-hazus-team-releases-new-and-updated-risk-assessment-tools)
94. [FEMA Factsheet February 2022 1 Flood Assessment Structure Tool](https://www.fema.gov/sites/default/files/documents/fema_flood-assessment-structure-tool.pdf)
95. [Frontiers](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2021.734294/full)
96. [Release v1.11.3 · os-climate/physrisk · GitHub](https://github.com/os-climate/physrisk/releases/tag/v1.11.3)
97. [Release v1.10.6 · os-climate/physrisk · GitHub](https://github.com/os-climate/physrisk/releases/tag/v1.10.6)
98. [physrisk](https://ost.ecosyste.ms/projects/30736)
99. [Documentation for physrisk — physrisk documentation](https://physrisk.readthedocs.io/en/latest/)
100. [Release v1.10.1 · os-climate/physrisk · GitHub](https://github.com/os-climate/physrisk/releases/tag/v1.10.1)
101. [Release v1.10.2 · os-climate/physrisk · GitHub](https://github.com/os-climate/physrisk/releases/tag/v1.10.2)
102. [Research: source candidates for Physrisk, OpenVulnerability and SHELDUS by pokekarten · Pull Request #1226 · pokekarten/OpenCatastrophe-data · GitHub](https://github.com/pokekarten/OpenCatastrophe-data/pull/1226)
103. [Download — RiskScape 1.14.0 documentation](https://engine-docs.sites.riskscape.nz/intro/downloads.html)
104. [Release Changelog — RiskScape 1.14.0 documentation](https://engine-docs.sites.riskscape.nz/general/CHANGELOG.html)
105. [Overview — RiskScape 0.0.1 documentation](https://riskscape.nz/docs/intro/overview.html)
106. [General 1 — RiskScape](https://www.riskscape.org.nz/how-it-works)
107. [(PDF) RiskScape: A flexible multi-hazard risk modelling engine](https://www.researchgate.net/publication/358652295_RiskScape_A_flexible_multi-hazard_risk_modelling_engine)
108. [CAPRA-GIS](https://ecapra.org/topics/capra-gis)
109. [Risk Assessment](https://ecapra.org/topics/risk-assessment)
110. [CAPRA Software Probabilistic Risk Assessment ERN](https://myololobuckert213913653.s3.amazonaws.com/documentation/capra-probabilistic-risk-assessment/CAPRA_Salgado_M.pdf)
111. [ERN Vulnerability](https://ecapra.org/topics/ern-vulnerability)
112. [Frontiersin](https://public-pages-files-2025.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2021.734294/text)
113. [GLOBAL FACILITY FOR DISASTER REDUCTION AND RECOVERY GFDRR](https://documents1.worldbank.org/curated/en/109501468327344629/pdf/921650WP0Box38000UR0Software0Review.pdf)
114. [Climate-Conditioned Catastrophe Models](https://www.central-bank.org.tt/wp-content/uploads/2025/04/wp032025-climate-conditioned-catastrophe-models-april2025.pdf)
115. [Physical Climate Risk Assessment: Practical Lessons for the Development of](https://documents1.worldbank.org/curated/en/099657511082325958/pdf/IDU0004b1eec0d7f304e7c0967305183f75f92a2.pdf)
116. [Intercomparison of regional loss estimates from global synthetic tropical cyclone models](https://www.nature.com/articles/s41467-022-33918-1)
117. [HAZUS: FEMA's Flood Damage Estimation Tool Explained - Continuuiti](https://continuuiti.com/blog/hazus/)
118. [CAPRA](https://ecapra.org/)
