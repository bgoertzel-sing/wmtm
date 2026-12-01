# t-2026-12-01-wmtm-rebase-m03-scrub: M-03 scrub (PR 69) rebased onto wmtm main 7c53db1

Supersedes: t-2026-12-01-wmtm-m03-scrub
Supersedes: t-2026-11-30-wmtm-m03-promotion

## Summary

andy asked for PR 69 (M-03 (ii) + M-11: write back and promote at eviction, behind the switch eviction_writeback, off by default) to be rebased onto current main after #70 (writeback-once) and #71 merged, keeping writeback-once's code and adding M-03's part, with one persisted written-id set. I made a fresh branch from main 7c53db1 and cherry-picked (-x) PR 69's one commit, be2a272. Four shared files conflicted (wmtm/context.py, wmtm/pc_admit.py, wmtm/orchestrator.py, wmtm/writeback.py); runtime_config.py and README.md merged cleanly. There is one written set (WritebackManager._written_back) and one snapshot key (writeback, field written). With the switch off the code path and the state format are main's exactly (prune to resident ids, {"written"} only). With it on they are PR 69's (no prune, {"written", "pending"}), because M-03 writes only items that have already left WMTM. My first resolution got this wrong in one place, and the switch-on replay caught it: the fast path's stale-cleanup step builds an orchestrator that never reads the switch, so it pruned M-03's written ids, and R2/R3 then wrote 31 and 7 ids more than once. The fix (commit 62b806b) persists "the switch is on" as the presence of the pending field and skips the prune while it is set; a regression test reproduces the failure on the first resolution. Beyond the shared-file merges, the only change is that one test, added to M-03's own test file; writeback-once's code paths with the switch off and its tests are unchanged.

