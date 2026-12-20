# Coastal flooding in Mozambique: statements of the Claude Research report checked at their sources

Date: 2026-12-18. Checked by: Opus 5.5 (subagent of the main session), for review.

Scope: the statements in `docs/research/deep-research/mozambique-coastal-2026-12-18.md` (the report, answering
`mozambique-coastal-research-prompts.md`) that bear on four things: (1) the verdict of its section 3, that coastal
flooding is material regionally but not nationally; (2) event facts a story could use, Idai 2019 at Beira above all;
(3) the open datasets of question 6 and their licences; (4) the sea-level rise projections for the Mozambican coast.
These decide whether stage M15 (coastal and cyclone surge) is added to the plan and whether the public story may name
coastal floods as a hazard. The report is kept unedited. The rest of the report is not checked (list at the end).

Tags follow `mozambique-dikes-checked.md`:

- **[S]** read in the source; a quote of at most 25 words and the place are given.
- **[L]** lead: not opened at the source, with the reason.
- **[I]** the report's own calculation or inference, or one made here.

"Held in part", "not confirmed" or "contradicted" is added where that is the finding. Page numbers are PDF pages.
PDFs were read as text with `pdftotext`; copies are in the session scratch folder only. Three sources the report
cited were blocked here by a Cloudflare check and were read from another copy: the World Bank Climate Risk Country
Profile and the GFDRR schools assessment from Internet Archive captures (6 Dec 2025 and 11 Aug 2023), and the Idai
PDNA from the ILO copy (the GFDRR copy was blocked; the report cites both). Benito et al. 2024 was read through NCBI
E-utilities (`efetch db=pmc`, PMC12885944). Dataset licences were read from the repositories' own metadata (4TU
API, Zenodo API, the Copernicus CDS catalogue API, the CKAN APIs of energydata.info and datasets.wri.org).

Short names of the main sources:

- **DRP**: World Bank / GFDRR, "Disaster Risk Profile: Mozambique", July 2019,
  `https://documents1.worldbank.org/curated/en/845611574234249644/pdf/Disaster-Risk-Profile-Mozambique.pdf`.
- **Benito 2024**: Benito et al., "Stochastic coastal flood risk modelling for the east coast of Africa", npj Natural
  Hazards (2024), doi:10.1038/s44304-024-00010-1, CC BY 4.0, `https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12885944/`.
- **Eilander 2023a**: Eilander et al., NHESS 23, 823–846, "A globally applicable framework for compound flood hazard
  modeling", `https://nhess.copernicus.org/articles/23/823/2023/nhess-23-823-2023.pdf`.
- **Eilander 2023b**: Eilander et al., NHESS 23, 2251–2272, the Sofala compound flood risk pilot,
  `https://nhess.copernicus.org/articles/23/2251/2023/nhess-23-2251-2023.pdf`.
- **Nederhoff 2024**: Nederhoff et al., GMD 17, 1789–1811,
  `https://gmd.copernicus.org/articles/17/1789/2024/gmd-17-1789-2024.pdf`.
- **PDNA**: Government of Mozambique et al., "Mozambique Cyclone Idai Post Disaster Needs Assessment", conference
  version, May 2019, ILO copy `https://www.ilo.org/sites/default/files/wcmsp5/groups/public/@ed_emp/documents/publication/wcms_704473.pdf`.
- **CCKP**: World Bank Group, "Climate Risk Country Profile: Mozambique" (PDF created 6 Jun 2025), archived
  `http://web.archive.org/web/20251206083945/https://climateknowledgeportal.worldbank.org/sites/default/files/country-profiles/17258-WB_Mozambique%20Country%20Profile-WEB.pdf`.

