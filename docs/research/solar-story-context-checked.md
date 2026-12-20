# Solar story context: statements of the Claude Research report checked at their sources

Date: 2026-12-18. Checked by: an agent (Sonnet 5.5, subagent of the design session), reviewed by the design session.

Report checked: docs/research/deep-research/solar-story-context-2026-12-18.md (answer to solar-story-context-research-prompts.md), kept unedited. The report says most of its facts were read from search snippets; each statement below was looked up on the cited page, or on one other primary page where the cited one would not open.

Scope: the nine groups requested for chapter 8 "Past storms" and the context lines of chapters 5 and 7 of the Texas hail and wind risk story: Midway (M), Fighting Jays (F), Old 300 and the Cutlass plants (O), Texas Solar Nova (N), kWh Analytics (K), GCube (G), broker statements (B), standards and stow (T), wind and tornado cases (W). Everything else in the report was skipped.

Method: pages fetched with curl (browser User-Agent) and read as text, PDFs with pdftotext; pages that returned HTTP 403 were read with WebFetch, which summarises, and the row says so. Downloads sat in a scratch folder and were deleted afterwards. Quotes are short and verbatim from the page text. Tags:

- **[S]** confirmed at the source (quote given).
- **[L]** lead: source found but it only partly supports the statement, or only a secondary source says it.
- **[I]** inferred from [S] facts, not stated by any source.
- **not confirmed**: the page could not be opened or the fact was not found.
- **contradicted**: the source says otherwise (none found; where a source differs in wording or number, the note gives both).

Private persons are not named; article authors are omitted on purpose.

## Summary by tag

- [S]: 32
- [L]: 5
- not confirmed: 2
- [I]: 1
- contradicted: 0
- Total statements: 40

Cross-cutting cautions:

1. No owner of Midway, Fighting Jays or Nova has published a module count, a dollar loss or an outage length that was found. Every damage and loss number comes from insurers, brokers, test labs, vendors or the press.
2. The stow evidence is vendor-written: the Fort Bend study was done by VDE Americas for Array Technologies, the Nova case study by Clearway and Nextpower. The SRA 2025 labels the Fort Bend sites A, B, C; the plant names come only from the pv magazine USA guest post.
3. Midway has four loss figures ($70, $70-80, $75+, $85 million) and two capacities (178, 182 MW). A story must say "reported" and give a range.

