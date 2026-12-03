# t-2026-12-02-wmtm-s2-interactions: result 2

## Summary

You asked me to fix the flag interactions that the S2 exit check found (S2X-1..3) and to re-check the store replay with every S2 flag on (s2_all). All three are fixed on this branch. Under s2_all, promotion at eviction works again (S2X-1). Newly recalled items are no longer evicted at age 0 ahead of background items (S2X-3, a grace period of 2 cycles). The two §12 writeback tests now have variants that evict the item, and both pass (S2X-2). The replay also showed a fourth problem, which the order did not ask for: recall kept admitting a noise cluster that cleanup then evicted in the same turn. That fix (S2X-4, recall_skip_noise) is now off by default and on only in configs/s2_all.json, so with default flags nothing changes.

Result 2 fixes review 1. The "+S2X-4" replay column in result 1 came from a run that had semantic recall on and skipped its first turn. That run is now labelled as confounded and is no longer used. A clean rerun (semantic recall off, all 55 turns) shows that S2X-4 does only one thing: the noise cluster's 50 age-0 evictions go to 0. STI, LTI and utility maxima are unchanged, and recall overlap is 8.2 of 10. Full suite: 1801 passed, 76 skipped, 7 xfailed. Still open: the reasoner and M-09 semantic recall were off in the replay, so promotion of derived items on real data has not been measured. The grace default of 2 is tuned on the synthetic §12.3 simulation only (see Limits).

