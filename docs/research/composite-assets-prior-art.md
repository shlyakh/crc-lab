# Assets made of components in other frameworks: Oasis LMF, CLIMADA, Hazus, OpenQuake, Delft-FIAT, pelicun

Research note, 2026-12-01. Web-sourced and unverified until checked. Nothing here has been run; the
statements come from the frameworks' own documentation and source files, read on the dates and versions
below. No claim is filled from general knowledge: where the documentation read does not say, the cell says
"not stated in the documentation read" and names what was read. Statements marked [I] are the reading of
this note (what a user would have to do), not something a framework says.

Question. One asset (the example: a substation) is made of components. Each component (a) has a share of
the asset's value, (b) stands at its own height above ground, so it meets a different flood depth, and
(c) has its own damage function. The component losses are added back to the asset. See
`docs/briefs/composite-assets.md` for what "composite asset" means here. The sources were read as
repository files (documentation source and code) cloned on 2026-12-01, plus two FEMA manuals as PDF; the
rendered web pages were not read, so a published page may differ from the file named.

| Framework | Version read | Licence of what was read |
|---|---|---|
| Oasis LMF (`OasisLMF`) with the OED standard (`ODS_OpenExposureData`) | OasisLMF 2.5.10, commit 66d4d55 (2026-11-26); ODS commit 07fc27a (2026-09-08), its changelog's newest entry is v4.0.0 | BSD-3-Clause (per `docs/research/framework-comparison.md`; not re-checked) |
| CLIMADA (`climada_python`) | 6.2.0, commit cc0b215 (2026-11-06) | GPL-3.0 (conventions only, no code taken) |
| Hazus (FEMA) | Flood Model Technical Manual and Inventory Technical Manual, Hazus 7.0, June 2025; Hazus-MH 2.1 Flood Technical Manual (PDF metadata September 2011); FAST 0.0.7, commit 8e285a9 (2022-03-29) | FEMA publications; FAST GPL-3.0 (per the lab's data card) |
| OpenQuake engine (GEM) | `master`, commit eccd103 (2026-12-01), the 3.27 development line; the release 3.26.2 was not re-read for this note | AGPL-3.0 |
| Delft-FIAT | `main`, commit c0e8801 (2026-11-26), version string "1.0.0.dev" | not checked |
| pelicun (SimCenter; FEMA P-58 method) | commit 6708a3b (2026-10-21); newest release notes in the repository: 3.9.0 (April 20, 2026) | not checked |

## 1. Side by side

Numbers in brackets are entries of the source list in section 4.

| Question | Oasis LMF + OED | CLIMADA | Hazus (7.0, 2.1, FAST) | OpenQuake | Delft-FIAT | pelicun (FEMA P-58) |
|---|---|---|---|---|---|---|
| 1. First-class asset with components? | No parent asset with parts. A location row (`PortNumber`, `AccNumber`, `LocNumber`) carries four value fields: `BuildingTIV`, `OtherTIV`, `ContentsTIV`, `BITIV` (the OED coverage types) [1][2]. Each coverage gets its own `vulnerability_id` from the model's lookup [6]. Nearest for a substation: one location row per component, tied by `LocGroup` or `BuildingID` (both optional text fields) [1] [I] | No. One row per exposure point with `value`, `geometry` and one `impf_<hazard>` id [12]. Nearest: one row per component at the same point, `value` = share x asset value; group with `impact_at_reg` [15] [I] | Utility "components" are the inventory records themselves (a pump, a tank, a plant) [16]. For a plant with several structures the manual says to use one equipment height, or "enhance the baseline inventory with additional inventory items for each component structure" [16 s. 9.6.2]. Buildings and essential facilities carry building, contents and inventory values [16][19] | No. One asset has up to four cost types: `structural`, `nonstructural`, `contents`, `business_interruption` [21]. Nearest: one asset per component, with tags for aggregation [21] [I] | Partly. One feature (row) can hold several `fn_<type>_<component>` and `max_<type>_<component>` column pairs, "such as ... structure or content (components)" [27]. A part with its own height needs its own row [I] | Yes, for buildings: an asset is "a hierarchical description of its structural and non-structural components and contents" (Fragility Groups, Performance Groups, Component Groups, each with a quantity) [28] |
| 2. Height offset per component | Exposure field exists: `FirstFloorHeight` ("Height of the lowest floor ... with respect to local ground elevation"), also `GroundElevation`, `FloodDefenseHeight`, `BuildingHeight` [1]. The Oasis code and kernel documentation read do not use `FirstFloorHeight` (only `tests/utils/test_data.py` names it) [11]. A model can read it in its lookup. A per-item `intensity_adjustment`, copied from an OED column, is subtracted from the intensity before the bin is looked up (dynamic footprint, `gulmc` only) [6][7] | Not stated in the documentation read (`exposures/base.py`, `impact_calc.py`, `impact_funcs/base.py`; no occurrence of first-floor or elevation fields in the package) [12][13][14]. A user would shift the impact function's `intensity` axis per component, or the hazard, before the run [I] | Yes, per record. Utility: damage is read at "(depth of water - equipment height)" [16 s. 9.4.1, Eq. 9-1, 9-2; 18 s. 14.3.2]. Buildings and essential facilities: depth minus first floor height above grade [16 s. 8.4.1]. FAST: field `FirstFloorHt` (feet), one per building [19] | Not stated in the documentation read (exposure, vulnerability, consequence, scenario-risk pages) [20]-[23]. The only elevation mentioned is the site's own, for the hazard calculation [22 note] | Yes. Exposure field `elevation`: "The elevation of the object (e.g. the ground floor height) relative to the surface. It is subtracted from the water depth at the object." One value per row, shared by every component of that row [27] | Not as a length. `Demand-Offset` is "an additional location offset" in storeys (default `PFA: -1`, `PFV: -1`), "to specific demand types" [28]. A flood loss function exists with demand "Peak Inundation Height" and offset 0 [28]. Whether the `Demand-Expression` option can subtract a height: not stated in the documentation read |
| 3. Several damage functions per asset; weights; reporting | One function per coverage per location [6]; coverage dependency can condition one coverage on another [4]. "Weights" in Oasis (`aggregate_vulnerability`, `weights`) blend functions for an unknown attribute, by counts per area, not by value share of one asset [3]. Output at a "summary level" chosen by OED fields, e.g. `LocNumber`; per item or per summary [9][10] | One function per row (id per hazard type) [12][14]. Per-row results `eai_exp`; the full event x row matrix only if stored [15] | Per record, one function (`DamageFunction` field of the inventory table) [16 s. 9.4.1]. Buildings: separate building, contents and inventory functions (FAST fields `BuildingDDF`, `ContentDDF`, `InventoryDDF`) [19]. Results per record, in thousands of dollars [16] | A taxonomy may map to several functions with weights that "must be 1"; the result is "a single result with a weighted mean algorithm" [20]. This expresses doubt about which function applies to the same asset, not parts of it. Separate vulnerability file per loss type [22]. Results per asset and loss type, plus `total_losses` [25] | Yes, per feature: each component has its own curve id and its own maximum value. Output: a column per component and a total [27] | Yes, a fragility and consequence function per Fragility Group [28]. Results per component group, location and direction, and aggregated [28] |
| 4. Combination; dependence | Sum to the summary level; chance of loss "combined by the law of total probability" [8]. Default: all coverages at a location "damaged with full correlation" (one `group_id`); settable by `damage_group_fields` including `coverage_type_id` [5]. Optional coverage dependency: the building's sampled damage bin selects the contents' damage distribution [4] | Sum over rows (matrix of event x row); no sampling of damage in `impact_matrix`: loss = fraction x mean damage ratio x value [13][15]. Dependence between rows only through the shared event | Sum. ABI: "Total Loss = Building Loss + Contents Loss + Inventory Loss + Relocation Cost + Income Loss + Rental Income Loss + Wage Loss" (Eq. 6-6) [16 s. 6.2.3]. Utility: loss = % damage x inventory value (Eq. 9-3) [16]. Dependence between records: not stated in the documentation read | Loss types are summed by the `total_losses` setting (e.g. `structural+contents`) [25]. Multi-peril: damage-state exceedances combined as `1 - prod(1 - p_i)`, consequences by the maximum [24]. Loss-ratio sampling correlation, `asset_correlation` 0 or 1, "between the assets that share the same taxonomy" [22] | Plain sum of the components' impacts into the type total (`tot += out` in `geom_worker.py`) [27]. Dependence: not stated in the documentation read | Sum over components ("groupby ... sum" in `aggregate_losses`); special non-additive "loss combinations" for pairs such as wind and flood [28]. Dependence: damage states of a Component Group are perfectly correlated; other correlations settable "at any level of the hierarchy" [28] |
| 5. What it does that the others do not | The OED standard names the coverage types and the height fields in one open exposure format, and Oasis can condition one coverage's damage on another's. | Nothing for components; its flat table of rows with `value` and an impact matrix is what one would build a component model on. | Its flood manual, uniquely, states a rule for utility components: damage read at depth minus the component's own equipment height, and it tells users to add one inventory item per structure. | A weighted set of functions per taxonomy, and loss types with separate vulnerability files, but both are about uncertainty or type of loss, not parts at different heights. | One row has several curve-and-maximum-value pairs and one `elevation` subtracted from depth, with component columns and a total in the output. | A full component hierarchy with quantities, per-level correlation and an aggregate; flood is a recent addition and its height offset is a storey index. |

*Correction of 2 December 2026: the next paragraph holds for the open frameworks in this table only. Two later reports (`composite-assets-deep-research-claude.md`, `composite-assets-deep-research-gemini.md`) find a parent with components in the Hazus earthquake model's utility facilities, in commercial industrial-facility models (Moody's RMS, Verisk), in XDI, INSYDE and SYNER-G; see `docs/design-packages/composite-assets.md`, section 6.1.*

