# Algorithms used in crc-lab

Written 2026-11-11. One entry per algorithm: what it is for, the rule or formula, what it averages over, its
parameters, its main weakness, and where the code is. [hail-data-processing.md](hail-data-processing.md)
follows the data from source to result; this page explains the calculations themselves.
[decisions.md](decisions.md) charts the choices; reports under [reports/](reports/) hold the numbers.

Parameters marked **placeholder** have no source. Parameters marked **chosen** were picked here from a
sensitivity run or by Yuri.

| # | Algorithm | Used for |
| --- | --- | --- |
| 1 | Annual maxima and neighbour pooling | Hail and gust curves per cell |
| 2 | Curve fit with a point mass at zero | The same curves, in CRC's format |
| 3 | Report circle (nearest-N density) | Hail rate and size mix at a plant |
| 4 | Clipping to the reporting region | Circles at the border and the coast |
| 5 | Footprint, hit area and covered share | From a rate per km² to events at a plant |
| 6 | Reporting-rate model | Correcting reports for where people are |
| 7 | Bias correction per cell | Corrected rate at a plant, local |
| 8 | Bias correction per region | Corrected rate at a plant, smooth |
| 9 | Radar hail days and the 25 km mean | Radar figures at a plant and per cell |
| 10 | Radar swath areas | Checking the footprint |
| 11 | Damage curves | Hail size to share of value lost |
| 12 | Annual loss: events added, capped | Expected loss and its distribution |
| 13 | Class breaks | Map colours and legends |
| 15 | Flood event-loss table | Loss per storm and asset (flood lab F6) |
| 16 | Flood annual losses and their figures | Expected annual loss, VaR, CVaR, 1 in T |
| 17 | Flood bootstrap within strata | Sampling intervals on the flood figures |
| 18 | Flood dependence brackets | Full dependence and independence beside the events |
| 19 | Flood curve routes at an asset | Expected damage and loss at T from CRC's curves |

## 1. Annual maxima and neighbour pooling

**For:** a stable sample of "largest hail of the year" for each H3 resolution-5 cell (about 253 km²).

**Rule.** For each cell and each year 1996–2025, take the largest reported hail size among reports touching
the cell, or zero if there was none. A cell's sample is then its own 30 values plus the 30 values of each of
its six neighbours: 210 values.

**Averages over:** seven cells, about 35 km across. Years are not averaged; each is one observation.

**Parameters:** one ring of neighbours (chosen; no pooling and two rings were compared in
[reports/3-curves-sensitivity.md](reports/3-curves-sensitivity.md)); first year 1996 (chosen: the first full
year of the modern record).

**Weakness.** 73% of cell-years are zero, mostly because nobody reported, not because no hail fell. Pooling
steadies the estimate but smooths real differences. Neighbouring cells see the same storms, so the 210 values
are not independent.

**Code:** `src/crc_lab/curves/annual_maxima.py`, `fit.py` (`pooled_samples`).

## 2. Curve fit with a point mass at zero

**For:** a hazard curve per cell in CRC's canonical format, so `for_assets` can read a 1-in-N-year hail size.

**Rule.** The pooled sample is passed to crc-sdk (`HazardDataset.from_table` with a curve-fit policy). The
share of zero years becomes a point mass at zero; the positive values are fitted with a Gumbel distribution
bounded below at zero. Where the fit is refused the SDK keeps a tabulated curve.

    P(annual maximum ≤ x) = p0 + (1 − p0) × Gumbel(x)        for x > 0,   p0 = share of hail-free years

**Parameters:** Gumbel family (chosen; a three-parameter alternative was compared); horizon 2025, pathway
`observed`.

**Weakness.** The curve describes reports in a cell and its neighbours, not hail at a point.

**Code:** `src/crc_lab/curves/fit.py`; the fitting itself is crc-sdk's.

## 3. Report circle (nearest-N density)

**For:** the local hail report rate and the local mix of hail sizes at a plant.

**Rule.** Grow a circle around the plant until it holds N located hail reports, but never smaller than a
minimum radius or larger than a maximum.

    radius = clamp(distance to the N-th nearest report, r_min, r_max)
    rate   = reports inside ÷ (reporting area × years)          reports per km² per year
    sizes  = the sizes of the reports inside

If fewer than N reports lie within r_max the plant is flagged "too few reports".

**Averages over:** the circle and the 30 years. Where reports are dense the circle is small (10 km in towns);
where they are sparse it is wide (up to 75 km).

**Parameters:** N = 100, r_min = 10 km, r_max = 75 km (chosen; varied in
[reports/4-hail-exposure-sensitivity.md](reports/4-hail-exposure-sensitivity.md)).

**Weakness.** The rate follows where people report. Without r_min, a circle in a town shrinks to 2–3 km and
measures population. The method counts reports, not storms: one storm can leave many reports.

**Code:** `src/crc_lab/assets/exposure.py` (`local_reports`, `at_point`).

## 4. Clipping to the reporting region

**For:** plants near Mexico, the Gulf or the edge of the event table, where part of the circle cannot hold
reports.

**Rule.** The reporting region is Texas plus Oklahoma, New Mexico, Arkansas and Louisiana (reports from all
five are used). The circle's area in the rate above is the part of the circle inside that region.

    reporting area = π × radius² × share of the circle inside the region

**Weakness.** Other neighbours are not included. Offshore hail is simply unknown.

**Code:** `exposure.py` (`reporting_region`, `clipped_fraction`).

## 5. Footprint, hit area and covered share

**For:** turning a rate of reports per km² into hail events at a plant.

**Rule.** A report is a point. It is taken to stand for hail of its size over a disc of area A_f, the
footprint. The plant is a disc of its array area A_p. A footprint touches the plant when its centre falls
inside a disc of radius r_f + r_p:

    hit area = π × (r_f + r_p)²                 r_f = √(A_f/π),  r_p = √(A_p/π)
    events touching the plant per year = rate × hit area
    annual chance of hail of size ≥ s = 1 − exp(−rate(≥ s) × hit area)

When a footprint touches the plant it covers only part of it. The covered share is the overlap of the two
discs divided by A_p, with the footprint's centre uniform over the hit area. One identity follows and is
checked in the build for every plant:

    mean covered share × hit area = A_f

so the expected damage per year is rate × A_f × mean damage ratio, whatever the plant's size. A larger plant
is hit more often, but each hit covers a smaller share of it.

