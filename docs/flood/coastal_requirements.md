# Coastal flood (storm surge + tide) — requirements

**Status:** draft for build, 30 Nov 2026.
**Proposed path:** `docs/flood/coastal_requirements.md`
**Companion:** `docs/flood/coastal_implementation_plan.md`
**Stage prefix:** C (coastal), alongside the existing F stages. Stage C0 checks the naming already used in `docs/flood` and adjusts if needed.

**Disclaimer, to print on every output:** Independent screening study using public data. Not endorsed by, or based on non-public information from, Con Edison, which is named only as the owner of the assets and as a source of public regulatory filings.

---

## 1. Purpose and question

The existing flood study covers a 4 km square of the Brooklyn waterfront and models flooding from rain only. Its four substations sit beside the East River, so rain alone is not a fair test of their flood risk.

This work adds coastal flooding (still-water storm tide) as a second hazard, treated as independent of rain. For each of the four substations it answers:

1. How often is the site wet from the sea?
2. How deep is the water at each return period?
3. What is the expected annual loss under the four substation damage-curve families?
4. What is the break-even cost of the 0.9 m raise?

Results are shown side by side: rain only, coastal only, and the two combined.

## 2. Scope

| | Content |
|---|---|
| **In — Scope A (one day, about 10 h; 8 h 40 min with the marked cuts)** | The four substations; coastal hazard curve; water-level-to-depth transfer function; depth-frequency curves; expected annual loss; break-even; Sandy replay; independent combination with rain; two threshold cases (unprotected and protected). |
| **Optional — stage C8 (about 3 h)** | A coastal parametric cover indexed on The Battery tide gauge. Only if Scope A is finished. |
| **Later — Scope B (26–34 h)** | About 16,827 buildings, a coastal year-loss table, VaR/CVaR, and an Oasis LMF cross-check. |
| **Out** | Dependence between rain and surge (compound events); waves (still water only, labelled); sea level rise beyond one labelled stress line; tidal or nuisance flooding; the future design level of the Brooklyn Clean Energy Hub beyond a note. |

Buildings and the existing rain parametric triggers stay rain-only in Scope A and are labelled so.

## 3. Definitions and datums

- **Elevations:** all in NAVD88, printed in both ft and m.
- **The Battery, NOAA station 8518750, 1983–2001 epoch:**
  - NAVD88 = MLLW − 2.77 ft
  - MHHW = +2.28 ft NAVD88
  - MSL = −0.20 ft NAVD88
- **Sandy peak at The Battery:** 14.06 ft MLLW = 11.29 ft NAVD88 (3.44 m), 30 Oct 2012 01:24 UTC. The 13.88 ft MLLW figure sometimes quoted is preliminary; use the verified value.
- **Still-water level (SWL):** storm tide. It already includes the astronomical tide. Never add tide again.
- **Unprotected case:** depth = max(0, SWL at site − asset ground elevation from the 1 m lidar).
- **Protected case:** depth = 0 while SWL is below the design level (DL). Once SWL ≥ DL, depth = SWL − ground (the wall is overtopped and the yard fills).
- **Out-of-service depth:** 1.25 m (default, as in the rain study); 0.5 m (sensitivity based on Sandy evidence, section 12).
- **FEMA data:** "effective" means the 2007 FIS/FIRM for New York City. "Preliminary" means the 2013/2015 preliminary FIS/PFIRM, which was successfully appealed by the City but still underlies the building code. Always label which is used.
- **[P]:** placeholder value, as elsewhere in the lab.

