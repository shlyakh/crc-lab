# Report V9: three assessed sources re-validated on crc-sdk 1.2.0 and crc-framework 1.2.0 (JRC flood paused)

Date: 2026-12-10 · crc-sdk 1.2.0, crc-framework 1.2.0 · staged, not accepted · branch
`validation/crc-1.2.0`

Asked for by Yuri on 2026-12-10. The published records on the validation page still state crc-sdk 1.0.0
and crc-framework 1.0.0 (runs of 24 and 25 November 2026): no full staged re-run had been made since 1.0.
This report gives the full staged re-run on 1.2.0 of three of the four assessed sources (JRC flood was
paused by Yuri), what passed and what did not, and what Yuri must decide before accepting. Nothing here is on the page yet: accepting is Yuri's
step (`just validation-accept <id>`). The move itself is in `docs/reports/u5-crc-1.2.0.md`.

## 1. Summary

| Source | Checks run | Confirmed | Differs | Not checked | Steps confirmed | Outcome change vs published (1.0.0) | Findings opened / fixed / still open |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IBTrACS | 42 | 42 | 0 | 0 | 14 of 15 | 10 new checks (`selection[<agency>]`), all confirmed; the 32 others unchanged (published: 32 of 32 confirmed) | 0 / 2 (CRC-028-IBT, CRC-029-IBT) / 1 (CRC-030-IBT) |
| GHCNh | 13 | 13 | 0 | 0 | 14 of 14 | none (published: 13 of 13 confirmed) | 0 / 1 (CRC-036-GHC) / 1 (CRC-042-GHC) |
| NEX-GDDP-CMIP6 | 35 | 34 | 1 | 0 | 17 of 18 | none (published: 34 of 35 confirmed) | 0 / 0 (none) / 3 (CRC-031-NEX, CRC-039-NEX, CRC-041-NEX) |
| JRC flood | paused by Yuri, 10 Dec: not re-run on 1.2.0 | | | | | its published record stays on 1.0.0 (48 of 48 confirmed) | not re-checked by a run; repros: 023, 024 not reproduced (fixed earlier), 027 reproduced |

What 1.2.0 changed for us. Two of our upstream reports were answered in code: IBTrACS now returns only
the points an agency reported, at the agency's own position (pull request #97, our issues #93 and #94),
and a GHCNh named annual read now sets aside a station-year with an unusable report instead of failing the
whole selection (pull request #99, our issue #92). The statements and checks of both sources were ported
to describe this, and the staged re-runs confirm every check against the publishers' files; three
findings close as fixed in 1.2.0. NEX was not touched by the release in what we read, and
its outcomes are those of the published record. JRC flood is paused by Yuri (10 December): it was not
re-run on 1.2.0 and its published record stays on 1.0.0; section 2.4 gives the reason and the commands
to resume it.

## 2. Details per source

Each table gives every check of the staged run with its value and its limit as the record states them,
and the outcome of the same check in the published records (1.0.0). "Not run" marks a check that is new
on 1.2.0.

### 2.1 IBTrACS (`ibtracs`)

Run: 2026-12-10, NOAA's `ibtracs.ALL.list.v04r01.csv` as served that day (333,337,961 bytes, last
modified 6 December 2026, SHA-256 `6dbc6be62280…`), all ten agencies, no selection.

Passed: all 42 checks; 14 of the 15 stated steps confirmed, the cache step is not checked (it is read in
the code; showing a stale reused copy needs NOAA to change the file between two runs). 40,587,616 values
compared one by one, 0 differ; the largest numeric difference is 2.8e-14 degrees (a longitude moved into
-180..180 by arithmetic), within the limit of 1e-9.

What changed against the published records: the statement now says that an agency returns only the
points it reported (its own latitude is not empty; WMO: `WMO_AGENCY` names a responsible agency), at its
own position (`<AGENCY>_LAT`, `<AGENCY>_LON`; WMO: the combined `LAT`, `LON`). The reference reader applies
that rule; the fault tests break it (every point, or the combined position) and the comparison then
differs. A new check per agency, `selection[<agency>]`, counts the wind and pressure values of the agency
that lie on a point it did not report, which the read now leaves out: there are none in this file, for
any agency, so leaving those points out drops no value.

