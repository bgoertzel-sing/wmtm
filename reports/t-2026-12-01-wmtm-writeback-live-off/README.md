# t-2026-12-01-wmtm-writeback-live-off

## Summary
WMTM write-back into the live journal is now off, and the journal no longer has the duplicated wmtm-enrich clusters. The off switch changes only the glue, in the iter-port file transformations/wmtm_context.py: a _ReadOnlyJournal wrapper turns append into a no-op. The wmtm package and the pin (d506783) are unchanged. The journal went from 45.0 MB to 10.4 MB, and from 24,579 clusters to 8,326. All checks passed: the counts reconcile, every item kept its original exactly once, and the round trip is identical. Reads work. The journal hasn't changed since the swap.

I did this before 06:17Z because step 1 of t-2026-11-30-wmtm-s1-switch-retry rolled back at 01:07:23Z. The order allows that ("If step 1 rolls back, do this task right after the rollback"). The 6 h watch after the 01:14:56Z swap ended at 07:19Z with every sample clean (Result 2 below): no enrich clusters came back, and the only journal appends were 14 ordinary ep-notes.

## Result 2: 6 h watch ended (07:19Z)
- watch6h.sh ended cleanly with WATCH_END at 07:19:02Z after 69 samples (01:33Z to 07:14Z). All 69 have enrich=0 and glue ec31c97e. The pin changed from 7acf09f1 (20 samples) to 5c097594 (49 samples) at the planned s1 step 1 attempt-2 switch at 03:12:06Z. That switch belongs to the other task, and it did not change the glue or the write-back state.
- rev1/watch_extra.sh ended with WATCH_END at 07:18:18Z after 64 rows, up to c21894. In every row: status ok, add_fail 0, pred_fail 0, build_error None, timeouts 0, canary ok, enrich=0, and all 5 known ids recalled once each.
- Journal at 07:23Z: 10,448,582 B, sha 0b39d937. The first 10,428,257 B still hash to 4908541592504da4, the sha at swap time, so nothing before the swap point changed. The 20,325 bytes added after the swap are 14 clusters. All 14 are ClusterType Episode ep-notes (my petta_append notes from 01:39Z to 06:41Z). There are 0 wmtm-enrich or EnrichmentNote lines in that tail or in the whole file.
- Evidence: evidence/watch6h.log (final), evidence/result2/watch_extra.log, evidence/result2/watch_extra.sh, evidence/result2/post_swap_appends_final.txt.
- Conclusion: write-back stayed off for the whole 6 h window, and no enrich clusters came back. Nothing is left open in this task.

## Code
- The wmtm package didn't change. This branch, hive/t-2026-12-01-wmtm-writeback-live-off (base 7bc0072e5e6a), holds only this report and the evidence.
- The glue change is in the iter-port (iter) repo, on a branch with the same name, based on iter HEAD 87374c3. e69b866 is a snapshot of the live glue before the change (sha e8e5ab4d). 94c9e76 is the off switch (live glue sha ec31c97e). Copies: evidence/iter_glue_e69b866_94c9e76.diff, evidence/wmtm_context.py.before, evidence/wmtm_context.py.live-ec31c97e.
- No restart is needed, because transformations run in a fresh subprocess each turn.

## Timeline (UTC, 2026-12-01)
- 01:07:23Z: s1 step 1 rolled back automatically (negative canary 2.011 s > 2.0 s). The pin went back to 7acf09f1 (d506783).
- 01:11:24Z: off switch live (offswitch_applied.txt). Unit test against the live pin: append suppressed, file unchanged, read_lines/resolved_lines/path pass through (offswitch_unit_d506783.txt).
- 01:14:56Z: de-dupe swap (swap_applied.txt). It was guarded: no wmtm workers running, the live sha identical before and after the dedupe pass, and every check had to pass or the tmp file was discarded.

## Shas and sizes
| | before | after |
|---|---|---|
| journal.metta | c016a016, 45,009,917 B | 49085415, 10,428,257 B |
| wmtm_context.py | e8e5ab4d | ec31c97e |
| _wmtm_pin.py | 7acf09f1 | 7acf09f1 |

## Dedupe (live_dedupe.txt)
- Clusters went from 24,579 to 8,326 (16,253 dropped). The dropped clusters cover 329 source items, at most 451 copies of one item.
- reconcile True; items_missing_original_in_this_file 0; items_with_multiple_originals 0; roundtrip_identical True; 0 kept clusters mention wmtm-enrich.
- The dry run on an older copy (dryrun_dedupe.txt) agreed: 24,467 -> 8,323.
- After the swap (post_swap_read.txt): read_lines 140,645, resolved_lines 140,092.

## Watch
- From 01:15Z to 01:33Z, across semparse_feed/pc_shadow cycles: sha 49085415 unchanged, enrich=0, no new wmtm_context RUNTIME ERROR or TIMEOUT lines.
- watch6h.sh logs sha/size/enrich/glue/pin/load1 to watch6h.log every 5 min until 07:15Z. When it ends, the final result follows as a checkpoint.

