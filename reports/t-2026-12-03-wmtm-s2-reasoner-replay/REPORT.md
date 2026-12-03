# t-2026-12-03-wmtm-s2-reasoner-replay: result 2

## Summary

The task was to replay the same 55 stored turns (cycles 22602..22656) in three arms: defaults with the reasoner (PeTTaChainer) on, s2_all with the reasoner on, and s2_all with the reasoner off. For each arm I checked that the reasoner really ran, counted every eviction by its reason, judged recall changes by id, and gave a readiness line for each S2 flag. The reasoner ran in both "on" arms (55/55 worker runs, admits in 22-23 turns). It did not change attention: STI and LTI ranges and WM size match the reasoner-off arm, and the STI max over the replay is 17.55 in both s2_all arms.

Derived beliefs never live long enough to be written back. In s2_all, all 96 derived evictions (counted per turn, not capped) happened before writeback_min_age=10. The capped forget log shows ages 1-2 and utility 0 for the 73 it still holds. The journal got 0 DerivedBelief lines, and no derived item reached a top-10 context in any turn. The admitted beliefs are correct but trivial: they restate one note's own parse and never link two notes. Recall spot-checks: reasoner on vs off came out 2 better / 2 worse / 1 same, and defaults vs s2_all came out 0 better / 3 worse / 2 same. Open for decision: whether derived beliefs should get a starting utility or a grace period (recommended, as a follow-up task), and whether the reasoner is worth its cost while it only produces restatements.

