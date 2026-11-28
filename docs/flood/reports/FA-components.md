# FA. Component prototype: one substation as three components

Date: 2026-11-28 · branch `flood/fa` (from `flood/f7` at 1d609ee) · requirements FA1–FA5 (§15), change
CH-11, demo plan DP6 · record `site/flood/tests/records/fa.json` · figures `docs/flood/figures/fa/` ·
proposal note `docs/flood/composite-assets-proposal.md` · time box 5 h (CH-11), kept.

Every figure rests on **N = 150 catalogue storms** (one per synthetic year, M = 1,000 years) and says
so. Money is 2026 USD (V-2). Tags: **[S]** source, **[I]** computed here, **[P]** placeholder or our
choice. **The component value shares and the component curves are placeholders [P]**, and every figure
and table below says so. No measure cost is assumed; 3.1% is labelled "not a FEMA rate", 7% is FEMA's
rate since 2025-04-08 **[S]** (`fema-bca`).

## What was built

- `src/flood_lab/risk/components.py` — the three components (control house, switchgear, transformers)
  with height, value share and tags; two rules that give each component its own curve from the site's
  single curve; a one-component raise; `collapsed` (the value-weighted sum as one table). numpy only.
- `src/flood_lab/risk/fa_run.py` (`python -m flood_lab.risk.fa_run`, about 1 s) — each component is one
  exposure of a CRC event-loss table (value = share × the site's mid value, impact = its own
  `Impact.tabulated`), read at the site's lead depth in every catalogue run (the F6 depth and dry rule);
  CRC evaluates each component; the extension sums the components of a year; CRC gives every mean.
  Writes `site/flood/data/fa/` (`components.csv`, `results.csv`, `annual.csv`, `metrics.json`; 92 kB).
- `src/flood_lab/checks/fa_components.py` — four figures and the record.
- `tests/flood/test_fa_components.py` — 43 cases (rules, the composite table through CRC on a made-up
  catalogue with a hand-worked FA-R2 case, one-component raise = share × site raise, the collapsed table
  against CRC on every family and rule, reconciliation of the committed outputs with F6 and F7).
- `docs/algorithms.md` entries 24 and 25; `docs/flood/composite-assets-proposal.md` (FA5).
- Facts (FS6): a new fact `section_3_1_1` in `src/flood_lab/facts/substation-curves-nirandjan.toml` (the
  paper's statement, read today, that FEMA 2013 built the substation curve with switchgear at 0.91 m and
  control-room damage from the onset of flooding); the data card is regenerated. No new source, no new
  file in the cache.

## The components (FA1)

| Component | Height above ground | Tag | Share of value | Value (mid, [P]) |
| --- | --- | --- | --- | --- |
| Control house | 0 m | [P] (FEMA 2013 via Nirandjan 2024 §3.1.1: control-room damage starts at flood onset [S]; read as a floor at grade) | 1/3 [P] | $20.79 M |
| Switchgear | 0.91 m | [S] FEMA 2013 via Nirandjan 2024 §3.1.1 (Hazus manual not read; no second reader) | 1/3 [P] | $20.79 M |
| Transformers | 0 m | [P] (no source; Hazus 7 gives 0 ft equipment height for whole substation classes) | 1/3 [P] | $20.79 M |

Site: **Hudson Avenue, S-383102724, 138 kV**, mid value $62.38 M **[P]** (FD4). Deepest catalogue depth at
the site 0.504 m; wet (0.05 m or more) in 3.3% of synthetic years.

**Curves, two stated rules** (neither fitted to the single-curve result):

- **FA-R1, shared curve (main).** Every component carries the site's single curve of its family (FR2,
  C-5), on depth above ground, unchanged. The single curve already describes a substation with its
  switchgear at 0.91 m (FEMA's assumption), so the heights are not applied a second time.
- **FA-R2, Hazus Eq. 9-1 (sensitivity).** Each component reads the single curve at depth minus its
  height, as Hazus reads a utility component's damage (Flood TM Eq. 9-1, for the utility components
  Hazus analyses; it does not analyse substations) **[S]** for the rule, applied by analogy **[P]**.

## Main figures

