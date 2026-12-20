# North Texas Hail Reference Assets for crc-lab: Communities, Dealerships, Large Plants

**Bottom line:** Car dealerships are the only one of the three new asset types with strong, asset-specific (Tier A) hail evidence in North Texas. At least five named DFW stores and one auction yard have published vehicle counts and dollar losses. For master-planned communities, I found city-wide damage documentation (Wylie, April 11, 2016) but no primary source that names a specific HOA. Institutional multifamily and large plants/DCs have **no Tier A hail case I could verify**. They also stay at "Tier B pending" until NOAA Storm Events coordinates confirm a report of 1.75 in or larger within 5 km.

## TL;DR
- **Dealerships are ready to use now.** These are all Tier A:
  - Subaru of Plano: Reuters/Insurance Journal (2017) reported at least $4 million in damage to 311 cars plus $500,000 to the building.
  - Pat Lobb Toyota of McKinney: CBS 11 DFW (2017) said "about 1,000 cars" were hit.
  - Toyota of Plano: 600 vehicles (2016).
  - Asbury's two Plano Parkway stores: $15–26M (April 21, 2017).
  - Manheim Dallas: 17,000 cars on the lot hit (April 25–26, 2026).

  The published evidence strongly supports your expectation that vehicle inventory loss far exceeds building loss, at roughly 8:1 in the one case that splits the two.
- **Communities are Tier A only at city level.** On April 11, 2016, hail up to 5.25 in fell on Wylie and about 80% of the city's homes were damaged. CoreLogic put Wylie losses at $246.8 million (Insurance Journal, July 2016); NWS put them above $300M. Woodbridge (Sachse/Wylie) and Birmingham Farms (Wylie) are the best master-planned candidates. Light Farms and Mustang Lakes (Celina, May 2024) are newer but weaker. No REIT filing or news story I found names a 200+ unit institutional apartment community with hail damage. The closest is Chisholm Place in Plano (March 23, 2016), whose owner and unit count are unknown.
- **Plants and DCs have wind evidence, not hail.** The Walmart DC at Sanger lost a 40–50 ft section of roof on September 21, 2025.\[1\] A June 2025 tornado flipped a trailer at Texas Instruments Sherman. For Peterbilt Denton, TI Sherman and a Grayson County Caterpillar plant, large hail fell in the same city (Denton 4.25 in on April 3, 2014; Sherman 2.00 in on March 25, 2025), but the distance to each plant has not been confirmed. Treat all of them as Tier B pending until a NOAA lat/lon check is done.

## 1. Pages that could not be opened
- **WFAA, "North Texas luxury car dealer faces $3 Million in damages after April hail storm" (Manheim Dallas, 2026):** the site blocked the request (bot detection). Facts were taken from the search snippet and the Dallas Morning News snippet.
- **NOAA NCEI Storm Events event page id=511635 (Denton, April 3, 2014):** returned only the page shell with no event data. Facts come from the search snippet only.
- **NOAA NCEI Storm Events event pages 633035 (Wylie, April 11, 2016) and 695483 (Plano, April 21, 2017):** opened by the subagent; both loaded empty.
- **EverythingLubbock, "Car dealerships still deal with the aftermath of Lubbock hailstorms" (Mears Mazda Volvo):** blocked by bot detection. The event date could not be recovered from the snippet.

Because the NOAA pages would not load, **every NOAA event ID below comes from secondary sources**: roofing or collision contractor pages that link to NOAA, plus search snippets. None was read in NOAA's own text, and all should be re-pulled from the NCEI StormEvents_details CSV files before use.

## 2. Candidate tables by category

### 2a. Large managed communities: master-planned HOA (primary subtype)

| ID | Community | Location / county | Exposure | Hail reference | Tier | Evidence basis |
|---|---|---|---|---|---|---|
| C1 | **Woodbridge** (single HOA covering both cities; 18-hole public golf course, 9 pools) | Sachse/Wylie; Dallas and Collin counties | Total home count not found (only a newer 507-home section is documented); homes about 1,300 to nearly 6,000 sq ft; HOA under $600/yr (realtor pages, secondary) | Apr 11, 2016: Wylie hail up to 5.25 in (NOAA 633035, via contractor), 4.25 in in SE Wylie (628750). Mar 23, 2016: 2.00 in on Scott Dr, Sachse (NOAA 625706, $100M recorded, via contractor)\[2\] | **A (city-level) / B** | Wylie-wide damage is documented (see C2). A contractor page says hail fell "from Woodbridge to the streets off Ballard Avenue" (marketing, secondary). No HOA notice found.\[3\] |
| C2 | **Birmingham Farms** (listed in the City of Wylie HOA directory, per a contractor citing it) | Wylie, Collin County | Home count and years built not found | Same Apr 11, 2016 Wylie event | **A (city-level)** | NWS figures relayed by WFAA (2017, 2023): about 80% of Wylie homes damaged and more than $300M in losses. The mayor said 80% of homes were damaged (WFAA, 2017). NBC DFW (2022): "About 80% of the city's 15,000 homes were damaged." RICOWI field study (IIBEC, 2017): hail up to 4 in and "an estimated 80% of roofs" damaged.\[4\]\[5\]\[6\]\[7\] |
| C3 | **Light Farms** | Celina, Collin/Denton counties | Not found | May 28, 2024: baseball-size (2.50 in) hail near Celina, per a roofing contractor saying it "hit many Light Farms and Mustang Lakes roofs" | **B pending** | Contractor marketing only. A May 2024 satellite tornado struck a neighborhood just northeast of Celina (Wikipedia list of May 25–27, 2024 tornadoes).\[8\]\[9\] |
| C4 | **Mustang Lakes** | Celina, Collin County | Not found | Same as C3 | **B pending** | Same as C3. |

