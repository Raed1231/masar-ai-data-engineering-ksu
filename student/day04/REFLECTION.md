# Day 4 reflection

**Author:** Raed Alokaili

## Question

A candidate contains 82 rows and fails validation because seven rows are invalid. What must happen before the remaining 75 rows can be approved?

## My first answer

The failed 82-row candidate must not be promoted, even partly. The 7 bad rows go to quarantine with their reason codes and raw values, and the failed candidate is kept as evidence. Then a new candidate containing only the 75 accepted rows has to be built and validated again with the same policy and Great Expectations. Only if that new candidate passes can it be written as the approved table, while trusted Silver stays unchanged.

## Evidence from my run

Lab 06 in reports/day04_quality_latest.json: candidate_rows 82, quarantined_rows 7 with reasons MISSING_TRIP_ID, INVALID_FARE, UNKNOWN_DRIVER, INVALID_TIMESTAMP, INVALID_DURATION, INVALID_DISTANCE and INVALID_CITY. GX success was true, false, true for trusted, mixed and rechecked. approved_rows 75, total SAR 1880.60.

## What I corrected after discussion

My first answer matches the model answer: reject the whole candidate, quarantine with reasons, and revalidate a separate clean candidate before approval. One thing I would add: the 8.54% rejection rate does not change the decision. Even a small share of bad rows fails the whole batch under this policy.
