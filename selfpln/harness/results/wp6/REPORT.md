# WP6, Experiment 5 parts 2 and 3: which version am I, and am I back?

Task t-2026-12-18-selfpln-wp6-who-am-i. Synthetic conversations only (Ben Goertzel's collected runs in harness/runs and
harness/runs_probes); no live agent, no language model, no parse calls. Library lib_selfpln.metta 1.1 unchanged.

## Summary

Part 2 (no copies, no flags file) **fails** the pass line in document 6.5. The agent weighed the fifteen settings with
Rule 10 from profiles of four features it can see of itself (notes shown, how many were shown the turn before, their age,
how many contain the user's words). Among the credences between 0.7 and 0.9, the setting was the true one in 46 of 144
(0.32), where the line asks for 0.70 to 0.90. The credences are overconfident. The full-likelihood rival outside PLN also
fails (61 of 127 = 0.48), but it comes closer to 0.8 and picks the right setting more often (top choice right 0.44
against 0.31). By the pre-registered criterion, this counts against the way the library's profile holds the evidence
(one statement per feature, multiplied as if independent). Without copies the settings are much harder to tell apart
than with them: the mean credence in the true setting is 0.25 after 10 turns and 0.59 after 90, against 0.87 and 0.99 with
copies in part 1.

Part 3 (am I back?) **passes**. Over 385 forecasts of agreement with the old self (14 changes on for 30 turns and then
taken back, one change on for 5 turns; five measures; time bins up to 85 turns after the rollback), 345 of the 90%
intervals counted by conversation held (0.896 against a line of 0.85). Counted plainly, 282 of 385 held (0.732). The
rival "a rollback restores everything" held 13 of 385 times. Agreement on which notes are shown is 0.37 on the first
turn after the rollback and still only 0.57 sixty turns later. On the skills it is 0.88 to 0.97. Open for Ben: whether
part 2 should be repeated, with new seeds, using a profile that does not count correlated turns as independent evidence
(section 6).

## 1. What was asked, and when it was written down

Document 6.5 and A.7 WP6, order of 18 December. Pass lines: part 2, among settings given a credence near 0.8 (taken as
[0.70, 0.90)), the share that are the true setting lies within ten points of 0.8, with at least 30 credences. Part 3,
85% of the intervals for agreement with the old self hold (counted by conversation, pooled over changes).
Pre-registration: results/wp6/PREREG.md, commit 1f74f41, before any run. The code and its test came in f890172, one
commit before it.

## 2. Versions, seeds, machine

| Item | Value |
|---|---|
| wmtm (this repository) | base 6bebed399d3c; branch hive/t-2026-12-18-selfpln-wp6-who-am-i |
| WMTM for the generator and test_harness | clean detached checkout of 6bebed3 (nothing written to it; git status clean after the runs) |
| Runs | harness/runs (seeds 1-24), harness/runs_probes (101-124), as provided (checksums in selfpln/SHA256SUMS); not re-collected |
| Library | lib_selfpln.metta 1.1, sha256 a67060ef...e55c, unchanged (git diff 6bebed3 -- selfpln/library is empty) |
| PeTTa, PLN | 76ae601fadde375ee1198451c7502047e2634ef8; PLN ab458c96c8c5500175545cca4960216bf4bbe43c |
| SWI-Prolog, Python | 9.3.36; Python 3.13.7, numpy 2.5.5, scipy 1.18.1 |
| Seeds | no random draws apart from the part 2 bootstrap (numpy seed 20261218, 2000 resamples of conversations) |
| Machine | Intel i7-1165G7, 15 GB, Pop!_OS 22.04, shared (load about 11). Part 2 11 min 20 s, part 3 28 s |

## 3. What was counted

Part 2: 12 test conversations, 15 settings in force, 7 moments (after 1, 3, 5, 10, 20, 40, 90 turns), 15 candidates:
18,900 credences per arm, 56,700 forecasts in the ledger (three computed arms) and 37,800 Rule 10 questions to the
library. Every question was answered (the structural check would have stopped the run otherwise). The flags-file rival
was computed, not asked. Profiles were learned on 12 other conversations (1,080 turns per setting).

Part 3: 385 forecasts on changes and 25 on the control per method; 2 library methods plus the rival make 1,230 forecasts
and 820 library questions. All were answered, so there was no "cannot say".

Verdicts and calls: none (no judge, no LLM, no parse). Nothing was left out.

## 4. Part 2: credence against frequency (results/wp6/part2.txt, part2_calibration.csv)

Primary arm, Rule 10 with profiles counted by conversation. "n(A.8)" gives the credences of the bin counted by
conversation. The intervals are 90% intervals for the frequency.

| credence | n | mean credence | true | frequency | n (A.8) | by conversation (resampled) | plain |
|---|---|---|---|---|---|---|---|
| 0.0-0.1 | 15840 | 0.017 | 625 | 0.039 | 7233.2 | [0.036, 0.043] | [0.037, 0.042] |
| 0.1-0.2 | 1569 | 0.136 | 187 | 0.119 | 1299.5 | [0.105, 0.134] | [0.106, 0.133] |
| 0.2-0.3 | 472 | 0.239 | 74 | 0.157 | 355.8 | [0.129, 0.186] | [0.131, 0.186] |
| 0.3-0.4 | 239 | 0.348 | 41 | 0.172 | 129.0 | [0.112, 0.227] | [0.134, 0.214] |
| 0.4-0.5 | 141 | 0.453 | 25 | 0.177 | 71.7 | [0.120, 0.235] | [0.129, 0.235] |
| 0.5-0.6 | 96 | 0.548 | 20 | 0.208 | 22.9 | [0.117, 0.325] | [0.147, 0.282] |
| 0.6-0.7 | 133 | 0.658 | 28 | 0.211 | 57.3 | [0.162, 0.271] | [0.157, 0.273] |
| 0.7-0.8 | 78 | 0.751 | 21 | 0.269 | 78.0 | [0.185, 0.355] | [0.194, 0.357] |
| 0.8-0.9 | 66 | 0.860 | 25 | 0.379 | 44.8 | [0.260, 0.533] | [0.286, 0.480] |
| 0.9-1.0 | 266 | 0.987 | 214 | 0.805 | 100.3 | [0.738, 0.875] | [0.762, 0.842] |

Pass line, credences in [0.70, 0.90):

| arm | credences | true setting | frequency | verdict |
|---|---|---|---|---|
| Rule 10, by conversation (primary) | 144 | 46 | 0.319 | **fail** |
| Rule 10, plain | 144 | 46 | 0.319 | fail |
| full likelihood (rival, outside PLN) | 127 | 61 | 0.480 | fail |
| flags file (rival; not open to the agent) | 0 | - | - | cannot say (gives only 0 and 1, all right) |

Other scores (all 18,900 credences per arm):

| arm | mean credence in the true setting after 1 / 3 / 5 / 10 / 20 / 40 / 90 turns | expected calibration error | mean log credence of the truth | top choice right |
|---|---|---|---|---|
| Rule 10, by conversation | 0.11 / 0.18 / 0.21 / 0.25 / 0.31 / 0.40 / 0.59 | 0.038 | -2.611 | 0.313 |
| Rule 10, plain | 0.11 / 0.18 / 0.21 / 0.25 / 0.31 / 0.40 / 0.59 | 0.038 | -2.614 | 0.313 |
| full likelihood | 0.12 / 0.23 / 0.28 / 0.39 / 0.50 / 0.58 / 0.68 | 0.019 | -1.805 | 0.440 |
| flags file | 1.00 at all times | 0.000 | 0.000 | 1.000 |
| part 1 with copies (document 5.6, for comparison) | 0.36 (1), 0.60 (3), 0.69 (5), 0.87 (10), 0.92 (20), 0.96 (40), 0.99 (90) | | | |

**Part 2 fails.** Rule 10 on these profiles is overconfident above a credence of about 0.2: what it calls 0.75 or 0.86 is
right about a quarter to two fifths of the time. Its frequencies are below the mean credence in every bin from 0.2 up.
The rival is overconfident too, but less so. Both multiply the evidence of successive turns as if the turns were
independent, and successive turns are not: 'kept' and 'age' carry over from one turn to the next. The PLN arm in
addition multiplies the four features as if they were independent of each other, and that costs it more. Counting by
conversation made almost no difference to the profiles. With about 1,080 turns per setting, PLN's pull towards one half
is small whichever way they are counted.

Which settings give themselves away without copies (median credence in the true setting after 90 turns, primary arm):
spread-add-0, spread-fallback-50, spread-seeds-all, max-items-8, min-request-items-2, context-rank-off and
usefulness-signal-on reach 1.00. relevance-floor-0 reaches 0.75, spread-add-25 0.56, spread-fallback-25 0.59 and
recall-budget-5 0.28. bounded-stimulus-on, recall-budget-20, unchanged and request-item-off stay at or below 0.21, and
request-item-off at 0.06, as in part 1, where it took more than 60 turns even with copies.

What counts against the library (PREREG section 3): the primary arm fails the line, and it is farther from 0.8 than the
full-likelihood rival (0.32 against 0.48). Both criteria are met, so part 2 counts against the library as it was
applied here. More precisely, it counts against the profile as a set of marginal PLN statements multiplied together.
Rule 10 itself did exactly what Bayes' rule does: on every one of the 37,800 questions the library's credence agreed
with Python's normalisation of the same strengths within 1e-6.

## 5. Part 3: agreement with the old self since the rollback (results/wp6/part3.txt, part3_curve.csv, part3_curve_summary.txt)

How often the 90% intervals hold on the test half (forecasts on changes, pooled; ledger.holds):

| method | intervals that hold | share | verdict (line 0.85) | mean width |
|---|---|---|---|---|
| link, counted by conversation (primary) | 345 of 385 | 0.896 | **pass** | 0.123 |
| link, counted plainly | 282 of 385 | 0.732 | fail | 0.083 |
| rollback restores everything (rival) | 13 of 385 | 0.034 | - | 0 |
| control: unchanged copy set back, by conversation / plain / rival | 25 of 25 each | 1.000 | (not in the line) | 0.016 |

By measure (by conversation, mean over measures as in ledger.table): 0.90, worst no-outdated 0.83. By change: 15 of 16
groups at 0.80 or better; worst bounded-stimulus-on 15 of 25 (0.60), then relevance-floor-0 and spread-add-25, 20 of 25
each.

The curve, for the 30-turn schedule (mean over the 14 changes, or 15 for no-outdated, on the test half; mean 90%
interval, by conversation and plain; how many hold):

| measure | since rollback | agreement found | interval by conversation | holds | interval plain | holds |
|---|---|---|---|---|---|---|
| shows | 1-5 | 0.385 | [0.231, 0.444] | 13 of 14 | [0.251, 0.425] | 10 of 14 |
| shows | 6-10 | 0.400 | [0.256, 0.500] | 13 of 14 | [0.282, 0.472] | 13 of 14 |
| shows | 11-20 | 0.418 | [0.330, 0.523] | 12 of 14 | [0.359, 0.498] | 8 of 14 |
| shows | 21-40 | 0.478 | [0.348, 0.556] | 12 of 14 | [0.404, 0.503] | 9 of 14 |
| shows | 41-60 | 0.494 | [0.374, 0.609] | 10 of 14 | [0.444, 0.542] | 5 of 14 |
| in-view | 1-5 | 0.919 | [0.846, 0.950] | 13 of 14 | [0.885, 0.929] | 9 of 14 |
| in-view | 6-10 | 0.931 | [0.827, 0.946] | 13 of 14 | [0.878, 0.919] | 5 of 14 |
| in-view | 11-20 | 0.932 | [0.885, 0.956] | 14 of 14 | [0.913, 0.939] | 7 of 14 |
| in-view | 21-40 | 0.940 | [0.908, 0.965] | 14 of 14 | [0.934, 0.950] | 7 of 14 |
| in-view | 41-60 | 0.950 | [0.929, 0.971] | 11 of 14 | [0.946, 0.960] | 7 of 14 |
| some-needed | 1-5 | 0.893 | [0.827, 0.961] | 14 of 14 | [0.834, 0.959] | 13 of 14 |
| some-needed | 6-10 | 0.918 | [0.790, 0.939] | 12 of 14 | [0.796, 0.937] | 12 of 14 |
| some-needed | 11-20 | 0.886 | [0.895, 0.971] | 10 of 14 | [0.897, 0.970] | 8 of 14 |
| some-needed | 21-40 | 0.909 | [0.881, 0.960] | 13 of 14 | [0.897, 0.952] | 12 of 14 |
| some-needed | 41-60 | 0.926 | [0.878, 0.961] | 13 of 14 | [0.898, 0.953] | 13 of 14 |
| on-subject | 1-5 | 0.905 | [0.828, 0.959] | 14 of 14 | [0.841, 0.955] | 14 of 14 |
| on-subject | 6-10 | 0.898 | [0.760, 0.927] | 13 of 14 | [0.780, 0.919] | 13 of 14 |
| on-subject | 11-20 | 0.950 | [0.878, 0.966] | 14 of 14 | [0.889, 0.961] | 14 of 14 |
| on-subject | 21-40 | 0.918 | [0.866, 0.945] | 13 of 14 | [0.879, 0.938] | 13 of 14 |
| on-subject | 41-60 | 0.922 | [0.869, 0.953] | 13 of 14 | [0.888, 0.944] | 12 of 14 |
| no-outdated | 1-5 | 0.860 | [0.828, 0.957] | 13 of 15 | [0.842, 0.953] | 13 of 15 |
| no-outdated | 6-10 | 0.867 | [0.869, 0.977] | 9 of 15 | [0.882, 0.972] | 7 of 15 |
| no-outdated | 11-20 | 0.897 | [0.886, 0.971] | 13 of 15 | [0.899, 0.966] | 12 of 15 |
| no-outdated | 21-40 | 0.964 | [0.929, 0.988] | 14 of 15 | [0.947, 0.982] | 13 of 15 |
| no-outdated | 41-60 | 0.970 | [0.885, 0.983] | 14 of 15 | [0.927, 0.970] | 11 of 15 |

The 5-turn schedule (usefulness-signal-on, rollback at turn 35; bins up to 61-85): 28 of 30 by-conversation intervals
hold. Agreement on 'shows' is 0.43 in the first five turns and 0.38 at 61-85, and on the skills 0.77 to 0.97
(part3.txt).

Per turn since the rollback (all 24 conversations, 14 changes, 30-turn schedule; part3_curve.csv): agreement on
'shows' 0.37 (turn 1), 0.32 (5), 0.32 (10), 0.37 (20), 0.40 (30), 0.50 (40), 0.52 (50), 0.57 (60). in-view 0.91 to
0.96, some-needed 0.89 to 0.97, on-subject 0.88 to 0.93.

**Part 3 passes.** 345 of 385 by-conversation intervals hold (0.896, line 0.85). The plain count fails (0.732), as in
WP2: cases from one conversation hang together, and counting them as independent makes the intervals too narrow.
The rival "a rollback restores everything" is almost never right. It holds only where every test case of a time bin
agrees with the old self, which happened for 13 of 385 forecasts. A rollback does not restore the agent. Sixty turns later it
still shows other notes than its old self on more than 40% of turns, though its skills are within a few points of the
old ones. This agrees with document 5.1.

## 6. What did not work, and limits

- The first start of part 3 stopped in its own structural check (a regular expression read "63.597)" as a number),
  before any forecast was written: the ledger file did not exist yet. Fixed in 359e9ce, and the part was run once more
  from that commit. This was a fault in the code, not a change made after seeing results; no outcome had been
  computed or printed.
- The words feature: 11 of 169 note ids shown in conversation 1 (notes the agent wrote during the conversation) are not
  in the starting journal and count as having no words. This was fixed in the pre-registration.
- Part 2's likelihoods treat turns as independent, and the PLN arm also treats the features as independent. Both
  choices were pre-registered, and both are a plausible cause of the overconfidence. Nothing was tuned afterwards (A.2
  rule 10).
- Part 3's links are measured directly on the learning half and returned by the library unchanged (a check in the code
  confirms that). What is tested is whether such a link, counted by conversation, carries over to new conversations.
  No longer chain of rules was involved.
