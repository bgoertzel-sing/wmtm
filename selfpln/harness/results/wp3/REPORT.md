# WP3 Remembering (Experiment 2, document 6.2): report

> **Correction 2026-12-23 (t-2026-12-23-selfpln-people-audit, branch hive/t-2026-12-23-selfpln-people-audit, rule selfpln/harness/people/people_rule.py classify_v2, counts results/people/counts.json).** The real rule-A baseline (41 pairs, 6 stretches) consists entirely of parser prompts. Without them, 0 pairs are left, so the real table gives no result. The synthetic results are unaffected. The figures below are left as written and are marked **[machine turns, see correction 2026-12-23]**.

## Summary
The question was which rivals the library's remembering law holds up against, on log score, with intervals from
resampling conversations. I ran 24 new synthetic conversations (seeds 201-224), pre-registered in 361dbbc before any
run. On single-note forecasts 60 turns ahead, the law beats every rival by conversation, with the 95% interval above 0:
base rate +0.275 [+0.253, +0.297], in store now +0.257 [+0.231, +0.284], 3-turn chain +0.206 [+0.183, +0.231], and the new
short-term-importance logistic (a) +0.257 [+0.233, +0.282]. No rival beats the law. "Still sure in 15 turns" (c) is
calibrated: said 0.874, observed 0.868 by conversation. After a change of
flags (b), the change law beats "change ignored" in 11 of 12 flag-and-lag rows. It is not separated from "base rate
under the change" for context-rank-off (4 of 4 rows). The look-up policy (d) finds 7.66 needed notes per look-up,
against 7.60 for "not in store" and 7.52 for "always", but the intervals overlap.

Against 6.2: NOT PASSED, narrowly. The laws' 90% intervals hold 0.849 counted by conversation,
just under the 0.85 line. The other two criteria pass. On the thin real rule-A baseline (6 stretches, 41 pairs) **[machine turns, see correction 2026-12-23]** 6.2
fails clearly: holds 0.764, and "still sure" is said 0.85 but
observed 0.42 (2 stretches only). Still open: the real-memory table waits for the LLM-judge labels.

## What was done
- Pre-registration: results/wp3/PREREG.md (361dbbc), committed before the first run.
- collect.py --wp3 (off by default) records the STI of the needed notes and asked copies of 3 running flag copies.
  Canary: seed 1 with --wp3 is identical to Ben's runs/conversation_001 on 11 of 11 keys (results/wp3/CANARY.md).
- selfpln_wmtm/wp3.py: rivals (a)-(d) and the conversation-bootstrap margin table; tests/test_wp3.py, 5 of 5 passed.
- experiments/e2_wp3.py (driver), experiments/wp3_table.py (tables). Full tables: results/wp3/TABLE.md.
- Data: runs_wp3/ (24 synthetic conversations, ids only); real: /srv/hive-evidence/t-2026-12-18-selfpln-wp1-real/e2_asked_A (not copied).

## Outcome by rival (synthetic, margin law - rival, by conversation [95%])
| rival | margin | verdict |
|---|---|---|
| law (plain rates, Ben) | +0.000 [-0.000, +0.000] | not separated |
| base rate | +0.275 [+0.253, +0.297] | law wins |
| in store now | +0.257 [+0.231, +0.284] | law wins |
| 3-turn chain | +0.206 [+0.183, +0.231] | law wins |
| (a) STI logistic | +0.257 [+0.233, +0.282] | law wins |

Ben's plain-rate law gives the same forecasts as the A.8-counted law here (margin +0.000): with 24 conversations the
two counts give the same mean. PREREG section 4 lists it as "printed beside", not as a rival.
Laws' holding by conversation, per law: 3-yes 0.85, 3-no 0.82, 15-yes 0.84, 15-no 0.87, 30-yes 0.82, 30-no 0.89, 60-yes 0.80, 60-no 0.90.

## Deviations and notes (stated, none changes data, seeds or thresholds)
- Pass flag fix (6627493): the first run's pass flag counted Ben's plain-rate law as a rival. I fixed the flag to
  PREREG 4 as written. Both readings are in the JSON (beats_every_rival True; beats_incl_ben_plain False). The numbers
  are byte-identical before and after the fix (compared with cmp). 6.2 fails on the holds criterion under either reading.
- The 3-turn chain rival learns its step on the learning half (Ben's e2_time uses all conversations). This is stated in the docstring.
- (d): found-per-look-up intervals are unpaired. "Not known" is ahead on the point estimate, but I make no claim that it is better.
- On real data, (a) and (b) are n/a (no STI or flag changes recorded). 6 law questions were cannot-say there and fell back to the base rate.
- At 01:43, files from a sibling thread appeared in results/wp3. I moved them out (~/scratch/wp3/sibling_0143) and
  regenerated every committed result from my own final runs.

## Self-check
- A1 four new rivals, each with a test, Ben's e2 reproduces with new code off: done. wp3.py (a)-(d) in a058fb5; tests/test_wp3.py printed 5 of 5 passed; REPRO_OFF.md: e2_time.py on runs/ is 19 of 19 lines identical to results/e2_time.txt apart from 'took'.
- A2 pre-registration committed before the first run: done. 361dbbc at 01:13:47; first run (canary) started 01:18:14.
- A3 table with all rivals, conversation-resampled intervals, by conversation (primary) and plain: done. results/wp3/TABLE.md, 2000 resamples, rng 20261220.
- A4 rule-A real baseline beside it, marked thin: done. TABLE.md second section, titled THIN BASELINE; e2_real_thin.json has thin=true.
- A5 plain statement against 6.2: done (Summary). Not passed: holds 0.849 < 0.85.
- A6 lib_selfpln.metta unchanged, all committed, refs posted: done. git diff 3d83d7b..HEAD -- library/lib_selfpln.metta: 0 lines. git status is clean.
- U1 logistic fitted on test conversations: not triggered. e2_wp3.py fits logistic_fit on cat(S[j] for j in A), the learning half only.
- U2 parameter chosen after seeing test results: not triggered. Flags, seeds, splits and thresholds are fixed in PREREG. The only post-run change was the pass flag's rival list, which was brought back to PREREG 4 and leaves every number unchanged.

Standing checks
- Committed: yes (git status clean). Pushed: n/a, hive repos are commit only.
- Checksums: yes, results/wp3/SHA256SUMS (sha256sum -c, all OK).
- Credit: Ben's harness (collect.py, e2_time.py, by_unit, truth, library); numpy and scipy.
- No note or chat text in a repository: yes. Synthetic ids, counts and rates only; the real data stays in /srv/hive-evidence.
- Full test suite: yes. library/run_tests.py 112 passed, 0 failed; tests/test_harness.py (WMTM 8a6c45a) 10 of 10 passed; test_wp3 5 of 5. Logs are in results/wp3.
- Numbers from the final runs only: yes, syn_final and real_final (6627493).
