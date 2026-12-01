# Euler allocation: each component's share of the tail loss

Date: 2026-12-01. Status: draft for the owner's review.

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

## Summary

Euler allocation is the rule this repository uses to split a portfolio's tail risk among its components so that the parts add up to the total. A component's share of the portfolio's conditional value at risk (CVaR, the mean loss over the worst years) is that component's mean loss over the same worst years. It answers "who contributes in the years that are bad for the whole", which is a different question from "who is riskiest alone".

## What it is

A portfolio here is a set of components: single assets or groups of them, such as the substations and the buildings. Each synthetic year has a total loss and a loss per component, and the components' losses in a year sum to the total.

The portfolio's CVaR at a level such as 99% is the mean total loss over the worst 1% of years. The Euler share of a component is the mean of its own loss over those same years. Because every year's total is the sum of its components, the shares sum to the portfolio's CVaR exactly. Nothing is left over and nothing is counted twice.

The name comes from Euler's theorem on homogeneous functions. A risk measure that scales with size (double every position and the risk doubles) equals the sum, over positions, of each position times its marginal contribution to the risk. For CVaR that marginal contribution is the position's mean loss in the portfolio's tail years. The reference is Tasche, "Capital allocation to business units and sub-portfolios: the Euler principle" (arXiv:0708.2542).

## Why not each component's own CVaR

A component's own worst years need not be the portfolio's worst years. Adding the components' separate CVaRs assumes that every component has its worst years together, so the sum is at or above the portfolio's CVaR and usually above it. The Euler shares sum to the portfolio figure because they are all read in the same years.

## A worked example

This is the example the package's tests work by hand (`tests/event_loss/test_aggregate.py`, `test_weighted_years_worked_by_hand`). Four kinds of year, with their probabilities, and two components, a and b:

| Probability of the year | Loss of a | Loss of b | Total |
|---|---|---|---|
| 0.5 | 0 | 0 | 0 |
| 0.3 | 10 | 0 | 10 |
| 0.1 | 50 | 30 | 80 |
| 0.1 | 20 | 100 | 120 |

At the 85% level the tail is the worst 15% of years: all of the 120 year (probability 0.10) and half of the 80 year (the remaining 0.05).

| Quantity | Calculation | Result |
|---|---|---|
| Portfolio CVaR | (120 × 0.10 + 80 × 0.05) / 0.15 | 106.67 |
| Euler share of a | (20 × 0.10 + 50 × 0.05) / 0.15 | 30.00 |
| Euler share of b | (100 × 0.10 + 30 × 0.05) / 0.15 | 76.67 |
| Sum of the two shares | 30.00 + 76.67 | 106.67 |
| a's own CVaR, alone | (50 × 0.10 + 20 × 0.05) / 0.15 | 40.00 |
| b's own CVaR, alone | (100 × 0.10 + 30 × 0.05) / 0.15 | 76.67 |
| Sum of the two alone | 40.00 + 76.67 | 116.67 |

The shares sum to the portfolio's 106.67. The separate CVaRs sum to 116.67, because a's worst year (a loss of 50) is not the portfolio's worst year. The last three rows are computed here for this note; the first four are asserted by the test.

## How the package does it

- The code is `_shares` in `src/crc_event_loss/_aggregate.py`; it is reached through `AnnualLosses.risk(levels)`.
- CRC computes the portfolio's VaR and CVaR (`Distribution.statistics`). The allocation is part of the extension written in this repository, not of CRC.
- Years may carry unequal weights. Years whose total is above the VaR count in full. Years whose total equals the VaR fill what remains of the tail, each by the same fraction of its weight, which is how CRC treats a tie.
- The shares are checked to sum to CRC's CVaR to 1e-9 relative (`AnnualLosses.risk`).
- A share of VaR is also returned: the component's weighted mean loss over the years whose total equals the VaR.

## How to read a share

- A share says how much a component contributes to the portfolio's bad years. A component can have a small share and still have a severe tail of its own, if its bad years are not the portfolio's.
- Shares depend on the level. A component that matters at 99% may matter less at 90%.
- Shares rest on few years when the tail is thin. At 99% of 1,000 synthetic years the tail holds ten years' worth of probability.
- Shares depend on how components are defined. Splitting a component into two splits its share between them and leaves the others unchanged.

## State today

The allocation is implemented and tested in `crc_event_loss` (format version 0.1). The reviewers' guide notes that it has no counterpart in the three frameworks the package was compared with (`docs/crc-event-loss-for-reviewers.md`). It has not been reviewed by CRC's authors and has not been proposed upstream.

## Where to read more

- `src/crc_event_loss/_aggregate.py` (`_shares`, `AnnualLosses.risk`)
- `tests/event_loss/test_aggregate.py`
- `docs/crc-event-loss-for-reviewers.md` (the attribution row and the comparison table)
- `docs/briefs/crc-event-loss.md` (a one-page summary of the package)