**Parameters:** A_f = 25 km² (**placeholder**, chosen by Yuri; radar swaths of 30 mm or more in Texas measure
16 km² at the median and 61 km² at the mean). Plant area from the solar database polygon, or estimated from
capacity where there is none.

**Weakness.** Real hail swaths are long and narrow, not discs. The report's size is assumed over the whole
footprint, while it is the largest stone seen at one point. Loss scales in proportion to A_f.

**Code:** `exposure.py` (`hit_area_km2`); `src/crc_lab/impacts/annual.py` (`covered_shares`).

## 6. Reporting-rate model

**For:** estimating what share of hail days gets reported in each cell.

**Rule.** Texas is divided into the 2,566 resolution-5 cells, grouped into 73 regions (their resolution-3
parents, about 12,000 km²). A hail day is a local calendar day with at least one located report touching the
cell.

    hail days in cell i ~ Poisson(years × true_rate[region of i] × ρ_i)
    ρ_i = floor + (1 − floor) × (1 − exp(−(b_pop × people per km² + b_road × road km per km²)))

Given ρ, the best true rate of a region has a closed form (its hail days ÷ (years × Σ ρ_i)), so only floor,
b_pop and b_road are searched, by maximum likelihood. The fitted values are floor 0.059, b_pop 0.0104,
b_road 1.214; five-fold held-out likelihood prefers this model over population alone or roads alone.

**Identifying assumption.** Inside one region the hail climate is the same in every cell. Any difference
between cells of a region that lines up with people or roads is counted as reporting.

**Weakness.** The floor (the reporting rate of an empty cell, about 6%) carries the largest corrections and
is the least certain number. Counts are more variable than Poisson (dispersion 4.0), so the intervals are too
narrow. Population is a 2020 snapshot; reporting practice changed over 30 years. The model corrects how
often hail is reported, not the reported size.

**Check.** Against five years of radar: at the median plant, radar hail days ÷ report-based rate is 2.7
before correction and 0.9 after.

**Code:** `src/crc_lab/assets/reporting_bias.py`. Report: [reports/5-reporting-bias.md](reports/5-reporting-bias.md).

## 7. Bias correction per cell (local)

**For:** a corrected hail rate at a plant that keeps local detail.

**Rule.** Keep the plant's report circle (algorithm 3). Take the mean of ρ over the cells whose centres lie
inside the circle, and divide the rate by it. Sizes are unchanged.

    corrected rate = rate from the circle ÷ mean ρ of the cells in the circle

**Averages over:** the circle, for both the reports and the reporting rate.

**Weakness.** It multiplies a noisy local rate by a factor that is itself largest where it is least certain:
3.0 at the median plant, up to 13.2. Plants with a factor above 5 are flagged in the explorer.

**Code:** `src/crc_lab/assets/build.py` (`reporting_rates`, `corrected`); `src/crc_lab/impacts/build.py`.

## 8. Bias correction per region (smooth)

**For:** a corrected hail rate that does not depend on how many reports happen to lie near the plant. Tried on
2026-11-11 at Yuri's request; shown beside the per-cell value, which stays the default.

**Rule.** Drop the circle. Use the plant's model region (algorithm 6) and apply the same closed form to
reports instead of hail days:

    corrected rate = reports in the region ÷ (years × Σ over its cells of ρ_i × cell area_i)
    sizes          = the sizes of all reports in the region

Every plant in a region gets the same rate and size mix. Plants then differ only by glass type, mounting and
area.

**Averages over:** about 12,000 km² (roughly 110 km across) and 30 years.

**Result.** Portfolio loss is close to the per-cell value ($312 million against $322 million a year), but
single plants move: the regional ÷ per-cell ratio runs from 0.56 to 2.05 between the 10th and 90th
percentile. The ranking of plants agrees at 0.86 (Spearman). The largest movers are small plants in or near
towns, pulled toward their region's value. See the section in
[reports/5-hail-impact.md](reports/5-hail-impact.md).

**Weakness.** It assumes one hail climate over 110 km and erases real gradients inside a region. Regions at
the state border hold only their Texas cells, and reports from neighbouring states are not used here. ρ was
fitted on hail days and is applied to report counts.

**Code:** `src/crc_lab/assets/regional.py`; `src/crc_lab/impacts/build.py`.

## 9. Radar hail days and the 25 km mean

**For:** a hail record that does not depend on people.

**Rule.** The source is one grid per day: the 24-hour maximum of radar-estimated hail size (MRMS MESH),
about 1 km cells, from 15 October 2020. A grid cell has a hail day when the value reaches the threshold.

- **Over a plant:** days on which the maximum over the grid cells within the plant's array radius reaches the
  threshold.
- **25 km mean:** hail-day counts of all grid cells within 25 km of the plant, averaged, divided by the years
  of record. This is the figure used to compare with reports.
- **Per H3 cell:** for the four-source comparison, hail days in the resolution-5 cell.

**Parameters:** threshold 30 mm, with 50 mm beside it (chosen; confirmed 2026-11-11). Averaging radius 25 km
(chosen: five years is too short for a single 1 km cell).

**Weakness.** Radar hail size is an estimate built to exceed most observed stones. Five years is short: 90 of
250 plants have no radar hail day over them. A second radar record, hail signatures from 1995, is kept as a
separate source and is not merged, because one storm is seen by several radars on many scans.

**Code:** `src/crc_lab/radar/analysis.py`, `build.py` (`smoothed_rate`), `compare_cells.py`.

## 10. Radar swath areas

**For:** measuring how large an area one hail event covers, to check the footprint (algorithm 5).

**Rule.** On each daily grid, connected groups of grid cells at or above the threshold are one swath; its
area is the sum of its cells' areas. Groups of fewer than five cells are dropped as noise.

**Result:** for 30 mm or more in Texas, median 16 km², mean 61 km².

**Weakness.** A daily maximum merges separate storms that cross the same ground on one day.

**Code:** `src/crc_lab/radar/analysis.py`.

## 11. Damage curves

**For:** the share of an asset's value lost to hail of a given size. Specified in
[requirements-hail-impact-v0.md](requirements-hail-impact-v0.md), where every number carries a source tag.

**Solar plant.** Three steps:

    P_break(D)   piecewise linear through laboratory breakage rates, by glass type
    D_eff        = D × (cos stow angle)^(2/3.5)                    a tilted module takes less normal energy
    damage ratio = cost share × [ p_stow × P_break(D_eff) + (1 − p_stow) × P_break(D) ]

**Buildings and cars.** Swiss insurance-claim curves of the form S × v³/(1 + v³) with
v = max(D − threshold, 0)/(half-point − threshold); and a roof curve, roof cost share × lognormal CDF.

