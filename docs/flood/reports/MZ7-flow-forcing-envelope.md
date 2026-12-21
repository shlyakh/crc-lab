# MZ7. Flow forcing, Massingir release cases and flow envelope (stage M7)

Generated from `site/flood/tests/records/m7.json` (2026-12-20T11:01:42Z); do not edit.

> Independent screening study using public data. Not an official flood hazard map and not endorsed by any Mozambican authority.

**Verdict: not judged.** Requirements FR-13, FR-14, FR-21 (pairs), section 6; plan M7 steps 1 to 8.

> **Hold-out (FR-16).** 2026 hydrographs, release cases and the 2026 figure lie under `holdout_2026`; this report and its record name 2026 numbers and are hold-out files.

> **GloFAS version (Q13 stays open).** GloFAS v5.0 is read from the Early Warning Data Store (EWDS, dataset cems-glofas-historical, consolidated reanalysis, October to April of each year); v4.0 from the Open-Meteo Flood API copy of its reanalysis to May 2025 and, for 2026, Open-Meteo's day-one operational forecast (no v4.0 reanalysis held for 2026). The two are shown side by side; neither is chosen here.

## Checks

| Check | Verdict | Value | Threshold | Note |
| --- | --- | --- | --- | --- |
| synthetic_tests | pass | 0 tests failed | 0 | 20 passed, 1 skipped in 0.81s |
| hydrographs_continuous_nonnegative | pass | 0 days missing, non-finite or negative | 0 | 37 series |
| peak_dates_glofas_v5 | pass | 1 days outside the window, largest | 5 | 6 peaks; outside the window: 2013 chokwe 2013-01-24 (+1 d); 2026 combomune 2026-01-14 (-1 d) |
| peak_dates_glofas_v4 | pass | 1 days outside the window, largest | 5 | 6 peaks; outside the window: 2013 combomune 2013-01-22 (-1 d); 2013 chokwe 2013-01-22 (-1 d) |
| peak_dates_grrr | pass | 2 days outside the window, largest | 5 | 4 peaks; outside the window: 2000 combomune 2000-02-29 (+2 d); 2013 combomune 2013-01-21 (-2 d); 2013 chokwe 2013-01-24 (+1 d) |
| peak_dates_geoglows | not judged | 10 days outside the window, largest | shown, not judged: cut from the pass test (owner, 20 Dec 2026; plan M7 Cut) | 6 peaks; outside the window: 2000 combomune 2000-03-03 (+5 d); 2000 chokwe 2000-03-05 (+7 d); 2013 combomune 2013-02-02 (+10 d); 2013 chokwe 2013-01-25 (+2 d); 2026 combomune 2026-01-18 (+2 d); 2026 chokwe 2026-01-20 (+4 d) |
| glofas_v5_fallback | pass | 0 event peaks missed | 0 | none; decided by Q14 (release figures): 2000 elefantes ratio 0.13; 7 comparisons judged |
| glofas_v4_fallback | pass | 0 event peaks missed | 0 | none; decided by Q14 (release figures): 2000 elefantes ratio 0.243; 7 comparisons judged |
| glofas_v5_extracted | pass | 9884 days held | 1980-01 to 2026-01 held, every planned file | 1980-01-01 to 2026-04-30 (October to April of each year (one request holds two seasons; 500 fields per request)); files missing: none; 25 files; requests: 26 |
| envelope_table | pass | 4 sources with return levels | >= 1 | 288 rows in site/flood/data/mozambique/m7/m7_return_levels.csv |
| release_cases_shape | pass | {"anchors_missed": 0, "steps_at_peak_max": 1}  | 0 anchors missed; 1 step at the peak |  |
| combined_flow_2026 | not judged | –  | a plausibility comparison for the owner, not a pass or fail | 6 of 12 combinations inside the range; Combomune is about a day upstream of Chókwè and the peaks are added without routing |
| holdout_2026_layout | pass | 0 files | 0 |  |
| gauge_series | not judged | –  | not arrived | not arrived: the Mathe and Persson series and ARA-Sul/DNGRH data requested in M0 (Appendix A of docs/flood/mozambique_m0_inventory.md) are not in the repository or local/ on 17 Dec 2026 |

## 1. Points and sources (plan steps 1, 2, 4)

