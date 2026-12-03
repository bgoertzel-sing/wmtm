# t-2026-12-02-wmtm-s2-interactions: result 1

## Summary

You asked me to fix the flag interactions that the S2 exit check found (S2X-1..3) and to re-check the store replay with every S2 flag on (s2_all). All three are fixed on this branch, and the replay turned up a fourth one (S2X-4), which is also fixed. Under s2_all, promotion at eviction now works again (S2X-1). Newly recalled useful items are no longer evicted at age 0 ahead of background items (S2X-3): simulated useful lifetime went from 0 to 6.67 cycles. The two §12 writeback tests now have variants that evict the item, and both pass (S2X-2). Recall no longer admits a noise cluster that stale cleanup then evicts in the same turn (S2X-4): age-0 evictions in the 55-turn replay went from 50 to 0.

All fixes are behind flags. Their defaults are on only where the parent flag is already off by default, so with default flags nothing changes. Full suite: 1799 passed, 76 skipped, 7 xfailed. Still open: the reasoner was off in the replay, so promotions of derived items are still unmeasured on real data, and M-09 semantic recall was off in the replay (CPU cost, as before). Your decision: whether to keep eviction_grace_cycles at 2 and recall_skip_noise on as defaults.

## Commits (branch hive/t-2026-12-02-wmtm-s2-interactions, base origin/main 6564c90 + s2-exit-check 42f1788)
| id | commit | change |
|---|---|---|
| S2X-1 | 738a5e5 | item.survived: a survival count that the s7.1b age reset (forgetting._evict_aged_low_utility) does not touch; promotion/writeback at eviction (writeback.py select_evicted) use survived instead of age. s2all promotion test passes. |
| S2X-3 | 3948548 | eviction_grace_cycles (default 2, wmtm/eviction.py:17): in the composite ranking, items younger than grace rank after items past grace; ties go to the longest survivor. 0 = off. Read only when composite_eviction is on. Sweep 0/1/2/3/5 -> useful lifetime 0/1/6.67/4.1/4.6, so 2 was chosen. |
| S2X-2 | 4fa18de | s2_all variants of the two §12.2 writeback tests that evict the item (s7.2 decides at eviction): DerivedFrom promotion and EnrichmentNote at eviction both pass. The active-set originals stay strict xfail under s2_all (by design, eviction_writeback replaces that path). |
| S2X-4 | 6bb2caa | recall_skip_noise (default on, wmtm/api.py:338): recall skips clusters that stale-cleanup Tier 0 would evict as operational noise in the same turn. The noise list is unchanged. Test tests/test_s2x4_recall_skip_noise.py covers on and off. |

README flag rows added for eviction_grace_cycles and recall_skip_noise.

## Tests
- Full suite: 1799 passed, 76 skipped, 7 xfailed (before the task: 1793 pass / 8 xfail).
- tests/test_design_s12_s2all.py + tests/test_s2x4_recall_skip_noise.py: 26 passed, 4 xfailed. The remaining xfails are the two active-set writeback originals (S2X-2, not applicable with eviction_writeback) and the GAP-7/GAP-8 ones that were already xfail.

## Replay (55 turns, s2_all, recall_semantic off via S2X_NO_SEMANTIC, reasoner off)
Same journal/state copies as the exit check (copy/ sha 3d776de1 / 87623753), same 55 queries (query hashes are identical between runs).

| measure | s2_all with S2X-1..3 | + S2X-4 |
|---|---|---|
| age-0 evictions | 50 (all fact-evlink-2026-09-03, admitted and evicted each turn) | 0 |
| age-2 evictions | 414 | 461 |
| forgetting-log records | 500 (cap) | 500 (cap) |
| residents | 45-59 | 49-60 |
| turn time median / p95 | 4.70 s / 5.93 s | 5.02 s / 6.30 s (load ~6 during this run) |
| STI max / LTI max | 17.6 / 18.9 | 19.1 / 19.2 |
| utility max | 261 | 826 |
| corrections | 0 | 0 |
| recall top-10 overlap | - | 4.5 of 10 on average |

- With S2X-4, the recall slot that the noise cluster took every turn now goes to another cluster. That explains the recall changes and the extra age-2 evictions (one more ordinary item per turn passes through).
- The bounds from M-12 still hold (STI/LTI under 20).

## Limits
- The reasoner was off, so there were no derived items: promotion of DerivedBeliefs is measured only in the §12 tests, not on live data.
- M-09 semantic recall was off in the replay (CPU without an embedding cache, same as the exit check).
- The turns are journal notes, not real user turns. No live change was made. The report holds ids, hashes and counts only, no note text.

## Evidence
/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/: copy/ (journal + state copies), obs/replay_s2.py, obs/replay_s2all.json, obs/replay_s2all_s2x4.json. Checksums are in SHA256SUMS.evidence.