Reading across. No framework read has a record that says "this asset has these parts, with these shares,
heights and curves, add them up". Three come near on different sides: FIAT (several curves per row, one
height), Hazus (a height per record, one curve per record, parts as extra records) and pelicun (parts as a
first-class model, but with a storey index instead of a height). A user who wants the substation example
writes one row per component in every framework and keeps the link to the asset in a column of their own
[I].

## 2. Per framework

### 2.1 Oasis LMF with OED

1. *Asset with components.* The exposure standard (OED) holds portfolio, account and location files; a
   location row has the keys `PortNumber`, `AccNumber`, `LocNumber` and four values `BuildingTIV`,
   `OtherTIV`, `ContentsTIV`, `BITIV` [1]. `CoverageValues.csv` lists the coverage ids: 1 "Structure",
   2 "Other structure", 3 "Contents", 4 "Business interruption", 5 "Property Damage (1-3 combined)",
   6 "All property coverages (1-4 combined)", plus cyber coverages [2]. The coverage list is a list of
   kinds of value, not of physical parts. `LocGroup`, `IsPrimary` and `BuildingID` are optional location
   fields [1]; the documentation read does not say that Oasis uses them to build a parent-child
   structure (not stated in the documentation read; read: `OEDInputFields.csv`, `explanation/*.rst`).
   `NumberOfBuildings` splits a location's value "equally" over N buildings, in the kernel and not in the
   file; three modes (`none`, `items`, `samples`) conserve the total value [3]. That is the only
   split-by-count mechanism found, and it has no shares and no per-part curve. A word search of the OED
   field list for "component" found no field for parts of an asset (the hits are commodity and
   construction code descriptions) [1]. For the substation, a user writes three location rows (control
   house, switchgear, transformers), each with its own `BuildingTIV` and its own `FirstFloorHeight`
   [I].
