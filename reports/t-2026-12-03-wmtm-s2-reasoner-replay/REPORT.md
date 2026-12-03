# t-2026-12-03-wmtm-s2-reasoner-replay: result 1

## Summary

The task was to replay the same 55 stored turns (cycles 22602..22656) three ways: defaults with the reasoner (PeTTaChainer) on, the s2_all config with the reasoner on, and s2_all with the reasoner off. For each run I checked that the reasoner really ran and counted every eviction by its reason. All three runs completed 55/55 turns with no tracebacks. The reasoner ran on every turn in both "on" runs (55 worker runs each) and ran 0 times in the "off" run. It admitted 79 derived beliefs under defaults and 94 under s2_all. Turning the reasoner on or off does not change the attention scores. In s2_all, max STI was 13.30 with the reasoner on and 13.23 with it off; max LTI was 18.2 and 18.7.

The main finding is that derived beliefs never last long enough to be written back. Under s2_all, 71 of the 73 derived beliefs evicted during the replay left at age 2 and the other 2 at age 1. All of them had utility 0 and STI 0, so none reached writeback_min_age=10, and the journal got **0 DerivedBelief** entries. Under defaults, derived beliefs were evicted at age 0 or 1 (56 of them in the same turn they were admitted). That happens because older items carry STI of about 2e39, which is inherited from the source state and is not caused by the reasoner. So with the current settings the reasoner's output reaches working memory and is then thrown away. My recommendation is to give derived beliefs a starting utility or a grace period, or to use a lower writeback age for derived items. This is the same failure as S2X-3 from s2-exit-check (M-02 utility 0 evicts a new useful note). It is a design decision for you; I have not changed any code.

## Setup
- Worktree branch `hive/t-2026-12-03-wmtm-s2-reasoner-replay` = origin/main + merge of s2-interactions 135812e; harness commits 52a7977 (replay_s2r.py, compare.py, chain.sh) and 6e03bc4 (eviction-diff fix: orchestrator initialised before the "before" set is taken; same-turn evictions counted).
- Source state: /srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions (copied to a fresh tmp dir per arm).
- Reasoner arms use the live worker_config.json (pc_shadow); reasoner_max_age_s=3600.
- `S2X_NO_SEMANTIC=1` in all arms (M-09 recall_semantic off). This matches replay_s2all_s2x4_r2 from s2-interactions; with semantic on, a turn took minutes.
- Sanity gate: canary `s2r_canary.json` (s2all_off, 8 turns, worker_runs 0 as expected) and pilot `s2r_pilot.json` (defaults_r, 2 turns, worker_runs 2, 1 turn with admits), both run before the full chain. chain_rc.txt: defaults_r rc=0, s2all_r rc=0, CHAINDONE.
- Aborted runs, kept and not used in the results: `obs/aborted_semantic_on/` (semantic was on by mistake because s2_all.json sets it) and `obs/aborted_evdiff_bug/` (eviction diff was empty before 6e03bc4).

## Results (compare_out.txt)

| | defaults_r | s2all_r | s2all_off |
|---|---|---|---|
| turns | 55 | 55 | 55 |
| reasoner worker_runs | 55 | 55 | 0 |
| turns with admits | 23 | 22 | 0 |
| derived admitted (per-turn rows) | 79 | 94 | 0 |
| skipped: no_candidates / no_admit_file | 15 / 1 | 18 / 1 | - |
| n_derived_active first/mid/last | 0/0/0 | 0/0/5 | 0/0/0 |
| WM size first/last | 52/60 | 44/59 | 44/59 |
| evicted ordinary:recalled | 50 (+209 same-turn, +3 unlogged) | 500 | 495 |
| evicted derived | 19 ordinary + 56 same-turn + 5 unlogged | 96 ordinary, 0 same-turn | 1 (pre-existing) |
| evicted unlogged:user | 55 | 55 | 55 |
| STI last (min/med/max) | 4.5 / 4.9e38 / 2.1e39 | 0.09 / 1.71 / 13.30 | 0.08 / 1.82 / 13.23 |
| LTI last (min/med/max) | 0 / 2.1e36 / 1.0e37 | 0 / 3.87 / 18.25 | 0 / 5.44 / 18.72 |
| mean t_s per turn | 4.51 | 4.67 | 5.47 |
| journal new lines / DerivedBelief / WMTMLTI | 1280 / 0 / 0 | 378 / 0 / 18 | 315 / 0 / 15 |
| contradictions / corrections | 0 / 0 | 0 / 0 | 0 / 0 |

Forgetting log (from each arm's `_wmtm_state.json`, ticks >= 22601):
- s2all_r: 73 derived evictions, age_at_eviction 2 (71) or 1 (2), final_utility 0, final_sti 0.0.
- defaults_r: 75 derived evictions, age 0 or 1.
- The admit logs (admit_log.jsonl + .1) give 100 admitted in s2all_r, while the per-turn rows give 94. The difference is the one turn whose admit file was missing (`no_admit_file`: 1).

## Interpretation
1. **The reasoner ran.** worker_runs was 55 in both "on" arms and 0 in the off arm, and admits appeared in 22 or 23 turns. Most of the remaining turns had no candidates.
2. **The reasoner does not perturb attention.** Comparing s2all_r with s2all_off, STI and LTI distributions and WM size match closely. The derived evictions (96) replace part of the recalled-item churn.
3. **Derived beliefs are evicted before writeback.** In s2_all, eviction_writeback needs age >= 10 and utility >= 3.0. Derived items enter with utility 0 and derived_eviction_penalty 1.5, so they lose the composite-score tie and leave at age 1 or 2. Every DerivedBelief count is 0, and the 5 derived beliefs active at the end are the last batch.
4. **Defaults:** about 2e39 STI is inherited legacy state; the source wmtm_state.json already holds about 2.5e30 on ep-notes, and bounded_stimulus is off. New derived items at STI about 0.9 cannot compete, so most of them (56) are evicted in the same turn. This is not caused by the reasoner.
5. **Turn time:** reasoner-on was not slower than off. s2all_off ran at the same time as defaults_r (chain.sh backgrounds it), so the 5.47 s vs 4.67 s gap is load and not a reasoner effect.

## Open / for decision
- Recommendation: for derived beliefs, set a starting utility, add a grace period of at least writeback_min_age turns, or use a lower writeback_min_age. Choosing which one is a design decision outside this order. I can open a follow-up task.
- Harness gap: in s2all_r, turns 46 and 54 show n_derived_active 1 and 5 while reasoner_info is None. Admits are consumed from pc_admit_state batches that the async worker produced on an earlier turn, so reasoner_info, which is recorded per turn, does not always line up with the turn where the batch is consumed. The totals above come from worker_runs, admitted and pc_admit_state, so this does not change the result.

## Evidence
/srv/hive-evidence/t-2026-12-03-wmtm-s2-reasoner-replay/obs, hashes in SHA256SUMS.evidence.
