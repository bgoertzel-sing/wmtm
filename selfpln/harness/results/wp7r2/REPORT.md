# WP7 round 2 (Experiment 6): the merged agent is first tested on a few cases. Report

Task t-2026-12-29-selfpln-wp7-round2. What was asked, the pass lines and the forecast are in `PREREG.md`, committed before the first
run and not changed since. The library, the harness and the design of Experiment 6 are Ben Goertzel's (document
`self_epistemic_wmtm`, Sections 5, 6.6 and A.8); forks and merge are round 1's (`../wp7/`); the synthetic journals come from the
WMTM team's generator. The numbers are in `summary.txt`; those of section 5 and the resampled
differences in section 3 are in `checks/breakdown.txt`, written after the run.

## 1. Answer

**Round 2 fails.** With 10 retested cases per skill, the library's 90% intervals held in 574 of 800 forecasts (0.718) with copy a's
store kept and in 586 of 800 (0.733) with an empty store, against the line of 0.85. Without a retest they held in 577 and 584. A few
cases hardly change the answer.

- **The shortfall is no-outdated again**: 5 and 24 of 200. The other three skills are at 173 to 200 of 200.
- **The retested cases alone do better on coverage**: 736 and 735 of 800 (0.92), above the line. So over the four skills the past adds
  no coverage, and in no-outdated it does harm (5 and 24 of 200 with it, 185 and 184 without it). What the past gives is width:
  the library's intervals are a third as wide (0.139 and 0.147 against 0.429 and 0.432).
- **The shared past is counted once.** The new check finds no case under two names in any of the library's 11200 answers, and finds one in
  all 11200 of the rival that enters the past twice. So the check works.

## 2. Pass lines (10 retested cases, by conversation)

| Line | store kept | store empty | |
|---|---|---|---|
| L1 intervals held in at least 0.85, four skills | 574 of 800 = 0.718 | 586 of 800 = 0.733 | **fails** |
| in-view | 191 of 200 | 173 of 200 | meets |
| no-outdated | 5 of 200 | 24 of 200 | **below** |
| on-subject | 192 of 200 | 200 of 200 | meets |
| some-needed | 186 of 200 | 189 of 200 | meets |
| L2 no case under two names (all numbers of cases, both countings) | 0 of 5600 | 0 of 5600 | meets |
| L3 width at most 2/3 of the retested cases alone | 0.32 | 0.34 | meets |

Resampling the forks (200 times, 50 draws each; 5th / 50th / 95th percentile of the share held, mean of the four skills): library 0.59 /
0.67 / 0.74 (kept) and 0.62 / 0.72 / 0.80 (empty). It reached 0.85 in 0 and 1 of 200 resamplings.

| Library, by skill | in-view | no-outdated | on-subject | some-needed |
|---|---|---|---|---|
| kept | 0.76 / 0.88 / 0.98 | 0.00 / 0.04 / 0.20 | 0.66 / 0.90 / 1.00 | 0.68 / 0.88 / 0.98 |
| empty | 0.70 / 0.82 / 0.92 | 0.02 / 0.20 / 0.44 | 0.90 / 0.98 / 1.00 | 0.64 / 0.88 / 0.98 |

Three skills meet the line in the main draws, but their lower ends are below 0.85 in all but on-subject with an empty store: with 24
forks that they meet it is not certain. That no-outdated misses it is.

## 3. Against the rivals (10 retested cases each)

| | kept: held | width | error | empty: held | width | error |
|---|---|---|---|---|---|---|
| library | 574 of 800 | 0.139 | 0.075 | 586 of 800 | 0.147 | 0.067 |
| as if independent (rival 1) | 544 | 0.130 | 0.080 | 572 | 0.139 | 0.069 |
| one copy (rival 2) | 584 | 0.175 | 0.080 | 626 | 0.194 | 0.069 |
| retested alone (rival 3) | **736** | 0.429 | 0.100 | **735** | 0.432 | 0.099 |

Error: mean distance of the credence from the rate that came out. No rival dominates (holds at least as often and is narrower).

- **Rival 1**, which counts the past twice, is narrower and holds less often in both variants.
- **Rival 3** minus the library, share held, resampled: +0.15 / +0.24 / +0.32 (kept) and +0.10 / +0.20 / +0.30 (empty). The whole
  difference comes from no-outdated. In the other three skills together the library held in 569 and 562 of 600, rival 3 in 551 and 551,
  and the library's intervals were about a third as wide. **There the past is worth having; in no-outdated it is not.**
- Its intervals are wide: 0.35 to 0.48 per skill. That is honest at 10 cases, but says little.

## 4. What a retest costs and gains

A case costs one verdict per skill, so 10 cases are 40 verdicts for a merged agent on four skills. Library, against no retest:

| Retested per skill | kept: held of 800 | width | error | empty: held of 800 | width | error |
|---|---|---|---|---|---|---|
| 0 | 577 | 0.146 | 0.081 | 584 | 0.155 | 0.073 |
| 5 | 576 | 0.142 | 0.078 | 586 | 0.151 | 0.069 |
| **10** | **574** | 0.139 | 0.075 | **586** | 0.147 | 0.067 |
| 20 | 575 | 0.133 | 0.069 | 597 | 0.141 | 0.062 |
| 50 | 587 | 0.119 | 0.059 | 625 | 0.125 | 0.052 |