**Recombination (FA3)**, EAL of the site, mid value [P]:

| Family | Single curve (F6) | Components, FA-R1 | Components, FA-R2 |
| --- | --- | --- | --- |
| Nirandjan F2 (Hazus-type) | $23.0k | $23.0k (largest difference per year 1.9e-16 relative) | $15.4k (×2/3) |
| Williams max (role tier) | $234.4k | $234.4k (2.1e-16) | $156.3k (×2/3) |
| Williams min | $100.4k | $100.4k (1.6e-16) | $66.9k (×2/3) |
| Bor 2026 | $10.4k | $10.4k (2.1e-16) | $6.9k (×2/3) |

FA-R1 reproduces F6 exactly, as it must: one curve, shares summing to 1. FA-R2 does not recombine: the
whole is **2/3 of the single curve in every family**, because no catalogue storm reaches 0.91 m at the
site, so the switchgear third is dry in every year. The cause is the rule, not the route: the single
curve damages from 0 m with the switchgear already at 0.91 m, and FA-R2 counts that height again.

**A measure on one component (FA4)**, avoided EAL and break-even cost (BCR = 1), Nirandjan F2, mid value
[P], raise heights [P]; brackets: range over the four families:

| Rule | Measure | Avoided EAL | Break-even 7%, 30 y [P] | 7%, life 15–50 y [P] | 3.1% (not a FEMA rate), 30 y |
| --- | --- | --- | --- | --- | --- |
| FA-R1 | raise whole site 0.3 m | $18.8k ($10.3k–$191.5k) | $233.6k ($127.4k–$2.38 M) | $171.4k–$259.8k | $364.2k |
| FA-R1 | raise one component 0.3 m (any) | $6.3k ($3.4k–$63.8k) | $77.9k ($42.5k–$792.0k) | $57.1k–$86.6k | $121.4k |
| FA-R1 | raise whole site 0.9 m | $23.0k ($10.4k–$234.4k) | $285.9k ($128.5k–$2.91 M) | $209.8k–$318.0k | $445.8k |
| FA-R1 | raise one component 0.9 m (any) | $7.7k ($3.5k–$78.1k) | $95.3k ($42.8k–$969.5k) | $69.9k–$106.0k | $148.6k |
| FA-R2 | raise whole site 0.3 m | $12.5k ($6.8k–$127.6k) | $155.7k ($84.9k–$1.58 M) | $114.3k–$173.2k | $242.8k |
| FA-R2 | raise control house or transformers 0.3 m | $6.3k ($3.4k–$63.8k) | $77.9k ($42.5k–$792.0k) | $57.1k–$86.6k | $121.4k |
| FA-R2 | raise switchgear 0.3 or 0.9 m | $0 | $0 | $0 | $0 |
| FA-R2 | raise whole site 0.9 m | $15.4k ($6.9k–$156.3k) | $190.6k ($85.7k–$1.94 M) | $139.9k–$212.0k | $297.2k |
| FA-R2 | raise control house or transformers 0.9 m | $7.7k ($3.5k–$78.1k) | $95.3k ($42.8k–$969.5k) | $69.9k–$106.0k | $148.6k |

Raising the whole site under FA-R1 reproduces F7's FM1 for Hudson Avenue in all eight cases (two
heights, four families; within the 12 digits of F7's CSV).

**What it says.** Under FA-R1 a one-component raise avoids exactly its value share (1/3 [P]) of what
the same raise of the whole site avoids; `fa_share_sweep.png` shows the break-even over the share from 0
to 1, so the reading does not rest on 1/3. Under FA-R2 raising the switchgear avoids nothing — by
FEMA's assumption it already stands above every catalogue depth — and raising the control house or the
transformers avoids half of what raising the whole site does. With one depth for the site and no sourced
component curves, the prototype shows the route through CRC and how a component measure would be
reported; it adds no new physics. That is the main finding for DP6.

## Figures (gallery card "FA")

`fa_curves.png` (each component's curve by family and rule, with the single curve and the deepest
catalogue depth), `fa_recombination.png` (whole-asset against single-curve damage ratio in each of the
26 wet runs, four families, both rules), `fa_measures.png` (avoided EAL and break-even of every
measure, both rules, range over families), `fa_share_sweep.png` (break-even of a one-component raise
over its value share, 7% and 3.1% labelled "not a FEMA rate"). Every figure carries the storm count and
the line "PLACEHOLDER [P]: component value shares (1/3 each) and component curves". All were looked at.