## Review 1 findings -> changes
| # | finding | change |
|---|---|---|
| 1 | recall_skip_noise default on changes default behaviour; S2X-4 not ordered | e879acd: default False (wmtm/runtime_config.py), on in configs/s2_all.json; README row says default off. New test test_default_is_off; the off-path test now also runs with default flags (parametrized defaults / flag_off). |
| 2 | "+S2X-4" arm had recall_semantic true and turn 0 at 338.7 s (cycle skipped) | Old file renamed obs/replay_s2all_s2x4_CONFOUNDED_semantic_on.json (kept, not used). Clean rerun obs/replay_s2all_s2x4_r2.json: recall_semantic false (flags in the file), cycles 22602..22656 as arm 1, max turn 5.9 s. All numbers below were recomputed from the evidence files and the final state files. |
| 3 | 10 recall spot-checks by id missing | Table below. |
| 4 | no SHA256SUMS in the evidence dir | /srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/SHA256SUMS added (same content as the repo's SHA256SUMS.evidence). |
| 5 | S2X-3 has no design citation; lowest() docstring wrong | e879acd: wmtm/eviction.py comment cites §3.5 (design doc l.137-140, utility exists "to inform eviction decisions"; record_use/record_miss need a cycle to happen) and §7.1c (l.270-274, lowest composite is evicted). The grace period is a design addition, which the order allowed. The lowest() docstring now says: items past grace go first, then the lowest composite, and ties go to the longest survivor. |
| 6 | grace=2 is fragile | Noted in the DEFAULT_GRACE comment and under Limits. |
| 7 | decision question for cos in the report | Removed. No decision is asked here. |

## Commits (branch hive/t-2026-12-02-wmtm-s2-interactions, base origin/main 6564c90 + s2-exit-check 42f1788)
| id | commit | change |
|---|---|---|
| S2X-1 | 738a5e5 | item.survived: a survival count that the §7.1b age reset does not touch. Promotion and writeback at eviction (writeback.py select_evicted) use survived (§3.1 l.68, §7.2 l.290, §10 l.403). |
| S2X-3 | 3948548 (+ e879acd docs) | eviction_grace_cycles (default 2, read only under composite_eviction): items younger than grace rank after items past grace; ties go to the longest survivor. 0 = off. |
| S2X-2 | 4fa18de | s2_all variants of the two §12.2 writeback tests, with the item evicted. The active-set originals stay strict xfail under s2_all. |
| S2X-4 | 6bb2caa (+ e879acd default off) | recall_skip_noise: recall skips clusters that stale-cleanup Tier 0 would evict as noise in the same turn. Not ordered. Off by default, on in s2_all. |
| review 1 | e879acd | see the table above |

## Tests
- Full suite at e879acd: 1801 passed, 76 skipped, 7 xfailed.
- tests/test_design_s12_s2all.py + tests/test_s2x4_recall_skip_noise.py: all pass except the expected xfails (the 2 active-set writeback originals and GAP-7/GAP-8).

## Replay (55 turns, s2_all, recall_semantic off, reasoner off)
Same journal/state copies as the exit check (copy/), and the same 55 query hashes in both arms (checked). The eviction counts come from the forgetting log in each arm's final state, counting records with evicted_at_tick >= 22601 (this replay only).

| measure | arm 1: s2_all + S2X-1..3 | arm 2: + S2X-4 (r2, clean) |
|---|---|---|
| cycles | 22602..22656 | 22602..22656 |
| residents | 45-59 | 44-60 |
| turn time median / p95 / max | 4.70 / 5.93 / 6.2 s | 4.88 / 5.79 / 5.9 s |
| STI max / LTI max | 17.6 / 18.9 | 17.6 / 18.8 |
| utility max | 272.1 (result 1 wrongly said 261) | 272.1 |
| corrections | 0 | 0 |
| replay evictions (records) | 500 | 496 |
| age 0 / age 1 / age 2 | 50 / 0 / 414 | 0 / 1 / 430 |
| fact-evlink-2026-09-03 (noise) evictions | 50, all at age 0 | 0 |
| recall top-10 overlap vs arm 1 | - | mean 8.22, min 6 |

The only clear effect of S2X-4 is that the noise cluster's admit/evict loop stops. The recall slot it used goes to another cluster, so there are a few more ordinary age-2 evictions. STI/LTI stay under the M-12 bound of 20. The reviewer's own run reports 3 age-0 evictions for the same arm. That count is over the whole final log; the replay ticks alone have 0 here.

### Recall spot-checks (top-10 by id, every 6th turn)
| turn | query sha12 | overlap | only arm 1 | only arm 2 |
|---|---|---|---|---|
| 0 | 566809e61c50 | 9 | ep-note-20261202T083946Z | ep-note-20261202T085205Z |
| 6 | d4cc0557ccf4 | 9 | ep-note-20261202T060601Z | ep-note-20261202T055526Z |
| 12 | 74a4640f5647 | 10 | - | - |
| 18 | dff70f888c7a | 8 | T105334Z, T081149Z | T093225Z, T141502Z |
| 24 | 9d97a11ac28b | 8 | T083834Z, T060248Z | T053726Z, 20261201T181951Z |
| 30 | 14ca8e8615c7 | 7 | T083834Z, T081149Z, T090027Z | T060601Z, T105334Z, T121119Z |
| 36 | 1201e4963ddd | 7 | T084218Z, T081149Z, T060601Z | T090742Z, T055526Z, T105836Z |
| 42 | 87beaa41841b | 8 | T053726Z, T105334Z | T105836Z, T094549Z |
| 48 | 04ea358e9fa1 | 7 | T121712Z, T094549Z, T105334Z | T053726Z, 20261117T213745Z, 20261201T180613Z |
| 54 | 935ed446306d | 8 | T135654Z, T141502Z | 20261202T005110Z, T053726Z |

(ids are ep-note-20261202T... unless another date is shown.) In every turn, the items that differ are other episodic notes of similar rank. The noise cluster appears in no recall list in either arm, because in arm 1 it is admitted and evicted inside the same turn.

## Limits
- grace = 2 is tuned on the §12.3 synthetic simulation only. Useful lifetime for grace 0/1/2/3/5/10 is 0 / 1.0 / 6.67 / 4.1 / 4.58 / 3.23. At grace 3, useful residency falls below the test floor of 6. Grace 2 is the only value where both §12.3 checks hold, and its lifetime figure rests on 3 useful evictions. This should be re-measured on real turns before s2_all is switched on live.
- The reasoner was off, so no DerivedBeliefs were produced: promotion is measured only in the §12 tests.
- M-09 semantic recall was off (CPU without an embedding cache).
- The turns are journal notes, not real user turns. No live change was made. The report holds ids, hashes and counts only.

## Evidence
/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/: copy/, obs/replay_s2.py, obs/replay_s2all.json (arm 1), obs/replay_s2all_s2x4_r2.json (arm 2), obs/replay_s2all_s2x4_CONFOUNDED_semantic_on.json (result 1's arm, kept for the record), SHA256SUMS.