**Why Wylie is the best community test case:** it is the largest documented North Texas hailstone (5.25 in, the record for the NWS Fort Worth office area, per contractors citing NWS). Damage was nearly universal, with roofs and decking punctured and ceilings collapsing (NBC DFW, April 18, 2016).\[10\]\[11\] Loss figures come from independent sources: CoreLogic put Wylie losses at $246.8M (Insurance Journal, 2016), and NWS put them above $300M.\[12\] Mass re-roofing followed in 2016–2017, so roof age across Wylie is now fairly uniform, which also makes it a good vulnerability control.\[11\]

### 2b. Large managed communities: institutional multifamily (secondary subtype)

| ID | Property | Owner | Location | Exposure | Hail / wind reference | Tier | Notes |
|---|---|---|---|---|---|---|---|
| M1 | **Chisholm Place** apartments | Not determined | Alma Dr near W Park Blvd, Plano (Collin) | Units and year built not found | Mar 23, 2016: WFAA (snippet) reported "ping pong ball-sized hail on the ground more than 12 hours after the storm… Apartment windows were broken out." Nearest NOAA report is 1.75 in at Parker Rd & Dallas North Tollway (NOAA 625147, $150M, via contractor)\[13\]\[14\] | **A (named news), size unverified** | The best multifamily lead. The owner and the 200+ unit threshold still need checking. |
| M2 | Unnamed Plano complex ("hundreds of units") | Not named | Plano | — | CBS Texas, March 24, 2016 (read in full by the subagent) does not name the complex: "Tenants received an email assuring them that management would cover the cost of broken windows"\[15\] | Not usable | Possibly identical to M1; unconfirmed. |
| M3 | **Cutter's Point** | NexPoint Residential Trust | Richardson (Dallas County) | 196 units (NXRT 10-K) | Wind: Oct 20, 2019 North Dallas EF3 tornado; about a $7.8M write-down (NXRT 10-K, snippet via subagent)\[16\]\[17\] | **Wind only, no hail** | Below 200 units; useful for the later convective-wind study. |

No REIT filing I found names a DFW property with a hail loss. Aimco's FY2015 10-K mentions "damage to one of our apartment communities resulting from a severe hail storm" in 2014 without naming it. KBS Legacy reports storm losses with a $25,000 per-incident deductible, also unnamed.\[18\]\[19\] NexPoint's 10-Ks name properties only for tornado and fire losses.\[20\]

### 2c. Car dealerships (composite asset: outdoor lot plus showroom/service)

