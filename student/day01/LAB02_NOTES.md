# Day 1 — Lab 02 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-11-30.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 02 · Cost and local scan evidence (LO2, LO8) |
| Run date | 2026-11-30 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `e5d3d69` |
| Environment | Google Colab CPU (runtime 2026.07), Python 3.12.13, OpenJDK 17.0.19, Spark 3.5.8 local[2], delta-spark 3.3.3 |
| Dataset | MASAR_SMALL_V1, manifest SHA-256 `20a7e45b…e768e3` |
| Workspace | `outputs/day01_bronze_laqjyhld` (the Bronze workspace from Lab 01) |

## What ran

The Lab 02 cell in `day01/STUDENT.ipynb`:
1. `cost_report()`, which wrote `reports/cost_model_result.json`.
2. `benchmark(spark, SOURCE, WORK, repetitions=4)`, which wrote `reports/benchmark.json` and the query plans `reports/plans/csv.txt` and `reports/plans/delta_v0.txt`. `validate_stage_result("lab02_scan", …)` passed.
3. `record_metrics`, which wrote `outputs/day01_metrics.json`.

## Evidence and interpretation

### Cost model (hypothetical teaching units, TU, not currency)

**Assumptions:**
- 30 days, 24 h available per day
- 4 cores at 0.50 TU per core-hour
- 100 GiB storage at 0.20 TU per GiB-month
- 2 work hours per day plus 0.25 h startup overhead per day
- Scheduled extra 30 TU per month (orchestration overhead); always-on extra 0

| Scenario | Hours | Compute | Storage | Total |
|---|---|---|---|---|
| Always-on | 720 | 1440.00 | 20.00 | **1460.00 TU** |
| Scheduled | 67.50 | 135.00 | 20.00 (+30 overhead) | **185.00 TU** |

Difference: **1275 TU** (an 87.3% reduction). Break-even: **23.25 work hours per day**.

**Counterexample:** at 23.75 work hours per day, scheduled costs 1490 TU against 1460 TU always-on, so it becomes 30 TU *more* expensive. A near-continuous workload (for example a streaming job) reverses the decision. The overhead assumptions matter as well: a higher fixed scheduling cost or a longer startup lowers the break-even point.

**What this proves:** only the arithmetic consequence of the stated assumptions. The model **excludes** provider prices, tax, egress, request fees, latency SLAs and production sizing.

### Scan benchmark (real Spark actions)

- **Equal populations:** the CSV file and Delta Bronze **version 0** (the original 72 rows, not the 144-row replay state) have identical payload hashes.
- **Same query and same result:** `count(*)`, `count(fare)` and `sum(fare)` both returned `rows = 72`, `nonnull_fares = 72`, `fare_total = 1794.60`, matching an independent Python oracle.
- **Protocol:** 1 warm-up per variant, 4 timed repetitions each, alternating execution order, no explicit Spark cache.

| Variant | Samples (s) | Median | Min | Max |
|---|---|---|---|---|
| CSV | 0.370, 0.524, 0.451, 0.181 | **0.410 s** | 0.181 | 0.524 |
| Delta v0 | 1.837, 3.063, 2.275, 1.505 | **2.056 s** | 1.505 | 3.063 |

**Interpretation:** on this 72-row file, Delta was about 5× *slower* than reading the CSV directly. That is expected at this size. A Delta read first resolves the transaction log and snapshot (`_delta_log`) and time-travels to `versionAsOf 0`; that fixed metadata cost dominates when the data is only a few KB. Delta's benefits (ACID commits, time travel, data skipping, schema enforcement) do not show up as speed on a tiny file. The saved query plans (`reports/plans/*.txt`) show the same aggregate over different scan sources.

**What it does not prove:** any general ranking of CSV vs. Delta, cloud cost, or distributed scalability. With repeated local reads, OS, JVM and metadata caches were not controlled.

## Rerun and recovery

Timings change on every run; the aggregate (72 / 72 / 1794.60) and the payload hashes must not change. A rerun compares content equality, not identical timings. The benchmark always reads Delta version 0, so later appends do not change the population being compared.

## Decision and next step

For the Masar batch workload (about 2 h of work per day), **scheduled compute** is cheaper under these assumptions, and I keep **Delta** for Bronze because of history and auditability, not speed. I would revisit the cost choice if the workload approached the 23.25 h/day break-even, or if a latency SLA required an always-on cluster. Full measurements are in `../BENCHMARKS.md`.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
