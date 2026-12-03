# My Masar Mini-Lakehouse project

**Author:** Raed Alokaili

> **Status:** all five days are complete and executed in my own Colab runs (2026-11-30 to 2026-12-03). Every stage matched the course's expected results.

## Course credit

Developed as part of **Modern Data Engineering for AI Systems (SDA-DSC-214)**, using course materials by **Meaad Al-Marri**. SDAIA Academy: https://github.com/SDAIAAcademy. #SDAIAAcademy

Based on [the course repository](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu) and [the original Masar materials](https://github.com/almiyead-rgb/masar-modern-data-engineering). My own work is:
- running and evidencing every lab
- the small code and decision tasks in each notebook
- all lab notes, reflections, decisions, benchmarks and governance in this `student/` folder

## Business problem

Masar is a synthetic ride-hailing operator in Riyadh, Jeddah and Dammam. Its trip, driver and GPS feeds arrive as files and Kafka events, and the reports built from them disagree for three reasons:

1. **Repeated deliveries.** The same trip file arrived twice: Bronze held 144 receipts for 72 real trips. GPS messages were replayed: 219 Kafka records for 217 real events.
2. **Late arrivals.** Three trips arrived after the first load and had to be added exactly once (72 → 75).
3. **Corrections.** An approved fare correction changed SYN_T0001 from SAR 18.00 to 23.00. Replaying it must not add another SAR 5.

If a report simply counts what arrived, trips and revenue are wrong. This project produces one trusted answer of **75 trips and SAR 1,880.60**, and serves it through BI tables and time-safe AI features.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/arrivals_vs_records_dark.svg">
  <img src="images/arrivals_vs_records_light.svg" width="720" alt="Grouped bar chart. Day 1 Bronze trip files: 144 rows arrived, 72 trusted trips. Day 2 Bronze after late trips: 150 rows, 75 trips. Day 4 Kafka GPS messages: 219 records, 217 distinct events. Day 4 quality candidate: 82 rows, 75 approved.">
</picture>

## Architecture

```mermaid
flowchart TB
    SRC["Source files<br/>trips · drivers · GPS · late trips · correction<br/><i>SHA-256 verified against manifest.json</i>"]
    KAFKA["Kafka 4.0.2 topic<br/><i>local broker, loopback only</i>"]

    subgraph D1["Day 1 · Bronze"]
        BRONZE[("Bronze Delta<br/>append-only receipts<br/>+ file · hash · batch · ingest time")]
    end
    subgraph D23["Days 2–3 · Silver"]
        STAGE["Typed staging<br/>conflict check"]
        SILVER[("Silver Delta<br/>1 row per trip_id · 75 trips<br/>revision-aware MERGE")]
        DBT["dbt models + 13 tests<br/><i>same rules as Spark</i>"]
    end
    subgraph D4["Day 4 · Streaming and quality"]
        STREAM["Structured Streaming<br/>one checkpoint"]
        EVENTS[("217 unique GPS events")]
        GATE{"Policy + Great<br/>Expectations gate"}
        QUAR[("Quarantine · 7 rows")]
        APPROVED[("Approved · 75 trips")]
    end
    subgraph D5["Day 5 · Serving release"]
        REL["Versioned release<br/>manifest + content hashes"]
        BI["BI: dims + fact_trips<br/>75 trips · SAR 1,880.60"]
        GOLD["Gold: zone_hourly_demand<br/>driver_daily"]
        AI["AI: cutoff-safe features<br/>labels UNOBSERVED"]
    end

    SRC --> BRONZE --> STAGE --> SILVER
    STAGE -.-> DBT
    KAFKA --> STREAM --> EVENTS
    SILVER --> GATE
    GATE -- fail --> QUAR
    GATE -- revalidated --> APPROVED
    APPROVED --> REL
    EVENTS --> REL
    REL --> BI
    REL --> GOLD
    REL --> AI
```

- **Compute:** PySpark 3.5.8 (`local[2]`) inside a Google Colab CPU runtime. It starts for each lab and stops afterwards, so compute is separate from storage. Under my cost model, scheduled compute costs 185 TU against 1,460 TU always-on ([DECISIONS.md](DECISIONS.md) D2).
- **Storage:** Delta Lake 3.3.3, which provides ACID commits, history, time travel, constraints, schema enforcement and MERGE.
- **Transformation:** dbt 1.9 (Spark session adapter) runs the same Silver rules as Spark, with 13 pre-merge tests, freshness checks and generated docs.
- **Events:** Kafka 4.0.2, a local broker on loopback only, read with Spark Structured Streaming.
- **Quality:** Great Expectations 1.7 plus the course policy (`MASAR_QUALITY_V1`).
- **Recovery copy:** each day's full state is saved as `dayNN_handoff.zip` in my Google Drive (`MyDrive/Masar_Project`). Small, readable evidence is in this repository under [results/](results/).

Decisions and trade-offs: [DECISIONS.md](DECISIONS.md) (D1–D6). Benchmarks: [BENCHMARKS.md](BENCHMARKS.md). Governance: [GOVERNANCE.md](GOVERNANCE.md).

## How to run

Run the days **in order**; each day restores the previous day's state.

1. Open the day's notebook in Colab. In Runtime → Change runtime type, set **CPU** and runtime version **2026.07 (Python 3.12)**. The newer default Python 3.13 is rejected by the setup check.
   - [Day 1](../day01/STUDENT.ipynb)
   - [Day 2](../day02/STUDENT.ipynb)
   - [Day 3](../day03/STUDENT.ipynb)
   - [Day 4](../day04/STUDENT.ipynb)
   - [Day 5](../day05/STUDENT.ipynb)
   
   All five are executed, with my outputs.
2. In the first cell set `PROJECT_REPOSITORY = "Raed1231/masar-ai-data-engineering-ksu"`, then run the cells top to bottom. Setup installs the pinned packages and Java 17.
3. When asked, allow Google Drive. From Day 2 on, the notebook restores `day(N-1)_handoff.zip` from `MyDrive/Masar_Project` into a separate workspace. If the mount fails with `mount failed`, run the cell again; this happened to me on Days 4 and 5 and the retry worked. Never rerun an earlier day over a later day's state.
4. Day 4 starts and stops a local Kafka broker inside the runtime; nothing is needed on your laptop.
5. Run the final save cell. It writes `dayNN_github.zip` (small evidence for this repository) and `dayNN_handoff.zip` (full state, copied to Drive).

**Environment record:** Python 3.12.13, OpenJDK 17.0.19, PySpark 3.5.8, delta-spark 3.3.3, dbt-core 1.9.8, dbt-spark 1.9.1, great-expectations 1.7.0, pandas 2.2.3, kafka-python 2.2.15, Kafka 4.0.2. Course code version: upstream commit `e5d3d69`. Dataset: MASAR_SMALL_V1, manifest SHA-256 `20a7e45bed2980b9394c10e8532da3b9f40f614366bb2df26a88610253e768e3`.

## My observed results

| Stage | My observed result | Evidence path |
|---|---|---|
| Bronze | 144 trip receipts, 72 unique trips, 6 drivers, 216 GPS events; trips Delta v0 → v1 after the replay; all 7 Bronze checks true. CSV vs. Delta v0 scan on 72 equal rows: median 0.41 s vs. 2.06 s (fare total 1794.60 in both). | [Lab 01 notes](day01/LAB01_NOTES.md), [Lab 02 notes](day01/LAB02_NOTES.md), [day01 results](results/day01/) |
| Silver and dbt | 75 Silver trips, SAR 1,875.60 (72 base + 3 late; the replay added 0 trips); final Bronze 150 receipts; five scenarios matched the oracle; dbt `PASSED_DBT_NATIVE` with phase rows 72, 72, 75, 75 and 0 warnings. | [Lab 03 notes](day02/LAB03_NOTES.md), [day02 results](results/day02/) |
| Delta correction | SYN_T0001 corrected SAR 18.00 → 23.00 at revision 2; Silver stays 75 trips, SAR 1,880.60; replay and stale redelivery left the business digest unchanged; same-revision conflict and a negative-fare batch were rejected atomically; schema evolution, compaction, DELETE/RESTORE and VACUUM dry run ran on sandbox copies only. | [Lab 04 notes](day03/LAB04_NOTES.md), [day03 results](results/day03/) |
| Streaming and quality | Kafka → Delta: 219 message records, 217 distinct events (2 replays ignored, 1 late event kept); the restart reused the checkpoint with no loss or re-read. Quality: 82-row candidate rejected by policy and GX; 7 quarantined with reasons; new 75-row candidate approved (SAR 1,880.60). | [Lab 05 notes](day04/LAB05_NOTES.md), [Lab 06 notes](day04/LAB06_NOTES.md), [day04 results](results/day04/) |
| AI/BI and final release | 8 products / 8 CSV exports in release `cc2f6428…`; BI reconciles to 75 trips, SAR 1,880.60 (25 per zone); 217 GPS events counted per trip before the join; 3 AI feature rows (cutoff 2026-06-04T03:05Z, `completed_trips_24h` = 8, 8, 8) and 3 labels left `UNOBSERVED` (null, not zero); an injected build failure left the previous release intact and the rebuild was content-identical; all 16 serving checks and 4 recovery checks true. | [Lab 07 notes](day05/LAB07_NOTES.md), [Lab 08 notes](day05/LAB08_NOTES.md), [day05 results](results/day05/) |

### Results in pictures

Every chart below is drawn from my own committed run reports by [images/make_charts.py](images/make_charts.py) (run `python student/images/make_charts.py` from the repository root to rebuild them).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/silver_scenarios_dark.svg">
  <img src="images/silver_scenarios_light.svg" width="720" alt="Line chart of the five Day 2 delivery scenarios. Bronze receipts: 144, 144, 147, 147, 150. Silver trips: 72, 72, 75, 75, 75.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/kafka_phases_dark.svg">
  <img src="images/kafka_phases_light.svg" width="720" alt="Line chart of the four Day 4 Kafka phases. Kafka records: 216, 216, 218, 219. Distinct events: 216, 216, 216, 217.">
</picture>

The quality gate on Day 4 never promotes part of a failed batch:

```mermaid
flowchart LR
    T[("Trusted Silver<br/>75 rows")] --> C["Candidate<br/>82 rows"]
    B["quality_cases.csv<br/>7 defective rows"] --> C
    C --> G{"Policy +<br/>Great Expectations"}
    G -- "FAIL: whole candidate rejected" --> Q[("Quarantine<br/>7 rows + reason codes")]
    G -- "accepted rows only" --> N["NEW candidate<br/>75 rows"]
    N --> G2{"Revalidate<br/>Policy + GX"}
    G2 -- PASS --> A[("Approved<br/>75 rows · SAR 1,880.60")]
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/fare_by_zone_dark.svg">
  <img src="images/fare_by_zone_light.svg" width="720" alt="Bar chart of Day 5 BI fare by zone. Z_DAMMAM 25 trips SAR 670.40, Z_JEDDAH 25 trips SAR 625.20, Z_RIYADH 25 trips SAR 585.00; total SAR 1,880.60.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/scan_timings_dark.svg">
  <img src="images/scan_timings_light.svg" width="720" alt="Dot plot of Day 1 scan times on the same 72 trips. CSV samples 0.37, 0.52, 0.45, 0.18 seconds, median 0.41. Delta version 0 samples 1.84, 3.06, 2.28, 1.50 seconds, median 2.06.">
</picture>

## Five daily reflections

- [Day 1 reflection](day01/REFLECTION.md): 144 receipts vs. 72 trips, and why Bronze keeps both.
- [Day 2 reflection](day02/REFLECTION.md): why replaying late data keeps Silver at 75.
- [Day 3 reflection](day03/REFLECTION.md): why a replayed correction stays SAR 23, not SAR 28.
- [Day 4 reflection](day04/REFLECTION.md): what must happen before 75 of 82 rows can be approved.
- [Day 5 reflection](day05/REFLECTION.md): why 75 fact rows vs. 3 feature rows is not data loss.

## Governance and limitations

Full governance note: [GOVERNANCE.md](GOVERNANCE.md). It covers dataset and ownership, lineage from source to serving, access per layer, quality, and retention.

- **Data:** the fixed synthetic dataset MASAR_SMALL_V1 (all IDs start with `SYN_`, and GPS rows carry `synthetic: true`). It contains no real personal data. The source files are unchanged and verified by SHA-256 on every run.
- **Executed controls:**
  - manifest and file hash checks
  - append-only Bronze with a duplicate-batch guard
  - typed staging, and conflict detection before deduplication
  - key-unique Silver MERGE, and the revision-aware correction policy
  - dbt pre-merge tests, Delta CHECK constraints and schema enforcement (on sandbox copies)
  - Kafka offset reconciliation
  - the GX quality gate with quarantine and revalidation
  - versioned serving releases with content hashes
  - feature availability checks, with no fabricated labels
  - a loopback-only broker
- **Not implemented:** user authentication, TLS, multi-user or row-level permissions, real VACUUM deletion. These are recorded as design decisions only.
- **Limits:**
  - This is a small single-machine Spark run in Colab, not production scale.
  - Cost figures are hypothetical teaching units.
  - The scan timings are from a tiny file and do not rank formats.
  - Streaming dedup is a batch step after the stream.
  - `zone_key` is a city proxy.
  - No model was trained, so no accuracy is claimed.
  - The Day 5 recovery ran in the same Spark session, not a fresh environment.
- **Known environment issue:** the Colab Drive mount timed out once on Day 4 and once on Day 5 (`mount failed`). Re-running the cell fixed it with no effect on the data.

## Final version

Repository URL: https://github.com/Raed1231/masar-ai-data-engineering-ksu

Branch: `main`

Commit SHA: the full SHA of the final commit on `main` is sent in the private submission message, as the submission guide asks. A commit cannot contain its own SHA.
