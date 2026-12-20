# Implementation plan v2: Texas hail and convective wind for solar plants

Date: 2026-12-13 · draft for Yuri's review · requirements: `docs/requirements-hail-wind-v2.md` (IDs R, V, W,
T, J, CA, M) · supersedes the stage tables of `docs/plan-wind-radar-components.md`, whose reasoning and
decisions still hold where not changed here.

## What the research changed

The review (`docs/research/deep-research/tx-hail-wind-methods-review-2026-12-13.md`) agrees with the plan's
direction (radar plus reports, transposed swaths, stow as a case) and changes six things:

| # | Change | Where |
| --- | --- | --- |
| 1 | MRMS MESH is Witt's formula, built to over-forecast; the conversion becomes a **quantile** relation fitted with Kopp et al.'s mechanics (population mask, 4 km neighbourhoods, skill by size class) | R1–R5 |
| 2 | The radar record is **three eras**; frequency from MRMS only, older eras enlarge the swath library; GridRad-Severe event days give era offsets | R6, R7 |
| 3 | No published hail transposition exists: validation (R10) is part of the stage, not an afterthought | R9, R10 |
| 4 | Hail damage moves to **v1**: inelastic correction, wind-driven impact angle, `p_stow` as three factors | V1–V7 |
| 5 | Gust **intensity from measured station gusts** (Lombardo separation); Storm Events estimated gusts (~90%) give occurrence only | W1–W5 |
| 6 | Tornado tracks from the **EF era** only (widths jumped 40–68% in 2007), with EF sub-swaths across the path | T1–T3 |

What it did not answer: plant cost breakdown, repair times, measure costs and insurance pricing (questions
15–18), tornado damage at PV plants (6) and field-versus-lab breakage (8, in part). Stages CA and M wait
for research run 4 (`/Users/yuri/work/crc/handoff-2026-12-12/research-prompts-tx-hail-wind.md`).

## Constraint: disk

6.4 GB free on 2026-12-13 (not 12 GB). GridRad-Severe MESH is 30.5 GB [L]; the MYRORSS size for the box is
unknown. No archive is downloaded in full: every radar step reads the box only, streams and keeps the
cut-out, and measures size first. Downloads that do not fit need an external disk or a cloud machine
(decision R-c).

## Stages and order

```
S0 checks (no downloads) ──► R radar ───────────────┐
                         └─► W wind + T tornado ─┐   ├─► J joint hail–wind ─► V1 hail damage v1 ─► report 8
                                                 └───┘
research run 4 ─────────────────────────────────────────────────────────────► CA components ─► M measures
```

Each stage ends with a report in `docs/reports/` and a stop for review. Merges at Yuri's go.

### S0 · Checks before building (no large downloads)

| Step | What | Done when | Model |
| --- | --- | --- | --- |
| S0.1 | Read at source every [L] that sets a parameter: Witt MESH in MRMS (release notes), Kopp 2024 mask and neighbourhood, Wendt & Jirak 2021 filters, Edwards et al. 2018 (1.25), Edwards, Brooks & Cohn 2021 (widths), kWh SRA 2025 (inelastic, Fort Bend). Write a checked note `docs/research/tx-hail-wind-checked.md` in the form of `framework-comparison.md` §10 | each parameter row says held / in part / not held, with page or section | Sonnet (reading), main session (review) |
| S0.2 | Archive inventory: MYRORSS layout and the size of the box 1998–2011 (`aws s3 ls --no-sign-request noaa-oar-myrorss-pds`); MRMS start dates on AWS and Iowa State; GridRad-Severe MESH (Zenodo 13887225): can the box be cut without the full 30.5 GB; hourly GridRad MESH 1995–2017 (Murillo, Homeyer & Allen 2021): hosted or not | a table of archive, years, format, bytes for the box, access | Haiku |
| S0.3 | Station inventory: ASOS stations in and near the box with peak gusts and present-weather (thunderstorm) codes in GHCNh, years covered; NIST extreme wind database stations overlapping | a station table with counts | Haiku |
| S0.4 | SPC tornado database schema, the box's 2007–2025 tracks, width and length fields | a short schema note and counts | Haiku |
| S0.5 | Lightning for R3: what open lightning data exist (GOES GLM from 2018; NLDN is not open) | one paragraph and a proposal | Haiku |

