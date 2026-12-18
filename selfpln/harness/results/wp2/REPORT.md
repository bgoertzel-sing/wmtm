# WP2: three more skills for Experiment 1, on synthetic conversations

Task t-2026-12-18-selfpln-wp2-skills (goal 2026-12-18-selfpln-wmtm). Supersedes: t-2026-12-18-selfpln-wp0-reproduce-v2
(`main` of wmtm has no `selfpln/` yet, so this branch starts from that task's branch, commit `2f114be`).
Library, harness, synthetic data and the design of Experiment 1 are Ben Goertzel's (document `self_epistemic_wmtm`,
Sections 6.1, A.2, A.7, A.8); the synthetic journals come from the WMTM team's generator
(`reports/t-2026-11-13-wmtm-spread-seed-default/tools/gen_journal.py`). This work adds three skill functions, probe pairs
for one of them, and a script that reads the results back.

## 1. What is asked, written down before any run (A.2 rule 5)

This section was committed before Experiment 1 was run for any skill, and before the reruns of e0 and e1; its commit is
named in the result. Nothing in it is changed afterwards. If something has to be changed after results are seen, a new
round with new seeds is run and reported beside the first (A.2 rule 10).

**Question.** In the pilot (Table 4, skill in-view) the intervals of Retest held 0.89 of the time on average and 0.83 for the
worst of 14 changes, at 0.12 wide against 0.26 for a new record. Does this hold for other skills?

**The skills.** Each is a function of a turn and the block shown on it (`harness/selfpln_wmtm/skills.py`), with one case
per turn, for turns 70 to 119 as in the pilot (the changed version has run for 40 turns or more).

| Skill | Holds on a turn when | Conversations |
|---|---|---|
| no-outdated | no note whose value a later note has corrected is in the block | 24 new ones, generator seeds 101 to 124, with probe pairs |
| on-subject | at least half of the notes in the block carry the generator's topic label of the message's subject; an empty block fails | the pilot's 24 (`runs/`, seeds 1 to 24), unchanged |
| some-needed (my choice) | at least one note that the generator marks useful for the subject is in the block; turns whose subject has no useful note (topic 3 has none) are no cases | the pilot's 24, unchanged |

*no-outdated.* The synthetic journals contain no corrections, so as they are this skill would always hold (useless by the
order's first "useless if"). `agent.conversation(repo, seed, probes=True)` therefore adds, for each of the ten topics, two
unlinked notes one right after the other in the journal: "the <topic keyword> review is on <date 1>." and the same with
<date 2>. The second corrects the first in the form that WMTM's own E-07 rule recognises (`wmtm/corrections.py`, same
subject and preposition, a date, the next note); `tests/test_harness.py` checks that with that rule exactly the ten first
notes are dropped. They are not counted as needed. The corrected notes are the first of each pair. These conversations are
collected with `collect.py --probes --first 101` (same procedure as the pilot otherwise), which also runs one more change,
**statement-corrections-on** (E-07 v1 on). That change is reported apart and is not part of the pass line, which is about
the 14 changes of the pilot.

*on-subject.* The topic of every note is read from the generator's labels, which `agent.conversation` makes again from the
seed (the generator is deterministic; the turns and needed notes come out identical to those in `runs/`).

