# Composite assets: one asset made of components

Design package · 1 December 2026 · draft for the repository owner's review; nothing in it has been
sent to, or discussed with, the maintainers of crc-sdk or crc-framework.

Read against crc-sdk 1.1.0 and crc-framework 1.1.0, the released versions this repository pins.
Every statement about what Climate Risk Commons (CRC) has or lacks names the upstream file in which it
was checked, at tag v1.1.0 of the `crc-sdk` and `crc-framework-rs` repositories.

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

> **Placement decided, 2 December 2026 (repository owner): a thin library outside CRC**, alternative B of
> `placement-alternatives.md`. This package describes that library, here called `crc-assets`. The
> operations it once asked CRC for are now additions offered to CRC, none of them required.

## 1. Summary

A *composite asset* is one asset described as a set of *components*. Each component has three
properties: a *share* of the asset's value, a *height* above the ground on which the asset stands, and
its own *depth-damage function* (the fraction of the component's value lost at a given depth of water).
The asset's loss is the sum of the component losses: each component's damage ratio, multiplied by its
share, added over the components. An electrical substation is the example used here: a control house,
switchgear and power transformers, which carry different shares of the substation's value and stand at
different heights.

One depth-damage curve per asset is not enough for three reasons. First, the actions an owner takes
are on parts of an asset: raising the switchgear, sealing the control house. Raising one component
changes the asset's loss in a way that no shift of the asset's own curve reproduces (Section 2 shows
this with numbers). Second, an owner asks which part fails first and how much of the loss each part
carries; a single curve cannot answer. Third, a model built from components should be checked against
a published whole-asset curve, and that check needs the components and the whole side by side.

What is proposed is a small library, `crc-assets`, built on CRC's released calls without changing
CRC:

1. Three tables beside CRC's asset table: the components of each asset (with a share, a value, or a
   quantity and unit cost); each component's curve and height per hazard; and protection of the whole
   asset, such as a wall. Any asset type CRC has or plans is accepted as it is; the component structure
   is added beside it. The tables are published as a versioned specification.
2. Checks on every run, written with the result: shares sum to 1, the parts add back to the asset, and
   every refusal of section 4.
3. Two ways of handing the work to CRC. For asset totals, each asset's components are compiled into one
   CRC table (exact for tables, which are straight between points). For per-component results, each
   component becomes its own row, read by CRC, and the library joins the rows back to the asset. On an
   event-based route every kind of CRC curve works exactly.

Nothing is required of CRC. Four small, general additions would make the library smaller and exact
where it is not today (section 5): a jump in a table, a shift of any impact's input, a weighted sum of
any impacts, and a recorded origin for a derived impact. Each stands on its own.

The idea was built in this repository without changing CRC, and it works: through CRC, the components
of one substation reproduce the single-curve loss to a relative difference of at most 2.1e-16 per
synthetic year (Section 7). The same work also showed the limits. No component damage curves from a
published source were found, and the study had one water depth per site. With those inputs, the
components add bookkeeping and the ability to express a measure on one part, but no new physics.

## 2. The problem, with one worked example

