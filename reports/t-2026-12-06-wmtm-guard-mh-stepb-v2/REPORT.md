## Summary

Review 1 asked for a +24 h watch after the re-pin. It ran to its 24 h wall-time cap at 16:59:45 Dec 8 with **0 TRIGGER or ROLLBACK lines**: 98 rows (cycles 25569..25918), 1 load-excluded row as the watcher counted it (3 by cycle-time load, see review 2 row 4), clean coverage 85985 s (415 s short of a full clean day), 639 parses with 0 errors and 0 hitl_pin refusals, and 29 worker runs that all ended at the normal quota stop (cumulative fields of the last ROW since T; review 2 corrected an earlier 810/34 that double-counted one PARSEWIN window). Every row was status ok with canary ok; 0 skips, 0 timeouts, 0 add_fail. Step B of the WMTM guard is still applied and working, and so is the sentence-pin fix that was added while reviewing it. The pin fix moves vendor wmtm-d24220e to SENTENCE_PIN=ea005032. Before the fix, the sent1 semparse worker had silently refused all 680 runs for about 42 h. That happened because Step 2 moved the semparse_hitl flag to ea005032 while semparse_sentence.py:41 still hard-coded 24e37182. After the fix, the second watch (watch_pinfix2.py, started 16:59:06 Dec 7) reached "2026-12-07T23:45:45 WATCH6H n=26 excluded=2 clean_s=22452 wall_s=24399 clean". That means 0 TRIGGER or ROLLBACK lines, 180 ok parses, 0 errors, 0 hitl_pin refusals, and 6 worker runs ending in share_full (the normal quota stop). The first pin-fix watch rolled back at 16:37 because of host overload (load1 9.28 from cetta jobs), not because of the fix. Watch v2 added a load gate and parse-health triggers so that neither problem can hide or cause a false alarm again. My recommendation is to keep Step B and the d24220e pin applied.

Still open for a human: (1) **push and merge d24220e**. It exists only on the local branch hive/t-2026-12-06-wmtm-guard-mh-stepb-v2 in wmtm-module and is on no remote, because this host has no GitHub credentials. (2) The load-gate threshold PSI60>1 may be too cautious. The 19:53 exclusion came from PSI alone (load1 2.76) with 0 skips and 0 timeouts. Retuning it is optional. (3) The earlier follow-up still applies: watcher rows should log semparse_items.

## Review 1 follow-up (done, 2026-12-08)

| review finding | status |
|---|---|
| 1 report not committed | fixed: committed on branch hive/t-2026-12-06-wmtm-guard-mh-stepb-v2 (base fd48815) in 0faeaa7, aab654c; T7/admission samples 7d278c2; trip-row fit 62f4de0; C/W/U labels 9c790e1; before/after vs step 1 27164db |
| 2 +24 h from re-pin not done | done: watch_pinfix2.py T=1796687946 (16:59:06 Dec 7), pid 3305645, log glsb/watch_pinfix2_24h.txt (copied to evidence pinfix/). Final line `2026-12-08T16:59:45 WATCH_CAP24H n=98 excluded=1 clean_s=85985 wall_s=86439` (the '(no trigger, short of 6h clean)' suffix is hard-coded text in watch_pinfix2.py:113; for this run it means short of 24 h clean by 415 s). 0 TRIGGER/ROLLBACK |
| 3 pin-fix watches missing from evidence | fixed: /srv/hive-evidence/t-2026-12-06-wmtm-guard-mh-stepb-v2/pinfix/ (9 files: watch_pinfix.py/.txt, watch_pinfix2.py/.txt, pinfix_apply.sh, pinfix_rollback.sh, pinfix_start.sh, pinfix2_start.sh, _wmtm_flags.json.bak-prepinfix); +24 h log copied at close |
| 4 evidence integrity | fixed: all pinfix/ files o+r; SHA256SUMS regenerated 10:32 Dec 8 and again at watch close 17:20 Dec 8 (72 entries, includes pinfix/watch_pinfix2_24h.txt sha256 23ed468d...); `sha256sum -c SHA256SUMS` exit 0; earlier lists kept as SHA256SUMS.prev-20261207 and SHA256SUMS.prev-20261208 |
| 5 step 2 parse health | acknowledged + fixed going forward: step 2 / Step B watchers had no parse-status check; 680 hitl_pin refusals 21:05 Dec 5 to 14:58 Dec 7. watch_pinfix2.py:94 (PARSE_HITL_PIN) and :95 (PARSE_EXC) now trigger on every row, never load-excluded (:90) |

