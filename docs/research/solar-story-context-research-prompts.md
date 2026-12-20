# Research brief: past storms and solar plants, for the Texas hail and wind risk story

For Claude Research. Written 18 Dec 2026 by the design session at Yuri's request. The answers will replace the
placeholder of chapter 8 "Past storms [P]" in the story (`site/solar/story/`, report `docs/reports/14-solar-story.md`),
and may give one or two sentences of context to chapters 5 (damage curves) and 7 (measures). They do not set any model
input: the study's figures come from its own pipeline.

## Background (do not research)

An independent screening study estimates what hail, thunderstorm wind and tornadoes cost the 250 utility-scale solar
plants in Texas (US Large-Scale Solar Photovoltaic Database and EIA plant list, together worth about $45 B at
replacement cost). Hail comes from a radar event set (NOAA MRMS) and damage curves by hail size, module glass and stow;
wind and tornado are placeholders. The story is for a reader outside the project. Each fact it uses needs a primary
source, and the story names the source next to the sentence.

## Questions

1. **Hail at Texas solar plants.** Which utility-scale solar plants in Texas have been damaged by hail? For each: the
   plant's name, county and EIA plant ID if published; the date of the storm; the hail size reported at or near the
   plant; what was damaged (modules broken, share of the plant, trackers); the cost or insured loss if published; how
   long output was reduced. One lead to check, not a fact yet: a March 2024 hailstorm in Fort Bend County that damaged
   a large plant there.
2. **Hail at solar plants elsewhere in the US.** The best-documented cases outside Texas (plant, state, date, hail size,
   damage, loss), to show whether Texas cases are typical.
3. **Wind and tornadoes.** Documented thunderstorm wind, derecho or tornado damage to utility-scale solar plants in
   Texas or the US (plant, date, what failed: trackers, racking, modules, inverters; cost if published).
4. **What insurers report.** Hail's share of the number and the value of solar insurance claims in the US, from
   insurers, brokers or risk analysts (for example kWh Analytics' Solar Risk Assessment, Munich Re, Swiss Re, GCube,
   VDE or RETC reports); any published change in premiums, deductibles or capacity for hail-prone regions such as
   Texas. Give the year each figure refers to.
5. **What the industry changed.** Since when hail stow (tilting trackers steeply before a storm) has been used at
   utility scale, and how widely, per a primary source; the hail sizes in the module standards (IEC 61215 hail test,
   UL 61730, FM Approvals or FM Global data sheets for solar arrays) and any newer, stricter hail tests (for example
   RETC or VDE large-hail sequences); any published shift toward thicker front glass in hail-prone regions.

## Rules

- **Search newest first.** Several cases and the insurance reports are recent; check the last two years before older
  summaries.
- **Primary sources first:** the plant owner's or operator's statements and filings (SEC, ERCOT, the Public Utility
  Commission of Texas), county or state records, NOAA Storm Events and NWS storm surveys, insurer and reinsurer
  reports, test laboratories (RETC, VDE, PVEL, FM), standards bodies, and peer-reviewed papers. Use news or trade press
  only for a fact no primary source gives, and say so.
- **One fact per entry, with its denominator** (one plant or a portfolio; modules broken or modules affected; insured
  or total loss; claims by number or by value) and its date. Where sources disagree, give both and say which is better
  sourced.
- **If a page cannot be opened, report it** (the host and page) before relying on a snippet, and mark facts read only
  from a search snippet.
- **Do not estimate or compute** new figures. Report what the sources say.
- **Name no private person.** Companies and public bodies only.

## Output

1. **A ledger** as a JSON array, one object per fact:
   `{"id", "question": 1-5, "claim" (the fact in plain words), "value", "unit", "denominator", "title", "publisher",
   "url", "quote" (a short passage from the source), "published", "read_on", "via": "fetch" | "search snippet",
   "notes"}`.
2. **A short summary per question** (3 to 5 sentences), citing ledger ids.
3. **What's missing and what to search for next:** the gaps left open and the specific searches or sources that
   would close them.

## After the run

Save the report unedited as `docs/research/deep-research/solar-story-context-<date>.md` and list it in that folder's
README. The facts the story will use are then checked at their sources in `docs/research/solar-story-context-checked.md`,
and only checked facts go into the story's ledger `site/solar/story/sources.json` (format in
`.claude/skills/scrolly-data-story/references/context-ledger.md`). Until then chapter 8 stays a placeholder.
