# How the study uses Climate Risk Commons

Date: 2026-12-01
Status: draft for the owner's review

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

**Summary.** The flood study gives three jobs to Climate Risk Commons (CRC): crc-sdk 1.1.0 and crc-framework 1.1.0, pinned in `pyproject.toml` and `src/lab_common/__init__.py`. CRC holds every depth-frequency curve and every damage curve. It turns depths into damage ratios. It computes every loss statistic: expected annual loss, exceedance, VaR and CVaR. The flood modelling (storm catalogue, solver, emulator, coastal hazard curves) is done outside CRC. So are the sums of losses within a year, which an extension written here provides. The calls below were read in the code. The figures come from the records named in the table.

## Calls, in the order the data flows

Every call is imported from `crc_sdk` or `crc_framework` (as `cf`). The modules are under `src/flood_lab/` unless a path says otherwise. "Runs" means the 150 catalogue storms, which are weighted to stand for 1,000 synthetic years (`f6.json`).

| What CRC is asked to do | CRC call | Data in | What comes back | Where | Checked by, with one figure |
| --- | --- | --- | --- | --- | --- |
| Declare the hazard variable | `Variable("flood-lab:depth-above-ground", measurement=DepthAboveGround(unit=LengthUnit.METRE))`, `Probability.annual` | none | A typed depth variable and annual probabilities | `risk/crc_load.py` | `f0-crc-calls` (12 checks on toy data, crc 1.0.0, 2026-11-25) |
| Hold the rain depth-frequency at each asset (point route) | `Dataset.from_quantiles(table, variable=, probability=)`, then `dataset.evaluate(Assets(...)).return_periods([...])` or `.probabilities([...])`, `.impact(...)`, `.read()` | Per asset, the step-function knots of its depth across the runs, including a dry-year point mass | One row per asset and query: a depth or damage ratio, or a `failure` code | `risk/crc_load.py`, `risk/metrics.py` | `f6`: expected annual loss from these curves agrees with the event table to within 6.7e-8 relative (largest over buildings and the four substation families) |
| The same on the 5 m grid (comparison only) | `Dataset.from_raster({probability: GeoTIFF}, ...)` | One raster per probability: eight probabilities (`F6-risk.md`) | Cells as supports | `risk/crc_load.py`, `risk/metrics.py` | `f6`: no verdict. Only 169 of 16,827 building centroids fall in a read cell, so this route is not used for loss |
| Hold the damage curves | `cf.Impact.tabulated(points, input=, output=cf.Ratio())`, linear between points; a depth outside the table is refused | `curves/curves.yaml`: 8 substation curves (four families) and 36 Hazus building curves. Building curves use an open `cf.Measurement("depth_above_first_floor", "m")` | Impact objects | `risk/crc_adapter.py` | `f7`: the step of each measure was read on both sides on 44 curves, 0 failed |
| Damage ratio per storm and asset | `Impact.evaluate`, called inside `EventLossTable.from_intensities` of `crc_event_loss` | Depths from the runs at 16,827 buildings in the sums (`f6`) and 4 substations (`site/flood/data/page.json`, caption `assets`) | Ratios times value: an event-loss table | `risk/event_loss.py`, `src/crc_event_loss/_table.py` | `f6`: a hand recomputation of three assets, 2,568 checks with 0 differences; 0 CRC failure rows |
| Distribution of yearly losses and its statistics | `cf.Distribution.discrete(values, masses)` or `.empirical`; `.statistics(metrics=[Statistic.MEAN, Statistic.CVAR], level=)`, `.quantile`, `.exceedance` | 150 annual totals with block weights summing to 1,000 years, from `crc_event_loss` | Expected annual loss, VaR, CVaR, exceedance | `risk/metrics.py`, `src/crc_event_loss/_aggregate.py` | `f6`: for each family, CVaR at 99% is at or below the full-dependence bracket. Portfolio EAL is $88.8 M to $90.1 M |
| Expected damage from a curve | `QuantileCurve.complete(TailCompletion(lower=0, upper=last knot))`, then `Impact.expectation` and `Impact.pushforward` | One asset's depth curve | Expected damage ratio, damage distribution | `risk/metrics.py` | `f0-crc-calls`: equal to a fine trapezoid sum to 4e-12 (`crc-1.0-mapping.md`) |
| Measures | The same `Impact.tabulated` on modified points: raise 0.3 or 0.9 m, wall 1.2 m, dry floodproofing | Baseline curves changed by `risk/measures.py` (numpy) | Re-evaluated losses and means | `risk/f7_run.py` | `f7`: a zero-height measure equals the baseline in 25 cases (largest relative difference 3.3e-16), and no loss rises in 71 cases |
| Distribution of the benefit-cost ratio | `cf.Distribution.empirical(ratio)`, `Statistic.MEAN` | Ratios from project lives drawn from the synthetic years | Mean and spread of the ratio | `risk/benefit_cost.py` | No record check names this call |
| Coastal depth-frequency at each site | `cf.QuantileCurve(probabilities, values)` with a dry-year point mass, completed with the tail held at the last knot; `.cdf`, `.exceedance`, `.quantile` | Still-water hazard curves through the solver's transfer function, at 200 knots per decade of return period, over 15 site, case and curve combinations (`c5.json`) | Chance of water, depth at return periods | `risk/coastal_crc.py` | `c5`: chance of water agrees with the direct composition to 4.9e-17, and depth to 1.06e-5 m |
| Coastal expected annual loss | `Impact.expectation(completed law)` | The completed coastal curve and each family's impact | Expected damage ratio, multiplied by value | `risk/coastal_crc.py`, `coastal/loss.py` | `c8` (on `main`): an independent integral reproduces C6 to 1.1e-5 (limit 0.01) |
| One-asset re-run ("Live re-run" card) | The same route; `cf.Distribution.discrete` | One site, one raise height | Card `site/flood/data/f11/rerun.json` | `risk/single_asset.py` | `f11-rerun`: Hudson Avenue with a 0.6 m raise, 1.98 s; the baseline reproduces F6 |
| Hold observations | `Observations.from_table` (FloodNet sensors), `Layer.from_table` (city flood maps) | Sensor events, map polygons | Tables for display and joins | `sources/floodnet.py`, `sources/nyc_flood_maps.py` | `f0-crc-calls` (toy data) |

