# Background: how other systems treat an asset made of components

Background document for the composite-asset design (`composite-assets.md`) · 2 December 2026 · draft
for the repository owner's review; not sent to, or discussed with, the maintainers of crc-sdk or
crc-framework.

## 1. Purpose and how to read it

**Notice.** This document was compiled from AI-generated research: two deep-research reports, one
written by Claude and one by Gemini, and research notes written by AI agents in this repository. The
research is web-sourced and has not been verified against running code, except where a source says it
was. Statements about commercial systems come from product pages, brochures and articles, not from
documentation of their calculations. This document is background for the design. Any statement that a
design decision rests on should be checked against its cited source first.

The question it covers is how other frameworks, models and data standards handle an *asset made of
components*. In this document a *composite asset* is a parent asset with parts (components). Each part
may carry a share of the asset's value, may sit at its own height, or may have its own *damage
function* (a curve that gives the fraction of a part's value lost at a given hazard intensity, such as a
depth of water). The losses of the parts are combined back into a loss of the asset. The document
describes the paths other systems take; it does not argue for one of them. How the design uses this
background is in `composite-assets.md`, sections 4 and 6, and in `placement-alternatives.md`.

The three research documents behind it are:

- A research note written in this repository on 1 December 2026, with a correction added on
  2 December 2026. It was read from the frameworks' own repository files (documentation source and
  code, cloned on 1 December 2026) and from FEMA manuals in PDF form. Nothing was run. It covers Oasis
  LMF with OED, CLIMADA, Hazus flood and FAST, the OpenQuake engine, Delft-FIAT and pelicun.
- A Claude deep-research report of 2 December 2026, which read the design proposal and cites 67
  sources, many of them product pages and secondary copies.
- A Gemini deep-research report (date not stated in the report). It could not open the design
  proposal and is a general survey. Some of its sources are secondary copies: a document-sharing site,
  a video and a preprint site.

**Evidence grades.** Every system entry and every row of the comparison table carries one or more of
these grades. They describe how the statement was obtained, not how much it is worth.

| Grade | Meaning |
|---|---|
| code | Read in the system's source code or repository files at a named commit. |
| doc | Read in the system's own documentation or manual (primary source), not checked against code. |
| product | Read on a product page, press release, brochure, blog or article by the vendor or a third party. |
| secondary | Read in a copy or summary hosted by someone other than the author (a document-sharing site, a research-sharing site, an aggregator, a search snippet), or cited from another paper. |

**Versions read**, where the sources give them: OasisLMF 2.5.10 (commit 66d4d55, 26 November 2026) and
the OED standard repository (commit 07fc27a, 8 September 2026, changelog newest entry v4.0.0);
CLIMADA 6.2.0 (commit cc0b215, 6 November 2026); Hazus Flood Model and Inventory Technical Manuals 7.0
(June 2025), Hazus Flood Model Technical Manual 6.1 (July 2024), Hazus Inventory Technical Manual 4.2
Service Pack 3 (February 2021), Hazus-MH 2.1 Flood Technical Manual (September 2011), FAST (commit
8e285a9, 29 March 2022); Hazus Earthquake Model Technical Manuals 5.1 (July 2022) and 6.1 (July 2024);
the OpenQuake engine `master` branch (commit eccd103, 1 December 2026, the 3.27 development line);
Delft-FIAT `main` (commit c0e8801, 26 November 2026, version "1.0.0.dev"); pelicun (commit 6708a3b,
21 October 2026, release notes up to 3.9.0 of April 20, 2026) and the Damage and Loss Model Library
(DLML) 3.1; ATC-138-3 (September 2021); SYNER-G reports (2013); INSYDE (2016) and INSYDE-content
(2025). For the commercial systems no versions are given beyond the dates of the pages and exposure
format versions named in their entries.

"Not found in the sources read" in this document means that the sources did not mention it. That is
weaker than "absent": a system may have the feature in a part nobody read.

## 2. The patterns

Across the sources, systems take one or more of the paths below. A system can take several paths at
once; Hazus, for example, takes different paths for flood and for earthquake.

**2.1 Parent and components in the model's own library.** The model holds, for each type of facility,
a fixed list of subcomponents with their damage functions and, sometimes, their fractions of value. The
user's inventory holds only the facility. *Systems:* Hazus earthquake utility facilities (subcomponent
fractions of value and Boolean fault trees) [31][32]; SYNER-G (substation macro- and micro-components)
[61]; XDI archetypes ("a graph of elements") [83]. *Gives:* defaults for a type of asset without asking
the user for parts. *Leaves out:* parts of one particular asset; the user cannot change the list or the
shares, and the sources read show no user-facing check that shares sum to one.

**2.2 Parent and components in the user's exposure.** The user's input names the asset and its parts,
with quantities or values. *Systems:* Verisk (AIR) industrial facilities, where users may specify "the
actual component and subcomponent values for each facility" [78]; pelicun and FEMA P-58, whose asset
model is "a hierarchical description of its structural and non-structural components and contents"
[46]; ATC-138, built on FEMA P-58 [55]; Delft-FIAT in part, where one exposure row holds several pairs
of damage curve and maximum value but one height [45]. *Gives:* parts of a particular asset, with
results per part. *Leaves out:* in pelicun the part's location is a storey index, not a height; in
Delft-FIAT all parts of a row meet the same depth; whether Verisk checks component values against the
facility's total value was not found.

**2.3 One record per component, with a link made by the user.** Each part is an ordinary exposure
record; the user ties records together with a label of their own and sums the results. *Systems:*
Hazus flood, whose 7.0 manual tells users to "enhance the baseline inventory with additional inventory
items for each component structure" [25]; Oasis LMF with OED through optional text fields such as
`LocGroup` or `BuildingID` [1]; CLIMADA by summing a stored event-by-row matrix over a user label [23];
the OpenQuake engine by tags [38]; IN-CORE, whose electric power facilities are single records [59].
*Gives:* works in every framework read without new features. *Leaves out:* the framework does not know
the records belong together, so nothing checks that the parts add back to the asset.

**2.4 A curve blended from components when the curve is built.** The component curves are combined
into one whole-asset curve before any user sees it. *Systems:* Moody's RMS industrial facilities model,
whose component functions are "weighted according to their relative values to arrive at overall
building and contents vulnerability functions for each facility type" [73]; the Hazus flood
whole-substation curve, whose notes describe a control room damaged from 0 ft and switchgear 3 ft above
grade [27][30]. *Gives:* one curve, easy to use with any engine. *Leaves out:* a measure on one part
(raising one piece of equipment) cannot be expressed by changing the blended curve, and losses per part
are not reported.

**2.5 Secondary modifiers or curve selection on a whole-asset curve.** An attribute of the asset
(anchorage, bracing, roof type, glass build, retrofit) selects or adjusts a whole-asset curve.
*Systems:* Moody's RMS secondary modifiers, including a mechanical and electrical equipment modifier for
braced and unbraced equipment [76][77]; Verisk exposure fields such as anchorage [80]; IN-CORE's
alternative fragility keys for retrofit and non-retrofit [60]; Hazus earthquake anchored and unanchored
classes [32]; solar hail work, where glass build and stow angle change breakage probability [88][89].
*Gives:* a cheap way to express mitigation that insurers already use. *Leaves out:* per-part results
and a change to one part only.

**2.6 Coverage types.** An asset's value is split into kinds of value (building, other structures,
contents, business interruption), each with its own damage function. *Systems:* OED, with
`BuildingTIV`, `OtherTIV`, `ContentsTIV` and `BITIV` [1][2]; the OpenQuake engine, with structural,
nonstructural, contents and business-interruption costs [38]; the Global Exposure Model (GEM), with
structural, nonstructural and contents replacement costs [44]; Hazus and FAST, with building, contents
and inventory functions [28], and the Hazus building model, which the Gemini report describes as split
into structural systems, nonstructural systems and contents or inventory [36]; OS-Climate physrisk, with physical value and annual revenue on one asset
[67]. *Gives:* a mapping to insurance terms. *Leaves out:* these are kinds of value, not physical parts;
they do not stand at different heights.

**2.7 A count of identical parts.** A record says how many identical units it holds. *Systems:* OED's
`NumberOfBuildings` with `IsAggregate` [3][12]; the GEM building count [44]; the OpenQuake asset
`number` [38]. *Gives:* a weak parent (one risk with n buildings). *Leaves out:* parts with their own
curves or values.