## 1. The verdict: national ratio, regional ranking, Chókwè and Xai-Xai

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| V1 | Annual expected damage to buildings from storm surge is about US$70 million (L02) | [S] | DRP p. 9: "The annual expected damage to building stock is about $70 million each from wind and surge." Modelled, national building stock. |
| V2 | River flooding: average annual loss to buildings US$500 million; 200,000 people exposed per year (L03) | [S] | DRP p. 10, flood table: "AAL … $500 million damage"; population "AAL … 200,000 people exposed"; 1-in-25-year "$1 billion damage". The flood text on the same page says "surface flooding (including urban flood) is not included". |
| V3 | Surge losses are about one seventh of river-flood losses nationally (verdict, section 3) | [I] | 70 / 500 = 0.14, from V1 and V2. Both numbers are from one profile with one exposure and replacement-cost base, but the hazard models differ (V4), so the ratio is indicative. The profile itself warns (p. 4) that it does "not provide sufficient detail for taking final decisions". Rain and river compounding is excluded from the cyclone model (V4). |
| V4 | Method behind V1 and V2 (report: "same model family, like for like") | [S] held in part | DRP p. 5: cyclone and surge "assessed using a record of historical cyclone tracks and wind field modelling, to determine … accompanying water levels along the coast"; p. 4: river flood "estimated at 1km resolution using global meteorological data, global hydrological and flood-routing models", 10,000 simulated years. p. 8: the cyclone analysis "did not take into account the compounding effect of rainfall and/or high river floods". Same exposure and damage-function framework; different hazard models. |
| V5 | About 2 million people a year are affected by cyclone wind and associated surge, together (L01) | [S] | DRP p. 7: "Around 2 million people are affected by cyclone-strength wind and associated storm surge per year, on average." p. 9: "These two (overlapping) effects". No surge-only population. |
| V6 | Sofala, Nampula and Zambézia are the provinces most affected by storm surge (L04) | [S] | DRP p. 9: "Sofala, Nampula and Zambezia are most affected by storm surge." The profile lists them; it does not rank them. The report's order (Zambézia before Nampula) is not in this source. |
| V7 | Benito 2024: Mozambique is the most impacted country on Africa's east coast; coastal (TC surge) EAD 0.13% of GDP, against 0.03% Madagascar and 0.02% Réunion (L08) | [S] | Benito 2024, Results: "Mozambique is the most impacted country in the study area. The EAD in Mozambique is 0.13% of its GDP, and 0.04% of its population is annually exposed". Tides and surge only; no waves, rain or river. |
| V8 | Benito 2024: 0.75 coastal flood events a year from TCs (L09) | [S] | Benito 2024: "Madagascar and Mozambique experience, respectively, 1.5 flood events and 0.75 flood events per year." |
| V9 | Benito 2024: the five most damaging of 11,845 synthetic events all hit Mozambique near Beira; water levels > 4.5 m, extents > 1,000 km², losses > €485 million, > 240,000 people each (L10) | [S] | Benito 2024: "all five make landfall in the surroundings of Beira. All events generate water levels higher than 4.5 m, causing flood extents of >1000 km2"; "losses of >485 million euros and >240k people affected". Synthetic events, not history. |
| V10 | Benito 2024: STORM underestimates South Indian winds, so the risk may be underestimated (L08 notes) | [S] | Benito 2024, Discussion: "STORM underestimates wind speeds in the South Indian basin. This could lead to an underestimation of the storm surges we modelled". |
| V11 | In Sofala, coastal flooding is the largest risk of all flood drivers, despite more widespread river and rain flood hazard (L12) | [S] | Eilander 2023b p. 1 (abstract): "coastal flooding causes the largest risk in the region despite a more widespread fluvial and pluvial flood hazard." p. 10: coastal "EAD of USD 40.53 million"; p. 13: base-case median total EAD "USD 58.03 … million". The "region" is the pilot's model domain around Beira, not the whole province. Global data, CC BY 4.0. |
| V12 | The coastal driver dominates in the most downstream ends of the Pungwe and Búzi estuaries and small coastal areas around Beira (L13) | [S] | Eilander 2023a p. 11: "For most of the model domain, the dominant flood driver during both events is fluvial"; "The coastal flood driver is dominant in the most downstream ends of both estuaries and in small coastal areas around Beira." Events: Idai 2019 and Eloise 2021 hindcasts. |
| V13 | (Added) In the Idai and Eloise hindcasts, direct coastal flooding was a small part of the flooded area | [S] | Eilander 2023a p. 10: "the relatively large fluvial flood driver compared to the coastal flood driver during these two events and the small fraction of the total flood area that is caused by direct coastal flooding". |
| V14 | (Added; report L56) Deltares schools assessment for the World Bank: coastal flooding is the largest driver of classroom damage, 43%, against 37% for river flooding | [S] | Deltares (Briere et al.), "Multi-Hazard Risk Assessment for the Schools Sector in Mozambique", May 2018, archived GFDRR PDF, p. 3: "For conventional classrooms, the highest contribution is from coastal flooding (43%), followed by river flooding (37%), cyclone wind (16%)". Table: RF 800,000, CF 900,000 of 2,125,000 $/year. For schools, coastal is larger than river: the national one-seventh ratio (V3) holds for the DRP building stock, not for every asset class. |
| V15 | Storm-surge risk is concentrated in Zambézia, Nampula, Sofala and Maputo (L36) | [S] held in part | World Bank, "Economics of Adaptation to Climate Change: Mozambique", p. 20: "These damages and costs are mainly concentrated in Zambezia, Nampula, Sofala, and Maputo provinces". The damages are sea-level rise damage and forced migration (DIVA), not storm surge alone. Same page: for Beira and Maputo "relatively small levels of sea level rise dramatically increase the probability of severe storm surge events". |
| V16 | Quelimane has moderate to high risk of flooding from tides, surge and sea-level rise; some sites flood regularly with the tide (L37) | [S] | World Bank 2020, Nacala and Quelimane nature-based flood protection, text version: site 8 Incidua "a moderate to high risk of flooding due to tides, storm surges and sea level rise"; site 2 "prone to regular tidal flooding". Site level, Quelimane only. |
| V17 | Idai: Beira and Chinde cut off by a two-metre tidal surge (L20) | [S] secondary | ACAPS briefing note, 15 Mar 2019, p. 2: "Beira and Chinde have been cut-off from mainland by a two meters tidal surge. (BBC". ACAPS relays the BBC; it is a press report on the day, not a measurement. |
| V18 | At Chókwè coastal flooding is not material (verdict) | [I] | No source in the report or opened here addresses the sea at Chókwè. Inferred from V19 (the dry-season tide reaches just beyond Xai-Xai) and from Chókwè lying far upstream of Xai-Xai. Sound as an inference; not a published finding. |
| V19 | In the dry season the sea tide reaches beyond Xai-Xai, about 15 km from the coast; irrigation schemes there have sluices against salt water (L38) | [S] | Spaliviero, De Dapper, Maló, NHESSD 2, 1367–1404, 2014, p. 14: "during the dry period the sea tide influence reaches beyond Xai-Xai, the capital of Gaza Province located some 15 km away from the coast". A discussion paper; no tidal limit in km. |
| V20 | Low gradients and cyclone-raised sea levels impede lower Limpopo drainage (L40) | [S] weak source | Dgedge, MOJ Ecology & Environmental Sciences 7(4), 2022, p. 3: "Contributing to the flooding are low gradients and rising sea levels due to cyclones." An opinion piece with no magnitudes; another figure from it (9,214 m³/s) was contradicted in `mozambique-story-context-checked.md`. |
| V21 | Locals at the Xai-Xai lagoon reported no tidal movement during the 2000 flood (L41) | [L] | ResearchGate page; not opened (login wall). |
| V22 | Mathe & Persson 2026 set the downstream boundary of their Limpopo model at Xai-Xai and modelled no tide, surge or sea-level rise (L42) | [L] | The report read it from a PDF in the owner's Google Drive; doi:10.1016/j.ejrh.2026.103668 not opened here. |
| V23 | At Xai-Xai a sea or surge effect is plausible in low flow but unquantified, and likely swamped by the river in 2000 (verdict) | [I] | Rests on V19 [S], V20 (weak), V21 and V22 [L]. No study quantifies surge backwater at Xai-Xai. |