| Agency | declaration | values: rows (1.0.0 rows) | values compared, differ | selection: points reported of 730,752; values off them | provenance |
| --- | --- | --- | --- | --- | --- |
| USA | confirmed | confirmed: 937,972 (1,461,388) | 15,007,552, 0 | confirmed: 468,986; 0 | confirmed: 12 of 12 facts hold |
| TOKYO | confirmed | confirmed: 270,264 (1,461,388) | 4,324,224, 0 | confirmed: 135,132; 0 | confirmed: 12 of 12 facts hold |
| CMA | confirmed | confirmed: 290,080 (1,461,388) | 4,641,280, 0 | confirmed: 145,040; 0 | confirmed: 12 of 12 facts hold |
| HKO | confirmed | confirmed: 172,706 (1,461,388) | 2,763,296, 0 | confirmed: 86,353; 0 | confirmed: 12 of 12 facts hold |
| NEWDELHI | confirmed | confirmed: 21,518 (1,461,388) | 344,288, 0 | confirmed: 10,759; 0 | confirmed: 12 of 12 facts hold |
| REUNION | confirmed | confirmed: 172,808 (1,461,388) | 2,764,928, 0 | confirmed: 86,404; 0 | confirmed: 12 of 12 facts hold |
| BOM | confirmed | confirmed: 141,880 (1,461,388) | 2,270,080, 0 | confirmed: 70,940; 0 | confirmed: 12 of 12 facts hold |
| NADI | confirmed | confirmed: 17,062 (1,461,388) | 272,992, 0 | confirmed: 8,531; 0 | confirmed: 12 of 12 facts hold |
| WELLINGTON | confirmed | confirmed: 47,784 (1,461,388) | 764,544, 0 | confirmed: 23,892; 0 | confirmed: 12 of 12 facts hold |
| WMO | confirmed | confirmed: 464,652 (1,461,388) | 7,434,432, 0 | confirmed: 232,326; 0 | confirmed: 12 of 12 facts hold |

Rows in parentheses are those of the published run on crc-sdk 1.0.0: two per point of the file, for every
agency. Ten checks `address`, `bytes` and `declaration[*]`, `provenance[*]` keep their outcome; their
limits are "identical" (address, bytes, names, units, fields, columns) and "all true" (12 provenance facts).

Did not pass: nothing.

Figures 2 to 5.

### 2.2 GHCNh (`ghcnh`)

Run: 2026-12-10, the forty USW stations of the Texas box assessed since 0.11.2, 2000 to 2024 (1,000
station-years, 592 with a file at NOAA), both indicators, default completeness and
`Coverage.minimum_fraction(0.9)`.

