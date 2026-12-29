# WP7 round 2 (Experiment 6): the merged agent is first tested on a few cases. Pre-registration

Task t-2026-12-29-selfpln-wp7-round2. Committed before any fork of the new seeds is made; not changed afterwards (what is learned
later goes into REPORT.md). The library, the harness and the design of Experiment 6 are Ben Goertzel's; the forks and the merge are
round 1's (\`../wp7/\`); the synthetic journals come from the WMTM team's generator. Code: \`experiments/e6_retest.py\`,
\`experiments/e6_retest.sh\`, \`tests/test_e6_retest.py\`.

## 1. Question
After two forked copies are merged, do the library's 90% intervals for the merged agent hold at least 85% of the time if the
merged agent is first tested on a few cases, and is the shared past counted once? Both changes were decided by Ben on 2026-12-29.

## 2. What was known and done before this commit
- Round 1's published results (\`../wp7/REPORT.md\`): the library held 0.72, no-outdated 0 and 3 of 200. The choices and the forecast
  below use those published figures. No method of round 2 was scored on round 1's forks.
- The code was tried on made-up pools (the tests) and, for its structure and speed only, on round 1's forks with 2-6 draws. That
  run printed no coverage, and the summary file it made was not opened. Known from it: every question is answered, Python gives the
  library's answers, rival 1 is caught by the new check, the library is not.
- Known answer: round 1's program, run here, gives fork 701 byte for byte.

## 3. Forks and draws
- **24 new forks, seeds 801-824**, by round 1's program and settings, unchanged (40 turns, two lives of 60, the merge, 60 turns after
  it), on the same WMTM code as round 1 (\`6bebed3\`), so that the retest is the only thing that differs. Both store variants (keep, empty).
- **200 draws per skill** (seeds: in-view 2026122981, no-outdated 2026122982, on-subject 2026122983, some-needed 2026122984), the same
  draws for all methods, variants and countings. Each splits the forks at random into 12 of evidence and 12 of outcome.
- From the evidence forks 200 cases each, without replacement: the past, copy a's tests, copy b's tests, the link to a, the link to b.
  New against round 1: the cases of the two links and of the retest are disjoint, so that no verdict can enter twice by accident.
- **Outcome**: all cases of the merged agents of the 12 other forks.

## 4. The retest
- **How many: 10 cases, the primary number.** Beside it 0 (round 1's design on new forks), 5, 20 and 50. 10 is the middle of the
  order's range. 50 is more than "a few"; it shows where the curve goes.
- **How drawn:** uniformly at random, without replacement, from the merged agents' cases after the merge in the 12 evidence forks,
  per store variant. Nested: the 5 are among the 10, and so on.
- **Which skills: all four, always.** So the rule cannot depend on an outcome.
- **Never an outcome:** \`no_outcome_retested\` stops the program if a judged case is an outcome case or comes from an outcome fork, in
  every draw and every resampling. When forks are resampled, all copies of a fork go to one side, which round 1 did not ensure.
- **How it enters the library: as a plain new record** \`((Implication (Being vM) S) (Counted k n)) (retest-N)\`, beside the crossed
  links; Rule 4 pools them. Why not Rule 5 (Retest):
  1. Rule 5 needs cases on which the versions differ. These say nothing by themselves about the rate, so the rival "retested cases
     alone" could not be given the same cases. A random record serves all rivals alike.
  2. Rule 5 costs two verdicts per case, and there are two old versions.
  3. Rule 5 corrects for what the merge changed, but takes the old rate as it was. In round 1 the copies' own rate also rose by about
     0.10 after their lives. A random record of the merged agent contains both effects.
  4. \`SelfPLN.Ask\` starts from the narrowest proof. On made-up pools a Rule 5 result from five changed cases per copy was wider than
     plain Crossing and was dropped. A plain record is always pooled in.
  What it costs: pooling goes by weight, and the crossed record is worth about 130 cases, so 10 retested ones move the answer little.

## 5. Methods
Each with the same 10 (0, 5, 20, 50) retested cases:
- **library**: the past under one identifier for both copies, each copy's tests, both links, the retest;
- **as if independent** (rival 1): the same, with the past under two identifiers;
- **one copy** (rival 2): copy a's record and link, and the retest;
- **retested alone** (rival 3): the retest only (not asked at 0).

Not deciding, at 10 cases, by conversation: **Rule 5** (up to 5 changed cases per copy, judged for both versions, instead of the plain
record) and **early retest** (the 10 cases come from the first 20 turns after the merge, as when an agent is tested before it is used).

**Counting.** Primary: by conversation (A.8), as in round 1. Plain counting at 0 and 10 cases.

## 6. The check and the pass lines
**The new check (Ben's restatement): no case is counted under two names in one answer.** A verdict is what one agent did on one case.
Each identifier stands for a set of verdicts (a link: those of both agents compared). For every answer, from the identifiers that the
library says it used, the program counts the verdicts that stand behind more than one. More than 0 is a violation.

At 10 retested cases, by conversation, for the library, in **each** store variant:
- **L1** intervals held (\`ledger.holds\`) in at least 85% of forecasts, on average over the four skills (6.6). Each skill is also
  judged against 85% and named if it is below, whatever the average.
- **L2** no violation of the check in any library answer (all numbers of cases, both countings).
- **L3** not by width: the library's mean width is at most 2/3 of that of the retested cases alone (the ratio Section 6.1 uses
  against a new record). Otherwise coverage says nothing in favour of the past.

**Round 2 passes if L1, L2 and L3 hold in both variants.** The check counts as shown to work only if it catches rival 1 in every answer.

**Against the library:** a rival that holds at least as often and is narrower (dominates). And, stated in the summary of the report
whatever else happens: if the retested cases alone hold at least as often as the library, then the past adds no coverage; if they
reach 85% and the library does not, then the past does harm, and in which skill.

**Cost and gain:** cases judged per forecast against the change in coverage, width and error from 0 cases.

**Intervals:** 200 resamplings of the 24 forks with replacement (the same forks for all four skills, so that the mean has an interval),
50 draws each, seed 2026122989, in Python after it has given the library's answer on every forecast it can (all but Rule 5).

## 7. Forecast
The library **fails L1**, because of no-outdated: a credence near 0.45 worth about 130 cases, pooled with 10 at about 0.65, moves to about
0.46-0.47, and the outcome is near 0.65. Expected share held at 10 cases: 0.73 (0.68-0.80) in both variants; no-outdated below 10%, the
other three skills at 88% or more. At 0: 0.72; 5: 0.72; 20: 0.74; 50: 0.78. L2 holds, and rival 1 is caught in every answer. L3 holds:
width 0.14 against 0.40 alone. The retested cases alone hold in about 0.90 (0.85-0.95), so I expect to report that the past
does harm in no-outdated. Rule 5: about 0.75. Early retest: as the library. Probability that round 2 passes: 5%.

## 8. What each output should look like, and what would show a silent failure
- Forks: 24 files; the merge of a copy with itself gives its journal in 24 of 24. Fewer: something in the agent does not repeat.
- Answers: one per question, 0 <= strength <= 1, 0 <= confidence < 1. The program stops on a missing answer, on an answer that leaves
  out evidence it was given (except Rule 5), on an unknown identifier, and if Python and the library differ.
- Check: 0 for the library, 200 shared verdicts for rival 1. 0 for rival 1 would mean that the check is blind.
- Outcomes: about 720 cases per variant and draw (in-view more).
- Library: sha256 \`a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c\`, checked before the run.

## 9. The run
One round, nothing tuned afterwards. From \`selfpln/harness\`:

    sh experiments/e6_retest.sh WMTM PETTA results/wp7r2