## Changes since result 1 (review 1 findings)
| # | finding | fix in rev 2 |
|---|---|---|
| 1 | no SHA256SUMS on pop-os, no final states, 5 files unreadable | `obs/final_states/{defaults_r,s2all_r,s2all_off}/` now holds `_wmtm_state.json`, `_wmtm_flags.json`, `_journal/`, and for the reasoner arms `pc_shadow/` (worker_config.json, admit.json, admit_log.jsonl(.1), shadow.jsonl; no secrets). All files are world-readable. `obs/SHA256SUMS` covers every file in obs/ and is copied to the repo as SHA256SUMS.evidence. |
| 2 | recall spot-checks absent | 10 spot-checks by id, judged (section below; `obs/spot_judgments.txt`, diffs in `obs/spot_s2all_r.txt`, `obs/spot_defaults_r.txt`; per-turn overlap in `obs/recall_overlap.txt`). Derived beliefs judged as well. |
| 3 | no readiness line per S2 flag | Section "Readiness per S2 flag" below, updating the s2-exit-check list. |
| 4 | median / p95 missing | Added to the table (the reviewer's figures, which I reproduced). |
| 5 | age-at-eviction cap-censored | Now stated: the forget log holds 500 records (pruned_total 596 in s2all_r, 312 in defaults_r), so the age breakdown covers 73 of 96 derived evictions (s2all_r) and 75 of 80 (defaults_r). The uncensored per-turn counts are the headline. |
| 6 | push attempted | I made no push attempt in rev 2. The branch stays local on pop-os for a human to fetch. |
| 7 | STI last-turn only; defaults journal lines | I added the replay maxima and broke down the journal lines by type (`obs/journal_breakdown.txt`). |

## Setup
- Worktree branch `hive/t-2026-12-03-wmtm-s2-reasoner-replay` = origin/main + merge of s2-interactions 135812e. Harness commits: 52a7977 (replay_s2r.py, compare.py, chain.sh) and 6e03bc4 (eviction-diff fix: the orchestrator is now initialised before the "before" set is taken; same-turn evictions are counted). No wmtm/ code changes.
- Source state: /srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/copy, copied to a fresh tmp dir for each arm.
- The reasoner arms use the live pc_shadow worker_config.json; the copy used is in `obs/final_states/*/pc_shadow/worker_config.json`.
- `S2X_NO_SEMANTIC=1` in all arms (M-09 recall_semantic off), as in replay_s2all_s2x4_r2.
- Sanity gate: canary `s2r_canary.json` (s2all_off, 8 turns, worker_runs 0 as expected) and pilot `s2r_pilot.json` (defaults_r, 2 turns, worker_runs 2, 1 turn with admits) ran before the chain. Both files are now readable. chain_rc.txt: defaults_r rc=0, s2all_r rc=0, CHAINDONE.
- Aborted runs are kept and not used: `obs/aborted_semantic_on/` and `obs/aborted_evdiff_bug/`.
- s2all_off ran at the same time as defaults_r (chain.sh backgrounds it), so its turn times include load.

## Results
| | defaults_r | s2all_r | s2all_off |
|---|---|---|---|
| turns | 55 | 55 | 55 |
| reasoner worker_runs | 55 | 55 | 0 |
| turns with admits | 23 | 22 | 0 |
| derived admitted (per-turn rows / admit logs) | 79 / - | 94 / 100 | 0 |
| WM size first/last | 52/60 | 44/59 | 44/59 |
| evicted ordinary:recalled | 50 (+209 same-turn, +3 unlogged) | 500 | 495 |
| evicted derived (uncensored, per-turn diffs) | 80 (19 ordinary + 56 same-turn + 5 unlogged) | 96 | 1 (pre-existing) |
| derived evictions still in forget log (cap 500) | 75: age 0 x56, age 1 x19, all utility 0 | 73: age 2 x71, age 1 x2, all utility 0 | - |
| STI max over the replay | 2.07e39 | 17.55 | 17.55 |
| STI last turn (min/med/max) | 4.5 / 4.9e38 / 2.1e39 | 0.09 / 1.71 / 13.30 | 0.08 / 1.82 / 13.23 |
| LTI max over the replay | 1.01e37 | 18.27 | 18.74 |
| turn time median / p95 / max (s) | 4.39 / 5.59 / 8.50 | 4.64 / 5.42 / 5.92 | 5.41 / 6.61 / 6.84 |
| journal new lines / DerivedBelief / WMTMLTI | 1280 / 0 / 0 | 378 / 0 / 18 | 315 / 0 / 15 |
| contradictions / corrections | 0 / 0 | 0 / 0 | 0 / 0 |
| derived items in top-10 context (55 turns) | 0 | 0 | 0 |

The age breakdown is partial because of the cap: the forget log keeps 500 records (s2all_r pruned_total 596, so its retained ticks start at 22607). The uncensored per-turn counts (96 and 80) give the same picture: every derived eviction in s2all_r happened well before age 10, because derived items were admitted at most 54 turns earlier and the per-turn diffs show each batch evicted on the next turn.

Journal lines (`obs/journal_breakdown.txt`): each cluster writeback is 10 lines (SchemaVersion, ObservedEvent, EventNote, Contains, ClusterType, ClusterSource, About, the `;;;` header and 2 attention lines). The defaults arm wrote 128 of these blocks, 64 enrichment and 64 episode clusters, through the legacy active-set writeback (s2-exit-check saw the same 60+60 pattern). s2all_r wrote 36 (18+18) and s2all_off 30 (15+15), through eviction_writeback, each with a WMTMLTI line. None of the three arms wrote a DerivedBelief line.

## Recall spot-checks (10, by id; obs/spot_judgments.txt)
I judged each case by whether the items only one arm has are on the query note's topic.

Mean top-10 overlap with s2all_off is 6.7 for s2all_r (min 4) and 4.4 for defaults_r (min 0, turn 45).

s2all_r vs s2all_off (reasoner effect, same config):
| turn | query | verdict | why |
|---|---|---|---|
| 12 | ep-note-20261202T084741Z | same | r gains the on-topic 01:51 COORDINATION note but also the off-topic fact-petta-chem-v2-calibration |
| 41 | ep-note-20261202T115634Z | worse | off has the 02:45 note on the uncosted test itself; r swaps in fact-journal-conventions and fact-calibration-v2-progress |
| 44 | ep-note-20261202T125029Z | better | r has m04 CLOSED (same task) and same-hour m06/m12 notes; off has journal-conventions and evlink2 |
| 3 | ep-note-20261202T083005Z | worse | off has the 01:20 CORRECTION on the same probe loop; r adds the petta-chem fact |
| 19 | ep-note-20261202T085354Z | better | r has the 01:51 COORDINATION and 01:47 POSTCHAIN notes, both about the sibling thread |

Result: 2 better / 2 worse / 1 same. No derived item entered top-10 in any turn, so these swaps come from attention and eviction order shifting, not from derived content.

defaults_r vs s2all_off (config effect, reasoner on):
| turn | query | verdict | why |
|---|---|---|---|
| 45 | ep-note-20261202T135402Z | worse | off has 3 consolidation notes of the same kind; defaults has unrelated status notes (overlap 0) |
| 43 | ep-note-20261202T121712Z | worse | off has m04 CLOSED and same-hour notes; defaults has older prequery resume notes |
| 53 | ep-note-20261202T145521Z | worse | off has both linked m12 notes and promo-auto-fact-ecan-integration |
| 2 | ep-note-20261202T082925Z | same | both arms swap 2 notes of the same img_order_probe thread |
| 24 | ep-note-20261202T093225Z | same | both arms hold same-task imgfix notes |

Result: 0 better / 3 worse / 2 same. This fits inherited unbounded STI (1e30-1e39) holding old high-STI notes in place.

Admitted derived beliefs (s2all_r; last batch 236 results, 5 resident at the end): the kinds are Coref 115, ScaleOpposite 29, Agent 22, Member 22, Patient 11, PartOf 10, Possession 7 and Theme 6, and all are single-source. Two resident examples: "sk_portion_1__ep_note_20261201T053945Z is part of sk_group_1__...", and "the theme of sk_supersede_1__... is ep_note_20261201t005316z". They are correct by construction, but they restate one note's own parse and add nothing a reader of the source note lacks. The gate already refused 166 trivial restatements in that batch. Zero promotions, contradictions and corrections occurred, so there was nothing of those kinds to judge.

## Interpretation
1. The reasoner ran: 55 worker runs in each "on" arm, and admits in 22-23 turns.
2. The reasoner does not perturb attention. s2all_r and s2all_off match on STI and LTI maxima, on WM size and in the 55-turn eviction totals. The derived evictions replace part of the recalled-item churn.
3. Derived beliefs are evicted before writeback. In s2_all, writeback needs age >= 10 and utility >= 3.0. Derived items enter with utility 0 and derived_eviction_penalty 1.5, so they lose the composite tie and leave at age 1-2. Result: 0 DerivedBelief lines.
4. Defaults: the STI of about 2e39 is inherited legacy state (the source already holds 5.3e30 and bounded_stimulus is off). New derived items enter at STI 0.9 and cannot compete, so 56 of them are evicted in the same turn. The reasoner does not cause this.
5. Turn time: the reasoner-on arms were not slower. s2all_off ran under concurrent load.

## Readiness per S2 flag (updates the s2-exit-check list with reasoner-on evidence)
- **M-12 bounded_stimulus, stimulus_max, attention_rescale_limit: ready.** STI max over the replay is 17.55 with the reasoner on and off. Without it STI reaches 2e39 and recall is worse (spot-checks 0 better / 3 worse).
- **M-07 forget_one_rule, forgetting_log_max: ready (already on).** Note that 500 records can cover fewer than 55 turns (pruned_total 596 here), so analyses need per-turn counts.
- **M-06 writeback_lti: ready.** It wrote 18 WMTMLTI lines; harmless. **recall_lti_weight 0.1: ready only with or after M-12**, as before.
- **M-05 composite_eviction, derived_eviction_penalty: need work.** With the reasoner on, it evicts every derived belief at age 1-2 (96 of 96). It is S2X-1 seen on real data.
- **M-03/M-11 eviction_writeback, promotion: need work.** 0 DerivedBelief with the reasoner on, because no derived item reaches writeback_min_age 10. They need a derived starting utility, a grace period of at least writeback_min_age, or a lower writeback_min_age.
- **M-02 usefulness_signal: need work.** Derived items have utility 0 because they are never in top-10 context, so they are never used (S2X-3).
- **S2X-4 recall_skip_noise, S2X-3 eviction_grace_cycles (2): on; no harm seen.** A grace period of 2 is below the writeback age, so it does not save derived items.
- **M-04 contradiction_resolution, E-07 statement_corrections: still built but not measured on real data.** The reasoner-on replay also produced 0 contradictions and 0 corrections, because the reasoner yields no negative conclusions that reach the store. They need seeded conflicts.
- **M-09 recall_semantic: not ready** (CPU time; off in this replay).
- **Reasoner (pettachainer) itself: runs reliably, but adds no recall value yet.** Its conclusions are single-note restatements and none reaches context.

## Open / for decision
- Recommendation: give derived beliefs a starting utility or a grace period of at least writeback_min_age turns. Choosing between these is a design decision outside this order; I can propose a follow-up task.
- Harness gap: in s2all_r, turns 46 and 54 show n_derived_active of 1 and 5 while reasoner_info is None. Admits come from pc_admit_state batches produced on an earlier turn, so the per-turn reasoner_info does not always line up. The totals use worker_runs, admitted and pc_admit_state, so this does not affect them.
- Reproducibility: the reviewer's s2all_off re-run matched every count. The reasoner arms can now be re-run from `obs/final_states/*/pc_shadow/worker_config.json`.

## Evidence
/srv/hive-evidence/t-2026-12-03-wmtm-s2-reasoner-replay/obs. Hashes: `obs/SHA256SUMS` on pop-os, the same list as SHA256SUMS.evidence in the repo. Branch local only, not pushed.