**2.8 Spatial disaggregation of lines and polygons.** An extended asset is split into points, the
hazard is read at each point and the impacts are summed back to the asset. *Systems:* CLIMADA [24];
RA2CE for the direct damage of network links [65]. *Gives:* a parent for assets spread over space.
*Leaves out:* parts at one place with different heights or curves; it is a different kind of parent.

**2.9 Networks and graphs.** Assets are nodes and edges of a graph; loss of connection is computed
from the topology. *Systems:* Deltares RA2CE [64][65]; the OpenQuake infrastructure feature, with a
binary operational or non-operational consequence per component [43]; IN-CORE network analyses [60];
SYNER-G, with a power-flow calculation after damage [61]. *Gives:* indirect loss and loss of service.
*Leaves out:* value shares of parts of one asset.

**2.10 Function and fault trees.** Component damage is combined by logic (OR, AND, series systems) into
the state or the functionality of the whole, separately from monetary loss. *Systems:* Hazus earthquake
utility facilities [31][32]; ATC-138 [55]; SYNER-G [61]; XDI, where damage probability "cascades up to
dependent elements" [83]. *Gives:* which part takes the asset out of service, and recovery time.
*Leaves out:* monetary loss as a sum, which these systems handle separately or not at all.

**2.11 Data models.** Standards that describe the parts of an asset without values or damage
functions. *Systems:* IEC 61970 (the Common Information Model, CIM), with substation, voltage level, bay
and equipment containment [90][91][92]; IEC 61850 station, bay and process levels [93][94]; the GED4ALL
taxonomy, with component type and anchorage attributes but no containment [95][96]. *Gives:* component
identifiers and nesting. *Leaves out:* values and vulnerability.

**Not a composite: mixtures over alternative functions.** Two systems carry "weights" on several damage
functions for one asset. In the OpenQuake engine a taxonomy may map to several functions whose weights
must sum to 1, combined into "a single result with a weighted mean algorithm" [37]. In Oasis, "blended
vulnerability" weights functions by counts per area for an attribute that is not known [3]. In both the
weights express doubt about which function applies to the whole asset, not shares of value of its
parts.

## 3. Systems

Each entry gives the path taken; the parent-component link; how value is apportioned; any
per-component hazard modifier; how components combine; how mitigation is expressed; the evidence grade;
and the source numbers of section 9.

### 3.1 Open-source and public models

**Oasis LMF with OED.** *Path:* coverage types (2.6), one record per component (2.3), a count of
identical parts (2.7). *Link:* no parent asset with parts. A location row holds four coverage values;
`LocGroup`, `IsPrimary` and `BuildingID` are optional location fields, and the documentation read does
not say that Oasis builds a parent-child structure from them [1]. With `NumberOfBuildings = n` the
kernel splits a location "equally" into n buildings [3]; with `IsAggregate = 0` all buildings of the
location get one `risk_id` and are documented as a "single risk site/campus with n buildings", while
`IsAggregate = 1` makes each building its own risk [12]. A word search of the OED field list for
"component" found no field for parts of an asset [1]. The Gemini report quotes the Oasis financial
module documentation as saying that an "interest" can denote "an area aggregate, an individual
property, or component buildings and structures" [16]. *Value:* by coverage; equal split for counted
buildings. *Modifier:* OED has `FirstFloorHeight` ("Height of the lowest floor ... with respect to local
ground elevation"), `GroundElevation`, `FloodDefenseHeight` and `BuildingHeight` [1]; the OasisLMF code
and kernel documentation read do not use `FirstFloorHeight` (one hit, in a test file) [10], so a model
may read it only in its own lookup [6]. A per-item `intensity_adjustment` is subtracted from the
intensity before the intensity bin is chosen, documented for the dynamic footprint [6][7]. *Combine:*
losses are summed to a chosen summary level [8][9]; coverages at a location are by default "damaged
with full correlation", which a modeller can change [5]; an optional coverage dependency lets the
sampled damage of one coverage choose the damage distribution of another [4]. OED also has a
`CorrelationGroup` field across locations [17]. *Mitigation:* exposure fields read by a model.
*Grade:* code and doc (OasisLMF and OED repositories); doc (issue and pull-request text).
*Sources:* [1]–[17].

**CLIMADA.** *Path:* one record per component (2.3); spatial disaggregation (2.8). *Link:* none; one
row per exposure point with `value`, `geometry` and one impact-function id per hazard type [20].
`Impact.impact_at_reg` sums a stored event-by-row matrix by a user-supplied label [23]. For lines and
polygons, `exp_geom_to_pnt` turns a geometry into points with a back-reference to the parent, divides
the parent's value across the points (`DIV`) or replicates it (`FIX`), and sums point impacts back
[24]. *Value:* per row. *Modifier:* not found in the sources read (no first-floor or elevation field in
the files read) [20][21][22]. *Combine:* sum; impact of a row is fraction × mean damage ratio × value,
with no damage sampling in `impact_matrix` [21][23]. *Mitigation:* not stated in the sources. *Grade:*
code (version 6.2.0); doc (tutorial). *Sources:* [20]–[24].

**Hazus flood (with FAST).** *Path:* one record per component (2.3); a curve blended from components
(2.4); coverage types for buildings (2.6). *Link:* utility "components" are inventory records. For
plants with structures at different heights, section 9.6.2 of the 7.0 manual says the user may choose
one height "that best represents the vulnerability of the overall facility", or "enhance the baseline
inventory with additional inventory items for each component structure" [25]. *Value:* each record's
own replacement cost [25]. *Modifier:* damage is read at "depth of water - equipment height"; the 7.0
manual's Equation 9-2 gives "27% Damage = WDFLT damage function damage at 5.5 ft (8.5 ft depth - 3 ft
equipment height)" [25][27]. Equation 9-1 is printed as an image and was not read [25]. *Combine:* one
function per record; for buildings, a sum of building, contents, inventory and other losses (Equation
6-6) [25]; FAST takes three functions per row and one `FirstFloorHt` [28]. *Substations:* in Hazus 7.0
electric power substations have "Mapping Only Capabilities"; their default damage functions "are not
enabled, and no results will be produced" [25][26]. The 2.1 manual's whole-substation curve and the 4.2
inventory defaults are described in section 6. *Mitigation:* edit the record's height or function.
*Grade:* doc (FEMA manuals); code headers only for FAST (its calculation code was not read). *Sources:*
[25]–[30].

**Hazus earthquake, utility facilities.** *Path:* parent and components in the model's library (2.1);
function and fault trees (2.10). *Link:* inside the library, from facility to subcomponents; not in the
user's inventory. Facility fragility is "based on the probabilistic combination of subcomponent damage
functions using Boolean expressions" [32]. *Value:* the 6.1 table of contents lists "Appendix C:
Transportation and Utility System Subcomponent Information (Damage Ratios & Fraction of Value)" [31]; a
secondary copy of the 5.1 table gives transformers 68%, circuit breakers 26% and disconnect switches 3%
of substation value, with damage ratios per damage state (for breakers 0.17, 0.33, 0.67, 1.00) [32].
*Modifier:* anchored or unanchored class (curve selection) [32]. *Combine:* substation damage states
are fractions of subcomponents failed, OR-combined with the building's state: slight at 5% of
disconnect switches or 5% of circuit breakers or building slight; moderate at 40% of switches, breakers
or current transformers or building moderate; complete when all of a class have failed or the building
is complete [32]. The Claude report's definition of the extensive state was recalled by its subagent
and not seen in an excerpt, so it is not repeated here. Restoration per damage state is a normal
distribution with means of 1, 3, 7 and 30 days (standard deviations 0.5, 1.5, 3.5 and 15) [33][34][35],
and a table gives percent functional at 1, 3, 7, 30 and 90 days [32]. *Mitigation:* switch to the
anchored class. *Grade:* doc (table of contents of 6.1); secondary (5.1 tables via a document-sharing
site; restoration figures via later papers). *Sources:* [31]–[35].

**OpenQuake engine and the Global Exposure Model.** *Path:* coverage types (2.6); count of identical
parts (2.7); one record per component by tags (2.3); networks (2.9). *Link:* none for parts; tags allow
aggregation of results per tag [38]. An infrastructure feature describes assets as nodes and edges of a
graph [43]. *Value:* up to four cost types per asset [38]; in GEM, structural, nonstructural and
contents replacement costs roll up into building and total replacement costs, with a building count per
row [44]. *Modifier:* not found in the sources read; the only elevation is the site's, for the hazard
calculation [37]–[40]. *Combine:* `total_losses` sums loss types [42]; for several perils on one asset,
exceedance probabilities are combined as `1 - prod(1 - p_i)` and consequences by the maximum, which the
page calls "modelling assumptions rather than a joint fragility model" [41]; `asset_correlation` is 0
or 1 between "assets that share the same taxonomy" [39]. Taxonomy weights are mixtures, not shares
(section 2, last paragraph) [37]. *Mitigation:* not stated in the sources. *Grade:* doc (documentation
source in the repository); doc (GEM pages). *Sources:* [37]–[44].