**Per-plant rules.** Glass type by the year the plant came online (2.0 mm glass-glass from 2021, 3.2 mm
glass with backsheet before). Trackers use the stow mixture; fixed-tilt plants use their reported tilt all
the time. Thin-film plants have no breakage table and follow the year rule; they are flagged.

**Parameters:** stow angle 60°, p_stow 0.8, module cost share 0.40, roof cost share 0.10 (all
**placeholders**).

**Weakness.** Laboratory breakage is applied to the largest reported stone, which overstates damage to
unstowed modules. The glass rule decides a great deal: all plants on the weaker glass give 13% more loss, all
on the stronger 69% less. There is not enough evidence yet to do better; noted for later.

**Code:** `src/crc_lab/impacts/hail_curves.py`, parameters in `hail_v0.json`.

## 12. Annual loss: events added, capped

**For:** expected loss per year and the loss exceeded once in N years.

**Rule.** Events touching the plant arrive as a Poisson process with rate λ = rate × hit area. Each event's
damage is (damage ratio of a report size drawn from the local or regional size mix) × (a covered share from
algorithm 5). A year's damages are added and the total is capped at 1.

    annual damage ratio = min(1, sum of the year's event damages)
    expected loss       = E[annual damage ratio] × plant value

The distribution is computed exactly on a grid of 4,000 steps by convolution, not by simulation.

**Weakness.** Events are taken as independent, and a plant damaged in spring is assumed fully repaired before
the next storm. The cap matters little at today's rates (it changes the portfolio total by about $0.01
million).

**Code:** `src/crc_lab/impacts/annual.py`.

## 13. Class breaks

**For:** map colours and legends that print exact ranges.

**Rule.** For each measure, take the 20th, 40th, 60th and 80th percentiles of the positive values over all
plants and all three bases together, round each to the nearest of 1, 1.5, 2, 3, 5, 7 times a power of ten,
and drop duplicates. The same breaks are used whichever basis is shown, so switching the bias correction
darkens or lightens plants instead of re-ranking the colours.

**Code:** `src/crc_lab/risk_layer.py` (`class_breaks`).

## 14. Reports near a storm's track (storm player)

**For:** showing, while a tropical cyclone is played, only the storm reports that plausibly belong to it.

**Rule.** A located report is near the track if its point lies inside the storm's 34 kt wind radius: the
largest of the four quadrant radii at the fix nearest in time to the report, measured from the storm centre
interpolated to that time. Where that fix has no 34 kt radii, the report must lie within 120 nautical miles
(222 km) of the track line. Reports with no point (county or zone reports) cannot be tested and are left out,
with their number stated under the timeline. A checkbox shows all Texas reports again.

**Parameters:** 120 nmi is computed from the data when the page loads: the median largest-quadrant 34 kt
radius over the fixes in the tracks file that have one, rounded to 5 nmi.

**Where radii are missing.** At fixes with no 34 kt radii a single dashed circle is drawn from the agency
record: the radius of the outermost closed isobar if present, otherwise the radius of maximum wind. It is
labelled an average radius, not an observed wind extent. Of the 16 storms with no 34 kt radii at all, only one
has an outermost closed isobar; the other 15 have only a radius of maximum wind (10–20 nmi), which is the
storm's inner core, not its outer size.

**Weakness.** "Near" is a screen filter, not attribution: a hail report inside the radius need not be caused
by the storm.

**Code:** `site/shared/views/tracks.js` (`nearDistance`), `time.js`.

## 15. Flood event-loss table

**For:** the loss of every asset in every storm of the flood catalogue (requirements FR4), held in
`crc_event_loss`'s `EventLossTable`.

