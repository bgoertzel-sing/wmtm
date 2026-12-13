## Summary
Asked: does the GoalChainer goal engine (eng: engine on, suggestions off) or the engine plus prompt suggestions (sug) change WMTM's top-10 context compared with off, and does it help? Rev3 reran both arms twice over the 135-turn ordered replay with the review 2 fixes: the live speaker map is on and the 7-day item age cap is off.

Answer: no. Neither arm changes the context or helps. Over 4 arm-runs (540 arm-turns), the engine ran cleanly every time (0 tracebacks, 7.7-7.8 s mean per turn), but the v2 engine decided no-candidates on every turn. It made 0 proposals and rendered 0 goal blocks. The few turns where top-10 Jaccard vs off is below 1 (7 in r1, 1 in r2) are turns where the two off reps also disagree with each other, so they come from replay nondeterminism, not the engine. Recall by the order's method is 0 for both arms, and precision is undefined (0/0). The cause is retrieval: only 1 of 843 open-item slots on the 30 sampled turns ever reached a turn's recalled context, and the engine only builds candidates from recalled items (needs.py:559). Recommendation: needs work, so keep goal_engine and goal_prompt off. The next step is to give the engine open items from the store, not only from recalled context, and then re-test.

## Review 2 fixes
1. Age cap + no speaker_map made the A/B null by construction → rev3 runs with GOAL_PEOPLE=1, GOAL_NOAGE=1 (replay_g01.py, run.sh, chain.sh).
2. Recall not by the order's method → rev3/recall_judge.py. It uses the seeded sample (rev2 judge_sample.json, seed 20261213) and writes counts and ids only (recall_rev2_r1.json, recall_r1.json, recall_r2.json).
3. Cost misreported → engine wall time per turn from goal.last_s (engine_cost_rev2.json): mean 9.2-9.4 s, median 9.1-9.3 s, max 14.3 s over 135 runs per arm per run. The earlier "0.9 min/turn" figure was the harness wall time per turn with 3 arms running at once, not engine cost.
4. Flag inventory incomplete → flag_inventory.json lists 34 goal_*, goalchainer* and speaker_* flags with their defaults (runtime_config.py:64-110).
5. Wording on who=self corrected. Seeded people_noage: v2 gives 1 ClarifyQuestion to ben (both reps). Native gives 5 proposals per rep: 2 RemindPending to ben and 3 SelfTask. So with the speaker map on and the age cap off, human-facing candidates do appear when items are admitted directly.
6. Evidence permissions: everything the review needs is committed in this branch (no reliance on /srv/hive-evidence).

## Results
rev3 r1 (GOAL_PEOPLE=1, GOAL_NOAGE=1; eng and sug both rc=0, 135 of 135 turns, 0 tracebacks):
- Top-10 Jaccard vs off (jaccard_r1.json): eng mean 0.988, min 0.667, 7 turns below 1; sug identical. Goal block on 0 turns, 0 proposals. The 7 turns are replay nondeterminism (see note below).
- recall_judge (recall_r1.json): 57 marker notes, 28 pass candidates_of; 843 open-item slots (408 candidate) over the 30 sampled turns; 1 reached recalled context; recall eng 0.0, sug 0.0; precision undefined (0/0).
- v2 engine decision: no-candidates on every turn, 0 actions.

rev3 r2 (same flags; eng rc=0 12:59:43, sug rc=0 12:59:37, 135 of 135 turns each, 0 tracebacks):
- Top-10 Jaccard vs off (jaccard_r2.json): eng mean 0.9987, min 0.818, 1 turn below 1 (turn 126); sug identical. Goal block on 0 turns, 0 proposals.
- Turn 126 is one of the 7 unstable turns: across off r1, off r2, eng r1, eng r2 and sug r2 there are 3 distinct top-10 sets at turn 126, and off r1 vs off r2 already differ there. r2 eng and r2 sug match each other on all 135 turns.
- recall_judge (recall_r2.json): same as r1. 1 of 843 open-item slots reached context; recall eng 0.0, sug 0.0; precision undefined (0/0).
- v2 engine (its own runs.jsonl): 135 of 135 runs status ok, decision no-candidates, 0 actions in both arms.
- Engine cost, rev3 (engine_cost_rev3.json, from goal.last_s, 135 turns per arm-run): mean 7.70-7.78 s, median 7.45-7.51 s, max 11.17 s.

## Recommendation
**Needs work** (do not enable; do not drop). The engine is stable on the worker path (0 crashes in 540 rev3 arm-turns, about 7.7 s per turn), but on this corpus it cannot act. Candidates come only from items that are recalled into context, and the open items almost never get recalled (1 of 843 slots). With the speaker map on and the age cap off, the seeded test still shows that human-facing candidates appear when the items are admitted directly (v2: 1 ClarifyQuestion; native: 2 RemindPending + 3 SelfTask). So the gate is retrieval, not the engine's rules. Next step (a separate task): feed the engine open items from the store or the need-marker index, independent of recall, and rerun this A/B. Until then keep goal_engine and goal_prompt off (the defaults).

### Note on the 7 r1 turns with Jaccard below 1 (checked 11:29)
The 7 r1 turns where Jaccard vs off is below 1 (turns 124, 125, 126, 128, 129, 131, 132) are the same 7 turns where the two rev2 off reps (r1 and r2) differ from each other. On every one of the 135 turns, rev3 r1 eng and sug have the same top-10 context as rev2 off r2. The journal input is byte-identical (sha256 924cdfb7... matches inputs.sha256). So these differences come from run-to-run nondeterminism in replay retrieval, not from GOAL_PEOPLE/GOAL_NOAGE or the goal engine. The goal block appeared on 0 turns.