**Delft-FIAT.** *Path:* parent and components in the user's exposure, in part (2.2). *Link:* one
feature holds several `fn_<type>_<component>` and `max_<type>_<component>` column pairs, "such as ...
structure or content (components)" [45]. *Value:* a maximum damage amount per component [45].
*Modifier:* one `elevation` per row, "subtracted from the water depth at the object"; the code returns
`value - elevation` once per feature, so every component of a row meets the same depth [45]. Curves
accept negative depths and are not extrapolated beyond their ends [45]. *Combine:* plain sum
(`tot += out`), with a column per component and a total [45]. Dependence: not found. *Mitigation:* not
stated in the sources. *Grade:* code and doc. *Sources:* [45].

**pelicun, FEMA P-58 and the Damage and Loss Model Library.** *Path:* parent and components in the
user's exposure (2.2). *Link:* Fragility Groups, Performance Groups and Component Groups, each with a
component quantity that may be random; a whole building can also be one component "1 ea", as in Hazus
[46]. *Value:* quantity × unit consequence; no shares [46]. *Modifier:* `DemandOffset` is an offset of
the storey index, not a length; flood is supported since release 3.7.1, with a test loss function on
"Peak Inundation Height" at offset 0; whether `Demand-Expression` can subtract a height was not tested
[46]. *Combine:* Monte Carlo over damage states; losses summed over levels in `aggregate_losses`, with
an optional non-additive `loss_combination` for named pairs such as wind and flood [46]. Damage states
within a Component Group are perfectly correlated, and other correlations can be set "at any level of
the hierarchy" [46]; the Gemini report adds cascading damage between components at the same location,
the mixing of fragility-based and direct vulnerability models, and an aggregation control across damage
states [50][51]. A FEMA P-58 assessment is cited at 2,000–10,000 Monte Carlo realizations per intensity
[53]. DLML 3.1 holds the component models, including Hazus seismic network models and Hazus flood
building models, as a versioned library separate from the engine [47][48]. *Mitigation:* swap a
component. *Grade:* code and doc (pelicun repository); doc (DLML pages, PyPI); product (a course deck).
*Sources:* [46]–[53].

**ATC-138.** *Path:* function and fault trees (2.10) on top of 2.2. *Link:* building, tenant units,
systems, components [55]. *Value:* from FEMA P-58 [55]. *Combine:* function is derived from component
damage through fault trees per building system, with impeding factors and a repair-scheduling
algorithm; recovery is assessed per tenant unit; the component library carries "component-specific
functional consequence and repair information" separate from the damage fragilities [54][55].
*Mitigation:* component attributes. *Grade:* doc. *Sources:* [54][55].

**INSYDE.** *Path:* parent and components in the model (2.1), for buildings. *Link:* building damage is
the sum of component damages (structure, finishing, windows and doors, building systems) [56].
*Value:* absolute costs from reference price lists, not shares [56]. *Modifier:* each component
function is driven by water depth and building parameters; the component's height relative to the
depth is implicit in each function [56]. *Combine:* additive sum, with probabilistic damage mechanisms;
validated on an Italian flood [56][57]. INSYDE-content (2025) does the same for household contents
[58]. *Mitigation:* parameter change. *Grade:* doc (journal articles and preprint); secondary (one copy
on a research-sharing site). *Sources:* [56]–[58].

**IN-CORE (pyincore).** *Path:* one record per component (2.3); secondary modifiers (2.5); networks
(2.9). *Link:* none found; electric power facilities are single records mapped through a mapping set
to a fragility set [59][60]. *Value:* not found in the sources read. *Combine:* fragility to damage
state, then Monte Carlo failure probability and restoration curves by facility class [59][60].
*Mitigation:* an alternative fragility key (for example retrofit or non-retrofit). Curves and mappings
are held in a separate service (DFR3). *Grade:* doc. *Sources:* [59][60].

**SYNER-G.** *Path:* parent and components in the library (2.1); function (2.10); networks (2.9).
*Link:* grid (EPN01), substations (EPN03), substation macro-components (EPN05–09) and micro-components
(EPN10–EPN20/23, for example circuit breaker, lightning arrester, disconnect switch), with eleven
micro-component fragilities [61]. *Value:* none; the purpose is function, not loss. *Combine:*
substations are "series systems of several micro-components"; damage states are assigned to all
components before a power-flow calculation [62][63]. *Mitigation:* not found. *Grade:* doc (JRC
report); secondary (two reports on a research-sharing site). *Sources:* [61]–[63].

**Deltares RA2CE.** *Path:* networks (2.9); spatial disaggregation for links (2.8). *Link:* object,
link or segment, connection, network and system levels, built on NetworkX and OSMnx [64][65].
*Value:* not stated in the sources. *Combine:* segments intersected with hazard maps give direct damage
(expected annual damage); graph analyses give indirect losses (expected annual losses), for single-link
and multi-link failures and origin-destination rerouting [65]. Applied to road networks, areas with
modest direct repair costs can still have severe indirect disruption [66]. *Mitigation:* not stated in
the sources. *Grade:* doc and product. *Sources:* [64]–[66].

**OS-Climate physrisk.** *Path:* coverage types (2.6). *Link:* none for parts. Physrisk deprecated a
separate `IndustrialActivity` class and computes physical damage (fraction of total insurable value) and
revenue disruption (fraction of annual revenue) on one `Asset` model, with asset subtypes aligned to OED
and NACE and a hierarchical type string [67][68]. Its methodology notes that dependencies between
assets, such as a factory relying on an external power-generation asset, are real but often lack data
[70]. It keeps a separate, more compute-intensive path for event-based models [69]. *Value, modifier,
mitigation:* not stated in the sources. *Grade:* doc. *Sources:* [67]–[70].

**RiskScape.** The Gemini report says only that RiskScape (NIWA and GNS Science) translates hazard
exposure into asset and human consequences and that "public summaries do not detail their internal
composite-asset schemas" [71][72]. Nothing else is stated in the sources; the Claude report lists it as
not read. *Grade:* secondary (aggregator pages). *Sources:* [71][72].

### 3.2 Proprietary models

**Moody's RMS industrial facilities model.** *Path:* a curve blended from components (2.4); secondary
modifiers (2.5); coverage types (2.6). *Link:* at curve-build time. RMS describes a "systems-reliability
approach": separate building and contents functions for every critical component, "weighted according
to their relative values to arrive at overall building and contents vulnerability functions for each
facility type" [73][74]. *Value:* value percentages of structure, mechanical and electrical equipment,
and stock [73]. *Modifier:* secondary modifiers; in the earthquake models a mechanical and electrical
equipment modifier distinguishes braced and unbraced equipment [76]. For renewables, one modifier (IFM
structure condition) moved modelled average annual loss from −41% to +83% [75]. *Combine:* value-weighted
sum of component curves; business interruption considers component failure modes and is calibrated on
paid claims [77]. *Mitigation:* secondary modifiers. *Grade:* product (vendor pages and blog);
secondary (brochure on a document-sharing site; a third-party page on modifiers). *Sources:* [73]–[77].

**Verisk (AIR) industrial facilities, Touchstone and CEDE.** *Path:* parent and components in the
user's exposure (2.2); secondary modifiers (2.5). *Link:* AIR determines "the overall damageability of
various kinds of industrial facilities based on the damageability of the assets that comprise the
facility" and offers "specifying the actual component and subcomponent values for each facility"; it
uses default component distributions by facility type when data are missing [78]. Touchstone's
400-series industrial facility occupancy codes list typical components per facility type [81].
*Value:* default distributions, or user-supplied component values [78]. Whether component values are
checked against the facility's total value was not found. *Modifier:* the Foundation Connection field
doubles as an equipment anchorage flag for industrial facilities; a "floor of interest" field lets
replacement values describe one floor (basement = −1 for some flood models) [79][80]. *Combine:*
component-based; business interruption uses "the interconnectivity between components in a variety of
product chains" [78]. *Mitigation:* exposure fields; the CEDE 7.0 `tLocFeature` table stores a
site-level `CustomFloodStandardOfProtection` that overrides the model's protection level [82].
*Grade:* product (press release, articles); doc (exposure-format field pages). Field names for
industrial component values were not read. *Sources:* [78]–[82].

