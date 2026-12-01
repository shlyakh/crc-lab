# Composite assets: an asset as components

Date: 2026-12-01
Status: draft for the owner's review

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

**Summary.** A substation does not flood as one object: its control house, switchgear and transformers stand at different heights, carry different shares of its value and are protected by different measures. The lab built a prototype that treats one substation as three components, each with its own value share, height and damage curve, and ran it through Climate Risk Commons (CRC) without changing CRC. With one water depth per site and no published per-component curves, the prototype adds no new physics; it shows the route and what CRC would need. The idea has not been proposed upstream and is on hold.

## What it is

A *composite asset* is an asset described as components. Each component has a value share (the shares sum to 1), a height above ground and its own *damage curve* (the share of value lost at a given water depth). Whole-asset loss is the value-weighted sum of the component losses.

The prototype (stage FA, 2026-11-28) models the Hudson Avenue substation (138 kV) as three components. Each component is a separate exposure in CRC with its own tabulated impact; the lab's event-loss extension, `crc_event_loss`, adds the components of each synthetic year back to the site. The value shares come from the unit costs in a Midcontinent grid operator's cost guide (MISO MTEP24) and an assumed equipment list. That is an assumption, not a New York source; equal thirds are the sensitivity.

| Component | Height above ground | Value share, main case | Source of the height |
| --- | --- | --- | --- |
| Control house | 0 m | 0.373 | placeholder, read from a Hazus-MH 2.1 table note |
| Switchgear | 0.9144 m (3 ft) | 0.376 | Hazus-MH 2.1 Flood Technical Manual, Table 7.9, footnote 2 |
| Transformers | 0 m | 0.251 | placeholder, no source |

Figures from `docs/flood/reports/FA-components.md`.

## Why it matters

Utilities act on parts of an asset: they raise switchgear or floodproof a control house. A framework that knows an asset as one point with one curve cannot express a measure on one component, cannot report which part fails first, and cannot check that a component model adds back to a published whole-asset curve. The same applies to hospitals, water treatment works and ports (`docs/flood/composite-assets-proposal.md`).

## State today

- Record `fa` (`site/flood/tests/records/fa.json`, regenerated 2026-12-01; commits b2d3b23 and 9a057dd, 2026-11-28), on crc-sdk 1.1.0 and crc-framework 1.1.0, 150 catalogue storms standing for 1,000 synthetic years. All seven checks pass.
- Main rule: every component carries the site's single curve. The components then reproduce the single-curve result to a largest relative difference of about 2e-16 per synthetic year. Raising one component avoids exactly its value share of what raising the whole site avoids. This holds by construction.
- Sensitivity rule: each component reads the single curve at depth minus its height (Hazus Eq. 9-1, applied by analogy). The whole then comes to 0.624 of the single-curve loss with the main shares, because no catalogue depth at the site (deepest 0.504 m) reaches the switchgear height.
- The component curves are placeholders. Hazus-MH 2.1 Table 7.9 is a whole-substation curve and gives no per-component curve or value share.
- What CRC 1.1 lacks, according to the proposal: a parent-child asset table, weighted sums and shifts of impacts (`Impact.weighted_sum`, `Impact.shifted` are suggested names), per-component intensities, and per-component outputs with a check that they sum to the asset.
- Upstream: not proposed upstream. Decided 1 Dec 2026: a design package first (`docs/design-packages/composite-assets.md`), then a pull request for the part the CRC team picks.

## Open questions

1. Is there a published source of per-component substation damage curves? The proposal treats this as the first need.
2. Should the 27 kV low-side switchgear, which the cost guide does not price, be in the shares? In the report's sweep the switchgear share runs from 0.27 to 0.56, and this item moves it most.
3. Should Hazus-MH 2.1 Table 7.9 become a curve family of its own?
4. Would the smaller framework pieces (weighted sum, shift) be useful upstream without the composite asset table?

## Where to read more

- `docs/flood/composite-assets-proposal.md`: the need, what CRC provides and a sketch of an interface
- `docs/flood/reports/FA-components.md`: the prototype, shares, sweep and measure tables
- `site/flood/tests/records/fa.json`: the record and its checks
- `docs/algorithms.md`, entries 24 and 25: the rules
- `src/flood_lab/risk/components.py`, `src/flood_lab/risk/component_shares.py`, `src/flood_lab/risk/fa_run.py`
