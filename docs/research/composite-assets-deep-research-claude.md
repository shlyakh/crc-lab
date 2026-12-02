# Composite assets in risk and insurance frameworks: prior art, alternatives and design changes for the CRC proposal

The core of the proposal — asset damage ratio = Σ share_k · f_k(transformed intensity) — survives the comparison and should stay, but five things in the design should change: generalise "height" into a per-component, per-hazard declared modifier table; accept absolute component values (and quantity × unit cost) as inputs alongside shares; move walls and other site protection out of component impacts into an asset-level hazard-side threshold; make the return-period route refuse or explicitly flag components that sit in different hazard cells; and reserve nullable function/downtime columns now. The note's central claim ("no large framework has the parent link") is partly false: Verisk's and Moody's RMS industrial-facility models, Hazus earthquake utility facilities, XDI archetypes and pelicun all hold a parent–component structure, although none of the sources read shows a user-facing share-sum or add-back check.

## TL;DR

- Keep the additive share × curve model; it is the same construction Moody's RMS uses to build industrial-facility curves ("weighted according to their relative values") and Hazus uses for subcomponent value fractions. Change the schema around it: per-(component, hazard) modifiers and impact cases, optional absolute values, asset-level protection, explicit dependence rule, reserved function columns.
- The "no parent link" claim should be rewritten: Verisk lets users "specify the actual component and subcomponent values for each facility", XDI models an asset as "a graph of elements" with per-hazard thresholds such as floor height, and Hazus combines utility subcomponents by Boolean fault trees.\[1\] What remains novel is an open, contract-checked parent record with a declared share-sum and add-back check — not found in any source read.
- Data remain the weak point: no per-equipment substation flood curves were found anywhere; the best available anchors are Hazus flood defaults (equipment 3 ft above grade, functionality depth 4 ft, control room damaged from 0 ft) and Hazus earthquake subcomponent value fractions, which conflict with the MISO-derived shares in the worked example and must be reconciled before the memo goes out.

## 1. Executive summary

