---
name: scrolly-data-story
description: Builds a scroll-driven data story (scrollytelling) on any static site from what a project's own pipeline built (data files, records, reports), plus outside context taken only from a checked research ledger. The skill itself does no research. Use for a data story, interactive article or blog, a scrolling map story, or turning analysis results or a dashboard into a story.
---

# Scrolly data story

A data story is one long page: a pinned **stage** (a live map or a chart) with **step cards** that scroll over it.
Each step sets the stage from data. This skill takes a story from brief to shipped page, on any static site, with
no framework and no build step.

It adapts the method of [StanAlt/interactivedatastory](https://github.com/StanAlt/interactivedatastory) (MIT; see
`LICENSE-interactivedatastory`). That skill researches a topic and builds a React feature for one site. This one
takes its **numbers only from the user's own pipeline** and does no research itself. It ships a framework-free engine in
`assets/scrolly/`.

Two rules run through every phase:

1. **No typed numbers.** Every figure on the page is read from a data file the pipeline writes (JSON). The page
   only formats it. A number that is missing shows `[P]`, never a guess.
2. **No research here; context only from a checked ledger.** Every statement comes from the project's own
   outputs (a data file, a record, a report) or from an entry of the story's context ledger (`sources.json`,
   format in `references/context-ledger.md`). Ledger entries come from a research report that was run elsewhere,
   for example by Claude Research, and checked at the source. This skill never searches for them. A sentence that
   needs a fact with no checked entry is cut or rewritten, or the fact becomes a question for the next research
   prompt. It never becomes a stand-in or a guess on the public page.

## Phase 1 · Brief

Write down, before anything else:

- **The question** the story answers, in one sentence. It becomes the title card.
- **Reader:** general public, specialists or decision-makers. This sets the copy and how much method is shown.
- **The data files** the page will read and who writes them. List every figure the story needs and the field it
  comes from. A figure with no field becomes a request to the pipeline owner, not a number in the page.
- **5 to 7 chapters,** each with one thing the reader sees or does on the stage. Use a different interaction per
  chapter, such as scrubbing a parameter, flying to a place, a clickable chart or a before-and-after.
- **Every step changes what the stage shows,** not only where it looks: a new layer, a new parameter value, an
  outline, a different quantity. Write the stage state of each step in a table (step, layer, parameter, view) before
  writing copy. Two steps in a row with the same layer are a fault: merge them, or move the second into a plain
  figure. A map that only zooms in and out between the same picture tells the reader nothing new.
- **Inventory what the pipeline already has** that the stage could show (each layer, table and record, and its
  caveat) before choosing chapters. The best chapters often show outputs that exist but were never drawn.
- **The stage:** a map when position matters (`assets/scrolly/maplibre-stage.js`). Otherwise use a chart, or a
  normal static figure. A story does not need a scrolling stage for every chapter.
- **The close:** where the reader goes next, such as an explorer page, a method page or a contact.

When the request is vague, propose the brief and ask once before building. A story is costly to redo.

## Phase 2 · Numbers

- **Computed numbers.** Read the data files and note each field, its unit, and what it does and does not count,
  such as a total that includes permanent water. A figure that misleads a general reader, like a total that mixes
  categories, goes back to the pipeline as a request for the right field. The page never does the arithmetic.
- **Context** comes from the project's own documents (requirements, reports, data cards) and from the context
  ledger. Each sentence names its ledger ids in the markup (`data-src="R2 A1"`), and the page lists the ledger's
  sources. If the story needs a fact the ledger does not have, write the question down for the user's next
  research prompt; do not search for it here.

## Phase 3 · Narrative and copy

Read `references/copy-rules.md`: the copy teaches rather than performs, and headings state the finding plainly. Every chapter
has the same parts: a kicker naming the kind of evidence, a heading stating the finding, two or three short
paragraphs, a **figure caption** (definitions, period, what the figure does not show, "Source:") and a **"Try
this"** line telling the reader what to do on the stage.

Run `node scripts/check-copy.mjs <page files>`. A project can add or drop words with `copy-rules.json` in the
folder it runs from (`{"banned": [...], "allow": [...]}`). Fix every error.

## Phase 4 · Stage and visual design

Read `references/scrollytelling.md`. Key rules:

- The stage reads the active step's data and nothing else. Scrolling up lands on the same picture as scrolling down.
- On wide screens the cards sit in a column on the left, and the stage frames its subject in the space to their
  right. On phones the stage stays pinned and the cards rise over its lower part. Keep the subject in the top half,
  and keep every card under 75% of the screen height. Split a long card over two steps.
- Each colour means one thing for the whole story. Write the legend before drawing.
- The title card shows real data. An animation through real values plays on its own, stops for good on the first
  input and pauses off-screen. Under reduced motion it steps instantly and shows a Pause button.
- Every chart has a "Read the chart values" table. Chart labels are at least 13 px; key numbers 28 to 58 px.
- The honesty rules in `references/scrollytelling.md` §5 apply to every caption.