### Review 2 corrections (2026-12-08)
| review 2 finding | status |
|---|---|
| 1 note wording in the repository | fixed: the 'basis' column of the C/W/U table is removed (hash, rule, source id and label kept); the basis text is now /srv/hive-evidence/t-2026-12-06-wmtm-guard-mh-stepb-v2/cwu/cwu_basis.md. The one quoted qualifier in the 'Reading' paragraph is paraphrased. The unpushed report commits were squashed onto d24220e so no commit on the branch adds note wording; the old history is kept on local branch backup/stepb-v2-pre-review2-68e29c1 (not for push) |
| 2 +24 h parse totals overstated | fixed: 639 parses, 0 err, 0 hitl_pin, 29 quota runs, from the last ROW's cumulative fields since T. The 810/34 figures summed PARSEWIN lines, and the log holds two lines with since=1796687946 (DRY=1 pass 00:10:04 and real start 00:10:30), so the first 180-parse / 6-run window was counted twice |
| 3 watcher not continuous | acknowledged: the 6 h watcher (pid 2797858) exited at 23:45:45 Dec 7 (WATCH6H); the 24 h watcher (pid 3305645) started at 00:10:03 Dec 8 with the same T and evaluated the gap's rows retroactively. Coverage is complete, but for those 24 min a rollback would have been delayed by up to ~25 min. This was two watchers over one window, not one continuous watch from 16:59:06 |
| 4 LOAD_EXCLUDED uses PSI at read time | acknowledged: watch_pinfix2.py reads load1/PSI when it reads a row, not at the cycle's time. Rows 25584 and 25597 (excluded by the 6 h watcher at PSI60 1.28 / 2.07) were read at 00:10 by the 24 h watcher at PSI60 0.0, load1 2.88, and counted clean. So 'excluded=1' undercounts; true cycle-time exclusions in the 24 h window are 3 (25584, 25597, and the 00:24:32 row). No verdict changes: all three had 0 skips and 0 timeouts. For the PSI gate retune (open item 2), the gate should store load/PSI at spec_ts, not at read time |
| 5 canary difference not explained | explained below |

#### Canary difference (canary_pinfix/canary_out.json)
The canary compares the cached sentence-1 reply for user-3290c3bf60d9.s01 (written under the 24e37182 templates) with one live call under ea005032. Its pass condition was that the live call completes through the production path (require_pin accepts ea005032, 1 call, 18.3 s, valid parse JSON); it was not an equality check, and the earlier report should have said so. The differences, all expected from the pin change:
- prompt_sha256 257425b2... (cached) vs 8cdd507c... (new): PROMPT_CATALOG.txt differs between the two template pins.
- Schema: the cached record has block, manifest_id, prompt_body_sha256 (written by the block-mode cache writer); the new record has mode=default (direct gateway_parse_fn call). These are record envelope fields, not parse content.
- Content: both parse the witness x1 and named entity n1 with the same postmodifier a1. Under ea005032 the phrase giving the position number is G00 unmapped instead of named-entity n2 + postmodifier a2, so 3 instances / 2 unmapped vs 5 / 1. The P00 issue (headline with no verb) is no longer raised. raw_text is 735 vs 1109 chars because of the dropped instances and issue.
- Effect: fewer instances from such status lines, not errors; consistent with 0 parse errors and the before/after goal counts. The G00 gap is a template coverage point for the semparse-hitl repository, outside this order.

### +24 h watch close (16:59:45 Dec 8)
| rows | cycles | excluded | clean_s / wall_s | total_s min/med/max | prequery mean/max | skips | timeouts | add_fail | load1 max | parses ok-log / err / hitl_pin | worker runs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 98 | 25569..25918 | 1 (00:24:32, load1 4.91, PSI60 1.19, 0 skips, 0 timeouts) | 85985 / 86439 | 15.9 / 19.5 / 34.2 | 14.7 / 28.3 | 0 | 0 | 0 | 4.91 | 639 / 0 / 0 | 29, all quota stop |

