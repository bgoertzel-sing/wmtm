## Summary
Asked: does turning on the GoalChainer goal engine (eng: engine on, suggestions off) or the engine plus its prompt suggestions (sug: engine on, suggestions on) change WMTM's top-10 context compared with off, and does it help? The test replayed the 135 stored turns in order, with 3 arms and 2 runs per arm (6 runs in total). Every run finished with rc=0 and 135 of 135 turns.

Answer: on this replay, neither arm changes anything. The top-10 context Jaccard against off is 1.0 on every turn in both runs. The engine made 0 proposals and rendered 0 goal blocks. The context was identical across all three variants on 30 of 30 seeded blind-judge turns in both runs, so the blind judging has nothing to tell apart. The cause is upstream of the engine. The engine only reads recalled items (needs.py:559), and natural replay queries surface just 3 of the 28 notes that carry need markers. Even when the 28 notes are admitted directly (the seeded A/B, earlier in this task), every candidate maps to who=self, so nothing reaches a human-facing block. **Recommendation: needs work.** Do not ship the engine as a user-visible change yet. The open decision for the asker is whether to fund the upstream fix (recall of need notes, and who-mapping beyond self) before another A/B.

## Method (rev2)
- Replay: 135 stored turns (inputs/m04s_j_all.metta.turns.json), fed turn by turn, no future-visible notes.
- Arms: off (goalchainer off); eng (goal_engine on, goal_prompt False); sug (goal_engine on, goal_prompt True).
- 2 runs per arm (r1, r2), all 3 arms running at once in each batch (chain.sh, run.sh; timeout 21600 s).
- Metrics: top-10 context Jaccard vs off per turn (jaccard.py); proposals/blocks per turn; blind judging of a seeded 30-turn sample (judge_sample.json, seed 20261213; blind_prep.py shuffles arm labels per turn and stores the key separately).
- Pilot: 3 turns x 3 arms, rc=0, Jaccard 1.0, 0 proposals, 0 blocks.

## Code citations (branch rebuilt on f7513bb)
- wmtm/runtime_config.py:70 goalchainer, :81 goal_budget_s (90), :85 goal_engine, :93 goal_prompt
- wmtm/context.py:1134 suggestions block insertion
- wmtm/goal_prompt.py:178 eligibility gates (status / canary / stale / no_speaker)
- wmtm/goals/engine.py:445 run_shadow, :528 write_latest

## Results
### r1 (finished 06:55, all arms rc=0, 135/135 turns)
- eng vs off: top-10 Jaccard mean 1.0, min 1.0, 0 turns < 1, 0 proposals, 0 goal-block turns (jaccard_r1.json).
- sug vs off: top-10 Jaccard mean 1.0, min 1.0, 0 turns < 1, 0 proposals, 0 goal-block turns.
- Blind sheet r1 (30 seeded turns): top-10 context identical across all three variants on 30/30 turns, so blind judging cannot tell the arms apart (judge_key_r1.json; the sheet holds note text and is not committed).

### r2 (finished 08:55:51; off rc=0 08:38:03, sug rc=0 08:55:31, eng rc=0 08:55:51; 135/135 turns each)
- eng vs off: top-10 Jaccard mean 1.0, min 1.0, 0 turns < 1, 0 proposals, 0 goal-block turns (jaccard_r2.json).
- sug vs off: top-10 Jaccard mean 1.0, min 1.0, 0 turns < 1, 0 proposals, 0 goal-block turns.
- Blind sheet r2 (same 30 seeded turns): top-10 identical across all three variants on 30/30 (judge_key_r2.json).
- No tracebacks in any r1/r2 log.

### Recall estimate (why the arms are identical)
- needs.py:559 builds need candidates only from items with source_type==recalled.
- On the replay corpus, 28 notes carry need markers. 6 natural "what is open/pending" queries recall only 3 of the 28. Querying each note with its own sentence recalls it in 27 of 28 cases, so the notes can be recalled, but natural replay queries do not bring them up. Natural recall estimate: 3/28 ≈ 11%.
- Seeded A/B (seeded/seeded_ab.py, the 28 notes admitted as recalled): native engine made 5 SelfTask proposals, all who=self (log only, no block). v2 made 0 proposals (2 reviews escalated). So even with perfect recall, no human-facing suggestion appears.

## Recommendation
**Needs work** (not ready; not drop). The engine runs cleanly inside the worker path: canaries pass, there are 0 crashes in 810 arm-turns, and the cost is about 0.9 min/turn with 3 arms running at once. But on real replay it has no effect. Before another A/B, fix these in order: (1) get need-marked notes into the recalled set (query or recall change); (2) map candidates to human addressees, not only self; (3) rerun this same harness (run.sh/chain.sh) and the blind sheet.