## 2. Event facts: Idai 2019 and other cyclones with a documented surge

Kept apart: **sea** = water level or damage attributed to the sea; **all causes** = the whole cyclone (wind, rain,
river and sea together).

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| E1 | Idai: JRC estimated a maximum surge of 2.5 m at Beira (L14) | [S] sea, real-time model | ECHO Daily Flash, 15 Mar 2019, ReliefWeb: "The European Commission's Joint Research Centre estimated a maximum storm surge height of 2.5 metres in Beira." |
| E2 | Idai: surge up to 4.5 m, concentrated in Beira and Sofala (L15) | [S] sea, model | PDNA p. 36: "IDAI also brought a large storm surge that reached up to 4.5 meters particularly concentrated in the coastal city of Beira". It cites JRC (Probst and Annunziato, 9 Apr 2019): "the max. storm surge was in the area of the delta river (Pungwe and Buzi Delta Rivers)". |
| E3 | Idai: surge up to 4.4 m, coastal flooding centred on Beira (L16) | [S] sea, model | Mester et al., NHESS 23, 3467, 2023, p. 2: "the cyclone also created a storm surge of up to 4.4 m, leading to coastal flooding centered at the port city of Beira (Probst and Annunziato, 2019)". Eilander 2023a p. 4 calls 4.4 m "the operational forecast … based on the HyFlux2 model": a JRC model value, not an observation. |
| E4 | Idai hindcast: maximum water level 5.0 m above MSL near neap tide, 3.2 m surge plus 1.2 m wind setup; Eloise 2021: 3.8, 2.6 and 0.7 m (L17) | [S] sea, model | Eilander 2023a p. 4: "(5.0 m + m.s.l. during Idai; 3.8 m + m.s.l. during Eloise) occurred close to neap tide and are caused by surge (3.2 m during Idai; 2.6 m during Eloise) and wind setup (1.2 m during Idai; 0.7 m during Eloise)". Same page: "Due to a lack of observations from coastal water level gauges, a quantitative validation … is not possible". The same paragraph gives the maximum Idai surge as 4.0 m. |
| E5 | Idai observed high-water marks near Beira: 3.6 m in the estuary, 2.9 m above MSL on the open coast; SFINCS 3.8 and 3.0 m (L18) | [S] sea, observed | Nederhoff 2024 p. 9: "The observed high-water marks near Beira ranged from 3.6 m within the estuary to 2.9 m a.m.s.l. at the open coast and are reproduced by SFINCS at, respectively, 3.8 and 3 m". p. 7: two marks (Deltares, 2021), "one at Praia Nova … and another one at the open-coast beach in the southeast". The best anchor: the only observations found. |
| E6 | Idai hit Beira at neap tide; at spring tide sea levels would have been nearly 2 m higher (L19) | [S] sea | Municipality of Beira, Recovery and Resilience Plan (summary), June 2019, p. 13: "Cyclone Idai hit Beira at neap tide. Had it reached Beira during spring tide, sea water levels would have been nearly two meters higher". |
| E7 | Area flooded by the sea in Idai | not found | No source gives it. The PDNA figure is all causes: p. 36, "An estimated 3,000 sq. km of land and 715,378 hectares of cultivated land were flooded by IDAI". Eilander 2023a (V13) says direct coastal flooding was a "small fraction of the total flood area". |
| E8 | Idai damaged Beira's coastal protection wall and about 2,500 ha of mangroves (L22) | [S] sea | PDNA (ILO copy) p. 154: "destruction of coastal protection infrastructures such as spurs, retaining walls, protective walls"; "around 2500 ha of mangroves in the area around Beira was impacted". Damage table: "Damage/Partial collapse of Beira coastal protection wall". No monetary total for the coastal items was read. |
| E9 | Idai damage US$1,409.8 million and losses US$1,385.8 million (L21) | [S] all causes | PDNA p. 17, Table 2 "(USD millions)": "TOTAL … 1409,8 … 1385,8". p. 36: "more than 600 people died". |
| E10 | Dineo 2017: RSMC La Réunion forecast a 2–3 m surge in Inhambane Bay at high tide (L25) | [S] sea, forecast | WMO via ReliefWeb, 15 Feb 2017: "Storm surge will be 2-3 meters n the Bay of Inhambane". A forecast. |
| E11 | Dineo 2017: JRC estimated a maximum surge of 0.5 m at Morrumbene (L26) | [S] sea, model | ECHO Daily Map, 15 Feb 2017, ReliefWeb: "JRC estimations indicate a maximum storm surge height of 0.5 m in Morrumbene (Inhambane province)". Conflicts with E10; neither is an observation. |
| E12 | Gezani 2026: GDACS maximum surge 0.6 m (L32) | [L] | The GDACS report page renders by script; nothing readable was returned. |

