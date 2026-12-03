# Day 5 reflection

**Author:** Raed Alokaili

## Question

Your BI fact table has 75 rows, while the AI feature table has three. Does this show that 72 trips were lost? Explain what a row represents in each table.

## My first answer

No, no trips were lost. The two tables have different grains. In bi.fact_trips one row is one trip, so 75 rows means 75 trips. In ai.zone_hourly_features one row is one zone at one cutoff for one prediction hour, and there are three zones, so three rows is correct. Each feature row summarises many trips, for example completed_trips_24h counts the trips that zone finished in the 24 hours before the cutoff. Comparing row counts across different grains does not measure loss; the trip totals have to be reconciled instead.

## Evidence from my run

Lab 08 in outputs/day05_metrics.json: table_counts bi.fact_trips 75 and ai.zone_hourly_features 3; trip_count 75 and total_fare_sar 1880.60. BI summary per zone was 25 trips each for Z_DAMMAM, Z_JEDDAH and Z_RIYADH. Selected feature completed_trips_24h was 8, 8, 8 for the three zones at cutoff 2026-06-04T03:05:00Z.

## What I corrected after discussion

My first answer matches the model answer: the row counts differ because each table has a different grain, not because trips were lost. One addition: the feature counts (8 per zone, 24 in total) are also smaller than 75 on purpose. Only trips that ended inside the 24-hour window before the cutoff count, and trips from earlier days fall outside it.
