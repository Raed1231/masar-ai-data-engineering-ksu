# Day 4 — Lab 06 evidence notes

**Author:** Raed Alokaili

[Course home](https://github.com/almiyead-rgb/masar-ai-data-engineering-ksu)

**Status: COMPLETED** with observed evidence from my own Colab run on 2026-12-02.

## Identity

| Item | Value |
|---|---|
| Lab | Lab 06 · Quality gate, quarantine and revalidation (LO6, LO8) |
| Run date | 2026-12-02 |
| Code version | Fork `Raed1231/masar-ai-data-engineering-ksu`, `main` at `a46ecad` |
| Environment | Google Colab CPU, runtime 2026.07, Python 3.12.13, PySpark 3.5.8, delta-spark 3.3.3, great-expectations 1.7.0 |
| Policy | `config/day04_policy.json` (`MASAR_QUALITY_V1`, promotion = `FAIL_WHOLE_CANDIDATE_THEN_REVALIDATE_NEW_CANDIDATE`) |
| Quality run ID | `2e34af837ffb43dfbb0399ac60bafae6` |

## What ran

`run_quality_lab` did the following:
1. Validated trusted Silver (75 rows) with both the course policy and Great Expectations (GX).
2. Built a mixed **candidate** of 75 trusted rows plus 7 rows from `quality_cases.csv` and validated it.
3. Wrote the rejected rows, with reasons, to a quarantine Delta table.
4. Built a **new** candidate from only the accepted rows and validated it again before writing the approved table.

GX generated Data Docs for all three validations.

## Evidence and interpretation

| Validation | Rows | Policy | GX `success` |
|---|---|---|---|
| Trusted Silver (baseline) | 75 | pass | **true** |
| Mixed candidate | **82** | **reject whole candidate** | **false** |
| Rechecked new candidate | 75 | pass | **true** |

**Quarantine (7 rows, one reason each):**

| trip_id | reason code | cause in source row |
|---|---|---|
| *(empty)* | `MISSING_TRIP_ID` | no business key |
| `SYN_BAD002` | `INVALID_FARE` | fare −5.00 |
| `SYN_BAD003` | `UNKNOWN_DRIVER` | `SYN_D999` is not in drivers.csv |
| `SYN_BAD004` | `INVALID_TIMESTAMP` | `not-a-timestamp` |
| `SYN_BAD005` | `INVALID_DURATION` | end time before start time |
| `SYN_BAD006` | `INVALID_DISTANCE` | distance 0.00 |
| `SYN_BAD007` | `INVALID_CITY` | `UnknownCity` |

Each quarantine row keeps the full raw business JSON, the rule version and the candidate path, so a steward can trace why it was rejected.

**Final metrics:** `candidate_rows = 82`, `quarantined_rows = 7`, `approved_rows = 75`, `total_fare_sar = 1880.60`. These match `day04/README.md` (82 → rejected, 7 / 75). The approved table has the **same business contents** as trusted Silver, and trusted Silver itself was not modified.

**Rejected-row rate** for the mixed candidate: 7 / 82 = **8.54 %**. The whole candidate still fails: the policy does not promote a batch because "most rows passed".

**Monitoring signals** (fixed scenario clock `2026-06-04T03:04:00Z`, not live time):
- Source-event freshness: 33,540 s (9 h 19 min) against a 43,200 s limit, so **PASS**.
- Delivery freshness: 240 s against a 300 s limit, so **PASS**.
- City distribution: Dammam, Jeddah and Riyadh each have 25 in both baseline and approved. Total variation distance = 0.0 against a 0.10 warning threshold, so **PASS**. This is a fixture diagnostic, not a statistical test.

All 9 checks were true:
- `trusted_and_rechecked_pass_gx`
- `mixed_candidate_fails_gx`
- `native_mixed_counts`
- `native_reasons_match_reference`
- `failed_candidate_not_promoted`
- `quarantine_delta_readback`
- `approved_readback_same_business_contents`
- `source_silver_untouched`
- `data_docs_exist_for_all_three_cases`

**What it does not prove:** production-scale quality performance, enforced permissions, or legal compliance.

## Incident-style note

- **Run:** `2e34af83…`. **Source:** mixed candidate (trusted Silver + `quality_cases.csv`). **Last successful step:** rechecked candidate approved.
- **Observed vs. expected:** 7 of 82 rows violate 7 different rules, which is what the fixture is designed to produce.
- **Classification:** data quality. **Decision:** reject the candidate, quarantine the 7 rows with reasons, keep the last trusted output, and approve only a newly validated 75-row candidate.

## Rerun and recovery

Every run creates new candidate, quarantine and approved paths under its own run ID, so earlier evidence is never overwritten. If a rule changes, the fix is to revalidate a **new** candidate, not to edit the failed one or delete the quarantine.

## Decision and next step

The promotion rule is "fail the whole candidate, then revalidate a new one". Filtering the bad rows out of a failed batch and publishing the remainder directly would skip the second validation and lose the audit trail. One limitation: this gate runs as a batch step; a real pipeline would also alert an owner and track quarantine volume over time.

## Daily question

Keep your daily question answer in `REFLECTION.md` in this same folder. Use this lab note for the evidence and interpretation requested above.
