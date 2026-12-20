# Illustrating an article with the story's maps

Use this when the owner gives a finished text (an article, an op-ed, a speech) and asks for it to be shown with
relevant maps, rather than for a story written from the data. The first one is
`site/mozambique/story/article/` (20 Dec 2026); copy it.

## What the reader gets

One screen: the article in paragraph cards on the left, one map on the right. Picking a paragraph (click, or the
up and down keys) sets the map to the view that illustrates it. Under the picked paragraph, **On the map** says in
one or two sentences what the map shows and gives the study's figure for it. The article's headings are the parts
of the page, stepped sideways like the story's chapters.

## Two kinds of words, never mixed

| | Whose | Rule |
|---|---|---|
| `<p class="art">` | The article's author | Verbatim. Do not edit, tidy or "fix" it. Anything the owner asks to leave out (a name, a biography) is left out and marked in an HTML comment at that place. Its statements are **not** checked against the ledger, and the cover says so. |
| `<div class="on-map">` | The study | Only what the map shows. Every figure is a `data-n` or `data-v` span filled from the project's data files; no number is typed and no outside fact is added. If the map shows something narrower than the paragraph claims, say what the map shows ("a count of who lives there, not of the people affected in 2026"). |

A note never confirms the article. Where a paragraph makes a claim the data cannot show (a projection, a cost, a
history), pick the nearest honest view and let the note say what is and is not on the map.

## Steps

1. **Read the article and list its claims by paragraph.** Mark each as a place, a hazard, people, land or farming,
   a check of a model, a method, or none of these.
2. **Match each paragraph to a view** from the table below. Prefer a view that shows the paragraph's subject at its
   own scale (a town named in the text: zoom to it). Do not repeat one view more than twice; a paragraph with no
   subject on the map takes the calmest view of the place it is about.
3. **Write the text file** (`article-text.html`): one `<section class="chapter" data-chapter data-title>` per part of
   the article, with `<h2 class="sec">` for the article's heading; one `<article class="item para" id data-place
   data-layer data-rp>` per paragraph, holding `<p class="art">` and `<div class="on-map">` with a
   `<p class="label">On the map</p>`, the note, and `<ul class="key" data-key="...">`.
4. **Make the page** by copying `article/index.html`: `<body data-base="../" data-text="article/article-text.html"
   data-unit="Part">` and the story's scripts. Add the page to `PROJECTS` in `site/shared/site-header.js`.
5. **Tell the owner** which sentences of the article disagree with, or are not covered by, the project's checked
   sources. Do not change them.
6. **Check:** copy `tools/smoke-mozambique-article.mjs` (every paragraph has a view, the map shows exactly that
   view's layers, the notes type no number, names the owner left out are absent), and look at the screenshots.

## Views (Mozambique story engine, `story.js`)

`data-place`: `country`, `chokwe`, `places` (the three places together), `hotspot-1` to `hotspot-3`.
`data-rp`: `min`, `default`, `max`, `sat` (the period of the satellite check).

| `data-layer` | Shows | Figures to quote | `data-key` |
|---|---|---|---|
| `project` | The country, Chókwè circled | `chokwe.name` | `chokwe` |
| `project-extent` | Faint flood extent, Chókwè circled | `land:<rp>` | `extent chokwe` |
| `depth` | Flood depth, whole country, by period | `land:<rp>`, `rp:<rp>` | `depth` |
| `depth-chokwe` (place `chokwe`) | Flood depth at 90 m in the Chókwè box, by period | `chokweland:<rp>` | `depth` |
| `population` | People per km², 1 km | `population` | `population` |
| `people` | Flood extent over the population map | `people:<rp>` | `extent population` |
| `provinces` | Provinces shaded by people on flooded land | `provinces.*` | `provinces` |
| `places` (place `places`) | The three places, circled | `hot.list`, `hot.period` | `extent population places` |
| `hotspot` (`data-hot` 1 to 3 or `chokwe`) | A place at 90 m: people and depth | `hot.<n>.*`, `chokwe.people`, `chokwe.cropland` | the `hot.key` markup |
| `observed` (place `chokwe`) | Water the satellite saw in 2026 | `e26.day`, `e26.km2` | `observed` |
| `crop` | Cropland on flooded land, 20 km squares | `crop` | `extent crop` |
| `screen`, `screen-chokwe` | Rice screen, country or Chókwè | `rice.*`, `rc.*` | `extent rice`, `rice-chokwe` |
| `screen-observed` (place `chokwe`) | Rice screen under the 2026 water | `rc.*` | `rice-chokwe observed` |
| `satellite` (place `chokwe`, rp `sat`) | Model against the satellite outline | `sat.*`, `#sat-tiles` | `satellite` |

A new view is one entry in `SHOW` and one in `CHIP` in `story.js`; a new figure is one line in `values()` or in the
`data-n` kinds of `story-text.js`. Areas can be said by comparison with `<span data-area="which:unit">`.
