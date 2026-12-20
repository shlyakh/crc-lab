# Area comparisons for the Mozambique pages: figures checked at source

Date: 20 Dec 2026. The story says how large an area is by comparing it with a place a reader in the US knows ("about
the size of Delaware"). UK places were checked too and taken out the same day at the owner's word; their figures are
kept in the second table below in case they return. The reference areas are in `site/mozambique/story/areas.json`,
one entry per place, each read at its primary source on 20 Dec 2026 (a quick search for known official tables,
done in the session by a subagent; no Claude Research run). The page computes the ratio; no comparison is typed.

Rules:

- **Land area**, not total area, wherever the source separates them: ONS `AREALHECT` (area to mean high water less
  inland water); the Census Bureau's land column. Census totals include bays (Maryland: 25,142 km² of land,
  32,131 km² in all), and the ONS "extent of the realm" includes tidal water.
- The two parks are total areas as their managers state them ("approximately 142 hectares"; "843 acres").
- Census state figures use 2010 boundaries; the ONS figures are the December 2024 release.

| Place | km² | Land or total | Source | Text read |
|---|---|---|---|---|
| Central Park in New York | 3.41 | total | [Central Park Conservancy, Your Park](https://www.centralparknyc.org/your-park) | `843 acres` |
| Manhattan | 58.68 | land | [U.S. Census Bureau, 2020 Gazetteer Files, counties, New York](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_gaz_counties_36.txt) | `New York County 58679457 29014840 22.656` |
| New York City | 778.17 | land | [U.S. Census Bureau, 2020 Gazetteer Files, places](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2020_Gazetteer/2020_Gaz_place_national.zip) | `New York city 25 A 778165283 445421632 300.451` |
| Rhode Island | 2,678 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `Rhode Island 1,545 4,001 1,034 2,678 511 1,324` |
| Delaware | 5,047 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `Delaware 2,489 6,446 1,949 5,047 540 1,399` |
| Connecticut | 12,542 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `Connecticut 5,543 14,357 4,842 12,542 701 1,816` |
| New Jersey | 19,047 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `New Jersey 8,723 22,591 7,354 19,047 1,368 3,544` |
| Maryland | 25,142 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `Maryland 12,406 32,131 9,707 25,142 2,699 6,990` |
| West Virginia | 62,259 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `West Virginia 24,230 62,756 24,038 62,259 192 497` |
| South Carolina | 77,857 | land | [U.S. Census Bureau, State Area Measurements and Internal Point Coordinates (2010)](https://www.census.gov/geographies/reference-files/2010/geo/state-area.html) | `South Carolina 32,020 82,933 30,061 77,857 1,960 5,076` |

Checked, not in `areas.json`:

| Place | km² | Land or total | Source | Text read |
|---|---|---|---|---|
| Hyde Park in London | 1.42 | total | [The Royal Parks, FAQs for Hyde Park](https://www.royalparks.org.uk/visit/parks/hyde-park/faqs) | `Hyde Park is approximately 142 hectares (350 acres) in size` |
| the Isle of Wight | 379.6 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurement_for_the_County_and_Unitary_Authorities_(December_2024)_in_the_UK/FeatureServer/0) | `Isle of Wight, AREALHECT 37959.74` |
| Greater London | 1,571.96 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurements_for_the_Regions_(December_2024)_in_England/FeatureServer/0) | `London, AREALHECT 157195.84` |
| Norfolk | 5,383.53 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurement_for_the_County_and_Unitary_Authorities_(December_2024)_in_the_UK/FeatureServer/0) | `Norfolk, AREALHECT 538352.75` |
| Northern Ireland | 13,792.95 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurements_for_the_Countries_(December_2024)_in_the_United_Kingdom/FeatureServer/0) | `Northern Ireland, AREALHECT 1379295.16` |
| Wales | 20,736.74 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurements_for_the_Countries_(December_2024)_in_the_United_Kingdom/FeatureServer/0) | `Wales, AREALHECT 2073674.48` |
| Scotland | 77,900.3 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurements_for_the_Countries_(December_2024)_in_the_United_Kingdom/FeatureServer/0) | `Scotland, AREALHECT 7790029.50` |
| England | 130,312.55 | land | [ONS, Standard Area Measurements (December 2024)](https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/Standard_Area_Measurements_for_the_Countries_(December_2024)_in_the_United_Kingdom/FeatureServer/0) | `England, AREALHECT 13031255.32` |

Not used: a football pitch (105 m by 68 m is FIFA's recommendation and UEFA's requirement for its top categories,
not a fixed size in the Laws of the Game) and an American football field (360 ft by 160 ft with the end zones, NFL
rulebook); no area in the story is small enough to need them.

How a comparison is worded (`story-text.js`, `areaPhrase`): the reference closest in size, a
multiple preferred to a fraction and nothing under a fifth of the reference; "about the size of" from 0.85 to 1.2;
below that a quarter, a third, half, two-thirds or three-quarters; above it one and a half times, twice, two and a
half times, three times, then whole numbers.
