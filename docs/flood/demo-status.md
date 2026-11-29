# Demo status: what is built for Demo 1 and what is planned for Demo 2

State on 2026-11-29 (Sunday), written for Yuri's review. It is a companion to `demo-plan.md`, whose
exhibits (E1 to E10) and Demo 2 items (§8) are used here, and it changes nothing in that plan. The
plan-time flow diagram stays in `requirements.md` §3. The diagrams below show the build as it stands.

Branches: `flood/f6b` → `flood/f7` → `flood/fa` → `flood/f11a` → `flood/f9`, each made from the one
before. None of them is merged into `main` yet, so nothing below is deployed. Merging `flood/f9` brings
in all of them, on Yuri's go.

## 1. The modelling chain as built

![As built, 2026-11-29](figures/diagrams/as-built-flow.png)

*Source: [`figures/diagrams/as-built-flow.mmd`](figures/diagrams/as-built-flow.mmd) (Mermaid;
`just flood-diagrams` redraws the image). Colours as in `requirements.md` §3: blue sources, orange
solver, green CRC, teal the event-loss extension, grey `flood_lab`, violet the emulator. The border
shows the state: solid means in `main`, dashed means on a branch, grey dotted means not built.*

Read from the top:

1. Rain comes from radar replays of the two storms and from 24 years of hourly AORC rain, which RainyDay
   turns into 1,000 synthetic years.
2. SFINCS ran 150 of those years and both replays on the 5 m grid. Its drainage allowance was calibrated
   against the city's flood maps (F3).
3. The depth at each asset is read by two routes. The point route at the building is the main one; the
   grid cell is a comparison.
4. CRC 1.1.0 carries the damage curves, the measures and the damage per storm. The lab's extension
   `crc_event_loss` turns that into a loss per synthetic year, and CRC's distribution gives the
   exceedance curve, VaR, CVaR and the expected annual loss.
5. `flood_lab` adds the asset values, the measures with their break-even cost, the component prototype
   and the bootstrap.
6. The emulator gives each of the 850 unrun years its own depth map. It is used for Demo 2 only.

## 2. Demo 1 (Tuesday 1 December): what can be used

| Exhibit | What it is | State | Where |
| --- | --- | --- | --- |
| E1 lead-substation card | Hudson Avenue (138 kV; deepest in the Ida replay, 0.415 m). Depth frequency, four curve families, loss before and after; toggles for raise 0.3 m and 0.9 m and the 1.2 m wall | Built, draft page | `site/flood/` on `flood/f11a` |
| E2 break-even chart | Benefit-cost ratio against replacement value, at 7% and at 3.1% ("not a FEMA rate"), placeholder range shaded; cost slider labelled "axis value, not an estimate" | Built | page |
| E3 source table | One row per source, "facts confirmed" and "values recomputed" named apart | Built | page and gallery |
| E4 stage card | F3 calibration card (Yuri, 2026-11-29). Its badge is **fail**, and both reasons are known. CSI against the city maps is 0.31 and 0.41, against a proposed 0.5; Yuri accepted this as the best fit at the F3 stop. Monotonicity passes at the frozen 30 mm/h and fails only at three unused loss rates, where 2 to 4 cells are at most 3.8 mm deeper with less rain | Chosen | gallery, `f3-model` |
| E5 one finding | The FloodNet clock (F2; Yuri, 2026-11-29). Dated by the published GMT timestamp, Ida's flooding falls on 2 September; dated by the New York day, on 1 September. 824 of 3,611 events change day. It was caught by an independent second reader and a planted fault | Chosen; on the page | page, F2 report |
| E6 flow diagram | The diagram above, CRC's steps in green | Built; the page draws it (93885bc) | page, this file |
| E7 `crc_event_loss` | Design note, interface, portfolio loss curve | Built (in `main` since F6, first part; the risk figures are on the branch) | `docs/crc-event-loss-for-reviewers.md`, F6 report |
| E8 component prototype | Three components with MISO-based value shares (an assumption: MISO is not a New York provider); a raise of one component; the recombination test | Built; not on the page, so it is shown from the report figures | `FA-components.md`, `figures/fa/` |
| E9 live re-run | `just flood-rerun 0.6` re-runs F6 and F7 for one substation in about 1.5 s and updates its card and record | Built | page, card "Live re-run" |
| E10 recorded walk-through | 154 s | Recorded, but one caption shows an old wording; to be recorded again after the merge | `figures/f11/walkthrough.webm` |

**The answer for minutes 0–4** (generated, mid value). Against rain alone, raising Hudson Avenue by
0.9 m removes all of the modelled loss. It pays only if it costs less than $0.13–2.9 M at 7% over
30 years, about 0.2–4.7% of the placeholder value. River and coastal surge are not covered. Farragut
(345 kV) is shown beside it.

**Still to do before Tuesday:**

- Yuri's go to merge the branches, and deployment.
- Switch the page to the as-built diagram, then record the walk-through again.
- Answered on 2026-11-29 (CH-34): the 5 cm dry threshold is kept as rule BD-6; the "zero" reading
  of dry floodproofing is the main case; the answer sentence is used as generated; Bor's row is applied
  to the 138 kV sites. Still open: the slider's default cost of $1 M (kept unless Yuri says otherwise).
- Rehearsal on Monday.

## 3. Demo 2 (Friday 4 December): what is planned

![Demo 2 chain](figures/diagrams/demo2-flow.png)

*Source: [`figures/diagrams/demo2-flow.mmd`](figures/diagrams/demo2-flow.mmd).*

| Item (demo plan §8) | State | What changed since the plan |
| --- | --- | --- |
| 1 The storm: 2023-09-29 against the sensors, Ida against the marks | Built (F5, in `main`) | Nothing |
| 2 The emulator: solver, emulator and difference; scores; calibration; hardware; FE5 | Built (F9, branch); page panel not built | The message is narrower. On held-out storms the emulator is level with copying the nearest solver run (CSI 0.614 against 0.609), and it is weak on new terrain (0.347). It fills the 850 unrun years; it does not replace the solver. The five-model ensemble runs on Monday night |
| 3 Pricing a trigger over many emulated years, and from the solver runs alone | Not built (F8) | Proposed: thresholds from the solver runs are the main case. Thresholds set on emulated years would come out too low, because the emulated depths are 3.5 cm shallow on average, and the 2023-09-29 replay is a solver depth. The 1,000-year set is the main case; the 6,000-year set is a sensitivity on a fixed set of buildings |
| 4 One real storm: would each index have paid on 2023-09-29? | Not built (F8, FT4) | Nothing |
| 5 Noisy labels: fusion and precision-recall | Not built (F8) | F9 finished three days early, so F8 has Wednesday and Thursday. The full fusion model is now likely, rather than the two-of-N fallback |
| 6 How it was checked | Built (gallery) | Nothing |

**Proposed schedule** (awaits Yuri):

| Day | Build |
| --- | --- |
| Mon 30 Nov | F8 starts, built by an agent with no review needed. The five-model ensemble runs overnight |
| Wed 2 – Thu 3 Dec | F8 finished; the Demo 2 page |
| Fri 4 Dec | Smoke test, captions, limits; the link is sent |