| ID | Dealership | Owner | Location | Exposure | Hail event | Damage evidence | Tier |
|---|---|---|---|---|---|---|---|
| D1 | **Subaru of Plano** | Independent (not identified) | 1555 Dallas Pkwy, Plano 75093 (Cars.com; to geocode), Collin | About 400 cars on the lot (NBC DFW, 2017) | Golf-ball hail "in March" 2017 (Reuters/Insurance Journal); NBC DFW reports "all 400 cars on the lot are damaged" after the April 21, 2017 storm | **$4M+ to 311 cars, plus $500,000 to the building; $240,000 deductible** (Reuters via Insurance Journal, July 24, 2017, read in full). Also hit in 2016 ("worse than last year") | **A** |
| D2 | **Pat Lobb Toyota of McKinney** | Independent (Pat Lobb) | 3350 S Central Expy, McKinney 75070 (Toyota.com; to geocode), Collin | About 1,000 vehicles on the lot | Storm shortly before March 31, 2017 (date not stated) | "hail rained down on virtually every one of the thousand vehicles on his lot"; some cars had more than $5,000 in damage (CBS Texas, March 31, 2017, read in full) | **A** |
| D3 | **Toyota of Plano** | Independent | Plano Pkwy/Preston corridor, Plano | Not published | Mar 23, 2016 | "600 vehicles were damaged, and at least 100 of them might have to be totaled" (Dallas Morning News, March 24, 2016, snippet)\[21\] | **A** |
| D4 | **Huffines** stores (Hyundai Plano, CDJR Plano, plus Lewisville stores) | Huffines Auto Group | Plano and Lewisville | — | Mar 23, 2016; Apr 21, 2017 | 2016: "3,000 new and used vehicles were damaged at two of its dealerships in Lewisville and three in Plano" (DMN, snippet). 2017: "roughly 1200 vehicles" took hail hits (WFAA/KHOU, snippet). Some Hyundai Plano units totaled (NBC DFW, 2017)\[21\]\[22\]\[23\] | **A**\[22\]\[24\] |
| D5 | **Two Asbury (McDavid-brand) stores on Plano Parkway** (store names not disclosed) | Asbury Automotive Group (NYSE: ABG) | Plano Pkwy, Plano | Left "with virtually no vehicle inventory" | Apr 21, 2017 | Q1 2017 call: "more than half of the vehicles were totaled… damages could range from $15 million-$20 million… insurance policies limit our losses to $1.5 million." Q2 2017 call: "In addition to property damage, the storm destroyed all of our inventory, resulting in $26 million of damage" (call transcripts, snippets). In 2018, a separate April storm caused about $1M of inventory damage at Asbury's Irving store (F&I Magazine, snippet) | **A**\[25\]\[26\]\[27\] |
| D6 | **Mears Mazda Volvo** | Independent | Lubbock (Lubbock Co.) | — | Date not recoverable (page blocked) | "just over 500 vehicles… sustained some sort of damage"; $4–8M in repairs to inventory (EverythingLubbock, snippet) | **A (date missing)**\[28\] |
| D7 (bonus) | **Manheim Dallas** wholesale auction | Cox Automotive (Manheim) | W Kiest Blvd area, Dallas (address to verify) | More than 100 acres; "too large to practically cover" | Apr 25–26, 2026 | "17,000 cars at the Manheim Dallas auto auction that all got hit" (John Clay Wolfe to WFAA). One consignor (GiveMeTheVIN) faces about $3M; the Dallas Morning News reported "around 800 cars on site, uncovered… including 80 collector cars and 300 highline." About $25M of $70M in inventory was held up (Dallas Morning News and WFAA, 2026, snippets). No NOAA ID found | **A** |

Sonic Automotive also reported hail at its DFW stores. F&I Magazine (May 4, 2017) wrote that "More than 1,300 cars also suffered hail damage in late April at the group's Dallas locations." Jeff Dyke said "its new McKinney, Texas, BMW store suffered extensive damage." That gives one named Sonic DFW store, but it needs verifying before Sonic DFW can be promoted.

### 2d. Large plants: heavy manufacturing and logistics/DCs

| ID | Asset | Owner | Location | Exposure | Hail reference | Wind/tornado | Tier |
|---|---|---|---|---|---|---|---|
| P1 | **Peterbilt Denton** truck assembly | PACCAR | Denton (Denton Co.); about 33.2020, -97.1759 (from the previous research pass; not re-verified) | 700,000+ sq ft on 238 acres (previous pass) | Apr 3, 2014: Denton reports up to 4.25 in (NOAA 510755, $500M per contractor; a NOAA snippet for event 511635 shows 2.00–4.25 in reports at "DENTON" between 14:40 and 14:51). Mar 26, 2017: 4.25 in "near Denton's south line" (collision-shop page citing NWS)\[29\]\[30\]\[31\] | Apr 3, 2014: 82 mph gust at Denton airport (NOAA 514766, via contractor). Sep 21, 2025: 60–68 mph gusts at the airport (contractor)\[29\]\[31\] | **B pending** (distance not computed) |
| P2 | **Walmart Distribution Center, Sanger** | Walmart | Sanger, Denton Co. (address to geocode; the adjacent warehouse is at 6100 N Stemmons Fwy)\[32\] | Not found | Sep 21, 2025: "2-inch-wide hail was reported" (Burns & Wilcox, citing CBS); mPING 1.25 in at Sanger (aggregator)\[33\]\[34\] | **"45- to 50-foot hole in the roof"** with workers inside; walls of the adjacent warehouse collapsed (Dallas Morning News, FOX 4, FOX Weather, 2025). NWS had not ruled on tornado vs. straight-line wind\[1\]\[32\] | **Wind Tier A; hail B pending** |
| P3 | **Texas Instruments Sherman** fab campus | Texas Instruments | Sherman (Grayson) | Not gathered here | May 9, 2024: several 1.75 in reports in Sherman (NOAA 1188411, 1177969, 1182595). Mar 25, 2025: up to 2.00 in (NOAA 1243538/1243537). All via contractor; KXII (2025) reported "tennis balls" in Sherman/Denison | June 2025 tornado "flipped a trailer at the Texas Instruments plant" (NOAA 1278159, via contractor) | **B pending; wind A (secondary source)**\[35\]\[36\] |
| P4 | **Caterpillar, Sherman or Denison** (one plant only) | Caterpillar | Grayson Co. | Not gathered here | Same Sherman events as P3; Denison 1.25 in on Jun 8, 2025 (aggregator) | — | **B pending**\[37\] |
| P5 | Madix warehouse | Madix | Terrell (Kaufman Co.) | — | None found | May 28, 2024: receiving area "peeled back like a banana" (WWD/Sourcing Journal, 2024)\[38\] | Wind only |
| P6 | Sears warehouse | Sears/Transform | Garland (Dallas Co.) | — | None found | Oct 20, 2019 high-end EF2: "A wide section of the roof… was peeled off" (Wikipedia, citing NWS)\[39\] | Wind only |

