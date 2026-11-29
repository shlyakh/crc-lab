# Demo 1 outline (draft for Yuri to rewrite)

Tuesday 2026-12-01, the CRC maintainers' weekly meeting, 15 minutes, live on a call. This draft follows
the running order Yuri chose on 2026-11-29 (CH-35): a three-minute opening on why CRC and the two asset
classes, then the question. The words are suggestions; the exhibits and numbers are the ones on the
page (`site/flood/`, live at https://shlyakh.github.io/crc-lab/flood/) and in the reports named.

What the audience should leave with (demo plan §1): "This is checked, I can see how far, and CRC carried
it", and a version they could show a resilience client.

## Running order

| Minutes | Part | On screen |
| --- | --- | --- |
| 0–3 | Why CRC; where it sits among other frameworks; the two asset classes | Comparison table; "Two asset classes" with the two schematics |
| 3–7 | The question and the answer | Lead-substation card (E1); break-even chart (E2) |
| 7–11 | How do you know | Source table (E3); F3 calibration card (E4); the FloodNet clock finding (E5) |
| 11–13 | What CRC did, what was added, and one live re-run | As-built flow diagram (E6); `just flood-rerun <height>` (E9) |
| 13–15 | Asks and what comes next | none |

If the slot shrinks: drop the live re-run first, then shorten 7–11 to the stage card alone.

## 0–3. Why CRC, and what this build is

**Say (about 60 seconds).** I wanted to see how far an open climate-risk framework carries a result that
someone would act on, and how well that result can be checked. I chose CRC for five reasons:

1. **Open data with provenance.** Every result carries its licence, source, retrieval time and
   checksum. *From this build:* four sources were re-read independently and agree with CRC value by
   value (`site/validation/`).
2. **A probabilistic core.** Distributions, return periods and impact functions are typed objects with
   stated conventions, and they refuse to extrapolate. *From this build:* the flood study's damage and
   loss statistics all run through `Impact` and `Distribution`.
3. **Young and shapeable.** *From this build:* PRs #53–56 went into 1.0.1 and issues #57–59 were
   answered in 1.1.0, within days.
4. **Built for agents.** Contracts checked against the built wheel, AGENTS.md, schemas, skills. *From
   this build:* the whole study was built by agents working from those files, with independent
   recomputation at each stage.
5. **Supported and validated by RiskThinking.**

**Show the comparison table (about 45 seconds).** One sentence: CRC is a distribution per location; the
catastrophe engines (Oasis LMF, OpenQuake) are event sets and ship no hazard data; CLIMADA has events,
its own data service and adaptation appraisal. What I valued in CRC is the licence, source and checksum
recorded with every result. Point at the cells marked "tested here". Say that the table ranks nothing and that the cells not tested were read at
each project's own documentation.

**Where the evidence is thin** (know these; say them if asked; from
`docs/research/framework-comparison.md` §9):

- CRC Open data is CC BY-NC, and 13 of the 17 providers have not been assessed here.
- CRC has no event set, and its 1-in-T convention is one rank below the catastrophe tools' rule.
- No published validation of CRC Open or of the built-in impact functions was found.
- Delft-FIAT and OpenQuake also carry an AGENTS.md.

**Show "Two asset classes" (about 75 seconds).** Two schematics.

- *Substations:* four sites in the loss sums; values are placeholder ranges, so the result is shown as
  a break-even cost. One site is split into control house, switchgear and transformers. Say plainly:
  the split shows that CRC can carry components and add them back up exactly. A raise of one component
  avoids its value share by construction, because there is one depth per site and no published
  component curves.
- *Buildings:* 16,827 in the sums, Hazus curves, values from the National Structure Inventory and, where
  it has none, from city lot data with a labelled substitute. 488 are left out, each with its reason.

## 3–7. The question and the answer

**Say.** Should the Hudson Avenue substation be raised by 0.9 m? Against rain alone, raising it removes
all of the modelled loss. It pays only if it costs less than $0.13–2.9 M (7%, 30 years, mid value).
River and coastal surge are not covered.

**Show.** The lead-asset card: deepest depth 0.50 m in 150 storms; the four curve families; loss before
and after. Then the break-even chart: the answer does not depend on trusting the placeholder value,
because the chart shows the value at which the ratio is 1, at 7% and at 3.1% (not a FEMA rate). What
moves the answer most is the replacement value and the curve family, not the discount rate.

## 7–11. How do you know

1. **Source table (E3).** One row per source; "facts confirmed" and "values recomputed by an independent
   reader" are named apart.
2. **One stage card (E4): the F3 calibration.** It shows a red badge, and that is the point. The model's
   overlap with the city's flood maps is 0.31 and 0.41 against a proposed 0.5; it was accepted as the
   best fit and is stated on the page. The rule "less rain never gives more flooding" passes at the
   setting used.
3. **One finding (E5): the publisher's clock.** FloodNet publishes in GMT. Dated that way, Ida's
   flooding falls on 2 September; by the New York day it is 1 September, and 824 of 3,611 events change
   day. An independent second reader caught it.
4. If there is time: a blind hand recomputation of three assets matched the build to the cent
   (2,568 comparisons).

## 11–13. What CRC did, what was added, one live re-run

**Show the as-built diagram (E6).** Green is CRC: damage curves, measures, damage per storm, the loss
distribution. Teal is what was added: `crc_event_loss`, because CRC has a distribution per location and
no losses that occur together.

**Live re-run (E9).** Ask for a raise height; run `just flood-rerun <height>` locally with the page
served by `just serve`. The card and its check record update in about 1.5 seconds. The public page does
not re-run; the recorded walk-through stands in if the call does not allow it.

## 13–15. Asks and what comes next

Shaped by the private review of crc-sdk PR #47 (`local/pr-reviews/pr47-insurance-loss.md`), which Yuri
should read first:

1. **Take this to resilience advisors together, or an introduction** (demo plan DP1).
2. **Review of `crc_event_loss` for upstream, as the event-based front end to the annual-loss summary
   now in draft.** Its statistics agree with the draft's `summarize_annual_losses` on every table
   tried. What it adds is events, year weights, an occurrence measure, failures and dependence brackets.
3. **Three questions while that interface is unreleased:** year weights; an occurrence measure, or a
   neutral name for "aep"; and which 1-in-T rule CRC intends ($2,299.7 M against $2,379.0 M at 1 in 100
   on this study's years).
4. **Next:** Demo 2 on 4 December (the emulator and trigger pricing); the composite-asset proposal; the
   second round of issues.

## Open points for Yuri

- Reason 5 has no line from this build yet beyond the fast answers to PRs and issues. Add your own.
- Whether to raise the PR #47 questions in the meeting or keep the ask to a review.
- The example building on the page (B-3000650 is an unusual case).
- A rehearsal against the clock: the opening is the part most likely to overrun.
