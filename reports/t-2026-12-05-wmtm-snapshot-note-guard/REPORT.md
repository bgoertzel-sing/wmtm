# t-2026-12-05-wmtm-snapshot-note-guard: per-note guard for the snapshot build

## Summary
You asked whether one bad note can be stopped from failing the whole shadow snapshot, with each skipped note counted and logged by id, and nothing else changing. **Yes.** master_loader.plan now wraps each note. A note whose parse or emit raises any exception is undone, skipped for that snapshot, logged by note id and exception type only, and counted in master_meta.notes_skipped_error (with notes_skipped = [[id, type]]). If no note fails, the snapshot is byte-identical to today's code: 25 of 25 clean stored specs give the same sha256.

The live shadow is failing again. Rows c23922, c23925, c23931 and c23942 failed with KeyError 's8.i1'. The cause is the same note as before, ep-note-20261204T194009Z, which is back in the active set. An offline replay of all 7 failing specs I hold (c23786, c23788, c23792, c23805, c23820, c23834, and the live c23943) builds every one with the guard, each skipping exactly 1 note. The upstream fix for Man Hin's semparse-hitl is ready as a patch: it is 2 lines plus a test and applies cleanly to 24e37182. **Nothing went live.** Adopting the new pin and re-applying Step B are andy's decision.

## Do 1: live status (checked 00:27Z, again 00:48Z)
Last 10 shadow.jsonl rows: 7 ok (c23860, 23875, 23889, 23903, 23912, 23913, 23914), then build_error KeyError 's8.i1' with goals 0 on c23922, c23925 and c23931. c23942 later failed the same way. So it does not fail on every row. The error that stopped at c23847 came back from c23922.

## Do 2: guard (wmtm/master_loader.py, commit b52837e)
- Each note's existing body in plan() runs inside try/except Exception. Before the note, the guard records len(ops) and copies the meta entries a note can change (atom_src, label_fact, label_replaced, questions, shared_definitions).
- On an exception, the guard:
  - removes the note's ops and their seen_pred/seen_atom entries,
  - restores those meta entries in place,
  - drops meta.notes[id],
  - logs `master_loader.plan: note skipped: <id> <ExceptionType>` at WARNING,
  - appends the note to the skip list.
- After the loop, and only if something was skipped, master_meta gets notes_skipped_error (count) and notes_skipped ([[id, type]]). These pass through pc_shadow into the snapshot, and the worker copies master_meta into each shadow.jsonl row.
- A note that does not raise runs exactly the old code, and no new key appears.
- Tests in tests/test_master_loader.py use synthetic notes only:
  1. note_guard_skips_raising_note_rest_identical: the rest gives the same ops and meta, and the log line holds only the id and type.
  2. note_guard_rolls_back_partial_note: a note that fails after adding ops is fully undone.
  3. note_guard_clean_set_snapshot_byte_identical_no_new_keys.
  4. note_guard_snapshot_records_skip: through build_snapshot.
  5. note_guard_real_upstream_keyerror_mechanism: the real unpatched 24e37182 KeyError path (frequency occasion naming an identity) is skipped. It skips itself if the templates already carry the upstream fix.
- Full suite with the guard (24e37182 templates): 1842 passed, 51 skipped, 7 xfailed, exit 0 (E/pytest_full_guard.txt).
- The real repro note is checked by the offline replay (Do 4) and is not in the repository, because its text is note-derived.

## Do 3: upstream patch (upstream/semparse-hitl/)
- 0001-emit-a-within-shape-over-an-instance-with-no-symbol-.patch (sha256 abab4a91...) changes emit.py `_Emitter.content_symbol`. If the walked-to id has no symbol, it raises EmitError([finding]) instead of a bare `self.sym[iid]` KeyError. block_records then marks the sentence malformed, as it does for every other emit problem.
- New test in test_emit.py. On a clean 24e37182 with the test only, it FAILS (KeyError). With `git am` of the patch, test_emit plus test_blocks give 63 passed. `git apply --check` is OK. Output is in E/upstream_patch_check.txt.
- PR_DESCRIPTION.md is included. Nothing was pushed upstream.

## Do 4: offline replay (shadow only)
Script: E/replay.py and replay_dir.py. Each stored spec was rebuilt with build_snapshot under the live config, once with base 318cc89 and once with the guard. The output holds ids, counts and sha256 only.

| cycle | base 318cc89 | guard | skipped | goals | ops |
|---|---|---|---|---|---|
| 23786 | KeyError | ok | 1 (ep-note-20261204T194009Z, KeyError) | 245 | 4991 |
| 23788 | KeyError | ok | 1 (same) | 259 | 5228 |
| 23792 | KeyError | ok | 1 (same) | 275 | 5448 |
| 23805 | KeyError | ok | 1 (same) | 248 | 5207 |
| 23820 | KeyError | ok | 1 (same) | 238 | 5135 |
| 23834 | KeyError | ok | 1 (same) | 187 | 4091 |
| 23943 (live, captured 00:49Z) | KeyError | ok | 1 (same) | 242 | 4973 |

- Clean specs (c23723..c23785 and c23847..c23914): 25 of 25 have an identical sha256 between base and guard, and 0 differ.
- c23652 is an already-built full spec with no raw_items, not a replayable raw spec. Both versions fail identically on it (KeyError 'raw_items'), so it is not counted.
- The specs for c23922, c23925, c23931 and c23942 were deleted by pc_shadow before I could copy them. A read-only copier ran for about 3 minutes, caught c23943 and was then stopped. The captured spec is kept in a private work dir, not in the repo or evidence, because it holds note text.

## Acceptance
1. The guard is committed with tests. The repro mechanism is skipped, and a clean set is byte-identical: yes.
2. The upstream patch applies cleanly to 24e37182, and its test passes (it fails without the patch): yes.
3. The replay of the failing rows all builds, with skipped counts above: yes, 7 of 7.
4. No note text or note-derived atoms appear in the repo, report or evidence: only ids, counts and hashes. The evidence was grepped for content/text fields and none were found.

## Open (for andy / cos)
- Adopting the guard on the live pin, and Step B re-apply: not done in this task.
- Upstream: send the patch to Man Hin; it is someone else's repository.
- Branch hive/t-2026-12-05-wmtm-snapshot-note-guard is local only.

Evidence: /srv/hive-evidence/t-2026-12-05-wmtm-snapshot-note-guard (pop-os), SHA256SUMS in the folder and copied as EVIDENCE_SHA256SUMS here.