The only excluded row was triggered by PSI alone (load1 under 6), the same pattern as the 19:53 Dec 7 exclusion. This supports open item (2): PSI60>1 is probably too cautious.

### Per-step watcher rows (counts only, recomputed 00:21 Dec 8)
| watch | rows | cycles | pq mean/p95 s | total mean/max s | skips | timeouts | add_fail | load1 max | PSI60 max |
|---|---|---|---|---|---|---|---|---|---|
| step1 | 12 | 24775..24816 | 13.6 / 17.1 | 21.5 / 27.9 | 0 | 0 | 0 | 4.09 | n/a |
| step2 | 12 | 24827..24871 | 19.0 / 20.8 | 26.1 / 28.8 | 0 | 0 | 0 | 3.38 | n/a |
| step2 +6h | 46 | 24827..24997 | 18.1 / 20.8 | 24.7 / 30.8 | 0 | 0 | 0 | 3.15 | n/a |
| stepB run1 | 47 | 25002..25159 | 17.7 / 25.8 | 28.1 / 140.6 | 12 | 1 | 0 | 10.62 | n/a |
| stepB run2 | 86 | 25175..25445 | 15.2 / 23.4 | 20.4 / 33.4 | 0 | 0 | 0 | 6.39 | 2.47 |
| pinfix watch1 | 8 | 25518..25544 | 21.1 / 59.6 | 31.7 / 113.1 | 31 | 1 | 0 | 9.28 | 1.43 |
| pinfix watch2 (6h) | 26 | 25569..25638 | 17.2 / 22.9 | 22.9 / 34.2 | 0 | 0 | 0 | 6.59 | 2.07 |
| pinfix +24h (running, 00:21) | 60 | 25569..25672 | 16.9 / 22.9 | 22.6 / 34.2 | 0 | 0 | 0 | 4.07 | 0.0 |

Note: step1 p95 prequery is 17.1 here vs 15.3 in review 1; this table uses index int(0.95*n) on sorted values (n=12 gives the max). The final report will state the percentile method.

### Admission sample since the re-pin watch start (T=1796687946, 16:59:06 Dec 7; counts and ids only, recomputed 00:27 Dec 8)
Source: pc_shadow/admit_log.jsonl(.1). The window holds 122 admit rows, all with status ok. Totals: 12163 results, 20 candidates, 20 admitted. Drops: trivial 7331, known 3784, bad 989, no_live_source 39, asserted/negative/per_fact_cap 0.

| time | path | results | candidates | admitted |
|---|---|---|---|---|
| 12-07 18:03:19 | automated | 131 | 4 | 4 |
| 12-07 18:12:38 | user | 132 | 1 | 1 |
| 12-07 18:13:14 | automated | 108 | 2 | 2 |
| 12-07 18:44:42 | automated | 108 | 1 | 1 |
| 12-07 18:45:51 | user | 108 | 1 | 1 |
| 12-07 19:03:08 | user | 108 | 1 | 1 |
| 12-07 19:20:13 | user | 103 | 1 | 1 |
| 12-07 19:36:52 | user | 108 | 1 | 1 |
| 12-07 20:10:35 | user | 114 | 4 | 4 |
| 12-07 22:23:41 | user | 112 | 1 | 1 |
| 12-07 22:40:15 | user | 112 | 1 | 1 |
| 12-07 23:44:53 | automated | 130 | 1 | 1 |
| 12-07 23:54:43 | user | 130 | 1 | 1 |

### T7 cross-note sample
None of the 32 shadow rows since T has a query whose proof draws on more than one source note, so there is no cross-note result to sample in this window. Every proved goal seen so far comes from a single note, for example the Coref goal for ep_note_20261206T012459Z (STV 1.0/0.98).