## 4. Functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-1 | A datum harness converts MLLW / MHHW / MSL / NAVD88 and ft / m at The Battery and Kings Point using NOAA's published datums. | Sandy 14.06 ft MLLW → 11.29 ft NAVD88 (±0.01); round-trip error < 0.001 m; unit tests pass. |
| FR-2 | A coastal hazard curve at the East River save point: CHS mean as central, CHS 95% confidence limit as high, FEMA / NOAA as low. Shifted +0.10 m from 1992 to 2026 mean sea level. | Curves are monotone. The downloaded CHS values are authoritative; any difference of more than 0.3 ft from the planning values in section 12 is flagged in the gallery. The source band is printed on the figure. |
| FR-3 | SFINCS water-level boundary forcing on the East River edge (mask value 2) from a Sandy-shaped hydrograph scaled so its total peak equals each target level. | Boundary peak equals the target peak to ±0.01 m. |
| FR-4 | A Sandy replay driven by the observed Battery record, 27–31 Oct 2012. | Verdict by the rules in section 9. |
| FR-5 | A ladder of 8–10 peak levels from 1.5 to 5.5 m NAVD88 gives a peak-level-to-depth table per substation. | Depth is non-decreasing with peak; dry below the first wetting level. |
| FR-6 | A depth-frequency `QuantileCurve` per substation, case and source at 2, 5, 10, 25, 50, 100, 250, 500 and 1000 years. Dry years are an exact point mass. No extrapolation beyond the hazard curve or the top of the ladder. | Probability of wet equals the hazard exceedance probability at the wetting level to ±1e-6. |
| FR-7 | Loss: pushforward through the four curve families to expected annual loss; break-even cost of the 0.9 m raise at 7%. | The existing rain-only numbers reproduce exactly (regression test). |
| FR-8 | Independent combination with rain: P(wet) = 1 − (1 − p_rain)(1 − p_coast); expected annual losses add; tail figures come from pairing years with a fixed-seed independent shuffle and summing losses year by year. Separate 1-in-100 losses are never added. | Analytic P(wet) matches the shuffled simulation to ±0.5 percentage points; combined expected annual loss equals the sum of the two. |
| FR-9 | A validation verdict against verified USGS high-water marks and the FEMA MOTF Sandy depth grid. | pass / fail / not judged by the rules in section 9. |
| FR-10 | Two threshold cases (unprotected; protected at DL) and two out-of-service depths (1.25 m; 0.5 m). | All four combinations are tabulated for every site that has them; case labels appear on every figure. |
| FR-11 | Optional C8: a parametric cover on The Battery annual-maximum water level. | A back-test table and a basis-risk table are produced. |

## 5. Data requirements

For each item record provenance in the CRC style: URL, retrieval time (UTC), vintage, SHA-256 of the file as downloaded, licence, and station or save-point ID. Write these to `data/coastal/provenance.json`.

| Dataset | Source and ID | Format | Licence | Notes |
|---|---|---|---|---|
| Hazard curves | USACE Coastal Hazards System (CHS), https://chs.erdc.dren.mil — NACCS study, save point 13898 (East River) and 11781 (The Battery). Confirm 13898 is the nearest suitable point to about 40.705 N, −73.975 W. | CSV / HDF5 | US federal, public | Mean and 95% confidence limit; 1992 sea level. May need a manual export from the web tool: if so, stop and ask the owner to download it. |
| Gauge record | NOAA CO-OPS API, https://api.tidesandcurrents.noaa.gov — stations 8518750 (The Battery) and 8516945 (Kings Point); products `hourly_height`, `water_level`, `datums`; datum NAVD, metric, GMT. | JSON / CSV | Public domain | Sandy at 6-minute resolution, 27–31 Oct 2012. Annual maxima from 1920 for C8. |
| FEMA flood study | FEMA Map Service Center / National Flood Hazard Layer: NYC preliminary FIS (2013/2015), transects K-48 (DUMBO) and K-49 (Vinegar Hill / Navy Yard); effective 2007 FIS. | PDF / shapefile | Public | Label effective versus preliminary. |
| Sandy high-water marks | USGS Short-Term Network, https://stn.wim.usgs.gov (event "Sandy"); USGS SIR 2015-5036 Table 7; USGS OFR 2013-1043 Table 6. | CSV / PDF | Public domain | Re-verify marks KIN-504, KIN-604, KIN-605 (section 12) before judging C2. |
| Sandy depth grid | FEMA Modeling Task Force (MOTF) Hurricane Sandy final depth grid. | Raster | Public | Sample at each substation. |
| Bathymetry | NOAA NCEI CUDEM, 1/9 arc-second, New York / New Jersey Harbor. | GeoTIFF | Public domain | Merged under the existing 1 m lidar. |
| Design levels | Con Edison 2015 capital filing, Appendix I "Substations Storm Hardening Projects" (Case 13-E-0030); Climate Change Resilience Plan, Feb 2025 (Case 22-E-0222); both at https://documents.dps.ny.gov. | PDF | Public filing | Reference only; quote with page. |
| Asset table | Existing repo (OpenStreetMap substations). | As in repo | ODbL | Keep the 4 of 6 records already used. |

## 6. Modelling assumptions (default → alternative)