**XDI (Climate Risk Engines).** *Path:* parent and components in the library (2.1); function (2.10);
graphs (2.9). *Link:* an archetype "uses a graph of elements to represent real building components";
analysis uses "per-hazard damage thresholds - such as wind speeds based on building codes or floor
height above ground"; elements are made of materials whose coefficients change damage probability;
"each element's damage probability is calculated individually, and then damage probability cascades up
to dependent elements" [83]. XDI reports damage and failure probability, and treats heat as "failure
only" [84][85][86]. The Claude report states that XDI has more than 130 archetypes by its FAQ and over
140 asset types by its technology page, and that users may supply asset-specific specifications,
without a source number for these counts; it cites a third-party review page for the point that the
public material is conceptual and publishes no element functions, value splits or combination formulas
[87]. *Value:* not published.
*Modifier:* per-hazard thresholds such as floor height [83]. *Combine:* cascade to dependent elements;
no formula published. *Mitigation:* modify element materials or design specifications [84][85][86].
*Grade:* secondary (the key page read through a search snippet only, because the site blocks automated
fetching; a third-party review site); product (decks and reports). *Sources:* [83]–[87].

**kWh Analytics and related solar hail work (VDE Americas, RETC, GroundWork Renewables).** *Path:*
secondary modifiers and curve selection (2.5). *Link:* plant to modules; the model is module-centred.
*Value:* no plant-level split between modules, trackers, inverters and substation was found.
*Modifier:* breakage probability depends on glass thickness and build, tempering and stow angle. A
traditional elastic model gives a 2 mm glass module "approximately a 36% chance of breakage at ~3in
(7.5cm) hail under 40mph winds when stowing at 75°"; including inelasticity raises this to about 84%,
and the 2025 assessment reports "an increase in the probability of module breakage of up to 48% for
7.5cm (~3") hail" [88]. RETC found modules with 3.2 mm tempered front glass over a polymer backsheet
about twice as resilient to impact as dual-glass modules with 2.0 mm heat-strengthened glass, and
3.2 mm front with 2 mm rear builds sustained up to 1.7× higher impact energy [88]. VDE reports three
sites in 52° hail stow with 2.0/2.0 mm dual glass surviving radar-estimated 40–100 mm hail with no or
minor damage [88]. Wind direction can differ across a large plant [89]. *Combine:* breakage
probability; plant average annual loss and probable maximum loss. *Mitigation:* stow, glass choice.
*Grade:* product (vendor newsroom and blog). *Sources:* [88][89].

### 3.3 Standards and data models

**IEC 61970 (CIM).** *Path:* data model (2.11). *Link:* `EquipmentContainer` has subclasses
Substation, VoltageLevel, Bay, Line and Plant; a Bay "is contained within a specific VoltageLevel, which
in turn is contained within a Substation" [90]. The ENTSO-E CGMES quality rules constrain container
types, and the UK long-term development statement guideline states that only power transformers are
directly contained in a substation [91][92]. Containment is for naming, not connectivity [91].
*Value, modifier, combination:* none in the classes read; no published join of CIM containment to
vulnerability functions was found. *Grade:* doc. *Sources:* [90]–[92].

**IEC 61850.** *Path:* data model (2.11). Defines station, bay and process levels in the Substation
Configuration Language; useful for protection and control dependencies, not for value [93][94].
*Grade:* secondary (a patent and a preprint). *Sources:* [93][94].

**GED4ALL.** *Path:* data model (2.11). A multi-hazard exposure taxonomy that classifies infrastructure
using SYNER-G and Hazus classes, with attributes such as component type and anchorage; the database is
relational, with one taxonomy string per asset; no containment relation between components was found
[95][96]. *Grade:* doc. *Sources:* [95][96].

OED, the exposure standard of Oasis LMF, is described with Oasis in section 3.1.

## 4. Side by side

"nf" means not found in the sources read, which is weaker than "absent". Grades are those of section 1.

| System | Path | Parent-component link | Value apportionment | Per-component hazard modifier | Combination | Mitigation | Grade | Sources |
|---|---|---|---|---|---|---|---|---|
| Oasis LMF + OED | 2.3, 2.6, 2.7 | Weak: n identical buildings as one risk | Coverage values; equal split by count | `FirstFloorHeight` per location (model-read); `intensity_adjustment` | Sum to summary level; coverages fully correlated by default | Exposure fields | code, doc | [1]–[17] |
| CLIMADA | 2.3, 2.8 | None; user label; spatial parent for lines and polygons | Per row; `DIV` or `FIX` for geometries | nf | Sum | nf | code, doc | [20]–[24] |
| Hazus flood (+ FAST) | 2.3, 2.4, 2.6 | One inventory item per structure; implicit in substation curve | Each record's own cost | Depth minus equipment height | One curve per record; sum | Edit height or curve | doc | [25]–[30] |
| Hazus EQ utility | 2.1, 2.10 | In library | Fraction of value per subcomponent | Anchored class | Boolean fault tree; damage state × damage ratio | Class switch | doc, secondary | [31]–[35] |
| OpenQuake + GEM | 2.3, 2.6, 2.7, 2.9 | None; tags | Cost types | nf | Sum of loss types; multi-peril rule | nf | doc | [37]–[44] |
| Delft-FIAT | 2.2 (part) | Several curve-value pairs per row | Maximum value per component | One elevation per row | Sum; column per component | nf | code, doc | [45] |
| pelicun / FEMA P-58 / DLML | 2.2 | Component hierarchy with quantities | Quantity × unit consequence | Storey index, not length | Monte Carlo; settable correlation | Swap component | code, doc | [46]–[53] |
| ATC-138 | 2.10 | Building > tenant unit > system > component | From P-58 | From P-58 | Fault trees to function; repair scheduling | Component attributes | doc | [54][55] |
| INSYDE | 2.1 | Within model | Absolute costs from price lists | Implicit in each function | Additive | Parameter change | doc, secondary | [56]–[58] |
| IN-CORE | 2.3, 2.5, 2.9 | nf | nf | Fragility key | Damage state; Monte Carlo failure | Alternative key | doc | [59][60] |
| SYNER-G | 2.1, 2.9, 2.10 | Substation > macro > micro | None | Micro-component class | Series systems; power flow | nf | doc, secondary | [61]–[63] |
| RA2CE | 2.8, 2.9 | Object to system levels | nf | nf | Graph analysis | nf | doc, product | [64]–[66] |
| physrisk | 2.6 | None | Value and revenue on one asset | nf | Separate damage and disruption | nf | doc | [67]–[70] |
| RiskScape | nf | nf | nf | nf | nf | nf | secondary | [71][72] |
| Moody's RMS IFM | 2.4, 2.5, 2.6 | At curve build | Value percentages | Secondary modifiers | Value-weighted sum | Secondary modifiers | product, secondary | [73]–[77] |
| Verisk (AIR) IFM | 2.2, 2.5 | Facility > components > subcomponents | Defaults or user values | Anchorage; floor of interest | Component-based; product chains for BI | Fields; site flood protection | product, doc | [78]–[82] |
| XDI | 2.1, 2.9, 2.10 | Graph of elements | nf | Per-hazard thresholds (floor height) | Cascade to dependants | Element specifications | secondary, product | [83]–[87] |
| kWh Analytics and related | 2.5 | Plant > modules | nf | Glass build, stow angle | Breakage probability | Stow, glass | product | [88][89] |
| IEC 61970 (CIM) | 2.11 | Substation > voltage level > bay > equipment | None | None | n/a | n/a | doc | [90]–[92] |
| IEC 61850 | 2.11 | Station, bay, process levels | None | None | n/a | n/a | secondary | [93][94] |
| GED4ALL | 2.11 | Codes, no containment | None | Anchorage attribute | n/a | n/a | doc | [95][96] |

## 5. Where the sources disagree

**(a) "No framework has a parent link."** The research note of 1 December 2026 concluded that "No
framework read has a record that says 'this asset has these parts, with these shares, heights and
curves, add them up'". The note was corrected on 2 December 2026: that conclusion holds only for the
six open frameworks it read. The two deep-research reports find a parent with components in Hazus
earthquake utility facilities [31][32], in Moody's RMS [73] and Verisk [78] industrial-facility models,
in XDI [83], in INSYDE [56] and in SYNER-G [61]; pelicun was already counted by the note [46]. What none
of the three research documents found is an open, user-facing parent record with a declared check that
shares sum to one and that the parts add back to the asset.

**(b) OED's weak parent of identical parts.** The research note says OED has no parent asset with parts.
The Claude report corrects it: with `IsAggregate = 0` the buildings of a location share one `risk_id`
and form a "single risk site/campus with n buildings" [12]. Both agree that this is replication of
identical buildings with an equal split of value, not parts with their own curves [3][12]. The Claude
report marks the equal split as inferred; the research note read it in the Oasis documentation ("equally")
[3]. The Claude report also cites an Oasis issue reporting that the count of affected risks ignores
`IsAggregate`, so a three-building campus counts as three risks [13]; this was read from the issue text
and not verified. The Gemini report's wording that an Oasis "interest" can denote "component buildings
and structures" [16] is a third reading; none of the sources shows parts with distinct curves in OED.

**(c) Weights that are not value shares.** OpenQuake's taxonomy weights (which must sum to 1) and Oasis's
blended-vulnerability weights are mixtures over which function applies to the same asset [3][37]. The
research note and the Claude report agree on this. The Gemini report groups OpenQuake with pelicun and
FEMA P-58 under "Engineering Subsystem and Component Trees" because of its separate structural,
nonstructural and contents costs [44]; the research note finds those to be cost types with no further
subdivision and no component model [38].

**(d) Value fractions for a substation.** The Hazus earthquake fractions (transformers 68%, circuit
breakers 26%, disconnect switches 3%) were read only from a secondary copy of the 5.1 manual [32]; the
primary appendix was seen only as a heading in the 6.1 table of contents [31]. The design's worked
example uses shares derived from a transmission cost estimation guide (MISO) and an assumed equipment
list: control house 0.373, switchgear 0.376, transformers 0.251. The two bases differ in scope (Hazus
counts equipment; the example includes a control house) and give very different weight to transformers.
No source read gives equipment-level cost shares from a utility or research body.

**(e) The Hazus flood whole-substation curve already contains a component height.** The Hazus-MH 2.1
manual's Table 7.9 gives one whole-substation curve (damage in percent at 0 to 10 ft: 0, 2, 4, 6, 7, 8,
9, 10, 12, 14, 15) with the remark "Control room damaged starting at 0 feet, and maximized at 7' depth.
Additional damage to cabling and incidental damage to transformers and switchgear" and the footnote
"Assumes electrical switch gear is located 3-feet above grade" [27]. The 4.2 inventory manual states the
same defaults (equipment height 3 ft, "assumes all equipment raised 3 ft above grade"; functionality
depth 4 ft) [30]. The research note reads this to mean that shifting a component curve derived from it
by a further height would count that height twice; that is the note's reading, not a statement in the
manual.

