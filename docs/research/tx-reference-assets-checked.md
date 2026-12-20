# Texas reference assets: statements of the Claude Research report checked at their sources

Date: 2026-12-18. Checked by: an agent (Sonnet 5.5, subagent of the design session), reviewed by the design session.

Report checked: docs/research/deep-research/tx-reference-assets-2026-12-18.md (north Texas reference assets: communities, dealerships, large plants), kept unedited. The prompt that produced it is not in the repo. The report says many of its facts came from search snippets and that no NOAA page could be read. Each statement below was looked up on the cited page, or on one other primary page where the cited one would not open.

Scope: four groups only: car dealerships (D), communities (C), large plants and distribution centres (P), NOAA Storm Events event IDs (N). Everything else in the report (multifamily, Group 1 and Sonic deductibles, Lubbock, Huffines, geocoding, the CSV table) was skipped and is not checked here.

Purpose: (a) a short "other asset types" card in the public story, which needs a few well-sourced facts; (b) the project plan, which treats candidate assets as leads until checked.

Method: pages fetched with curl (browser User-Agent) and read as text. Pages that returned HTTP 403 were retried with WebFetch, which also got 403, so those rows say "not opened". NOAA data came from the NCEI bulk files (StormEvents_details, 2014, 2016, 2017 and 2025 editions; about 235 MB unpacked), read with a small script. Downloads sat in a scratch folder and were deleted afterwards. Quotes are short and verbatim from the page text. Tags:

- **[S]** confirmed at the source (quote given).
- **[L]** lead: source found but it only partly supports the statement, or only a secondary or snippet source says it.
- **[I]** inferred from [S] facts or the report's own arithmetic, not stated by any source.
- **not confirmed**: the page could not be opened or the fact was not found.
- **contradicted**: the source says otherwise.

Private persons are not named; companies and public bodies only.

## Summary by tag

- [S]: 13
- [L]: 3
- [I]: 2
- not confirmed: 1
- contradicted: 2
- Total statements: 21 (counts are by row)

Cross-cutting cautions:

1. The Subaru of Plano dollar figures (D1) are dated "in March" by the news agency, while a local station reports all 400 cars damaged after the storm of Friday 21 April 2017. The report's "2017-03/2017-04-21" is right to flag this: the two sources may describe two storms. Do not put a date on the $4 M figure other than "2017".
2. The Asbury figure is two numbers from two calls: $15-20 M (27 April 2017, estimate, "more than half of the vehicles were totaled") and $26 M (Q2 call, "destroyed all of our inventory"). The report's "$15-26 M" is a range across them; word it as an estimate that rose.
3. NOAA event 511635 is not the Denton 4.25 in report the report says it is (see N1: contradicted).
4. NOAA records the Walmart Sanger roof hole as thunderstorm wind of 74 kt, not hail and not a tornado (see P1).

