# Proposal: flood "my building" lookup, build brief

Date: 2026-12-06. Status: proposal, revision 2. Revision 1 was written without the flood source; revision 2 was checked against the repo and Yuri agreed to its changes on 2026-12-06 (listed at the end). Nothing in it is built.

## Goal

One new static page where a person types any NYC address, sees the public record for that building and its stormwater flood depth class, corrects the record, reads a loss per storm, and downloads the correction as a file.

The page supports a workshop proposal to NYC Open Data Week that is submitted tonight. A reviewer will open the link cold, probably on a laptop, possibly on a phone, and will try their own address.

## Time box

About four hours of build time. The page must be live on GitHub Pages by 8 p.m. so the URL can go into the submission form. The stop rules in each step are binding: when one fires, take the fallback and move on.

Pages deploys only from `main`, after `tools/ci.sh` passes, and merging into `main` needs Yuri's go. Go/no-go point: 7 p.m. At that point stop building, run `just regen`, commit, run `just ci`, and ask Yuri to merge whatever passes. Leave time for the workflow to run and deploy.

Work in a worktree on a short-lived branch (`flood/my-building`), not in the main checkout: it holds untracked files.

## Read first

Before writing code, read these and follow their conventions. Where this brief disagrees with the repo, the repo wins; note the disagreement in the hand-back.

- `AGENTS.md` (rules: never invent a number, a data card for every dataset, placeholders stay labelled), `justfile`, `tools/ci.sh`
- `docs/design-guide.md` before touching anything under `site/`
- `docs/flood/requirements.md`, `docs/flood/plan.md`, `docs/flood/loss-rules.md`
- `src/flood_lab/sources/nyc_flood_maps.py` (how the stormwater maps are read; its transformation statement) and `docs/flood/data-cards/nyc-stormwater-flood-maps.md`
- `src/flood_lab/curves/hazus.py` and `curves.yaml` (curve choice by occupancy, floors and basement; depths in metres above the first floor, including negative depths)
- `src/flood_lab/assets/exposures.py` around `pluto_basement` and the building-class mapping, and `src/flood_lab/sources/nyc_pluto.py`
- `src/flood_lab/assets/buildings.py` (`normal_bin`, `is_million_bin`, `feet_to_m`)
- `src/flood_lab/facts/nyc-311.toml` (`flood_complaint_types`)
- `site/flood/analyse/` and `python -m flood_lab.page_analyse` (`just flood-analyse`), smoke test `tools/smoke-analyse.mjs`: the page reads losses computed in advance; it has no curve code and no map library (the map is a `<canvas>`)

Report back in a few lines what you found before starting step 1, in particular anything here that turned out wrong.

## Scope

In, in this order:

1. Address search to building record
2. Flood depth class per building, computed in advance
3. Editable fields and loss per storm
4. Export of the correction
5. Clean-up of pages reviewers will read
6. If time remains: count of nearby 311 flooding complaints; small map with the building marked

Out, do not start today:

- PMTiles or any vector tiles of the stormwater maps
- FloodNet overlay and per-building "agrees / disagrees with model" marks
- Annual loss or break-even outside the Brooklyn study area
- Any backend, login, or storage of what people type
- Coastal flooding
- Changes to the Brooklyn model, its checks, or CRC version pins

## Page

Path: `site/flood/mine/` (rename if the repo has a convention). Title: "What would a flood cost my building?"

Layout, top to bottom, single column so it works on a phone:

1. Address box with autocomplete.
2. "What the city has on record": address, BIN, BBL, grade elevation, lowest-floor elevation, floor height above grade (computed), basement flag, the three notes fields when present; from PLUTO: building class, number of floors, basement code.
3. "Flood depth at your building": one row per scenario with the depth class and its meaning. Scenarios with future high tides at the building get a separate line saying so; that is tidal flooding, not a rainfall depth, and enters no estimate.
4. "What you know": editable floor height above grade, basement yes/no, number of floors, occupancy (the Hazus classes the existing mapping uses), basement use (none, storage, living space, mechanical), location of boiler and electrical panel (basement, ground floor, above), building value in dollars.
5. "What a flood would cost": one row per scenario with depth class, depth range, damage as a share of value, damage in dollars when a value is entered. The row updates when a field in section 4 changes.
6. "Download my correction" button.
7. Notes: tier label, data sources with links, what is sent where (see Privacy), the worst-class rule, link to the checks page and to the Brooklyn analyse page.

Units: compute in metres, as the repo does; display feet and inches. Convert in one stated place (the building record and the stormwater maps are in feet; the curves are in metres).

Tier label, shown near the result:

- Building inside the Brooklyn study area: "Detailed model available" with a link to `flood/analyse/` for that asset if deep-linking is cheap, otherwise a plain link.
- Everywhere else: "Screening estimate from the city's stormwater maps".

## Data sources

