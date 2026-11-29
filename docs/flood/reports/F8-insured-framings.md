# F8: insured framings for a cover on this neighbourhood (for Yuri to choose)

Date: 2026-11-29 · branch `flood/f8` · companion to `F8-triggers.md` · status: **proposal**

F8's main case uses a placeholder limit, the study area's modelled 1-in-100 portfolio loss ($2,379 M).
That limit stands for no one's actual cover. This note proposes three realistic framings: who is insured,
what the payout pays for, how the limit and attachment would be set, and which of F8's four indices fits.

Every outside figure below was opened at its source on 2026-11-29. The saved pages and their sha256 are in
`src/flood_lab/facts/nyc-parametric-pilot.toml`; the Fremont page is
`data/cache/flood/nyc-parametric-pilot/floodbase_fremont.html` (91,116 bytes, sha256 `5980e234…294c1f`).
Where no public figure exists, the note says "no public figure" and gives a calculation from this study's
own tables, labelled illustrative. No company is named as an audience or client.

## Framing 1. A community recovery fund (the New York pilot's form)

- **Who is insured:** a community organisation that runs a post-flood grant programme for low- and
  moderate-income households.
- **What the payout funds:** emergency cash grants to households after a flood.
- **Reported figures (New York pilot, described only as its sponsors and the press reported it):**
  - Swiss Re's case study, "Assisting the city of New York to help vulnerable communities recover
    faster" (datePublished 2025-01-23):
    - <https://www.swissre.com/our-business/public-sector-solutions/case-studies/united-states-new-york-city-flood-cover.html>
    - "a parametric flood insurance policy that provides up to USD 1.1 million in emergency funding";
    - eligible residents may receive "a grant from CNYCN of up to USD 15,000".
  - Environmental Defense Fund, *Harnessing Risk Transfer to Support Immediate Post-Disaster Needs of Low-
    and Moderate-Income Households* (report dated October 2023):
    - <https://www.edf.org/sites/default/files/2023-11/Harnessing%20Risk%20Transfer%20Report%20Final.pdf>
    - "a 10-step trigger that increases in increments of $100,000 up to a maximum payout of $1.1
      million";
    - the cost trade-off was settled between recovery frequency and price, while the pilot also wanted
      "to test and prove the concept with a higher frequency event";
    - four neighbourhoods were chosen with the city's stormwater maps, residential units and income.
- **Limit:** the buyer's grant budget: maximum grant × the households it expects to serve. For this
  study area there is no public figure. Illustrative calculation from the lab's tables:
  - take $15,000 × the residential buildings (Hazus RES occupancy) whose wall depth reaches 0.3 m in a
    synthetic year;
  - the expected yearly need is $0.79 M;
  - the need reached in a 25-year year is $3.59 M, and in a 100-year year $32.1 M.
  - A building is not a household and not every household qualifies, so these are scales, not
    estimates of grants.
- **Attachment:** set by the frequency the buyer can afford, as the pilot's sponsors describe. F8's
  25-year level is one choice; the pilot chose "a higher frequency event".
- **Index that fits:** **(a), share of the area flooded.** It is the pilot's own form ("the percentage
  of each insured neighbourhood inundated", Swiss Re). (c), sensors, is a candidate where FloodNet is
  dense, although the pilot's sponsor report says FloodNet was considered and not selected as the
  trigger.

## Framing 2. A city emergency-response cover (Fremont's form)

- **Who is insured:** the city government.
- **What the payout funds:** emergency response, clean-up and short-term repairs across the city's
  streets and buildings. It is not tied to any one building.
- **Reported figures (City of Fremont, California, as reported):**
  - Bloomberg, Leslie Kaufman, republished by Claims Journal on 2025-03-13 and by Floodbase:
    - <https://www.claimsjournal.com/news/national/2025/03/13/329435.htm>
    - <https://www.floodbase.com/case-studies/a-bay-area-city-pioneers-urban-scale-insurance-for-climate-disasters>
  - "The policy starts paying out when flooding is observed in a contiguous area of at least 0.58 square
    miles, anywhere within the city's 78 square miles of land. That would trigger a $200,000 payout that
    could increase with worse flooding."
  - "if it had its current policy then [2017], the city would have received more than $710,000,
    Floodbase estimates."
  - The maximum payout and the premium: **no public figure** in the pages read.
