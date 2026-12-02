# t-2026-12-02-wmtm-m12-attention-growth: result 1

## Summary

You asked why live STI and LTI grow without bound, and for a bounded fix behind a flag that is off by default. The cause is one line: `wmtm/context.py:426` (`relevance_stimulus`, in since 502a5b8 on 2026-10-15). On each user turn, every matching resident gets `boost((s/smax) * (top_sti + 1.0))`. The boost scales with the current top STI, so STI feeds itself. Replayed on a copy of the live state, STI grows by a median of x1.48 per turn, and decay (x0.90 per tick) cannot catch it. Each boost passes 5% of its value to ATI, and 2% of ATI goes to LTI (`attention.py` `boost`), so those grow at the same rate. The values are saved in `_wmtm_state.json` and restored on restart, so the growth carries over. The saved backups show max STI 55 (Oct 15), 995 (Oct 19) and 3.7e30 now.

The fix is behind the flag `bounded_stimulus` (off): the best match gets a fixed `stimulus_max` = 10 (design s7.1a/s10 `sti_boost_on_use`), and the others get a share in proportion to their score. Because this changes the update itself, nothing is clipped at output. Saved values above 1000 are rescaled once per tier, and the order inside each tier is kept. With the flag off, the replay is byte-identical to main, and the full suite passes. In the shadow run on the copy over 25 cycles, values stay bounded: STI max 13-59, LTI max 10-12. With the flag off, STI reaches 2e35. All 25 context top-10 lists change, and no recall top-10 list changes. Spot-checks: 1 better, 7 same, 2 worse. Open point: the peak STI is still above the design's "about 0-10", although it is bounded (analytic limit 85.5 for an item that is the top match on every turn). If cos wants it nearer 10, a lower `stimulus_max` or the design's 2% decay is the next decision. No live change was made.

## Base and commits
origin/main 12d6b99. Branch hive/t-2026-12-02-wmtm-m12-attention-growth: 6d03731 (Do 2 fix + flags + README rows), e7b9404 (tests), plus this report. Not pushed.

## Do 1 diagnosis (copies: journal sha256 2beeed56..., state ddfd678c...)
- Compounding update: context.py:420 `top_sti = max(...)`, :426 `boost((s/smax)*(top_sti+1.0))`. Called each user turn from api.py:328.
- Flow to ATI/LTI: attention.py `boost`: `ati_flow = ati*0.02; lti += ati_flow`, `ati += amount*0.05`.
- Decay: store.py:124 -> `AttentionValue.tick` x0.90/0.97/0.995. It is multiplicative and cannot offset a boost proportional to the top value.
- Persistence: orchestrator.restore_state -> WMTMStore.from_dict restores sti/ati/lti as saved.
- Not the cause: these are fixed amounts: store.admit re-admission, item.touch +0.5, _reinforce +2, goal boost 2*overlap/n, credit +1.5/+3.
- Trace (obs/trace_stimulus.json): 20 recent note queries, main code. 57-58 of 59 residents boosted per turn. Max STI 3.66e30 -> 1.57e34, max LTI 2.2e29 -> 3.2e31. Per-item factor per turn: median 1.477, max 1.547, min 0.900 (never matched: decay only).
- Counterfactual (obs/counterfactual.py): from STI 5, 100 cycles. Main: 9.6 -> 943 (c9) -> 1.3e10 (c49) -> 7e18 (c99); LTI 1.4e16. Fixed scale: STI 6-12, LTI 1.5.
- Backups (_wmtm_state.json.pre-*): max STI 55 (Oct15), 41-995 (Oct17-21), 3.66e30 (Dec2, cycle 22582).

## Do 2 fix (flag off)
- runtime_config: `bounded_stimulus` false, `stimulus_max` 10.0, `attention_rescale_limit` 1000.0. README rows added.
- context.relevance_stimulus(..., stimulus_max=None): scale = stimulus_max when > 0, else top_sti+1 (old).
- context.rescale_attention(store, cap, limit): a tier with max > limit is multiplied by cap/max on all residents. It is a no-op once values are in range.
- api.py: only when the flag is on: rescale, then pass stimulus_max. Off = exactly the old call.

## Tests (tests/test_m12_attention_growth.py, 6)
- Flag off, 1,000 cycles: STI > 1e30 and LTI > 1e20 (reproduces the growth).
- Flag on, 1,000 cycles: STI <= 86, ATI <= 10.5, LTI <= 40. Matched items survive.
- Top match gets exactly stimulus_max (minus the 5% ATI share). stimulus_max <= 0 = old scale. Rescale keeps the order and skips small tiers. Defaults are off.
- Full suite: 1735 passed, 72 skipped, 4 xfailed, RC=0 (obs/tests_full.log).
- Flag-off replay, main 12d6b99 vs e7b9404, fresh and single, 17 steps each: diffs [], identical sha (obs/flagoff_replay.txt).

## Do 3 shadow (obs/shadow_m12.json; 25 recent ep-note queries as cycles; stimulus, recall, context order, tick)
| cycle | off STI max | off LTI max | on STI median | on STI max | on LTI max |
|---|---|---|---|---|---|
| 0 | 4.9e30 | 2.2e29 | 8.2 | 13.5 | 10.1 |
| 8 | 2.8e32 | 6.0e29 | 24.4 | 43.3 | 11.0 |
| 16 | 1.4e34 | 2.5e31 | 36.5 | 59.2 | 11.7 |
| 24 | 2.1e35 | 4.2e32 | 23.4 | 35.3 | 12.3 |
- Rescale factors at load: STI 2.7e-30, ATI 3.8e-29, LTI 4.5e-29. Residents 57-58, the same count in both arms.
- Context top-10 (sorted by total attention): changed 25/25, set changed 25/25. Recall top-10: changed 0/25 (recall ranks by match, not by STI).
- Spot-check (obs/spotcheck.tsv, ids only), 10 of 83 swaps spread evenly: better 1, same 7, worse 2. With the flag off, the top is held by whatever was boosted most in the past. With it on, recent matches decide, so notes of an older finished task can enter.

## Limits
- Queries are notes, not user turns. The stimulus and tick are replayed without the full cycle (reinforce, goal boost, eviction).
- Peak STI is bounded but above 10 (ambient credit and reinforce add fixed amounts on top).
- No live change. Turning it on goes through a switch plan; the first turn with the flag on rescales the saved state.