**Should the design change?** Yes, in its schema and measure semantics; not in its arithmetic. The weighted sum of shifted component curves is a well-precedented construction (Moody's RMS IFM, Hazus earthquake Appendix C value fractions, INSYDE component sums), and for co-located components it remains a monotone function of one scalar intensity, so it is a legitimate CRC impact on both the event route and the distribution route. What the research changes is what surrounds it.

**Top recommended changes (in priority order):**

1. **Replace the single `height` column with a `ComponentHazard` table** keyed by (asset_id, component_id, hazard) carrying `impact_case`, `modifier_kind` ∈ {none, intensity_shift, intensity_scale}, `modifier_value`, `modifier_unit`, and `modifier_source`. Flood uses `intensity_shift` in metres (today's height). Hail and earthquake use discrete attributes resolved into `impact_case` (glass/stow, anchorage), not a numeric modifier. Wind may use `intensity_scale` (declared, not computed). This removes the flood-only bias and lets one component carry different curves per hazard.
2. **Value input: accept `share`, `value` (absolute replacement cost) or `quantity × unit_cost`**, store all supplied, derive shares, and run the share-sum check at 1e-9 on the derived shares. Verisk's user-specified component values and FEMA P-58 quantities make absolute values the norm for detailed users; shares remain the norm for archetype defaults.
3. **Split measures into two classes.** Component measures (raise = extra shift; dry-proofing or anchorage = new impact case) stay on components. Site protection (wall, levee, flood barrier) becomes an asset-level hazard-side threshold applied before components — consistent with Verisk CEDE's site-level `CustomFloodStandardOfProtection`.
4. **Make dependence a declared rule, not an implicit assumption.** On the return-period route, if components resolve to different H3 cells (CRC already supplies `cell_index` to the impact context), either refuse or require `dependence = "comonotonic"` and record it in provenance.
5. **Reserve nullable function columns now** (`system`, `redundancy_group`, `k_required`, `criticality`, `function_threshold`, `restoration_case`) without computing anything with them. Hazus, SYNER-G, XDI and ATC-138 all show that function needs exactly these hooks.

Placement: precedent (pelicun's separate Damage and Loss Model Library; Oasis's separate ODS standard repository; IN-CORE's DFR3 service) supports "B now, C's list offered", with one addition: publish the composite-asset table as a versioned contract document, not only as library code.

## 2. Side-by-side comparison

Cells are compact; "nf" = not found in the sources read (not the same as absent). "Doc" = read in documentation only, not verified against running code.

| System (read) | Parent–component link | Value apportionment | Share-sum / add-up check | Per-component hazard modifier | Combination | Reporting | Mitigation expression | Non-common intensities | Provenance of composite curve |
|---|---|---|---|---|---|---|---|---|---|
| Hazus EQ (TM 5.1/6.1) | Yes, inside library (facility → subcomponents); not in user inventory | Fraction of value per subcomponent (App. C; e.g. transformers 68%, breakers 26%, switches 3% — secondary copy) | nf | Anchored vs unanchored class (curve selection) | Boolean fault tree → facility DS; DS × damage ratio | Facility | Class switch (anchored) | Single facility PGA | Manual tables |
| Hazus Flood (TM 6.1; Inventory TM 4.2.3) | Implicit: substation curve built from control room + equipment | nf | nf | Equipment height 3 ft; functionality depth 4 ft | Single facility curve | Facility | Edit height | One depth per site | USACE 1985 curves |
| IN-CORE / pyincore (doc) | No; facility-level EPF records | nf | nf | Fragility key per mapping (e.g. retrofit vs non-retrofit) | Fragility → DS; Monte Carlo failure | Facility, network | Alternate fragility key | Per facility | DFR3 service IDs |
| SYNER-G (2013 reports) | Yes: substation → macro- and micro-components (EPN05–EPN20) | nf | nf | Micro-component fragility class | Series systems; power-flow | Network | nf | Per station | Report tables |
| pelicun / DLML 3.1 (doc) | Yes: asset → components with quantities, locations | Quantity × unit consequence | Quantities explicit; share-sum n/a | Storey/location index, direction | Monte Carlo over DS with correlation | Component, asset | Component swap | Per demand | Versioned DLML |
| ATC-138 (2021) | Yes: building → tenant units → systems → components | From P-58 | n/a | From P-58 | Fault trees to function; repair scheduling | Function over time | Component attributes | n/a | Functional fragility DB |
| INSYDE (2016) | Yes, within model: building → components | Explicit unit costs from price lists | Sum by construction | Component height relative to depth implicit in each function | Additive cost sum | Component, building | Parameter change | One depth per building | Paper |
| XDI (doc, concept only) | Yes: archetype = graph of elements | nf | nf | Per-hazard thresholds, e.g. floor height; material coefficients | Element probabilities cascade to dependents | Element and asset | Modify element specs | nf | Proprietary |
| Moody's RMS IFM (doc) | Yes at curve-build time | Value percentages of structure, M&E, stock | nf | Secondary modifiers (e.g. M&E bracing) | Value-weighted sum of component curves | Facility (building/contents/BI) | Secondary modifiers | Site | Proprietary |
| Verisk / AIR IFM (doc) | Yes: facility → components/subcomponents | Default distributions by facility type, or user-specified component values | nf | Anchorage field; floor of interest | Component-based; BI via product-chain interconnectivity | Facility | Fields; site flood protection | Site | Proprietary |
| Oasis LMF / OED | Partial: `IsAggregate=0` + `NumberOfBuildings` = one risk with n buildings (`risk_id`) | Equal split of location TIV (inferred) | nf | `FirstFloorHeight` (location) | Items per building; FM by risk | Location/building | Fields | Per location | Model-owned\[2\] |
| IEC CIM 61970 | Yes: Substation > VoltageLevel > Bay > Equipment | None | Containment rules only | None | n/a | n/a | n/a | n/a | n/a |
| GED4ALL taxonomy | Taxonomy codes for components, not containment | None | n/a | Anchorage attribute | n/a | n/a | n/a | n/a | n/a |
| kWh Analytics / VDE (doc) | Plant → modules (module-only model) | nf | nf | Glass thickness/build, stow angle | Breakage probability | Plant AAL/PML | Stow, glass choice | Wind direction varies across site | Proprietary |
| CRC today (README) | No | n/a | n/a | n/a | Single impact per row | Asset | n/a | H3 cell per row | Versioned impact contracts |

## 3. Per-system detail

### 3.1 Infrastructure resilience and engineering tools

**Hazus Earthquake (Technical Manual 5.1, July 2022; 6.1, July 2024; fema.gov PDFs, table of contents and excerpts read; §8.5 not read in full).** Utility facilities are the clearest public precedent for a parent with components. The manual states that where components are made of subcomponents (e.g. wastewater treatment plants), facility fragility is "based on the probabilistic combination of subcomponent damage functions using Boolean expressions". For substations the damage states are defined as fractions of subcomponents failed, OR-combined with the building state: slight = 5% of disconnect switches or 5% of circuit breakers or building slight; moderate = 40% of switches, breakers or current transformers, or building moderate; complete = all of a class failed or building complete\[3\] (extensive at 70% was recalled by the subagent, not seen in an excerpt). The 6.1 table of contents lists an "Appendix C: Transportation and Utility System Subcomponent Information (Damage Ratios & Fraction of Value)";\[4\] a secondary copy of the 5.1 table gives transformers 68%, circuit breakers 26% and disconnect switches 3% of substation value, with per-damage-state damage ratios (e.g. breakers 0.17/0.33/0.67/1.00). Restoration is a normal distribution per damage state, mean (σ) 1 (0.5), 3 (1.5), 7 (3.5), 30 (15) days,\[5\]\[6\]\[7\] with Table 8-28 giving percent functional at 1/3/7/30/90 days.\[3\] Implication for the proposal: Hazus already holds both value shares (additive damage) and Boolean logic (damage state and function) for the same subcomponents — exactly the damage/function split in open question (5). The parent link lives in the library, not in user exposure; no share-sum check is described.

**Hazus Flood (Flood TM 6.1, July 2024; Inventory TM 4.2 SP3, Feb 2021, Table 10-12; excerpts).** Utility damage functions come from USACE (1985) for ten facility types, with no per-equipment curves.\[8\] The substation inventory defaults are an equipment height of 3 ft ("assumes all equipment raised 3 ft above grade"), a functionality depth of 4 ft at which the facility closes, and the note "Control room damaged starting at 0 feet, and maximized at 7' depth".\[9\] The whole-asset Hazus substation curve is therefore already a two-part composite (control room from grade, equipment from 3 ft). This is the strongest available check for motivation (c): the worked example with control house at 0 m and switchgear at 0.9144 m should be fitted against the Hazus substation curve. The 4 ft functionality depth is a site-level function threshold, separate from damage.

**IN-CORE / pyincore (IN-CORE manual pages: EPF damage, EPF restoration, Joplin and MMSA notebooks; doc).** Electric power facilities are single records mapped through a DFR3 mapping set to a fragility set (e.g. key "Non-Retrofit inundationDepth Fragility ID Code"); outputs are damage-state probabilities, then Monte Carlo failure probability and restoration curves keyed by facility class.\[10\]\[11\] No subcomponent records were found in the sources read. Mitigation is expressed by choosing an alternate fragility key (retrofit vs non-retrofit), i.e. the curve-selection pattern, not a component edit.

**SYNER-G (JRC80561 Reference Report 4 and JRC84703 synthetic document D8.20, 2013).** The electric power network taxonomy has the grid (EPN01), substations (EPN03), substation macro-components (EPN05–09) and micro-components (EPN10–EPN20/23: circuit breaker, lightning arrester, disconnect switch, etc.), with eleven micro-component fragilities after Vanzi.\[12\] Substations are treated as "series systems of several micro-components", and the analysis assigns damage states to all components of a substation before a power-flow calculation.\[13\]\[14\] There is no value apportionment; the purpose is function, not loss. This is the most explicit public precedent for the CIM-style containment carrying vulnerability.

**pelicun and the Damage and Loss Model Library (DLML 3.1; pelicun v3.6 release notes; doc).** Already covered in the note; extension: the DLML now ships Hazus seismic power, water and transportation network models and Hazus flood building models in one versioned, machine-readable schema, as a repository separate from the engine.\[15\] Component combination is Monte Carlo over damage states with correlation, and the location attribute is a storey index, not a height.

**ATC-138 (ATC-138-3, September 2021, FEMA P-58 Volume 8; OpenPBEE Functional-Recovery-Python).** Function is derived from component damage through explicit fault trees per building system, with impeding factors delaying repair onset and a repair-scheduling algorithm; recovery is assessed per tenant unit. The component library carries "component-specific functional consequence and repair information" separate from the damage fragilities.\[16\]\[17\] Implication: function data attach to components as extra attributes, which is what Section 6 reserves.

**INSYDE (Dottori et al., NHESS 16, 2577, 2016; INSYDE-content, NHESS 25, 4317, 2025).** A synthetic flood model in which building damage is the sum of component damages (structure, finishing, windows and doors, building systems), each driven by depth and building parameters, converted to money with full replacement costs from reference price lists, with probabilistic damage mechanisms.\[18\]\[19\] It is an additive component model with absolute costs rather than shares, and it is the best open evidence that component-based flood curves can be built and validated (it was validated on an Italian flood).\[20\]

Not read in this research (see Section 10): RiskScape, CAPRA/ERN, REDi beyond its use in ATC-138, FLEMO, USACE HEC-FIA / Go-Consequences, Deltares CIrcle, the UK Multi-Coloured Manual, Australian tools, nuclear PRA texts and RAPID-N.

### 3.2 Commercial climate-risk and catastrophe vendors

**XDI / Climate Risk Engines (learn.xdi.systems "Structural Analysis Overview", read via search snippet only because the site blocks automated fetch; GARP training deck 2022; data-centre report July 2025).** An asset is represented by an archetype that "uses a graph of elements to represent real building components"; analysis uses "per-hazard damage thresholds - such as wind speeds based on building codes or floor height above ground"; elements are made of materials with coefficients that change damage probability; "each element's damage probability is calculated individually, and then damage probability cascades up to dependent elements".\[21\] XDI reports both damage (MVAR%) and failure probability, notes that heat is "failure only", and expresses adaptation by modifying element materials or design specifications.\[22\]\[23\]\[24\] XDI has more than 130 archetypes (its technology page says over 140 asset types; its FAQ says over 130); users may supply asset-specific specifications. Public material is conceptual; no element functions, value splits or combination formulas are published.\[25\] XDI is the closest vendor analogue to the proposal plus function, and it confirms that a per-element height threshold is one instance of a per-hazard threshold family.

**Moody's RMS Industrial Facilities Model (rms.com product page; IFM brochure; "Risk modeling and the rise of renewables"; doc).** RMS uses a "systems-reliability approach": separate vulnerability functions for buildings and contents for every critical component, "weighted according to their relative values to arrive at overall building and contents vulnerability functions for each facility type"; the product page describes breakdown by value percentages of structure, M&E and stock.\[26\]\[27\] This is route (a) of the proposal done by the vendor at curve-build time. Users then adjust with secondary modifiers; for renewables, one modifier (IFM structure condition) moved modelled AAL from −41% to +83%.\[28\] In the earthquake models, a Mechanical and Electrical Equipment modifier distinguishes braced and unbraced equipment.\[29\] BI considers component failure modes and is calibrated on paid BI claims.\[30\]

**Verisk (AIR) industrial facilities (Verisk press release; AIR Currents articles 2013; Touchstone validation docs 8.0/9.0; CEDE 7.0 `tLocFeature`; doc).** AIR determines "the overall damageability of various kinds of industrial facilities based on the damageability of the assets that comprise the facility", uses default component distributions by facility type when data are missing, and offers users the option of "specifying the actual component and subcomponent values for each facility". BI uses "the interconnectivity between components in a variety of product chains".\[1\] Touchstone's 400-series industrial facility occupancy codes list typical components per facility type; the Foundation Connection field doubles as an equipment anchorage flag for industrial facilities (unanchored/anchored); a "floor of interest" field lets replacement values describe one floor rather than the whole building (basement = −1 for some flood models); CEDE stores a site-level `CustomFloodStandardOfProtection` that overrides the model's protection level.\[31\]\[32\]\[33\]\[34\] This is the strongest counter-example to the note's claim: an exposure-level parent (facility) with user-supplied component values. Whether Touchstone validates that component values sum to the facility TIV was not found.

**kWh Analytics / VDE Americas / RETC (Solar Risk Assessment 2025; Resilient Power Report Nov 2025; VDE newsroom June 2025; doc).** The solar hail model is module-centric: breakage probability depends on glass thickness and build, tempering and stow angle. kWh reports that a traditional elastic model gives a 2 mm glass module "approximately a 36% chance of breakage at ~3in (7.5cm) hail under 40mph winds when stowing at 75°". In the Solar Risk Assessment 2025, kWh Analytics and GroundWork Renewables find that including inelasticity raises this to about 84%, and report "an increase in the probability of module breakage of up to 48% for 7.5cm (~3") hail". RETC ("Module Glass Impacts Hail Resiliency", for the kWh Solar Risk Assessment 2023) finds that modules with 3.2 mm tempered front glass over a polymer backsheet are approximately twice as resilient to impact as dual-glass modules with 2.0 mm heat-strengthened glass, measured at the kinetic energy for a 50% breakage probability. 3.2 mm front / 2 mm rear builds sustained up to 1.7× higher impact energy. VDE reports three sites in 52° hail stow with 2.0/2.0 mm dual glass surviving radar-estimated 40–100 mm hail with no or minor damage.\[35\] kWh also notes that wind direction can differ across a large plant.\[36\] No plant-level component value split (modules vs trackers vs inverters vs substation) was found.

**RiskThinking.AI / Climate Risk Commons (crc-framework-rs and crc-sdk READMEs; riskthinking.org; climateriskcommons.org; crc-sdk 0.11.2 on PyPI; doc).** CRC distinguishes `impact.evaluate(values, context)` for event-aligned values from `impact(distribution, ...)`, and reorders decreasing transforms so outputs remain valid distributions. In the SDK, `value_rp100 = impact(hazard_rp100)` row-wise and the H3 `cell_index` is always passed into the impact context.\[37\]\[38\] The specification includes "input contracts for climate hazards, physical assets and impact functions" and versioned impact contracts with identities and reference cases.\[39\]\[40\] No statement on asset decomposition was found in the public CRC material read. CDT Express and VELO methodology documents were not read.

Not read: Jupiter, Karen Clark & Company, CoreLogic/Cotality, Swiss Re CatNet, Munich Re Location Risk Intelligence, S&P Trucost, MSCI, Four Twenty Seven.

### 3.3 Insurance practice and exposure standards

**Oasis LMF / OED (OED docs; ODS releases incl. v4.0.0 and 3.2.0; OasisLMF `gul_inputs.py` and `oasislmf.utils.data.assign_risk_ids` docs; issue #2153 and PR #2145, November 2026; ODS PR #280).** Correction to the note: OED does have a weak parent concept. With `NumberOfBuildings = n`, Oasis disaggregates a location into n items; `assign_risk_ids` gives every building of a non-aggregate location (`IsAggregate = 0`) the same `risk_id`, so the docs describe it as a "single risk site/campus with n buildings", while `IsAggregate = 1` makes each building its own risk.\[41\] This is homogeneous replication, not heterogeneous components with their own curves. Issue #2153 reports that the affected-risk count ignores `IsAggregate`, so a three-building campus counts as three risks — a live example of a parent link without an add-back/consistency check (read from issue text, unverified).\[42\] `LocGroup` groups locations for reinsurance scope, and ODS PR #280 normalises it into a `LocationGroup` table.\[43\] OED v4.0.0 integrates property, cyber, liability and marine cargo.\[44\]

**Verisk CEDE / Touchstone** — see 3.2; the relevant exposure fields are anchorage, floor of interest and site flood protection, all site-level, plus industrial component values (field names not read).

Not read: RMS EDM/RDM component tables, statement-of-values practice, PML/EML/MFL engineering reports, machinery breakdown and CBI practice, onshore energy rating, Lloyd's/LMA, CRESTA, parametric hail products, regulatory treatment.

### 3.4 Asset data models

**IEC CIM 61970 (zepben CIM100 docs; PyCIM CIM14; ENTSO-E CGMES quality rules v3.2.1; Ofgem LTDS modelling guideline 2023).** `EquipmentContainer` has subclasses Substation, VoltageLevel, Bay, Line and Plant; a Bay "is contained within a specific VoltageLevel, which in turn is contained within a Substation"; CGMES rules constrain container types (e.g. BusbarSection must be in a VoltageLevel), and the LTDS guideline states only PowerTransformer objects are directly contained in a Substation.\[45\]\[46\]\[47\] Containment is for naming, not connectivity.\[46\] No value apportionment or vulnerability linkage exists in the classes read; no published join of CIM containment to vulnerability functions was found. Use: CIM supplies component identifiers and a ≥3-level hierarchy that a `parent_component_id` or `system` column can mirror.

**IEC 61850 (secondary sources).** Defines station, bay and process levels in Substation Configuration Language; useful for function (protection and control dependencies), not for value.\[48\]\[49\]

**GED4ALL (GFDRR/GEM Challenge Fund deliverables D1, D2, D5).** The multi-hazard taxonomy classifies infrastructure using SYNER-G and Hazus classes with attributes such as component type and anchorage; the database schema is relational, with one taxonomy string per asset.\[50\]\[51\] No containment relation between components was found.

Not read: IFC, Uniformat II, OmniClass, NISTIR 6389, ISO 55000, ISO 14224, Overture, OpenStreetMap power tags, LBNL solar database, USGS/LBNL wind turbine database, HIFLD.

## 4. Synthesis by hazard and asset type

**Flood.** Grid: per-component elevation is the established modifier (Hazus 3 ft equipment, 4 ft function, control room from 0 ft). Solar/wind plants: inverters, transformers and the collector substation behave like substation equipment; module flooding was not covered in sources read. Buildings: basements and floor of interest (Verisk), first-floor height (OED), component sums (INSYDE). Modifier type: `intensity_shift`, metres, same datum as hazard depth-above-ground. Site protection belongs at asset level.

**Hail.** Grid: not covered. Solar: the module is the dominant damageable element; modifiers are discrete (glass thickness/build, tempering, stow angle and stow reliability), and a geometric cos θ intensity scale is known to be unreliable (kWh's up-to-48% correction). Buildings: roof covering (not researched). Modifier type: curve selection via `impact_case`, not a numeric shift.

**Wind.** Grid: tower and line fragilities exist by span and wind speed (PNNL-33587 lists them); not component-composite. Solar/wind plants: RMS treats turbines by size and construction stage and uses secondary modifiers such as structure condition. Buildings: RMS and Verisk secondary modifiers (roof, connection). Modifier type: optional `intensity_scale` (e.g. height or exposure factor declared by the user) plus curve selection.

**Earthquake.** Grid: best-documented component practice — subcomponent fragilities, anchorage classes, fault trees, value fractions, restoration (Hazus; SYNER-G). Plants: Verisk/RMS component-based IFM. Buildings: P-58 components with quantities and storey location. Modifier type: curve selection (anchorage, bracing) and location index; no meaningful intensity shift.

**Conclusion on generalising height.** Height should not be generalised into one numeric "hazard modifier" column, because across systems the per-component attribute is a continuous intensity transform only for flood (and optionally wind), and a discrete curve choice for hail and earthquake. The schema should carry a per-(component, hazard) row with `modifier_kind` ∈ {none, intensity_shift, intensity_scale}, `modifier_value` (float), `modifier_unit` (declared; `m` for shift, dimensionless for scale), and a per-(component, hazard) `impact_case` that absorbs discrete attributes. Semantics: effective intensity x_k = x − value (shift) or x · value (scale), applied before the component's curve, with the declared below-domain rule.

## 5. Alternative designs, ranked

| Rank | Design | What it gives | What it costs / data | Ask of CRC | Verdict |
|---|---|---|---|---|---|
| 1 | Proposal + per-(component, hazard) modifier table + optional absolute values + asset-level protection | One-component raises; per-component attribution; multi-hazard; checkable vs Hazus composite | Shares or values, heights, curves; mostly placeholders today | `shifted`, `weighted_sum`, provenance of derived impacts | Adopt |
| 2 | Component fragility + consequence (damage states) feeding the same sum | Physics for EQ/wind; DS probabilities reusable for function | DS fragilities and damage ratios per DS (Hazus App. C, P-58) | Expected-DR curve derived from fragility set, with provenance | Support as a curve generator under rank 1, not a rival |
| 3 | Quantity × unit cost (P-58, INSYDE) | Auditable valuation; scales with plant size | Quantities and cost databases | None beyond rank 1 | Accept as an input form that derives shares |
| 4 | Secondary modifiers on a whole-asset curve (RMS/Verisk) | Cheap; insurance-familiar | Cannot express a one-component raise; no per-component results | Curve scaling primitive | Offer as a degenerate case (one component), not the core |
| 5 | Coverage slots (building / contents / BI) | Maps to OED TIV fields and policy terms | Coarse | None | Add a `coverage` column; do not replace free components |
| 6 | Hierarchical site > unit > component | Mirrors CIM and ATC-138 | Damage sum is invariant to nesting, so value only for function | None now | Add nullable `parent_component_id`/`system`; keep computation flat |
| 7 | Stochastic combination with component correlation | Correct tails on event route | Correlation data rarely available | Joint-sample allocation (C list) | Defer; mean additive is exact for expected DR |
| 8 | Hazard-side shift instead of curve-side | Equivalent for shifts | Breaks one-hazard-per-asset row model | None | Use only for asset-level protection |
| 9 | XDI-style element graph | Damage and function in one structure | Proprietary data; heavy | Graph engine | Out of scope; reserve hooks |
| 10 | Fault-tree functional combination | Which part takes the asset out | Logic and DS thresholds per asset | Boolean combination of component outcomes | Later, via Section 6 columns |

Plain statement: the core additive model should not change; the schema and measure semantics should.

## 6. Schema room for function and downtime

Add these nullable columns to the component table (not computed in v1):

- `system` (string): functional system, e.g. "HV transformation", "protection & control"; mirrors CIM Bay/VoltageLevel or ATC-138 systems.
- `parent_component_id` (nullable): for site > unit > component nesting; damage arithmetic ignores it.
- `redundancy_group` (string) and `k_required` (int): k-of-n availability within a group (e.g. two of three transformers).
- `criticality` ∈ {essential, supporting, none}: essential components form a series system for function (SYNER-G's "series systems"; Hazus OR-branches).
- `function_threshold`: damage-ratio or damage-state level at which the component is counted failed for function (distinct from its loss curve; cf. Hazus 4 ft functionality depth vs 3 ft equipment height).
- `damage_state_model` (nullable ref): fragility set if the curve was derived from damage states, so DS probabilities can be reused.
- `restoration_case` (nullable ref): restoration function per DS (Hazus normal distributions 1/3/7/30 days for substations).
- `coverage` ∈ {building, contents_me, stock, bi_driver, other}: maps component losses to OED-style TIV buckets.

Asset-level hooks: `function_logic` ∈ {series_of_essential, k_of_n, external_ref}, `function_ref` (fault-tree or graph reference), and `protection` (hazard, kind = threshold, value, unit, source) for walls and barriers. CRC's binary microscores are a natural future output for "asset non-functional" from this logic; this is a suggestion, not something CRC documents.

## 7. Available component data

**Substations.**
- Hazus Flood: substation equipment height 3 ft; functionality depth 4 ft; control room damaged from 0 ft, maximised at 7 ft (Inventory TM 4.2 SP3 Table 10-12). Karagiannakis, Panteli and Argyroudis (WIREs Climate Change 2024; arXiv 2504.20056, §4.4.1) summarise the Hazus curve as a threshold of almost 1.2 m representing 7% equipment damage, rising to 15% at a maximum considered depth of approximately 3 m, with equipment assumed about 0.91 m above ground. They find few substation flood models and no per-equipment ones; floods caused between 23% and 37% of substation incidents in the databases they examined.
- Hazus EQ: subcomponent fraction of value and damage ratios (Appendix C; transformers 68%, breakers 26%, switches 3% from a secondary 5.1 copy); damage states as subcomponent fractions; restoration means 1/3/7/30 days.
- Karagiannis, Turksezer et al. 2017 (JRC EUR 28855): polynomial/power extensions of Hazus curves beyond 3 m; substation repair 86–88% of total grid repair cost (secondary citation).\[52\]
- Sánchez-Muñoz et al. 2020 (Sustainability 12, 1527): softened/original/hardened variants of the Hazus HV/MV/LV substation fragility; whole-substation only.\[53\]\[54\]
- Nirandjan et al. 2024 (NHESS 24, 4341–4368, 5 Dec 2024; Zenodo 10.5281/zenodo.13889558): 803 sets of fragility and vulnerability curves containing over 1510 unique curves for critical infrastructure, of which 195 sets (24.3%) come from FEMA; flood curves for substations are few and whole-asset.
- Elevation standards: ENA ETR 138 (grid and large primary substations protected to 1:1000-year flood);\[55\]\[56\] National Grid target 1:1000 + climate change + 300 mm freeboard;\[57\] Con Edison FEMA BFE + 5 ft for assets in service past 2050 (BFE + 3 ft post-Sandy standard).\[58\]\[59\] These are design standards, usable as `protection` or default heights, not damage curves.
- Costs: MISO Transmission Cost Estimation Guide (MTEP24/25/26) with per-equipment items in a companion workbook (not opened); a secondary use gives whole-substation replacement from $8.0M (69 kV) to $300M (765 kV), 2023$.\[60\]
- Missing: per-equipment flood depth-damage curves (none found), equipment-level cost shares from EPRI/NREL (none found), Bor et al. 2026 and Williams et al. 2025 (not located).

**Conflict to resolve before sending.** The worked example's MISO-derived shares (control house 0.373, switchgear 0.376, transformers 0.251) differ sharply from the Hazus EQ value fractions (transformers 68%). Scope differs (Hazus counts equipment, the example includes a control house), but the memo must state which basis is used and why.

**Solar.** kWh Analytics/VDE/RETC module hail breakage figures (Section 3.2); IEC 61215 hail test ~2 J; no public plant component cost split found in sources read (NREL cost benchmarks not read).

**Wind and transmission.** PNNL-33587 (2022) catalogues wind fragilities for conductors by span and poles; RMS turbine vulnerability by size (proprietary).\[61\] Turbine component data not found.

**Buildings.** INSYDE and INSYDE-content component flood functions (open); FEMA P-58 component library via DLML 3.1 (earthquake, plus Hazus flood building models); minimal component-based flood fragility portfolios exist (e.g. MDPI Water 12, 2277, 2020).\[62\]

## 8. Placement precedents

- Oasis keeps OED/ODS in a separate repository with its own release cycle from the OasisLMF engine.\[63\]\[64\]
- pelicun keeps its model data in the separate, versioned DLML, consumed as a submodule.\[65\]
- IN-CORE separates analyses (pyincore) from curve and mapping storage (DFR3 service).
- CRC already splits crc-framework (numerics, impact contracts) from crc-sdk (data and workflows).\[38\]\[66\]

These support "B now, C's list offered": numerical primitives (`shifted`, `weighted_sum`, jumps, provenance) are general and belong in the framework; the composite table and archetype data belong outside. The precedent adds one point: publish the composite-asset contract as a versioned specification document so that CRC can later adopt it into its physical-asset input contract without re-design.

## 9. Proposed edits and anticipated CRC questions

**Edits to composite-assets.md.**
1. Replace the "height" property with a `ComponentHazard` table (asset_id, component_id, hazard, impact_case, modifier_kind, modifier_value, modifier_unit, modifier_source).
2. Add value inputs `value` and `quantity`/`unit_cost`; define derivation of shares and keep the 1e-9 share-sum check on derived shares; never normalise silently.
3. Move the perimeter wall from "declared change to component impacts" to asset-level `protection`; keep raise and dry-proofing as component measures.
4. Add a dependence section: same H3 cell ⇒ common intensity; different cells on the return-period route ⇒ error unless `dependence = "comonotonic"` is declared and recorded.
5. Add the Section 6 nullable columns and state they are reserved.
6. Add a validation case: the control house (0 m) + equipment (0.9144 m) composite fitted to the Hazus substation flood curve, with residuals reported.
7. Replace "no published per-component substation flood curves were found" with the more specific statement in Section 7, and add the Hazus EQ value-fraction conflict.
8. Rewrite the prior-art claim as in the answer to Q2 below.

**Edits to the two-page memo.** Lead with the request (two primitives and a provenance field), then the evidence that the construction is industry-standard (RMS value-weighted component curves; Verisk user component values; Hazus fault trees and value fractions), then the honest data position, then the B-now/C-offered placement with the contract document.

**Anticipated questions and answers.**
- *Why not ship a blended curve (route a)?* Because a one-component raise cannot be represented by any shift of a blended curve, and per-component attribution is lost; the blended curve can still be exported as a derived impact with parent hashes.
- *Does `weighted_sum` remain a valid impact on the distribution route?* For co-located components it is a function of one scalar intensity; if each f_k is non-decreasing, so is the sum, so quantile mapping stays valid. Mixed-monotonicity cases fall back to CRC's existing reordering.
- *What about components in different cells on the return-period route?* Adding at one return period assumes comonotonic intensities; the design refuses by default and records an explicit declaration otherwise.
- *Is this flood-only?* No: the per-(component, hazard) table carries flood shifts, optional wind scales, and curve selection for hail and earthquake.
- *Where do the numbers come from?* Hazus flood defaults and EQ value fractions now; utility data later; placeholders are labelled as such in provenance.
- *Is this scope creep into function?* No computation; only reserved, nullable columns.
- *Why should CRC host anything?* Only general numerical primitives that any impact author can use; tables stay outside.

## 10. What was not established

- Whether Verisk Touchstone or Moody's RMS validate user component values against facility TIV (not found).
- Exact Hazus EQ Appendix C values from the primary fema.gov PDF (read via secondary copy); the extensive-state 70% definition (recalled, not seen).
- Per-equipment flood curves for substations, and solar/wind component cost splits (not found).
- Bor et al. 2026, Williams et al. 2025, UK ETR 138 full text, Con Edison equipment-level data (not read or not located).
- The vendors, insurance practices and data models listed as "not read" in Section 3.
- Any CRC behaviour beyond the READMEs and docs pages (not run).
- A user Drive deck, "Two flood prototypes on Climate Risk Commons" (1 Dec 2026),\[67\] was found by the subagent but not read.

## 11. Sources

Each system entry in Section 3 names the document, version and date read; a full numbered URL list is not reproduced here.

## Sources

1. [AIR Worldwide Announces Enhanced Approach to Modeling Catastrophe Risk for Industrial Facilities](https://www.verisk.com/company/newsroom/air-worldwide-announces-enhanced-approach-to-modeling-catastrophe-risk-for-industrial-facilities/)
2. [OED - Open Exposure Data - Oasis LMF Documentation](https://oasislmf.github.io/sections/OED.html)
3. [Hazus Earthquake Model Manual 5.1](https://www.scribd.com/document/710156051/Fema-Hazus-Earthquake-Model-Technical-Manual-5-1)
4. [Hazus Earthquake Model Technical Manual Hazus 6.1 July 2024](https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-6-1.pdf)
5. [Time-Dependent Resilience Assessment of Seismic Damage and Restoration of](https://par.nsf.gov/servlets/purl/10168400)
6. [Quantifying the Value of Seismic Structural Health Monitoring for post-earthquake recovery of electric power system in terms of resilience enhancement](https://arxiv.org/pdf/2508.10318)
7. [EVALUATING POST-EARTHQUAKE FUNCTIONAL RECOVERY OF CRITICAL](https://oaktrust.library.tamu.edu/server/api/core/bitstreams/011379a7-55d4-4195-bcb3-755dc26e14ba/content)
8. [Hazus Flood Model Technical Manual Hazus 6.1 July 2024](https://www.fema.gov/sites/default/files/documents/fema_hazus-flood-model-technical-manual-6-1.pdf)
9. [Hazus Inventory Technical Manual Hazus 4.2 Service Pack 3 February 2021 Hazus](https://www.fema.gov/sites/default/files/documents/fema_hazus-inventory-technical-manual-4.2.3.pdf)
10. [Electric power facility restoration — IN-CORE Manual](https://incore.ncsa.illinois.edu/doc/incore/analyses/epf_restoration.html)
11. [Session 4: Damage Analyses on Lifelines — IN-CORE Manual](https://incore.ncsa.illinois.edu/doc/incore/workshops/20220131/session4/session4-damage-analyses-lifelines.html)
12. [2013 Authors: Kyriazis Pitilakis, Sotiris Argyroudis, Kalliopi Kakderi,](https://publications.jrc.ec.europa.eu/repository/bitstream/JRC84703/lbna26157enn.pdf)
13. [(PDF) SYNER-G Reference Report-1: Methodology for systemic seismic vulnerability assessment of buildings, infrastructures, networks and socio-economic impacts](https://www.researchgate.net/publication/282357239_SYNER-G_Reference_Report-1_Methodology_for_systemic_seismic_vulnerability_assessment_of_buildings_infrastructures_networks_and_socio-economic_impacts)
14. [(PDF) SYNER-G Reference Report-4: Guidelines for deriving seismic fragility functions of elements at risk: Buildings, lifelines, transportation networks and critical facilities](https://www.researchgate.net/publication/282357059_SYNER-G_Reference_Report-4_Guidelines_for_deriving_seismic_fragility_functions_of_elements_at_risk_Buildings_lifelines_transportation_networks_and_critical_facilities)
15. [DLML: Damage and Loss Model Library (latest version 3.1)](https://simcenter.designsafe-ci.org/products/backend-components/dlml/)
16. [OpenPBEE/Functional-Recovery-Python](https://zenodo.org/records/22702142)
17. [ATC-138-3 / September 2021 Seismic Performance Assessment of Buildings](https://femap58.atcouncil.org/documents/fema-p-58/34-atc-138-3-volume-8-methodology-for-assessment-of-functional-recovery-time/file)
18. [NHESS - INSYDE-content: a synthetic, multi-variable flood damage model for household contents](https://nhess.copernicus.org/articles/25/4317/2025/)
19. [1 INSYDE: a synthetic, probabilistic flood damage model based on](https://nhess.copernicus.org/preprints/nhess-2016-163/nhess-2016-163.pdf)
20. [(PDF) INSYDE: A synthetic, probabilistic flood damage model based on explicit cost analysis](https://www.researchgate.net/publication/311356633_INSYDE_A_synthetic_probabilistic_flood_damage_model_based_on_explicit_cost_analysis)
21. [Structural Analysis Overview](https://learn.xdi.systems/docs/structural-analysis-overview)
22. [Riding the wave of physical risks A compendium of tools and service providers](https://www.aigcc.net/wp-content/uploads/2021/10/AIGCC_Riding-the-wave-of-physical-risks_2021_FINAL.pdf)
23. [XDI delivers end to end TCFD Climate Risk Analysis & Reporting Solutions](https://xdi.wpengine.com/xdi-products/)
24. [2025 Global Data Centre Physical Climate Risk and Adaptation Report July 2025 X](https://imgs.mongabay.com/wp-content/uploads/sites/30/2025/07/28113617/Final-Report-Global-data-centre-climate-risk-and-adaptation-report-2.pdf)
25. [XDI - Reviews - Climate Risk Tools - RFP.wiki](https://www.rfp.wiki/sustainability-esg/climate-risk-tools/xdi)
26. [Risk Models for Industrial Facilities](https://www.rms.com/models/industrial-facilities)
27. [Industrial Facilities Model (IFM) Brochure - RMS.com](https://www.yumpu.com/en/document/view/7819361/industrial-facilities-model-ifm-brochure-rmscom)
28. [Risk modeling and the rise of renewables](https://www.moodys.com/web/en/us/insights/insurance/risk-modeling-and-the-rise-of-renewables.html)
29. [It’s what’s on the inside that counts](https://rms.com/blog/2017/09/28/its-whats-on-the-inside-that-counts)
30. [RMS Windstorm Model - Version 11.0 Secondary Modifiers Changes %%page%% - Risk Logic](https://risklogic.com/rms-windstorm-model-version-11-0-secondary-modifiers-changes)
31. [Location Building Detail Fields](https://docs.risksolutions.verisk.com/validation/8.0/ts-tsre_all/help_ts_exposure-data_loc-bldg-detail-fields.html)
32. [Location connection detail fields - unicede](https://unicede.air-worldwide.com/ts-tsre_all/help_ts_exposure-data_loc-connection-detail-fields.html)
33. [Industrial facility occupancy codes](https://docs.risksolutions.verisk.com/Validation/9.0/ts-tsre_all/help_ts_exposure-data_indust-facility-occ.html)
34. [tLocFeature Table](https://docs.risksolutions.verisk.com/Database/CEDE/7.0/topic12.html)
35. [VDE featured in kWh Analytics' Solar Risk Assessment 2025](https://www.vde.com/en/vde-americas/newsroom/250611-kwh-analytics)
36. [Mind the Gap: are traditional models underestimating hail damage to PV? - kWh Analytics](https://kwhanalytics.com/mind-the-gap/)
37. [GitHub - RiskThinking/crc-framework-rs · GitHub](https://github.com/RiskThinking/crc-framework-rs)
38. [GitHub - RiskThinking/crc-sdk · GitHub](https://github.com/RiskThinking/crc-sdk)
39. [Climate Risk Commons](https://riskthinking.org/)
40. [Climate Risk Commons docs](https://climateriskcommons.org/)
41. [oasislmf.utils.data - Oasis LMF Documentation](https://oasislmf.github.io/OasisLMF/autoapi/oasislmf/utils/data/index.html)
42. [NUMBER\_OF\_AFFECTED\_RISK: count per building or per insured risk (risk\_id/IsAggregate)? none mode still reports 1 · Issue #2153 · OasisLMF/OasisLMF · GitHub](https://github.com/OasisLMF/OasisLMF/issues/2153)
43. [Update relational schema: RI model, LocationGroup, step functions, ETL fixes by benhayes21 · Pull Request #280 · OasisLMF/ODS\_OpenExposureData · GitHub](https://github.com/OasisLMF/ODS_OpenExposureData/pull/280)
44. [Releases · OasisLMF/ODS\_OpenExposureData · GitHub](https://github.com/OasisLMF/ODS_OpenExposureData/releases)
45. [Substation](https://zepben.github.io/evolve/docs/cim/cim100/TC57CIM/IEC61970/Base/Core/Substation/)
46. [Long Term Development Statement (LTDS) Grid Modelling ...](https://www.ofgem.gov.uk/sites/default/files/2023-08/FoS%20Annex%202%20-%20LTDS%20Grid%20Modelling%20Guidelines1692977149555.pdf)
47. [Page 1 of 128 European Network of Transmission System Operators](https://eepublicdownloads.azureedge.net/clean-documents/digital/QualityOfCGMESdatasetsAndCalculations_v3_2_1.pdf)
48. [Intelligent electronic device configuration inspection](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8165841)
49. [Evaluation of Time-Critical Communications for IEC 61850-Substation Network Architecture](https://arxiv.org/pdf/1512.07004)
50. [GED4ALL Global Exposure Database for Multi-Hazard ...](https://riskdatalibrary.org/assets/docs/challengefund_phase1_exposureSchemaDevelopment_D5%20-%20Final%20report.pdf)
51. [D1 - Exposure Database Schema and Complementary Tools](https://riskdatalibrary.org/assets/docs/challengefund_phase1_exposureSchemaDevelopment_D1%20-%20Exposure%20Data%20Schema%20and%20Tools.pdf)
52. <https://arxiv.org/pdf/2504.20056>
53. [(PDF) Electrical Grid Risk Assessment Against Flooding in Barcelona and Bristol Cities](https://www.researchgate.net/publication/339424648_Electrical_Grid_Risk_Assessment_Against_Flooding_in_Barcelona_and_Bristol_Cities)
54. [Electrical Grid Risk Assessment Against Flooding in Barcelona and Bristol Cities](https://doi.org/10.3390/su12041527)
55. [Substation Flood Resilience Policy SUB-01-018 Issue No. 3](https://www.spenergynetworks.co.uk/userfiles/file/SUB-01-018.pdf)
56. [Engineering Technical Report 138 Issue 3 2018 Resilience ...](https://www.ena-eng.org/ena-docs/D0C3XTRACT/ENA_ET_138_Extract_180902050400.pdf)
57. [National Grid Flood Resilience Programme (2016) |](https://waterprojectsonline.com/case-studies/national-grid-flood-resilience-programme/)
58. [Climate Change Vulnerability Study](https://www.coned.com/-/media/files/coned/documents/our-energy-future/our-energy-vision/storm-hardening-enhancement-plan/climate-change-vulnerability-study.pdf)
59. [Consolidated Edison Company of New York, Inc.](https://documents.dps.ny.gov/public/Common/ViewDoc.aspx?DocRefId=%7BE21EC238-50FB-4F11-9A65-D9F4F9E65837%7D)
60. [A Comparative Multi-Hazard Risk Assessment of the US High-Voltage Transmission Network](https://arxiv.org/pdf/2605.23053)
61. [Choose an item. PNNL-33587 Fragility Functions Resource Report](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33587.pdf)
62. [Minimal Building Flood Fragility and Loss Function Portfolio for Resilience Analysis at the Community Level](https://mdpi.com/2073-4441/12/8/2277/htm)
63. [GitHub - stufraser1/OpenDataStandards: Open data standards curated by Oasis. · GitHub](https://github.com/stufraser1/OpenDataStandards)
64. [github.com](https://github.com/simplitium/oed)
65. [Releases · NHERI-SimCenter/pelicun · GitHub](https://github.com/NHERI-SimCenter/pelicun/releases)
66. [crc-sdk · PyPI](https://pypi.org/project/crc-sdk/0.11.2/)
67. Google Drive