**(f) Hazus flood substation defaults differ between versions.** The Claude report takes an equipment
height of 3 ft from the 4.2 inventory manual (February 2021) [30]. The research note reports that the 7.0
inventory manual (June 2025) gives substations an equipment height of 0 ft and a functional depth of
4 ft, per a data card in this repository (the table rows were not re-read) [26]; that the 7.0 flood
manual records that default equipment heights "are not used consistently across the baseline state
inventories" and "Most default values ... are 0" [25]; and that in 7.0 substations are mapping-only,
with damage functions "not enabled" [25]. A user of Hazus 7.0 therefore gets no substation loss from
Hazus at all.

**(g) A secondary summary of the substation curve.** Karagiannakis, Panteli and Argyroudis, as cited by
the Claude report, summarise the Hazus substation curve as "a threshold of almost 1.2 m representing 7%
equipment damage, rising to 15% at a maximum considered depth of approximately 3 m", with equipment about
0.91 m above ground [97]. The 2.1 table gives 7% at 4 ft and 15% at 10 ft, but also non-zero damage from
1 ft (2%) [27]. The values at those depths agree; the word "threshold" does not match a table with damage
from 1 ft. The source of the difference was not established.

**(h) XDI's count of archetypes.** As reported by the Claude report, XDI's FAQ says more than 130
archetypes and its technology page says over 140 asset types; the report gives no source number for
either page.

**(i) A detail recalled rather than read.** The Claude report states that a definition of the Hazus
earthquake extensive damage state for substations was recalled by a subagent and not seen in an excerpt.
It is not used here.

**(j) Dependence between parts.** The research note finds dependence between parts of one asset modelled
only in pelicun, and in Oasis between coverages of one location [4][5][46]. The Gemini report adds OED's
`CorrelationGroup` across locations [17] and describes dependence in general terms. OpenQuake's
`asset_correlation` relates assets of the same taxonomy, not parts of one asset [39]. The sources agree
in substance; they differ in what they count as dependence.

## 6. Component data available

**Substations.**

- Hazus flood: whole-substation curve in the 2.1 manual (section 5 (e)) [27]; inventory defaults of
  equipment height 3 ft, functionality depth 4 ft, control room damaged from 0 ft and maximised at 7 ft
  (4.2 manual) [30]; 0 ft in the 7.0 inventory per the research note (section 5 (f)) [26]. Hazus utility
  flood functions come from USACE (1985) for ten facility types, with no per-equipment curves [29].
- Hazus earthquake: subcomponent fractions of value and damage ratios (secondary copy), damage states as
  fractions of subcomponents, restoration means of 1, 3, 7 and 30 days [31]–[35].
- Karagiannakis, Panteli and Argyroudis (WIREs Climate Change 2024; arXiv 2504.20056): few substation
  flood models and no per-equipment ones; floods caused between 23% and 37% of substation incidents in
  the databases they examined [97]. They cite Karagiannis, Turksezer et al. 2017 (JRC EUR 28855) for
  polynomial and power extensions of the Hazus curves beyond 3 m and for substation repair at 86–88% of
  total grid repair cost (a secondary citation) [97].
- Sánchez-Muñoz et al. 2020 (Sustainability 12, 1527): softened, original and hardened variants of the
  Hazus high-, medium- and low-voltage substation fragility; whole-substation only [98][99].
- Nirandjan et al. 2024 (NHESS 24, 4341–4368): 803 sets of fragility and vulnerability curves with over
  1510 unique curves for critical infrastructure, of which 195 sets (24.3%) come from FEMA; flood curves
  for substations are few and whole-asset [100].
- Williams et al. 2025, an expert-elicitation study of New Zealand infrastructure flood damage (J. Flood
  Risk Manag. 18(2):e70045): the Claude report could not locate it. This repository holds the article,
  read from its PDF on 27 November 2026; its substation curves are whole-asset. It is not in the source
  lists of the research documents and therefore has no number in section 9.
- Elevation and protection standards (design standards, not damage curves): ENA ETR 138, with grid and
  large primary substations protected to the 1:1000-year flood [101][102]; National Grid's target of
  1:1000 plus climate change plus 300 mm freeboard [103]. The Claude report also lists one US utility's
  elevation standard from its public filings; it is not repeated here.
- Costs: the MISO Transmission Cost Estimation Guide holds per-equipment items in a companion workbook,
  which was not opened; a secondary use gives whole-substation replacement from $8.0M (69 kV) to $300M
  (765 kV), in 2023 dollars [104].
- Not found: per-equipment flood depth-damage curves for substations; equipment-level cost shares from
  EPRI or NREL. Bor et al. 2026 was not located.

**Solar.** Module hail breakage figures from kWh Analytics, VDE Americas and RETC (section 3.2) [88][89];
the IEC 61215 hail test at about 2 J is mentioned by the Claude report without a source number. No
public split of plant value between modules, trackers, inverters and substation was found; NREL cost
benchmarks were not read. Module flooding was not covered by the sources read. Inverters, transformers
and the collector substation of a plant are described by the Claude report as behaving like substation
equipment; no source is given for this.

**Wind and transmission.** PNNL-33587 (2022) catalogues wind fragilities for conductors by span and for
poles [105]; tower and line fragilities are not component composites. Moody's RMS treats turbines by
size and construction stage (proprietary) [75]. Turbine component data were not found.

**Buildings.** INSYDE and INSYDE-content component flood functions (open) [56][58]; the FEMA P-58
component library through DLML 3.1, for earthquake, with Hazus flood building models [47]; minimal
component-based flood fragility portfolios (MDPI Water 12, 2277, 2020) [106]; Hazus and FAST building,
contents and inventory functions with one first-floor height [28].

## 7. What the background means for the design

Each item names the finding and the decision of `composite-assets.md`, section 4, that it bears on.

- **Height measured from the ground (decision 1).** Hazus reads equipment heights "above grade" [25];
  Delft-FIAT's elevation is "relative to the surface" [45]; OED's first-floor height is "with respect to
  local ground elevation" [1]. Verisk's floor of interest [79] and pelicun's offset [46] are storey
  indices, not lengths.
