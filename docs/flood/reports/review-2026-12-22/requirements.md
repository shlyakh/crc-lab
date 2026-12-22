# Mozambique Floods: requirements review

Reviewer: requirements-review subagent (Opus 5.5), 22 Dec 2026. Repository `/Users/yuri/work/crc/crc-lab`, branch
`main` at `ab736bc6` (merge of PR #26). Read-only: nothing in the repository was changed. `git status` stayed clean.

What I ran to check claims, rather than trust the reports:

- `pytest` on every Mozambique test file plus `test_package_rules`, `test_data_cards` and `test_gallery`, with the
  cache provider off: **274 passed**, 0 failed (4.7 s).
- `flood_lab.check_site.mozambique_faults()`, `forward_faults()` and `coastal_faults()`: **no faults**.
- Records in `site/flood/tests/records/` (m1, m2, m3, m5, m6, m15a) read directly; the gallery
  `site/flood/tests/index.html` searched for record anchors.
- `site/mozambique/story/sources.json` (39 entries) cross-checked against every `data-src` in
  `site/mozambique/story/story-text.html`, and the story text read sentence by sentence (flattened copy in the
  scratchpad, `story_text_flat.txt`).
- Licence facts of every Mozambique data card read from `src/flood_lab/facts/*.toml`.
- `gh pr view 16`, `17`, `23` and the PR lists. PR #23 is closed, not merged; its content reached `main` as direct
  commits `606a7e4f..603f3cac` (closing comment: "pushed as a fast-forward").

Not run: `just regen`, any generator, any browser smoke test (`tools/smoke-mozambique*.mjs` need a server), the
PR branches' tests. Claims about PR #16 and #17 come from their descriptions and diffs, not from running them.

Severity: **H** high, **M** medium, **L** low. Confidence: high / medium / low.

---

## 1. Traceability table

Status words: **met**, **partly met**, **not started**, **superseded**, **cannot tell**. "In PR" means the work
exists only in an open pull request and is not on `main`.

### 1.1 Functional requirements (requirements §5)

| ID | Stage | Status | Evidence on `main` | Guard (test or check) | Gap |
| --- | --- | --- | --- | --- | --- |
| FR-1 | M0 | met | `docs/flood/mozambique_m0_inventory.md` (verdict pass; regressions §7; licences §4; request drafts App. A) | none on record: no `m0.json`, no gallery entry | "Requests sent" is drafts only; whether the owner sent them is not recorded |
| FR-2 | M1 | met (by the plan's fallback) | `site/flood/tests/records/m1.json` (passed true, 11 checks; extrapolated 205 min > 90, fallback Gaza + 10 pieces, 54 pieces agree, 0 empty) | `tests/flood/test_m1_*.py`; record checks | Country read through crc-sdk not done (by design of the fallback) |
| FR-3 | M1 | met | MZ1 §Versions (2.1.2 on GloFAS v4.0); masks per tile in m1; M2 counts with and without spurious-depth mask | `test_m1_reader.py`; m1 `masks_counted` | – |
| FR-4 | M1, M2 | partly met | Cards exist for JRC, EMSR857, COD-AB, GHSL, Open Buildings, WorldCover, INE (`docs/flood/data-cards/`) | `tests/flood/test_data_cards.py`; `check_site` compares cards with the generator | Licence fact is **"not checked"** on the cards of Google Open Buildings, ESA WorldCover (M2 did not re-read; M0's [S] stands), GLO-30, INE; "differs" on JRC and GHSL. Acceptance ("conflict recorded as differs") is met; "licence read from the primary page" is not met for Open Buildings and GLO-30 |
| FR-5 | M2 | partly met | m2 record: provinces sum (6.6e-16), population 4.85% < 5%, bands 0–0.5/0.5–1/1–2/>2 m | `test_m2_exposure.py::test_hand_computed_cell`, `test_provinces_sum_to_national`, `test_population_check_logic` | Rice screen runs on all cropland (WorldCover class 40), not on rice-growing cells: no open rice map was found. Labelled as such in MZ2 and the story |
| FR-6 | M2 | not started | m2 `nirandjan_cross_check`: not judged, "cut first" | – | Cut line taken; no infrastructure exposure anywhere |
| FR-7 | M3 | met | m3 record (passed true); MZ3: 7 return periods with 95% intervals, best RP 10 (CSI 0.657, 0.628–0.685), terrain fill 0.589, paired bootstrap | `test_m3_scoring.py` (19 synthetic tests), `test_m3_chokwe.py` | Best match is the edge of the range (10 y); scores cover AOI 01, 10.5% of the box |
| FR-8 | M4 | partly met | Page `site/mozambique/` (now the Risk Explorer) with province map, RP selector, Chókwè satellite check; disclaimer in `meta.json` and on page; limitations list | `check_site.mozambique_faults` (passes); `test_mozambique_page.py` (`test_meta_carries_disclaimer_and_limitations`) | **No gallery entry for M0 or M4** (gallery has m1, m2, m3, m5, m6, m15a only). Maps are PNG images, not "static PMTiles" (design changed; the M2 PMTiles stays in the cache). Acceptance "site check passes" is met |
| FR-9 | M5 | partly met | m5 (not judged): corrected terrain, burned channel, 606-row structure table, placeholders tagged | `test_m5_domain.py`; m5 checks | No dike traced (`dikes_above_floodplain` not judged; fallback 0 m / 2 m variants). Owner review of 16 Dec found channel too deep (median 12.8 m, max 30 m, bed −8 to −20 m), one crest per structure, a doubtful exclusion (MZ5 "Found at the owner's review") — all carried to M8 |
| FR-10 | M5 | met | MZ5 §4 table: found by both / one only / decision | m5 `structures_have_source_and_decision` | 295 DEM-only ridges "listed for review against imagery": the review is not done |
| FR-11 | M6 | partly met | m6 (passed true): acquisition tables 92/180/152 rows; ≥1 extent per event; cards for each extent source | `test_m6_truth.py`, m6 checks | Acquisition times plotted against reported peak dates, not hydrographs (plan allows until M7). GFM licence fact "not checked" |
| FR-12 | M6 | met | MZ6 §5: FLEXTH per extent, DEM recorded (M5 corrected GLO-30 + sha256); permanent-water mask published (`site/flood/data/mozambique/m6/m6_permanent_water.geojson`) | m6 `depth_raster_per_extent`, `permanent_water_published` | Depth rasters stay in the cache (not committed) |
| FR-13 | M7 | partly met (in PR #16) | Nothing on `main` (`release_2026.py`, `flows.py`, `m7.json` only in PR #16) | `tests/flood/test_m7_flows.py` in PR | PR #16 adds Q14, which turns the three release cases into **sensitivity runs** and drives 2026 with GloFAS v5.0: FR-13 and §7 ("central 14,000") are not reworded |
| FR-14 | M7 | partly met (in PR #16) | as above | in PR | PR: FR-21 return-period pairs "stay undefined"; v5.0 Elefantes fits unusable (GEV 100-y 178,080 m³/s; Gumbel 2,965) |
| FR-15 | M8 | partly met (in PR #17) | Nothing on `main` | `tests/flood/test_m8_sfincs.py` in PR (22 tests) | 200 m grid (requirement §7: 50–100 m); "build reproduces from a clean clone" not shown |
| FR-16 | M8 | partly met | Hold-out guard on `main`: `src/flood_lab/mozambique/holdout.py`, 2026 layers under `holdout_2026/` | `tests/flood/test_m6_holdout.py` (7 tests) | No tuning yet; "tuned values and ranges logged" not started |
| FR-17 | M8 | partly met (in PR #17) | Nothing on `main` | in PR | Outputs written in the timing run; "one cell checked by hand" and "duration ≤ event length": cannot tell |
| FR-18 | M9 | not started | – | – | Needs M8 freeze; Q13 formally open |
| FR-19 | M9 | not started | – | – | – |
| FR-20 | M9 | not started | – | – | Breach leads in `docs/research/mozambique-dikes-checked.md` |
| FR-21 | M10 | not started | – | – | PR #16 says the pairs cannot be defined from v5.0 Elefantes fits |
| FR-22 | M10 | not started | – | – | – |
| FR-23 | M10 | not started | – | – | – |
| FR-24 | M10 | not started | – | – | – |
| FR-25 | M10 | not started | – | – | – |
| FR-26 | M10 | not started | – | – | Reported figures checked (story-context note C11, C12, E1, E2) and ready |
| FR-27 | M10 | not started | – | – | – |
| FR-28 | M11 | not started | – | – | The Story and Report are not the four explainer pages; they could be counted toward FR-28 only by an owner decision |
| FR-29 | M11 | not started | – | – | No "how it was checked" page |

**Counts (29 FR):** met 6 (FR-1, 2, 3, 7, 10, 12); partly met 10 (FR-4, 5, 8, 9, 11, 13, 14, 15, 16, 17, of which
FR-13, 14, 15, 17 only in open PRs); not started 13 (FR-6, FR-18 to FR-29); superseded 0; cannot tell 0.
On `main` alone (counting PR-only work as not started): met 6, partly met 6, not started 17.

### 1.2 Non-functional requirements (§10; numbering mine, in document order)

| ID | Requirement | Status | Evidence / gap |
| --- | --- | --- | --- |
| NFR-1 | Reproducible from a clean clone; seeded; cached with checksums | partly met | Records hold sha256 per file. But the page images and the forward data need git-ignored caches (`page_mozambique` checks images without rebuilding them; `page_forward`, `forward_country`, `forward_loss*` are not in `just regen`, AGENTS.md l. 215-216) |
| NFR-2 | CRC 1.2.0 objects; no extrapolation beyond 500 y or largest flow | partly met | M1–M6 records state 1.2.0; forward trial and M15a state 1.3.0 (the pins). `shift` reads a grid 2–500 y, "nothing extrapolated" (findings §5b) |
| NFR-3 | Package boundaries intact | met | `tests/flood/test_package_rules.py` passes; crc-sdk calls only in `flood_lab/sources/` and `flood_lab/risk/` |
| NFR-4 | Benchmark-only data never in `site/`; a test checks this | partly met | m5/m6 `benchmark_not_shipped` checks; GFD (CC BY-NC) kept in cache. **But CRC Open (also CC BY-NC 4.0) is committed and published** (`site/mozambique/forward/data/*.json`) — see finding D1 |
| NFR-5 | Every figure carries source and verdict | partly met | Sources yes (story credits, Explorer sources); verdicts are on records/reports, not on story or Explorer figures |
| NFR-6 | No company named as audience or customer | **not met** | `docs/flood/mozambique_forward_crcopen_cdt_plan.md` l. 14 ("a notebook to show RiskThinking and the CRC team") and decision T-e l. 26 ("Readers: RiskThinking and the CRC team"); the notebook's first cell "For RiskThinking and the CRC team" |
| NFR-7 | Each stage writes tests first and ends with a gallery entry | partly met | No gallery entry for M0, M4, or the forward trial; M7/M8 entries in PRs |
| NFR-8 | SFINCS run cap 40 | cannot tell | Only timing runs exist (PR #17); no counter of used runs found on `main` |

### 1.3 Verification protocol (§8 rules 1–13; IDs mine, P1..P13)

| ID | Status | Evidence |
| --- | --- | --- |
| P1 Version pinning, parameter tags | met so far | Records carry `software`, `inputs` with sha256, parameters tagged S/I/P/V (MZ5 table) |
| P2 Split / hold-out | met so far | `holdout.py`, `test_m6_holdout.py`; 2026 outputs under `holdout_2026/` |
| P3 Several truth sets, never merged | met | M3 scores each EMS product separately; M6 one layer per source |
| P4 Masking, mask published | met | M3 `masks_published`; M6 permanent-water GeoJSON |
| P5 Scores incl. FSS 1–64 | met (JRC baseline only) | M3 `fss_windows` pass |
| P6 Block bootstrap 1,000, paired | met (JRC vs terrain fill) | MZ3 paired bootstrap rows |
| P7 Water levels and depth | not started | needs M9; FLEXTH rasters ready |
| P8 Baselines (JRC, terrain fill) | met for Scope A | MZ3 |
| P9 Losses vs reported | not started | M10 |
| P10 Return periods with record length, interval, extrapolation label | in PR #16 | – |
| P11 Sensitivity | not started | M9 |
| P12 One-command rebuild | partly met | see NFR-1 |
| P13 Disclosure page | not started | FR-29 |

### 1.4 Open questions (§12)

| Q | State on `main` | Notes |
| --- | --- | --- |
| Q1, Q2, Q10 | decided 14 Dec | – |
| Q3 Buildings source | default (Open Buildings) in force, never formally decided | Cabo Delgado has 0.0002 footprints per person (MZ2) |
| Q4 Population | decided GHSL; **"licence must be settled before anything ships"** — shipped with licence "differs" | finding D3 |
| Q5 Code/page location | decided by M0 (repo wins) | – |
| Q6 Domain to Xai-Xai | open, deferred to M8 (owner 16 Dec) | – |
| Q7 Requests to DNGRH, ARA-Sul | open; drafts in M0 App. A; sending not recorded | blocks the level check (gauge zero) |
| Q8 Fathom | default "not used" | – |
| Q9 Explorer region | default "no" | – |
| Q11 Mathe & Persson | decided (owner contacts them); outcome not recorded | – |
| Q12 v5.0-based JRC maps | open ("owner is checking") | M1b depends on it |
| Q13 GloFAS for 2026 | open on `main`; effectively answered by Q14 in PR #16 (v5.0 for 2026) | needs formal closure |
| Q14 Elefantes forcing rule | only in PR #16 (owner, 19 Dec) | not on `main` |

### 1.5 Data rules (§6) and limitations (§11)

| Rule | Status | Evidence |
| --- | --- | --- |
| "A source ships only after its data card shows the licence confirmed from the primary page" | **not met** | Shipped with licence "differs": JRC maps, GHSL, FAO WaPOR (check only). Shipped with licence "not checked": Open Buildings, WorldCover (M2 card), WRI Aqueduct, GFM. No card at all: CRC Open. See D3 |
| Benchmark-only in a separate folder, never committed | met for GFD, FABDEM | `$FLOOD_CACHE/mozambique/m6/benchmark/`; MZ5 FABDEM note |
| Moving sources pinned by version and date | met where used (GEOGLOWS v2, 2.3.0, retrieved times in MZ5) | – |
| §11 limitations printed | partly met | `meta.json.limitations` (5 items) and story limits; Scope B items not applicable yet |
| Disclaimer "on every output" | partly met | On the page, story, report, MZ reports. **Missing** on `docs/flood/mozambique_forward_trial_findings.md` (0 occurrences) and on the forward-trial notebook (not checked cell by cell) |

---

## 2. Plan stages M0..M15 and the forward trial

| Stage | State on `main` | "Done" test in the plan | Test met? | Waits on |
| --- | --- | --- | --- | --- |
| M0 | done 15 Dec (merge `06974e6`) | both regressions pass, inventory complete, every Scope A source reachable | Yes (M0 §7: Brooklyn `flood-c0` and JRC 39/39) | – (no gallery record, see FR-8) |
| M1 | pass, 15 Dec | tests pass; cards complete; timing and peak memory recorded | Yes (m1.json) | Re-run on crc-sdk 1.3.0 (the story's last chapter states 1.2.0; needs the JRC cache) |
| M2 | not judged, 15 Dec | tests pass; coverage check reported | Yes; FR-6 cut | Rice map; Nirandjan (licence CC BY 4.0, cut for time); WorldPop retry |
| M3 | pass, 16 Dec | score table with intervals and map produced | Yes | – |
| M4 | done 16 Dec (page, MZ4 note) | site check passes; note filed | Yes; but plan "Definition of done": "M0 to M4 have gallery entries" — **M0 and M4 have none** | Owner's written Scope A sign-off is not recorded (MZ4 lists "suggestions for decision"; M5 started the same day) |
| M5 | not judged, merged 16 Dec (PR #9) | every structure has a source and a decision; profiles show dikes above floodplain; channel continuous | Partly: no dikes to profile; channel continuous; depth too deep | R1 dike proposals (trace line, 3.5 m fallback) and R2 channel proposals (4–9 m) — owner to adopt, applied in M8 |
| M6 | pass, merged 17 Dec (PR #12) | acquisition table per event; ≥1 extent per event | Yes | – |
| M7 | **open PR #16**, verdict not judged | hydrographs continuous, non-negative; peaks in reported windows; envelope table | Per PR: GloFAS, GRRR, continuity pass; GEOGLOWS cut from the pass test (owner 20 Dec) | Owner review and merge; FR-13/§7 rewording for Q14; FR-21 pairs undefined |
| M8 | **open PR #17**, steps 1–3 (verdict pass for m8a) | mass balance within 1%; no 2026 file opened; frozen parameters inside ranges; hash commit | Steps 1–3 only (water balance 0.001%, timing 558 s at 200 m). Tuning, freeze: not started | PR #16 first; owner to accept 200 m grid, outflow boundary, widened guard; Q6, Q13; dike and channel inputs; then "go" for step 4 |
| M9 | not started | verdict recorded and figure produced | – | M8 freeze; ranking of 2026 truth sources |
| M10 | not started | tests; ratio table complete; event-loss totals equal damage sums | – | M9; FR-21 pairs |
| M11 | not started | site check; review notes filed | – | M10; also whether Story/Report count toward FR-28 |
| M1b | proposal, not approved | part 1 table and decision | – | Owner decision (Q12) |
| M12, M13 | "later" in requirements §13; **no section in the plan** | – | – | Owner go |
| M14 | later, not started; research prompt parked on local branch `flood/m14-research` (not on `main`) | present-day storyline reproduces M10 curves exactly; non-decreasing; no unchecked change factor | – | M10; forward-trial verdict says CRC Open alone is not enough; CDT Express (B2) and RiskThinking's answers |
| M15 | later, not started | Idai marks within 0.43 m or miss explained; damage by driver | – | M10; sizing with the owner; research done and merged (#25) |
| M15a | built 20 Dec (PR #20), not judged | (no "done" test in the plan; spec `docs/flood/work-items/mozambique-coastal-screening.md`) | Checks pass except water level, not judged | Open points: permanent-water land not counted; wide disagreement at Beira; no level derivable |
| Forward trial A0–A7 | done 20 Dec (notebook `docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb`) | tests on synthetic curves; notebook runs top to bottom | Tests pass (`test_mozambique_forward_trial.py`); notebook run not re-checked | – |
| Forward A2 (page) | built 20 Dec, **superseded 21 Dec** (page forwards to the Risk Explorer) | `check_site.forward_faults` | passes | – |
| Forward B1 (loss) | done 20 Dec, Chókwè and country | seeds converge | other seeds move ≤ 0.244 pts (findings §4) | – |
| Forward B2 (CDT Express) | **not done** | – | – | CDT key in `RISKTHINKING_API_KEY`; CDT terms check |
| Forward B3 (findings) | done 20/21 Dec, draft | – | – | Owner reading; questions for RiskThinking not sent (not recorded) |
| Forward extras (story "The future", Risk Explorer Future tab, `shift`, `crc:cflood`, "By decade") | done 21 Dec, pushed to `main` directly | `story_future` in `just regen`; `decades_faults` | `check_site` passes; `test_mozambique_story_future.py` passes | Not done (forward plan): cflood vs M15a, loss on coastal depth, decade picker for coast |

---

## 3. Defects in the requirements themselves

### D1 (H, confidence high) Non-commercial data: the rule and the practice disagree

Requirements §2 l. 31: "Open, redistributable data only in the shipped pipeline. Non-commercial or on-request data is
benchmark-only and kept apart." §6 l. 141 repeats it; §10 NFR-4 adds a test. The lab applies it to the Global Flood
Database (CC BY-NC 4.0, M6: "licence does not allow redistribution (benchmark-only)") and to FABDEM (CC BY-NC-SA).
Yet **CRC Open, CC BY-NC 4.0** (AGENTS.md l. 156), is committed and published: `site/mozambique/forward/data/country.json`
(5.1 MB), `country_loss.json`, `decades_cells.json`, the story's chapters "The future" and "By decade", the Risk
Explorer's "Future climate (trial)". The forward plan's ground rule says "Open data in the pipeline, commercial as
benchmark, except CDT Express", which does not resolve the NC question. CC BY-NC does allow non-commercial
redistribution with attribution, so this is a policy inconsistency rather than a licence breach — but either the
requirement must change (NC allowed when published non-commercially with attribution) or GFD must be treated the same
way as CRC Open. FAO WaPOR (citation line says CC BY-NC-SA 4.0) falls under the same question.

### D2 (H, confidence high) Scope statements overtaken by owner decisions, never amended

- §2 l. 32 "Present-day hazard only. Climate change is a later stage." — the forward trial (20–21 Dec) is on `main`
  and in two story chapters and a Risk Explorer tab.
- §3 l. 43 "Out: Coastal and cyclone-surge flooding" — contradicted inside the same document by §13 (M15 row, M15a
  paragraph l. 329-335), and by the built M15a and the "The coast" chapter.
- Status line l. 3 "Questions Q3 to Q9 ... are open" — Q4 is decided, Q10–Q13 were added; Q14 exists only in PR #16.
- "Terms" l. 8: stages M0 to M14 — M1b, M15, M15a and the forward trial exist.
- §4 and NFR-2 name CRC 1.2.0; the pins are 1.3.0 since 20 Dec; forward work runs on 1.3.0.
- Title "Mozambique flood lab: requirements" and plan "Mozambique flood lab: implementation plan": the project is
  "Mozambique Floods" since 21 Dec.

### D3 (H, confidence high) The licence gate of §6 is not enforced

§6: "A source ships only after its data card shows the licence confirmed from the primary page." M0 §6 item 5:
conflicts "to be resolved before anything ships". Q4: GHSL's licence "must be settled before anything ships".
Licence facts as they stand in `src/flood_lab/facts/`:

| Source | Licence fact | Shipped? |
| --- | --- | --- |
| JRC flood maps | differs (ODbL vs CC BY 4.0); "ask JRC" (§6) — no record that JRC was asked | yes, everywhere |
| GHSL 2025 | differs | yes; the story's credits say "GHSL ... (CC BY 4.0)" without the caveat (story-text.html credits), while `layers.json` states the difference |
| FAO WaPOR rice 2025 | differs (CC BY 4.0 vs CC BY-NC-SA 4.0); the card itself says "Under FS6 a stage that uses this source stops until the requirements are corrected" | derived numbers in the story ("rice check, FAO WaPOR", no licence given) |
| Google Open Buildings v3 | not checked | yes (counts) |
| ESA WorldCover | not checked in M2 (M0 [S] stands) | yes |
| WRI Aqueduct coastal | not checked (claimed "CC BY", version not stated) | yes (M15a) |
| Copernicus GFM | not checked | outlines committed under `holdout_2026/` |
| Copernicus EMS | card: confirmed; `layers.json` still says "read at secondary text only (M0)" | yes |
| CRC Open | **no data card** (forward plan: "Not done ... a data card for CRC Open") | yes |
| crc-framework inundation damage model (Africa, residential) | no card | used for the loss run |

### D4 (M, confidence high) Requirements with no acceptance test

- §13 M15a paragraph: no FR ID, no acceptance criterion in the requirements (the work item has checks).
- The forward trial: no FR; acceptance lives only in its plan.
- §11 limitations: no rule for which page prints which limitation.
- NFR-5 "every figure carries ... a verdict": no check.
- NFR-6 "no company named": no check.
- §8 primary truth source rule: the "ranking table is committed" has no test (fine until M9).
- FR-1 "requests sent": no record of sending.

### D5 (M, confidence high) Things built with no requirement behind them

Each was asked for by the owner in a session and is recorded in a brief, a work item or the forward plan — none
in `mozambique_requirements.md`:

| Built | Where its "requirement" lives | Acceptance test today |
| --- | --- | --- |
| Story (13 chapters, sideways steps, zoomable map) | `docs/flood/work-items/mozambique-page-redesign.md`, `mozambique-story-maps-design.md`, brief 20 Dec | `tools/smoke-mozambique-story.mjs`, copy check |
| Themes Classic / Crazy (Sandy Tayts's design) | `design/mozambique-story/README.md`, brief 21 Dec §2 | smoke tests |
| Report (HTML + PDF) | brief 20 Dec, PR #19 | `tools/smoke-mozambique-report.mjs` |
| Risk Explorer (workbench) and its Future tab | briefs 20/21 Dec; forward plan "Risk Explorer, the return period..." | `tools/smoke-mozambique.mjs`, `smoke-mozambique-future.mjs` (the latter **not** in `just mozambique-checks`) |
| "By decade" chapter and decade picker | forward plan, last section; AGENTS.md l. 233-239 | `decades_faults` in `check_site` |
| Coast chapter | M15a work item | `coastal_faults` |
| US area comparisons | `docs/research/mozambique-area-comparisons-checked.md` | – |

FR-8 asked for "one page"; FR-28 for four explainer pages in M11. The Story and Report are neither, and there is no
statement of whether they replace FR-28.

### D6 (M, confidence high) Contradictions between documents

- **Q14 vs FR-13 / §7.** PR #16 adds Q14 (2026 Elefantes from GloFAS v5.0; release cases kept as sensitivity runs)
  but leaves FR-13 and §7 ("Elefantes branch: three release cases; central 14,000") unchanged.
- **M15 "Why" cites a withdrawn figure.** Plan l. 303: "for schools the sea is the larger driver nationally (43%
  against 37%, V14)". `docs/research/mozambique-coastal2-checked.md` (merged 21 Dec, #25) A2/A3: the authors withdrew
  those coastal damage values ("should not be used further") and proposes dropping the argument.
- **Forward plan internal.** T-c: rx5day "dropped on the owner's word", yet rx5day is read, published and in the
  findings. T-d: "not merged, the site does not change" — the trial is on `main` and on the site. "Out of scope ...
  the web page" — a page was built (A2) and then folded into the Risk Explorer. Section A2 still names
  `tools/smoke-mozambique-forward.mjs` (removed).
- **Three "Chókwè boxes".** `page_mozambique.CHOKWE` (32.5–33.5 E, 24–25 S; also M3's box), the M1 test box
  (32.85–33.15 E, 24.35–24.7 S) and the forward-trial box (32.6–33.4 E, 24.3–24.9 S); texts say "the Chókwè box".
- **Design guide 5b** l. 125 still names "the forward trial's page" (now a redirect). The river-flood exception
  ("river flood is not drawn as a surface: it has values only along rivers", forward plan) is not in the design guide;
  the Risk Explorer's "Future climate (trial)" datasets are still H3 cells at country scale, against 5b.
- **design/mozambique-story/README.md** l. 16: "The story has ten chapters"; it has 13 (with Start).

### D7 (M, confidence high) Status briefs that disagree with `main`

`docs/briefs/status-2026-12-21-mozambique-ui.md`:
- §1 "What is on main (50f827b)" — `main` is `ab736bc6`, with #24, #25, #26 and six direct commits since.
- §3 "In progress ... `ui/mozambique-explorer-design`" — merged as #24.
- §3/§6 "will collide with pull request #23" — #23 closed unmerged; its content is on `main` by direct push.
- §4.2 "Still drawn as H3 cells: ... the page `site/mozambique/forward/`" — the page now only forwards.
- §4.4 coastal2 prompt "pushed ... and not merged" — run, checked and merged (#25, 21 Dec).
- §7 lists `tools/smoke-mozambique-forward.mjs` — removed.
- Uses "Explorer" throughout (renamed "Risk Explorer" the same day).

Other stale texts: `docs/flood/mozambique_forward_trial_findings.md` says "generated 2026-12-20" (the date comes from
`forward.json.built_at`, `forward_findings.py` l. 102) though it holds 21 Dec content, and links "Chókwè close-up"
to the forwarding page (hard-coded at `forward_findings.py` l. 108); its first figures are screenshots of the removed
page, which can no longer be regenerated. AGENTS.md has **no entry for Mozambique Floods** under "Projects in this
repository" (only the `site/mozambique/forward/` bullet under Layout, which calls it the trial's page and then says
it forwards). `docs/open-questions.md` holds nothing on Mozambique, so there is no single register of the owner's
open decisions.

### D8 (L, confidence high) Stale names

"Mozambique river flood" in code headers (`site/mozambique/mozambique.js` l. 1, `design.js` l. 1, `story.js` l. 1,
`story-text.html` l. 1, `tools/mozambique-report.mjs` l. 1, `justfile` l. 398/403/416), the Risk Explorer's meta
description ("Mozambique river flood study"), the story and report titles ("Mozambique River Floods" though the story
covers the sea and future climate). Pages' visible names are correct: header "Mozambique Floods" → Story,
Risk Explorer, Report (`site/shared/site-header.js` l. 47-48). The landing page `site/index.html` has **no card**
for the project.

---

## 4. Compliance with the repository's rules

### 4.1 "Never invent a number" and placeholders

Labelled correctly (checked in code and text): loss book `VALUE = 100_000.0  # [P]` (`src/flood_lab/risk/forward_loss.py`
l. 55) and "placeholder book [P]" in the Risk Explorer (`mozambique.js` l. 285) and the story ("A placeholder book,
not a count of real buildings"); rice-screen depth 1.0 m [P] (MZ2, story); sea depth classes [P] (MZ15a, story,
Explorer); "By decade" 1 m footprint [P] (story-text.html l. 439, Explorer l. 725); M5 parameters tagged S/I/P.
JRC class edges 1/3/10 m are the publisher's (README F02; `page_mozambique.py` l. 152).

Gaps:
- (L) The coast chapter types "deeper than 5 m ... depths the study marks as not plausible for a storm surge"
  (story-text.html l. 295-296). The 5 m is this study's display choice (`coastal.DISPLAY_EDGES`); it is neither
  sourced nor marked [P] in that sentence.
- (L) `forward_loss.PROBABILITIES` stopping at 0.999 and `TailCompletion(lower=0, upper=1)` are lab-set settings
  described as "an assumption of this run" in the docstring; not tagged [P] on the page.
- (L) Story step with no 2026 data shows a lone "[P]" (story-text.html l. 240, `data-if-not="e26"`).

### 4.2 Research rule (outside context only from checked ledger entries)

Ledger `site/mozambique/story/sources.json`: 39 entries; 34 checked [S], 3 leads [L] (B5, C5, D1, each "Not to be
printed"), 2 contradicted (A8b, C13). The story uses 23 ids through `data-src`; **every one is [S]**. No [L] or
contradicted entry is used.

Sentences with outside context and no ledger entry:
- **(M, confidence high)** Coast chapter, story-text.html l. 299: "The high-water marks observed near Beira after Idai
  were 3.6 m in the estuary and 2.9 m on the open coast, above mean sea level (Nederhoff 2024)". The values come from
  `site/mozambique/coastal/coastal.json` (`water_level_check.idai_marks_m_amsl`), checked [S] as E5 in
  `docs/research/mozambique-coastal-checked.md`, but there is **no entry in the story's ledger**. The rule: "A
  sentence with no checked ledger entry is not published." Fix: add a G-entry.
- (L) D7's use "rice is its main crop in the hot rainy season, from October to April" — "October to April" is in the
  checked note's comment on D7, not in the ledger claim (one fact per entry).
- (L) US area comparisons are outside facts kept in a second ledger (`story/areas.json`), checked [S] by a quick
  in-session search (allowed for "a known dataset"). Acceptable, but not the story's ledger.

### 4.3 Data cards per dataset

Present for 24 Mozambique sources (list in the inventory). Missing: **CRC Open** (M), the crc-framework built-in
inundation damage model used by `LossRun` (M), GloFAS v4/v5 and GRRR (only in PR #16), the base maps (Mapzen terrain,
EOX Sentinel-2 cloudless, OpenFreeMap; display only, attributed — L).

### 4.4 Licences and attribution

- CRC Open CC BY-NC 4.0 with attribution RiskThinking: stated in the story credits (`story-text.js` l. 150: "...
  (licence, non-commercial)") and in the Risk Explorer (`mozambique.js` l. 411, 714). **Not** in the map attribution
  strings of either page (`story.js` l. 427, `mozambique.js` l. 918), which list JRC, GHSL, WorldCover, COD-AB, EMS and
  the sea maps only (L).
- The story's last chapter is titled "Built with one call to Climate Risk Commons" and says "**Every flood depth in
  this story comes from the JRC flood maps**" (story-text.html l. 466; report l. 527 and 618). False since the coast
  chapter (WRI Aqueduct, Deltares) and the future chapters (CRC Open, `LossRun`) were added (M, confidence high).
- "The project" chapter (story-text.html l. 43-50) still describes "three stages": Built (this story), Coming (the
  model), Coming later (damage) — the coast screening and the future trial are built and not mentioned (L).
- UNOSAT outlines are CC BY-SA (share-alike) and committed; OSM-derived structure table under ODbL (stated in MZ5).
  No note says which committed derivatives inherit share-alike (L).
- The story design is credited to Sandy Tayts; the licence or permission under which the design system was brought
  in is not recorded in `design/mozambique-story/README.md` (cannot tell; L).

---

## 5. Open decisions for the owner

Each phrased to be answered yes/no or with a choice; "unblocks" says what moves.

1. **Merge PR #16 (M7)?** And confirm Q14 in the requirements: FR-13 and §7 reworded so that the 2026 run uses GloFAS
   v5.0 on the Elefantes and the three release cases become sensitivity runs. *Unblocks* M8 and FR-13/14.
2. **How are the FR-21 return-period inflow pairs defined**, given that the v5.0 Elefantes fits are unusable
   (GEV 100-year 178,080 m³/s; Gumbel 2,965)? Options: GRRR or GEOGLOWS fits; a Massingir operating rule; release
   figures. *Unblocks* M10 step 2.
3. **Close Q13 formally**: v5.0 for January 2026 (as Q14 implies)? *Unblocks* the M8 freeze.
4. **Merge PR #17 (M8a) and accept** the 200 m grid (requirement §7 says 50–100 m), the outflow downstream boundary
   instead of normal depth, and the widened hold-out guard? Then **go for M8 step 4** (tuning on 2013)?
5. **Adopt the research proposals for M8**: dike line traced from the ARA-Sul slide map and a 3.5 m fallback in place
   of 2 m (`mozambique-dikes-checked.md`); channel depth within 4–9 m (`mozambique-channel-geometry-checked.md`);
   per-vertex crest levels. *Unblocks* a credible M8 build.
6. **Q6**: does the domain stay short of Xai-Xai for M8? *Unblocks* the M8 grid.
7. **Q7/Q11**: have the requests to ARA-Sul, DNGRH and Mathe & Persson been sent, and has anything come back
   (gauge zero at Chókwè)? *Unblocks* the §8 level check (otherwise "not judged").
8. **Non-commercial data policy**: may CC BY-NC data be published non-commercially with attribution (CRC Open,
   possibly FAO WaPOR, GFD), or does §2/§6 hold and CRC Open move out of `site/`? *Unblocks* D1 and the consistency
   of NFR-4.
9. **Licences that "differ"**: write to JRC (ODbL vs CC BY) as §6 says; settle GHSL; accept or drop the FAO WaPOR
   check. *Unblocks* the §6 licence gate.
10. **Requirements v2**: approve a revision that adds the coast (M15a), the forward trial, the Story, Risk Explorer
    and Report as outputs with acceptance tests, the project name, CRC 1.3.0, Q14 and the Q statuses. *Unblocks*
    D2, D4, D5.
11. **Does the Story + Report count toward FR-28** (four explainer pages), or are those still to be built in M11?
12. **NFR-6**: keep "no company named as audience" and reword the forward plan and notebook ("for the CRC team"), or
    relax the rule for the data publisher?
13. **Design 5b for the Risk Explorer's future datasets**: draw rain as a country surface (as the story does), and
    record in the design guide that river flood stays on cells because it has values only along rivers?
14. **Gallery entries for M0 and M4**: add them, or record that Scope A's definition of done is waived for them?
    And record the Scope A sign-off that the plan requires before Scope B.
15. **M1b** (GloFAS v5.0 check of the JRC maps): accept, defer or drop? Depends on Q12.
16. **M14**: run the parked research prompt (`flood/m14-research`), wait for CDT Express (B2), or wait for
    RiskThinking's answers to the findings' 10 questions? Is the CDT key coming?
17. **M15 (Beira model)**: size it now that the research is checked, or wait for M10 as planned?
18. **A card for Mozambique Floods on the landing page** `site/index.html`?

---

## 6. What to fix or continue next, in order

1. **Owner review of PRs #16 and #17** (decisions 1–6). The study's stated main aim is verification (§1: "every
   result carries a verdict"); Scope B has made no progress on the verdict since 17 Dec, while presentation work
   advanced. Every Scope B FR from 18 to 27 sits behind these two PRs.
2. **Licence gate and data cards** (decisions 8, 9): CRC Open card, licence re-reads for Open Buildings, WorldCover,
   Aqueduct, GFM, GLO-30; fix the GHSL credit wording; resolve WaPOR. Published material carries these licences now;
   this is the one area where the published site may be out of step with the repository's own rules.
3. **Requirements and plan revision** (decision 10): one pass to fix D2, D4, D5, D6 (Q14 into FR-13/§7, M15 "Why",
   schedule table with M14/M15/M15a/forward trial, project name). Cheap, and it stops later sessions building on a
   stale scope.
4. **Story text fixes** (no owner decision needed except wording): ledger entry for the Idai marks; rewrite "Every
   flood depth in this story comes from the JRC flood maps" and the "one call" title; update "The project" chapter's
   three stages; [P] on the 5 m threshold; then regenerate the report.
5. **Brief, AGENTS.md and open-questions refresh**: a new status brief at `ab736bc6`; a Mozambique Floods entry under
   "Projects"; a Mozambique section in `docs/open-questions.md` holding decisions 1–18.
6. **Gallery entries for M0 and M4**, disclaimer and correct link/date in the findings note (generator change in
   `forward_findings.py`), add `smoke-mozambique-future.mjs` to `just mozambique-checks`.
7. **Design 5b** for the Risk Explorer's future rain datasets.
8. **Re-run M1 on crc-sdk 1.3.0** when the JRC cache is available, so the story's "built with" chapter states the
   pinned version.
9. **Small Scope A gaps**: FR-6 Nirandjan cross-check (licence CC BY 4.0 confirmed in M0), WorldPop retry, review of
   the 295 DEM-only ridges.
10. **Forward trial follow-ups** (B2 CDT, cflood vs M15a) only after the owner decides M14 (decision 16).

Reasoning for the order: items 1 and 3 decide whether the core deliverable (the held-out 2026 verdict) can be
reached; item 2 is about what is already public; items 4–7 are fast corrections to published or guiding text; the
rest are improvements.

---

## 7. Inventory for the mind map

### Documents
- Requirements `docs/flood/mozambique_requirements.md` (FR-1..29, Q1..Q13, §8 protocol) — stale scope (D2).
- Plan `docs/flood/mozambique_implementation_plan.md` (M0..M11, M14, M15a, M15, M1b) — no M12/M13 sections.
- M0 inventory `docs/flood/mozambique_m0_inventory.md` (with request drafts, App. A).
- Forward trial plan `docs/flood/mozambique_forward_crcopen_cdt_plan.md`; findings `docs/flood/mozambique_forward_trial_findings.md` (generated, draft).
- Stage reports `docs/flood/reports/MZ1`, `MZ2`, `MZ3`, `MZ4` (owner note), `MZ5`, `MZ6`, `MZ15a`; MZ7, MZ8a in PRs.
- Work items `docs/flood/work-items/mozambique-page-redesign.md`, `mozambique-story-maps-design.md`, `mozambique-coastal-screening.md`.
- Design guide §5b (future projections as maps); design system `design/mozambique-story/` (Classic, Crazy).
- Research: prompts and checked notes `docs/research/mozambique-*` (massingir-releases, story-context, dikes, channel-geometry, coastal, coastal2, area-comparisons, m5 prompts, flood-literature); raw reports `docs/research/deep-research/mozambique-*` (7). FABDEM licence report has no checked note (decided on licence alone).
- Briefs `docs/briefs/status-2026-12-15-mozambique.md`, `-20-mozambique-ui.md`, `-21-mozambique-ui.md` (stale, D7).
- Data cards `docs/flood/data-cards/*.md` from `src/flood_lab/facts/*.toml` (24 Mozambique sources; CRC Open missing).
- Notebook `docs/flood/notebooks/MZ-forward-crcopen-chokwe.ipynb`.

### Code (package `src/flood_lab/`)
- crc-sdk calls: `sources/jrc_mozambique.py` (M1 pieces), `sources/crc_forward.py` (CRC Open); `risk/forward_loss.py`, `risk/forward_loss_country.py` (`LossRun`).
- Independent reader: `reference/jrc_maps.py`.
- Stage checks (`flood_lab/checks/`): `m1_jrc_hazard`, `m2_exposure`, `m3_chokwe_score`, `m5_domain_terrain`, `m6_truth_set`, `m15a_coastal` (just `flood-m1` … `flood-m15a`).
- `flood_lab/mozambique/`: boundary, pieces, jrc_files (M1); exposure, exposure_sources, pmtiles_layer (M2); ems, terrain_fill (M3); domain, terrain, channel, sword, structures, m5_fetch, fabdem_local (M5, FABDEM local only); satellite, extents, flexth, holdout, m6_fetch (M6); coastal, coastal_sources (M15a); forward_trial, page_forward, forward_country, forward_findings, story_future (forward trial); story_layers (story images).
- Page generator `page_mozambique.py` (in `just regen`; deletes unlisted files in `site/mozambique/data/`); site check `check_site.py` (`mozambique_faults`, `forward_faults`, `coastal_faults`, `decades_faults`).
- In PRs only: `ewds_fetch.py`, `flows.py`, `release_2026.py`, `m7_fetch.py`, `risk/flow_frequency.py` (#16); `sfincs_builder.py`, `sfincs_setup.py`, `checks/m8_*` (#17).

### Pages (`site/mozambique/`)
- **Story** `story/` (13 chapters: Start, The project, Who lives where, Where rivers flood, People at risk, Places, The fields, The coast, The check, The future, By decade, Limits, Built with CRC); words in `story-text.html`, ledger `sources.json`, areas `areas.json`; themes Classic/Crazy; draft.
- **Risk Explorer** `index.html` + `mozambique.js`: toolbar (return period, place, base map, decade picker), dataset catalogue (river depth, permanent water, population, people/crop squares, rice screen, hot spots, satellite check, "Sea flood (screening)", "Future climate (trial)"), Analysis tabs Summary, Here, Provinces, Places, Check, Coast, Future, Tables (CSV), Method; address holds the view.
- **Report** `report/` (HTML + PDF, generated by `tools/mozambique-report.mjs` from the story).
- `forward/` — redirect to the Risk Explorer; `forward/data/` holds the trial's files.
- `coastal/` — M15a page data.
- Test gallery `site/flood/tests/` — records m1, m2, m3, m5, m6, m15a (no m0, m4).

### Checks
- pytest: 17 Mozambique test files, 274 tests with package rules, data cards and gallery (all pass).
- Browser: `tools/smoke-mozambique.mjs`, `smoke-mozambique-story.mjs`, `smoke-mozambique-report.mjs`, `smoke-mozambique-future.mjs`; `just mozambique-checks` runs the copy check and the first three.
- `just ci` runs `flood_lab.check_site` (passes).

### State in one line each
- Scope A (M0–M4): built and published; gaps FR-6, gallery M0/M4, rice map.
- Scope B: M5, M6 merged; M7, M8a in open PRs awaiting owner; M9–M11 not started.
- Coast: M15a screening built; M15 model planned, research checked.
- Future: forward trial built and published as a draft; CDT Express not done; M14 undecided.
- Presentation: Story, Risk Explorer, Report live; no requirements document covers them.
