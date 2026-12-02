# Design package: composite assets and event loss on Climate Risk Commons

Drafts, December 2026, for the repository owner's review and then for the maintainers of crc-sdk and
crc-framework. The package is meant to be read on its own, without the rest of this repository.

Placement decided on 2 December 2026: both pieces of work are thin libraries built on CRC's released
calls (`crc-assets` and `crc-event-loss`), with a short list of small additions offered to CRC.

## Reading order

| Document | What it is | Words (prose, without code) |
|---|---|---|
| `memo-for-crc.md` | The request for comments: the question, the alternatives, the recommendation, the four small additions, the questions for the CRC team | 1,196 |
| `placement-alternatives.md` | Inside CRC, outside it, or split: the alternatives in full, and what rigour an outside library keeps, with the code that was run | 2,215 |
| `composite-assets.md` | The design of `crc-assets`: an asset made of components with shares, heights and curves of their own | 10,516 |
| `event-loss.md` | The design of `crc-event-loss`: events and years to event-loss and year-loss tables, tail figures and their allocation | 7,973 |
| `background-composite-assets.md` | Background: the paths other frameworks, models and standards take for assets made of components | 9,496 |
| `background-event-loss.md` | Background: the paths other frameworks and published practice take for event-based loss | 8,404 |

The two background documents are compiled from AI-generated research (deep-research reports by Claude
and by Gemini, and research notes written by AI agents in this repository). They are web-sourced and
unverified except where they say a statement was checked against source code. They give the context for
the design; a statement a decision rests on should be checked against its cited source first.

Every figure in the designs is computed by code in this repository or read from a cited source, and
says which. Versions: crc-sdk 1.1.0 and crc-framework 1.1.0.
