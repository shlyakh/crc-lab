# Coastal flood: questions for the owner

Each row is a point where the plan says "stop and ask" or where the build met something the plan did not
foresee. The build went on with the default in the last column (agreed on 30 Nov 2026: hard stops for a
changed rain regression or a failed datum check only). Nothing here is merged into `main` or shown on a
demo page until the owner has read it.

Times are New York time, night of 30 Nov to 1 Dec 2026.

| # | When | Stage | What was found | Plan's rule | What the build did meanwhile |
|---|---|---|---|---|---|
| Q1 | 23:35 | C0 | Water Street's ground (8.7 m NAVD88) is about 3 m above the top of the ladder (5.5 m). Hudson Avenue's (6.2 m) is above it too. | "Any substation is dry at 5.5 m": stop and ask | Both stay in every table as "dry to the top of the ladder"; no number is made up for them. |
| Q2 | 23:35 | C0 | A four-day Sandy replay would take 1.5 to 2.5 hours; 24 simulated hours took about 70 minutes when timed. | "One SFINCS run takes long enough that the ladder cannot fit its time box": stop and ask | Every run covers 10 hours: from the low water 8 hours before the peak to 2 hours after it, the first 2 hours a ramp from 0 m. The ladder runs one rung at a time, most useful rungs first (3.5, 4.0, 3.0, 5.0, 5.5, then 4.5, 2.0, 2.5, 1.5). Downstream stages are built on the bathtub transfer function first and switched to the solver's when the ladder is in. |
| Q3 | 23:38 | C3 | Read by the rain study's measure (the depth exceeded on 25 m² of open ground), Farragut is "wet" at 1.5 m: its outline runs to the bulkhead and about 1,150 m² of it, within 2 to 20 m of the river, is bank below 2.8 m. | "Any substation is wet below 1.5 m": stop and ask | Coastal depth follows the requirement's own definition (still-water level at the site less the asset's ground level). The ground level of a site is the 5th percentile of the open ground in its outline [P]: 2.89 m at Farragut, against 2.93 m (+9.6 ft) in the owner's filing. The 25 m² depth is stored beside it. Rain and coastal depths at a site are therefore not the same measure; the tables say so. |
| Q4 | 23:40 | C2 | The three DUMBO marks of §12.2 (KIN-504, KIN-604, KIN-605) lie 219 m, 130 m and 130 m west of the square's west edge, not inside it. Only one mark (KIN-510 by position) is inside the model. | "A verified mark ID, location or elevation differs from §12.2": stop and ask | With one mark inside, root-mean-square error and bias are "not judged" and the mark is judged alone at 0.30 m (§9). The three outside marks are shown beside the model's river level and not judged. |
| Q5 | 23:40 | C2 | The USGS database carries no names for these marks (every label is "no_label"), no height above ground and no approval entry; elevations are rounded to 0.1 ft. Positions and elevations agree with §12.2 to rounding. | Same rule | Marks are matched to §12.2 by position and elevation; the names stay as the report tables give them, marked "not confirmed in the database". |
| Q6 | 23:40 | C2 | Lidar ground at KIN-504's position is 2.41 m; §9 asks for 2.10 m ± 0.30 m. It misses by 0.01 m. | "The Sandy replay fails any §9 threshold": stop and ask | Reported as measured, with the range of ground within 3 m and 10 m of the mark. Nothing is adjusted. |
| Q7 | 23:50 | C1 | CHS save point 13898 is at 40.7368 N, −73.9624 W, 3.7 km north of the site, and 11781 is in the Upper Bay near the Narrows, 11 km away, not at The Battery. Point 13850 is 106 m from the site. | "If a nearer one exists, use it and record why" | 13850 is the central curve; 13898, 11781 and two other near points are kept for comparison. |
| Q8 | 23:50 | C1 | CHS publishes metres above mean sea level, not feet NAVD88. Converted with CHS's own key, the 100-year mean is about 10.96 ft NAVD88 at 13898 (planning value 11.8 ft) and 11.13 ft at 11781 (planning value 12.4 ft): 0.8 and 1.3 ft lower. | "Flag any difference above 0.3 ft"; the download is authoritative | Flagged in the C1 record and on the figure. The planning values are not used in any result. The files do not state their sea-level epoch, so the +0.10 m shift to 2026 stays an assumption [P]. |
| Q9 | 23:50 | C2 | The USGS marks service at its old address refuses scripts; the marks were read from USGS's current official address (`api.waterdata.usgs.gov/stnservices`). A fetching agent also found an unofficial copy on ArcGIS Online and was stopped by the permission system when it tried to write a file from it. | none | The unofficial copy is not used. |
| Q10 | 23:50 | C2 | CUDEM bathymetry was fetched (river bed about −14 m median) but is not merged: a deep river shortens the time step about threefold. | Plan C2 step 1 | The river stays at the lidar's water surface (−1.62 m). Over 4 km this moves the time of the peak by minutes, not its height: an assumption [P], stated in the C2 record. |
| Q11 | 03:20 | C2 | The replay puts 0.55 m of water above Farragut's ground level in Sandy, with about 33,500 m² of the yard wet. FEMA's Sandy depth grid shows 82% of the outline wet, median depth 0.19 m. The owner's filings say the station was "not impacted". | "The Sandy replay fails any §9 threshold": stop and ask (C2's verdict is fail on the KIN-504 ground check and on the marks lying outside the square; the one mark inside is matched to 0.03 m and the extent to 88%) | The three statements are shown side by side on the page, with the requirement's "low part of the yard" reading labelled as an inference. Every downstream figure carries C2's verdict. |
| Q12 | 03:45 | C6 | An independent review found that the break-even of raising Farragut's wall credited all loss from years rarer than 1,000 as avoided (the raised crest lies just beyond the curve's end). | none | Fixed: no credit is taken beyond the curve's end; the full-credit figure is shown as the upper end of a range. Central source, Williams max family: $1.64 M to $2.52 M (was $2.52 M). No unprotected figure moved. |
| Q13 | 03:45 | C7 | The §10 line "hazard sources disagree by about 4 ft at the 100-year level" is not true of the downloaded data: FEMA preliminary K-49 and the CHS mean differ by 0.13 ft; the band is 3.2 ft wide, from the CHS 95% limit. | §10 says to print the line | Replaced on the page and slide by the built band's own numbers and a sentence that the planning note is not found in the data. |
| Q14 | 03:45 | C6 | "+16 in (0.41 m) by 2050" in §6 does not say against which baseline. | none | Two stress rows: +0.41 m on the curves' 1992 level (+0.31 m on 2026) and +0.51 m on 1992 (+0.41 m on 2026), each labelled exactly. |
| Q15 | 03:45 | C5, C6 | Years rarer than the end of a hazard curve are counted at the end's depth. For Farragut behind its wall that part is 35 to 39% of the coastal expected annual loss on the central curve and about 85% on the low curve, which ends at 500 years with the wall first overtopped at 1 in 422. | "Any result would need extrapolation beyond 1000 years": stop and ask | Nothing is extrapolated. The share is printed beside each figure. The low-source loss for the protected case is mostly that held tail and should not be quoted alone. |
| Q16 | 03:15 | all | The machine slept from about 00:20 to 03:15 and stalled the ladder. | none | A keep-awake runs for 12 hours from 03:15 (mains power, lid open). |

## Open questions from the requirements (§11), with the default the build uses

1. Farragut wall: built to +14.0 ft, with the unprotected case also shown.
2. Out-of-service depth: 1.25 m headline, 0.5 m sensitivity.
3. Headline hazard: CHS mean.
4. Stage C8: only if Scope A is finished.
5. Named-storm condition: no.

## A question the build raises

Which site leads the side-by-side table? The rain study's lead is Hudson Avenue; the sea reaches only
Farragut at ordinary return periods. Default: Farragut first for coastal and combined, Hudson Avenue kept
as the rain lead, all four rows shown.
