# t-2026-12-14-wmtm-g01c-goal-engine-closure: goal engine closure + coverage fix (Supersedes g01b)

## Summary
The task asked for two fixes to the goal engine's journal feed. The first is a task-id-aware closure, so that items that are done, superseded or already proposed are not proposed again. The second is a general coverage fix for the 15 open items that g01b missed. After the fixes came a 2x rerun, a blind judge and the stop rule (recall < 1/3 or precision < 0.5 means drop G-01).
Both fixes are in, behind two new flags that are off by default: `goal_plan_markers` and `goal_closure_taskid`. The new plan markers cover 14/15 of the old hand-found items, but only 2/8 on a held-out sample of 30 new turns that I read by hand before seeing any fix-arm output. That is below the 1/3 stop level, and it is measured before closure or proposal, which can only lower it. RECOMMENDATION: drop G-01. In r1 the engine proposed 0 of the 23 hand-read open items at the turn they were open (1/23 at any turn). Precision of its 17 proposals is 0.059, or 0.294 if the 4 unsure ones count as wanted. Both stop criteria fire. Rev1: repeats are now dropped (ALREADY_PROPOSED rule, dup rate 0.969 -> 0.0 in r3), but r3 recall is still 0/23 at turn, so the recommendation stands. Keep both flags off; the code can stay as dead, tested code or be reverted, whichever the reviewer prefers. r2 confirms it: recall is again 0/23 at turn and 1/23 ever, and strict precision is 0.053. Generous precision in r2 is 0.526, but that rests entirely on 9 unsure runtime-appended notes, and the recall criterion fires on its own.

This report supersedes g01b (t-2026-12-13-wmtm-g01b-goal-engine-feed).

## What changed (commits on hive/t-2026-12-14-wmtm-g01c-goal-engine-closure)
- needs.PLAN_MARKERS ("Next:", "On resume:", "After X:", "Waiting for", "Still to watch/do:", "Fix options:", "decide between"). These are separate from MARKERS. lifecycle.py and every caller without plan=True are unchanged.
- needs.task_ids. The sentence digests now carry `t` (task ids), `p` (plan sentence) and `nt` (the note's task ids, set on plan digests only). The notes index is now VERSION 2.
- _note_closes(tid=True) has two outcomes:
  - closed_by_task_result: a later note on the same task id reports a resolution.
  - superseded_by_task_plan: a later self plan on the same task id supersedes the older one.
- Plan-only digests are ignored by the pre-g01c closure rules (_evidence) and by common_terms.
- runtime_config, README rows, and tests/test_goal_g01c.py (7 tests, including flags-off identity). Full suite: 1889 passed, 85 skipped, 7 xfailed (rc=0, tests_full2.log).

## Coverage (marker level)
- Old 15 (g01b recall_read_sample): old markers 0/15, plan markers 14/15 (missed: the RUN status item). Per item: miss_cues_15.json, turn_time_15.json.
- Turn-time offline view (only past notes, 30 min after each note): 11/15 open with the fix. 2 are closed by a same-task "STATE CHANGE ... CLOSED" (correct).
- Held-out new 30 (judge_sample_new.json, seed 20261214, recall_read_new.json): 8 open items. Old markers 0/8, plan markers 2/8, 1 candidate on a non-open note. The markers were NOT re-tuned on this set.
- Population: notes with a candidate go from 30 to 607 of 7864. After closure and supersede, 50 open signals remain, all self (offline_open_counts.json).

## Rerun (r1, r2; arms off | fix = eng + feed + plan markers + task-id closure)
analysis_g01c.json (r1 and r2, both arms):
- Coverage: 135/135 rows in all 4 arm-runs. Fix arms: 135 engine runs, status ok 135, canary ok 135. Off arms: 0 engine runs, 0 proposals (flags off, as intended).
- Fix proposals: r1 17 on 14 turns, r2 19 on 14 turns. All SelfTask/self. REV1 CORRECTION: the earlier claim "dup rate 0.0, the task-id closure removes repeat proposals" is retracted. It counted distinct proposal ids in latest.json, which is not g01b's basis. Counted the way g01b did, the dup rate is 0.969 (r1) and 0.965 (r2) vs g01b 0.982: repeats were only discounted, never dropped. Rev1 adds the ALREADY_PROPOSED rule (engine.drop_already_proposed, under goal_closure_taskid, test_already_proposed_rule) and reruns the fix arm as r3_fix (see Rev1).
- Distinct items: r1 26, r2 30. Runtime-appended Dec14 items: r1 11, r2 13. Parse calls (REV1, parse_calls_g01c.json): counted from the parser's own call log (every parse_log.jsonl under each run's private semparse_cache, compared with the source log): 0 new rows in all 4 arm-runs. (The earlier figure, parser_queries_sum, was a proxy and is replaced.)
- r1 vs r2 fix: on 13 of the 14 proposal turns the id set is identical. r2 adds 2 ids that r1 doesn't have (3a40276c82535aaf, faf14e85c4f12245) and drops none. The difference comes from runtime-appended notes: r2 replays at a later wall time, so the journal holds more Dec14 notes.
- r2 engine recall (recall_engine_r2.json): 0/23 at turn (old 0/15, new 0/8), 1/23 ever. Same as r1.
- r2 proposal verdicts (proposals_judged_r2.json, not blind, same rules as r1): 1 wanted, 8 not open, 1 dup, 9 unsure. Precision is 0.053 strict and 0.526 generous. All 9 unsure rows are runtime-appended Dec14 notes whose open state can't be checked from the journal. The generous figure crosses 0.5 only because more such notes entered r2's journal.

