## Summary
Rework 1 of r08 (same-turn conclusions). The question: does a bounded same-turn reasoner pass (flag same_turn_reasoning, scoped to the new note's items, hard-killed at a 3 s cap) get derived conclusions admitted on the turn they are derived, without costing too much latency? Answer: no. The drop rule as written (drop if on-time admission moves <10% or p95 turn time rises >3 s) says DROP, in both replicates. On-time admission moved 0.0% (a: 0/292 on time in both arms; b: 0/291 in both arms). Every same-turn pass (270/270 across on_a and on_b) was killed at the cap (p95 waited 3.05 s, max 3.16 s), finished 0 times and admitted nothing. p95 turn time went up by 2.87 s (a) and 2.94 s (b), so the latency limit alone was nearly hit too. The flag stays off by default. Nothing is open for a decision.

## Numbers (135 turns per arm, 0 errors, parse calls 0: semparse_feed off, cached parse)
| arm | t_p50 s | t_p95 s | t_max s | derived | on-time | late | never | shown top15 |
|---|---|---|---|---|---|---|---|---|
| off_a | 3.02 | 5.88 | 7.24 | 292 | 0 | 292 | 0 | 1 |
| on_a | 5.91 | 8.75 | 9.44 | 292 | 0 | 292 | 0 | 1 |
| off_b | 2.86 | 5.77 | 6.10 | 291 | 0 | 291 | 0 | 1 |
| on_b | 5.85 | 8.71 | 9.47 | 291 | 0 | 291 | 0 | 1 |

Same-turn attempts (results/rw1/same_turn_rows): on_a and on_b each 135 launched, 135 killed, 0 finished, 0 admitted.

## Blinded C/U/W on the seeded 40 per arm
The per-arm seeded 40 sample ids were identical off/on within a replicate (sampling is seeded on the ids). Text was recovered for 158/160 rows (61 unique conclusions). These were shuffled (seed 7) under B-ids with the arm hidden, labelled, then unblinded. C = specific, checkable, usable; U = well-formed but uninformative (skolem role/part-of/type restatement); W = wrong or garbled.
| arm | C | U | W | unmatched |
|---|---|---|---|---|
| off_a | 3 | 30 | 6 | 1 |
| on_a | 3 | 30 | 6 | 1 |
| off_b | 3 | 32 | 5 | 0 |
| on_b | 3 | 32 | 5 | 0 |
No relevance difference: the same conclusions are derived in both arms, only by the background worker. The labeller was the same agent that ran the arms, blind only to the arm. Most derived conclusions are U (about 79%), which bounds the value of surfacing them sooner whatever the timing.

## Decision
DROP (applied). Same-turn admission cannot finish within 3 s on this host. Keep same_turn_reasoning default off. The code stays behind the flag (commits bdf0e3c, 83a1654).

## Files (text-free)
results/rw1/: lag_{off,on}_{a,b}.json, arms_summary.json, cuw_per_arm.json, blind_judgments_by_bid.json (B-id to label plus rule), blind_item_labels.json (arm, item id, B-id, label), same_turn_rows/rw1_on_{a,b}.jsonl (numbers only). Conclusion text and the B-id to text key are not committed.