Lockheed Martin Fort Worth, Bell Textron, GlobalWafers, Amazon DFW sites and AllianceTexas DCs: I found **no documented hail at the asset** and no NOAA match within my search budget.

## 3. Recommended set (17 assets)
1. **Dealerships (7):** D1 Subaru of Plano, D2 Pat Lobb Toyota McKinney, D3 Toyota of Plano, D5 Asbury Plano Pkwy (resolve which two stores), D4 Huffines Hyundai Plano, D6 Mears Mazda Volvo Lubbock (a West Texas control), D7 Manheim Dallas (auction bonus). Six of the seven are Tier A with counts or dollar figures. Both 2016 and 2017 Plano Parkway events hit several neighboring stores, which gives a natural spatial test of the swath-versus-point footprint.
2. **Communities (5):** C1 Woodbridge, C2 Birmingham Farms, C3 Light Farms, C4 Mustang Lakes, plus M1 Chisholm Place as a provisional multifamily entry. Use the Wylie 2016 event as the anchor case for extreme hail, where losses saturate. Keep the Celina sites for a 2024 recent-event test once NOAA distances are confirmed.
3. **Plants/DCs (5):** P1 Peterbilt Denton, P2 Walmart Sanger DC, P3 TI Sherman, P4 one Caterpillar Grayson plant, P5 Madix Terrell (as a wind-study reserve). Keep them in the set because they are high-value roof exposures sitting in proven hail corridors (Denton, Grayson). Do not count them toward the half-Tier-A target. Drop any that fail the 5 km NOAA check.

## 4. Dealership loss: vehicles vs. buildings
The evidence clearly supports your hypothesis.
- **Subaru of Plano (2017)** gives the only clean split: $4M+ to 311 vehicles vs. $500,000 to the building, roughly **8:1**, with a $240,000 deductible.\[40\]
- **Asbury (2017):** "In addition to property damage, the storm destroyed all of our inventory," with $15–26M across two stores and retained loss capped at about $1–1.5M.\[26\]
- **Other per-vehicle anchors:**
  - Pat Lobb: some cars had more than $5,000 in damage.\[41\]
  - Toyota of Plano: about 1 in 6 damaged vehicles were possible total losses.
  - Caldwell Country Chevrolet (Central Texas, 2018): about 400 vehicles damaged, "at least 40 percent… total loss" (KWTX).\[42\]
  - Yates GMC, Henderson (East Texas): more than $1M covering cars plus roof (CBS19).\[43\]
- **Deductible structures from public groups:**
  - Group 1's FY2014–FY2015 10-Ks describe auto physical damage cover with "a $10.0 million per occurrence company deductible with an annual maximum aggregate deductible of $30.0 million," plus a second layer triggered after "$20.0 million in company-paid deductibles related to hail loss."\[44\]\[45\] The FY2013 10-K shows a $2.5M minimum per-occurrence deductible.\[46\]
  - Group 1's FY2019 10-K booked $2.0M, $4.0M and $11.9M in Q1–Q3 2019 for catastrophic events, "mainly… Tropical Storm Imelda and hail storm damages primarily in Texas."\[47\]
  - Group 1's April 2013 event: per its 8-K Ex. 99.1 (SEC, May 1, 2013), the April 26 OKC hailstorm and April 27 Houston hail hit "about 3,200 new and used vehicles," with "pretax charges related to the deductibles in the range of $8.0 million to $10.0 million."
  - Sonic booked hail/storm charges of $3.6M (Q2 2024), $8.3M (FY2024) and $4.1M (Q2 2025), and began installing hail nets in hail-prone areas (2017).\[48\]\[49\]\[50\]\[51\]