**Rule.** One event per catalogue run; each run is one synthetic year's largest storm, so event and year
are the same id, with the year's mass = run weight / M (the F4 block weights: 30 runs of 1 year, 60 of 2,
59 of 14 and one of 24, M = 1,000). For each building, the water depth at its walls d (F4, metres above
ground) is first set to 0 when below the dry threshold (0.05 m, the catalogue's wet rule), then read by
rules BD-1 to BD-5 (`docs/flood/loss-rules.md`):

    d ≤ 0                         → no loss                      (BD-1)
    a = d − first-floor height                                   (BD-2)
    a < −4 ft: basement Y → a = −4 ft; N → no loss; unknown → failed   (BD-3)
    a > 24 ft, or no height        → failed                      (BD-4, BD-5)
    damage ratio = CRC Impact.evaluate(Hazus curve, a);  loss = ratio × value

Substations: the lead depth (the depth exceeded on 25 m² of open ground) read on each of the four curve
families (C-3, by role C-5), one table per family. A building with any failed (event, building) case, no
curve while wet, no readable wall band or no footprint in the hazard's set is left out of every sum and
named with its reason; CRC's own refusals (`ImpactError`) are kept as failure rows by the extension.

**Parameters:** dry threshold 0.05 m **placeholder** (the F4 wet rule); value level mid (low and high as
sensitivities, mid where they are not stated).

**Weakness.** One depth per building per storm (the deepest readable pixel by its walls) and one storm per
year (RainyDay's largest 3-hour storm); damage is deterministic given depth. The dry threshold matters: read
literally (0 m), BD-1 makes about 10,900 buildings "wet" in every run by depths under 0.1 mm, and every
basement building then loses its −4 ft basement value every year.

**Code:** `src/flood_lab/risk/event_loss.py`; `src/crc_event_loss/`.

## 16. Flood annual losses and their figures

**For:** the portfolio's expected annual loss (EAL), VaR and CVaR at 1 in 10, 100 and 500 years, and the
exceedance curve (FR5).

**Rule.** The extension adds losses across assets within an event, then across the events of a year
(aggregate) or takes the year's largest event (occurrence); with one storm per year the two are equal and
are checked equal. The 150 annual totals with their masses become `Distribution.discrete` (CRC), which gives
every figure: mean (EAL), `quantile(1 − 1/T)` (VaR, the smallest loss whose cumulative mass reaches q),
CVaR at q (mean of the upper tail of mass 1 − q, the year at the cutoff taken in part), `exceedance`.
Beside CRC's VaR, the tools' 1 in T is shown: the largest loss x with P(L ≥ x) ≥ 1/T (with M equal years
the k-th largest has return period M/k, as Oasis LMF, OpenQuake and RainyDay rank).

**Parameters:** return periods 10, 100, 500 years; the smallest year mass, 1/1,000, bounds the highest
return period the catalogue supports (1,000 years; rule P-2 of the extension refuses levels beyond it).

**Weakness.** 150 runs stand for 1,000 years; the tail above 1 in 30 rests on the 30 runs of stratum T1,
each one year. CRC's and the tools' 1 in T differ by one rank where 1/T is a whole number of year masses.

**Code:** `src/flood_lab/risk/metrics.py` (`figures`, `tools_level`); `crc_event_loss.annual_losses`.

## 17. Flood bootstrap within strata

**For:** sampling intervals on the portfolio EAL and the 1-in-100 figures (FR8).

**Rule.** In each stratum (T1, T2, T3), draw as many runs as it has, with replacement; each drawn run keeps
its block weight, rescaled so the stratum keeps the years it stands for. The resample's annual totals and
masses become a CRC distribution and give EAL, VaR and CVaR at 99%; the interval is the 5% and 95% of the
resamples (CRC's `Distribution.empirical(...).quantile`).

**Parameters:** 1,000 resamples, seed 20261128 (both **placeholders**); interval 5–95%.

**Weakness.** It measures how much the figures depend on which storms were run, not the error of the flood
model, the curves or the values. Within T1 each run is its own year, so the 1-in-100 interval comes from
the 30 largest-rainfall years.

**Code:** `src/flood_lab/risk/metrics.py` (`bootstrap`).

## 18. Flood dependence brackets

**For:** where the event table's portfolio figures sit against two stated dependences (FR6, CH-28).

**Rule.** `crc_event_loss.brackets`: full dependence adds the assets' own VaR and CVaR (each from CRC on the
asset's annual losses); independence draws each asset's year independently by the year masses
(`RESAMPLED`) and reads VaR and CVaR from CRC on the drawn totals. Assets whose loss is 0 in every year are
left out (they add 0 under any dependence). The pass rule: the event table's CVaR at 99% at or below full
dependence, which must hold; VaR is shown without a verdict.

**Parameters:** 20,000 draws, seed 20261128 (**placeholders**).

**Weakness.** The independence bracket carries sampling error; VaR has no bound from either bracket.

**Code:** `src/flood_lab/risk/metrics.py` (`bracket_figures`).

## 19. Flood curve routes at an asset

**For:** expected annual damage, the damage distribution and the loss at 10, 100 and 500 years from CRC's
per-asset depth curves (FR5, FH7), to compare with the event table.

**Rule.** Point route: each asset's catalogue depths as an exact step function (`crc_load.asset_knots`,
F4) through `Dataset.from_quantiles`. Grid route: the F4 rasters at eight probabilities through
`Dataset.from_raster`, evaluated at the asset point (substation outline centroid, building footprint
centroid). The curve is completed with depth 0 at non-exceedance 0 and the last knot held to 1
(`TailCompletion`), then

    expected damage   = Impact.expectation(completed curve)
    damage law        = Impact.pushforward(completed curve)
    loss at T         = ratio at the depth evaluate(...).return_periods([T]) gives × value

For a building the impact is its own: the Hazus curve shifted by its first-floor height, written on depth
above ground with the dry threshold and BD-1 to BD-5 as knots (a jump is two knots 1e-9 m apart; the domain
ends at 24 ft above the floor, so a deeper depth is CRC's `out_of_domain`).

**Parameters:** tail completion **placeholder**.

**Weakness.** The point route reproduces the event table by construction (it is the same depths); the grid
route uses a 5 m cell's depth at one point (for most buildings the centroid falls in a roofed cell, which
the grid does not read), eight probabilities with linear interpolation between them, and the tail
completion, so it differs.

**Code:** `src/flood_lab/risk/metrics.py` (`building_impact`, `complete`, `evaluated`).

## 20. Flood measures as curve modifications

**For:** the loss with a resilience measure (FM1, FM2, FM8; CH-32), evaluated by CRC like the baseline.

**Rule.** A measure changes the damage table, never the depth. The modified table keeps the baseline's
first and last depth, goes to CRC by the same route (`crc_adapter.impact` → `Impact.tabulated`, linear
between points) and is evaluated inside the same event-loss tables as F6 (`event_loss.substation_tables`
and `building_table`, given the modified impacts). A step is two knots 1 mm apart.

    FM1 raise by h (substations):   r*(d) = r(d − h), 0 where d < h
    FM2 wall of height H:           r*(d) = 0 for d ≤ H; r(d) once overtopped (step H → H + 1 mm)
    FM8 floodproofing to H (buildings, x = depth above first floor):
        x < 0 unchanged;  0 ≤ x ≤ H: 0 ("zero", main, as CH-32 is written) or r(0) ("hold", sensitivity);
        x > H + 1 mm: r(x).  Steps at −1 mm → 0 ("zero") and H → H + 1 mm.

A zero height returns the baseline (FM1, FM8 exactly; FM2 adds a knot on the baseline line).

**Parameters:** FM1 0.3 and 0.9 m, FM2 1.2 m, FM8 0.9 m swept 0.3–0.9 m, step 1 mm (all **placeholders**).
FM8's non-residential scope: Hazus classes outside RES1–RES6 (**placeholder** reading of NFIP TB 3).

**Weakness.** A raise moves the whole site's equipment; a wall is perfect until overtopped (no seepage,
no failure); FM8 "zero" drops the curve at the first floor (not monotone), "hold" keeps the floor-level
damage: the two differ by a factor of about 4 in avoided loss.

**Code:** `src/flood_lab/risk/measures.py`, `src/flood_lab/risk/f7_run.py` (`impacts_for`).

## 21. Avoided loss, break-even cost and the benefit-cost ratio

**For:** the benefit of a measure and the most it could cost (FM4, FM7), with no cost assumed.

**Rule.** Avoided EAL = CRC's mean of the annual losses without the measure − with it (per asset from the
component's annual losses; for FM8 per building as the weighted mean, checked against CRC's portfolio
means to 1e-6). Over a life of L years at rate r, benefits at each year's end:

    PV factor        A(r, L) = (1 − (1 + r)^−L) / r
    break-even cost  C* = avoided EAL × A(r, L)          (the cost at which BCR = 1)
    BCR at cost C    = C* / C
    FM8 per metre    = C* / Σ footprint perimeter (boundary length of the cached footprints, EPSG:32618)

For a substation the avoided EAL is proportional to the value, so BCR against value is a straight line
on log axes (FM7), drawn for cost levels that are axis values, not estimates.

