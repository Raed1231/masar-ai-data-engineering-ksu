# Day 5 — Lab 08 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-12-03.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 08 · Consume BI and AI outputs (LO6, LO7, LO8) |
| Run date | 2026-12-03 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `4851ef0` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, PySpark 3.5.8, delta-spark 3.3.3 |
| Source release | `cc2f6428734346248755ca07a33cb105` (from Lab 07) |
| Export run ID | `12960e99e0954836b91d9636f10decc7` |

## What ran

`run_serving_lab` did the following:
1. Read the pinned release manifest and each product at its recorded Delta version.
2. Exported one CSV per product and read every CSV back to compare it with the source rows.
3. Ran the real Spark SQL consumer `day05/sql/bi_zone_summary.sql` over the pinned `bi.fact_trips` version.
4. Validated all 8 product contracts.

My task: `feature_name = "completed_trips_24h"`. I read that historical feature for all three zones, and computed `trip_count`, `total_fare_sar`, `gps_events` and `unobserved_labels` from the fact and label tables.

## Evidence and interpretation

**Final metrics** (`outputs/day05_metrics.json`): 8 products / 8 CSV exports, `trip_count = 75`, `total_fare_sar = 1880.60`, `gps_events = 217`, `unobserved_labels = 3`. These match all expected values in `day05/README.md`.

**CSV exports** (rows, SHA-256 prefix):
- `ai.zone_hourly_features`: 3, `0bce91681e3d`
- `ai.zone_hourly_labels`: 3, `61129cd8f14c`
- `bi.dim_date`: 3, `b933df8ba2ca`
- `bi.dim_driver`: 6, `0c4b737144b0`
- `bi.dim_zone`: 3, `11c1fc64c1d1`
- `bi.fact_trips`: 75, `16c8ac0b82e9`
- `gold.driver_daily`: 18, `1d4413d637e0`
- `gold.zone_hourly_demand`: 75, `fa7c78859946`

Each CSV was read back and matched its source rows exactly. `None` is written as an empty field.

**BI reconciliation** (Spark SQL over the pinned fact version):

| zone_key | trips | fare (SAR) |
|---|---|---|
| Z_DAMMAM | 25 | 670.40 |
| Z_JEDDAH | 25 | 625.20 |
| Z_RIYADH | 25 | 585.00 |
| **Total** | **75** | **1,880.60** |

The BI totals equal the trusted Silver totals from Day 3 and Day 4, including the SYN_T0001 correction (+5.00) applied once.

**GPS events:** events are counted **per trip before the join** (`events_aggregated_before_join = true`). The sum is 217, matching Day 4's distinct events. Joining raw events to trips first would repeat each fare once per event and inflate revenue. The three late trips have `gps_event_count = 0`.

**AI features (time-aware):**
- Cutoff `as_of_utc = 2026-06-04T03:05:00Z`, predicting `2026-06-04T04:00:00Z`.
- History window `[2026-06-03T03:05:00Z, cutoff)`.
- `max_source_available_at_utc = 2026-06-04T03:00:00Z`, which is before the cutoff, so no future data leaks in.
- Example for Z_DAMMAM: `completed_trips_24h = 8`, `avg_duration_seconds_24h = 1470.00`, `history_available = true`.
- My selected feature for the three zones: `[8, 8, 8]`.
- The model inputs are limited to the allowlist `zone_key, completed_trips_24h, avg_duration_seconds_24h, history_available`. No trip or driver IDs, raw GPS or future values.

**AI labels:** all 3 rows have `label_status = UNOBSERVED`, `target_trip_count = None`, `label_available_at_utc = None`. The prediction hour has not happened yet, so its true value is **unknown, not zero** (`label_status: UNOBSERVED_NOT_ZERO`). Writing 0 would teach a model that no trips occurred.

All 16 checks were true:
- The 8 `*_schema_and_keys` checks, one per product.
- `fact_grain_75`
- `foreign_keys_valid`
- `gold_fact_totals_match`
- `events_aggregated_before_join`
- `group_grains_reconcile`
- `labels_not_fabricated`
- `feature_availability_checked`
- `feature_label_keys_aligned`

**What it does not prove:** model training or accuracy, a Power BI connector run, public deployment, or full course approval.

## Rerun and recovery

A rerun creates a new export ID and new CSV files for the same pinned release; the row counts and content must be identical. Consumers should cite the release ID (`cc2f6428…`) and its manifest hash, not a folder path.

## Decision and next step

BI and AI read the **same** release, so their numbers come from one version of the truth. The BI fact table keeps one row per trip (75), while the AI tables keep one row per zone and prediction hour (3), because they answer different questions. One limitation: `zone_key` is a city proxy (3 zones), not real service zones, so the AI features are very coarse.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