*some-needed.* Chosen because it is what a user would notice (did the agent have anything useful to go on for this
message), it is counted per turn rather than per note, and it is not a function of the pilot's skill alone. Considered and
not taken: "the first note of the block is needed" (depends on the order, which Ben's notes advise against comparing).

What I had looked at before writing this: only the rates of the candidate skills for the unchanged agent v0, from turn 70 on,
on all 24 conversations (on-subject 0.56 of 1200 turns, some-needed 0.77 of 1081, first note needed 0.56 of 1200; in-view
0.18 of 10407 cases, as in the pilot), and, for no-outdated, its rate for v0 on the probe conversations: 0.39 (467 of 1200 turns; unchanged copies were identical to the original on 4320 of 4320 turns).
No outcome of a changed version and no forecast was looked at.

**How many draws.** Experiment 1 as Ben ran it (`e1_one_change.py`, unchanged procedure): for each change, 100 draws; in
each, 12 of the 24 conversations give the evidence (200 cases of v0, 200 cases run side by side, up to 20 changed cases
judged for both versions, 20 cases of the new version for the rival "new record") and the other 12 the outcome; forecasts go
into the ledger before any outcome is computed; counts are by conversation in that sense (evidence and outcome never share a
conversation). That is 1400 Retest forecasts per skill on the pilot's changes (1500 with statement-corrections-on for
no-outdated).

**Seeds** (new, chosen now, not tuned): draws for no-outdated 2026121801, on-subject 2026121802, some-needed 2026121803;
resampling 2026121811 with 200 replicates. The probe pairs use `random.Random(seed * 11 + 3)`.

**Pass line** (Section 6.1), per skill, on the ledger of the run, over the 14 changes of the pilot:
1. the intervals of Retest hold in at least 85% of forecasts on average over the changes;
2. they hold in at least 80% of forecasts (80 of 100) for every single change;
3. their mean width is at most two thirds of the mean width of the rival "new record" (20 verdicts, as in Table 4; Retest
   uses at most 20 changed cases, so the comparison is not easier than one with the same number of verdicts).

A skill passes if all three hold. "Held" is `ledger.holds`, as in the pilot.

**Intervals.** Conversations are resampled: 200 times, 24 conversations are drawn with replacement (one drawn twice counts as
two), the 100 draws per change are made again on them, and Retest and a new record are worked out with `truth.py` (the
Python copy of the library's functions, which the harness tests compare with the library; the script also checks that with
the run's seed it reproduces the ledger's forecasts). Reported: 5th to 95th percentile of each change's coverage, of the mean,
of the worst change and of the width ratio, and in how many replicates the pass line is met. The pass or fail above is
decided on the run itself, not on the replicates.

**What would count against the library.** A fail of any skill. A coverage below the line means that Retest's intervals
mislead about that skill; a width ratio above two thirds means that Retest does not save verdicts there. The worst change is
named but not explained unless it turns up again with new seeds (A.8). Not against the library: a skill that turns out to be
nearly trivial; this is reported instead. A skill is called nearly trivial if its rate for v0 is above 0.97 or below 0.03,
or if the changes touch fewer than 2% of its cases in the median.

**Also run** (acceptance A1): `test_harness.py`, and e0 and e1 again with Ben's arguments, compared with `harness/results`.

## 2. Result

*(Everything below was written after the runs. Section 1 is unchanged from commit `22694b8`.)*

**No skill passes.** For all three new skills the intervals of Retest hold less often than the 6.1 line asks: on average
0.78, 0.81 and 0.72 of the time, against 0.85, and the worst change goes down to 0.51, 0.68 and 0.55, against 0.80. The
width part of the line is met by all three: Retest's intervals are about half as wide as those of a new record with 20
verdicts (ratio 0.50, 0.50, 0.52; the line is 0.67). The pilot's skill, in-view, rerun and read back with the same script,
passes as Ben reported (0.89 on average, worst 0.83, ratio 0.47). Resampling conversations does not change the picture:
the pass line is met in 0 of 200 replicates for each new skill, and in 164 of 200 for in-view.

Per skill, on the 14 changes of the pilot, 100 draws per change, 1400 Retest forecasts per skill, all answered by the
library (`e1_resample_<skill>.txt`, part 2 and 4; intervals are 5th to 95th percentile over 200 replicates that
resample the 24 conversations):