**Parameters:** 7% (FEMA, **[S]**), 3.1% (not a FEMA rate, sensitivity); lives FM1 30 y (15–50), FM2
50 y (30–50), FM8 20 y (15–30), all **placeholders** (`docs/flood/f7-assumptions.md`).

**Weakness.** A constant expected benefit each year, no maintenance, no residual value, no benefit from
avoided outage (no customer count), no measure cost.

**Code:** `src/flood_lab/risk/benefit_cost.py`.

## 22. The ratio across synthetic years

**For:** how much a project's return depends on which years happen (FM4).

**Rule.** A life of L years is drawn from the synthetic years with replacement by their masses; the PV of
the drawn years' avoided losses divided by the break-even cost is the ratio at that cost (mean 1). Its
quantiles come from CRC (`Distribution.empirical`); the tornado's catalogue bar is the bootstrap of entry
17 applied to the avoided annual losses.

**Parameters:** 20,000 lives, seed 20261128 (**placeholders**).

**Weakness.** Years drawn independently (no clustering of wet years); the catalogue's tail rests on the
30 runs of T1.

**Code:** `src/flood_lab/risk/benefit_cost.py` (`life_draws`, `ratio_distribution`).

## 23. Substation outage frequency

**For:** how often a substation is out of service, with and without a measure (FM5).

**Rule.** Out when the lead depth exceeds the Hazus functional depth by 0.1 ft: 4.1 ft = 1.25 m (Hazus 7
Inventory TM Table 9-13, Flood TM §9.4.2, **[S]**, caveated: Hazus 7 does not analyse substations in
flood). Raised equipment: 1.25 m + h; behind a wall: max(1.25 m, H). Annual probability = CRC's
exceedance of the year's lead depth (`Distribution.discrete` with the year masses); one storm a year, so
it is also the expected outage events a year. No customer-hours or cost: no customer count exists (FD7).

**Weakness.** One threshold for every class, equipment height 0; the catalogue resolves annual
probabilities down to 1/1,000 only.

**Code:** `src/flood_lab/risk/f7_run.py` (`outage`), `benefit_cost.outage_depth`.

## 24. A substation as components (composite asset)

**For:** the whole-asset damage of one substation built from three components (FA1, FA2; CH-11).

**Rule.** Component k (control house, switchgear, transformers) has a height h_k, a value share s_k
(Σ s_k = 1) and its own curve r_k. Each component is one exposure of a CRC event-loss table (value
s_k · V, impact `Impact.tabulated(r_k)`), read at the site's lead depth d of each run (the F6 depth,
dry threshold 0.05 m). CRC gives each component's loss s_k · V · r_k(d); the extension's annual sum over
the components is the whole asset's loss:

    L(d) = V · Σ_k s_k · r_k(d)          whole-asset damage ratio = Σ_k s_k · r_k(d)

The component curves come from the site's single curve r of each family (FR2) by a stated rule:

    FA-R1 shared (main, accepted 2026-11-28): r_k(d) = r(d)      (heights already inside r)
    FA-R2 Hazus Eq. 9-1 (sensitivity): r_k(d) = r(d − h_k), 0 where d < h_k

FA-R1 gives back r exactly (Σ s_k = 1); FA-R2 gives less wherever d < max h_k.

**Value shares (accepted 2026-11-28).** s_k = D_k / Σ_j D_j, with D_k the direct cost of component k
from MISO's MTEP24 unit costs (Tables 2.3-2 to 2.3-13, **[S]**) times an assumed equipment list
(**[P]**): MISO's own 138 kV new-substation template (Table 3.2-5: 6 positions, breaker-and-a-half: 9
breakers, 18 disconnect switches, 8 voltage-transformer sets, 16 bus supports, 1 control enclosure, 11
relay panels, 300 ft trench, 4,500 ft conduit, 60,000 ft control cable) and 4 × 93 MVA transformers
(Con Edison's Idlewild design, by analogy) at $5,050/MVA (138 to 69 kV, standing in for 138/27 kV,
which the guide does not price). Control house = enclosure, relay panels, cable, conduit, trench;
switchgear = breakers, switches, bus, voltage transformers; transformers = $/MVA × MVA. Site work,
access road, deadends, land, overheads, contingency and AFUDC are allocated pro rata, so they leave
s_k unchanged; one guide and one escalation rate, so the price year cancels. Result: control house
0.373, switchgear 0.376, transformers 0.251. **An assumption: MISO Midcontinent unit costs, not a New
York provider.** Equal thirds are the sensitivity. A one-at-a-time sweep (MISO's six templates,
2 to 5 transformers, 45 to 150 MVA each, 17 or 50 low-side feeders at 69 kV unit costs) gives
switchgear 0.27 to 0.56 and transformers 0.10 to 0.35.

**Parameters:** switchgear 3 ft = 0.9144 m (Hazus-MH 2.1 Flood TM Table 7.9 footnote 2, **[S]**;
Nirandjan et al. 2024 §3.1.1 print 0.91 m); control house 0 m (same table: control-room damage from
0 ft, **[S]**, read as a floor at grade **[P]**); transformers 0 m (**placeholder**). Value V = the
site's mid value (**placeholder**, FD4).

**Weakness.** No source read gives per-component curves, so under FA-R1 a component is only a share of
the site; the shares rest on outdoor Midcontinent transmission-substation costs and leave out the 27 kV
feeder switchgear of a New York area substation (the guide's lowest class is 69 kV); FA-R2 counts the switchgear height a second time on a curve that already
contains it. The three components see one depth (no spread over the site).

**Code:** `src/flood_lab/risk/components.py`, `src/flood_lab/risk/component_shares.py` (shares),
`src/flood_lab/risk/fa_run.py` (`composite_table`).

## 25. Recombination test and a measure on one component

**For:** FA3 and FA4.

**Rule.** Recombination: per synthetic year and family, |L_components − L_single| / max(L_single, 1 USD),
with L_single the F6 table's loss of the site; tolerance 1e-12 (**placeholder**: rounding of three
products against one). Under FA-R2 the ratio of EALs is reported with its cause (1 − s_switchgear when no
depth reaches 0.9144 m: 0.624 with the MISO-based shares, 2/3 with equal thirds). Measure on one component: FM1 (entry 20) on r_j only, r_j*(d) = r_j(d − Δ); the
avoided EAL is CRC's mean without minus with, break-even = avoided EAL × annuity factor (entry 21). Raising
all three is F7's FM1 for the site and is checked against F7's output. Under FA-R1 a one-component raise
avoids exactly s_j times the site raise; it is also run over s_j from 0 to 1 (the other two share 1 − s_j).