### 1. Midway Solar (May 2019)

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| M1 | Midway Solar, Pecos County: EIA plant ID 61368, 182 MW (EIA-860M, Nextracker), 178 MW in trade press | [S] | https://www.gridinfo.com/plant/midway-solar-tx/61368 | "Plant Name Midway Solar - TX (61368) … Nameplate Capacity 182 MW"; "Midway Solar - TX Plant Owners … 174 Power Global Corp. … 100.00%" (data "from the 2025 EIA 860 Report") | gridinfo republishes EIA-860; eia.gov itself not opened. Initial operation "December 2018". Owner shown is the 2025 EIA-860 owner, not necessarily the 2019 owner. 178 MW is what pv magazine USA, Alesco, Gallagher and the Houston Chronicle write; VDE and Nextracker write 182 MW. Use 182 MW (EIA). |
| M2 | Midway: hail damage in May 2019 (no exact day) | [S] | https://www.ampacity.com/wp-content/uploads/2023/12/Nextracker_Whitepaper_RiskMitigation_Part1_November-2020.pdf | "In May 2019, the 182 MW Midway Solar generating facility, located near Fort Stockton, Texas, experienced one of the biggest losses to date in the renewable energy insurance market" | VDE Americas also writes "In May 2019 … damaging hail over the 182 MW-rated Midway Solar farm" (statement of qualifications, Section on hail). No source opened gives the day. |
| M3 | Midway: more than 400,000 modules damaged | [S] | https://www.vde.com/resource/blob/2379576/a2c3be4c1b2e59cf4b83effe31894111/statement-of-qualifications-data.pdf | "According to insurance industry reports, severe hail damaged more than 400,000 solar modules at the 600-hectare site" | Second-hand ("insurance industry reports"); the Houston Chronicle (28 Mar 2024) and pv magazine USA (9 Mar 2021) repeat it. Owner has published no count. Say "reported". |
| M3b | Midway: 400,000 of the plant's 685,000 modules (denominator) | [L] | https://www.alescorms.com/news/the-solar-industry-weathers-a-storm | "damaged or destroyed 400,000 of the plant's 685,000 modules ; the insurance losses totalled USD85m" | Brokers only (Alesco 29 Mar 2023; Gallagher page gives the same wording). No primary source for the 685,000. Also "damaged or destroyed", not "damaged". |
| M4a | Midway: insured loss $70-80 million | [S] | https://www.ampacity.com/wp-content/uploads/2023/12/Nextracker_Whitepaper_RiskMitigation_Part1_November-2020.pdf | "losses associated with this weather event were on the order of $70M to $80M" (footnote 2: Insurance Insider, October 2019, "Texas Hailstorm Set to Generate $70mn-$80mn Solar Loss") | VDE: "insured losses of $70 million to $80 million". An insurance-press estimate (Oct 2019), not an owner or insurer statement. Nextracker also says the risk was "100% underwritten by GCube". |
| M4b | Midway: $85 million | [S] | https://www.alescorms.com/news/the-solar-industry-weathers-a-storm | "the insurance losses totalled USD85m" | Brokers (Alesco, Gallagher specialty page) say USD 85 m; no source given on the page. Differs from M4a. |
| M4c | Midway: "exceeding $75 million" (Houston Chronicle) | [S] | https://www.houstonchronicle.com/business/energy/article/large-houston-solar-farm-suffers-extensive-hail-19371591.php | "damaged more than 400,000 panels at the 178-megawatt Midway Solar project in 2019 resulted in insurance losses exceeding $75 million" | Houston Chronicle, 28 March 2024 (the report says 29 March, the print date). News press. Another page says $70 million: pv magazine USA, 9 Mar 2021, "insurance losses totaling $70 million"; PVEL 2021: "a record-breaking $70MM USD in hail damages in 2019" (no plant named). Four figures, none from the owner: say "reported at $70 to $85 million". |

### 2. Fighting Jays Solar (15-16 March 2024)

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| F1 | Fighting Jays Solar, Fort Bend County: EIA ID 62945, AP Solar 2 LLC, owner CIP and AP Solar Holdings, 350 MW | [S] | https://www.gridinfo.com/plant/fighting-jays-solar-project/62945 | "Plant Name Fighting Jays Solar Project (62945) … Utility AP Solar 2, LLC … Location Fort Bend County … Nameplate Capacity 227.5 MW … DC Net Capacity 350 MW"; Houston Chronicle: "can produce 350 megawatts" | EIA-860 nameplate is 227.5 MW (AC); DC 350 MW; the owner CIP quotes 350 MW (Houston Chronicle). The project's plants.json uses 227.5 MW. Owners: POWER (7 Dec 2024, contributed content): "owned through a joint venture by Copenhagen Infrastructure Partners and AP Solar Holdings LLC". The report's 440 MW (Erthos) not checked. |
| F2 | Fighting Jays: hail storm 15-16 March 2024 | [S] | https://www.houstonchronicle.com/business/energy/article/large-houston-solar-farm-suffers-extensive-hail-19371591.php | "Copenhagen Infrastructure Partners confirmed its Fighting Jays Solar project was damaged by hail on March 15"; kWh Analytics SRA 2025: "The first major storm struck on March 15 at about 5:00 p.m. … A second, more severe storm hit around 2:30 a.m. March 16" | Two storms overnight. pv magazine USA (8 Jan 2025): "Old 300 and Fighting Jays experienced 75 to 100 mm hail on March 16" (radar estimate; SRA says radar tends to overestimate). |
| F3 | Fighting Jays: damage wording ("thousands of panels") | [S] | https://abc13.com/post/fighting-jays-solar-farm-guy-texas-fort-bend-county-tx-hailstorm/14559628/ | "A hailstorm hammered thousands of solar panels at a Fort Bend County farm" | Houston Chronicle headline: "suffered extensive hail damage". No count of modules, share of plant or cost from the owner. |
| F4 | Fighting Jays: operating at reduced capacity | [S] | https://www.houstonchronicle.com/business/energy/article/large-houston-solar-farm-suffers-extensive-hail-19371591.php | "The damaged solar farm continues to operate safely at a reduced capacity as its owners assess the impact of the storm" | CIP spokesperson, as of 28 March 2024. No later outage length found; the report's "operational again by June 2024" is unsourced and was not checked. |
| F5 | Fighting Jays: policy "included a $50M sub-limit" (Insurance Insider via POWER) | [L] | https://www.powermag.com/best-practices-for-mitigating-hail-damage-to-solar-projects/ | "Insurance Insider recently reported that the policy of the solar farm included a $50M sub-limit. Whether that sub-limit amount will cover the full loss incurred is unclear." | POWER page is contributed content (7 Dec 2024) relaying a paywalled insurance-press report that was not opened. Descartes Underwriting case study (descartesunderwriting.com/case-studies/...) also says "$50 million sub-limit for hail damage" but is a vendor page. Houston Chronicle: CIP "didn't answer questions about expected insurance losses". No loss figure exists. |

