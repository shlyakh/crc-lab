# Review summary: insurance-loss pull requests (crc-sdk #47, crc-framework-rs #27)

Date: 2026-12-01
Status: draft for the owner's review

**Summary.** crc-sdk pull request #47, "Insurance loss SDK functions", and crc-framework-rs pull request #27, "Insurance loss framework", add an annual-loss simulator for primary insurance policies to Climate Risk Commons (CRC). The simulator works from damage curves and an assumed correlation between locations, and it contains no events. It overlaps with this repository's `crc_event_loss` package in only one place, the summary statistics of annual losses, and on every case tried there the two gave the same numbers. This review has not been posted on the pull request.

## What the pull requests add

- **#27 (framework).** `simulate_annual_losses` and `simulate_separate_peril_losses`. In each simulated year (a *trial*), each location draws one damage ratio from its own damage curve. Locations are tied by a Gaussian copula: the correlation decays with distance, with reference values of 0.4 at its peak and a 150 km decay length. Policy terms (deductible, limit, share) are applied to the year's loss. `summarize_annual_losses` gives the average annual loss, VaR (value at risk), CVaR (conditional value at risk), return-period points labelled "aep" and per-component contributions.
- **#47 (SDK).** `LossRun`, a lazy recipe that turns an evaluation's damage curves and `PolicyColumns` into a call to the simulator, plus `LossResult` and a Parquet artifact format, `annual-loss-1.0`.

## What was read and run

The review was written on 2026-11-29. It read crc-sdk branch `insurance-loss` at commit 6821eae and crc-framework-rs branch `insurance-loss` at commit 5466b84. The insurance content of #47 is its last two commits, which add 24 files (+5,120 −29). #27 adds 28 files (+5,037 −20). The framework was built locally. Its insurance tests gave 24 passed, and the SDK loss tests gave 25 passed; the rest of either suite was not run. Lab cases were then passed through `summarize_annual_losses`: the reviewer guide's worked example, the Oasis cross-check tables, and a made-up table of 1,000 years.

| Concern | #27 and #47 | `crc_event_loss` |
| --- | --- | --- |
| Starting point | Damage curves per location, copula by distance | Events, with a loss per event and component |
| Year weights | None: all trials equally likely | Supported |
| Largest event of a year (occurrence) | Not present | Supported |
| Policy terms, damage variability | Present | Not present (ground-up losses, mean damage) |
| Mean, VaR, CVaR, CVaR shares | Own code | CRC `Distribution`; the same numbers on every case run |

## Observations

1. **Return-period loss.** *Documented:* the "aep" loss at T is the lowest loss whose exceedance is at most 1/T. *Observed:* on the 1,000-year table, the 1-in-100 was the 11th largest loss (6306), where the rank rule used by Oasis LMF and OpenQuake gives the 10th (6360). *Consequence:* a CRC figure and an Oasis figure on the same years differ by one rank. CRC 1.1.0's quantile behaves the same way.
2. **One rank apart for floating-point reasons.** *Observed:* "aep" at T and VaR at 1 − 1/T fell on different losses in 3 of the 46 (n, T) pairs scanned. *Consequence:* typing `1 - 1/T` is not a safe way to request a return-period loss.
3. **Levels beyond the sample.** *Observed:* with 8 trials, a 1-in-10,000 loss is returned as the maximum, and only `nominal_tail_years` signals this. The SDK's default return periods go up to 250 years whatever the number of trials.
4. **No year weights.** *Observed:* a weighted table had to be repeated into equal trials. *Consequence:* weights without a small common denominator cannot be repeated exactly.
5. **Size limit.** *Observed:* at the default work limit and 20,000 trials, a book of 1,100 locations is refused.
6. **Artifact.** *Observed:* `LossResult` has no public constructor, and `loss_basis` is fixed to "insured". *Consequence:* ground-up annual losses from an event table cannot be stored in `annual-loss-1.0`.
7. **Repository state.** On 2026-11-29 #47 was a draft with failing CI and conflicts with main, and neither pull request had a review.

## Questions for the authors

1. Is the lower-rank "1 in T" intended, and would the tools' convention be offered under its own name?
2. Would the summary accept year weights?
3. Should levels with less than one year of tail mass be refused or flagged?
4. Is an occurrence measure, or a neutral name in place of "aep", planned?
5. For perils with several damaging events in a year, is an event-based input in scope?
6. Is a separate spatial correlation per peril planned, and where do the reference values come from?
7. Could `annual-loss-1.0` hold annual losses that the simulator did not produce?
8. What book size is the target for the dense simulation?

## Where to read more

- Upstream: crc-sdk pull request #47, crc-framework-rs pull request #27
- `docs/flood/event-loss-extension.md`, section 5: how `crc_event_loss` relates to both pull requests
- `docs/crc-event-loss-for-reviewers.md`: questions 1, 2 and 6
- The full review notes, the commands and the comparison scripts are kept outside the public repository.