- **Modelling implication:** at a dealership, nearly all of the loss sits in vehicle inventory. That inventory is highly time-variable (lot counts of 400–1,000 at the stores above), so model it as its own exposure layer with a 1.00 in damage threshold rather than folding it into building value.

## 5. Secondary wind/tornado findings
- **Walmart DC, Sanger, Sep 21, 2025:** a 40–50 ft roof breach while the building was occupied.\[52\]
- **Madix, Terrell, May 28, 2024:** severe roof and wall failure at the receiving dock.\[38\]
- **Sears warehouse, Garland, Oct 20, 2019:** EF2; a nearby newly built warehouse collapsed.\[39\]
- **NexPoint Cutter's Point, Richardson, Oct 20, 2019:** tornado casualty loss of about $7.8M (10-K, snippet).\[16\]
- **Garland/Rowlett EF4, Dec 26, 2015:** an apartment complex near Locust Grove Rd was heavily damaged and one building flattened (Wikipedia, citing NWS).\[53\]
- **TI Sherman, June 2025:** a trailer flipped by a tornado (NOAA 1278159, via contractor).\[36\]
- **Peterbilt Denton area:** gusts of 82 mph (2014) and 60–68 mph (2025) at the Denton airport.\[29\]\[31\]

## 6. Consolidated asset table (CSV-ready)

| id | category | subtype | name | owner | address | county | lat | lon | coord_source | size | year_built | value_anchor | hail_event_date | max_hail_in | distance_km | storm_events_id | tier | damage_summary | sources |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | community | master_planned_hoa | Woodbridge | Woodbridge HOA | Sachse/Wylie TX | Dallas;Collin | | | geocode_needed | homes_unknown | 1990s-2020s (unverified) | | 2016-04-11;2016-03-23 | 5.25;2.00 | TBD | 633035;628750;625706 | A_city/B | city-wide roof damage, Wylie 80% of homes | WFAA 2017; NBC DFW 2022; IIBEC/RICOWI 2017; contractor pages |
| C2 | community | master_planned_hoa | Birmingham Farms | HOA | Wylie TX | Collin | | | geocode_needed | unknown | unknown | | 2016-04-11 | 5.25 | TBD | 633035 | A_city | as C1 | as C1 |
| C3 | community | master_planned_hoa | Light Farms | HOA | Celina TX | Collin;Denton | | | geocode_needed | unknown | unknown | | 2024-05-28 | 2.50 | TBD | TBD | B_pending | roofs hit (contractor claim) | firemansroofingtexas.com |
| C4 | community | master_planned_hoa | Mustang Lakes | HOA | Celina TX | Collin | | | geocode_needed | unknown | unknown | | 2024-05-28 | 2.50 | TBD | TBD | B_pending | as C3 | as C3 |
| M1 | community | multifamily | Chisholm Place | unknown | Alma Dr near W Park Blvd, Plano TX | Collin | | | geocode_needed | units_unknown | unknown | | 2016-03-23 | 1.75 | TBD | 625147 | A_news_provisional | apartment windows broken | WFAA 2016 (snippet) |
| D1 | dealership | franchised | Subaru of Plano | independent | 1555 Dallas Pkwy, Plano TX 75093 (Cars.com) | Collin | | | geocode_needed | ~400 cars | | | 2017-03/2017-04-21 | golf ball | TBD | 695483? | A | $4M to 311 cars; $0.5M building; $240k deductible | Insurance Journal/Reuters 2017; NBC DFW 2017 |
| D2 | dealership | franchised | Pat Lobb Toyota of McKinney | Pat Lobb | 3350 S Central Expy, McKinney TX 75070 (Toyota.com) | Collin | | | geocode_needed | ~1,000 cars | | | 2017-03 (pre-03-31) | TBD | TBD | TBD | A | ~1,000 vehicles hit | CBS Texas 2017 |
| D3 | dealership | franchised | Toyota of Plano | independent | Plano TX | Collin | | | geocode_needed | | | | 2016-03-23 | 1.75+ | TBD | 625147 | A | 600 damaged, 100+ possibly totaled | Dallas Morning News 2016 |
| D4 | dealership | franchised | Huffines Hyundai Plano / CDJR Plano | Huffines Auto Group | Plano TX | Collin | | | geocode_needed | | | | 2016-03-23;2017-04-21 | 1.75+ | TBD | 625147;695483 | A | 3,000 (5 stores, 2016); ~1,200 (2017) | DMN 2016; WFAA 2017; Automotive News 2016 |
| D5 | dealership | public_group | Asbury McDavid stores (2) | Asbury Automotive | Plano Pkwy, Plano TX | Collin | | | geocode_needed | all inventory | | | 2017-04-21 | TBD | TBD | 695483 | A | $15-26M; retained ~$1-1.5M | Asbury Q1/Q2 2017 calls; F&I Magazine |
| D6 | dealership | franchised | Mears Mazda Volvo | independent | Lubbock TX | Lubbock | | | geocode_needed | 500+ cars | | | unknown | TBD | TBD | TBD | A_date_missing | 500+ vehicles, $4-8M | EverythingLubbock (snippet) |
| D7 | dealership | auction | Manheim Dallas | Cox Automotive | W Kiest Blvd area, Dallas TX (verify) | Dallas | | | geocode_needed | 100+ acres; 17,000 cars | | | 2026-04-25/26 | TBD | TBD | TBD | A | 17,000 cars hit; ~$3M one consignor | DMN 2026; WFAA 2026 |
| P1 | plant | heavy_mfg | Peterbilt Denton | PACCAR | Denton TX | Denton | 33.2020 | -97.1759 | previous_pass (unverified) | 700,000+ sq ft; 238 ac | | | 2014-04-03;2017-03-26 | 4.25 | TBD | 510755;511635 | B_pending | none documented; 82 mph gust 2014 | NOAA snippet; contractor pages |
| P2 | plant | logistics_dc | Walmart DC Sanger | Walmart | Sanger TX | Denton | | | geocode_needed | unknown | | | 2025-09-21 | 2.00 (reported) | TBD | TBD | wind_A/hail_B_pending | 40-50 ft roof hole | DMN 2025; FOX 4; Burns & Wilcox |
| P3 | plant | heavy_mfg | Texas Instruments Sherman | Texas Instruments | Sherman TX | Grayson | | | geocode_needed | unknown | | | 2025-03-25;2024-05-09 | 2.00 | TBD | 1243538;1243537;1188411 | B_pending | trailer flipped by tornado June 2025 | contractor citing NOAA 1278159; KXII 2025 |
| P4 | plant | heavy_mfg | Caterpillar (Sherman or Denison) | Caterpillar | Grayson Co. TX | Grayson | | | geocode_needed | unknown | | | 2025-03-25 | 2.00 | TBD | 1243538 | B_pending | none documented | as P3 |
| P5 | plant | logistics_dc | Madix warehouse | Madix | Terrell TX | Kaufman | | | geocode_needed | unknown | | | none | | | | wind_only | receiving area roof peeled | WWD 2024 |