### 3. Old 300, Cutlass I and II (same storm)

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| O1 | Old 300, Cutlass I and II (same storm): all in 52 degree hail stow | [S] | https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/ | "All three projects integrate 2-mm glass-on-2-mm glass modules and use Array Technologies trackers, and thus were in 52° hail stow" | Guest post by VDE Americas for Array Technologies (a vendor-commissioned forensic study). SRA 2025 (opened) says "All hail stow angles were 52°" but labels the sites A, B, C, not by name; the names come only from the pv magazine USA piece. Within 10 miles of Fighting Jays per SRA. Not independently verified (no plant record). |
| O2 | Old 300: about 40 modules damaged that failed to stow | [S] | https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/ | "Old 300 suffered minor damage due to wind-blown objects and a tracker motor issue that left about 40 modules unstowed" | Differs from the report's wording: the source says about 40 modules were left unstowed, with "minor damage"; it does not say 40 were damaged. SRA 2025: "minor damage due to flying debris and a known tracker motor issue that prevented one set of rows from stowing properly … unstowed modules sustained hail damage, while stowed modules did not". Use "about 40 modules stayed unstowed". |
| O3 | Cutlass I and II: no damage | [S] | https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/ | "Cutlass I and II reported no damage" | Reported by operators to VDE. Radar-estimated hail: Cutlass I 40-50 mm (15 Mar), Cutlass II 50-75 mm; SRA says Cutlass II (its Site B) was "under construction and already in hail stow". |

### 4. Texas Solar Nova 1 and 2 (5 June 2025)

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| N1 | Texas Solar Nova 1 and 2, Kent County: EIA IDs 65654 and 65660, 252 MW and 200 MW (452 MW), Clearway | [S] | https://www.gridinfo.com/plant/texas-solar-nova-1/65654 | "Texas Solar Nova 1 (65654) … Kent County, TX … Nameplate Capacity 252 MW"; Nova 2 page (/texas-solar-nova-2/65660): "Nameplate Capacity 200 MW"; kWh Analytics page: "Clearway's 452 MW Texas Solar Nova sites" | The press says "near Lubbock"; the plants are in Kent County (Spur). Clearway owner statement is on the kWh Analytics page; gridinfo found no owner record. |
| N2 | Nova: hail outbreak on 5 June 2025 | [S] | http://pv-magazine-usa.com/2026/12/02/automated-hail-stow-keeps-solar-damage-under-0-02-across-452-mw-in-west-texas-project/ | "performed during a severe weather outbreak on June 5, 2025"; "hail up to 5 inches near Lubbock" | kWh Analytics page says only "In June 2025". The 5-inch hail was reported near Lubbock (about 100 km away), not measured at the plants [I]. In the study's own radar table Nova 1 shows a maximum of 42 mm on 30 Apr 2025, not on 5 June (plants.json): do not write "5-inch hail hit the plants". |
| N3 | Nova: trackers stowed at 60 degrees before the hail | [S] | https://kwhanalytics.com/industry-reports/resilient-power-report-2026/ | "Nextpower trackers with Hail Pro technology automatically stowed the panels to 60 degrees before the hail hit." | Case study written by Clearway and Nextpower (the tracker vendor). pv magazine USA: stowed "based on forecast and operator-configured triggers, remaining stowed for roughly three hours". |
| N4 | Nova: fewer than 200 modules damaged, no insurance claims | [S] | https://kwhanalytics.com/industry-reports/resilient-power-report-2026/ | "Fewer than 200 modules, less than 0.018% of the modules across the assets, were damaged, and no insurance claims were filed." | Vendor case study, chosen as a success. 200 of 1,097,778 is 0.0182 %, so "less than 0.018 %" is a rounding; pv magazine USA headline says "under 0.02%". Say "fewer than 200 modules". |
| N5 | Nova: 1,097,778 modules in total | [L] | http://pv-magazine-usa.com/2026/12/02/automated-hail-stow-keeps-solar-damage-under-0-02-across-452-mw-in-west-texas-project/ | "fewer than 200 modules were damaged out of 1,097,778 installed modules, or less than 0.018% of the total count" | Only pv magazine USA (2 Dec 2026) gives the count; the kWh Analytics page says "more than a million solar modules". Original PDF report not opened. |

