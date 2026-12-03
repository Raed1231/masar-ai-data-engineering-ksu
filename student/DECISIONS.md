# Architecture decision log

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

## D1 · Lakehouse with a Bronze/Silver/Gold medallion layout (Day 1)

### Decision

Store Masar transport data as **Delta tables in a lakehouse**, organised as Bronze (raw receipts), Silver (one validated row per trip) and Gold (business aggregates). Compute (Spark) is separate from storage.

**Alternatives considered:**
- **Data warehouse only.** Strong SQL and governance, but it expects modelled data on load. Raw redeliveries and semi-structured GPS NDJSON would be cleaned or lost before we could audit them.
- **Plain data lake (CSV/JSON files).** Cheap and flexible, but there are no ACID commits, no table history, and no protection against partial or overwriting writes.

### Reason and evidence

- **LO1 (architecture):** Delta gives the lake transactional commits and history. The replay delivery became a separate commit (trips table version 0 → 1, 72 → 144 rows), and version 0 remained readable for the Lab 02 benchmark.
- **Auditability:** every Bronze row keeps `_source_file`, `_source_sha256`, `_batch_id` and `_ingested_at`. All 7 Bronze checks passed, including `payloads_and_source_hashes_preserved` and `initial_snapshot_retained`.
- **Mixed formats:** the same platform holds CSV trips and drivers alongside NDJSON GPS events (216 raw lines kept as `raw_json`).

### Consequences

- **Complexity:** more moving parts than a CSV folder (Spark, Delta log, Java runtime). This showed up concretely: Spark could not start natively on Windows without Hadoop binaries, so I used Colab.
- **Performance:** on tiny data Delta reads were slower (median 2.06 s vs. 0.41 s for CSV) because of metadata overhead. I accept that cost for history and reliability.
- **Reliability:** append-only Bronze and a duplicate-batch guard prevent silent overwrites.
- **Privacy:** the course dataset is synthetic (`SYN_` IDs). With real data, driver IDs and GPS traces would be personal data that needs access control and retention rules.
- **What would change the decision:** a purely relational, already-clean source with BI-only consumers could favour a warehouse.

## D2 · Scheduled compute instead of an always-on cluster (Day 1)

### Decision

Run Masar batch processing on **scheduled** compute (about 2 h of work plus 0.25 h startup per day) rather than an always-on cluster.

### Reason and evidence

- **LO2 (compute–storage separation and cost):** with storage separate from compute, the cluster can stop between runs.
- Under the stated hypothetical assumptions, scheduled costs **185 TU** per month against **1460 TU** always-on (1275 TU or 87.3% lower). Source: `reports/cost_model_result.json`.

### Consequences

- **Overhead:** startup time and a fixed 30 TU scheduling cost.
- **Latency:** data is only as fresh as the last scheduled run.
- **Counterexample:** if work reaches **23.25 h/day** the costs are equal, and at **23.75 h/day** scheduled is 30 TU *more* expensive. A continuous streaming workload, or a strict latency SLA, would favour always-on compute.
- These are teaching units, not provider prices. Real pricing, egress and tax are excluded.

## D3 · ELT with `trip_id` as the Silver business key (Day 2)

### Decision

Load raw receipts first and transform inside the lakehouse (**ELT**): staging, then Silver, with dbt and Spark applying the same rules. Silver keeps **one row per `trip_id`**. Conflicts are detected *before* deduplication, and a deterministic `row_number()` (revision, source file, hash, batch) selects the row. Delta `MERGE` inserts only new keys.

**Alternatives considered:** `driver_id` (only 6 values, so it would merge many trips together), trip date (many trips per day), or ETL that cleans before landing (which would lose the raw redelivery history kept in Bronze).

### Reason and evidence

- **LO3/LO4:** the five scenarios gave 72 → 72 → 75 → 75 → 75 Silver trips while Bronze grew 144 → 147 → 150. The replay added receipts, not trips (same business digest).
- dbt reproduced the same counts (72, 72, 75, 75) and fares with 0 warnings, so both engines agree on the rule.

### Consequences

- Day 2 refuses a changed payload for an existing trip. Approved corrections (`correction.csv`) need an explicit revision policy on Day 3.
- The batch guard and merge assume a **single writer**; concurrent writers would need transactional coordination.
- dbt's incremental look-back uses ingestion time (3 days), not trip date, so late trips are not dropped. A delivery more than 3 days late would need `reprocess_all`.