1. **Hazard source.** Default: CHS save point 13898, mean curve, as central. High: CHS 95% confidence limit. Low: FEMA preliminary transects K-48 / K-49 and NOAA's gauge-based 1% level. Always present a band, because the sources differ by about 4 ft at the 100-year level.
2. **Sea level baseline.** Default: 2026, which is +0.10 m (+0.33 ft) on the 1992-epoch CHS and FEMA levels. Alternative: one labelled stress line at +16 in (0.41 m) by 2050.
3. **Farragut threshold.** Default: protected, DL = +14.0 ft NAVD88 (4.27 m), because the hardening project is recorded in a primary filing. Alternative: unprotected, because completion is not confirmed. Both are always shown.
4. **Hudson Avenue, Plymouth Street, Water Street.** Default: unprotected ground from lidar, because no hardening record was found. A protected case is added only if the owner supplies a design level. Hudson Avenue carries a note that a new 345 kV hub is being built on the site, due in 2027.
5. **Meaning of the 0.9 m raise.**
   - Unprotected sites: equipment raised by 0.9 m, so depth at the equipment = depth − 0.9 m.
   - Farragut protected: wall crest raised from +14.0 ft to +16.95 ft NAVD88 (5.17 m).
6. **Out-of-service depth.** Default 1.25 m. Sensitivity 0.5 m.
7. **Saltwater.** Default: the four curve families unchanged for both hazards; they do not distinguish salt from fresh water. Sensitivity [P]: scale the rain-case damage by 0.31 (range 0.17–0.80), leaving the coastal case unchanged. This reflects evidence that freshwater damage is a fraction of saltwater damage at the same depth (section 12).
8. **Return-period cap.** 1000 years. No extrapolation; anything beyond the cap is flagged, not estimated.
9. **Independence and pairing.** Coastal and rain are independent. Years are paired by a fixed-seed shuffle; the seed is recorded.
10. **Replacement values.** The existing [P] values, unchanged.
11. **Waves.** Ignored. The East River is sheltered and fetch-limited. Results are labelled "still water". Note that the FEMA levels include wave setup and the CHS levels do not.

## 7. Outputs

- **Tables.** Per site, case and hazard source: P(wet); depth at the nine return periods; expected annual loss for each of the four curve families; break-even cost of the raise. Rain, coastal and combined side by side.
- **Figures.** Hazard band with all sources; transfer function per site; depth-frequency per site and case with rain overlaid; Sandy replay map with marks and residuals; expected-annual-loss bars for rain, coastal and combined; optional parametric back-test.
- **Live page.** A "Coastal (surge + tide)" section on the flood page.
- **Slide.** One slide for the briefing deck, as text and figures for the owner to place.
- **Labels on every figure.** Source, vintage, verdict, and "screening grade; still water; waves excluded".
- **Cost benchmarks** printed beside the break-even figures (section 12).

## 8. Non-functional requirements

- Reproducible from a clean clone; all random steps seeded.
- All curves are CRC 1.1.0 objects (`QuantileCurve`, `Distribution`); no extrapolation or clamping.
- Every figure carries its source and a verdict.
- Placeholders are marked [P].
- No company is named as an audience or customer in any document or page.
- The ladder is at most 10 SFINCS runs.

## 9. Verdict rules

- **Sandy replay pass:** |bias| ≤ 0.15 m, RMSE ≤ 0.30 m, and extent hit rate ≥ 70% against the MOTF grid.
- **Small sample:** with fewer than 5 verified marks inside the model domain, report RMSE as "not judged" and judge each mark individually at |error| ≤ 0.30 m.
- **Ground check:** the lidar ground at mark KIN-504 must be within ±0.30 m of 2.10 m NAVD88 (6.9 ft).
- **Fail:** any threshold missed.
- **Not judged:** data missing or unverifiable.

## 10. Limitations to print

- Still water only; waves are excluded.
- Rain and coastal flooding are treated as independent. Evidence for New York shows they are not, so the joint tail is understated.
- Present-day (2026) sea level.
- One depth per substation.
- Replacement values and damage curves are placeholders; the curves are not saltwater-specific.
- Completion of the Farragut flood wall is not confirmed.
- Hazard sources disagree by about 4 ft at the 100-year level.
- Tidal (high-tide) flooding is not modelled; it is frequent, shallow, and below these sites' ground.

## 11. Open questions for the owner (with build defaults)

The build never waits on these; it uses the default and records it.

