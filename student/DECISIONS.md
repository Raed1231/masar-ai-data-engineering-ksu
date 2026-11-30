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
