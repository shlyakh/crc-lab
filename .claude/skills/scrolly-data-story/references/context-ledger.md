# Context ledger

Outside context for a story (history, places, background figures) is kept in one JSON file beside the page,
`sources.json`. It is an array with one object per fact. The entries come from a research report run outside this
skill, for example by Claude Research, and each is checked at its source before it is entered. This skill does not
search.

```json
{"id": "A1", "claim": "the fact in plain words", "value": "699", "unit": "deaths",
 "denominator": "national, Feb-Mar 2000 floods", "title": "...", "publisher": "...", "url": "...",
 "published": "2000", "read_on": "2026-12-17", "via": "fetch",
 "checked": "S", "checked_in": "docs/research/<topic>-checked.md#A1", "notes": "..."}
```

- `via`: `fetch` if the page was read in full; `search snippet` if only a search result was read.
- `checked`: `S` (read at the primary source, quote in the checked note), `L` (lead only), or `contradicted`.
  Only `S` entries may carry a sentence on the public page.
- Keep the denominator with every number: national or one district; deaths, affected or displaced; paddy or milled.
- Where sources disagree, keep both entries and say in `notes` which is better sourced. The page uses that one.
- In the page, each context sentence carries its ids: `<span data-src="A1 A2">...</span>`. A smoke test checks
  that every id exists in `sources.json` and is checked `S`.
