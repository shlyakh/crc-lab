# Study answers: raising substations, and parametric triggers

Date: 2026-12-01
Status: draft for the owner's review

Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

**Summary.** At three of the four Brooklyn waterfront substations studied, the expected loss from flooding is too small for a raise to pay unless the raise is cheap. Behind Farragut's recorded wall, raising the wall further does not pay against its own published project cost. Without the wall, the answer depends on which damage-curve family is believed. For a parametric cover on rain, three of the four indices tested cannot be told apart by the scores measured. For a cover on the sea, the study measures the main problem: the gauge record and the hazard model disagree about how often the levels are reached. These answers are read from committed results; nothing was recomputed for this brief.

## (a) Should a substation be raised, and what does flooding cost?

**Terms.** *Expected annual loss* (EAL) is the mean loss per year. *Break-even* is the most a measure may cost and still have a benefit-cost ratio of 1, at FEMA's 7% discount rate. Each EAL range spans the four damage-curve families at the mid placeholder replacement value [P]. "Dry" means dry to the end of the hazard curve (1,000 years on the central curve).

| Site and case | EAL rain | EAL coastal | EAL combined | Break-even at 7% (measure, life) |
| --- | --- | --- | --- | --- |
| Farragut, behind +14.0 ft NAVD88 wall | $18.5k to $846.7k | $28.6k to $182.8k | $110.1k to $1.03 M | wall crest to +16.95 ft, 50 y: $249.8k to $1.64 M ($395.3k to $2.52 M with full credit for years rarer than 1,000) |
| Farragut, no wall | $18.5k to $846.7k | $99.0k to $801.9k | $180.4k to $1.65 M | equipment raised 0.9 m, 30 y: $1.96 M to $18.20 M |
| Hudson Avenue | $10.4k to $234.4k | dry | $10.4k to $234.4k | raise 0.9 m, 30 y: $128.5k to $2.91 M |
| Plymouth | $92 to $185.1k | dry | $92 to $185.1k | raise 0.9 m, 30 y: $1.1k to $2.30 M |
| Water Street | $0 to $4.8k | dry | $0 to $4.8k | raise 0.9 m, 30 y: $0 to $60.0k |

Published project totals, nominal, quoted from public filings in the requirements [P]: Rainey $1.0 M, Vernon $1.3 M, Farragut $5.0 M (its flood-wall project, about $5.0 M), East River $7.3 M, and seven more up to East 13th Street at $188 M final.

**Answers.**
- **Water Street.** The break-even is at most $60.0k, below every published project. The answer is no.
- **Hudson Avenue and Plymouth.** On the central curve the sea does not reach either site within 1,000 years, but Plymouth is wet in 1 year in 284 under the high hazard source. At the low end of the curve families the break-even ($128.5k and $1.1k) is far below every published project. At the high end ($2.91 M and $2.30 M) it is above the two smallest published projects. The answer is no, unless the raise is unusually cheap and the higher curve families are right.
- **Farragut behind its wall.** Raising the wall pays only below $0.25 M to $2.52 M. That is below the $5.0 M of the station's own wall project, but above the smallest published totals at the high end of the range. On this comparison the answer is no.
- **Farragut without the wall.** The break-even range ($1.96 M to $18.20 M) spans the station's own $5.0 M project. This study does not settle it; the answer depends on the curve family.

**What the answers rest on.**
- Replacement values are placeholders [P].
- Four curve families are used, and they disagree widely.
- Levels are still water only (waves excluded) at the 2026 sea level.
- Rain and sea are treated as independent, so the joint tail is understated.
- Completion of the Farragut wall is not confirmed.
- The Sandy check (stage C2) reads "fail". The lidar ground at one high-water mark lies outside its tolerance, and three of the planning marks lie outside the model area, so only one mark could be judged; that mark matched to 0.025 m, and the flooded extent matched FEMA's Sandy depth grid at 88%.
- The gauge record and the hazard curves disagree. At The Battery, 1927 to 2025, the annual maximum reached Farragut's ground (2.89 m NAVD88) once, in 2012. The hazard curves give 1 year in 33 (central) and 1 in 36 (low). The figures above follow the hazard curves.

## (b) Which variables and triggers for a parametric cover?

