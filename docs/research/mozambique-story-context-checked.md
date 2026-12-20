# Mozambique story context: statements of the Claude Research report checked at their sources

Date: 2026-12-17. Checked by: Opus 5.5 (subagent of the main session), for review.

Report checked: `docs/research/deep-research/mozambique-story-context-2026-12-17.md` (from
`mozambique-story-context-research-prompts.md`), kept unedited. Its JSON ledger has ids R1–R8, A1–A8, B1–B7,
C1–C13, D1–D9, E1–E4; many entries were read by the research tool from search snippets only.

Scope: only the entries the story or the plan will use.

1. Story facts: the title card (2000, 2013 and 2026 headline tolls), beat 1 (timing of the 2026 imagery against
   the crest), the Chókwè beat (population; what happened to the town in 2000, 2013, 2026), beat 6 (rice, the
   Chókwè scheme and Baixo Limpopo).
2. Plan leads (`docs/flood/mozambique_implementation_plan.md` M7 step 9, M8 step 7, M10 step 8).

Method: each in-scope entry was opened at its cited URL (HTML read as text, PDFs with `pdftotext`) and the
statement looked up. Where the URL failed, one or two obvious alternatives were tried (publisher page, DOI
metadata, Internet Archive, the Copernicus EMS public API). Downloads are in the session scratch folder only. No
new open-ended research was done; one extra source was used only where it was the obvious official record of the
same fact (the EMS activation API for C4) or was already open for another entry. Tags follow
`mozambique-dikes-checked.md`:

- **[S]** read in the source; a quote of at most 25 words, URL and place given.
- **[L]** lead only: the source could not be opened or the statement was not found in it.
- **[I]** inference from [S] facts, not stated by any source.
- "contradicted" or "differs" is added where a source gives another value; both values are kept.

Page numbers are PDF pages. URLs in the report written with look-alike characters (`https∶//www·…`) were
normalised to plain `https://www.…`.

## 1. Story facts