### 1. Car dealerships

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| D1 | Subaru of Plano: at least $4 M damage to 311 cars plus $500,000 to the building (Reuters via Insurance Journal) | [S] | https://www.insurancejournal.com/news/national/2017/07/24/458627.htm | "golf-ball-sized hail that inflicted at least $4 million in damage to 311 cars plus $500,000 to the dealership building in March" | Insurance Journal, 24 July 2017, by a Reuters-style byline (Suzanne Barlyn). The page says "in March" 2017. The $240,000 deductible is also on the page: "It still has to pay a $240,000 deductible". |
| D1b | Subaru of Plano: all about 400 cars on the lot damaged after the 21 April 2017 storm (NBC DFW) | [S] | https://www.nbcdfw.com/news/local/hail-damages-thousands-of-cars-in-plano/17705/ | "Cohen says all 400 cars on the lot are damaged in some shape or form." | NBC DFW, published 22 April 2017, the day after the storm (an "Earth Day celebration" was planned for Saturday). Whether D1 and D1b are one storm or two is not stated by either source: not resolved. |
| D2 | Pat Lobb Toyota of McKinney 2017: "about 1,000 cars" (CBS 11 DFW) | [S] | https://www.cbsnews.com/amp/texas/news/hail-damages-every-vehicle-at-mckinney-dealership | "try making the call to report about 1,000 cars"; "hail rained down on virtually every one of the thousand vehicles on his lot" | CBS Texas page of 31 March 2017 (CBS 11). The storm date is not stated ("the recent storm"). The report's "more than $5,000 per car" was not checked. |
| D3 | Toyota of Plano 2016: 600 vehicles | [S] | https://www.dallasnews.com/business/autos/2016/03/24/wednesday-s-d-fw-hailstorms-may-have-damaged-50000-vehicles | "At Toyota of Plano, for example, 600 vehicles were damaged, and at least 100 of them might have to be totaled" | Dallas Morning News, 24 March 2016, about the storm of Wednesday 23 March 2016. The same page: "At least 5,000 new and used vehicles were damaged at car dealerships in Plano". |
| D4a | Asbury's two Plano Parkway stores: $15-20 M estimate, insurance limit $1.5 M | [S] | https://stockanalysis.com/stocks/abg/transcripts/113718-q1-2017/ | "a major hailstorm hit two of our dealerships in Plano, Texas … more than half of the vehicles were totaled and the damages could range from $15 million-$20 million" | Q1 2017 earnings call, 27 April 2017. The page text reads "limit our losses to $1 5 million" (the report reads $1.5 M). The page does not say "Plano Parkway". |
| D4b | Asbury: $26 M of damage | [S] | https://stockanalysis.com/stocks/abg/transcripts/113717-q2-2017/ | "In addition to property damage, the storm destroyed all of our inventory, resulting in $26 million of damage." | Q2 2017 call. "While we were insured for the majority of this". The report's "$15-26 M" is these two calls joined; word it so. |
| D4c | Asbury storm date 21 April 2017; stores on "Plano Parkway" | [I] | https://stockanalysis.com/stocks/abg/transcripts/113718-q1-2017/ | "last weekend, a major hailstorm hit two of our dealerships in Plano, Texas" | The call is dated 27 April 2017 and NOAA records golf-ball hail in central Plano on 21 April (N3), so the date is inferred. "Plano Parkway" is on none of the pages opened; the F&I Magazine page names only an Irving store (2018) and "an April hailstorm" a year earlier. |
| D5 | Manheim Dallas, 25-26 April 2026: 17,000 cars on the lot hit | [L] | https://www.dallasnews.com/business/autos/article/3-million-lost-d-fw-hail-storm-hits-collector-22243134.php | "there were already around 800 cars on site, uncovered for the April 29 auction, including 80 collector cars and 300 highline (sports or luxury) cars"; "Wolfe is looking at $3 million in potential damage" | Dallas Morning News, 7 May 2026, opened. It supports the night of 25 April, about 800 uncovered cars at one wholesaler's lanes and a $3 M estimate. The 17,000 figure appears only in a WFAA social-media post found by search ("17,000 cars at the Manheim Dallas auto auction all got hit in a single hailstorm"); the WFAA article (www.wfaa.com/article/money/business/north-texas-luxury-car-dealer-3-million-in-damages-after-april-hail-storm/...) returned HTTP 403 and the post text did not load. The DMN page does not say 17,000 and calls the storm "wasn't as bad as it could have been". Not a count of damaged cars until the WFAA text is read. |
| D6 | About 8:1 vehicles-to-building split | [I] | https://www.insurancejournal.com/news/national/2017/07/24/458627.htm | "at least $4 million in damage to 311 cars plus $500,000 to the dealership building" | The report's own arithmetic (4 M / 0.5 M). No source states a ratio, and it comes from one dealership, with "at least" on the vehicle figure. Say "roughly eight times" and "at one Plano dealership". |

