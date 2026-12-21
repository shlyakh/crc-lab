# Research brief: data for a coastal flood module at Beira (stage M15)

For Claude Research. Written 19 Dec 2026 at the owner's request, to prepare stage M15 of the Mozambique flood plan
(`docs/flood/mozambique_implementation_plan.md`: coastal flooding and its damage, Beira and the Púnguè and Búzi
mouths first, then Quelimane). It follows the first coastal brief (`mozambique-coastal-research-prompts.md`), whose
report was checked at source in `mozambique-coastal-checked.md`; the five questions below are the gaps that note
lists.

## Background (do not research)

An independent screening study models river floods on the Limpopo at Chókwè with SFINCS and public data, and plans a
coastal module around Beira with the same tools: storm-tide return levels (COAST-RP v2), tide and non-cyclone surge
(CoDEC / GTSM), the DeltaDTM coastal terrain, and a check against Cyclone Idai (March 2019). Already established, with
sources: Idai's observed high-water marks near Beira were 2.9 m above mean sea level on the open coast and 3.6 m in the
estuary (Nederhoff et al. 2024, citing Deltares 2021); Idai arrived at neap tide; the World Bank's 2019 Disaster Risk
Profile models surge damage to buildings at about US$70 million a year nationally. FABDEM cannot be used (licence).
Everything the module uses must be open and redistributable, with attribution where required.

## Questions

1. **Earlier coastal hazard work for the World Bank.** The Deltares "Mozambique – Coastal Flooding Hazard Assessment"
   (2017, World Bank contract 7180360) and the GFDRR Innovation Lab storm-surge layers behind the 2019 Disaster Risk
   Profile: are the maps, model set-ups or data public, where, and under what licence? Same question for any coastal
   flood maps of Beira from the World Bank's Beira coastal protection or urban resilience projects.
2. **Idai validation data.** Are the Deltares 2021 Idai high-water marks published as a dataset (location, height,
   datum, method)? Any other surveyed water levels, wrack lines or flood depths from Idai at Beira, Búzi or the Púnguè
   mouth; and any published area flooded by the sea (as distinct from river and rain flooding) in Idai.
3. **Other cyclones at Beira and Quelimane.** Measured or modelled surge for Eline 2000, Favio 2007, Freddy 2023 (at
   Quelimane), Chido 2024, Jude 2025 and Gezani 2026, from RSMC La Réunion season reports, JRC/GDACS archives and
   peer-reviewed hindcasts. Give each figure as measured, modelled or forecast.
4. **Sea level at the coast.** The location behind the World Bank Climate Risk Country Profile's sea-level projections
   (0.24 m by 2050 and 0.75 m by 2100, SSP3-7.0); and the NASA/IPCC AR6 sea-level projections at Beira, Quelimane and
   Maputo by SSP for 2050 and 2100, with their likely ranges and the grid point used.
5. **Tide gauges and tides.** Tide-gauge records for Beira, Quelimane, Maputo and Inhambane at UHSLC, the IOC Sea
   Level Monitoring Facility, GESLA-3 and INAHINA: years held, datum, and the terms for reuse and redistribution.
   Published tidal ranges (spring and neap) at Beira and Quelimane.

## Rules

- **Primary sources first:** the data holders' own pages and metadata (World Bank, GFDRR, Deltares, 4TU, Zenodo,
  UHSLC, IOC, GESLA, NASA), RSMC La Réunion, JRC/GDACS, INAM, INAHINA, and peer-reviewed papers. Use news only for a
  fact no primary source gives, and say so.
- **Licences from the holder's own page or metadata**, quoted; "not stated" when none is given. Do not infer a licence.
- **Keep causes apart.** Report a figure as coastal only where the source attributes it to the sea; otherwise label it
  "cyclone, all causes". Label every water level as measured, modelled or forecast, with its datum.
- **One fact per entry, with its denominator** (place, event, datum, period) and its date. Where sources disagree,
  give both and say which is better sourced.
- **Every fact comes with a URL and a quote of at most 25 words.** If a page cannot be opened, say so (host and page)
  before relying on a snippet, and mark facts read only from a search snippet.
- **Do not estimate or compute** new figures. Report what the sources say.

## Output

1. **A ledger** as a JSON array, one object per fact:
   `{"id", "question": 1-5, "claim" (the fact in plain words), "value", "unit", "denominator", "title", "publisher",
   "url", "quote", "published", "read_on", "via": "fetch" | "search snippet", "licence", "notes"}`.
2. **A short summary per question** (3 to 5 sentences), citing ledger ids.
3. **What the module can use**: a table of datasets with coverage, licence and whether it can be redistributed.
4. **What's missing and what to search for next.**