- **Limit:** no public figure for Fremont's limit.
- **Attachment:** Fremont's trigger is 0.58 of 78 square miles, 0.74% of the city's land. Scaled to the
  study area (12.52 km²) that would be about 0.093 km², roughly 9,300 m² of contiguous flooding
  **[I]**, illustrative. F8's 25-year attachment for (b) is 1,800 m², and its 100-year level is
  14,650 m².
- **Index that fits:** **(b), largest connected flooded area.** It is Fremont's own form.

## Framing 3. A building owner's or utility's own loss cover (the lab's loss table)

- **Who is insured:** an owner of many of the study area's buildings, or the operator of its
  substations.
- **What the payout funds:** repair costs and lost use. The payout is a fast complement to an indemnity
  policy, not a replacement for it.
- **Reported figures:** **no public figure** for a cover of this kind on this neighbourhood.
- **Limit:** from the lab's own event-loss table (F6 main case), illustrative:
  - the portfolio's 1-in-100 loss is $2,379 M; that is F8's placeholder limit;
  - its 1-in-25 loss is $698.0 M;
  - its expected annual loss is $88.9 M.
  - A real owner would hold a share of these buildings; the share would scale the limit.
- **Attachment:** the owner's retention: the loss it can bear before it needs cash.
- **Index that fits:**
  - **(a) or (d).** In F8's synthetic years both track the modelled loss closely: false-negative rate
    0.10 and 0.075 at the 25-year level.
  - (d), rain, is the easiest for a third party to measure. But the rain record must be named in the
    contract: on 2023-09-29 AORC and MRMS radar differ by 13.6 mm in the study area's peak hour (F8
    report, rain-source check).

## Which is best supported, and what the F8 tables look like with its limit

**Framing 1** is the best supported. Its two key figures (a $1.1 M maximum and a $15,000 maximum grant)
come from the sponsors' own pages, and its index is F8's index (a). Below are F8's synthetic-year tables
with the $1.1 M limit in place of the $2,379 M placeholder.

**This is an illustration beside the main case, not a replacement.** The "loss" is the illustrative
grant need above ($15,000 × residential buildings at 0.3 m). Its 25-year level, $3.59 M, defines a need
year. Triggers are unchanged: the 25-year level, and 2 of 12 sensors for (c). The payout structure is
F8's: 10% of the limit at the trigger, linear to the limit at the 100-year level. It is not the pilot's
own 10 steps. Solver runs, per year, 5–95% where given:

| Index | Years paid | Pure premium | Coverage ratio | Need years paid / missed / paid without need (of 1,000) | False-negative rate | Shortfall |
| --- | --- | --- | --- | --- | --- | --- |
| (a) | 4.0% | $23.4 k (18.3–28.4) | 0.029 (0.027–0.032) | 40 / 0 / 0 | 0.00 | $771 k |
| (b) | 4.0% | $20.3 k (16.0–24.7) | 0.025 (0.023–0.027) | 36 / 4 / 4 | 0.10 | $775 k |
| (c) | 3.9% | $25.3 k (19.3–31.2) | 0.032 (0.028–0.036) | 39 / 1 / 0 | 0.025 | $770 k |
| (d) | 4.0% | $24.6 k (18.8–30.8) | 0.029 (0.025–0.035) | 35 / 5 / 5 | 0.125 | $771 k |

- **At $1.1 M the cover would pay in the right years.** Index (a) pays in all 40 need years of 1,000 and
  in no other.
- **It would fund about 3% of the illustrative need.** In a 25-year year the need ($3.59 M) is more than
  three times the limit, and at 100 years ($32.1 M) about thirty times. That says nothing about the
  pilot's own neighbourhoods. It is a reminder that a fixed $1.1 M fund over an area this dense covers a
  small part of a large flood.
- The record carries these numbers in `framing_illustration`, the code is `triggers/framings.py`, and
  every figure in it is illustrative.

## For Yuri

1. Choose a framing, or a mix. Framing 1 fits index (a) and the pilot's public figures; framing 2 fits
   index (b) and Fremont's reported trigger; framing 3 keeps the lab's loss table.
2. If framing 1 is chosen, a better "need" would count households, not buildings. That needs a source for
   residential units per building, such as the city's PLUTO `unitsres`, already in the cache for F1.
