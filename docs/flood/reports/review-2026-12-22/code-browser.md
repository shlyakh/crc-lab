# Mozambique Floods: code review of the browser code and the page tooling

Repository `crc-lab`, branch `main`, commit `ab736bc6`. Read-only review. Scripts used are in
`/private/tmp/claude-501/s/210313160402/scratchpad/review/js/` (`pngscan.py`, `obsalpha.py`, `fwd.mjs`, `evtest.mjs`).

Confidence labels: **confirmed** = shown by running a snippet; **read** = read carefully, the path traced by hand;
**suspicion** = plausible, not demonstrated.

What was checked and found sound (so it need not be re-checked):

- Every data PNG (66 files) is a palette PNG with alpha 0 or 255 only (except `observed_2026.png`, see L14), no gAMA/iCCP
  chunk, and every opaque colour is exactly a tokens.css token (`pngscan.py`). The in-browser exact-colour repaint therefore
  matches every pixel today, and every painted token (`--c0..4`, `--people-0..4`, `--crop-0..3`, `--sea-1..5`, `--obs`,
  `--mute`→`--sea`, `--pale-*`) is defined in both themes in design.css.
- Legends vs drawn colours for depth, water, extent, population, 20 km grids, rice, satellite, close-ups, sea dots, provinces:
  each legend reads the same token list the layer is painted with (layers.json / meta.json legends), so they cannot drift
  apart — except the case in H1.
- `decades_cells.json` matches what the Explorer assumes: return periods equal the toolbar's, `joins` codes (`a`, `x`, `0`,
  `-`, digits) never reach `Number()` in a path that needs a digit (82,047 cases checked in `fwd.mjs`: no NaN, no join later
  than the current climate).
- Address parameters are all validated in `loadHash` (mozambique.js:1178-1193); nothing from the address reaches innerHTML.
- HTML built from JSON is escaped almost everywhere (one small exception, L7).
- The committed report is current with the last story commit (18799101: same commit for `report/index.html` and the story
  files; chapter lists identical).

---

## High

### H1. Explorer, "where 1 m or deeper spreads": the key's swatch for "deeper in an earlier climate" is not the colour drawn
- **Where**: site/mozambique/mozambique.js:259 (`rows.push([sw("--mute"), \`${m} m or deeper in an earlier climate, …`) against
  :191 (`w === "left" ? css("--mute")`), through `drawn()` at :56 (`token === "--mute" ? "--sea" : token`).
