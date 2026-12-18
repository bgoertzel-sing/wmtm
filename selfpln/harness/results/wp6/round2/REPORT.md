# WP6 round 2, Experiment 5 part 2 with correlated evidence discounted

Supersedes: t-2026-12-18-selfpln-wp6-who-am-i

Task t-2026-12-18-selfpln-wp6-round2. Synthetic conversations only. No live agent, no language model, no parse calls.
lib_selfpln.metta 1.1 is unchanged. Round 1: results/wp6/REPORT.md.

## Summary

The question was whether part 2's overconfidence goes away when the agent's profile stops counting correlated turns and
correlated features as independent evidence. It does not. On 24 new conversations (seeds 601-624), the discounted Rule 10
arm put only 8 of 18,900 credences in [0.7, 0.9), so the pre-registered verdict is **cannot say** (the line needs at least
30). The pre-registered squash check (U2) flags this: the control on the same forecasts had 50 credences there. The
discount moved credences down without making them right. In the discounted arm's 0.2-0.5 bins (1,462 credences, mean
credence about 0.3) the true setting was found 174 times (0.12). Its top choice was right 0.180 of the time, against the
control's 0.194.

Round 1's overconfidence comes back on the new seeds without the discount (round 1 mode: 14 of 50 = 0.28). The
full-likelihood rival, which never assumes the features are independent, is just as overconfident (31 of 103 = 0.30). With
the same A.8 turn discount it is still overconfident (29 of 82 = 0.35). So the independence assumptions explain little of
the overconfidence; most of it remains. What the data point to instead is that profiles learned on one set of conversations
fit new conversations poorly. The same agent (wmtm 6bebed3, which reproduces Ben's conversations 1 and 2 exactly) is much
harder to identify on seeds 601-624 than on 1-24: mean credence in the true setting after 90 turns is 0.31 against 0.59. This
is an interpretation and has not been tested. For Ben to decide: whether a round 3 should model variation between
conversations in the whole profile (section 8). A third independence-style discount is not what the evidence asks for.

## 1. What was asked, and when it was written down

The order and document 6.5: among settings given a credence near 0.8, taken as [0.70, 0.90), about 80% should be the true
ones, within ten points, with at least 30 credences. The method, seeds, arms, line and what counts against were written in
results/wp6/round2/PREREG.md and committed in **4fdf66a**, before any run. The code and its test came in e0e199c, one
commit before. That included the round 1 reproduction: only the 24 conversations had been collected (collect.py, no profile
or credence computed).

## 2. Versions, seeds, machine

| Item | Value |
|---|---|
| wmtm (this repository) | base main b22c402 (after the rebase below); branch hive/t-2026-12-18-selfpln-wp6-round2 = round 1 rebased onto main (ead7e57) + this round. The runs themselves were made from 4fdf66a (round 1 head 5712c58 on 6bebed3) and repeated on the rebased tree (section 10) |
| WMTM for collection and test_harness | clean detached checkout of 6bebed3 (git status empty after all runs) |
| Conversations | new: seeds 601-624, harness/runs_r2 (collect.py unchanged, 27 min with 4 jobs); round 1's harness/runs (1-24) for the reproduction and the secondary run |
| Split | learn 601-612, test 613-624 |
| Library | lib_selfpln.metta 1.1, sha256 a67060ef...e55c; git diff 6bebed3 -- selfpln/library is empty |
| PeTTa, PLN, SWI-Prolog, Python | as round 1: PeTTa 76ae601, SWI-Prolog 9.3.36, Python 3.13.7, numpy 2.5.5, scipy 1.18.1 |
| Seeds | conversations 601-624; resampling 2026121852 (calibration table) and 2026121853 (line, differences); 2000 resamples of the 12 test conversations |
| Machine | Intel i7-1165G7, shared (load 16-19). Round 2 part 2 took 13 min, the round 1 reproduction 21 min, the secondary run 20 min |

## 3. The discount (selfpln_wmtm/profiles.py, class Discount), as learned on 601-612

- **Turns**, A.8 with G = 1: n_eff = t/(1 + t rho), where rho_f is the pooled tau^2/p(1-p) of the cell indicators.
  rho was shown 0.0151, kept 0.0626, age 0.0068, words 0.0361, and 0.0110 for the joint cell. After 90 turns this leaves
  n_eff of 38 (shown), 14 (kept), 56 (age), 21 (words), and 45 for the joint cell.
- **Features**, w_f = 1/sum_g r_fg^2 from within-setting correlations (shown and words -0.67, shown and kept 0.46). The
  weights were shown 0.60, kept 0.79, age 0.98, words 0.66.
- The resulting multiplier of each feature's log likelihood after 1 / 10 / 90 turns: shown 0.59 / 0.52 / 0.25, kept
  0.74 / 0.49 / 0.12, age 0.98 / 0.92 / 0.61, words 0.64 / 0.49 / 0.16 (discount.json).

Nothing was tuned. There is one variant, and its parameters come from the formulas in PREREG.md section 2.

## 4. What was counted

Test half: 12 conversations x 15 settings x 7 moments x 15 candidates = 18,900 credences per arm, in six computed arms
(113,400 forecasts in part2_round2_ledger.jsonl.gz, each written before its outcome). The library answered 37,800 Rule 10
questions (arms 1 and 2), and every answer agreed with Bayes' rule in Python within 1e-6; the structural check would have
stopped the run otherwise. Canaries through the production path: equal likelihoods give 1/15 each, and a discounted
knowledge base gives Python's Bayes. Verdicts and calls: none. Nothing was left out.

## 5. Results: the line, beside round 1 and the rivals

Credences in [0.7, 0.9). The intervals are 90%, resampled by conversation. "Top right" is how often the candidate with the
largest credence is the true setting (1,260 observations per arm).

| arm | round 2 (seeds 613-624): true of n | freq [90%] | top right | round 1 (seeds 13-24) |
|---|---|---|---|---|
| **Rule 10, discounted** (primary) | 8 of 8 | **cannot say** (fewer than 30); U2: squashed | 0.180 | (secondary, not a test) 54 of 124 = 0.435 [0.352, 0.532], top right 0.294 |
| Rule 10, round 1 mode (control) | 14 of 50 | 0.280 [0.216, 0.355], fail | 0.194 | 46 of 144 = 0.319, fail, top right 0.313 (round 1's result) |
| full likelihood (rival) | 31 of 103 | 0.301 [0.250, 0.359], fail | 0.250 | 61 of 127 = 0.480, fail, top right 0.440 |
| full likelihood, turns discounted | 29 of 82 | 0.354 [0.281, 0.440], fail | 0.250 | 64 of 122 = 0.525 (secondary) |
| Bayes, turns discounted only | 10 of 10 | cannot say | 0.196 | 41 of 129 = 0.318 (secondary) |
| Bayes, features discounted only | 16 of 46 | 0.348 [0.256, 0.462], fail | 0.185 | 37 of 126 = 0.294 (secondary) |
| flags file (not open to the agent) | 0 | cannot say (only 0 and 1, all right) | 1.000 | same |

Primary minus control on the same forecasts, round 2: the frequency in [0.7, 0.9) is higher by an interval of
[0.644, 0.784], but that rests on 8 credences. Top choice right is lower by 0.014 [-0.029, -0.001]. U2 check
(pre-registered): the bin holds 8 credences against the control's 50 (less than a third), and credences of 0.7 or more number
74 against 166. **Squashed: a pass would not have counted.** Top choice right fell by 0.014, inside the 0.02 allowance.

**Verdict on the 6.5 line: cannot say (8 credences in the bin), and squashed under U2.** Every arm with enough credences in
the bin fails, the control included.

## 6. Full calibration curves, round 2 (part2_round2.txt, part2_round2_calibration.csv)

n is every bin's denominator; "true" is the number of credences whose candidate was the setting in force.

| credence | discounted (primary): n, mean, true, freq | round 1 mode (control): n, mean, true, freq | full likelihood: n, mean, true, freq |
|---|---|---|---|
| 0.0-0.1 | 14914, 0.026, 774, 0.052 | 15294, 0.022, 768, 0.050 | 16341, 0.026, 747, 0.046 |
| 0.1-0.2 | 2406, 0.139, 224, 0.093 | 1930, 0.137, 170, 0.088 | 1213, 0.139, 141, 0.116 |
| 0.2-0.3 | 788, 0.243, 90, 0.114 | 776, 0.241, 94, 0.121 | 460, 0.243, 70, 0.152 |
| 0.3-0.4 | 481, 0.344, 63, 0.131 | 354, 0.352, 47, 0.133 | 248, 0.349, 54, 0.218 |
| 0.4-0.5 | 193, 0.432, 21, 0.109 | 188, 0.448, 28, 0.149 | 148, 0.447, 42, 0.284 |
| 0.5-0.6 | 40, 0.524, 10, 0.250 | 119, 0.546, 27, 0.227 | 67, 0.547, 12, 0.179 |
| 0.6-0.7 | 4, 0.681, 4, 1.000 | 73, 0.649, 15, 0.205 | 115, 0.646, 30, 0.261 |
| 0.7-0.8 | 4, 0.734, 4, 1.000 | 22, 0.752, 7, 0.318 | 50, 0.748, 8, 0.160 |
| 0.8-0.9 | 4, 0.827, 4, 1.000 | 28, 0.856, 7, 0.250 | 53, 0.850, 23, 0.434 |
| 0.9-1.0 | 66, 0.990, 66, 1.000 | 116, 0.986, 97, 0.836 | 205, 0.980, 133, 0.649 |
| ECE / mean log credence of truth | 0.041 / -3.117 | 0.046 / -3.574 | 0.033 / -2.940 |
| mean credence in truth after 1/3/5/10/20/40/90 turns | 0.08/0.13/0.15/0.15/0.15/0.15/0.25 | 0.09/0.15/0.16/0.17/0.17/0.23/0.31 | 0.10/0.15/0.18/0.21/0.26/0.30/0.40 |

part2_round2.txt also gives the conversation-resampled and plain intervals per bin, and the same tables for the two
ablations, the turn-discounted rival and the flags file.

## 7. What explains round 1's overconfidence

**Plainly: the independence assumption is not what made round 1 overconfident. The overconfidence remains.** The evidence:

1. On the new seeds the discounted arm is not calibrated. It is emptied. From 0.5 up it gives only 118 credences (control 358).
   In the bins where its credences now sit, 0.2-0.5, the frequency is 0.11-0.13 against mean credences of 0.24-0.43, which
   is no better than the control's 0.12-0.15 at the same credences. Its top choice is right less often (0.180 against 0.194).
   This is what the order's second "useless if" describes, and the pre-registered U2 check says so.
2. The turn discount does the emptying (turns-only ablation: 10 credences in the bin). The feature discount alone changes
   little (16 of 46 = 0.35 against the control's 14 of 50 = 0.28; intervals overlap).
3. The rival that never multiplies features (the joint cell) is as overconfident as the PLN control on the new seeds (0.30
   against 0.28). With the A.8 turn discount it is 0.35 on 82 credences, still far below 0.70.
4. Secondary, on round 1's conversations (not a test, since the method was conceived after seeing them): the discount
   raises the bin from 46 of 144 (0.32) to 54 of 124 (0.435, interval [0.35, 0.53]). This is a real but small part, and it
   is still far from 0.70 to 0.90 (secondary_round1_conversations/).

What the data point to instead (interpretation, untested): **the profiles do not carry over from the learning
conversations to new ones.** The agent at wmtm 6bebed3 reproduces Ben's conversations 1 and 2 exactly
(rerun/seed1_2_regenerated.txt), yet on seeds 601-624 it is much harder to identify than on 1-24. In the round 1 mode the
mean credence in the true setting after 90 turns is 0.31 against 0.59, top choice right 0.19 against 0.31, and the median
credence in spread-add-0 after 90 turns 0.01 against 1.00. The cut points of 'shown' moved from (4, 10) to (5, 15). The
wrong high credences are confusions between settings (part2_round2_where.txt). In round 2 the control's wrong credences in
the bin go mostly to bounded-stimulus-on, from unchanged, spread-add-0, recall-budget-20, request-item-off and others. A.8's
tau^2, taken one cell at a time, is small (rho 0.007-0.063), so it does not capture a shift of the whole profile from one
conversation (or one batch of conversations) to the next. Two further candidates that I have not checked: the test window
always starts at the switch (turn 30) while the profile pools turns 30-119, and 12 learning conversations may be too few to
pin down profiles of settings that differ little.

## 8. What did not work, limits, and what I would do next

- The discount did what it was built to do. It shrinks evidence, and the shrinking is uniform across candidates, so it cannot
  repair likelihoods that are wrong in direction. That is a finding about the approach, not a fault in the code: the test
  'discount' checks the formulas, the round 1 limit, and that Rule 10 equals Bayes on discounted strengths.
- 12 test conversations. The intervals are resampled by conversation, and the differences between seed batches are
  themselves larger than these intervals suggest (round 1 against round 2 data).
- Next (for Ben to decide; a new round with new seeds under A.2 rule 10): estimate the spread of the whole profile between
  conversations, by leaving one conversation out on the learning half and widening the likelihood until held-out
  conversations are calibrated. In PLN terms this means lower confidence on the profile statements and using it, since
  Rule 10 now uses only their means. Also add a profile for the first turns after a change.
- Part 3 is not touched by this round. It passed in round 1.

## 10. Rebased onto main (cos note: PR #107 conflicted with main)

Round 1 (f890172 1f74f41 359e9ce 5712c58) was rebased onto main b22c402, giving 86a30ae 867b9a5 0432110 ead7e57. This round
(e0e199c 4fdf66a dc4afa5) was rebased on top, giving 1fb03d0 4aeeeeb and the results commit. Nothing of main was dropped.
WMTM outside selfpln/ is identical between 6bebed3 and b22c402.

Conflicts resolved, all in selfpln/harness/tests/test_harness.py:
1. Rebasing round 1's f890172: main added WP7's `merging(repo)` where round 1 added `profiles(L)`, and both edited the runner
   tuple in `__main__`. Kept both functions (merging, then profiles); the runner gets ... (by_conversation), (merging), (profiles).
2. Rebasing e0e199c: the same runner tuple, where this round adds `discount`. The runner gets ... (merging), (profiles), (discount).

No other file conflicted. profiles.py, e5_profiles.py, PREREG.md and lib_selfpln.metta are byte-identical before and after
the rebase (`git diff dc4afa5 HEAD` on them is empty).

Checks on the rebased tree, against a clean checkout of b22c402 (rerun/on_main/; round 1 checks in rerun/on_main/round1_on_ead7e57/):
- library/run_tests.py: 112 passed, 0 failed. test_harness.py: 10 checks passed, including merging, profiles and discount.
- Round 2 part 2 rerun: part2_round2.txt, part2_round2_calibration.csv and discount.json byte-identical to the original run; 226,800 ledger lines identical apart from time stamps and the hash chain (rerun/on_main/round2_part2_compare.txt). The b22c402 checkout was clean afterwards.
- Round 1 parts 2 and 3 on ead7e57, done by the note-handling session: part2.txt, part2_calibration.csv, part3.txt and
  part3_curve.csv are byte-identical, and the ledgers are identical apart from time stamps and the hash chain. results/wp6/SHA256SUMS
  gives 18 OK.

## 9. How to run it again

    source env (SWI-Prolog 9.3.36 and the venv on PATH; LANG=C.UTF-8; every WMTM_* variable unset)
    WMTM=<clean checkout of wmtm b22c402 (or 6bebed3; identical outside selfpln/)>; PETTA=<PeTTa 76ae601>; cd selfpln
    python3 library/run_tests.py $PETTA                                          # rerun/run_tests_last_line.txt
    python3 harness/tests/test_harness.py $WMTM $PETTA library/lib_selfpln.metta   # rerun/on_main/test_harness.txt, 10 checks passed on main (9 before the rebase: rerun/test_harness.txt)
    cd harness
    python3 experiments/collect.py $WMTM --conversations 24 --first 601 --jobs 4 --out runs_r2   # = runs_r2 (SHA256SUMS)
    python3 experiments/wp6/e5_profiles.py runs_r2 $WMTM $PETTA ../library/lib_selfpln.metta OUT --mode round2
    python3 experiments/wp6/e5_profiles.py runs $WMTM $PETTA ../library/lib_selfpln.metta OUT1      # round 1, mode off: = results/wp6/part2.txt
    python3 experiments/wp6/e5_profiles.py runs $WMTM $PETTA ../library/lib_selfpln.metta OUT2 --mode round2 --first 1   # secondary
    python3 experiments/wp6/e5_round2_where.py OUT/part2_round2_ledger.jsonl OUT/part2_round2_where.txt

The runs were made from an export (git archive) of 4fdf66a in ~/scratch, outside every repository. The round 1
reproduction gave part2.txt and part2_calibration.csv identical to round 1's, and 113,400 ledger lines identical apart from
time stamps and the hash chain (rerun/round1_part2_reproduced.txt). Everything except the ledgers' time stamps is
deterministic. Hashes: SHA256SUMS in this folder (results and the 24 new conversations).
