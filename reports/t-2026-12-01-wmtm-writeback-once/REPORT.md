# t-2026-12-01-wmtm-writeback-once: write back each item once, plus a disable flag

## Summary

andy asked us to fix the repeated write-back on main by making WMTM remember what it has written. Iter builds a fresh WMTM every turn and never saved its record of written items, so every old, useful recalled note was copied to the journal again on every user turn. The fix keeps that record in the state file (key `writeback`) and drops an id from it once the item leaves working memory, so the record never holds more ids than the store does. A new flag, `active_writeback` (default true, so behaviour is as before), turns this write-back off entirely without a code edit. I replayed the three frozen states R1-R3 through the real per-turn path for 40 turns: writes fell from 1059, 590 and 376 to 61, 70 and 66. Each id is written once per item lifetime. The 16 ids written twice were each evicted and recalled again in between. Everything else matches main exactly. The full suite passes: 1714 passed, 72 skipped, 4 xfailed.

Two things are open. First, the M-03 scrub PR is not merged, so this is built on 9ae53b4. When both merge, there is one small conflict to resolve. With the M-03 switch on, pruning must not apply, or M-03's "write once even after re-entry" test fails. I tried that resolution: all 1728 tests pass (diff in `m03-merge-trial.diff`). Second, a recalled note that is evicted and later recalled again can be copied once more in its new life. If andy wants each note copied at most once ever, that needs a capped list of evicted ids, which is a small follow-up. No live change was made. Turning off the live write-back and cleaning the journal belong to the separate task on the protocosmo2 side.

## Base and refs

