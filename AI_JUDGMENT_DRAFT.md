# AI Judgment: Zippto Project (DRAFT)

## Where AI assisted
- Python/Pandas cleaning scripts, SQL analysis structure, experiment significance tests, Streamlit dashboard code and debugging guidance.
- Explanations of effect size, confidence interval and contribution margin versus frequency.

## Verified against actual execution
- User reran calculations locally and supplied terminal outputs; 316,981 cleaned orders, 29,343 launch night orders and 42,000 experiment assignments.
- Verified free-delivery frequency lift 14.85%, statistically significant, while conversion difference p=0.3773 was not significant.
- Screenshot confirmed `clean_orders.csv` loaded into Streamlit with 316,981 rows and 21 columns.

## Important AI error: timestamp timezone
- AI initially assumed `experiment_assignment.assigned_at` was UTC and converted a date-only `2026-09-28` to 05:30 IST.
- This wrongly excluded 581 night orders as pre-assignment and changed frequency results.
- Inspection of raw assignment values showed date-only `2026-09-28`, no timezone, same for all participants.
- Corrected working convention: assignment effective from midnight IST on 28 September, consistent with the challenge launch. Restored all 29,343 experiment night orders.
- Lesson: do not infer timezones from missing timezone suffixes; validate data definitions and compare raw records before coding conversions.

## Still requiring independent audit
- Refund/discount accounting and cost model; pre-experiment mobility/balance; AOV inference and any claim that an observed decline is *caused by* novelty.
- Manually verify each final chart denominator and verify whether data files can be publicly published.

## Responsible-use statement
AI generated suggestions were treated as hypotheses and checked against source data and execution outputs. Analysts retain responsibility for correctness, business interpretation and final submission.