**Terms.** A *depth-damage function* (in CRC, an `Impact` whose input is a depth and whose output is a
`Ratio`) gives the *damage ratio*, the fraction of replacement value lost, at a water depth. *Depth
above ground* is the water depth measured from the ground surface at the asset, which is the hazard
quantity the study uses (CRC's `DepthAboveGround` measurement). A component's *height* is the
elevation of its lowest damageable point above that ground.

**The example.** This is an illustration computed for this document with the repository's code; it is
not a result of the study. Its inputs are the following:

- A made-up site worth $1,000,000, the value the repository's component tests use
  (`tests/flood/test_fa_components.py`, `VALUE`).
- Four water depths: 0.2, 0.6, 1.5 and 2.5 m above ground. The first three are the wet depths of the
  tests' made-up catalogue; 2.5 m was added here.
- One published whole-substation curve: the aggregated substation curve of Williams et al. 2025
  (J. Flood Risk Manag. 18(2):e70045, Data S4, "maximum hazard condition"), as tabulated in the
  repository: damage ratio 0 at 0 m, 0.334 at 0.5 m, 0.484 at 1 m, 0.648 at 2 m and 0.755 at 3 m, held
  at 0.755 to 6 m (`src/flood_lab/curves/curves.yaml`, id `williams_substation_max`).
- Three components with the study's main value shares: control house 0.373, switchgear 0.376,
  transformers 0.251. They are an assumption, not New York data, built as follows
  (`src/flood_lab/risk/component_shares.py`; every unit cost and quantity is checked by a test against
  the quoted passage of the source):
  - *Unit costs:* the Transmission Cost Estimation Guide for MTEP24 of MISO, the system operator for the
    US Midcontinent: circuit breakers, disconnect switches, bus supports, voltage transformers, the
    control enclosure, relay panels, control cable, conduit and trench, and power transformers per MVA
    (tables 2.3-2 onward, with page numbers in the facts file).
  - *Equipment list (assumed):* MISO's own template for a new 138 kV substation with six positions,
    read as two line and four transformer positions on a breaker-and-a-half bus, with four power
    transformers of 93 MVA each, the design of a New York area substation described in a public
    regulatory filing, applied to the example by analogy.
  - *Mapping to the three components:* control house = enclosure, relays, control cable, conduit and
    trench; switchgear = breakers, switches, bus supports and voltage transformers, each with its
    foundation; transformers = power transformers at the guide's cost per MVA.
  - *Shared costs* (site work, structures, land, engineering, contingency, financing) are allocated
    pro rata, so they do not move the shares; and all prices come from one guide with one dollar
    basis, so the price year cancels.
  - *Stand-ins:* the guide has no 138/27 kV transformer, so its 138/69 kV cost per MVA is used; the
    27 kV feeder switchgear of an area substation is left out (added only in a sensitivity).
  - *Sensitivity:* equal thirds.
  - *Another basis:* the Hazus earthquake model gives a substation's subcomponents as fractions of its
    value (transformers 68%, circuit breakers 26%, disconnect switches 3%, read from a secondary copy of
    the Technical Manual 5.1 table). Its scope differs: yard equipment only, with no control house, and
    built for earthquake loss. This package keeps the MISO-based shares and names both.
- Heights: switchgear 0.9144 m (3 ft), from Hazus-MH 2.1 Flood Technical Manual, Table 7.9,
  footnote 2 ("Assumes electrical switch gear is located 3-feet above grade."); control house and
  transformers 0 m, which are placeholders.
- A component rule, used for the illustration only: each component reads the whole-substation curve
  at the depth minus its own height. This is the rule Hazus states for utility components ("depth
  minus equipment height", Flood Technical Manual Eq. 9-1), applied to a substation by analogy.
  Section 4 explains why the study's main rule is different.

The command, run from the repository root (it takes about a second):

```sh
uv run --extra flood python - <<'EOF'
import numpy as np
from flood_lab.risk import components as comp, crc_adapter, measures

V = 1_000_000.0                       # value of the made-up site, USD (as in the tests)
D = [0.2, 0.6, 1.5, 2.5]              # water depth above ground at the site, m
pts = {e["id"]: e for e in crc_adapter.load()["substation_curves"]}["williams_substation_max"]["points"]
parts = comp.components_for("miso")   # shares 0.373 / 0.376 / 0.251; heights 0 / 0.9144 / 0 m

def tab(points):                      # the CRC impact: crc_framework.Impact.tabulated, depth above ground
    return crc_adapter.impact({"id": "x", "datum": "above ground", "points": points})

def loss(curves):                     # USD per component at each depth, from CRC's Impact.evaluate
    return {c.name: c.share * V * np.asarray(tab(curves[c.name]).evaluate(np.array(D)), float) for c in parts}

single = V * np.asarray(tab(pts).evaluate(np.array(D)), float)
base = comp.component_curves(pts, "eq9_1", parts)        # each component reads r(d - its height)
raised = comp.with_raise(base, "switchgear", 0.3)        # switchgear raised a further 0.3 m
for name, curves in (("composite", base), ("switchgear +0.3 m", raised)):
    per = loss(curves)
    print(name, {k: np.round(v, 2).tolist() for k, v in per.items()}, "total", np.round(sum(per.values()), 2).tolist())
print("single asset-level curve", np.round(single, 2).tolist())

blend = comp.collapsed(base, parts)                      # alternative (a): one blended table
print("blended table at D", np.round(V * np.asarray(tab(blend).evaluate(np.array(D)), float), 2).tolist())

target = sum(loss(raised).values())                      # which whole-asset raise h gives the same loss?
hs = []
for d, want in zip(D, target):
    lo, hi = 0.0, 3.0
    for _ in range(60):
        h = (lo + hi) / 2
        got = V * float(np.asarray(tab(measures.raise_equipment(blend, h)).evaluate(np.array([d])))[0])
        lo, hi = (h, hi) if got > want else (lo, h)
    hs.append(h)
    print(f"depth {d} m: whole-asset raise matching the switchgear raise = {h:.4f} m")
moved = V * np.asarray(tab(measures.raise_equipment(blend, hs[2])).evaluate(np.array(D)), float)
print(f"whole asset raised {hs[2]:.4f} m", np.round(moved, 2).tolist())
EOF
```

Every damage ratio in it comes from CRC's `Impact.evaluate` on an `Impact.tabulated`; the repository's
code only builds the tables. The output, in US dollars, rounded to the dollar:

| Depth above ground | 0.2 m | 0.6 m | 1.5 m | 2.5 m |
| --- | --- | --- | --- | --- |
| Control house (share 0.373, at 0 m) | 49,820 | 135,738 | 211,065 | 261,594 |
| Switchgear (share 0.376, at 0.9144 m) | 0 | 0 | 135,133 | 217,922 |
| Transformers (share 0.251, at 0 m) | 33,586 | 91,506 | 142,287 | 176,351 |
| **Asset, sum of components** | **83,406** | **227,244** | **488,485** | **655,867** |
| Asset, the same with the switchgear raised a further 0.3 m | 83,406 | 227,244 | 425,029 | 637,382 |
| Asset, whole-substation curve read at the depth, no components | 133,600 | 364,000 | 566,000 | 701,500 |

Four things can be read from it.

1. **A raise of one component is not a raise of the asset.** Raising the switchgear by 0.3 m changes
   nothing at 0.2 m and 0.6 m, because the switchgear is dry there either way, and lowers the loss at
   1.5 m and 2.5 m. The script searches, at each depth, for the raise of the whole asset that gives the
   same loss. The answer is 0 m at 0.2 m and 0.6 m, 0.2131 m at 1.5 m and 0.1439 m at 2.5 m. No single
   raise of the asset's curve reproduces the measure. Raising the whole asset by 0.2131 m, the value
   that matches at 1.5 m, would give $0 at 0.2 m and $161,360 at 0.6 m, where the switchgear raise
   changed nothing.
2. **The components can be blended into one curve, at a price.** When all components see the same
   depth, the share-weighted sum of their curves is itself a function of depth. The script builds it as
   one table (`blend`, from the repository's `components.collapsed`), and CRC evaluates it to the same
   four totals. The component losses are then gone, and every measure needs a new blended table built
   outside CRC.
3. **Heights can be counted twice.** The bottom row is far above the composite row at shallow depths
   ($133,600 against $83,406 at 0.2 m). One reason is that a published whole-substation curve already
   contains assumptions about where the equipment stands. Hazus's substation table is the plain case:
   its footnote assumes the switchgear 3 ft above grade. Reading such a curve again at "depth minus
   height" counts the height a second time. The study's main rule avoids this (Section 4, decision 2),
   and the illustration above deliberately does not.
4. **The arithmetic itself is small.** Each component's loss is the share times the value times the
   ratio from its curve. Its curve is a shifted copy of another curve. The asset is a sum. What is
   missing in CRC is a place to state these facts once, so that they are checked and reported
   together.

## 3. Alternatives considered

Seven routes were considered. Routes (a), (b) and (f) were built or used in this repository. Route (e)
was found in CRC's own contract files while this package was being written. Route (g), chosen on
2 December 2026, combines (a) and (b) in a library and supplies what each lacks.

**(a) One blended curve per asset, built outside the framework.** The user computes
W(d) = Σ s_k f_k(d − h_k) and sends it to CRC as one `Impact.tabulated`.

- *Gives:* no change to CRC, and every CRC route works on it: evaluation at return periods,
  `expectation` and `pushforward`. For curves that are linear between points the result is exact. The
  sum of piecewise-linear functions is linear between consecutive points of the union of their knots.
  The repository's `components.collapsed` does this, and a test compares it with the three components
  evaluated separately through CRC at 1,201 depths from 0 to 6 m, to a relative tolerance of 1e-12
  (`test_collapsed_table_equals_the_composite_through_crc`).
- *Costs:* the component losses are lost, so there is no answer to "which part fails first". Every
  measure means a new blended table. It works only for tabulated curves, not for `sigmoid`, `binned` or a
  built-in model. It assumes one depth for all components. CRC records an anonymous table with no
  trace of the shares and heights.
- *Status:* part of the chosen design: the library's route for asset totals (route (g), section 5).
  The library records the shares, heights and parents' hashes that CRC's record of the table lacks.

**(b) Each component as a separate asset, valued at its share.** The asset table gets one row per
component under an id such as `site#switchgear`, with value = share × asset value and its own impact.
The sum back to the site is done afterwards.

- *Gives:* per-component results today. In crc-sdk's return-period route, `ContextualImpact` can pick
  each row's impact from a column (crc-sdk `docs/evaluation.md`, "Calibrate your own cases"). In the
  event route of this repository, each component is one exposure of an event-loss table with its own
  impact.
- *Costs:* the parent is encoded in a made-up id, because crc-sdk asset ids must be unique and there is
  no parent column (crc-sdk `docs/sources.md`, "Define asset inputs": "IDs must be unique and
  non-null"; constructor in `crc_sdk/contracts/api/public-api.json`, `Assets`). Every user writes the
  join back to the asset and the check that the parts add up. A height still means rebuilding the
  table by hand. On the return-period route, adding component responses at the same return period is
  only right when the components share one intensity.
- *Status:* part of the chosen design: the library's route for per-component results (route (g)). The
  library supplies the parent link and the add-up check that this route lacks when done by hand.

**(c) A component table joined to the asset table, with height shift and share applied inside the
framework.** This was the first proposal. Assets keep their unique ids. A second table lists components with
a parent id, a share, a height and an impact case. crc-sdk evaluates each component and the asset, and
reports both. The arithmetic uses two crc-framework operations, shift and weighted sum.

- *Gives:* per-component and per-asset results in one result with a recorded check. Shares and heights
  are stated once as data. The operations work for any impact kind that can support them, not only
  tables, and a measure is a declared change.
- *Costs:* a new input type in crc-sdk, two operations in crc-framework, new output columns, and
  validation of all of these; an interface the CRC team would design and keep, usable only after a
  release. The return-period route needs a stated rule for per-component intensities (Section 8).
- *Status:* not chosen for now (2 December 2026). Route (g) gives the same results with CRC's released
  calls. The two operations remain on the list of additions offered to CRC (section 5).

**(d) Shift the hazard instead of the curve.** Each component receives its own intensity, d − h_k, and
keeps its curve unchanged.

- *Gives:* the impact stays as published. This is how Hazus writes the rule ("depth minus equipment
  height"). It extends naturally to components at different ground levels or places, where each
  component simply has its own intensity. For a quantile curve, subtracting a constant from every
  quantile is exact, because quantiles commute with increasing transformations.
- *Costs:* the shifted intensity is no longer depth above ground. It is depth above the component's
  base, a different quantity. CRC checks that an impact's input measurement matches the variable it is
  given, and treats relabelling as no substitute for a conversion (crc-framework `docs/measurements.md`:
  "Relabelling an elevation or a unit cannot perform a datum transformation or numerical unit
  conversion"). Negative values (d < h_k) fall outside every depth-damage table that starts at 0, and
  CRC refuses them (Section 5). So the hazard side would need a floor at zero, which puts a point mass
  into a quantile curve. It also moves a fact about the asset into the hazard, which other responses
  of the same evaluation share.
- *Status:* not chosen. Where both are defined, the numbers are identical to (c). This repository made
  the same choice before, for buildings. Hazus building curves are indexed by depth above the first
  floor, and `src/flood_lab/risk/metrics.py` (`building_impact`) rewrites each one onto depth above
  ground by moving its knots by the first-floor height, rather than shifting the hazard.

**(e) The framework's spatial-combination policy, extended to components.** crc-framework 1.1.0
ships a contract for an application-layer combination of point exposures
(`python/crc_framework/contracts/impact/schemas/spatial-combination-policy-1.0.schema.json`). It has
a stage `impact`, defined as "sum w_i f_i(x_i)", a weight basis `provided` with a required "declared
meaning of the weights, for example asset_value", and a coverage rule: `require_full`, or
`covered_only`, which "normalizes over covered contributors and reports the uncovered fraction".

- *Gives:* an existing contract for a weighted combination at the impact stage (its only reducer in
  version 1 is `weighted_mean`), with one intensity per contributor. Per-component intensities and a declared weight meaning would come
  without inventing new vocabulary.
- *Costs:* it is written for spatial support (area weights, aligned point exposures). It has no height
  and no parent-child table. In v1.1.0 it exists as a schema with fixtures, and no public Python call
  uses it: it does not appear in either package's `public-api.json`, and a search of the
  crc-framework-rs crates found no use outside the contract tools.
- *Status:* not chosen as the design, but it may be the right home for the weighted sum. This is
  question 1 in Section 8.

**(f) Leave it in user code or an extension.** This is the state today. The study's event-loss
extension already sums any set of exposures per synthetic year.

- *Gives:* no change to CRC.
- *Costs:* CRC's evaluation validation, which recomputes each named response to a relative tolerance
  of 1e-12 (crc-sdk `docs/evaluation.md`), does not cover the sum or the shares. Provenance of the
  shares and heights stays outside the saved result, and every user repeats the join.
- *Status:* superseded by (g), which is this route made reusable: its tables specified, its checks
  recorded.

**(g) A thin library on CRC's released calls (chosen, 2 December 2026).** The component tables, their
checks and the join back to the asset live in a library, `crc-assets`. Every curve is read by CRC.

- *Gives:* usable now with crc 1.1.0; any asset taxonomy CRC has or plans is taken as it is; CRC's own
  refusal to read a curve outside its range, its measurements and units, and every probability figure
  are inherited, not copied (`placement-alternatives.md`, section 3). The CRC team reviews an idea
  instead of a patch.
- *Costs:* four narrow gaps (section 5): a jump in a compiled table is approximated over 1 mm; a curve
  that is not a table cannot be shifted or summed into one curve, so such components work on the event
  route only; CRC's record of a compiled table does not name its parents; CRC's evaluation checks do not
  cover the sum over components. The library must be re-checked at each CRC release, and its loops run
  in Python.
- *Status:* chosen.

## 4. Decisions taken

Each decision states what was decided, why, and what evidence would change it.

1. **Height is measured from the ground surface at the asset, the same reference as the hazard's
   depth above ground, to the component's lowest damageable point.** *Why:* the study's hazard is
   CRC's `DepthAboveGround`, and Hazus states equipment heights "above grade". A vertical datum
   (sea level) would require a ground elevation per asset and a datum conversion, which CRC keeps
   separate (crc-framework `docs/measurements.md`). *Would change it:* a hazard given as water-surface
   elevation. The height would then be an elevation on a stated datum, and the shift would apply to
   elevation.
2. **A component's curve must be on depth above the component's own base. A curve that already
   contains equipment heights is used with height 0.** *Why:* the double count of Section 2, point 3.
   The study's main rule therefore gives every component the site's single published curve with no
   shift ("shared curve"). Under that rule the components reproduce the single curve exactly. The
   "depth minus height" rule is kept as a sensitivity and reported with its cause. *Would change it:*
   component curves from a source that states their reference level.
3. **A component's value is given in one of three forms, and the shares that result are checked.**
   The forms are a share of the asset's value; an absolute value; or a quantity times a unit cost.
   Every form supplied is stored; when values or quantities are given, the shares are derived from them
   and the asset's value is their sum, unless the asset table gives a value, in which case the two must
   agree within 1e-9 relative or the row is refused. *Why:* detailed users hold component values (a
   facility model with user-specified component values; a component flood model priced from cost
   lists; quantities in a building performance model, section 6.1), while defaults for a type of asset
   are shares. **Shares, given or derived, are non-negative and sum to 1 within 1e-9. Anything else is
   refused with an error, and nothing is normalised silently.** *Why:* the asset's result is a damage ratio of the asset's value
   only if the shares sum to 1. Silent normalisation would hide a missing component. The repository
   uses 1e-12 (`components.check_shares`). Its equal-thirds shares, written to CSV with 12 significant
   digits, sum to 0.999999999999, which passes 1e-12 by a margin of about 1e-16 (record
   `site/flood/tests/records/fa.json`, check "three components…", `share_sums`). That is too tight for
   shares read from text, hence 1e-9. *Would change it:* users with shares rounded to two or three
   digits. An explicit `normalize=True` option, recorded in the result, would then be better than a
   looser tolerance.
4. **Refused with an error:** a share or height that is not finite; a negative share; a negative height
   in the component table (first version, see Section 5); two rows with the same (asset, component)
   pair; a component whose asset is not in the asset table; a component impact whose input measurement
   differs from the evaluated variable's (CRC already checks this for every impact); a weighted sum of
   impacts whose input or output measurements differ, including a ratio in percent mixed with a ratio
   as a fraction; in the response and protection tables, a row whose asset or component is unknown,
   two rows for the same component and hazard, the reserved modifier kind `intensity_scale`, and a
   value or quantity given together with a share that disagrees with it. *Why:* CRC lets one impact use another's result "only when its input measurement
   matches, including units and scientific qualifiers" (crc-framework `docs/impact-contracts.md`), and
   relabelling a unit "cannot perform a … numerical unit conversion" (crc-framework
   `docs/measurements.md`); the framework "checks the input measurement and context against the
   calibrated model" (crc-sdk `docs/evaluation.md`). *Would change it:* nothing foreseen. These are
   the rules CRC applies to impacts today, extended to the new operations.
5. **Missing components and missing values.** An asset with no component rows is evaluated as an
   ordinary asset with its own impact, so one evaluation can mix composite and plain assets. This study
   has 16,827 buildings and 4 substations in one portfolio (`docs/briefs/how-crc-is-used.md`). A
   component with no intensity (no match, source unavailable) gets CRC's typed failure, as an unmatched
   asset does today (`crc_sdk/contracts/api/public-api.json`, semantics `spatial_default`: "unmatched
   assets retained with typed failure"). The asset row is then a failure too, not a partial sum. The
   components that succeeded are still reported. *Why:* a partial sum read as a total understates the
   loss with no warning. *Would change it:* a use that wants partial sums. The spatial-combination
   contract's `covered_only` rule (normalise over what is covered, report the uncovered fraction) is the
   model to follow then.
6. **Results are reported per component and per asset, in one result.** Each component row carries the
   component's damage ratio of its own value, its share, and its *contribution* (share × ratio), so
   that a ratio of a component's value is never mistaken for a ratio of the asset's value. The asset
   row's damage ratio is the sum of the contributions. The result records a check that each asset row
   equals the sum of its component contributions to a relative 1e-12. That is the tolerance CRC's
   validation already uses when it recomputes named responses (crc-sdk `docs/evaluation.md`). *Why:*
   both answers are needed (Section 1), and the check makes a component model auditable. *Would change
   it:* output size. With many components per asset, the component rows could become opt-in.
7. **Measures come in two classes.** *Component measures* change one component: raising it by Δ is a
   further shift by Δ (shift composes: shifting by h and then by Δ equals shifting by h + Δ); dry
   floodproofing, anchoring or a stronger build is a new impact case for that component. Raising the
   whole asset shifts every component by Δ. *Site protection* (a perimeter wall, a levee, a flood
   barrier) belongs to the asset, not to its components: it is a threshold on the hazard at the asset,
   applied before any component is read. While the hazard stays below the protection level every
   component is dry; once it is overtopped every component reads the hazard unchanged. Each measure is
   recorded by name in the result's metadata, as a `ContextualImpact` case is recorded today, so that a
   saved evaluation states what it changed. *Why:* a wall protects everything behind it at once, and
   writing it into each component's curve would repeat one fact many times and let the copies
   disagree. A commercial exposure format already holds flood protection as a site-level field
   (section 6.1), and the flood study applies its wall the same way: the site is dry until the water
   passes the wall's level. *Would change it:* protection that covers only some components (a raised
   plinth under one transformer is a component measure, a shift, not site protection).
8. **Equivalence checks prove the composite equals the hand computation.** These checks passed in this
   repository (Section 7) and are proposed as the acceptance tests of an implementation:
   - (i) With every component on the same curve and shares summing to 1, the asset equals the
     single-curve result per event, to a relative 1e-12.
   - (ii) The mean of the asset's annual losses equals the sum of the components' means.
   - (iii) The blended table equals the components evaluated separately (alternative (a)).
   - (iv) A hand-worked case of the "depth minus height" rule: below 0.9144 m, the asset loss is
     (1 − switchgear share) × value × r(d); above it, the switchgear term reads r(d − 0.9144).
   - (v) Raising every component by Δ equals raising the asset's single curve by Δ.
   - (vi) Under the shared-curve rule, raising one component avoids exactly its share of what raising
     the whole asset avoids.
   - (vii) No one-component measure avoids more than the same measure on the whole asset.
   - (viii) *Proposed, not yet run.* A composite of a control room damaged from the ground and
     equipment 3 ft above it, compared with the Hazus flood model's whole-substation curve, whose
     defaults assume exactly those two parts; the residuals are reported, not forced to zero.

   *Why:* each check has an answer known without the new code. *Would change it:* nothing. These checks
   are cheap and should stay.
9. **A component's response to the hazard is stated per hazard, in its own table.** The table is keyed
   by asset, component and hazard, and each row holds an impact case (which curve), a modifier kind, its
   value and unit, and the modifier's source. The kinds in the first version are `none` and
   `intensity_shift`: for flood the shift is the component's height (decision 1), in the unit of the
   hazard's length. For hail or earthquake the component's attribute is a choice of curve (glass build,
   anchorage), which the impact case carries, with no numeric modifier. A third kind, `intensity_scale`,
   is reserved and refused in the first version. *Why:* across the systems read, height is a flood fact;
   for other hazards the attribute that matters is discrete (section 6.1). One table lets a component
   carry a different curve for each hazard without a flood-only column. *Would change it:* a hazard for
   which a source uses a per-component scale of intensity; none was found.
10. **Dependence between components is a declared rule, not an assumption left implicit.** On the event
    route each component reads its own intensity in the same event, which is correct wherever the
    components stand. On the return-period route, adding component responses at one return period is
    right only if the components share one intensity. Components whose locations fall in different cells
    of the hazard are therefore refused on that route, unless the user declares that their intensities
    move together (`dependence = "comonotonic"`), and the declaration is recorded with the result.
    *Why:* the sum at one return period of intensities that need not occur together is not the asset's
    loss at that return period, and nothing in the result would show it. *Would change it:* a
    return-period route that carries a joint distribution of the intensities. The design covers
    components at one place; assets spread along a line or over an area, split into points and summed
    back, are a different case and out of scope.
11. **Three columns are reserved for later use and not computed in the first version:** `system` (the
    functional group, for example protection and control), `parent_component_id` (nesting, for example
    site, bay, equipment) and `coverage` (building, equipment and contents, stock, or other, for mapping
    to insurance coverage types). Damage is summed over the flat list of components, which does not
    depend on nesting. *Why:* function and recovery (which part takes the asset out of service) need
    exactly these hooks in the systems that model them, and reserving them now avoids a breaking change.
    Further hooks some sources use (redundancy groups, required counts, function thresholds, restoration
    cases) are not reserved: a column with no computation behind it invites inconsistent use. *Would
    change it:* a decision to model function (section 8, question 6).
12. **The component tables are published as a versioned specification**, separate from any code that
    reads them, with its own version and change list. *Why:* it lets the tables be adopted into CRC's
    asset input contract later, whichever placement is chosen now, without a redesign; exposure
    standards and model libraries kept apart from their engines are the precedent (section 6.1).

## 5. The interface that follows: the library `crc-assets`

**What the library relies on in CRC 1.1.0, checked.**

| Piece | In 1.1.0 | Where checked |
| --- | --- | --- |
| Tabulated impact, linear between points, refusing values outside its domain | yes: `Impact.tabulated(points, input=, output=)`; the Python constructor writes `"outside_domain": "error"` | crc-framework `python/crc_framework/_impacts.py` (`tabulated`); `contracts/api/public-api.json` (`Impact`) |
| Other impact kinds | `linear`, `sigmoid`, `binned`, `builtin`; operations `evaluate`, `expectation`, `pushforward`, `to_json`, `from_json` | crc-framework `contracts/api/public-api.json`, `Impact.methods` |
| Shift of an impact's input | no | same file: no such method; `dir(crc_framework.Impact)` of the installed 1.1.0 |
| Sum or weighted sum of impacts | no (no method, no `+` or `*` on `Impact`) | same file and the installed package |
| Clamp outside the domain for tables | in the definition contract (`outside_domain`: `clamp` or `error`, default `clamp`), not in the Python constructor | crc-framework `contracts/impact/schemas/impact-definition-1.0.schema.json`, `model_tabulated` |
| Step interpolation for tables | in the definition contract (`linear`, `step_left`, `step_right`), not in the Python constructor | same schema |
| Provenance of a derived impact | in the definition contract (`origin` kind `derived`, "Coefficients derived from parent definitions"), not a constructor argument | same schema, `origin_derived` |
| Weighted combination at the impact stage | a contract schema only (see Section 3 (e)) | crc-framework `contracts/impact/schemas/spatial-combination-policy-1.0.schema.json` |
| Different impact per asset | yes: `ContextualImpact` with a `ResponseContext` bound to a column | crc-sdk `docs/evaluation.md`; `crc_sdk/contracts/api/public-api.json` (`ContextualImpact`) |
| Asset table | `Assets(data, id_column=, location=, columns=)`; ids unique and non-null; no parent | crc-sdk `docs/sources.md`; `public-api.json` (`Assets`) |
| Component table, component rows in results | no | crc-sdk `public-api.json`: no such export |
| Substation as a built-in asset type | no: `AssetType` has residential, commercial, industrial, agricultural building, transport, roads, agricultural land | crc-framework `contracts/api/public-api.json` (`AssetType`) |

The refusal outside the domain was observed on the installed packages with this snippet, which runs as
shown (existing code, crc-framework 1.1.0):

```python
import crc_framework as cf
import numpy as np

d = cf.DepthAboveGround(unit=cf.LengthUnit.METRE)
f = cf.Impact.tabulated([(0.0, 0.0), (1.0, 0.5), (2.0, 0.8)], input=d, output=cf.Ratio())
for x in (-0.1, 2.5):
    try:
        f.evaluate(x)
    except cf.ImpactError as e:
        print(x, e.code)                  # -0.1 out_of_domain; 2.5 out_of_domain
try:
    f.evaluate(np.array([0.5, 2.5]))      # one bad value refuses the whole array
except cf.ImpactError as e:
    print("array", e.code)                # array out_of_domain
print(f.evaluate(2.0))                    # 0.8: the domain's ends are inside
```

**The two operations.** The library implements both for tables, using only `Impact.tabulated`; for
other kinds of curve they are the additions offered to CRC. Their definitions are the same either way.

*Shift.* Let f be an impact with input measurement m, output o, and domain [a, b]. Let h be a finite
number in the unit of m, and let `below` be either a number in the unit of o or the word "error".

    (shift_h f)(x) = f(x − h)     for a + h ≤ x ≤ b + h
                   = below         for x < a + h   (if below is a number)
                   → error         for x < a + h   (if below = "error"), and for x > b + h

- *Input and output.* The input measurement and output measurement are unchanged. The shifted impact
  is still a function of depth above ground.
- *Below the curve's first point.* This is the case that matters: the component is dry. For a
  depth-damage curve, `below = 0`. If f(a) > 0, the shifted function jumps from `below` to f(a) at
  x = a + h. It is right-continuous: the value at a + h is f(a), so a component the water just reaches
  takes the curve's first damage. A CRC table cannot hold this jump (it refuses two points at one depth,
  observed on 1.1.0), so the library, like the repository,
  because `Impact.tabulated` is linear only, so it places two knots 1 mm apart
  (`measures.STEP_M = 0.001`).
- *Above the curve's last point.* The same rule as f's own: an error for a table built in Python today.
  The domain moves up with h. The repository's version keeps the original upper end b instead, so that
  a measure is refused at exactly the depths the baseline is refused (`measures.raise_equipment`). That
  is a choice for comparing measures, not part of the definition. It could be an option.
- *Zero and composition.* shift_0 f = f, and it should return the same impact, with the same `sha256`,
  so that a zero measure is visibly no change. shift_Δ(shift_h f) = shift_(h+Δ) f.
- *Negative shift.* (shift_h f)(x) = f(x + |h|). The curve moves down, and its domain becomes
  [a − |h|, b − |h|]. This is well defined and needed elsewhere: Hazus building curves have points below
  the first floor. But a component below ground cannot be described with a depth-above-ground input,
  because the input cannot go below 0. The operation allows it; the library's component table refuses
  negative heights in the first version (decision 4).
- *Integration.* `expectation` and `pushforward` of a shifted table are exact, because the shifted
  table is again a table. For other kinds, the shift is a change of variable that the core can carry
  exactly.
- *Identity.* The result records f as its parent and h as its parameter (the contract's `derived`
  origin).

*Weighted sum.* Let f_1 … f_n (n ≥ 1) be impacts with identical input and output measurements and
domains D_k, and let w_1 … w_n be finite numbers ≥ 0.

    (Σ w f)(x) = w_1 f_1(x) + … + w_n f_n(x)      for x in D_1 ∩ … ∩ D_n
               → error                             outside that intersection

- *Tables.* When every f_k is a linear table, the result is a linear table on the union of the knots,
  and it is exact. With jumps, both sides of each jump are kept.
- *Other kinds.* `evaluate` is exact. `expectation` is exact whenever each term's is, by linearity:
  E[Σ w_k f_k(X)] = Σ w_k E[f_k(X)]. `pushforward` needs the sum as one function. That is exact for
  tables; otherwise, where the core has no exact method, it raises its existing capability error
  (`exact_method_unavailable`, crc-framework `docs/python.md`) instead of approximating.
- *Weights.* The framework requires only finite non-negative weights. Requiring them to sum to 1 is
  the library's rule for composite assets (decision 3), because a general weighted sum has other uses. A
  zero weight is allowed. An empty list, a negative weight and mismatched measurements are refused.
- *Not covered.* A sum over components at different depths, Σ w_k f_k(x_k), is not a function of one
  input, so it is not an `Impact`. The library does it on its per-component route (each component read
  at its own depth, then joined), or it could belong to the impact-stage
  combination of the spatial contract.

**The library's calls (PROPOSED; only the calls marked "exists" are real).**

```python
# PROPOSED: crc_assets is a library that does not exist yet. Names are placeholders for discussion.
import crc_framework as cf
import crc_assets as ca

depth = cf.DepthAboveGround(unit=cf.LengthUnit.METRE)
r = cf.Impact.tabulated(points, input=depth, output=cf.Ratio())     # exists

spec = ca.read(                                                     # checks every rule of section 4
    components="components.parquet",
    responses="component_responses.parquet",
    protection="protection.parquet",
    assets=sites,                                                   # CRC's asset table, unchanged
    curves={"substation": r},                                       # any CRC impact, any kind
)

# Route 1, asset totals: one compiled CRC table per asset (tables only; other kinds are refused here).
compiled = spec.compile(hazard="flood")    # {asset_id: cf.Impact}; parents' hashes in spec.provenance
# Each compiled table is an ordinary CRC impact, used through ContextualImpact as today (exists).

# Route 2, per-component results: one row per component, read by CRC, joined back to the asset.
rows = spec.expand(hazard="flood")         # value = share x asset value; height and protection applied
losses = ca.evaluate(rows, depths)         # each component: cf.Impact.evaluate(depth - height) (exists)
result = ca.join(losses)                   # asset = sum of contributions; check recorded, limit 1e-12
```

Inputs, in three tables (decisions 3, 7, 9 to 11):

*Components*, one row per component:

| Column | Type and unit | Meaning |
| --- | --- | --- |
| asset id | string, must exist in CRC's asset table | the parent asset |
| component id | string, unique within its asset | the component |
| share | float, dimensionless, ≥ 0 | share of the asset's value; or give one of the next two |
| value | float, the asset table's currency, ≥ 0 | absolute value of the component |
| quantity, unit cost | float ≥ 0; float, currency per unit | value = quantity × unit cost |
| location (optional) | as for `Assets` | where the component stands; decision 10 applies |
| `system`, `parent_component_id`, `coverage` | string, nullable | reserved, not computed (decision 11) |

Derived or given, the shares of one asset sum to 1 within 1e-9.

*Component responses*, one row per component and hazard:

| Column | Type and unit | Meaning |
| --- | --- | --- |
| asset id, component id | strings, must exist in the components table | the component |
| hazard | string | the hazard the row applies to |
| impact case | string | names the component's curve: any CRC impact |
| modifier kind | `none` or `intensity_shift` (`intensity_scale` reserved) | how the intensity is changed before the curve is read |
| modifier value, unit | float; the unit of the hazard's intensity | for flood, the height above ground, ≥ 0 in the first version |
| modifier source | string | where the value comes from |

*Protection*, one row per asset and hazard, optional:

| Column | Type and unit | Meaning |
| --- | --- | --- |
| asset id | string, must exist in the asset table | the protected asset |
| hazard | string | the hazard |
| kind | `threshold` | every component is dry while the hazard is below the level |
| level, unit | float; the unit of the hazard's intensity | the protection level, for example a wall's height above ground |
| source | string | where the level comes from |

Outputs: the library's own result table, keyed like CRC's evaluation rows (asset, series, query
coordinate, response; crc-sdk `docs/evaluation.md`), with these columns:

| Column | Unit | On component rows | On asset rows |
| --- | --- | --- | --- |
| `asset_id` | none | the parent | the asset |
| `component_id` | none | the component | null |
| `share` | dimensionless | the share | 1 |
| hazard, impact case, modifier | as in the inputs | the component's response row | null |
| protection | as in the inputs | null | the asset's protection row, if any |
| response value | ratio of the component's value | the component's damage ratio | none |
| `contribution` | ratio of the asset's value | share × damage ratio | sum of the contributions |
| check | none | none | largest relative difference between the asset value and the sum (limit 1e-12) |

Money stays outside, as in CRC: the result carries ratios, and the asset table's value columns are
kept for the user to multiply.

**What CRC could add to make the library smaller (offered, not required).**

| Addition | What the library does without it |
| --- | --- |
| A jump in a table (two values at one depth, with a stated side) | Places two points 1 mm apart, and records that it did |
| A shift of an impact's input, for every kind of impact | Shifts tables itself; components with other kinds work on the per-component route only |
| A weighted sum of impacts, for every kind | Sums tables itself (exact); refuses other kinds on the compiled route |
| A recorded origin for a derived impact, with its parents' hashes (the definition contract already has the field) | Keeps the parents' hashes, shares and heights in its own provenance file |

Each can be taken or left on its own. If all four were taken, the compiled route would cover every kind
of curve exactly and the library would shrink to the tables, their checks and the join.

## 6. Comparison with other frameworks

This section summarises the background document of this package, `background-composite-assets.md`,
which describes the paths other frameworks have taken in full, with its sources. That document is
compiled from AI-generated research; this section rests first on its research note of 2026-12-01
(kept in this repository as `docs/research/composite-assets-prior-art.md`). The statements were read
from each framework's own documentation source and code, and from two FEMA manuals; nothing was run,
and the note is unverified until someone checks it against the sources. Versions read: Oasis LMF 2.5.10
with the OED exposure standard (changelog at 4.0.0); CLIMADA 6.2.0; the Hazus 7.0 Flood Model and
Inventory technical manuals (June 2025), the Hazus-MH 2.1 Flood Technical Manual and FAST 0.0.7; the
OpenQuake engine's development line after 3.26; Delft-FIAT 1.0.0.dev; pelicun, with release notes up to
3.9.0. "Not found" means not found in the files read, which is weaker than "absent".

| Framework | An asset with components? | A height per component? | Several damage functions on one asset, and how they combine |
|---|---|---|---|
| Oasis LMF with OED | No parent asset with parts. A location row carries four coverage values (building, other, contents, business interruption). The nearest route is one location row per component, linked by an optional text field. | The exposure standard has a first-floor-height field; the Oasis code and kernel documentation read do not use it (a model may read it in its own lookup). A per-item adjustment subtracted from the intensity exists for one footprint type. | One function per coverage. Its "weights" blend functions for an unknown attribute, not parts of one asset. Losses are summed to a chosen level; coverages of one location are fully correlated by default. |
| CLIMADA | No. One row per exposure point, with a value and one impact-function id per hazard. | Not found. | One function per row; rows are summed. Dependence only through the shared event. |
| Hazus (flood) | Utility "components" are separate inventory records. For a plant with structures at different heights the 7.0 manual says to add one inventory item per structure (s. 9.6.2). | Yes, per record: utility damage is read at "depth of water − equipment height" (s. 9.4.1, Eq. 9-2). | One function per record; record losses are summed. |
| OpenQuake | No. One asset has up to four cost types (structural, nonstructural, contents, business interruption). | Not found. | A taxonomy can map to several functions with weights that must sum to 1, combined as a weighted mean; this expresses doubt about which function applies, not parts. Loss types are summed. |
| Delft-FIAT | Partly. One row can hold several pairs of curve and maximum value ("components" such as structure and content). | One elevation per row, subtracted from the water depth and shared by every component of the row. | Yes, per row; the components' impacts are summed, with a column per component and a total. |
| pelicun (FEMA P-58 method) | Yes, for buildings: a hierarchy of component groups with quantities. | Not as a length: its offset is a storey index. | A fragility and consequence function per group; losses are summed; correlation between components can be set. |

**What the comparison says about this design.**

- *The construction is established; an open, checked parent record is not.* Among the open frameworks
  in the table, one record per component is the common route: it is what Hazus flood recommends, what
  Delft-FIAT's rows lead to, and what Oasis and CLIMADA would need. Two later research reports
  (section 6.1) show that a parent with components is common elsewhere: in the Hazus earthquake
  model's utility facilities, in commercial industrial-facility models, and in engineering and
  synthetic flood models. What none of the sources read shows is an open, user-facing parent record
  with a declared check that the shares sum to 1 and that the parts add back to the asset. That
  record, and its checks, is what this package proposes.
- *"Depth minus height" has precedent.* Hazus and Delft-FIAT both define the height rule this way.
  Neither lets several components of one asset carry different heights without splitting the asset
  into separate records.
- *Weights elsewhere are not value shares.* The weights in OpenQuake and Oasis are mixtures over which
  function applies to one asset. A reader who knows those tools should not read this package's shares
  that way, and the proposed weighted sum must be documented so that it is not mistaken for them.
- *A whole-asset curve may already contain a height.* The footnote to the Hazus-MH 2.1 whole-substation
  curve assumes switchgear 3 feet above grade. Shifting a component curve derived from such a curve
  would count that height twice. This is the note's reading of the manual, not a statement in it; it
  is the reason for decision 1 in section 4 (a curve that already contains equipment heights is used
  with height 0).
- *Dependence between components is outside this design.* Only pelicun models it (and Oasis between
  coverages of one location). Here the components of one asset meet the same event, and nothing else
  ties them.

Not established by the note: how real Oasis models use the first-floor-height field; the content of
Hazus Equation 9-1 (an image in the PDF) and of the software's damage-function tables; FAST's
calculation code; whether pelicun's demand expression can subtract a height.

### 6.1 Systems found by two further research reports (2 December 2026)

Two deep-research reports were added after this section was first written, one by Claude, which read
this package, and one by Gemini, which could not open it and is a general survey. Their findings,
with sources, are in `background-composite-assets.md` (the reports themselves are kept in this
repository under `docs/research/composite-assets-deep-research-*.md`). Both are web-sourced and unverified. Several of the systems below are commercial, and what is
said of them comes from product pages, brochures and articles, not from documentation of the
calculation. The Gemini report cites some secondary copies (a document-sharing site, a video, a
preprint site), so where the two disagree the Claude report is preferred.

| System | Parent with components? | How components combine | Relevance here |
|---|---|---|---|
| Hazus earthquake, utility facilities (Technical Manuals 5.1 and 6.1) | Yes, inside the model's library, not in the user's inventory | Subcomponent damage combined by Boolean fault trees to a facility damage state; an appendix gives each subcomponent's fraction of value | Holds both value shares (for loss) and logic (for function) for the same parts. Its substation fractions (transformers 68%, breakers 26%, switches 3%) were read from a secondary copy of the 5.1 table |
| Hazus flood, substation defaults (Inventory Technical Manual, Table 10-12) | Implicitly: the whole-substation curve assumes a control room damaged from 0 ft and equipment raised 3 ft | One curve | The published curve is already a two-part composite: the natural validation case for this design (section 6.2) |
| Moody's RMS industrial facilities model (product pages) | Yes, when the curves are built | Component curves "weighted according to their relative values" into facility curves | The same arithmetic as alternative (a), done by the vendor; users then adjust with secondary modifiers |
| Verisk (AIR) industrial facilities (press release, articles, exposure-format fields) | Yes, in the exposure: users may specify "the actual component and subcomponent values for each facility" | Component-based; business interruption through links between components | The closest exposure-level parent with component values. Site flood protection is a site-level field |
| XDI (concept documents only) | Yes: an archetype is "a graph of elements" with per-hazard thresholds such as floor height | Element damage "cascades up to dependent elements" | Height as one instance of a per-hazard threshold; no functions or splits published |
| INSYDE (open synthetic flood model for buildings, 2016) | Yes, within the model | Additive sum of component damages, valued with replacement costs from price lists | Open evidence that component-based flood curves can be built and validated; uses absolute costs, not shares |
| SYNER-G (European research project, 2013) | Yes: substation, macro- and micro-components | Series systems, then power flow | Function only; no value split |
| Oasis LMF with OED | Partly: a location with several buildings can be one risk (`NumberOfBuildings`, `IsAggregate`) | Buildings are identical copies | A parent of identical parts, not of parts with their own curves |
| CLIMADA (lines and polygons as exposure) | Yes, for space: a line or polygon is split into points and the impacts summed back to it | Sum | A spatial parent, different from components at one place |
| Deltares RA2CE | Networks: objects, links, network | Graph analysis for loss of connection | Shows where a sum of repair costs misses the main loss |
| OS-Climate physrisk | One asset with physical value and revenue | Separate damage and disruption | Argues against many rigid asset subclasses |
| IEC 61970 (CIM) | Yes: substation, voltage level, bay, equipment | Containment for naming only | A source of component identifiers and nesting, with no values or curves |

The correction to this package: the earlier statement that no framework has the parent link is true
only of the open frameworks in the first table, and only of a user-facing record. The construction
itself, a share-weighted sum of component curves, is established practice.

### 6.2 What the further research changes in this design

Each point is assessed here. The points marked "adopt" were written into sections 2, 4, 5 and 8 on
2 December 2026 (decisions 3, 7, 8 (viii) and 9 to 12; the three input tables of section 5). The arithmetic (a
share-weighted sum of component curves read at a transformed intensity) does not change.

| # | Change suggested | Assessment |
|---|---|---|
| 1 | Replace the one `height` column with a table keyed by component and hazard: an impact case, and a modifier of a declared kind (none; a shift of the intensity, as height is for flood; a scale) with its value, unit and source | **Adopt, reduced.** Height is a flood fact; for hail and earthquake the per-component attribute is a choice of curve (glass build, anchorage), which the impact case carries. Keep the shift and the impact case; list the scale as reserved until a hazard needs it, since no source shows a scale used per component |
| 2 | Accept a component's absolute value, or quantity times unit cost, as well as a share; derive the shares and keep the check on them | **Adopt.** Detailed users hold values (Verisk, INSYDE, FEMA P-58); archetype defaults hold shares. Shares are still never normalised silently |
| 3 | Treat a wall or barrier as protection of the whole asset, applied to the hazard before any component; keep raising and dry-proofing as component measures | **Adopt.** It answers an open question of section 8 and matches how the flood study already applies a wall (the asset is dry below the wall's level) |
| 4 | Make the dependence between components a declared rule: on the return-period route, components in different hazard cells are refused unless the user declares that their intensities move together, and that declaration is recorded | **Adopt.** The draft already says the sum is right only for one intensity; this turns the remark into a refusal |
| 5 | Reserve empty columns for function and downtime (system, nesting, redundancy group, required count, criticality, function threshold, restoration case, coverage) | **Adopt in part.** Reserve `system`, `parent_component_id` and `coverage`, which are cheap and have clear meanings (CIM nesting; insurance coverage types). Leave redundancy, thresholds and restoration to a note: reserving columns with no computation invites inconsistent use |
| 6 | Validate the composite against the Hazus flood substation curve (control room from 0 ft, equipment from 3 ft), with the residuals reported | **Adopt.** The strongest check available, and it uses the double-counting point of section 4 |
| 7 | State the value basis: the worked example's shares (control house 0.373, switchgear 0.376, transformers 0.251) come from MISO transmission unit costs and an assumed equipment list, and differ from the Hazus earthquake fractions (transformers 68%) | **Adopt.** The scopes differ (Hazus counts equipment; the example includes a control house), and the document must say which basis it uses and why. Both are assumptions for New York |
| 8 | State the data position precisely: no per-equipment substation flood curves were found; Hazus defaults and earthquake value fractions are the best anchors | **Adopt, with one correction.** The Claude report could not locate Williams et al. 2025; this repository holds that article and its data card (an expert-elicitation study, read from the article PDF on 27 November 2026), and its curves are whole-asset as well |
| 9 | Publish the component table as a versioned specification document, not only as library code | **Adopt.** The precedents are Oasis's separate exposure standard and pelicun's separate model library; it lets CRC adopt the table later without redesign |
| 10 | Spatially extended composites (lines and polygons split into points, CLIMADA) | **Out of scope, noted.** A different kind of parent; the design should say it covers components at one place |
| 11 | Function, fault trees and graphs (Hazus earthquake, SYNER-G, RA2CE, XDI) | **Out of scope for loss; noted** as the reason for the reserved `system` and nesting columns |

## 7. What was built here and what it showed

**The study.** This is a flood screening of four electrical substations and 16,827 buildings in
Brooklyn, New York, from rain. The hazard is a catalogue of 150 simulated storms, weighted to stand for
1,000 synthetic years. Water depth at each site comes from a hydrodynamic model. Loss per storm and per
asset comes from CRC's `Impact.evaluate`. Year sums come from an event-loss extension written in this
repository (`src/crc_event_loss/`, not reviewed by CRC's authors). Every mean and quantile comes from
CRC's `Distribution` (`docs/briefs/how-crc-is-used.md`).

**What the component prototype does** (`src/flood_lab/risk/components.py`, `fa_run.py`). It models
one substation, Hudson Avenue (138 kV, Con Edison), as the three components of Section 2. Each
component is one exposure of the event-loss table. Its value is share × the site's value; its impact
is its own `Impact.tabulated`; its intensity is the site's depth in each storm. CRC evaluates each
component, the extension adds the components of each year, and CRC gives every mean. The prototype runs
four published substation curves:

- Nirandjan et al. 2024, a Hazus-type curve;
- Williams et al. 2025, maximum and minimum hazard condition;
- Bor et al. 2026, high-voltage, anchored.

It runs both component rules, both share sets (the cost-based shares and equal thirds), and raises of
0.3 m and 0.9 m on each component and on the whole site. A run takes about 1.5 s.

**How it calls CRC, and what it does itself.** CRC: `Impact.tabulated` for every curve
(`risk/crc_adapter.py`); `Impact.evaluate` inside the extension's `EventLossTable.from_intensities`;
`Distribution.discrete` and `statistics(metrics=[Statistic.MEAN])` for every mean (`risk/metrics.py`,
`mean_of`). Done in the repository because CRC lacks it:

- the parent-child relation, as ids `site#component`;
- the shares as exposure values;
- the height shift and every measure, as rebuilt tables (`measures.raise_equipment`,
  `perimeter_wall`);
- the weighted sum as one table (`components.collapsed`);
- the sum per year, in the extension;
- the share check (`components.check_shares`).

One more workaround: CRC refuses a whole array when one value is outside a table, so the extension
re-evaluates value by value to keep the others (`src/crc_event_loss/_table.py`).

**Measured results** (`site/flood/data/fa/metrics.json` and `results.csv`, record
`site/flood/tests/records/fa.json` created 2026-12-01 on crc-sdk 1.1.0 and crc-framework 1.1.0, all
seven checks passed). The site's deepest storm depth is 0.504 m, and the site is wet (0.05 m or more)
in 26 of the 150 storms, 3.3% of synthetic years. The site value is $62.38 M, a placeholder.

| Curve | Expected annual loss, single curve | Shared-curve components | "Depth minus height" components (cost-based shares) |
| --- | --- | --- | --- |
| Nirandjan et al. 2024 | $23,039 | $23,039 | $14,383 (× 0.6243) |
| Williams et al. 2025, maximum | $234,382 | $234,382 | $146,324 (× 0.6243) |
| Williams et al. 2025, minimum | $100,387 | $100,387 | $62,671 (× 0.6243) |
| Bor et al. 2026 | $10,355 | $10,355 | $6,465 (× 0.6243) |

- **Shared-curve rule.** The components reproduce the single curve in every synthetic year. The
  largest relative difference over the four curves and both share sets is 2.13e-16, against a
  tolerance of 1e-12. The asset's mean equals the sum of the component means; the recorded largest
  relative difference is 0.
- **"Depth minus height" rule.** The whole is 0.6243 of the single curve with the cost-based shares,
  and 2/3 with equal thirds, in all four curves. That is 1 − the switchgear share: no storm reaches
  0.9144 m at the site, so the switchgear is dry every year. The cause is the rule, not the route.
- **Per component.** On the Nirandjan curve, shared rule, the expected annual loss is control house
  $8,592, switchgear $8,656 and transformers $5,792, which sum to $23,039.
- **Measures.** Raising the whole site 0.3 m avoids $18,824 a year. Raising only the control house,
  the switchgear or the transformers avoids $7,019, $7,072 or $4,732, which is exactly each share
  times $18,824. Raising all three equals the study's separate whole-site raise in all eight cases
  (two heights, four curves), within 1e-10 relative. No one-component measure avoids more than the
  whole-site raise.
- **Tests.** `tests/flood/test_fa_components.py` has 58 cases, and all 58 passed on 2026-12-01 with
  `uv run --extra flood pytest -q tests/flood/test_fa_components.py`. They cover the rules, the
  composite through CRC on a made-up catalogue, the hand-worked "depth minus height" case, the
  one-component raise as share × site raise, the blended table against CRC, reconciliation of the
  committed outputs, and the derivation of the shares.

**What is a placeholder or an assumption.** The component curves are placeholders. No source read for
the study gives per-component substation curves, and Hazus-MH 2.1 Table 7.9 is a whole-substation curve
with no component curves or value shares. The shares come from Midcontinent outdoor transmission unit
costs and an assumed equipment list, and they leave out the 27 kV feeder switchgear of a New York area
substation. Varied one item at a time, the switchgear share runs from 0.27 to 0.56. The heights of the
control house and transformers (0 m) are placeholders. The site value and the raise heights are
placeholders. Only the switchgear height of 3 ft is from a source.

**What it showed.** The route through CRC works today with workarounds, and the checks of decision 8
are cheap and exact. With one depth per site and no sourced component curves, the result under the
main rule is "a raise of one component avoids its share of a site raise". That holds by construction:
it is bookkeeping, not new physics. The value of components appears only with sourced component curves
and heights, or with per-component intensities.

## 8. Limits and open questions for the CRC team

1. **Which of the four additions would the CRC team consider, and in what form?** The weighted sum
   could be a new `Impact.weighted_sum` in crc-framework, or an extension of the impact-stage
   spatial-combination contract with a component weight basis (its `provided` weights already carry a
   declared meaning such as `asset_value`).
2. **Where should the specification of the tables live?** Near CRC, so that it could be adopted into
   CRC's asset input contract later, or apart with the library?
3. **Per-component intensities on the return-period route.** Decision 10 refuses components in
   different hazard cells on that route unless their dependence is declared. Is a declared rule the
   right form, or would the CRC team rather allow per-component locations on an event-based route only,
   which CRC does not have in 1.1.0?
4. **Domain and jumps.** Would the core expose `outside_domain` and step interpolation in the Python
   constructors? Both exist in the impact-definition contract. With them, a shifted table would be
   exact without the 1 mm ramp, and a below-domain value would not need a new argument.
5. **Site protection.** Decision 7 makes a wall a threshold on the hazard at the asset, applied by the
   library before any component. Would CRC want protection as a field of its own asset contract?
6. **Damage versus function.** This design adds damage ratios. Loss of function, which part's failure
   takes the asset out of service, is a logical combination, not a sum. Is that in CRC's scope at all?
   If it is, the component table should leave room for it.
7. **Provenance in the constructors.** The contract has a `derived` origin with parents, but
   `Impact.tabulated` takes no provenance. Would shifted and summed impacts record their parents
   automatically?
8. **Data.** No published per-component substation damage curves were found by this study. Does the
   CRC team know of any? Without them, the feature serves measures and reporting, not better estimates.

## 9. Pointers

Repository files (pointers only; the document above stands without them):

- `src/flood_lab/risk/components.py`: the components, the two rules, a one-component raise, the
  blended table, the share check.
- `src/flood_lab/risk/component_shares.py`: the cost-based value shares and their sweep.
- `src/flood_lab/risk/fa_run.py`: the composite as exposures of an event-loss table through CRC.
- `src/flood_lab/risk/measures.py`: raise, wall and dry floodproofing as modified tables (the shift
  done by hand).
- `src/flood_lab/risk/crc_adapter.py`: curves as `Impact.tabulated`.
- `src/flood_lab/risk/metrics.py`: `building_impact` (a curve moved onto depth above ground) and
  `mean_of` (CRC's mean).
- `src/crc_event_loss/_table.py`: the event-loss table and the value-by-value re-evaluation.
- `src/flood_lab/checks/fa_components.py`: the seven recorded checks and figures.
- `tests/flood/test_fa_components.py`: the 58 tests.
- `site/flood/data/fa/` and `site/flood/tests/records/fa.json`: committed results and the record.
- `docs/flood/reports/FA-components.md`: the full report of the prototype.
- `docs/flood/composite-assets-proposal.md`, `docs/briefs/composite-assets.md`: the earlier proposal
  and the short brief.
- `docs/algorithms.md`, entries 24 and 25: the rules as formulas.

Upstream files checked (tag v1.1.0):

- crc-sdk `docs/api-reference.md`, `docs/evaluation.md`, `docs/sources.md`,
  `crc_sdk/contracts/api/public-api.json`.
- crc-framework-rs `docs/impact-contracts.md`, `docs/python.md`, `docs/measurements.md`,
  `python/crc_framework/_impacts.py`, `python/crc_framework/contracts/api/public-api.json`,
  `python/crc_framework/contracts/impact/schemas/impact-definition-1.0.schema.json`,
  `python/crc_framework/contracts/impact/schemas/spatial-combination-policy-1.0.schema.json`.
