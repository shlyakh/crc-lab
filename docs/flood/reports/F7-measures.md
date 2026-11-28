# F7. Measures, outage, benefit-cost

Date: 2026-11-28 · branch `flood/f7` (from `flood/f6b`) · plan F7 steps 1–4 and the visual test ·
requirements FM1–FM8 (CH-32), FD4, FD7, §9 item 8, §14, §15 · record `site/flood/tests/records/f7.json` ·
figures `docs/flood/figures/f7/` · draft one-pager `docs/flood/reports/F7-one-pager.md`

Every figure rests on **N = 150 catalogue storms** (one per synthetic year, M = 1,000 years) and says
so. Money is 2026 USD (V-2). Tags: **[S]** source, **[I]** computed here, **[P]** placeholder or our
choice. Every result below is **[I]**; its inputs carry their own tags. **No measure cost, no customer
count and no value of lost load is used anywhere**; 3.1% is labelled "not a FEMA rate" wherever it
appears, 7% is FEMA's rate since 2025-04-08 **[S]** (`fema-bca`).

## What was built

- `src/flood_lab/risk/measures.py` — the measures as curve modifications (numpy only): FM1 raise by h,
  FM2 perimeter wall, FM8 dry floodproofing (two readings, below), each returning a table on the
  baseline's domain; steps are two knots 1 mm apart. Non-residential scope of FM8.
- `src/flood_lab/risk/benefit_cost.py` — present-value factor, break-even cost, BCR, lives and rates
  with their tags, the life draws of FM4, the Hazus outage depth (FM5).
- `src/flood_lab/risk/f7_run.py` (`python -m flood_lab.risk.f7_run`, 10 s) — builds the modified CRC
  impacts and re-runs the F6 event-loss tables with them (same depths, same rules, same CRC route:
  `crc_adapter.impact` → `Impact.tabulated` → `EventLossTable.from_intensities`); CRC gives every mean;
  writes `site/flood/data/f7/` (`substation_measures.csv`, `buildings_fm8.csv`, `annual_avoided.csv`,
  `metrics.json`, `curves_modified.json`; 2.3 MB).
- `src/flood_lab/risk/event_loss.py` — `building_table` and `substation_tables` take an optional
  `impacts` (and a label suffix); default behaviour unchanged (F6 tests pass; F7's baseline EAL equals
  F6's `substations.csv` to the CSV's 12 digits).
- `src/flood_lab/checks/f7_measures.py` — nine figures, the one-pager (generated, not typed), the record.
- `tests/flood/test_f7_measures.py` — 158 cases (curve modifications through CRC on every curve, FM6 on a
  hand-worked catalogue, PV by hand, outage depths, reconciliation of the committed outputs).
- `docs/algorithms.md` entries 20–23.

## The lead asset

**Hudson Avenue (S-383102724, 138 kV distribution substation)**, by the demo plan's rule (§4): the
greatest modelled depth in the Ida replay among the substation sites, 0.415 m against Farragut's
0.390 m (record `f3-model` after CH-21; lead depth over 25 m² of open ground **[P]**). Both meet the
0.3 m rule of demo-concerns §2, so the substation stays the lead (no switch to buildings).
Farragut (S-339711332, 345 kV) is kept beside it, as Yuri decided at F3. In the 150 catalogue storms
the deepest lead depth is 0.504 m at Hudson Avenue (wet, 0.05 m or more, in 3.3% of synthetic years)
and 0.433 m at Farragut (6.7%); Plymouth 0.171 m, Water Street 0.059 m.

## Main figures

**Substations, avoided expected annual loss at the mid value [P]** (range over the four curve families
of C-3; EAL without the measure as in F6):

| Site | EAL baseline | FM1 raise 0.3 m | FM1 raise 0.9 m | FM2 wall 1.2 m |
| --- | --- | --- | --- | --- |
| Hudson Avenue | $10.4k–$234.4k | $10.3k–$191.5k | $10.4k–$234.4k (all) | all |
| Farragut | $18.5k–$846.7k | $18.5k–$790.9k | $18.5k–$846.7k (all) | all |
| Plymouth | $0.1k–$185.1k | all | all | all |
| Water Street | $0–$4.8k | all | all | all |

No catalogue storm reaches 0.9 m at any site, so the 0.9 m raise and the 1.2 m wall avoid the whole
modelled loss; they differ only in assumed life (30 y and 50 y **[P]**).

**Break-even cost (BCR = 1), FM1 raise 0.9 m, mid value [P]:**

| Site | 7%, 30 y [P] (four families) | 7%, life 15–50 y | 3.1% (not a FEMA rate), 30 y |
| --- | --- | --- | --- |
| Hudson Avenue | $128.5k–$2.91 M | $94.3k–$3.23 M | $200.4k–$4.54 M |
| Farragut | $229.1k–$10.51 M | $168.2k–$11.69 M | $357.3k–$16.38 M |