Done 2026-12-13: report `docs/reports/7a-hail-wind-checks.md`.

### R · Radar hail (one Opus agent, worktree `wt-radar`)

| Step | What | Done when |
| --- | --- | --- |
| R.1 | Population mask on H3 (r8 ≈ 0.7 km²) from census blocks: ≥100/km², dilation, minimum area [P] | mask layer and its area in the box |
| R.2 | Pairs: MRMS daily MESH swaths (2019/20 onward) and Storm Events hail reports in the mask, 4 km max-upscaled, time window, 127 mm cap, lightning if S0.5 allows | pair table with counts by size class |
| R.3 | Quantile conversion MESH → observed size, with CSI/HSS/FAR by class; held-out years | conversion table and skill table |
| R.4 | Swath catalogue: MRMS, then MYRORSS for the box if S0.2 shows it fits; era quantile mapping via GridRad-Severe overlaps if obtainable | catalogue with era column; offsets table |
| R.5 | Environmental filter (Yuri's R4): refit at swath scale in the mask, weight every swath | filter skill on held-out years; weights |
| R.6 | Transposed event set (`EventSet`) with orientation kept and within-swath perturbation; domain sensitivity | event set; sensitivity table |
| R.7 | Validation R10 at plant points | three comparisons, each with its limits |

Code: `src/crc_lab/radar/` (`popmask.py`, `pairs.py`, `convert.py`, `myrorss.py`, `envfilter.py`, `events.py`).
Report `docs/reports/7-radar-hail.md`. Estimate: half a day to a day of agent time, more if MYRORSS needs a
download that does not fit.

### W · Convective wind and T · tornado (one Opus agent, worktree `wt-wind`, in parallel with R)

| Step | What | Done when |
| --- | --- | --- |
| W.1 | Station gust series from GHCNh, Lombardo separation, 3-s/10-m standardisation with a per-station break at the sonic sensor install (×1.03 before it); QC test, years before 2014 against after 2017 | separated series per station, with counts and break dates |
| W.2 | GEV and Gumbel fits through crc-framework; NIST check, Simiu et al. 2003 as a first rough check; Cook's neighbour floor as a sensitivity | curves with both families; check table |
| W.3 | Storm Events gusts: MG for the spatial pattern; EG for occurrence, ×1/1.25 where a magnitude is used; 73 mph cut as a sensitivity; Texas EG/MG ratio from our own data | a map layer and a comparison |
| T.1 | EF-era tracks onto H3; rating-conditional Weibull widths and lengths; EF sub-swaths [P]; Wurman radar diameters as an upper-bound sensitivity | per-plant crossing probability by EF |
| T.1b | Statewide tornado layer on the hail page (Hail evidence): per plant P(≥EF0)…P(≥EF4) with the empirical value beside it, data card, registry entries generated (`just tornado-site`, branch `hail/tornado-layer`, 2026-12-14) | layer, card and smoke check |
| W.4 | Wind damage spec `docs/requirements-wind-impact-v0.md`: tracker by stow state (critical speed [P] with a range, by type), fixed racking, modules; tornado by EF [P] | spec with tags and test vectors |

Code: `src/crc_lab/wind/` (new), `src/crc_lab/tornado/` (new), `impacts/wind_curves.py`, `wind_v0.json`.
Report `docs/reports/7w-wind-tornado.md`. Estimate: 3–5 hours of agent time.

Research run 1 (re-run, checked 2026-12-13 in `docs/research/tx-wind-run1-checked.md`) added the rows' new parts. To read by hand (PDFs of 103 MB and 42 MB): NIST TN 2242 (Tables 3-11, 3-19, 3-22: region 407, within-path intensity, width ratios) and NIST SP 500-301 (Table 7-3); until then their values stay [L].

### J and V · joint hail–wind, then hail damage v1 (Opus, after R and W merge)

| Step | What |
| --- | --- |
| J.1 | Joint (MESH, gust) events: swaths matched to station gusts ±30 min, ~20 km |
| J.2 | Stow rule cases (hail first, wind first); Fort Bend check of 67 mph in hail stow |
| V.1 | `pv_plant_hail_v1`: glass classes, energy (momentum as sensitivity), inelastic correction, impact angle from the joint event, `p_stow` as three factors; test vectors; v0 comparison |
| V.2 | Loss per plant on the transposed event set, v0 and v1 side by side; report 8 |

Estimate: 3–4 hours of agent time.

J.1 and J.2 built 2026-12-15 on `hail/next` (start agreed by Yuri the same day): `src/crc_lab/joint/`, `just joint`,
report 9 (`docs/reports/9-joint-hail-wind.md`), algorithms §49. J-b and J-c agreed by Yuri on 2026-12-15 (report 9 §10):
V.1 takes the MRMS-era gust-given-MESH table (all eras the sensitivity) and runs hail first and wind first as two
cases. V.1 starts with the R6 test; R13 enters V.1 as a sensitivity.

V.1 and V.2 built 2026-12-15 (evening, at Yuri's go): `pv_plant_hail_v1` (`src/crc_lab/impacts/pv_hail_v1.py` and
`.json`), its cases on the Stage R band event sets (`pv_hail_v1_loss.py`, `stage_r.py` writes `v1_loss.json`), report 10
(`docs/reports/10-hail-damage-v1.md`), algorithms §50. R6 tested the same day (report `8r6-myrorss-witt.md`: consistent
with Witt). Decisions V-a to V-c agreed the same evening (report 10 §9). R13 (night conversion as a sensitivity) is not yet in the v1 cases.

### CA and M (after research run 4)

As in `docs/plan-wind-radar-components.md` §C and §M, with `p_stow`'s three factors as the reliability
measure. Estimate: 4–6 hours of agent time.

## Decisions taken (Yuri, 2026-12-13, on the review page)

| ID | Answer |
| --- | --- |
| R-a, R-b, R-c, R-e, R-f, W-a, T-a, J-a, V-a | Agreed as proposed. R-c: every new stage starts in the focus box (32–34.5°N, 96–101°W), statewide after |
| R-c revised (2026-12-13, Yuri) | The study area for severe convective storms is northern Texas, with the Panhandle, Odessa and Waco: 31–36.5°N, 93.5–103.1°W (146 plants, $30.3 B of 250 plants, $45.2 B). Data are pulled statewide (radar `--box texas`, wind and tornado `--extent texas`), results are reported for the study area (`--extent north`). The former focus box stays as the pilot box. D1 becomes the study area + 1° (30–37.5°N, 92.5–104.1°W) |
| R-g | Agreed: MRMS as a CRC candidate later, after Stage R |
| R-d | Changed: look for **processed lightning data**, academic sources allowed (the study is not a commercial product). Stage R starts without lightning and adds it if a usable source is found |
| CA, M | Wait for research run 4 and the follow-up on questions 6 and 8 (both agreed) |
| W-b | Gust regions: the index flood (Hosking-Wallis) is the main pooling within a region, raw pooling the sensitivity; a plant takes its region's index (record-length-weighted mean of the station means). `docs/algorithms.md` §38, report 7w §15 |
| W-c | Altus AFB USW00013902 left out of the gust fits and pools by default (step in 2007, report 7w §14); `--exclude` adds, `--no-default-exclude` overrides. Report 7w §15 |
| W-d (2026-12-13, Yuri) | A station whose thunderstorm annual maxima sit at the 25-kt reporting floor in more than half its complete years is left out of the fits and pools by default (statewide: 4 of 117; none in the pilot box, largest share 0.04); `--keep-censored` overrides |
| W-e (2026-12-14, Yuri) | Thunderstorm annual maxima censored at the 25-kt floor are left out of samples and pools (years without peak-wind remarks; `docs/reports/7w-censored-years.md`); W-d applies only with `--censored-at-floor`. A station needs 15 measured years for its own curve; with 10 to 14 it joins its region's pool only (5 stations) |
| W-f (2026-12-14, Yuri) | Review rule: a thunderstorm peak of 50 kt or more whose report names no thunderstorm or precipitation, with no peak of 30 kt or more at another station within 150 km and 2 h, goes to a review list (`data/wind/summary.json` "review") instead of the sample; the year takes its next peak (`docs/reports/7m-wind-measurement.md`). 2026-12-15, Yuri: blowing dust or sand and haze in the report count as weather, so dry thunderstorm winds such as Lubbock 15 April 2003 and Holloman stay in the sample. 2026-12-15, Yuri (second change): a begin or end time of a thunderstorm or rain in the remarks also counts (Lubbock 22 April 2001, `TSE45RAB0355E20`); the review list goes from 21 to 10 peaks and North Central's 78 plants return to 35.9 m/s (report 7m) |

After report 7 (Yuri, 2026-12-13; built in Stage R2, branch `hail/stage-r2`):

| ID | Answer |
| --- | --- |
| R2-u | Size conversion: keep one uniform draw of u per event as the main case; report the range (median u 0.30×, u = 0.9 3.85× the loss). No code change |
| R2-domain | Keep D1 in the focus box. Statewide (design only, built later): domains are 3–5 bands of similar radar severe-hail frequency (MRMS swaths or pixels ≥ 29 mm per km² per year), each with a buffer; a plant's swaths are transposed within its own band only |
| R2-era | The GridRad-Severe-bridged quantile map is the main MYRORSS→MRMS era map; the climatological quantile map becomes the sensitivity |
| R2-pulls | Statewide re-pulls run at night, not during the day: `just radar-r-pull-texas` (daytime MRMS on days with MESH ≥ 19 mm anywhere in Texas; GridRad-Severe cut to Texas). Commands, size and time in report 7 §13 |
| R-d (revised) | Lightning built: MRMS NLDN CG density (`noaa-mrms-pds`, 5-min product, from 2020-10-14), Wendt & Jirak's rule (CG flash within 40 km in the same hour) on the calibration pairs; real-time NLDN ingest, not Vaisala's QC archive |
| R-h (2026-12-14, Yuri) | Study area: bands of longitude are the main radar loss (edges 99°W and 96°W [P], 1° buffer; report 8 §5), one domain D1 the comparison; GOES GLM is the main lightning source for R3, NLDN the comparison (report 8 §2b; licences in `docs/data-sources-licences.md`) |
| R2-ok | Accepted as they are: Oklahoma-strip reports stay out (no times outside Texas); the eight undecodable MYRORSS days stay gaps (listed in the card) |
| R13 (new, proposed by the run 3 check) | Night check: about 40% of significant MESH falls at night against 30% of reports, and the Fort Bend hail fell at 07:30–08:30 UTC; the conversion is fitted on night pairs as a sensitivity (report 7 §13) |
| R6 (tested 2026-12-15, Yuri agreed) | MYRORSS MESH = Witt formula, tested against GridRad-Severe SHI on 145 days of 2010-2011: exponent bracket 0.376-0.819 holds Witt's 0.5, not MESH75's 0.206 (report `8r6-myrorss-witt.md`); the era map stays as it is |
| CA-a..CA-f, M-a..M-f (2026-12-16, Yuri) | Agreed as proposed in `docs/plan-components-measures.md`; CA started the same day |
| S-a..S-e (2026-12-16, Yuri) | Agreed as proposed in `docs/plan-statewide.md` (statewide v1: northern conversion and bands kept, bands added south of 31 N, tropical cyclones out, no new lightning pull, Risk tab on v0 until report 13); Stage S started |
| R13-a..R13-c (2026-12-16, Yuri) | Agreed as proposed: v1 run once with the night conversion on every event (lower bound); the realistic case reported as (1 − f) × day + f × night, f the night share of swaths ≥ 19 mm measured in the MRMS years with daytime files (Wendt & Jirak ~40% the comparison); a sensitivity section in report 13 (statewide, north, rest; v1, composite, measures' avoided loss); the main case keeps the daytime conversion (R-e) |
| R13 (2026-12-18, Yuri) | Report 13 §8 (night conversion sensitivity) reviewed and accepted as it stands; the main case keeps the daytime conversion; plan v2 complete |
| S (2026-12-16, Yuri) | Report 13 reviewed and accepted as it stands (four southern bands W, S1, S2, S3; no southern conversion case); the Risk tab moves to v1 with v0 as the comparison (S-e, step S.5) |
| M (2026-12-16, Yuri) | Report 12 reviewed and accepted as it stands; CA and M go to main |
| CA-g (2026-12-16, Yuri) | After report 11: a year's damage is capped at each component's value (the module cap), Stage R's plant cap stays the check |
| V-a, V-b, V-c (2026-12-15, Yuri) | Agreed as proposed in report 10 §9: v1 (hail first, NWS trigger) is the main hail curve in the study area, v0 the comparison; the 4.0 mm factor stays [P]; "stow faces away from the wind" is a v1 case and becomes a measure in M |

## Decisions for Yuri

Answers the review suggests are marked "proposed". Items from the review page (`plan-wind-radar-components.md`)
are listed with their original letter.

**Radar**
- R-a (old A1–A3): conversion as quantiles fitted in populated cells; MYRORSS used for the swath library,
  not for frequency; radar as a fourth basis beside the three report-based ones. **Proposed: yes to all.**
- R-b: transposed swaths in place of 25 km pooling. **Proposed: yes** (with R10 validation, since no
  published method exists).
- R-c: downloads. After S0 (report 7a): **Proposed: stream and cut MYRORSS (~24 GB over the network, megabytes
  on disk) and MRMS; GridRad-Severe overlap years one tar at a time (≤4.15 GB each); no 2012–2017 fill, since
  the hourly GridRad MESH is not hosted.**
- R-d: lightning confirmation. After S0: GOES GLM is ~1.6 GB a day full-disk and NLDN is not open.
  **Proposed: skip, and say so in the data card.**
- R-e: daytime-only pairs (Kopp) although ~40% of significant hail in MESH falls at night (Wendt & Jirak).
  **Proposed: daytime only for calibration pairs; all hours for the hazard.**
- R-f (your R4, R5): environmental filter as a weight; GridRad for 2012–2017 if hosted. **Proposed: yes,
  as you wrote.**
- R-g: MRMS as a candidate CRC source in `local/upstream-review.md`. **Proposed: later, after R.**

**Wind and tornado**
- W-a: 3-second gust at 10 m, open terrain. **Proposed: yes** (the review supports it).
- T-a (old W2): tornado years. **Proposed: 2007 onward (EF era) for the fit, 1995–2006 as a sensitivity**
  (widths are not comparable across 2007). The box has 719 EF-era tracks but only 30 at EF3–EF4: pool a wider
  North Texas region for those ratings [P].
- J-a (old W3): build the stow conflict now. **Proposed: yes, after R and W**, with the VDE hail-first rule
  and the 67 mph check; tracker curves stay [P].

**Hail damage**
- V-a: move to `pv_plant_hail_v1` (inelastic correction, impact angle, three-factor `p_stow`), keeping v0 for
  comparison. **Proposed: yes.**

**Research**
- Send run 4 (questions 15–18) and, optionally, a short follow-up on questions 6 and 8.
