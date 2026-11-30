# Day 1 — Lab 01 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-11-30.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 01 · Land and inspect raw feeds (LO1, LO8) |
| Run date | 2026-11-30 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `e5d3d69` |
| Environment | Google Colab CPU, runtime version 2026.07, Python 3.12.13, OpenJDK 17.0.19, PySpark 3.5.8, delta-spark 3.3.3 |
| Dataset | `data/masar-small-v1` (MASAR_SMALL_V1), manifest SHA-256 `20a7e45bed2980b9394c10e8532da3b9f40f614366bb2df26a88610253e768e3` |
| Workspace | `outputs/day01_bronze_laqjyhld` |

## What ran

Notebook `day01/STUDENT.ipynb`, run in order:

1. Setup cell. The dependency preflight passed: Python 3.12, Java 17, and all 8 package pins matched. `require_fixed_dataset` verified the manifest hash and every source file hash before any processing.
2. Drive mount and workspace cell. It created a new workspace and the note prompts.
3. Source inspection (`load_sources`, `profile_sources`). It wrote `reports/source_inspection.json`.
4. Business-key exercise with `business_key = "trip_id"`.
5. Bronze ingest with real Spark and Delta (`ingest_feed` ×4, `verify_bronze`, `record_bronze_success`).

Nothing was skipped. My first local attempt on Windows did not start Spark, because Hadoop's `winutils.exe` is missing on Windows. I did not use any substitute engine and moved the run to Colab, the documented runtime.

## Evidence and interpretation

**Source inspection** (`reports/source_inspection.json`):

| Feed | Rows | Key | Duplicate key groups | Missing fields |
|---|---|---|---|---|
| trips.csv | 72 | trip_id | 0 | 0 in all 7 columns |
| drivers.csv | 6 | driver_id | 0 | 0 |
| gps.ndjson | 216 | event_id | 0 | 0 |

Relations: `trips_without_driver = 0`, `events_without_trip = 0`, `events_with_invalid_coordinates = 0`.

**Business key:** `trip_id` gives 72 distinct values, one per trip. `driver_id` gives only 6 distinct values, because one driver makes many trips. A driver identifies a person, not a trip, so `driver_id` cannot be the trip key.

**Bronze ingest log (Delta):**

| Feed | Batch | Appended | Total rows | Delta version |
|---|---|---|---|---|
| trips | base_001 | 72 | 72 | 0 |
| drivers | base_001 | 6 | 6 | 0 |
| gps_events | base_001 | 216 | 216 | 0 |
| trips | replay_002 | 72 | **144** | **1** |

**Verified Bronze counts:** `bronze_trip_receipts = 144`, `unique_trips = 72`, `drivers = 6`, `gps_events = 216`. These match the expected values in `day01/README.md`.

All 7 `verify_bronze` checks were `true`:
- `expected_totals`
- `two_trip_deliveries`
- `business_trip_count_unchanged`
- `initial_snapshot_retained`
- `base_csv_columns_are_strings`
- `payloads_and_source_hashes_preserved`
- `real_delta_files_present`

Sample rows show each trip twice. For example, `SYN_T0001` appears with `_batch_id = base_001` and again with `_batch_id = replay_002`, both from `_source_file = trips.csv`.

**What this proves:** Bronze is append-only. The replay grew the trips table from 72 to 144 rows as a new Delta commit (version 1), and version 0 still holds the original 72. Every row carries `_source_file`, `_source_sha256`, `_batch_id` and `_ingested_at`, so each receipt can be traced to an exact source file and delivery.

**What it does not prove:** Bronze does not decide which receipt is the business record. Silver will do that on Day 2. The batch guard protects a single local writer; it is not a distributed exactly-once protocol.

**Grain:** in Bronze, one row is one delivery receipt of one source line. The grain is not one business trip.

## Quality risks (observed defects vs. risks)

| # | Item | Type | Evidence / reason |
|---|---|---|---|
| 1 | Each trip appears twice after the replay delivery | **Observed** | 144 receipts vs. 72 unique `trip_id`. Counting Bronze rows would double trips and revenue. |
| 2 | All CSV values are stored as strings (`fare_sar`, `distance_km`, timestamps) | **Observed** (by design) | `printSchema` shows every trip column as `string`, and the check `base_csv_columns_are_strings` is true. Silver must cast these values and reject any that fail. |
| 3 | Timestamps carry a `+03:00` offset while the Spark session runs in UTC | **Risk** | For example, `2026-06-01T06:00:00+03:00`. Parsing the time without its offset would shift hours and daily buckets. |
| 4 | Late trips and a fare correction exist in the dataset (`late_trips.csv`, `correction.csv`) | **Risk** for later days | They are not ingested today. When they arrive they must not overwrite history. |
| 5 | GPS coordinates are low-precision synthetic values (e.g. `lat 24.7, lon 46.7`) | **Risk** | They pass the coordinate-range check but cannot support distance validation. |

The base delivery itself showed **no** missing values, duplicate keys or orphan references (all zero above).

## Rerun and recovery

- The notebook refuses to append a `batch_id` that is already committed, so rerunning the same cell cannot silently double the data. A rerun on an existing workspace reuses Bronze (`REUSE_BRONZE = True`).
- Content equality comes from the source SHA-256 and payload checks. `_ingested_at` changes on every run and is not part of content equality.
- The full state (Delta files and `_delta_log`) is saved in `day01_handoff.zip` on Google Drive (`MyDrive/Masar_Project`) for Day 2.

## Decision and next step

I keep both deliveries in Bronze and use `trip_id` as the business key for Silver. One limitation: Bronze alone cannot tell which delivery is "correct". Here both payloads are identical; when a later delivery differs, Silver needs an explicit rule, such as latest valid receipt by batch or ingestion order.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
