## Summary
You asked whether the live WMTM shadow can run the 4 S1 flags (105 -> 130 goals) with no skipped goals and no timeouts by raising only the shadow budget from 20 s to 45 s. **Budget: yes. Step B as a whole: rolled back, for a reason unrelated to the budget or the flags.** Step A (budget only) ran 18 clean rows. Step B (the 4 flags at 45 s) ran 109 watched rows over more than 24 h: status ok and canary ok on every row, 0 timeouts, 0 budget skips; highest query time 33.71 s against 45 s. Then at c23788 (2026-12-04T22:19:51Z, after the +24 h check) the snapshot build failed with `KeyError: 's8.i1'`, the watcher's build_error trigger fired, and Step B was rolled back at 22:21:40Z to flags 6b5a9fd2 (Step A state). As the order requires, I stopped there and did not re-apply Step B.

Cause (reproduced offline): one malformed parse of a single note (ep-note-20261204T194009Z, sentence s08) produced an identity instance s8.i1 that mints no symbol; a nested shape still refers to it, and semparse-hitl emit.py:987 `content_symbol` does a bare `self.sym[iid]`. blocks.py:182 catches only EmitError, so this KeyError fails the whole snapshot instead of marking one sentence malformed. The same error recurs with flags 6b5a9fd2 (c23792, c23805, c23820, c23834; E/post_rollback_build_errors.txt), so it is not caused by the 4 flags; it stopped by itself from c23847 (I did not confirm whether that is because the note left the input set).

Open for a human decision: (1) whether to re-apply Step B (new task; I recommend yes, together with a guard so a non-EmitError in one note marks that note malformed; the vendored semparse-hitl fix should go to its owner). (2) T7 cannot be scored automatically; 20 distinct xr conclusions need W/R verdicts (list below). (3) add_fail=1 on 17/109 rows (15.6%, under the 35% floor; cause not found). (4) Most admitted pc_deduction items are evicted in the tick they are added. (5) Goal counts grew to 356, past the planned 130; the fit puts the 45 s total at about 336 goals.

## Outcome
Step A clean. Step B applied 2026-12-03T21:48:20Z, clean through the +24 h check, then **rolled back** 2026-12-04T22:21:40Z on build_error c23788 (E/stepB_ROLLBACK, E/stepB_watch.log, E/addfail/spec_c23788_x2zditnf.json). Flags live now: 6b5a9fd2 (Step A); pin 5c097594. admit.json moved to admit.json.stepB-rb-20261204T222140Z.

## Rollback (c23788)
| cycle | goals | build_error | flags |
|---|---|---|---|
| c23786 | 327 | none | 275c1900 |
| c23788 | 0 | KeyError 's8.i1' | 275c1900 -> rollback |
| c23792, c23805, c23820, c23834 | 0 | KeyError 's8.i1' | 6b5a9fd2 |
| c23847.. | 137+ | none | 6b5a9fd2 |

Trace at the live pin wmtm fd48815 with the live semparse-hitl (flags key semparse_hitl = semparse-hitl-24e37182, upstream commit 24e37182e64a20981d423ed1d851da6de5e3b3e8; blocks.py sha256 a9aeb967..., emit.py sha256 62b5b276...): pc_shadow.build_snapshot:559 -> _master_ops_snapshot:503 (ML.plan call, lines 503-505) -> master_loader.plan:129 -> semparse-hitl templates/tmpl/blocks.py:182 block_records E.emit (catches only E.EmitError, lines 166/183) -> emit.py:951 fill -> emit.py:987 content_symbol `self.sym[iid]` -> KeyError 's8.i1'. Note: the wmtm fetch script pins semparse-hitl 1f1a7a6f, but the live host runs 24e37182 via the flags file; the line numbers above are for 24e37182. The item ep-note-20261204T194009Z alone reproduces it at fd48815 + 24e37182: script E/repro/s8i1_tb.py, output E/repro/s8i1_tb.out (the review-1 numbers 597/506/133 were from my task worktree, not the live pin). It is present in every spec from c23786 onward and in none before. I did not change code: a guard is outside this order and is proposed above.

