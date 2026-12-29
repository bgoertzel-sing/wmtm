# Self-epistemic PLN on WMTM: what was built, what holds, what fails

Technical report, 29 December 2026. Base: `wmtm` main at `82503df`. Every number is traced in section 11 and
most are recomputed by `selfpln/report/check.py`. Updated the same day with two results: declarations scored by kind (section 5.3)
and the second round of the merge experiment (section 3.5).

## Summary

**The idea.** A software agent that is often changed loses track of itself. Tests of last week's version say something
about this week's version, but not everything. Self-epistemic PLN is a small library of reasoning rules that lets an
agent say how good it is at something, how sure it can be of that, and how much of an old test result survives a change.
Its answers are intervals: "this skill succeeds in 15 to 28 percent of cases, with 90 percent confidence". Such answers
can be checked. If the library is right, about nine in ten of its 90% intervals should contain what is found later. Our
pass lines mostly asked for 85 percent.

**What was tested.** The library was tried on WMTM, the working memory of an agent. WMTM decides which notes the agent
sees before it answers. We changed WMTM's settings, let the library forecast the effect, and counted how often it was
right. Nearly all of this ran on *invented* conversations, made by a generator, with no language model running.

**There is no result on real memory.** Two experiments and one table were first reported as run on the real agent's
messages. An audit on 23 December showed that the test cases were prompts sent by other programs, not messages from
people. After removing them, no case was left, and those figures are withdrawn. In all of the agent's records, only 54
messages from 2 people were found. Nothing here shows that the library works on the real agent.

**What holds, on invented conversations:**

- After one change of a setting, a few tests of just the affected cases give intervals that held 91 to 93 percent of the
  time for four skills, and are half to two thirds as wide as those of starting a new record. This passed only in a
  second round, after evidence was counted by conversation instead of by case. That decision came after three of the
  four skills had failed. The second round used the same conversations, and two of the four passes are narrow.
- Over seasons of 40 changes, a policy that uses only the library's answers made 82 percent of its keep-or-undo decisions
  correctly. Making a new record with about twice as many tests gave 64 percent. Always keeping the change gave 76 percent.
- After a change is undone, the library forecasts well how far the agent is back to its old self (90 percent held).
- The library forecasts clearly better than its rivals whether a note will come up again.

**What fails:**

- The intervals for remembering held 84.9 percent of the time against a line of 85. That is a miss, if a narrow one.
- Asked whether a new version could skip its full test, the library was safe but nearly useless: it saved 1 test in 37,
  where 28 were not needed. Judging each kind of developer's promise by its own record changed nothing: again 1 in 37, on the same
  histories that had suggested the idea. On made-up histories it saved many more tests for reliable kinds of promise,
  but let more bad versions through, most of all when a reliable kind turned bad. It stays off.
- Asked which of 15 settings it is running with, the agent is overconfident. When it was 70 to 90 percent sure, it was
  right 32 percent of the time. A repair was tried and did not work.
- After two copies of an agent are merged, the intervals held 72 percent of the time. One skill fails completely, because
  the merged agent is better than either copy and the library cannot foresee that. **Testing the merged agent on ten cases first
  did not repair this.** In a second round, on new conversations, the intervals held 72 and 73 percent of the time, and the same skill failed.
  The ten cases alone, without the past, held 92 percent, but with intervals about three times as wide.

**A watcher for the live agent** was built and tried on copies for three past changes. It works as a program. It says
nothing about real users, and it has not reached its first pass line, which asks for at least 20 changes forecast in advance. Two planned experiments, on what the agent's own word is worth and on whether all this pays,
have not been run.

**What is needed next.** A test on real memory needs messages from people with trustworthy labels of which notes were
needed. The 54 messages allow a coarse check at most, and only of these 2 people. Ben Goertzel has answered the questions
about promises by kind and the two about the merge experiment; both new results come from those answers. One new question is open: what to do for skills that a merge changes.
The library could compare the new test with the past before combining them, or drop the past. Whether to try a third round on overconfidence has no recorded answer yet (section 9).

## All work packages at a glance

The pass lines are those of the programme [2], sections 6.1 to 6.9, as each pre-registration made them precise. "Synthetic" means
invented conversations. WP numbers are those of the programme.

| WP | Question | Method | Pass line | Result | Verdict |
|---|---|---|---|---|---|
| WP0 | Do the library and harness give the same results on another machine? | Rerun of every provided script | Same output, tests pass | 7 of 7 result files the same; 112 of 112 library tests | **Pass** (reproduction) |
| WP1 | Do Experiments 1 and 2 hold on real memories? | 12 frozen stretches, 1,440 turns, 14 changes | As WP2 and WP3 | 0 valid cases left after the audit | **No result** (withdrawn) |
| WP2 | After one change, what is still known about a skill? | Retest on 24 synthetic conversations per skill, 14 changes, 100 draws each | Held ≥ 0.85 on average, ≥ 0.80 for each change; width ≤ 2/3 of a new record's | Round 1: three new skills failed (0.72 to 0.81). Round 2: 0.907 to 0.929, worst 0.80 to 0.87, width 0.48 to 0.66 | **Pass in round 2 only**, after the counting unit changed |
| WP3 | Will a note come up later? | Persistence laws, 24 new synthetic conversations, 100 splits | Beats every rival; laws held ≥ 0.85; "still sure" right within 10 points | Beats all rivals; held 0.849; said 0.874, found 0.868 | **Fail**, narrowly |
| WP3 real table | The same on real memory | 41 pairs | The same | 0 valid pairs left | **No result** (withdrawn) |
| WP4 | Could a version have skipped its full replay? | 41 recorded histories of WMTM replays, 130 steps | P1 no bad version let through; P2 a third of replays saved where there is margin; P3 worth of declarations known to an interval of at most 0.3 | P1 0 of 130; P2 1 of 37; P3 interval 0.59 to 0.81 | **Fail** (P2) |
| WP4, by kind | Does a separate record for each kind of declaration save more replays? | The same 41 histories with the option on and off; made-up histories | None: the histories suggested the idea. Two conditions for switching it on, fixed beforehand | 1 of 37 on and off, 0 slips; 0 independent histories; made-up: more saved, more slips | **Descriptive only**; recommendation: leave it off |
| WP5 | Over many changes, does it decide well? | 12 seasons of 40 changes, 7 policies | P1 held ≥ 0.85; P2 no drop over 0.05; P3 decisions as good as a new record of twice the tests, and no more skill lost | 0.888; 0.908 to 0.867; right decisions 0.819 against 0.637, skill lost 0.058 against 0.100 | **Pass**, with limits |
| WP6 part 2 | Which settings am I running with? | Rule 10 over 15 settings, profiles learned on other conversations | Of credences in 0.7 to 0.9, 70 to 90% true, at least 30 of them | Round 1: 46 of 144 (0.32). Round 2: 8 credences | **Fail**; round 2 cannot say |
| WP6 part 3 | After undoing a change, am I back? | Forecasts of agreement with the old self | Held ≥ 0.85 | 345 of 385 (0.896) | **Pass** |
| WP7 round 1 | What does a merged agent know of itself? | 24 forks, merge, 4 skills | Held ≥ 0.85; no more evidence claimed than there is | 576 and 577 of 800 (0.72); 0 over-claims | **Fail** |
| WP7 round 2 | And if it is first tested on 10 cases? | 24 new forks, the same 4 skills, 3 rivals | Held ≥ 0.85; no case under two names in an answer; width ≤ 2/3 of that of the 10 cases alone | 574 and 586 of 800 (0.72, 0.73); 0 of 11,200; width 0.32 and 0.34. The 10 cases alone: 736 and 735 of 800, about three times as wide | **Fail** (coverage, in no-outdated only) |
| WP8 | What is the agent's word worth? | Needs a language model and a budget | n/a | n/a | **Not run** |
| WP9 | Does it pay? | Comes after WP3, WP5 and WP8 | n/a | n/a | **Not run** |
| WP10 | Can switches of the live agent be forecast? | Watcher on copies, 3 past switches, 5 skills | First stage: at least 20 switches or commits forecast in advance; 80% of intervals held; no requirement broken without the Contract rule having asked for a check | 3 past switches of the 20, one of them informative; 14 of 15 forecasts held; Contract rule not evaluated; labelled skills had no cases | **Line not reached**; the mechanics work, nothing about real users |
| Judge | Can a language model label which notes were needed? | One model on 40 cases, 25 notes each | Agreement with a person: kappa ≥ 0.6 and precision ≥ 0.8 | No human labels exist; the 40 cases are machine prompts | **No verdict** (cases withdrawn) |