## D4 · Revision-based corrections and sandbox-only maintenance (Day 3)

### Decision

Approved corrections **replace** values by `source_revision`, applied with a single Delta `MERGE`: missing key → insert, higher revision → update, same revision and same payload → keep, lower revision → ignore, same revision with a different payload → stop before MERGE. Constraints, schema evolution, compaction, DELETE/RESTORE and VACUUM are tried only on fresh sandbox copies, never on trusted Silver.

**Alternatives considered:** adding a fare difference (+5.00) to the existing value, which double-counts on every replay; overwriting the whole table, which loses history; or enabling global schema auto-merge, which silently accepts unexpected columns.

### Reason and evidence

- **LO4/LO6:** SYN_T0001 went from 18.00 to 23.00 once. The replay and the stale redelivery kept the business digest `1321d375…`, and the total stayed SAR 1,880.60.
- A same-revision conflict (24.00) and a mixed batch containing a −5.00 fare were rejected with the committed table unchanged.
- `versionAsOf 1` still returns the Day 2 values, and RESTORE on a copy created a new commit (v2) instead of erasing history.

### Consequences

- Every replay still adds a MERGE commit (v3, v4) with no value change. That costs history entries, not correctness.
- VACUUM ran as a 168-hour **dry run** only. Real file deletion would limit how far back time travel can go, so retention must be agreed before running it for real.
- Schema changes need an explicit per-write approval (`mergeSchema`), which adds friction but prevents silent contract drift.

## D5 · Event identity by `event_id`, and fail-whole-candidate quality promotion (Day 4)

### Decision

1. **Streaming:** keep every Kafka record (topic, partition, offset) in raw Delta for audit, and count business events by `event_id`. Keep one checkpoint per experiment so a restart resumes exactly where it stopped.
2. **Quality:** if any row in a candidate fails the policy or GX, reject the **whole** candidate, quarantine the failing rows with reason codes, and approve only a **newly built and revalidated** candidate.

**Alternatives considered:** counting Kafka messages as events (it would report 219 instead of 217); deleting a checkpoint on restart (it would re-read everything); promoting the 75 good rows straight out of the failed batch (it skips the second validation and weakens the audit trail).

### Reason and evidence

- **LO5:** phases gave 216/216, 216/216, 218/216 and 219/217 (records/events). The same query ID resumed with new run IDs, and producer and consumer offsets reconciled at 219.
- **LO6:** the mixed candidate failed (GX `success = false`) with 7 distinct reasons. The rechecked 75-row candidate passed GX and matched trusted Silver exactly.

### Consequences

- Dedup is a batch step after the stream; a continuous production stream would need stateful dedup with a watermark.
- Quarantine tables grow and must be retained and reviewed; they hold raw values, so access should be limited to the steward.
- The broker is unauthenticated and loopback-only by design. Exposing it beyond the runtime would require authentication and TLS first.

## D6 · Versioned serving releases with separate BI and AI grains (Day 5)

### Decision

Publish all 8 serving products together as one **release**, with a manifest of paths, Delta versions, row counts and content hashes. Switch the "latest" pointer only after every table is built and validated. Consumers read through the manifest. BI keeps one row per trip, while AI keeps one row per zone and prediction hour, using only allowlisted features available before the cutoff. Labels whose outcome is still in the future stay `UNOBSERVED` with a null value, never 0.

**Alternatives considered:** overwriting serving tables in place (a failed build would leave a half-updated release); joining raw GPS events to trips before summing fares (it multiplies revenue); filling missing future labels with 0 (it teaches a model that nothing happened).

### Reason and evidence

- **LO6/LO7:** BI reconciled to 75 trips and SAR 1,880.60 (25 per zone), and the 217 events were counted per trip before the join.
- The AI features used only data available by `2026-06-04T03:05Z` (max source availability 03:00Z), and all 3 labels stayed `UNOBSERVED`.
- **LO8:** an injected failure did not move the release pointer, and the rebuild had a new ID with identical content hashes for all 8 tables.

### Consequences

- Every release is kept, so storage grows; a retention rule for old and failed releases is needed.
- Consumers must cite a release ID, which adds a step but makes every number reproducible.
- `zone_key` is a city proxy, so the AI features are coarse; real zones would need a geography model.