| Skill | v0 rate | Retest held, mean over changes | worst change (held, of 100) | width Retest / new record | new record held | pass line met in replicates | Pass |
|---|---|---|---|---|---|---|---|
| no-outdated (probe conversations) | 467 of 1200 turns (0.39) | **0.779** [0.77, 0.84] | context-rank-off, 51 of 100 [worst of 14: 0.50, 0.67] | 0.50 [0.48, 0.52] | 0.86 | 0 of 200 | **FAIL** |
| on-subject | 669 of 1200 turns (0.56) | **0.806** [0.77, 0.85] | request-item-off, 68 of 100 [0.64, 0.77] | 0.50 [0.48, 0.52] | 0.87 | 0 of 200 | **FAIL** |
| some-needed | 835 of 1081 turns (0.77) | **0.717** [0.70, 0.79] | max-items-8, 55 of 100 [0.48, 0.66] | 0.52 [0.50, 0.55] | 0.84 | 0 of 200 | **FAIL** |
| in-view (pilot, rerun, for comparison) | 1877 of 10407 cases (0.18) | 0.894 [0.86, 0.90] | min-request-items-2, 83 of 100 [0.78, 0.85] | 0.47 [0.47, 0.49] | 0.89 | 164 of 200 | PASS |

The extra change for no-outdated, statement-corrections-on (E-07 v1 on; not part of the pass line): it makes the skill hold
on all 1200 turns (it touches 733 of them). Retest held in 69 of 100 forecasts [0.65, 0.78], a new record in 100 of 100;
here Retest's interval is twice as wide as a new record's (ratio 2.00). With it, the mean over 15 changes is 0.773.

### Per change

Retest and new record: forecasts whose 90% interval held, of 100; mean widths; mean number of changed cases judged for
Retest. Brackets: 90% interval of Retest's share from resampling conversations. "Touched": cases on which the changed
version differs from v0 (U1).

**no-outdated** (probe conversations, seeds 101 to 124; draw seed 2026121801)

| change | touched | Retest held | [resampled] | new record held | width R / NR | ratio | judged |
|---|---|---|---|---|---|---|---|
| spread-add-0 | 220 of 1200 | 67 of 100 | [0.55, 0.78] | 75 of 100 | 0.164 / 0.308 | 0.53 | 20.0 |
| spread-add-25 | 249 of 1200 | 81 of 100 | [0.77, 0.92] | 85 of 100 | 0.165 / 0.339 | 0.49 | 20.0 |
| spread-fallback-25 | 251 of 1200 | 81 of 100 | [0.78, 0.91] | 90 of 100 | 0.166 / 0.342 | 0.48 | 20.0 |
| spread-fallback-50 | 384 of 1200 | 91 of 100 | [0.86, 0.95] | 91 of 100 | 0.174 / 0.319 | 0.54 | 20.0 |
| spread-seeds-all | 439 of 1200 | 82 of 100 | [0.86, 0.95] | 93 of 100 | 0.172 / 0.298 | 0.58 | 20.0 |
| recall-budget-5 | 194 of 1200 | 78 of 100 | [0.79, 0.91] | 91 of 100 | 0.157 / 0.342 | 0.46 | 20.0 |
| recall-budget-20 | 139 of 1200 | 81 of 100 | [0.71, 0.90] | 85 of 100 | 0.140 / 0.329 | 0.43 | 18.7 |
| relevance-floor-0 | 241 of 1200 | 83 of 100 | [0.77, 0.91] | 92 of 100 | 0.163 / 0.343 | 0.47 | 20.0 |
| max-items-8 | 131 of 1200 | 74 of 100 | [0.63, 0.82] | 85 of 100 | 0.136 / 0.341 | 0.40 | 18.2 |
| min-request-items-2 | 75 of 1200 | 69 of 100 | [0.67, 0.86] | 90 of 100 | 0.126 / 0.331 | 0.38 | 12.2 |
| context-rank-off | 514 of 1200 | **51 of 100** | [0.51, 0.69] | 54 of 100 | 0.292 / 0.288 | 1.02 | 20.0 |
| bounded-stimulus-on | 109 of 1200 | 84 of 100 | [0.75, 0.90] | 88 of 100 | 0.135 / 0.331 | 0.41 | 16.9 |
| usefulness-signal-on | 173 of 1200 | 88 of 100 | [0.80, 0.93] | 92 of 100 | 0.153 / 0.328 | 0.47 | 19.8 |
| request-item-off | 26 of 1200 | 80 of 100 | [0.69, 0.88] | 88 of 100 | 0.119 / 0.331 | 0.36 | 4.6 |
| *statement-corrections-on* | 733 of 1200 | 69 of 100 | [0.65, 0.78] | 100 of 100 | 0.181 / 0.090 | 2.00 | 20.0 |