### 2. Communities

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| C1 | Wylie, 11 April 2016: hail up to 5.25 in | [S] | https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/StormEvents_details-ftp_v1.0_d2016_c20261119.csv.gz | event 633035, COLLIN, WYLIE, 2016-04-11 17:19, hail 5.25 in, 33.0167, -96.5433 | NOAA narrative: "Photogrammetry indicated the hail was at least 5 inches in diameter, and could be as large as 6 inches." NBC DFW (12 April 2022): "The National Weather Service measured the size of the hail in Wylie at 5.25 inches." |
| C2 | About 80% of Wylie homes damaged | [S] | https://www.nbcdfw.com/news/local/new-911-audio-captures-chaos-as-historic-hailstorm-hit-wylie-in-2016/2938879/ | "About 80% of the city's 15,000 homes were damaged." | NBC DFW, 12 April 2022. NOAA's own episode narrative (episode 104657): "At least 80% of the town of Wylie was damaged by the hail." |
| C3 | CoreLogic: $246.8 M for Wylie (Insurance Journal, July 2016) | [S] | https://www.insurancejournal.com/magazines/mag-features/2016/07/25/420542.htm | "losses from the Wylie hail event at $246.8 million" | Insurance Journal, 25 July 2016. The same page: "The Wylie event occurred on April 11". |
| C4 | NWS: more than $300 M | [L] | https://x.com/NWSFortWorth/status/2042993448647581999 | (page returned the shell only; no text) | The wording "80% of homes were affected ($300M+ in damages)" was seen in a search result for a post by the Fort Worth office of the National Weather Service (10-year anniversary), and via a summary tool of the WFAA article; neither page's text could be read here (WFAA returned HTTP 403, the X page loaded no text). The NOAA event file for the storm gives $60 M and $100 M property damage on two reports (633035, 628750): these are report fields and are not comparable. |
| C5 | Woodbridge (Sachse/Wylie) and Birmingham Farms (Wylie) documented as damaged | not confirmed | (no primary page names either community) | n/a | The report itself says: "No HOA notice found" and the only link is a contractor page. None of the pages opened names either community. At best inferred from the city-wide figure: [I] for "Wylie homes in general". Do not name either in the story. |
| C6 | Wylie 5.25 in is the record for the Fort Worth NWS area | [L] | https://x.com/NWSFortWorth/status/2042993448647581999 | (not read) | The search result wording is "the 3rd largest in our history", which differs from the report's "record". Not used. |

### 3. Large plants and distribution centres

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| P1 | Walmart distribution centre, Sanger: roof section lost on 21 September 2025 | [S] | https://www.fox4news.com/news/dallas-weather-scattered-storms-strong-winds-expected | "A 45- to 50-foot hole was reported in the roof of the Walmart Distribution Center." | FOX 4, 21 September 2025, citing Denton County officials. Also Dallas Morning News (https://www.dallasnews.com/news/weather/2025/09/21/...): "a 45- to 50-foot hole in the roof", "workers were in the building"; Burns & Wilcox (15 October 2025): "sustained a partial roof collapse". NOAA event 1295498 (Denton, SANGER, 74 kt thunderstorm wind, 33.4, -97.17, 16:32): "Thunderstorm winds tore a 45-50 foot hole in the roof of the Walmart Distribution Center north of Sanger". The report's "40-50 ft" is the report's wording; sources say 45-50. |
| P1b | Report: hail "2-inch-wide" at the Sanger DC (Burns & Wilcox, citing CBS) | contradicted | https://www.burnsandwilcox.com/insights/severe-storm-tears-through-warehouse-roof-disrupts-operations/ | "A Walmart distribution center in Sanger, Texas, sustained a partial roof collapse, and semitrucks and RVs were flipped during the storms." | The Burns & Wilcox text opened does not mention 2-inch hail. NOAA hail reports in Sanger that evening are 1.00 and 1.25 in (events 1295390, 1295391, 1295393) and the cause of the roof hole is wind. Treat it as a wind case only. Tornado or straight-line wind: Dallas Morning News says the NWS "had not confirmed reports of a tornado"; NOAA lists thunderstorm wind. |
| P2 | Texas Instruments, Sherman: trailer flipped by a June 2025 tornado | [S] | https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/StormEvents_details-ftp_v1.0_d2025_c20261119.csv.gz | event 1278159, GRAYSON, tornado 2025-06-08 20:39, begin 33.5774, -96.6795 | NOAA narrative: "a trailer was blown onto its side in the western parking lot of the Texas Instruments plant before the tornado lifted" and "An EF-1 tornado". The report's source is a roofing contractor page (https://americanprimegc.com/sherman-storm-restoration-roofing/), which says "The June 2025 tornado flipped a trailer at the Texas Instruments plant" and cites this event; NOAA's wording is "blown onto its side". The record names Grayson County and a "Texas Instruments plant", not "Sherman" in the text read. |

### 4. NOAA Storm Events (bulk CSV, StormEvents_details files)