### Row-by-row fit for the 16:37 trip (pinfix watch1, glsb/watch_pinfix.txt)
| cycle | prequery s | total s | skipped | timeouts | load1 | PSI60 | goals |
|---|---|---|---|---|---|---|---|
| 25518 | 17.4 | 23.1 | 0 | 0 | 3.95 | 0.00 | 131 |
| 25524 | 15.4 | 19.8 | 0 | 0 | 4.21 | 0.00 | 108 |
| 25536 | 16.8 | 22.6 | 0 | 0 | 3.26 | 0.00 | 107 |
| 25537 | 20.0 | 24.9 | 0 | 0 | 3.49 | 0.12 | 107 |
| 25538 | 13.9 | 17.2 | 0 | 0 | 3.43 | 0.00 | 101 |
| 25542 | 12.0 | 15.5 | 0 | 0 | 1.85 | 0.00 | 107 |
| 25543 | 13.6 | 17.1 | 0 | 0 | 2.74 | 0.00 | 107 |
| 25544 | 59.6 | 113.1 | 31 | 1 | 9.28 | 1.43 | 132 |

The first 7 rows have load1 under 4.3 and sit inside the Step B run 2 range (total 15.2 to 33.4 s). Only row 25544 is out of range. It coincides with load1 9.28 and PSI60 1.43 from cettapack cetta jobs, and its goal count of 132 is the same as normal rows. That fits host contention, not a regression from ea005032. Under watch v2 rules (exclude when load1>6 or PSI60>1), this row would have been LOAD_EXCLUDED: the budget and timeout triggers skip such rows, while the parse triggers still apply. Watch v2 and the +24 h watch have had no budget or timeout trigger on non-excluded rows.

### C/W/U labels for items admitted since T (16:59:06 Dec 7). These are ids and rules; the label is checked against the source note text in journal.metta.
The state holds 22 distinct derived-pc_deduction ids from cycle 25569 onward. 21 of them match a proof in the current admit.json; 1 has rotated out and is unlabelled.
Totals: C=15, W=1, U=5. Every item comes from a single note, so none is cross-note (this matches T7).

| hash | rule | source note | label |
|---|---|---|---|
| 389d675c | coref_agent | fact-evlink2 | C |
| 72b300cc | coref_patient | fact-evlink2 | C |
| 645b0f4d | coref_theme | fact-evlink3 | C |
| afbe8687 | coref_theme | fact-evlink2 | C |
| 5b8d9606 | coref_theme | fact-evlink2 | C |
| c8e7ded9 | coref_recipient | fact-evlink2 | C |
| 1ead8b6f | coref_recipient | fact-evlink2 | C |
| 082aba59 | coref_experiencer | ep-note-20261204T140107Z | U |
| 6185045a | coref_experiencer | ep-note-20261204T140107Z | U |
| b777fe88 | coref_member | fact-evlink2 | C |
| c3a8b1f3 | coref_member | fact-evlink2 | C |
| c0ed5aec | coref_possession | ep-note-20261205T193915Z | U |
| 0e096043 | subset_is_part | ep-note-20261204T140107Z | U |
| 7c3e7cef | xr_contradicts_not_bt | ep-note-20261205T193915Z | W |
| 63745cd9 | implication | ep-note-20261205T193915Z | C |
| 4dec6b39 | implication | ep-note-20261205T193915Z | U |
| 831ab58b | implication | ep-note-20261206T012459Z | C |
| c84301c5 | implication | ep-note-20261206T012459Z | C |
| 129863eb | implication | ep-note-20261206T012459Z | C |
| dfd38352 | implication | ep-note-20261206T012459Z | C |
| 8f88becc | implication | ep-note-20261206T034911Z | C |