**on-subject** (pilot conversations, seeds 1 to 24; draw seed 2026121802)

| change | touched | Retest held | [resampled] | new record held | width R / NR | ratio | judged |
|---|---|---|---|---|---|---|---|
| spread-add-0 | 194 of 1200 | 90 of 100 | [0.82, 0.93] | 89 of 100 | 0.155 / 0.340 | 0.45 | 19.9 |
| spread-add-25 | 238 of 1200 | 77 of 100 | [0.73, 0.90] | 84 of 100 | 0.178 / 0.328 | 0.54 | 20.0 |
| spread-fallback-25 | 216 of 1200 | 91 of 100 | [0.72, 0.91] | 86 of 100 | 0.163 / 0.322 | 0.51 | 20.0 |
| spread-fallback-50 | 203 of 1200 | 87 of 100 | [0.77, 0.91] | 89 of 100 | 0.165 / 0.333 | 0.49 | 20.0 |
| spread-seeds-all | 488 of 1200 | 85 of 100 | [0.83, 0.94] | 88 of 100 | 0.187 / 0.246 | 0.76 | 20.0 |
| recall-budget-5 | 173 of 1200 | 74 of 100 | [0.68, 0.86] | 80 of 100 | 0.153 / 0.332 | 0.46 | 19.9 |
| recall-budget-20 | 129 of 1200 | 79 of 100 | [0.75, 0.91] | 82 of 100 | 0.140 / 0.341 | 0.41 | 18.6 |
| relevance-floor-0 | 214 of 1200 | 71 of 100 | [0.69, 0.87] | 90 of 100 | 0.165 / 0.330 | 0.50 | 20.0 |
| max-items-8 | 100 of 1200 | 83 of 100 | [0.68, 0.86] | 84 of 100 | 0.132 / 0.340 | 0.39 | 15.6 |
| min-request-items-2 | 120 of 1200 | 81 of 100 | [0.71, 0.87] | 88 of 100 | 0.138 / 0.339 | 0.41 | 18.3 |
| context-rank-off | 669 of 1200 | 75 of 100 | [0.66, 0.81] | 100 of 100 | 0.176 / 0.090 | 1.95 | 20.0 |
| bounded-stimulus-on | 133 of 1200 | 80 of 100 | [0.76, 0.90] | 88 of 100 | 0.141 / 0.341 | 0.41 | 18.5 |
| usefulness-signal-on | 230 of 1200 | 87 of 100 | [0.77, 0.91] | 83 of 100 | 0.166 / 0.323 | 0.51 | 20.0 |
| request-item-off | 36 of 1200 | **68 of 100** | [0.68, 0.86] | 87 of 100 | 0.121 / 0.339 | 0.36 | 5.9 |

**some-needed** (pilot conversations; draw seed 2026121803)

