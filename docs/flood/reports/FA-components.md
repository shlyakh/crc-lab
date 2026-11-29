# FA. Component prototype: one substation as three components

Date: 2026-11-28 · branch `flood/fa` (from `flood/f7` at 1d609ee; follow-up on b715235 after Yuri's
decisions of 2026-11-28) · requirements FA1–FA5 (§15), change CH-11, demo plan DP6 · record
`site/flood/tests/records/fa.json` · figures `docs/flood/figures/fa/` · proposal note
`docs/flood/composite-assets-proposal.md` · time box 5 h (CH-11), kept for the first part.

Every figure that uses the catalogue rests on **N = 150 catalogue storms** (one per synthetic year,
M = 1,000 years) and says so. Money is 2026 USD (V-2). Tags: **[S]** source, **[I]** computed here,
**[P]** placeholder or our choice. **The component curves are placeholders [P]. The component value
shares come from MISO's MTEP24 unit costs and an assumed equipment list: an assumption, MISO
Midcontinent unit costs, not a New York provider [P]**; equal thirds are shown beside them. Every
figure and table below says so. No measure cost is assumed; 3.1% is labelled "not a FEMA rate", 7% is
FEMA's rate since 2025-04-08 **[S]** (`fema-bca`).

## Decisions (Yuri, 2026-11-28)

1. **Accepted: FA-R1 ("shared") is the main rule**: every component carries the site's single curve.
   FA-R2 stays a sensitivity.
2. **Accepted: value shares from MISO's MTEP24 unit costs instead of equal thirds, labelled
   everywhere as an assumption** because MISO is a Midcontinent system operator, not a New York
   provider (Con Edison area substations differ). Equal thirds stay as a sensitivity. Built below.
3. **Noted: the proposal note** (`composite-assets-proposal.md`) goes into the issues round for
   review; the coordinator handles that page.

## What was built

- `src/flood_lab/risk/components.py` — the three components (control house, switchgear, transformers)
  with height, value share and tags; two share sets (`SHARE_SETS`: `miso` main, `equal` sensitivity);
  two rules that give each component its own curve from the site's single curve; a one-component
  raise; `collapsed` (the value-weighted sum as one table). numpy-free apart from `collapsed`.
- `src/flood_lab/risk/component_shares.py` (new, 2026-11-28) — the MISO-based shares: unit costs and
  quantities copied from the guide row by row, the assumed equipment list, the mapping to components,
  the pro-rata rule, a one-at-a-time sweep, the shares over installed MVA, and a rebuild of the
  guide's Table 4.2-2 as a check on the reading.
- `src/flood_lab/risk/fa_run.py` (`python -m flood_lab.risk.fa_run`, about 1.5 s) — each component is
  one exposure of a CRC event-loss table (value = share × the site's mid value, impact = its own
  `Impact.tabulated`), read at the site's lead depth in every catalogue run (the F6 depth and dry
  rule); CRC evaluates each component; the extension sums the components of a year; CRC gives every
  mean. Both share sets, both rules, four families. Writes `site/flood/data/fa/` (`components.csv`,
  `shares.json`, `results.csv`, `annual.csv`, `metrics.json`).
- `src/flood_lab/checks/fa_components.py` — five figures and the record (seven checks).
- `tests/flood/test_fa_components.py` — 58 cases (rules, the composite table through CRC on a made-up
  catalogue for both share sets with a hand-worked FA-R2 case, one-component raise = share × site
  raise, the collapsed table against CRC, reconciliation of the committed outputs with F6 and F7;
  new: every unit-cost and quantity row of `component_shares` appears verbatim in the facts passage,
  the unit-cost sums and the main shares by hand, how the shares move, the Table 4.2-2 rebuild, the
  Hazus 2.1 quotes).
