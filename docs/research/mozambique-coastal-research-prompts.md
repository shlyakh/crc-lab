# Research brief: is coastal flooding a problem for Mozambique?

For Claude Research. Written 18 Dec 2026 at the owner's request ("lets first find out if it is an issue"). The answer
decides whether a coastal and cyclone-surge stage is added to the Mozambique flood plan
(`docs/flood/mozambique_implementation_plan.md`, proposed stage M15) and whether the story can name coastal floods
as a hazard.

## Background (do not research)

An independent screening study maps river flood hazard and exposure in Mozambique from public data: the JRC global
river flood maps for the whole country, and its own 2D model (SFINCS) of the Limpopo at Chókwè, checked against the
floods of 2000, 2013 and 2026. Coastal and cyclone-surge flooding are out of its scope today. The same lab has a
coastal flood study for Brooklyn (storm surge and sea-level rise through Climate Risk Commons). This brief asks only
whether coastal flooding matters enough in Mozambique to add, and what open data would support it.

## Questions

1. **How big a problem is it?** How much of Mozambique's disaster loss (deaths, people affected, damage) comes from
   coastal flooding, meaning storm surge, cyclone-driven coastal inundation and high tides, as distinct from river
   flooding and from rain on the spot? Give figures by event where published, labelled by what they count.
2. **Past events.** The cyclones with documented storm surge on the Mozambican coast in the last 30 years (for example
   Idai 2019 at Beira, Eline 2000, Favio 2007, Dineo 2017, Freddy 2023, and any in 2024–2026): the surge height
   measured or modelled, the area flooded by the sea, and the deaths and damage attributed to the surge itself,
   where sources separate it from rain and river flooding.
3. **Where.** Which coastal cities and districts are most exposed (for example Beira, Quelimane, Maputo, Xai-Xai at
   the Limpopo mouth, Inhambane, Pemba)? Population and assets in the low-elevation coastal zone, from published
   studies.
4. **The Limpopo mouth.** Does the sea or a storm surge raise flood levels at Xai-Xai or further up the Limpopo
   (backwater, combined river and surge flooding)? How far inland does the tide reach on the Limpopo?
5. **Sea-level rise.** Published projections of sea-level rise and of coastal flood frequency for the Mozambican
   coast, with scenario and period.
6. **Open data for a model.** Open, redistributable data that a coastal flood study would need: global storm-surge
   and extreme sea-level datasets (for example GTSR, COAST-RP, Aqueduct coastal, CoDEC) and whether they cover
   Mozambique; coastal DEMs better than 30 m; tide gauges on the coast with open records; published coastal flood
   hazard maps for Mozambique. Give each one's licence.
7. **Who already does it.** Coastal flood hazard or risk studies for Mozambique by INGD, the World Bank, UNDRR, or in
   peer-reviewed papers, with their method and whether their maps or data are public.

## Rules

- **Primary sources first:** INGD (the disaster management agency), INAM (the meteorological institute), the World
  Bank, UNDRR, OCHA and ReliefWeb reports, Copernicus EMS, IPCC AR6, and peer-reviewed papers. Use news only for a
  fact no primary source gives, and say so.
- **Keep the causes apart.** Most cyclone reports mix wind, rain, river and surge damage. Report a figure as coastal
  only where the source attributes it to the sea; otherwise label it "cyclone, all causes".
- **One fact per entry, with its denominator** (national, one city or one district; deaths, affected or displaced;
  which event) and its date. Where sources disagree, give both and say which is better sourced.
- **If a page cannot be opened, report it** (the host and page) before relying on a snippet, and mark facts read only
  from a search snippet.
- **Do not estimate or compute** new figures. Report what the sources say.

## Output

1. **A ledger** as a JSON array, one object per fact:
   `{"id", "question": 1-7, "claim" (the fact in plain words), "value", "unit", "denominator", "title", "publisher",
   "url", "published", "read_on", "via": "fetch" | "search snippet", "notes"}`.
2. **A short summary per question** (3 to 5 sentences), citing ledger ids.
3. **A verdict** in two or three sentences: is coastal flooding a material hazard for Mozambique compared with river
   flooding, and where?
4. **What's missing and what to search for next.**