### 5. kWh Analytics and GCube

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| K1 | kWh Analytics SRA 2025: hail 6% of loss incidents, 73% of loss amounts | [S] | https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf | "hail accounts for 73% of total financial losses despite representing only 6% of loss incidents — an 8% increase from previous years" | Article "Hail Accounts for 73% of Total Losses by Damage Amount, Despite Representing Only 6% of Loss Incidents", published June 2025, from kWh Analytics' own loss database (an insurer-side database, not a sample of all US plants). |
| K2 | kWh Analytics 2026: 2 mm/2 mm glass no longer enough for 52% of the contiguous US | [L] | https://www.pv-magazine.com/2026/05/14/solar-industry-faces-rising-risks-from-fires-and-battery-faults/ | "standard 2 mm glass modules are no longer sufficient for 52% of the contiguous United States to keep risk below an acceptable loss threshold" | pv magazine (14 May 2026) relaying kWh Analytics and GroundWork Renewables. The source says "standard 2 mm glass modules", not "2 mm/2 mm". The SRA 2026 itself and its press release (solarplaza copy has no 52%) were not found with the figure. |
| G1 | GCube (Dec 2023): hail 54.21% of incurred losses, average about USD 58.4 million per claim | [S] | https://tmgx.com/insights/news/solar-industry-in-urgent-need-of-practical-solutions-to-existential-hail-threat | "hail claims now average around USD 58.4 million per claim and account for 54.21% of incurred costs of total solar loss claims" | GCube press release, 6 Dec 2023, "Hail No!", five years of GCube data (copy hosted by TMGX). Caution: an average of $58.4 million per hail claim is hard to square with Midway at $70-85 million as the largest loss ever, and Nextracker quotes GCube's all-claim average as $1 M. Use the 54% share, not the $58.4 million, until GCube's report is read. |
| G2 | GCube via Perry et al. 2025: hail 1.4% of claims by count | [S] | https://www.osti.gov/servlets/purl/2574727 | "the total number of hail claims only accounted for 1.4% of all claims made, indicating that hail-related claims are infrequent but catastrophic" | Progress in Photovoltaics 33 (2025) 1012-1023 (open copy at osti.gov), citing "a 2023 report by GCube" for 54% and 58.4 million. pv magazine (19 Sep 2025) also: "hail damage accounted for just 1.4% of insurance claims … those claims made up 54% of total solar losses". The GCube release itself does not give the 1.4%. |

### 6. Broker statements

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| B1 | Broker statements: premiums up by as much as 400% | [S] | https://pv-magazine-usa.com/2021/03/09/insurance-for-renewable-energy-projects-adapts-to-more-frequent-and-destructive-disasters/ | "premiums increasing by as much as 400% over the past 21 months" | pv magazine USA, 9 Mar 2021. Alesco: "rates increased by around 20%-50% for convective storm damage, but in some unique cases jumped as much as 400% over 18 months". The typical rise was 20-50%; 400% is the extreme. VDE: "premiums increased by as much as 400%". |
| B2 | Broker statements: reduced hail sub-limits | [S] | https://www.alescorms.com/news/the-solar-industry-weathers-a-storm | "insuring solar panels against hail damage is now more expensive and granular, with reduced sub-limits for hail cover" | Alesco, 29 Mar 2023 (Gallagher has the same wording). AM Best's $10-15 million example was not opened. |
| B3 | Broker statements: deductibles of $500,000 or higher in Midwest and Texas (2026) | [S] | https://www.hubinternational.com/blog/2026/07/how-solar-developers-can-protect-projects-from-hail-damage/ | "In the highest-exposure markets (Midwest and Texas), deductibles have reached $500,000 or higher"; "even well-mitigated projects may still carry sub-limits tied to SCS exposures" | HUB International blog, 16 July 2026. curl got HTTP 403; read through WebFetch, which returned these quotes. A broker marketing page. |

