# crc_event_loss: event-based losses for Climate Risk Commons

Date: 2026-12-01
Status: draft for the owner's review

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

**Summary.** `crc_event_loss` is a small Python package. It adds what Climate Risk Commons (CRC) 1.1 does not have: an event set, a table of losses per event and asset, and the sums of those losses within each year. Assets hit by the same storm lose together, so dependence comes from the events rather than from an assumed correlation. Every risk figure is still computed by CRC. The package is written and tested in this repository. It has not been reviewed by CRC's authors and has not been proposed upstream.

## What it is

- **Event set** (`EventSet`). Events placed in *synthetic years*, which are simulated years that can carry unequal probability weights (`YearWeights`). Events can also be given annual rates.
- **Event-loss table** (`EventLossTable`). The loss per event and component, where a *component* is one asset or one part of one. It is computed from intensities through a CRC `Impact` (a damage curve) times the component's value, or entered directly. Values that the curve refuses are kept as `Failure` rows. They are never clamped to the curve's end and never counted as zero.
- **Annual sums** (`annual_losses`). The *aggregate* measure takes the sum of a year's events, which is the basis of the industry's aggregate exceedance probability (AEP). The *occurrence* measure takes the year's largest event, the basis of the occurrence exceedance probability (OEP).
- **Results.** The resulting annual losses go back to CRC as a `Distribution`. CRC then gives the mean, the value at risk (VaR, CRC's lower quantile) and the conditional value at risk (CVaR, the mean of the upper tail). Each component's share of CVaR comes from Euler allocation: its mean loss in the portfolio's worst years, so the shares add up to the total (see `docs/system-description/euler-allocation.md`).
- **Brackets.** Two reference figures are reported beside the result: the same components added as if fully dependent and as if independent.

The package imports only crc_framework, numpy and pyarrow. A test checks that its code names no hazard, place or asset type.

## Why it matters

Once each asset has been reduced to its own hazard curve, the information about which assets are hit together is gone. A storm catalogue still carries it. In CRC 1.1.0 the only sum across assets is `compute_risk`, which assumes independent two-state outcomes. An open crc-framework-rs pull request (#27) instead ties locations together with an assumed correlation that decays with distance. This package covers the case where a hazard model already provides events.

## State today

- Implemented on 2026-11-27 (commit 355d7d4) against crc-framework 1.1.0, file format `crc-event-loss` version 0.1.
- 19 offline tests, 17 of them worked by hand (two check imports and wording). A further cross-check passes the same year-loss tables to Oasis LMF 2.5.10's own exceedance-table code (`tests/event_loss/test_oasis_crosscheck.py`). The two agree on the ranked losses and their return periods. They differ in three documented ways: Oasis interpolates between ranks; at an exact rank the two take different ends of the flat part of the curve; and Oasis's TVaR ignores period weights.
- First real use: the flood study's record `f6` (`site/flood/tests/records/f6.json`, regenerated 2026-12-01). It uses 150 catalogue runs standing for 1,000 synthetic years, with 16,827 buildings in the sums. For every curve family the event-table CVaR at 99% is at or below the full-dependence bracket, as it must be. The expected annual loss of the event table matches CRC's curves on the point route.

| Convention | Choice |
| --- | --- |
| "1 in T" loss | CRC's lower quantile. With 1,000 equal years, the 1-in-100 is the 11th largest loss, where Oasis LMF and OpenQuake report the 10th. Both are shown, labelled. |
| Levels beyond the catalogue | Refused, with the highest level the years support |
| Year weights | Positive, summing to 1 within 1e-12 |

Source: `docs/crc-event-loss-for-reviewers.md`.

## Open questions

1. Should a "return-period loss" in the industry's convention also be offered, and should it come from CRC?
2. Should the upstream annual-loss summary of pull request #27 accept year weights, or should weighted catalogues be expanded first?
3. Is there a preferred exact independence bracket for components that have many loss values?
4. Should an intensity above a curve's last point be refused, as now, or be clamped as an option?
5. For storage, should the package use its own Parquet format, or the `annual-loss-1.0` format of crc-sdk pull request #47?

## Where to read more

- `docs/crc-event-loss-for-reviewers.md`: the guide for an outside reviewer, with a worked example
- `docs/flood/event-loss-extension.md`: the design note and its relation to pull requests #27 and #47
- `docs/research/event-loss-prior-art.md`: CLIMADA, Oasis LMF and OpenQuake compared
- `src/crc_event_loss/`, `tests/event_loss/`
- `site/flood/tests/records/f6.json`, `docs/flood/reports/F6-risk.md`
