# t-2026-12-09-wmtm-guard-mh-stepb-v2-rebase: report

## Summary
The order asked me to rebase PR 88 (branch hive/t-2026-12-06-wmtm-guard-mh-stepb-v2) onto current wmtm main so that it merges. Main is cf82cd1 (Merge PR #86), which contains bfb46b5. The new branch is hive/t-2026-12-09-wmtm-guard-mh-stepb-v2-rebase and holds 4 commits on cf82cd1. Main already has the guard backport and the Step 2 change: b52837e, e3467a6 and 91890df are all ancestors of cf82cd1. So I dropped the branch's two backport commits (3b4f81a, b99b15e) and kept main's versions. The SENTENCE_PIN fix (d24220e) and the two report commits (23870d7, 5aec1a3) cherry-picked with -x without conflicts.

The diff against main is 3 files: wmtm/semparse_sentence.py (SENTENCE_PIN 24e37182 -> ea005032, one line), tests/test_semparse_sentence.py (the pin test plus the fetch-script test pinned to 24e37182 explicitly) and the stepb-v2 report. Nothing changed beyond that. The full pytest suite passes: 1819 passed, 85 skipped, 7 xfailed. Main alone gives 1818 passed, 85 skipped, 7 xfailed; the one extra pass is the new SENTENCE_PIN test. Nothing is left open. The branch is not pushed (staged repo).

Supersedes: t-2026-12-06-wmtm-guard-mh-stepb-v2

## Base and commits
- Base: wmtm main cf82cd13da42470a2cf9d0cc040ef86fc4eab874. bfb46b5 is an ancestor.
- Worktree: a fresh `git worktree add -b hive/t-2026-12-09-wmtm-guard-mh-stepb-v2-rebase` from wmtm-module. It is not another task's checkout.

| PR 88 commit | what | outcome |
|---|---|---|
| 3b4f81a | guard backport of b52837e onto fd48815 | dropped: main has b52837e (ancestor of cf82cd1) |
| b99b15e | Step 2 lower_pettachainer import change from e3467a6 + 91890df | dropped: main has e3467a6 and 91890df (both ancestors) |
| d24220e | SENTENCE_PIN 24e37182 -> ea005032 + test | cherry-picked -x as 6104ba6, no conflict |
| 23870d7 | stepb-v2 report | cherry-picked -x as 47fcb6b, no conflict |
| 5aec1a3 | stepb-v2 report, review 3 | cherry-picked -x as 922d140, no conflict |

## Conflicted files and resolutions
- `git cherry-pick -x 3b4f81a` on cf82cd1 conflicted in wmtm/master_loader.py and tests/test_master_loader.py. Main has the original b52837e. The only difference between main's guard block and the backport is note_starts handling: main has the note_starts feature (t-2026-12-02-wmtm-prequery-stable-order) and fd48815 did not. Main's test_master_loader.py is a superset (+49 lines vs 3b4f81a). The upstream/semparse-hitl patch and PR_DESCRIPTION files from 3b4f81a are already on main unchanged (`git diff 3b4f81a cf82cd1 -- upstream/` is empty). Resolution: I aborted the pick and kept main's version, so the duplicate is dropped.
- b99b15e was not picked. Its 6 files are e3467a6^..91890df with conflicts resolved toward fd48815. `git diff -w b99b15e cf82cd1` on those files shows only main-side features that fd48815 lacked: note_starts/questions in master_loader.py; state_dir/so_st stable order in pc_shadow.py; the pc_shadow_common/kb-cache import in workers/pc_shadow.py. Main has no Step 2 content missing. Resolution: keep main's version and drop the duplicate.
- d24220e, 23870d7 and 5aec1a3 applied cleanly.

## Did anything change beyond the conflict resolutions?
No. `git diff --name-status cf82cd1 HEAD`: A reports/t-2026-12-06-wmtm-guard-mh-stepb-v2/REPORT.md, M tests/test_semparse_sentence.py, M wmtm/semparse_sentence.py. That is exactly d24220e + 23870d7 + 5aec1a3. Main's behaviour and existing tests are unchanged, except test_fetch_script_24e37182_from_a_local_clone, which d24220e already adjusted in PR 88 (pinned to 24e37182 explicitly; require_pin now refuses that pin).

Watcher scripts: PR 88's commits contain no watcher scripts. They live only in /srv/hive-evidence/t-2026-12-06-wmtm-guard-mh-stepb-v2/, so there was nothing to carry over.

## Tests (no parse calls, no live change)
- Full suite at 922d140: 1819 passed, 85 skipped, 7 xfailed, exit 0 (evidence: rb88/pytest_full.txt).
- Main cf82cd1 in a separate detached worktree: 1818 passed, 85 skipped, 7 xfailed, exit 0 (rb88/pytest_base.txt).
- Targeted tests (test_semparse_sentence, test_master_loader, test_lower_compat): 38 passed, 25 skipped. The skips are "sph templates not set" and the like (rb88/pytest_targeted.txt). test_sentence_pin_is_ea005032_and_refuses_24e37182_and_others passes. `-k pin` gives 4 passed.
- SENTENCE_PIN at HEAD: ea005032ebb6b2ae9c4ac78109f188c4c41be47e (wmtm/semparse_sentence.py:41).

## Content check
The report holds ids, hashes and counts only, with no note or chat text.