### 7. Standards and stow

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| T1 | IEC 61215 hail test: 25 mm ice ball at 23 m/s | [S] | https://www.pvel.com/wp-content/uploads/PVEL_White-Paper_Hail-Stress-Sequence-for-PV-Modules.pdf | "Most hail test certifications use laboratory-created ice balls of 25 mm in diameter at 23.0 m/s, which is the minimum IEC 61215 requirement." | PVEL white paper (2021). The IEC standard text is paywalled and was not opened. US DOE FEMP page: "11 ice-ball strikes at 51 mph of 25 mm diameter" (51 mph = 22.8 m/s). |
| T2 | PVEL hail stress sequence (2021): 50 mm ice ball | [S] | https://www.pvel.com/wp-content/uploads/PVEL_White-Paper_Hail-Stress-Sequence-for-PV-Modules.pdf | "Test samples are struck by a 50 mm lab-manufactured ice ball at terminal velocity (32 m/s) in 11 different locations"; "The hail stress sequence, introduced in 2021" | Also: "the impact energy of a 50 mm ice ball is comparable to a natural hailstone as large as 100 mm in diameter". |
| T3 | FM Approvals "Very Severe Hail": 2-inch (50 mm) ice ball | [S] | https://hinarratives.com/wp-content/uploads/sites/176/2021/11/Roof-mounted-PV-Panels.pdf | "Very Severe Hail Area: Class 4 (2 in.; 50 mm diameter ice ball)" | FM Global Data Sheet 1-15, roof-mounted PV (July 2014, interim revision Oct 2014): a rating for roof-mounted panels, not for ground-mounted plants. FM Approvals Q&A (buildgp.com): "In March 2018, FM Global … Data Sheet 1-34 (Hail Damage) was updated and included a new Very Severe Hail (VSH) classification". |
| T4 | Nextracker Hail Pro launched September 2023 | [S] | https://investors.nextracker.com/news/news-details/2023/Nextracker-Unveils-Next-Generation-Tech-Suite-to-Address-Hail-Undulating-Terrain-and-Rapidly-Changing-Atmospheric-Conditions/default.aspx | Release dated September 5, 2023: Nextracker "will be unveiling a suite of next-generation innovations at this year's RE+ 2023"; "Hail Pro leverages the inherent features of Nextracker's flagship NX Horizon" | curl got HTTP 403; read through WebFetch (quotes as returned). The page announces it; it does not say when sales began, so write "announced". The report's "deployed on over 75 GW including 17 GW in hail-prone regions" is not on the page: it says "shipped more than 75 GW … as of the end of 2022" and has no 17 GW figure (not confirmed). |
| T4b | Nextracker NX Horizon "deployed on over 75 GW … including 17 GW in hail-prone regions" | not confirmed | https://investors.nextracker.com/news/news-details/2023/Nextracker-Unveils-Next-Generation-Tech-Suite-to-Address-Hail-Undulating-Terrain-and-Rapidly-Changing-Atmospheric-Conditions/default.aspx | Page says "shipped more than 75 GW of solar generation as of the end of 2022" | The 17 GW hail-prone figure is not on the page; "shipped" not "deployed". pv-tech copy returned HTTP 403. |
| T5 | Tracker stow angles: 52 (Array), 60 (Nextracker), up to 75 degrees (Nextracker Hail Pro-75) | [S] | https://investors.nextracker.com/news/news-details/2023/Nextracker-Unveils-Next-Generation-Tech-Suite-to-Address-Hail-Undulating-Terrain-and-Rapidly-Changing-Atmospheric-Conditions/default.aspx | Hail Pro-75: "stowing at up to 75 degrees for locations subject to extreme hail"; Array at Fort Bend: "52° hail stow" (pv magazine USA); Nextracker white paper: "facing trackers into the wind at a 60° tilt angle" | Each angle is stated in its own source. kWh 2026 "robust stow" = 70 degrees or more: only via pv magazine (14 May 2026), [L], not counted here. |
| T5b | The range of vendor stow angles is 52 to 75 degrees | [I] | (T5) | (none: three separate sources) | Inferred from the three settings in T5; no source states the range. Other vendors not checked. |

