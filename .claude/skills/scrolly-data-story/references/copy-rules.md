# Copy rules

Adapted from interactivedatastory `references/copy-rules.md` (MIT), with the site-specific parts removed.
Enforced in part by `scripts/check-copy.mjs`.

Voice: educational, specific, sourced. Every sentence should teach the reader something. Nothing is there for
drama, personality or suspense.

## Banned

- **Words:** quietly, honest, honestly, the truth is, the reality is, make no mistake, let's be clear, here's <!-- copy-ok -->
  the thing, game-changing, transformative, incredibly, remarkably, and "actually" more than once in the story. <!-- copy-ok -->
  A project adds its own words in `copy-rules.json`. <!-- copy-ok -->
- **Frames:** "It's not X, it's Y"; "This isn't about X"; "X? No. Y."; rhetorical set-ups; "Let that sink in". <!-- copy-ok -->
- **Em dashes** in prose. Use a period, comma or colon. A middle dot `·` is fine in UI labels and source lists.
- **Staccato:** three or more sentences in a row under eight words.
- **Characterisations** of people, and mechanisms or motives no source states.
- **Arithmetic the page does not show.** A "fifty times rarer" or "a third more" in copy is a computed number, so
  it comes from the data file or it is cut.

## Chapter text

- **Kicker:** chapter number and the kind of evidence ("Chapter 3 · How often, how much").
- **Heading:** a plain statement of the finding ("A rarer flood reaches more land, but less than you might
  expect"). No wordplay.
- **Two or three short paragraphs:** what the data is, what it shows, and its limit.
- **Figure caption:** definitions, period, denominator, and what the figure does not show, then `Source:`.
- **"Try this":** one concrete instruction for the stage ("Click the 500 bar and watch the delta fill").

## Placeholders

- `[P]` for a figure the pipeline has not written yet.
- No placeholder for outside context: a fact with no checked entry in the context ledger (`references/context-ledger.md`) is left out, not stood in for.

## Final pass

```bash
node scripts/check-copy.mjs story/index.html story/story.js
```

Matches inside a cited source title are allowed: add `copy-ok` in a comment on that line.
