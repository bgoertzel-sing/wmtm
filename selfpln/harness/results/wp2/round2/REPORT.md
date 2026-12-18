# WP2 round 2: Experiment 1 with evidence counted by conversation

Task t-2026-12-18-selfpln-wp2-round2 (goal 2026-12-18-selfpln-wmtm). Start: wmtm `main` at
`d36f3d4284020af91700d265b2d2a8fe4914833a` (merge of PR #103, WP2 round 1). Library, harness, synthetic data and the design of
Experiment 1 are Ben Goertzel's (document `self_epistemic_wmtm`, Sections 6.1, A.2, A.8); `by_conversation` is his function
from `experiments/e2_time.py`; the synthetic journals come from the WMTM team's generator. Round 1 is
`results/wp2/REPORT.md` (task t-2026-12-18-selfpln-wp2-skills).

## 1. What is asked, written down before any run of this round (A.2 rules 5 and 10)

This section is committed before Experiment 1 is run in this round for any skill, in either mode, and before the checks
that Ben's e0 and e1 still reproduce. Nothing in it is changed afterwards; anything learned later goes into later sections.

**Question.** In round 1 the intervals of Retest failed the 6.1 coverage line for no-outdated, on-subject and some-needed
(0.779, 0.806, 0.717 on average; worst change 0.51, 0.68, 0.55) and passed it for in-view (0.894, worst 0.83). Round 1's
hypothesis: `e1_one_change.py` enters every item of evidence as `(Counted k n)` with n the number of cases, although they
come from 12 conversations, and settles each forecast against k of m cases of the other 12, while A.8 says to count both by
conversation. Does counting by conversation bring the three skills to the 6.1 line, and what does it do to in-view and to
the widths?

**The mode** (`e1_one_change.py --by-conversation`, `selfpln_wmtm/counting.py`; default off). Every item of evidence of a
draw (200 cases of v0, 200 side-by-side cases, the up to 20 changed cases for each version, the 20 cases of the new record)
is entered as `(Counted p*n_eff n_eff)`, with n_eff = p(1-p) / (p(1-p)/n + tau^2/G) over the G conversations its cases come
from, tau^2 = variance of the conversation rates minus the mean of p(1-p)/n_j, 0 if negative: Ben's `by_conversation`,
unchanged, with no parameter of its own. Where all cases of an item come from one conversation tau cannot be estimated and
is taken as 0 (n_eff = n; this is also what `by_conversation` returns there). The outcome is counted the same way over the 12
held-out conversations and settled as round(p*n_eff) of round(n_eff) cases, as `e2_time.py` does with its outcomes (the
ledger's beta-binomial needs a whole number); the plain k of m is kept in the ledger line. Ben's `(Counted k n)` mode is
what runs without the flag. The library (`lib_selfpln.metta`) is not changed. The draws are the same in both modes for the
same seed (the mode uses no random numbers).

**Skills, changes, draws.** The same 4 skills as round 1: in-view (pilot conversations, `runs/`, seeds 1-24),
no-outdated (probe conversations, `runs_probes/`, seeds 101-124), on-subject and some-needed (`runs/`); the same cases
(turns 70 to 119) and the same changes: the 14 of the pilot, plus statement-corrections-on for no-outdated, shown apart and
not part of the pass line. 100 draws per change, 12 conversations of evidence and 12 of outcome per draw, as in round 1.

**Seeds** (new, chosen now, not tuned): draws in-view 2026121824, no-outdated 2026121821, on-subject 2026121822,
some-needed 2026121823; resampling 2026121831 with 200 replicates.

**Runs.**
1. Primary: `e1_one_change.py ... 100 LEDGER --skill S --seed SEED --by-conversation` for the 4 skills, read back with
   `e1_resample.py ... --by-conversation`.
2. Control, same seeds, flag off (Ben's counting): the same draws, so the difference between 1 and 2 is the counting alone
   and not the seeds (A.8: compare methods on the same forecasts).
3. Checks (acceptance A1): `tests/test_harness.py` (seven lines "passed"), `library/run_tests.py`, and e0 and e1 with Ben's
   arguments, flag off, compared with `harness/results/e0_pilot.txt` and `e1_one_change.txt` (apart from the "took" line).

**Pass line** (Section 6.1, unchanged from round 1), per skill and mode, on the ledger of the run, over the 14 changes of the
pilot: Retest's intervals hold in at least 85% of forecasts on average over the changes; in at least 80 of 100 for every
change; their mean width is at most two thirds of that of a new record with 20 verdicts. "Held" is `ledger.holds` against
the outcome as settled in that ledger (by conversation in run 1, plain in run 2). Width ratios are of the mean widths in the
same run, so in run 1 the new record is counted by conversation too.

**Also reported, not deciding:** in run 1, coverage against the plain outcome (part 2b of `e1_resample.py`), to separate
what counting the evidence does from what counting the outcome does; per skill the mean n_eff of each item; resampled 90%
intervals (5th to 95th percentile over 200 replicates of 24 conversations drawn with replacement) of each change's
coverage, the mean, the worst change and the width ratio, and how many replicates meet the line; the mean widths of Retest
and of a new record in both modes, so that coverage bought with width (or width with coverage) is visible.

**How the result will be read.**
- A skill that fails in run 2 and passes in run 1: its round-1 failure was the counting.
- A skill that fails in run 1: the failure remains with A.8's counting; then the failing changes are listed with what they
  have in common, from the numbers in the tables (share of cases touched, changed cases judged, v0 rate on touched cases,
  whether a new record fails there too). Explanations of a single worst change are not given (A.8), unless it is also the
  worst in round 1.
- If run 1 passes only through the outcome's counting (part 2b fails) or only by being wider, that is said.

**What would count against the library.** A fail of any skill in run 1: then Retest's intervals mislead about that skill even
with evidence and outcomes counted as the document prescribes; a width ratio above 2/3 in run 1 means Retest does not save
verdicts there. A pass in run 1 and a fail in run 2 counts against the experiment as Ben coded it (the counting), not against
the library.

**Budget.** 7000 library questions per skill and mode (7500 for no-outdated): 8 runs, about 58,000 questions; no LLM, no
live agent, synthetic conversations only; verdicts are synthetic labels.

## 2. Result

*(Everything below was written after the runs. Section 1 is unchanged from commit `98a7ad1`, which was made before the
first run of this round: commit time 1797560598, first output of the round 1797561026, Unix seconds.)*

**With evidence and outcomes counted by conversation, all four skills meet the 6.1 line.** On the 14 changes of the pilot,
Retest's intervals hold on average 0.915 (in-view), 0.929 (no-outdated), 0.907 (on-subject) and 0.919 (some-needed); the
worst change holds 87, 87, 80 and 83 times of 100; Retest's intervals are 0.48, 0.59, 0.59 and 0.66 as wide as those of a
new record with 20 verdicts (line: 0.67). The control run, the same draws with Ben's counting, fails for the three new
skills as round 1 did (0.813, 0.807, 0.748 on average; worst 67, 73, 63), so the difference between the runs is the
counting alone. Read as Section 1 says: **the round-1 failure of no-outdated, on-subject and some-needed was the counting.**

Three qualifications, each from the tables below:

1. **Coverage is bought with width.** Counting by conversation makes every item of evidence worth fewer cases, so Retest's
   intervals widen: mean width 0.162 to 0.212 (no-outdated), 0.155 to 0.200 (on-subject), 0.152 to 0.219 (some-needed),
   0.122 to 0.138 (in-view). A new record widens too, but less, so the width ratio rises from about 0.50 to 0.59, 0.59 and
   0.66. The width part of the line still holds, but for some-needed only just (0.66 against 0.67; resampled [0.58, 0.74]).
   This is not a free gain: the round-1 intervals were too narrow for evidence that comes from 12 conversations, and the
   wider ones are what A.8's count of that evidence gives.
2. **For two skills part of the pass comes from counting the outcome.** Settled against the plain outcome (k of m cases of
   the 12 other conversations, part 2b), the same by-conversation forecasts still pass for in-view and on-subject but not
   for no-outdated (worst context-rank-off 75) or some-needed (worst request-item-off 79); their means stay above 0.85
   (0.890, 0.883). So for those two, counting the evidence lifts the mean over the line, and counting the outcome as A.8
   prescribes is needed to lift the worst change over 0.80.
3. **For on-subject and some-needed the pass is narrow.** Resampling the 24 conversations, the line is met in 200 of 200
   replicates for in-view and 197 of 200 for no-outdated, but in 113 and 116 of 200 for on-subject and some-needed: the
   mean stays above 0.85 in every replicate, but the worst change sits near 0.80 (resampled [0.72, 0.85] and [0.81, 0.89]).

Also from the control run: **in-view fails with Ben's counting under the new seed** (bounded-stimulus-on 79 of 100; mean
0.866; met in 162 of 200 replicates, close to round 1's 164). Its pass in the pilot and in round 1 was near the line.

### The four skills, both rounds, against the 6.1 line

14 changes of the pilot, 100 draws per change, so 1400 Retest forecasts per skill and run, all answered by the library (0
without an answer in every ledger). Brackets: 5th to 95th percentile over 200 replicates that resample the 24
conversations (seed 2026121831). Round 1 is `results/wp2/REPORT.md` (seeds 2026121801-03, in-view 20261217); round 2 uses
seeds 2026121821-24 in both modes.

| Skill | run | Retest held, mean of 14 [resampled] | worst change, held of 100 [resampled worst] | width ratio [resampled] | mean width Retest / new record | met in replicates | Pass |
|---|---|---|---|---|---|---|---|
| in-view | round 1 (plain) | 0.894 [0.86, 0.90] | min-request-items-2 83 [0.78, 0.85] | 0.47 [0.47, 0.49] | 0.121 / 0.256 | 164 of 200 | PASS |
| in-view | round 2, plain (control) | 0.866 [0.86, 0.90] | bounded-stimulus-on 79 [0.77, 0.85] | 0.48 [0.46, 0.49] | 0.122 / 0.254 | 162 of 200 | FAIL |
| in-view | round 2, by conversation (primary) | 0.915 [0.91, 0.94] | bounded-stimulus-on 87 [0.84, 0.90] | 0.48 [0.46, 0.48] | 0.138 / 0.289 | 200 of 200 | PASS |
| no-outdated | round 1 (plain) | 0.779 [0.77, 0.84] | context-rank-off 51 [0.50, 0.67] | 0.50 [0.48, 0.52] | 0.162 / 0.326 | 0 of 200 | FAIL |
| no-outdated | round 2, plain (control) | 0.813 [0.76, 0.84] | context-rank-off 67 [0.48, 0.67] | 0.50 [0.48, 0.52] | 0.162 / 0.326 | 0 of 200 | FAIL |
| no-outdated | round 2, by conversation (primary) | 0.929 [0.91, 0.94] | min-request-items-2 87 [0.81, 0.90] | 0.59 [0.55, 0.62] | 0.212 / 0.360 | 197 of 200 | PASS |
| on-subject | round 1 (plain) | 0.806 [0.77, 0.85] | request-item-off 68 [0.64, 0.77] | 0.50 [0.48, 0.52] | 0.156 / 0.310 | 0 of 200 | FAIL |
| on-subject | round 2, plain (control) | 0.807 [0.77, 0.85] | min-request-items-2 73 [0.63, 0.77] | 0.50 [0.48, 0.52] | 0.155 / 0.313 | 1 of 200 | FAIL |
| on-subject | round 2, by conversation (primary) | 0.907 [0.90, 0.93] | context-rank-off 80 [0.72, 0.85] | 0.59 [0.55, 0.62] | 0.200 / 0.338 | 113 of 200 | PASS |
| some-needed | round 1 (plain) | 0.717 [0.70, 0.79] | max-items-8 55 [0.48, 0.66] | 0.52 [0.50, 0.55] | 0.152 / 0.290 | 0 of 200 | FAIL |
| some-needed | round 2, plain (control) | 0.748 [0.70, 0.80] | request-item-off 63 [0.46, 0.67] | 0.52 [0.49, 0.55] | 0.152 / 0.290 | 0 of 200 | FAIL |
| some-needed | round 2, by conversation (primary) | 0.919 [0.91, 0.94] | request-item-off 83 [0.81, 0.89] | 0.66 [0.58, 0.74] | 0.219 / 0.330 | 116 of 200 | PASS |

Part 2b (round 2, by conversation, outcome settled as plain k of m): in-view 0.905, worst bounded-stimulus-on 0.85, PASS; no-outdated 0.890, worst context-rank-off 0.75, FAIL; on-subject 0.886, worst context-rank-off 0.80, PASS; some-needed 0.883, worst request-item-off 0.79, FAIL.

### What the evidence is worth, counted by conversation (A.8)

Mean over the draws on the pilot's changes, run 1: independent cases the evidence is worth, of the cases entered (ratio).
"changed": the up to 20 changed cases judged for each version; "new record": its 20 verdicts; "outcome": the held-out
cases of 12 conversations.

| Skill | record | side | changed (new/old) | new record (tests) | outcome |
|---|---|---|---|---|---|
| in-view | 165.0 of 200.0 (0.83) | 162.0 of 200.0 (0.81) | 14.1 of 16.9 (0.83) | 16.6 of 20.0 (0.83) | 1401.9 of 5200.8 (0.27) |
| no-outdated | 129.6 of 200.0 (0.65) | 119.3 of 200.0 (0.60) | 13.3 of 18.1 (0.74) | 16.7 of 20.0 (0.83) | 313.1 of 600.0 (0.52) |
| on-subject | 123.3 of 200.0 (0.62) | 130.9 of 200.0 (0.65) | 14.2 of 18.4 (0.77) | 17.4 of 20.0 (0.87) | 312.7 of 600.0 (0.52) |
| some-needed | 84.9 of 200.0 (0.42) | 116.6 of 200.0 (0.58) | 13.1 of 18.6 (0.71) | 16.2 of 20.0 (0.81) | 160.5 of 540.6 (0.30) |

The order of the skills by what 200 cases of v0 are worth (in-view 165, no-outdated 130, on-subject 123, some-needed 85) is
the order of round 1's shortfall, as round 1 guessed from the spread of v0 rates.

### Per change

Retest: forecasts whose 90% interval held, of 100, in round 1, round 2 with Ben's counting, round 2 counted by
conversation (with its resampled interval) and the same forecasts against the plain outcome; new record held of 100
(round 2, by conversation); width ratio Retest / new record in round 2 (plain / by conversation); mean changed cases judged.
The italic change is not part of the pass line (Section 1).

**in-view**: Retest held of 100 (round 1 / round 2 plain / round 2 by conversation [resampled] / by conversation vs plain outcome); new record held (round 2 by conversation); width ratio (round 2 plain / by conversation); judged

| change | R1 | R2 plain | R2 by conv. | [resampled] | vs plain outcome | new record | ratio plain / by conv. | judged |
|---|---|---|---|---|---|---|---|---|
| spread-add-0 | 89 | 90 | 95 | [0.89, 0.97] | 94 | 90 | 0.46 / 0.45 | 17.4 |
| spread-add-25 | 89 | 82 | 88 | [0.88, 0.96] | 87 | 93 | 0.52 / 0.51 | 19.8 |
| spread-fallback-25 | 87 | 87 | 91 | [0.88, 0.97] | 90 | 92 | 0.48 / 0.49 | 19.7 |
| spread-fallback-50 | 92 | 87 | 93 | [0.89, 0.97] | 92 | 95 | 0.54 / 0.54 | 20.0 |
| spread-seeds-all | 91 | 97 | 98 | [0.90, 0.97] | 98 | 84 | 0.65 / 0.60 | 19.8 |
| recall-budget-5 | 89 | 90 | 91 | [0.87, 0.97] | 90 | 86 | 0.42 / 0.42 | 17.7 |
| recall-budget-20 | 88 | 83 | 88 | [0.88, 0.96] | 87 | 90 | 0.40 / 0.41 | 12.5 |
| relevance-floor-0 | 93 | 89 | 95 | [0.88, 0.97] | 95 | 92 | 0.50 / 0.49 | 19.9 |
| max-items-8 | 91 | 86 | 90 | [0.88, 0.97] | 89 | 95 | 0.43 / 0.43 | 14.5 |
| min-request-items-2 | 83 | 86 | 91 | [0.88, 0.96] | 89 | 90 | 0.47 / 0.47 | 16.6 |
| context-rank-off | 94 | 87 | 93 | [0.89, 0.98] | 92 | 92 | 0.78 / 0.75 | 20.0 |
| bounded-stimulus-on | 91 | 79 | 87 | [0.88, 0.97] | 85 | 93 | 0.41 / 0.42 | 14.4 |
| usefulness-signal-on | 89 | 87 | 92 | [0.87, 0.96] | 91 | 87 | 0.44 / 0.45 | 19.8 |
| request-item-off | 86 | 82 | 89 | [0.86, 0.96] | 88 | 91 | 0.35 / 0.38 | 3.6 |

**no-outdated**: Retest held of 100 (round 1 / round 2 plain / round 2 by conversation [resampled] / by conversation vs plain outcome); new record held (round 2 by conversation); width ratio (round 2 plain / by conversation); judged

| change | R1 | R2 plain | R2 by conv. | [resampled] | vs plain outcome | new record | ratio plain / by conv. | judged |
|---|---|---|---|---|---|---|---|---|
| spread-add-0 | 67 | 70 | 89 | [0.83, 0.93] | 77 | 93 | 0.52 / 0.62 | 20.0 |
| spread-add-25 | 81 | 80 | 91 | [0.89, 0.97] | 91 | 92 | 0.49 / 0.58 | 20.0 |
| spread-fallback-25 | 81 | 89 | 94 | [0.87, 0.97] | 94 | 87 | 0.49 / 0.60 | 20.0 |
| spread-fallback-50 | 91 | 91 | 99 | [0.92, 0.99] | 99 | 94 | 0.55 / 0.65 | 20.0 |
| spread-seeds-all | 82 | 91 | 96 | [0.92, 0.99] | 96 | 92 | 0.59 / 0.67 | 20.0 |
| recall-budget-5 | 78 | 88 | 96 | [0.88, 0.97] | 95 | 92 | 0.46 / 0.54 | 20.0 |
| recall-budget-20 | 81 | 73 | 89 | [0.88, 0.97] | 86 | 94 | 0.44 / 0.54 | 19.1 |
| relevance-floor-0 | 83 | 85 | 93 | [0.88, 0.97] | 92 | 93 | 0.47 / 0.57 | 20.0 |
| max-items-8 | 74 | 79 | 96 | [0.85, 0.95] | 89 | 82 | 0.41 / 0.54 | 18.7 |
| min-request-items-2 | 69 | 74 | 87 | [0.85, 0.94] | 80 | 94 | 0.38 / 0.45 | 12.2 |
| context-rank-off | 51 | 67 | 94 | [0.85, 0.95] | 75 | 98 | 1.01 / 1.00 | 20.0 |
| bounded-stimulus-on | 84 | 88 | 94 | [0.87, 0.96] | 92 | 89 | 0.40 / 0.48 | 16.8 |
| usefulness-signal-on | 88 | 82 | 91 | [0.89, 0.98] | 90 | 92 | 0.46 / 0.54 | 19.9 |
| request-item-off | 80 | 81 | 92 | [0.87, 0.96] | 90 | 84 | 0.36 / 0.45 | 4.3 |
| *statement-corrections-on* | 69 | 61 | 71 | [0.72, 0.87] | 71 | 100 | 2.01 / 2.44 | 20.0 |

**on-subject**: Retest held of 100 (round 1 / round 2 plain / round 2 by conversation [resampled] / by conversation vs plain outcome); new record held (round 2 by conversation); width ratio (round 2 plain / by conversation); judged

| change | R1 | R2 plain | R2 by conv. | [resampled] | vs plain outcome | new record | ratio plain / by conv. | judged |
|---|---|---|---|---|---|---|---|---|
| spread-add-0 | 90 | 87 | 92 | [0.90, 0.98] | 92 | 91 | 0.46 / 0.57 | 19.9 |
| spread-add-25 | 77 | 79 | 92 | [0.87, 0.97] | 88 | 91 | 0.54 / 0.62 | 20.0 |
| spread-fallback-25 | 91 | 89 | 97 | [0.88, 0.97] | 97 | 90 | 0.49 / 0.57 | 20.0 |
| spread-fallback-50 | 87 | 75 | 85 | [0.89, 0.97] | 82 | 91 | 0.49 / 0.56 | 20.0 |
| spread-seeds-all | 85 | 92 | 98 | [0.92, 0.98] | 97 | 91 | 0.70 / 0.77 | 20.0 |
| recall-budget-5 | 74 | 76 | 88 | [0.86, 0.96] | 84 | 90 | 0.45 / 0.54 | 19.8 |
| recall-budget-20 | 79 | 79 | 94 | [0.88, 0.97] | 91 | 91 | 0.41 / 0.52 | 18.7 |
| relevance-floor-0 | 71 | 84 | 96 | [0.86, 0.96] | 92 | 94 | 0.50 / 0.59 | 20.0 |
| max-items-8 | 83 | 82 | 92 | [0.86, 0.95] | 90 | 95 | 0.39 / 0.48 | 16.4 |
| min-request-items-2 | 81 | 73 | 89 | [0.86, 0.95] | 85 | 86 | 0.41 / 0.49 | 18.3 |
| context-rank-off | 75 | 78 | 80 | [0.72, 0.86] | 80 | 100 | 1.94 / 2.34 | 20.0 |
| bounded-stimulus-on | 80 | 77 | 88 | [0.89, 0.97] | 88 | 90 | 0.42 / 0.51 | 18.8 |
| usefulness-signal-on | 87 | 85 | 91 | [0.89, 0.97] | 90 | 87 | 0.51 / 0.62 | 20.0 |
| request-item-off | 68 | 74 | 88 | [0.84, 0.95] | 85 | 91 | 0.36 / 0.46 | 6.0 |

**some-needed**: Retest held of 100 (round 1 / round 2 plain / round 2 by conversation [resampled] / by conversation vs plain outcome); new record held (round 2 by conversation); width ratio (round 2 plain / by conversation); judged

| change | R1 | R2 plain | R2 by conv. | [resampled] | vs plain outcome | new record | ratio plain / by conv. | judged |
|---|---|---|---|---|---|---|---|---|
| spread-add-0 | 76 | 70 | 88 | [0.84, 0.95] | 83 | 90 | 0.49 / 0.61 | 19.5 |
| spread-add-25 | 83 | 85 | 93 | [0.91, 0.99] | 92 | 89 | 0.59 / 0.69 | 20.0 |
| spread-fallback-25 | 80 | 82 | 95 | [0.89, 0.98] | 95 | 96 | 0.54 / 0.65 | 20.0 |
| spread-fallback-50 | 84 | 83 | 96 | [0.90, 0.98] | 93 | 93 | 0.53 / 0.66 | 20.0 |
| spread-seeds-all | 86 | 86 | 96 | [0.91, 0.99] | 96 | 92 | 0.66 / 0.77 | 20.0 |
| recall-budget-5 | 73 | 79 | 95 | [0.89, 0.98] | 92 | 86 | 0.49 / 0.62 | 19.5 |
| recall-budget-20 | 62 | 71 | 92 | [0.86, 0.96] | 87 | 97 | 0.44 / 0.57 | 18.1 |
| relevance-floor-0 | 76 | 80 | 92 | [0.88, 0.97] | 90 | 93 | 0.54 / 0.69 | 20.0 |
| max-items-8 | 55 | 68 | 88 | [0.86, 0.96] | 82 | 86 | 0.44 / 0.61 | 19.7 |
| min-request-items-2 | 67 | 67 | 88 | [0.84, 0.97] | 80 | 88 | 0.47 / 0.60 | 18.6 |
| context-rank-off | 58 | 74 | 93 | [0.85, 0.95] | 89 | 90 | 0.72 / 0.90 | 20.0 |
| bounded-stimulus-on | 74 | 65 | 93 | [0.86, 0.97] | 89 | 91 | 0.49 / 0.66 | 19.0 |
| usefulness-signal-on | 67 | 74 | 95 | [0.87, 0.98] | 89 | 97 | 0.52 / 0.69 | 19.8 |
| request-item-off | 63 | 63 | 83 | [0.81, 0.93] | 79 | 93 | 0.37 / 0.52 | 5.8 |

### What the changes that still fall short have in common

Below 0.85 in run 1: on-subject context-rank-off (80) and, outside the pass line, no-outdated statement-corrections-on
(71). Both changes fix the skill completely: context-rank-off makes on-subject fail on all 1200 turns, statement-corrections-on
makes no-outdated hold on all 1200. There a new record of 20 verdicts is always right and narrow (width 0.09), and
Retest's interval is 2.3 to 2.4 times as wide as a new record's and still misses 20 to 29 times in 100. Round 1 noted the
same about the same two changes (75 and 69 of 100). Apart from these, the lowest are changes that touch 2 to 10% of the
cases, where Retest has few changed cases to judge (request-item-off: 4 to 6 on average). No further explanation is
offered (A.8): these are single changes, not run again with new seeds.

### Check 3: truth.py against the library (by-conversation runs)

`e1_resample.py` part 3 recomputes every forecast with `truth.py`. In the plain runs and in run 1 for no-outdated and
on-subject the largest difference is 5e-7; in run 1 for in-view it is 1e-2 and for some-needed 3e-1. These come from a
handful of draws (in-view 4 of 1400, some-needed 2 of 1400) in which the changed cases are worth very few independent cases
(n_eff 0.69 to 2.5) or there are none. Then the library's `Best` takes the narrowest proof, which is Crossing's, and
Retest's answer equals Crossing's to 1e-6; `truth.py`'s retest does not make that choice. Every other Retest answer equals
`truth.py`'s to 5e-7 (checked with scratch scripts, not part of the branch). The pass lines in part 2 are computed from the
library's answers; the resampled intervals use `truth.py`, so they differ from the library on those few draws.

## 3. Versions, data, machine

| Item | Value |
|---|---|
| This branch | `hive/t-2026-12-18-selfpln-wp2-round2` of bgoertzel-sing/wmtm, from `main` `d36f3d4` (merge of PR #103) |
| WMTM | `main` at `8a6c45a09d307a6b055d0314d92ae4bb6329272b` (the WP0 checkout), harness defaults plus the change named, `WMTM_*` unset |
| PeTTa | trueagi-io/PeTTa `76ae601fadde375ee1198451c7502047e2634ef8`; PLN `ab458c96c8c5500175545cca4960216bf4bbe43c` |
| Library | `lib_selfpln.metta` v1.1, sha256 `a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c`, unchanged (`git diff d36f3d4 -- selfpln/library` empty) |
| Software | SWI-Prolog 9.3.36, Python 3.13.7, numpy 2.5.5, scipy 1.18.1 (the WP0 setup) |
| Machine | pop-os, Intel Core i7-1165G7, 15 GB, shared |
| Conversations | `harness/runs` (Ben's, seeds 1-24) for in-view, on-subject, some-needed; `harness/runs_probes` (round 1, seeds 101-124) for no-outdated |
| Seeds | draws in-view 2026121824, no-outdated 2026121821, on-subject 2026121822, some-needed 2026121823 (both modes); resampling 2026121831, 200 replicates |
| Questions | 7000 per skill and mode (7500 for no-outdated), 58,000 in all, all answered; no LLM, no live agent; verdicts are synthetic labels |
| Time | e1 159 to 189 s per skill and mode (4 in parallel); resampling 1164 to 1572 s each (8 in parallel) |

Left out: nothing that was planned. A first launch at 19:23 was stopped by its tool session before the library answered
(no ledger written) and was started again unchanged.

## 4. Changes to the harness (the library is not changed)

| File | Change |
|---|---|
| `selfpln_wmtm/counting.py` (new) | `by_conversation` (Ben's, copied unchanged from `e2_time.py`), `counted`, `outcome`; no parameter of its own |
| `experiments/e1_one_change.py` | `--by-conversation` (default off): evidence and outcome counted as above; prints the n_eff block |
| `selfpln_wmtm/ledger.py` | `settle` takes further fields for the outcome line (the plain cases when k of n are counted by conversation); `settled` returns them as `outcome_*`; without them the line is as before |
| `experiments/e1_resample.py` | `--by-conversation`, `--boot-seed`, `--reps`; part 2b (same forecasts against the plain outcome) and part 5 (n_eff) |
| `tests/test_harness.py` | `by_conversation`: the copy agrees with `e2_time.py` on 200 random cases; flag off gives plain k of n; a rate equal in every conversation keeps n; clustered cases follow A.8's formula; one conversation gives n_eff = n; the outcome is rounded; the library takes counts that are not whole numbers |

All were committed in `98a7ad1` with the pre-registration, before any run.

## 5. Limits

- Synthetic conversations only, one change at a time, 24 conversations per skill, 12 of evidence and 12 of outcome per draw.
- The outcome's n_eff is rounded to a whole number for the ledger's beta-binomial (as `e2_time.py` does).
- The pass for on-subject and some-needed is met in only 113 and 116 of 200 resampled replicates; with other conversations
  it could fail on the worst change. The width ratio of some-needed is at the line.
- The worst changes have not been run again with new seeds.

## 6. How to run it again

From `selfpln/harness`, with the WP0 setup (`REPRODUCE.md`), `WMTM` a clean checkout of wmtm `main` 8a6c45a, `PETTA`
PeTTa 76ae601, `LIB=../library/lib_selfpln.metta`, `O=results/wp2/round2`:

    python3 tests/test_harness.py $WMTM $PETTA $LIB                       # seven lines "passed"
    python3 ../library/run_tests.py $PETTA                                # 112 passed, 0 failed
    python3 experiments/e0_pilot.py runs                                  # = results/e0_pilot.txt
    python3 experiments/e1_one_change.py runs $PETTA $LIB 100 L.jsonl     # = results/e1_one_change.txt apart from "took"
    # per skill S, seed SEED, conversations R (runs_probes for no-outdated; add --wmtm $WMTM for on-subject), F = --by-conversation or nothing:
    python3 experiments/e1_one_change.py R $PETTA $LIB 100 $O/e1_S_MODE_ledger.jsonl --skill S --seed SEED F
    python3 experiments/e1_resample.py R $O/e1_S_MODE_ledger.jsonl --skill S --seed SEED --boot-seed 2026121831 --reps 200 F

The ledgers are stored gzipped (`gunzip -k` before reading them back).

Checks run for this report: `tests/test_harness.py`: passed ledger, functions, questions, copies, skills, probes,
by_conversation (exit 0); `library/run_tests.py`: 112 passed, 0 failed; e0 and e1 with Ben's arguments, flag off:
`rerun_e0_pilot.txt` and `rerun_e1_one_change.txt` the same as `results/e0_pilot.txt` and `results/e1_one_change.txt`
apart from the "took" line (`diff` empty). `SHA256SUMS` in this folder gives the hashes of the files here.

Files here: `e1_<skill>_<mode>.txt` (output of e1_one_change.py), `e1_<skill>_<mode>_ledger.jsonl.gz`, `e1_resample_<skill>_<mode>.txt`
(per change, part 2b, check against truth.py, resampling, n_eff), `rerun_*` (Ben's e0 and e1, flag off), `logs/` (timings).

## 7. Next

1. Count by conversation by default in Experiment 1 (and later experiments), since A.8 asks for it and Ben's counting
   fails for three of four skills and narrowly for in-view under a new seed. That is a decision for Ben.
2. Run the near-line cases again with new seeds before any claim about them: on-subject context-rank-off, the worst changes of
   some-needed, and statement-corrections-on.
3. Changes that make a skill hold or fail everywhere are where Retest is weakest against a new record; Experiment 1 could
   report them apart.
