# Move to crc-sdk 1.3.0 and crc-framework 1.3.0

Date: 2026-12-20 · crc-sdk 1.2.0 to 1.3.0, crc-framework 1.2.0 to 1.3.0 · awaiting review

Fifth move of the pins, made at Yuri's word ("switch all crc projects to 1.3"), three days after both
releases (2026-12-17). Both packages move together: crc-sdk 1.3.0 requires `crc-framework>=1.3,<2`
(`just upstream-bump crc-sdk 1.3.0 --with crc-framework=1.3.0`). Branch `upstream/crc-1.3.0` from main
f648957. Not pushed, nothing sent upstream, no source accepted. The state before is
`docs/reports/u5-crc-1.2.0.md` and `docs/reports/u6-hail-explorer-1.2.0.md`.

## What the releases change

Mostly an addition: insured annual losses (`LossRun`, `PolicyTerms`, `SecondaryUncertainty`,
`simulate_annual_losses`, the `annual-loss` format 1.0). crc-lab uses none of it. The rest:

| Area | Change in 1.3.0 | Effect here |
| --- | --- | --- |
| Skew-normal quantile fits | Search the shape directly instead of a simplex; can reach a lower error, so parameters and a selection that includes skew-normal may differ ("changes that alter results") | None: our fits use Gumbel and GEV only (`crc_lab/curves/fit.py` `FAMILIES`). The explorer shows CRC Open's published fits, not ours |
| spei and built-in models | spei falls back to the world row per table; built-in models move to 2026.12.1; an `Impact` resolved from a built-in and saved with 1.2 no longer reads | None: we bind no built-in model; the hail and flood impacts are `Impact.tabulated` and our own curves |
| Measurements | Equality by remembered canonical text (speed) | None seen: flood lab values identical (below) |
| CRC Open | `inspect()` faster | The explorer's data is not rebuilt by this move |
| GHCNh, ISD | Air temperatures outside the WMO world records (−89.2 °C to 56.7 °C) are missing with `source_no_data` (before: ISD's storage range, −93.2 °C to 61.8 °C; pull request #111) | Ported: statement `range`, the reference reader's limits and the constructed-file tests (below). The published GHCNh records, assessed on 1.2.0, are not re-run |
| ECCC daily | Flagged amounts missing; temperatures bounded; empty catalogue named | Not used |
| NEX | Records the licence of the file it reads its calendar from as well | CRC-039-NEX not affected (the archive-level CC0 statement is still not recorded) |
| Docs | How to join IBTrACS results to NOAA's columns | CRC-030-IBT not affected (the agency default is unchanged) |

## What was run

| What | Result |
| --- | --- |
| `just upstream-bump crc-sdk 1.3.0 --with crc-framework=1.3.0` | Pins, `uv.lock` (only the two packages change), `PINNED`, README, AGENTS, `../README.md`, reference clones at v1.3.0, changelog rows |
| `just upstream-surface` | 149 names checked, 31 missing, the same 31 as on 1.2.0 (checked against a 1.2.0 environment): no name removed by 1.3.0 |
| Offline tests, before the port | Two failures. `test_page_solar.py::test_committed_results_are_current`: `site/solar/data/results.json` and `story.json` name the installed versions; regenerated, only the two version stamps change. `test_data_source_check_ghcnh.py::test_assessment_confirms_every_check_on_the_constructed_files`: `annual[temperature_max]` 4 of 99 values and `annual[temperature_min]` 2 of 44 differ, because the constructed files sit on ISD's limits and crc-sdk 1.3.0 now drops those reports |
| GHCNh port | `sources/crc_sdk/ghcnh.toml` statement `range` now says −89.2 to 56.7 °C with a note on the change; `reference/ghcnh.py` `Rules.lowest`, `Rules.highest` follow; the constructed files' boundary cases move by 5.1 °C, so each still tests one rule (the limits themselves, just beyond, the quality and source cases below the limit), and the two fault cases widen the new limits. Line references to `_observed_decoders.py` in `ghcnh.toml` moved to 1.3.0 (the code shifted by 35 to 37 lines). GHCNh tests: 15 passed |
| Quick staged re-run (`--profile quick`) | JRC flood: 21 of 21 checks confirmed on 1.3.0. IBTrACS, GHCNh, NEX: current, assessed on 1.2.0 (no release is listed in `revalidate.toml`) |
| Flood lab: `just flood-rerun 0.6`, `just flood-f7`, `just flood-fa`, `just flood-f6` | Values identical to 1.2.0; only timings, dates, versions and the checksums of files holding timings differ. F7 and FA records pass; F6's top-level `passed` stays null, as on 1.2.0. F6 took about 4 minutes |
| `just validation`, `just regen`, `just lint`, `bash tools/ci.sh` | All pass after the port (`ci: all checks passed`). Regenerated files change only in version stamps and build times (flood About and diagram name CRC 1.3.0; Mozambique map data rebuilt with the same values), plus the inventory's GHCNh statement |

The hail project and the explorer are not rebuilt: by step 1 of `docs/upstream-updates.md` the release
changes nothing they call (no skew-normal fits, no built-in models; `Impact.tabulated`,
`ContextualImpact`, `HurdleQuantileFit`, `Dataset.from_quantiles` and `fit_samples` unchanged in the
notes and the diff). Their committed data keeps the 1.2.0 stamps of its build.

### The JRC server and Python's certificates

The first quick re-run failed every JRC read with `CERTIFICATE_VERIFY_FAILED`. Not a 1.3.0 change: plain
`urllib` fails the same way under 1.2.0. The JRC server (jeodpp.jrc.ec.europa.eu) now sends a chain to
GlobalSign Root R46 (intermediate "GlobalSign GCC R46 OV TLS CA 2025"), which this Mac's
`/private/etc/ssl/cert.pem` (macOS 14.5) lacks; certifi's bundle has it, and curl (keychain) works. The
runs were made with `SSL_CERT_FILE` set to certifi's bundle, which changes trust roots only.

Two follow-ups, not done here:

- A JRC read on this Mac needs `SSL_CERT_FILE=$(uv run python -c 'import certifi; print(certifi.where())')`
  until the system bundle carries the root (or the recipes set it). The weekly workflow on GitHub is
  likely unaffected (Ubuntu's bundle has Root R46), not checked.
- A failed read is stored as `run.json` in the staging cache and used again by the next re-run at the
  same versions, `--again` included (`adapters/crc/jrc_flood.py` `materialize`). The three failed reads
  were removed by hand before the re-run above. A stored answer with an `error` from a transport failure
  should probably not be reused.

## Findings

Every finding that is not `fixed` or `by design` was checked against the diff by reading it; none was
re-run. None is fixed in 1.3.0 and none is touched: CRC-002, 004, 005, 006, 007, 008, 009, 017, 019,
021, 022, 026, 027, 030, 031, 038, 039, 041, 042 stay as they are. CRC-026-FWK (Gumbel fit and number
format, no longer reproducing since 1.2.0, left open) is outside the fitting change, which is
skew-normal only. No new finding.

## Left for Yuri

- Re-validation: `src/data_source_check/revalidate.toml` lists no release, so the published records stay
  "assessed on 1.2.0" and the monitor calls them current. GHCNh is the one source whose behaviour
  changed: its statement now describes 1.3.0 while its published record was run on 1.2.0, so a staged
  GHCNh re-run (`just validation-monitor-rerun --only ghcnh`, from the cached files) would bring the
  two together. IBTrACS and NEX are unchanged in what is assessed; JRC flood passed the quick profile.
- Push and merge of `upstream/crc-1.3.0`. Branches of other sessions (wt-m7, wt-m8, wt-gpd and others)
  still pin 1.2.0 until they merge main.
