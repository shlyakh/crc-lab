# Move to crc-sdk 1.2.0 and crc-framework 1.2.0

Date: 2026-12-10 · crc-sdk 1.1.0 to 1.2.0, crc-framework 1.1.0 to 1.2.0 · awaiting review

Fourth move of the pins. The pin move itself is commit b1d4e38 on `main` (both packages together: crc-sdk
1.2.0 requires crc-framework 1.2), made the same day at Yuri's word with re-validation deferred. Yuri then
asked for the re-validation the same day; it was done on branch `validation/crc-1.2.0` and is reported in
`docs/validation/reports/V9-crc-1.2.0.md`. The state before is `docs/reports/u4-crc-1.1.0.md`. Not pushed,
nothing sent upstream, no source accepted. JRC flood was paused by Yuri and not re-run on 1.2.0.

## What touches what we use

| Area | Change in 1.2.0 | Effect here |
| --- | --- | --- |
| IBTrACS | An agency returns only the points it reported, at its own position; WMO the points with a responsible agency, at the combined position (pull request #97, our issues #93, #94) | Statement, reference reader, assessment and tests ported; new check `selection[<agency>]`; CRC-028-IBT and CRC-029-IBT fixed |
| GHCNh | Named annual reads set aside a station-year with an unusable report as `UnavailableStationYear` and return the others (pull request #99, our issue #92) | Statement step `refusal` rewritten; adapter reads the forty stations in one call; annual checks compare each station-year without a row with its reason; CRC-036-GHC fixed |
| NEX | Documentation only: the highest revision is read, earlier ones cannot be selected (pull request #98, our issue #95) | No code change; CRC-031-NEX seen again, left for Yuri |
| Partly read resources | Documentation only: the checksum of a window is of crc-sdk's cut-out (pull request #98, our issue #96) | CRC-027-FWK: the repro still records a checksum of the cut-out; issue #96 was closed with this documentation; left for Yuri |
| Quantile tables and fitting | `QuantileColumns(cell=, probabilities=)`, streamed fits, `FitFailure.KEEP_EVIDENCE`, point-mass knots, `HurdleQuantileFit(atom_probability=None)`; crc-framework 1.2 solves location and scale exactly | Nothing in the validation project fits. CRC-026-FWK (Gumbel fit depends on number format) no longer reproduces; left open for Yuri. The flood lab re-ran on the pin move (CHANGELOG row) |
| CRC Open | New release pointer (2026-11-30): ten-year climatologies, family by least error, discrete curves | Not assessed; the explorer's frozen 0.11.2 data is unaffected |
| Hail project, explorer | Not ported (frozen 0.11.2 data) | Not rebuilt |

`just upstream-surface` was run at the pin move: the same 49 parked 0.11 names as on 1.1.0.

## What was run

| What | Result |
| --- | --- |
| Port of IBTrACS and GHCNh to 1.2.0 behaviour (commit 4fa1a08) | The four tests parked under `AWAITING_REVALIDATION` in `tests/conftest.py` pass; the list and its hook are removed. Offline tests: 1373 passed, 6 skipped |
| `just validation-monitor-rerun --only <id>` for the four sources (full profile) | IBTrACS, GHCNh, NEX staged on 2026-12-10; JRC flood: paused by Yuri on 10 December, not re-run on 1.2.0, its published record stays on 1.0.0 (the full run, started with the certifi CA bundle, was stopped after 1 h 43 min in the Texas read when the disk was nearly full; reason and commands to resume in V9 §2.4). Details and outcomes in V9 |
| Repro scripts, copies with the pins replaced by 1.2.0, outputs `tools/repro/out/*.1.2.0.txt` | 025, 026, 028, 029, 030, 031, 032, 033, 034, 035, 036, 037, no-retry, gdal-retry probe, Gumbel closed form; 023 and 024 (not reproduced, as on 1.1.0) and 027 (reproduced), with the JRC server reached through the certifi CA bundle (see V9) |
| `just validation`, `just regen`, `just ci`, `just lint`, `node tools/smoke-validation.mjs` | All pass on the branch rebased onto main 092007b: `just validation` and `just regen` (inventory regenerated), `just lint`, `just ci` (with `set -o pipefail`), offline tests 1398 passed, 8 skipped; `tools/smoke-validation.mjs` 22 of 22 checks ok, on the worktree site and on the staged preview |

`src/data_source_check/revalidate.toml` lists no release, so the monitor calls all four assessments
"current" and a plain `just validation-monitor-rerun` re-runs nothing; the sources were re-run with
`--only`. Whether to list 1.2.0 there is Yuri's choice.

## Findings

| Finding | Before | Now | How it was shown |
| --- | --- | --- | --- |
| CRC-028-IBT | reported upstream (#93) | fixed in 1.2.0 | Repro: 0 of 40,012 differing Tokyo rows carry LAT/LON; staged re-run: every row of ten agencies at the agency's own position, 0 values differ |
| CRC-029-IBT | reported upstream (#94) | fixed in 1.2.0 | Repro: New Delhi returns 21,518 rows, 16.0 % without a value (98.8 % before); staged re-run: no value lies off a reported point |
| CRC-036-GHC | reported upstream (#92) | fixed in 1.2.0 | Repro on NOAA's file with one duplicated report: rows for the good station, a decoding diagnostic for the other; offline assessment on constructed files |
| CRC-031-NEX | reported upstream (#95) | unchanged; closed upstream with documentation | Staged re-run (`versions-served` differs) and repro |
| CRC-027-FWK | reported upstream (#96) | unchanged; closed upstream with documentation | Repro `crc_027_window_checksum.py`: two window reads record two checksums, neither the publisher file's; the file read whole is recorded correctly |
| CRC-026-FWK | open | open; no longer reproduces | Repro and closed-form comparison: both number formats converge. Listed for Yuri |
| CRC-030-IBT | open | open; documentation now states the default | Repro (constructor still defaults to USA); docs/sources.md:43 at v1.2.0. Listed for Yuri |
| CRC-038-FWK, CRC-041-NEX, CRC-042-GHC | open | open, seen again | Repro scripts and staged re-runs |
| CRC-023-JRC, CRC-024-JRC | fixed (1.1.0, 1.0.1) | still fixed | Repro scripts on 1.2.0, NOT REPRODUCED |
| CRC-017-JRC, CRC-019-JRC, CRC-021-JRC, CRC-022-JRC | open | open, not re-checked | JRC flood paused |

Each change carries a `note` in `findings.toml`.

## For Yuri

See section 4 of `docs/validation/reports/V9-crc-1.2.0.md`.