**Rain** (stage F8). All four indices attach at the 25-year level, and the payout grows linearly to the 100-year level. Scores come from 150 solver runs weighted to 1,000 synthetic years, with 5 to 95% intervals. A *loss year* is a year at or above the 25-year portfolio loss (40 of 1,000). Precision-recall area (PR-AUC) is measured against fused observational labels: 9 flood days among 129 candidate days, or 6 among 65 for index (c).

| Index, measured by | Trigger / exhaustion | Years paid | False-negative rate | Coverage ratio | PR-AUC |
| --- | --- | --- | --- | --- | --- |
| (a) share of study area flooded; model or satellite footprint | 0.00557 / 0.0515 | 4.0% (3.0–5.0) | 0.10 (0–0.21) | 0.56 (0.50–0.61) | 0.28 (0.05–0.52) |
| (b) largest connected flooded area; the same | 1,800 / 14,650 m² | 4.0% (3.0–5.0) | 0.20 (0.06–0.33) | 0.46 (0.39–0.53) | 0.28 (0.05–0.52) |
| (c) share of 12 FloodNet sensors | 2 / 10 of 12 | 3.9% (2.9–4.9) | 0.10 (0–0.21) | 0.61 (0.52–0.68) | 0.40 (0.05–0.70) |
| (d) peak one-hour rain; AORC record | 39.52 / 52.18 mm | 4.0% (3.0–5.1) | 0.075 (0–0.17) | 0.58 (0.49–0.67) | 0.56 (0.31–0.79) |

The F8 report gives the upper bound of (c)'s coverage interval as 0.68 in one table and 0.69 in another.

**Ranking.** The intervals overlap on every score, so the study does not separate (a), (c) and (d). Index (b) has the weakest point estimates, but its intervals still overlap the others.

Main weakness of each index:
- (a) and (b) depend on a flood footprint, which the calculation agent must define. On real days, (a) and (b) paid only on the two storms the solver replayed.
- (c) rests on 12 sensors, of which 1 to 12 were in service on real days. On Ida (2021) the one sensor in service recorded nothing.
- (d) depends on the rain product. On 2023-09-29 AORC and MRMS radar rain differ by 13.6 mm in the peak hour, so (d) does not pay on AORC and would pay on MRMS.

A fitted cover (expectile regression, out of sample) raised the coverage ratio, for example from 0.56 to 0.70 for (a). **Judgement:** (d) comes first on transparency and auditability, provided the contract names its rain product. It is public, measured by third parties, and needs no flood model.

**Coastal** (stage C8, record `c8`, commit 4109744 on `main`). The variable is the annual maximum still-water level at The Battery (NOAA CO-OPS 8518750, verified hourly heights, 99 years from 1927 to 2025, adjusted to the 2026 sea level).
- **Gauge cover.** Attachment 2.166 m and exhaustion 2.580 m NAVD88, from a GEV fit to the gauge record. In the back-test it paid in 4 of 99 years. In the model it pays in years without loss with probability 0.0358 (Farragut without the wall).
- **Hazard-curve cover.** Attachment 2.768 m and exhaustion 3.462 m. It paid in 1 year (2012), and its false-payment probability is 0.0094.
- **The two curves disagree.** The gauge's 25-year level is a 1-in-5.5-year level on the hazard curve. The hazard curve's 25-year level is a 1-in-173-year level on the gauge fit.
- **Loss-aligned attachment.** Attaching at 2.89 m, where the model's loss begins without the wall, removes false payments by construction. Its frequency is then 1 in 240 years on the gauge fit or 1 in 32.7 on the hazard curve.
- **Behind the wall.** The loss begins at 4.27 m, a level never recorded at The Battery.

The study does not rank these covers by score, because each is judged in its own frame and no basis-risk intervals are given. **Judgement:** put the Battery gauge level with the loss-aligned attachment first, because anyone can audit it from public data. How often it would pay is not settled by this study.

## Where to read more

- `site/flood/data/coastal/section.json`, `site/flood/data/coastal/headline.json`, `site/flood/data/page.json`
- `docs/flood/coastal_requirements.md`, sections 10 and 12.6
- `docs/flood/reports/F8-triggers.md`, `docs/flood/reports/F8-insured-framings.md`, `site/flood/tests/records/f8.json`
- On branch `main`: `docs/flood/reports/C8-parametric-cover.md`, `site/flood/tests/records/c8.json`
