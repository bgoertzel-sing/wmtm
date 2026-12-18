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