---

## Abstract

We report on a programme that applies self-epistemic PLN, a rule library for an agent's beliefs about its own
competence, to the note selection of the WMTM working memory. Beliefs are truth values that stand for distributions over
success rates; rules carry them across changes of the agent. We tested calibration (do 90% intervals hold?), forecasts
against simple rivals, and decisions. On synthetic conversations, re-testing only changed cases met its pass line for four skills once
evidence was counted by conversation, a choice made after a first round failed. A decision policy met its three
lines over 12 seasons, and forecasts of the return to an earlier state were calibrated. Persistence laws beat all
rivals but missed the coverage line (0.849 against 0.85). Skipping replays by contract, identifying the running
configuration, and self-knowledge after a merge failed. Testing the merged agent on ten cases first left the failure in place, and scoring
declarations by kind saved no further replay on the recorded histories. No result exists for real memory: the cases first used were
machine prompts. We list all choices made after seeing results and what a valid real-memory test would need.

## 1. The idea

### 1.1 In plain words

Suppose an agent has been tested 200 times and found the right note in 40 cases. Then a setting is changed. There are
two simple things to do, and both are poor. One can keep the old record as if nothing had happened, and be wrong when
the change matters. Or one can throw it away and start again, and be ignorant after every change.

The library takes a middle way. It asks on what share of cases the new version *does the same* as the old one. This is cheap to find out:
run both on the same input and compare. No one has to judge who was right. Where they agree, the old record
still counts. Where they differ, a few judged cases say whether the change helped or hurt. The answer combines the
three, and its interval is wider the less is known.

The rest follows the same pattern. A copy that shares a past with another must not count that past twice. A promise
("this change does nothing") is evidence, as good as the record of such promises. An agent that does not know which
version it is can weigh the possibilities by what it sees itself do.

### 1.2 Formally, as far as needed

The theory is Goertzel's [1]; this section only fixes what the experiments use.

A belief "version v has skill S" is written `(Implication (Being v) S)` with a truth value (s, c), strength and
confidence. After k successes in n cases, s = k/n and c = n/(n+1). The truth value is read as a Beta distribution over the rate, with
mean m = c·s + (1 − c)/2 and total weight 1/(1 − c). Its 90% interval is the central 90% of that distribution. A truth value with c = 0
means "cannot say".

| Rule | What it does | Tested in |
|---|---|---|
| 3 Crossing | Carries a belief from v to w by their agreement; keeps the strength, widens the spread | WP2 (as a rival), WP6 part 3, WP7 |
| 4 Pooling | Adds evidence, counting a shared part once | WP7 |
| 5 Retest | Adds judged results of old and new on the cases that changed | WP2, WP5 |
| 7 Report | Turns a declaration into evidence of known worth | WP4, WP5 |
| 8 Contract | A version with margin above a pass line keeps it until changes use the margin up | WP4 |
| 10 Which copy | Credence in being each member of a family, from what is observed | WP6 part 2 |

For Retest, let δ be the changed share, and m, m₁, m₀ the mean rates of the old version, of the new one on the changed cases and of
the old one on the changed cases. The new mean is m + δ(m₁ − m₀). The variance adds the uncertainty of all four.

**When an interval "holds".** The later outcome is itself a sample, k of n. An interval is counted as holding if k lies
within the central 90% of what the belief predicts for n cases (`ledger.holds`). So a forecast is not blamed for
the noise of a small sample.

**What is one piece of evidence?** Cases from one conversation resemble each other, so 600 cases from 12 conversations are
worth fewer than 600 independent ones. *Counting by case* ignores this. *Counting by conversation* estimates how much
conversations differ and reduces the count accordingly (programme [2], A.8). This choice matters more than any other in this report.

## 2. The library and the harness

**Library.** `selfpln/library/lib_selfpln.metta` 1.1, by Ben Goertzel, runs on PeTTa with the PLN library. All results here are from
version 1.1, except section 5.3. Main now has version 1.2, which adds the option tested there. It is off by default, and with it off the 112 tests of 1.1 pass and
WP4's stored results come out the same.

**Harness.** `selfpln/harness` runs WMTM as a function: a conversation goes in, and the block of notes shown comes out on
each turn. An agent can be copied at any turn, and a copy can run with other settings. The harness and the first
results are Goertzel's; the workers of this programme added skills, counting by conversation, merging, seasons with decisions, and the replay
of frozen real states.

**Synthetic conversations.** A generator writes a journal of notes in invented words and a list of turns, and it knows
which notes each turn needs. Labels are therefore certain and free. The price is that the conversations are not real.

**The skills.** Each is a yes/no question that a program can answer on every turn.

| Skill | Holds when |
|---|---|
| in-view | the needed note is in the block |
| no-outdated | no note is shown whose content a later note has corrected |
| on-subject | at least half of the notes shown are on the subject asked about |
| some-needed | at least one note that is useful for the subject is shown |

**Settings changed.** Fourteen changes of one setting each, for example ranking by context switched off, or a larger
recall budget. WP2 used a fifteenth for no-outdated, which is outside the pass line.

**The ledger.** Each forecast is written, with a hash of the line before, before its outcome is looked up. Most of the
figures here are counted again from these ledgers.

**Rules for the work.** Pass lines were written in the programme before the tasks began, but after Goertzel's pilot, so
they were drawn with its results in view. Each task committed its own reading before its first run (section 7).

## 3. Does the self-knowledge hold? Calibration after a change

### 3.1 One change, one skill (WP2; programme, Experiment 1)

**Question.** After one setting is changed, do the library's intervals for a skill hold, and are they narrower than
those of starting again?

**Design.** One setting is changed at turn 30 and the skill is measured from turn 70. The evidence is 200 judged cases of
the old version, 200 cases run on both versions side by side, and up to 20 changed cases judged for both. Evidence and
outcome come from different halves of 24 conversations. There are 14 changes and 100 random draws for each, so 1,400
forecasts per skill. *Rivals:* keep the old record; a new record of 20 cases; Crossing without new tests.

