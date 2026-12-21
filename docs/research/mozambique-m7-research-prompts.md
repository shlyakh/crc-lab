# Mozambique M7: three questions for Claude Research

Date: 2026-12-17. Written by the M7 build (Opus 5.5, subagent) from the open points of
`docs/flood/reports/MZ7-flow-forcing-envelope.md`. Nothing here was searched in the session beyond quick lookups
of the GloFAS, Open-Meteo and GRRR access pages.

How to use:
1. Paste each prompt below into Claude Research as it stands; each one is self-contained.
2. Save each report unedited as `deep-research/mozambique-<topic>-<date>.md` and add a line to
   `deep-research/README.md`.
3. Check the statements that set a parameter at their source, in a `-checked.md` note, as was done for
   `mozambique-massingir-releases-checked.md`. Until then each statement is a lead.

The owner's decisions these feed: whether GloFAS v4.0 or v5.0 can force the Elefantes branch at all (the M7
fallback stopped it), which source's return levels drive FR-21, and Q13.

---

## R1. Massingir in the global flow models, and the Elefantes flood peaks of 2000, 2013 and 2026

> I am building an open flood model of the lower Limpopo in Mozambique (Chókwè, Gaza Province). Its Elefantes
> (Olifants) boundary sits just below Massingir Dam. I compared three global river-flow models there: GloFAS
> v4.0 (read through the Open-Meteo Flood API), Google's GRRR reanalysis (model_id_8583a5c2_v0) and the
> GEOGLOWS v2 retrospective. For February 2000 GloFAS v4.0 peaks at about 3,800 m³/s on 11 February, GRRR at
> about 1,700 on 14 February and GEOGLOWS at about 1,900 on 22 February, while a CFBR paper on the dam's
> rehabilitation (Del Rey, Munguambe, Moquet) says "Un débit de pointe de 15 800 m3/s fut relevé au droit du
> barrage" in 2000, with no date.
>
> Find, with sources:
> 1. Whether Massingir is represented as a reservoir in GloFAS v4.0 and in GloFAS v5.0 (the published reservoir
>    lists or the documentation of each version's reservoir module), in GRRR, and in GEOGLOWS v2.
> 2. The date and hour of the February 2000 peak at Massingir, and whether 15,800 m³/s was an inflow, an outflow
>    or a flow measured below the dam, and how it was measured or estimated (ARA-Sul, DNA, the dam's operator,
>    hydrology studies for the 2002 design-flood review, LIMCOM, SADC or World Bank reports).
> 3. Any published peak inflow, outflow or below-dam flow at Massingir, or on the Olifants at the South African
>    border (for example Mamba weir, DWS B7H015, or the Letaba confluence), for January 2013 and January 2026,
>    with dates.
> 4. Any published daily series of Massingir releases for any flood (2000, 2012, 2013, 2023, 2026).
>
> Rules: every statement comes with the URL of the page or document where it is written and a short quote (at
> most 25 words) in the original language. Say plainly when something is not found. Separate measured values
> from estimates and from press statements. Do not compute anything yourself unless asked; if you do, label it
> as your calculation.

---

## R2. Annual maximum flows at Combomune (E-33), Chókwè (E-35) and Massingir (E-607)

> I need observed annual maximum flows on the lower Limpopo in Mozambique to check three global flow models
> whose return levels disagree by a factor of four to ten. At Combomune the fitted 5-year flow is about 900 m³/s
> in Google GRRR, about 3,500 in GEOGLOWS v2 and about 4,800 in GloFAS v4.0; below the Elefantes confluence it is
> about 850, 4,700 and 5,400 m³/s. A UEM/WaterNet working paper gives the 5-year flood at E-35 (Chókwè) as
> 3,639 m³/s.
>
> Find, with sources:
> 1. Published annual maximum series (a table or a figure with values) of daily or instantaneous flow at E-33
>    Combomune, E-35 Chókwè, E-372 Macarretane, E-36 Sicacate/Chibuto and E-607 Massingir, for any years, with the
>    agency (DNA, DNGRH, ARA-Sul) and whether values are measured or derived from a rating curve.
> 2. Published flood-frequency results at those stations (return period, flow, distribution, record years).
> 3. The peak flow at each station in February 2000 and January 2013, with dates, and how each was estimated.
>    Note: reported values for the 2000 peak at Chókwè range from 9,214 m³/s (Dgedge 2022, who also gives that
>    figure for Xai-Xai) to 12,973 (Sinate thesis) and 19,967 m³/s (an estimate in a source table); I want the
>    primary origin of each.
> 4. The long-term mean annual flow at E-33 and E-35, for a check on the models' mean flows (about 80 to
>    250 m³/s depending on the model).
>
> Rules: every statement comes with the URL of the page or document where it is written and a short quote (at
> most 25 words) in the original language. Say plainly when something is not found. Separate measured values
> from estimates. Do not compute anything yourself unless asked; if you do, label it as your calculation.

---

## R3. GloFAS v5.0 for the Limpopo: coverage of January 2026, open access, and published thresholds

> I need GloFAS v5.0 daily river discharge for three points on the lower Limpopo in Mozambique (Combomune
> 23.50 S 32.47 E; below Massingir Dam 23.91 S 32.16 E; Chókwè 24.52 S 33.00 E), for 1980 to 2025 and for
> January 2026, and the GloFAS v5.0 return-period thresholds for the same cells. The Early Warning Data Store
> needs an account, which I do not have yet.
>
> Find, with sources:
> 1. Whether the GloFAS v5.0 historical (reanalysis) dataset on the Early Warning Data Store covers January
>    2026, and from what date v5.0 replaced v4.0 operationally; whether v4.0 remains downloadable and until when.
> 2. Every route to GloFAS v5.0 data without an EWDS account (for example a public bucket, a WMS/WCS, Google
>    Earth Engine, Open-Meteo or another redistributor), with the licence that applies to each.
> 3. The licence text of the CEMS-FLOODS datasets (the "CEMS-FLOODS datasets licence"), and whether derived
>    tables of daily discharge at a few points may be published under it with attribution.
> 4. How GloFAS v5.0's published return-period thresholds are computed (distribution, period, the trend
>    adjustment), and where the threshold files are.
> 5. Whether the GloFAS v5.0 reservoir list includes Massingir (Mozambique) and Cahora Bassa.
>
> Rules: every statement comes with the URL of the page or document where it is written and a short quote (at
> most 25 words). Say plainly when something is not found.

Partly answered on 18 Dec 2026 from the EWDS dataset pages, read with the owner's account (data card
`glofas-v5-ewds`): question 1 in part (v5.0 consolidated runs from 1980-01-01 to 2026-09-30, so January 2026
is covered; v4.0 consolidated is still offered to 2026-09-30; the date v5.0 replaced v4.0 operationally was
not read) and question 3 in part (the CEMS-FLOODS terms allow distribution and adaptation with the notice
"Contains modified Copernicus Emergency Management Service information [Year]"). Questions 2, 4 and 5 stay
open; the dataset pages read do not name Massingir or a reservoir list.
