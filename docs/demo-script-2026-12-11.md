# Demo script, Friday 11 December 2026: validation on crc-sdk 1.2.0, and the Brooklyn flood study

Draft for Yuri to rewrite, written 2026-12-10. Assumed audience: the CRC maintainers, about 20 minutes,
live on a call. Validation comes first because it is new since the demos of 1 and 4 December; the flood
study follows as the worked example. Slots marked **[V9]** are filled from
`docs/validation/reports/V9-crc-1.2.0.md` once the staged re-run is read; nothing in them is to be
said before then.

What the audience should leave with: crc-sdk 1.2.0 was checked against the publishers' own files the
day after its release, what passed and what did not is on one page, and a decision-grade flood result
was carried through CRC and survives the version change unchanged.

## Before the call (15 minutes ahead)

1. `cd ~/work/crc/crc-lab && git status --short --branch`: on `main`, pins at 1.2.0
   (`uv run python -c "import crc_sdk; print(crc_sdk.__version__)"`).
2. `just serve` (http://127.0.0.1:8000). Open four tabs: `/validation/`, `/flood/`,
   `/flood/about/`, `/flood/triggers/`. Keep the public copy (https://shlyakh.github.io/crc-lab/) as
   the fallback.
3. Warm the live re-run once: `just flood-rerun 0.6` (under 1 s). Do **not** run `just flood-f6` on the
   call: it now takes about 36 minutes of wall time (its CRC steps take 213 s).
4. Have the V9 report open in a second window for numbers asked about.

## Running order

| Minutes | Part | On screen |
| --- | --- | --- |
| 0–2 | What was done since the last demo | none, or the changelog row |
| 2–9 | Validation of 1.2.0: summary, one pass, one failure, one finding closed | `/validation/`; V9 figures |
| 9–15 | The flood question and answer, unchanged on 1.2.0 | `/flood/`: lead card, break-even chart |
| 15–17 | What CRC carried; live re-run | `/flood/about/` diagram; terminal |
| 17–20 | Asks and next | none |

If the slot shrinks: drop the live re-run, then shorten the flood part to the answer sentence and the
break-even chart.

## 0–2. Since the last demo

**Say.** crc-sdk and crc-framework 1.2.0 came out on [date of release]. The same day the lab moved its
pins, re-ran the offline tests and the flood study, and then re-ran every validated source in full
against the publishers' own files. Two things changed for us in the release: IBTrACS now returns each
agency's points at the agency's own position, and a GHCNh station-year that cannot be decoded is set
aside instead of failing the read. The second came from our own pull request (#99).

## 2–9. Validation of 1.2.0

**What validation means here (30 seconds).** For each source a transformation statement says what CRC
does to the publisher's data; an independent reader, written without crc-sdk, recomputes it from the
publisher's original files; each step is a check with a value and a limit. Findings are worded neutrally:
what is documented, what is observed, the consequence. Nothing is graded.

**Show the summary** (`/validation/`, or V9 figure 1). **[V9]** One sentence per source:

| Source | Checks | Confirmed | Differs | Not checked | Change since the published records |
| --- | ---: | ---: | ---: | ---: | --- |
| IBTrACS | [V9] | [V9] | [V9] | [V9] | [V9] |
| GHCNh | [V9] | [V9] | [V9] | [V9] | [V9] |
| NEX-GDDP-CMIP6 | [V9] | [V9] | [V9] | [V9] | [V9] |
| JRC flood | [V9] | [V9] | [V9] | [V9] | [V9] |

**One that passed** (about 90 seconds). Pick the clearest confirmed step from V9 and open its detail:
the value, the limit, and the publisher file it was recomputed from.

**One that did not** (about 90 seconds). Pick from V9 the check that differs or the source that could
not be re-run. Say what differs, by how much, and whether it is CRC's behaviour, the publisher's data,
or our reader. If nothing failed, say so and show the "not checked" items instead: what was out of
reach and why.

**One finding moved** (about 60 seconds). **[V9]** If the re-run shows CRC-036-GHC (a GHCNh file with
one undecodable report failed the whole read) gone, this is the loop to show: found by the lab, sent
upstream as a pull request, released in 1.2.0, confirmed by the re-run, closed as "fixed in 1.2.0" on
the page. Likewise CRC-028-IBT (IBTrACS positions) if the re-run confirms it. Use only what V9
records as fixed.

**Where the evidence is thin** (say if asked): four of the sources CRC reaches are validated; the rest
are not; the validation records are drafts until accepted, and acceptance is a person's step.

## 9–15. The flood question, unchanged on 1.2.0

**Say.** The worked example is a rain-flood study of a 4 km square of the Brooklyn waterfront: 150
storms run through a 5 m hydraulic model, 16,827 buildings and the substations in the loss sums.
Moving to 1.2.0 changed none of its numbers: F6, F7 and the component prototype were re-run and agree
with 1.1.0 value by value.

**Show the lead card.** The question: should the Hudson Avenue substation be raised by 0.9 m? The
answer sentence on the page: against rain alone the raise removes all of the modelled loss, and that
loss is small, expected annual loss $10.4k to $234.4k at the mid replacement value across the four
curve families. Deepest modelled depth at the site: 0.415 m in the Ida replay, 0.504 m in the catalogue.

**Show the break-even chart.** The raise pays (benefit-cost ratio of 1 or more at FEMA's 7%) only if it
costs less than $128.5k to $2.91 M over 30 years. The answer does not depend on trusting the
placeholder value: the chart shows where the ratio is 1 across the placeholder range. What moves the
answer most is the replacement value and the curve family, not the discount rate.

**Limits, said once:** screening grade; rain here, storm tide in the coastal section; placeholder values
are marked [P] on the page.

## 15–17. What CRC carried; live re-run

**Show `/flood/about/`.** The diagram names CRC 1.2.0. Green is CRC (damage curves, measures, damage per
storm, the loss distribution); teal is the lab's `crc_event_loss` (losses that occur together, year
weights).

**Live re-run.** Ask for a height; run `just flood-rerun <height>`; reload the card. It updates in under
a second and writes its check record.

## 17–20. Asks and next

1. Acceptance of the 1.2.0 records, and which release to validate next (1.3 is in alpha).
2. The findings still open after 1.2.0 **[V9]**, and the drafts awaiting review in
   `local/upstream-review.md`.
3. Next: the citywide flood table for Open Data Week 2027 ("What Would a Flood Cost My Building?"),
   built on the same engine, due as a starting point by 11 December. Say only what is built by then.

## Open points for Yuri

- The audience and length are assumed (CRC maintainers, 20 minutes).
- Fill the [V9] slots and pick the pass and failure examples once the report is read and the records
  are accepted.
- Whether to mention the citywide work at all if it is not merged by then.
