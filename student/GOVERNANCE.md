# Governance evidence

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

> **Status:** Day 1–3 sections are completed from my own Colab run on 2026-11-30. Streaming, quality-gate and quarantine evidence (Day 4) and the final serving lineage (Day 5) are marked *pending* and will be added from those runs. This note is not legal advice or a compliance certificate.

## Dataset and ownership

| Item | Value |
|---|---|
| Dataset | MASAR_SMALL_V1, a fixed **synthetic** course dataset for a fictional transport company |
| Source path | `data/masar-small-v1/` (`trips.csv`, `drivers.csv`, `gps.ndjson`; later-day files `late_trips.csv`, `correction.csv`, `gps_late.ndjson`, `gps_replay.ndjson`) |
| Integrity pin | manifest SHA-256 `20a7e45bed2980b9394c10e8532da3b9f40f614366bb2df26a88610253e768e3`; every file hash verified by `require_fixed_dataset` before each run |
| Synthetic markers | All IDs use the `SYN_` prefix (`SYN_T0001`, `SYN_D001`, `SYN_E0001_0`), and GPS rows carry `"synthetic": true` |
| Permitted use | Training only: learning ingestion, quality, traceability and controlled downstream use in SDA-DSC-214 |
| Not permitted | Adding real customer trips, phone numbers, identity numbers or GPS traces. A `synthetic=true` label does not make real data synthetic |

**Roles** (I hold all four as a single learner; a real implementation would assign them to different people):

| Role | Responsibility in this project |
|---|---|
| Data owner | Approves the training purpose and who may read each layer |
| Operator | Runs the notebooks, investigates failed runs, keeps the handoff archives |
| Data steward | Explains source checks and quality rules; records defects and risks (see [Lab 01 notes](day01/LAB01_NOTES.md)) |
| Consumer | Uses only approved Silver/Gold snapshots, never raw Bronze rows, for reports |

No real personal contact details appear in this repository.

## Lineage and access

### Day 1 lineage (executed)

```
data/masar-small-v1/trips.csv   ─┐  SHA-256 checked against manifest.json
data/masar-small-v1/drivers.csv ─┼─► ingest_feed (append-only, batch guard)
data/masar-small-v1/gps.ndjson  ─┘
        │
        ▼
mini_lakehouse/bronze/{trips,drivers,gps_events}   (Delta, workspace outputs/day01_bronze_laqjyhld)
        │   each row + _source_file, _source_sha256, _batch_id, _ingested_at
        ▼
reports/bronze.json, reports/source_inspection.json, reports/benchmark.json
```

| Table | Batches (Delta version) | Rows | Evidence |
|---|---|---|---|
| bronze/trips | base_001 (v0), replay_002 (v1) | 72 → 144 | [bronze.json](results/day01/day01_bronze_laqjyhld/reports/bronze.json) |
| bronze/drivers | base_001 (v0) | 6 | same |
| bronze/gps_events | base_001 (v0) | 216 (raw JSON lines kept as `raw_json`) | same |

Any Bronze row traces back to the exact source file and its hash, the delivery (`_batch_id`) and the ingestion time. The `verify_bronze` check `payloads_and_source_hashes_preserved` was `true`.

### Day 2 lineage (executed)

```
bronze/trips (150 receipts) + bronze/drivers + bronze/gps_events
        │  typed staging (Delta, receipt grain: stg_trips 144 → 150, stg_drivers 6, stg_gps 216)
        ▼
silver_candidates: driver join (grain-preserving) → SHA-256 payload hash → conflict check → row_number per trip_id
        ▼
mini_lakehouse/silver/trips (Delta, 75 rows, one per trip_id; keeps _source_file, _source_sha256, _payload_hash)
```

dbt repeats the same rules: `stg_*` → `int_trip_candidates` → `silver_trips` (incremental, 3-day look-back on `_ingested_at`) → `mart_city_daily`. Evidence: [Lab 03 notes](day02/LAB03_NOTES.md). Each Silver row still carries the source file and hash of the receipt it was chosen from.

### Day 3 correction history (executed)

`correction.csv` (SYN_T0001, fare 23.00) is landed as `source_revision = 2` and merged by revision into `mini_lakehouse/silver/trips`. Silver history is `WRITE v0 → MERGE v1 (late trips) → MERGE v2 (correction) → MERGE v3 (replay, no value change) → MERGE v4 (stale rev-1 redelivery, ignored)`. The original value is still readable with `versionAsOf 1`, so an auditor can see who changed what and when. Constraint, schema, compaction and DELETE/RESTORE experiments ran only on `sandbox/day03/` copies; trusted Silver was never edited by maintenance. Evidence: [Lab 04 notes](day03/LAB04_NOTES.md).

**Pending:** Kafka topic/partition/offset to raw Delta (Day 4), and the Gold/serving release (Day 5).

### Intended access per layer (design decision)

| Layer | Contains | Intended readers |
|---|---|---|
| Source files | Original deliveries | Operator only; read-only, never edited |
| Bronze | Raw receipts with identifiers (`driver_id`, `trip_id`, GPS coordinates) and duplicate deliveries | Operator and steward, for audit and replay |
| Silver | One validated row per trip | Steward and data engineers building Gold |
| Gold / BI | Aggregates (city, zone, driver-day) | Consumers and analysts; no raw GPS traces |

Raw identifiers stay in Bronze and Silver. BI outputs should expose aggregates, not raw location traces.

**Implemented vs. proposed:** today the controls are fixed synthetic inputs, hash verification, append-only writes, the duplicate-batch guard and separate run workspaces. User authentication, TLS, multi-user permissions and row-level access policies are **design proposals, not implemented**. A folder name does not enforce access.

## Quality and retention

### Quality evidence so far

- **Source checks** ([source_inspection.json](results/day01/day01_bronze_laqjyhld/reports/source_inspection.json)): 0 duplicate keys, 0 missing fields, 0 trips without a driver, 0 events without a trip, 0 invalid coordinates in the base delivery.
- **Bronze checks:** all 7 `verify_bronze` checks were true (expected totals, two trip deliveries, business trip count unchanged, initial snapshot retained, string-typed CSV columns, hashes preserved, real Delta files present).
- **Observed risk:** every trip was delivered twice (144 receipts vs. 72 trips). Silver must deduplicate on `trip_id` with an explicit rule.
- **Pending (Day 4):** the Great Expectations quality gate, quarantine of the failed candidate, and revalidation evidence.

### Retention and erasure (training procedure)

- **Keep:** learning evidence (notebooks, notes, small reports in this repository) and every daily handoff archive in Google Drive (`MyDrive/Masar_Project/dayNN_handoff.zip`) through submission and the organizer's review. Day 1 handoff SHA-256: `5997b92c3948ac750d6dcb8803063fbe00a86ebe8136db2193e4aa3369e39239`.
- **Bronze history is retained on purpose:** both trip deliveries stay so that arrivals can be explained. I do not delete Delta versions or logs to hide a failure.
- **Not in Git:** Delta data files, `_delta_log`, raw broker storage, credentials and local GX folders. Only small readable reports are committed.
- **Erasure after the course:** delete the Drive folder `Masar_Project` and the Colab runtime. Repository evidence holds only synthetic values.
- **Limits:** Delta version retention, Kafka log retention (Day 4) and Drive storage are different mechanisms, and none of them is an organizational or statutory retention period. Before applying this design to real data, consult the organization's privacy, access and retention rules and the official SDAIA references listed in [day04/SOURCES.md](../day04/SOURCES.md).