## 7. What's missing and what to search next
1. **NOAA lat/lon for every event.** Download NCEI StormEvents_details CSVs for 2014, 2016, 2017, 2024, 2025 and 2026. Filter on Denton, Collin, Dallas, Grayson and Lubbock counties with hail ≥1.00 in, then compute distances to geocoded assets. This step alone converts the B-pending entries to B or rejects them. It also resolves the 511635 vs. 510755 Denton conflict: one snippet says "close to $5 billion" and another says $500M, so treat both as unverified.\[29\]\[30\]
2. **Geocoding.** Pull the dealership and plant addresses from company sites, then the parcel and market value from Collin CAD, DCAD, Denton CAD and Grayson CAD. No value anchors were gathered in this pass.
3. **Asbury store identity.** Check the Asbury FY2017 10-K property list or the April 2017 Dallas Morning News coverage for the two Plano Parkway stores.
4. **Subaru of Plano date conflict.** Reuters says March 2017; NBC DFW reports all 400 cars damaged after April 21, 2017. This may be two separate events.\[22\]\[40\]
5. **Multifamily.** Search IRT, MAA and Camden 10-Qs for "hail" together with "Dallas." Search Texas appellate appraisal and insurance opinions for "apartments" with "hail" and "Collin County." Confirm Chisholm Place's owner and unit count in Collin CAD.
6. **Community sizes.** Pull HOA home counts from the Woodbridge, Birmingham Farms and Light Farms HOA documents (Collin CAD subdivision plats). Look for HOA re-roofing or amenity-repair notices from 2016 and 2024.
7. **Plants.** Search the Denton Record-Chronicle for 2014 hail coverage of Peterbilt, and Grayson County news on the March 25, 2025 hail at TI and Caterpillar. Search PACCAR and TI 10-Qs for "hail."
8. **Mears Mazda Volvo date.** Retrieve it from the KAMC/EverythingLubbock archive, or by searching "Mears Mazda Volvo hail."

## Sources