**Pass line.** Retest's intervals hold at least 85% of the time on average and at least 80% for every change, and are at
most two thirds as wide as a new record's.

**Results.** Round 1 counted by case. In-view, the skill of Goertzel's pilot, had passed there; the three new skills failed. Round 2 counted
evidence and outcome by conversation. A control run used the same draws as round 2 but counted by case.

| Skill | Round 1, by case: mean / worst | Round 2 control, by case | **Round 2, by conversation** | Width against new record | Line met in resamples |
|---|---|---|---|---|---|
| in-view | 0.894 / 0.83 | 0.866 / 0.79 | **0.915 / 0.87** | 0.48 | 200 of 200 |
| no-outdated | 0.779 / 0.51 | 0.813 / 0.67 | **0.929 / 0.87** | 0.59 | 197 of 200 |
| on-subject | 0.806 / 0.68 | 0.807 / 0.73 | **0.907 / 0.80** | 0.59 | 113 of 200 |
| some-needed | 0.717 / 0.55 | 0.748 / 0.63 | **0.919 / 0.83** | 0.66 | 116 of 200 |

![Coverage per skill, by counting unit](figures/fig1_skills.png)

*Figure 1. Round 2: the same draws, counted two ways. By case, all four skills miss a part of the line.*

**Verdict: pass, in round 2 only.** Because the control used the same draws, the counting unit alone explains the
difference. Four cautions belong to this pass:

- **The decision came after the failure.** Round 2 was committed (`98a7ad1`, 18 December 02:23 UTC) after round 1's results
  were known. The method was not invented for the occasion: the programme describes it in A.8. But it was chosen because the first count failed.
- **The conversations were the same.** Round 2 drew new samples from the conversations of round 1. It is not a
  test on new data.
- **Two passes are narrow.** When the 24 conversations are resampled, on-subject and some-needed meet the line in only 113 and
  116 of 200 resamples.
- **It is partly a matter of reading.** If the outcome is counted by case and only the evidence by conversation, no-outdated and
  some-needed fail on their worst change (0.75 and 0.79). And measured against the new record as counted by case, some-needed's
  width ratio would be 0.76, over the line; the review of round 2 found this.

Wider intervals are what bought the coverage: no-outdated, for example, went from a mean width of 0.162 to 0.212.

### 3.2 Over a season of changes (WP5; Experiment 4, first line)

The library's intervals for the newest version held 0.888 of the time over 480 changes [0.846, 0.921]. That was 0.908 in the
first 20 changes of a season and 0.867 in the last 20, a drop of 0.041 where the pre-registration allowed 0.05. The programme's own wording, "no less
often at the end", is stricter, and by it this would fail. Counted by case, coverage fell from 0.904 to 0.846, which fails both. The decisions are
in section 5.1.

### 3.3 After undoing a change (WP6 part 3; Experiment 5)

**Question.** When a change is taken back, is the agent again what it was, and can it say so?

**Design.** A setting is on for 30 turns and then undone. The agent is compared with a copy that was never changed, on which
notes are shown and on the four skills, up to 60 turns later (one more schedule goes to 85). Half of the conversations serve to learn, half to test.

**Pass line.** 85% of the intervals for agreement hold, counted by conversation.

**Result: pass.** 345 of 385 held (0.896). Counted by case it would be 282 (0.732). The rival "undoing restores
everything" held 13 times. The finding itself is of use: a rollback does *not* restore the agent. On the first turn
afterwards it shows the same notes as its old self on 37% of turns, and sixty turns later on 57%. Its skills, though, agree on
about 86 to 97% of cases (averages over blocks of turns after the rollback, from 0.860 to 0.970, over the four skills). The intervals were weakest for one change (bounded stimulus: 15 of 25).

### 3.4 After a merge, round 1 (WP7; Experiment 6)

**Question.** Two copies of an agent live separate lives and are merged. What does the merged agent know of its skills before
it has been tested?

**Design.** 24 forks; for 60 turns each copy is asked about its own half of the subjects. The journals are united and each note is kept
once. The merged agent starts with copy a's store or an empty one. 200 draws for each of four skills. *Rivals:* add the
evidence of both copies as if independent; keep one copy's record only.

**Pass line.** Intervals hold 85% of the time, and no belief claims more evidence than there were distinct cases.

| Held, of 200 each | in-view | no-outdated | on-subject | some-needed | All 800 |
|---|---|---|---|---|---|
| Library, a's store kept | 185 | 0 | 197 | 194 | **576 (0.720)** |
| Library, empty store | 179 | 3 | 200 | 195 | **577 (0.721)** |
| As if independent, a's store | 184 | 0 | 184 | 193 | 561 |
| As if independent, empty store | 182 | 2 | 200 | 193 | 577 |
| One copy's record, a's store | 197 | 2 | 192 | 200 | 591 |
| One copy's record, empty store | 198 | 8 | 200 | 198 | 604 |

![Coverage after a merge](figures/fig5_merge.png)

*Figure 2. Left: round 1. Right: round 2 (section 3.5), the library with ten tested cases and the ten cases alone. In both rounds the library's whole shortfall is in one skill.
The ten cases alone hold there, with intervals about three times as wide.*

**Verdict: fail.** The merged agent has the notes of both copies and avoids outdated notes on 66% of turns, where the copies manage 58
and 56%. No rule that only carries old records across a link can foresee a gain that neither copy had. Three things
belong beside this:

- The rule for shared evidence did its job: the common past was counted once in every library answer, and twice in every answer of the
  first rival.
- The second half of the pass line was met (0 of 3,200 claims too large) but **cannot detect what it is for**. The rival that
  counts the past twice meets it too. Round 2 replaced this check.
- With an empty store that rival held exactly as often as the library, with narrower intervals. By the pre-registered rule this counts against the library.

### 3.5 After a merge, round 2: first tested on a few cases (WP7; Experiment 6)

**Question.** Do the intervals hold if the merged agent is first tested on a few cases, and is the shared past counted once?

**What is new.** After round 1, Goertzel decided two changes: the merged agent is first tested on a few cases, and the check on double counting
now asks that *no case stands under two names in one answer*. The rest was fixed before the first run: ten cases for each skill (0, 5, 20 and 50 beside it),
drawn at random and never used as outcomes; 24 new forks; the ten cases enter as a plain new record, which Rule 4 pools with the carried
one. The rivals get the same ten cases, and there is a third: the ten cases alone, without any past.

**Pass line**, for both stores: intervals hold 85% of the time; no case under two names; width at most two thirds of that of the ten cases
alone, so that wide intervals cannot win.

| Held, of 200 each, with 10 cases | in-view | no-outdated | on-subject | some-needed | All 800 | Mean width |
|---|---|---|---|---|---|---|
| Library, a's store kept | 191 | 5 | 192 | 186 | **574 (0.718)** | 0.139 |
| Library, empty store | 173 | 24 | 200 | 189 | **586 (0.733)** | 0.147 |
| As if independent, a's store | 184 | 0 | 171 | 189 | 544 | 0.130 |
| As if independent, empty store | 172 | 10 | 199 | 191 | 572 | 0.139 |
| One copy's record, a's store | 195 | 14 | 186 | 189 | 584 | 0.175 |
| One copy's record, empty store | 189 | 46 | 200 | 191 | 626 | 0.194 |
| Ten cases alone, a's store | 175 | 185 | 187 | 189 | 736 (0.920) | 0.429 |
| Ten cases alone, empty store | 175 | 184 | 190 | 186 | 735 (0.919) | 0.432 |