- **A curve that already contains a height (decision 2; decision 8, check viii).** The Hazus 2.1
  whole-substation curve and the 4.2 defaults assume a control room from 0 ft and equipment at 3 ft
  [27][30]. It is the only published curve found whose parts are stated, so it is the available
  validation case; it is also a case where a further shift would double count.
- **Three forms of value, and the share check (decisions 3 and 4).** Detailed systems hold absolute
  values or quantities (Verisk [78], INSYDE [56], FEMA P-58 [46]); library defaults hold fractions
  (Hazus earthquake [32], Moody's RMS [73]). No source read shows a user-facing check that shares sum to
  one or that parts add back to the asset; the Oasis issue on counting risks [13] shows a parent link
  without such a check. The nearest declared check found is OpenQuake's refusal of mixture weights that
  do not sum to 1 [37], which is about mixtures, not shares.
- **Results per component and per asset (decision 6).** Delft-FIAT writes a column per component and a
  total [45]; pelicun reports per component group and aggregated [46]; CLIMADA and Oasis aggregate to a
  user-chosen level [9][23].
- **Two classes of measure; site protection (decision 7).** Verisk's CEDE stores flood protection as a
  site-level field that overrides the model [82]; OED has a location-level `FloodDefenseHeight` [1];
  design standards for substations are stated for the whole site [101][102][103]. Measures on parts
  appear as curve selection or modifiers (anchorage, bracing, glass, retrofit keys) [32][60][76][80][88].
- **A per-hazard response table (decision 9).** Height is a flood attribute in every source that uses
  it; for hail, earthquake and wind the per-part attribute is discrete (glass build and stow [88];
  anchorage [32][80]; bracing [76]). XDI's per-hazard thresholds include floor height [83]. No source
  shows a per-component scale of intensity.
- **Dependence as a declared rule (decision 10).** Only pelicun sets correlation between parts, and Oasis
  between coverages of one location [4][5][46]; kWh Analytics notes that wind direction can differ
  across a large plant [89]. Spatially extended parents (CLIMADA lines and polygons [24]) are a different
  case from parts at one place.
- **Reserved columns for function and nesting (decision 11).** Function in Hazus earthquake, ATC-138,
  SYNER-G and XDI is computed from parts through fault trees, series systems or cascades [32][55][61][83];
  CIM gives a nesting of substation, voltage level, bay and equipment [90]; coverage types are named in
  OED and OpenQuake [2][38].
- **A versioned specification (decision 12; `placement-alternatives.md`, section 6).** Oasis keeps its
  exposure standard in a repository with its own releases [18][19]; pelicun keeps its models in the
  separate, versioned DLML [47][48]; IN-CORE keeps curves and mappings in a separate service [60].
- **Value basis and data position (`composite-assets.md`, section 6.2, items 7 and 8).** Section 5 (d)
  and section 6 above.

## 8. What the sources did not establish

- Whether Verisk Touchstone or Moody's RMS check user component values against the facility's total
  value.
- The primary text of Hazus earthquake Appendix C (read from a secondary copy); the definition of the
  extensive damage state for substations.
- The formula of Hazus flood Equation 9-1 (an image in the PDF); the Hazus software's damage-function
  tables; the rows of the 7.0 inventory Table 9-13 (not re-read); dependence between Hazus records;
  FAST's calculation code.
- How any Oasis model uses `FirstFloorHeight`; the documentation page for summary-level fields; whether
  `intensity_adjustment` applies to ordinary flood footprints.
- Any height field or dependence option in CLIMADA.
- Any height or component-part feature in OpenQuake (development line read, not release 3.26.2).
- Whether pelicun's `Demand-Expression` can subtract a height constant; Delft-FIAT dependence options;
  the licences of Delft-FIAT and pelicun.
- Per-equipment flood curves for substations; solar and wind component cost splits.
- Bor et al. 2026, the full text of ENA ETR 138, and utility equipment-level data (not read or not
  located).
- XDI element functions, value splits and combination formulas (not published).
- Systems not read by any of the three research documents: RiskScape beyond a summary; CAPRA/ERN; REDi
  beyond its use in ATC-138; FLEMO; USACE HEC-FIA and Go-Consequences; Deltares CIrcle; the UK
  Multi-Coloured Manual; Australian tools; nuclear probabilistic risk assessment texts; RAPID-N; Jupiter;
  Karen Clark & Company; CoreLogic (Cotality); Swiss Re CatNet; Munich Re Location Risk Intelligence; S&P
  Trucost; MSCI; Four Twenty Seven.
- Insurance practice not read: RMS exposure and results database component tables; statement-of-values
  practice; PML, EML and MFL engineering reports; machinery breakdown and contingent business
  interruption practice; onshore energy rating; Lloyd's and LMA; CRESTA; parametric hail products;
  regulatory treatment.
- Data models not read: IFC, Uniformat II, OmniClass, NISTIR 6389, ISO 55000, ISO 14224, Overture,
  OpenStreetMap power tags, the LBNL solar database, the USGS and LBNL wind turbine database, HIFLD.
- Other open frameworks with a component model: the research note searched none beyond the six it read.

## 9. Sources

Entries are copied from the source lists of the three research documents, with their URLs unchanged.
"Secondary copy" marks a copy or summary hosted by someone other than the author. Where a repository file
was read, the path and commit are those given by the research note.

*Oasis LMF and OED*

1. OED field specification, `OpenExposureData/OEDInputFields.csv`; `Changelog.rst` (newest entry v4.0.0). OasisLMF, ODS_OpenExposureData repository, commit 07fc27a (2026-09-08). https://github.com/OasisLMF/ODS_OpenExposureData
2. `OpenExposureData/CoverageValues.csv` (coverage ids 1 to 16). Same repository and commit.
3. `docs/source/explanation/disaggregation.rst` ("Blended vulnerability", "Number of buildings disaggregation"). OasisLMF repository, commit 66d4d55 (2026-11-26), version 2.5.10. https://github.com/OasisLMF/OasisLMF
4. `docs/source/explanation/coverage-dependency.rst`. OasisLMF, same commit.
5. `docs/source/explanation/correlation.rst`. OasisLMF, same commit.
6. `docs/source/explanation/keys-service.rst`. OasisLMF, same commit.
7. `docs/source/explanation/dynamic-footprint.rst`. OasisLMF, same commit.
8. `docs/source/reference/kernel/CoreComponents.md`. OasisLMF, same commit.
9. `docs/source/reference/outputs/results.rst`, with the analysis-settings example `tests/model_execution/input_json_settings/il_only_no_ord_leccalc_output_3.json` (a test file). OasisLMF, same commit.
10. Search of `oasislmf/`, `docs/` and `tests/` for "firstfloor" and "first_floor" (a negative result of the research note's own search; one hit, `tests/utils/test_data.py`). OasisLMF, same commit.
11. OED - Open Exposure Data - Oasis LMF Documentation. https://oasislmf.github.io/sections/OED.html
12. oasislmf.utils.data - Oasis LMF Documentation. https://oasislmf.github.io/OasisLMF/autoapi/oasislmf/utils/data/index.html
13. NUMBER_OF_AFFECTED_RISK: count per building or per insured risk (risk_id/IsAggregate)? none mode still reports 1. Issue #2153, OasisLMF/OasisLMF, GitHub (November 2026). https://github.com/OasisLMF/OasisLMF/issues/2153
14. Update relational schema: RI model, LocationGroup, step functions, ETL fixes. Pull Request #280, OasisLMF/ODS_OpenExposureData, GitHub. https://github.com/OasisLMF/ODS_OpenExposureData/pull/280
15. Releases, OasisLMF/ODS_OpenExposureData, GitHub. https://github.com/OasisLMF/ODS_OpenExposureData/releases
16. Oasis Financial Module (v2020). Oasis LMF. https://oasislmf.org/application/files/2016/1832/6318/OasisFinancialModule_v2020.pdf
17. OED fields - Open Exposure Data (OED) - Oasis LMF Documentation (2.5.9). https://oasislmf.github.io/2.5.9/oed/reference/fields.html
18. OpenDataStandards: Open data standards curated by Oasis (a personal repository, as given by the Claude report). GitHub. https://github.com/stufraser1/OpenDataStandards
19. github.com (title as given by the Claude report). https://github.com/simplitium/oed

*CLIMADA*

20. `climada/entity/exposures/base.py`. CLIMADA-project, climada_python, commit cc0b215 (2026-11-06), version 6.2.0. https://github.com/CLIMADA-project/climada_python
21. `climada/engine/impact_calc.py` (`impact_matrix`). Same repository and commit.
22. `climada/entity/impact_funcs/base.py`, `impact_func_set.py`. Same repository and commit.
23. `climada/engine/impact.py` (`Impact.impact_at_reg`). Same repository and commit.
24. How to use polygons or lines as exposure. CLIMADA documentation. https://climada-python.readthedocs.io/en/stable/tutorial/climada_entity_Exposures_polygons_lines.html

*Hazus*

25. Hazus Flood Model Technical Manual, Hazus 7.0. FEMA, June 2025. https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-fltm_06272025_0.pdf
26. Hazus Inventory Technical Manual, Hazus 7.0. FEMA, June 2025. https://www.fema.gov/sites/default/files/documents/fema_rsl_hazus-7-invtm_06272025_1.pdf
27. Hazus-MH Flood Model Technical Manual 2.1. FEMA (PDF metadata September 2011). https://www.fema.gov/sites/default/files/2020-09/fema_hazus_flood-model_technical-manual_2.1.pdf
28. FAST (Hazus Flood Assessment Structure Tool). FEMA, nhrap-hazus/FAST, commit 8e285a9 (2022-03-29). https://github.com/nhrap-hazus/FAST
29. Hazus Flood Model Technical Manual, Hazus 6.1. FEMA, July 2024. https://www.fema.gov/sites/default/files/documents/fema_hazus-flood-model-technical-manual-6-1.pdf
30. Hazus Inventory Technical Manual, Hazus 4.2 Service Pack 3. FEMA, February 2021. https://www.fema.gov/sites/default/files/documents/fema_hazus-inventory-technical-manual-4.2.3.pdf
31. Hazus Earthquake Model Technical Manual, Hazus 6.1. FEMA, July 2024. https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-6-1.pdf
32. Hazus Earthquake Model Manual 5.1. Secondary copy on a document-sharing site. https://www.scribd.com/document/710156051/Fema-Hazus-Earthquake-Model-Technical-Manual-5-1
33. Time-Dependent Resilience Assessment of Seismic Damage and Restoration of … (cites Hazus restoration figures). https://par.nsf.gov/servlets/purl/10168400
34. Quantifying the Value of Seismic Structural Health Monitoring for post-earthquake recovery of electric power system in terms of resilience enhancement. Preprint (cites Hazus restoration figures). https://arxiv.org/pdf/2508.10318
35. Evaluating post-earthquake functional recovery of critical … (cites Hazus restoration figures). https://oaktrust.library.tamu.edu/server/api/core/bitstreams/011379a7-55d4-4195-bcb3-755dc26e14ba/content
36. Fema Hazus Advanced Engineering Building Module User Manual. Secondary copy on a document-sharing site. https://www.scribd.com/document/1060497532/Fema-Hazus-Advanced-Engineering-Building-Module-User-Manual

*OpenQuake and GEM*

37. `doc/user-guide/inputs/taxonomy-mapping-inputs.rst`. GEM, oq-engine, commit eccd103 (2026-12-01), `master`, 3.27 development line. https://github.com/gem/oq-engine
38. `doc/user-guide/inputs/exposure-models-inputs.rst`. Same repository and commit.
39. `doc/user-guide/configuration-file/scenario-risk-config.rst`; `doc/user-guide/inputs/site-model-inputs.rst`. Same repository and commit.
40. `doc/user-guide/inputs/consequence-models-inputs.rst`. Same repository and commit.
41. `doc/user-guide/workflows/multi-peril-risk.rst`. Same repository and commit.
42. `doc/user-guide/configuration-file/reinsurance-config.rst`; `doc/release-notes/whats-new-3.15.md`. Same repository and commit.
43. `doc/user-guide/inputs/infrastructure-inputs.rst`. Same repository and commit.
44. Global Exposure Model. Global Risk Model Documentation v2026, GEM. https://docs.openquake.org/global_risk_model/exposure.html

*Delft-FIAT*

45. Delft-FIAT, Deltares, commit c0e8801 (2026-11-26), version "1.0.0.dev": `docs/user_guide/data/exposure/geometry.qmd`, `docs/user_guide/data/vulnerability.qmd`, `docs/user_guide/settings/optional.qmd`, `src/fiat/model/geom_worker.py`, `src/fiat/method/flood/depth.py`. https://github.com/Deltares/Delft-FIAT

*pelicun, FEMA P-58, DLML, ATC-138*

46. pelicun, NHERI-SimCenter, commit 6708a3b (2026-10-21): `doc/source/user_guide/pelicun_framework.rst`, `pelicun/base.py`, `pelicun/settings/default_config.json`, `pelicun/model/demand_model.py`, `pelicun/model/loss_model.py`, `pelicun/tests/basic/data/model/test_LossModel/loss_function_flood.csv`, release notes v3.7.1 and v3.9.0 (April 20, 2026). https://github.com/NHERI-SimCenter/pelicun
47. DLML: Damage and Loss Model Library (latest version 3.1). NHERI SimCenter. https://simcenter.designsafe-ci.org/products/backend-components/dlml/
48. Releases, NHERI-SimCenter/pelicun, GitHub. https://github.com/NHERI-SimCenter/pelicun/releases
49. pelicun. DesignSafe-CI, NHERI SimCenter. https://simcenter.designsafe-ci.org/products/backend-components/pelicun/
50. pelicun 3.3.4. PyPI. https://pypi.org/project/pelicun/3.3.4/
51. Comparison between the Results of Pelicun and PACT. NHERI-SimCenter discussion #298, GitHub. https://github.com/orgs/NHERI-SimCenter/discussions/298
52. A model for partially dependent component damage fragilities in seismic risk analysis. NIST. https://www.nist.gov/publications/model-partially-dependent-component-damage-fragilities-seismic-risk-analysis
53. Resilient Design & Risk Assessment using the FEMA P-58 Analysis (Haselton, course deck, 2 March 2021). https://sp3risk.com/assets/documents/2021_03_02_FEMA-P-58-and-SP3_Stanford-CEE-288_Haselton.pdf
54. OpenPBEE/Functional-Recovery-Python. Zenodo. https://zenodo.org/records/22702142
55. ATC-138-3, Seismic Performance Assessment of Buildings, Volume 8: Methodology for Assessment of Functional Recovery Time. Applied Technology Council, September 2021. https://femap58.atcouncil.org/documents/fema-p-58/34-atc-138-3-volume-8-methodology-for-assessment-of-functional-recovery-time/file

*INSYDE*

56. INSYDE: a synthetic, probabilistic flood damage model based on explicit cost analysis. Dottori et al., NHESS preprint (published NHESS 16, 2577, 2016). https://nhess.copernicus.org/preprints/nhess-2016-163/nhess-2016-163.pdf
57. INSYDE: A synthetic, probabilistic flood damage model based on explicit cost analysis. Secondary copy on a research-sharing site. https://www.researchgate.net/publication/311356633_INSYDE_A_synthetic_probabilistic_flood_damage_model_based_on_explicit_cost_analysis
58. INSYDE-content: a synthetic, multi-variable flood damage model for household contents. NHESS 25, 4317, 2025. https://nhess.copernicus.org/articles/25/4317/2025/

*IN-CORE*

59. Electric power facility restoration. IN-CORE Manual. https://incore.ncsa.illinois.edu/doc/incore/analyses/epf_restoration.html
60. Session 4: Damage Analyses on Lifelines. IN-CORE Manual (workshop 2022-01-31). https://incore.ncsa.illinois.edu/doc/incore/workshops/20220131/session4/session4-damage-analyses-lifelines.html

*SYNER-G*

61. SYNER-G synthetic document (JRC84703). Pitilakis, Argyroudis, Kakderi et al., JRC, 2013. https://publications.jrc.ec.europa.eu/repository/bitstream/JRC84703/lbna26157enn.pdf
62. SYNER-G Reference Report-1: Methodology for systemic seismic vulnerability assessment of buildings, infrastructures, networks and socio-economic impacts. Secondary copy on a research-sharing site. https://www.researchgate.net/publication/282357239_SYNER-G_Reference_Report-1_Methodology_for_systemic_seismic_vulnerability_assessment_of_buildings_infrastructures_networks_and_socio-economic_impacts
63. SYNER-G Reference Report-4: Guidelines for deriving seismic fragility functions of elements at risk. Secondary copy on a research-sharing site. https://www.researchgate.net/publication/282357059_SYNER-G_Reference_Report-4_Guidelines_for_deriving_seismic_fragility_functions_of_elements_at_risk_Buildings_lifelines_transportation_networks_and_critical_facilities

*RA2CE*

64. Critical infrastructure resilience. Deltares. https://www.deltares.nl/en/expertise/areas-of-expertise/future-proof-infrastructure/climate-resilient-roads/critical-infrastructure-resilience
65. RA2CE — Risk Assessment and Adaptation for Critical infrastructurE. Documentation. https://ra2ce.readthedocs.io/en/stable/readme.html
66. Exposing vulnerabilities in the road network. Deltares. https://www.deltares.nl/en/expertise/projects/exposing-vulnerabilities-in-the-road-network

*OS-Climate physrisk*

67. physrisk.kernel. physrisk documentation. https://physrisk.readthedocs.io/en/stable/api/physrisk.kernel.html
68. Walk-through: modelling impact of climate hazards on cement plants. physrisk documentation. https://physrisk.readthedocs.io/en/latest/getting_started/cement_plants_example.html
69. Introduction to physrisk. physrisk documentation. https://physrisk.readthedocs.io/en/stable/user_guide/introduction.html
70. Physical Climate Risk Methodology. physrisk documentation. https://physrisk.readthedocs.io/en/latest/_downloads/d9f6239a9af2a4e1ffc4bcbd8b6ce2fb/PhysicalRiskMethodology.pdf

*RiskScape*

71. RiskScape Multi-Hazard Risk Model (NIWA/GNS). Water Data Group (secondary, aggregator page). https://waterdatagroup.com/data/riskscape-multi-hazard-risk-model-niwa-gns
72. RiskScape: Flood Fragility Methodology. Policy Commons (secondary copy). https://policycommons.net/artifacts/1795484/riskscape/2527128/

*Moody's RMS*

73. Risk Models for Industrial Facilities. RMS. https://www.rms.com/models/industrial-facilities
74. Industrial Facilities Model (IFM) Brochure - RMS.com. Secondary copy on a document-sharing site. https://www.yumpu.com/en/document/view/7819361/industrial-facilities-model-ifm-brochure-rmscom
75. Risk modeling and the rise of renewables. Moody's. https://www.moodys.com/web/en/us/insights/insurance/risk-modeling-and-the-rise-of-renewables.html
76. It's what's on the inside that counts. RMS blog, 28 September 2017. https://rms.com/blog/2017/09/28/its-whats-on-the-inside-that-counts
77. RMS Windstorm Model - Version 11.0 Secondary Modifiers Changes. Risk Logic (third-party page). https://risklogic.com/rms-windstorm-model-version-11-0-secondary-modifiers-changes

*Verisk (AIR)*

78. AIR Worldwide Announces Enhanced Approach to Modeling Catastrophe Risk for Industrial Facilities. Verisk press release. https://www.verisk.com/company/newsroom/air-worldwide-announces-enhanced-approach-to-modeling-catastrophe-risk-for-industrial-facilities/
79. Location Building Detail Fields. Verisk Touchstone validation documentation 8.0. https://docs.risksolutions.verisk.com/validation/8.0/ts-tsre_all/help_ts_exposure-data_loc-bldg-detail-fields.html
80. Location connection detail fields. unicede. https://unicede.air-worldwide.com/ts-tsre_all/help_ts_exposure-data_loc-connection-detail-fields.html
81. Industrial facility occupancy codes. Verisk Touchstone validation documentation 9.0. https://docs.risksolutions.verisk.com/Validation/9.0/ts-tsre_all/help_ts_exposure-data_indust-facility-occ.html
82. tLocFeature Table. Verisk CEDE 7.0 database documentation. https://docs.risksolutions.verisk.com/Database/CEDE/7.0/topic12.html

*XDI*

83. Structural Analysis Overview. XDI (read through a search snippet only). https://learn.xdi.systems/docs/structural-analysis-overview
84. Riding the wave of physical risks: A compendium of tools and service providers. AIGCC, 2021. https://www.aigcc.net/wp-content/uploads/2021/10/AIGCC_Riding-the-wave-of-physical-risks_2021_FINAL.pdf
85. XDI delivers end to end TCFD Climate Risk Analysis & Reporting Solutions. XDI. https://xdi.wpengine.com/xdi-products/
86. 2025 Global Data Centre Physical Climate Risk and Adaptation Report. XDI, July 2025 (copy hosted by a third party). https://imgs.mongabay.com/wp-content/uploads/sites/30/2025/07/28113617/Final-Report-Global-data-centre-climate-risk-and-adaptation-report-2.pdf
87. XDI - Reviews - Climate Risk Tools. RFP.wiki (third-party page). https://www.rfp.wiki/sustainability-esg/climate-risk-tools/xdi

*Solar hail*

88. VDE featured in kWh Analytics' Solar Risk Assessment 2025. VDE Americas newsroom, June 2025. https://www.vde.com/en/vde-americas/newsroom/250611-kwh-analytics
89. Mind the Gap: are traditional models underestimating hail damage to PV? kWh Analytics. https://kwhanalytics.com/mind-the-gap/

*IEC CIM, IEC 61850, GED4ALL*

90. Substation (CIM100). Zepben Evolve documentation. https://zepben.github.io/evolve/docs/cim/cim100/TC57CIM/IEC61970/Base/Core/Substation/
91. Long Term Development Statement (LTDS) Grid Modelling Guidelines. Ofgem, 2023. https://www.ofgem.gov.uk/sites/default/files/2023-08/FoS%20Annex%202%20-%20LTDS%20Grid%20Modelling%20Guidelines1692977149555.pdf
92. Quality of CGMES datasets and calculations, v3.2.1. ENTSO-E. https://eepublicdownloads.azureedge.net/clean-documents/digital/QualityOfCGMESdatasetsAndCalculations_v3_2_1.pdf
93. Intelligent electronic device configuration inspection. US patent (secondary source on IEC 61850). https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8165841
94. Evaluation of Time-Critical Communications for IEC 61850-Substation Network Architecture. Preprint (secondary source on IEC 61850). https://arxiv.org/pdf/1512.07004
95. GED4ALL Global Exposure Database for Multi-Hazard … D5 Final report. GFDRR/GEM Challenge Fund. https://riskdatalibrary.org/assets/docs/challengefund_phase1_exposureSchemaDevelopment_D5%20-%20Final%20report.pdf
96. D1 - Exposure Database Schema and Complementary Tools. GFDRR/GEM Challenge Fund. https://riskdatalibrary.org/assets/docs/challengefund_phase1_exposureSchemaDevelopment_D1%20-%20Exposure%20Data%20Schema%20and%20Tools.pdf

*Component data*

97. Karagiannakis, Panteli and Argyroudis (WIREs Climate Change 2024), preprint; also the secondary citation of Karagiannis, Turksezer et al. 2017 (JRC EUR 28855). https://arxiv.org/pdf/2504.20056
98. Electrical Grid Risk Assessment Against Flooding in Barcelona and Bristol Cities. Secondary copy on a research-sharing site. https://www.researchgate.net/publication/339424648_Electrical_Grid_Risk_Assessment_Against_Flooding_in_Barcelona_and_Bristol_Cities
99. Electrical Grid Risk Assessment Against Flooding in Barcelona and Bristol Cities. Sánchez-Muñoz et al., Sustainability 12, 1527, 2020. https://doi.org/10.3390/su12041527
100. Nirandjan et al., NHESS 24, 4341–4368, 5 December 2024; data on Zenodo, 10.5281/zenodo.13889558 (given in the text of the Claude report, which has no URL for it in its list).
101. Substation Flood Resilience Policy SUB-01-018 Issue No. 3. SP Energy Networks. https://www.spenergynetworks.co.uk/userfiles/file/SUB-01-018.pdf
102. Engineering Technical Report 138 Issue 3 2018, Resilience … (extract). Energy Networks Association. https://www.ena-eng.org/ena-docs/D0C3XTRACT/ENA_ET_138_Extract_180902050400.pdf
103. National Grid Flood Resilience Programme (2016). Water Projects Online (case study). https://waterprojectsonline.com/case-studies/national-grid-flood-resilience-programme/
104. A Comparative Multi-Hazard Risk Assessment of the US High-Voltage Transmission Network. Preprint (secondary use of the MISO cost guide). https://arxiv.org/pdf/2605.23053
105. PNNL-33587 Fragility Functions Resource Report. Pacific Northwest National Laboratory, 2022. https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33587.pdf
106. Minimal Building Flood Fragility and Loss Function Portfolio for Resilience Analysis at the Community Level. MDPI Water 12, 2277, 2020. https://mdpi.com/2073-4441/12/8/2277/htm