The full suite passes: 1729 passed, 72 skipped, 4 xfailed (main: 1714 / 72 / 4; the 15 more are PR 69's 14 and the new merge test). With the switch off, m03_replay on R1-R3 gives output files byte-identical to main 7c53db1 (same writes 61/70/66, same final state sha256, 0 parse files). With the switch on (R1-R3, 60 turns, frozen PeTTaChainer runs injected), every id is written exactly once across the per-turn restarts (0/118/38 writes, no repeats), and the output is byte-identical to PR 69's own run. No live change, no parse calls, nothing pushed (the branch is committed in the local repository, as the order says).

## Refs

- Base: wmtm main 7c53db1c725c8ec86a8aa9326ec5f9aa8e125104 (origin/main at start: Merge PR #71; contains #70 c21af0b writeback-once). The hive's accept message named 3cee004 as base; main had moved to 7c53db1 by then, which the order asks for ("7c53db1 or newer").
- PR 69 head: be2a2724fb33 (one commit on 9ae53b4, an ancestor of 7c53db1).
- Branch: hive/t-2026-12-01-wmtm-rebase-m03-scrub, worktree projects/omegaclaw/rebase-m03/wmtm-wt on pop-os. Commits: a23f51ac6092 = cherry-pick -x of be2a272 with the conflicts resolved; 62b806b = merge fix for the switch-on prune + regression test; then this report commit.
- Comparison trees (detached, read-only use): /tmp/rebase-m03/main-7c53db1, /tmp/rebase-m03/m03-be2a272.
- Evidence: /srv/hive-evidence/t-2026-12-01-wmtm-rebase-m03-scrub/ (SHA256SUMS; copy here as EVIDENCE_SHA256SUMS). Tools copied here under tools/.

## Conflicted files and how each was resolved

| File | main (writeback-once) | PR 69 (M-03) | Resolution |
|---|---|---|---|
| wmtm/context.py | adds "writeback" to the keys _one_rule_step copies back | the same line, other comment | conflict: identical code, main's line kept (comment only differed). PR 69's other change here (stale_cleanup(..., cfg=cfg) on the fast path) applied unchanged |
| wmtm/pc_admit.py | adds "writeback" to admit_on_snapshot's copied keys | the same line, other comment | conflict: identical code, main's line kept. The file is therefore unchanged against main |
| wmtm/orchestrator.py | _wb_restored; snapshot_state prunes to residents and writes key writeback when written set non-empty or restored; restore_state loads it; _do_writeback: active_writeback gate + prune | _wb_cfg + _wb_restored; snapshot_state writes the key when switch on or restored; restore_state loads it; _do_writeback flushes the M-03 queue when switch on | 3 hunks. (1) init: one _wb_restored (main's line) plus M-03's _wb_cfg. (2) snapshot_state: main's prune now runs only when the switch is off (_wb_cfg is None and the at_eviction marker is not set; see below), and the key is written when main's condition holds or the switch is on. 62b806b also sets the marker where the switch is read (_sync_eviction_cfg, stale_cleanup). (3) restore_state: main's line kept (same code). _do_writeback merged cleanly: M-03's switch-on branch first, then main's code unchanged (active_writeback gate, prune, scan) |
| wmtm/writeback.py | _written_back comment; prune(); to_dict() -> {"written"}; load_dict() | pending list; eviction_writeback_cfg, select_evicted, queue_evicted, flush_pending; to_dict() -> {"written","pending"}; load_dict() reads both | 2 hunks. main's comment kept, M-03's pending list added. Kept main's prune and added M-03's methods. One to_dict: {"written": sorted ids} plus "pending" while the switch is on or the queue is non-empty (62b806b; a23f51a wrote it only when non-empty); one load_dict reading written (as main) and pending (as M-03). reset() also clears pending (PR 69's line, no conflict) |
| wmtm/runtime_config.py | active_writeback entry (after reasoner_writeback) | 5 entries after utility_age_penalty | no conflict (different places); both kept |
| README.md | active_writeback row | 5 rows after utility_age_penalty | no conflict; both kept |

**How the two written-id sets were merged.** Both branches already used the same attribute (WritebackManager._written_back) and the same snapshot key (writeback, field written), so there is one set and one key; nothing was renamed or duplicated. The merge decisions were about when to prune and what to persist:
- Prune only when eviction_writeback is off. With it off, the code path is main's exactly (prune at snapshot and before the scan). With it on, M-03 writes an item only after it has left WMTM, so pruning to residents would forget the write at once and let a re-admitted copy be written again; the negative control below shows M-03's exactly-once test then fails. writeback-once's own trial merge proposed this (its m03-merge-trial.diff), keyed on _wb_cfg.
- "Is the switch on" must not depend on whether this orchestrator instance has read the config. _wb_cfg is set only by a config read (cycle, forget_phase, pc_admit, or a stale cleanup that evicted something). The fast path's stale step (context._one_rule_step with stale_cleanup) builds a fresh orchestrator, reads no config when nothing is stale, and then snapshots, so the first resolution (a23f51a, keyed on _wb_cfg alone, as in the trial diff) pruned there. Fix (62b806b): WritebackManager.at_eviction, set by every config read (_sync_eviction_cfg: on/off; stale_cleanup: on) and restored from the snapshot; snapshot_state prunes only when _wb_cfg is None and at_eviction is false.
- The marker is the format, not a new field. to_dict writes {"written"} (main's format) while the switch is off and the queue is empty, and {"written", "pending"} (PR 69's format, pending possibly []) while it is on; load_dict sets at_eviction when pending is present. So the switch-off state is byte-identical to main's, the switch-on state is PR 69's, and there is still one key and one set. A snapshot written while on and then read with the switch off keeps its ids until the first config read says off; from then on main's prune applies.

**Did anything change beyond the shared-file merges? One test was added, nothing else.** static.out: of the 12 files changed against main, these have added and removed lines identical to PR 69's (git diff 9ae53b4 be2a272): README.md, the M-03 report directory's 3 files, tests/test_design_s12_gapcheck.py, tools/m03_replay.py, wmtm/api.py, wmtm/runtime_config.py. The line differences are in the merged shared files: context.py and pc_admit.py (PR 69's writeback-key line is already on main, so pc_admit.py is unchanged against main), orchestrator.py (snapshot_state hunk; at_eviction set on config read) and writeback.py (at_eviction; to_dict/load_dict). tests/test_m03_eviction_writeback.py carries PR 69's lines unchanged plus one new test, test_written_ids_kept_by_unsynced_orchestrators_switch_on (28 lines), which covers the merge interaction. tests/test_writeback_once.py, tests/test_replay_equivalence.py and reports/t-2026-12-01-wmtm-writeback-once/ are unchanged against main. Main's writeback-once lines that are not present verbatim in the merged tree are exactly 7: the snapshot_state prune (now inside the switch-off guard), its key condition (extended by "or the switch is on"), and to_dict/load_dict (extended by pending), all listed in static.out.

## Tests

| run | result | file |
|---|---|---|
| full suite, rebased (62b806b) | 1729 passed, 72 skipped, 4 xfailed, rc=0 | suite_rebased.out (first resolution a23f51a: 1728 / 72 / 4, rev1/suite_rebased.out) |
| full suite, main 7c53db1 | 1714 passed, 72 skipped, 4 xfailed, rc=0 | suite_main.out |
| M-03 tests: test_m03_eviction_writeback.py + test_design_s12_gapcheck.py, rebased | 35 passed, 4 xfailed (PR 69's 34 + the new one) | m03_tests.out |
| writeback-once tests: test_writeback_once.py + test_replay_equivalence.py, rebased / main | 17 passed, 3 skipped / 17 passed, 3 skipped; per-test outcomes identical | wbo_tests_rebased.out, wbo_tests_main.out |
| negative control 1: prune applied also with the switch on (temporary copy, not committed) | 2 failed (test_s7_2_replay_capacity_overflow_promotes_pc_item_exactly_once, the new test), 33 passed | negctl_prune_always.out |
| negative control 2: the new test on the first resolution a23f51a | fails at the restored-orchestrator assertion (the written id is pruned) | negctl_unsynced_prune.out |

1729 = 1714 + PR 69's 13 tests in test_m03_eviction_writeback.py + the second parameter of the s12.2 gap test + the new test. All WMTM_* variables cleared, Python 3.10.12, nice 19, pop-os.

## Switch off: rebased = main (R1-R3)

tools/m03_replay.py from be2a272 (sha256 048a5f4a86737c0aa57caef310f6cc907041c81af1b9bf1f97fbe5f2d01f0f55), run unchanged from outside both repos (/tmp/rebase-m03/tool) with --repo = main 7c53db1 and the rebased tree; 40 user turns, 3 automated turns after each, seed 7, p_echo 0.4, PYTHONHASHSEED=0, every WMTM_* cleared, reasoner off, frozen clock. Inputs: the frozen read-only copies of the M-03 task (projects/omegaclaw/m03/private; R1 live-copy-20261127T0140Z, R2 backup-wmtm-switch-20261114T1616Z, R3 live-copy-20261130T2022Z, journal copy 20261130T2022Z). Driver tools/run_all.sh.

| state | output file main = rebased | sha256 of output | writes | final_state_sha256 | parse files |
|---|---|---|---|---|---|
| R1 | byte-identical (cmp), logs identical | c6c96c45d593 | 61 | 92e8d6d3f486 | 0 |
| R2 | byte-identical, logs identical | 2ed93f23bb10 | 70 | 8928796411cd | 0 |
| R3 | byte-identical, logs identical | 2dbf425254f2 | 66 | 01f7d9081311 | 0 |

The output covers every would-be write (turn, id, MeTTa sha256), eviction order, decisions, final per-item values, utility-record hash, the final writeback state and the final state sha256. The main runs also equal writeback-once's own branch runs (/srv/hive-evidence/t-2026-12-01-wmtm-writeback-once/out/R*.br.off.json) on every key, so main is reproduced. compare.out.

## Switch on: written once (R1-R3)

Same driver and inputs, eviction_writeback=true, 60 user turns with 3 automated turns after each, and the frozen S1 PeTTaChainer runs (/srv/hive-evidence/t-2026-11-24-wmtm-s1-shadow-bundle/runs/{r1,r2,r3,A0,A1}/all/admit.json) injected before user turns 0/12/24/36/48: PR 69's own live-like shadow arm. Each turn is a fresh WMTM instance restored from the state file, so "once" is checked across restarts. Run on the rebased tree and on PR 69's head be2a272.

| state | writes (ids) | ids written more than once | persisted written set = written ids | pending at end | rebased output = be2a272 output | final_state_sha256 | parse files |
|---|---|---|---|---|---|---|---|
| R1 | 0 (0) | 0 | yes (0) | 0 | byte-identical | 035b58fc75b9 | 0 |
| R2 | 118 (118), all enrichment | 0 | yes (118) | 0 | byte-identical | a7b0c6545e5d | 0 |
| R3 | 38 (38), all enrichment | 0 | yes (38) | 0 | byte-identical | daaffc0607c6 | 0 |

Each id is written exactly once, and the rebased tree's switch-on output (writes, decisions, eviction order, final writeback state, final state sha256) is byte-identical to PR 69's. The be2a272 runs reproduce themselves between the two rounds (rev1). R1 writes nothing in either tree (no evicted item meets the s10 thresholds in this script), so R2 and R3 carry the check. compare.out ends RESULT: PASS.

**What the first resolution did (kept as evidence, rev1/).** On a23f51a the same switch-on runs gave R2 165 writes of 118 ids (31 ids twice or more, up to 7 times) and R3 55 writes of 38 ids (7 ids repeated), with an empty persisted written set at the end; the switch-off runs were already identical to main. rev1/compare.out shows this. The cause and the fix are described above (62b806b). The new test fails on a23f51a and passes on 62b806b.

## Limits and open points

- With the switch on, the written set is not pruned (M-03's rule): it grows by the ids M-03 writes, one per promoted or written-back item, and is not bounded by the store capacity as it is with the switch off. This is PR 69's existing behaviour, unchanged here; a cap would be a separate decision.
- active_writeback (writeback-once's off flag) gates only the active-set write-back, as on main. With eviction_writeback on, the M-03 path returns before that gate, as in PR 69, so active_writeback=false does not stop M-03's at-eviction writes. I kept both reviewed behaviours rather than couple the flags; if andy wants active_writeback to stop every journal write, that is a one-line follow-up.
- Replays are synthetic turn scripts on frozen states, not live traffic.
- No note text here: ids, counts and sha256 only (notext_check.out).
