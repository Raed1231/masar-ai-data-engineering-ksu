# Day 4 — Lab 05 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-12-02.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 05 · Kafka streaming into Delta with restart and replay (LO5, LO8) |
| Run date | 2026-12-02 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `a46ecad` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, OpenJDK 17, PySpark 3.5.8 with spark-sql-kafka, delta-spark 3.3.3, local Kafka broker 4.0.2 (KRaft, `127.0.0.1:9092`, loopback only) |
| Dataset | MASAR_SMALL_V1, manifest SHA-256 `20a7e45b…e768e3` |
| Input state | Restored my own `day03_handoff.zip` from Drive (`RESTORED_IN_SEPARATE_WORKSPACE`, 1,067 files), workspace `outputs/day01_bronze_laqjyhld` |
| Streaming run | run ID `a8857447b3ea45148e51305da7b8ffd8`, topic `masar-day04-a8857447…`, checkpoint `checkpoints/day04/gps_a8857447…` |

## What ran

1. Setup, then Drive mount and restore. The first mount attempt failed with `ValueError: mount failed`, a Drive authorization timeout. Re-running the cell mounted Drive and restored Day 3 normally.
2. `start_kafka(ROOT)` returned `STARTED_HEALTHY_LOCAL_BROKER` (pid 3792) after a readiness check through Kafka's API.
3. `run_stream_lab`. A Spark Structured Streaming query read the topic into a raw Delta table across four phases. Then I deduplicated on `event_id` into `mini_lakehouse/silver/gps_events_day04/<run_id>`.
4. My task: `event_key = "event_id"`, counting distinct business-event keys.
5. After Lab 06, `stop_kafka(ROOT)` stopped the broker; `pgrep` found no broker process afterwards.

## Evidence and interpretation

| Phase | What was published before it | Transport records (topic, partition, offset) | Distinct `event_id` | Query ID / run ID |
|---|---|---|---|---|
| base | `gps.ndjson`: 216 events | 216 | 216 | `725f640f` / `cc906029` |
| restart | nothing new; same checkpoint | 216 | 216 | `725f640f` / `698d9773` |
| replay | `gps_replay.ndjson`: 2 already-seen events | **218** | **216** | `725f640f` / `00d5c683` |
| late | `gps_late.ndjson`: 1 new late event | **219** | **217** | `725f640f` / `b5b5143c` |

The final counts match `day04/README.md`: **219 message records, 217 distinct events**. My task printed `Distinct business-event keys: 217`.

**Restart:** the same query identity (`725f640f`) resumed from the same checkpoint with a new run ID and read **0** new rows. The checkpoint remembers the committed offsets, so nothing was re-read or lost.

**Replay:** the two replayed messages got *new* Kafka offsets (so 218 transport keys), but they carry existing `event_id`s with identical payloads, so the business-event count stayed 216. Transport identity is (topic, partition, offset); business identity is `event_id`.

**Late event:** `SYN_E_LATE001` arrived last and was kept (217).

All 13 checks were true:
- `phase_transport_counts`
- `phase_event_counts`
- `transport_keys_always_unique`
- `restart_same_query_identity`
- `restart_new_execution_ids`
- `checkpoint_same_for_all_phases`
- `actual_checkpoint_files_present`
- `producer_consumer_offsets_reconcile`: every acknowledged producer offset appears exactly once in Delta, 219 in total.
- `source_json_text_preserved`
- `event_content_matches_source`
- `unique_events_delta_readback`
- `all_events_link_to_trusted_trips`: every event's `trip_id` exists in the corrected Day 3 Silver.
- `late_event_retained`

**What it does not prove:** crash-recovery stress, broker failover, distributed deployment, or watermark-based event-time handling. The restart was a controlled stop and start inside one session.

## Monitoring observation (incident-style note)

- **Source:** local Kafka topic for this run. **Last successful phase:** `late`.
- **Measure:** 219 receipts vs. 217 events, as expected. The 2 extra records are the deliberate replay, not data loss or corruption.
- **Classification:** delivery (duplicate redelivery), handled by the `event_id` dedup rule. No environment or data failure.
- **Environment incident:** the first Drive mount timed out (`mount failed`). Re-running the restore cell fixed it. It did not affect data, because the restore runs into a separate workspace.

## Rerun and recovery

- Re-running the whole streaming cell starts a **new** experiment, with a new topic, checkpoint and run ID. It is not a resume.
- If the runtime is deleted, the broker and topic are lost. Restore the end of Day 3 and start a fresh Day 4 namespace; never attach an old checkpoint to a new empty topic.
- The handoff saves the Delta outputs and reports, not the broker process. Day 5 reads saved tables only.

## Decision and next step

Count business events by `event_id`, and keep every transport record (topic, partition, offset) in the raw table for audit. One limitation: dedup here is a batch `dropDuplicates` after the stream. A production stream would need stateful dedup with a watermark to bound state.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