- **Severity** high (the reader is shown a wrong key). **Confidence** read.
- **Scenario**: switch on "River flood depth, future climate", Colour by → "where 1 m or deeper spreads", move Period to
  2100. Cells that were ≥1 m in an earlier climate but not now are drawn in `--mute` (Classic #526a77 slate grey; Crazy
  #8fa0c4), while the key shows that row in `--sea` (Classic #62b6e7 sky blue; Crazy #001b4d navy), because `sw()` maps
  every `--mute` swatch to the sea colour (a rule meant for permanent water). No key row matches the grey cells.
- **Why tests miss it**: smoke-mozambique-future.mjs:88 takes the "left" colour from `MozDesign.css('--mute')`, i.e. from the
  map, never from the key; the Explorer's key-versus-drawn check (smoke-mozambique.mjs:53 `LEGEND`) has no future dataset.
- **Fix**: give the swatch its real colour, e.g. `[\`<span class="sw" style="--sw:var(--mute)"></span>\`, …]` at :259 (or a
  dedicated token, `--left`, used in both places). Add `fc-rflood` in spread mode to `LEGEND`.

### H2. Smoke tests: a check whose expression throws passes
- **Where**: tools/smoke-mozambique.mjs:32 (`return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description`);
  tools/smoke-mozambique-story.mjs:22 (`catch (err) { return \`ERROR ${err.message}\` }`); tools/smoke-mozambique-future.mjs:28
  (async throws come back as `{}`).
- **Severity** high for the tooling (checks that cannot fail). **Confidence** confirmed (`evtest.mjs`, the same `ev` against
  headless Chrome): `null.x` → `"TypeError: …"` (truthy); `window.__nothing.map()` → `"TypeError: …"` (truthy); an async
  throw → `{}` (truthy); only a real `false` is falsy.
- **Scenario**: every `check(name, await ev(expr))` that tests truthiness passes when `expr` throws. Examples:
  smoke-mozambique.mjs:340 (`document.querySelector('.tscroll.tall')` missing → `b.scrollWidth` throws → "a wide table scrolls
  inside its own box" passes), :109 and :74 type checks, story smoke's boolean checks (e.g. :96, :100, :328 and the
  `(() => {...})()` layout checks), future smoke's async `ev`s.
- **Fix**: make `ev` throw (or return a unique `Symbol`/`{__error}` and have `check` fail on it). lib-cdp's own `ev`
  already throws; the story smoke wraps it back into a string — drop that wrapper.

### H3. "404" in the ignore list hides missing data files in every Mozambique smoke test and in the report generator
- **Where**: tools/lib-cdp.mjs:9 (default `ignore = /favicon|openfreemap|404/`), tools/smoke-mozambique.mjs:30,
  smoke-mozambique-story.mjs:20, mozambique-report.mjs:50 (`…|404/`). smoke-mozambique-future.mjs:22-26 listens only to
  `Runtime.exceptionThrown` (no console errors, no network errors at all).
- **Severity** high (tooling; the published report can carry a wrong figure). **Confidence** read.
- **Scenario**: `data/country_rp200.png` (or `decades_cells.json`, `coastal_country_rp25.png`) is missing or renamed. Chrome
  logs "Failed to load resource: … 404"; the regex drops it. The page draws an empty layer under its key; the story's
  `pump()` marks the layer loaded with the blank picture (story.js:299-301); `mozambique-report.mjs` captures that figure —
  its blank test (`sd < 4 || colours < 12`, :110) passes because the relief base map is never flat — and publishes it.
  For `decades_cells.json` the story only writes "The cells of this chapter did not load." into `#stage-msg` (story.js:514),
  which capture mode hides (mozambique-report.mjs:64), so the report's "By decade" figures are maps without cells.
- **Fix**: ignore by host, not by status: `/favicon|openfreemap\.org|elevation-tiles-prod|eox\.at/` tested against the URL
  only; in the report generator also fail when `#stage-msg` is non-empty and check that each figure's `state.visible`
  layers have a source loaded (`__mozambiqueStory.shownFile(id)` set for rasters).

---

## Medium

### M1. Explorer, Here: a point outside Mozambique says "dry" for every return period
- **Where**: mozambique.js:808 (`inCountry = inBox(L.views.country.bounds)`), :805 (`return k ? esc(k.label) : "dry"`).
- **Severity** medium (wrong statement). **Confidence** read (country bounds [30.21, −26.88, 40.84, −10.47]).
- **Scenario**: click Malawi (33.8, −13.5), Zimbabwe (31, −19) or the Mozambique Channel (39, −20). The point is in the
  bounding box, the clipped depth image is transparent there, and Here prints a table "dry" for 10…500 years, then "No
  figures for this square: under … people … or outside the country".
- **Fix**: `inCountry = provinceAt(lng, lat) != null` (PROV is loaded), and print "Outside Mozambique: no flood map here".

### M2. Explorer, Here: an earlier click can overwrite the panel of a later one
- **Where**: mozambique.js:842 (`if (state.tab === "here" && $("here-body")) { $("here-body").innerHTML = body + …`).
- **Severity** medium (the panel describes the first point, with its coordinates, while the square outlined on the map and
  `at=` in the address are the second). **Confidence** read.
- **Scenario**: click inside the Chókwè box (needs 7 extra 90 m images, slow on first use), then at once click elsewhere (all
  images already loading/cached). The second `here()` finishes first, the first finishes later and replaces it. The grid
  square outlined on the map (`grid-pick`, :797) and `at=` in the address are the second point's. Same with `update()`
  re-running `here()` on every period change (:1195).
- **Fix**: at the top of `here()` take `const at = state.at;` and before writing check `if (state.at !== at) return;`.

### M3. Story: rapid period changes can leave the previous period's image under the new key
- **Where**: story.js:285 (`setImage` writes whatever resolves, no check that the file is still wanted) called from :698
  on each `paint()`.
- **Severity** medium (wrong period's data under the right label). **Confidence** read.
- **Scenario**: in "Who is exposed", click the 10-year bar then the 500-year bar quickly. Both repaints run; if the 10-year
  one resolves last, the map shows the 10-year extent while the key and bars say 500 years, and `shownFile` records the
  10-year file, so nothing corrects it until the next paint.
- **Fix**: in `setImage`, after `await repaint(...)`, `if (fileOf(id)[0] !== file) return;`.

### M4. Explorer: a failed or slow repaint keeps the old period's image under the new label, and a failure is never retried
- **Where**: mozambique.js:892-898 (`syncImage`), design.js:44 (`painted.set(key, paintOver(url, colours))` caches the promise,
  including a rejected one).
- **Severity** medium. **Confidence** read.
- **Scenario**: change the toolbar period while offline or on a flaky connection; the depth layer keeps showing the previous
  period, with the new period in the badge, status line and Summary. `syncImage`'s catch clears `asked[id]`, but the next
  `PT.repaint(file)` returns the same rejected promise, so the layer stays stale for the session. No message to the reader.
- **Fix**: in `repaint`, `painted.get(key).catch(() => painted.delete(key))`; in `syncImage` set the source to `BLANK`
  (or opacity 0) when the file changes and show a line in `#map-msg` on failure.

### M5. Explorer: keyboard focus is lost on almost every control
- **Where**: mozambique.js:452 (toggle → `update()`), :1195 (`update()` → `toolbar()`, `catalogue()`, `inspector()` rewrite
  innerHTML), :474 (`rp-seg` rebuilt), :513 (mini bars rebuilt).
- **Severity** medium (accessibility: the page breaks for keyboard users in normal use). **Confidence** read.
- **Scenario**: Tab to "People per km²", press Space: the catalogue is rebuilt and focus falls to `<body>`; the user must Tab
  from the top again. Same for the sea period select, Colour by, the return-period select of the river flood row, a period
  button pressed with Enter, a mini-bar, Sort, a province button. Only the (i) button (:469) and arrow keys on the period
  bar (:478) restore focus.
- **Fix**: remember `document.activeElement`'s `data-act`/`data-key` (or id) before the rewrite and refocus the matching
  element after, in `update()`.

### M6. Explorer, Here: every image read stays in memory as a full-size canvas
- **Where**: mozambique.js:780-789 (`canvases` Map of `loadCanvas` results, never released).
- **Severity** medium (suspicion for the failure; the memory figure is arithmetic). **Confidence** suspicion.
- **Scenario**: one click inside the Chókwè box reads 7 country depth images (1160×1866 ×4 B = 8.7 MB each), 7 Chókwè images
  (1201×1206, 5.8 MB each), water ×2, population, satellite and a sea image: about 110–130 MB of canvas kept for the page's
  life. On iOS Safari the total canvas budget is limited; past it `getContext` returns null and Here fails ("could not be
  read"), and the repainting may fail too.
- **Fix**: cache the decoded `Image` and read one pixel through a shared 1×1 canvas
  (`g.drawImage(img, x, y, 1, 1, 0, 0, 1, 1)`), or keep only `ImageData` of the needed row.

### M7. Release checks do not cover the Future datasets, and the brief names a test that does not exist
- **Where**: justfile:404-414 (`mozambique-checks` runs check-copy, smoke-mozambique, -story, -report; not
  smoke-mozambique-future.mjs); docs/briefs/status-2026-12-21-mozambique-ui.md §7 names `tools/smoke-mozambique-forward.mjs`
  (no such file). smoke-mozambique-future.mjs ignores console errors (:25) and has no key-versus-drawn check (H1).
- **Severity** medium. **Confidence** read.
- **Fix**: add `node tools/smoke-mozambique-future.mjs "{{out}}/smoke-future" "${root}mozambique/" || fail=1`; collect
  `Runtime.consoleAPICalled`/`Log.entryAdded` errors there; fix the brief. (Also justfile:421 carries the Solar recipe's
  comment above the Mozambique one, and :396 says "both smoke tests" where there are three.)

### M8. The report can be stale or incomplete without any check failing
- **Where**: tools/smoke-mozambique-report.mjs:43-48 (compares chapter ids and h2 headlines only); mozambique-report.mjs:91-92
  and :30 (`TMP` = `site/mozambique/report.tmp-<pid>` is left behind on any `fail()`); :31-33 vs :55 (data read from the
  working tree, story read from `--url`).
- **Severity** medium. **Confidence** read.
- **Scenario**: (a) a lede, a key, a table or a figure in the story changes (e.g. `coastal.json` or `story_future.json`
  regenerated) without a headline changing; the report keeps the old words and maps, and `mozambique-checks` passes.
  (b) A run fails at "the map did not settle" → a partial `site/mozambique/report.tmp-1234/` stays inside `site/`, ready to be
  committed and published. (c) `--url` pointed at the live site builds chapters from the live data and the annex from the
  local files.
- **Fix**: (a) in the report smoke, compare each chapter's normalised text (minus figure captions) with the live story's
  filled DOM, or store a hash of the story's filled text + data files in the report and compare. (b) Register
  `process.on("exit", () => rmSync(TMP, …))` until the swap. (c) Fetch meta.json/layers.json from `ROOT`.

### M9. One outside host takes the whole map down
- **Where**: mozambique.js:917-923 (`style: STYLE`, wait for `load` up to 15 s, else "The map could not be loaded");
  story.js:414, :422-423 (`fetch(STYLE)`; `if (!style) return false`); story.js:331-332 (Google Fonts TTF files at a
  versioned path, `…/sourcesans3/v20/…ttf`, used by the map's labels via `font-faces`).
- **Severity** medium. **Confidence** read (behaviour); suspicion (that the v20 URLs will rotate).
- **Scenario**: tiles.openfreemap.org is down or blocked (corporate proxy): both pages show no map at all, although every data
  image and GeoJSON is self-hosted. If Google retires the v20 file paths, the story's map labels go missing.
  Other dependencies: maplibre-gl 6.16.0 from cdn.jsdelivr.net by dynamic `import()` (no integrity check possible; a CDN
  outage = no map), fonts.googleapis.com (CSS @import in design.css and tokens.css), Mapzen terrain on S3 (relief only),
  EOX tiles (satellite basemap only).
- **Fix**: on style failure fall back to a minimal inline style (`{version: 8, sources: {}, layers: [{id: "background", …}]}`
  plus a glyphs URL or local `font-faces`) so the data layers still draw; vendor maplibre-gl into `site/shared/vendor/` or
  pin it with a checked hash; take the font files from the CSS API or vendor them.

### M10. "Where 1 m or deeper spreads" means two different things on the two pages
- **Where**: story.js:198-199 (colours a cell by its first-join code for every climate up to the chosen one; codes `a`/`x`
  always `--c1`) versus mozambique.js:175-178 (`fSpread`: by the cell's class now; a cell no longer ≥1 m is "left",
  `--mute`). Also mozambique.js:172 (`fDeep = class ≥ 2`, i.e. ≥ `breaks[0]`) assumes `breaks[0] === footprint_m`, which the
  guard at :239 does not check (it checks breaks and cells, not the footprint).
- **Severity** medium (same title and same return period/climate, different maps). **Confidence** read.
- **Scenario**: once in 100 years, climate of 2070: a cell that reached 1 m in 2040 and is under 1 m in 2070 is orange
  ("first at 1 m by 2040") in the Story and grey ("1 m or deeper in an earlier climate") in the Explorer; a cell coded `x`
  (≥1 m in 2025, not in 2100) is blue ("1 m or deeper in 2025") in the Story at every climate. Each page agrees with its own
  key, but readers moving between them (the Story links to the Explorer) see different maps. If the generator's breaks
  change (e.g. 0.5 m first), the Explorer's "spread" counts silently use 0.5 m while the key says 1 m.
- **Fix**: decide one definition; put the per-cell "state at climate k" in the generator (or one shared function in
  design.js / story-text.js used by both pages); in the Explorer derive the deep class from
  `breaks.indexOf(footprint_m) + 2` and add `D.footprint_m === rv.breaks[0]` (or that index ≥ 0) to the guard.

### M11. Explorer: when the 20 km grid files fail, the page states wrong figures instead of saying so
- **Where**: mozambique.js:142 (`catch (e) { GRID = null; }`), :582 (`int(GRID ? GRID.cells.size : 0)` → "0 … squares in the
  grid files"), :835 (Here: "under N people and M ha … or outside the country").
- **Severity** medium-low. **Confidence** read.
- **Scenario**: one of the seven people files or `crop_in_flood_cells_rp100.geojson` fails; the Summary says the grid has 0
  squares, and every square in Here is "under the minimum". The province outlines (same `Promise.all`) are lost as well, so
  the country mask, province names and "Province:" in Here disappear silently.
- **Fix**: load provinces apart from the grid files; when `GRID` is null, say "The 20 km grid files did not load" in the
  Summary and Here instead of a count.

### M12. Explorer: top-level data access is outside any try; a missing field leaves "Loading…" forever
- **Where**: mozambique.js:78-110 (e.g. `M.story.rice_screen.check`, `L.views.chokwe.title`, `H.parameters.period`,
  `M.how_computed.split(...)` at :126), :128-132 `layer("provinces").file`.
- **Severity** medium-low (check_site guards the generator). **Confidence** read.
- **Scenario**: meta.json written by an older or newer generator without one key → uncaught TypeError, catalogue stuck on
  "Loading…", `data-ready` never set, no message. The story has the same shape (story-text.js `values()`).
- **Fix**: wrap the start in a try and set `data-error` with the message, as the fetch failure path does (:65-68).

---

## Low

- **L1. Calculations done in the browser, twice.** The share "of the land the sea floods is also flooded by rivers" is
  computed in story-text.js:114 and again in mozambique.js:634 (same formula today; both declared in the file comments);
  the Beira ratio (mozambique.js:652, story-text.js:118), the decade growth (story-text.js:158), `cells_higher / cells`
  (story-text.js:136), the province lead share (story-text.js:110). Fix: have `m15a_coastal` / `story_future` /
  `forward_country` write these as fields so the pages only format them.
- **L2. Placeholder loss without its label.** mozambique.js:188 `fwhat` for `loss` ("of a building's value lost in an average
  year") is used in the map tooltip (:305) and as the Here heading (:348) with no "placeholder book" / [P]; the catalogue
  name and the about box carry it. Fix: append " (placeholder book [P])" in `fwhat` for `loss`.
- **L3. Names from before the rename.** story/index.html:6 `<title>Where the Rivers Reach the Sea: Mozambique River Floods`;
  index.html:7 meta description "the Mozambique river flood study" (and it omits the sea and future groups);
  mozambique-report.mjs:241-242 title "Mozambique river floods (draft report)" and description "Mozambique river flood
  story"; mozambique-report.mjs:26 PDF name `mozambique-river-flood-report.pdf`; :198 "the Explorer" (not "Risk Explorer");
  meta.json still carries `reference_area` (the Netherlands), unused since the US-only decision. Many code comments still say
  "Mozambique river flood" (not reader-facing).
- **L4. Crazy theme words.** story-text.html:271 "Where both flood, violet is drawn over the blue" has no `data-colour`; in
  the Crazy map the sea is gold. Fix: wrap "violet" in `<span data-colour="sea">`.
- **L5. Test coverage of the colours.** The story smoke's key-versus-drawn check runs in Classic only; the Explorer's
  `LEGEND` (smoke-mozambique.mjs:53) omits rice90, provfill, the three Beira maps and all future datasets (which is how H1
  slipped); `drawnColours` only counts pixels with alpha > 200 (mozambique.js:1216, story.js:883), so the observed-water
  image (alpha 69) is never compared.
- **L6. Number formatting.** mozambique.js:617 hard-codes "+" before `paired_csi_difference.value` ("+-0.05" if it turns
  negative); :715-716 Future-tab tiles print `1 in ${median}` without the `shift_low`/`shift_high` clamp the table beside
  them applies (:711), so "1 in 2" vs "2 or less" can disagree (coastal flood's median is 2 today, though it has no tile).
- **L7. One unescaped value.** story.js:158 inserts `p[k].label` (decade labels from decades_cells.json) into innerHTML
  unescaped (`climate of ${p[k].label}`). Own data, so no real risk; fix with `esc()`.
- **L8. Performance.** mozambique.js:870 calls `classOf` per wet pixel, and `classOf` (:792-793) calls `getComputedStyle` +
  `hex()` for each class each time: tens of thousands of style reads per sea period. The story precomputes the tokens
  (story.js:311). Fix: compute the class colours once. Loading the Future group fetches ~10 MB (country.json 5.1 MB,
  decades_cells.json 3.5 MB, country_loss.json 1.25 MB); the story fetches decades_cells.json (3.5 MB) on every visit.
- **L9. Dead outputs.** `data/story_hero_country_rp*.png` (7 files) and `data/social_story.png` are written and listed in
  meta.json but read by no page; tokens.css keeps `--c1-dark…--c4-dark`, `--hero-bg`, `--water-dark` only for them. The
  Explorer comment at mozambique.js:21 still describes removed population circles.
- **L10. Accessibility, smaller.** Story: the cover rotates maps every 6 s with no pause control (only reduced motion stops
  it, story.js:862-867); after Next the new step is not announced and focus stays on Next (no live region on `#steps`); the
  whole key is announced on every step (`#legend` aria-live, story.js:791). Explorer: the tabs have no `role="tabpanel"` /
  `aria-controls` and every tab is in the Tab order; a point can only be inspected with a pointer (no keyboard way to open
  Here except `at=` in the address); hover tooltips (:1015-1026) are mouse-only.
- **L11. Hand-kept lists in the tests.** The header's page list `["Story", "Risk Explorer", "Report"]` is in
  smoke-mozambique-story.mjs:81, smoke-mozambique-report.mjs:42 and smoke-mozambique-future.mjs:42; the story smoke hard-codes
  13/12/11 screens (:110 and the blocked-file runs). Fix: read the list from `site/shared/site-header.js` (PROJECTS) and the
  chapter count from story-text.html.
- **L12. Latent picker mismatch.** The river flood row's return-period select calls `setRp` (mozambique.js:456), which ignores
  a value not in the toolbar's periods (:481); today decades_cells.json has exactly the toolbar's periods, but the guard at
  :239 does not require it. If they ever differ, choosing such a period does nothing while the select shows it. Fix: build
  the select from the intersection, or add the condition to the guard.
- **L13. Exact-colour repaint of semi-transparent pixels (suspicion).** observed_2026.png has 822,105 pixels of (11,11,11)
  at alpha 69. The repaint (design.js:52) matches exact RGB after the canvas's premultiply/unpremultiply round trip; by
  arithmetic 11·69/255 → 3 → 3·255/69 → 11, so it matches today, but a different colour/alpha pair would silently not be
  repainted (black water on the black Crazy map). Fix: match on the palette index (decode the PNG palette) or match within a
  tolerance for alpha < 255.
- **L14. Report annex claims more than it has.** mozambique-report.mjs:198 "They are the Explorer's tables, with the same
  columns" — the annex splits the periods table in two and has no 20 km grid, coast or future tables, though the chapters
  include The coast, The future and By decade.
- **L15. Loading flags.** `loadForward` (mozambique.js:217-248) never retries after an error (`FWD_LOADING` stays set);
  story.js:299-301 marks a layer loaded even when its repaint failed, so non-period layers stay blank for the session.

---

## Structure map (for the mind map)

### Pages and files
- **Risk Explorer** `site/mozambique/index.html` — shell: header (+ Classic/Crazy switch), toolbar (period stepper and
  segment, Go to, basemap, Reset view, Copy link, Datasets/Analysis drawers), catalogue (left), map (middle), inspector
  (right). Loads `design.js`, `story/story-text.js` (for `sizeOf` and `DECADE_JOIN_TOKENS`), `mozambique.js`.
  - `mozambique.js` (one IIFE): data load (:62-142), grid and province helpers (:100-149), Future climate (:151-359:
    `loadForward`, colouring `fColour`, keys `fKey`, controls `fControls`, `fHere`, `fGrid`, `fShiftChart`), catalogue `DS`
    list (:369-406), toolbar (:473-498), inspector tabs `SEC` (:569-739: summary, here, provinces, places, check, coast,
    tables, method, future), Here pixel reading (:780-846), map build `makeMap` (:908-1031), `addForward`, `visible`/`paint`
    (:1050-1117), `basemap`/`osm` (:1119-1149), status line, address `saveHash`/`loadHash` (:1160-1193), smoke hooks
    `window.__mozambique` (:1239).
  - `mozambique.css` — the workbench layout and phone/tablet drawers.
- **Story** `site/mozambique/story/index.html` — cover, chapter tabs/slideshow, stage (map, key, Reset, side arrows), panel
  (steps, Back / n of m / Next). Loads `design.js`, `story-text.js`, `story.js`.
  - `story-text.html` — all words; markers `data-v`, `data-n`, `data-h`, `data-href`, `data-if`/`data-if-not`, `data-area`,
    `data-src` (ledger ids), `data-colour` (words that name a colour), and per step `data-place`, `data-layer`, `data-rp`,
    `data-decade`.
  - `story-text.js` — `MozStoryText.load()` fetches the files, `values()`/`coastValues()`/`futureValues()`/`decadesValues()`
    turn them into strings, `fill()` writes words, keys and tables; removes chapters whose file is missing.
  - `story.js` — step levels (See more), map (OpenFreeMap restyled + relief), image queue and repaint, `SHOW` (layer key →
    map layers), `HEAD`/`ROWS` (the key), cover rotation, chapters/keys/swipe, decade picker, capture mode for the report,
    `window.__mozambiqueStory`.
  - `story.css`, `sources.json` (outside-context ledger, entries checked "S"), `areas.json` (US reference areas),
    `preview.png` (social card).
- **Shared**: `design.css` (tokens of both themes on `body`, header on the deep bar, theme switch), `design.js`
  (`MozDesign.theme`, `themeLinks`, `painter` = repaint of tokens.css colours into the theme's, `titleCase`, `countryRings`,
  `addRelief`), `../shared/tokens.css` (the colours the images are written in), `../shared/site-header.js` (PROJECTS: Mozambique
  Floods → Story, Risk Explorer, Report; the project link opens the Story). `site/shared/scrolly/` is **not** used.
- **Forward** `site/mozambique/forward/index.html` — redirect to the Explorer
  `#rp=100&on=water,provlines,chokwe90,fc-rflood&tab=future&fy=2100&map=8.20/-24.6/33.0`; its `data/` stays the trial's.
- **Report** `site/mozambique/report/` — generated by `tools/mozambique-report.mjs` (+ `mozambique-report.css`) from the
  served story (Classic, reduced motion, capture mode) and meta.json/layers.json: `index.html`, `report.css`, `fig/*.jpg`,
  `mozambique-river-flood-report.pdf`.

### Data file → what it feeds
- `data/layers.json` — periods (toolbar, story bars), default period, views (Go to, Reset, Chókwè box), every image layer
  (files per period, bounds, `grid.row_repeats` for Here, legend tokens), sources (about boxes, Method, Sources).
- `data/meta.json` — `story.people.by_period` (Summary tile, Story bars, grid files), `story.provinces` (Provinces tab,
  provfill, Story provinces chapter), `story.hotspots` (Places tab, close-ups, rings, Go to, Story places), `story.cropland`,
  `story.rice_screen` (+ `check`: Check tab, Story fields), `story.events` (Check tab, observed layer name), `satellite`
  (Check tab, satellite layer, Story check), `computed.periods` (Summary, Tables), `exposure` (Summary minis, limits),
  `crc`, `versions`, `parameters`, `computed.how`, `from_record`, `bytes`, `limitations`, `disclaimer`, `reference`
  (smoke test: wet-cell count).
- `data/people_in_flood_cells_rp*.geojson`, `crop_in_flood_cells_rp100.geojson` — 20 km grid datasets, Here's square,
  Tables "grid", Story crop squares.
- `data/provinces.geojson` — outlines, names, province fill, country mask (`countryRings`), `provinceAt`.
- `data/*.png` — `country_rp*` / `country_frame_rp*` / `chokwe_rp*` (depth), `*_water` (permanent water), `extent_country_rp*`,
  `population_country`, `rice_screen_country/chokwe_rp100`, `hotspot_N` (+ `_frame`), `hotspot_chokwe`, `observed_2026`,
  `satellite_outcomes_2216`; `coverage_2026.geojson` (edge of the satellite image).
- `coastal/coastal.json` + `coastal/*.png` — Explorer group "Sea flood (screening)" (sea, sea-beira-aq/d1/d90), Coast tab,
  sea in Here, coast tables; Story chapter "The coast".
- `story/areas.json` — Summary comparison (Explorer), area phrases (Story).
- `forward/data/country.json` — Explorer datasets fc-rflood, fc-rx1day, fc-rx5day, fc-cflood (H3 cells), Future tab shift
  figures; `country_loss.json` — fc-loss, Here province loss, Future tab loss; `loss.json` — Future tab Chókwè loss;
  `story_future.json` — Story chapter "The future" (+ `story_rain_change.png`, `story_rain_shift.png`) and the Future tab's
  limits; `decades.json` — Story chapter "By decade" (heading, chart, table) and the Future tab's decade table;
  `decades_cells.json` — the "By decade" map and, in the Explorer, river flood by toolbar period, "spread" colouring, Here
  grid. `forward.json` — read only by Python.

### Address parameters
- Both pages: `?theme=classic|crazy` (remembered in localStorage `moz-theme`).
- Explorer `#…`: `rp` (10…500), `on` (comma list of dataset keys), `op` (`key:0-100`), `tab` (summary, here, provinces,
  places, check, coast, future, tables, method), `table` (table id), `sea` (sea period), `base` (relief default, streets,
  satellite, plain), `prov` (province), `at` (lng,lat), `fy` (climate year), `fmode` (level, change, shift, spread), `map`
  (zoom/lat/lng).
- Explorer dataset keys: depth, water, extent, chokwe90, population, grid-people, grid-crop, rice, rice90, provfill,
  closeups, satellite, observed, coverage, provlines, provnames, rings, osm-rivers, osm-roads, osm-places, osm-buildings,
  sea, sea-beira-aq, sea-beira-d1, sea-beira-d90, fc-rflood, fc-rx1day, fc-rx5day, fc-cflood, fc-loss.
- Story `#<chapter>`: project, people, flood, exposed, places, fields, coast, check, future, decades, limits, built (none = cover).

### Tooling
- `just mozambique-checks` = check-copy + `smoke-mozambique.mjs` (Explorer) + `smoke-mozambique-story.mjs` +
  `smoke-mozambique-report.mjs`; **not** `smoke-mozambique-future.mjs` (run by hand).
- `just mozambique-report` = `tools/mozambique-report.mjs --url …` (needs `just serve`).
- `tools/lib-cdp.mjs` — Chrome launcher used by the story smoke, the report and the report smoke; the Explorer and future
  smokes carry their own copies.