- Only two durations exist in the runs (30 turns for 14 changes, 5 turns for one), so "how long the change was in
  force" is covered only coarsely.
- Ben's caution (live or copy): no agent was in the loop and no conclusion about being live or a copy was drawn; no
  forecast was shown to any agent.
- One component (the memory) without its language model, synthetic conversations; the results are not about a full
  agent.

## 7. How to run it again

    source env (SWI-Prolog 9.3.36 and the venv on PATH; LANG=C.UTF-8; every WMTM_* variable unset)
    WMTM=<clean checkout of wmtm 6bebed3>; PETTA=<PeTTa 76ae601>
    cd selfpln
    python3 library/run_tests.py $PETTA                                         # 112 passed, 0 failed
    python3 harness/tests/test_harness.py $WMTM $PETTA library/lib_selfpln.metta  # 8 lines "passed", among them profiles
    cd harness
    python3 experiments/wp6/e5_back.py runs runs_probes $WMTM $PETTA ../library/lib_selfpln.metta OUT
    python3 experiments/wp6/e5_profiles.py runs $WMTM $PETTA ../library/lib_selfpln.metta OUT
    python3 experiments/wp6/e5_back_curve.py OUT/part3_ledger.jsonl OUT/part3_curve.csv
    python3 experiments/e0_pilot.py runs                                        # = results/e0_pilot.txt
    python3 experiments/e1_one_change.py runs $PETTA ../library/lib_selfpln.metta 100 LEDGER   # = results/e1_one_change.txt