1. Is the Farragut wall built, and to what crest? **Default:** built to +14.0 ft, with the unprotected case also shown.
2. Should the out-of-service depth be 1.25 m or 0.5 m? **Default:** 1.25 m headline, 0.5 m sensitivity.
3. CHS mean or 95% limit as the headline? **Default:** mean.
4. Include the optional parametric stage C8? **Default:** yes, if Scope A is finished.
5. Should the parametric cover carry a named-storm condition? **Default:** no, with a note on its effect.

## 12. Evidence used to set these requirements

All figures below are planning inputs from public sources. Stages C1 and C2 re-check them against the downloaded data.

### 12.1 Published 100-year still-water levels near the site (ft NAVD88)

| Source | 10-yr | 50-yr | 100-yr | 500-yr |
|---|---|---|---|---|
| NOAA gauge statistics, The Battery | 5.8 | — | 7.3 | — |
| FEMA 2007 effective, The Battery | 6.4 | 7.9 | 8.6 | 10.8 |
| Orton et al. 2016 (converted) | — | — | ≈ 9.0 | — |
| FEMA preliminary, transect K-49 (Vinegar Hill / Navy Yard) | 6.9 | 9.7 | 10.9 | 14.0 |
| FEMA preliminary, transect K-48 (DUMBO) | 6.8 | 9.7 | 11.0 | 14.3 |
| CHS / NACCS save point 13898 (East River), mean, 1992 sea level | — | — | 11.8 | 15.6 |
| CHS / NACCS save point 11781 (The Battery), mean, 1992 sea level | — | — | 12.4 | 16.5 |

CHS 1000-year values: 17.3 ft (13898) and 18.4 ft (11781).

### 12.2 Sandy water levels in and near the square

USGS high-water marks, read from report tables and to be re-verified in the STN database:

| Mark | Location | Lat, lon | Peak (ft / m NAVD88) | Above ground | In square |
|---|---|---|---|---|---|
| HWM-NY-KIN-504 | DUMBO | 40.70396, −73.99049 | 11.3 / 3.44 | 4.4 ft (1.34 m); ground ≈ 6.9 ft (2.10 m) | yes |
| HWM-NY-KIN-604 | DUMBO | 40.70400, −73.98944 | 11.0 / 3.35 | 1.6 ft (0.49 m); ground ≈ 9.4 ft (2.87 m) | yes |
| HWM-NY-KIN-605 | DUMBO, same point | 40.70400, −73.98944 | 10.9 / 3.32 | not reported | yes |
| HWM-NY-KIN-510 | Williamsburg | 40.71887, −73.96524 | 11.24 / 3.43 | — | just north; check |
| HWM-NY-KIN-724 | Sunset Park | 40.66524, −74.01270 | 11.27 / 3.44 | — | no; do not use |

No USGS mark or sensor was found in the Vinegar Hill or Navy Yard part of the square. The Brooklyn Navy Yard's own resilience strategy reports four to six feet of water in the Yard during Sandy.

### 12.3 The four sites

| Site | What it is | Sandy record | Hardening record |
|---|---|---|---|
| Farragut, 89 John St | 345 kV transmission substation; supplies the Plymouth Street and Water Street area stations | Company filings: "not impacted" / "not directly impacted". The June 2013 plan records sinkholes on site. The City's 2013 resilience report says it came close to flooding. Not among the stations shut down by flooding. | Project 25503-13: perimeter wall or raised knee wall, flood doors, sealed penetrations, nitrogen pumps; about $5.0 M; design level +14.0 ft NAVD88; ground +9.6 to +18.9 ft NAVD88. Planned for 2014–2015; completion not confirmed. |
| Hudson Avenue | Former generating station site; being rebuilt as a 345 kV hub, first stage due 2027 | None found | None found |
| Plymouth Street | Area (load-serving) substation, supplied from Farragut | None found | None found |
| Water Street | Area substation, supplied from Farragut | None found | None found |

Voltages for Plymouth Street and Water Street are not stated in the filings found; the 138 kV label from OpenStreetMap stays as [P].

Sandy marks two blocks from Farragut (3.35–3.44 m) are above Farragut's lowest ground (2.93 m). Water on the low part of the yard, with critical equipment on higher ground staying dry, would be consistent with all three accounts. This is an inference, not a record.

### 12.4 Depth that took substations out of service in Sandy (Manhattan)

Depths are differences within one local datum, so they are valid as depths.