**Verdict: fail. The test did not repair the merge.** Without it the library held 577 and 584 of 800 on these forks; ten cases changed that by -3 and
+2. When the forks are resampled, the library reaches 0.85 in 0 and 1 of 200 resamples,
and the ten cases alone in 199 and 199.

- **The shortfall is in no-outdated only.** The other three skills meet the line, though with 24 forks not with certainty.
- **The past does harm in that skill.** The merged agents avoided outdated notes in 0.67 and 0.64 of the cases (kept, empty). The carried record says 0.46. The ten cases see
  the change, but pooling goes by weight and the past weighs far more, so the answer moves only to 0.48. Even fifty cases bring it to 0.53 and 0.52,
  and the library to 587 and 625 of 800.
- **The ten cases alone cover better, at a price.** They meet the coverage line, but their intervals are about three times as wide, which says little about the agent.
- **In the other three skills the past is worth having.** There the library held 569 and 562 of 600 and the ten cases alone 551 and 551, with
  intervals about a third as wide for the library.
- **The shared past is counted once.** The new check found no case under two names in 11,200 library answers, and found one in all
  11,200 of the rival that enters the past twice. So this check, unlike round 1's, detects what it is for.
- Rule 5 (Retest) in place of the plain record, a side question, held less often still: 497 and 512 of 800.

## 4. Are the forecasts better than simple rivals?

### 4.1 Will a note come up again? (WP3; Experiment 2)

