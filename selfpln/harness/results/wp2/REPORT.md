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