No source opened here attributes deaths or a monetary loss to the sea for any event. Benito 2024 says why: reported
losses "combine" the drivers (report L11, consistent with its text; not separately quoted).

## 3. Open datasets for a coastal model (question 6)

| # | Dataset | Tag | Coverage and licence, as read |
| --- | --- | --- | --- |
| D1 | COAST-RP v2 (Dullaart et al.), storm tide return periods (L49) | [S] | 4TU.ResearchData API, doi:10.4121/13392314.v2, published 2022-07-22: licence "CC BY 4.0". Description: tropical cyclone surges from "synthetic tropical cyclones from the STORM dataset representing 10,000 years"; return periods "1, 2, 5, 10, 25, 50, 100, 250, 500, and 1000-year". Global ("A global COastal dAtaset"), so Mozambique is covered [I]; no regional statement read. |
| D2 | GTSR (Muis et al. 2016), tide and surge reanalysis (L50) | [S] | energydata.info CKAN record "Global coastal flood hazard": licence "Creative Commons Attribution 4.0" (CC-BY-4.0); "GTSR covers the entire world's coastline and consists of time series of tides and surges, and estimates of extreme sea levels". Superseded by CoDEC (D3). |
| D3 | CoDEC (Muis et al. 2020), GTSM v3 reanalysis and projections (report: licence not verified) | [S] | Zenodo 10.5281/zenodo.3660927 (2020-04-10): licence "cc-by-4.0"; GTSM "coastal resolution of 2.5 km", "ERA5 … from 1979 to 2017, as well as for future climate scenarios from 2040 to 2100". The Copernicus CDS holds only the European CoDEC set. VU IVM's dataset page warns: "CoDEC underestimates extremes in regions prone to tropical cyclones". |
| D4 | GTSM CMIP6 projections on the Copernicus CDS (not in the report) | [S] | CDS catalogue: "Global sea level change time series from 1950 to 2050 …" (doi:10.24381/cds.a6d42d60) and its indicators (doi:10.24381/cds.6edf04e0): licence "CC-BY-4.0", extent global. Same TC limitation as D3 applies [I]. |
| D5 | Aqueduct Floods coastal hazard maps (L51) | [S] licence; coverage in part | WRI Data Explorer CKAN, "Aqueduct Floods Hazard Maps": licence "cc-by", "Creative Commons Attribution" (version not stated). WRI page: "measures riverine and coastal flood risks under both current baseline conditions and future projections in 2030, 2050, an 2080". Resolution (~1 km) not checked. |
| D6 | DeltaDTM v1.1 (Pronk et al.), coastal terrain (L52) | [S] | 4TU API, doi:10.4121/21997565.v4, 2024-12-12: licence "CC BY 4.0". "a global coastal Digital Terrain Model … horizontal spatial resolution of 30 m and a vertical mean absolute error (MAE) of 0.43 m overall"; low-lying areas "below 10 m +Mean Sea Level". |
| D7 | FABDEM (L52) | not re-checked | Already settled: CC BY-NC-SA, not used (`deep-research/README.md`, 16 Dec 2026). |
| D8 | Tide gauges: UHSLC, IOC, GESLA-3, INAHINA (L53, L55) | [L] | Not opened. Redistribution terms of Mozambican records stay open. |

