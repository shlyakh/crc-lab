# System description

How the parts of this repository's systems work: one document per mechanism, written to stay true as
the work goes on. A document here explains a method or a component (what it computes, on what data,
with a worked example and the code and tests that hold it), not a result or a decision.

This folder is separate from:

- `docs/briefs/`: short answers to questions of the moment (dated, written for a meeting or a demo);
- `docs/algorithms.md`: the list of every calculation with its formula, parameters and weakness;
- `docs/flood/reports/` and `docs/reports/`: what each stage did and found.

## Documents

- [euler-allocation.md](euler-allocation.md): how a portfolio's tail loss (CVaR) is split among
  components so that the shares add up to the total, with the worked example the tests check by hand
  (`crc_event_loss`).
