# Day 1 reflection

**Author:** Raed Alokaili

## Question

Bronze contains 144 trip receipt rows, but only 72 unique trip IDs. How many business trips do you have, and why should the raw receipt history be retained?

## My first answer

I observed 72 business trips, not 144. The same trips.csv was delivered twice as batches base_001 and replay_002, so every trip_id appears exactly twice in Bronze. Bronze must keep both receipts with _batch_id, _source_file, _source_sha256 and _ingested_at so we can prove what arrived and when, audit or replay a delivery, and let Silver pick one business row per trip_id with an explicit rule instead of silently losing history.

## Evidence from my run

Bronze cell output: bronze_trip_receipts=144, unique_trips=72, drivers=6, gps_events=216. The ingest log shows trips replay_002 appended 72 rows, total_rows 144 at Delta version 1. The checks two_trip_deliveries and business_trip_count_unchanged were both true in reports/bronze.json.

## What I corrected after discussion

My first answer matches the model answer: 72 distinct trips delivered twice, with the 144 receipts kept so that arrivals stay explainable. One addition after reading it: the deduplication rule belongs in Silver, not Bronze. Bronze should stay a faithful record of every delivery, even when two deliveries are identical (as here, where both carry the same source SHA-256).