1. [Severe weather slams Dallas-Fort Worth Metroplex injuring 1, damaging Walmart warehouse and flipping trucks](https://www.aol.com/articles/severe-weather-slams-dallas-fort-103516580.html)
2. [Wylie TX Roofing & Hail Damage Restoration](https://americanprimegc.com/wylie-storm-restoration-roofing/)
3. [Texas Roofing Deductible Law: Wylie Homeowner Guide](https://www.wbroofing.com/texas-roofing-deductible-law-wylie/)
4. [New Wylie 911 call center now has storm shelter after historic 2016 hail storm](https://www.wfaa.com/article/news/local/wylie-911-call-center-has-storm-shelter-after-historic-2016-hail-storm/287-eb475bfe-c3e6-473a-a2fe-614a6319fbf8)
5. [One year ago: Hail storm slammed Wylie](https://www.wfaa.com/article/news/one-year-ago-hail-storm-slammed-wylie/287-430227386)
6. [RICOWI 2016 Hail Investigation Program: Preliminary Results](https://iibec.org/wp-content/uploads/2017-cts-herzog-kouba.pdf)
7. [New 911 Audio Captures Chaos As Historic Hailstorm Hit Wylie, Texas in 2016](https://www.nbcdfw.com/news/local/new-911-audio-captures-chaos-as-historic-hailstorm-hit-wylie-in-2016/2938879/)
8. [Celina Texas Roofing Services - Fireman’s Roofing and General Contractors LLC](https://firemansroofingtexas.com/celina-texas-roofing-services/)
9. [List of tornadoes in the outbreak of May 25%E2%80%9327, 2024](https://en.wikipedia.org/wiki/List_of_tornadoes_in_the_outbreak_of_May_25%E2%80%9327,_2024)
10. [Ceilings Collapse at Hail-Damaged Homes in Wylie - NBC 5 Dallas-Fort Worth](https://www.nbcdfw.com/news/local/Ceilings-Collapse-at-Hail-Damaged-Homes-in-Wylie-376151601.html)
11. [Roofing Companies in Wylie TX](https://roofexperts.com/roofing-wylie-tx/)
12. [Damage Cost from Texas Spring Hail Storms at Nearly \$700M: CoreLogic](https://www.insurancejournal.com/magazines/mag-features/2016/07/25/420542.htm)
13. [Hail repairs begin in Plano after wild storm](https://www.wfaa.com/article/news/local/collin-county/hail-repairs-begin-in-plano-after-wild-storm/287-99876249)
14. [Plano Roofing & Storm Restoration](https://americanprimegc.com/plano-storm-restoration-roofing/)
15. [Hail Damages Hundreds Of Units At Plano Apartment Complex](https://www.cbsnews.com/amp/texas/news/hail-damages-hundreds-of-units-at-plano-apartment-complex)
16. [NexPoint Residential Trust, Inc. - Form 10-K - FY2019](https://www.sec.gov/Archives/edgar/data/1620393/000156459020005798/nxrt-10k_20191231.htm)
17. [NexPoint Residential Trust, Inc. (Form: 10-K, Received: 03/15/2017 06:11:03)](https://content.edgar-online.com/ExternalLink/EDGAR/0001564590-17-004340.html?hash=ecfb1df33859926baf22b27d41597ff1b75bd1febfd2e1bca9c31c99e822cfd4&dest=nxrt-ex1012_726_htm)
18. [10-K](https://www.sec.gov/Archives/edgar/data/922864/000092286416000078/a201510-k.htm)
19. [KBS Legacy Partners Apartment REIT, Inc. - Form 10-K - FY2015](https://www.sec.gov/Archives/edgar/data/0001469822/000146982216000065/kbslegacy201510k.htm)
20. [NexPoint Residential Trust, Inc. - Form 10-K - FY2020](https://www.sec.gov/Archives/edgar/data/1620393/000156459021007197/nxrt-10k_20201231.htm)
21. [Wednesday's D-FW hailstorms may have damaged 50,000 vehicles](https://www.dallasnews.com/business/autos/2016/03/24/wednesday-s-d-fw-hailstorms-may-have-damaged-50000-vehicles)
22. [Hail Damages Thousands of Cars in Plano](https://www.nbcdfw.com/news/local/hail-damages-thousands-of-cars-in-plano/17705/)
23. [Plano recovers from Friday's hail storm](https://www.khou.com/article/news/local/texas/plano-recovers-from-fridays-hail-storm/285-433911405)
24. [Plano recovers from Friday's hail storm](https://www.wfaa.com/article/news/plano-recovers-from-fridays-hail-storm/433858327)
25. [Asbury Maintains \$1,500 PRU, Goes Digital in Q1](https://www.fi-magazine.com/news/asbury-maintains-1500-pru-goes-digital-in-q1)
26. [Asbury Automotive Group (ABG) Q2 2017 Earnings Call Transcript & Audio](https://stockanalysis.com/stocks/abg/transcripts/113717-q2-2017/)
27. [Asbury Automotive Group (ABG) Q1 2017 Earnings Call Transcript & Audio](https://stockanalysis.com/stocks/abg/transcripts/113718-q1-2017/)
28. [Car dealerships still deal with the aftermath of Lubbock hailstorms](https://www.everythinglubbock.com/news/local-news/car-dealerships-still-deal-with-the-aftermath-of-lubbock-hailstorms/)
29. [Denton TX Roofing & Storm Damage Repair](https://americanprimegc.com/denton-storm-restoration-roofing/)
30. [Storm Events Database - Event Details](https://www.ncei.noaa.gov/stormevents/eventdetails.jsp?id=511635)
31. [Hail Damage Repair Denton TX](https://dgcollision.com/hail-damage-repair-denton/)
32. [Tornado in Denton County overturns 18-wheel semi-tractor trailers, causes more damage](https://www.dallasnews.com/news/weather/2025/09/21/one-person-hurt-and-a-trail-of-damage-reported-after-strong-storms-pound-north-texas/)
33. [Intel](https://www.burnsandwilcox.com/insights/severe-storm-tears-through-warehouse-roof-disrupts-operations/)
34. [Storm Damage in Denton, TX — Hail, Wind & Tornado History](https://periliq.com/storm-history/state/texas/denton/)
35. [Damaging hail pummels Sherman, Denison Tuesday night](https://www.kxii.com/2025/03/26/damaging-hail-pummels-sherman-denison-tuesday-night/)
36. [Sherman TX Roofing & Storm Restoration](https://americanprimegc.com/sherman-storm-restoration-roofing/)
37. [All hail reports near Sherman, Texas in 2025 (33.63566, -96.60888)](https://www.stormersite.com/hail_reports/sherman_texas/2025)
38. [Severe Storms in Texas Pummel Warehouse with 'Extensive Damage'](https://wwd.com/sourcing-journal/logistics/texas-storms-warehouse-terrell-madix-distribution-center-heavy-winds-storm-extensive-damage-store-fixtures-1238835098/)
39. [Tornado outbreak of October 20%E2%80%9322, 2019](https://en.wikipedia.org/wiki/Tornado_outbreak_of_October_20%E2%80%9322,_2019)
40. [Insurers Pummeled by Car Dealers' Claims for Hail-Damaged Vehicles](https://www.insurancejournal.com/news/national/2017/07/24/458627.htm)
41. [Hail Damages Every Vehicle At McKinney Dealership](https://www.cbsnews.com/amp/texas/news/hail-damages-every-vehicle-at-mckinney-dealership)
42. [Hail storm leaves 400 vehicles damaged at Texas dealership](https://www.kwtx.com/content/news/Hail-storm-leaves-400-vehicles-damaged-at-Texas-dealership-477646253.html)
43. [Henderson car dealership sees major hail damage](https://www.cbs19.tv/article/weather/severe-weather/recovery-efforts-continue-in-henderson-after-hail/501-71015eac-3961-45b7-bb3e-287d6c7389e0)
44. [GROUP 1 AUTOMOTIVE INC - Form 10-K - FY2015](https://www.sec.gov/Archives/edgar/data/0001031203/000103120316000045/a2015form10-k.htm)
45. [GROUP 1 AUTOMOTIVE INC - Form 10-K - FY2014](https://www.sec.gov/Archives/edgar/data/0001031203/000103120315000009/a2014form10-k.htm)
46. [GROUP 1 AUTOMOTIVE INC - Form 10-K - FY2013](https://www.sec.gov/Archives/edgar/data/0001031203/000103120314000010/a2013form10-k.htm)
47. [GROUP 1 AUTOMOTIVE INC - Form 10-K - FY2019](https://www.sec.gov/Archives/edgar/data/1031203/000103120320000006/a2019form10-k.htm)
48. [Hail rains on Sonic's profits](https://www.autonews.com/article/20170501/RETAIL07/170429794/hail-rains-on-sonic-s-profits)
49. [February 12, 2025 Sonic Automotive Reports Fourth Quarter](https://d1io3yog0oux5.cloudfront.net/_0f2d60f582c5cda8fa955d619f5f524a/sonicautomotive/news/2025-02-12_Sonic_Automotive_Reports_Fourth_Quarter_and_Full_326.pdf)
50. [Sonic Automotive Reports Second Quarter 2024 Financial Results :: Sonic Automotive, Inc. (SAH)](https://ir.sonicautomotive.com/news-events/press-releases/detail/319/sonic-automotive-reports-second-quarter-2024-financial)
51. [Sonic Automotive Earnings: Record \$3.7B Revenue as Major Jaguar Land Rover Acquisition Adds \$500M Annual Sales](https://www.stocktitan.net/news/SAH/sonic-automotive-reports-second-quarter-2025-financial-7t3supqt3yf5.html)
52. [Dallas weather: Severe weather damages buildings, critically injures 1](https://www.fox4news.com/news/dallas-weather-scattered-storms-strong-winds-expected)
53. [2015 Garland tornado](https://en.wikipedia.org/wiki/2015_Garland_tornado)
