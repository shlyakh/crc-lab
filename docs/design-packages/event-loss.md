# Design package: `crc_event_loss`, event-based loss aggregation on Climate Risk Commons

Date: 2026-12-01. Status: draft for the repository owner's review; not sent to anyone.

Versions: crc-framework 1.1.0 and crc-sdk 1.1.0 (installed, Python 3.12.11), numpy 2.5.4, pyarrow
26.0.1; package file format `crc-event-loss` version 0.1. Every number below was produced by the
commands shown, on those versions, on 2026-12-01, unless another source is named beside it.

> **Placement decided, 2 December 2026 (repository owner): a thin library outside CRC**, alternative B of
> `placement-alternatives.md`. This package already describes such a library. One change follows from
> the decision and is not yet made in the code: the library should return result types of its own
> instead of constructing three CRC result types that have no declared constructor in 1.1.0 (section 8).

## 1. Summary

`crc_event_loss` is a small Python package, written in this repository on top of crc-framework. It
has not been reviewed by the authors of Climate Risk Commons (CRC) and has not been proposed
upstream.

It takes a set of events and a loss for each event at each asset, and turns them into two tables:
an event-loss table (one row per event and asset) and a year-loss table (one loss per synthetic
year, for the portfolio and for each asset). The year-loss table is handed back to CRC as a
`crc_framework.Distribution`. From that distribution CRC computes the expected annual loss, the
exceedance probabilities, the value at risk (VaR) and the conditional value at risk (CVaR). The
package adds one figure of its own: each asset's share of the portfolio's VaR and CVaR, where the
CVaR share is the Euler allocation (defined in section 2).

The reason it exists is dependence. When the hazard comes as events (a stochastic storm catalogue,
a set of historical footprints), two assets lose together exactly when one event reaches both.
That information is in the events and is lost once each asset has been reduced to its own hazard
curve or loss curve. CRC 1.1.0 works asset by asset and has no type for an event set or a loss per
event and asset (section 8 names the files checked). The package keeps the events, adds losses
within each event and then within each year, and only then ranks the years.

The main choices are these. Events sit in synthetic years that may carry unequal probability
weights, or carry annual rates. A year's loss is either the sum of its events (aggregate) or its
largest event (occurrence), chosen explicitly. Every quantile and tail mean is CRC's, with CRC's
lower-quantile convention and no interpolation or fitted tail. Levels whose tail is thinner than
the lightest year are refused. Dependence between assets comes only from shared events: nothing is
assumed or fitted. Two reference figures, full dependence and independence of the same assets, are
reported beside the event-based result.

The package is about 1,470 lines in five Python files, imports only crc_framework, numpy and pyarrow, and
has 19 offline tests plus 12 tests that compare it with Oasis LMF 2.5.10's exceedance-table code.

## 2. The problem, with one worked example

### The example

The example is the one worked by hand in `tests/event_loss/test_aggregate.py`
(`_stratified`, `test_weighted_years_worked_by_hand`, `test_weighted_occurrence`,
`test_level_beyond_the_years_is_refused`). The numbers are made up. Two assets, `a` and `b`; four
events; six synthetic years.

The years were sampled by stratum: years `y1` and `y2` stand for a stratum of 6 of 10 years, so each
has probability mass 6 / (2 × 10) = 0.3; years `y3` to `y6` stand for the other 4, mass
4 / (4 × 10) = 0.1 each. Years `y2`, `y5` and `y6` hold no event; they are years without loss and
keep their mass.

**Event-loss table** (losses entered directly, in USD):

| Event | Year | Year mass | Loss at a | Loss at b | Event total |
|---|---|---|---|---|---|
| e1 | y1 | 0.3 | 10 | – | 10 |
| e2 | y3 | 0.1 | 50 | 30 | 80 |
| e3 | y4 | 0.1 | – | 100 | 100 |
| e4 | y4 | 0.1 | 20 | – | 20 |

A dash is a pair that is not stored; it means no loss. Year `y4` holds two events.

**Year-loss table.** The aggregate annual loss of a year is the sum of its events; the occurrence
annual loss is the loss of its largest event (the event with the largest total over all assets).

| Year | Mass | Aggregate total | a | b | Occurrence total | a | b |
|---|---|---|---|---|---|---|---|
| y1 | 0.3 | 10 | 10 | 0 | 10 | 10 | 0 |
| y2 | 0.3 | 0 | 0 | 0 | 0 | 0 | 0 |
| y3 | 0.1 | 80 | 50 | 30 | 80 | 50 | 30 |
| y4 | 0.1 | 120 | 20 | 100 | 100 | 0 | 100 |
| y5 | 0.1 | 0 | 0 | 0 | 0 | 0 | 0 |
| y6 | 0.1 | 0 | 0 | 0 | 0 | 0 | 0 |

In the occurrence columns each asset takes its loss in the year's largest event, so the asset
columns still add up to the total.

### Definitions

Write `L` for the annual portfolio loss, with values `T_t` in year `t` of mass `w_t` (the masses sum
to 1), and `L_c,t` for asset `c`'s loss in year `t`, so that `T_t = Σ_c L_c,t`. `F(x) = P(L ≤ x)`.

- **Expected annual loss (EAL)**: `E[L] = Σ_t w_t T_t`, read from CRC (`Statistic.MEAN`). It is the
  mean of the aggregate measure.
