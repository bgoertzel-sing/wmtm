# WP7: two lives (Experiment 6, fork and merge)

Task t-2026-12-18-selfpln-wp7-two-lives (goal 2026-12-18-selfpln-wmtm). Start: wmtm `main` at
`6bebed399d3c2053ee3e049b9dc8a51683703681` (merge of PR #105, WP4; it contains WP2 round 2's counting by conversation). The
library, the harness, the synthetic data and the design of Experiment 6 are Ben Goertzel's (document `self_epistemic_wmtm`,
Sections 6.6, A.2, A.7 WP7, A.8); `by_conversation` is his function from `experiments/e2_time.py`; the synthetic journals
come from the WMTM team's generator (`reports/t-2026-11-13-wmtm-spread-seed-default/tools/gen_journal.py`). New here:
`merge` (`selfpln_wmtm/agent.py`), `selfpln_wmtm/lives.py`, `experiments/e6_two_lives.py`, the test `merging` in
`tests/test_harness.py`. `library/lib_selfpln.metta` is not changed (A.2 rule 11).

## 1. What is asked, written down before any run (A.2 rules 5 and 10)

This section is committed before any fork of the experiment's seeds is run and before any question about them is put to
the library. Nothing in it is changed afterwards; whatever is learned later goes into later sections. Before this commit the
code was tried only on four smoke forks with seeds 901-904 (scratch folder, not reported, not reused), to see that it runs:
that the pools have cases, that the ledger is written, and that Python reproduces the library's answers (24 of 24 there).

**Question (6.6).** The agent is forked; the two copies live through different conversations and learn different things;
they are merged. What does the merged agent know about itself, before it has been tested at all? Does the library count what
both copies inherited only once?

