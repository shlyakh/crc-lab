# Mozambique coastal flooding, present day: a screening stage from published maps (M15a)

Date: 20 Dec 2026. Owner: "let's do current coastal here" (this computer); forward projections follow on the other
computer with CRC Open. This is the coastal counterpart of M1 and M2 (published river maps, then people and cropland
on that land). It is **not** M15 of the plan (the Beira model with SFINCS, checked against Idai), which waits for
M7 to M10 and for the research brief `docs/research/mozambique-coastal2-research-prompts.md`.

## Question

Where does the sea flood Mozambique's coast today, by return period, according to published open maps; how many
people and how much cropland are on that land; how does that compare with the river flood maps; and how far do two
published coastal maps agree at Beira?

## Data (probed at source on 20 Dec 2026; both read for Beira)

| | A. WRI Aqueduct Floods, coastal | B. Deltares Global Flood Maps |
|---|---|---|
| Use here | **Main map**, whole coast | **Second opinion at Beira**, 90 m and 1 km |
| Files | `https://aqueduct.wridata.org/AqueductFloods20/inuncoast_historical_nosub_hist_rp{0002,0005,0010,0025,0050,0100,0250,0500,1000}_0.tif` | `https://deltaresfloodssa.blob.core.windows.net/floods/v2021.06/global/MERITDEM/{90m,1km}/GFM_global_MERITDEM{90m,1km}_2018slr_rp{NNNN}_masked.nc`, variable `inun` |
| Access | plain HTTPS; rasterio `/vsicurl`; 46 MB per global file | SAS token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/deltaresfloodssa/floods` (no key, about 45 min); ranged reads with h5py over fsspec (rasterio's netCDF driver fails on /vsicurl); 1.1 GB per 90 m file, 14 MB per 1 km file |
| Grid | 30 arc seconds, EPSG:4326, float32 depth in m, nodata -9999 | 3 arc seconds or 30, EPSG:4326, float32 m, fill -9999 |
| Baseline | "hist": tide and surge 1979 to 2014 (GTSR), MERIT terrain | sea level 2018, tide and surge 1979 to 2018 (GTSMip6, ERA5), MERIT or NASADEM |
| Method | static ("bathtub") flooding with 0.5 m/km attenuation, only land connected to the sea | the same kind of method |
| Licence | CC BY (WRI portal); cite Ward et al. 2020, "Aqueduct Floods Methodology", WRI | CDLA-Permissive-1.0; Deltares report 11206409-003-ZWS-0003 (2021) |
| Limits to print | no flood defences; sea and rivers not combined; about 1 km; "should not be used for detailed flood inundation mapping" | no defences; no waves, rain or river flow; cyclone surge likely too low (ERA5); no subsidence |

Why A is the main map: it reads directly, has nine return periods, its grid is the scale of the JRC country view,
and its licence is already checked (D5 in `docs/research/mozambique-coastal-checked.md`). Why B is only a second
opinion: at 90 m its 100-year depths reach 8 to 13 m at Beira and Quelimane in the probe, which is not a plausible
surge depth; the disagreement is itself a finding and is reported, not hidden.

## What to compute

1. **Hazard, whole coast (A):** for each return period, the land in Mozambique the sea floods: area in km², by
   depth class. Land only: inside the COD-AB country outline, permanent water left out with the same mask M1 and M2
   use. Depth classes for the sea are set here: under 0.5 m, 0.5 to 1 m, 1 to 2 m, over 2 m (placeholders of this
   study, labelled so).
2. **Exposure (as M2):** people (GHSL 2025) and cropland (WorldCover 2021) on that land, per return period, national
   and by province. Buildings only if the M2 building table is in the cache; otherwise say "not computed".
3. **Sea against river, once in 100 years:** land, people and cropland flooded by the sea only, by rivers only (JRC,
   the M1 and M2 variant `spurious_masked`) and by both, national and by province. State the grids and how they were
   brought together; the two maps come from different models and are not added into one probability.
4. **Two maps at Beira:** in a box around Beira and the Púnguè and Búzi mouths (propose it; about 34.3 to 35.3°E,
   20.4 to 19.4°S), the 100-year flooded land and the depth distribution from A, from B at 1 km and from B at 90 m:
   areas, overlap (critical success index between each pair on a common grid), share of cells over 5 m.
5. **A plausibility check, not a validation:** E5 of the checked note gives two Idai high-water marks near Beira
   (2.9 m above mean sea level on the open coast, 3.6 m in the estuary; Nederhoff 2024). Report the still-water
   level each map implies near Beira for 100 years only if the files give it or it can be derived without invention;
   otherwise report the depth range and say that depth and water level are different things. No tuning.

## Outputs

- Code in `src/flood_lab/mozambique/` (a coastal module and its sources), following M1 and M2: fetch with a cache
  and data cards, an independent reading where one is cheap, a record in the test gallery, tests offline on small
  fixtures, written atomically. It must not change `page_mozambique.py` or `site/mozambique/data/meta.json`.
- Page data in files of their own: `site/mozambique/coastal/coastal.json` (figures, tables, legends, sources, limits,
  how computed) and images `coastal_*.png` on the conventions of `layers.json` (bounds, coordinates, row repeats),
  for every return period at about 1 km for the country, and the Beira box at 90 m (B) and 1 km (A) for 100 years.
  New colour tokens for the sea go in `site/shared/tokens.css` (a ramp that cannot be confused with the river blue
  or the people orange).
- A report `docs/flood/reports/MZ15a-coastal-screening.md` with every number from the record, and a `just` recipe.
- The plan and requirements get one paragraph each that names this stage and keeps M15 as it is.

## Rules

Never invent a number; if a source cannot be read, stop and say so. Every dataset gets a data card. Label results
"screening". Outside facts only from `docs/research/mozambique-coastal-checked.md` entries marked [S].