2. *Height.* `FirstFloorHeight` (float, default -999, with a unit field), `GroundElevation`,
   `FloodDefenseHeight`, `BuildingHeight` are standard OED location fields [1]. The OasisLMF code and
   documentation read give no use of `FirstFloorHeight` in the kernel [11]; it is available to a model's
   lookup, which is model-specific code (the keys-service page shows a lookup strategy that derives a
   `buildingheight` from `numberofstoreys`) [6]. The generic mechanism that does reach the kernel is
   `intensity_adjustment`: a lookup strategy `dynamic_model_adjustment` copies an OED column into it
   [6], and `gulmc` subtracts it from the intensity before the intensity bin is chosen, with "an
   intensity below 0" taking "the bin of intensity 0" [7]. It is documented for the dynamic footprint
   (hazard given as return-period cases), so its use with an ordinary flood footprint is not stated in
   the documentation read [I].
3. *Several functions, weights, reporting.* The keys service returns, per location, peril and coverage
   type, an `area_peril_id` and a `vulnerability_id` [6]; the `simple_pivot` strategy example gives
   coverage type 1 and coverage type 3 different vulnerability ids for one location [6]. The
   "blended vulnerability" feature takes an `aggregate_vulnerability_id` and a `weights` file that gives
   each vulnerability id a "count" (population, sum insured or other measure) per area; the damage
   distributions are weighted on the fly [3]. The weights express a mix of building types that is not
   known, not shares of one asset. Outputs are per `summary_id`; the analysis settings name the OED
   fields that define a summary level, for example `LocNumber`, `AccNumber`, `PortNumber` [9][10].
