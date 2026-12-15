## Summary
Rework 2 of r08 (same-turn conclusions) addresses the four points from review 2. The question is the same as before: does the bounded same-turn reasoner pass (flag same_turn_reasoning, now limited to user/asserted items created this turn, hard-killed at a 3 s cap) get derived conclusions admitted on the turn they are derived, without adding too much latency? The answer is still no. Under the drop rule as written (drop if on-time admission moves <10% against off, or p95 turn time rises >3 s), the result is DROP in both replicates, and both criteria fail. Across 270 attempts in rw2_on_a and rw2_on_b, the pass was killed at the cap 270 times, finished 0 times, and admitted 0 items. On-time admission is 0/291 in each on-arm, the same as off (0/292, 0/291). The p95 turn time rises by +3.27 s (a) and +3.59 s (b).

The narrower scope cut the new items per attempt from about 10 to 1 but did not make the pass finish within 3 s. Admission timing and display timing are reported separately: each arm has 0 items shown on time and 1 item shown late. Counting only conclusions judged relevant to their turn (blind, arm hidden), on-time admission is 0/3 (R) and 0/6-7 (R+B) in every arm. Nothing is waiting on a decision. same_turn_reasoning stays default off, and the code stays behind the flag.

## Review 2 points
1. Shown timing kept separate from admission: shown_stats.py, results/rw2/shown_rw2.json.
2. Blind relevance first, then the drop rule on the relevant subset: build_rel_pairs.py, rel_droprule.py, results/rw2/rel_labels.json, rel_worksheet_rw1.json (commit aaf6b13). The 158 rw1 conclusions give 63 unique (conclusion, turn) pairs, shuffled with seed 20261214 and the arm hidden: 5 R, 7 B (borderline), 51 NR. The single judge was the agent that ran the arms.
3. Scope limited to user/asserted items created this turn, with recalled re-admits excluded (commits 7f92db6, b9e2206, plus regression tests).
4. Parse calls observed: 0 (semparse_feed off, cached parse; 0 'parse' lines in the rw2 logs).

## Numbers (135 turns per arm, 0 errors)
| arm | t_p50 s | t_p95 s | derived | admit on-time | late | never | shown on-time | shown late |
|---|---|---|---|---|---|---|---|---|
| off_a (rw1) | 3.02 | 5.86 | 292 | 0 | 292 | 0 | 0 | 1 |
| off_b (rw1) | 2.86 | 5.41 | 291 | 0 | 291 | 0 | 0 | 1 |
| rw2_on_a | 5.93 | 9.13 | 291 | 0 | 291 | 0 | 0 | 1 |
| rw2_on_b | 5.93 | 9.00 | 291 | 0 | 291 | 0 | 0 | 1 |
The p95 values come from compare_arms.py, so they differ slightly from the rw1 report's own percentile method (5.88/5.77).

Same-turn attempts (results/rw2/same_turn_rows): each on-arm has 135 launched, 135 killed, 0 finished, 0 admitted, and 135 new items (1 per attempt; rw1 had ~10). Wait time p50 is 3.02 s and max is 3.04/3.09 s.

## Sanity notes
Both rw2 logs show 'COPY_MISSING proposals.jsonl/runs.jsonl' and journal_new DerivedBelief=0. The rw1 off and on logs have the same lines, so they come from the replay harness and are not a regression. Derived items are counted from r08_derived (291), which matches rw1.

## Decision
DROP (applied). Keep same_turn_reasoning default off.

## Files (text-free)
results/rw2/: lag_rw2_on_{a,b}.json, shown_rw2.json, compare_arms_rw2.json, rel_labels.json, rel_worksheet_rw1.json, same_turn_rows/rw2_on_{a,b}.jsonl. The conclusion text and the private keys are not committed.