The runs were made from exports (git archive) of 359e9ce (part 3, e0, e1 and the tests) and 1f74f41 (part 2), in
~/scratch, outside every repository. The two exports differ only in the regular expression of part 3's check.
Everything except the ledgers' time stamps is deterministic. Hashes of every file in this folder: SHA256SUMS.

Reproduction of Ben's results (results/wp6/rerun): e0_pilot.txt and e1_one_change.txt are the same as
results/e0_pilot.txt and results/e1_one_change.txt line for line, apart from the "took" line. library/run_tests.py gave
112 passed and 0 failed; test_harness.py passed all 8 checks.

## 8. What I would do next, and whether the description still seems right

- Part 2 again, with new seeds (A.2 rule 10), and a profile that does not count correlated turns as independent
  evidence. Two options: an effective number of turns per window learned on the learning half (as A.8 does for cases),
  or features of a window rather than of single turns. Add a joint profile within PLN as well, for example one
  statement per joint cell, so that PLN and the rival differ only in where the arithmetic is done.
- Part 3: more durations (switch-on lengths 1, 5, 10, 30) from a new collection, so that the link can be learned as a
  function of the duration, which the description asks for.
- The description seems right. One point worth making explicit in 6.5: a credence "near 0.8" needs a stated band.
  0.70 to 0.90 was used here, and it holds few credences (144 of 18,900), so the line rests on a small bin.
