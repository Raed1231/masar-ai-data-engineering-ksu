# Day 3 reflection

**Author:** Raed Alokaili

## Question

A fare was corrected from SAR 18 to SAR 23. If the same approved revision arrives again, should it become SAR 28? Explain why.

## My first answer

No, it should stay SAR 23. The correction is a replacement value for SYN_T0001 at source_revision 2, not an amount to add. When the same revision arrives again with the identical payload, the revision policy keeps the existing row, so the fare stays 23.00 and the total stays 1880.60. Only a higher revision may update the trip, a lower revision is ignored, and the same revision with a different payload is rejected before MERGE.

## Evidence from my run

Lab 04a in reports/day03_transactions.json: SYN_T0001 fare SAR 23.00, 75 Silver trips, total SAR 1880.60. Business digest after the correction, after the replay and after the stale redelivery was the same 1321d375742d806a, at Delta versions 2, 3 and 4. A same-revision conflict with fare 24.00 was rejected.

## What I corrected after discussion

My first answer matches the model answer: the replay must not add another SAR 5. One detail I noticed in my own evidence: the replay still wrote a MERGE commit (version 3) even though no value changed. So "unchanged" means the business content and digest are unchanged, not that the Delta version number stays the same.