**Design.** On 24 new synthetic conversations, laws of persistence ("if a note comes up now, it comes up in 60 turns with
rate r") are learned on one half and scored on the other, over 100 splits. The score is the mean log probability given to what
happened. *Rivals:* the base rate; whether the note is in the store now; the 3-turn law multiplied up; a logistic
fit on the note's short-term activation in the store. In these runs the activation is above zero exactly when the note is in the store,
so the logistic splits the cases just as "in store now" does. It is not an independent rival, and its equal gain below is no extra evidence. The fifth rival of the programme, the language model's own guess, was not run.

**Pass line.** (i) Better than every rival by a margin that survives resampling of conversations; (ii) the laws' intervals hold at
least 85%, by conversation; (iii) "I shall still be sure" is right as often as said, within ten points.

| Gain of the law over | Nats per forecast [95%] |
|---|---|
| base rate | +0.275 [0.253, 0.297] |
| in store now | +0.257 [0.231, 0.284] |
| 3-turn law multiplied up | +0.206 [0.183, 0.231] |
| activation, logistic | +0.257 [0.233, 0.282] |

![Persistence laws](figures/fig2_remembering.png)

*Figure 3. Left: how often the eight laws' intervals held. Right: the gain over each rival.*

**Verdict: fail, narrowly.** (i) and (iii) are met: "still sure" was said with 0.874 and found true at 0.868. But the eight laws held
0.849 of the time, and the line is 0.85. We do not round it up. By law the share runs from 0.80 to 0.90. Counted by case it would be 0.48.

Two secondary results. After a change of settings, a law learned from changed copies beat "ignore the change" in 11
of 12 comparisons. For one of the three changes it was not better than the plain base rate. Looking a note up only when the
library does not know it would be recalled found 7.66 needed notes per look-up, against 7.52 for always looking; these intervals overlap,
so nothing is claimed.

### 4.2 Which version am I? (WP6 part 2; Experiment 5)

**Question.** Without copies and without reading its settings, can the agent tell which of 15 settings it runs with?

**Design.** For each setting a profile of four features that the agent can see of itself (how many notes are shown, how many were shown the
turn before, their age, how many share words with the user) is learned on 12 conversations. Rule 10 then weighs the 15 settings on 12 others, after
1 to 90 turns: 18,900 credences for each method. *Rival:* the full likelihood outside PLN.

**Pass line.** Of the credences between 0.7 and 0.9, between 70 and 90% belong to the true setting, with at least 30 such credences.

| Credences in 0.7 to 0.9 | True | Share | Line |
|---|---|---|---|
| Round 1: Rule 10 | 46 of 144 | 0.32 | fail |
| Round 1: full likelihood | 61 of 127 | 0.48 | fail |
| Round 2: Rule 10, discounted for dependence | 8 of 8 | n/a | **cannot say** |
| Round 2: Rule 10 as in round 1 | 14 of 50 | 0.28 | fail |
| Round 2: full likelihood | 31 of 103 | 0.30 | fail |
| Round 2: full likelihood, turns discounted | 29 of 82 | 0.35 | fail |

![Credence against frequency](figures/fig4_which_version.png)

*Figure 4. Credence against how often it was right. Calibrated credences lie on the dotted line. Points with fewer than ten credences are
left out, and the line is broken there. That includes all of the discounted rule's credences in the shaded band.*

**Verdict: fail.** The agent is overconfident. The first suspicion was that correlated turns and features were counted as
independent. Round 2 tested this on 24 new conversations. The discount did not calibrate the credences; it moved nearly all of them out of
the band, and a pre-registered check marked the arm as squashed. The rival never assumes independent features and is
as overconfident. So that assumption is not the cause. A likely one is that profiles learned
on some conversations fit others badly; **this is an interpretation and has not been tested**.

## 5. Does it lead to good decisions?

### 5.1 Keep or undo? (WP5; Experiment 4)

**Design.** Twelve seasons of 40 changes, including wrong declarations and changes taken back. After each change the agent gets
up to ten changed cases judged and five ordinary ones, may ask once for ten more, and keeps or undoes the change by a rule fixed beforehand that uses only the library's
answers. The full data say which decision was right.

**Pass line.** Coverage as in 3.2; at least as many right decisions as a new record of 50, and no more skill lost by keeping bad changes (0.058 against
0.100 per season).

| Policy | Right decisions | Judged cases per season |
|---|---|---|
| Full replay | 0.906 | all (about 270,000) |
| **Library policy** | **0.819** [0.798, 0.842] | 1,068 |
| Plain majority of the judged changed cases | 0.779 | 592 |
| Always keep | 0.765 | none |
| One record, versions ignored | 0.765 | 200 |
| New record of 50 | 0.637 | 2,000 |
| New record of 25 | 0.619 | 1,000 |

![A season of changes](figures/fig3_season.png)

*Figure 5. Left: coverage over a season. Right: share of right decisions.*

**Verdict: pass on all three lines, with limits.**

- The simplest rival is close. A plain majority of the judged cases lost *less* skill by keeping bad changes (0.032 against 0.058 per season) and
  caught more of them (8.0 against 7.0 of 9.4 per season). The policy leads on the share of right decisions, which was the pre-registered measure.
- Decisions were scored but not carried out: the next change did not depend on the last decision. The programme wanted
  them to.
- 19 of the 20 conversation seeds had been used in WP7, though the pre-registration called them new. The policy was not tuned on them.

### 5.2 Could this replay have been skipped? (WP4; Experiment 3)

**Design.** This is the one experiment on real *development* records: 41 histories of WMTM replays, 130 steps from one version to the next. At
each step the library, knowing only what was on record at that moment, says whether the new version is known to meet its pass line. A
developer's declaration ("changes nothing here") is weighed by the record of such declarations. These are recorded replays, not live use by people.

**Pass line.** P1: no version is let through that the full replay would have rejected. P2: in histories with margin to
spare, at least a third of the replays are saved. P3: after twenty declarations, the 90% interval of their worth is no wider than 0.3.

**Result.** P1 is met: 0 slips in 130 steps, of which 28 were below their line. P3 is met: 32 of 45 declarations were right, interval
0.59 to 0.81, width 0.22. **P2 fails:** in the 37 steps with margin, 28 replays were not needed and the library saved 1. A rule that simply trusted
declarations saved 2 of the 37 and let one bad version through.

**Verdict: fail.** The library is safe here mostly because it almost always asks for the replay. P1 therefore says little about its judgement.

### 5.3 Would a record for each kind of declaration save more? (follow-up to WP4)

**Question.** In WP4 all declarations share one record, though "no change" was right 20 of 21 times and "improves" 4 of 12. Does the library ask for
fewer unneeded replays, without letting bad versions through, if each kind has its own record?

**Method.** An option in the library, off by default, gives each kind its own rate, counted by history. A kind with a short record borrows from the others, as far as
kinds are alike. The rule and a forecast were committed before the code. WP4 was then run again with the option on and off, and both ways were tried on made-up histories
in which the true reliability of each kind is known.

**Result on the recorded histories: no difference.** This is a description and not a test, because these histories suggested the idea.

| 130 steps, 41 histories | Option off | Option on |
|---|---|---|
| Replays rightly saved, of 37 steps with margin (28 not needed) | 1 | 1 |
| Bad versions let through | 0 | 0 |

Of 1,390 forecasts 17 changed, and no decision did. What blocks the savings is mostly the margin: only 11 of the 130 steps have a usable margin on every group of cases, and 20 of
the 21 "no change" steps have a group with none. No rate for declarations can change that.

**No independent histories.** No new history with results case by case has been committed since WP4. The rule fixed beforehand asks for at least 29 suitable steps from at least 6 new
histories.

**Result on made-up histories: a trade-off.** Margin 0.2, one declaration for each history. *Slip*: percent of steps where the replay was skipped and the version was below its line.
*Saved*: percent of the unneeded replays that were skipped.

| Setting | On: slip / saved | Off: slip / saved | Slips, on less off |
|---|---|---|---|
| Kinds differ; "no change", right 95% of the time | 2.1 / 54.2 | 0.5 / 14.2 | +1.6 |
| Kinds differ; "touches some", 75% | 3.9 / 22.0 | 0.7 / 3.2 | +3.2 |
| Kinds differ; "improves", 35% | 10.1 / 18.7 | 15.6 / 30.5 | -5.5 |
| All kinds alike, 70% | 3.1 / 13.5 | 2.5 / 10.4 | +0.7 |
| Short record, kind worse than the others | 23.7 / 46.1 | 38.8 / 76.9 | -15.1 |
| A reliable kind turns bad, first ten declarations after | 33.5 / 84.1 | 5.5 / 12.9 | +28.0 |

The option saves many more replays for a kind that is reliable, and is more careful with one known to be poor. It pays with more slips, most of all when a reliable kind turns bad.
It does not protect against a kind with no record at all: when the other kinds are reliable and the new one is not, about 4 steps in 10 slip, on or off.

**Recommendation: leave it off.** Two conditions for switching it on were set beforehand: enough new histories with more savings and no more slips, and no added slips on the made-up
histories where kinds are alike, records are short, or a kind turns bad. Neither is met.

## 6. What happened with real memory

### 6.1 The withdrawn results (WP1 and the real table of WP3)

Twelve stretches of the real agent's memory were frozen, 1,440 turns in all, and Experiments 1 and 2 were run on them. The audit of 23
December [people audit] then asked who had written the turns:

| Kind of turn | Turns |
|---|---|
| Prompts from a parser program | 1,143 |
| Requests from a message-intake program | 17 |
| The agent's own ticks, tool results, probes, checkpoints, copies of a note | 273 |
| Turns that carry a person's message | 7 (2 different messages) |

Every labelled case behind the real-memory figures was a parser prompt.

| Withdrawn figure | Was reported as | Valid cases left |
|---|---|---|
| Experiment 1, held | 0.671 by stretch, 0.472 by case; 25 cases | 0 |
| Experiment 2, laws held | 0.712; 41 pairs | 0 |
| WP3 real table, laws held | 0.764; 41 pairs | 0 |
| Judge, share of notes needed | 9.8%; 40 cases | 0 |

**They are withdrawn because the cases were not messages from people.** They were failures for the most part, but they count neither
for nor against the library. One finding stands because it is about the replay engine: two unchanged copies of a frozen
state behave identically on every turn of all 12 stretches.

### 6.2 The judge

Real turns carry no labels of which notes were needed. A plan was made for a language model to supply them, if it agreed well enough
with a person: kappa at least 0.6, and at least 0.8 of its "needed" marks confirmed. It ran on 40 cases with 25 notes each. It marked 98 of 1,000
notes as needed, and on 27 cases that were judged twice by accident it agreed with itself (kappa 0.83). **There is no verdict.** No person has labelled
a case, so agreement with a person is unknown, and the audit showed that 39 of the 40 cases were parser prompts and one was an intake request.

The cases were then drawn again from all of the agent's records. That gave **54 messages from 2 people**, each with 25 candidate notes. The
judge has not been run on them.

### 6.3 The watcher (WP10; Experiment 9, first stage)

The watcher takes copies of the agent before a switch of settings, writes forecasts for a list of skills, and settles them against what came
after. On three past switches, 14 of 15 forecasts held. **This shows that the program works, and nothing about real users.**

**Pass line of the first stage, and how far this goes towards it.** The line is not reached:

| The programme asks for | So far |
|---|---|
| at least 20 switches or commits, forecast in advance | 3 switches, all in the past and replayed on copies. Only 1 could have shown a difference |
| 80% of the intervals held | 14 of 15 forecasts, but from 3 switches, so this can't be judged yet |
| no requirement broken without the Contract rule having asked for a check | not tested: the watcher does not evaluate the Contract rule |

Apart from this line, the task's order allowed no live use without the agreement of the person responsible.

Why the 14 of 15 says little:

- The turns replayed were machine turns.
- For two of the three switches the harness fixes the very settings that changed, so "no change" was certain. The third made no
  difference on these inputs either.
- The skills that need labels had no cases in any forecast window.
- The one miss came from a shift between the periods before and after the switch (11 of 20 turns, then 6 of 60), which both versions shared.

A constructed control, with corrections planted in the notes, shows that the watcher does report a difference when there is one.

## 7. When things were decided: all changes made after seeing results

### 7.1 When each pass line was fixed

The lines come from the programme [2], written after Goertzel's pilot. Each task committed its reading of them. Times are git author times, UTC, December 2026; for the two rebased commits this is the time before the rebase.

| Work | Pre-registration | Time |
|---|---|---|
| WP1 | `b8170d9` | 18th, 03:12 |
| WP2 round 1 | `22694b8` | 18th, 01:27 |
| WP2 round 2 | `98a7ad1` | 18th, 02:23, **after round 1's results** |
| WP3 | `361dbbc` | 19th, 08:13 |
| WP4 | `aa31a83` | 18th, 10:13 |
| WP5 | `3433091` | 19th, 09:00 |
| WP6 round 1 | `867b9a5` (rebased copy of `1f74f41`) | 18th, 14:52 |
| WP6 round 2 | `4aeeeeb` (rebased copy of `4fdf66a`) | 18th, 16:56, **after round 1's results** |
| WP7 round 1 | `6375356` | 18th, 13:58 |
| WP7 round 2 | `8b715b1` | 29th, 03:54, **after round 1's results** |
| Declarations by kind | `669d038` (rule and forecast) | 29th, 03:49, **after WP4's results** |
| WP10 | none as a separate file; each forecast is hashed before it is settled | n/a |
| Judge | `6c7601e`, the bar in `JUDGE_DESIGN.md`, before any call | 19th, 05:53 |

### 7.2 The list

| # | Where | What changed after results were seen | Effect |
|---|---|---|---|
| 1 | WP2 | **Counting unit**: by conversation instead of by case | Turned three failures into passes |
| 2 | WP2 | **Second round**, with new draws from the same conversations | The pass rests on it |
| 3 | WP3, WP5, WP6, WP7 | These four were registered after round 2 of WP2, with counting by conversation as the primary count from the start. For WP3 the programme itself asks for it. For the others it is a choice made with WP2's results known | By case, WP3, WP6 part 3 and the coverage-drop line of WP5 would fail clearly |
| 4 | WP1 | **Dropped label rule**: rule B, one of two rules for "this note was needed", was declared void by the operator, before the main analysis but after labels had been looked at. Rule A only | 25 cases left, later 0 |
| 5 | WP1 | Experiment 2 was run anew on rule-A pairs (Amendment 2), after the first asked pairs had no rule-A label | Now withdrawn |
| 6 | WP1, WP3, judge, WP10 | **Audit**: machine prompts removed | No result on real memory |
| 7 | WP4 | Stricter reading of "on record" became primary | No decision changed |
| 8 | WP4 | A pass line (g01-open23) had been applied too early; corrected and both rounds rerun | Steps below the line went from 36 to 28; P1 to P3 unchanged |
| 9 | WP6 part 2 | **Second round**, with a discount and new conversations | From fail to "cannot say"; not counted as a pass |
| 10 | WP7 | The summary script compared averages as floats and called an exact tie a loss for the rival; it now compares counts | Makes a rival's result *stronger* against the library |
| 11 | WP5 | The pre-registration's claim of new seeds was corrected in a dated note | Disclosure only |
| 12 | WP10 | Rerun after review, with journals cut at the switch and rule-A labels only | 14 of 15 is from the rerun |
| 13 | Judge | Repeats came from accidental duplicate runs, not the five planned | 27 cases repeated instead of 5 |
| 14 | WP3 | **Which rivals count**: the pre-registration said "Ben's four" rivals but named three. Which ones the flag "beats every rival" covers was settled after the results were seen. Both readings are stored: true for the rivals tabled in 4.1, false if the plain-rate law, registered as "printed beside", is included | Verdict unchanged: WP3 fails on the intervals under either reading |
| 15 | WP7 | **Second round**, on new forks, after the first failed: the merged agent is first tested on ten cases | Still fails, 0.72 and 0.73 |
| 16 | WP7 | **The check on double counting was restated** for round 2: no case under two names in one answer, instead of no more evidence claimed than there is | The library meets both. Only the new check catches the rival that counts twice |
| 17 | WP7 | Also new in round 2: a third rival (the ten cases alone) and a pass line on width. The cases behind the links and the test are kept apart, and all copies of a resampled fork stay on one side | The new rival shows that the past does harm in no-outdated |
| 18 | WP4 | **Declarations scored by kind**, an option suggested by WP4's results and rerun on the same histories | No decision changed. Descriptive only; WP4 still fails |

Anyone who distrusts change 1 should read WP2 as failed for the three new skills. The case for it is that cases from one conversation are not
independent, which the programme said beforehand. The case against it is the order of events.

## 8. Threats to validity

1. **Synthetic conversations.** Invented words, a known topic for every turn and labels by construction. Real talk drifts, refers back and is ambiguous. How far
   the results carry over is unknown.
2. **No language model.** The skills concern which notes are shown. Whether better notes make better answers was not tested.
3. **Few independent units.** Most experiments rest on 24 conversations, 12 for evidence and 12 for outcome. The 100 or 200 draws reuse them. They
   steady the average but add no conversations.
4. **Pass lines drawn with the pilot in view.** The programme says so itself. In-view was the pilot's skill.
5. **Post-hoc choices.** See section 7. The counting unit is the main one.
6. **Reused data.** WP2 round 2 and most of WP5 reuse conversations. Declarations by kind were rerun on the histories that suggested them.
7. **One agent, one component, one library version.** Nothing is known about other memories, or changes to code rather than settings.
8. **Coverage is not usefulness.** A wide interval holds easily. Width was part of the pass line only in WP2 and in round 2 of WP7. There the ten cases alone show the difference: they
   hold, and say little.
9. **Safety by refusal.** In WP4 no bad version passed mainly because almost none was let through.
10. **Many comparisons.** There are dozens of skills, changes and bins. The verdicts rest on the pre-registered lines; single cells in the tables should
    not be read as findings.
11. **Agents as workers and reviewers.** Experiments were run by AI agents and reviewed by another. Reviews recomputed most numbers and found real faults, but no
    person outside the project has repeated the work.

## 9. Three weaknesses of the library, and open questions for Ben Goertzel

Questions 1, 3 and 4 were put in the first version of this report. Goertzel answered them on 29 December, in Question 1 for the first half only, and the answers have been tried.
Question 2 has no recorded answer. Question 5 is new. No experiment changed what the library does by default.

### 9.1 The contract rule is too cautious, and can be too bold (WP4)

*What was seen.* All declarations share one record, about 0.71 right. But "no change" was right 20 of 21 times and "improves" 4 of 12. Pooling them undervalues the
very declarations that matter for skipping a test. A step then needs a margin of about 0.3, which few have. The rule also uses the *strength* of the link and not
its lower end, so two lucky declarations out of two count as certainty.

*Proposed.* (a) Keep a record for each kind of declaration. (b) Use the lower end of the link's interval.

*What was tried.* (a) is now an option in the library (section 5.3). On the recorded histories it saves nothing more, because the margin is what is missing. On made-up histories it saves more and
slips more. It stays off until there are new histories to test it on. (b) was not approved and has not been tried. It bears on the slips in section 5.3, which come largely from
counting a short record as much as a long one.

> **Question 1.** Should declarations be scored by kind? **Answered: yes, try it. Result: leave it off.** Should the Contract rule use the lower end of a link? *Not approved; not tried.*

### 9.2 Credence in one's own version is overconfident (WP6 part 2)

*What was seen.* Overconfidence in both rounds, also in the rival that does not assume independence. Discounting for dependence is not the cure.

*Proposed.* Let the profile carry how much it varies between conversations, measured on held-out conversations, as the confidence that Rule 10 uses. This rests
on the untested reading in section 4.2. 

> **Question 2.** Should there be a third round with such a profile? *No answer recorded.*

### 9.3 Old records cannot foresee what a merge adds, and outvote a test that sees it (WP7)

*What was seen.* The merged agent beats both copies on no-outdated, and the library's interval stays near the copies' old rates: 0 and 3 of 200 held in round 1. In round 2 ten
tested cases showed the change, but were outweighed when pooled with the past: 5 and 24 of 200. Rule 4 assumes that what it pools is about the same rate, and here it is not.

*Answered.* After round 1 the task had put forward two changes to the experiment. Both were accepted and are in round 2 (section 3.5):

> **Question 3.** Should the second half of the pass line become "no case stands behind two identifiers in an answer"? The present wording cannot detect double counting.
> **Answered: yes. Result: the new check works, and the library passes it.**

> **Question 4.** Should the merged agent be given a few judged cases, so that Retest applies, or should skills that the merge itself changes be left out? The second makes
> the line easier to pass by leaving out the hard part, and a report would have to say so.
> **Answered: give it a few judged cases. Result: this does not repair the failure.**

*Open.* The past helps in three skills and does harm in the one that the merge changes. Two ways to deal with that, neither tried:

- *Compare before pooling.* If the test and the carried record disagree, widen or drop the carried record. The weak point: ten cases seldom show a change from 0.46 to 0.65 clearly, so
  this needs more cases, or a rule that discounts the past by default.
- *Drop the past* for the skills that a merge can change, and rely on the test alone. This costs intervals about three times as wide. Which skills these are must be settled beforehand and not from
  these outcomes.

> **Question 5 (open).** For skills that a merge changes, should the library compare the test with the past before pooling, or drop the past? Either needs a new round on new forks.

## 10. What a test on real memory would need

1. **More messages from people.** 54 exist, from 2 people. The plan made for them (`harness/needed/people54/REPORT.md`) calls Experiment 1 feasible as a coarse test: rates about 0.1 apart
   could be told apart. Whether Experiment 2 has enough usable pairs is known only after labelling. A judge could at best pass weakly, with precision known to about ±0.1. Any result
   would describe these 2 people.
2. **Enough separate conversations.** The unit is the conversation. The synthetic work used 24 per skill, and two of four passes were still narrow.
3. **The memory as it stood.** The working-memory state before the message was saved for only 2 of the 54. For the others only the journal can be cut back to
   that time. A snapshot at every person's message from now on would solve this.
4. **Labels that a person vouches for.** Labelling all 1,350 pairs of the 54 cases by hand was estimated at 7.9 to 12.6 hours of a person's time. The alternative is a judge that has
   passed its bar against a person's labels *on such messages*; running it on the 54 was estimated at $2.4 to $4.6.
5. **A check of who wrote each turn, before any figure is computed.** The rule exists now (`harness/people/people_rule.py`). It was missing the first time.
6. **A pre-registration that fixes** the counting unit, the label rule, the smallest number of cases and what "cannot say" means, with nothing reused.
7. **Consent and access** for the people whose messages are used.

**WP8 and WP9 were not run.** WP8 (Experiment 7) needs a language model and a budget; the programme puts it at some six thousand calls. WP9 (Experiment 8) comes only after WP3, WP5 and WP8.

## 11. Where every number comes from

`check.py` counts the headline numbers again from committed files and compares them with this report; its output is in `check_output.txt`. Paths are below `selfpln/`; `R/` stands for `harness/results/`.
Reviewed results are named by task.

| Section | Numbers | Source | In `check.py` |
|---|---|---|---|
| WP0 | 7 files, 112 tests | `REPRODUCE.md`; task wp0-reproduce-v2 | no: needs PeTTa |
| 3.1 | means, worst changes and width ratios of round 2; means and worst changes of control and round 1 (three skills) | `R/wp2/*_ledger.jsonl.gz`, `R/wp2/round2/*_ledger.jsonl.gz` | yes, `WP2.*` |
| 3.1 | round 1 in-view, resamples, mean widths, outcome-by-case reading | `R/wp2/round2/REPORT.md` | no: read from the report |
| 3.1 | 0.76 for some-needed | review 1 of task wp2-round2 | no: from the review |
| 3.2, 5.1 | coverage, share of right decisions | `R/wp5/out/rows_*.jsonl` | yes, `WP5.*` |
| 3.2, 5.1 | intervals, skill lost, bad changes caught, judged cases | `R/wp5/tables_byconv.md`, `R/wp5/REPORT.md` | no: read from the report |
| 3.3 | 345, 282 and 13 of 385 | `R/wp6/part3_ledger.jsonl.gz` | yes, `WP6.3.*` |
| 3.3 | agreement after a rollback; 15 of 25 | `R/wp6/REPORT.md`, section 5 | no: read from the report |
| 3.4 | all counts of 200 and their sums | `R/wp7/*_byconv_ledger.jsonl` | yes, `WP7.*` |
| 3.4 | 66, 58, 56%; 0 of 3,200; double use | `R/wp7/REPORT.md`, section 5 | no: read from the report |
| 3.5 | held and widths in the table, totals for 0 to 50 cases, the other three skills, credences and outcomes in no-outdated, Rule 5, double counting | `R/wp7r2/*_ledger.jsonl.gz` | yes, `WP7r2.*` |
| 3.5 | 0, 1, 199 and 199 of 200 resamples | `R/wp7r2/resample.json` | yes, `WP7r2.*.resamples`, **from the committed resampling** |
| 4.1 | gains with intervals, laws held | `R/wp3/e2_synthetic.json` | yes, `WP3.*`, **from the committed summary**: the laws themselves need PeTTa |
| 4.1 | still sure, look-ups, change comparisons | `R/wp3/e2_synthetic.json`, `R/wp3/TABLE.md` | no: read from the files |
| 4.2 | every row of the table | `R/wp6/part2_ledger.jsonl.gz`, `R/wp6/round2/part2_round2_ledger.jsonl.gz` | yes, `WP6.2.*` |
| 5.2 | steps, slips, saved, not needed, interval of declarations | `R/wp4/e3_ledger_strict.jsonl` | yes, `WP4.*`; the list of histories with margin and the belief 32 of 45 are taken from `R/wp4/REPORT.md` |
| 5.2, 9.1 | 32 of 45, by kind, the declaration rival | `R/wp4/REPORT.md`, `R/wp4/e3_replays_strict.txt` | no: read from the report |
| 5.3 | steps, saved, slips, forecasts and decisions changed | `R/wp4_kinds/e3_ledger_by-kind_strict.jsonl`, `R/wp4/e3_ledger_strict.jsonl` | yes, `K.*` |
| 5.3 | 11 of 130 and 20 of 21 steps by margin | `R/wp4_kinds/e3_by-kind_strict.txt` | yes, `K.*`, **from the committed table** |
| 5.3 | made-up histories | `harness/experiments/wp4_kinds/synthetic.py`, `R/wp4_kinds/synthetic.txt` | yes, `K.*`: run again, the same output |
| 5.3 | no new histories; 29 steps from 6 histories | `R/wp4_kinds/REPORT.md`, section 4, and `RULE.md`, section 3 | no: a search and a rule, read from the report |
| 2, 5.3 | results the same with the option off, 112 tests | `R/wp4_kinds/REPORT.md`, section 1 | no: needs PeTTa |
| 6.1 | turns by kind, cases left | `R/people/frozen_1440_classes.json`, `R/people/counts.json` | yes, `P.*` |
| 6.1 | withdrawn figures | `R/wp1/REPORT.md`, `R/wp3/e2_real_thin.json` | no: withdrawn |
| 6.2 | 98 of 1,000, kappa 0.83, 27 repeats | `R/needed/judge40/judge40_all_jobs.jsonl` | yes, `J.*` |
| 6.2 | 54 messages, 2 people | `R/people/counts.json` | only the sums: see below |
| 6.3 | 14 of 15 | `watch/evidence/rerun1_ruleA/held_table.md` | yes, `WP10.*` |
| 7.1 | commit times | `git log` | no: `git log --format=%ad` |
| 10 | 1,350 pairs, hours, cost, state saved for 2 | `harness/needed/people54/REPORT.md` | no: estimates |

**What cannot be recomputed from the repository:**

- **The 54 messages.** The records they were counted in hold private text and stay on the machine they came from. The repository has only counts by day. The audit's reviewer could not recount them either.
- **The class of each frozen turn.** The classes are committed, but the texts they were decided on are not.
- **The library's answers.** The ledgers hold them. Producing them again needs SWI-Prolog and PeTTa, and this report did not do so.
- **The judge's labels.** The model has no deterministic setting.

## 12. Related work

Only sources opened for this report are described. For papers [4] to [7] this was the arXiv abstract, not the full text.

- **PLN.** The rules run on the MeTTa version of Probabilistic Logic Networks [3]. The self-epistemic rules come from [1] and the experiments from [2].
- **Using old data after a change.** The power prior raises the likelihood of historical data to a power between 0 and 1, so that it counts for less. A recent paper derives the best power under one loss and
  finds that any difference between old and new data caps what can be borrowed [4]. Crossing has the same purpose. It differs in getting its discount from a direct comparison of the two versions' outputs. We have not worked out how the two relate formally.
- **Few labels and many cheap comparisons.** Prediction-powered inference combines a small labelled set with many machine predictions into valid confidence intervals [5]. Retest is similar in spirit:
  side-by-side runs are cheap and judged cases are few. No comparison was run; it would be a strong rival for a next round.
- **Models that judge themselves.** Language models can be well calibrated about their own answers in the right format, and struggle with calibration on new tasks [6]. WP6 part 2 shows a similar pattern in a different setting, across
  conversations. The likeness is our observation and not evidence of a common cause.
- **Forecasts that change what they forecast.** Performative prediction studies this in supervised learning [7]. It bears on Experiment 7, which was not run.

*Uncertain:* this is not a survey. Whether the rules are new compared with work on borrowing strength or on testing after software changes has not been checked.

## 13. How to reproduce

**The numbers and figures of this report** (Python 3.10 or later with numpy, scipy and, for the figures, matplotlib; no model, no network):

    python3 selfpln/report/check.py       # a few minutes; exit code 1 if a number differs
    python3 selfpln/report/figures.py     # writes selfpln/report/figures/*.png

**The experiments.** These need SWI-Prolog, PeTTa at `76ae601f`, and a clean checkout of `wmtm` at the commit each report names. Start with `selfpln/REPRODUCE.md`, which gives versions and commands for the library tests and Goertzel's own
experiments.

| Work | Commands in | Code |
|---|---|---|
| WP2 | `R/wp2/REPORT.md`, `R/wp2/round2/REPORT.md` | `harness/experiments/e1_one_change.py`, `e1_resample.py` |
| WP3 | `R/wp3/REPORT.md` | `harness/experiments/e2_wp3.py`, `wp3_table.py` |
| WP4 | `R/wp4/REPORT.md` | `harness/experiments/wp4/` |
| WP4, declarations by kind | `R/wp4_kinds/REPORT.md` | `harness/experiments/wp4/`, `wp4_kinds/` |
| WP5 | `R/wp5/REPORT.md` | `harness/experiments/wp5/` |
| WP6 | `R/wp6/REPORT.md`, `R/wp6/round2/REPORT.md` | `harness/experiments/wp6/` |
| WP7 round 1 | `R/wp7/REPORT.md` | `harness/experiments/e6_two_lives.py`, `e6_summary.py` |
| WP7 round 2 | `R/wp7r2/REPORT.md` | `harness/experiments/e6_retest.sh`, `e6_retest.py` |
| WP10 | `watch/REPORT.md` | `watch/watch.py` |

The frozen real states and message texts are private and are not in the repository. WP1 cannot be repeated without them.

**The library version.** Main has library 1.2. The script of WP7 round 2 checks for version 1.1 and stops on main as it is; run it from commit `e2eed62`, which has 1.1.

**Checksum files that no longer match on main.** Run `sha256sum -c SHA256SUMS` in the folder of each file. Three of them report failures. None of the failing files is a ledger or a table of results.

| File, below `selfpln/` | Fails | Why |
|---|---|---|
| `SHA256SUMS` | 9 of 82 | 4 are the PDF and LaTeX files of [1] and [2], which were left out of the repository on purpose. 5 are harness files of the first import (`collect.py`, `e1_one_change.py`, `agent.py`, `ledger.py`, `test_harness.py`) that WP2, WP3, WP6 and WP7 extended |
| `harness/results/wp2/SHA256SUMS` | 5 of 43 | It lists harness files as they were in round 1 of WP2 (`collect.py`, `e1_one_change.py`, `e1_resample.py`, `agent.py`, `test_harness.py`). Later work extended them. All 43 match at `50a66e1` |
| `harness/results/people/SHA256SUMS` | 1 of 6 | `REPORT.md` was corrected later (`5d90249`) and the list was not made again. All 6 match at `ff891c8` |

The other lists below `selfpln/` match in full. The paths in `harness/needed/SHA256SUMS` start at `harness/`, so check it from there.

## Sources and credit

The theory, the library, the harness, the synthetic runs and the programme are Ben Goertzel's. The experiments of WP0 to WP10 and the option for declarations by kind are the work of the hive's worker agents and checked by its reviewer. This report adds no experiment.

1. B. Goertzel. *Self-Epistemic PLN via Probabilistic Distinction Calculus.* Manuscript, December 2026. Not public.
2. B. Goertzel. *Self-Epistemic PLN for an Agent with Working Medium-Term Memory.* Research draft, December 2026. Not public.
3. *Probabilistic Logic Networks (PLN)*, MeTTa version. https://github.com/trueagi-io/PLN (README opened).
4. *The Optimal Discounting Parameter of the Power Prior under Predictive Log-Loss.* arXiv:2608.12159, 2026.
5. *Prediction-Powered Inference.* arXiv:2301.09633, 2023.
6. *Language Models (Mostly) Know What They Know.* arXiv:2207.05221, 2022.
7. *Performative Prediction.* arXiv:2002.06673, 2020.