| Source | Use | Access | What is known |
|---|---|---|---|
| Building Elevation and Subgrade, `bsin-59hv` | Record per building; points for the flood class build | Live query by BIN from the browser; full table once in the data build | Fields: `bin`, `bbl`, `address`, `z_grade`, `z_floor`, `subgrade`, `notes1`, `notes2`, `notes3`, `latitude`, `longitude`. 861,876 rows. Elevations in feet. **Needs a data card.** |
| NYC Stormwater Flood Maps, `9i7c-xyvv` | Depth class per scenario | Already cached and read by `flood_lab.sources.nyc_flood_maps`; data card exists | Four scenarios (`limited-current`, `moderate-current`, `moderate-2050`, `extreme-2080`), field `Flooding_Category`, EPSG:2263. Code 1: 4 in or more and less than 1 ft. Code 2: 1 ft and greater, no upper end. Code 3: future high tides (in the 2050 and 2080 scenarios only), tidal, never a depth class. |
| PLUTO, `64uk-42ks` | Building class, floors, basement code per lot | Live query by BBL from the browser | Read by `flood_lab.sources.nyc_pluto`; describes tax lots, not buildings (on a lot with several buildings, floors are those of the tallest). Mapping to Hazus occupancy and basement in `flood_lab.assets.exposures`. |
| NYC address search | Address to BIN and coordinates | Live from the browser | Not confirmed. Believed to be NYC Planning Labs GeoSearch (`geosearch.planninglabs.nyc`, Pelias API, BIN in the result's `addendum.pad`). Verify it responds and allows cross-origin requests. **Needs a data card or a note in the cards README.** |
| 311 Service Requests, `erm2-nwe9` | Nearby flooding complaints (step 6) | Live query within a radius | Complaint types confirmed in `facts/nyc-311.toml`: query both naming schemes ("Sewer" with "Street Flooding (SJ)", "Sewer Backup (Use Comments) (SA)"; "Sewer Maintenance" with "Flooding on Street", "Backup"). Show the card's caveat that a report is not a measured flood. |

The Socrata endpoint pattern is `https://data.cityofnewyork.us/resource/<id>.json?<field>=<value>`. Confirm from a browser that it allows cross-origin requests and note the unauthenticated rate limit.

Do not present a figure from any source whose fields you could not confirm. If something is missing, show "not available" in that slot.

## Steps

### 1. Address to building record (45 min)

- Autocomplete on the address box, limited to NYC.
- On selection, take BIN and coordinates; normalise the BIN with the repo's `normal_bin` rule. Query `bsin-59hv` by `bin` and PLUTO by the record's `bbl`.
- A million BIN (`is_million_bin`: a placeholder shared by many buildings) is never used for a match. If the BIN is missing, a million BIN, or has no row, fall back to the nearest record within 30 m of the coordinates and say on the page that the match is by location.
- Compute floor height above grade as `z_floor - z_grade` and show it in feet and inches. Show the raw values too.

Stop rule: if address search cannot be made to work in 30 minutes, replace it with a BIN box plus a borough-and-address form sent to the same endpoint; failing that, BIN only.

### 2. Flood depth class per building, computed in advance (60 min)

- New data build step, e.g. `python -m flood_lab.page_mine`, with a `just` recipe. Fetch the building record table once (cached like the other sources, with its query and checksums recorded).
- For each building point and each scenario, read the stormwater polygons with the existing reader and take the worst depth class (codes 1 and 2) within 10 m of the point, because the point is not the footprint and flooding at the edge of a footprint still matters. Record separately whether code 3 lies within 10 m.
- Write only buildings with a code in some scenario, keyed by BIN, split into small JSON files (by BIN prefix, a few hundred KB each at most), written atomically under `site/flood/data/mine/`. Write the build's counts (buildings read, matched, with a class per scenario) into a small `summary.json`.
- In the page, a building whose BIN is absent from the files reads "no flooding mapped", which is a result, not an error. A location match uses the BIN of the matched record.
- Unit tests, offline, on a small synthetic polygon set: a point inside a code-2 polygon reads 2; a point 5 m outside its edge reads 2; a point 15 m outside reads 0; code 3 never becomes a depth class.

Stop rule: 90 minutes from starting this step. Fallback: limit the page to the Brooklyn study area, use the depth data the analyse page already has, keep steps 1, 3 and 4, and put "Currently covers the Brooklyn waterfront study area; citywide lookup is in progress" at the top.

### 3. Editable fields and loss per storm (60 min)

Curves:

- Export the points of the Hazus building curves the page can choose from to a JSON file in the data build, with their ids and sources. Do not add curves from memory or from a new source.
- The page picks a curve with the same rule as `hazus.py` (occupancy, floors, basement) and interpolates linearly between points, holding the end values outside the range. The page computes nothing else.
- Test: for a set of depths and every exported curve, the page's function and Python's give the same damage ratio. Run it in CI.
- Occupancy, floors and basement come from PLUTO through the existing mapping; the user can change them. If PLUTO has no value and the user gives none, show "not available" for the loss and say which field is missing.

Depth and damage:

- Depth above the first floor = water depth on the ground minus floor height above grade. It may be negative; do not floor it at zero, because the basement curves carry damage below the first floor.
- Code 1: compute damage at 4 in and at 1 ft on the ground, and show the range.
- Code 2: compute damage at 1 ft on the ground and show it as "at least". Do not set an upper end.
- Building value: an empty input. Until the user enters a value, show damage as a share of value only. Do not prefill a value.
- Citywide results are per storm scenario. Do not compute annual loss or break-even outside the Brooklyn study area: the stormwater dataset does not publish return periods.
- Basement use and equipment location are recorded and exported. They change the estimate only if the existing code already supports that; otherwise label them "recorded, not yet used in the estimate".

Stop rule: 60 minutes. Fallback: show depth class and depth above floor only, with the damage rows marked "in progress".

### 4. Export (20 min)

"Download my correction" produces a CSV built in the browser:

`bin, bbl, address, timestamp_utc, field, public_value, corrected_value, unit, source_note, tier, page_version`

One row per changed field. `source_note` is free text the user may fill in ("measured", "from building plans", "estimate"). No name, email or unit number fields. Add a JSON download only if it is free.

### 5. Clean-up (30 min)

- `site/flood/analyse/`: replace the "Draft, not reviewed" banner with one plain sentence stating what the page is: a screening-grade study of rain flooding on the Brooklyn waterfront, not reviewed, with placeholder values marked. Keep the `[P]` markers and their legend. Yuri decides separately whether "not reviewed" goes.
- `README.md`: add the flood lab to the project list with links to `flood/analyse/`, `flood/tests/` and the new page.
- `site/flood/tests/`: do not change check results. If the page describes itself as covering every step, soften that sentence. Leave the "not judged" human-review entries as they are and list them for Yuri at the end.

Stop rule: 30 minutes. Anything unfinished goes on the list for Yuri.

### 6. If time remains (30 min each)

- Count of street-flooding and sewer-backup complaints within 200 m, with the years covered, as one line under section 3. Skip without regret.
- A small map with the building marked, or a link to the city's own flood map viewer. No flood layer.

## Privacy

- Nothing the user types is stored or sent to this site's server; there is none.
- The address goes to the address search service, and the BIN, BBL and coordinates go to NYC Open Data, as ordinary API requests. Say so in one sentence in the page notes.
- No analytics added today.

## Acceptance checks

Offline checks go into the repo's tests and run in `tools/ci.sh`; show results the way `flood/tests/` does. Checks that need the network go into a smoke script run by hand (e.g. `tools/smoke-mine.mjs`), never into CI.

Offline, in CI:

1. The worst-class rule: the unit tests of step 2.
2. The page's curve function matches Python's (step 3).
3. Raising floor height above grade never raises the damage figure.
4. Code 2 is shown as "at least" and never with an upper figure.
5. The exported CSV parses and has one row per changed field.
6. A BIN inside the Brooklyn study area shows the detailed-tier label.
7. The page is usable at 380 px width (headless, against `just serve`).

By hand, network:

8. Five addresses, one per borough, return a building record with the expected BIN.
9. One address inside a mapped flood polygon (pick it from the data and record it) reads a flooded class in at least one scenario; one address on high ground reads "no flooding mapped" in all.
10. One address whose search result carries a million BIN is matched by location.
11. With the network blocked for one service at a time, the page shows a plain message and the rest still works.

Before asking for the merge: `just regen`, commit what changed, then `just ci`.

## Hand back

When done or at 8 p.m., whichever comes first, report:

- the live URL, or the branch and what blocks the merge
- which steps shipped, which took their fallback
- the build's counts from `summary.json` (buildings read, with a class per scenario, with future high tides)
- every placeholder and every "not available" slot on the new page
- anything in this brief that turned out wrong
- the list of items left for Yuri from step 5

## Changes from revision 1

Agreed with Yuri on 2026-12-06:

1. Depth class 2 is open-ended (1 ft and greater): shown as "at least", with no upper end.
2. Depth above the first floor is not floored at zero: the Hazus basement curves carry damage below the first floor.
3. The basement is handled by the existing curve choice (occupancy, floors, basement), fed from PLUTO.
4. Code 3 (future high tides) is excluded from the depth class and shown as a separate line.
5. Million BINs are never matched; those addresses go to the location match.
6. No placeholder building value: damage is shown as a share of value until the user enters one.
7. PMTiles dropped: the flood class is computed per building in advance and shipped as small JSON files keyed by BIN; the map is optional.
8. The page interpolates the exported curve points, tested against Python. This is an exception to the rule that a page does not evaluate curves, accepted for this page.
9. Facts the repo already held replace the "not confirmed" entries; data cards needed for the building record and the address search service.
10. Merge needs Yuri's go; go/no-go point at 7 p.m.; work in a worktree.
11. The Analyse page keeps "not reviewed" in its new sentence unless Yuri decides otherwise.
12. Network checks are a hand-run smoke script, not CI.
13. Compute in metres, display feet.
14. Clean-up moved after the core steps.