- **Exceedance probability**: `P(L > x)`, or `P(L ≥ x)` (CRC's `exceedance(x, inclusive=True)`).
  On the aggregate measure this is the **aggregate exceedance probability (AEP)** curve: the chance
  that a year's total loss reaches `x`. On the occurrence measure it is the **occurrence exceedance
  probability (OEP)** curve: the chance that the year's largest single event reaches `x`.
- **VaR at level q** (CRC's lower quantile, `Distribution.quantile(q)`):
  `VaR_q = min { x : F(x) ≥ q }`, the smallest loss whose cumulative probability reaches `q`, with no
  interpolation between years. A "1 in T years" loss is VaR at `q = 1 − 1/T` in this package.
- **CVaR at level q** (CRC's `Distribution.statistics(metrics=[Statistic.CVAR], level=q)`, upper
  tail): the mean loss over the upper tail of probability mass `1 − q`. When the cut falls inside
  the mass of a year (or of several years with the same total), that mass is counted in part:
  `CVaR_q = [ Σ_{T_t > VaR_q} w_t T_t + (1 − q − Σ_{T_t > VaR_q} w_t) × VaR_q ] / (1 − q)`.
- **Euler allocation of CVaR** (the package's `_shares`): asset `c`'s share is its own mean loss
  over the same tail, with the years at the cut taken by the same fraction:
  `f = (1 − q − Σ_{T_t > VaR_q} w_t) / Σ_{T_t = VaR_q} w_t`, clipped to [0, 1], and
  `s_c = [ Σ_{T_t > VaR_q} w_t L_c,t + f × Σ_{T_t = VaR_q} w_t L_c,t ] / (1 − q)`.
  Because `T_t = Σ_c L_c,t` in every year, `Σ_c s_c = CVaR_q`; the package checks this against CRC's
  CVaR to 1e-9 relative and raises `ArithmeticError` otherwise. The name comes from Euler's theorem
  on homogeneous functions: for a risk measure `ρ` that scales with position size, `ρ(L)` equals the
  sum over positions of position × marginal risk, and for CVaR the marginal risk of a position is
  its expected loss in the portfolio's tail (Tasche, "Capital allocation to business units and
  sub-portfolios: the Euler principle", arXiv:0708.2542).
- **VaR share** (also `_shares`): asset `c`'s mass-weighted mean loss over the years whose total
  equals `VaR_q`: `Σ_{T_t = VaR_q} w_t L_c,t / Σ_{T_t = VaR_q} w_t`.

### The figures

Command (the script is the block below, saved as `example.py`):

```sh
uv run python example.py
```

```python
import crc_framework as cf
import numpy as np
import pyarrow as pa

from crc_event_loss import (AnnualMeasure, EventLossTable, EventSet, IndependenceMethod,
                            YearWeights, annual_losses, brackets)

years = YearWeights.stratified({"s1": (6, ["y1", "y2"]), "s2": (4, ["y3", "y4", "y5", "y6"])})
events = EventSet.synthetic_years({"e1": "y1", "e2": "y3", "e3": "y4", "e4": "y4"},
                                  years=years, description="worked example, made up")
rows = {"event_id": ["e1", "e2", "e2", "e3", "e4"], "component_id": ["a", "a", "b", "b", "a"],
        "loss": [10.0, 50.0, 30.0, 100.0, 20.0]}
table = EventLossTable.from_losses(events, pa.table(rows), currency="USD",
                                   valuation_basis="example", label="example")
agg = annual_losses(table, measure=AnnualMeasure.AGGREGATE)
occ = annual_losses(table, measure=AnnualMeasure.OCCURRENCE)
print("weights", years.weights)
print("aggregate", agg.totals.tolist(), {c: v.tolist() for c, v in agg.components.items()})
print("occurrence", occ.totals.tolist(), {c: v.tolist() for c, v in occ.components.items()})

def mean(law):
    return law.statistics(metrics=[cf.Statistic.MEAN]).values[cf.Statistic.MEAN].value

def cvar(law, q):
    return law.statistics(metrics=[cf.Statistic.CVAR], level=q).values[cf.Statistic.CVAR].value

law = agg.distribution()
print("EAL", mean(law), {c: mean(agg.component_distribution(c)) for c in agg.components})
print("P(L >= x)", law.exceedance([0.0, 10.0, 80.0, 120.0], inclusive=True).tolist())
for measure, annual in (("aggregate", agg), ("occurrence", occ)):
    for lv in annual.risk([0.6, 0.85, 0.9]):
        print(measure, lv.probability, "VaR", lv.value_at_risk, "CVaR",
              round(lv.conditional_value_at_risk, 4),
              {s.id: (s.value_at_risk, round(s.conditional_value_at_risk, 4))
               for s in lv.attribution})

q = 0.85
alone = {c: (float(agg.component_distribution(c).quantile(q)),
             round(cvar(agg.component_distribution(c), q), 4)) for c in agg.components}
print("standalone VaR, CVaR at 0.85", alone)
(b,) = brackets(agg, levels=[q], independence=IndependenceMethod.RESAMPLED,
                samples=200_000, seed=1)
print("full dependence", b.comonotonic.value_at_risk,
      round(b.comonotonic.conditional_value_at_risk, 4))
print("independence (resampled)", b.independent.value_at_risk,
      round(b.independent.conditional_value_at_risk, 4))
# Two other allocation rules, computed here for comparison; the package offers neither.
total = agg.risk([q])[0].conditional_value_at_risk
print("proportional", {c: round(total * v[1] / sum(x[1] for x in alone.values()), 4)
                       for c, v in alone.items()})
w = np.asarray(years.weights)
print("leave-one-out", {c: round(total - cvar(cf.Distribution.discrete(agg.totals - v, w), q), 4)
                        for c, v in agg.components.items()})
try:
    agg.risk([0.95])
except ValueError as error:
    print("refused:", error)
```

Output:

```text
weights (0.3, 0.3, 0.1, 0.1, 0.1, 0.1)
aggregate [10.0, 0.0, 80.0, 120.0, 0.0, 0.0] {'a': [10.0, 0.0, 50.0, 20.0, 0.0, 0.0], 'b': [0.0, 0.0, 30.0, 100.0, 0.0, 0.0]}
occurrence [10.0, 0.0, 80.0, 100.0, 0.0, 0.0] {'a': [10.0, 0.0, 50.0, 0.0, 0.0, 0.0], 'b': [0.0, 0.0, 30.0, 100.0, 0.0, 0.0]}
EAL 23.0 {'a': 10.0, 'b': 13.0}
P(L >= x) [1.0, 0.5, 0.2, 0.1]
aggregate 0.6 VaR 10.0 CVaR 55.0 {'a': (10.0, 22.5), 'b': (0.0, 32.5)}
aggregate 0.85 VaR 80.0 CVaR 106.6667 {'a': (50.0, 30.0), 'b': (30.0, 76.6667)}
aggregate 0.9 VaR 80.0 CVaR 120.0 {'a': (50.0, 20.0), 'b': (30.0, 100.0)}
occurrence 0.6 VaR 10.0 CVaR 50.0 {'a': (10.0, 17.5), 'b': (0.0, 32.5)}
occurrence 0.85 VaR 80.0 CVaR 93.3333 {'a': (50.0, 16.6667), 'b': (30.0, 76.6667)}
occurrence 0.9 VaR 80.0 CVaR 100.0 {'a': (50.0, 0.0), 'b': (30.0, 100.0)}
standalone VaR, CVaR at 0.85 {'a': (20.0, 40.0), 'b': (30.0, 76.6667)}
full dependence 50.0 116.6667
independence (resampled) 50.0 91.981
proportional {'a': 36.5714, 'b': 70.0952}
leave-one-out {'a': 30.0, 'b': 66.6667}
refused: level 0.95 has tail mass 0.050000000000000044, smaller than the smallest year mass 0.1; the highest level these years support is 0.9 (return period 10.0 years)
```

Which of these the tests assert: the aggregate and occurrence year-loss tables, VaR and CVaR at
0.85 and 0.6 with both kinds of share, VaR 80 at 0.9 and the refusal at 0.95. The rest (EAL,
exceedance, the occurrence figures, the standalone figures, the brackets and the two other
allocation rules) were computed for this document by the script above and are not asserted by a
test.

At the 85% level, the tail has mass 0.15: all of year `y4` (total 120, mass 0.1) and half of year
`y3` (total 80, mass 0.05 of its 0.1). By hand: CVaR = (120 × 0.1 + 80 × 0.05) / 0.15 = 106.67;
a's share = (20 × 0.1 + 50 × 0.05) / 0.15 = 30; b's share = (100 × 0.1 + 30 × 0.05) / 0.15 = 76.67;
30 + 76.67 = 106.67.

### Why per-asset figures are not enough

A framework that works asset by asset can give each asset its expected annual loss and its own
exceedance curve. In the example:

- **Expected losses add.** a's EAL is 10, b's 13, the portfolio's 23. A mean is additive whatever
  the dependence, so per-asset expected losses do give the portfolio's EAL.
- **Tail figures do not.** a's own exceedance curve is `P(L_a ≥ 10) = 0.5`, `P(L_a ≥ 20) = 0.2`,
  `P(L_a ≥ 50) = 0.1`; b's is `P(L_b ≥ 30) = 0.2`, `P(L_b ≥ 100) = 0.1` (from the year-loss table).
  These two curves say nothing about whether a's bad years are b's bad years. With the same two
  curves, the portfolio CVaR at 85% is 116.67 if the assets have their bad years together (full
  dependence, the sum of their standalone CVaRs), 106.67 with the events as they are, and about 92
  if the assets are independent (91.981 by resampling 200,000 years with seed 1; it carries sampling
  error). Which one is right is decided by which events reach both assets, and that is exactly what
  the per-asset curves have dropped.
- **VaR does not even have a bound.** The sum of the standalone VaRs at 85% is 20 + 30 = 50, but the
  event-based VaR is 80: year `y3` hits both assets moderately at once. Full dependence bounds CVaR
  from above (no joint behaviour of the same marginals gives a larger CVaR); it does not bound VaR.
- **The split of a tail figure needs the joint years.** The standalone CVaRs (40 and 76.67) add up
  to 116.67, not to the portfolio's 106.67, because a's worst year (a loss of 50 in `y3`) is only
  half inside the portfolio's tail. A consistent split, one that adds up to the portfolio figure,
  has to read every asset in the same years: the Euler shares 30 and 76.67.

## 3. Alternatives considered

Each fork below was found in the code and its docstrings; the choice taken is marked.

### 3.1 Placing events in time: synthetic years or annual rates

| | What it gives | What it costs |
|---|---|---|
| **Synthetic years, with weights** (taken; `EventSet.synthetic_years`, `YearWeights`) | Any number of events per year, so both the year's sum and the year's largest event are exact by construction; years without events keep their mass; strata sampled unevenly are represented directly | The catalogue must come as years; tail levels are limited by the lightest year |
| **Annual rates** (taken, partly; `EventSet.annual_rates`) | The usual form of a stochastic event set; the occurrence law is exact for independent Poisson events: `P(largest ≤ x) = exp(−Σ_{i : l_i > x} λ_i)` (`occurrence_distribution`) | The aggregate annual loss needs a compound-Poisson calculation or a simulation |

Both are offered, but `annual_losses` refuses a rate set, and a rate set gets only the occurrence
law. The aggregate of a rate set was left out because each way of computing it is a modelling choice
(a convolution grid, or a seeded simulation with its sampling error). The prior-art note records
that CLIMADA's year sampling from rates rescales every sampled year so that the mean matches the
rate-based mean, by default; the package's position is that any such correction would have to be
reported, not applied silently.

### 3.2 Occurrence or aggregate

Both are offered as a closed choice (`AnnualMeasure.AGGREGATE`, `AnnualMeasure.OCCURRENCE`), and
`annual_losses` has no default: the caller must name one. They answer different questions: the
aggregate is what a year costs; the occurrence is the worst single event, which matters for
per-event covers and per-event capacity. The EAL is the mean of the aggregate measure only.

### 3.3 How several events in one year combine

- Aggregate: plain sum over the year's events, per asset and in total.
- Occurrence, taken: the year's largest event is the event with the **largest portfolio total**;
  each asset takes its loss **in that event**. The asset columns then add up to the year's total, so
  an occurrence result can be allocated by the same Euler rule. A tie between events of equal
  positive total goes to the smaller event id (string order) and is counted in a diagnostic
  (`occurrence_ties`).
- Not taken: each asset's own largest event of the year. It is each asset's own OEP basis, but the
  asset columns would no longer add up to the portfolio's occurrence loss, and no additive split
  would exist. In the example, `y4` would give a 20 and b 100 against an occurrence total of 100.
- Not taken: splitting a tie equally between the tied events. Listed as an open question.

### 3.4 Empirical quantiles or fitted tails

Taken: empirical only. Every figure is read from a `Distribution.empirical` (equal year masses) or
`Distribution.discrete` (unequal masses) of the year totals. Nothing is fitted, interpolated or
extrapolated. A level whose tail mass `1 − q` is smaller than the smallest year mass is refused, with
the highest supported level in the message (the example: 0.95 refused, 0.9 highest). A relative slack
of 1e-9 admits `q = 0.9` with ten equal years, where `1 − 0.9` is 0.09999999999999998 in floating
point.

Not taken: a fitted tail (for example a generalised Pareto above a threshold). It would give figures
beyond the catalogue, but the figure would then depend on the fit's family and threshold rather than
on the events; CRC's fitting functions remain available to a caller who wants that, as a separate,
named step.

### 3.5 Quantile convention: which loss is "1 in T"

Three conventions were compared (prior-art note, section 2; Oasis cross-check):

1. **CRC's lower quantile, taken.** `VaR_q = min{x : F(x) ≥ q}`, no interpolation.
2. **The rank convention of catastrophe-model tools.** The k-th largest annual loss has return period
   `1 / W_k`, where `W_k` is the cumulative mass of the k largest years (`N / k` for N equal years);
   the "1 in T" loss is the largest loss whose `P(L ≥ x)` reaches `1/T`.
3. **Interpolation between ranks**: linear in return period in Oasis LMF; in log return period in
   OpenQuake; linear or log-log in CLIMADA depending on the call (sources in section 7).

Conventions 1 and 2 are both quantiles; they take different ends of a flat part of the cumulative
distribution. Where `1/T` is exactly the cumulative mass of some years, the lower quantile is one
rank below the tools' figure: with 1,000 equal years, CRC's 1-in-100 is the 11th largest annual loss
and the tools' is the 10th (the design note in this repository; the cross-check asserts the
one-rank shift on 8 equal years). In the worked example (rank rule replicated from `tools_level` in
`src/flood_lab/risk/metrics.py`, run for this document):

| T (years) | q = 1 − 1/T | CRC VaR | Rank convention |
|---|---|---|---|
| 2 | 0.5 | 0 | 10 |
| 4 | 0.75 | 10 | 10 |
| 5 | 0.8 | 10 | 80 |
| 10 | 0.9 | 80 | 120 |

The package reports CRC's figure only, so that every quantile has one source. The flood study that
uses it computes the tools' figure itself and shows both, labelled.

### 3.6 Weighted or unweighted years

Taken: weights. `YearWeights` holds a positive, finite mass per year, summing to 1 within 1e-12;
`YearWeights.stratified` gives a year run in a stratum of N years, of which n were run, the mass
`N / (n × total years)`. Equal weights are passed to CRC as `Distribution.empirical` (CRC counts rank
masses exactly as K/N); unequal weights as `Distribution.discrete(values, weights)`.

Not taken: expanding a weighted catalogue into equal-weight trials by repeating years. It is exact
only when the weights have a small common denominator; the package refuses it rather than doing it
silently (`summary_inputs` raises on unequal weights).

### 3.7 Allocation of the tail figure

Three rules, on the example at 85% (aggregate; portfolio CVaR 106.67):

| Rule | a | b | Sum | Adds up to the portfolio CVaR |
|---|---|---|---|---|
| **Euler on CVaR** (taken): mean loss in the portfolio's tail years | 30.00 | 76.67 | 106.67 | yes, by construction |
| Proportional to standalone CVaR: `CVaR × CVaR_c / Σ CVaR_c` | 36.57 | 70.10 | 106.67 | yes, by scaling |
| Marginal, leave-one-out: `CVaR(all) − CVaR(all but c)` | 30.00 | 66.67 | 96.67 | no |

The last two rows were computed for this document; the package offers neither. Proportional
allocation adds up only because it is scaled to; it ranks assets by their own tails, which need not
be the portfolio's tail (here it credits a with its standalone worst year, `y3`, which is only half
inside the portfolio's tail). Leave-one-out does not add up in general, and needs one more portfolio
evaluation per asset. Euler on CVaR adds up, reads all assets in the same years and needs no extra
evaluation. At the boundary it uses the tie rule that CRC documents for the attribution of its own
`compute_risk` ("When the CVaR cutoff includes only part of a tied value's mass, each tied state
contributes the same fraction of its mass", `crc-framework-rs/docs/python.md`), applied here to a
general joint sample of years rather than to independent two-state outcomes.

### 3.8 Storage layout and formats

- **Event-loss table: long and sparse, taken.** One row per (event, asset) pair with a loss; pairs
  without loss need not be stored. Columns `event_id`, `component_id`, `intensity`, `damage_ratio`,
  `loss`. Not taken: a dense event × asset array, which is mostly zeros when events are local.
- **Year-loss table: dense, taken.** `AnnualLosses` holds a total per year and an array per asset,
  aligned to the years (assets × years). Allocation and brackets need every asset in every year.
- **Formats.** Parquet for the event-loss table, with the event set, measurements, currency, label,
  failures and diagnostics as JSON in the file's schema metadata; JSON documents for an event set and
  a year-loss table; all carry a format name and version. Not taken for now: the column names of
  Oasis's Open Results Data (an export is possible later), and an annual-loss artifact format
  proposed upstream but not released.

### 3.9 Where dependence comes from

Taken: only from shared events. Assets lose together when, and only when, one event reaches them.
Nothing else is modelled: no correlation of damage between assets within an event, no damage
variability within an event (one damage ratio per event and asset, the impact's value), no
correlation between events or years. Not taken: a stated correlation model (a copula by distance,
for example), which is the route when no events exist. As a check rather than a model, `brackets`
reports the same assets added under full dependence (comonotonic: sums of standalone VaR and CVaR,
each from CRC) and under independence (exact by `compute_risk` when every asset has at most two
annual values; otherwise years drawn independently per asset, with a stated seed and sample count).

### 3.10 Values a damage curve refuses, and missing pairs

Taken: a value CRC's `Impact.evaluate` refuses (for example a depth beyond a tabulated curve's last
point) becomes a `Failure` row with CRC's error code; it is never clamped to the curve's end and never
counted as zero. Aggregation then refuses (`FailurePolicy.REFUSE`, the default) or leaves the
failing assets out of every sum and names them (`FailurePolicy.EXCLUDE_COMPONENT`). Not taken:
clamping, which the three open-source frameworks compared do (section 7). An (event, asset) pair
absent from the intensities is no loss and counted (`MissingIntensity.NO_LOSS`, default), or an
error (`MissingIntensity.ERROR`).

## 4. Decisions taken

Each with the reason and the evidence that would change it.

1. **Every figure of a loss distribution is CRC's.** The package adds losses and builds a CRC
   `Distribution`; quantile, CVaR, mean and exceedance come from CRC. *Reason:* one implementation of
   each statistic, and the package shrinks when CRC grows. *Exceptions, all in `_aggregate.py`:* the
   asset shares (CRC has no allocation for a general joint sample), the full-dependence sums, and the
   Poisson occurrence masses of a rate set. *Would change if* CRC offered allocation on a joint
   sample (section 8).
2. **Events in weighted synthetic years; rates for occurrence only.** *Reason:* sums within a year are
   exact on years; stratified catalogues need weights. *Would change if* an exact or stated method
   for the aggregate of a rate set were agreed.
3. **Occurrence and aggregate are both offered, with no default.** *Reason:* they answer different
   questions, and a default would hide the choice. *Would change if* users only ever needed one.
4. **Occurrence picks the event with the largest portfolio total; assets take their loss in it;
   ties go to the smaller event id and are counted.** *Reason:* keeps asset columns additive, so the
   occurrence result can be allocated. *Would change if* per-asset occurrence curves were needed (they
   come from per-asset tables) or a tie rule were preferred.
5. **VaR is CRC's lower quantile, with no interpolation.** *Reason:* one source for every quantile;
   the convention is stated. *Would change if* CRC offered the rank convention as a named option; the
   package would then report both from CRC.
6. **Levels beyond the catalogue are refused.** *Reason:* no year stands for a thinner tail; a figure
   there would be an extrapolation. OpenQuake returns NaN beyond its effective time (section 7).
   *Would change if* a stated tail model were accepted as a separate, labelled step.
7. **Euler allocation for CVaR; mean loss in the VaR years for VaR.** *Reason:* additive, same years
   for every asset, same tie rule as `compute_risk`. *Would change if* the users of shares needed a
   different question answered (for example, the effect of removing an asset, which is
   leave-one-out).
8. **Dependence only from shared events; brackets as a reference, not a model.** *Reason:* when a
   hazard model gives events, the events carry the joint behaviour and no parameter needs fitting.
   The brackets bound CVaR (full dependence from above) but not VaR, and are reported as such.
   *Would change if* damage variability within events were added; it would need a stated
   distribution per damage ratio.
9. **Strict on inputs; refused values kept as failures.** *Reason:* a clamped or zeroed value
   changes the loss silently. *Would change if* a stated clamp option were wanted as a sensitivity.
10. **Closed choices are enums, identities are open strings, writes are atomic and never overwrite by
    default, diagnostics travel with every result.** *Reason:* crc-sdk's own rules
    (`crc-sdk/AGENTS.md`). The package imports only crc_framework, numpy and pyarrow, and names no
    hazard, place or asset type (both checked by `tests/event_loss/test_package.py`).

**What the package refuses with an error**, and why:

| Refusal | Where | Why |
|---|---|---|
| A level with tail mass below the smallest year mass (also in `brackets`, and below `1/samples` when resampling) | `AnnualLosses.risk`, `brackets` | No year stands for it |
| Year sums on a rate set | `annual_losses` | The aggregate of a rate set is not provided |
| `occurrence_distribution` on a year set, or on a table with failure rows | `occurrence_distribution` | Rates only; an event's loss is unknown while one of its values is refused |
| Aggregation of a table with failure rows under `REFUSE` | `annual_losses` | A refused value is never counted as zero |
| Year masses not positive and finite, not summing to 1 within 1e-12, repeated year ids; a stratum with more years run than it stands for | `YearWeights` | The masses must form a probability law |
| An event in a year that is not in the set; a negative or non-finite rate | `EventSet` | Every event must have a place in time |
| Unknown event ids, assets without an exposure, a repeated (event, asset) pair, nulls or empty ids, columns of the wrong type | `EventLossTable` | A row must be attributable to exactly one event and asset |
| Intensity measurement different from the impact's input; impact output not a `cf.Ratio`; a non-finite loss; a negative loss in `from_losses`; an absent pair under `MissingIntensity.ERROR` | `EventLossTable` | Typed measurements, as in crc-sdk |
| Writing over an existing file without `overwrite=True`; reading a file of another format or version | `EventLossTable.write`, `read` | Atomic writes that keep existing files |
| Unequal weights to `summary_inputs` | `summary_inputs` | No silent expansion to equal trials |
| `EXACT_TWO_STATE` with an asset of more than two annual values; `RESAMPLED` without samples and seed | `brackets` | Exact only where exact; sampling only when stated |
| Shares that do not add up to CRC's CVaR within 1e-9 relative (`ArithmeticError`); a VaR that is not any year's total; a CVaR that CRC does not give as finite | `_shares`, `_var_cvar` | Internal consistency with CRC |

## 5. The interface

All public names are imported from `crc_event_loss` (`src/crc_event_loss/__init__.py`); the modules
are private.

| Name | Kind | What it is |
|---|---|---|
| `Timeline` | enum | `SYNTHETIC_YEARS`, `ANNUAL_RATES` |
| `YearWeights` | frozen dataclass | `year_ids`, `weights`; `equal(ids)`, `stratified({stratum: (years it stands for, years run)})`, `equal_weights` |
| `EventSet` | immutable class | `synthetic_years({event: year}, years=, description=, provenance=)`, `annual_rates({event: rate}, description=, provenance=)`; `rate(event)`, `years`, `to_json`, `from_json` |
| `Exposure` | frozen dataclass | `(component_id, value, impact)`: the amount a damage ratio of 1 corresponds to, and which impact applies |
| `MissingIntensity` | enum | `NO_LOSS` (default), `ERROR` |
| `Failure` | frozen dataclass | `event_id, component_id, intensity, code, message` of a refused value |
| `EventLossTable` | immutable class | `from_intensities(events, intensities, intensity=, exposures=, impacts=, currency=, valuation_basis=, label=, missing=)`, `from_losses(events, losses, currency=, valuation_basis=, label=)`; `to_arrow`, `write(path, overwrite=False)`, `read(path)`; `component_ids`, `failures`, `diagnostics`, `loss` (a `cf.Measurement("loss", currency)`) |
| `FailurePolicy` | enum | `REFUSE` (default), `EXCLUDE_COMPONENT` |
| `AnnualMeasure` | enum | `AGGREGATE`, `OCCURRENCE` |
| `annual_losses(table, measure=, failures=)` | function | The year-loss table, as `AnnualLosses` |
| `AnnualLosses` | frozen dataclass | `measure, years, totals, components, currency, valuation_basis, label, diagnostics`; `distribution()`, `component_distribution(id)`, `risk(levels)` → tuple of `cf.RiskLevel` with `cf.RiskAttribution` per asset; `to_json`, `from_json` |
| `occurrence_distribution(table)` | function | For a rate set: the largest event loss of a year, as `cf.Distribution.discrete` |
| `IndependenceMethod` | enum | `EXACT_TWO_STATE`, `RESAMPLED` |
| `brackets(annual, levels=, independence=, samples=, seed=)` | function | One `Bracket` per level |
| `Bracket` | frozen dataclass | `level, comonotonic, independent, from_events` (each a `cf.RiskLevel`), `independence_method, samples, seed, diagnostics` |
| `summary_inputs(annual)` | function | `totals` and `components` as plain arrays, equal weights only (the input form of an annual-loss summary proposed upstream, not released) |
| `FORMAT`, `FORMAT_VERSION` | constants | `"crc-event-loss"`, `"0.1"` |

### Inputs and outputs

- **Intensities** (`from_intensities`): an Arrow table with `event_id` (string), `component_id`
  (string) and `value` (float64), in the `cf.Measurement` given as `intensity`, which must equal
  every used impact's `input`. Each impact's `output` must be a `cf.Ratio`; a ratio in percent is
  divided by 100. Loss = damage ratio × the exposure's `value`.
- **Losses** (`from_losses`): an Arrow table with `event_id`, `component_id`, `loss` (float64,
  finite, non-negative).
- **Event-loss table**, stored columns: `event_id` (string, not null), `component_id` (string, not
  null), `intensity` (float64, null when built from losses), `damage_ratio` (float64, null when built
  from losses), `loss` (float64, not null), in the table's `currency` and `valuation_basis` (open
  strings).
- **Year-loss table** (`AnnualLosses`): `totals[i]` and `components[c][i]` belong to
  `years.year_ids[i]`, in the table's currency; years without an event hold 0. Arrays are read-only.
- **Risk** (`AnnualLosses.risk`): CRC's `RiskLevel(probability, value_at_risk,
  conditional_value_at_risk, attribution)` with one `RiskAttribution(id, value_at_risk,
  conditional_value_at_risk)` per asset, in currency units.
- **Diagnostics**: CRC `Diagnostic`s with counts: pairs taken as no loss
  (`pairs_absent_as_no_loss`), refused values by error code (`impact_refused_values`), excluded
  assets (`components_excluded`), occurrence ties (`occurrence_ties`), years without events
  (`years_without_events`), and the bracket method (`independence_exact`, `independence_resampled`).

### File formats

| Object | Format | Header |
|---|---|---|
| Event-loss table | Parquet, written atomically (temporary file, then rename) | schema metadata key `crc_event_loss`: a JSON document with `format`, `version`, `object: "event_loss_table"`, the event set, the loss and intensity measurements, currency, valuation basis, label, asset order, failures and diagnostics |
| Event set | JSON | `object: "event_set"`; timeline, description, provenance, `[event, year or rate]` pairs, years and weights |
| Year-loss table | JSON | `object: "annual_losses"`; measure, years and weights, totals, components with their order, currency, valuation basis, label, diagnostics |

`read` and `from_json` refuse any other format name, version or object kind; each object reads back
equal to what was written (tested).

### A short example

The worked example again, this time built from depths through a CRC damage curve. Command:
`uv run python interface.py` (pandas is used only to print).

```python
import tempfile
from pathlib import Path

import crc_framework as cf
import pyarrow as pa

from crc_event_loss import (AnnualMeasure, EventLossTable, EventSet, Exposure,
                            YearWeights, annual_losses)

# The worked example: y1 and y2 stand for 6 of 10 years, y3 to y6 for the other 4.
years = YearWeights.stratified({"s1": (6, ["y1", "y2"]), "s2": (4, ["y3", "y4", "y5", "y6"])})
events = EventSet.synthetic_years(
    {"e1": "y1", "e2": "y3", "e3": "y4", "e4": "y4"},
    years=years, description="worked example, made up")

# A damage curve (depth in metres -> damage ratio) and two components worth 100 and 200.
depth = cf.DepthAboveGround(unit=cf.LengthUnit.METRE)
curve = cf.Impact.tabulated([(0, 0), (1, 0.5), (3, 1)], input=depth, output=cf.Ratio())
intensities = pa.table({
    "event_id":     ["e1", "e2", "e2", "e3", "e4"],
    "component_id": ["a",  "a",  "b",  "b",  "a"],
    "value":        [0.2,  1.0,  0.3,  1.0,  0.4],   # metres
})
table = EventLossTable.from_intensities(
    events, intensities, intensity=depth, impacts={"curve": curve},
    exposures=(Exposure("a", 100.0, "curve"), Exposure("b", 200.0, "curve")),
    currency="USD", valuation_basis="replacement cost", label="example")
print(table.to_arrow().to_pandas().round(6))

annual = annual_losses(table, measure=AnnualMeasure.AGGREGATE)
print("totals", annual.totals.round(6).tolist())
law = annual.distribution()                       # a crc_framework.Distribution
mean = law.statistics(metrics=[cf.Statistic.MEAN]).values[cf.Statistic.MEAN].value
print("expected annual loss", round(mean, 6))
(level,) = annual.risk([0.85])
print("VaR", round(level.value_at_risk, 6), "CVaR", round(level.conditional_value_at_risk, 6))
print({s.id: round(s.conditional_value_at_risk, 6) for s in level.attribution})

with tempfile.TemporaryDirectory() as tmp:
    path = table.write(Path(tmp) / "example.parquet")
    print("read back equal:", EventLossTable.read(path) == table)
```

Output (rounded to six decimals in the script, because a ratio read off the curve times a value
need not be an exact float):

```text
  event_id component_id  intensity  damage_ratio   loss
0       e1            a        0.2          0.10   10.0
1       e2            a        1.0          0.50   50.0
2       e2            b        0.3          0.15   30.0
3       e3            b        1.0          0.50  100.0
4       e4            a        0.4          0.20   20.0
totals [10.0, 0.0, 80.0, 120.0, 0.0, 0.0]
expected annual loss 23.0
VaR 80.0 CVaR 106.666667
{'a': 30.0, 'b': 76.666667}
read back equal: True
```

`from_intensities` evaluates each impact's values in one call. CRC's `Impact.evaluate` refuses the
whole array when one value is outside a tabulated curve (observed with crc-framework 1.1.0 and
tested in `test_refused_value_becomes_a_failure`: 4 m on a curve that ends at 3 m gives one failure
with code `out_of_domain`), so on a refusal the package evaluates value by value and keeps the
others.

## 6. Verification

**Offline tests** (`tests/event_loss/`, run with `uv run pytest -q tests/event_loss`; on
2026-12-01: 19 passed, the cross-check file skipped):

| File | Tests | What they check |
|---|---|---|
| `test_worked_example.py` | 4 | A second hand-worked example (four equal years, a damage curve, three events): year totals 175, 0, 200, 0; VaR 175 and CVaR 200 at 0.75; CVaR shares a 0, b 200; VaR shares a 75, b 100; full-dependence VaR 100 and CVaR 275 (the event-based VaR lies above the full-dependence VaR, the CVaR below); occurrence total 150 in the year with two events |
| `test_aggregate.py` | 7 | The worked example of section 2; occurrence with weighted years; refusal at 0.95 and admission at 0.9; occurrence ties counted; the Poisson occurrence law against `exp(−rate)` masses to 1e-12; exact independence against resampled (200,000 draws, CVaR within 2%, shares within 5%); shares summing to CVaR and to VaR on a random table of 40 years at five levels |
| `test_events_and_table.py` | 6 | Year weights and strata; event-set JSON round trip; a refused value becoming a failure, and both failure policies; missing pairs and unknown ids; Parquet round trip and no overwrite; `from_losses` |
| `test_package.py` | 2 | Imports limited to crc_framework, numpy, pyarrow and the standard library; no hazard, place or asset-type word in the code |

**Cross-check against Oasis LMF.** `tests/event_loss/test_oasis_crosscheck.py`, run with
`uv run --with oasislmf==2.5.10 pytest -q tests/event_loss` (the recipe `event-loss-crosscheck` in
the `justfile`). Oasis LMF is a test dependency only (BSD-3-Clause). The package's year totals, for
both measures, on two made-up tables (8 equal years; 6 years with stratified masses 0.3, 0.3, 0.1,
0.1, 0.1, 0.1) are passed to Oasis's own exceedance-table writers, `write_ept` (equal weights) and
`write_ept_weighted` (period weights), from `oasislmf.pytools.lec.aggreports.write_tables`. Oasis's
own summing of events into periods is not driven, because it reads Oasis's binary streams. Oasis
holds losses in float32, so the losses are whole numbers and comparisons allow 1e-6 relative.

On 2026-12-01 this ran 31 tests, all passed (the 19 above and 12 cross-check tests). What the 12
assert:

- **Agree:** the ranked annual losses are identical; the return period Oasis gives the k-th largest
  loss is `1 / W_k` to 1e-6, and CRC's `P(L ≥ L_k)` equals `W_k` to 1e-12; CRC's VaR anywhere inside a
  rank's interval of levels is that rank's loss.
- **Agree with equal weights:** Oasis's TVaR at rank k equals CRC's CVaR at `1 − k/N` to 1e-6.
- **Differ, as expected and asserted:** (1) between ranks Oasis interpolates linearly in return
  period, so its loss lies at or above CRC's VaR; (2) at a return period that is a rank's own
  (`T = 1/W_k`, equal weights), CRC's VaR is the next smaller loss, one rank below Oasis's; (3) with
  period weights, Oasis's TVaR is the running mean of the ranked losses with every period counted
  once, while CRC's CVaR is weighted by the year masses; the test asserts both formulas and that they
  differ on at least one rank.

No committed record of this run exists beyond the test file; the counts above are from the run on
2026-12-01.

**First real use.** A flood study in this repository uses the package on 150 simulated storms
standing for 1,000 synthetic years, with 16,827 buildings in the sums (record
`site/flood/tests/records/f6.json`, created 2026-12-01, crc-framework 1.1.0). Checks recorded there:
the expected annual loss from the event-loss table agrees with the one CRC computes from per-asset
depth curves to within 6.7e-8 relative (largest over buildings and four substation curve families);
for each curve family the event-based CVaR at 99% is at or below the full-dependence bracket;
occurrence and aggregate are equal year by year, as they must be with one storm per year.

**Not verified.**

- No comparison with a commercial catastrophe model or with another open framework's event-to-year
  summing; only the ranking step was compared with Oasis.
- The Euler shares were checked by hand on small examples and for additivity on a random table;
  no other implementation of Euler allocation was run against them.
- The Poisson occurrence formula was checked against its own closed form, not against another tool;
  the prior-art note records that the formula `1 − exp(−Σ rates)` was not found printed in the
  sources read.
- The resampled independence bracket carries sampling error that is not reported as an interval.

## 7. Comparison with other frameworks

The paths other frameworks and published practice take are described in full, with sources, in this
package's background document, `background-event-loss.md`, compiled from AI-generated research. The
table below is taken from `docs/research/event-loss-prior-art.md` (code read on 2026-11-27 at CLIMADA
6.2.0, Oasis LMF commit 66d4d55e, OpenQuake 3.26.2) and section 4 of
`docs/research/framework-comparison.md` (read 2026-11-29), with section 8 of the latter applied
(OpenQuake's released version is 3.26.2; CLIMADA's interpolation depends on the call). Both notes are
web- and code-sourced: claims marked ✓ were re-checked against the code by the author of those
notes; the other cells come from research agents' reading and are unverified. Nothing was added from
memory.

| Concern | CLIMADA 6.2.0 | Oasis LMF 2.5.10 | OpenQuake 3.26.2 | `crc_event_loss` |
|---|---|---|---|---|
| Timeline | Annual rate per event (`Hazard.frequency`); years only by Poisson sampling (`util/yearsets.py`) | Events mapped to periods; optional period weights (`periods.bin`, default 1/P) | Implicit rate 1/effective time per event | Weighted synthetic years, or rates |
| Year sum and largest event | Sum only; `calc_freq_curve` is per event ✓ | AEP = sum, OEP = max, one pass ✓ (`lec/manager.py:175-191`) | `aep` sum, `oep` max, `ep` per event | Both (`AGGREGATE`, `OCCURRENCE`) |
| Return-period loss | RP = 1 / cumulative frequency ✓; `calc_freq_curve` linear, end values held (deprecated for this use); `ImpactFreqCurve.interpolate()` log-log, NaN outside ✓ | RP = P/k, or 1 / cumulative weight with weights ✓; linear between ranks | RP = effective time / k ✓; interpolated in log return period | CRC lower quantile, no interpolation |
| Beyond the catalogue | End values held, or NaN, by call | Dropped | NaN ✓ | Refused with an error |
| Tail mean | None found | TVaR (running mean of ranked losses), unweighted in the weighted routine (tested here) | None found | CRC CVaR, weighted, boundary year in part |
| Average annual loss | `aai_agg` = Σ rate × loss; per exposure `eai_exp` | Period-weighted mean and standard deviation | Per aggregation id | CRC mean of the aggregate law |
| Attribution of tail figures | None (means only, additive) | None (separate curves per summary id) | None (separate curves per tag) | Euler shares of CVaR; VaR shares |
| Dependence | Shared events | Shared events, plus correlated damage sampling | Shared events, plus asset correlation 0 or 1 in damage sampling | Shared events only |
| Full-dependence and independence brackets | None found | None found | None found | `brackets` |
| Damage variability within an event | None (mean curve) | Sampled from damage bins | Sampled with a coefficient of variation | None |
| Intensity above the curve | Clamped ✓ (`np.interp`) | Hazard pre-binned | Clipped ✓ | Failure, never clamped |
| Licence | GPL-3.0 ✓ | BSD-3-Clause ✓ | AGPL-3.0 | AGPL-3.0-or-later (this repository) |

Sources, as cited in the two notes: CLIMADA `climada/engine/impact.py` (`calc_freq_curve` l. 767-805,
`ImpactFreqCurve.interpolate` l. 2334-2404, `impact_per_year` l. 395-434), `climada/util/yearsets.py`,
`climada/entity/impact_funcs/base.py:113-130`; Oasis LMF `oasislmf/pytools/lec/manager.py:175-191`,
`oasislmf/pytools/lec/aggreports/write_tables.py` (`write_ept_weighted` l. 488-640),
`oasislmf/pytools/common/input_files.py:637-673`, ktools `docs/md/ORDOutputComponents.md`; OpenQuake
`openquake/risklib/scientific.py` (`losses_by_period`, clipping l. 280-291),
`openquake/calculators/post_risk.py`, and the event-based risk outputs page of the OpenQuake manual;
Homer and Li, CAS E-Forum, Spring 2017; SOA study note GI 301 (2025); Tasche, arXiv:0708.2542.

In short: the package follows the common practice where one exists (sum within the event, then
within the year, then rank; AEP and OEP as two named measures; year weights, as Oasis has them;
no figures beyond the catalogue, as OpenQuake). It differs in the quantile convention (CRC's lower
quantile, not the rank convention), in refusing rather than clamping intensities outside a curve, and
in two features the notes found in none of the three: Euler shares of a tail figure, and the
dependence brackets.

**Questions that would place another design against this one:**

1. Are events placed in simulated years, given annual rates, or both? Can years carry unequal
   weights?
2. Is the annual loss the year's sum of events, its largest event, or both? For the largest event,
   is it chosen by portfolio total or per asset, and how are ties broken?
3. Which quantile convention gives a "1 in T" loss: lower quantile, the rank convention, or an
   interpolation (and in which scale)?
4. How is the tail mean defined at a boundary year, and does it use the year weights?
5. What is returned for a level beyond the simulated years?
6. Is a tail figure allocated to assets, and by which rule? Do the shares add up to the total?
7. Where does dependence between assets come from: shared events only, a correlation model, or
   both? Is damage sampled within an event?
8. What happens to an intensity outside a damage curve?
9. How are event-loss and year-loss tables stored, and are the event set and its weights stored
   with them?

## 8. What it needs from CRC, and what it does itself

**What CRC 1.1.0 has and lacks**, checked in the released files:

- crc-sdk 1.1.0 exports no event set, event-loss table, year-loss table, loss aggregation or risk
  allocation. Checked in the export list of `crc-sdk/crc_sdk/contracts/api/public-api.json`; its
  `removals` list moves `Distribution` and its relatives out of crc-sdk. `crc-sdk/docs/api-reference.md`
  states that numerical distributions and impacts belong to `crc_framework`.
- crc-framework 1.1.0 exports `Distribution` (with `empirical`, `discrete`, `quantile`, `cdf`,
  `exceedance`, `mass`, `statistics`), `Statistic` (including `MEAN` and `CVAR`), `Impact`
  (with `evaluate`, `expectation`, `pushforward`), `compute_risk`, `BinaryOutcome`, `RiskResult`,
  `RiskLevel`, `RiskAttribution` and `Diagnostic`. Checked in
  `crc-framework-rs/python/crc_framework/contracts/api/public-api.json`. Its `Event` and `EventCount`
  are climate-index counts (frost day, hot day, dry day, freeze-thaw cycle), not hazard events.
- The quantile and CVaR conventions are those of `crc-framework-rs/docs/python.md` ("Rank scenarios
  and independent risk"; "A partially included atom contributes exactly its included mass").
- The only sum across assets is `compute_risk`, which "sums independent contributions" of two-state
  outcomes (`crc-framework-rs/docs/python.md`; `semantics.risk_aggregation` in the framework's
  `public-api.json`). There is no expectation or allocation over a joint sample of years.
- `crc-framework-rs/README.md`: "Application-specific workflows belong in packages built on this
  framework." The package is built as such a package.

**The boundary today.**

| Step | Done by |
|---|---|
| Damage ratio from intensity | CRC: `Impact.evaluate` (with the package's value-by-value fallback on a refusal) |
| Typed measurements of intensity and loss | CRC: `Measurement`, `Ratio`, `DepthAboveGround` etc. |
| Event set, year weights, event-loss table, file formats | Package |
| Sums within an event and a year; occurrence selection | Package (numpy) |
| Annual-loss law | CRC: `Distribution.empirical`, `Distribution.discrete` |
| EAL, exceedance, VaR, CVaR | CRC: `statistics`, `exceedance`, `quantile` |
| Refusal of levels beyond the catalogue | Package |
| Euler shares of CVaR, VaR shares | Package (`_shares`) |
| Poisson occurrence law of a rate set | Package (masses), CRC (`Distribution.discrete`) |
| Full-dependence bracket | Package sums standalone figures that CRC computes |
| Independence bracket | CRC `compute_risk` (two-state), or package resampling with CRC statistics |
| Diagnostics | CRC `Diagnostic` type; the package writes its own JSON form |

One dependency is outside CRC's declared contract: the package constructs `cf.RiskLevel`,
`cf.RiskAttribution` and `cf.Diagnostic` directly. The framework's `public-api.json` lists
properties for these three classes but no constructor, so their construction works at 1.1.0 but is
not part of the declared interface.

**The smallest additions to CRC that would let the package shrink or disappear**, in order of what
they would remove:

1. **Risk on a joint sample.** A function that takes year masses, a total per year and a loss per
   asset and year, and returns `RiskResult` (VaR, CVaR and attribution at each level), with the same
   tie rule `compute_risk` already uses. This would remove `_shares` and the full-dependence code, and
   would put every reported figure in CRC.
2. **Declared constructors** for `RiskLevel`, `RiskAttribution` and `Diagnostic`, and a JSON form for
   `Diagnostic`, so that results built outside `compute_risk` stay within the contract.
3. **Per-value refusal in `Impact.evaluate`**: a result that marks refused elements instead of
   refusing the array, which would remove the value-by-value fallback.
4. **A named second quantile convention** (the rank convention of catastrophe tools), so that both
   "1 in T" figures come from CRC.
5. **An event set and an event-loss table in crc-sdk** (identities, year or rate, weights, a long
   table with a declared schema and an artifact format), with the two year sums. With 1 to 5 the
   package would disappear; without 5, it would reduce to the event set, the table and the sums.

Upstream, open pull requests (crc-framework-rs #27 and crc-sdk #47, not part of the 1.1.0 release)
propose an annual-loss simulator and summary that start from per-location damage curves and a stated
correlation by distance, with no events. The package was named so as not to repeat their names, and
`summary_inputs` hands its arrays in the form that summary takes, for equal weights. The two routes
answer different starting points, events or curves.

## 9. Limits and open questions

**Limits.**

- Losses are ground-up: no deductibles, limits, shares or reinsurance.
- One damage ratio per event and asset; no damage variability within an event.
- A rate set gets the occurrence law only: no aggregate annual loss, and so no EAL from a rate set.
- Tail figures stop at the lightest year: with 1,000 equal years, at a return period of 1,000.
- `q = 1 − 1/T` computed in floating point can fall on either side of a cumulative mass that is a
  float sum of year weights; the cross-check notes this for weighted years and the one-rank shift is
  asserted only for equal weights. A request by return period, exact in rational arithmetic, is not
  offered.
- One impact choice per table (named by `label`); several curves mean several tables over one event
  set. Combining tables of different assets into one portfolio is done by the caller through the
  `AnnualLosses` constructor; the package has no function for it.
- The `AnnualLosses` constructor does not check that the asset columns add up to the totals; an
  inconsistent object is caught only when `risk` finds the shares do not add up.
- Resampled independence brackets carry sampling error; only seed and count are reported.
- Dense year-loss tables hold assets × years floats in memory and in JSON.
- The 1.1.0 behaviours the package depends on (`Impact.evaluate` refusing a whole array, the
  construction of result classes) are observed, not declared.

**Open questions** (from the design note and the reviewers' guide in this repository).

1. Should a return-period loss in the rank convention also be offered, and from CRC?
2. Should an annual-loss summary in CRC accept year weights, or should weighted catalogues be
   expanded to equal trials first?
3. Is there a preferred exact independence bracket for assets with many annual values (for example a
   convolution on a stated grid)?
4. Should an intensity above a curve's last point stay refused, or should a stated clamp be an
   option?
5. Should occurrence ties be split equally between tied events rather than given to the smaller id?
6. Storage: this package's Parquet format, an Oasis-style export, or a CRC artifact format once one
   exists?

### 9.1 Points raised by two further research reports (2 December 2026)

Two AI deep-research reports on composite assets (summarised with their sources in
`background-composite-assets.md` and `background-event-loss.md`; web-sourced, unverified) name four places where assets made
of parts meet event loss. How this package stands on each:

| Point | Where the package stands |
|---|---|
| Terms that act on the whole asset (a site deductible or limit; a collapse state that overrides the parts) must be applied within each event, before years are ranked | The order of operations already allows it: losses are summed within an event, then within a year, and only then ranked. No such term is implemented (the losses are ground-up). If one is added, it belongs between the sum over an asset's parts and the sum over the event |
| Dependence between the parts of one asset changes the tail | Each part takes one mean damage ratio per event, so parts of one asset move together within an event and nothing is sampled. This is stated as a limit above; a sampled model with a correlation would be a separate design |
| Some results do not add up (downtime, loss of function, loss of connection in a network) | Out of scope: every figure here is a money loss that adds. The tail allocation assumes additivity |
| Splitting assets into parts multiplies the work over events | Expected and not measured. The sums are done on arrays; the cost at the scale of a city has not been measured |

One further open question from the same reports: whether the event-loss and year-loss tables should
use the column names of Oasis's Open Results Data standard, so that results can be compared with other
tools without a translation step.

## 10. Pointers

- `src/crc_event_loss/__init__.py`: the public names.
- `src/crc_event_loss/_events.py`: `Timeline`, `YearWeights`, `EventSet`.
- `src/crc_event_loss/_table.py`: `EventLossTable`, `Exposure`, `Failure`, `MissingIntensity`, `FailurePolicy`, Parquet I/O.
- `src/crc_event_loss/_aggregate.py`: `annual_losses`, `AnnualLosses`, `_shares` (Euler), `occurrence_distribution`, `brackets`, `summary_inputs`.
- `src/crc_event_loss/_format.py`: format name and version, diagnostics as JSON.
- `tests/event_loss/test_aggregate.py`: the worked example of section 2 and the aggregation tests.
- `tests/event_loss/test_worked_example.py`: the second hand-worked example, built through a damage curve.
- `tests/event_loss/test_events_and_table.py`: event sets, weights, failures, file round trips.
- `tests/event_loss/test_package.py`: import and naming limits.
- `tests/event_loss/test_oasis_crosscheck.py`: the comparison with Oasis LMF 2.5.10.
- `justfile`, recipe `event-loss-crosscheck`: runs the tests with Oasis LMF.
- `src/flood_lab/risk/event_loss.py`, `src/flood_lab/risk/metrics.py`: the first caller.
- `site/flood/tests/records/f6.json`: the recorded checks of the first use.
- `docs/research/event-loss-prior-art.md`, `docs/research/framework-comparison.md`: the comparison sources.
- `docs/flood/event-loss-extension.md`, `docs/crc-event-loss-for-reviewers.md`: the earlier design note and reviewers' guide.