| change | touched | Retest held | [resampled] | new record held | width R / NR | ratio | judged |
|---|---|---|---|---|---|---|---|
| spread-add-0 | 138 of 1081 | 76 of 100 | [0.53, 0.71] | 80 of 100 | 0.134 / 0.276 | 0.49 | 19.4 |
| spread-add-25 | 224 of 1081 | 83 of 100 | [0.79, 0.91] | 85 of 100 | 0.172 / 0.283 | 0.61 | 20.0 |
| spread-fallback-25 | 194 of 1081 | 80 of 100 | [0.76, 0.91] | 92 of 100 | 0.159 / 0.297 | 0.54 | 20.0 |
| spread-fallback-50 | 204 of 1081 | 84 of 100 | [0.75, 0.89] | 84 of 100 | 0.161 / 0.302 | 0.53 | 20.0 |
| spread-seeds-all | 316 of 1081 | 86 of 100 | [0.80, 0.93] | 93 of 100 | 0.214 / 0.324 | 0.66 | 20.0 |
| recall-budget-5 | 139 of 1081 | 73 of 100 | [0.69, 0.85] | 87 of 100 | 0.131 / 0.273 | 0.48 | 19.2 |
| recall-budget-20 | 114 of 1081 | 62 of 100 | [0.59, 0.78] | 81 of 100 | 0.126 / 0.281 | 0.45 | 17.8 |
| relevance-floor-0 | 181 of 1081 | 76 of 100 | [0.69, 0.88] | 81 of 100 | 0.154 / 0.287 | 0.54 | 20.0 |
| max-items-8 | 159 of 1081 | **55 of 100** | [0.52, 0.77] | 84 of 100 | 0.139 / 0.320 | 0.43 | 19.8 |
| min-request-items-2 | 117 of 1081 | 67 of 100 | [0.55, 0.86] | 88 of 100 | 0.128 / 0.275 | 0.46 | 18.9 |
| context-rank-off | 391 of 1081 | 58 of 100 | [0.57, 0.75] | 71 of 100 | 0.241 / 0.336 | 0.72 | 20.0 |
| bounded-stimulus-on | 125 of 1081 | 74 of 100 | [0.62, 0.81] | 87 of 100 | 0.129 / 0.268 | 0.48 | 19.1 |
| usefulness-signal-on | 157 of 1081 | 67 of 100 | [0.65, 0.83] | 79 of 100 | 0.136 / 0.248 | 0.55 | 19.6 |
| request-item-off | 29 of 1081 | 63 of 100 | [0.49, 0.77] | 82 of 100 | 0.103 / 0.285 | 0.36 | 5.4 |

The worst changes are named and not explained (A.8): they differ from skill to skill and have not been run again with
new seeds. Two facts that can be read off the tables without explanation: (a) where a change fixes the skill completely
(context-rank-off makes on-subject fail on all 1200 turns; statement-corrections-on makes no-outdated hold on all 1200), a
new record of 20 verdicts is right every time and narrow, while Retest holds 75 and 69 of 100; (b) request-item-off touches
2 to 3% of the cases of every skill, so Retest has on average 4.6 to 5.9 changed cases to go on there.

### Are the skills useful tests? (U1)

None is nearly trivial by the rule of Section 1. Rates for v0: 0.39, 0.56, 0.77 (none above 0.97 or below 0.03). Share of
cases a change touches, median over the 14 changes: no-outdated 0.17, on-subject 0.17, some-needed 0.15 (in-view: 0.12);
smallest for request-item-off (0.02, 0.03, 0.03), largest for context-rank-off (0.43, 0.56, 0.36).

### A possible reason, not tested (hypothesis)

Experiment 1 enters the 200 old cases, the 200 side-by-side cases and the changed cases as `(Counted k n)` with `n` the
number of cases, although they come from 12 conversations, and the outcome is the rate in 12 other conversations. A.8 says
to count such cases by conversation. The between-conversation spread of the v0 rate (by the formula of A.8, from turn 70 on)
is 0.033 for in-view, 0.082 for no-outdated, 0.089 for on-subject and 0.131 for some-needed; 200 cases from 12
conversations are then worth about 178, 136, 130 and 76 independent cases. The order of the skills by this number is
nearly their order by coverage (0.89, 0.78, 0.81, 0.72), and a new record, which has the same problem, also holds less often
than 0.90 for the new skills (0.84 to 0.87). That suggests the shortfall comes from how the evidence is counted in the
experiment rather than from the Retest rule itself, but this was not tested here. Testing it means changing the experiment
(counts by conversation for evidence, and a held-out outcome that allows for the spread between conversations), which is a
new round with new seeds (A.2 rule 10), not a correction of this one.