- `docs/algorithms.md` entries 24 (now with the share rule) and 25.
- Facts (FS6), all verbatim with pages, data cards regenerated:
  - `substation-cost-sources.toml`: five new facts read today from the cached MTEP24 guide
    (`f1/cost/miso-mtep24-guide-20240501.pdf`, pdftotext -layout): `miso_mtep24_yard_unit_costs`
    (Tables 2.3-2 to 2.3-6, PDF pp. 24–26), `miso_mtep24_power_transformer` (Table 2.3-7, p. 26),
    `miso_mtep24_control_unit_costs` (Tables 2.3-9 to 2.3-13, pp. 28–29),
    `miso_mtep24_substation_quantities` (Tables 3.2-4 and 3.2-5, pp. 37–38),
    `miso_mtep24_common_costs` (site work, access road, deadend, overhead percentages, contingency,
    AFUDC; pp. 6, 7, 11, 23). No new file.
  - `hazus-flood-functions.toml`: two new facts from the **Hazus-MH 2.1 Flood Technical Manual**,
    which a second reader found and which I read at the original (file
    `hazus-flood-functions/fema_hazus_flood-model_technical-manual_2.1.pdf`, sha256 4767…e669, now in
    the cache and listed): `hazus21_table_7_9_substations` (Table 7.9, printed p. 7-20, PDF p. 360) and
    `hazus21_electric_power_deferred` (§7.2.4, p. 7-10). The Nirandjan fact `section_3_1_1` now points
    to it. The source's `level` stays "facts": no second-reader record was written (FS4's record format
    is the second reader's to write).

## The components (FA1)

| Component | Height above ground | Tag | Share, MISO-based (main) | Value (mid, [P]) | Share, equal thirds (sensitivity) |
| --- | --- | --- | --- | --- | --- |
| Control house | 0 m | [P] (Hazus-MH 2.1 Table 7.9: "Control room damaged starting at 0 feet" [S]; read as a floor at grade) | 0.373 [P] | $23.26 M | 1/3 ($20.79 M) |
| Switchgear | 0.9144 m (3 ft) | [S] Hazus-MH 2.1 Table 7.9 footnote 2, read at the original; Nirandjan 2024 §3.1.1 print 0.91 m | 0.376 [P] | $23.43 M | 1/3 ($20.79 M) |
| Transformers | 0 m | [P] (no source; Hazus 7 gives 0 ft equipment height for whole substation classes) | 0.251 [P] | $15.68 M | 1/3 ($20.79 M) |

Site: **Hudson Avenue, S-383102724, 138 kV**, mid value $62.38 M **[P]** (FD4). Deepest catalogue depth at
the site 0.504 m; wet (0.05 m or more) in 3.3% of synthetic years.

**Curves, two stated rules** (neither fitted to the single-curve result):

- **FA-R1, shared curve (main, accepted).** Every component carries the site's single curve of its
  family (FR2, C-5), on depth above ground, unchanged. The single curve already describes a substation
  with its switchgear at 3 ft (FEMA's assumption), so the heights are not applied a second time.
- **FA-R2, Hazus Eq. 9-1 (sensitivity).** Each component reads the single curve at depth minus its
  height, as Hazus reads a utility component's damage (Flood TM Eq. 9-1, for the utility components
  Hazus analyses; it does not analyse substations) **[S]** for the rule, applied by analogy **[P]**.

**The Hazus-MH 2.1 table, read at the original.** Table 7.9 is a **whole-substation** curve (ESSL,
ESSM, ESSH alike: 0, 2, 4, 6, 7, 8, 9, 10, 12, 14, 15% at 0 to 10 ft; functionality threshold 4 ft)
with its own comment on components: "Control room damaged starting at 0 feet, and maximized at 7'
depth. Additional damage to cabling and incidental damage to transformers and switchgear." Footnote 2:
"Assumes electrical switch gear is located 3-feet above grade." It gives no curve per component and no
value share. Its values differ from the families used here [I]: Nirandjan F2 equals it within 0.0004
at 0 to 9 ft but gives 0.16 at 10 ft where Hazus 2.1 gives 15%; the Williams and Bor curves lie 0.34 to
0.62 above it somewhere on 0–10 ft. §7.2.4 says electric power was deferred from Hazus's estimates, so
the table was tabulated but not used. It is **not** added as a curve family: that would change FR2's
families, a decision for Yuri.

## Value shares from MISO MTEP24 unit costs (decision 2)

**Assumption: MISO Midcontinent unit costs, not a New York provider.** The guide prices outdoor
transmission substations on greenfield sites in the Midcontinent; Con Edison's area substations are
largely indoor, with 27 kV or 13 kV low sides, on urban sites.