### 8. Wind and tornado cases

| id | Report's statement | Tag | Source opened | Quote | Note |
| --- | --- | --- | --- | --- | --- |
| W1 | Wind: Old 300, Fort Bend (15-16 Mar 2024), minor damage from flying debris, gusts up to 51 and 31 mph | [S] | https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf | "suffering only minor damage due to flying debris and a known tracker motor issue"; storms "with wind gusts up to 51 mph" (15 Mar) and "up to 31 mph" (16 Mar) | The SRA calls it Site C. Modest gusts; the damage came from debris and unstowed rows in hail, so it is a small wind case. |
| W2 | Wind: Lake Placid Solar Power Plant, Highland County, Florida, tornado during Hurricane Milton, Oct 2024 | [S] | https://www.pv-magazine.com/2024/10/17/tornado-rips-through-solar-farm-in-florida/ | "Footage released by Duke Energy shows a swath of solar modules ripped from the single-axis trackers holding them in place. Local weather reports identified the storm as an EF-2 tornado" | pv magazine, 17 Oct 2024. The page writes "Highland County"; the report writes "Highlands". 45 MW grid connection, 63.2 MW of panels. EF-2: see W2b. The tornado "struck before Hurricane Milton made landfall". |
| W2b | Lake Placid tornado rated EF-2 | [L] | https://www.pv-magazine.com/2024/10/17/tornado-rips-through-solar-farm-in-florida/ | "Local weather reports identified the storm as an EF-2 tornado, with winds between 111 and 135 miles per hour." | Rating comes from "local weather reports" relayed by pv magazine; the NWS damage survey was not opened. |
| W3 | Wind: Dunns Bridge I and II, Indiana, 10 Mar 2026, damaged | [S] | https://www.abc57.com/news/nipsco-releases-statement-after-severe-weather-damaged-wheatfield-solar-farm | "On the evening of March 10 … NIPSCO became aware of damage to its Dunns Bridge I and Dunns Bridge II solar facilities in Starke and Jasper counties." | ABC57, 11 Mar 2026, utility statement. Only "damage" is stated. The EF-1 rating and "destroyed" come from advocacy blogs that were not opened (not confirmed); the report itself says so. |
| W4 | Wind: Pioneer Solar, Bennett, Colorado, tornado 18 May 2025, panels "ripped and bent" | not confirmed | https://www.cpr.org/2025/05/20/tornado-wrecked-colorado-pioneer-solar-farm/ | (none) | cpr.org returned HTTP 403 to curl and to WebFetch; web.archive.org is blocked for the fetch tool. No other primary source tried. |
| W5 | Wind failure modes (insurer view): torsional galloping, liberated modules | [S] | https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf | "Severe winds cause losses through torsional galloping or liberated modules." | kWh Analytics SRA 2025. The report also says no public source gives a cost or damage share for wind or tornado at a US plant; nothing opened contradicts that. |

## Which named plants are in the study's 250

Matched in site/data/assets/plants.json (250 plants) by name, county and EIA plant ID. All seven are in it. Distance is from the plant's point in plants.json to the Fighting Jays point.

