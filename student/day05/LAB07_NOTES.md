# Day 5 — Lab 07 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-12-03.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 07 · Gold serving release and failed-candidate recovery (LO6, LO7, LO8) |
| Run date | 2026-12-03 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `4851ef0` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, OpenJDK 17, PySpark 3.5.8, delta-spark 3.3.3 |
| Dataset | MASAR_SMALL_V1, manifest SHA-256 `20a7e45b…e768e3` |
| Input state | Restored my own `day04_handoff.zip` from Drive (`RESTORED_IN_SEPARATE_WORKSPACE`, 1,377 files), workspace `outputs/day01_bronze_laqjyhld` |
| Release run IDs | first build `3216436e008c4ef6a79d21808e52b8d8`, rebuild (current release) `cc2f6428734346248755ca07a33cb105` |
| Release manifest | `mini_lakehouse/serving_releases/cc2f6428…/release.json`, SHA-256 `fbf76010…c00520e` |

## What ran

`run_recovery_exercise` did four things:
1. Built a full serving release of the 8 Delta products from the approved Day 4 data.
2. Started a second build with an **injected failure** after the first table.
3. Confirmed that the committed "latest" release pointer did not move and that the earlier release was still readable.
4. Rebuilt a new release and compared its content hashes with the first build.

The first Drive mount attempt failed again with `ValueError: mount failed` (a Drive authorization timeout). Re-running the restore cell fixed it; no data was affected.

## Evidence and interpretation

All 4 checks were true:
- `injected_failure_observed`: the candidate build stopped on the deliberate error.
- `previous_release_preserved`: the failed candidate's partial files stayed in place, but the published "latest" pointer still named the good release, so readers never saw half a release.
- `rebuild_has_new_identity`: the rebuild got a new run ID (`cc2f6428…` ≠ `3216436e…`).
- `content_equal`: the content SHA-256 of every one of the 8 tables matched between the first build and the rebuild.

**Products in the release** (row counts from my run):

| Product | Rows | Grain |
|---|---|---|
| `gold.zone_hourly_demand` | 75 | zone + UTC start hour |
| `gold.driver_daily` | 18 | driver + local date |
| `bi.dim_zone` | 3 | zone (city proxy) |
| `bi.dim_driver` | 6 | driver |
| `bi.dim_date` | 3 | local date (June 1–3, 2026) |
| `bi.fact_trips` | 75 | trip |
| `ai.zone_hourly_features` | 3 | zone + cutoff + prediction hour |
| `ai.zone_hourly_labels` | 3 | zone + prediction hour |

**What this proves:** publishing is "build everything, validate, then switch one pointer". A failure in the middle leaves consumers on the last good release, and a rebuild from the same inputs is reproducible by content.

**What it does not prove:** recovery in a fresh environment. Both builds ran in the same Spark session, and the report itself states this limit.

## Rerun and recovery

- Every build writes under its own release ID, and nothing is overwritten. The release manifest records each table's path, Delta version, row count and content hash.
- To recover from a bad build: leave the failed candidate as evidence, keep serving the previous release, fix the cause, and build a new release.
- The full state, including all releases, is saved in `day05_handoff.zip` on Drive.

## Decision and next step

Serve only through a validated release manifest, never by reading "whatever files are in the folder". One limitation: the failed candidate's partial files are kept but not automatically cleaned up. A retention rule for failed candidates would be needed in production.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