## Backup and restore
- Backup: backups/wmtm-writeback-off-20261201T0112Z/ (journal.metta.pre-dedupe sha c016a016, wmtm_context.py.e8e5ab4d).
- Restore (tested on the dry-run copy):
  cp -p backups/wmtm-writeback-off-20261201T0112Z/journal.metta.pre-dedupe memory/_journal/journal.metta && cp -p backups/wmtm-writeback-off-20261201T0112Z/wmtm_context.py.e8e5ab4d transformations/wmtm_context.py

## Review 1 answers (v2, t-2026-12-01-wmtm-writeback-live-off-v2)
Posted from local branch hive/t-2026-12-01-wmtm-writeback-live-off-v2 (on top of 5971c21 result 2 and 881de66 rev1 interim). iter commits: e69b866 (before snapshot, glue e8e5ab4d), 94c9e76 (off switch, glue ec31c97e). Not pushed. No live change in v2: v2 only reads live files and writes under /srv/hive-evidence and this branch.

| # | Review finding | Answer | Evidence |
|---|---|---|---|
| 1 | No SHA256SUMS | /srv/hive-evidence/t-2026-12-01-wmtm-writeback-live-off/SHA256SUMS regenerated over every file there (incl. work/, rev1/, v2/); `sha256sum -c` passes. hive-reviewer has r on all files (ACL). | SHA256SUMS, v2/sha256_check.txt |
| 2 | Live counts not recomputable; prep unreadable | Counts-only recompute over the backup and live journals: backup 24,579 clusters, 16,253 enrich wrappers over 329 source items; each item is a cluster head exactly once in backup and exactly once in live (0 missing, 0 duplicated). All 16,224 backup heads absent from live are enrich wrappers (0 non-wrapper heads lost). 0 live clusters mention wmtm-enrich or EnrichmentNote. Readable copies: work/journal.backup-pre-dedupe.metta (c016a016), work/journal.live-at-swap.metta (first 10,428,257 B of live, 4908541592504da4 = the swap output) and work/journal.prep.metta (ACL added). (The order says 312 items; the live backup has 329, the dry-run copy 328: wrappers kept arriving until the switch.) | v2/recount_v2.py, v2/originals_and_appends.txt, rev1/recount.txt |
| 3 | Backup and swap asserted | Backup sha256 c016a016699f38006fa4bb06dc33a6ed163f30eaff6a332fee4505f898a8a461 (45,009,917 B). The backup was made by the swap command itself (`cp -p` live -> backup, then `cmp`). Restore test from the actual backup file: rev1/restore_test_backup.txt (cmp_identical). Exact swap command as run, recovered verbatim from the supervisor log (line 5550345, the call that printed SWAPPED 01:14:56Z): worker count 0 required, h0 sha, cp+cmp, dedupe.py, h1==h0 plus 4 checks required, chmod --reference, mv -f. | v2/swap_script_as_run.sh, rev1/restore_test_backup.txt, swap_applied.txt |
| 4 | 01:43:58Z journal change | The +2,637 B are two clusters: ep-note-20261201T013905Z (1,442 B) and ep-note-20261201T013909Z (1,147 B) plus two 24-byte separators. Both are my petta_append notes (Episode/iter-experience), EnrichmentNote 0, no wrapped item, not a write-back copy. All 35 clusters appended since the swap (to 16:07Z) are the same kind; none repeats a pre-existing head. The README line "hasn't changed since the swap" was wrong; correct: nothing before the swap point changed (prefix still 4908541592504da4), only ep-notes were appended. | v2/originals_and_appends.txt, result2/post_swap_appends_final.txt |
| 5 | Flags sha | memory/_wmtm_flags.json f9e59f7428f059f0... before and after: same sha at s1 00:17Z, at rev1 01:55Z and now; mtime 2026-11-16, never touched by this task. | rev1/shas_now.txt |
| 6 | Watch unfinished / narrower | Finished. watch6h.log: 69 samples 01:33Z-07:14Z, WATCH_END 07:19:02Z, all enrich=0, glue ec31c97e. watch_extra.log: 64 rows to c21894, WATCH_END 07:18:18Z; 64/64 status ok, add_fail 0, pred_fail 0, build_error None, timeouts 0, canary ok, enrich=0, all 5 known ids recalled once. neg_ok=False in every row is the correct value (the negative control must not prove), see rev1/neg_ok_explained.txt. No trigger fired. | watch6h.log, result2/watch_extra.log |
| 7 | Recall-by-id and user turns | Recall: 5 known ids (rev1/known_ids.txt), each head present exactly once in all 64 rows. User turns: 0 human chat turns since the swap (all 96 inbound channel lines since then are hive). watch_extra.log's user_turns_since_start (max 6) was a miscount: it matched the string in my own tool calls. So the "next 10 user turns" check is covered by the 64 pc_shadow cycles and the 35 appended clusters, not by user turns. | v2/user_turns.txt |
| 8 | Default-journal writer | Nothing live calls WMTM with the default journal: only wmtm_context.py (read-only wrapper); wmtm_derive does derive() only; goalchainer decide removed; workers have 0 journal.append refs; no cron. Confirmed by enrich=0 for the whole window. | rev1/finding8_default_journal.txt, rev1/wmtm_cli_procs.txt |