Passed: all 13 checks and all 14 stated steps. 13,885,491 hourly reports read; 6,512 values compared per
annual check, 0 differ; the stations of the box (699 by NOAA's list, 699 by crc-sdk) agree field by field.

What changed against the published records: on 1.2.0 the adapter reads the forty stations in one call, as
a user would; until 1.1.0 it read one station at a time because one unusable report in any file stopped
the read of the whole selection (CRC-036-GHC). The statement step `refusal` now says that such a
station-year is set aside as an `UnavailableStationYear` (stage decoding) and that the other station-years
are returned. The annual checks now compare each station-year without a row together with its reason (no
file, no report, unusable report) and require that the read does not fail. In NOAA's files of these forty
stations no report is unusable: the 408 station-years without a row are the 408 without a file, on both
sides. The set-aside rule itself is shown on constructed files in the offline tests (four station-years
set aside, the rest returned) and on NOAA's real file in `tools/repro/crc_036_ghcnh_bad_report.py`.

| Check | Outcome on 1.2.0 | Published (1.0.0) | Value | Limit |
| --- | --- | --- | --- | --- |
| `stations[box]` | confirmed | confirmed | 699 stations in the box by NOAA's list, 699 by crc-sdk; 0 values differ | values: exact equality, numbers included |
| `annual[temperature_max]` | confirmed | confirmed | 592 station-year rows against 592; 6,512 values compared, 0 differ; 0 rows carry a value; 408 station-years have no row | values: exact equality, numbers included |
| `second-format[temperature_max]` | confirmed | confirmed | 8 station-year rows against 8; 88 values compared, 0 differ | values: exact equality, numbers included |
| `metadata[temperature_max]` | confirmed | confirmed | metadata as stated | fields: identical to the statement |
| `provenance[temperature_max]` | confirmed | confirmed | 1,000 files recorded for 1,000 requested; 592 checksums compared, 0 differ; licence NOAA open-use terms; originator terms may apply | checksums: identical; fields: all present (their wording is recorded, not judged); files: identical sets of addresses |
| `annual[temperature_max, coverage 0.9]` | confirmed | confirmed | 592 station-year rows against 592; 6,512 values compared, 0 differ; 339 rows carry a value; 408 station-years have no row | values: exact equality, numbers included |
| `second-format[temperature_max, coverage 0.9]` | confirmed | confirmed | 8 station-year rows against 8; 88 values compared, 0 differ | values: exact equality, numbers included |
| `annual[temperature_min]` | confirmed | confirmed | 592 station-year rows against 592; 6,512 values compared, 0 differ; 0 rows carry a value; 408 station-years have no row | values: exact equality, numbers included |
| `second-format[temperature_min]` | confirmed | confirmed | 8 station-year rows against 8; 88 values compared, 0 differ | values: exact equality, numbers included |
| `metadata[temperature_min]` | confirmed | confirmed | metadata as stated | fields: identical to the statement |
| `provenance[temperature_min]` | confirmed | confirmed | 1,000 files recorded for 1,000 requested; 592 checksums compared, 0 differ; licence NOAA open-use terms; originator terms may apply | checksums: identical; fields: all present (their wording is recorded, not judged); files: identical sets of addresses |
| `annual[temperature_min, coverage 0.9]` | confirmed | confirmed | 592 station-year rows against 592; 6,512 values compared, 0 differ; 339 rows carry a value; 408 station-years have no row | values: exact equality, numbers included |
| `second-format[temperature_min, coverage 0.9]` | confirmed | confirmed | 8 station-year rows against 8; 88 values compared, 0 differ | values: exact equality, numbers included |

Not a difference but worth knowing for the demo: with the default completeness (every day of the year
with all 24 hours) none of the 592 station-years carries a value; at 0.9, 339 do. This is CRC-035-GHC,
fixed in 1.1.0 by a setting (`daily_coverage`), with the default unchanged.

Did not pass: nothing.

Figures 6 to 9.

### 2.3 NEX-GDDP-CMIP6 (`nex-gddp-cmip6`)

Run: 2026-12-10, ACCESS-CM2 r1i1p1f1, a Texas box of 2,332 cells, the four indicators (rx1day, rx5day,
txx, tnn) for historical 2014 and ssp585 2050, plus BCC-CSM2-MR (365-day calendar) and a year without a
file (historical 2015).

Passed: 34 of 35 checks; 17 of 18 stated steps. 17,264 cell values compared, 0 differ. Shown here on NASA's
files for the first time (u4 showed them on constructed files only): the model licence is now recorded
from the file (`CC-BY 4.0` for pr, `CC-BY-SA 4.0` for tasmax and tasmin; CRC-033-NEX, fixed in 1.0.1), and
BCC-CSM2-MR on its 365-day calendar is read (CRC-032-NEX, fixed in 1.1.0).

Did not pass: `versions-served`, as in the published records. NASA serves revisions 1.0 and 1.1 of the
precipitation files and 1.0 of the temperature files beside 2.0; crc-sdk reads the highest and offers no
way to request another. This is CRC-031-NEX. Upstream closed our issue #95 with documentation
(pull request #98, in 1.2.0: "Earlier revisions cannot be selected"); the behaviour is unchanged, so the
check still differs against the statement step `versions-offered`, which says every version served can be
requested. Whether that step stays a difference or becomes "by design" is a decision for Yuri (section 4).

The check `year-without-file[rx1day historical 2015]` confirms the stated behaviour, which is the subject
of the open finding CRC-041-NEX: asked for 2015, crc-sdk 1.2.0 read
`pr_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc` and returned 2,332 rows without a value.

| Check | Outcome on 1.2.0 | Published (1.0.0) | Value | Limit |
| --- | --- | --- | --- | --- |
| `file[rx1day historical 2014]` | confirmed | confirmed | crc-sdk read version 2.0 (pr_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc); highest listed 2.0 of 1.0, 1.1, 2.0 | etag: identical text; file: identical address |
| `annual[rx1day historical 2014]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[rx1day historical 2014]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY 4.0; `license` in the file: CC-BY 4.0; cmip6_license in the file: CC-BY 4.0 | labels: identical text; numbers: identical |
| `identity[rx1day historical 2014]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[rx5day historical 2014]` | confirmed | confirmed | crc-sdk read version 2.0 (pr_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc); highest listed 2.0 of 1.0, 1.1, 2.0 | etag: identical text; file: identical address |
| `annual[rx5day historical 2014]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[rx5day historical 2014]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY 4.0; `license` in the file: CC-BY 4.0; cmip6_license in the file: CC-BY 4.0 | labels: identical text; numbers: identical |
| `identity[rx5day historical 2014]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[txx historical 2014]` | confirmed | confirmed | crc-sdk read version 2.0 (tasmax_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc); highest listed 2.0 of 1.0, 2.0 | etag: identical text; file: identical address |
| `annual[txx historical 2014]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[txx historical 2014]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY-SA 4.0; `license` in the file: CC-BY-SA 4.0; cmip6_license in the file: CC-BY-SA 4.0 | labels: identical text; numbers: identical |
| `identity[txx historical 2014]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[tnn historical 2014]` | confirmed | confirmed | crc-sdk read version 2.0 (tasmin_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc); highest listed 2.0 of 1.0, 2.0 | etag: identical text; file: identical address |
| `annual[tnn historical 2014]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[tnn historical 2014]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY-SA 4.0; `license` in the file: CC-BY-SA 4.0; cmip6_license in the file: CC-BY-SA 4.0 | labels: identical text; numbers: identical |
| `identity[tnn historical 2014]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[rx1day ssp585 2050]` | confirmed | confirmed | crc-sdk read version 2.0 (pr_day_ACCESS-CM2_ssp585_r1i1p1f1_gn_2050_v2.0.nc); highest listed 2.0 of 1.0, 1.1, 2.0 | etag: identical text; file: identical address |
| `annual[rx1day ssp585 2050]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[rx1day ssp585 2050]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY 4.0; `license` in the file: CC-BY 4.0; cmip6_license in the file: CC-BY 4.0 | labels: identical text; numbers: identical |
| `identity[rx1day ssp585 2050]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[rx5day ssp585 2050]` | confirmed | confirmed | crc-sdk read version 2.0 (pr_day_ACCESS-CM2_ssp585_r1i1p1f1_gn_2050_v2.0.nc); highest listed 2.0 of 1.0, 1.1, 2.0 | etag: identical text; file: identical address |
| `annual[rx5day ssp585 2050]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[rx5day ssp585 2050]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY 4.0; `license` in the file: CC-BY 4.0; cmip6_license in the file: CC-BY 4.0 | labels: identical text; numbers: identical |
| `identity[rx5day ssp585 2050]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[txx ssp585 2050]` | confirmed | confirmed | crc-sdk read version 2.0 (tasmax_day_ACCESS-CM2_ssp585_r1i1p1f1_gn_2050_v2.0.nc); highest listed 2.0 of 1.0, 2.0 | etag: identical text; file: identical address |
| `annual[txx ssp585 2050]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[txx ssp585 2050]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY-SA 4.0; `license` in the file: CC-BY-SA 4.0; cmip6_license in the file: CC-BY-SA 4.0 | labels: identical text; numbers: identical |
| `identity[txx ssp585 2050]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `file[tnn ssp585 2050]` | confirmed | confirmed | crc-sdk read version 2.0 (tasmin_day_ACCESS-CM2_ssp585_r1i1p1f1_gn_2050_v2.0.nc); highest listed 2.0 of 1.0, 2.0 | etag: identical text; file: identical address |
| `annual[tnn ssp585 2050]` | confirmed | confirmed | 2,158 cells with a value of 2,332 in the box; 2,332 rows against 2,332; 0 values differ; largest difference 0.0e+00 | labels: identical text; numbers: within 1e-09; order: identical |
| `labels[tnn ssp585 2050]` | confirmed | confirmed | 0 labels wrong; licence on the resource: CC-BY-SA 4.0; `license` in the file: CC-BY-SA 4.0; cmip6_license in the file: CC-BY-SA 4.0 | labels: identical text; numbers: identical |
| `identity[tnn ssp585 2050]` | confirmed | confirmed | 0 of 4 identity attributes differ | identity: identical text |
| `year-without-file[rx1day historical 2015]` | confirmed | confirmed | 2,332 rows against 2,332; 25,652 values compared, 0 differ; crc-sdk read pr_day_ACCESS-CM2_historical_r1i1p1f1_gn_2014_v2.0.nc | numbers: within 1e-09; order: identical |
| `calendar[BCC-CSM2-MR rx1day historical 2014]` | confirmed | confirmed | calendar 365_day; crc-sdk reads | behaviour: read if and only if a CF calendar |
| `versions-served` | differs | differs | served by NASA but not requestable through crc-sdk: tasmax historical 2014: 1.0; tasmin historical 2014: 1.0; pr historical 2014: 1.0, 1.1; tasmax ssp585 2050: 1.0; tasmin ssp585 2050: 1.0; pr ssp585 2050: 1.0, 1.1 | versions: every version served can be requested |

Figures 10 to 13.

### 2.4 JRC flood hazard maps (`jrc-flood`)

Paused by Yuri, 10 December 2026: not re-run on 1.2.0; its published record stays on 1.0.0
(run of 25 November 2026, 48 of 48 checks confirmed). The staging folder still holds the record of that
November run; it is not a 1.2.0 result and is left out of this report and of the figures.

Why. The re-run needs a live fetch of the publisher's README (never cached; it identifies the release,
CRC-017-JRC), then the statewide GloFAS read of the Texas box, which dominates the run (27 minutes on 0.11,
2 h 31 min and 5.5 GB on 1.0.0, CRC-022-JRC). What happened on 10 December, in order:

- The first attempts stopped at once with "no reference copy of README": the JRC server's certificate
  (issued 2 December 2026) chains to GlobalSign Root R46, which is not in macOS's
  `/private/etc/ssl/cert.pem` that Python reads here, so the fetch failed certificate verification and the
  assessment read that as a server that does not answer. With `SSL_CERT_FILE` set to certifi's bundle the
  server answered. This concerns this machine, not crc-sdk.
- The full run then started at 15:32. At 17:15, after 1 h 43 min still inside crc-sdk's read of the Texas
  box, the read process held about 10 GB (most of it compressed or swapped; on 1.0.0 the peak was
  5.5 GB), swap had reached 17.9 GB, and the data volume had 73 MB free. I stopped the run so as not to
  fill the disk; nothing was written to the staging records. A `--profile quick` run (every area but
  Texas; such a record cannot be accepted) was then started and stopped at Yuri's word before it ended.
- So the time and memory of 1.2.0 on the Texas box are not known; the 1 h 43 min and 10 GB above are a
  lower bound seen on a machine that was also running a virtual machine (about 8 GB), not a measurement.

What was checked on 1.2.0 without a run: the repro scripts against the JRC server (with the certifi
bundle): `crc_023_jrc_skipped_pixels.py` NOT REPRODUCED (9,828 of 10,603 flooded pixels returned; the
775 with a decreasing depth left out and counted in their own diagnostic, as on 1.1.0),
`crc_024_jrc_outside_coverage.py` NOT REPRODUCED (an `area_outside_coverage` warning, as on 1.0.1), and
`crc_027_window_checksum.py` REPRODUCED (two windows of one file record two checksums, neither the
publisher file's).

To resume (on a machine with at least 15 GB free on disk and the virtual machine stopped):

```sh
cd <worktree on validation/crc-1.2.0>
export SSL_CERT_FILE="$(env -u VIRTUAL_ENV uv run python -c 'import certifi; print(certifi.where())')"
caffeinate -i -t 14400 &
env -u VIRTUAL_ENV just validation-monitor-rerun --only jrc-flood   # full profile; hours
# optional first look, minutes, cannot be accepted:
#   env -u VIRTUAL_ENV uv run python -m data_source_check.monitor --rerun --profile quick --only jrc-flood
# then, Yuri: just validation-accept jrc-flood
```

## 3. Findings moved

Fixed in 1.2.0 (status `fixed`, `fixed_in = "1.2.0"`, each with a note in `findings.toml`):

| Finding | Fix | Shown by |
| --- | --- | --- |
| CRC-028-IBT (an agency's values at the combined position) | pull request #97, our issue #93 | `crc_028_ibtracs_position.py` NOT REPRODUCED; staged run: every row of the ten agencies at the agency's own position, 0 values differ |
| CRC-029-IBT (every point returned for every agency) | pull request #97, our issue #94 | `crc_029_ibtracs_empty_rows.py` NOT REPRODUCED (New Delhi: 21,518 rows, 16.0 % without a value; 98.8 % before); staged run: no value off a reported point |
| CRC-036-GHC (one unusable report stops every station) | pull request #99, our issue #92 | `crc_036_ghcnh_bad_report.py` NOT REPRODUCED on NOAA's file with one duplicated report; offline tests on constructed files |

Seen again on 1.2.0, unchanged (a note added): CRC-027-FWK (checksum of a cut-out; issue #96 closed by
upstream with documentation only), CRC-031-NEX (version cannot be chosen; issue #95 closed with
documentation only; the check `versions-served` still differs), CRC-038-FWK (no retry; `crc_no_retry.py`
REPRODUCED), CRC-041-NEX (nearest year's file read; staged check and `crc_034_nex_missing_year.py`),
CRC-042-GHC (generic licence text, no dataset version; staged checks `provenance[*]`), and the default
of CRC-035-GHC (no station-year carries a value with the default completeness; the setting that fixed it
in 1.1.0 still works).

Stopped reproducing without an announced fix, left open for Yuri: CRC-026-FWK (both number formats
converge on crc-framework 1.2.0; `crc_026_fit_float32.py` and `gumbel_closed_form.py`), and the
documentation part of CRC-030-IBT (docs/sources.md now states the USA default; the constructor default is
unchanged, `crc_030_ibtracs_default_agency.py` REPRODUCED).

Still fixed (repros on 1.2.0 NOT REPRODUCED): CRC-023-JRC, CRC-024-JRC, CRC-025-OWN, CRC-032-NEX,
CRC-033-NEX, CRC-034-NEX, CRC-037-GHC. JRC findings CRC-017, CRC-019, CRC-021 and CRC-022 were not
re-checked (JRC paused).

New findings: none. No new behaviour against the publishers' data was met in the three sources re-run;
the observations on JRC above (certificate, memory) are not crc-sdk findings: the first concerns this
machine, the second is not a measurement.

## 4. What Yuri must decide

1. **Accept the staged runs, source by source.** `just validation-accept ibtracs`, `ghcnh` and
   `nex-gddp-cmip6` publish the staged records onto the page; until then the page keeps
   stating 1.0.0. JRC flood has no 1.2.0 run to accept (paused).
2. **List 1.2.0 in `src/data_source_check/revalidate.toml`, or not.** It lists no release, so the monitor
   calls all four assessments "current" on 1.2.0 and the weekly workflow would not ask for this re-run.
   Listing it makes the monitor say "stale" for each assessment until it is re-run on 1.2.0 and accepted
   (JRC flood included).
3. **CRC-031-NEX (file version cannot be chosen).** Upstream closed issue #95 with documentation only
   ("Earlier revisions cannot be selected"). Choose: keep the finding open and the statement step
   `versions-offered` as it is (the check keeps differing on every run), or mark the finding "by design"
   and change the step to say that only the highest revision is read (the check would then confirm). The
   check itself is not changed in this branch.
4. **CRC-027-FWK (checksum of a cut-out).** Upstream closed issue #96 with documentation only
   (`docs/data-licences.md` now says the checksum of a window is of crc-sdk's cut-out). The repro still
   shows it. Choose: keep it open, or mark it "by design".
5. **CRC-026-FWK and CRC-030-IBT stopped reproducing in part, without an announced fix.** CRC-026: on
   crc-framework 1.2.0 the Gumbel fit converges for both number formats (the release notes speak of exact
   location and scale, not of this case). CRC-030: the documentation now states the USA default; the
   constructor default is unchanged. Both are left open; closing them is your call.
6. **Resuming JRC flood, and the certificate.** When to run it (commands in section 2.4). Python here does
   not trust the JRC server's new certificate (GlobalSign Root R46 missing from `/private/etc/ssl/cert.pem`);
   choose between setting `SSL_CERT_FILE` to certifi's bundle for these runs (as done here) or having the
   assessment use certifi itself. Until then, a plain run reports the JRC server as not answering.
7. **CRC-022-JRC (time and memory of a state-sized box).** On 1.2.0 the Texas read was stopped at 1 h 43 min
   and about 10 GB, against 5.5 GB at its peak on 1.0.0. This is not a measurement and is not entered as a
   finding; whether to measure it (a machine with room, nothing else running) is your call.
8. **Disk.** The data volume had about 3 GB free before the JRC run and 73 MB at its worst (swap). To keep
   the machine up I deleted Homebrew's download cache (`~/Library/Caches/Homebrew/downloads`, 926 MB) and my
   own repro caches; `uv cache prune` could not run while uv was busy. The shared validation cache holds
   3.4 GB of staged files, and `~/.cache/uv` 15 GB.

## 5. Figures

All figures are screenshots of the validation page served from a throwaway copy of the site in which the
staged records replace the published ones (built by a script outside the repository, which copies
`site/` and the staged records under `data/cache/validation/staging/page-data/records/` into a scratch
folder and rebuilds the inventory there; `site/` itself is untouched). A yellow line at the top of the
copy says that it shows the staged, unaccepted re-run. Headless Chrome at 1280 px, as
`tools/smoke-validation.mjs` drives it.

![Figure 1: The top of the validation page: inventory, counts and the links to each assessment](figures/V9/01-page-top.png)

*Figure 1. The top of the validation page: inventory, counts and the links to each assessment. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1280 x 1693 px).*

![Figure 2: IBTrACS: the checks behind the outcomes, and the numbers of each check](figures/V9/02-ibtracs-checks.png)

*Figure 2. IBTrACS: the checks behind the outcomes, and the numbers of each check. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 3089 px).*

![Figure 3: IBTrACS: the transformation statement, step by step, with each step's outcome](figures/V9/02-ibtracs-statement.png)

*Figure 3. IBTrACS: the transformation statement, step by step, with each step's outcome. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 2160 px).*

![Figure 4: IBTrACS: summary block (what is added, how it is compared, result, outcome bars, findings)](figures/V9/02-ibtracs-summary.png)

*Figure 4. IBTrACS: summary block (what is added, how it is compared, result, outcome bars, findings). Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1102 x 567 px).*

![Figure 5: IBTrACS: headline numbers and tables of what was counted](figures/V9/02-ibtracs-tiles-tables.png)

*Figure 5. IBTrACS: headline numbers and tables of what was counted. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1104 x 1127 px).*

![Figure 6: GHCNh: the checks behind the outcomes, and the numbers of each check](figures/V9/03-ghcnh-checks.png)

*Figure 6. GHCNh: the checks behind the outcomes, and the numbers of each check. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 1405 px).*

![Figure 7: GHCNh: the transformation statement, step by step, with each step's outcome](figures/V9/03-ghcnh-statement.png)

*Figure 7. GHCNh: the transformation statement, step by step, with each step's outcome. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 2057 px).*

![Figure 8: GHCNh: summary block (what is added, how it is compared, result, outcome bars, findings)](figures/V9/03-ghcnh-summary.png)

*Figure 8. GHCNh: summary block (what is added, how it is compared, result, outcome bars, findings). Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1102 x 510 px).*

![Figure 9: GHCNh: headline numbers and tables of what was counted](figures/V9/03-ghcnh-tiles-tables.png)

*Figure 9. GHCNh: headline numbers and tables of what was counted. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1104 x 1234 px).*