4. *Combination and dependence.* `summarypy` sums losses to each summary id; the standard deviation is
   dropped and the chance of loss is combined as `1 - prod(1 - C_i)` [8]. By default every location gets
   one group id, so "multiple coverages at each location will be damaged with full correlation"; the
   modeller may set `damage_group_fields` to include `coverage_type_id` and make coverages independent
   [5]. Coverage dependency (opt-in, `gulmc`) makes the sampled damage bin of a source coverage choose the
   dependent coverage's damage distribution, for example contents given building [4].
5. *Distinct.* A published open exposure standard with named height fields and coverage types, plus a
   sampled, optional dependence from one coverage's damage to another's.

### 2.2 CLIMADA

1. *Asset with components.* `Exposures` is a GeoDataFrame; required columns are `value` and `geometry`;
   optional `deductible`, `cover`, `category_id`, `region_id`; impact function ids sit in columns named
   `impf_<hazard type>` [12]. `get_impf_column` picks `impf_<haz_type>`, then `if_<haz_type>`, then
   `impf_`, then `if_` [12]. So the id is per row and per hazard type. No parent-child column is defined
   (not stated in the documentation read; read: `climada/entity/exposures/base.py`). To split the
   substation, a user writes three rows at the same point with `value` = share x asset value, plus a
   label column of their own [I]. `Exposures.concat` exists to join exposure sets [12].
2. *Height.* Not stated in the documentation read. Read: `exposures/base.py`, `engine/impact_calc.py`,
   `entity/impact_funcs/base.py`; a search of the package for "first floor" found nothing. The impact
   function is `calc_mdr(inten) = np.interp(inten, intensity, paa) * np.interp(inten, intensity, mdd)`
   [14], so a height offset would be a shifted `intensity` array in a copy of the function (one function
   id per component) [I].
3. *Several functions, reporting.* `ImpactFuncSet` stores functions by hazard type and id [14]; in
   `impact_matrix` one function is applied to "all exposure elements" of a group [13]. Impact is
   computed per row; the event x row matrix is kept only when asked for, and `Impact.impact_at_reg`
   sums columns by a user-supplied label array ("agg_regions"), and works only if the matrix was stored
   [15]. A label such as the asset id would make it a roll-up by asset [I].
4. *Combination and dependence.* The impact of a row is `fraction x mdr x value` [13]; roll-ups are sums
   of columns [15]. A damage-sampling or dependence option between rows was not found in the files read.
5. *Distinct.* A flat, spatial table with one value and one function id per row; the roll-up by
   user label from a stored event x row matrix is the nearest thing to a sum over components.

### 2.3 Hazus (Flood Model; FAST)

1. *Asset with components.* The 7.0 Flood Technical Manual classes utility systems "into components such
   as facilities, control stations, and pipelines" and lists, in Table 9-1, the utility components with
   their analysis capability; "Electric Power Substations" are "Mapping Only Capabilities" [16 s. 2, s. 9].
   The matching manual footnote 21: default damage functions for electric power facilities exist in the
   dialog "however, these damage functions are not enabled, and no results will be produced" [16 p. 9-3].
   The 7.0 Inventory manual repeats "Analysis is not performed for Electric Power Systems but can be
   mapped for reference", with defaults for substations in Table 9-13 (equipment height 0 ft,
   functional depth 4 ft per the lab's data card; the row values were not re-read here) [17]. Section 9.6.2
   of the Flood manual, "Utility System Components with Varied Equipment Height Elevations", says that for
   facilities such as treatment plants "there may be multiple structures with different equipment height
   elevations"; the user may choose one height "that best represents the vulnerability of the overall
   facility", or "enhance the baseline inventory with additional inventory items for each component
   structure" [16]. That is the nearest thing to composite assets in any manual read, and it is the
   one-row-per-component route. The 2.1 manual has the same advice for floor slab elevations
   ("the user is required to select the elevation that best represents the vulnerability of the overall
   facility") [18 s. 7.2.4].
2. *Height.* "The depth of flooding at the Utility System Component location is compared to the height of
   critical equipment components, as indicated in the inventory", and Equation 9-2 gives "27% Damage =
   WDFLT damage function damage at 5.5 ft (8.5 ft depth - 3 ft equipment height)" [16 p. 9-3, 9-4].
   Equation 9-1 is printed as an image and was not read; its note says the equipment height is "rounded
   to the nearest whole number" [16]. Essential facilities: damage is "interpolated from the one-foot
   depths ... based on flood depth at the facility location minus the first flood height above grade"
   [16 s. 8.4.1]. Hazus-MH 2.1 states the same rule for utilities, "(% damage) = damage at (depth of water
   - equipment height)" [18 s. 14.3.2]. A footnote of 7.0 records that default equipment heights "are not
   used consistently across the baseline state inventories" and "Most default values ... are 0" [16 p.
   9-3, note 20].
