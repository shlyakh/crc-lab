# Review summary: parametric module pull request (crc-sdk #41)

Date: 2026-12-01
Status: draft for the owner's review

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

**Summary.** crc-sdk pull request #41, "feat(parametric): add parametric insurance covers on CRC hazards", adds a kit to design and evaluate a parametric cover for one asset, with one payout per year. It is careful about what it does not know, and its core also runs on a user's own table. It is written against crc-sdk 0.11.1, and on 2026-11-29 it did not merge with the current main branch. The lab's own trigger study (stage F8) neither imports the pull request nor depends on it. This review has not been posted on the pull request.

## What it is

A *parametric cover* pays according to a measured index, such as a water level or a rainfall total, rather than according to an assessed loss. The pull request provides:
- an `OutcomeSample` of years, each with a probability, an index value and a loss;
- payout forms (linear between an *attachment* and an *exhaustion* point up to a *limit*; step; piecewise-linear; binary);
- pure-premium pricing and design by optimisation, using the HiGHS solver;
- metrics such as coverage ratio, false-negative and false-positive rates at a loss level, RMSE and correlation;
- out-of-sample splits and provenance metadata.

The index is the hazard value at the asset. Events and multi-asset samples are reserved or not supported.

## What was read and run

The review was written on 2026-11-29 and read branch `feat/parametric-insurance` at commit 873fc8b. It ran the module's tests (1167 passed) and the full suite (1753 passed, 23 skipped, 1 xfailed, and 6 collection errors from extras that were not installed). It also ran a lab-shaped case: the lab's 150 weighted catalogue years of losses, with a **made-up** index. That case showed that `OutcomeSample.from_table` accepts the lab's unequal year weights unchanged. The numbers from the made-up index describe nothing real.

## Observations

1. **One objective ties under a small budget.** *Documented:* `ExpectedUncovered` minimises the expected uncovered loss. *Observed:* when the budget is well below the expected loss and no year is overpaid, every cover that spends the budget scores the same; the lab-shaped run produced 29 tied designs. The module reports `unique False`. *Consequence:* this objective cannot rank covers whose limit is a small share of the loss.
2. **The noise model cannot miss a trigger.** *Documented:* `ImpactNoise` multiplies the impact and leaves the index unchanged. *Observed:* false-negative and false-positive rates stayed at 0.0 for every noise level tried. *Consequence:* basis risk in the sense of "a loss without a payout" arises only from where the attachment sits. (*Basis risk* is the gap between the payout and the actual loss.)
3. **Out-of-sample guard.** *Observed:* two overlapping user tables built without `source=` were accepted as out of sample. With the same `source=` on both, the module raised `LeakageError`.
4. **Pricing basis.** *Observed:* in one out-of-sample table, designed and fixed covers are priced on different samples (`premium_basis` says which).
5. **Splits assume time order.** *Observed:* on a table in rank order, a 0.7 holdout tested on years with no loss, and no warning was given.
6. **Porting.** *Inferred from the imports:* about a third of the code and about 40% of the tests would need rewriting for crc-sdk 1.x.

No arithmetic error was found in the metrics or the solves that were exercised.

## How it relates to the lab's trigger study (F8)

F8 (2026-11-29) studies four *area* indices on events and synthetic years, all attaching at the 25-year level. It scores them against modelled loss and against fused observational labels. It uses the same terms (attachment, exhaustion, limit, pure premium), and its payout schedule can be written as one of the pull request's `PiecewiseLinearPayout` forms. Three parts of F8 have no counterpart in the pull request: building the area index, scoring against observations with bootstrap intervals, and a real-event test. The pull request offers optimised design and built-in out-of-sample splits, which F8 does not. F8's fitted cover is a separate method (expectile regression, from Maier and Scherer 2025).

## Questions for the author

1. Is a model planned in which the index differs from the hazard at the asset, so that a trigger can miss?
2. Should a warning be raised when all design candidates tie because of the budget?
3. Should an out-of-sample split require a named source, or compare periods directly?
4. Is a random or stratified split in scope for synthetic years with unequal weights?
5. Could `expected_uncovered` be split into the loss above the limit and the loss in years without a payout?
6. Is an area index, not located at the asset, in scope?
7. What is planned for event semantics, and how does the module relate to crc-sdk pull request #47?
8. Could the solver-free core land first as its own pull request?

## Where to read more

- Upstream: crc-sdk pull request #41
- `docs/flood/reports/F8-triggers.md`, `docs/flood/reports/F8-insured-framings.md`
- `docs/briefs/review-insurance-loss-pr.md`
- The full review notes and scripts are kept outside the public repository.