Across the FD4 value range (low to high) and the lives, Hudson Avenue's bound runs from $14.6k to
$20.9 M at 7%. Raise 0.3 m: Hudson Avenue $127.4k–$2.38 M, Farragut $229.1k–$9.81 M (7%, 30 y).

**Outage (FM5).** Out of service above 4 ft + 0.1 ft = 1.25 m (Hazus 7 Inventory TM Table 9-13 p. 9-17
and Flood TM §9.4.2 **[S]**, caveated: Hazus 7 does not analyse substations in flood). Annual probability
of an outage, with and without every measure, is **0 at every site**: the deepest catalogue depth is
0.504 m; the catalogue resolves annual probabilities down to 1/1,000. Expected outage events a year: 0.
Customer-hours and outage cost are **not computed**: customers served is empty (FD7), so the ICE API
(public, `ice-calculator` reuse terms) was **not called** — it would need a customer count — and no value
of lost load is introduced. Figure `outage.png`.

**FM8 dry floodproofing of buildings** (16,827 buildings in the sums, 488 left out as in F6; 2,373
non-residential; perimeter 1,027 km all, 222 km non-residential; buildings' EAL $88.78 M):

| H, reading | Avoided EAL, all / non-res. | Break-even 7%, 20 y [P], all / non-res. | per metre of perimeter, 7% (3.1%, not a FEMA rate) |
| --- | --- | --- | --- |
| 0.9 m, zero (main) | $55.22 M / $9.56 M | $585.0 M / $101.3 M | all $570/m ($792); non-res. $457/m ($636) |
| 0.3 m, zero | $35.40 M / $4.43 M | $375.0 M / $46.9 M | all $365/m; non-res. $212/m |
| 0.9 m, hold | $14.35 M / $8.05 M | $152.0 M / $85.2 M | all $148/m; non-res. $384/m |

The "all" per-metre figures divide by the perimeter of every building in the sums, the CH-32 "what if"
scope; only 3,776 buildings gain anything, so they are the price per metre for sealing everything, not
the break-even of the buildings that benefit (the supply curve gives that).

Life 15–30 y moves the 0.9 m main figure to $503.0–685.3 M (all) at 7%. Of the buildings, 3,776 gain
anything at 0.9 m; the supply curve (`fm8_breakeven.png`, right) shows how much perimeter pays at a
given cost per metre.

**FM8's two readings.** CH-32 says "damage ratio 0 while depth above the first floor < H" and "basement
(curve depth below 0) unchanged". Read as written (**"zero"**, main case) the curve keeps its
below-floor part and drops to 0 at the first floor; Hazus's residential curves 204 and 205 (83% of the
buildings' EAL) carry 12–15% damage at the floor itself, so most of the benefit comes from that drop.
The **"hold"** reading keeps the floor-level damage up to H (what the water below the floor already did).
The two differ by a factor of 3.8 for all buildings, 1.2 for non-residential ones. Question 1.

**Distribution across synthetic years (FM4)** (`ratio_histogram.png`, 20,000 drawn lives, seed
20261128): at the break-even cost the ratio has mean 1 by construction. Hudson Avenue raise 0.9 m
(Nirandjan, 7%, 30 y): zero in 36% of lives, below 1 in 68%, median 0.39, 95th percentile 4.47; it avoids
loss in 3.3% of years. Farragut: zero in 12%, below 1 in 59%, median 0.77. Buildings FM8 0.9 m: zero in
6%, below 1 in 61%, median 0.67, 95th 3.17. Bootstrap of the avoided EAL (FR8, 1,000 resamples within
strata): Hudson Avenue $16.0k–$30.2k (point $23.0k), buildings FM8 0.9 m $45.2–65.0 M (point $55.2 M).

**Tornado** (`tornado.png`; factor on BCR, equal to the factor on break-even, reference Nirandjan, mid
value, 7%, 30 y): Hudson Avenue — replacement value ×0.15 to ×6.46; curve family ×0.45 to ×10.17;
catalogue sampling ×0.69 to ×1.31; 3.1% ×1.56; life ×0.73 to ×1.11. Farragut: family ×0.23 to ×10.39
first, value ×0.16 to ×6.12 second. Measure cost has no bar: BCR moves by 1/k for a factor k in cost.

## Figures (gallery card "F7")

`curves_substations.png` (six substation curves before and after FM1 0.3/0.9 and FM2), `curves_buildings.png`
(the six building curves with most EAL, FM8 0.3/0.9 both readings), `exceedance.png` (lead, Farragut,
buildings before and after), `fm7_breakeven.png` (E2: break-even against value, BCR against value at 7%
and at 3.1% labelled "not a FEMA rate", FD4 range shaded, BCR = 1 marked, cost lines labelled "axis value,
not an estimate"), `tornado.png`, `ratio_histogram.png`, `fm8_breakeven.png`, `outage.png`,
`one_pager.png`. All were looked at.

## Pass rule, item by item

| Item | Result |
| --- | --- |
| Zero-height measure equals baseline to machine precision (FM6) | **pass**: 25 cases (FM1 h = 0 and FM2 H = 0 × 4 families × 3 value levels; FM8 H = 0 on 16,827 buildings); FM1 and FM8 bit-identical by construction (a zero height returns the baseline points unchanged, so this case does not exercise the modification code; the shift test at 0.3/0.9 m, the step reads and the no-rise check do); FM2 largest relative difference 3.3e-16 |
| No asset's loss rises under any measure (FM6) | **pass**: largest rise $3.0e-8 (rounding where a knot sits on the baseline line), allowance $1e-6 |
| Step at H read on both sides (FM2 1.2 m, FM8 0.9 m) | **pass**: 44 curves (8 substation, 36 building) through CRC: 0 at H − 0.5 mm and at H, baseline at H + 1 mm and H + 2 mm |
| Every placeholder on the one-pager is marked | **pass**: 8 placeholders each found with its tag |
| (added) FM8 portfolio from CRC equals the sum over buildings | **pass**, within 1e-6 relative |

Record verdict: **passed**.

## What is placeholder

Measure heights (FM1 0.3/0.9 m, FM2 1.2 m, FM8 0.9 m and sweep); project lives (30, 50, 20 y and sweeps,
pending Yuri's reading of the BCA Reference Guide Appendix D and P-1037); FM8's reading and its
non-residential scope (Hazus RES1–RES6 residential, everything else not; RES4 hotels and RES6 nursing
homes stay residential); substation replacement values (FD4); the curve families' constructions; the lead
depth over 25 m²; the dry threshold 0.05 m; the 3.1% sensitivity; the reference family for the tornado;
draw counts and seeds; the BCR plot's cost lines (axis values). BCA Toolkit version not confirmed (FEMA
announced an update on 2026-10-01; last version number found 6.0, 2019). §9 item 8: 7% confirmed; useful
life and toolkit version still open (for Yuri, reading list).

## When Yuri supplies the lives and the FM8 height

Changes: every break-even cost and BCR (scale with the PV factor: at 7%, 15 y 9.11, 20 y 10.59, 30 y
12.41, 50 y 13.80), the life-draw histograms, the tornado's life bar, the one-pager. FM8 height changes
the FM8 avoided EAL (rerun `f7_run`, 10 s). Nothing else moves: the avoided EAL of FM1/FM2, the identity
tests, outage. Change `benefit_cost.LIVES` or `measures.FM8_HEIGHT_M` and run the recipe below.

## Open questions for Yuri

1. **FM8 reading**: "zero" (as CH-32 is written; damage drops to 0 at the first floor) or "hold" (floor-
   level damage kept up to H)? Factor 3.8 on the buildings' benefit.
2. **Non-residential**: Hazus classes outside RES1–RES6 (2,373 buildings)? NFIP's treatment of hotels
   and nursing homes (RES4, RES6) was not read.
3. **Demo answer**: against rain alone, raising Hudson Avenue by 0.9 m pays only if it costs under
   $0.13–2.9 M (7%, 30 y, mid value) — about 0.2–4.7% of its placeholder value. Is that the wording for
   minutes 0–4 (demo-concerns decision 3)?
4. **Outage**: with no catalogue storm reaching 4 ft, FM5 shows only "0 with and without". Keep, or show
   the margin (0.50 m against 1.25 m) as the headline?
5. Tornado reference family: Nirandjan (as F6's sensitivities), or another?

## Changes assessed

CH-32 is built as accepted; the FM8 reading (question 1) may need a note on it. CH-25 (4 ft, caveated)
used for FM5. No other open row bears on F7.

## Recipe lines (for the justfile; not edited here)

```
# Flood lab F7: measures, outage, break-even benefit-cost (writes site/flood/data/f7/)
flood-f7:
    uv run --extra flood python -m flood_lab.risk.f7_run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.f7_measures
    uv run python -m flood_lab.gallery
```

## Models and run time

All of F7 (design, code, figures, report) by Opus 5.5 in one agent session; no sub-agents; tokens not
visible to the session. `f7_run` 10 s, `f7_measures` about 20 s. The plan's blind review of the diff
by a fresh agent was **not** done in this session (for the coordinator).
