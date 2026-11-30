# t-2026-11-30-wmtm-rebase-p01a: P-01a individual class links (PR 64) rebased onto main 95a8dbc

Supersedes: t-2026-11-26-wmtm-p01a-individual-class-links

## Summary

andy asked for the reviewed P-01a work (rule R4 `identity_member` in the class_links pass: a stated (Same x y) carries stated classes between note individuals, no coreference; flag `WMTM_CLASS_LINKS_IDENTITY`, off by default) to be brought onto current wmtm main after PRs #57, #59, #60, #62 and #63 were merged. I made a fresh branch from main 95a8dbc and cherry-picked (-x) P-01a's two own commits, 8de2dd9 and a22e483. P-01a's base (915bc8c, P-01) is an ancestor of main, so the branch carried no older copies of any other file and nothing had to be dropped. Two shared files conflicted (README.md and wmtm/runtime_config.py), only because P-01a's one flag row and P-05's flag rows sit at the same spot; each was resolved by keeping main's lines and adding P-01a's one line after them. The rebased diff against main is exactly P-01a's change: the same added and removed lines as the reviewed a22e483, in the same 5 files.

pytest passes: 1714 passed, 45 skipped, 4 xfailed on the rebased tree, against 1709 / 45 / 4 on main, the difference being P-01a's 5 tests (all 17 class_links tests pass). With P-01a's flag off, on the 5 frozen runs (A0, A1, r1, r2, r3), the class_links output atoms, provenance and goals are byte-identical to main, both with class_links off and with class_links on. With everything off the output is also byte-identical to the input atoms and the goals equal the archived Clerk A/B goals, as in P-01a's original check. The one non-data difference is P-01a's own reviewed change to the tool's stdout counts line (an added `"identity": false` key when class_links is on). A flag-on canary reproduces P-01a's original identity_member counts (15/12/19/12/19) with 0 new goals. No behaviour change, no live change, nothing pushed, no parser calls.

## Refs