**Weakness.** With one shared curve the recombination test checks the route through CRC, not physics.

**Code:** `src/flood_lab/risk/fa_run.py`, `src/flood_lab/checks/fa_components.py`.

## 26. Flood emulator inputs and target

**For:** the training data of the solver emulator (F9, FE1).

**Rule.** Target per 5 m cell and catalogue run: `h = zsmax - zb`, the peak water level above the cell's
lowest sub-grid level (0 where the solver never wets the cell); both the cell-centre depth
(`max(zb + h - ground, 0)`) and the depth at every 1 m pixel near an asset follow from it with F3's and F4's
rules. Static channels on `zb`: elevation, slope, depression depth (priority-flood fill from the square's
edge), flow accumulation (on the flow tree of the priority flood), height above nearest drainage
(accumulation of 1,000 cells or more), roof share, sub-grid relief at the cell centre, and the flag of water
standing from the start. Storm inputs: the solver's own forcing pixels for every RainyDay year (the parent
storm cut with the year's shift, as CH-26 rebuilt it, then HydroMT's nearest-pixel rule; equal to the 150
runs' forcing files), interpolated bilinearly to the cells (total and peak hour per cell), and six scalars
(square-mean total, peak 1 h and 3 h, wet hours, storm-centre offset east and north).

**Parameters:** wet at `h >= 0.05` m; drainage 1,000 cells; storm core at half the parent's peak total;
wet hour 1 mm (all **placeholders**).

**Weakness.** No peak 15-minute intensity (hourly rain); no imperviousness (no land-cover source); the
constant loss rate is the same in every run and so is no input. The bilinear interpolation of the forcing
between pixel centres is an assumption about SFINCS (**to verify**).

**Code:** `src/flood_lab/emulator/dataset.py`.

## 27. Flood emulator network, training and ensemble

**For:** the emulator itself (F9, FE1, FE3, FE6).

**Rule.** A U-Net (five resolution levels, 24 filters at the top doubling per level, dropout 0.1 before each
decoder level) with two heads: the logit of "wet" and `log h` given wet. It **corrects the nearest solver
run**: among its inputs is the solver's `h` for the training storm nearest in square-mean total and
peak-hour rain (never the storm itself), with a flag and the two rain gaps (this storm's square-mean total
and peak-hour rain less the analogue training storm's own, each divided by its spread over the training
storms; until 2026-11-29 the further RainyDay years read the analogue's rain from their own table instead,
a defect found by the F8 build and corrected, see the F9 report); this input is withheld inside
the held-out block and from a quarter of the training crops. Without it (v2) the validation CSI at 0.1 m
was 0.40; with it 0.59; the nearest solver run alone gives 0.68. Loss: binary cross-entropy on every
valid cell plus the squared error of `log h` on the cells the solver wets; no class weights. Training draws
crops of 128 x 128 cells from the training storms, uniformly in storm and position, never touching the
held-out block; AdamW with a one-cycle learning rate; the checkpoint with the lowest loss on the validation
storms is kept. Five members differ by seed. Combination: wet probability = mean of the members'; a cell is
wet when it is 0.5 or more, its `h` the exponential of the mean `log h`.

**Parameters:** steps, batch, learning rate and seeds in the F9 record (all **placeholders**). Training
crops: half from the training storms that wet at least 1% of the cells, importance-weighted. Wet threshold
on the probability chosen on the validation storms (0.5; 0.55 for the ensemble of five). Uncertainty: five
dropout passes (the plan's overrun rule) in the main set; the ensemble of five members (no dropout) is
reported beside it with a member band, the lowest and highest result of the members run alone.

**Weakness.** Trained on 105 storms of one neighbourhood; most catalogue storms leave the square dry, so
the wet cells come from a few dozen storms. The ensemble's spread measures disagreement between members,
not the solver's own error.

**Code:** `src/flood_lab/emulator/train.py`, `predict.py`.

## 28. Flood emulator scores

**For:** FE2 and FE3.

**Rule.** On the cell-centre depth of the compared cells: critical success index of "depth >= t" at 0.1 m
and 0.3 m, hits, misses and false alarms pooled over every storm and cell of a split; root-mean-square
error over the cells the solver wets (0.05 m). Splits: held-out storms (30, every fifth by rank) outside the
held-out block; the block on the held-out storms; the block on all storms; validation and training storms.
Reliability: the wet probability in tenths against the share of cells the solver wets; expected
calibration error = cell-weighted mean gap.

**Weakness.** Pooled CSI is dominated by the few largest storms; per-storm values are reported beside it.

**Code:** `src/flood_lab/emulator/evaluate.py`.

## 29. Event-loss table extended by the emulator

**For:** FE4: F6's figures with and without the emulator.

**Rule.** Of RainyDay's 1,000 synthetic years the 150 solver runs keep their depths and the other 850 take
the emulator's; each year then has weight 1/1,000 instead of its block weight. Wall and lead depths of an
emulated year are read from its emulated grid with F4's rules (`emulator/assets.py`, equal to F4's reader
on the solver runs). Losses and figures are F6's (main case). The bootstrap resamples the run years and the
emulated years as two strata. Main result: the 1,000-year set. Sensitivity: with 5,000 further RainyDay
years (M = 6,000), also on the **fixed building set**: the buildings not left out of the solver-only set
stay in the sums and their failed year-cases count as no loss, so more years drop no more buildings.

**Weakness.** The emulated years carry the emulator's error, which the bootstrap does not hold; the
like-for-like comparison is the emulator on the 150 run years against the solver.

**Code:** `src/flood_lab/risk/f9_extend.py`.

## 30. Flood trigger indices

**For:** FT1. Four indices of the study area (the Brooklyn land in the 4 km square) per synthetic year or
real day.