![Figure 10: NEX-GDDP-CMIP6: the checks behind the outcomes, and the numbers of each check](figures/V9/04-nex-gddp-cmip6-checks.png)

*Figure 10. NEX-GDDP-CMIP6: the checks behind the outcomes, and the numbers of each check. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 2922 px).*

![Figure 11: NEX-GDDP-CMIP6: the transformation statement, step by step, with each step's outcome](figures/V9/04-nex-gddp-cmip6-statement.png)

*Figure 11. NEX-GDDP-CMIP6: the transformation statement, step by step, with each step's outcome. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1078 x 2307 px).*

![Figure 12: NEX-GDDP-CMIP6: summary block (what is added, how it is compared, result, outcome bars, findings)](figures/V9/04-nex-gddp-cmip6-summary.png)

*Figure 12. NEX-GDDP-CMIP6: summary block (what is added, how it is compared, result, outcome bars, findings). Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1102 x 568 px).*

![Figure 13: NEX-GDDP-CMIP6: headline numbers and tables of what was counted](figures/V9/04-nex-gddp-cmip6-tiles-tables.png)

*Figure 13. NEX-GDDP-CMIP6: headline numbers and tables of what was counted. Staged re-run on crc-sdk 1.2.0 and crc-framework 1.2.0, not accepted; shown from a throwaway copy of the page (1104 x 1389 px).*