## Pass rule, item by item

| Item | Result |
| --- | --- |
| Three components, each with a height, a share and its own CRC impact (FA1) | **pass**: shares sum to 1; one `Impact.tabulated` per component in every table |
| Whole-asset loss = value-weighted sum of component losses from CRC (FA2) | **pass**: CRC's mean of the site total equals the sum of CRC's component means, 8 cases, ≤ 1e-12 relative |
| FA3, FA-R1: components reproduce the single-curve result of F6 per synthetic year | **pass**: largest relative difference 2.1e-16, tolerance 1e-12 (proposed) |
| FA3, FA-R2: the difference and its cause | **pass**: ratio 0.6667 in all four families = 1 − switchgear share, explained by the deepest depth 0.504 m < 0.91 m |
| Raising all three components equals F7's FM1 for the site (FA4) | **pass**: 8 cases within 1e-10 relative |
| No one-component measure avoids more than raising the whole site | **pass**: 0 cases above |
| (tests) collapsed table = the composite through CRC; FA-R2 by hand; one-component raise = share × site raise | **pass**, 43 cases |

Record verdict: **passed**.

## What is placeholder

The value shares (1/3 each); the component curves (both rules); the control house and transformer
heights (0 m); FA-R1 as the main rule; FA-R2's use of Hazus Eq. 9-1 for a substation; the site's
replacement value (FD4); the raise heights (0.3, 0.9 m, as F7); the FM1 life (30 y, 15–50 y); the 3.1%
sensitivity; the recombination tolerance. The switchgear height 0.91 m is **[S]** as FEMA's assumption
reported by Nirandjan et al. 2024 (fact confirmed today); the FEMA 2013 manual itself and a second reader
(FS4) are still to do.

## Not built

Nothing of FA1–FA5 was cut. Not attempted, by the time box: a search for sourced component curves or
value shares beyond what is cached (the MISO cost guide's unit costs per item might give shares for a
transmission substation, but would need the station's equipment counts and MVA, which F1 does not
have); FP10 (single-asset re-run path) is outside FA; no page view of FA.

## Open questions for Yuri

1. **Main rule.** FA-R1 (shared curve; recombines by construction) or FA-R2 (depth minus height;
   switchgear dry in every catalogue storm)? Neither is sourced as a substation method.
2. **Shares.** Equal thirds, or should the MISO MTEP24 unit costs (control enclosure, breakers and
   switches, power transformer $/MVA, already in the `substation-cost-sources` facts) be used to derive
   shares — which needs an assumed equipment list for an area substation?
3. **Demo wording (DP6).** "Raising one component of three avoids one third of what raising the site
   avoids, by construction; component curves from a source are the missing piece" — is that the line?
4. **Second reader** of the switchgear height (FS4): read FEMA's Hazus flood technical manual (2013,
   version 2.1) directly, or keep the secondary citation tagged as such?
5. **Proposal note** (`composite-assets-proposal.md`): add it to the issues round for review, or keep it
   in the repository only?

## Changes assessed

No rule of `loss-rules.md` or the requirements is changed; no changes.md row is proposed. FA-R1, FA-R2
and the shares are prototype rules recorded in `components.py`, algorithms.md 24–25 and the record.

## Recipe lines (for the justfile; not edited here)

```
# Flood lab FA: component prototype, Hudson Avenue as three components (writes site/flood/data/fa/)
flood-fa:
    uv run --extra flood python -m flood_lab.risk.fa_run
    uv run --extra flood --with matplotlib python -m flood_lab.checks.fa_components
    uv run python -m flood_lab.gallery
```

## Models and run time

Design, code, figures and report by Opus 5.5 in one agent session; one sub-agent (Sonnet, web fetch)
read section 3.1.1 of the Nirandjan et al. 2024 article (59.5k tokens); the main session's tokens are
not visible to it. `fa_run` about 1 s, `fa_components` about 10 s.
