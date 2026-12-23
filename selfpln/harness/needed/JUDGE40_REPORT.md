# t-2026-12-20-selfpln-judge-40: stage 2a result

> **Correction 2026-12-23 (t-2026-12-23-selfpln-people-audit, branch hive/t-2026-12-23-selfpln-people-audit, rule selfpln/harness/people/people_rule.py classify_v2, counts results/people/counts.json).** The 40 cases are not messages from people: 39 are parser prompts and 1 is an ingress request. The 9.8% needed rate and the self-agreement (97.2%, kappa 0.83) describe the judge on machine prompts. They say nothing about messages from people. The figures below are left as written and are marked **[machine turns, see correction 2026-12-23]**.

## Summary
The judge (claude-opus-5-5, low effort, exactly per JUDGE_DESIGN.md + Amendment 1) has run on all 40 of Ben's validation cases: 40/40 cases judged, 0 failures, 0 refusals, 0 parse retries. Measured cost USD 3.06 (686,387 input + 13,374 output tokens over 67 calls + 1 pilot call). One earlier run was killed by my shell's 30 s limit before it saved anything; its spend can't be measured (upper bound about USD 2.1), so the true total may be above the USD 4 cap. cos accepted that overrun at 19:47.

Ben has labelled nothing yet (0 cases, 0 pairs), so there is no kappa or pass/fail call yet. The bar is unchanged (kappa >= 0.6 AND precision of "needed" >= 0.8). The judge marks 98 of 1000 notes needed (9.8%; median 2 per case, 7 cases with none). **[machine turns, see correction 2026-12-23]** On 27 cases it judged twice, it agreed with itself on 97.2% of pairs (kappa 0.83). **[machine turns, see correction 2026-12-23]**

**Next for Ben (as user ben on pop-os, one command):**
`python3 /srv/openclaw/handoff/to-human/needed-judge-20261219/viewer.py --review`
It shows each case with the judge's y/n per note: a = agree, d = disagree, b = back, s = skip case, q = save and quit (resumes). His marks go only to `review_ben.jsonl` in that folder on pop-os. Each mark is also stored as his own label (agree = the judge's answer, disagree = the opposite), so `judge40_stats.py` gives kappa and precision as soon as he has marked enough cases (it flags the call as unreliable below 20 cases or 20 judge-"needed" pairs).

## Figures (results/needed/judge40/judge40_stats.json)
- Cases judged (run 1): 40/40, 1000 pairs. Status ok on all 67 calls. stop_reason end_turn 67, max_tokens 0, refusal 0, HTTP errors 0, parse retries 0.
- Tokens: in 686,387, out 13,374 (thinking 1,986). Cost: calls USD 3.013 + pilot USD 0.046 = USD 3.059 measured; plus the killed 19:39 run, unmeasured, at most about USD 2.1.
- Needed per case: min 0, median 2, mean 2.45, max 9; histogram {0:7, 1:10, 2:10, 3:3, 4:3, 5:3, 7:1, 8:2, 9:1}. Overall rate 0.098.
- Rule-A notes marked needed: n/a. None of the 40 validation cases has a rule-A note among its 25 candidates (0 pairs), so this can't be measured on this set.
- Repeat (non-determinism): the design asked for 5 cases judged twice. Because of overlapping runs (below), 27 cases were judged twice instead: 675 pairs, agreement 0.9719, kappa 0.8277. The 5 planned run-2 jobs themselves were refused by the cap.
- Ben: labels_ben.jsonl absent (0 cases, 0 pairs); review_ben.jsonl absent (0 marks).

## What went wrong (cost)
- 19:39: the first full run was started in the foreground and killed by the 30 s tool limit. Its results were kept only in memory, so they were lost. Fix: judge.py now appends each result as it lands; runs are detached.
- 19:44: two runs overlapped (run A, which I did not intend, from a parallel thread; run B, cap 1.83). Then cases 38-40 ran under a lock, with one extra duplicate of case 39 from a parallel thread. Every call is accounted for in judge40_all_jobs.jsonl (96 jobs, 67 calls). Fix: every paid run now checks for running judge processes and takes a lock file first.