Files opened: 2014 (c20260323), 2016 (c20261119), 2017 (c20261119) and 2025 (c20261119) under https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/ . The event page https://www.ncei.noaa.gov/stormevents/eventdetails.jsp?id=511635 returns only the page shell (1,162 bytes, no event data), as the report said. Times are the file's local standard time.

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| N1 | Event 511635 is the Denton hail of 2014-04-03 (up to 4.25 in) | contradicted | https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/StormEvents_details-ftp_v1.0_d2014_c20260323.csv.gz | event 511635: DENTON county, begin location KRUM, 2014-04-03 17:16, hail 1.50 in, 33.27, -97.2154; narrative "Ping pong ball sized hail was reported by amateur radio east of Krum, TX." | The 4.25 in report is event 510755: DENTON, 2014-04-03 14:42, 4.25 in, 33.2269, -97.13, $500.00M property damage field, narrative "Softball sized hail was reported by a trained spotter". Episode 84334 narrative: "hail up to the size of softballs caused close to $5 billion in damage" (episode text), while the event field says $500.00M. The ID in the report is wrong; the Denton 4.25 in is 510755. |
| N2 | Event 633035: Wylie, 2016-04-11 | [S] | https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/StormEvents_details-ftp_v1.0_d2016_c20261119.csv.gz | event 633035, COLLIN, WYLIE, 2016-04-11 17:19, hail 5.25 in, 33.0167, -96.5433; $60.00M | Matches the report. A second Wylie report, 628750, is 4.25 in at 17:17, 33.02, -96.55, $100.00M ("softball sized hail in Southeast Wylie"). |
| N3 | Event 695483: Plano, 2017-04-21 | [S] | https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/StormEvents_details-ftp_v1.0_d2017_c20261119.csv.gz | event 695483, COLLIN, PLANO, 2017-04-21 22:06, hail 1.75 in, 33.02, -96.72; narrative "Emergency Manager reported golf ball size hail in central Plano." | Matches the report in place and date. Golf-ball hail in central Plano fits D4c and D1b, but the report was a point at 33.02, -96.72, not a dealership. |

## Usable in the story

Only [S] items. One plain line each, with its source.