## Blind judge (new 30 + old 30)
r1 (r2 to be added):
- Engine recall on the hand-read open items (recall_engine_r1.json): 0/23 proposed at the turn where they were open (old 0/15, new 0/8). 1/23 proposed at any turn.
- The off arm made 0 proposals, so the blind A/B sheet (judge_sheet_r1.json, 60 turns) can't stay blind: any proposal on it shows it came from the fix arm. Only 5 of the 60 sheet turns have a proposal. Verdicts: 0 wanted, 3 not open, 2 unsure (judge_verdicts_r1.json).
- All 17 r1 fix proposals judged (proposals_judged_r1.json, NOT blind): 1 wanted, 11 not open, 1 dup, 4 unsure. The unsure ones are runtime-appended Dec14 notes whose open state can't be checked from the journal. Precision is 0.059 strict, or 0.294 if unsure counts as wanted.
- 17 proposals, 16 distinct item sets, 26 distinct ids, all self SelfTask. 11 of the 17 cite at least one runtime-appended Dec14 note.

## Stop rule
r1: recall 0/23 at turn and 1/23 ever, both below 1/3. Precision 0.059 strict and 0.294 generous, both below 0.5. Held-out marker coverage is 2/8, also below 1/3. Both stop criteria fire -> DROP G-01. r2: recall 0/23 at turn and 1/23 ever (fires). Precision is 0.053 strict (fires) and 0.526 generous (does not fire, but it rests on 9 uncheckable runtime-appended notes). The rule is recall < 1/3 OR precision < 0.5, so it fires in both runs -> DROP G-01.

## Rev1 (review 1 fixes F1-F4)
- F1 dup rate on g01b's basis (sum of n_prop over runs vs distinct logged ids): r1_fix 0.969, r2_fix 0.965 (g01b 0.982). The earlier "dup rate 0.0" claim is retracted (see Rerun). New rule ALREADY_PROPOSED (engine.drop_already_proposed, only under `goal_closure_taskid`, test_already_proposed_rule). Rule stated: a candidate whose item was already logged to proposals.jsonl inside goal_repeat_s (it carries the repeat discount: same id, or same (person, topic cluster), see mark_recent) is not proposed again; it is left out of latest.json as well as the log. Count kept in run["already_proposed"]. Flag off: unchanged (latest.json keeps repeats, as before).
- r3_fix (fix arm rerun with the rule, analysis_g01c.json runs.r3_fix): 135/135 rows, 135 engine runs, status ok 135, canary ok 135. 17 proposals on 14 turns, all SelfTask/self. The rule dropped 526 repeat candidates. sum n_prop 17 = 17 distinct ids -> dup rate on g01b basis 0.0. Distinct items 26, runtime-appended Dec14 items 11. Proposal ids are the same set as r1_fix.
- r3 recall (recall_engine_r3.json): 0/23 at turn, 1/23 ever (old 1/15, new 0/8). Unchanged: the rule removes repeats, it does not add hits.
- F2 parse calls: counted from parse_log.jsonl under each run's private semparse_cache (parse_calls_g01c.json): 0 new rows in all arm-runs.
- F3 SHA256SUMS regenerated in the evidence dir and in this dir; goallogs files chmod 644.
- F4 cost per turn. Engine time (goallogs runs.jsonl v2.s; replay rows carry no last_s field, so v2.s is used): mean r1_fix 8.30 s, r2_fix 8.45 s, r3_fix 7.38 s per engine run. Replay wall time per turn (t_s mean): r1_off 3.47, r2_off 3.48, r1_fix 3.39, r2_fix 3.37, r3_fix 3.12 s (the engine runs out of the turn's critical path).
- F5 limitation: proposal verdicts (proposals_judged_r1.json, proposals_judged_r2.json) are NOT blind, because the off arm made 0 proposals, so any proposal on the A/B sheet shows which arm it came from. Precision numbers are a single unblinded reader's labels. The verdict does not depend on them: recall alone (0/23 at turn, 1/23 ever, below 1/3) fires the stop rule.
- Seed-leak check (Rev1): 6-gram scan of all added lines against the seed strings (pair_values.json, seeds.json, seeds_shaped.json, pair_values_real_all.json; 940 strings, 319 grams): 0 hits.
- Verdict unchanged: r3 recall 0/23 at turn and 1/23 ever, below 1/3 -> stop rule fires -> DROP G-01.