| id | Report's claim | Tag | Quote and source | Notes |
| --- | --- | --- | --- | --- |
| <a id="A1"></a>A1 | 699 deaths in the 2000 floods, government figures, national | [S] | UN Secretary-General, "Assistance to Mozambique following the devastating floods", A/55/123–E/2000/89, 11 Jul 2000, `https://reliefweb.int/report/mozambique/assistance-mozambique-following-devastating-floods-report-secretary-general`, para 36: "The floods displaced 544,000 people and caused at least 699 deaths, according to government figures." | National, Feb–Mar 2000, five provinces plus Maputo City (para 2). Para 2 adds "5 million affected". Other sources differ: the Shelter Cluster field report (B4 source, p. 10) gives "more than 700 deaths, 500,000 people displaced"; Ducrot et al. (D7 source, p. 5) "the 800 casualties of the 2000 event". The UN figure is the better sourced; say "at least 699". |
| <a id="A2"></a>A2 | 544,000 displaced in 2000, national | [S] | Same, para 36 (quote at A1); also para 2: "An estimated 544,000 persons were displaced and 5 million affected." | Displaced, not affected. |
| <a id="A4"></a>A4 | An unprecedented flood crest moved down the Limpopo 25–27 Feb 2000; Xai-Xai 3 m above the previous high by 1 March | [S] | Same, para 31: "An unprecedented flood crest moved down the Limpopo River from 25 to 27 February. By 1 March, flood waters in Xai Xai were 3 metres above the previously recorded high level." | Para 27: by 12 February, flooding in Chókwè "where flood waters reached the historic high level of 1977". Para 86: "BBC was in Chókwè at the time of the 26 February flood." |
| <a id="A5"></a>A5 | The Limpopo burst its banks on 27 Feb 2000, leaving all of Chókwè underwater | [S] | UNICEF USA, "Mozambique floods situation report 14 Mar 2000", `https://reliefweb.int/report/botswana/mozambique-floods-situation-report-14-mar-2000`: "The river burst its banks on February 27, leaving all of Chokwe underwater." | NGO situation report. Jornal Domingo (3 Mar 2013, A6 row) dates the wave at Chókwè to "27 de Fevereiro de 2000. 23 horas e 40 minutos". The AP "town of 40,000 people" (town population in 2000) and the "6 feet"/"eight feet" depths in the report's notes were not opened: [L]. |
| <a id="B1"></a>B1 | Limpopo at Chókwè 9.8 m on Wednesday 23 Jan 2013 | [S] | Lusa via RTP, 24 Jan 2013 16:02, `https://www.rtp.pt/noticias/mundo/nivel-da-agua-do-rio-limpopo-proximo-das-historicas-cheias-de-2000-em-mocambique_n622307`: "o Limpopo atingiu na quarta-feira 9,8 metros, menos dois centímetros que o máximo histórico de 2000, que foi de 10 metros." | News relaying a DNA communiqué; the lead says the level is "na zona da cidade de Chókwé". 24 Jan 2013 was a Thursday, so Wednesday is 23 Jan [I]. "Dois centímetros" is the article's error (9.8 is 20 cm below 10). The article also says Chókwè "se encontra submersa". Ducrot et al. (D7 source, p. 5) independently date the flood: "During the flood which occurred on 23 January 2013, the city of Chókwè … [was] flooded". Not stated as the crest; the peak date of 2013 is not given. |
| <a id="B2"></a>B2 | The whole population of Chókwè town was evacuated in Jan 2013 to collective centres near Macia | [S] | Mozambique Red Cross / Shelter Cluster field report (Aug–Sep 2013 fieldwork), `https://reliefweb.int/report/mozambique/analysis-potential-host-families-response-after-natural-disaster-mozambique`: "the town of Chokwe was flooded after the Limpopo River burst its banks and the whole population was evacuated to the near town of Macia". | Same text in the PDF (B3 URL), p. 4. |
| <a id="B4"></a>B4 | 113 deaths in the Jan 2013 floods, national | [S] (secondary) | Shelter Cluster field report, `https://s3.eu-west-1.amazonaws.com/sheltercluster.org/public/docs/host-families-maganja-namacurramozambique_field-report.pdf`, p. 10: "Latest flood was in 2013, which killed 113 and affected 240,000 individuals." | The cited peer-reviewed paper (Manhique et al. 2015, Nat Hazards 77:679–691, doi 10.1007/s11069-015-1616-y) is paywalled; ResearchGate 403, Springer bot wall, no archive copy, abstract withheld from Semantic Scholar and Crossref. 113 is read only in the Shelter Cluster report (national, no window stated). Ducrot et al. (p. 5) give "24 people dead over 2 days" for the 23 Jan flood around Chókwè: a local, short window, not comparable. |
| <a id="B5"></a>B5 | Over 185,000 temporarily displaced by the 2013 floods, national | [L] | Manhique et al. 2015 not reachable (see B4). | Other values found while checking: Ducrot et al. (p. 5) "an estimated 150 000 people displaced" (scope not stated, context is the Limpopo flood). Not to be printed until the paper is read. |
| <a id="C1"></a>C1 | Chókwè peak 2026 "almost 10 m"; about 8.5 m on 21 Jan; alert lifted at about 4.5 m | [S] | AIM, 21 Jan 2026, quoting DNGRH director Agostinho Vilanculos, `https://aimnews.org/2026/01/21/ruptura-de-barragem-na-africa-do-sul-pode-agravar-cheias-em-maputo/`: "o abaixamento gradual do nível das águas em Chókwè, actualmente com cerca de 8,5 metros, contra um pico que atingiu quase 10 metros." | No peak date. Same article: Massingir releases fell "de cerca de 14 mil metros cúbicos por segundo, registados nos últimos oito dias, para aproximadamente três mil". Alert: "só podemos levantar o alerta quando nós chegamos a cerca de 4,5 metros". |
| <a id="C2"></a>C2 | INGD ordered immediate evacuation of Chókwè city and Caniçado; Massingir ~15,000 m³/s; combined ~22,000 m³/s | [S] | AIM, 15 Jan 2026, `https://aimnews.org/2026/01/15/descargas-de-massingir-forcam-evacuacao-no-vale-do-limpopo/`: Meque "ordenou a evacuação imediata dos habitantes da cidade de Chókwè e da vila de Caniçado"; Massingir "descargas na ordem dos 15 mil metros cúbicos … eleva o fluxo para cerca de 22 mil". | The 22,000 is the water directorate's estimate relayed by INGD, not a gauge reading (see `mozambique-massingir-releases-checked.md`). The same article quotes another official at "cerca de 10 mil metros cúbicos". |
| <a id="C3"></a>C3 | Water entered Chókwè neighbourhoods on Thursday 15 Jan 2026; Chókwè–Guijá bridge submerged around midday | [S] | AIM, 17 Jan 2026, `https://aimnews.org/2026/01/17/limpopo-flood-overwhelming-chokwe/`: "The drama in Chokwe began on Thursday when torrents of water invaded whole neighbourhoods … By about midday on Thursday, the bridge linking Chokwe and Guija was submerged". | Thursday before 17 Jan 2026 is 15 Jan [I]. Lusa (C12 source): the district flooded "desde 15 de janeiro". The DNGRH 15 Jan warning and TVM 16 Jan flow in the report's notes were not opened. |
| <a id="C4"></a>C4 | Copernicus EMS EMSR857 triggered 17 Jan 2026, 07:38 UTC | [S] | The cited news page returns only its title (JavaScript). Read instead from the Copernicus EMS Rapid Mapping public API, `https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR857`: `"activationTime": "2026-01-17T07:38:00"`, `"eventTime": "2026-01-10T23:00:00"`. | Who triggered it (ERCC) is not in the API record. Image times from the same record, for beat 1: delineation products dated 18 Jan 2026 use COSMO-SkyMed images acquired "2026-01-18T14:55:00" (AOIs Chibabel, Bela Vista, Palmeira); first estimates use Sentinel-1 of 16–17 Jan. |
| <a id="C5"></a>C5 | 22 flood-only deaths, INGD, 9–31 Jan 2026 | [L] | Copernicus GFM news item returns only its title, at both URLs in the report. | Not to be printed. |
| <a id="C6"></a>C6 | About 50 died in the January 2026 floods alone; nearly 725,000 affected | [S] | AIM via allAfrica, 23 Mar 2026, quoting INGD chair Luísa Meque, `https://allafrica.com/stories/202603230564.html`: "In the January floods alone, about 50 people died and nearly 725,000 were affected, mainly in the southern region." | News relaying INGD; national, January wave. The Lusa/Observador 43 dead and 715,716 affected in the report's notes were not opened. For the title card this is the figure comparable to 2000 and 2013 (national, one flood). |
| <a id="C7"></a>C7 | 296 deaths and over one million affected, whole 2025/26 season | [S] | Same: "since October, when the rainy season began, the country recorded 296 deaths, and over one million people have been affected by floods." | All rainy-season hazards from October; not comparable with the 2000 and 2013 tolls. |
| <a id="C8"></a>C8 | About 392,000 displaced by the January 2026 floods, national | [S] | OCHA, "Mozambique: Floods HNRP Addendum Jan–Jun 2026 (Issue January 2026)", 23 Jan 2026, `https://www.unocha.org/publications/report/mozambique/mozambique-floods-hnrp-addendum-covering-period-january-june-2026-issue-january-2026`: "An estimated 392,000 people are displaced with the majority forced to leave their homes as they are flooded". | Estimate, early in the event (affected "nearly 600,000" as of 19 Jan per INGD in the same page). The same paragraph holds C10 ("Gaza Province … approximately 75 per cent of the total affected population"), not checked as an entry. |
| <a id="C9"></a>C9 | 100,730 people in accommodation centres, 29 Jan 2026 | [S] | UNICEF, Mozambique Humanitarian Flash Update No. 2, 2 Feb 2026, `https://www.unicef.org/media/178841/file/Mozambique-Humanitarian-Flash-Update-No.2-(Flood%20Response)-2-February-2026.pdf.pdf`, p. 1: "A total of 112 temporary accommodation centres are currently hosting over 100,730 displaced people." | Citing INGD, "As of 29 January 2026"; same page: over 700,000 affected (INGD, 9–29 Jan). Page 2: "at least 400,000 people might be displaced". OCHA Flash Update No. 7 (32,400 in centres) not opened. |
| <a id="C11"></a>C11 | 39,500 people (7,900 households) affected in Chókwè District | [S] | Same, p. 6: "Preliminary findings indicate that 7,900 households (39,500 people) in Chókwè District have been affected". | From an INAS/INGD social-protection assessment, called preliminary. Differs from C12 by a factor of about 4; see the plan-lead table. |
| <a id="C12"></a>C12 | Chókwè's administrator: 88% of the district (2,258 km²) flooded from 15 Jan; 170,000 people affected | [S], differs internally | Lusa via Correio da Manhã Canadá, 7 Feb 2026, `https://www.correiodamanhacanada.com/cheias-nunca-vistas-em-chokwe-ocuparam-88-do-celeiro-de-mocambique-e-ameacam-com-fome/`: "mudando a vida de 170 mil pessoas, explicou à Lusa o administrador Narciso Nhamuco, deixando inundado 88% do território. Ou seja, 2.258 quilómetros quadrados ficaram submersos desde 15 de janeiro." | The two numbers do not agree with INE's district area of 2,466 km² (E1): 2,258 km² is 91.6% of it, and 88% is about 2,170 km². "Mudando a vida de" is not a defined "affected". Same article: "45.750 hectares que foram afetados completamente na produção"; the town "sofreu muito … grande parte dos 139 mil habitantes em centros de deslocados" (whether 139,000 is the town's population is not clear). |
| <a id="C13"></a>C13 | No source confirms a dike breach near Chókwè in Jan 2026; the Limpopo dike at Xai-Xai did rupture | [S] for Xai-Xai; contradicted in part for Chókwè | Isoc News, 3 Jul 2026, `https://news.isocmedias.co.mz/2026/07/03/governo-avanca-com-obras-para-reforcar-proteccao-contra-cheias-nas-bacias-de-limpopo-incomati-e-buzi/`: "na cidade de Xai-Xai, onde o dique de protecção do rio Limpopo sofreu rupturas durante as últimas cheias". | Against "no breach near Chókwè": the administrator (C12 source) says the scheme "sofreu vários rombos"; INIR reports "rupturas de diques" in the Chókwè and Baixo Limpopo schemes; O País (26 Nov 2026) "12 rombos" in the scheme (`mozambique-dikes-checked.md` items 20, 21). None places a breach in the river dike protecting the town, so the safe wording is "breaches in the irrigation scheme; no named breach of the town's river dike". |
| <a id="D1"></a>D1 | Rice 2024/25: 124,000 t milled (191,000 t rough), 290,000 ha | [L] | USDA FAS IPAD country summary, `https://ipad.fas.usda.gov/countrysummary/Default.aspx?id=MZ&crop=Rice`: connection refused (twice, curl and fetch). | Not to be printed until read (USDA PSD Online would be the alternative). Without D1, "imports about eight times production" is not supportable. |
| <a id="D2"></a>D2 | Rice imports 1,050,000 t, trade year 2025/26 (Jan–Dec 2026) | [S] | USDA FAS, Grain: World Markets and Trade, September 2026 (copy hosted by ricenewstoday.com), `https://ricenewstoday.com/wp-content/uploads/2026/09/USDA-grain-sept.pdf`, p. 22, table "World Rice Trade, January/December Year, Thousand Metric Tons": "Mozambique 740 895 885 1,050 1,000 1,000" (2022/23 … 2026/27 Sep). | USDA rice trade is on a milled basis (not stated on the row). Third-party copy of a USDA circular; the original is on apps.fas.usda.gov. 2025/26 is an estimate as of September 2026. |
| <a id="D6"></a>D6 | The Chókwè Irrigation Scheme covers 33,000 ha and is the largest in the country | [S] | Agronomy 11(5):1018, 2021, `https://www.mdpi.com/2073-4395/11/5/1018/htm`, section 2: "It is the largest irrigation scheme in the country [23, 24], covering 33,000 ha of land [21]." | 33,000 ha is the scheme's land, cited to another source, not area irrigated. Jornal Domingo (A6 row) gives "cerca de 30 mil hectares"; O País 2026 "mais de 33 mil hectares" (`mozambique-dikes-checked.md` item 20). |
| <a id="D7"></a>D7 | Only 6,849 ha actually irrigated in 2012/13 | [S] | Ducrot et al., "Strengthening the capacity of irrigation schemes to cope with flood …", Irrigation and Drainage 69 (Suppl. 1): 126–138 (2020), `https://agritrop.cirad.fr/587514/7/587514.pdf`, p. 3: "the first irrigated scheme developed in Mozambique and is still the largest scheme in the country, but only 6849 ha were actually irrigated in 2012/2013". | The report dates the paper 2015; the PDF is the 2020 journal version. Same page: "Rice is the main crop during the hot rainy season (October to April)". P. 5, 2013 flood: "70% of the irrigated crops were lost (approximately 3000 ha)" (HICEP estimate). Jornal Domingo: "a produção só ocorre em cerca de sete mil" ha. |
| <a id="D8"></a>D8 | Most rice fields of the south and centre are in the Chókwè and Baixo Limpopo schemes | [S] | Agronomy 2021 (D6), section 1: "The majority of rice farming fields in the south and centre of the country are located in the Chókwè and Baixo Limpopo irrigation schemes, respectively [24]." | "Respectively": Chókwè for the south, Baixo Limpopo for the centre as written (Baixo Limpopo is in Gaza, south; the sentence is loose). No national share. Same section: the scheme has had "a lengthy stagnation since 1988, due to internal warfare, floods of the Limpopo River". |
| <a id="E1"></a>E1 | Chókwè District population (INE projection): 237,671 (2023), 240,560 (2024); area 2,466 km² | [S] | INE, "Estatísticas do Distrito de Chókwè 2019–2023", Jun 2024, `https://www.ine.gov.mz/documents/20119/231573/3_Chokwe_Junho2024.pdf/`, p. 11, table "População (hab.)": "Total 232 196 … 237 671 130 636 240 560 132 103"; p. 8: "Área (km2) 2 466". | Source line: "Projecções da População 2017 – 2050". District, not town; no town population in the document. |
| <a id="E2"></a>E2 | Chókwè District population, 2025 projection: 243,544 | [S] | INE, Folheto Estatístico Provincial de Gaza 2025 (II parte), `https://ine.gov.mz/documents/20119/322405/FOLHETO%20ESTAT%C3%8DSTICO%20PROVINCIAL%20DE%20GAZA%202025%20II%20PARTE.pdf/a5c9ea3c-e1b3-5128-5c84-fea73217496e?version=1.0&t=1758542743026&download=true`, p. 2, table "População total, por sexo e densidade demográfica … 2025": "Chókwè 109 931 11 835 243 544 2 466 99". | Total column confirmed. The women's column for Chókwè (11,835) is a misprint copied from Chigubo; men plus women do not sum to the total. |
| <a id="E4"></a>E4 | Chókwè's main activities are agriculture and livestock; main products cereals (maize, rice), vegetables, tubers, cattle | [S] | INE Chókwè 2019–2023 (E1), p. 8: "Principais actividades económicas Agricultura e Pecuaria … Cereais (milho, arroz), hortícolas, tubercos e gado bovino". | |
| <a id="beat1"></a>beat 1 | "Taken while the river was near its crest" (the 18 Jan 2026 image) | [I], not supported | From C1, C3, C4: water entered the town on 15 Jan; EMS images of 18 Jan 14:55 UTC; Massingir released about 14,000 m³/s for eight days before 21 Jan; on 21 Jan Chókwè read 8.5 m, down from a peak of almost 10 m. | No source dates the crest, so "near its crest" is an inference. Supportable instead, all [S]: "taken three days after the river entered the town, while Massingir was still releasing about 14,000 m³/s" (C1, C3, C4). |

Scheme history, read on a page opened for A6 (not a ledger entry; [S] if the story wants it): Jornal Domingo,
3 Mar 2013, `https://jornaldomingo.co.mz/reportagem/comeco-e-fim-dos-dilemas-de-chokwe/`: "surgiu o colonato
agrícola de Chókwe, nos primórdios da década 50, pela mão do português Trigo de Morais". Press, not a history.

## 2. Plan leads

| id | Lead in the plan | Tag | Quote and source | Notes |
| --- | --- | --- | --- | --- |
| <a id="A8b"></a>A8b | 2000 peak flow 9,214 m³/s at Chókwè (Dgedge 2022) | [S] quote; contradicted | Dgedge, "Flood history in lower Limpopo, Mozambique", MOJ Ecol Environ Sci 7(4):110–113, 2022, doi 10.15406/mojes.2022.07.00255, `https://medcraveonline.com/MOJES/flood-history-in-lower-limpopo-mozambique.html`: "the largest floods occurred in the hydrological years 1954/55 (7,800m3/s at Chókwè) and 1999/2000 (9,214m3/s at Chókwè)." | The same article later says: "peaking at 10,664m3/s in Combomune and in Xai-Xai City 9,214.0m3/s", so it places 9,214 at Xai-Xai as well as at Chókwè. The A8 table (UEM/WaterNet, p. 32) gives 2000 at Chókwè "19 967" (marked "valor estimado") and 1955 "5 050", not 7,800. The Sinate 2002 UEM thesis abstract gives 12,973 m³/s at E-35 (`mozambique-dikes-checked.md` item 28). Four values for one peak; none is a measured ARA-Sul record. Do not use 9,214 as the Chókwè peak. |
| <a id="A6"></a>A6 | Chókwè gauge reads to 10 m (a ceiling); 2000 "historic maximum" 10 m | [S], differs in place | DNA via Lusa/RTP (B1 source): "o máximo histórico de 2000, que foi de 10 metros". Jornal Domingo, 3 Mar 2013 (URL above): "A escala hidrométrica colocada no Açude de Macarretane mede até 10 metros e, quando a cheia de 2000 passou, ninguém teve a coragem de ficar para tirar medidas." | The 10 m ceiling is stated for the staff gauge at the Macarretane weir, not for E-35 at Chókwè; the plan's "Chókwè gauge" should say so, or confirm that the two are the same reading. Same article: debris above the Macarretane bridge deck "reforça a tese de que os 10 metros foram ultrapassados"; "uns defendem que foi uma cheia de 10 metros e outros … para além dos 13 metros". Past peaks: "1955 (oito metros), 1971-72 (8.11 metros), 1975 (8.01 metros), 1977 (8.47 metros)". Press quoting an expert. |
| <a id="A7"></a>A7 | One thesis gives 13 m at Chókwè (E-35) in 2000; warning level 4 m | [S] | Maposa, PhD thesis, University of Limpopo, 2016, `https://ulspace.ul.ac.za/server/api/core/bitstreams/9e29a338-b435-497c-b015-98c131584fac/content`, PDF p. 46 (printed pp. 10–11): "the year 2000 flood which reached a maximum height of 13 m in Chokwe district"; "The flood warning level at Chokwe is 4 m". | Cited to WMO (2012), not to a gauge record; "in Chokwe district", not "at E-35". Holds as a lead that the 2000 level above 10 m was not measured. |
| <a id="A8"></a>A8 | 5-year flood at E-35 (Chókwè) is 3,639 m³/s (DNA 1996) | [S] | Brito et al., "Profile of the Limpopo Basin in Mozambique", WaterNet Working Paper 11, UEM, July 2009 (hosted on gov.uk), `https://assets.publishing.service.gov.uk/media/57a08b47ed915d622c000be7/WP11-Mozambique.pdf`, PDF p. 32 (printed p. 28): "O caudal de 3 639 m3/s é equivalente a uma cheia com o período de retorno de 5 anos … para a estação hidrométrica de Chókwè (DNA, 1996)." | The report calls it a DFID paper; it is a UEM working paper for the Challenge Program CP17. Table 4.2 on the same page lists Chókwè peaks above 3,639 m³/s from 1955 to 2000 (1977: 5,810; 2000: 19,967 estimated). Same page (DNA 1996): rise at Chókwè "de 113 a 128 hr", wave duration "315 a 375 hr", travel Combomune–Chókwè "23 a 73 hr". |
| B1 | 2013 level 9.8 m on 23 Jan | [S] | See B1 above. | Not stated to be the peak; the 2013 peak date stays unknown. |
| C1 | 2026 crest undated | [S] | See C1 above. | Confirmed undated: record as undated, as the plan says. |
| C13 | No Chókwè dike breach in 2026; Xai-Xai dike ruptured | [S] Xai-Xai; contradicted in part | See C13 above. | Breaches in the Chókwè scheme are reported (canals and scheme dikes, places not given). The plan's "no breach is opened for 2026" stays a modelling choice, but its stated reason should change to "no breach of the town's river dike is located in any source". |
| C12 | Chókwè district 88% flooded (2,258 km²) | [S], differs internally | See C12 above. | Use 2,258 km² against the modelled extent and log that 88% of INE's 2,466 km² is 2,170 km². |
| C11, C12 | 170,000 affected (administrator) vs 39,500 (UNICEF) | [S] both | See C11, C12 above. | Definitions differ: "mudando a vida de" (administrator, 7 Feb) against "affected" households in a preliminary social-protection assessment (UNICEF, by 29 Jan). Keep both rows, as the plan says. |
| E1 | INE projection 240,560 for 2024 | [S] | See E1 above. | 243,544 for 2025 (E2). |

## Counts

32 entries checked (31 ledger ids, plus A8b for the Dgedge figure inside A8's notes), plus one inference row
(beat 1). All 32 are in `site/mozambique/story/sources.json`; the beat 1 row is not.

- [S]: 27 (A1, A2, A4, A5, A6, A7, A8, B1, B2, B4, C1, C2, C3, C4, C6, C7, C8, C9, C11, C12, D2, D6, D7, D8,
  E1, E2, E4). Of these, B4 is read only in a secondary humanitarian report; A6 and C12 differ (place of the
  gauge; internal arithmetic).
- [L]: 3 (B5, C5, D1).
- Contradicted: 2 (A8b in full; C13 in part, its Xai-Xai half holds).
- [I]: 1 (beat 1, "near its crest": not supported).

## Rice and floods, quick lookup (18 Dec 2026)

The owner asked for a simple search on which floods harm rice (18 Dec 2026). It was done in the session as a quick
lookup under the research rule: two open-access papers read in full through NCBI E-utilities. No source for the
normal depth of standing water in a paddy could be read (the IRRI page refused access); the story says "shallow
standing water" with no number.

| Id | Claim | Tag | Quote | Source |
| --- | --- | --- | --- | --- |
| <a id="F1"></a>F1 | Modern high-yielding rice dies within a week of complete submergence | [S] | "Most higher yielding modern rice varieties die within a week of complete submergence" (Introduction) | Singh, Mackill and Ismail 2014, AoB Plants, [10.1093/aobpla/plu060](https://doi.org/10.1093/aobpla/plu060) |
| <a id="F2"></a>F2 | Flash floods cover the whole plant for days, up to 2 weeks | [S] | "Flash flooding can cause complete inundation of the entire plant for several days, often for up to 2 weeks" (Introduction) | same |
| <a id="F3"></a>F3 | Stagnant floods of 25–50 cm lasting weeks can cut yields by up to 83% | [S] review; primary not opened | "water levels can rise between 25 and 50 cm, with some parts of the rice plants still visible above the water. Extended water accumulation can last from a few weeks to several months … causing yield losses of up to 83%, even when the plants are not completely covered by water" (section 2.3) | Oumarou Mahamane et al. 2026, Int. J. Genomics, [10.1155/ijog/7576298](https://doi.org/10.1155/ijog/7576298), citing Kato et al. 2014 |

| <a id="F4"></a>F4 | Early-season floods help rice; mid-season floods during flowering cause severe losses (Mali) | [S] review; primary not opened | "early‐season flooding between June and August is largely agronomic and beneficial, facilitating land preparation and rice transplanting, whereas mid‐season flooding from September to November occurs during reproductive stages and causes severe yield losses in both rainfed and irrigated fields" (section on African flood regimes) | Oumarou Mahamane et al. 2026, citing Mathieu et al. 2023 (CGIAR AICCRA) |

F4 was found on 18 Dec 2026 when the story's "shallow standing water" sentence turned out to have no checked
source; that sentence was replaced by one built on F4.

What it means for the story: a flood early in the season can help; harm comes from water that covers the plant
(dead within about a week for modern varieties) or from deeper water that stays for weeks. The published flood map
gives depth but not duration; duration comes from the lab's own Chókwè model (M8 writes time above 0.1, 0.5 and
1.0 m) and enters rice damage in M10.

## Coastal floods, from the coastal research note (18 Dec 2026)

Taken from `mozambique-coastal-checked.md`, where they were read at the source (its rows V1, V2, V11). The owner
asked the story to say that the study can do both river and coastal floods (18 Dec 2026).

| Id | Claim | Tag | Quote | Source |
| --- | --- | --- | --- | --- |
| <a id="G1"></a>G1 | Storm surge: about US$70 million a year of damage to buildings, nationally (modelled) | [S] | "The annual expected damage to building stock is about $70 million each from wind and surge." (p. 9) | World Bank / GFDRR, Disaster Risk Profile: Mozambique, 2019 |
| <a id="G2"></a>G2 | River floods: about US$500 million a year of damage to buildings, nationally (modelled) | [S] | flood table, "AAL … $500 million damage" (p. 10) | same |
| <a id="G3"></a>G3 | Around Beira the sea is the largest flood risk, though rivers and rain flood a wider area | [S] | "coastal flooding causes the largest risk in the region despite a more widespread fluvial and pluvial flood hazard" (abstract) | Eilander et al. 2023, NHESS 23, 2251–2272, CC BY 4.0 |

G1 and G2 come from different hazard models in one profile, so the story gives both as modelled and draws no exact
ratio from them. "Region" in G3 is the pilot's model domain around Beira; the story says "around Beira".

## Not checked, not used

R1, R2, R3, R4, R5, R6, R7, R8 (shared rivers), A3 (January 2000 crests), B3 (2013 red alert), B6 (2013
lower-Limpopo toll, news), B7 (2013 recession), C10 (Gaza 75% of affected; its sentence was seen at C8 but not
entered), D3 (rice calorie share), D4, D5 (Zambézia share), D9 (rice maps), E3 (Guijá population).

## For the next Claude Research prompt

1. The date and level of the January 2026 crest at Chókwè (E-35): ARA-Sul or DNGRH daily hydrological bulletins
   for 14–21 January 2026. Until found, beat 1 cannot say "near its crest".
2. The 2000 peak discharge at Chókwè: which of 9,214, 12,973 and 19,967 m³/s (or none) comes from an ARA-Sul or
   DNA record, and is the 9,214 a Chókwè or a Xai-Xai figure?
3. Whether the Macarretane staff gauge (10 m ceiling) and the E-35 Chókwè station are the same gauge, and what
   E-35 recorded in 2000.
4. A readable copy of Manhique et al. 2015 (Natural Hazards 77:679–691) for the 2013 national displaced figure,
   or an INGC final report for 2013.
5. USDA PSD figures for Mozambique rice production 2024/25 and 2025/26 (milled and paddy), as a citable table.
6. The population of Chókwè town (municipality, cidade de Chókwè) from INE or the 2017 census; the "139 mil
   habitantes" in Lusa (7 Feb 2026) needs a source.
7. The location of the 2026 breaches in the Chókwè scheme: river dike, canal banks, or both.
