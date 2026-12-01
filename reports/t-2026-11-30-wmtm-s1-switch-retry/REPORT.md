## Summary
You asked me to move the live WMTM shadow from d506783 to fd48815 (step 1), then turn on the 4 S1 flags (step 2). **Step 1 is adopted.** fd48815 has been live since 2026-12-01T03:12:06Z with all flags off (pin 5c097594, flags f9e59f74). The watch ran for 6 h 30 min under the answer-3 triggers, and none of them fired. **Step 2 was not done** because the plan's pre-check 5 fails: live prequery has never been under 12 s on either version. Per cos answer 4, shadow_budget_s is unchanged.

Open item: a separate task to make the 4 flags fit, either through a larger budget or a cheaper prequery. My proposal is at the end; cos files that task.

## Outcome
step 1 adopted (fd48815 live since 2026-12-01T03:12:06Z, 6 h clean under the answer-3 triggers); step 2 not done: pre-check 5 fails (prequery).

## Step-1 attempts
| # | task / dir | switched | ended | result | evidence |
|---|---|---|---|---|---|
| 0 | t-2026-11-26-wmtm-s1-switch (short first switch) | 11-26 17:11:53Z | 17:20:33Z | rolled back after 8.7 min (reason in that task's result.md) | ../t-2026-11-26-wmtm-s1-switch/rollback1_pin.txt |
| 1 | t-2026-11-26-wmtm-s1-switch (redo) | 11-26 17:36:25Z | 11-27 02:11:48Z | ROLLBACK on T3 (4th add_fail>0 row, c20779; old 3/24 h rule). add_fail had the same cause on both versions | ../t-2026-11-26-wmtm-s1-switch/result.md |
| 2 | this task, attempt1/ | 12-01 00:17:05Z | 01:07:23Z | ROLLBACK (canary): c21716 negative canary timed out at 2.011 s with load1 5.6, under the answer-1/2 rule then in force. The answer was not wrong; c21713 also had timeouts 1 with load1 9.09 | attempt1/ROLLBACK.txt, attempt1/rows_post_switch.jsonl, attempt1/monitor.log |
| 3 | this task | 12-01 03:12:06Z | watch end 09:42:56Z | **ADOPTED**: 34 rows, all ok | rows_post_switch.jsonl, monitor.log, step1_*.sha256, TRIGGERS_answer3.txt |

Attempt 3 under the answer-3 triggers, all checked by hand over every row (the watcher read only the current shadow.jsonl after the 08:50:21Z rotation):
- 34 of 34 rows had status ok.
- add_fail>0 on 0 rows; pred_fail 0; build_error 0.
- The canary never gave a wrong answer. The negative canary took 1.177 s at most (no 2.5 s timeout, and no row over 1.5 s for the trend rule).
- Timeouts on 1 row (c21964, load1 4.79), so no trigger.
- skipped_budget on 1 row (c21964, 4 goals). T4 did not fire because it was not 2 rows in a row.
- Live files still match: _wmtm_pin.py 5c097594, memory/_wmtm_flags.json f9e59f74.
- Watcher fix for future watches: also read shadow.jsonl.1, or evaluate the cumulative triggers from the watcher's own log of rows it has seen.

## Prequery vs the 12 s limit (pre-check 5)
| version / window | n | median | p95 | max | skipped_budget>0 rows |
|---|---|---|---|---|---|
| d506783, 24 h to 11-30 23:04Z | 15 | 16.92 | 21.57 | 22.14 | 2 |
| d506783, 24 h before 11-26 17:36Z | 17 | 13.16 | 21.89 | 22.97 | - |
| fd48815, 11-26 redo (excluding the c20473 load stall) | 62 | 13.09 | 22.07 | 24.28 | - |
| fd48815, attempt 3 (03:12-09:42Z) | 34 | 21.07 | 26.18 | 29.31 | 1 (c21964) |
p95 = statistics.quantiles(n=20, method='inclusive'). No live window had a median under 12 s.

c21964: prequery 26.02 s, warm 19.89 s, timeouts 1, skipped_budget 4, load1 4.79.

Load correlation (attempt 3): Pearson r(load1, prequery_s) = 0.81.
- load1 < 4: n 23, median 20.6 s.
- load1 >= 4: n 11, median 24.5 s.

warm_s median is 15.5 s, which is about 74% of prequery. The increase from 13 s (11-26) to 21 s (12-01) happened on both versions over time, so it tracks host load or KB growth, not fd48815.

## Proposal for the separate task (making the 4 flags fit)
Step 2 adds 25 goals: 105 -> 130 (+11 xr, +14 ni), about +24%. In the frozen all-on runs, the time after prequery was about 8-10 s (wall 17.7-24.1 s minus prequery 9.2-14.7 s).
- **A. Cheaper prequery (preferred).** Warm is about 15 s of about 21 s, and it is rebuilt every cycle. Cache or reuse the warmed KB across cycles, and rebuild only when notes change. Expected prequery: about 5-8 s, if the cache hits on most cycles. That would meet the 12 s limit with no change to the budget. This is an estimate; measure it first with an offline A/B on 20 live snapshots.
- **B. Larger budget.** Raise shadow_budget_s to 40 s. Expected all-on time: prequery p95 26 s + about 10-12 s of goals = about 36-38 s at p95, which fits 40 s with little margin at load above 5. This needs:
  - its own canary (skipped_budget 0 and timeouts 0 over at least 12 rows with flags off at 40 s);
  - rollback by restoring the flags file (f9e59f74) or budget value;
  - a check that the cycle length (about 5-9 min) absorbs the extra 20 s.
- **Recommended:** A, then re-measure. Use B only if A cannot bring p95 under about 15 s. Do the step-2 flags switch after either one passes pre-check 5 (rewritten to "p95 prequery + 12 s < budget").

## Revision 2 (answers review 1)
| review 1 finding | change | evidence |
|---|---|---|
| 1 (blocking): note-derived precheck3/spec.json (394,259 B) in the commit | Removed from the commit. Rebuilt the branch from base 7bc0072e5e6a, so the blob is in no commit on the branch (the old 9e16156 is unreferenced). The repo keeps only the sha d150b594... (precheck3/spec.json.sha256, which equals the pop-os A0/off reference) and counts (precheck3/spec_counts.txt: goal_rule 105, goals 105, label_fact 907, atom_src 907, master_ops 1935). The full spec stays on pop-os only. Grep of the report dir for `ep_note_2026` or `sk_*__`: no hits | evidence/precheck3/ |
| 2: no SHA256SUMS on pop-os | Wrote /srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry/SHA256SUMS over every file in the folder, including result.md, after removing __pycache__. `sha256sum -c` is OK for all entries | SHA256SUMS (pop-os) |
| 6a: no package shas (acceptance 1) | Recorded before and after: d506783 VERSION 2f335a0d, MANIFEST b2398a1a; fd48815 VERSION 753c3cec, MANIFEST 9b211799 (commit fd48815e7db2, tree 31748025). `sha256sum -c MANIFEST.sha256` rc 0 for both. _wmtm_pin.py has WMTM_VENDOR wmtm-fd48815 and EXPECTED_COMMIT fd48815e7db2... The package was reused from t-2026-11-26 and not rebuilt | evidence/package_shas.txt |
| 6c: T1 (pin ImportError) and T6 (HTTP 429) not checked | Checked the bot log by hand from the SWITCHED line (03:12:06Z) to the last watch row (09:40:56Z), 14,431 lines. After excluding my own tool-call echo lines, there are 0 ImportError, pin-mismatch or 429 lines | evidence/t1_t6_check.txt |
| 6b: first-notes counts (acceptance 2) | Not recoverable. The shadow rows do not log notes or admitted conclusions, and I did not record them at switch time. What exists: the first 3 rows (c21833, c21835, c21840) are ok, with canary ok, 0 timeouts and 0 skipped. This acceptance item is left open and stated as a gap | rows_post_switch.jsonl |
| 6d: c21964 load reading borderline | Agreed. Load was 4.79 when the watcher saw the row and 4.50 at row start, but 3.56-3.65 in the two minutes before. As written, the rule did not fire. A future watcher should read load at row start_ts | monitor.log |
| 6e: pre-check 2 at 1610 vs 1614 passed | The 4 tests moved to environmental skips (precheck2_skips.out). There were 0 failures. Not re-investigated in this task | precheck2_tests.out, precheck2_skips.out |
| 3, 4, 5 | No change: the reviewer reproduced the numbers | - |