| Station | Water above ground floor or grade | Result |
|---|---|---|
| East 36th Street | about 0.30 m | Service compromised |
| East River 69 kV | about 0.49 m | Service compromised |
| Seaport | about 2.0 m | Flooded |
| East 13th Street | Water about 14 ft against a 12.5 ft design | Supply to lower Manhattan lost; about 220,000 customers; about four days |

This is why the 0.5 m out-of-service sensitivity is required: stations with grade-level control rooms and relays lost service well below 1.25 m. No public repair-cost-versus-depth data was found, so the four curve families can be bounded by Sandy but not calibrated.

### 12.5 Design standards

| Standard | Definition | Value at Farragut |
|---|---|---|
| FEMA + 3 (July 2013) | Preliminary 1% level + 1 ft sea level rise + 2 ft freeboard | +14.0 ft NAVD88 (4.27 m) |
| FEMA + 5 (2023 / 2025 resilience plan) | 1% level + 3 ft sea level rise + 2 ft freeboard | about +16.0 ft NAVD88 (4.88 m), derived, not published for this site |

### 12.6 Cost benchmarks for the break-even comparison (project totals, nominal)

| Site | Cost |
|---|---|
| Rainey | $1.0 M |
| Vernon | $1.3 M |
| Farragut | $5.0 M |
| East River | $7.3 M |
| East 36th Street | $7.4 M |
| Seaport | $8.95 M |
| Fresh Kills | $21.9 M |
| Gowanus | $22.8 M |
| Goethals | $25.6 M |
| East 13th Street | $188 M final |

The rain-only break-even for the raise is $94k–$3.2 M, below most real projects.

### 12.7 Saltwater

No published substation curve separates salt from fresh water. An expert elicitation on transit assets (Martello et al. 2023, *Journal of Flood Risk Management*) put freshwater damage at 17–80% of saltwater damage at the same depth, expected value 31%.

### 12.8 Parametric precedent (for C8)

- A New York transit authority's catastrophe bonds (2013, 2020, 2023) trigger on a modelled storm-surge index for areas that include The Battery and Kings Point. They are binary and limited to named storms. The datum of the index is not stated in the public sources seen, so treat the published trigger levels as a modelled index, not gauge readings.
- National Weather Service flood thresholds at The Battery: minor 7.0, moderate 8.3, major 9.4 ft MLLW (4.23 / 5.53 / 6.63 ft NAVD88). NOAA reported 24 high-tide flood days at The Battery in May 2023–April 2024. These levels are 3–5 ft below Farragut's lowest ground, which is why tidal flooding is out of scope.

### 12.9 Main sources

- USACE Coastal Hazards System: https://chs.erdc.dren.mil
- NOAA datums, The Battery: https://tidesandcurrents.noaa.gov/datums.html?id=8518750
- USGS SIR 2015-5036: https://pubs.usgs.gov/sir/2015/5036/sir20155036.pdf
- NHC Sandy report: https://www.nhc.noaa.gov/data/tcr/AL182012_Sandy.pdf
- Con Edison Post-Sandy Enhancement Plan (June 2013): https://www.coned.com/-/media/files/coned/documents/services-outages/post-sandy-enhancement-plan.pdf
- Con Edison Appendix I, Substations Storm Hardening Projects: https://documents.dps.ny.gov/public/Common/ViewDoc.aspx?DocRefId=%7B1DEEDFE2-7D60-4EAC-8C4D-3E8295BCE0AA%7D
- Con Edison Climate Change Resilience Plan 2025: https://www.coned.com/-/media/files/coned/documents/our-energy-future/our-energy-vision/storm-hardening-enhancement-plan/climate-change-resilience-plan-2025.pdf
- DOE / LBNL Con Edison case study (2024): https://www.energy.gov/sites/default/files/2024-06/060624_GDO_LBNL_NY_Con_Edison.pdf
- Brooklyn Navy Yard resilience strategy: https://www.brooklynnavyyard.org/brooklyn-navy-yard-resilience-strategy/
- Orton et al. 2016: https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2016JC011679
- SFINCS input documentation: https://sfincs.readthedocs.io/en/latest/input.html
- HydroMT-SFINCS water-level forcing: https://deltares.github.io/hydromt_sfincs/stable/_generated/hydromt_sfincs.SfincsModel.setup_waterlevel_forcing.html
- NOAA high-tide flooding outlook: https://tidesandcurrents.noaa.gov/high-tide-flooding/annual-outlook.html