1. Subaru of Plano, a car dealership, reported at least $4 million of hail damage to 311 cars and $500,000 to the building in 2017. Source: Insurance Journal, 24 July 2017 (https://www.insurancejournal.com/news/national/2017/07/24/458627.htm).
2. At Subaru of Plano the general manager said all about 400 cars on the lot were damaged after the 21 April 2017 storm. Source: NBC DFW, 22 April 2017 (https://www.nbcdfw.com/news/local/hail-damages-thousands-of-cars-in-plano/17705/). Do not join it to item 1 as one storm.
3. A McKinney Toyota dealership reported about 1,000 cars damaged by hail in March 2017. Source: CBS 11 (CBS Texas), 31 March 2017 (https://www.cbsnews.com/amp/texas/news/hail-damages-every-vehicle-at-mckinney-dealership). The page gives no exact date; say "spring 2017".
4. Toyota of Plano reported 600 vehicles damaged in the 23 March 2016 storm. Source: Dallas Morning News, 24 March 2016 (https://www.dallasnews.com/business/autos/2016/03/24/wednesday-s-d-fw-hailstorms-may-have-damaged-50000-vehicles).
5. Asbury Automotive estimated $15-20 million of damage from a hailstorm that hit two of its Plano stores, and later $26 million, with its insurance policy limiting its losses. Sources: Asbury earnings calls, 27 April 2017 and Q2 2017 (https://stockanalysis.com/stocks/abg/transcripts/113718-q1-2017/ and .../113717-q2-2017/). The first call says its insurance limited losses to $1.5 million (text "$1 5 million").
6. Wylie, 11 April 2016: the National Weather Service measured hail at 5.25 inches. Source: NOAA Storm Events, event 633035, 33.0167, -96.5433 (https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/).
7. About 80 percent of Wylie's 15,000 homes were damaged. Source: NBC DFW, 12 April 2022 (https://www.nbcdfw.com/news/local/new-911-audio-captures-chaos-as-historic-hailstorm-hit-wylie-in-2016/2938879/); NOAA's episode text says "At least 80% of the town of Wylie was damaged".
8. CoreLogic estimated Wylie's hail losses at $246.8 million. Source: Insurance Journal, 25 July 2016 (https://www.insurancejournal.com/magazines/mag-features/2016/07/25/420542.htm).
9. A 45- to 50-foot hole was torn in the roof of a Walmart distribution centre at Sanger on 21 September 2025; NOAA records the cause as thunderstorm wind (74 kt). Sources: FOX 4, 21 September 2025; NOAA Storm Events 1295498. Wind, not hail.
10. In June 2025 an EF-1 tornado blew a trailer onto its side in the parking lot of a Texas Instruments plant in Grayson County. Source: NOAA Storm Events, event 1278159 (8 June 2025).
11. The eight-to-one split (D6) is [I], not [S]: use "about eight times" only as the project's own arithmetic from one dealership, not as a finding of the sources.

Not for the story: the Manheim 17,000 figure (D5, [L]), the NWS "$300M+" (C4, [L]), Woodbridge and Birmingham Farms (C5, not confirmed), and any ID 511635 as Denton 4.25 in (N1, contradicted).

## For the plan

Candidate assets and their status after this check. "Tier" follows the report. Nothing here has been geocoded or measured against a NOAA report within 5 km: the check did not do the distance step.

| report id | asset | status after check |
| --- | --- | --- |
| D1 | Subaru of Plano | Loss figures [S] (D1, D1b). Date conflict open (March vs 21 April 2017). Address not checked. Keep, with the date left open. |
| D2 | Pat Lobb Toyota of McKinney | Count [S]; storm date unknown ("the recent storm", before 31 March 2017). Keep. |
| D3 | Toyota of Plano | Count [S]; storm 23 March 2016. Keep. |
| D4 | Huffines stores | Not checked. Lead. |
| D5 | Asbury two Plano stores | Dollar estimates [S]; store names, street and date not on any page opened (date [I] 21 April 2017). Lead for identification. |
| D6 | Mears Mazda Volvo, Lubbock | Not checked (page blocked in the report). Lead. |
| D7 | Manheim Dallas | Event real (DMN, about 800 uncovered cars at one wholesaler's lanes, $3 M estimate); "17,000 cars" is a lead. Keep as a lead, no number. |
| C1 | Woodbridge | Not confirmed as damaged (C5). Lead; city-level case only. |
| C2 | Birmingham Farms | Not confirmed as damaged (C5). Lead; city-level case only. |
| C3, C4 | Light Farms, Mustang Lakes (Celina, 2024) | Not checked. Lead. |
| M1 | Chisholm Place (Plano) | Not checked. Lead. |
| P1 | Peterbilt Denton | Hail in Denton 3 April 2014 is NOAA 510755 (4.25 in, 33.2269, -97.13), not 511635. The distance to the plant is not computed. Tier B pending. |
| P2 | Walmart DC Sanger | Wind case [S] (roof hole, NOAA 1295498, 33.4, -97.17); not a hail case: NOAA hail at Sanger that day is 1.00 to 1.25 in. Wind reserve. |
| P3 | Texas Instruments Sherman | Wind case [S] (NOAA 1278159, 2025-06-08, EF-1). Hail events 1243538 (2025-03-25, 2.00 in, 33.64, -96.59) exist in NOAA at Sherman airport; distance to the plant not computed. Tier B pending. |
| P4 | Caterpillar Grayson | Not checked. Lead. |
| P5, P6 | Madix Terrell, Sears Garland | Not checked. Wind-only leads. |
| Wylie 2016 | Anchor case for extreme hail | NOAA 633035 and city-wide figures [S]; the dollar total is a range ($246.8 M CoreLogic [S]; "$300M+" NWS [L]). |

## What could not be opened

- https://www.wfaa.com/article/news/local/wylie-911-call-center-has-storm-shelter-after-historic-2016-hail-storm/... : HTTP 403 by curl and by WebFetch.
- https://www.wfaa.com/article/news/one-year-ago-hail-storm-slammed-wylie/... : HTTP 403.
- https://www.wfaa.com/article/money/business/north-texas-luxury-car-dealer-3-million-in-damages-after-april-hail-storm/... : HTTP 403. The Threads page of the WFAA post loaded but its text did not contain the 17,000 figure.
- https://x.com/NWSFortWorth/status/2042993448647581999 : loaded the shell only; no post text.
- https://www.aol.com/articles/severe-weather-slams-dallas-fort-103516580.html : HTTP 404 (the Walmart roof hole was read at FOX 4, the Dallas Morning News and NOAA instead).
- https://iibec.org/wp-content/uploads/2017-cts-herzog-kouba.pdf : HTTP 302 with no body (not needed for the checked statements).
- https://www.ncei.noaa.gov/stormevents/eventdetails.jsp?id=511635 : opened, shell only; the data was read from the bulk CSV files instead.
- https://moneywise.com/news/top-stories/texas-hail-storm-rare-cars-3-million-damages : HTTP 403.