## Step A (budget 20 -> 45, nothing else)
flags before f9e59f74 -> after 6b5a9fd2 (pin 5c097594 unchanged). Backup: ../backups/wmtm-s1-step2-budget-20261203T1848Z.

| cycle | goals | prequery_s | total_s | skipped | timeouts | load1 |
|---|---|---|---|---|---|---|
| c23257 | 197 | 13.17 | 21.99 | 0 | 0 | 1.97 |
| c23274 | 84 | 8.74 | 11.01 | 0 | 0 | 2.2 |
| c23281 | 69 | 7.32 | 8.87 | 0 | 0 | 2.47 |
| c23282 | 68 | 8.24 | 9.87 | 0 | 0 | 2.13 |
| c23296 | 121 | 10.22 | 14.11 | 0 | 0 | 2.11 |
| c23312 | 114 | 9.63 | 13.54 | 0 | 0 | 2.19 |
| c23327 | 111 | 9.47 | 13.60 | 0 | 0 | 2.14 |
| c23342 | 89 | 8.15 | 10.71 | 0 | 0 | 2.03 |
| c23343 | 89 | 8.69 | 11.10 | 0 | 0 | 2.05 |
| c23344 | 89 | 7.78 | 10.23 | 0 | 0 | 1.96 |
| c23345 | 89 | 8.47 | 10.96 | 0 | 0 | 1.94 |
| c23346 | 89 | 8.43 | 10.98 | 0 | 0 | 1.86 |
| c23347 | 89 | 8.49 | 10.88 | 0 | 0 | 1.63 |
| c23348 | 89 | 7.84 | 10.19 | 0 | 0 | 2.16 |
| c23349 | 101 | 10.64 | 14.14 | 0 | 0 | 2.08 |
| c23364 | 118 | 11.04 | 14.98 | 0 | 0 | 1.97 |
| c23379 | 118 | 10.94 | 14.92 | 0 | 0 | 2.26 |
| c23395 | 88 | 9.53 | 11.78 | 0 | 0 | 1.72 |

## Step B pre-checks
- Pre-check 5: n=13 Step A rows, p95 prequery 13.17 s, +12 = 25.17 s < 45. Pass (E/precheck5.txt).
- Pre-check 4: 130 goals, set equal to A0/all, ops 1938 = 1938. Pass (E/precheck4/result.txt).

## Step B (4 keys, budget 45)
flags 6b5a9fd2 -> 275c1900; diff keys exactly shadow_extra_rules, shadow_label_replace, shadow_note_impl_goals, shadow_note_impl_premise (false). Switch 2026-12-03T21:48:20Z, load1 2.27.

- Rows: 109; status ok 109/109; canary ok 109/109; timeouts 0; skipped_budget 0; pred_fail 0; build_error 0 on these 109 rows (the 110th watched row, c23788, had build_error and triggered the rollback; see Rollback).
- add_fail: {0: 92, 1: 17}; max per row 1 (trigger is a single row >= 3, cos answer-1), share 15.6% (T3 floor 35%).
- prequery median 15.56 s, p95 17.76 s, max 22.00 s.
- Max query time 33.71 s (c23711, 356 goals); max total_s 53.42 s (c23783) includes prequery; the budget is applied to queries.
- Watcher coverage: shadow.jsonl(.1) has 110 Step B runs; the watcher logged 109. Missed: c23515 (293 goals, status ok, canary ok, timeouts 0, skipped 0, add_fail 0, pred_fail 0, query 25.81 s), so no trigger was missed. All Step B counts above are from the 109 watched rows; with c23515 included they become 110/110 ok, add_fail share 17/110 = 15.5%. Other cycle gaps > 5 are cycles with no shadow run (checked against shadow.jsonl), not lost rows.

### First-notes, +6 h, +24 h
First-notes (E/stepB_first_notes.txt): rows 1-3 clean. Its first "admitted: 0" was wrong and was corrected the same evening (10 admitted).