Reading: the coref role propagation is reliable (11 of 13 are C; the 2 U come from the parse's role label, not from the rule). The implication items are correct but trivial restatements of an adjective. The single W is xr_contradicts_not_bt dropping a partial-scope qualifier present in the source note. That points to a hedge or modality gap in the parse, not in the guard.

### Before/after against step 1 (counts only, rows de-duplicated by cycle)
| metric | step 1 watch (watch_step1.txt, pin b99b15e) | after re-pin, +24 h watch so far (watch_pinfix2_24h.txt, d24220e), non-excluded rows |
|---|---|---|
| rows | 12 | 36 (of 37) |
| total_s min / median / max | 13.6 / 22.8 / 27.9 | 15.9 / 20.4 / 34.2 |
| prequery_s min / median / max | 9.8 / 13.9 / 17.1 | 12.2 / 15.2 / 28.3 |
| skipped_budget (sum) | 0 | 0 |
| timeouts (sum) | 0 | 0 |
| add_fail / pred_fail (sum) | 0 / 0 | 0 / 0 |

The step 1 watch did not log goal counts or PSI, so those columns can't be compared. Timing after the re-pin stays inside the Step B run 2 range (15.2 to 33.4 s total) and well below the 45 s query budget. The median is close to step 1's, and the higher maximum comes from heavier goal counts (up to 143). There are no skips or timeouts on either side. The fix also restores parsing (0 err since T), which step 1 could not do.

## Details (answer 5: pin fix + watch v2)

### What changed
- Defect: wmtm semparse_sentence.py:41 SENTENCE_PIN=24e37182, and require_pin() at :160 refuses any other value. Step 2 (20:47 Dec 5) set semparse_hitl to ea005032, so 680 runs were refused as hitl_pin from 21:05 Dec 5 to 14:58 Dec 7. The 24 h Step B watch (run 2) could not see this, because it had no parse-health trigger.
- Fix: commit d24220e, which sets SENTENCE_PIN=ea005032. The suite passed 1630 tests. vendor/wmtm-d24220e is identical to wmtm-b99b15e apart from semparse_sentence.py, VERSION and MANIFEST. The canary passed. The fix was first applied at 15:10:24 Dec 7. Flags are unchanged (sha 116de1fd).
- Pin-fix watch 1 (watch_pinfix.txt): SKIPPED_BUDGET fired at 16:37:44 on cycle 25544 (load1 9.28, prequery 59.6 s, 31 skips, 1 timeout, canary ok), and pinfix_rollback.sh ran with rc=0. Cause: host overload from cettapack cetta jobs, the same pattern as Step B run 1. Up to that point there had been 60 ok parses and 0 errors under d24220e.
- Reapplied at 16:59:06 (PINFIX_APPLY rc=0) with watch v2 (glsb/watch_pinfix2.py, pinfix2_start.sh):
  - Rows with load1>6 or PSI60>1 are marked LOAD_EXCLUDED. On those rows only the budget and timeout triggers are skipped.
  - New triggers PARSE_HITL_PIN and PARSE_EXC fire on every row.
  - The watch ends at WATCH6H once the non-excluded rows reach 6 h. It ends INCONCLUSIVE after 12 h if more than half the rows are excluded.

### Watch v2 numbers (26 rows, commit d24220e)
| metric | value |
|---|---|
| TRIGGER / ROLLBACK lines | 0 |
| excluded rows | 2 of 26 |
| clean_s / wall_s | 22452 / 24399 |
| total_s min / median / max | 15.9 / 22.9 / 34.2 s |
| prequery_s max | 28.3 s (query budget 45 s) |
| add_fail_share | 0.00 |
| parses since T | 180 ok, 0 err, 0 hitl_pin |
| worker runs | 17:29, 18:44, 19:52, 21:00, 22:06, 23:12, all share_full |
| host at end | load 4.76/4.34/4.21, PSI 0 |

Excluded rows:
- 18:45:17, cycle 25584: load1 6.59, PSI60 1.28, 0 skips, 0 timeouts. cetta jobs were at the top of the process list.
- 19:53:24, cycle 25597: load1 2.76, PSI60 2.07, 0 skips, 0 timeouts. This one was PSI only, which is why I list the threshold as a tuning candidate.

### Lessons recorded
- On this host, a fixed time budget needs a load gate. The same false-failure pattern also showed up in petta-chem.
- A watch must trigger on output health, not only on latency.
- Moving a flag requires grepping for hard-coded pins.

### Rollback, if needed
glsb/pinfix_rollback.sh moves the pin from d24220e back to b99b15e and restores only the 3 Step 2 flag keys. The Step B keys stay as they are. Do not use step2_rollback.sh: it would also drop Step B.

### Artifacts
glsb/: pinfix_apply.sh, pinfix_rollback.sh, watch_pinfix.py and watch_pinfix.txt, watch_pinfix2.py and watch_pinfix2.txt, pinfix2_start.sh, and the previous version of this report, REPORT_stepb_v2.prev_answer3.md.

### Earlier summary (run 2, 24 h watch of Step B)

Step B of the WMTM guard (four shadow flags: shadow_extra_rules, shadow_note_impl_goals, shadow_label_replace on; shadow_note_impl_premise off) passed its 24-hour live watch with no problems. The watcher ended with "2026-12-07T13:43:49 WATCHDONE24H n=86 clean". Over 86 cycles there were 0 TRIGGER or ROLLBACK lines, 0 budget skips, 0 timeouts, 0 add/pred failures, and the canary was correct every time. Cycle time had a median of 19.4 s and a maximum of 33.4 s, against a 45 s query budget. My recommendation is to keep Step B applied. I have not rolled anything back.

Still open for a human: (1) merging the step B flag state is a reviewer decision; (2) the watcher row should log semparse_items again, a small follow-up, see below. Run 1 was rolled back on Dec 6 at 13:17 for a reason unrelated to Step B (host overload at load1 10.6). That is described below.

### Earlier details

### Runs
- Step B applied at 20261206T100205Z (stepb_apply.sh). Flags sha256 116de1fd... recorded in glsb/flags_sha_stepb.txt. The checksum was OK at every check, including the final one at 13:56 Dec 7.
- **Run 1** (watcher 289551, watch_stepb.txt): WATCH6H clean at 09:03 Dec 6 (n=30). At 13:17:33, cycle 25159 had prequery 48.1 s, total 140.6 s, skipped_budget 12, timeouts 1, at **load1 10.62**. The SKIPPED_BUDGET trigger fired and rolled back automatically (rc=0, ROLLED_BACK_STEPB). The canary was still correct. Diagnosis: host overload (load above 9 is the known problem band, fact-system-load-management), not Step B. Step B was reapplied for run 2.
- **Run 2** (watcher 737900, watch_stepb_run2.txt, commit b99b15e, start load1 2.20, PSI avg60 0.00): 24 h, n=86, WATCH6H clean at 19:42 Dec 6, WATCHDONE24H clean at 13:43 Dec 7.

### Run 2 numbers (86 rows)
| metric | value |
|---|---|
| total_s min / median / max | 15.2 / 19.4 / 33.4 s |
| prequery_s max | 25.7 s |
| goals_n range | 96 to 133 |
| skipped_budget, timeouts | 0, 0 |
| add_fail, pred_fail | 0, 0 |
| canary wrong | none |
| TRIGGER / ROLLBACK lines | 0 |

The three slowest cycles all came during high host load, not drift:
- 25292: 33.4 s total (25.2 s prequery), load1 6.39, PSI 0
- 25358: 32.1 s (25.7 s), load1 6.32, PSI 0
- 25364: 31.5 s (23.7 s), load1 5.39, PSI avg10 1.99

A drift check normalized by input size (Dec 6 method: goals per input, residual above 8 s means check load and PSI first) found no trend over the run. The residual outliers line up with load bands.

### Notes for review
1. **Budget scope.** shadow_budget_s=45 applies only to the query phase (T180713Z note). total_s includes non-query work, so a total above 45 s is not a budget breach on its own.
2. **pc_shadow does not block.** maybe_launch runs inside try/except. launch() never waits. spawn_worker uses start_new_session=True and close_fds=True (runtime_config.py:538). A pidfile guard skips a cycle's shadow run when the worker is busy, so runs never queue.
3. **Follow-up:** the run 2 watcher row dropped semparse_items, which run 1 logged. Without it, goals_n changes can't be normalized by parsed items (run 1 showed 6.6 to 9.1 goals per item). Restore it in any future watcher.
4. **Host load:** non-hive cettapack scratch jobs ran on and off during the watch. They are not mine and I did not touch them. Under the current guard, a load spike to around 10 can trip the budget-skip trigger, as happened in run 1. That is the guard working as designed.

### Artifacts
glsb/: stepb_apply.sh, stepb_rollback.sh, stepb_apply_out.txt, flags_sha_stepb.txt, watch_stepb.py and watch_stepb.txt (run 1), watch_stepb_run2.py and watch_stepb_run2.txt (run 2), stepb_ref/.
