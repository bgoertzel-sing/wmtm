# WP6 round 2, Experiment 5 part 2: pre-registration

Task t-2026-12-18-selfpln-wp6-round2. Written and committed before any round 2 run of part 2 and before the round 1
reproduction. Round 1: results/wp6/REPORT.md (pre-registration results/wp6/PREREG.md, commit 1f74f41).

## 1. What is asked

Round 1 found part 2 overconfident: among Rule 10 credences in [0.7, 0.9) the true setting was found in 46 of 144 (0.32).
The diagnosis was that the profile is held as marginal PLN statements that are multiplied as if successive turns, and the
four features of one turn, were independent. Question: if the profile discounts evidence that hangs together (A.8, applied
to profile evidence), do part 2's credences meet the 6.5 line?

This is a new round under A.2 rule 10: the method was chosen after round 1's outcome, so it is tested on new conversations
with new seeds, and both rounds are reported side by side.

## 2. The method, fixed now (selfpln_wmtm/profiles.py, class Discount; commit e0e199c)

Everything below is computed from the learning half only, before any test conversation is read.

- **Turns.** The t turns the agent has seen come from one conversation. A.8 says n cases from G conversations are worth
  n_eff = p(1-p) / (p(1-p)/n + tau^2/G). With G = 1 and rho = tau^2 / p(1-p) this is n_eff = t / (1 + t rho).
  tau^2 is estimated as A.8 says (variance of the per-conversation rates minus the mean of p(1-p)/n_j, 0 if negative)
  for each indicator "feature f fell into cell j" on the learning conversations of each setting. rho_f is the sum of those
  tau^2 over settings and cells divided by the sum of p(1-p). There is one rho per feature, the same for every candidate. The log
  likelihood of feature f over t turns is multiplied by n_eff_f(t)/t.
- **Features.** r_fg is the correlation of the cell indices of features f and g over all learning turns, within setting
  (each setting's mean removed, then pooled). Feature f gets the weight w_f = 1 / sum_g r_fg^2. A feature that is uncorrelated
  with the others keeps weight 1, and k identical features share weight 1 between them.
- Discounted log likelihood of setting v: sum over features of w_f * n_eff_f(t)/t * sum over turns of log(mean of the PLN
  truth value of the cell seen). The profiles themselves are as in round 1 (counted by conversation, cuts at the 1/3 and 2/3
  quantiles of the learning half), and so is Rule 10 (strengths divided by the largest).
- No parameter is free: rho, r and w come from the formulas above. Nothing is tried on the test half, and there is no
  second variant to choose from afterwards.

## 3. Data, seeds, split

- New conversations, seeds **601-624**, collected with experiments/collect.py (unchanged) from a clean detached
  checkout of wmtm 6bebed3 (`collect.py $WMTM --conversations 24 --first 601 --jobs 4`). The collection only generates
  the conversations; nothing about profiles, discounts or credences is computed by it. No conversation of round 1 (1-24)
  is used in round 2.
- Split by conversation: learning half 601-612, test half 613-624.
- The same 15 settings (unchanged and 14 changes taking effect at turn 30), the same moments (after 1, 3, 5, 10, 20, 40
  and 90 turns), and 15 candidates, giving 18,900 credences per arm.
- Resampling seeds 2026121852 (calibration table) and 2026121853 (line and differences), with 2000 resamples of the 12 test
  conversations. Round 1 used 20261218.

## 4. Arms (all on the same forecasts)

1. **Rule 10, discounted** (primary): the library's Rule 10 on discounted strengths.
2. Rule 10, round 1 mode (control): round 1's primary arm, counted by conversation and not discounted. The library's Rule 10.
3. Full likelihood (rival, round 1's): joint cell of the four features, plain counts, Dirichlet 1/2, Bayes outside PLN.
4. Full likelihood, turns discounted (secondary rival): arm 3 with the same A.8 turn discount (rho of the joint cells).
5. Bayes, turns discounted only, and 6. Bayes, features discounted only: ablations of arm 1, computed as Bayes' rule in
   Python. The library's Rule 10 is checked to equal Bayes within 1e-6 on every question of arms 1 and 2.
7. Flags file (rival not open to the agent), as in round 1.

Every credence is written to the ledger (part2_round2_ledger.jsonl) before the setting in force is looked up.

## 5. The line, and what is reported

- **Line (6.5):** among credences of the primary arm in [0.70, 0.90), the share that are the true setting is within 0.10
  of 0.8 (0.70 to 0.90 inclusive), with at least 30 credences in the bin. With fewer than 30 the verdict is "cannot say".
- Reported for every arm: the full calibration curve in ten bins of 0.1. Each bin gives n (the denominator), mean credence,
  number true, frequency, conversations, n counted by conversation, and 90% intervals resampled by conversation and plain.
  Also reported: the line bin with a conversation-resampled interval, how often the top setting is right, the mean credence
  in the true setting after each moment, expected calibration error, and the mean log credence of the truth.
- Primary minus control on the same forecasts, resampled by conversation: the frequency in [0.7, 0.9) and top choice right.

## 6. What counts against

- **Against "the overconfidence came from the independence assumption":** the primary arm fails the line with a frequency
  below 0.70 in [0.7, 0.9). Overconfidence then remains. If the control also fails on the new seeds and the primary arm is
  closer to 0.8, the discount explains part of it, and the report will say how much (interval of the difference).
- **Overcorrection:** a frequency above 0.90 counts as a fail (underconfident).
- **Calibrated by squashing (the order's second "useless if"):** a pass does not count if the [0.7, 0.9) bin of the primary
  arm holds fewer than 30 credences, or fewer than a third of the control's credences in that bin, or if the primary arm's
  top choice is right less often than the control's by more than 0.02. The script prints this check (U2) beside the verdict.
- **Attribution:** the ablations (arms 5 and 6) show whether turns or features carry the change. They are descriptive and
  are not a second test.
- If the control passes on the new seeds, round 1's failure was partly chance. The report will say so, whatever arm 1 does.

## 7. Also run (not part of the test)

- Round 1 reproduced with the new mode off: `e5_profiles.py runs ...` (default mode) on round 1's conversations, compared
  with results/wp6/part2.txt and part2_calibration.csv. They must be identical.
- The discounted mode on round 1's conversations (seeds 1-24, `--mode round2 --first 1`). Its outcome there is not a test,
  because the method was conceived after seeing round 1. It is reported as a secondary result and labelled as such.

## 8. Stop-lines

Synthetic conversations only. No live agent, no language model, no parse calls. lib_selfpln.metta is unchanged.