Three points need stating:
- The "Live re-run" is computed by a command, and the page shows the card it writes (`f11-rerun.json` notes). Nothing runs in the browser.
- I could not establish the count of storm-by-asset evaluations from the records. The table gives the counts that are recorded instead.
- `f0-crc-calls` ran on crc 1.0.0. The study's records (`f6`, `f7`, `fa`, `f11-rerun`, `c5`, `c6`) state 1.1.0.

## What CRC does not do here, and what was used instead

| Work | Done by |
| --- | --- |
| Storm catalogue | RainyDay, at a pinned commit (`hazard/rainyday_run.py`) |
| Flood model build and runs | HydroMT-SFINCS and SFINCS in Docker (`hazard/sfincs_model.py`, `hazard/run_sfincs.py`) |
| Emulator | A U-Net trained here with PyTorch (`emulator/`) |
| Depth at each asset | `hazard/at_assets.py`, `coastal/sites.py` |
| Coastal hazard curves, datum conversions, transfer function | `coastal/hazard.py`, `coastal/datums.py`, `coastal/sites.py` (no CRC import) |
| Event set, sums within a year, occurrence and aggregate measures, brackets | `crc_event_loss`, an extension written here, not reviewed by CRC's authors |
| Break-even arithmetic, bootstrap intervals, combining rain with coastal | `risk/benefit_cost.py`, `risk/metrics.py`, `coastal/loss.py` |

## What using CRC bought

The study did not write curve interpolation, tail completion, exact expectations over piecewise-linear curves, refusal of depths outside a curve, or the quantile, CVaR and exceedance code. These come from CRC, typed by measurement and checked against independent calculations in the records above. The measures reuse the same route: a measure is a second table, not new code.

## Where CRC got in the way or was worked around

- **No event set.** *Documented* in `docs/flood/crc-1.0-mapping.md`: CRC 1.0 has no event set or event-loss table, and `compute_risk` adds only independent two-state outcomes. *Consequence:* the extension `crc_event_loss` was written.
- **One decreasing pixel stops a raster read.** *Observed* as finding CRC-025-OWN. Since crc-sdk 1.1.0 the error names the pixel, but the read still stops. *Consequence:* every cell is made non-decreasing before `from_raster`.
- **One bad value refuses the whole array.** *Observed* on 2026-11-27 (`docs/flood/event-loss-extension.md`): `Impact.evaluate` refuses the whole array when one value is outside the table. *Consequence:* the extension re-evaluates value by value to keep the other values.
- **No measurement for depth above the first floor.** *Consequence:* an open `Measurement` is used.
- **Routes disagree on a toy cell.** *Observed* in F0: on one toy cell, the fixed-probability route gave expected damage 14% above the exact-knot route. *Consequence:* loss figures use the point route.
- **Not in CRC.** Measures, uncertainty intervals and dependence brackets are built here (`crc-1.0-mapping.md`).

## Where to read more

- `docs/flood/crc-1.0-mapping.md`, `docs/crc-1.0-briefing.md`, `docs/algorithms.md`
- `site/flood/tests/records/f0-crc-calls.json`, `f6.json`, `f7.json`, `fa.json`, `f11-rerun.json`
- On branch `main`: `site/flood/tests/records/c5.json`, `c6.json`, `c8.json`, `site/flood/data/about.json`
