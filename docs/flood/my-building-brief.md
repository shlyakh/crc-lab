# Proposal: flood "my building" lookup, build brief

Date: 2026-12-06. Status: proposal. Not yet reviewed or accepted by Yuri; nothing in it is built.

## Goal

One new static page where a person types any NYC address, sees the public record for that building and its stormwater flood depth class, corrects the record, reads a loss per storm, and downloads the correction as a file.

The page supports a workshop proposal to NYC Open Data Week that is submitted tonight. A reviewer will open the link cold, probably on a laptop, possibly on a phone, and will try their own address.

## Time box

About four hours of build time. The page must be live on GitHub Pages by 8 p.m. so the URL can go into the submission form. The stop rules in each step are binding: when one fires, take the fallback and move on.

## Read first

Before writing code, read these and follow their conventions. This brief was written without access to the flood source, so where it disagrees with the repo, the repo wins.

- `AGENTS.md` (rules: never invent a number, a data card for every dataset, placeholders stay labelled), `justfile`, `tools/ci.sh`
- `docs/design-guide.md` before touching anything under `site/`
- `docs/flood/requirements.md`, `docs/flood/plan.md`, `docs/flood/loss-rules.md`
- `site/flood/analyse/` and its data build, `python -m flood_lab.page_analyse` (`just flood-analyse`), with its smoke test `tools/smoke-analyse.mjs`: how the map is set up, how tiles are served, where the damage curves and the break-even calculation live, how replacement values are attached

Report back in a few lines what you found (map library, tile format, curve module, how data files reach `site/`) before starting step 1.

## Scope

In:

1. Clean-up of pages reviewers will read
2. Address search to building record
3. Flood depth class at the building
4. Editable fields and loss per storm
5. Export of the correction
6. If time remains: count of nearby 311 flooding complaints

Out, do not start today:

- FloodNet overlay and per-building "agrees / disagrees with model" marks
- Annual loss or break-even outside the Brooklyn study area
- Any backend, login, or storage of what people type
- Coastal flooding
- Changes to the Brooklyn model, its checks, or CRC version pins

## Page

Path: `site/flood/mine/` (rename if the repo has a convention). Title: "What would a flood cost my building?"

Layout, top to bottom, single column so it works on a phone:

1. Address box with autocomplete.
2. Small map centred on the building, with the stormwater flood layer.
3. "What the city has on record": address, BIN, grade elevation, lowest-floor elevation, floor height above grade (computed), basement flag, the three notes fields when present.
4. "What you know": editable floor height above grade, basement yes/no, basement use (none, storage, living space, mechanical), location of boiler and electrical panel (basement, ground floor, above), building value in dollars.
5. "What a flood would cost": one row per storm scenario with depth class, depth range, damage as a share of value, damage in dollars. Shown as ranges. The row updates when a field in section 4 changes.
6. "Download my correction" button.
7. Notes: tier label, data sources with links, what is sent where (see Privacy), link to the checks page and to the Brooklyn analyse page.

Tier label, shown near the result:

- Building inside the Brooklyn study area: "Detailed model available" with a link to `flood/analyse/` for that asset if deep-linking is cheap, otherwise a plain link.
- Everywhere else: "Screening estimate from the city's stormwater maps".

## Data sources