- Base: wmtm main 95a8dbc9587deca9fcb4a14c747754c6a1fe73a9 (origin/main at start, Merge PR #63; contains #57 a878420, #59 34f930a, #60 020deb6, #62 f89644b).
- Branch: hive/t-2026-11-30-wmtm-rebase-p01a (worktree projects/omegaclaw/rebase-p01a/wmtm-wt). Main for comparison: detached worktree /tmp/rebase-p01a/main-95a8dbc.
- Code commits: 2a7fb69 = cherry-pick -x of 8de2dd9c153e; 881d93e = cherry-pick -x of a22e4834d001 (the reviewed head of PR 64).
- Original P-01a base: 915bc8c (Merge PR #53, P-01), an ancestor of 95a8dbc.
- Evidence: /srv/hive-evidence/t-2026-11-30-wmtm-rebase-p01a/ (SHA256SUMS; copy in EVIDENCE_SHA256SUMS here). Driver tools/run_rp01a.sh, comparison tools/compare.py, P-01a's original check copied as tools/recompute.p01a-original.sh.

## What was brought over

| Commit on P-01a branch | What | Action |
|---|---|---|
| 8de2dd9 | R4 identity_member, flag class_links_identity, class_links_apply reads it, README row, 3 tests | cherry-picked -x -> 2a7fb69 (2 conflicts, below) |
| a22e483 | rev2: R4 guard (sk_ only, no pronoun, no cross-note) + 2 tests | cherry-picked -x -> 881d93e (clean) |

No other commits are on the branch (git log 915bc8c..a22e483 = these two). P-01a's report lives in its evidence directory (/srv/hive-evidence/t-2026-11-26-wmtm-p01a-individual-class-links/REPORT.md), not in the repository, so there was no report file to carry.

## Conflicted files and how each was resolved

| File | P-01a change | Conflict | Resolution |
|---|---|---|---|
| README.md | +1 flag row (class_links_identity) after the class_links row | yes: main has R-02's 4 chain rows and P-05's 2 rows at the same spot | main's 6 rows kept unchanged, P-01a's row added after them |
| wmtm/runtime_config.py | +1 SPEC entry (class_links_identity) after class_links | yes: main has P-05's 2 SPEC entries at the same spot | main's 2 entries kept unchanged, P-01a's entry added after them |
| wmtm/class_links.py | R4 + guard | no | applied unchanged (patch-id equal to the original) |
| tools/class_links_apply.py | reads the flag, passes identity=, counts line | no | applied unchanged (patch-id equal) |
| tests/test_class_links.py | +5 tests | no | applied unchanged (patch-id equal); main's 12 tests kept |

Files carried by the branch as older copies of main files: none (the branch is two commits on an ancestor of main).

Did anything change beyond the shared-file merges? **No.** `git diff --numstat 95a8dbc HEAD` lists 5 files, all P-01a's. The added and removed lines of `git diff 95a8dbc HEAD` are identical, line for line, to those of `git diff 915bc8c a22e483` (static.out: ADDED_REMOVED_LINES_IDENTICAL); the per-file patch-ids differ only for README.md and runtime_config.py, through the context lines. The 6 removed lines are P-01a's own edits in class_links.py and class_links_apply.py. Of the 85 files changed by the merges #57-#63 (5db1ffd..95a8dbc), only README.md and wmtm/runtime_config.py differ from main, each by P-01a's one added line. This report commit adds only this directory.

## Tests

- Full suite, rebased tree (sph templates set, as in the P-05 rebase): 1714 passed, 45 skipped, 4 xfailed, rc=0 (suite.out)
- Full suite, main 95a8dbc, same setting: 1709 passed, 45 skipped, 4 xfailed, rc=0 (main_suite.out)
- Rebased tree without templates: 1687 passed, 72 skipped, 4 xfailed (suite_notemplates.out)
- tests/test_class_links.py: rebased 17 passed (main's 12 + P-01a's 5) (p01a_tests.out); main 12 passed (main_class_links_tests.out)

## Flag off = main

P-01a's original check (recompute.sh: tools/class_links_apply.py on the frozen Clerk A/B atoms, then clerk-ab pins/goals_arm.py with pins/seeded_rules.pettachainer-master.metta), run with the same inputs on the rebased tree (R) and on main 95a8dbc (M), on pop-os at nice 19. Inputs are the archived atom files of the 5 frozen runs; nothing is parsed (0 parser calls; input, reference-goal, rules and goals_arm sha256 unchanged before/after, inputs.check). Arms: off (no flags), cl (WMTM_CLASS_LINKS=1, P-01a's flag unset), id (both on; rebased only, canary). Per-run rows in basecheck.out.

| check (each of A0, A1, r1, r2, r3) | result |
|---|---|
| off: atoms, goals R == M (bytes) | 5/5 |
| off: R atoms == input atoms (bytes), R goals == archived goals | 5/5 |
| cl: atoms, provenance, goals R == M (bytes) | 5/5 |
| off: tool counts line R == M (bytes) | 5/5 |
| cl: tool counts line R == M | equal after removing the key "identity" (false), which P-01a's reviewed change adds; not byte-equal |
| id canary: atoms differ from cl, identity_member A0/A1/r1/r2/r3 | 15/12/19/12/19 (P-01a's report: 15/12/19/12/19); goals equal cl, 0 new goals as reported |

Goals off: 652/657/657/666/662, the archived counts. basecheck.out ends ALL_FLAG_OFF_CHECKS_PASS.

## Open / for the merger

- The counts line printed by tools/class_links_apply.py gains `"identity": false` when class_links is on. It is diagnostic stdout from P-01a's reviewed commit, not data; I kept it unchanged rather than alter reviewed code.
- No note text in the repo: this report holds ids, hashes and counts only. The test strings in tests/test_class_links.py come unchanged from the reviewed commits.
- Not pushed, as the order says; the branch is committed locally.