## 4. Sea-level rise for the Mozambican coast

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| S1 | Sea level rose 11 cm along the coast from 1993 to the present (altimetry) (L43) | [S] | CCKP p. 19: "sea level rose 11 centimeters total from 1993 to present along Mozambique's coastline". |
| S2 | SSP3-7.0: +18 cm (likely 13–25) 2020–2050 and +69 cm (51–94) 2020–2100; relative to 1995–2014, 0.24 m by 2050 and 0.75 m by 2100 (L44) | [S] | CCKP p. 19: "sea level is expected to rise 18 centimeters from 2020 to 2050, with a likely range from 13 to 25 centimeters, and 69 centimeters from 2020 to 2100"; "0.24 meters by 2050 and 0.75 meters by 2100 under the SSP3-7.0 scenario, relative to 1995–2014". NASA AR6 tool. |
| S3 | 2050, relative to 1995–2014: SSP1-1.9 0.20, SSP1-2.6 0.21, SSP2-4.5 0.23, SSP3-7.0 0.24, SSP5-8.5 0.26 m (L44 notes) | [S] | CCKP p. 19, Fig. 8 labels at "Jan 2050": "SSP5-8.5 0.26 / SSP3-7.0 0.24 / SSP2-4.5 0.23 / SSP1-2.6 0.21 / SSP1-1.9 0.20"; also "SSP5-8.5 Low Confidence 0.27". Shading is the 17th–83rd percentile. |
| S4 | These are for the NASA point 20°S 35°E near Beira (L44 notes) | not confirmed | The profile text and figure caption give no point; the text says "along Mozambique's coastline". The location of the projection is unknown. |
| S5 | Today's 100-year extreme sea level (about 2–3 m) becomes a 1-in-5-year event on the northern coast and 1-in-50 on most of the coast by 2050 under RCP4.5 (L45) | [S] | CCKP p. 19: "a sea level event with a 100-year return period, currently reaching around 2 to 3 meters, is expected to occur as often as once every 5 years in the northern coast and once every 50 years in most coastal Mozambique by 2050 under the RCP4.5 scenario". Cites Vousdoukas et al. 2018 (not opened). Same page: Tebaldi et al. 2021, 100-year events "might become annual occurrences with just 1.5°C". |
| S6 | Days above the minor high-tide flooding level rose from 891 (1980–1990) to 1,112 (2005–2015) (L46) | [S] | CCKP p. 19: "891 days exceeding the minor high-water level … This number increased to 1112 days (30% of the time) between 2005 and 2015"; threshold "40 cm above the average high tide (mean higher high-water, MHHW)". |
| S7 | Present-day 1-in-1000-year water level (TC plus extratropical) about 5 m in Mozambique (L48) | [S] | Benito 2024, Introduction, citing Dullaart et al.: "the combined potential hazard of TCs and extratropical cyclones of a 1 in 1000-year water level event is approximately 5 metres in Mozambique". A present-day extreme, not a projection. |

