# t-2026-12-13-wmtm-g01b-goal-engine-feed - REPORT

## Summary
The task asked for a new flag that also feeds the goal engine the store's open items, not only the recalled top-K, and then a replay to see whether that gets the engine to make proposals. The flag is `goal_feed_store` (default off). It adds up to `goal_feed_n=12` open store items: items with an explicit marker sentence, newest first, and no older than `goal_max_item_age_days`. In two full 135-turn replays (r1 and r2, 3 arms each, 0 errors) both engine arms (feed and feed+suggest) stayed null: 0 proposals, 0 goal blocks, marker recall 0.0. The feed does deliver the items. Journal closure (`closed_by_note`) then closes them on generic shared terms (year, project name, review/result) taken from notes about other tasks: 12 of 32 open-marker signals are closed, and only 1 of those 12 by a note about the same task.

A second finding: turning on the engine arm changes the recall context even though no block is injected. The off-vs-off noise floor is 1/135 turns, but off vs feed differs on 10/135 (r1) and 63/135 (r2) turns. Every such turn comes after the off and feed arms diverge on worker admission or reasoner results. The engine run delays the worker's reasoner results by about 4 s, which is enough to change what gets admitted. So this is timing coupling through the background worker, not content.

Recommendations: (1) make closure task-id-aware and drop generic anchors before cluster_match, then rerun; (2) align worker run windows across arms in the replay (or give off an equal-length dummy delay) before reading any off-vs-arm Jaccard as an effect. Open decision for the asker: whether (1) is the next order.

**Rev1 (r3, after review 1):** The feed source is now the journal's need-marker notes (`goal_feed_source=journal`, the default). The store read has moved into the worker. In the r3 replay (135 turns per arm, rc=0, 0 errors) the engine makes proposals: 225 per arm on 134 of 135 turns, with 0 blocks, and the feed and fsug arms are identical. Those proposals name only 4 distinct items. I read all 28 marker-candidate notes by hand: 27 are real open items, and all 4 proposed items are among them. That gives item recall 4/27 = 0.148 and precision 4/4. Recall context now matches the off arm on every turn (Jaccard 1.0 on 135/135; r2 had 63 turns below 1), so the side path no longer shows. Still open: recall is low (4 of 27). The next lever is how many distinct items the engine proposes per turn, and the closure rule.

## Change
- `wmtm/goals/engine.py`: `store_feed(cfg, have, now, n)` reads `<state_dir>/_wmtm_state.json` and returns open marker items that are not already in raw. It swallows errors and returns []. Wired in under `goal_feed_store`.
- `wmtm/runtime_config.py`: `goal_feed_store=False`, `goal_feed_n=12`. Why N=12: it covers all 12 r1 store items with a marker and still stays well under the engine budget (engine_s max 20.4 s against a 30 s timeout).
- `tests/test_goal_feed_store.py`: 5 passed.

## Numbers
| | r1 feed | r1 fsug | r2 feed | r2 fsug |
|---|---|---|---|---|
| turns ok | 135 | 135 | 135 | 135 |
| proposals / block turns | 0/0 | 0/0 | 0/0 | 0/0 |
| ctx top-10 Jaccard vs off: mean / min | 0.980/0.556 | same | 0.880/0.273 | same |
| turns with Jaccard < 1 | 10 | 10 | 63 | 63 |
| engine_s mean / max | 10.0/16.9 | 10.2/20.1 | 9.6/19.6 | 9.6/20.4 |

- Marker recall (recall_r1/r2.json): 57 marker notes, 28 candidates, recall 0.0 in both arms.
- feed ctx == fsug ctx on all 135 turns in both rounds.

## Root cause of the null result (ablation/closure_taskid.json)
- There are 32 open-marker signals: 20 stay open and 12 are closed. Of the 12 closers, 5 name a different task id, 6 have no task id and 1 names the same task.
- Only 6 of the 12 closures pass the topic-overlap check (topic_match). The other 6 close on shared generic words alone, which points to the closure rule rather than the feed. The committed ablation file holds ids, kinds and counts only; the shared words were dropped (rev1).
- All closers are seed lines from before turn 0 ends, so nothing leaks from the future. The closure is temporally valid but on the wrong topic.

## Side path (noise_r1off_r2off.json, sidepath_r1r2.json)
- Off vs off (r1_off vs r2_off): mean 0.9987, 1/135 turns < 1 (turn 76), no overlap with the r1 off-vs-feed drift turns (96-111).
- In both rounds, no ctx difference comes before the first divergence in admission or reasoner results (r1: first ctx diff at turn 96, admission at 36; r2: 17 vs 10). In r1, 10/10 ctx-diff turns have an admission/reasoner divergence within the 5 turns before them; in r2 it is 47/63.
- Mean reasoner age_s: off 15.0/16.2 s, feed 19.9/19.6 s. The engine run makes the reasoner results older (mean age_s about 4 s higher), and the arms then get different reasoner results and admissions. That the cause is the shifted worker run windows is the most likely reading, but it is not proven per turn.
- Correction: the 17:20/18:03 progress notes read this drift as nondeterminism. The off-vs-off check refutes that.

## Rev1 r3 replay (jaccard_r3.json, recall_r3.json, recall_read_r3.json)
- Arms: r3_feed and r3_fsug, with `goal_feed_store=True`, `goal_feed_n=12` and feed source journal. The off baseline is r2_off (symlink r3_off -> r2_off; the off arm's code path is unchanged by rev1). finalize_r3.sh produced the results.
- Turns: 135/135 per arm, rc=0, 0 errors/tracebacks.
- Proposals: n_prop sum 225 per arm on 134/135 turns, 0 goal blocks. Feed and fsug proposals are identical on all 135 turns.
- Engine decisions per run: propose:2 on 88 runs, escalate+propose on 27, propose:1 on 18.
- Distinct proposed items (from the goalchainer proposals.jsonl log): 4, all SelfTask/self, and all 4 inside the 28 marker candidates.
- Recall by reading (rev1 fix 2): I read each of the 28 marker_cand notes. 27 are open items and 1 is a past-tense explanation. 4 of the 27 are proposed, so item recall is 0.148 and item precision is 1.0. recall_read_r3.json holds only ids and verdicts.
- Ctx top-10 Jaccard vs off: mean 1.0 and min 1.0 for both arms, 0 turns below 1 (r2: 0.880/0.273, 63 turns below 1).
- Caveat: engine_s is not recorded in the r3 row summaries (it reads 0), so there is no engine timing for r3.

## Files
Scripts: replay_g01b.py, run.sh, chain.sh, finalize.sh, jaccard.py, recall_judge.py, blind_prep.py, marker_sampler.sh, noise_check.py. Results: jaccard_r1/r2/r3.json, recall_r1/r2/r3.json, recall_read_r3.json, finalize_r3.sh, noise_r1off_r2off.json, sidepath_r1r2.json, ablation/. They hold only ids and counts, no note text.

## Leak check and branch
- Seed-leak grep: 1753 added lines checked against 173 seed strings (pair_values*.json, length >= 12) found 3 hits. Two are note ids (ep-note-20261028T121628Z and ep-note-20261028T122745Z) in the id-only result files. The third is the word "contradiction", which appears as a flag or field name in replay code. None of them is note wording, so nothing was squashed.
- Branch hive/t-2026-12-13-wmtm-g01b-goal-engine-feed is committed locally in worktree omegaclaw/g01b/wt. The push to origin failed because this host has no GitHub credentials, so the reviewer needs to read the worktree. This is the same setup as the earlier unpushed hive tasks.