+6 h (E/stepB_plus6h.txt):
```
# Step B +6h check, done 2026-12-04T03:47-03:52Z (T0 = stepB_switch_ts 1796334500.47889)
rows: n=28, all status ok; canary ok 28/28; neg false 28/28; timeouts 0; skipped_budget 0; add_fail 0. No stepB_ROLLBACK. Watcher pid 2340056 alive. load1 2.5.
budget: fit total_s = -1.92 + 0.1427*goals_n (n=28) -> 45s at ~329 goals. max_g=325 (c23517), max_t=44.215s (c23517) = 0.785s headroom.
admissions since T0 (all admit-log entries with ts>=T0): 137 entries, 137 admitted.
forgetting_log: 500/500 records (pruning active; window rolls). pc_deduction evictions in window 183; new since 23:51Z baseline 148; ages of new: 0:64, 20:28, 2:16, 4:11, 1:11, 18:5. Live store: 35 items, 0 pc_deduction live.
open age-1 evictions: derived-pc_deduction-23448-72c04964 and -ffa6cab9 both evicted at tick 23449, age 1, reason None (normal eviction, no reason field recorded).
T1/T6: bot log from first line matching 2026-12-03T21:48:2 (line 5724878) to 5740830; pattern ^ImportError|wmtm pin.*(fail|mismatch)|pin expects|HTTP 429|status.?429|Too Many Requests; hits excluding my own tool-call/grep echo lines: 0.
FLAG: 64/148 new pc evictions at age 0, and 0 pc items live -> admitted deductions do not survive in WM; to be analysed in the report.
```
+24 h (E/stepB_plus24h.txt):
```
# Step B +24h check, done 2026-12-04T21:57:47Z (T0=1796334500.47889)
rows: n=107, status {'ok': 107}; canary ok 107/107; timeouts 0; skipped_budget 0; add_fail dist {0: 90, 1: 17} share 15.9%. ROLLBACK file: False. load1 2.15.
budget: fit total_s = -2.91 + 0.1425*goals_n (n=107) -> 45s at ~336 goals. max total_s 53.422 (c23783, 328g); max query 33.71s (c23711, 356g).
admissions since T0: 386 entries, status {'ok': 386}, admitted total 452.
forgetting_log: 500 records, ticks 23579-23783; pc_deduction evictions 193, ages [(0, 123), (1, 21), (2, 13), (3, 12), (7, 5), (12, 5)]; live pc items 5 ['derived-pc_deduction-23784-a565b2ca', 'derived-pc_deduction-23784-4cd4a5c2', 'derived-pc_deduction-23784-842b130a', 'derived-pc_deduction-23784-b26ad701', 'derived-pc_deduction-23784-daff8c44']; store 55 items, cycle 23786.
watcher: up; copier: up; specs 18.
T1/T6 (+24h): bot log from line 5724878 (first 2026-12-03T21:48:2) to 5796693; pattern ^ImportError|wmtm pin.*(fail|mismatch)|pin expects|HTTP 429|status.?429|Too Many Requests; hits excluding my own tool-call/tool-return/grep/evidence echo lines: 0.
T7 (+24h): stepB_admitted_by_rule.json has 10 admitted items; class counts {'other': 8, 'xr': 2}; xr/ni labels {'xr_supersedes_not_current_ap': 2}. 2 xr/ni conclusions need human W/R verdicts. No verdict file exists, so T7 cannot be scored automatically; the list goes in the report for review.
T7 caveat (+24h): stepB_admitted_by_rule.json was last written 2026-12-03T22:50:08Z and covers only 3 runs (10 items). The admit log holds 389 entries since T0 with 452+ admitted, so the T7 list above is INCOMPLETE. admit_log entries carry counts only (no item ids/rules); a full xr/ni list must be rebuilt from live-state derived items + forgetting_log ids, which is what the report will do and state as a limit.
T7 rebuild (+24h): scanned 110 shadow runs since T0 (shadow.jsonl.1+shadow.jsonl, ok queries only). xr/ni rule uses {'xr_supersedes_not_current_ap': 650, 'xr_contradicts_not_bt': 236}; 20 distinct proved xr/ni goals, listed in stepB_xrni_proved_since_T0.json. These are PROVED goals; admission is gated afterwards (known/trivial/cap drops), so this is an upper bound on admitted xr/ni. Human W/R verdicts still needed for T7.
```