| Source | Use | Access | Confidence |
|---|---|---|---|
| Building Elevation and Subgrade, `bsin-59hv` | Record per building | Live query by BIN from the browser | Fields confirmed: `bin`, `bbl`, `address`, `z_grade`, `z_floor`, `subgrade`, `notes1`, `notes2`, `notes3`, `latitude`, `longitude`. 861,876 rows. Elevations in feet. |
| NYC Stormwater Flood Maps, `9i7c-xyvv` | Depth class per scenario | One zip (about 32 MB), converted once to PMTiles | Scenarios confirmed: 1.77 in/hr with current sea level; 2.13 in/hr with current sea level; 2.13 in/hr with 2050 sea level rise; 3.66 in/hr with 2080 sea level rise. Layer names, field names and depth classes not confirmed: inspect the data. |
| NYC address search | Address to BIN and coordinates | Live from the browser | Not confirmed. Believed to be NYC Planning Labs GeoSearch (`geosearch.planninglabs.nyc`, Pelias API, BIN in the result's `addendum.pad`). Verify it responds and allows cross-origin requests. |
| 311 Service Requests, `erm2-nwe9` | Nearby flooding complaints (step 6) | Live query within a radius | Dataset id confirmed. Complaint type and descriptor values for street flooding and sewer backup not confirmed: query the distinct values. |

The Socrata endpoint pattern is `https://data.cityofnewyork.us/resource/<id>.json?<field>=<value>`. Confirm from a browser that it allows cross-origin requests and note the unauthenticated rate limit.

Do not present a figure from any source whose fields you could not confirm. If something is missing, show "not available" in that slot.

## Steps

### 1. Clean-up (30 min)

- `site/flood/analyse/`: replace the "Draft, not reviewed" banner with one plain sentence stating what the page is: a screening-grade study of rain flooding on the Brooklyn waterfront, with placeholder values marked. Keep the `[P]` markers and their legend.
- `README.md`: add the flood lab to the project list with links to `flood/analyse/`, `flood/tests/` and the new page.
- `site/flood/tests/`: do not change check results. If the page describes itself as covering every step, soften that sentence. Leave the "not judged" human-review entries as they are and list them for Yuri at the end.

Stop rule: 30 minutes. Anything unfinished goes on the list for Yuri.

### 2. Address to building record (45 min)

- Autocomplete on the address box, limited to NYC.
- On selection, take BIN and coordinates, query `bsin-59hv` by `bin`.
- If the search result has no BIN, or the BIN has no row, fall back to the nearest BES row within 30 m of the coordinates and say on the page that the match is by location.
- Compute floor height above grade as `z_floor - z_grade` and show it in feet and inches. Show the raw values too.

Stop rule: if address search cannot be made to work in 30 minutes, replace it with "click your building on the map" using the nearest BES row to the click.

### 3. Flood depth at the building (60 to 90 min)

- Download the zip in the data build, not by hand. Inspect layers and attributes and write what you find into the build log.
- Convert each scenario to one PMTiles archive, or one archive with a scenario attribute, following how the repo already builds and serves tiles. Keep the files under GitHub's 100 MB per-file limit; simplify geometry if needed and record the tolerance.
- In the page, read the depth class at the building's coordinates for each scenario. Sample a small neighbourhood around the point (about 10 m) and report the worst class found, because the BES point is a centroid and flooding at the edge of a footprint still matters. State this rule on the page.
- A building outside every polygon reads "no flooding mapped", which is a result, not an error.

Stop rule: 90 minutes from starting this step. Fallback: limit the page to the Brooklyn study area, use the depth data the analyse page already has, keep steps 2, 4 and 5, and put "Currently covers the Brooklyn waterfront study area; citywide lookup is in progress" at the top.

### 4. Editable fields and loss per storm (45 min)

- Reuse the depth-damage curves and code the analyse page uses. Do not add curves from memory or from a new source today.
- Each depth class is a range, so compute damage at the low and high end and show the range. Water depth above the lowest floor is the class depth minus floor height above grade, floored at zero.
- Basement: if the record or the user says there is one, apply whatever basement treatment the existing code has. If it has none, show the line "Basement present: damage below grade is not included in this estimate". Do not invent a basement rule.
- Building value: an input the user can change. If the existing pipeline can supply a value for any NYC building cheaply, prefill it. Otherwise prefill a placeholder marked `[P]` and always show damage as a share of value beside the dollar figure.
- Citywide results are per storm scenario. Do not compute annual loss or break-even outside the Brooklyn study area: the stormwater dataset does not publish return periods.
- Equipment location fields are recorded and exported. They change the estimate only if the existing code already supports that; otherwise label them "recorded, not yet used in the estimate".

Stop rule: 45 minutes. Fallback: show depth class and depth above floor only, with the damage rows marked "in progress".

### 5. Export (20 min)

"Download my correction" produces one CSV row, built in the browser:

`bin, bbl, address, timestamp_utc, field, public_value, corrected_value, unit, source_note, tier, page_version`

One row per changed field. `source_note` is free text the user may fill in ("measured", "from building plans", "estimate"). No name, email or unit number fields. Add a JSON download only if it is free.

### 6. If time remains: nearby 311 complaints (30 min)

Count of street-flooding and sewer-backup complaints within 200 m, with the years covered, as one line under the map. Confirm the complaint type values first. Skip without regret.

## Privacy

- Nothing the user types is stored or sent to this site's server; there is none.
- The address goes to the address search service, and the BIN and coordinates go to NYC Open Data, as ordinary API requests. Say so in one sentence in the page notes.
- No analytics added today.

## Acceptance checks

Add these to the repo's tests where they fit, and show results the way `flood/tests/` does. Work in a short-lived branch; before merging into `main`, run `just regen`, commit what changed, then `just ci`. The stormwater maps need a data card.

1. Five addresses, one per borough, return a BES record with the expected BIN.
2. One address known to sit inside a mapped flood polygon (pick it from the data and record it) reads a flooded class in at least one scenario; one address on high ground reads "no flooding mapped" in all.
3. For the worst-class rule, a point 5 m outside a polygon edge reads that polygon's class.
4. Raising floor height above grade never raises the damage figure.
5. The exported CSV parses and has one row per changed field.
6. An address inside the Brooklyn study area shows the detailed-tier label.
7. The page is usable at 380 px width.
8. With the network blocked for one service at a time, the page shows a plain message and the rest still works.

## Hand back

When done or at 8 p.m., whichever comes first, report:

- the live URL
- which steps shipped, which took their fallback
- what the stormwater data turned out to contain (layers, fields, depth classes)
- every placeholder on the new page
- the list of items left for Yuri from step 1