The CCKP may be reproduced "for noncommercial purposes as long as full attribution to this work is given" (p. 2):
quoting its figures with attribution is fine; reusing its figure is not, for commercial use.

## Count

50 statements: 40 [S], 4 [L] (V21, V22, E12, D8), 3 [I] (V3, V18, V23), 1 not confirmed (S4), 1 not found (E7),
1 not re-checked (D7, settled earlier). None is contradicted. Of the [S], two hold in part (V4, V15), D5 holds for
the licence with coverage in part, and two rest on a secondary or weak source (V17, V20). Two added statements (V13,
V14) qualify the verdict. By table: verdict 23 (18 [S], 3 [I], 2 [L]); events 12 (10 [S], 1 [L], 1 not found);
datasets 8 (6 [S], 1 [L], 1 not re-checked); sea level 7 (6 [S], 1 not confirmed).

## Does the verdict hold?

Yes, with one qualification.

- **Smaller than river floods nationally**: [S] for both inputs. The World Bank profile models about US$70 million a
  year of surge damage to buildings (V1) against about US$500 million for river floods (V2). The "one seventh" is
  arithmetic on those two (V3, [I]); the hazard models differ, so it is an order of magnitude, not a precise ratio.
  The qualification: for schools, a Deltares study for the World Bank finds coastal flooding the larger driver (43%
  against 37%, V14). So "smaller nationally" holds for the building stock as a whole, not for every asset type.
