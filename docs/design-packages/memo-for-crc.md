# Composite assets and event loss on Climate Risk Commons: where should they live?

Request for comments · 2 December 2026 · draft for the repository owner's review; not yet sent.

For: the maintainers of crc-sdk and crc-framework. Read against crc-sdk 1.1.0 and crc-framework 1.1.0.
About two pages; the three documents listed at the end carry the detail.

## The question

A flood-loss study built on Climate Risk Commons (CRC) needed two things that CRC 1.1.0 does not
provide, and built them on top of it:

- **Composite assets.** One asset made of components, each with a share of the asset's value, a height
  above the ground and its own damage curve. Example: a substation whose control house, switchgear and
  transformers stand at different heights. CRC has one impact per asset and no notion of components.
- **Event loss.** Losses kept per event and per synthetic year across many assets, so that the tail of
  a portfolio (VaR, CVaR) and each asset's share of it can be computed. CRC works asset by asset and
  has no event set or year-loss table.

We would like your view on **where this work should live**: inside crc-sdk and crc-framework, in thin
libraries outside them, or split between the two.

## Why it matters, in two numbers

- A substation worth $1,000,000 at 1.5 m of water loses $488,485 as the sum of its three components;
  raising only the switchgear by 0.3 m brings that to $425,029. No single raise of a whole-asset curve
  reproduces this at every depth. (Made-up site; published curves; `composite-assets.md`, section 2.)
- Two assets whose stand-alone CVaRs at the 85% level are 40 and 76.67 have a joint CVaR of 106.67, not
  116.67, because their worst years differ. A consistent split of the 106.67 (30.00 and 76.67) needs
  both assets read in the same years. (Hand-worked test; `event-loss.md`, section 2.)

The construction itself is not new. Summing component curves weighted by value is how the Hazus
earthquake model treats utility facilities and, by their product descriptions, how commercial
industrial-facility models build their curves. What we did not find in any source read is an open,
user-facing record of an asset's components with a declared check that the shares sum to 1 and the parts
add back to the asset (`composite-assets.md`, section 6.1). The data are the weak point: no published
per-equipment flood curves for substations were found.

## The alternatives

| | Where | Gives | Costs |
|---|---|---|---|
| **A** | Inside CRC: shift and weighted sum of impacts, a component table; event and year types, joint statistics, allocation | One place for the rules; CRC's validation and provenance cover everything | Your interface to design and keep; usable only after a release; for event loss, a second design beside your own |
| **B** | Two thin libraries outside CRC (`crc-assets`, `crc-event-loss`) using only declared CRC calls | Usable now; any asset taxonomy CRC has or plans is taken as it is | Four narrow gaps (below); re-checked at each release; loops run in Python |
| **C** | B, plus four small, general additions to CRC | A's rigour where it matters, for a small change; each addition stands alone | Until accepted, C is B |
| **D** | B or C, kept under CRC-style release discipline (declared interface, contract checks) | Process rigour without touching the core | Worth it only if others use the libraries |
| **E** | Split by kind: tables and rules outside, numerical operations inside | Follows CRC's own line ("Numerical types ... belong to `crc_framework`") | As C, with a slightly longer list |

**Our proposal, and what we are building: B now, with C's list offered to you, and the component table published as a
versioned specification**, so that CRC could adopt it into its asset input contract later without a
redesign. That is a proposal; the choice of anything that enters CRC is yours.

## Can an outside library keep CRC's rigour?

Mostly yes, because it hands every curve evaluation and every probability figure to CRC instead of
copying them. Observed on crc-framework 1.1.0 on 2 December 2026:

- A table refuses a value below its first point or above its last (`out_of_domain`), and one bad value
  refuses the whole array. The libraries never catch that and substitute a number; a refused value
  becomes a recorded failure.
- Any of CRC's five impact kinds can be a component's curve. Two table options the Python constructor
  does not offer, holding end values (`outside_domain: clamp`) and steps (`step_left`, `step_right`),
  work through `Impact.from_json`. The libraries would offer them as named choices, with "refuse" as the
  default.
- Measurements, units, and every mean, quantile and tail mean are CRC's. Checks that the parts add up
  (components to the asset, shares of the tail to CRC's tail figure) are recorded with every result.

## The four gaps, and the smallest addition that would close each

1. **A jump in a table.** A table refuses two values at one depth ("values must strictly increase"), so
   a component that is damaged as soon as water reaches it is approximated over 1 mm.
2. **A shift of an impact's input** for kinds that are not tables (sigmoid, built-in). Without it such
   components work only on the event route.
3. **A derived origin with parent hashes** when building an impact. The definition contract already has
   the field; the constructor does not reach it.
4. **Allocation over a joint sample**, or declared constructors for `RiskLevel`, `RiskAttribution` and
   `Diagnostic`, which the event-loss library builds today outside the declared interface.

## What we would like from you

1. Is B with C's list the right split, or would you rather have any of this inside CRC (A or E)?
2. Which of the four additions would you consider, and in what form?
3. Should the libraries live near CRC or apart, and is D's release discipline wanted?
4. For event loss, where your own implementation exists: would a comparison of conventions be useful?
   `event-loss.md`, section 7, lists nine neutral questions (quantile convention, occurrence or
   aggregate, how a tail is split) that would let you place your design against this one without
   showing it.

We would suggest a 45-minute call in which the worked examples are run live.

## The documents

- `placement-alternatives.md`: the alternatives above in full, property by property, with the code
  that was run.
- `composite-assets.md`: the composite-asset design as a library on CRC: problem, alternatives, decisions, interface,
  comparison with other systems (open frameworks, the Hazus earthquake model, commercial facility
  models), and the design changes that further research suggests (section 6.2).
- `event-loss.md`: the event-loss design, with its worked example, Oasis LMF cross-check and the
  questions for comparison. It already follows alternative B.
- `background-composite-assets.md` and `background-event-loss.md`: the paths that other open-source
  and commercial frameworks, models and standards have taken, with sources. They are background for the
  design, compiled from AI-generated research (deep-research reports and research notes), web-sourced
  and unverified except where marked.

All are drafts. The comparisons with other frameworks are read from their documentation and source
and are marked as unverified where they have not been checked against running code.