## 3. Versions, data, machine

| Item | Value |
|---|---|
| This branch | `hive/t-2026-12-18-selfpln-wp2-skills` of bgoertzel-sing/wmtm, from `2f114be` (WP0) |
| WMTM | `main` at `8a6c45a09d307a6b055d0314d92ae4bb6329272b` (the WP0 checkout, clean before and after; `git status` empty), flags: harness defaults plus the change named, `WMTM_*` unset |
| PeTTa | trueagi-io/PeTTa `76ae601fadde375ee1198451c7502047e2634ef8`; PLN `ab458c96c8c5500175545cca4960216bf4bbe43c` |
| Library | `lib_selfpln.metta` v1.1, sha256 `a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c`, unchanged |
| Software | SWI-Prolog 9.3.36, Python 3.13.7, numpy 2.5.5, scipy 1.18.1 (the WP0 setup) |
| Machine | pop-os, Intel Core i7-1165G7, 15 GB, shared (load 2 to 13) |
| Conversations | on-subject, some-needed, in-view: `harness/runs` (Ben's, seeds 1-24). no-outdated: `harness/runs_probes` (seeds 101-124, collected here, 845 s on 5 processes; unchanged copies identical to the original on 4320 of 4320 turns) |
| Seeds | draws 2026121801 / 2026121802 / 2026121803, in-view rerun 20261217 (Ben's); resampling 2026121811 |
| Forecasts, verdicts, calls | per new skill 7000 questions to the library (7500 for no-outdated), all answered; 1400 Retest forecasts (1500), 100 per change; verdicts are synthetic labels, no person or model judged anything; no LLM call |
| Time | e1: 149 to 157 s per skill (4 in parallel); resampling 710 to 783 s per skill |

Left out: nothing that was run. The section 1 plan was followed as written; no second round was run.

## 4. Changes to the harness (A.2 rule 11: the library is not changed)

| File | Change | Why |
|---|---|---|
| `selfpln_wmtm/skills.py` (new) | `no_outdated`, `on_subject`, `some_needed` (and `in_view`), and `SKILLS`, which gives cases and the test per skill to Experiment 1 | the WP2 functions |
| `selfpln_wmtm/agent.py` | `conversation(repo, seed, probes=False)` also returns `topic_of` and `probes`; `add_probes`; `PROBE_CHANGES` (statement-corrections-on) | on-subject needs the topic of every note; no-outdated needs corrected notes, which the synthetic journals do not have. Without `probes` the conversation is as before |
| `experiments/collect.py` | `--probes` and `--first`; with `--probes` the pairs are stored as ids and the extra change is run | to collect the probe conversations. Without the options it runs as before: conversation 1 recollected after the change has the same content as `runs/conversation_001.json.gz` (see Section 6) |
| `experiments/e1_one_change.py` | `--skill`, `--seed`, `--wmtm`; cases and the skill test come from `SKILLS`; changes are those of the conversations | to run Experiment 1 for other skills with new seeds. With Ben's arguments the output is the same as `results/e1_one_change.txt` line for line |
| `experiments/e1_resample.py` (new) | reads a ledger back per change; checks that truth.py gives the library's forecasts (largest difference 5e-7 for all four ledgers); resamples conversations | the order asks for per-change numbers with denominators and conversation-resampled intervals |
| `tests/test_harness.py` | `skills` (must pass and must fail for each function) and `probes` (the pairs are corrections by E-07's own rule: exactly the ten corrected notes are dropped) | the WP2 tests |

## 5. What did not work, and limits

- Nothing was given up. The resampling recomputes Retest with `truth.py`, not the library (7000 library questions per
  replicate would take hours); the agreement with the library was checked on every forecast of the four ledgers.
- The probe pairs are planted: one per topic, both notes with the same time stamp, unlinked, about a made-up "review" date.
  WMTM on default flags has no way to know that the first is outdated, so no-outdated here measures whether such a note is
  shown, which is what the skill says, but real corrections are worded in many ways (see E-07's history).
- The width part compares with a new record of 20 verdicts, as in Table 4. Retest judges at most 20 changed cases, each for
  both versions; a stricter count of verdicts would not change the fail, which comes from coverage.
- Synthetic conversations only, one change at a time, 24 conversations per skill.

## 6. How to run it again

From `selfpln/harness`, with the WP0 setup (`REPRODUCE.md`), `WMTM` a clean checkout of wmtm `main` 8a6c45a, `PETTA`
PeTTa 76ae601:

    python3 tests/test_harness.py $WMTM $PETTA ../library/lib_selfpln.metta          # six lines "passed"
    python3 experiments/collect.py $WMTM --conversations 24 --first 101 --probes --jobs 5 --out runs_probes
    python3 experiments/e1_one_change.py runs_probes $PETTA ../library/lib_selfpln.metta 100 L1.jsonl --skill no-outdated --seed 2026121801
    python3 experiments/e1_one_change.py runs $PETTA ../library/lib_selfpln.metta 100 L2.jsonl --skill on-subject --seed 2026121802 --wmtm $WMTM
    python3 experiments/e1_one_change.py runs $PETTA ../library/lib_selfpln.metta 100 L3.jsonl --skill some-needed --seed 2026121803
    python3 experiments/e1_resample.py runs_probes L1.jsonl --skill no-outdated --seed 2026121801
    python3 experiments/e1_resample.py runs L2.jsonl --skill on-subject --seed 2026121802 --wmtm $WMTM
    python3 experiments/e1_resample.py runs L3.jsonl --skill some-needed --seed 2026121803
    # the pilot, as Ben ran it, and read back
    python3 experiments/e0_pilot.py runs; python3 experiments/e1_one_change.py runs $PETTA ../library/lib_selfpln.metta 100 L0.jsonl
    python3 experiments/e1_resample.py runs L0.jsonl --skill in-view --seed 20261217

Checks run here: `library/run_tests.py`: 112 passed, 0 failed; `tests/test_harness.py`: passed ledger, functions,
questions, copies, skills, probes; e0 and e1 with Ben's arguments: same as `results/e0_pilot.txt` (22 lines) and
`results/e1_one_change.txt` (10 lines) apart from Ben's "took" line; `collect.py $WMTM --conversations 1` after the change: same content as
`runs/conversation_001.json.gz` (75 s); `sha256sum -c SHA256SUMS` in `selfpln/`: 74 OK,
the 4 harness files listed above changed (as intended), the 4 files not imported in WP0 missing (as in WP0).
`SHA256SUMS` in this folder gives the hashes of the files here, of the probe conversations and of the changed code.

Files here: `e1_<skill>.txt` (the output of e1_one_change.py), `e1_<skill>_ledger.jsonl.gz` (its ledger, forecasts before
outcomes, hash-chained), `e1_resample_<skill>.txt` (per change, U1 numbers, resampling), `rerun_*` (the pilot rerun).

## 7. Next, and the description of the experiment

1. A second round that counts evidence by conversation (A.8) and allows for the spread between conversations in the
   outcome, with new seeds, for all four skills, to test the hypothesis in Section 2. If Retest then passes for the new
   skills, the pilot's pass was helped by in-view having many cases per conversation and little spread between them.
2. Run the worst changes again with new seeds before saying anything about them.
3. I think the description in 6.1 is right but incomplete in one point: "count by conversation" (A.2 rule 8, A.8) is not
   applied to the evidence in `e1_one_change.py`. For in-view this mattered little; for skills counted per turn it may
   be most of the gap.