**Rule.** On the 330,615 cells of 5 m the depth model reads (study-area land; centre pixel not in a
building footprint, no pit, not mapped water, not standing water), with index depth D = 0.1016 m (the
city's 4 in class **[S]**, used as the index depth **[P]**):

- (a) share flooded = cells with depth ≥ D / read cells;
- (b) largest connected flooded area = 25 m² × the size of the largest group of cells ≥ D joined through
  their edges (4-connectivity **[P]**);
- (c) share of sensors = sensors at or above D / sensors. Synthetic years: the 12 FloodNet sensors in the
  study area in service on 2025-12-31, not tidally influenced **[P]**, read at their cell (else the
  nearest read cell within 10 m **[P]**). Real days: the sensors in service that day and their recorded
  peak (an event starting that New York day);
- (d) peak one-hour rainfall = max over hours of Σ_p w_p r_p(h), the study-area mean of the rain, where
  w_p is pixel p's share of the study area's cells under the solver's bilinear interpolation.

Depth is the cell-centre peak depth (`calibration.run_depth`); for an emulated year the same rule is
applied to the emulator's h = zsmax − zb (`emulator.dataset.centre_depth`).

**Weakness.** Index depth and connectivity are the lab's choices; the pilot's own depth and data
(satellite footprints) differ (facts `nyc-parametric-pilot`). (c) rests on 12 sensors.

**Code:** `src/flood_lab/triggers/indices.py`, `triggers/years.py`.

## 31. Flood triggers, payout structure and basis risk

**For:** FT2, FT3; Demo 2 item 3.

**Rule.** Year weights w_i (years each synthetic year stands for), M = Σ w_i. Exceedance
P(I ≥ x) = Σ w_i [I_i ≥ x] / M. Return-period level at T = the largest x with P(I ≥ x) ≥ 1/T (the
tools' convention of §16 and F4). **Attachment point** A = the 25-year level for all four indices
(the main case since CH-36; the 10-year level of FT2's text is a sensitivity); if that level is 0, A = the
smallest positive index value. Index (c) is the exception: it attaches at 2 of 12 sensors, a fixed rule
(CH-37), because its one-sensor step pays more often than once in 25 years. **Exhaustion point** E = the 100-year level **[P]**. **Payout**
(the same structure for every index, **[P]**): 0 for I < A; L × (0.1 + 0.9 × min(1, (I − A)/(E − A))) for
I ≥ A (a binary L at A when E ≤ A). **Limit** L = the solver set's 1-in-100 portfolio loss (a placeholder scale **[P]**).
**Pure premium** = Σ w_i payout_i / M. With the modelled portfolio loss ℓ_i (F6 main case) and a **loss
year** ℓ_i ≥ ℓ_T, the solver set's loss level at the attachment's return period (25 years; 10 in
the sensitivity; a placeholder scale **[P]**):

- positive basis risk = P(paid and not a loss year); negative basis risk = P(loss year and not paid);
- false-negative rate = P(not paid | loss year); false-positive rate = P(paid | not a loss year);
- coverage ratio = Σ w_i payout_i [loss year_i] / Σ w_i ℓ_i;
- expected overpayment = Σ w_i max(payout_i − ℓ_i, 0) / M; expected shortfall = Σ w_i max(ℓ_i − payout_i, 0) / M,
  reported apart;
- RMSE of payout against loss = sqrt(Σ w_i (payout_i − ℓ_i)² / M), a labelled comparison only.

Intervals: F6's bootstrap (§17), years resampled within strata, each stratum's weight total kept, 1,000
resamples, seed 20261128, 5–95%. Thresholds are set once on the main set (150 solver runs) and applied
unchanged to the extended sets, so the frequency there measures what the emulator changes.

**Weakness.** At once in ten years the depth indices sit at the edge of any flooding (about 12% of
synthetic years have any cell ≥ D), which is why the 25-year level leads. The 100-year exhaustion rests
on the few largest years (the record gives how many). The limit and the loss level are scales, not
contract terms.

**Code:** `src/flood_lab/triggers/pricing.py`, `triggers/run.py`.

## 32. Flood candidate days and labels

**For:** FT5, FT6.

**Rule.** AORC v1.1 hourly at the forcing pixels; an hour stamped t covers (t − 1 h, t] and belongs to
the New York day of t − 30 min. Candidate day: a complete New York day 2016-01-01 to 2025-12-30 with an
hour ≥ 10 mm at some forcing pixel with study-area weight **[P]**. Per source and day (1, 0 or missing):
NFIP claims of cause 4 in the study area (block group's representative point inside) after the DELUGE
claim-date rule (keep d if the daily maximum hourly AORC at the claim's block group exceeds 10 mm, else
move to the wettest day of d−3..d+3 if it exceeds 10 mm, else drop; Kawakami et al. 2026, preprint);
311 flooding-related requests (twins paired) > the 99th percentile of dry days **[P]** (AORC study-area
total < 1 mm on the day and the two before); FloodNet any event (missing when no sensor in service);
Storm Events flood events in Kings County or zone 75; Groundsource places centred in the study area,
no report = missing (FT6).

**Weakness.** The rules are the lab's; county-wide Storm Events and borough-wide reporting habits make
the sources depend on each other through the storm itself.

**Code:** `src/flood_lab/triggers/days.py`, `triggers/labels.py`, `sources/nfip.py`.

## 33. Label fusion (Dawid–Skene)

**For:** FT6.

**Rule.** Latent class Z_i ∈ {0, 1}, prior π; source j reports with sensitivity se_j = P(X = 1 | Z = 1)
and specificity sp_j = P(X = 0 | Z = 0), independently given Z. P(Z_i = 1 | X_i) ∝
π Π_j se_j^x (1 − se_j)^(1−x) over observed entries (missing entries drop out). EM from the soft vote;
M-step with one report and one non-report added to every count (add-one smoothing, the MAP estimate
under Beta(2, 2)); stop when no parameter
moves by 1e-10. Class 1 is the class in which sources report more. Intervals: days resampled with
replacement, refitted 1,000 times (seed 20261129), 5–95% of each rate and of each day's posterior.
Fallback (overrun rule): a two-of-N vote.

**Weakness.** Independence given the class fails when a storm makes people call, claim and report
together; the fused label is then too confident. A source seen only as positives (Groundsource with no
report = missing) has no identifiable specificity and carries no weight.

**Code:** `src/flood_lab/triggers/fuse.py`.

## 34. Trigger scores against the fused label

**For:** FT7, FT8.

**Rule.** Flood day: fused P ≥ 0.5 **[P]**. An index pays on a day when it reaches the attachment point.
Precision = flood days paid / days paid; recall = flood days paid / flood days; PR curve over every index
value as a trigger; PR-AUC = average precision Σ (R_k − R_{k−1}) P_k over distinct values in descending
order. Days where the index is undefined are left out (index (c) before sensors). Intervals: days
resampled 1,000 times (seed 20261129), the fused label held fixed. Real-day depth for (a) and (b): the
frozen solver replay for 2021-09-01 and 2023-09-29; otherwise, main, the catalogue solver run nearest in
(largest 3-hour total, peak hour) of the study-area mean rain (the analogue of §28), and beside it the
F9 emulator (v3) on the day's own AORC rain: the 3 hours of the day with the largest square-mean total
at the forcing pixels, with F9's scalars (storm centre from the AORC pixels of RainyDay's domain B at
half the largest 3-hour total or more) and F9's analogue input (`triggers/emulated_days.py`).

**Weakness.** Assembled from adjacent literature (FT8). Nine fused flood days; on all other days the
analogue run gives (a) and (b), which is not a model of that day's rain pattern.

**Code:** `src/flood_lab/triggers/score.py`, `triggers/run.py`.

## 35. Fitted trigger cover (conditional expectile)

**For:** a labelled comparison with FT3's fixed schedule (CH-37).

**Rule.** Maier and Scherer (2025, arXiv 2505.02607): under the basis-risk loss
α²(S − Y)₊² + (1 − α)²(S − Y)₋², the optimal payment given a trigger is a conditional expectile of the loss S,
at level γ = α² / (α² + (1 − α)²). It is fitted by linear expectile regression (their Remark 4): minimise
Σ_m w_m |γ − 1{s_m < ŝ_m}| (s_m − ŝ_m)² with ŝ = β₀ + β₁·I over the triggered synthetic years (I ≥ A), by
iteratively reweighted least squares, with w_m the year weights. Payout: 0 below A; clip(β₀ + β₁·I, 0, L) above,
L the same placeholder limit. γ = 0.5 (the conditional mean, RMSE-optimal) and 0.8. Out of sample: the runs are
split into two folds within strata (seed 20261129); each fold's payouts come from the fit on the other.
Metrics as §31, plus the weighted correlation of payout and loss and P(payout < loss) in loss years (Hartati et
al. 2026).

**Weakness.** About 30 triggered runs per index; a straight line in the index; the losses carry F6's
placeholder values.

**Code:** `src/flood_lab/triggers/pricing.py` (`expectile_fit`, `fitted_payout`, `two_folds`),
`triggers/run.py` (`fitted_covers`).

## 36. Rain-source check for the replayed storms

**For:** separating rain data from emulator error on 2023-09-29 and Ida (CH-37).

**Rule.** AORC and MRMS (the replays' 0.01° QPE) are put on the solver's 9 × 9 forcing pixels by the nearest
source pixel to each pixel centre; totals and peak hours are compared over the MRMS hours. The emulator is run on
MRMS rain prepared as a candidate day (§34). For index (a), with R the solver replay, E_M the emulator on MRMS
and E_A the emulator on AORC: R − E_A = (E_M − E_A) + (R − E_M), the rain-data part and the emulator part.
Shares are reported only when both parts have the sign of the gap.

**Weakness.** The emulator part also holds the hours outside its 3-hour window; the storm-centre offset of the
MRMS input is taken from AORC.

**Code:** `src/flood_lab/triggers/rain_check.py`.

## 37. Flood loss tail: generalized Pareto sensitivity

**For:** showing how much F6's empirical 1-in-T portfolio losses (§16) depend on the method (CH-41). A
sensitivity only: the empirical figures stay the main result; not on the web page.

**Rule.** Peaks over threshold on the F6 main case's annual totals (Nirandjan, mid values) with their year
weights w (1, 2, 14 or 24 of M = 1,000). For p = 10%, 5% and 3%: threshold u = CRC's `quantile(1 − p)` of
the annual-loss distribution (so P(L > u) ≤ p); exceedances y = L − u of the runs with L > u; p_u = their
year mass / M. A GPD with location 0,

    F(y) = 1 − (1 + ξ y / σ)^(−1/ξ)     (ξ ≠ 0;  1 − exp(−y/σ) at ξ = 0)

is fitted by maximum likelihood with CRC's `fit_samples(GENERALIZED_PARETO, MAXIMUM_LIKELIHOOD)`, the
location pinned by `FitConstraints(minimum_value=0, maximum_value=0, probability=0)`. CRC takes no weights:
each exceedance is repeated w times, whose likelihood maximum is the weighted one (Σ w log f(y)); the
replicated sample's standard errors would be too small and are not used. Each fit is checked against a
direct weighted optimisation (Nelder-Mead over ξ and log σ, ξ ≥ −1). Return level:

    x_T = u + σ/ξ · ((T p_u)^ξ − 1)          i.e.  u + Q_GPD(1 − (1/T)/p_u)

for T = 50, 100, 200, 500, 1,000. Intervals: F6's stratified resamples (§17, same seed), the threshold
re-set and the GPD refitted in each; CRC's failed or not-at-maximum refits are counted and left out, and the
direct fit's interval over every resample is shown beside. Diagnostics: the weighted mean excess
e(u) = Σ w (L − u) / Σ w over L > u at shares 12% to 1% (a straight line of slope ξ/(1 − ξ) under a GPD), and
the sign of ξ (negative: bounded tail with endpoint u + σ/|ξ|).

**Parameters:** shares 10%, 5%, 3% **placeholders**; 1,000 resamples, seed 20261128 (F6's); fractional
bootstrap weights (T3 rescaled) replicated in units of 0.01 year; "at the maximum" within 1e-6 of the direct
weighted negative log-likelihood (relative).

**Weakness.** 53, 36 and 24 runs above the three thresholds, mostly T1's single-year runs. Depth is bounded by
terrain and loss by exposure, and the annual maximum is one storm of a 24-year record replicated by RainyDay,
so the extreme-value conditions behind a GPD tail are doubtful; the fitted shape changes sign between
thresholds. Below ξ = −1 the likelihood has no maximum. CRC's constrained GPD fit fails or stops short of the
maximum in part of the resamples, so its intervals rest on fewer resamples than F6's. Method sensitivity,
not a better estimate.

**Code:** `src/flood_lab/risk/tail_fit.py`, figure `src/flood_lab/checks/f6_tail_fit.py`; report
`docs/flood/reports/F6-tail-fit-sensitivity.md`.

## What is averaged over what: a summary

| Quantity | Space | Time |
| --- | --- | --- |
| Hail curve per cell | cell plus six neighbours (about 35 km) | 30 annual maxima per cell |
| Report rate at a plant | circle of 10–75 km holding 100 reports | 1996–2025 |
| Reporting rate ρ | one cell (253 km²) | 1996–2025, population as of 2020 |
| Corrected rate, per cell | the plant's circle | 1996–2025 |
| Corrected rate, per region | one region (about 12,000 km²) | 1996–2025 |
| Radar hail days at a plant | 25 km around the plant | October 2020 to 2025 |
| Radar hail days per cell | cell (253 km²) | October 2020 to 2025 |
