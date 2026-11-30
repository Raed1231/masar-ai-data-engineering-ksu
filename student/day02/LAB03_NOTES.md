# Day 2 — Lab 03 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-11-30.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 03 · Staging and incremental Silver, plus dbt (LO3, LO4, LO8) |
| Run date | 2026-11-30 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `559b319` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, OpenJDK 17.0.19, PySpark 3.5.8, delta-spark 3.3.3, dbt-core 1.9.8, dbt-spark 1.9.1 (session adapter) |
| Dataset | MASAR_SMALL_V1, manifest SHA-256 `20a7e45b…e768e3` (verified at setup) |
| Input state | Restored my own `day01_handoff.zip` from Drive (`RESTORED_IN_SEPARATE_WORKSPACE`, 48 files), workspace `outputs/day01_bronze_laqjyhld` |
| Silver run ID | `78d757ae58a041d6ac3050e64f499201` |
| dbt run ID | `5ca0e2fe8b2444a7a04cd1f1f34addcf` (workspace `outputs/dbt_validation_c1dpsibc`) |

## What ran

Notebook `day02/STUDENT.ipynb`, in order:
1. Setup cell. Pins were checked and the fork was cloned.
2. Drive mount and restore of my Day 1 handoff into a separate workspace.
3. **Lab 03a** `run_staging_lab`. It wrote `reports/day02_staging_latest.json` and staging Delta tables.
4. **Lab 03b** `run_incremental_lab`. It ran the five scenarios, wrote `reports/day02_silver.json`, and included my PySpark reconciliation task.
5. **dbt** `run_dbt_lab`. This used the real dbt Spark session adapter and wrote `dbt_validation_c1dpsibc/reports/dbt_attempt.json` and the docs catalog.

Nothing was skipped. No dbt model files were changed; the supplied models ran as-is.

## Evidence and interpretation

### Lab 03a · typed staging

`stg_trips = 144`, `stg_drivers = 6`, `stg_gps = 216`. Staging keeps the **receipt grain**: each trip still appears twice, for example `SYN_T0001 Riyadh 18.00` twice.

All 5 checks were true:
- `counts_verified`
- `typed_values_match_source_oracle`
- `drivers_unique_and_join_safe`
- `gps_valid`
- `delta_readback`

Fares, distances and timestamps are now typed, compared with an independent Python oracle. The driver key is unique, so joining drivers cannot multiply trip rows.

### Lab 03b · five delivery scenarios (Silver keyed on `trip_id`)

| # | Scenario | Bronze receipts | Silver trips | Silver Delta version |
|---|---|---|---|---|
| 1 | `base_and_replay`: Day 1 base plus replay | 144 | 72 | 0 |
| 2 | `same_input_rerun`: run again with no new data | 144 | 72 | 0 (no new commit) |
| 3 | `late_batch`: `late_trips.csv` as `late_003` | 147 | **75** | 1 |
| 4 | `same_batch_retry`: `late_003` again | 147 (checked no-op) | 75 | 1 |
| 5 | `intentional_redelivery`: same file as `late_replay_004` | **150** | **75** | 1 |

Scenarios 3–5 have **one identical business digest**, so the replay did not change Silver content. All 5 checks were true:
- `all_scenarios_match_independent_oracle`
- `business_keys_unique`
- `replay_preserves_business_content`
- `late_rows_retained`
- `actual_delta_files`

**My PySpark reconciliation task** (`trip_key = "trip_id"`): `countDistinct(trip_id) = 75`, `sum(fare_sar) = 1875.60`. The final metrics are `bronze_trip_receipts = 150`, `silver_trips = 75`, `total_fare_sar = 1875.60`, which match all expected values in `day02/README.md`. The three late trips are `SYN_LATE001` (Riyadh, 25.00), `SYN_LATE002` (Jeddah, 27.00) and `SYN_LATE003` (Dammam, 29.00); together they add SAR 81.00.

**How Silver picks one row:** staging is validated, then joined to drivers, and the join must not change the row count. A SHA-256 of the business fields detects **conflicts**: two different payloads for the same `trip_id` and `source_revision` raise an error instead of being silently deduplicated. Then `row_number()` over `trip_id`, ordered by revision, source file, hash and batch, keeps exactly one receipt. The Delta `MERGE` inserts only unmatched `trip_id`s. It refuses to overwrite an existing trip with a different payload; corrections are Day 3's job.

### dbt · native run (`PASSED_DBT_NATIVE`)

| Phase | Rows | Fare (SAR) | Business digest (prefix) | Delta version |
|---|---|---|---|---|
| base | 72 | 1794.60 | `436a9e8c4f7b1783` | 3 |
| rerun | 72 | 1794.60 | `436a9e8c4f7b1783` | 6 |
| late | 75 | 1875.60 | `0d16e2795620ae0c` | 10 |
| late_replay | 75 | 1875.60 | `0d16e2795620ae0c` | 13 |

Each phase ran four dbt commands, all with **0 warnings**:
- `run` staging: 3 models
- `test` pre-merge gate: 13 tests
- `source freshness`: 3 sources
- `build`: 29 nodes

`docs generate` documented 6 models and 3 sources (catalog SHA-256 `985a4fc7…`). The dbt result matches the Spark result: the same 72 → 75 counts and the same fares. The rerun and the replay produced the **same business digest** as the run before them, so the incremental model is idempotent.

The lineage in dbt runs from `stg_trips`, `stg_drivers` and `stg_gps`, to `int_trip_candidates`, to `silver_trips`, to `mart_city_daily`. The incremental `silver_trips` looks back **3 days on `_ingested_at`**, not on trip date, so a late June trip processed later is still picked up.

**What it does not prove:** concurrent writers. The batch guard and merge protect a single local writer, not a distributed exactly-once protocol. Delta version numbers differ between the Spark Silver table and the dbt workspace because they are separate tables.

## Rerun and recovery

- Rerunning with the same input (scenario 2) and retrying the same batch ID (scenario 4) both produced no new Silver commit and the same digest.
- A new batch ID with the same file (scenario 5) correctly adds Bronze receipts (147 → 150) but no business trips.
- Content equality is checked with business digests; `_ingested_at` and invocation IDs change between runs and are excluded.
- The full state, including Silver Delta logs and the separate dbt workspace and docs, is saved in `day02_handoff.zip` on Drive for Day 3.

## Decision and next step

The business key is `trip_id`, with deterministic selection and conflict detection *before* deduplication. `driver_id` (6 values) or trip date would merge different trips together. One limitation: Day 2 refuses changed values for an existing trip. The approved fare correction in `correction.csv` needs the Day 3 revision policy.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