**Assumed equipment list for a 138 kV area substation like Hudson Avenue (every item [P]):**

| Item | Assumption | Basis |
| --- | --- | --- |
| 138 kV positions | 6 (read as 2 line + 4 transformer positions) | MISO's own new-substation template, Table 3.2-5 |
| Bus arrangement | breaker-and-a-half | MISO's assumption for the AC substation of a converter station (§2.4); Con Edison's Eastern Queens is a double ring, so ring is in the sweep |
| Switchyard counts (from the template, 138 kV, breaker-and-a-half) | 9 breakers, 18 disconnect switches, 8 voltage-transformer sets, 16 bus supports, 6 deadends | Table 3.2-5 [S] |
| Control house counts | 1 control enclosure (~500 sq ft), 11 relay panels, 300 ft cable trench, 4,500 ft conduit, 60,000 ft control cable | Table 3.2-5 [S] |
| Current transformers | none (the template lists none) | Table 3.2-5 |
| Power transformers | 4 × 93 MVA = 372 MVA | Con Edison's Idlewild area substation ("four 93 MVA, 138 kV/27 kV transformers", fact `cost_coned_idlewild_2023`), by analogy |
| Transformer unit cost | $5,050/MVA, the 138 kV to 69 kV entry of Table 2.3-7 | **not in the guide** for 138/27 kV (lowest low side 69 kV): a labelled stand-in |
| 27 kV feeder switchgear | left out of the main case | **not in the guide** (lowest class 69 kV); sensitivity: 17 or 50 feeders (Idlewild: 17 new of 50 positions), each 1 breaker + 2 switches + 1 relay panel at the 69 kV column, a stand-in |

**Mapping.** Control house: control enclosure (material and installation, battery and charger,
communication, station service, foundation; $752,237 at 138 kV), relay panels ($104,183 each), control
cable, conduit, cable trench. Switchgear: breakers ($92,542 each), disconnect switches ($52,490), bus
supports ($37,514), voltage-transformer sets ($53,705), each with its own foundation as the guide
prices it. Transformers: $/MVA × MVA (foundation and installation included).

