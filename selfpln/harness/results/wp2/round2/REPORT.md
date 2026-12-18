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
