## Summary
Rework 4 of r08 (same-turn conclusions) fixes the two points from review 4. No new runs; the decision stays DROP and same_turn_reasoning stays default off. (1) Relevance was re-judged blind from scratch over all 64 unique (conclusion, deriving-turn) pairs, including the recovered replicate-A item, in one fresh shuffle (seed 4040, new ids Q000-Q063) with the arm hidden. The relevance worksheet is rebuilt only from those labels; the earlier R063 judgment is no longer used. (2) The Do 1 table now reports shown timing (on-time / late / never) next to admission timing for every arm.

Do 1 (all derived conclusions): shown on-time / late / never = 0/1/291 (off_a, on_a), 0/1/290 (off_b, on_b, rw2_on_a, rw2_on_b). Admission on-time is 0 in every arm. Over the seeded-40 sample, the relevant subsets are R = 2 per arm and R+B = 7 (a) / 6 (b); shown on-time is 0 in each subset, off and on alike. Limit: one judge (the worker), arm hidden.

## Do 1 table (results/rw4/do1_timing_table.json)
| arm | n | admit on-time | admit late | admit never | shown on-time | shown late | shown never |
|---|---|---|---|---|---|---|---|
| off_a | 292 | 0 | 292 | 0 | 0 | 1 | 291 |
| on_a | 292 | 0 | 292 | 0 | 0 | 1 | 291 |
| off_b | 291 | 0 | 291 | 0 | 0 | 1 | 290 |
| on_b | 291 | 0 | 291 | 0 | 0 | 1 | 290 |
| rw2_on_a | 291 | 0 | 291 | 0 | 0 | 1 | 290 |
| rw2_on_b | 291 | 0 | 291 | 0 | 0 | 1 | 290 |

## Relevance re-judgment (results/rw4/rel4_labels.json, rel_worksheet_rw4.json)
build_rel_pairs_rw4.py pairs each blind-sampled item (160 rows: 4 arms x 40) with its deriving turn text and dedupes to 64 unique pairs, shuffled with seed 4040. The judge saw only rid, turn text and conclusion. Labels: R 4 pairs, B 8, NR 52. The private key (rid -> arm, item) and the texts stay out of the repository. Per arm (seeded 40): ALL n=40, shown on-time 0, shown late 1, shown never 39; R n=2 shown on-time 0; R+B n=7 (a) / 6 (b) shown on-time 0. Off and on are identical.

## Unchanged
C/U/W of shown = 0/1/0 in all 6 arms (rw3); parse calls 0 per arm (rw3); rw2_on: 270/270 same-turn attempts killed at the 3 s cap, p95 +3.27 s (a) / +3.59 s (b). Decision rule: DROP.