| Point | Source | Where | Record | Mean (m³/s) | Tag |
| --- | --- | --- | --- | ---: | --- |
| Limpopo below the confluence (Chókwè) | GloFAS v5.0 (EWDS) | cell -24.525, 33.025 (2.16 km); 49 cells, 2000 mean 1182.4 against largest 1197.5 | 1980-01-01 to 2025-04-30 | 167.1 | reanalysis, GloFAS v5.0 consolidated (EWDS cems-glofas-historical), Oct to Apr only |
| Limpopo below the confluence (Chókwè) | GloFAS v4.0 (via Open-Meteo) | cell -24.525, 33.025 (2.16 km); 49 cells, 2000 mean 1245.8 against largest 1246.3 | 1997-01-01 to 2025-05-31 | 217.3 | reanalysis, GloFAS v4.0 consolidated (Open-Meteo copy to May 2025; Oct 2025 to Apr 2026 from EWDS cems-glofas-historical when held, else Open-Meteo's day-one forecast, labelled) |
| Limpopo below the confluence (Chókwè) | Google GRRR (model 8583a5c2 v0) | hybas_1122268240 outlet -24.5021, 33.0104 (2.62 km); 31 candidates, 2-year 409.4 against largest 409.8 | 1980-01-01 to 2023-12-23 | 105.8 | reanalysis, GRRR model_id_8583a5c2_v0 |
| Limpopo below the confluence (Chókwè) | GEOGLOWS v2 retrospective | river id 120691550 (M5) | 1940-01-01 to 2026-12-01 | 247.2 | reanalysis (retrospective simulation), GEOGLOWS v2 REST 2.3.0 |
| Limpopo at Combomune | GloFAS v5.0 (EWDS) | cell -23.525, 32.475 (3.0 km); 49 cells, 2000 mean 970.8 against largest 982.6 | 1980-01-01 to 2025-04-30 | 144.2 | reanalysis, GloFAS v5.0 consolidated (EWDS cems-glofas-historical), Oct to Apr only |
| Limpopo at Combomune | GloFAS v4.0 (via Open-Meteo) | cell -23.525, 32.425 (5.43 km); 49 cells, 2000 mean 893.5 against largest 893.5 | 1997-01-01 to 2025-05-31 | 151.9 | reanalysis, GloFAS v4.0 consolidated (Open-Meteo copy to May 2025; Oct 2025 to Apr 2026 from EWDS cems-glofas-historical when held, else Open-Meteo's day-one forecast, labelled) |
| Limpopo at Combomune | Google GRRR (model 8583a5c2 v0) | hybas_1122262090 outlet -23.5104, 32.4604 (1.64 km); 16 candidates, 2-year 432.4 against largest 433.5 | 1980-01-01 to 2023-12-23 | 81.8 | reanalysis, GRRR model_id_8583a5c2_v0 |
| Limpopo at Combomune | GEOGLOWS v2 retrospective | river id 120711461 (M5) | 1940-01-01 to 2026-12-01 | 141.3 | reanalysis (retrospective simulation), GEOGLOWS v2 REST 2.3.0 |
| Elefantes below Massingir | GloFAS v5.0 (EWDS) | cell -23.925, 32.275 (11.73 km); 28 cells, 2000 mean 297.8 against largest 299.5 | 1980-01-01 to 2025-04-30 | 53.1 | reanalysis, GloFAS v5.0 consolidated (EWDS cems-glofas-historical), Oct to Apr only |
| Elefantes below Massingir | GloFAS v4.0 (via Open-Meteo) | cell -23.875, 32.175 (3.74 km); 28 cells, 2000 mean 324.0 against largest 340.5 | 1997-01-01 to 2025-05-31 | 60.8 | reanalysis, GloFAS v4.0 consolidated (Open-Meteo copy to May 2025; Oct 2025 to Apr 2026 from EWDS cems-glofas-historical when held, else Open-Meteo's day-one forecast, labelled) |
| Elefantes below Massingir | Google GRRR (model 8583a5c2 v0) | hybas_1121573310 outlet -23.8979, 32.2937 (13.49 km); 16 candidates, 2-year 181.8 against largest 181.8 | 1980-01-01 to 2023-12-23 | 39.6 | reanalysis, GRRR model_id_8583a5c2_v0 |
| Elefantes below Massingir | GEOGLOWS v2 retrospective | river id 120623292 (M5) | 1940-01-01 to 2026-12-01 | 95.2 | reanalysis (retrospective simulation), GEOGLOWS v2 REST 2.3.0 |

- GloFAS v5.0: extracted from EWDS cems-glofas-historical: 1980-01-01 to 2026-04-30, October to April. Dataset coverage: version_5_0 consolidated 1980-01-01 to 2026-09-30 (constraints file read 18 Dec 2026); intermediate 2026-06-01 to 2026-12-15.
- EWDS requests: one request failed and was not retried: job ec3324e9-704a-4277-a0dd-b9f91625b02f (2012-2013) job_failed at 2026-12-19T12:06:08Z (MARS error); its years were requested again one year per request at the owner's word (19 Dec 2026); 26 submitted, 25 downloaded, 1 errors; queue 112848 s in all (longest 13244 s), run 13046 s, wall 128371 s; 24.6 MB; 2026-12-18T11:54:29Z to 2026-12-20T03:01:04Z (log $FLOOD_CACHE/mozambique/m7/ewds_requests.log).
- Downloads (bytes): {'geoglows_m5_cache': 3044803, 'glofas_v4_ewds': 0, 'glofas_v4_open_meteo': 1641009, 'glofas_v5_ewds': 24640812, 'grrr': 53958936}.

## 2. Peaks and dates beside reported values (plan step 6)

Modelled peaks are the largest daily flow in the M6 inventory window of each event (2026: 15 Dec 2025 to 28 Feb 2026). Days outside: from the modelled day to the reported peak window at Chókwè (0 inside).

| Event | Point | Source | Peak (m³/s) | Day | Reported window | Days outside |
| --- | --- | --- | ---: | --- | --- | ---: |
| 2000 | combomune | GloFAS v5.0 (EWDS) | 8,568 | 2000-02-26 | 2000-02-26 to 2000-02-27 | 0 |
| 2000 | combomune | GloFAS v4.0 (via Open-Meteo) | 16,748 | 2000-02-26 | 2000-02-26 to 2000-02-27 | 0 |
| 2000 | combomune | Google GRRR (model 8583a5c2 v0) | 4,353 | 2000-02-29 | 2000-02-26 to 2000-02-27 | 2 |
| 2000 | combomune | GEOGLOWS v2 retrospective | 11,773 | 2000-03-03 | 2000-02-26 to 2000-02-27 | 5 |
| 2000 | elefantes | GloFAS v5.0 (EWDS) | 2,060 | 2000-02-25 | 2000-02-26 to 2000-02-27 | -1 |
| 2000 | elefantes | GloFAS v4.0 (via Open-Meteo) | 3,845 | 2000-02-11 | 2000-02-26 to 2000-02-27 | -15 |
| 2000 | elefantes | Google GRRR (model 8583a5c2 v0) | 1,652 | 2000-02-14 | 2000-02-26 to 2000-02-27 | -12 |
| 2000 | elefantes | GEOGLOWS v2 retrospective | 1,915 | 2000-02-22 | 2000-02-26 to 2000-02-27 | -4 |
| 2000 | chokwe | GloFAS v5.0 (EWDS) | 8,922 | 2000-02-27 | 2000-02-26 to 2000-02-27 | 0 |
| 2000 | chokwe | GloFAS v4.0 (via Open-Meteo) | 18,879 | 2000-02-26 | 2000-02-26 to 2000-02-27 | 0 |
| 2000 | chokwe | Google GRRR (model 8583a5c2 v0) | 3,996 | 2000-02-27 | 2000-02-26 to 2000-02-27 | 0 |
| 2000 | chokwe | GEOGLOWS v2 retrospective | 12,526 | 2000-03-05 | 2000-02-26 to 2000-02-27 | 7 |
| 2013 | combomune | GloFAS v5.0 (EWDS) | 5,261 | 2013-01-23 | 2013-01-23 to 2013-01-23 | 0 |
| 2013 | combomune | GloFAS v4.0 (via Open-Meteo) | 11,323 | 2013-01-22 | 2013-01-23 to 2013-01-23 | -1 |
| 2013 | combomune | Google GRRR (model 8583a5c2 v0) | 1,415 | 2013-01-21 | 2013-01-23 to 2013-01-23 | -2 |
| 2013 | combomune | GEOGLOWS v2 retrospective | 6,037 | 2013-02-02 | 2013-01-23 to 2013-01-23 | 10 |
| 2013 | elefantes | GloFAS v5.0 (EWDS) | 4,514 | 2013-01-21 | 2013-01-23 to 2013-01-23 | -2 |
| 2013 | elefantes | GloFAS v4.0 (via Open-Meteo) | 4,942 | 2013-01-22 | 2013-01-23 to 2013-01-23 | -1 |
| 2013 | elefantes | Google GRRR (model 8583a5c2 v0) | 1,129 | 2013-01-22 | 2013-01-23 to 2013-01-23 | -1 |
| 2013 | elefantes | GEOGLOWS v2 retrospective | 9,863 | 2013-01-23 | 2013-01-23 to 2013-01-23 | 0 |
| 2013 | chokwe | GloFAS v5.0 (EWDS) | 8,018 | 2013-01-24 | 2013-01-23 to 2013-01-23 | 1 |
| 2013 | chokwe | GloFAS v4.0 (via Open-Meteo) | 17,139 | 2013-01-22 | 2013-01-23 to 2013-01-23 | -1 |
| 2013 | chokwe | Google GRRR (model 8583a5c2 v0) | 1,879 | 2013-01-24 | 2013-01-23 to 2013-01-23 | 1 |
| 2013 | chokwe | GEOGLOWS v2 retrospective | 14,759 | 2013-01-25 | 2013-01-23 to 2013-01-23 | 2 |
| 2026 | combomune | GloFAS v5.0 (EWDS) | 6,670 | 2026-01-14 | 2026-01-15 to 2026-01-16 | -1 |
| 2026 | combomune | GloFAS v4.0 (via Open-Meteo) | 18,322 | 2026-01-15 | 2026-01-15 to 2026-01-16 | 0 |
| 2026 | combomune | GEOGLOWS v2 retrospective | 9,469 | 2026-01-18 | 2026-01-15 to 2026-01-16 | 2 |
| 2026 | elefantes | GloFAS v5.0 (EWDS) | 12,779 | 2026-01-12 | 2026-01-15 to 2026-01-16 | -3 |
| 2026 | elefantes | GloFAS v4.0 (via Open-Meteo) | 6,576 | 2026-01-16 | 2026-01-15 to 2026-01-16 | 0 |
| 2026 | elefantes | GEOGLOWS v2 retrospective | 14,039 | 2026-01-18 | 2026-01-15 to 2026-01-16 | 2 |
| 2026 | chokwe | GloFAS v5.0 (EWDS) | 16,087 | 2026-01-16 | 2026-01-15 to 2026-01-16 | 0 |
| 2026 | chokwe | GloFAS v4.0 (via Open-Meteo) | 28,378 | 2026-01-15 | 2026-01-15 to 2026-01-16 | 0 |
| 2026 | chokwe | GEOGLOWS v2 retrospective | 27,778 | 2026-01-20 | 2026-01-15 to 2026-01-16 | 4 |

Reported values (context and plausibility checks; none sets a parameter):

| Event | Point | What | Value or range (m³/s) | Status | Use | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 2000 | elefantes | peak flow 'au droit du barrage', February 2000: most likely the INFLOW to Massingir (the reservoir was low and ungated and damped the flood); no 2000 outflow is published | 15,800 | checked at source (inflow inferred) | fallback comparison, labelled as against the inflow (magnitude only; no date stated) | CFBR paper (Del Rey, Munguambe, Moquet): 'Un débit de pointe de 15 800 m3/s fut relevé au droit du barrage'; docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R1-12, R1-13 |
| 2013 | elefantes | Massingir daily mean OUTFLOW 1,200 m³/s on 22 Jan and 1,270 m³/s on 23 Jan 2013 (not necessarily the peak); press figures of 3,000 to 3,500 are contradicted | – | checked at source; daily means, not a peak | comparison on the same days (Elefantes table), not the fallback | DNA, Boletim Hidrológico Nacional no. 038, 23 Jan 2013; docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R2-16, R1-19, R1-20 |
| 2026 | elefantes | Massingir release 8,000 m³/s on Wed 14 Jan 2026, six gates (a release on the rise, not the peak) | – | checked at source | release-case anchor; comparison on the same day (Elefantes table) | ARA-Sul via Rádio Moçambique, 15 Jan 2026; docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R1-26 |
| 2000 | chokwe | 2000 peak flow at Chókwè: a range of reported values, not a target | 9,214 to 19,967 | range of reported values (context report 2026-12-17) | context only; no fallback judgement on a range this wide | 9,214 (Dgedge 2022; given for Chókwè in one place and for Xai-Xai in another, contradicted within the paper), 12,973 (Sinate thesis abstract), 19,967 (an estimate in a source table); docs/research/mozambique-story-context-checked.md (commit 97bf4d8 on branch docs/mozambique-story-context) |
| 2000 | chokwe | 13 m 'in Chokwe district' in 2000 (a thesis citing WMO 2012); not a gauge reading. The staff gauge that reads only to 10 m is at the Macarretane weir, not at E-35 | – | checked at source; a level, not a flow | context only | docs/research/mozambique-story-context-checked.md (commit 97bf4d8 on branch docs/mozambique-story-context) |
| 2013 | chokwe | level 9.8 m at Chókwè on 23 Jan 2013 (not stated to be the peak) | – | checked at source; a level, not a flow | timing only (the M6 peak window) | Lusa via RTP, 24 Jan 2013; docs/research/mozambique-story-context-checked.md (commit 97bf4d8 on branch docs/mozambique-story-context) |
| 2026 | chokwe | combined flow below the confluence, 15 to 16 Jan: below 22,000 (DNGRH via INGD, 15 Jan) and above 11,000 (TVM, 16 Jan, a lead) | 11,000 to 22,000 | 22,000 checked at source; 11,000 a lead | plausibility check (requirements section 6), not a boundary | docs/research/mozambique-massingir-releases-checked.md item 1; TVM 16 Jan 2026 (lead) |
| 2026 | chokwe | Chókwè crest 'quase 10 metros' (almost 10 m), undated; about 8.5 m on 21 Jan | – | checked at source; undated, not used to time anything | context only | docs/research/mozambique-massingir-releases-checked.md item 5 |

2000 at Chókwè against the range of reported values (9,214 to 19,967 m³/s; a range, not a target): GloFAS v5.0 (EWDS) 8,922 on 2000-02-27 (outside); GloFAS v4.0 (via Open-Meteo) 18,879 on 2000-02-26 (inside); Google GRRR (model 8583a5c2 v0) 3,996 on 2000-02-27 (outside); GEOGLOWS v2 retrospective 12,526 on 2000-03-05 (inside).

### GloFAS fallback (plan M7)

| Version | Event | Point | GloFAS peak | Day | Reported (checked) | Ratio | Days outside | Stop |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | --- |
| GloFAS v5.0 (EWDS) | 2000 | combomune | 8,568 | 2000-02-26 | –  | – | 0  | no |
| GloFAS v4.0 (via Open-Meteo) | 2000 | combomune | 16,748 | 2000-02-26 | –  | – | 0  | no |
| GloFAS v5.0 (EWDS) | 2000 | elefantes | 2,060 | 2000-02-25 | 15,800 inflow to Massingir (most likely) | 0.13 | – no reported date on the Elefantes | yes |
| GloFAS v4.0 (via Open-Meteo) | 2000 | elefantes | 3,845 | 2000-02-11 | 15,800 inflow to Massingir (most likely) | 0.24 | – no reported date on the Elefantes | yes |
| GloFAS v5.0 (EWDS) | 2000 | chokwe | 8,922 | 2000-02-27 | –  | – | 0  | no |
| GloFAS v4.0 (via Open-Meteo) | 2000 | chokwe | 18,879 | 2000-02-26 | –  | – | 0  | no |
| GloFAS v5.0 (EWDS) | 2013 | combomune | 5,261 | 2013-01-23 | –  | – | 0  | no |
| GloFAS v4.0 (via Open-Meteo) | 2013 | combomune | 11,323 | 2013-01-22 | –  | – | -1  | no |
| GloFAS v5.0 (EWDS) | 2013 | elefantes | 4,514 | 2013-01-21 | –  | – | – no reported date on the Elefantes | no |
| GloFAS v4.0 (via Open-Meteo) | 2013 | elefantes | 4,942 | 2013-01-22 | –  | – | – no reported date on the Elefantes | no |
| GloFAS v5.0 (EWDS) | 2013 | chokwe | 8,018 | 2013-01-24 | –  | – | 1  | no |
| GloFAS v4.0 (via Open-Meteo) | 2013 | chokwe | 17,139 | 2013-01-22 | –  | – | -1  | no |
| GloFAS v5.0 (EWDS) | 2026 | combomune | 6,670 | 2026-01-14 | –  | – | -1  | no |
| GloFAS v4.0 (via Open-Meteo) | 2026 | combomune | 18,322 | 2026-01-15 | –  | – | 0  | no |
| GloFAS v5.0 (EWDS) | 2026 | elefantes | 12,779 | 2026-01-12 | –  | – | – no reported date on the Elefantes | no |
| GloFAS v4.0 (via Open-Meteo) | 2026 | elefantes | 6,576 | 2026-01-16 | –  | – | – no reported date on the Elefantes | no |
| GloFAS v5.0 (EWDS) | 2026 | chokwe | 16,087 | 2026-01-16 | –  | – | 0  | no |
| GloFAS v4.0 (via Open-Meteo) | 2026 | chokwe | 28,378 | 2026-01-15 | –  | – | 0  | no |

The 2000 Elefantes value (15,800 m³/s 'au droit du barrage') is most likely the inflow to Massingir; no 2000 outflow is published. A modelled cell below the dam is the model's outflow when the model holds the reservoir, so the ratio compares unlike quantities there.

### Elefantes below Massingir on the days a Massingir value is checked

| Event | Day | Reported (m³/s) | What | Source | Modelled (m³/s) | Ratio | Within a factor of 2 |
| --- | --- | ---: | --- | --- | ---: | ---: | --- |
| 2013 | 2013-01-22 | 1,200 | daily mean outflow (DNA bulletin 038) | GloFAS v5.0 (EWDS) | 4,420 | 3.68 | no |
| 2013 | 2013-01-22 | 1,200 | daily mean outflow (DNA bulletin 038) | GloFAS v4.0 (via Open-Meteo) | 4,942 | 4.12 | no |
| 2013 | 2013-01-22 | 1,200 | daily mean outflow (DNA bulletin 038) | Google GRRR (model 8583a5c2 v0) | 1,129 | 0.94 | yes |
| 2013 | 2013-01-22 | 1,200 | daily mean outflow (DNA bulletin 038) | GEOGLOWS v2 retrospective | 9,411 | 7.84 | no |
| 2013 | 2013-01-23 | 1,270 | daily mean outflow (DNA bulletin 038) | GloFAS v5.0 (EWDS) | 3,250 | 2.56 | no |
| 2013 | 2013-01-23 | 1,270 | daily mean outflow (DNA bulletin 038) | GloFAS v4.0 (via Open-Meteo) | 3,962 | 3.12 | no |
| 2013 | 2013-01-23 | 1,270 | daily mean outflow (DNA bulletin 038) | Google GRRR (model 8583a5c2 v0) | 852 | 0.67 | yes |
| 2013 | 2013-01-23 | 1,270 | daily mean outflow (DNA bulletin 038) | GEOGLOWS v2 retrospective | 9,863 | 7.77 | no |
| 2026 | 2026-01-14 | 8,000 | release (ARA-Sul via Rádio Moçambique) | GloFAS v5.0 (EWDS) | 8,238 | 1.03 | yes |
| 2026 | 2026-01-14 | 8,000 | release (ARA-Sul via Rádio Moçambique) | GloFAS v4.0 (via Open-Meteo) | 1,729 | 0.22 | no |
| 2026 | 2026-01-14 | 8,000 | release (ARA-Sul via Rádio Moçambique) | Google GRRR (model 8583a5c2 v0) | – | – | – |
| 2026 | 2026-01-14 | 8,000 | release (ARA-Sul via Rádio Moçambique) | GEOGLOWS v2 retrospective | 2,045 | 0.26 | no |

2013: daily mean outflows, not necessarily the peak; the press figures of 3,000 to 3,500 m³/s are contradicted by the same DNA bulletin. 2026: a release on the rise, not the peak.

### Elefantes forcing by event (Q14, owner, 19 Dec 2026)

GloFAS v5.0 is used for an event where it lies within a factor of 2 of every figure checked at source for that event; otherwise the event uses published release figures.

| Event | GloFAS v5.0 compared | Ratios | Forcing |
| --- | --- | --- | --- |
| 2000 | peak 2,060 against 15,800 m³/s (inflow to Massingir (most likely)) | 0.13 | release figures |
| 2013 | 2013-01-22: 4,420 against 1,200 m³/s; 2013-01-23: 3,250 against 1,270 m³/s | 3.68, 2.56 | release figures |
| 2026 | 2026-01-14: 8,238 against 8,000 m³/s | 1.03 | GloFAS v5.0 (EWDS) |

![m7_hydrographs_2000](../figures/m7/m7_hydrographs_2000.png)

![m7_hydrographs_2013](../figures/m7/m7_hydrographs_2013.png)

![m7_hydrographs_2026](../figures/m7/holdout_2026/m7_hydrographs_2026.png)

## 3. Massingir release cases, January 2026 (plan step 3; hold-out)

Tag: inferred from official statements. Table `site/flood/data/mozambique/m7/holdout_2026/m7_release_cases_2026.csv` (3-hour steps, UTC). Anchors and their tags are in Parameters (release_anchor_*).

| Case | Peak (m³/s) | Peak (UTC) | Hours at ≥ 90% of peak | Volume 12 Jan to 1 Feb (km³) | Volume / reservoir capacity (lead) | Peak source |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| central | 14,000 | 2026-01-16T00:00Z | 15 | 7.841 | 2.76 | DNGRH, 21 Jan: 'cerca de 14 mil ... nos últimos oito dias' (docs/research/mozambique-massingir-releases-checked.md item 5) |
| high | 17,000 | 2026-01-16T00:00Z | 12 | 8.359 | 2.94 | STV via AIM, 16 Jan: 'from 10,000 to 17,000' (docs/research/mozambique-massingir-releases-checked.md item 4); at the edge of the outflow possible at 127.0 to 127.5 m (item 10, the report's inference) |
| low | 10,000 | 2026-01-16T00:00Z | 30 | 7.15 | 2.51 | minister Fernando Rafael, 15 Jan: 'cerca de 10 mil' (docs/research/mozambique-massingir-releases-checked.md item 2) |
| sensitivity_15000 | 15,000 | 2026-01-16T00:00Z | 15 | 8.014 | 2.82 | DNGRH via INGD, 15 Jan: '15 mil metros cúbicos' (docs/research/mozambique-massingir-releases-checked.md item 1); optional run |

Combined flow on 15 to 16 Jan (Combomune peak plus release peak, no routing) against 11,000 to 22,000 m³/s below the confluence:

| Limpopo source | Combomune peak (m³/s) | Day | Case | Release peak | Combined | Inside | Main stem vs 7,000 to 12,000 |
| --- | ---: | --- | --- | ---: | ---: | --- | --- |
| GloFAS v5.0 (EWDS) | 5,590 | 2026-01-15 | low | 10,000 | 15,590 | yes | below |
| GloFAS v5.0 (EWDS) | 5,590 | 2026-01-15 | central | 14,000 | 19,590 | yes | below |
| GloFAS v5.0 (EWDS) | 5,590 | 2026-01-15 | high | 17,000 | 22,590 | no | below |
| GloFAS v5.0 (EWDS) | 5,590 | 2026-01-15 | sensitivity_15000 | 15,000 | 20,590 | yes | below |
| GloFAS v4.0 (via Open-Meteo) | 18,322 | 2026-01-15 | low | 10,000 | 28,322 | no | above |
| GloFAS v4.0 (via Open-Meteo) | 18,322 | 2026-01-15 | central | 14,000 | 32,322 | no | above |
| GloFAS v4.0 (via Open-Meteo) | 18,322 | 2026-01-15 | high | 17,000 | 35,322 | no | above |
| GloFAS v4.0 (via Open-Meteo) | 18,322 | 2026-01-15 | sensitivity_15000 | 15,000 | 33,322 | no | above |
| GEOGLOWS v2 retrospective | 5,150 | 2026-01-16 | low | 10,000 | 15,150 | yes | below |
| GEOGLOWS v2 retrospective | 5,150 | 2026-01-16 | central | 14,000 | 19,150 | yes | below |
| GEOGLOWS v2 retrospective | 5,150 | 2026-01-16 | high | 17,000 | 22,150 | no | below |
| GEOGLOWS v2 retrospective | 5,150 | 2026-01-16 | sensitivity_15000 | 15,000 | 20,150 | yes | below |

Each source's own flow below the confluence on 15 to 16 Jan, against the same range:

| Source | Peak 15 to 16 Jan (m³/s) | Day | Inside 11,000 to 22,000 | Massingir modelled |
| --- | ---: | --- | --- | --- |
| GloFAS v5.0 (EWDS) | 16,087 | 2026-01-16 | yes | likely, not confirmed by name: Massingir meets every stated v5.0 reservoir criterion; its parameters come from v4.0 flows (checked note R1-8, R3-14, R3-15) |
| GloFAS v4.0 (via Open-Meteo) | 28,378 | 2026-01-15 | no | not stated in what was read |
| GEOGLOWS v2 retrospective | 7,382 | 2026-01-16 | no | no (GEOGLOWS v2 runs no reservoirs) |

## 4. Return levels per source (plan step 5, FR-14)

GEV by maximum likelihood through crc-framework, 90% bootstrap interval in brackets; Gumbel in the CSV. Annual maxima per water year (Oct to Sep). *: extrapolated (return period above twice the record). Table: `site/flood/data/mozambique/m7/m7_return_levels.csv`.

| Point | Source | Record | Years | 2 | 5 | 10 | 20 | 50 | 100 | Maxima in Nov to Apr |
| --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- | ---: |
| chokwe | GEOGLOWS v2 retrospective | full 1941–2025 | 85 | 2,401 [2,035–2,795] | 4,454 [3,785–5,126] | 6,363 [5,270–7,598] | 8,756 [6,855–11,157] | 12,950 [9,266–17,965] | 17,171 [11,213–25,841] | 98% |
| chokwe | GEOGLOWS v2 retrospective | common 1998–2023 | 26 | 2,922 [2,294–3,754] | 5,405 [4,040–7,087] | 7,848 [5,413–11,359] | 11,052 [6,672–18,765] | 16,965 [8,443–36,568] | 23,218* [9,775–59,951] | 98% |
| chokwe | GloFAS v4.0 (via Open-Meteo) | full 1998–2025 | 28 | 2,103 [1,380–3,080] | 5,449 [3,690–8,189] | 10,054 [5,859–18,503] | 17,983 [8,557–43,733] | 37,991 [12,917–145,016] | 66,418* [17,653–366,404] | 100% |
| chokwe | GloFAS v4.0 (via Open-Meteo) | common 1998–2023 | 26 | 2,072 [1,343–3,132] | 5,376 [3,604–8,449] | 9,924 [5,453–19,813] | 17,754 [7,878–52,223] | 37,513 [12,020–191,127] | 65,586* [15,592–508,938] | 100% |
| chokwe | GloFAS v5.0 (EWDS) | full 1981–2025 | 45 | 709 [435–1,228] | 2,885 [1,865–4,045] | 7,001 [4,063–10,985] | 16,217 [7,224–32,426] | 47,824 [14,608–125,977] | 107,355* [23,886–360,180] | 100% |
| chokwe | GloFAS v5.0 (EWDS) | common 1998–2023 | 26 | 1,401 [566–2,359] | 3,966 [2,775–6,238] | 7,293 [4,325–21,357] | 12,748 [5,997–79,632] | 25,759 [8,111–439,751] | 43,298* [9,958–1,533,766] | 100% |
| chokwe | Google GRRR (model 8583a5c2 v0) | full 1981–2023 | 43 | 396 [309–500] | 855 [639–1,129] | 1,344 [933–1,974] | 2,026 [1,262–3,562] | 3,381 [1,807–7,701] | 4,917* [2,323–14,120] | 100% |
| chokwe | Google GRRR (model 8583a5c2 v0) | common 1998–2023 | 26 | 473 [342–629] | 945 [691–1,336] | 1,452 [933–2,407] | 2,165 [1,144–4,623] | 3,591 [1,429–10,830] | 5,221* [1,662–22,042] | 100% |
| combomune | GEOGLOWS v2 retrospective | full 1941–2025 | 85 | 1,756 [1,495–2,035] | 3,364 [2,846–3,913] | 4,832 [3,923–5,853] | 6,646 [5,182–8,441] | 9,771 [7,016–13,726] | 12,867 [8,633–19,557] | 98% |
| combomune | GEOGLOWS v2 retrospective | common 1998–2023 | 26 | 2,124 [1,626–2,686] | 3,908 [2,928–5,144] | 5,523 [3,903–8,000] | 7,508 [4,811–12,723] | 10,906 [6,045–23,843] | 14,249* [7,022–39,350] | 98% |
| combomune | GloFAS v4.0 (via Open-Meteo) | full 1998–2025 | 28 | 1,897 [1,188–2,807] | 4,798 [3,300–7,011] | 8,431 [5,069–14,907] | 14,221 [7,331–31,919] | 27,585 [10,702–105,635] | 45,054* [14,263–236,246] | 100% |
| combomune | GloFAS v4.0 (via Open-Meteo) | common 1998–2023 | 26 | 1,871 [1,145–2,792] | 4,778 [3,237–7,186] | 8,449 [4,915–15,711] | 14,339 [6,864–37,382] | 28,037 [10,150–124,818] | 46,072* [13,102–317,196] | 100% |
| combomune | GloFAS v5.0 (EWDS) | full 1981–2025 | 45 | 833 [535–1,315] | 2,605 [1,810–3,521] | 5,224 [3,337–7,660] | 10,001 [5,291–18,414] | 22,891 [8,772–54,621] | 42,382* [12,421–124,894] | 100% |
| combomune | GloFAS v5.0 (EWDS) | common 1998–2023 | 26 | 1,388 [685–2,093] | 3,429 [2,442–5,045] | 5,779 [3,733–12,310] | 9,279 [4,916–35,921] | 16,747 [6,774–141,788] | 25,815* [8,259–395,128] | 100% |
| combomune | Google GRRR (model 8583a5c2 v0) | full 1981–2023 | 43 | 415 [324–523] | 891 [663–1,175] | 1,388 [966–2,004] | 2,075 [1,303–3,353] | 3,415 [1,843–6,677] | 4,911* [2,339–11,164] | 98% |
| combomune | Google GRRR (model 8583a5c2 v0) | common 1998–2023 | 26 | 462 [316–623] | 966 [692–1,392] | 1,535 [932–2,705] | 2,368 [1,174–5,541] | 4,110 [1,516–16,033] | 6,188* [1,807–35,664] | 98% |
| elefantes | GEOGLOWS v2 retrospective | full 1941–2025 | 85 | 991 [870–1,123] | 1,733 [1,484–1,989] | 2,466 [2,037–3,008] | 3,433 [2,642–4,576] | 5,226 [3,555–7,931] | 7,132 [4,376–12,127] | 94% |
| elefantes | GEOGLOWS v2 retrospective | common 1998–2023 | 26 | 1,193 [961–1,490] | 2,083 [1,577–2,780] | 2,950 [1,962–4,510] | 4,076 [2,330–7,667] | 6,132 [2,713–15,341] | 8,286* [2,971–26,182] | 94% |
| elefantes | GloFAS v4.0 (via Open-Meteo) | full 1998–2025 | 28 | 311 [243–404] | 741 [467–1,283] | 1,370 [704–3,202] | 2,505 [1,048–7,985] | 5,536 [1,720–27,134] | 10,071* [2,494–68,749] | 96% |
| elefantes | GloFAS v4.0 (via Open-Meteo) | common 1998–2023 | 26 | 304 [243–385] | 691 [432–1,177] | 1,226 [598–2,901] | 2,150 [802–6,925] | 4,494 [1,190–21,526] | 7,840* [1,578–51,317] | 96% |
| elefantes | GloFAS v5.0 (EWDS) | full 1981–2025 | 45 | 115 [68–184] | 796 [392–1,570] | 2,938 [1,227–7,630] | 10,323 [3,695–37,115] | 52,570 [15,213–282,048] | 178,080* [42,835–1,351,504] | 91% |
| elefantes | GloFAS v5.0 (EWDS) | common 1998–2023 | 26 | 201 [95–765] | 1,925 [902–3,698] | 8,706 [2,840–23,996] | 37,069 [5,107–143,655] | 241,890 [9,137–1,595,865] | 986,453* [14,463–9,601,435] | 91% |
| elefantes | Google GRRR (model 8583a5c2 v0) | full 1981–2023 | 43 | 174 [138–223] | 381 [287–501] | 604 [414–865] | 917 [554–1,442] | 1,545 [787–2,997] | 2,262* [1,016–5,142] | 100% |
| elefantes | Google GRRR (model 8583a5c2 v0) | common 1998–2023 | 26 | 224 [164–299] | 444 [326–610] | 665 [411–1,058] | 957 [478–1,872] | 1,506 [545–4,136] | 2,096* [589–7,651] | 100% |

GRRR's own published return periods (return_periods.zarr; its method is not stated in the notebook read) beside the lab's fit: chokwe: 2 yr 409, 5 yr 930, 7 yr 1,158, 10 yr 1,423, 15 yr 1,756, 20 yr 2,016, 25 yr 2,230, 50 yr 2,977, 100 yr 3,855, 200 yr 4,879; combomune: 2 yr 432, 5 yr 978, 7 yr 1,208, 10 yr 1,469, 15 yr 1,791, 20 yr 2,035, 25 yr 2,233, 50 yr 2,904, 100 yr 3,657, 200 yr 4,498; elefantes: 2 yr 182, 5 yr 419, 7 yr 523, 10 yr 644, 15 yr 797, 20 yr 916, 25 yr 1,015, 50 yr 1,358, 100 yr 1,760, 200 yr 2,230.

GloFAS v5.0 published thresholds: not read in M7: Gumbel by L-moments on the 1980-2025 annual maxima of the ERA5-forced reanalysis, no trend adjustment described; public files on the GloFAS Auxiliary Data page (docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R3-12, R3-13).

### Beside the IWMI basin report, Table 4.4

Reported values: IWMI, E-flows for the Limpopo River Basin: basin report (2022, doi 10.5337/2022.217), Table 4.4 p. 59, from Aurecon (2013a); docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R2-4. Mean annual maximum over each source's full record; GEV levels with the 90% interval; ratio = fitted / reported.

| Point | Source | Years | Mean annual max (ratio) | 20 yr (ratio) | 50 yr (ratio) | 100 yr (ratio) |
| --- | --- | ---: | --- | --- | --- | --- |
| E35 (Chókwè) | reported | – | 1,952 | 6,637 | 10,521 | 14,542 |
| chokwe | GloFAS v5.0 (EWDS) | 45 | 2,005 (1.03) | 16,217 [7,224–32,426] (2.44) | 47,824 [14,608–125,977] (4.55) | 107,356* [23,886–360,180] (7.38) |
| chokwe | GloFAS v4.0 (via Open-Meteo) | 28 | 4,122 (2.11) | 17,983 [8,557–43,733] (2.71) | 37,991 [12,917–145,016] (3.61) | 66,418* [17,653–366,404] (4.57) |
| chokwe | Google GRRR (model 8583a5c2 v0) | 43 | 649 (0.33) | 2,026 [1,262–3,562] (0.31) | 3,382 [1,807–7,701] (0.32) | 4,917* [2,323–14,120] (0.34) |
| chokwe | GEOGLOWS v2 retrospective | 85 | 3,225 (1.65) | 8,756 [6,855–11,156] (1.32) | 12,950 [9,266–17,965] (1.23) | 17,171 [11,213–25,841] (1.18) |
| E33 (Combomune) | reported | – | 1,730 | 5,882 | 9,325 | 12,889 |
| combomune | GloFAS v5.0 (EWDS) | 45 | 1,829 (1.06) | 10,001 [5,290–18,414] (1.7) | 22,891 [8,772–54,621] (2.45) | 42,382* [12,421–124,894] (3.29) |
| combomune | GloFAS v4.0 (via Open-Meteo) | 28 | 3,494 (2.02) | 14,221 [7,331–31,919] (2.42) | 27,585 [10,702–105,635] (2.96) | 45,054* [14,263–236,246] (3.5) |
| combomune | Google GRRR (model 8583a5c2 v0) | 43 | 670 (0.39) | 2,075 [1,303–3,353] (0.35) | 3,415 [1,843–6,677] (0.37) | 4,912* [2,339–11,164] (0.38) |
| combomune | GEOGLOWS v2 retrospective | 85 | 2,401 (1.39) | 6,646 [5,182–8,441] (1.13) | 9,771 [7,016–13,726] (1.05) | 12,867 [8,633–19,557] (1.0) |
| Lower Olifants (place not stated in the table) | reported | – | 960 | 3,456 | 6,432 | 9,888 |
| elefantes | GloFAS v5.0 (EWDS) | 45 | 714 (0.74) | 10,322 [3,695–37,115] (2.99) | 52,570 [15,213–282,048] (8.17) | 178,080* [42,834–1,351,504] (18.01) |
| elefantes | GloFAS v4.0 (via Open-Meteo) | 28 | 744 (0.78) | 2,505 [1,048–7,985] (0.72) | 5,536 [1,720–27,134] (0.86) | 10,071* [2,494–68,749] (1.02) |
| elefantes | Google GRRR (model 8583a5c2 v0) | 43 | 290 (0.30) | 918 [554–1,442] (0.27) | 1,545 [787–2,997] (0.24) | 2,262* [1,016–5,142] (0.23) |
| elefantes | GEOGLOWS v2 retrospective | 85 | 1,338 (1.39) | 3,433 [2,642–4,576] (0.99) | 5,226 [3,555–7,931] (0.81) | 7,132 [4,376–12,127] (0.72) |

Combomune, 1988: reported 3,363 m³/s on 1988-02-29 (Dgedge (2022), MedCrave MOJES, 1988 paragraph; docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R2-8). Water-year 1988 maximum per source: GEOGLOWS v2 retrospective 1,514 on 1988-03-03 (ratio 0.45); GloFAS v4.0 (via Open-Meteo) not in the record; GloFAS v5.0 (EWDS) 921 on 1988-03-16 (ratio 0.27); Google GRRR (model 8583a5c2 v0) 1,273 on 1988-03-15 (ratio 0.38).

5-year flood at E-35 (Chókwè): reported 3,639 m³/s (checked at source; a UEM/WaterNet working paper (not DNA 1996); docs/research/mozambique-story-context-checked.md (commit 97bf4d8 on branch docs/mozambique-story-context)). Fitted 5-year flow below the confluence: GEOGLOWS v2 retrospective 4,454 [3,785–5,126], ratio 1.22; GloFAS v4.0 (via Open-Meteo) 5,449 [3,690–8,189], ratio 1.5; GloFAS v5.0 (EWDS) 2,885 [1,866–4,045], ratio 0.79; Google GRRR (model 8583a5c2 v0) 855 [639–1,129], ratio 0.24.

![m7_return_levels](../figures/m7/m7_return_levels.png)

## 5. Return-period inflow pairs for FR-21 (plan step 7)

**not defined: Q14 sets the Elefantes forcing of each event, not the pairs; the owner decides the pairs, and the GloFAS levels below are shown, not adopted.**

| Version | Branch | Stopped by fallback | Years | 10 | 20 | 50 | 100 |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| GloFAS v4.0 (via Open-Meteo) | combomune | no | 28 | 8,431 [5,069–14,907] | 14,221 [7,331–31,919] | 27,585 [10,702–105,635] | 45,054* [14,263–236,246] |
| GloFAS v4.0 (via Open-Meteo) | elefantes | yes | 28 | 1,370 [704–3,202] | 2,505 [1,048–7,985] | 5,536 [1,720–27,134] | 10,071* [2,494–68,749] |
| GloFAS v5.0 (EWDS) | combomune | no | 45 | 5,224 [3,337–7,660] | 10,001 [5,290–18,414] | 22,891 [8,772–54,621] | 42,382* [12,421–124,894] |
| GloFAS v5.0 (EWDS) | elefantes | yes | 45 | 2,938 [1,227–7,630] | 10,322 [3,695–37,115] | 52,570 [15,213–282,048] | 178,080* [42,834–1,351,504] |

The independent-peaks case at 100 years and the GRRR and GEOGLOWS runs wait for the same decision (plan step 7: review with the owner before M10).

## 6. Gauge series (plan step 8)

not arrived: the Mathe and Persson series and ARA-Sul/DNGRH data requested in M0 (Appendix A of docs/flood/mozambique_m0_inventory.md) are not in the repository or local/ on 17 Dec 2026.

## Parameters

| Name | Value | Tag | Source |
| --- | --- | --- | --- |
| glofas_v5_request | {'area_N_W_S_E': [-23.3, 31.95, -24.75, 33.25], 'dataset': 'cems-glofas-historical', 'format': 'grib, unarchived', 'hydrological_model': 'lisflood', 'months': ['01', '02', '03', '04', '10', '11', '12'], 'product_type': 'consolidated', 'system_version': 'version_5_0', 'timespan': 'time_mean', 'variable': 'average_river_discharge_in_the_last_24_hours', 'years_per_request': 2} | S | values listed by the EWDS process description and constraints of cems-glofas-historical (read 18 Dec 2026); cost limit 500 fields per request, one field per day (costing endpoint) |
| glofas_v5_cell_rule | nearest of the 7 x 7 cells whose mean flow over the held days of 2000 is at least 90% of the largest | I | the same rule as for v4.0, on the v5.0 grid: the v4.0 Combomune cell is off the main stem in v5.0 |
| glofas_v5_record_end | 2025-10-01 | I | return levels end with water year 2025; 2026 is held out (FR-16) |
| glofas_v4_access | Open-Meteo Flood API, models consolidated_v4 and forecast_v4 | I | the v4.0 reanalysis without a long EWDS request plan (Open-Meteo's copy); labelled on every hydrograph; 2026 from EWDS when held |
| glofas_cell_rule | largest mean 2000 flow among 7 x 7 cells of 0.05° | I | Open-Meteo snaps to the nearest cell, often off the main stem (its documentation: 'the closest river might not be selected correctly') |
| glofas_period | 1997-01-01 to 2025-12-31 requested | S | Open-Meteo returns consolidated_v4 values from 1997-01-01 to 2025-05-31 only (its page says 1984) |
| grrr_radius_km | 30.00 | P | candidate HydroBASINS outlets near a point |
| grrr_basin_rule | largest published 2-year flow among the candidates | I | the main stem carries the largest flow; GRRR's return_periods.zarr |
| geoglows_reaches | {'chokwe': 120691550, 'combomune': 120711461, 'elefantes': 120623292} | S | M5 record (site/flood/tests/records/m5.json, numbers.flows) |
| water_year | 1 Oct to 30 Sep, labelled by its end year | I | one Limpopo wet season (Nov to Apr) per year |
| last_water_year | 2025 | I | return levels end with water year 2025 for every source; water year 2026 holds the hold-out flood (FR-16) |
| season_complete | every day (11, 1) to (4, 30) (month, day) finite | I | a water year with a gap in the wet season is not counted |
| distribution | GEV first, Gumbel beside it; maximum likelihood | I | crc-framework fit_samples, as the wind project (crc_lab.wind.fit) |
| bootstrap | {'interval': [0.05, 0.95], 'resamples': 1000, 'seed': 20261217} | P | nonparametric bootstrap of the annual maxima |
| extrapolated_beyond | 2 x record length | S | requirements FR-21: 100-year flow labelled extrapolated on a 46-year record |
| common_water_years | [1998, 2023] | I | years all three sources cover (GloFAS via Open-Meteo from 1997, GRRR to 2023) |
| fallback | {'days': 5, 'factor': 2.0} | S | plan M7 fallback |
| peak_windows | {'2000': ['2000-02-26', '2000-02-27'], '2013': ['2013-01-23', '2013-01-23'], '2026': ['2026-01-15', '2026-01-16']} | I | M6 reported peak windows at Chókwè (satellite.EVENTS) |
| combined_flow_range | [11000.0, 22000.0] | S | requirements section 6 (22,000: DNGRH via INGD [S]; 11,000: TVM, a lead) |
| main_stem_range | [7000.0, 12000.0] | I | requirements section 6: 'far below 7,000 to 12,000' asks to check GloFAS first |
| release_step_h | 3 | P | time step of the release-case tables |
| release_anchor_0112_12 | 1,000 | I | [I] start of the rise, 'about 1,000 m³/s on 12 January' (the report's shape, docs/research/deep-research/mozambique-massingir-releases-2026-12-15.md, Recommendations; not a reported release) |
| release_anchor_0114_12 | 8,000 | S | [S] 8,000 m³/s on Wednesday 14 Jan, reservoir 91 % full, six gates (ARA-Sul via Rádio Moçambique, 15 Jan 2026: 'forçando descargas de oito mil metros cúbicos por segundo'; checked at source in docs/research/mozambique-m7-research-checked.md R1-26) |
| release_anchor_0116_00 | case peak | P | [P] the peak instant: the middle of the reported window 15 to 16 Jan (as M6's peak reference); the release dates are not stated to the hour |
| release_anchor_0118_12 | 5,000 | I | [L] lead, not checked at source: 5,000 m³/s on 18 Jan (Gaza governor; docs/research/mozambique-massingir-releases-checked.md item 11, a lead) |
| release_anchor_0119_12 | 6,500 | I | [L] lead, not checked at source: 6,500 m³/s on 19 Jan, a rebound (Gaza governor; docs/research/mozambique-massingir-releases-checked.md item 11, a lead) |
| release_anchor_0121_12 | 3,000 | S | [S] cut to 'aproximadamente três mil' by 21 Jan (DNGRH via AIM; docs/research/mozambique-massingir-releases-checked.md item 5) |
| release_anchor_0201_00 | 2,000 | P | [P] month-end: the middle of the reported 1,000 to 3,000 m³/s (the report's shape); no value is reported |
| release_case_low | 10,000 | S | inferred from official statements; minister Fernando Rafael, 15 Jan: 'cerca de 10 mil' (docs/research/mozambique-massingir-releases-checked.md item 2) |
| release_case_central | 14,000 | S | inferred from official statements; DNGRH, 21 Jan: 'cerca de 14 mil ... nos últimos oito dias' (docs/research/mozambique-massingir-releases-checked.md item 5) |
| release_case_high | 17,000 | S | inferred from official statements; STV via AIM, 16 Jan: 'from 10,000 to 17,000' (docs/research/mozambique-massingir-releases-checked.md item 4); at the edge of the outflow possible at 127.0 to 127.5 m (item 10, the report's inference) |
| release_case_sensitivity_15000 | 15,000 | S | inferred from official statements; DNGRH via INGD, 15 Jan: '15 mil metros cúbicos' (docs/research/mozambique-massingir-releases-checked.md item 1); optional run |

## Notes

- GloFAS v4.0 to 2025 is read from Open-Meteo's copy, not from the Early Warning Data Store: values may differ from the publisher's files by Open-Meteo's processing (its API data are CC BY 4.0, crediting GloFAS).
- GloFAS licence (CEMS-FLOODS datasets licence rev. 1, read 18 Dec 2026): free reproduction, distribution, communication to the public and adaptation, with no non-commercial clause; the data must not be presented as a flood warning; notice 'Generated using Copernicus Emergency Management Service information [Year]', and 'Contains modified Copernicus Emergency Management Service information [Year]' when modified; provided as is, without warranty.
- January 2026 GloFAS v4.0 values: Open-Meteo's day-one operational forecast (no v4.0 reanalysis held for 2026); Open-Meteo's consolidated_v4 ends on 31 May 2025.
- GloFAS v5.0 files not held: none. Every v5.0 number for a missing period (including the 2013 event when 2013 is missing) is absent, not estimated; return levels use the water years held.
- GloFAS v5.0 is held for October to April only (the wet season; a request holds two seasons within the 500-field limit). Its records therefore show the May to September days as missing; annual maxima need every day of November to April.
- GRRR ends on 23 Dec 2023: no 2026 values. GEOGLOWS v2 runs no reservoirs: the Elefantes flow below Massingir is unregulated in it. Whether GloFAS v4.0, v5.0 and GRRR model Massingir is not stated in what was read, including the EWDS dataset pages (research prompt R1).
- The GloFAS v5.0 reservoir parameters were computed from GloFAS v4.0 reanalysis flows upstream of each reservoir (LISFLOOD documentation: 'GloFASv4 reanalysis upstream of the reservoir for GloFASv5 tables'; docs/research/mozambique-m7-research-checked.md (commit 832185d on branch docs/mozambique-m7-research) R3-15), so v4.0's low bias on the Elefantes may carry into v5.0 at Massingir. Massingir meets every stated v5.0 reservoir criterion, but no named list was reachable (R1-8, R3-14).
- Every reported value in the peak table is context or a plausibility check, never a parameter; leads and ranges are labelled as such.
- 2026 hydrographs, release cases and their figure lie under holdout_2026; this record and report name 2026 numbers and are hold-out files (FR-16).
- Model and agents: built by Opus 5.5 (subagent) on 17 to 19 Dec 2026; no subagents. EWDS requests were sent one at a time by ewds_fetch (log under $FLOOD_CACHE).

Run time 54.8 s.