Ten cases make the interval about 5% narrower and the error about 8% smaller, and buy no coverage (-3 and +2 of 800). Even 50 leave the
library at 0.734 and 0.781. The retested cases alone hold in 0.90 to 0.93 at every number; at 50 their width is 0.215 and 0.218.

## 5. Why

Read after the run, not deciding. Merged agents avoided outdated notes in 0.67 (kept) and 0.64 (empty) of the outcome cases. The carried
record says 0.46, because the copies' own records do (0.41 before the fork, 0.49 and 0.51 in their lives). Ten retested cases say
0.64 and 0.61, about right, but the pool moves only to 0.48: pooling goes by weight, and the carried record weighs far more than ten cases.
The credence moves on to 0.50 and 0.49 at 20 cases, and to 0.53 and 0.52 at 50, while the interval gets narrower around a wrong centre.

So the retest sees the change and the pooling outvotes it. Rule 4 assumes that its items are about the same rate. Here they are not:
Crossing carries a copy's rate over and has no way to say that the merge made the agent better.

## 6. Not deciding

- **Rule 5 (Retest)**, up to 5 changed cases per copy, two verdicts each: held in 497 and 512 of 800, the lowest of all. It moves
  no-outdated further than the plain record (25 and 46 of 200) but loses on-subject (124 and 136 of 200): five cases per copy decide a lot.
- **Early retest** (cases from the first 20 turns after the merge): 569 and 592 of 800, like the library.
- **Plain counting**, 10 cases: library 546 and 543 of 800, retested alone 724 and 721. The same picture.

## 7. The forecast, checked

| Registered | Came out | |
|---|---|---|
| L1 fails because of no-outdated | so | right |
| library at 10: 0.73 (0.68-0.80) | 0.718, 0.733 | right |
| no-outdated below 10% | 2.5%, 12% | wrong for empty |
| the other three at 88% or more | 86.5% to 100% | wrong for in-view, empty (173 of 200) |
| library at 0, 5, 20, 50: 0.72, 0.72, 0.74, 0.78 | kept 0.721, 0.720, 0.719, 0.734; empty 0.730, 0.733, 0.746, 0.781 | near; kept gains less |
| L2 holds, rival 1 always caught | so | right |
| L3: 0.14 against 0.40 | 0.139, 0.147 against 0.429, 0.432 | right |
| retested alone about 0.90 (0.85-0.95) | 0.920, 0.919 | right |
| Rule 5 about 0.75 | 0.621, 0.640 | **wrong** |

I had also expected Rule 5's result often to be dropped for a narrower crossing; it was used in 1547 of 1600 answers.

## 8. What could come next (not tested; needs a decision and new seeds)

1. **Compare before pooling**: if the retest and the carried record disagree, widen or drop the carried record. The weak point: ten cases
   seldom show a change from 0.46 to 0.65 clearly, so this needs more cases or a rule that discounts the past by default.
2. **Skills that a merge can change** (here no-outdated) start from the retest alone; the others keep the past. Which skills those are has
   to be settled in advance, not from these outcomes.
3. **A discount on what crosses a merge**, set on other data.

## 9. Limits

Synthetic journals, no language model, one kind of merge, 24 forks. The 200 draws reuse the same forks, so the resampling intervals, not
the 200, say how sure the results are. Outcomes are the 60 turns after the merge; nothing is known about later.

## 10. The run

- WMTM code `6bebed3` (round 1's); PeTTa `76ae601`; library sha256 `a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c`,
  unchanged; SWI-Prolog 9.3.36, Python 3.10.22, numpy 2.2.6, scipy 1.15.3. Pre-registration `8b715b1`, 03:54:16Z; run 03:54:18Z to 04:43:24Z
  on 2026-12-29 (`logs/status`), one process at a time at nice 19. No model calls, $0.
- **One restart, before any new fork.** The first launch, from `b6035d3`, was stopped during the known-answer check because PREREG.md had
  stray backslashes and one inexact phrase. Both were corrected in `8b715b1`; no number, rule or pass line changed (`git diff b6035d3
  8b715b1`).
- Known answer: fork 701 of round 1 came out byte for byte. The merge of a copy with itself gave the same journal in 24 of 24 forks.
- Python gave the library's answer in every question but Rule 5's, which it does not work out (`logs/ask.txt`). The resampling uses Python.
- No retested case was an outcome case: `no_outcome_retested` stops the program in every draw and every resampling.
- Tests and a partial repeat: `checks/`. The library's 112 tests, `test_harness.py` (10 lines "passed"), `test_e6_retest.py` (6), `test_by_unit.py` and
  `test_wp3.py` pass. `test_real.py` was not run: it needs a frozen copy of the live agent, which this task may not touch. Made again
  and identical: fork 813, the ledger no-outdated plain (apart from its time stamps and hash chain), `summary.txt`. The rest was not repeated.
- The session that ran the experiment ended at its time limit during these checks; they were run again from the start, with the same
  Prolog and Python, on the finished results.

One command, from `selfpln/harness`, with an output folder that has no results yet:

    sh experiments/e6_retest.sh WMTM PETTA OUT