## add_fail (cos answer 1)
Per-row distribution: Step A 18 rows, add_fail=0 on all 18. Step B 110 watched rows (incl. c23788): add_fail=0 on 93, add_fail=1 on 17, never above 1.

Cycles with add_fail=1 (cycle/goals): c23597/341, c23602/320, c23603/320, c23604/341, c23616/331, c23623/350, c23624/320, c23625/326, c23630/298, c23631/298, c23632/298, c23633/298, c23634/298, c23635/298, c23636/298, c23637/298, c23638/326. Streaks: c23597; c23602-c23604; c23623-c23625; c23630-c23638 (9 in a row, all at 298 goals). None after c23638.

goals_n link, checked: every add_fail row has goals_n >= 298; 0 of 28 rows below 280 goals; 17 of 82 rows at 280+. So add_fail appears only at high goal counts, but most high-count rows (65 of 82) do not have it; goal count is not enough to explain it. Cause not found (no af=1 spec was captured by the copier).

Step A key-level diff (E/stepA_key_diff.txt): only shadow_budget_s absent -> 45.0; 28 -> 29 keys, nothing else changed.

## T7: xr/ni conclusions (ids only), C/W/U on a sample I judged
Source: 110 shadow runs since T0, ok queries only (E/stepB_xrni_proved_since_T0.json). These are proved goals; admission is gated after proving, so this is an upper bound. stepB_admitted_by_rule.json stopped at 2026-12-03T22:50Z (3 runs) and is incomplete; the admit log has counts only.

| goal | rule | first | cycles | my verdict |
|---|---|---|---|---|
| (Not (Current sk_claim_1__fact_roadmap_v2)) | xr_supersedes_not_current_ap | c23445 | 74 | not judged |
| (Not (Current sk_group_2__ep_note_20261201T122843Z)) | xr_supersedes_not_current_ap | c23447 | 86 | not judged |
| (Not (Valid fact_system_load_management)) | xr_contradicts_not_bt | c23471 | 37 | U: not checked against source |
| (Not (Valid sk_assumption_1__ep_note_20261119T050440Z)) | xr_contradicts_not_bt | c23473 | 69 | not judged |
| (Not (Valid sk_claim_1__ep_note_20261119T160516Z)) | xr_contradicts_not_bt | c23478 | 35 | not judged |
| (Not (Current ep_note_20261203t172149z)) | xr_supersedes_not_current_ap | c23480 | 16 | not judged |
| (Not (Current ep_note_20261203t170432z)) | xr_supersedes_not_current_ap | c23480 | 16 | not judged |
| (Not (Current t062114z)) | xr_supersedes_not_current_ap | c23480 | 16 | U: bare time token, target not resolvable |
| (Not (Current t063106z)) | xr_supersedes_not_current_ap | c23480 | 16 | not judged |
| (Not (Current t073159z)) | xr_supersedes_not_current_ap | c23480 | 16 | not judged |
| (Not (Valid sk_assumption_1__ep_note_20261119T123617Z)) | xr_contradicts_not_bt | c23480 | 33 | not judged |
| (Not (Current ep_note_20261204t014104z)) | xr_supersedes_not_current_ap | c23516 | 72 | not judged |
| (Not (Current ep_note_20261204t035303z)) | xr_supersedes_not_current_ap | c23555 | 74 | C (superseded by ep_note_20261204t043450z) |
| (Not (Current sk_status_1__ep_note_20261204T030700Z)) | xr_supersedes_not_current_ap | c23563 | 72 | not judged |
| (Not (Current sk_group_1__ep_note_20261204T060006Z)) | xr_supersedes_not_current_ap | c23593 | 62 | not judged |
| (Not (Current 043450z)) | xr_supersedes_not_current_ap | c23593 | 58 | C in meaning, malformed entity id |
| (Not (Valid sk_rule_1__ep_note_20261204T060006Z)) | xr_contradicts_not_bt | c23593 | 62 | not judged |
| (Not (Current 080727z)) | xr_supersedes_not_current_ap | c23676 | 27 | C in meaning, malformed entity id (bare time token) |
| (Not (Current 05_43)) | xr_supersedes_not_current_ap | c23676 | 32 | W as stated: entity "05_43" is a parse artifact, not an item |
| (Not (Current ep_note_20261204t135955z)) | xr_supersedes_not_current_ap | c23732 | 13 | C (superseded by a later id) |

