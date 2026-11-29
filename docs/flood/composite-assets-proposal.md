# Composite assets in CRC: a proposal (FA5)

Date: 2026-11-28 · requirement FA5, change CH-11, demo plan DP6 · prototype: `src/flood_lab/risk/fa_run.py`
(report `docs/flood/reports/FA-components.md`) · read against crc-sdk 1.1.0 and crc-framework 1.1.0.

Written for the maintainers of crc-sdk and crc-framework-rs. **It stays in this repository: nothing is sent
upstream** until Yuri has reviewed it (`local/upstream-review.md`, the repository's standing rule).

## The need

A substation is not one thing that floods. Its control house, switchgear and transformers stand at
different heights, hold different shares of its value, fail at different depths, and are the
targets of different measures: a utility raises the switchgear or floodproofs the control house, not
"the substation". The same holds for a hospital (plant room, wards, basement imaging), a water
treatment works, a port. A risk framework that knows assets only as single points with one curve cannot:

1. compute whole-asset damage from components that each have their own curve and value;
2. show that a component model reproduces a published whole-asset curve (or by how much it differs);
3. evaluate a measure applied to one component and compare it with a measure on the whole site;
4. report loss or function per component (which part fails first).

## What CRC 1.0 and 1.1 provide today

| Need | What exists | Where |
| --- | --- | --- |
| A depth-damage curve | `Impact.tabulated(points, input=..., output=Ratio())`, also `linear`, `sigmoid`, `binned`, `builtin` | crc_framework |
| Evaluate, integrate, push a law through it | `Impact.evaluate`, `expectation`, `pushforward` | crc_framework |
| Different curves for different assets | `ContextualImpact([(ResponseContext, Impact), ...])`, resolved per asset from a column | crc_sdk `evaluation.md`, "Calibrate your own cases" |
| Assets | `Assets(table, id_column=..., location=..., columns=...)`; **ids must be unique**, one row per asset | crc_sdk `sources.md` |
| Responses at assets | `dataset.evaluate(assets).return_periods([...]).impact(name, impact, variable=...)`, one row per asset, series, query coordinate and response | crc_sdk `evaluation.md` |
| Built-in damage by asset type | `Impact.builtin(BuiltinImpact.INUNDATION)` with `InundationContext(region, asset_type)`; `AssetType` has residential, commercial, industrial, agricultural, roads, transport: no substation, no component | crc_framework |

What the prototype found it could do **without any change to CRC**:

- **Components as separate exposures.** Each component is its own exposure (`site#component`), with value
  share × site value and its own `Impact.tabulated`; CRC evaluates each, and the sum by site happens
  outside CRC (here in the lab's event-loss extension, `crc_event_loss`, by component id). This passes
  FA2 and FA3 (recombination to 2e-16 relative per synthetic year, four curve families).
- **A component's height** as a shifted table: the rule "damage at depth minus equipment height" (Hazus
  Flood TM Eq. 9-1 for the utility components Hazus analyses) is a new table with knots moved by h.
  Built outside CRC (`measures.raise_equipment`) and sent as `Impact.tabulated`.
- **One impact for the whole asset**, when every component sees the same intensity: the value-weighted
  sum of piecewise-linear tables is itself piecewise linear on the union of their knots, so it can be
  sent as one `Impact.tabulated` and is exact (`components.collapsed`, tested against CRC on every
  family and both rules). The component losses are then lost.

## What is missing

1. **A composite asset.** `Assets` has one row per asset with unique ids and no parent. Components can
   be rows only under made-up ids, and nothing in an evaluation sums them back to the asset; every
   user writes that join again.
2. **Arithmetic on impacts.** No weighted sum of impacts with the same input and output, and no shift of
   an impact's input (an equipment height, an elevation, a measure). Users rebuild tables by hand, which
   works for `tabulated` but not for `sigmoid`, `builtin` or a resolved `ContextualImpact`.
3. **Per-component intensity.** Components at different places on a site (or at different floors) see
   different depths; the evaluation matches one location per asset.
4. **Per-component and per-asset outputs together**, with a check that the components sum to the asset
   (the recombination test of FA3), and the shares stated as data with their provenance.
5. **Measures** as named modifications of a component's impact (raise, wall, floodproofing), so that a
   measure is declared once and its effect on each component and on the whole asset is reported.
6. **Event-based losses** of the components across a storm catalogue (losses that occur together):
   that sits in the lab's extension (`docs/flood/event-loss-extension.md`), not in CRC.

## Sketch of an interface

Names are suggestions only; the point is where each piece would live.

```python
import crc_framework as cf
from crc_sdk import Assets, CompositeAssets, Component

# crc_framework: arithmetic that keeps input/output declarations and stays exact where it can
switchgear = cf.Impact.tabulated(site_curve, input=depth, output=cf.Ratio()).shifted(0.9144)  # 3 ft
whole = cf.Impact.weighted_sum([(0.373, control), (0.376, switchgear), (0.251, transformers)])
# shares as in FA (from MISO MTEP24 unit costs: an assumption, not a New York provider)
# both check that input and output measurements agree; a weighted sum of tabulated impacts is a
# tabulated impact on the union of knots; sigmoid or binned give an exact composite or say they cannot

# crc_sdk: components as rows with a parent, a share, an offset and an impact case
sites = Assets("substations.parquet", id_column="site_id", columns=["replacement_cost"])
parts = CompositeAssets(
    sites,
    components="components.parquet",       # columns: site_id, component_id, share, height_m, case
    share_column="share",                  # checked: shares of each site sum to 1
    offset_column="height_m",              # applied as Impact.shifted per component
    location=None,                         # or per-component points / polygons
)
result = (
    depth.evaluate(parts)
    .return_periods([10, 100, 500])
    .impact("damage", component_model, variable=depth_variable, context=PartContext(parts.column("case")))
    .read()
)
# rows per component and one per site (the value-weighted sum), with a recorded check that the
# site row equals the sum of its components; component_id and parent_id in every row
```

A measure would be a named transformation of one component's impact (`shifted(0.9)`, `walled(1.2)`),
recorded in the evaluation metadata like a `ContextualImpact` case, so that a saved evaluation states
which components it changed.

## What the prototype says about priorities

- With **one** depth for the whole site and no sourced component curves, a composite asset adds nothing
  numerically: under the only rule that does not tune to the answer (every component carries the site
  curve) a one-component measure avoids exactly its value share of what the same measure on the whole
  site avoids (FA4). The value of components appears only with component curves, heights and shares
  from a source, or with per-component intensities.
- The cheapest useful pieces are in crc_framework: `Impact.shifted` and `Impact.weighted_sum`. The
  composite asset table in crc_sdk is larger and should follow a use with sourced component data.
- Hazus 7 does not analyse substations in flood (mapping only), and the published substation curves
  read for this lab are whole-asset curves; a source of component curves is the first need, before
  any interface.

## Limits

Read only against the public documentation and installed packages of crc-sdk 1.1.0 and
crc-framework 1.1.0 (`docs/README.md`, `evaluation.md`, `sources.md`, `impact-contracts.md`,
`python.md`, and `dir()` of the installed packages). Nothing here was proposed to, or discussed with,
the maintainers.