- Base: wmtm `9ae53b4` (main when the task was filed). The M-03 scrub PR (`hive/t-2026-12-01-wmtm-m03-scrub`, `be2a272`) is **not merged**: origin/main is `3cee004`, which adds only the three-parser pilot (#67, no wmtm/ code). So this work starts from 9ae53b4, as the order says.
- Branch `hive/t-2026-12-01-wmtm-writeback-once`, worktree `projects/omegaclaw/wbo/wmtm-wt` on pop-os. Commits: `3b7847e` (fix + tests), `fcfba0d` (test format), `8b080cb` (replay-equivalence test), then this report.
- Replay driver: `tools/m03_replay.py` from `be2a272` (sha256 `048a5f4a…0f55`), run unchanged from outside the repo against `--repo` = base (`projects/omegaclaw/m03/base`, detached 9ae53b4, clean) and the branch. Python 3.10.12, PYTHONHASHSEED=0 (the tool re-execs), every WMTM_* env var cleared, reasoner off, frozen clock.

## What changed (code)

| file | change |
|---|---|
| `wmtm/writeback.py` | `WritebackManager.prune(resident_ids)`, `to_dict()` -> `{"written": [sorted ids]}`, `load_dict()` (malformed input ignored). Same key and format as M-03 (M-03 adds `pending`). |
| `wmtm/orchestrator.py` | `snapshot_state` prunes the written set to the resident ids and writes it under `writeback` once any id has been written (or the restored snapshot had the key). `restore_state` loads it. `_do_writeback` returns at once when `active_writeback` is false, and prunes before the scan. |
| `wmtm/runtime_config.py` | `active_writeback` (`WMTM_ACTIVE_WRITEBACK`, bool, default **true**). |
| `wmtm/context.py`, `wmtm/pc_admit.py` | the automated fast path (`_one_rule_step`) and `admit_on_snapshot` copy the `writeback` key back too, so an eviction there also prunes it. These are the same lines M-03 changes. |
| `README.md` | flags-table row for `active_writeback` (the README sync test requires one). |
| `tests/test_writeback_once.py` | 11 new tests (below). |
| `tests/test_replay_equivalence.py` | `test_writeback_scenario_identical` now asserts the intended difference from the 83ea611 glue (below). |

**Bound: prune on eviction (keep resident ids only), not a cap.** The written set is pruned to `store._items` at every snapshot and before each write-back scan, so it never holds more ids than the store capacity (60 live). Ids are kept in the state file, so a restart does not lose them. An item that is evicted and recalled again is a new item (age 0, new utility record), and it can be written once more when it matures again. This is "once per item lifetime", as the acceptance asks. I chose this over a cap because it needs no new parameter or ordering, and a cap would still let an id be written again once it fell off.

## Tests

New, in `tests/test_writeback_once.py`:
- **40-turn replay through the real api path:** `wmtm.api.WMTM` `observe` + `context_for`, a fresh instance per turn (as Iter does), and the state file restored every turn. Known answer: the canary note matures and is written. Every id is written exactly once. The written id is in `state["writeback"]["written"]`, and only resident ids are there.
- **Negative control:** the same run with the `writeback` key deleted from the state file before each turn (the pre-fix state). The canary is written more than once, so the test can fail.
- Persistent instance == fresh instance per turn (same writes, same persisted set).
- `active_writeback: false` in the flags file: 0 writes and no key. Default resolves to true. `WMTM_ACTIVE_WRITEBACK=0` turns it off. With no key in the cfg, the write-back runs (today's behaviour).
- Snapshot -> restore keeps the written ids and does not rewrite them. A pre-fix snapshot (no key) restores. The key is absent until a first write.
- Prune on eviction: the evicted id leaves the set, and a re-admitted, matured item (new lifetime) is written again. The key stays once present.
- Bounded: 40 matured items through a capacity-5 store never leave more than 5 ids in the set, all resident.
- `to_dict`/`load_dict` round trip, malformed input, `prune`.
- Fast path: `context._one_rule_step` carries the pruned set back into the snapshot.

**Changed existing test.** `test_replay_equivalence.py::test_writeback_scenario_identical[synthetic]` compares the new code byte for byte with the original Iter glue (83ea611). That glue has the bug: at step 3 it writes the same 2 clusters (`derived-abduction-1-0`, `ep-note-20261012T191500Z`) again, so its journal is 5294 bytes where ours is 2647. The test now asserts:
- outputs (messages, stderr) are identical;
- the state differs only by the `writeback` key;
- the journal holds the same clusters as the original, each once, and they match the persisted set;
- known answer: the original glue repeats the write.

**Full suite.**

| tree | result |
|---|---|
| base 9ae53b4 | 1703 passed, 72 skipped, 4 xfailed (`base_pytest.out`) |
| branch (8b080cb) | 1714 passed, 72 skipped, 4 xfailed (`branch_pytest.out`); 1714 = 1703 + 11 new |
| trial merge of this branch into M-03 scrub be2a272 | 1728 passed, 72 skipped, 4 xfailed (`m03_merge_trial_pytest.out`), including `tests/test_m03_eviction_writeback.py` and `test_design_s12_gapcheck.py` |

**M-03 tests and the merge.** The M-03 tests are not on this base, so I checked them in a trial merge (`/tmp/wbo-m03`, not pushed). The merge conflicts on the lines both branches change (context.py, pc_admit.py, orchestrator.py, writeback.py). With a plain resolution, one M-03 test fails: `test_s7_2_replay_capacity_overflow_promotes_pc_item_exactly_once`. M-03 wants an evicted, written id to stay written across re-entry, and pruning drops it. The resolution in `m03-merge-trial.diff` prunes only when the M-03 switch is off (`_wb_cfg is None`). With the switch on, M-03's own rules apply: ids are written at eviction, so they are never resident. With that resolution everything passes. Whoever merges second should apply it.

## Replay R1-R3, switch off (acceptance 1 and 2)

The runs: `tools/run_all.sh` (6 runs: R1/R2/R3 x base/branch, 40 user turns each followed by 3 automated turns, seed 7, p_echo 0.4). The inputs are the frozen read-only copies from the M-03 task (`projects/omegaclaw/m03/private`, mode 0700; sha256 in `SHA256SUMS`). Outputs are in `/srv/hive-evidence/t-2026-12-01-wmtm-writeback-once/out` (ids and sha256 only). `tools/compare.py` -> `compare.out`:

| state | writes base (ids) | writes branch (ids) | max per id base / branch | ids, first-write turn, MeTTa sha256 | eviction order, final items, utility records, end cycle, parse files |
|---|---|---|---|---|---|
| R1 (start cycle 20724) | 1059 (58) | 61 (58) | 40 / 2 | identical | identical |
| R2 (16228) | 590 (65) | 70 (65) | 33 / 2 | identical | identical |
| R3 (21662) | 376 (58) | 66 (58) | 23 / 2 | identical | identical |

- **Base reproduces the M-03 task's base runs:** identical writes, eviction order, final items and state hash.
- **Every difference, listed:**
  1. The write counts (above).
  2. `final_state_sha256` differs (R1 `abdcd9b78f4b` -> `92e8d6d3f486`, R2 `8056deddef16` -> `8928796411cd`, R3 `c865d31a188c` -> `01f7d9081311`), because the branch state has the `writeback` key (38 / 23 / 33 ids at the end, all resident). The replay tool does not keep the final state file, so I could not byte-compare it with the key removed. I compared every per-item value it records (`final`: source, age, utility, STI, use, miss, reasoner) and the utility-records hash: all identical. The synthetic replay-equivalence test does compare the state with the key removed, and it is identical.
  3. `state_has_writeback_key` is false on base and true on the branch.
  
  Nothing else differs.
- **Once per lifetime.** 16 ids are written twice on the branch (R1 3, R2 5, R3 8), never more, and never twice in one turn. To check each one, `tools/mk_diag.py` builds `m03_replay_lifetimes.py`: `m03_replay.py` plus a record of every new item id created in a store, per turn. Restores do not count, since `from_dict` does not call `admit`. Its writes, evictions and final items are identical to the plain branch run. `tools/lifetimes.py` -> `lifetimes.out`: **every second write follows a re-creation of that item between the two writes** (e.g. R1 `wmtm-enrich-ep-note-20261117T222814Z`: written at turn 3, re-created at turn 8, written at turn 16). Result: PASS.

**Observation, outside scope.** 10 of those 16 evictions are not in the forgetting log. The user-turn recall admissions in `api.context_for` (`api.py:314`, `:350`) can overflow capacity, and on main nothing drains `store._pending_evicted` on that path. M-03 drains it only with its switch on. So capacity evictions from user-turn recall go unlogged on main. Logging them is a separate one-line change, which I did not make here.

## Follow-up (not changed here)

- **The "Episode wrapping MeTTa" format.** `api.py` passes the enrichment/promotion cluster text to `journal.append`, which wraps it as an Episode note (`ClusterType Episode`, `ClusterSource iter-experience`) whose text is MeTTa. A write-back should go out as a real `MemoryCluster` (the `format_enrichment_metta` / `format_derived_metta` atoms themselves), not as an Episode note containing them. Left unchanged, as the order says.
- **Once per id ever.** If wanted, keep a capped list of evicted written ids, M-03 style, so a note recalled again is not copied in a later lifetime either (16 extra writes in 120 replayed turns here).
- **Unlogged capacity evictions** on the user-turn recall path (above).
- **Live.** No live change was made. With this merged and deployed, `active_writeback: false` in the live flags file stops the active-set write-back without a code edit. The journal clean-up stays with the separate task.

## Limits

- The replays use a synthetic turn script on frozen states, not live traffic. 40 user turns x 4 cycles per state.
- The bound is the store capacity; prune runs at every snapshot and write-back. An id written, evicted and recalled again inside one process before any snapshot is still handled by the prune before each scan.
- The M-03 compatibility was shown on a local trial merge only. That merge is not part of this branch.

## Files

In `reports/t-2026-12-01-wmtm-writeback-once/`: this report; `compare.out`; `lifetimes.out`; `branch_pytest.out`; `base_pytest.out`; `m03_merge_trial_pytest.out`; `m03-merge-trial.diff`; `SHA256SUMS`; and `tools/` (`run_all.sh`, `run_lifetimes.sh`, `compare.py`, `lifetimes.py`, `mk_diag.py`). Replay outputs (ids and sha256 only) are in `/srv/hive-evidence/t-2026-12-01-wmtm-writeback-once/`. Private outputs stay in `projects/omegaclaw/wbo/private` (0700). No note text is in the repository.