3. *Several functions, reporting.* Each utility record has one damage function, set by editing the
   `DamageFunction` field of the inventory table [16 s. 9.4.1]; the value is the record's own
   replacement cost, so the user enters money for each component record and not a share [16 s. 9.5,
   Eq. 9-3]. For buildings, FAST takes three functions per row (`BuildingDDF`, `ContentDDF`,
   `InventoryDDF`) with `Cost`, `ContentCost`, `InvCost`, and one `FirstFloorHt` [19]. The 2.1 manual has
   one whole-substation function in Table 7.9 (labels ESSL, ESSM, ESSH; damage in percent at 0 to 10 ft:
   0, 2, 4, 6, 7, 8, 9, 10, 12, 14, 15), with the comment "Control room damaged starting at 0 feet, and
   maximized at 7' depth. Additional damage to cabling and incidental damage to transformers and
   switchgear", and a footnote on the depth heading: "Assumes electrical switch gear is located 3-feet
   above grade" (printed pages 7-20 and 7-21) [18]. So the one curve already contains a component height
   and component remarks, without a share per component. The 2.1 manual also says the Flood Model "is
   essentially examining the components most critical to functionality and loss and ignoring other
   features such as buildings", and that a user who wants buildings included should "create User Defined
   facilities and analyze the structures" [18 s. 14.3.2]. Results are per record [16].
4. *Combination and dependence.* For buildings the total is a sum (Eq. 6-6, quoted in the table) [16].
   For utilities, each record's loss is its own percent damage times its value [16]. No dependence
   between records is stated in the documentation read (read: Flood TM sections 5, 6, 8, 9).
5. *Distinct.* It is the only source read that writes down the rule "depth minus the component's own
   equipment height" for utilities and a recommended way (extra inventory items) to handle structures at
   different heights; but it is also the one that has switched substations off.

### 2.4 OpenQuake engine

1. *Asset with components.* Exposure assets have an `id`, a `taxonomy`, a location, a `number` and a
   set of costs by type: "a structural cost, a nonstructural components cost, a contents cost, and a
   business interruption or downtime cost for each asset" [21]. Cost type `nonstructural` is "the
   replacement cost for the nonstructural components of assets" [21]; the documentation read does not
   subdivide it further (read: `exposure-models-inputs.rst`; a search for "drift" and "acceleration-
   sensitive" found nothing). Tags allow "aggregation or accumulation of risk results ... for each tag"
   [21]; with one asset per component and a shared tag the roll-up to the asset would be possible [I].
   An infrastructure feature describes assets as nodes and edges of a graph, with a binary
   operational/non-operational consequence per component [26]; it is a network, not a part-whole model.
2. *Height.* Not stated in the documentation read: neither the exposure, vulnerability, fragility,
   consequence nor the scenario-risk pages mention a height or elevation of an asset [20]-[23]. The
   "elevation" in the site-model page is the site's, for the hazard calculation [22 note].
3. *Several functions, weights, reporting.* Weighted functions: the taxonomy mapping file takes
   `taxonomy`, `risk_id`, `weight`; "the sums of the weights must be 1 for each exposure taxonomy,
   otherwise the engine will raise an error", and the calculation "will use all three kinds of risk
   functions to compute a single result with a weighted mean algorithm"; the file "works like a risk
   logic tree" [20]. The purpose given is doubt about "the precise composition of the exposure", so these
   weights are mixture probabilities, not value shares of parts [20]. A separate vulnerability file per
   loss type (`structural_`, `nonstructural_`, `contents_`, `business_interruption_vulnerability_file`)
   [22]. Consequence rows carry a `loss_type` and a `peril` [23]. Results are per asset and loss type
   [24], and aggregated by tag [21].
4. *Combination and dependence.* `total_losses = structural+nonstructural+contents` creates a new loss
   type that is the sum, used for aggregate curves and insurance terms [25]. Several perils on one
   asset: exceedance probabilities combined as `1 - prod(1 - p_i)`, consequences by the maximum, and the
   page says these are "modelling assumptions rather than a joint fragility model" [24].
   `asset_correlation` is 0 or 1 and relates "assets that share the same taxonomy" [22].
5. *Distinct.* Weights per taxonomy are a mixture of functions on one asset (a risk logic tree), and the
   multi-peril page states openly how perils on one asset are combined.

### 2.5 Delft-FIAT (briefly)

Chosen because its exposure table has the nearest first-class idea of component columns.

1. *Components.* A geometry file has one feature per object. Curve columns are `fn_<exposure type>_
   <component>` with a matching `max_<exposure type>_<component>`; the page suggests "damage (exposure
   type) in combination with structure or content (components)", and "at least one vulnerability curve
   and related maximum value must be provided per asset" [27]. The value per component is a maximum
   damage amount, so a share of value is entered as that amount.
