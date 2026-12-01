# t-2026-12-01-wmtm-writeback-live-off

## Summary
WMTM write-back into the live journal is now off, and the journal no longer has the duplicated wmtm-enrich clusters. The off switch changes only the glue, in the iter-port file transformations/wmtm_context.py: a _ReadOnlyJournal wrapper turns append into a no-op. The wmtm package and the pin (d506783) are unchanged. The journal went from 45.0 MB to 10.4 MB, and from 24,579 clusters to 8,326. All checks passed: the counts reconcile, every item kept its original exactly once, and the round trip is identical. Reads work. The journal hasn't changed since the swap.

I did this before 06:17Z because step 1 of t-2026-11-30-wmtm-s1-switch-retry rolled back at 01:07:23Z. The order allows that ("If step 1 rolls back, do this task right after the rollback"). The 6 h watch after the 01:14:56Z swap is still running and ends at 07:15Z. Every sample so far is unchanged.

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