## Phase 5 · Build

1. Copy `assets/scrolly/` into the site (for example `shared/scrolly/`). It has no dependencies. Keep it unedited
   so it can be updated. Theme it with the `--scrolly-*` CSS variables only.
2. Start the page from `assets/story-template.html`. It has the markup, the `data-n` pattern for numbers, `[P]`
   handling and the progress bar.
3. Put each figure in a `<span data-n="field:which">` and fill it from the data file in one function. The only
   computing the page does is formatting, bar heights and dates.
4. Steps carry their state as data attributes (`data-rp`, `data-view` and so on). `onStep` reads them and sets the
   stage. Give the map `scrollZoom: false` and `cooperativeGestures: true` so the page scrolls normally.
5. If the site has a header with page links, register the story there, and link the story and any explorer page
   to each other.
6. A social image (1200 × 630, `og:image`) generated from the title card's data image and the headline figure is
   worth adding when the page will be shared.

If the site uses a framework, keep the same structure: the engine is plain DOM and works inside a component's
mount effect.

## Phase 6 · Test and QA

1. Serve the site and run `node scripts/qa-scrolly.mjs <out dir> <url> --figures "<chart selectors>"`. It needs
   Node 22 or later and a local Chrome (set `CHROME` if it is not at the macOS default), and no npm install. It
   steps through every step at 1440×1000, 390×844 and 320×780, screenshots each one, and fails on sideways scroll,
   console errors, or a card that does not fit. `QA_IGNORE=host1,host2` skips console errors from hosts blocked in
   a sandbox.
2. **Read every screenshot.** The checks do not see a hidden subject, a clipped label or an unreadable colour.
3. Probe states, not only pixels. After each interaction, assert the property that carries the meaning, such as
   the right layer being visible or a status outline surviving selection.
4. If the project has its own smoke tests, add the story's checks there too: every `data-n` filled, steps
   activate in order, the stage matches each step.

## Phase 6b · Illustrated version (optional)

A plain article with the same words, for readers who do not scroll a map (email, print, slow phones, screen readers):

1. Keep the words in one file the page renders at load (for example `story-text.html`: one `.scrolly-step` per step,
   numbers as `data-n` or named values, context sentences in `data-src` spans) and fill it with one shared script.
   Both versions render it, so they cannot drift apart.
2. Give the story a mode that hides the cards, the chip and the controls (for example `?still=1`).
3. Capture with `node scripts/capture-stills.mjs <config.json>`. Keep the pictures few and calm: at most one per
   chapter, the one that carries the chapter's point; other steps are text only. Each still shows only the layer its
   sentence talks about, framed close, with no chip, buttons or zoom controls and a reduced basemap; the config's
   `stills` list gives each one its options, which a page hook applies (`apply`). A first version with a still per
   step and three clips read as too many busy maps. A clip (H.264 MP4, no audio, with a poster; played muted, looped
   and inline, paused under reduced motion, with a Pause button) only where it reads better than a still. Keep the
   media small (well under 1 MB) and commit it. Look at every still.
4. Link the two versions to each other.

## Phase 7 · Ship

Work on a branch. Merge the main branch in, run all checks again, push the branch, open a PR, and **merge only
when the user approves**. After the merge, run the QA against the live URL. Tell the user what was verified, what
could not be (a blocked CDN, a map that did not load in a sandbox), and what is still `[P]`.

## Delivery summary

- The page URL(s), the branch or PR, and the merge status.
- Figures shown, each with its data field. Requests made to the pipeline owner.
- `[P]` markers still visible, and the pipeline request that would close each one.
- QA results per width, and anything checked only by reading screenshots.

## Files

| File | Use |
|---|---|
| `assets/scrolly/scrolly.js`, `scrolly.css` | The engine: sticky stage, steps, active-step callback, phone layout |
| `assets/scrolly/maplibre-stage.js` | Map stage adapter: bounds or center and zoom, layer visibility, per step |
| `assets/story-template.html` | Starter page: markup, `data-n` filling, `[P]`, progress bar, a map stage |
| `references/scrollytelling.md` | Stage forms, layout, phone rules, honesty rules, QA traps |
| `references/context-ledger.md` | Format of the context ledger (`sources.json`) and the rule for using an entry |
| `references/copy-rules.md` | Voice, banned words and frames, chapter text structure |
| `references/illustrate-article.md` | A finished article shown with the story's maps: paragraph cards, a map view per paragraph, "On the map" notes from the data |
| `scripts/check-copy.mjs` | Copy linter (from interactivedatastory, plus project word lists) |
| `scripts/qa-scrolly.mjs` | Scroll QA at three widths over Chrome's DevTools protocol, with the card-fit check |
| `scripts/capture-stills.mjs` | Stills (one per step) and short MP4 clips of the stage, for an illustrated version; CDP and ffmpeg, config in JSON |