- **Largest flood risk in Sofala, around Beira and in the Pungwe and Búzi estuary mouths**: [S] (V11, V12), from one
  modelling group using global data, with the model's own domain as "the region". It is supported by Benito 2024
  (the five worst synthetic events all land near Beira, V9) and by the observed Idai marks (E5). In the Idai and
  Eloise hindcasts the river still flooded most of the area (V13): the sea's flood is small in area but falls where
  people and buildings are.
- **Zambézia (Quelimane, Chinde) and Nampula next**: in part. The World Bank profile names Sofala, Nampula and
  Zambézia as most affected by surge but does not rank them (V6). Quelimane's tidal and surge flood risk is [S] at
  site level (V16); Chinde rests on one press-relayed line in an ACAPS note (V17).
- **Mozambique most affected on Africa's east coast**: [S] (V7), with a stated low bias (V10).
- **Not material at Chókwè**: [I] (V18). No source says it; it follows from the tide reaching only just beyond
  Xai-Xai in the dry season (V19, [S]).
- **Plausible but unquantified at Xai-Xai**: [I] (V23). The only direct claim is a weak opinion piece (V20); the two
  other sources are leads (V21, V22).

## If M15 goes ahead

**Candidate open data, as checked**

| Data | Coverage | Licence | Note |
| --- | --- | --- | --- |
| COAST-RP v2 | global coast, TC from STORM synthetic tracks | CC BY 4.0 (D1) | first choice for storm-tide return periods in a TC region |
| CoDEC | global coast, GTSM 2.5 km, ERA5 1979–2017, 2040–2100 | CC BY 4.0 (D3) | underestimates TC extremes; use for tide and non-TC surge |
| GTSM CMIP6 (CDS) | global, 1950–2050 | CC BY 4.0 (D4) | climate-change deltas |
| GTSR | global coast | CC BY 4.0 (D2) | superseded by CoDEC |
| Aqueduct Floods coastal maps | global, present, 2030, 2050, 2080 | CC BY, version not stated (D5) | screening only; resolution not checked |
| DeltaDTM v1.1 | global coastal land below 10 m, 30 m | CC BY 4.0 (D6) | MAE 0.43 m; the only open coastal DTM found |
| Idai validation | two high-water marks (Deltares 2021) and a Sentinel-1 extent | marks published in Nederhoff 2024 (CC BY 4.0) | E5; the raw marks dataset not opened |

Tide-gauge records (D8) are leads only; their terms are not known.