| Plant named in the story | In the 250? | Entry | County | MW in file | Distance to Fighting Jays |
| --- | --- | --- | --- | --- | --- |
| Midway Solar | yes | eia-61368 "Midway Solar - TX" | Pecos | 182 MW | 649.4 km |
| Fighting Jays Solar | yes | eia-62945 "Fighting Jays Solar Project" | Fort Bend | 227.5 MW | - |
| Old 300 | yes | eia-64133 "Old 300 Solar Center, LLC" | Fort Bend | 430 MW | 9.8 km |
| Cutlass I | yes | eia-66310 "Cutlass Solar 1 LLC" | Fort Bend | 110.9 MW | 7.1 km |
| Cutlass II | yes | eia-66262 "Cutlass Solar II" | Fort Bend | 202.8 MW | 33.0 km |
| Texas Solar Nova 1 | yes | eia-65654 "Texas Solar Nova 1" | Kent | 252 MW | 665.5 km |
| Texas Solar Nova 2 | yes | eia-65660 "Texas Solar Nova 2" | Kent | 200 MW | 668.7 km |

Notes:

- EIA IDs were checked for Midway (61368), Fighting Jays (62945), Nova 1 (65654) and Nova 2 (65660): they match the gridinfo pages (EIA-860). The report gives no EIA ID for Old 300, Cutlass I or Cutlass II; those three are matched by name and county only [I] (Old 300 Solar Center, LLC; Cutlass Solar 1 LLC; Cutlass Solar II).
- Cutlass Solar II lies about 33 km (20 miles) from Fighting Jays in plants.json, but the SRA 2025 says all three study sites were "within 10 miles of Fighting Jays". Either the file's coordinate is another site or the name match is wrong. Check before drawing Cutlass II as a neighbour on a map.
- Fighting Jays is 227.5 MW in the file (EIA-860 AC); the owner and press say 350 MW (DC). Midway is 182 MW in the file.
- The study's own radar maximum at the plants (plants.json, 2020-2025): Fighting Jays 105 mm on 2024-03-16; Old 300 49 mm on 2024-03-16 (VDE's radar estimate for Old 300 is 75-100 mm: different data, do not mix); Midway 67 mm on 2024-05-01; Nova 1 42 mm on 2025-04-30. The radar window starts in 2020, so it does not cover Midway 2019.

## Usable in the story

Statements tagged [S], with a plain wording a story could use. Keep the attribution words.

- M1: Midway Solar is a 182 MW plant near Fort Stockton in Pecos County, Texas, and is one of the 250 study plants. Source: gridinfo (EIA-860).
- M2: In May 2019 a hailstorm hit Midway Solar. Source: Nextracker white paper; VDE Americas.
- M3: Insurance reports say hail damaged more than 400,000 modules there. Source: VDE Americas statement of qualifications.
- M4a-c: Reported insured losses were between $70 and $85 million (say "reported", give the range). Source: Nextracker; Alesco; Houston Chronicle.
- F1: Fighting Jays Solar, Fort Bend County (EIA plant 62945), is in the study: 227.5 MW AC; its owners describe 350 MW. Source: gridinfo (EIA-860); Houston Chronicle.
- F2: Hail hit Fighting Jays on the night of 15-16 March 2024. Source: Houston Chronicle; kWh Analytics SRA 2025.
- F3: Local TV reported a hailstorm "hammered thousands of solar panels". Source: ABC13 (KTRK), 23 Mar 2024.
- F4: Its owner said it kept operating "at a reduced capacity". Source: Houston Chronicle, 28 Mar 2024.
- O1, O3: Three plants nearby (Old 300, Cutlass I and II) had trackers in 52 degree hail stow; Cutlass I and II reported no damage. Source: pv magazine USA, 8 Jan 2025 (VDE Americas, for Array Technologies).
- O2: At Old 300 about 40 modules stayed unstowed because of a tracker motor fault; the plant had minor damage. Source: pv magazine USA; kWh Analytics SRA 2025.
- N1: Texas Solar Nova 1 and 2 (252 and 200 MW) are in Kent County and in the study. Source: gridinfo (EIA-860); kWh Analytics.
- N2-N4: In June 2025 trackers at Texas Solar Nova stowed to 60 degrees ahead of a severe hail outbreak; fewer than 200 modules were damaged and no insurance claims were filed (say "according to the owner and tracker maker"; hail size at the plants is not known). Source: kWh Analytics Resilient Power Report 2026 page; pv magazine USA, 2 Dec 2026.
- K1: In kWh Analytics’ loss database hail was 6% of loss incidents but 73% of the money lost. Source: kWh Analytics SRA 2025.
- G1: GCube said hail was 54% of incurred solar loss costs over five years (leave out the $58.4 million average). Source: GCube press release, 6 Dec 2023.
- G2: Hail was only 1.4% of claims by number in the same GCube data. Source: Perry et al., Progress in Photovoltaics 2025.
- B1: After Midway premiums rose by as much as 400% in extreme cases (typically 20-50%). Source: pv magazine USA 2021; Alesco 2023.
- B2: Insurers lowered the sub-limits for hail cover. Source: Alesco 2023.
- B3: In 2026 a broker said deductibles in Texas and the Midwest have reached $500,000 or higher. Source: HUB International, 16 Jul 2026.
- T1: The standard IEC 61215 hail test uses a 25 mm ice ball at 23 m/s. Source: PVEL white paper 2021; US DOE FEMP.
- T2: PVEL’s own test since 2021 uses a 50 mm ice ball at 32 m/s. Source: PVEL white paper 2021.
- T3: FM Global’s data sheet asks for a 2-inch (50 mm) ice-ball rating in "very severe hail" areas (for roof panels). Source: FM Global Data Sheet 1-15; FM Approvals Q&A.
- T4, T5: Nextracker announced Hail Pro on 5 September 2023 (stow up to 75 degrees with Hail Pro-75); Array stowed at 52 and Nextracker at 60 degrees. Source: Nextracker release; pv magazine USA; Nextracker white paper.
- W1: At Old 300 the March 2024 storm had gusts of up to 51 mph and caused only minor debris damage. Source: kWh Analytics SRA 2025.
- W2: In October 2024 a tornado ripped a swath of modules off trackers at Duke Energy’s Lake Placid plant in Florida, during Hurricane Milton. Source: pv magazine, 17 Oct 2024.
- W5: Insurers say severe wind damages plants through torsional galloping or modules torn loose. Source: kWh Analytics SRA 2025.

