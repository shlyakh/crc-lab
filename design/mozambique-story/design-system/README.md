The map is the story. Words, buttons and bars stay quiet so that the only strong colour on the screen is the data.

Every colour, size, gap and time of the page is a token here. A change is made here first and then in the page. The page has no values of its own.

## Who it is for

People who work on climate risk and sustainability at the World Bank, the World Economic Forum and in local government. They are not data scientists. Each screen should be understood in a few seconds.

## Colour

- The ground is one clean blue family. The country is `land`, a very pale blue in soft relief. Round it the `sea` is a clean light blue and `neighbour` land a quieter tone of the same blue. There is no green ground, no grey and no beige.
- The bars at the top and the foot of the cover are `deep`: the site's shared header (every project, the Mozambique pages and the switch between the two maps) and the chapters. The words lie on `panel`, lifted off the map by `shadow`. The map key lies on the map at the upper right on a plate of `panel` with a thin `line` border, so it reads whatever map lies under it.
- One colour has one meaning. River water is blue (`c0` for the land a flood reaches, `c1` to `c4` for its depth). The sea's flood is violet (`sea-1` to `sea-5`), kept apart from the river blue, the people red and the satellite magenta; the fifth class marks depths the study holds not plausible for a storm surge. People are red (`people-0` to `people-4`). Fields are green (`crop-0` to `crop-3`; a square of cropland whose size is the amount is `crop-mark`). Water seen by a satellite is magenta (`obs`). Permanent water is drawn in the colour of the `sea`.
- The map images are written by the generator in the colours of `site/shared/tokens.css`; the story repaints them in the browser in these tokens, and its key uses the same tokens, so the key's colours are the colours drawn. A word in the story that names a colour of the map ("violet", "darker") is set for each map (`data-colour`).
- Change between two climates has a scale of its own (`chg-less-3` to `chg-less-1`, `chg-same`, `chg-more-1` to `chg-more-4`), the same for every variable: a map traces one variable, and more of it is redder. Less is teal, little change is sand, more runs from orange to dark red. It has no blue, which is the water and the sea. It is used for the change in the wettest day, how often today's day comes back, the rise of the loss, and the land deep water reaches later (owner, 24 Dec 2026).
- More is always darker, in every ramp.
- Never put the red and the green ramps on one map. Some colour-blind readers cannot tell them apart.
- `here`, a bright clear blue, marks the chapter the reader is on. Try this lies on a quiet light grey (`tip`, #eceff1; crazy map #222b3e), in `ink-2`, with no rule under it, so it does not pull the eye from the words (Sandy Tayts, 22 Dec 2026). Nothing is yellow.

## Type

- Headings and words are set in different faces, as typography asks. Archivo (600) sets the title, every heading and the cover's figure; Archivo 400 sets the line under the figure, in sentence case. Source Serif 4 tells the story: the paragraphs.
- Title Case for the title, every heading, the chapter names in the tabs and the page title (AP style: short words such as the, of, in, on, at, to, and stay lower case unless first). A chapter's heading is `f-head`, 24 px (crazy map 34 px); on a phone 19 px (crazy map 21 px), nearer the chapter's name in the bar (Sandy Tayts, 22 Dec 2026).
- Source Sans 3 shows the data: tabs, buttons, keys, numbers and every name on the map.
- Text is 15 px and headings are 20 px, on every screen. Notes and keys are 13 px, small print is 12 px.
- The cover is the one place set large, so it reads as a cover and not as a chapter: its title `f-cover` (60 to 112 px with the screen, 60 to 96 px on an upright tablet, line height `lh-cover` 0.98), its figure `f-cover-figure` (34 to 52 px) and the line under the figure `f-cover-lede` (17 to 20 px). On a phone the title is 44 px and the figure 30 px.
- Only headings are bold (600). Key figures stand out by `ink` against `ink-2`, never by weight.
- River and ocean names are italic. Nothing is in capitals.

## The cover

- The words lie on the map itself, with no card: the title in `deep`, the figure in `deep` above its line in `ink`, then See the maps. They are as wide as `cover-w` (380 to 560 px).
- On a wide screen they stand at the left, in the middle of the height, on a veil of `neighbour` that fades out to the right, and the country stands clear to the right. On an upright tablet they lie at the foot, on a veil that rises from the bottom, and the country stands above. On a phone they lie on a `deep` strip under the map, in white.
- It is alive and shows the whole country. The country maps of the story follow one another (river flood depth, people and flooded land, provinces, cropland, people, the three places, the rice screen, the flood's reach, and the sea's flood when the coastal data is there): each stays 6 s and melts into the next in 2 s. The maps of Chókwè and Beira alone wait for their step, so the cover stays light.
- Under See the maps, on a wider screen, one small line says how to read the story. The line above the title, the standfirst and the cover's key in `story-text.html` are kept for the report and not shown.
- Each map has one quiet line of key at the lower right, on the sea: its name and its colours, 12 px, no card. It fades with the map.
- The note that this is not an official map sits on a thin `deep` bar at the foot, in white.
- With reduced motion the cover holds its first map.
- It loads in parts: the first map before the map shows, then one map at a time in the cover's order. The cover moves on only once the next map is there; a step's own pictures go first.

## The map

- The map fills the screen and the whole country fits with space round it. The panel and the key lie on it.
- Each step flies to its own place and shows only the layers that step talks about. The reader can zoom and drag the map (the owner's choice; this differs from the first version of this design, where the map could not be moved); once it is moved, "Reset the map" appears as a third button under + and −, the same size, and returns to the step's view (Sandy Tayts, 22 Dec 2026). The map does not rotate. The farthest it zooms out is the whole of Mozambique beside the panel (Sandy Tayts, 22 Dec 2026).
- When the page opens, See the maps has no focus ring: the keyboard lands on it only when the reader returns to the cover.
- The sea's flood at the whole-country view is drawn as dots, one per wet square of about 1 km, larger than the square so the coast can be seen; from zoom 8 the squares themselves.
- A layer fades in 0.4 s and a flight takes 1.4 s. With reduced motion the map jumps. Nothing flashes.
- The key lies on the map at the upper right, on a plate of the panel's colour with a thin `line` border (so it reads whatever map lies under it), always in the same place, on every screen and every step. It is an overlay: it takes no room in the layout, and the map never moves or shrinks for it.
- The key is short and says each thing once (Sandy Tayts, 22 Dec 2026): a title (what is drawn), one line of when (the return period, the climate) and, only where the map is not the whole country, where; then the rows. A row never repeats the title. Resolution, "screening", the scenario and the placeholder mark [P] are said in the step's words or under See more, not in the key. Rows are a few words: "Map flooded, satellite dry", not a sentence.
- Raised on a phone, the drawer opens the whole step and starts with Try this; the chapter's name above the heading steps aside, as the bar says it. Each Try this names what to do and what the reader will see.
- Names are few and small: main towns, long rivers, the neighbours and the ocean. Where the story frames a place, only that place is named.
- People are a map of 1 km squares, not circles.

## The panel

- One step at a time lies in the panel: one item of a chapter in `story-text.html`. Order: Try this, the heading, the words or the chart, then one See more.
- Try this shows with the part of the step it was written in: at once when it belongs to the words, after See more when it belongs to what is folded.
- A step with no words of its own beside its fold shows the fold's first paragraph and puts the rest under See more, as every other step does; a fold of one paragraph opens at once (Sandy Tayts, 22 Dec 2026).
- A step has one control for what is folded: one link under the words that says what it will do. No plus or minus, and the folds have no headers of their own.
- On a wider screen the words are open; the link reads See more and opens what is secondary, then reads See less.
- On a phone (up to 760 px) a step shows its heading alone, so the map keeps the room. The link reads See more (the words, with Try this above them), then See even more (what is secondary), then See less, which folds the step back to its heading.

## The link preview

- A link to the story shows the cover as it opens in Classic map, 1200 × 630 (`site/mozambique/story/preview.png`, taken from the page in headless Chrome), with the title "Where the Rivers Reach the Sea". The tags of the link carry no figure: no number is typed in a page; the figure is in the picture, drawn by the page from the data.

## Moving through the story

- Home, the first button of the bar, returns to the cover from any chapter on every screen.
- Above 1000 px the chapters are tabs, where all ten fit on one line; where they do not, and up to 1000 px, they are a small slideshow: "4 of 10", the name, arrows, and a strip with one mark per chapter. The arrows flip the chapters, and a tap on a chapter's mark opens that chapter; the name is plain text and there is no list of chapters (Sandy Tayts, 22 Dec 2026). Nothing slides sideways.
- Back and Next move through the steps and never change place; Next on the last step of a chapter opens the next chapter, and the last step of the story offers Start again.
- Back and Next carry a chevron inside the button (‹ Back, Next ›); Start again on the last step has none. The two arrows at the sides of the map (21 Dec 2026) were removed on 22 Dec 2026 and came back on 23 Dec 2026 in a new place (Sandy Tayts): two round buttons, 40 px, on `panel` with a thin `line` ring and `shadow`, a chevron inside, side by side at the foot of the map by its left edge, next to the words, never in the middle of the screen. They step the same way as Back and Next. On a phone they sit by the right edge just above the sheet, and step aside when the drawer is up.
- The Outlook (the short story, `site/mozambique/outlook/`) moves on by itself (owner, 24 Dec 2026). A slide is a step's headline and its first sentence; the rest is under See more. Each slide stays `deck-hold`, and a thin line in `here` fills across the top of the page while it does. A round Pause / Play button sits between the two arrows at the foot of the map, and a plain Pause beside "See the maps" on the cover; the space bar does the same. The line waits while the pointer is on the words, while the keyboard is in them and while the page is hidden. The play stops when the reader takes over (See more, a control in the words, a drag or zoom of the map) until Play, and it stops on the last slide, where the button reads "Play again". For a reader who asks for reduced motion it does not start.
- Keys: ← and → (and Page Up, Page Down) move a chapter, ↑ and ↓ a step. A sideways swipe on the panel moves a chapter. Each chapter has an address (`#coast`); no address is the cover.

## Three screens

- Above 1000 px: tabs, the panel at the side, the key at the upper right.
- 761 to 1000 px: the slideshow, a narrower panel. Where the shared header does not fit on one line (up to 1240 px) it shows only the current project, as on a phone; up to 1000 px the project's pages move to a second row.
- Up to 760 px: the map on top with the key at its upper right, and the words in a sheet under it, up to about half the screen. The sheet is a drawer: a handle at its top pulls it up over most of the map (a tap does the same); while it is up the key and the map's buttons are hidden; the next step lowers it (Sandy Tayts, 22 Dec 2026). While the reader is in the story the site's header steps aside; Home leads back to the cover, where it is.

## Words

- Plain English and short sentences. A heading says the finding: "Four provinces hold more than four in five of the people on flooded land".
- Every area in hectares has a comparison with a US place of about that size, from `site/mozambique/story/areas.json` (each checked at its source): "about the size of Delaware".
- Write "once in 100 years", not "RP100".
- The note that this is not an official map is small, white, on the thin bar at the foot of the cover. It is a message, not an alert.

## Icons

There are two: a house for home and a chevron for the previous and next chapter. Reset the map is a third icon: four corners round a dot, in the map's own button group. Both are lines 1.75 px thick with round ends, 24 px, in the colour of the text beside them. Other buttons carry words; See more has no plus or minus. The map's zoom buttons (MapLibre's own) carry a plus and a minus. There is no logo; the project name is set in plain type.

## Place themes

The same system dresses the other crc-lab projects, each in a colour of its own place (Sandy Tayts, 22 Dec 2026). The rules stay the same: Archivo for headings in Title Case, Source Sans 3 for the interface, Source Serif 4 for running prose in a story, only headings bold, nothing in capitals, the shared header on the place's `deep` bar, the Draft badge as plain words. Only the colours change. The token sets are in `themes/themes.json`.

- Texas hail and wind risk, Storm sky: the plains under a hailstorm. A slate-blue storm bar (`deep` #23364a), a clear pale sky for the page, links in storm teal, hail and loss in a cool ramp from pale sky to deep storm blue. Storm reports stay sunset orange (`report`).
- Brooklyn flood, Harbour: the waterfront on the East River. A deep harbour-green bar (#0f4149), a pale water-grey page, links in harbour teal, water depth and loss in a teal ramp.
- NYC citywide flood, City at night: the five boroughs after dark. A deep indigo bar (#232a4d), a cool pale page, links in subway blue, exposure and loss in an indigo ramp.

Each place's ramp keeps the rule of this system: more is always darker. The themes are built into `site/shared/place/` (`texas.css`, `brooklyn.css`, `nyc.css` on `:root`, so maps and charts take the same colours; `place.css` the shared rules; `place.js` Title Case). A change is made here first, then there.