**Places it would cover.** Beira and the Pungwe and Búzi estuary mouths first (V11, V12, E5): the hazard is largest
there, the validation data exist, and published open models (Eilander 2023a, 2023b; code on Zenodo,
doi:10.5281/zenodo.7896388, not opened) use the same SFINCS toolchain. Quelimane second (V16), without validation
data found. Xai-Xai and the Limpopo mouth (Q6) would not sensibly join as a coastal module: the evidence for a sea
effect there is weak (V19–V23), and the plan answers Q6 "No, unless timing allows". If the Chókwè domain is ever
extended to Xai-Xai, the sea enters as a downstream boundary test (tide plus a COAST-RP storm tide at the mouth,
compared with a fixed level), reported as a sensitivity, not a hazard map. Chókwè itself needs no coastal input
(V18, [I]).

**What a story may say now.** It may name coastal flooding as a hazard of Mozambique's central coast, not of the
Limpopo at Chókwè. Ledger-ready claims:

1. "Mozambique's coast also floods from the sea. When Cyclone Idai struck Beira in March 2019, marks left by the
   water stood 2.9 m above mean sea level on the open coast and 3.6 m in the estuary." (E5)
2. "Idai arrived at neap tide; at spring tide the sea would have stood nearly two metres higher." (E6)
3. "Nationally, the World Bank models storm-surge damage to buildings at about US$70 million a year, against about
   US$500 million for river floods." (V1, V2; label both as modelled)
4. "Around Beira the sea is the largest flood risk, though rivers flood a wider area." (V11, V13)
5. "Sofala, Nampula and Zambézia are the provinces most affected by storm surge." (V6)

Not publishable as facts: any surge height for Idai other than as "estimates ranged from 2.5 to 4.5 m" (E1–E3, all
models); any area flooded by the sea (E7); any death toll attributed to the sea; "the sea does not reach Chókwè"
(V18, [I]); the SLR location (S4). Idai's US$1.4 billion damage (E9) may be used only as "cyclone, all causes".

## Not checked, not used

L05 (DesInventar 300,000 a year), L06 (Eline 2000 US$500 million and 700 deaths, all causes; the DRP text was seen
but not checked as an entry), L07 (Eline surge past Beira's dunes, FLORES), L11 (no observed surge-only losses; seen
in Benito, not quoted), L23 (602 Idai deaths, CRS), L24 (P171040 coastal resilience US$30 + 30 million), L27 (Dineo
impacts, news), L28 (Favio), L29 (Freddy), L30 (Chido), L31 (Jude), L33 (January 2026 floods), L34 (LECZ triples by
2060), L35 (Cabral et al. 2017, Sofala 108,400 exposed), L39 (Limpopo salinity intrusion 21 km), L53 and L55 (tide gauges, D8 lead only), L54 (tidal ranges at Beira, Pemba, Maputo), and the report's
Recommendations.

## Questions for the next prompt

1. The Deltares 2017 "Mozambique – Coastal Flooding Hazard Assessment" (World Bank contract 7180360) and the GFDRR
   Innovation Lab surge layers behind the 2019 profile: are the maps or data public, and under what licence?
2. Surge observations or hindcasts for Freddy 2023 at Quelimane, Eline 2000, Favio 2007, Chido 2024, Jude 2025 and
   Gezani 2026 from RSMC La Réunion season reports and JRC/GDACS archives; and any area flooded by the sea in Idai.
3. The point used for the CCKP sea-level projections (S4), and NASA AR6 projections at Beira, Quelimane, Maputo and
   Xai-Xai by SSP for 2050 and 2100.
4. Tidal limit of the Limpopo in the wet season, and any water-level record at Xai-Xai that shows a tide or surge
   signal during a flood (ARA-Sul, DNGRH); the full Mathe & Persson 2026 boundary treatment.
5. Terms for Mozambican tide-gauge records at UHSLC, IOC SLMF and GESLA-3; and whether the Deltares 2021 Idai
   high-water marks are published as data.