Best two wind or tornado cases for chapter 8: Lake Placid (W2, a real tornado with module loss; EF-2 only as "local weather reports") and Old 300 (W1, Texas, same storm as the rest of the chapter, but minor). Dunns Bridge (W3) can be named as "damaged" with no detail.

## Not usable yet

- M3b (685,000 modules): brokers only; no primary source. Do not give a share of Midway's modules.
- F5 ($50M sub-limit): paywalled insurance press relayed by a contributed article and a vendor page. Do not publish as a fact.
- N5 (1,097,778 modules): one trade page. Say "more than a million modules" (kWh Analytics page) or "fewer than 200".
- K2 (2 mm glass no longer enough for 52% of the US): press report only; the report's "2 mm/2 mm" wording is not the source's.
- W2b (EF-2): "local weather reports" only.
- W4 (Pioneer Solar, Colorado): page could not be opened (cpr.org HTTP 403; archive blocked): not confirmed.
- T4b (17 GW hail-prone): not on the Nextracker page: not confirmed.
- T5b (range 52-75 degrees): an inference; name the three settings instead.
- G1's $58.4 million average per claim: the source says it, but it does not fit Midway at $70-85 million being the largest loss; hold until GCube's report is read.
- Not checked (outside scope): Scottsbluff, the 2022 Texas-wide losses over $300 million, Munich Re and Swiss Re, NOAA Storm Events records for the cases, AM Best, J.S. Held hail size at Midway, the Erthos 440 MW claim, the "operational again June 2024" claim.

## Could not open

- cpr.org/2025/05/20/tornado-wrecked-colorado-pioneer-solar-farm/: HTTP 403 (curl and WebFetch); web.archive.org not allowed for the fetch tool.
- hubinternational.com/blog/2026/07/... and investors.nextracker.com/news/...: HTTP 403 to curl; read through WebFetch.
- pv-tech.org (two pages), onlinelibrary.wiley.com (Perry et al.), instituteforenergyresearch.org: HTTP 403; the Perry paper was read from the open copy at osti.gov.
- reig-us.com IEC guide: HTTP 404; replaced by the PVEL and DOE pages.
- eia.gov: not opened; EIA-860 data read through gridinfo.
- Insurance Insider (Midway Oct 2019, Fighting Jays sub-limit): paywalled, not opened.
- The GCube "Hail No!" report, SRA 2026 and the Resilient Power Report 2026 PDF: not opened; their press pages or press coverage were read instead.
