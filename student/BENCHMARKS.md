# Benchmark evidence

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

## Day 1 · CSV vs. Delta scan (Lab 02)

### Measurement contract

| Item | Value |
|---|---|
| Input | `trips.csv` (72 rows) vs. Delta Bronze `trips` **version 0** (the same 72 rows; equal payload hashes verified) |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, OpenJDK 17.0.19, Spark 3.5.8 `local[2]`, delta-spark 3.3.3 |
| Query | `select cast(fare_sar as decimal(12,2))`, then `count(*)`, `count(fare)`, `sum(fare)` |
| Equal-result test | Each execution must return `rows=72, nonnull_fares=72, fare_total=1794.60`, compared with an independent Python oracle |
| Warm-up | 1 per variant |
| Repeats | 4 per variant, alternating order (csv→delta, delta→csv, …) |
| Caching | No explicit Spark cache (`clearCache` before timing); OS, JVM and metadata caches not controlled |
| Timing scope | Query construction, planning, Spark action and collect; excludes session startup and ingestion |

### Observed values (2026-11-30)

| Variant | Samples (s) | Median (s) | Min (s) | Max (s) |
|---|---|---|---|---|
| CSV | 0.3697, 0.5235, 0.4510, 0.1808 | **0.4103** | 0.1808 | 0.5235 |
| Delta v0 | 1.8374, 3.0633, 2.2754, 1.5047 | **2.0564** | 1.5047 | 3.0633 |

Source: `student/results/day01/day01_bronze_laqjyhld/reports/benchmark.json`.

### Hypothetical cost assumptions (kept separate from the timings)

These are teaching units (TU), not currency, and not measured.

| Scenario | Total |
|---|---|
| Always-on (720 h × 4 cores × 0.50, plus 20 storage) | 1460.00 TU |
| Scheduled (67.5 h incl. 0.25 h/day startup, plus 20 storage, plus 30 overhead) | 185.00 TU |

Break-even: 23.25 work hours per day. Source: `reports/cost_model_result.json`.

### Limits

- On a tiny file, Delta's fixed metadata work (reading `_delta_log`, resolving the snapshot, time travel to v0) dominates. That is why Delta measured slower here. Data skipping and file pruning only pay off at much larger sizes.
- Four samples on a shared Colab VM are noisy (CSV ranged from 0.18 to 0.52 s).
- A local single-machine scan cannot establish cloud cost, production scalability, or a guaranteed speed-up for either format.