2. *Height.* `elevation` is required by all flood methods: "The elevation of the object (e.g. the ground
   floor height) relative to the surface. It is subtracted from the water depth at the object" [27]. In
   the code the depth method returns `value - elevation` once per feature [27 `method/flood/depth.py`],
   so all components of a row meet the same depth. Components at different heights need different rows
   [I]. Curves accept negative depths ("for assets that incur damage below the ground floor height") and
   are not extrapolated beyond their ends [27 `vulnerability.qmd`].
3. and 4. *Results, combination.* For each component the code computes the impact from the (shared)
   depth, the component's maximum value and its curve, writes it to a column, and adds it to a total for
   the impact type (`tot += out`) [27 `src/fiat/model/geom_worker.py`]. Output holds "a column per impact
   column (e.g. `damage_structure_<id>`) and the total per impact type" [27]. No dependence option was
   found in the files read.

### 2.6 pelicun and FEMA P-58 (briefly)

Chosen because it is the one open framework read whose asset model is component-based by design.

1. *Components.* The performance model "disaggregates the asset into a hierarchical description of its
   structural and non-structural components and contents": Fragility Groups, Performance Groups (same
   demand type, location, direction), Component Groups ("perfect correlation between their random Damage
   States"), each with a "Component Quantity" that may be a random variable [28]. The framework also
   describes the holistic case: one component "1 ea" for a whole building, as in Hazus [28].
2. *Height.* The demand each component meets is chosen by demand type, location and direction. The
   `DemandOffset` option is an offset of the location index (storeys): the base documentation says it
   lets "components that are sensitive to EDPs of different levels ... be specified as present at the same
   location", for example "desktop computer and suspended ceiling, both at the same story" [28]. It is
   not a length. Flood is supported since release 3.7.1 ("enables flood loss simulation through
   SimCenter's backend"); a test loss function is `flood.comp-Cost` with demand "Peak Inundation Height",
   offset 0 and a loss ratio function [28]. A way to give each component its own flood height: the
   loss-function data have a `Demand-Expression` field, which pelicun parses with `numexpr`; whether it
   may hold a height constant was not tested and is not stated in the documentation read [28].
3. and 4. *Functions, combination, dependence.* One fragility and one consequence function per Fragility
   Group; consequences are cost, time, injuries [28]. `aggregate_losses` sums the loss sample over the
   levels "dv, loss, dmg, loc, dir, uid", and an optional `loss_combination` applies a user-given
   non-additive table to named component pairs (the example is wind plus flood) [28]. Damage and
   loss randomness is "a few high-dimensional random variables", with correlation settable "at any level
   of the hierarchy" [28]. This is the only framework read with modelled dependence between components.
   Its parts are not given as shares of value: costs come from each function's consequence and the
   component quantity [28].

## 3. What this means for the lab's prototype

These points compare the lab's design (`docs/flood/composite-assets-proposal.md`, FA report) with the
sources. They are readings, not statements of the frameworks.

- **Shares and component records.** The one-row-per-component route is what Hazus 7.0 recommends for
  structures at different heights (s. 9.6.2), what FIAT's row design leads to, and what Oasis (location
  rows) and CLIMADA (exposure rows) would need. So the lab's choice is the common one; what none of them
  has is the parent key with a check that the shares sum to 1 and that the parts add back to the asset.
- **Height as depth minus height.** Hazus (Eq. 9-2, 5.5 ft = 8.5 ft - 3 ft) and FIAT (`value - elevation`)
  both define it this way, as the lab's sensitivity rule does by analogy with Hazus Eq. 9-1. The lab's
  `docs/flood/data-cards/hazus-flood-functions.md` already notes that Equation 9-1 itself is an image.
- **A whole-substation curve already holds a height.** Hazus-MH 2.1 Table 7.9's footnote ("switch gear is
  located 3-feet above grade") means that applying a further shift to a per-component curve built from
  it would count that height twice. This is a reading of [18], not something the manual says.
- **Weights are not shares.** OpenQuake's taxonomy weights and Oasis's blended-vulnerability weights are
  mixtures over which function applies to the same asset. They should not be mistaken for the value
  shares of the brief.
- **Dependence.** Only pelicun (and Oasis for coverages of one location) models dependence between
  parts of one asset; the lab's design adds components of each synthetic year, so the same sum with
  shared events as the other flood tools.

## 4. Sources

Repository files were read from shallow clones made on 2026-12-01; the commit is given with each
repository. File paths are relative to the repository root.

1. OED field specification. https://github.com/OasisLMF/ODS_OpenExposureData, `OpenExposureData/OEDInputFields.csv` (rows `Loc`: `LocNumber`, `LocGroup`, `IsPrimary`, `BuildingID`, `NumberOfBuildings`, `BuildingTIV`, `OtherTIV`, `ContentsTIV`, `BITIV`, `FirstFloorHeight`, `GroundElevation`, `FloodDefenseHeight`, `BuildingHeight`, `VulnerabilitySetID`, `BuildingFloodVuln`), commit 07fc27a (2026-09-08); `Changelog.rst` (newest entry v4.0.0).
2. Same repository, `OpenExposureData/CoverageValues.csv` (coverage ids 1 to 16).
3. OasisLMF, `docs/source/explanation/disaggregation.rst`, https://github.com/OasisLMF/OasisLMF, commit 66d4d55 (2026-11-26), `oasislmf/__init__.py` version 2.5.10: sections "Blended vulnerability" and "Number of buildings disaggregation".
4. OasisLMF, `docs/source/explanation/coverage-dependency.rst`, same commit.
5. OasisLMF, `docs/source/explanation/correlation.rst` (group id, `damage_group_fields`), same commit.
6. OasisLMF, `docs/source/explanation/keys-service.rst` (return JSON specification; strategies `simple_pivot`, `dynamic_model_adjustment`; the `storey_nb_to_height` example), same commit.
7. OasisLMF, `docs/source/explanation/dynamic-footprint.rst` (`intensity_adjustment` subtracted before the intensity bin), same commit.
8. OasisLMF, `docs/source/reference/kernel/CoreComponents.md` (`summarypy`: "losses are summed to each `summary_id`"; `gulmc` allocation rules), same commit.
9. OasisLMF, `docs/source/reference/outputs/results.rst` (output names by perspective and summary level), same commit.
10. OasisLMF, `tests/model_execution/input_json_settings/il_only_no_ord_leccalc_output_3.json` (an analysis-settings example with `oed_fields` per summary level). A test file, not documentation; the documentation page that defines `oed_fields` was not found in `docs/source`.
11. OasisLMF, search of `oasislmf/`, `docs/` and `tests/` for "firstfloor" and "first_floor", same commit: one hit, `tests/utils/test_data.py`. A negative result of this note's own search.
12. CLIMADA, `climada/entity/exposures/base.py` (`vars_oblig`, `vars_opt`, `get_impf_column`, `concat`), https://github.com/CLIMADA-project/climada_python, commit cc0b215 (2026-11-06), `climada/_version.py` 6.2.0.
13. CLIMADA, `climada/engine/impact_calc.py` (`impact_matrix`).
14. CLIMADA, `climada/entity/impact_funcs/base.py` (`calc_mdr`), `climada/entity/impact_funcs/impact_func_set.py` (functions stored by hazard type and id).
15. CLIMADA, `climada/engine/impact.py` (`Impact.impact_at_reg`).
16. FEMA, Hazus Flood Model Technical Manual, Hazus 7.0, June 2025, https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-fltm_06272025_0.pdf: s. 2 (components), s. 6.2.3 (Eq. 6-6), s. 8.4.1 (essential facilities), s. 9 (Table 9-1, s. 9.4.1, Eq. 9-1 to 9-3, notes 20 to 24, s. 9.6.2), printed pages 8-1 to 8-2 and 9-1 to 9-6.
17. FEMA, Hazus Inventory Technical Manual, Hazus 7.0, June 2025, https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-invtm_06272025_1.pdf: s. 9, text before Table 9-13, printed page 9-16. The table's rows were not re-read in this note.
18. FEMA, Hazus-MH Flood Model Technical Manual 2.1 (PDF metadata September 2011), https://www.fema.gov/sites/default/files/2020-09/fema_hazus_flood-model_technical-manual_2.1.pdf: s. 7.2.4 (p. 7-10), Table 7.9 (pp. 7-20 to 7-21, with the footnote on switchgear), s. 14.3.2 (pp. 14-42 to 14-43).
19. FEMA FAST, https://github.com/nhrap-hazus/FAST, commit 8e285a9 (2022-03-29): `README.md`, `Help/FASTBuildingData.pdf`, `Help/FASTDamageFunctions.pdf`, `UDF/*.csv` headers. The calculation code is in the HazPy package and was not read.
20. OpenQuake engine, `doc/user-guide/inputs/taxonomy-mapping-inputs.rst`, https://github.com/gem/oq-engine, commit eccd103 (2026-12-01), `master`, the 3.27 development line.
21. OpenQuake, `doc/user-guide/inputs/exposure-models-inputs.rst` (cost types, tags), same commit.
22. OpenQuake, `doc/user-guide/configuration-file/scenario-risk-config.rst` (per-loss-type vulnerability files, `asset_correlation`), and `doc/user-guide/inputs/site-model-inputs.rst` (site elevation), same commit.
23. OpenQuake, `doc/user-guide/inputs/consequence-models-inputs.rst` (`loss_type`, `peril`), same commit.
24. OpenQuake, `doc/user-guide/workflows/multi-peril-risk.rst` (combination across perils), same commit.
25. OpenQuake, `doc/user-guide/configuration-file/reinsurance-config.rst` and `doc/release-notes/whats-new-3.15.md` (`total_losses`), same commit.
26. OpenQuake, `doc/user-guide/inputs/infrastructure-inputs.rst`, same commit.
27. Delft-FIAT, https://github.com/Deltares/Delft-FIAT, commit c0e8801 (2026-11-26), `src/fiat/version.py` "1.0.0.dev": `docs/user_guide/data/exposure/geometry.qmd`, `docs/user_guide/data/vulnerability.qmd`, `docs/user_guide/settings/optional.qmd`, `src/fiat/model/geom_worker.py`, `src/fiat/method/flood/depth.py`.
28. pelicun, https://github.com/NHERI-SimCenter/pelicun, commit 6708a3b (2026-10-21): `doc/source/user_guide/pelicun_framework.rst`, `pelicun/base.py` (option `demand_offset`), `pelicun/settings/default_config.json`, `pelicun/model/demand_model.py` (required demand type), `pelicun/model/loss_model.py` (`aggregate_losses`), `pelicun/tests/basic/data/model/test_LossModel/loss_function_flood.csv`, `doc/source/release_notes/v3.7.1.rst`, `v3.9.0.rst` (April 20, 2026).

Not verified or not found, by question:

- Oasis: how any particular model uses `FirstFloorHeight` (model-specific; no model's lookup read); the documentation page for `oed_fields` in analysis settings (only a test file found); the licence file was not re-read.
- CLIMADA: any dependence option between rows; any height field (none found in the files read).
- Hazus: the formula of Equation 9-1 (image in the PDF); the software's damage-function tables (the lab's data card says they live only in the application); dependence between records; the Table 9-13 rows were not re-read here.
- OpenQuake: the 3.26.2 release was not re-read (master read); no height or component-part feature found.
- FIAT and pelicun: licences not checked; pelicun's `Demand-Expression` for a height constant not tested; FIAT dependence option not found.
- Other open frameworks with a component model that were not read: none searched beyond the two added here.
