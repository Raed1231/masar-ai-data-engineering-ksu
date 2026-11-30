# Day 2 reflection

**Author:** Raed Alokaili

## Question

Silver contains 75 trips after three late arrivals. If you deliver the same late file again, should Silver contain 78 trips? Explain the key used by your pipeline.

## My first answer

No, Silver should stay at 75. My pipeline keys Silver on trip_id. The replayed late file carries the same three trip_ids, SYN_LATE001 to SYN_LATE003, with identical business values, so the merge only inserts trip_ids that are not already in Silver. The replay adds receipts to Bronze, not business trips. If a replay carried different values for the same trip and revision, it would be rejected as a conflict instead of being counted again.

## Evidence from my run

Lab 03b scenarios in reports/day02_silver.json: late_batch 147 receipts and 75 Silver trips; same_batch_retry 147 and 75; intentional_redelivery as late_replay_004 150 receipts and still 75 Silver trips with the same business digest, Silver Delta version stayed 1. dbt phases late and late_replay were both 75 rows, SAR 1875.60.

## What I corrected after discussion

My first answer matches the model answer: 75, because the key-based merge keeps one approved row per trip_id. One point I would add: the fixed batch guard matters too. Retrying the same batch ID late_003 was a checked no-op, so Bronze stayed at 147. Only a new batch ID, late_replay_004, is treated as an intentional redelivery that adds receipts.
