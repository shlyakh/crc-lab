# Research brief: outside context for the Mozambique flood story

For Claude Research. Written 16 Dec 2026 by the design session. The answers replace the "[Context, sourced
later: …]" stand-ins in the story (`site/mozambique/story/`) and feed beats 1, 4, 5 and 6 of the v2 design
(`docs/flood/work-items/mozambique-story-maps-design.md`).

## Background (do not research)

An independent screening study maps river flood hazard and exposure in Mozambique from public data: the JRC global
river flood maps, GHSL population, ESA WorldCover cropland, and Copernicus EMS satellite flood outlines. The story is
for the general public. Every figure the study computes comes from its own pipeline. This research supplies only the
**context** around those figures, so each fact needs a primary source.

## Questions

1. **Rivers.** Which major rivers enter Mozambique from neighbouring countries (for example the Zambezi, Limpopo, Save,
   Púngoè, Búzi, Incomati, Umbeluzi, Maputo and Rovuma), and from which countries? What share of Mozambique's surface
   water originates upstream of its borders? Which are the most flood-prone?
2. **The 2000 flood on the Limpopo (February to March 2000).** Peak dates at Chókwè; how deep the town of Chókwè
   flooded; people killed and displaced (Limpopo basin and national, labelled separately); the peak water level or
   discharge at the Chókwè gauge (E-35), if published.
3. **The January 2013 flood on the Limpopo.** The same facts as for 2000: dates, Chókwè's evacuation, deaths and
   displacement, the gauge peak at Chókwè.
4. **The January 2026 flood on the Limpopo.** The date of the peak at Chókwè (needed to say how many days after the
   peak the 18 January 2026 satellite image was taken; Copernicus EMS activation EMSR857); deaths and displacement;
   whether dikes breached near Chókwè, and where.
5. **Rice.** National rice production and imports (latest year); rice's share of national calorie intake; the share
   of rice grown in Zambézia and in the Chókwè and lower Limpopo (Baixo Limpopo) irrigation schemes; the Chókwè
   scheme's equipped and cultivated area. **Any published rice-field map of the Chókwè scheme** (for example the
   ESA-supported classification that found about 18,000 ha), with how to obtain the data: the study needs it to check
   its own rice screen.
6. **Who lives at Chókwè and Guijá.** District populations (latest census or official projection) and main
   livelihoods.

## Rules

- **Search newest first.** For the 2026 flood, search the last weeks of reporting before older summaries.
- **Primary sources first:** INE Mozambique, INGD (disaster management agency), ARA-Sul (the southern water
  authority), OCHA and ReliefWeb situation reports, FAO, WFP, FEWS NET, the World Bank, Copernicus EMS, and
  peer-reviewed papers. Use news only for a fact no primary source gives, and say so.
- **One fact per entry, with its denominator** (national or one district; deaths or affected or displaced; paddy or
  milled rice) and its date. Where sources disagree, give both and say which is better sourced.
- **If a page cannot be opened, report it** (the host and page) before relying on a snippet, and mark facts read only
  from a search snippet.
- **Do not estimate or compute** new figures. Report what the sources say.

## Output

1. **A ledger** as a JSON array, one object per fact:
   `{"id", "question": 1-6, "claim" (the fact in plain words), "value", "unit", "denominator", "title", "publisher",
   "url", "published", "read_on", "via": "fetch" | "search snippet", "notes"}`.
2. **A short summary per question** (3 to 5 sentences), citing ledger ids.
3. **What's missing and what to search for next:** the gaps left open and the specific searches or sources that
   would close them.
