# Demo script, Friday 11 December 2026: working with Climate Risk Commons

Draft for Yuri to rewrite, written 2026-12-10. Audience: one person outside CRC who works in
resilience and wants to see what it is like to build on CRC: what was used, how CRC was checked, a few
small projects, then the Brooklyn flood study, and the citywide work if it is ready. Assumed length:
about 30 minutes including questions. Slots marked **[V9]** are filled from
`docs/validation/reports/V9-crc-1.2.0.md` once the 1.2.0 re-run is read and accepted; slots marked
**[W]** from the citywide W-reports. Nothing in a slot is said before it is filled.

What they should leave with: what CRC gives you and what you still build yourself; that its outputs can
be checked against the publishers' own files, and were; and one decision-grade answer (should this
substation be raised?) carried end to end, with its limits stated.

Words to avoid or explain on first use: "crc-sdk" (say "CRC's Python library"), "crc-framework" ("its
numerical core"), "quantile curve" ("a curve of depth against how often"), "staged record", "[P]"
("placeholder, marked as such on the page").

## Before the call (15 minutes ahead)

1. `cd ~/work/crc/crc-lab && git status --short --branch`: on `main`, CRC at 1.2.0.
2. `just serve` (http://127.0.0.1:8000). Tabs, in order: `/` (landing), `/validation/`,
   `/validation/explore/`, `/hail/`, `/flood/`, `/flood/about/`, `/flood/mine/`. Public fallback:
   https://shlyakh.github.io/crc-lab/.
3. Warm the live re-run: `just flood-rerun 0.6` (under a second). Do **not** run `just flood-f6` on the
   call (about 36 minutes).
4. Pick an address for the my-building page beforehand; check it shows a depth class.
5. The V9 report open in a second window.

## Running order

| Minutes | Part | On screen |
| --- | --- | --- |
| 0–4 | What CRC is, what I used, and the catches | landing page |
| 4–10 | How I checked CRC | `/validation/` |
| 10–15 | Small projects | `/validation/explore/`, `/hail/`, `/flood/mine/` |
| 15–23 | Brooklyn: the question, the answer, how we know | `/flood/`, `/flood/about/`, terminal |
| 23–25 | Citywide, if ready | [W] |
| 25–30 | What it was like; questions | none |

If time is short: drop the hail page, then the live re-run.

## 0–4. What CRC is, what I used, and the catches

**Say.** Climate Risk Commons is an open climate-risk framework: a Python library that reads public
hazard data (storm tracks, weather stations, climate projections, flood maps) with its provenance, and a
numerical core for the probability side: hazard curves, damage functions, loss distributions. RiskThinking
maintains it; it has been at version 1 since late November and moves fast (1.2.0 came out this week).

**What I used.**
- Its data readers, for four public sources: IBTrACS storm tracks, GHCNh weather stations, NASA's
  NEX-GDDP climate projections, and the JRC global flood maps.
- Its numerical core, in the flood study: damage curves, the measures as modified curves, the loss
  distribution, expected annual loss, the 1-in-100 figures.
- Its agent files: the whole lab was built with AI coding agents working from CRC's documented
  interfaces, with an independent recomputation at every stage.

**The catches, said up front.**
- CRC's own hazard dataset (CRC Open) is CC BY-NC: non-commercial use only. The code is AGPL.
- It gives you hazard and damage as probability objects. It does not give you asset values, protective
  measures, benefit-cost, or storms that hit many buildings at once; I built those (below).
- I found no published validation of CRC Open or of its built-in damage functions. Hence the next part.

## 4–10. How I checked CRC

**Say (one minute).** For each source, I wrote down what CRC claims to do between the publisher's file
and its output. Then a second reader, written without CRC, reads the publisher's original file and
recomputes the same result. Each step is a check with a value and a limit. Differences are written up
neutrally: what is documented, what we observed, what it means for a user. No grades.

**Show `/validation/`**, the summary, then one source.

| Source | Checks | Passed | Differs | Not checked |
| --- | ---: | ---: | ---: | ---: |
| IBTrACS | 42 | 42 | 0 | 0 |
| GHCNh | 13 | 13 | 0 | 0 |
| NEX-GDDP-CMIP6 | 35 | 34 | 1 | 0 |
| JRC flood | 48 | 48 | 0 | 0 |

Figures from V9 (crc-sdk 1.2.0, run 10 December), except JRC flood: its re-run on 1.2.0 is paused, so its
row is the 1.0.0 record (25 November). Say so. The page shows only accepted records: until
`just validation-accept` is run for the three sources, it still states 1.0.0 (IBTrACS there: 32 of 32).

What the earlier runs found, for scale (records on 1.0.0; replace with the 1.2.0 figures if V9 gives
them): IBTrACS 233,822,080 values compared, 0 differ; NEX 17,264 cell values, 0 differ; GHCNh 1,000
station-years, 0 differ.

**One that did not pass** (about 90 seconds). NEX-GDDP-CMIP6, `versions-served`. NASA serves two
revisions of some files (1.0 and 1.1, e.g. precipitation, historical 2014 and SSP5-8.5 2050); CRC's
library reads only the highest and offers no way to ask for an earlier one. Whose it is: CRC, by choice.
We reported it (issue #95); the maintainers closed it with documentation ("earlier revisions cannot be
selected"). Why it matters to a user: you cannot reproduce a study that used the earlier revision. The
check keeps saying "differs" until we decide whether to call it by design.

**What happened to what we found.** This is the experience part. Findings went upstream as issues and
pull requests, and the response was fast: four pull requests merged and released within days in
November; issues answered in the next release; in the second round, the maintainers opened fixes the
same day. Confirmed by V9: in 1.2.0 two of ours are fixed: a weather-station file with one
bad report no longer stops the whole read (our own pull request), and storm-track winds now sit at the
reporting agency's own position (pull request #97; IBTrACS gained ten checks for it, all pass). The
other answer the maintainers gave twice was documentation instead of a code change (#95, #96): also a
response, and worth saying.

**Limit, said plainly:** four of CRC's seventeen data sources are checked here; none of its built-in
damage functions was tested against outside data.

## 10–15. Small projects (about 90 seconds each)

1. **Data explorer** (`/validation/explore/`). Maps of what CRC's readers reach, for Texas, Fremont and
   the Rhine; a layer per finding, so you can see on the map where a difference sits. Note: the map data
   is a frozen build from CRC 0.11.2, before the version-1 rewrite.
2. **Texas hail and solar** (`/hail/`). How much hail damage should a utility-scale solar plant in Texas
   expect each year? Hail curves from NOAA storm reports, corrected for where people report, checked
   against radar; damage curves v0; loss per plant. Regional screening, not site engineering; also on
   the frozen 0.11.2 build, waiting to be ported.
3. **What would a flood cost my building?** (`/flood/mine/`). Type a New York address: the city's
   stormwater flood class at the building, the storm-tide area, and a damage range from FEMA's Hazus
   curves for that building type. Show the address picked beforehand. This is the citywide front door.

## 15–23. Brooklyn: the question, the answer, how we know

**Say.** The main worked example: rain flooding on a 4 km square of the Brooklyn waterfront. 150
synthetic storm years run through a 5 m hydraulic model; 16,827 buildings and the substations in the
loss sums. CRC carries the damage curves, the measures and the loss distribution.

**The question** (`/flood/`, lead card). Should the Hudson Avenue substation be raised by 0.9 m?

**The answer, as the page says it.** Against rain alone the raise removes all of the modelled loss, and
that loss is small: expected annual loss $10.4k to $234.4k at the mid replacement value across four
damage-curve families. Deepest modelled water at the site: 0.415 m in the Ida replay, 0.504 m in the
catalogue.

**When it pays** (break-even chart). At FEMA's 7% over 30 years the raise pays only if it costs less than
$128.5k to $2.91 M. You do not have to trust the placeholder value: the chart shows where the
benefit-cost ratio is 1 across the whole placeholder range. Replacement value and the choice of damage
curve move the answer far more than the discount rate. For a resilience reader: no measure cost is
assumed; the chart is read against your own quote.

**How we know** (one minute each, pick two):
- The calibration card shows a red badge, and that is the point: overlap with the city's flood maps is
  0.31 and 0.41 against a proposed 0.5. It was accepted as the best fit and the page says so.
- The publisher's clock: FloodNet sensors publish in GMT. Dated that way, Ida's flooding falls on
  2 September; by the New York day, 1 September. 824 of 3,611 events change day. A second, independent
  reader caught it.
- The version change: moving to CRC 1.2.0 this week changed none of these numbers; the loss runs were
  re-done and agree value by value.

**What CRC did and what I added** (`/flood/about/` diagram). Green is CRC; teal is the event-loss layer I
built because CRC has a curve per location and no storms that hit many places at once.

**Live re-run.** Ask them for a raise height; `just flood-rerun <height>`; reload the card. It updates
in under a second, with its check record.

## 23–25. Citywide, if ready

Built on 10 December (W-reports in `docs/flood/reports/W0..W7`); merged, and published as the GitHub
release flood-nyc-v0.1 with a notebook that opens in Colab
(docs/flood/notebooks/flood_nyc_start.ipynb). Say "first build, screening estimate" before any number.

**Say.** The same engine, through CRC, run for every building in a mapped rain or storm-tide area of the
city: 249,900 buildings in one table, one row each, with depth class per storm, damage per storm and per
year, and the break-even of two measures. The page's in-browser calculation and the Python engine agree
to 1e-9 on 869 sampled buildings. This table is the starting point for the Open Data Week 2027 workshop
"What Would a Flood Cost My Building?".

**Numbers safe to show** (rain, City frequencies; replacement value from Hazus unit costs, not market
value; the 1% point is the 2080 Extreme map, so conservative):
- Rain, expected loss a year, citywide: $332 M to $507 M. With NOAA Atlas 14 frequencies: $229 M to
  $348 M.
- 96% of rain loss sits in residential buildings, as the City's own reports lead you to expect.
- Basement fill: median break-even $7,553 per home over 70,332 homes where it avoids rain loss, against
  a published cost of $8,500 to $30,000. Read: for the median home it does not pay against rain alone.
- Dry floodproofing to 3 ft (non-residential): median break-even $14,209 over 3,328 buildings.

**Do not show as losses:** the storm-tide totals ($544 M central, $2.37 B at the 95% level). They ignore
berms and dunes; the largest buildings reach 55–84% of their value a year. They are upper bounds, and
the build labels them so.

## 25–30. What it was like

Three things that worked, three that I built myself, one that surprised me. Pick from:

- **Worked:** provenance travels with every result (licence, source, retrieval time, checksum), which
  is what made independent checking possible; probability objects that refuse to guess outside the data
  instead of extrapolating; a maintainer team that answers in days.
- **Built myself:** asset values; measures as modified damage curves and the benefit-cost arithmetic;
  losses from storms that hit many assets at once; arithmetic on damage curves (raises, component sums).
- **Surprised me:** the pace. The interface was rewritten at 1.0 and there were nine releases in a month;
  following it is a process of its own (pin, re-run, re-check, report), which this lab automates.

Then ask what they would want to see for their own assets.

## Open points for Yuri

- Length and format are assumed (30 minutes, screen share).
- [V9] slots filled from V9 on 11 Dec; the page shows them only after `just validation-accept` for each source.
- Decide whether the hail page is worth the time for this audience.
- Citywide: numbers are from the first build, merged and released as flood-nyc-v0.1.