Sample result: 4 C (2 with malformed entity ids), 1 W, 2 U; 13 not judged. Pattern: the parser turns resume-point timestamps into bare entities (043450z, 05_43), which makes some conclusions unresolvable.

## Finding: deductions do not stay in WM
In the +24 h forgetting_log window, 123 of 193 pc_deduction evictions happened at age 0; 5 pc items were live out of 55. At +6 h it was 64/148 at age 0 and 0 live. The deductions are admitted with utility 0.0 and are pushed out in the same tick. Suggest a separate task on admission utility/STI for derived items.

## Review-1 changes
1. Rollback at c23788: now reported in Summary, Outcome and a Rollback section, with the cause; Step B line 52 corrected.
2. Evidence permissions: 63 files changed from 600 to 644, directories set to 755. (Review 2 found this incomplete; see Review-2 changes.)
3. cos answer 1: add_fail section with the streak cycles, the goals_n link check, and the per-row distribution for Step A vs Step B.
4. Step A key-level diff: E/stepA_key_diff.txt. T1/T6 and pin: pin sha 5c097594 is unchanged at the time of this rework (E/stepA_*.sha256; live check). The bot-log greps are still only described, not stored in E. The +6 h check started 1 minute early; left as is.
5. Note-derived wording in T7 verdicts reduced to ids.
SHA256SUMS re-hashed (66 files) and now includes stepB_ROLLBACK, the c23788 spec, post_rollback_build_errors.txt and stepA_key_diff.txt.

## Review-2 changes
1. Unreadable and unlisted evidence files: the cause was the read-only addfail spec copier (pid 3022642), which kept writing mode-600 files after the review-1 chmod. I stopped it at 2026-12-05T00:01Z, so the evidence set is now frozen. The 5 files it wrote late (spec_c23889, c23903, c23912, c23913, c23914; all post-rollback, none support a number in this report) are now 644. A final check finds 0 files that are not world-readable. SHA256SUMS was re-hashed after the freeze and covers every file.
2. Late progress posts: admitted; no change possible after the fact.
3. T1/T6 bot-log checks are now in evidence: E/T1_T6_botlog_check.txt has the log path, line range, pattern, exclusion filter, command, raw hit count (19), and the count after excluding my own tool-call/grep echo lines (1). That 1 remaining hit is listed with its log line (5740796): it is my own echo of the search pattern, not an ImportError, pin failure or 429. Real hits: 0.
4. Parser version: the report now names the live semparse-hitl commit 24e37182 (from the live flags key semparse_hitl) with file hashes, and states that it differs from the fetch-script pin 1f1a7a6f. The reproduction script and its output are in E/repro/, re-run at the live pin fd48815 (the script's build_snapshot call was adjusted to the fd48815 signature).
5. Trace line numbers now refer to fd48815 (pc_shadow 559/503, master_loader 129), not my worktree. The +6 h check started one minute early: left as is.

## Process notes
- Hive progress was late twice (40 min nudge on Dec 4) while I answered chat requests; a 21:17Z post wrongly said the +24 h mark had passed, corrected at about 21:28Z.
- The read-only add_fail spec copier was started late (after c23722), so the 17 af=1 rows have no captured spec.

Base: wmtm main 318cc89. Evidence: /srv/hive-evidence/t-2026-12-03-wmtm-s1-step2-budget (SHA256SUMS there, copied as EVIDENCE_SHA256SUMS).
