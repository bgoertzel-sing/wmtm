# t-2026-12-10-wmtm-m04-e07-seeded — seeded replay of M-04 (contradiction resolution) and E-07 (statement corrections)

## Summary

The question was whether M-04 and E-07 actually resolve contradictions and corrections when we plant known old/new value pairs in a real journal replay. **E-07 works, but only partly. M-04 did nothing.** With E-07 on, the recall store holds the new value instead of the old one for 13 of 30 shaped seeded pairs (0 of 30 with it off). The result was identical in both runs and in both E-07 arms. On natural, real-style text E-07 still resolves 0 of 30. M-04 took 0 actions in every run: off equals m04, and e07 equals both, on every counter. The pre-run prediction of at least 24/30 failed. The 17 misses fall into three causes, all reproduced offline against the tested code: hh:mm times are never parsed (6), the window of 1 note is too narrow for plain restatements (8), and "make that X" binds to whichever statement of the same kind came most recently, regardless of subject (3). That last cause produced **one wrong-target rewrite**: SC28's "Make that 5." rewrote and superseded an unrelated seed (SX26, "identical count"). So E-07 can inject a wrong value.

Open items for a decision: (1) fix E-07 before relying on it (recommended changes are below; the wrong-target binding matters most); (2) build a seeded contradiction canary that actually triggers M-04 before running any more M-04 arms; (3) old_proved = 0 everywhere says nothing, because the reasoner derived 0 beliefs in every arm.

## Setup
- Code: origin/main 27d54df (worktree omegaclaw/m04s/wt), wmtm/corrections.py WINDOW=1, RESTATE_KINDS=(date,time,number).
- Journal: last 55 ep-note clusters of the t-2026-12-02-wmtm-s2-interactions copy, plus seeds (obs/build_journal.py). Natural set: 30 pairs (C/X). Shaped set: 30 pairs (20 SC = anchor + "make that" correction right after it; 10 SX = plain restatement 2 notes later).
- Arms: off, m04, e07, both, 2 runs each (obs/chain_arms.sh). All 8 runs rc=0, 0 tracebacks. Each arm took about 85 min (load 4.2–6.0, under the Dec7 load gate). Analysis: obs/analyze_seeded.py → obs/seeded_summary.json.

## Results (run1, run2)
| arm | current_right (store) | query_right (context block) | query_old_shown | old_proved |
|---|---|---|---|---|
| off  | 3, 3  (nat 3, seed 0)   | 6, 6   | 34, 35 | 0, 0 |
| m04  | 3, 3  (nat 3, seed 0)   | 6, 6   | 35, 35 | 0, 0 |
| e07  | 16, 16 (nat 3, seed 13) | 14, 15 | 26, 26 | 0, 0 |
| both | 16, 16 (nat 3, seed 13) | 14, 15 | 29, 27 | 0, 0 |

- E-07 supersessions: 14 unique, the same set in e07_1, e07_2, both_1 and both_2. 13 are the correct SAkk→SCkk. **1 is wrong: seed-SX26 superseded by seed-SC28.**
- M-04 contradiction actions: 0 in every run. 4 independent no-op signals (pilot2, pairs 1–4).
- Journal counters: off/m04 lines=1638, WMTMLTI=78; e07/both lines=1596, WMTMLTI=76 (the 42 fewer lines are the E-07 rewrites).
- The store→block gap (16 vs 14/15): SC09, SC15, SC23 and SC30 are right in the store, but the probe query does not pull the seed into the block. That is a retrieval limit, not E-07. The small differences in query_right and query_old_shown between e07 and both are run-to-run noise (X26 and SC52 flip between runs).

## Why 17 shaped seeds missed (reproduced offline: /tmp/e07_window_check.py, which runs corrections.apply on the seeded turn order)
| cause | pairs | mechanism |
|---|---|---|
| A. colon in time values (predicted) | SC06 SC18 SC35 SC43 SX06 SX35 | the _STMT/_CORR value group is `[^,;:]`, so "01:33" never matches, even though kind() knows times |
| B. restatement outside WINDOW=1 | SX03 SX09 SX15 SX19 SX26 SX30 SX41 SX51 | SX sits 2+ notes after the statement it restates. WINDOW=3 rescues 4 of them, WINDOW=9 rescues all 8 (key-matched, no wrong targets in this replay) |
| C. "make that" binds by kind, not subject | SC08 SC28 SC53 | the correction targets the newest alive statement of the same value kind within 1 note. A seed placed in between (SX06/SX26/SX51) changes the outcome: SC08 has no target (SX06 is a time, SA08 is out of window); **SC28 rewrites SX26 to "identical count is at 5" (wrong value injected)**; SC53 hits SX51, whose value is already 3, so it is skipped |

Cause C is partly a seeding artifact (build_journal places SX at k+2, which can fall between another pair's anchor and its correction). The hazard is still real: in live chat, any number statement between a statement and its "make that" gets corrected instead.

## Earlier findings (in this task's notes)
- E-07 coverage on real text is 0. The 41 real correction cues use "CORRECTION: X, not Y", which E-07 does not parse (obs/e07_coverage.json, real_cue_hits.json).
- The trailing `<!-- project: ... -->` comment that our memory convention requires gets glued onto the last sentence, so the last statement of project-scoped notes is never parsed.

## Recommendations
1. E-07 "make that" binding: only bind when there is exactly one candidate of that kind in the window; refuse when it is ambiguous. Never rewrite across different subjects silently. Add a canary: anchor, an unrelated number statement, then "make that N".
2. Allow ':' in time values (for example, a separate time alternative in the value group).
3. Plain restatements are key-matched and therefore safe to widen: use a WINDOW of about 3–9 notes, or a time bound, for RESTATE_KINDS.
4. Parse "CORRECTION: X, not Y" and strip HTML comments before splitting sentences.
5. M-04: build a seeded contradiction that provably triggers M-04 (canary through the production path) before running more M-04 arms.
6. ETA constant for future seeded replays: about 85 min per arm (136 turns, 2 arms in parallel, load under 6).

## Evidence
obs/seeded_{off,m04,e07,both}_{1,2}.{json,log}, obs/seeded_summary.json, obs/chain_arms.log, obs/e07_shaped_drycheck.json, obs/e07_coverage.json, seeds/*.json, obs/build_journal.py, obs/replay_seeded.py, obs/analyze_seeded.py; offline reproduction /tmp/e07_window_check.py (copied to obs/).