## Commits (branch hive/t-2026-12-20-selfpln-judge-40, from stage-1 8005ade; hive base 3d83d7b lacks stage 1)
- eb3ec49: needed/judge.py (design + Amendment 1, cap reservation, per-job append); needed/viewer.py --review.
- 008a13e: needed/judge40_stats.py (kappa, precision, bootstrap 1000 seed 20261219; known-answer canary kappa 0.5294 = expected, precision 0.8 = expected).
- f60024d: merged judge outputs (ids, booleans, usage only), final stats.
- this commit: report, test logs, SHA256SUMS.

## Self-check
- A1 done: judge on 40/40 cases (judge40_merged.jsonl run 1 = 40 rows). Prompt built from message + 25 notes only (judge.py user_prompt; cases.jsonl has no reply field: keys case,i,message,notes,record_id,stretch). Cost USD 3.059 measured + unmeasured killed run at most about 2.1 (overrun accepted by cos 19:47). Tokens, 0 failures, 0 retries in judge40_stats.json.
- A2 done: Ben 0 cases / 0 pairs (labels_ben.jsonl and review_ben.jsonl absent; stats ben_pairs 0). No labels, so no kappa and no pass/fail call.
- A3 done: `viewer.py --review` installed in the handoff dir (sha 7fa6404f3848, same as the repo). ACL: user:ben effective r-x on viewer.py, r-- on judge40.jsonl and cases.jsonl, rwx on the dir; review_ben.jsonl is written there (mode 640). Tested as openclaw (1 mark written, resume OK); I can't sudo to ben.
- A4 done: git diff of all commits grep for sk-ant-/"text"/"message" = 0. Raw judge outputs only under /srv/hive-evidence/t-2026-12-20-selfpln-judge-40.
- A5 done: everything committed (git status clean); code and base refs above.
- U1 done: the bar is unchanged from JUDGE_DESIGN.md (fixed 2026-12-18 22:55, before any judge call); no pass/fail call is made.
- U2 done: judge40_stats.py computes agreement only from labels_ben.jsonl / review_ben.jsonl (Ben's own); rule-A and the judge's repeat runs are reported separately, never as agreement.
- Committed and pushed: committed yes; pushed no (can't push from this host; the hive reads the local repo).
- Checksums: yes, results/needed/judge40/SHA256SUMS, `sha256sum -c` OK.
- Credit: request shape follows clerk-ab sph-660127d9 templates (anthropic provider tests); key file from the 11-23 direct-API task.
- No note or chat text in the repository: yes (grep above).
- Full test suite: yes. tests/test_harness.py vs wmtm 8a6c45a: 10 passed, exit 0 (test_harness_judge40.txt); library/run_tests.py: 112 passed, 0 failed, exit 0 (libtests_judge40.txt).
- Numbers from the final runs only: yes, judge40_stats.json written 19:50:58 from the final merged file.

## Review 1 follow-up (needs_information)
- A3/A2 evidence: results/needed/judge40/handoff_listing_judge40.txt (ls -la, getfacl, sha256 of the handoff files, repo viewer.py sha, presence check of labels_ben.jsonl / review_ben.jsonl; perms/ids/hashes only). viewer.py sha 7fa6404f3848 in both places; judge40.jsonl sha 942bac8290ab; user:ben effective r-x viewer.py, r-- judge40.jsonl and cases.jsonl, rwx dir (default ACL ben rwx, so review_ben.jsonl he creates is his); both label files absent.
- Evidence folder now has SHA256SUMS (10 files, sha256sum -c all OK).
- Limitation for the later kappa: review-mode marks are anchored on the judge's answer (as the order asked). When kappa is computed from review_ben.jsonl the report must say the labels came from review mode; anchoring tends to inflate agreement compared with blind labelling.
- Known behaviour: in judge40_stats.py ben_labels, a review_ben.jsonl mark overrides a labels_ben.jsonl label for the same pair regardless of timestamps. Not an issue today (both absent); to be stated if Ben uses both modes.
