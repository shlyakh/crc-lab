# Flood lab: work raised at the review of 1 Dec 2026

Date: 2026-12-01

Status: plan of future work, nothing started. Items 1 to 4 come from the review after Demo 1; item 5 is a
deadline. Order and scope are the owner's to change.

## Dates that fix the order

| Date | What |
|---|---|
| Fri 4 Dec 2026 | Demo 2. Aim: every model in a good, stated condition (coastal buildings C9 to C13 done or cut by the plan's rules; open questions listed). |
| Sat 5 and Sun 6 Dec | Write the Open Data Week proposals (item 5). |
| Sun 6 Dec 2026, 11:59 p.m. | Proposals due (opendataweek.nyc, read 1 Dec 2026). |
| 27 Mar to 11 Apr 2027 | NYC Open Data Week. |

## 1. Composite assets and crc-event-loss for the CRC team

**What was asked.** The CRC team wants to see composite assets (they have no equivalent) and
crc-event-loss (they have a proprietary equivalent of their own). Wanted: the code regenerated cleanly,
explanations, and comparisons with other frameworks.

**What exists.** `src/crc_event_loss/` with tests in `tests/event_loss/`; briefs
`docs/briefs/composite-assets.md` and `docs/briefs/crc-event-loss.md`;
`docs/flood/composite-assets-proposal.md`; `docs/system-description/euler-allocation.md`; a draft issue
for composite assets in `local/upstream-review.md` (on hold since 28 Nov 2026).

**Decided by the owner on 1 Dec 2026.** A design package for each first, then a pull request only for
the part the CRC team picks. A design package is a document that gives the thinking behind the design:
the problem, the alternatives considered, the decisions taken and why. It is not a product of the design
tool.

**Contents of each package (one document per topic, readable without this repository).**

1. The problem, with one worked example whose numbers come from the tests.
2. The alternatives considered, and for each what it would give and what it would cost.
3. The decisions taken, each with its reason and what would change it.
4. The interface that follows: the calls, their inputs and outputs, what is checked and what is refused.
5. What it needs from CRC (for composite assets: an impact shifted by a height and a weighted sum of
   impacts, which belong in crc-framework) and what it does itself.
6. A comparison with other frameworks, each claim read from that framework's documentation and cited
   (candidates: Oasis LMF, CLIMADA, Hazus and FAST, OpenQuake; the list is a proposal).
7. Limits and open questions.

The code stays in `src/crc_event_loss/` with its tests and is tidied alongside; the package points to it.
Proposed place: `docs/design-packages/composite-assets.md` and `docs/design-packages/event-loss.md`.

Reasons for package before pull request: the interface inside crc-sdk and crc-framework is the CRC
team's decision; for event loss they will compare a design with their own, not merge a second
implementation; and nothing goes upstream before the owner has reviewed it.

**Still open.** Which frameworks to compare with; when the packages are due.

### 1a. Second thought (owner, 1 Dec 2026, evening): a thin library outside CRC, `crc-assets`

Instead of asking for changes in the CRC core, composite assets could be a small library on top of CRC,
as `crc_event_loss` is: it takes whatever asset taxonomy CRC has and adds the component structure.
Not decided; planned for the evening of 1 Dec and the morning of 2 Dec 2026.

**Estimate: doable, about one to two days of agent work** for the package, its tests and the rewritten
design package. This is a judgement from the size of the prototype (about 190 lines of component logic,
370 of run code, 260 of tests), not a measured figure. The prototype already works without any change
to CRC.

**What the library would do, with calls that exist in crc 1.1.0.**

- A component table: parent asset id, component id, share, height, which damage curve. Any asset type
  string is accepted; a component template can be attached to a type.
- Checks: shares sum to 1, no orphan or duplicate component, nothing normalised silently.
- Asset totals: each asset's components compiled into one tabulated curve (the share-weighted sum of
  the height-shifted curves), passed to CRC as an ordinary impact. Exact for curves that are linear
  between points (the prototype's test: 1e-12 at 1,201 depths).
- Per-component results: one row per component, its curve shifted by its height and its value set to
  share times the asset's value; the library joins the rows back and checks that the parts add up.
- Measures as declared changes (a raised component is a new height, recompiled).

**What is given up by staying outside the core.**

- Only tabulated curves shift exactly; a sigmoid or built-in impact must be sampled into a table.
- CRC's records see an anonymous table; shares and heights live in the library's own metadata.
- Row expansion multiplies assets by components (3 to 10 times); the cost is not measured.
- On the return-period route component results add up only when the components share one depth;
  per-component tail figures need the event route, so the library would lean on `crc_event_loss`.
- Depths outside a shifted curve's range and a jump at a curve's first point become the library's job.

**If taken, what changes.** The design package's main proposal becomes the library; the two core
operations (shift, weighted sum) move to a section on what CRC could add later to make the library
smaller. Steps: (1) revise `docs/design-packages/composite-assets.md` (branch `docs/design-packages`);
(2) extract `src/crc_assets/` from `src/flood_lab/risk/components.py` with the prototype's tests;
(3) move the flood study's substations onto it and show that its figures do not change.

## 2. Correlated rain and coastal floods in the tail

**What was asked.** Bring the dependence between rain and coastal flooding into the tail estimates. A
storm that brings both is the case the study cannot show today.

**Where the study stands.** Rain years and coastal years are paired independently (substations in C6,
buildings in C11). Expected annual loss is unaffected; VaR and CVaR of the sum are understated. C11
gives brackets for the buildings (this pairing, full dependence, independence by resampling), so the
size of what is at stake can already be read. Compound flooding (rain that cannot drain at high tide)
is not modelled at all. Both are in the "Future improvements" table of
`docs/flood/coastal_buildings_plan.md`.

**Steps, smallest first.**

1. State the bracket on the page as the present answer: tail figures between independence and full
   dependence.
2. Measure the dependence from observations: daily rain (the AORC record the study already holds)
   against The Battery's daily maximum level (the hourly record of C8), by season and by storm type.
3. Pair the years with that dependence (a copula on annual maxima, or shared storm days) and report the
   tail against the bracket.
4. Joint events: surge and rainfall from the same synthetic storms (the CHS storm set), then compound
   runs of the solver with both forcings.

## 3. Review of impact functions, provenance and proxy assets

**What was asked.** One place that shows every impact function used, where it comes from, and which
proxy assets stood in for the real ones. Form not decided: a web page or a design.

**Proposed content, generated from the files the model reads (nothing typed).**

- Every curve in use: its id, the asset classes it is applied to, its source and edition, the depth
  reference (above floor or above ground), how many assets and how much value it carries, and its share
  of expected annual loss for rain and for coastal.
- Every substitution: an occupancy, storey count, first-floor height, basement flag or value that was
  taken from a proxy, with the rule and the count (the exposure table's `*_substitute` and `*_source`
  columns hold these).
- Substations: the component curves, the placeholder values, the composite split.
- Salt-water factors and the coastal curve assignment (FAST's coastal A table for residential only).
- Known wrong labels: Q51 and Q52 of `docs/flood/coastal_questions.md` (a raised building modelled on
  the ground; industrial buildings labelled as dormitories), and the storeys and first-floor rows of
  `redesign-follow-up.md`.

**First step.** The inventory as a generated table with a check that every curve id in a result file
appears in it; the page or design follows from the table.

## 4. CRC 1.2 and a larger area

**What was asked.** CRC 1.2 is expected to scale well to large areas. Estimate what the flood model
would need to take advantage of it. Target: all of New York City, perhaps Brooklyn first, two or three
asset types; the port was named as an interesting asset.

**What is and is not known.** CRC 1.2 is not released; the pinned version here is 1.1.0 and its release
notes have not been read. The estimate below is therefore a list of what to measure, not a result.

**Where the time goes today (to be measured, per step, for the present 5 km square).**

| Step | Uses CRC? | Grows with |
|---|---|---|
| Terrain and solver runs (rain catalogue; coastal ladder) | no | area and resolution; the largest cost today |
| Exposure table (footprints, NSI, PLUTO, values) | no | number of buildings |
| Depth at each asset from each run | no | buildings times runs |
| Damage and loss (impact evaluation, expectation, year tables) | yes | buildings times runs times curves |
| Metrics and allocation | partly | years times assets |

**Steps.**

1. Time each step for the present square and write the table with numbers.
2. Read the 1.2 release notes when they exist and mark which rows it can change.
3. Decide the hazard route for a larger area: the solver at 5 km squares does not extend to a borough
   by repetition alone (boundaries, drainage, run time). Options to compare: tiled solver runs, the
   emulator of F9, published maps (the City's stormwater maps, FEMA) as hazard layers through CRC.
4. Asset types for the first larger area. Proposal: buildings, substations, and one port asset. The
   port needs its own asset table and impact functions; none is in the repository.
5. A Brooklyn pilot with the route chosen in step 3, before the whole city.

## 5. Proposals for NYC Open Data Week 2027

**Facts read from opendataweek.nyc on 1 Dec 2026** (home page, FAQ, and the post "How we review Open
Data Week proposals"; the proposal form itself was not read).

- Festival: Saturday 27 March to Sunday 11 April 2027. Proposals by Sunday 6 December 2026, 11:59 p.m.,
  reviewed in batches; earlier is better.
- A proposal must meet at least one of: it relates to a dataset on NYC Open Data; to public data about
  NYC; to public data about a wider area with NYC as the main example; or to open data conceptually
  with a benefit to NYC.
- Formats: presentations, panels, workshops, exhibitions; one hour by default; in person, virtual or
  hybrid (in-person organisers find their own space; in-person proposals are particularly wanted).
- What reviewers look for: a link to the project, the presenter's expertise and interest, a novel use
  of data, a clear account of what happens in the hour, and a timeline if the work is unfinished. The
  proposal is a pitch to the organising team; unedited machine-written text counts against it.

**To prepare by Friday so the weekend is writing only.**

1. The list of NYC Open Data and other public datasets the flood lab uses, with what each is used for
   (from the data cards and the provenance files).
2. One paragraph on the state of each model (rain, coastal substations, coastal buildings, triggers,
   source validation), with its open questions.
3. Candidate sessions to choose from (a proposal, not decided): a talk on what public data can and
   cannot say about flood loss in one Brooklyn district; a workshop on checking a flood model against
   311, FloodNet and high-water marks; a session on validating open climate-data sources.
4. The required disclaimer on anything that names the asset owner.