**Direct costs** (the guide's dollars): control house $2.787 M, switchgear $2.808 M, transformers
$1.879 M. **Shares: control house 0.373, switchgear 0.376, transformers 0.251.**

**Allocated pro rata** to the direct costs: site work ($403,539 per acre), access road ($593,636 per
mile), deadend structures ($201,820 each, Table 2.2-1), land (no New York entry in Table 2.1), project
management 5.5%, A&G 1.5%, engineering etc. 3%, contingency 30%, AFUDC 7.5%. A pro-rata allocation
leaves the shares equal to the ratios of direct costs, so none of these moves them.

**Price year.** The guide states one dollar basis for all its data and one escalation rate (5%; the
two sentences disagree on whether the result is 2023 or 2024 dollars, fact `cost_miso_mtep24_substation`).
Shares are ratios of costs from that one guide, so **the year cancels exactly**; the shares are then
applied to the site's 2026 value. What does not cancel, and is not in the guide: whether transformers
and other equipment have changed price at different rates since (the MTEP26 guide escalates "most cost
categories" at 4%; its workbook was not opened).

**Check on the reading.** Rebuilding Table 4.2-2 at 138 kV from the unit costs and the template counts
(plus site work, access road, deadends, overheads, contingency and AFUDC; no land) gives 91% to 97% of
the printed totals (6 positions, breaker-and-a-half: $13.30 M against $14.2 M). The rebuild stays below
the printed figure in all six templates; the rest is not explained by the passages read.

**Sweep, one change at a time from the main list** (`fa_shares.png`, `shares.json`):

| Case | Control house | Switchgear | Transformers |
| --- | --- | --- | --- |
| **main** (6 positions, breaker-and-a-half, 4 × 93 MVA) | 0.373 | 0.376 | 0.251 |
| 4 positions, ring / breaker-and-a-half / double-breaker | 0.371 / 0.358 / 0.353 | 0.274 / 0.334 / 0.370 | 0.354 / 0.309 / 0.278 |
| 6 positions, ring / double-breaker | 0.387 / 0.363 | 0.318 / 0.416 | 0.294 / 0.220 |
| 2 / 3 / 5 transformers of 93 MVA | 0.427 / 0.398 / 0.351 | 0.430 / 0.401 / 0.353 | 0.144 / 0.201 / 0.296 |
| 45 / 65 / 120 / 150 MVA each (4 units) | 0.429 / 0.403 / 0.348 / 0.323 | 0.432 / 0.406 / 0.350 / 0.326 | 0.140 / 0.190 / 0.302 / 0.351 |
| 17 / 50 low-side feeders (69 kV stand-in) | 0.353 / 0.338 | 0.477 / 0.558 | 0.169 / 0.104 |

Over the sweep: control house 0.32–0.43, switchgear 0.27–0.56, transformers 0.10–0.35. The largest
mover is the low-side switchgear the guide does not price; the installed MVA comes next.

## Main figures

**Recombination (FA3)**, EAL of the site, mid value [P]:

| Family | Single curve (F6) | FA-R1, MISO-based or equal thirds | FA-R2, MISO-based | FA-R2, equal thirds |
| --- | --- | --- | --- | --- |
| Nirandjan F2 (Hazus-type) | $23.0k | $23.0k (largest difference per year ≤ 1.9e-16 relative) | $14.4k (× 0.624) | $15.4k (× 2/3) |
| Williams max (role tier) | $234.4k | $234.4k (≤ 2.1e-16) | $146.3k | $156.3k |
| Williams min | $100.4k | $100.4k (≤ 2.1e-16) | $62.7k | $66.9k |
| Bor 2026 | $10.4k | $10.4k (≤ 2.1e-16) | $6.5k | $6.9k |

FA-R1 reproduces F6 exactly with either share set, as it must: one curve, shares summing to 1. FA-R2
does not recombine: the whole is **1 − switchgear share of the single curve in every family** (0.624
with the MISO-based shares, 2/3 with equal thirds), because no catalogue storm reaches 0.9144 m at the
site, so the switchgear is dry in every year. The cause is the rule, not the route.

**A measure on one component (FA4)**, avoided EAL and break-even cost (BCR = 1), Nirandjan F2, mid value
[P], raise heights [P]; brackets: range over the four families. **Shares: MISO-based (assumption: MISO
Midcontinent unit costs, not a New York provider)**; equal thirds in the last column:

| Rule | Measure | Avoided EAL | Break-even 7%, 30 y [P] | 7%, life 15–50 y [P] | 3.1% (not a FEMA rate), 30 y | Equal thirds: avoided EAL / break-even 7%, 30 y |
| --- | --- | --- | --- | --- | --- | --- |
| FA-R1 | raise whole site 0.3 m | $18.8k ($10.3k–$191.5k) | $233.6k ($127.4k–$2.38 M) | $171.4k–$259.8k | $364.2k | same |
| FA-R1 | raise control house 0.3 m | $7.0k ($3.8k–$71.4k) | $87.1k ($47.5k–$886.0k) | $63.9k–$96.9k | $135.8k | $6.3k / $77.9k |
| FA-R1 | raise switchgear 0.3 m | $7.1k ($3.9k–$71.9k) | $87.8k ($47.9k–$892.6k) | $64.4k–$97.6k | $136.8k | $6.3k / $77.9k |
| FA-R1 | raise transformers 0.3 m | $4.7k ($2.6k–$48.1k) | $58.7k ($32.0k–$597.3k) | $43.1k–$65.3k | $91.6k | $6.3k / $77.9k |
| FA-R1 | raise whole site 0.9 m | $23.0k ($10.4k–$234.4k) | $285.9k ($128.5k–$2.91 M) | $209.8k–$318.0k | $445.8k | same |
| FA-R1 | raise control house 0.9 m | $8.6k ($3.9k–$87.4k) | $106.6k ($47.9k–$1.08 M) | $78.3k–$118.6k | $166.2k | $7.7k / $95.3k |
| FA-R1 | raise switchgear 0.9 m | $8.7k ($3.9k–$88.1k) | $107.4k ($48.3k–$1.09 M) | $78.8k–$119.5k | $167.5k | $7.7k / $95.3k |
| FA-R1 | raise transformers 0.9 m | $5.8k ($2.6k–$58.9k) | $71.9k ($32.3k–$731.2k) | $52.8k–$79.9k | $112.1k | $7.7k / $95.3k |
| FA-R2 | raise whole site 0.3 m | $11.8k ($6.4k–$119.5k) | $145.8k ($79.5k–$1.48 M) | $107.0k–$162.2k | $227.4k | $12.5k / $155.7k |
| FA-R2 | raise control house 0.3 m | $7.0k ($3.8k–$71.4k) | $87.1k ($47.5k–$886.0k) | $63.9k–$96.9k | $135.8k | $6.3k / $77.9k |
| FA-R2 | raise transformers 0.3 m | $4.7k ($2.6k–$48.1k) | $58.7k ($32.0k–$597.3k) | $43.1k–$65.3k | $91.6k | $6.3k / $77.9k |
| FA-R2 | raise switchgear 0.3 or 0.9 m | $0 | $0 | $0 | $0 | $0 / $0 |
| FA-R2 | raise whole site 0.9 m | $14.4k ($6.5k–$146.3k) | $178.5k ($80.2k–$1.82 M) | $131.0k–$198.5k | $278.3k | $15.4k / $190.6k |
| FA-R2 | raise control house 0.9 m | $8.6k ($3.9k–$87.4k) | $106.6k ($47.9k–$1.08 M) | $78.3k–$118.6k | $166.2k | $7.7k / $95.3k |
| FA-R2 | raise transformers 0.9 m | $5.8k ($2.6k–$58.9k) | $71.9k ($32.3k–$731.2k) | $52.8k–$79.9k | $112.1k | $7.7k / $95.3k |

Raising the whole site under FA-R1 reproduces F7's FM1 for Hudson Avenue in all eight cases (two
heights, four families; within the 12 digits of F7's CSV); it does not depend on the shares.

**What changed with the MISO-based shares.** Only the one-component rows and FA-R2 move. Under FA-R1
raising the switchgear now avoids 0.376 of the whole-site raise (was 1/3: +13%), the control house
0.373 (+12%), the transformers 0.251 (−25%); at 0.3 m and 7% the break-even of a switchgear raise is
$87.8k (was $77.9k) and of a transformer raise $58.7k. Under FA-R2 the whole site loses its larger
switchgear share: raising the whole site 0.3 m avoids $11.8k (was $12.5k).

**What it says.** Under FA-R1 a one-component raise avoids exactly its value share of what the same
raise of the whole site avoids; `fa_share_sweep.png` shows the break-even over the share from 0 to 1,
with the three MISO-based shares and 1/3 marked, so the reading does not rest on one share. Under FA-R2
raising the switchgear avoids nothing — by FEMA's assumption it already stands above every catalogue
depth. With one depth for the site and no sourced component curves, the prototype shows the route
through CRC and how a component measure would be reported; it adds no new physics. That is the main
finding for DP6.

## Figures (gallery card "FA")

`fa_curves.png` (each component's curve by family and rule, with the single curve and the deepest
catalogue depth), `fa_recombination.png` (whole-asset against single-curve damage ratio in each of the
26 wet runs, four families, both rules, MISO-based shares), `fa_measures.png` (avoided EAL and
break-even of every measure, both rules, range over families, equal thirds marked x), `fa_share_sweep.png`
(break-even of a one-component raise over its value share, 7% and 3.1% labelled "not a FEMA rate", the
MISO-based shares and 1/3 marked), `fa_shares.png` (new: the share sweep as stacked bars, and the shares
over installed MVA for MISO's six templates; a cost model, no storm). Every figure carries the storm
count or says it uses none, and the line "PLACEHOLDER [P]: component curves. ASSUMPTION [P]: value
shares from MISO MTEP24 unit costs (MISO Midcontinent unit costs, not a New York provider); equal thirds
as sensitivity". All were looked at.

## Pass rule, item by item

| Item | Result |
| --- | --- |
| Three components, each with a height, a share and its own CRC impact (FA1) | **pass**: shares sum to 1 in both sets; one `Impact.tabulated` per component in every table |
| Whole-asset loss = value-weighted sum of component losses from CRC (FA2) | **pass**: CRC's mean of the site total equals the sum of CRC's component means, 16 cases, ≤ 1e-12 relative |
| FA3, FA-R1: components reproduce the single-curve result of F6 per synthetic year | **pass**, both share sets: largest relative difference 2.1e-16, tolerance 1e-12 (proposed) |
| FA3, FA-R2: the difference and its cause | **pass**: ratio 0.6243 (MISO-based) and 0.6667 (equal) in all four families = 1 − switchgear share, explained by the deepest depth 0.504 m < 0.9144 m |
| Raising all three components equals F7's FM1 for the site (FA4) | **pass**: 8 cases within 1e-10 relative |
| No one-component measure avoids more than raising the whole site | **pass**: 0 cases above |
| The MISO-based shares used are the ones derived from the unit costs | **pass**: derived = `shares.json` = used, 1e-12 |
| (tests) every unit cost and count quoted verbatim in the facts; shares by hand; collapsed table = the composite through CRC; FA-R2 by hand; one-component raise = share × site raise | **pass**, 58 cases |

Record verdict: **passed**.

## What is placeholder or assumption

The value shares (MISO-based: assumption; equal thirds: sensitivity), and under them the equipment list
(positions, arrangement, transformer count and MVA), the 138-to-69 kV $/MVA standing in for 138/27 kV,
the omitted 27 kV feeder switchgear, the pro-rata allocation; the component curves (both rules); the
control house and transformer heights (0 m); FA-R2's use of Hazus Eq. 9-1 for a substation; the site's
replacement value (FD4); the raise heights (0.3, 0.9 m, as F7); the FM1 life (30 y, 15–50 y); the 3.1%
sensitivity; the recombination tolerance. The switchgear height 3 ft (0.9144 m) is **[S]**, read in the
Hazus-MH 2.1 manual itself (Table 7.9 footnote 2); the control-room onset at 0 ft is **[S]** from the same
table.

## Not built

Nothing of FA1–FA5 was cut. Not attempted: a New York unit-cost source for the shares (none was found in
F1: fact `cost_pjm_spp_nyiso_not_found`); unit costs for indoor gas-insulated or 27 kV metal-clad gear
(not in the guide); the MTEP26 workbook; a curve family from Hazus-MH 2.1 Table 7.9 (a change to FR2,
for Yuri); FP10 (single-asset re-run path) is outside FA; no page view of FA.

## Open questions for Yuri

1. **Demo wording (DP6).** "Raising one component avoids its share of what raising the site avoids, by
   construction (switchgear about 38%, transformers about 25% with MISO-based shares); component curves
   from a source are the missing piece" — is that the line?
2. **Hazus-MH 2.1 Table 7.9** as a curve family (whole substation, 15% at 10 ft), or only as the source
   of the switchgear height and the control-room onset, as now?
3. **Low-side switchgear.** The main shares leave out the 27 kV feeder switchgear (not priced by the
   guide). Keep it out, or carry the 17-feeder stand-in (switchgear 0.48) as a second sensitivity?

## Changes assessed

No rule of `loss-rules.md` or the requirements is changed; no changes.md row is proposed. FA-R1, FA-R2
and the shares are prototype rules recorded in `components.py`, `component_shares.py`, algorithms.md
24–25 and the record. The switchgear height moves from 0.91 m to 0.9144 m (the same 3 ft, unrounded);
no FA result moves by it (no catalogue depth reaches either).

## Recipe lines (for the justfile; not edited here)

```
# Flood lab FA: component prototype, Hudson Avenue as three components (writes site/flood/data/fa/)
flood-fa:
    uv run --extra flood python -m flood_lab.risk.fa_run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.fa_components
    uv run python -m flood_lab.gallery
```

## Models and run time

First part (2026-11-28): design, code, figures and report by Opus 5.5 in one agent session; one
sub-agent (Sonnet, web fetch) read section 3.1.1 of the Nirandjan et al. 2024 article (59.5k tokens).
Follow-up (2026-11-28, decisions 1–3 and the Hazus 2.1 manual): Opus 5.5 in one agent session, no
sub-agent; the Hazus-MH 2.1 manual was found by a second reader under the coordinator, and its passages
were checked here against the file. Session tokens are not visible to the agent. `fa_run` about 1.5 s,
`fa_components` about 12 s.