**merge(a, b)** (`agent.merge`, `agent.merge_journals`). The journal of the merged agent is the union of the two journals in
order of time, each note once: a's notes keep their order, each note that only b has is put in by its `ClusterOpenedAt`
(after a's notes of the same time), and a note with the same id and text in both is kept once. Two different notes under one
id are both kept, b's under WMTM's next id (`<id>-2`): WMTM makes the ids of the notes it writes itself from the time, so two
copies writing at the same moment can give one id to different notes. The merged agent starts with the state (store,
utilities, cycle) and flags of a (variant **keep**) or with an empty store and the common flags (variant **empty**). Test
(`tests/test_harness.py`, `merging`, WP7's done-criterion): two unchanged copies merge into an agent identical to them (the
same journal byte for byte, the same state file, the same blocks on each of 15 later turns, with either store kept); notes
written by both are united in order of time, each once; and the experiment repeats the identity check for every fork (10 turns).

**WMTM's own notes.** On the default flags WMTM writes notes of its own into the journal (write-back of items of high
utility, `journal.append`), with ids and times from `datetime.now()`, which the harness did not set. For this experiment
(only; Ben's `collect.py` is untouched) `lives.simulated_journal_clock()` gives them the harness's clock, so that the runs
repeat and the merge can order them. They are counted as notes of no topic (they are not labelled by the generator).

**Forks.** 24 forks, one per synthetic conversation, seeds 701-724 (`agent.conversation(..., probes=True)`, so that
no-outdated has cases). Per fork:
- before the fork: the agent lives turns 0-39 of the conversation's own script (40 turns, all ten topics);
- the subject split: the ten topics are split into two halves of five at random per fork (`random.Random(seed*101+7)`);
- two lives of 60 turns each (6.6), turns 40-99: copy a is asked only about its half, copy b only about the other, with
  messages made as `agent.conversation` makes them (a topic, its Q2 or Q1, 0-2 follow-ups); after every 5th turn each copy
  writes a note of its own about that turn's topic (`lives.Writer`: the topic's keyword and five of the journal's filler
  words, linked by EvidenceFor to one of the topic's needed notes, opened at the time of the turn), 12 per copy; these
  count as needed for their topic, for the agent that has them;
- the merge, in both variants; then 60 turns (100-159) about all ten topics: the merged agent lives them (the outcome), and
  side by side on the same messages a copy of a and a copy of b as they were at the merge (for the links).

**Skills.** The four of WP2 (`selfpln_wmtm/skills.py`): in-view (a case per turn and needed note), no-outdated, on-subject,
some-needed (a case per turn). Each agent is judged with what it knows: needed notes and topics are the generator's plus the
notes that the agent itself wrote (the merged agent: both copies'). Links are measured on the merged agent's cases: a case
agrees if the skill held for both or for neither.

**Draws.** 200 per skill. In each, the 24 forks are split at random into 12 of evidence and 12 of outcome (A.2 rule 6).
From the evidence forks, without replacement, 200 cases (or all, if fewer) of each item: the record before the fork
(`past`), copy a's tests during its life (`lifea`), copy b's (`lifeb`), and per variant the side-by-side cases for the
links of the merged agent to a and to b. The outcome is the skill of the merged agents of the 12 other forks, all their
cases. Seeds of the draws: in-view 2026121871, no-outdated 2026121872, on-subject 2026121873, some-needed 2026121874.
The same draws serve both store variants, all three methods and both countings (the counting uses no random numbers).

**Beliefs** (`e6_two_lives.kb`), and the question `(Implication (Being vM) SKILL)` to the library for each:
- **library**: the record before the fork, entered as what each copy inherited, under one identifier `past-N` for both
  (`(Implication (Being vA) S)` and `(Implication (Being vB) S)`, the same counts, the same identifier); the tests of a
  (`lifea-N`) and of b (`lifeb-N`); the links `(Implication (Being vM) (As vA S))` (`linkma-N`) and to vB (`linkmb-N`).
  Rule 4 (pooling; `SelfPLN.Ask` uses no item of evidence twice) is what has to see to it that the shared past counts once.
- **as if independent** (rival 1): the same, but the record before the fork under `pasta-N` for vA and `pastb-N` for vB.
- **one copy** (rival 2): only the record of the copy whose store was kept (a): `past-N`, `lifea-N` for vA, and the
  link to vA. In the variant empty no store was kept; the rival keeps a's record there too.
The shared past is entered under one identifier everywhere except in rival 1, where two identifiers are the rival itself.

**Counting.** Primary: by conversation (A.8; `counting.counted` / `outcome`, as WP2 round 2 decided), each item and the
outcome counted over the forks it comes from. Beside it: plain counting (k of n). Both on the same draws.

**The check of 6.6** ("no belief claims more evidence than there were distinct cases"), per forecast: the evidence that the
answer claims, its weight c/(1-c), against the number of distinct cases of the skill behind the items it cites (past, lifea,
lifeb; the inherited past counts once however many identifiers carry it; link cases are not cases of the skill and do not
count). A violation is a weight above that number. Also reported, not deciding: the weight against what the distinct items
are worth as entered (n_eff by conversation), and how many answers cite the same cases under two identifiers.

**Pass line (6.6),** for the library, in by-conversation counting: in each store variant, the merged agent's 90% intervals
hold in at least 85% of the forecasts, on average over the four skills ("held" is `ledger.holds` against the outcome as
settled; a "cannot say" counts as not held); and no forecast of the library, in either variant or counting, claims more
evidence than there were distinct cases (0 violations). The experiment passes if both variants pass.

**What counts against the library:** missing the pass line in either variant; any violation; or a rival whose intervals,
averaged over the skills in by-conversation counting, hold at least as often as the library's and are narrower, in a variant.

**Also reported, not deciding:** plain counting; each skill apart, with denominators (held in k of 200); the worst skill;
intervals from resampling forks (`resample`: 200 replicates of the 24 forks drawn with replacement, 50 draws each, seed
2026121879, the three methods worked out in Python after checking that Python gives what the library gave on every forecast
of the ledger); the rates of the skill per item; how often the copies' notes and WMTM's own notes came into the merged
journal, and how many ids clashed.

**Checks (acceptance A1).** `tests/test_harness.py` (eight lines "passed"), `library/run_tests.py` (112 passed), and Ben's
e0 and e1 with his arguments, compared with `harness/results/e0_pilot.txt` and `e1_one_change.txt` apart from the "took" line.

**Runs.**

    python3 experiments/e6_two_lives.py run $WMTM --forks 24 --first 701 --jobs 2 --out results/wp7/lives
    python3 experiments/e6_two_lives.py ask results/wp7/lives $PETTA ../library/lib_selfpln.metta 200 results/wp7/e6_SKILL_MODE_ledger.jsonl --skill SKILL --seed SEED [--by-conversation]
    python3 experiments/e6_two_lives.py resample results/wp7/lives LEDGER --skill SKILL --seed SEED [--by-conversation] --reps 200 --draws 50 --boot-seed 2026121879

## 2. Versions, seeds, machine

Section 1 was committed in `6375356dd03a7c91c6e7353612596e1f2a243bce` at 2026-12-18T13:58:14Z; the first run of the
experiment began at 13:58:24Z (`logs/status`). No line of section 1 was changed afterwards.

| Item | Value |
|---|---|
| WMTM | `bgoertzel-sing/wmtm` main at `6bebed399d3c2053ee3e049b9dc8a51683703681`, a separate clean detached worktree (`git status` empty after all runs); flags: harness defaults, `WMTM_*` variables unset |
| Harness | this branch: Ben's harness plus `merge`, `lives.py`, `e6_two_lives.py`, `e6_summary.py` and the test `merging` |
| Library | `lib_selfpln.metta` v1.1, sha256 `a67060efd71f7b1b633b591aa74e63c233e2e017ed69b45583117a3c6f38e55c`, unchanged |
| PeTTa / PLN | trueagi-io/PeTTa `76ae601fadde375ee1198451c7502047e2634ef8`; PLN `ab458c96c8c5500175545cca4960216bf4bbe43c` (origin `https://github.com/trueagi-io/PLN.git`) |
| Prolog, Python | SWI-Prolog 9.3.36; Python 3.13.7, numpy 2.5.5, scipy 1.18.1 |
| Seeds | forks 701-724; draws in-view 2026121871, no-outdated 2026121872, on-subject 2026121873, some-needed 2026121874; resampling 2026121879 |
| Machine, time | Intel i7-1165G7, 15 GB, shared with other work (load 9-12). Forks 336 s (2 processes); each `ask` about 60 s; each `resample` 1-3 min; all done at 14:20:31Z |

## 3. What was run

24 forks, each: 40 turns before the fork, two lives of 60, and per store variant 60 turns of the merged agent with a copy of
each copy beside it (540 agent turns per fork with the identity check). 8 ledgers (4 skills x 2 countings), each 200 draws x
2 variants x 3 methods = 1200 forecasts; 9600 forecasts and library questions in all, every one answered (no "cannot say").
Verdicts by a person or a judge: 0. Language model and parser calls: 0. Nothing was left out.

What came into the merged journals (`e6_summary.txt`, mean per fork): 409.4 notes at the start; 438.7 and 438.2 in the
copies' journals at the merge, 413.1 of them the same in both; 463.8 in the merged journal. Each copy wrote 12 notes (the
harness's); WMTM itself wrote 17.3 (copy a) and 16.8 (copy b) by write-back. 122 times in 23 forks the two copies' write-back
gave one id to two different notes (the same turn of the clock); both were kept. The identity check held in every fork: the
merge of copy a with an unchanged copy of itself had a's journal (24 of 24) and showed what a showed on all 10 turns (24 of 24).

Counted by conversation, the 200 sampled cases of an item were worth 87 to 191 independent ones on average (no-outdated's
links least, on-subject's record most), and the outcome (all cases of 12 forks) 311 of 720 (no-outdated) to 3305 of 7708
(in-view) cases.

## 4. Results

Held: of 200 forecasts per skill, how many 90% intervals contained the merged agents' rate in the 12 other forks
(`ledger.holds`, against the outcome counted as in that run). Width: mean width of the interval. Over: forecasts whose
claimed weight c/(1-c) exceeds the distinct cases of the skill behind the items they cite. Twice: forecasts that cite the same
cases under two identifiers. Max w/D: the largest ratio of claimed weight to distinct cases.

```
== counting: by conversation (A.8), primary
   variant method                   in-view   no-outdated    on-subject   some-needed   mean  worst  width      said      over     twice  max w/D
   keep    library               185 of 200      0 of 200    197 of 200    194 of 200  0.720  0.000  0.142  800/ 800    0/ 800    0/ 800    0.456
   keep    as if independent     184 of 200      0 of 200    184 of 200    193 of 200  0.701  0.000  0.133  800/ 800    0/ 800  800/ 800    0.556
   keep    one copy              197 of 200      2 of 200    192 of 200    200 of 200  0.739  0.010  0.178  800/ 800    0/ 800    0/ 800    0.487
   empty   library               179 of 200      3 of 200    200 of 200    195 of 200  0.721  0.015  0.153  800/ 800    0/ 800    0/ 800    0.379
   empty   as if independent     182 of 200      2 of 200    200 of 200    193 of 200  0.721  0.010  0.143  800/ 800    0/ 800  800/ 800    0.421
   empty   one copy              198 of 200      8 of 200    200 of 200    198 of 200  0.755  0.040  0.201  800/ 800    0/ 800    0/ 800    0.352

== counting: plain (k of n)
   variant method                   in-view   no-outdated    on-subject   some-needed   mean  worst  width      said      over     twice  max w/D
   keep    library               175 of 200      0 of 200    199 of 200    186 of 200  0.700  0.000  0.132  800/ 800    0/ 800    0/ 800    0.493
   keep    as if independent     180 of 200      0 of 200    186 of 200    190 of 200  0.695  0.000  0.126  800/ 800    0/ 800  800/ 800    0.596
   keep    one copy              196 of 200      2 of 200    192 of 200    194 of 200  0.730  0.010  0.168  800/ 800    0/ 800    0/ 800    0.565
   empty   library               173 of 200      3 of 200    200 of 200    185 of 200  0.701  0.015  0.144  800/ 800    0/ 800    0/ 800    0.432
   empty   as if independent     176 of 200      1 of 200    200 of 200    188 of 200  0.706  0.005  0.137  800/ 800    0/ 800  800/ 800    0.464
   empty   one copy              197 of 200      4 of 200    200 of 200    195 of 200  0.745  0.020  0.192  800/ 800    0/ 800    0/ 800    0.362
```

Intervals from resampling forks (200 replicates of the 24 drawn with replacement, 50 draws each; 5th, 50th and 95th
percentile of the share held; `e6_resample_*.txt`). In every one of the eight ledgers Python reproduced all 1200 of the
library's answers, so the replicates use the library's arithmetic. By conversation:

| skill | variant | library | as if independent | one copy |
|---|---|---|---|---|
| in-view | keep | 0.84 / 0.92 / 0.98 | 0.86 / 0.94 / 1.00 | 0.96 / 1.00 / 1.00 |
| in-view | empty | 0.80 / 0.90 / 0.98 | 0.82 / 0.92 / 0.98 | 0.96 / 1.00 / 1.00 |
| no-outdated | keep | 0.00 / 0.00 / 0.02 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.04 |
| no-outdated | empty | 0.00 / 0.00 / 0.14 | 0.00 / 0.00 / 0.06 | 0.00 / 0.04 / 0.24 |
| on-subject | keep | 0.86 / 0.98 / 1.00 | 0.70 / 0.94 / 1.00 | 0.86 / 0.98 / 1.00 |
| on-subject | empty | 0.96 / 1.00 / 1.00 | 0.94 / 1.00 / 1.00 | 0.98 / 1.00 / 1.00 |
| some-needed | keep | 0.82 / 0.98 / 1.00 | 0.78 / 0.96 / 1.00 | 0.84 / 1.00 / 1.00 |
| some-needed | empty | 0.78 / 0.96 / 1.00 | 0.78 / 0.96 / 1.00 | 0.88 / 1.00 / 1.00 |

Plain counting gives the same picture with lower shares (`e6_resample_*_plain.txt`); for no-outdated no replicate of any
method reaches 0.85 in either counting.

What the skills did, read after the run and not deciding (`e6_summary.py`, all 24 forks, plain):

```
== the skill, share of cases on which it held, all forks (not deciding; to read the forecasts)
   skill         before  life a  life b | variant  merged  copy a  copy b
   in-view        0.205   0.169   0.164 | keep      0.214   0.170   0.171
                                        | empty     0.220   0.170   0.171
   no-outdated    0.402   0.468   0.478 | keep      0.658   0.577   0.560
                                        | empty     0.631   0.577   0.560
   on-subject     0.688   0.621   0.618 | keep      0.630   0.605   0.593
                                        | empty     0.650   0.605   0.593
   some-needed    0.812   0.792   0.813 | keep      0.846   0.742   0.726
                                        | empty     0.851   0.742   0.726
```

## 5. Did it pass?

**Experiment 6 fails its pass line.** By conversation, the library's intervals for the merged agent held in 576 of 800
forecasts with a's store kept (0.720) and 577 of 800 with an empty store (0.721), against 0.85. The whole shortfall is
no-outdated (0 and 3 of 200); in the other three skills they held in 179 to 200 of 200. No forecast of the library claimed
more evidence than there were distinct cases (0 of 3200, both variants and countings), so that half of the line is met.
By the rule of section 1 one result counts against the library besides the failed line: with an empty store, rival 1
(adding up both copies' evidence as if independent) held exactly as often (577 of 800) and was narrower (0.143 against 0.153).

What qualifies this:
- **Rule 4 did what 6.6 asks of it.** In every library answer the inherited record was used once: 0 of 3200 answers cite the
  same cases twice, and the record before the fork stands under one identifier (`past-N`) for both copies. Rival 1 cites them
  twice in 3200 of 3200 and is about 6% narrower. With a's store kept the library held at least as often in every skill
  (in-view 185 against 184, on-subject 197 against 184, some-needed 194 against 193 of 200); with an empty store rival 1 held
  more often in in-view (182 against 179) and less often in some-needed (193 against 195).
- **But the check of 6.6 cannot see the double counting here.** Every chain to the merged agent crosses a link, and crossing
  takes most of the weight away: the library claimed at most 0.46 of the distinct cases, rival 1 at most 0.56 (0.60 plain).
  Rival 1 counts the past twice and still claims far less than the distinct cases, so "no belief claims more evidence than
  there were distinct cases" is met by the rival it is meant to catch. The "twice" column does catch it.
- **Why no-outdated fails.** On the same cases after the merge the merged agent avoided corrected notes on 0.66 (keep) and
  0.63 (empty) of turns, the copies beside it on 0.58 (a) and 0.56 (b), and the copies during their lives on 0.47 and 0.48. Two things
  the evidence cannot carry: the rate drifts with time (the copies themselves rose by about 0.10 from their lives to the
  turns after the merge), and the merged agent does better than either copy. Crossing keeps the strength of the record and
  only widens the interval by the disagreement, so the library's credence stays at 0.45 on average, with an upper end of
  0.53 to 0.54, when the outcome is 0.63 to 0.66. The same
  gain shows in in-view (0.21 against 0.17) and some-needed (0.85 against 0.73), where the intervals were wide enough or the
  record before the fork near enough to cover it. A merged agent that has both copies' notes is better at the skills that
  need notes; no rule that the library can apply without testing the merged agent can know by how much.
- Rival 2 (one copy's record) holds most often (591 and 604 of 800) because its intervals are the widest (0.18-0.20).
- Plain counting: the library held in 560 and 561 of 800; the same failure.
- The numbers are from one round. Nothing was tuned; no second round was run.

## 6. What did not work, and what was found on the way

- **WMTM writes notes of its own, on the real clock.** On the default flags WMTM's write-back appends notes to the journal
  (from about turn 41) with ids and times from `datetime.now()`, which `agent.setup` does not set (it sets `time.time`).
  Runs with them are not repeatable and cannot be put in order of time against the simulated turns. Found in the smoke forks;
  `lives.simulated_journal_clock()` puts them on the harness's clock, for Experiment 6 and the merge test only (Ben's
  `collect.py` is untouched; whether its runs contain such notes with real-clock ids was not checked here).
- **Ids are unique only within one journal.** WMTM's ids for its own notes come from the time to the second, so two copies
  that write at the same turn give one id to different notes (122 times here). The merge keeps both and gives the second the
  next id by WMTM's own rule. A hive whose agents exchange notes will need the same.
- Before section 1 was committed, the smoke forks showed a bug in `pools` (cases were indexed wrongly, so in-view held 0
  times); it was fixed then. After the run, `e6_summary.py` compared the averaged shares as floats and called the 577 against
  577 of 800 a loss for rival 1; it now compares the counts, as the rule says. Neither changed a rule, a threshold or a case.
- The pass line has no per-skill clause and the resampling is per skill; with no-outdated at 0.14 or below in 95% of
  replicates, no replicate could bring the mean over four skills to 0.85.
- In the variant with an empty store no copy's store was kept; rival 2 keeps a's record there (as written in section 1).

## 7. How to run it again

From `selfpln/harness` of this branch, with `WMTM` a clean checkout of wmtm main at `6bebed3` and `PETTA` PeTTa at
`76ae601f` (document A.4), `LANG=C.UTF-8`, `WMTM_*` unset:

    python3 tests/test_harness.py $WMTM $PETTA ../library/lib_selfpln.metta          # eight lines "passed"
    python3 experiments/e6_two_lives.py run $WMTM --forks 24 --first 701 --jobs 2 --out results/wp7/lives
    for each (SKILL, SEED) in (in-view 2026121871) (no-outdated 2026121872) (on-subject 2026121873) (some-needed 2026121874),
      and MODE byconv (with --by-conversation) and plain (without):
    python3 experiments/e6_two_lives.py ask results/wp7/lives $PETTA ../library/lib_selfpln.metta 200 results/wp7/e6_SKILL_MODE_ledger.jsonl --skill SKILL --seed SEED [--by-conversation]
    python3 experiments/e6_two_lives.py resample results/wp7/lives results/wp7/e6_SKILL_MODE_ledger.jsonl --skill SKILL --seed SEED [--by-conversation] --reps 200 --draws 50 --boot-seed 2026121879
    python3 experiments/e6_summary.py results/wp7

The forks hold ids of notes and topics only, no text. The ledgers' forecasts and outcomes do not depend on the time (the
`time` and `previous` fields do). Checks of acceptance A1 are in `checks/`: `run_tests.py` 112 passed, 0 failed;
`test_harness.py` eight lines "passed"; Ben's e0 and e1 (his arguments, 100 draws) identical to `results/e0_pilot.txt` and
`results/e1_one_change.txt` apart from the "took" line (`checks/status`). `SHA256SUMS` covers every file in this folder.

## 8. What next, and is the description right

- The second half of the pass line should be put another way. As written it compares the weight of the conclusion with the
  distinct cases, and crossing makes the weight small whatever was counted twice. What 6.6 means, "count the shared past once",
  is checked better by the evidence the answer cites: no case may stand behind two of its identifiers (the "twice" column),
  or by comparing the weight with that of the same chain built from the distinct items only.
- The first half asks the library for something it has no rule for. The merged agent is better than both copies at the
  skills that need notes, and the rates move with time. Crossing cannot represent a gain. Either the merged agent gets a few
  judged cases (Retest, departing from "before any test of its own"), or the experiment should forecast skills whose rate a
  merge cannot change, or the expectation should be that the intervals hold for the skills that do not depend on the notes
  learned in the two lives.
- A belief about the merged agent's rate is a belief about a setting that has been running for a while (3.1); here the
  merged agent is judged on its first 60 turns, as 6.6 describes. Judging it from turn 40 after the merge on would be closer
  to 3.1 and might show less drift.
- For hives: WMTM's time-based ids collide between agents that share a past; a merge rule (or ids that name the agent) is
  needed before agents exchange notes.
