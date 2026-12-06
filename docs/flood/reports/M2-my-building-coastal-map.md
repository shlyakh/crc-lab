# M2: storm tide and a map on the "my building" page

Date: 2026-12-06. Branch `flood/mine-coastal`. Decided by Yuri the same day: the coastal study's rule, citywide;
a map with rain and FEMA coastal layers. The three open points below were settled at his word the same day,
and the branch was merged.

## What was built

- Storm tide per building (`flood_lab.page_mine_coastal`, rules MC-1 to MC-5 in its docstring): buildings within
  10 m of FEMA's preliminary 1% or 0.2% annual-chance area take the still-water level of the nearest NACCS save
  point with complete curves (expected value as central, 95% limit as high; 2026 sea level, 1,000-year cap, as the
  coastal study), less the city's ground elevation. Damage with FAST's coastal A-zone table, else the rain curve
  (C10, D4); depth and damage at 1 in 10, 100 and 500 years, and an expected loss a year.
- Sources: `sources.fema_zones` (Prelim_NFHL layer 21, citywide, the 1% and 0.2% areas only: 7,254 features;
  the service fails on bulk requests that include zone X polygons, so the filter is asked of the server) and
  `sources.chs_city` (1,631 save points in the city box, all fetched; `normalise` reproduces the committed C1 CSVs).
- Map (`flood_lab.page_mine_map`, `site/flood/mine/map.js`, built by a subagent): pre-cut GeoJSON tiles of the four
  stormwater maps and FEMA's two areas, 0.005 degree cells, 2.5 m simplification, 5 decimals; MapLibre 6.16.0 and
  the explorer's OpenFreeMap basemap.
- Tests: the CHS reader equals `hazard.load_chs`; the FEMA rule; the page's storm-tide loss and expected loss equal
  a Python reference (node); map tiling. Smoke test: 26 checks, including Red Hook (147 Van Brunt Street).

## What the data shows

- 57,734 buildings within 10 m of the 1% area, 35,257 more of the 0.2% area only; 434 save points used, median
  690 m from the building, at most 4.9 km. 3,440 of these buildings have no measured ground: no storm-tide depth.
- At 100 years (central), 50,221 of the 1% buildings and 11,205 of the 0.2%-only buildings are wet.
- In zone AE, FEMA's base flood elevation less the CHS 100-year central level at 2026 sea level: median -0.16 m,
  10th to 90th percentile -0.54 to +0.15 m (54,214 buildings). The two agree to about half a metre.
- Sizes: building records 37 MB (4.8 MB compressed), storm-tide files 1.7 MB, map tiles 80 MB on disk (5,884 files,
  largest 187 KB; 10.9 MB compressed). Git and Pages store and serve them compressed.

## Limits stated on the page

No low curve (the study's low curve is a FEMA transect at its site); no walls, waves or travel time (an upper bound
on where water reaches); rain and storm tide are not added. A building in zone VE is told that FEMA's levels there
include waves and that the still-water estimate leaves them out, so it can understate the damage.

## Decided on 2026-12-06

- VE zones keep FAST's coastal A table, as C10. Measured with the page's own code on the 438 buildings in VE (263
  with an expected loss): the V table names a different curve for 6 of its 64 rows only (some RES1 houses and
  mobile homes), and those curves are not higher; mean expected loss a year 0.98% of value with A, 0.93% with V,
  median difference 0. C10 found the same in its square (residential, central: 6.709 vs 6.708 million USD).
  What the V zone adds is waves, which neither table brings to a still-water depth; hence the page's warning.
- The FEMA 1% hatch is drawn in `--ink` at opacity 0.35, not `--warn`, which the design guide keeps for states.
- `coastal/data/chs_swl_3567.csv` held save point 7658's values (4 m away; largest difference 0.28 mm), while its
  record named 3567's file. It was regenerated from that file with `sources.chs_city.normalise`; `sources.json`,
  the C1 record and figure and the coastal provenance were rebuilt (C1's 3567 comparison levels move in the fourth
  decimal). Records that quote 3567 at two decimals (C8 and others) are unchanged and were not rerun.
- The FEMA box takes in New Jersey and Westchester panels; they show on the map and do not affect NYC buildings.

## Changed later on 2026-12-06 (Yuri's two notes)

- The map is flat: no tilt and no turn by mouse, touch or keyboard (`maxPitch` 0, rotation handlers off).
- Loading shows: a line under the search box names the step under way (address, the city's building record, the
  page's flood data, storm-tide levels) and, when the city's API answers 503 and the page tries again, says so with
  the try count; Look up is off and the last result dimmed meanwhile. The 311 line and the map ("Loading flood
  maps…") say they are working. Measured that day: the building table answered 503 on two of three asks, and the
  311 count took about 7 s.
- Smoke test: 29 checks, three new (the map stays flat after a right-drag, a ctrl-drag and shift-arrows; the
  progress line while the city's API is blocked; the line gone and the button back afterwards).
