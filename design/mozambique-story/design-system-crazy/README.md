# Crazy map: the second design system

The same story, the same page and the same rules as Classic map (`../design-system/`), with other tokens. A switch in the
header picks one: "Classic map" and "Crazy map" (`?theme=classic`, `?theme=crazy`; the choice is remembered). The map
reads its colours once, so a switch loads the page again, on the same chapter. The report's figures stay Classic.

Everything below is a token in `tokens.json` and in `site/mozambique/story/story.css` under `body.crazy`. Nothing else
differs: layout, motion, the order of a step, See more, the key as an overlay, the three screens.

## Colour

- Black ground. The country is near-black (`land` #0b0e14) in soft relief, other land is black (`neighbour`), the sea a
  deep electric blue (`sea` #001b4d). The bars and the panel are black; the panel is lifted by a blue rim and a blue glow.
- Data in loud colours that glow on the dark. On dark ground more is brighter.
  - Water: cyan to violet (`c0` #00e5ff to `c4` #c21bff).
  - People: orange to hot pink to pale pink (`people-0` #ff8a3d to `people-4` #ffd1ff).
  - Fields: green to acid yellow (`crop-0` #2bff88 to `crop-3` #fff9b0).
  - Water seen by the satellite: magenta (`obs` #ff2fd0).
  - The sea's flood: gold (`sea-1` #a86b00 to `sea-5` #fff0b3), apart from the cyan-to-violet river water. It
    shares no map with the fields.
  - Change between two climates: teal for less (`chg-less-1` #14806c to `chg-less-3` #5cffdd, brighter the larger the
    fall), dim sand for little change (`chg-same` #968b66), pale orange to crimson for more (`chg-more-1` #ffd08a to
    `chg-more-4` #a8002c). More is redder: this ramp goes by hue and grows darker, the one exception to "more is
    brighter", so that a reader who cannot tell red from orange still sees four steps.
- The words that name a colour of the map are those of this map (`words` in `tokens.json`): "Gold is the land",
    "Brighter means more people".
- Words are white and pale blue; links and buttons are electric blue (`accent` #2f7bff); the chapter the reader is on
  and the cover's figure are cyan (`here` #00e5ff).

## Type

- Larger everywhere: reading 18 px, headings 30 px, notes 15 px, small print 14 px; names on the map 14 to 17 px.
- Bars (header, chapters) grey-blue (`deep` #26324b); the panel and the key's plate dark navy-grey (`panel` #1a2338), so
  neither merges with the black map. No glow round the panel.
- Reading text 15 px in Inter, as in Classic map (Source Serif 4 there).
- Headings, the cover's title and its figure: Jost at 500, a quiet geometric sans of the Futura family (OFL; Futura
  where it is installed). The line under the figure: Jost 400. The words: Source Serif 4. Data: Source Sans 3.
  Not used, as signs of a generated page: a wide heavy display face, a glow on the title.
- The cover's title: 64 to 150 px with the screen, line height 0.98, plain white; its words are as wide as
  `cover-w` (520 to 1100 px). The panel is 400 px wide, the key 260 px.
- Under the cover's words only a slight darkening (black at 45 %, fading out), never a heavy veil.
