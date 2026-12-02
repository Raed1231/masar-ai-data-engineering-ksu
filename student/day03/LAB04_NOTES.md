# Day 3 — Lab 04 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-12-02.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 04 · Delta transactions, safe corrections and maintenance (LO4, LO6, LO8) |
| Run date | 2026-12-02 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `416d215` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, OpenJDK 17, PySpark 3.5.8, delta-spark 3.3.3 |
| Dataset | MASAR_SMALL_V1, manifest SHA-256 `20a7e45b…e768e3` (verified at setup) |
| Input state | Restored my own `day02_handoff.zip` from Drive (`RESTORED_IN_SEPARATE_WORKSPACE`, 895 files), workspace `outputs/day01_bronze_laqjyhld` |
| Run IDs | transactions `58a15ba5309c4e63a1b6c133fbc3b8e7`, maintenance `cff6f8fbacf74b0f96b97228540560fa` |

## What ran

Notebook `day03/STUDENT.ipynb`, in order:
1. Setup cell, then Drive mount and restore of my Day 2 handoff.
2. **Lab 04a** `run_transactions_lab`. It applied the correction to trusted Silver, ran the replay, stale and conflict tests, and probed a constraint on an isolated copy. It wrote `reports/day03_transactions.json`.
3. **Lab 04b** `run_maintenance_lab`. It ran schema evolution, compaction, DELETE/RESTORE and a VACUUM dry run, all on fresh `sandbox/day03/` copies. It wrote `reports/day03_maintenance_latest.json`.
4. My inspection task: `trip_to_inspect = "SYN_T0001"`. I read the corrected fare instead of adding the difference.

Nothing was skipped.

## Evidence and interpretation

### Lab 04a · revision-aware correction on trusted Silver

`correction.csv` carries one row: `SYN_T0001` with fare **23.00**, assigned `source_revision = 2`. The Day 2 value was 18.00 at revision 1.

| Step | Silver Delta version | Rows | Business digest (prefix) |
|---|---|---|---|
| Before (Day 2 result) | 1 | 75 | `0d16e2795620ae0c` |
| Correction applied (rev 2 > rev 1, so update) | 2 | 75 | `1321d375742d806a` |
| Same correction replayed (same rev, same payload, so keep) | 3 | 75 | `1321d375742d806a` |
| Stale redelivery of the old rev-1 row (lower rev, so ignore) | 4 | 75 | `1321d375742d806a` |

**My inspection result:** `SYN_T0001` fare = **SAR 23.00**. Silver has **75 trips** with a total of **SAR 1,880.60**, which is 1,875.60 plus 5.00, applied once. All values match `day03/README.md`.

The replay and the stale redelivery each produced a MERGE commit (v3, v4), but the **business digest did not change**. Delta records the attempt, but no value moved. The table history is `WRITE v0 → MERGE v1 → MERGE v2 → MERGE v3 → MERGE v4`.

**Negative tests (expected failures):**
- **Same-revision conflict.** The same trip at revision 2 with fare 24.00 was rejected by the policy pre-check (`Same-revision conflict`) **before** MERGE, and the target state was unchanged.
- **Constraint probe on an isolated copy.** I added `fare_nonnegative` (`fare_sar IS NOT NULL AND fare_sar >= 0`) and `trip_id_present` to a sandbox copy, then wrote one valid row and one row with fare −5.00 in the **same** append. Delta raised `DELTA_VIOLATE_CONSTRAINT_WITH_VALUES … fare_sar : -5.00`, and `committed_table_unchanged = true`, so the valid row was not partially accepted either. The write is atomic.

All 6 checks were true:
- `native_correction_matches_source_expectation`
- `business_rows_stay_75`
- `replay_and_stale_delivery_preserve_values`
- `same_revision_conflict_rejected`
- `actual_prior_version_read`
- `mixed_valid_invalid_batch_rejected_atomically`

**Time travel:** reading `versionAsOf 1` still returns the original Day 2 rows (SAR 18.00), so the previous state is auditable.

### Lab 04b · maintenance on sandbox copies

| Operation | Observed result |
|---|---|
| Unexpected column (`surcharge_sar` from `schema_change.csv`) | Plain append **rejected** with a schema-mismatch `AnalysisException`; table unchanged |
| Approved evolution (`mergeSchema=true` for that one write) | 75 rows; `surcharge_sar` null for 74 rows and 2.00 for 1; no duplicate `trip_id`; business values identical |
| Compaction (`OPTIMIZE`) on a 4-file copy | 4 files / 28,486 bytes → **1 file / 12,739 bytes**; contents unchanged; no speed-up claimed |
| DELETE `SYN_T0001` on the recovery copy | v0 75 rows → v1 **74 rows** |
| RESTORE to v0 | **v2**, 75 rows, digest back to `1321d375…`; RESTORE is a *new* commit, and history is kept |
| VACUUM dry run, 168 h retention | 0 candidates; `files_deleted_by_vacuum = 0` |
| Trusted Silver | Unchanged at version 4 throughout Lab 04b |

All 7 checks were true:
- `unexpected_column_rejected`
- `approved_evolution_preserves_business_values`
- `compaction_preserves_values`
- `delete_affects_copy_only`
- `restore_creates_new_commit`
- `vacuum_is_non_destructive_dry_run`
- `trusted_silver_unchanged`

**What it does not prove:**
- Concurrent writers, multi-table ACID or crash durability.
- An actual expired-file VACUUM deletion: the dry run listed nothing because no files were older than 168 h.
- Any performance gain from compaction on this tiny table.

## Rerun and recovery

- Re-applying the same approved correction is idempotent: the fare stays 23.00 and the total stays 1,880.60.
- A completed 4a rerun only rechecks current values; it does not repeat the historical tests. 4b always makes new sandbox copies, so trusted Silver is never edited by maintenance.
- Recovery uses time travel (`versionAsOf`) and RESTORE. I never edited `_delta_log` or deleted Parquet files by hand.
- The full state is saved in `day03_handoff.zip` on Drive for Day 4.

## Decision and next step

A correction must **replace** the business value by revision, never add a delta amount. The revision table is: missing key → insert; higher revision → update; same revision with the same payload → keep; lower revision → ignore; same revision with a different payload → stop before MERGE. Schema changes are rejected by default and allowed only per approved write. One limitation: the no-op replays still create commits, which add history entries without business change. A production job could skip the MERGE when the incoming payload hash already matches.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
