# My Masar Mini-Lakehouse project

**Author:** Raed Alokaili

> **Progress:** Days 1–4 (Bronze; Silver and dbt; Delta corrections; streaming and quality) are complete. Day 5 is not run yet; their rows below are marked *pending* and will be filled from my own runs.

## Course credit

Developed as part of **Modern Data Engineering for AI Systems (SDA-DSC-214)**, using course materials by **Meaad Al-Marri**. [SDAIA Academy](https://github.com/SDAIAAcademy). #SDAIAAcademy

Based on [the course repository](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu) and [the original Masar materials](https://github.com/almiyead-rgb/masar-modern-data-engineering).

## Business problem

Masar is a (synthetic) ride-hailing operator in Saudi cities. Trip, driver and GPS feeds arrive as files and events, and the same file can be **delivered more than once**. Trips can also **arrive late**, and fares can be **corrected** after the fact. If reports simply count what arrived, they disagree with each other.

My Day 1 run shows the first problem concretely: Bronze holds **144 trip receipts but only 72 real trips**. A report that counted rows would double both trips and revenue.

The project supplies:
- a trustworthy, auditable raw history (Bronze)
- one validated row per trip (Silver)
- business aggregates and AI/BI-ready data products (Gold)

## Architecture

```
Source files (trips.csv, drivers.csv, gps.ndjson)
   │  hash-verified against manifest.json
   ▼
Bronze  (Delta, append-only receipts + _source_file/_source_sha256/_batch_id/_ingested_at)
   ▼
Silver  (Delta via dbt: typed, deduplicated, one row per trip_id)      ← Day 2
   ▼
Gold    (city/zone/driver aggregates, AI features, BI star schema)    ← Day 5
```

- **Spark (PySpark 3.5.8)** is the compute engine. It runs `local[2]` inside a Google Colab CPU runtime and stops between labs, so compute is separate from storage.
- **Delta Lake 3.3.3** provides table storage with ACID commits, history and time travel. Bronze trips: version 0 = 72 rows, version 1 = 144 rows after the replay.
- **dbt** builds the Silver and mart models (Day 2). **Kafka** carries the streaming GPS events (Day 4). **Great Expectations** runs the quality gates (Day 4).
- **Recovery copy:** each day's full state (Delta files and logs, reports, pointers) is saved as `dayNN_handoff.zip` in Google Drive, `MyDrive/Masar_Project`. Small readable evidence goes to this repository.

My architecture and cost decisions are recorded in [DECISIONS.md](DECISIONS.md), and my benchmarks in [BENCHMARKS.md](BENCHMARKS.md).

## How to run

1. Open a day's notebook in Colab, with the runtime version set to **2026.07 (Python 3.12)** and CPU:
   - [Day 1](../day01/STUDENT.ipynb) (executed, with my outputs)
   - [Day 2](../day02/STUDENT.ipynb) (executed, with my outputs)
   - [Day 3](../day03/STUDENT.ipynb) (executed, with my outputs)
   - [Day 4](../day04/STUDENT.ipynb) (executed, with my outputs)
   - [Day 5](../day05/STUDENT.ipynb)
2. In the first cell, set `PROJECT_REPOSITORY = "Raed1231/masar-ai-data-engineering-ksu"` and run the cells in order. Setup checks the pins and installs Java 17.
3. Mount Google Drive when asked. From Day 2 on, the notebook automatically restores the previous day's `dayNN_handoff.zip` from `MyDrive/Masar_Project` when the local project has no workspace. Never rerun an earlier day over a later day's state.
4. Run the final save cell. It writes `dayNN_github.zip` (evidence for this repository) and `dayNN_handoff.zip` (full state, copied to Drive).

Course code version: upstream commit `e5d3d69`. Environment record: Python 3.12.13, OpenJDK 17.0.19, PySpark 3.5.8, delta-spark 3.3.3, dbt-core 1.9.8, dbt-spark 1.9.1, great-expectations 1.7.0, pandas 2.2.3, kafka-python 2.2.15.

## My observed results

| Stage | My observed result | Evidence path |
|---|---|---|
| Bronze | 144 trip receipts, 72 unique trips, 6 drivers, 216 GPS events; trips Delta v0 → v1 after the replay; all 7 Bronze checks true. CSV vs. Delta v0 scan on 72 equal rows: median 0.41 s vs. 2.06 s (fare total 1794.60 in both). | [Lab 01 notes](day01/LAB01_NOTES.md), [Lab 02 notes](day01/LAB02_NOTES.md), [day01 results](results/day01/) |
| Silver and dbt | 75 Silver trips, SAR 1,875.60 (72 base + 3 late; the replay added 0 trips); final Bronze 150 receipts; five scenarios matched the oracle; dbt `PASSED_DBT_NATIVE` with phase rows 72, 72, 75, 75 and 0 warnings. | [Lab 03 notes](day02/LAB03_NOTES.md), [day02 results](results/day02/) |
| Delta correction | SYN_T0001 corrected SAR 18.00 → 23.00 at revision 2; Silver stays 75 trips, SAR 1,880.60; replay and stale redelivery left the business digest unchanged; same-revision conflict and a negative-fare batch were rejected atomically; schema evolution, compaction, DELETE/RESTORE and VACUUM dry run ran on sandbox copies only. | [Lab 04 notes](day03/LAB04_NOTES.md), [day03 results](results/day03/) |
| Streaming and quality | Kafka → Delta: 219 message records, 217 distinct events (2 replays ignored, 1 late event kept); the restart reused the checkpoint with no loss or re-read. Quality: 82-row candidate rejected by policy and GX; 7 quarantined with reasons; new 75-row candidate approved (SAR 1,880.60). | [Lab 05 notes](day04/LAB05_NOTES.md), [Lab 06 notes](day04/LAB06_NOTES.md), [day04 results](results/day04/) |
| AI/BI and final release | *Pending (Day 5)* | — |

## Five daily reflections

- [Day 1 reflection](day01/REFLECTION.md)
- [Day 2 reflection](day02/REFLECTION.md)
- [Day 3 reflection](day03/REFLECTION.md)
- [Day 4 reflection](day04/REFLECTION.md)
- Day 5 reflection: `day05/REFLECTION.md` (pending)

## Governance and limitations

Full governance note: [GOVERNANCE.md](GOVERNANCE.md) (dataset and ownership, lineage and access, quality and retention).

- **Data:** the fixed synthetic dataset MASAR_SMALL_V1 (all IDs start with `SYN_`, and GPS rows carry `synthetic: true`). It contains no real personal data. The source files are kept unchanged and verified by SHA-256 against the manifest on every run.
- **Lineage:** every Bronze row records its source file, source hash, batch ID and ingestion time.
- **Executed controls so far:** manifest and file hash verification, the duplicate-batch guard, append-only Bronze writes, the Bronze verification checks, typed staging validation, conflict detection before deduplication, key-unique Silver merges, the dbt pre-merge tests, the revision-aware correction policy, Delta CHECK constraints on a sandbox copy, schema enforcement, Kafka offset reconciliation, the GX quality gate with quarantine and revalidation, and a loopback-only broker. Ownership, access and retention are documented as design decisions in GOVERNANCE.md; user authentication, TLS and row-level permissions are **not** implemented.
- **Limits:** this is a small local Spark run on Colab, not production scale. The cost figures are hypothetical teaching units, not provider prices. The scan timings come from a tiny file and do not establish a general speed ranking. No trained-model accuracy is claimed.

## Final version

Repository URL: https://github.com/Raed1231/masar-ai-data-engineering-ksu

Branch: main

Commit SHA: *to be recorded at final submission (Day 5).*
