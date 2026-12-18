# WP6, Experiment 5 parts 2 and 3: pre-registration

Task t-2026-12-18-selfpln-wp6-who-am-i. Written on 18 December 2026 and committed before either part was run on the
collected conversations (document A.2 rule 5). Base: wmtm main 6bebed3. Before this commit, the only contact with the
data was a plumbing probe: conversation 1 (learning half) was regenerated to check that the generator gives the
conversation of the runs (topics and needed notes equal) and that shown ids are journal ids (158 of 169 are; the others
are notes the agent wrote during the conversation), and the features of its first five turns after the switch under
'unchanged' were printed. No profile was learned, no credence and no agreement was computed. What was known beforehand:
the published part 1 (document 5.6, results/e5_which_version.txt) and the raw figures for part 3 in document 5.1.

## 1. What is asked, and the pass lines (document 6.5)

Part 2. Without copies and without the flags file, can the agent tell from its own behaviour which of the fifteen
settings it runs with? Pass: credences mean what they say. Among the credences in [0.70, 0.90) (a credence near 0.8),
the share given to the setting really in force lies in [0.70, 0.90] (0.8 within ten points). Fewer than 30 such
credences: "cannot say", which is not a pass. Decided on the primary arm (Rule 10, profiles counted by conversation).

Part 3. After a flag is switched on and taken back, how far is the agent again what it was? Pass: at least 85% of the
90% intervals for agreement with the old self hold on the test half, counted by conversation (primary), pooled over all
forecasts on changes (not the control).

## 2. Data and halves

- runs/ (Ben Goertzel's collected runs, 24 conversations, seeds 1-24; collect.py, WMTM main, default flags, no LLM)
  and runs_probes/ (24 conversations, seeds 101-124, with probe pairs, WP2). Synthetic; ids only. Not re-collected.
- Learning half: seeds 1-12 and 101-112. Test half: seeds 13-24 and 113-124. The halves share no conversation;
  both scripts assert this and so does tests/test_harness.py (profiles).
- The text of notes and messages (needed for the feature "words") is regenerated from the WMTM team's synthetic generator
  (agent.conversation, WMTM at 6bebed3) in memory; no text is written anywhere. Each script checks that the regenerated
  conversation has the runs' topics (and needed notes).

## 3. Part 2: profiles and Rule 10 (experiments/wp6/e5_profiles.py, selfpln_wmtm/profiles.py)

Settings: the 15 of part 1 (unchanged and the 14 of CHANGES), each in force from turn 30 (running in the runs).

Features of a turn, from what the agent sees of itself (its own blocks of notes from turn 0, the user's message and the
journal); no flags file, no copy, no name of a setting: shown (notes shown), kept (of them, shown the turn before), age
(mean over the notes shown of the turns since the agent first showed the note, 0 if never), words (notes shown that
contain a word of the user's message; a note not in the starting journal counts as having no words).

Cells: each feature cut into 3 cells at its 1/3 and 2/3 quantiles, pooled over all settings and turns 30-119 of the
learning half; a value equal to a cut point goes below it.

Profile of setting v: for each feature f and cell j, (Implication (Being v) (Sees (Cell f j))) with the count of v's
learning turns (30-119, 12 conversations, 1080 turns) whose f fell in j: by conversation (A.8, counting.counted,
primary) and plain.

Weighing (Rule 10, which-copy, library 1.1 unchanged): after the agent has seen t turns since the switch, for t in 1, 3,
5, 10, 20, 40, 90, the premise (Implication (Being v) (Sees seen-N)) has the strength Π over the t turns and 4 features of
the PLN credence (truth.mean) of the cell seen, divided by the largest over v (Rule 10 uses only ratios; below 1e-15
written as 0); its confidence is that of v's least supported cell. 15 Member statements; the library's SelfPLN.Ask for
(Implication (Sees seen-N) (Being u)) for each u gives the credence.

Arms, on the same observations: Rule 10 by conversation (primary); Rule 10 plain; rival "full likelihood": the joint
cell of the four features on a turn (81 cells), plain counts per setting with a Dirichlet prior of 1/2 per cell, Bayes'
rule with equal priors, outside PLN; rival "flags file": credence 1 in the setting in force (not open to the agent;
perfectly calibrated by construction, listed for completeness).

Forecasts: 12 test conversations × 15 settings in force × 7 moments × 15 candidates = 18,900 credences per arm, each in
the ledger (part2_ledger.jsonl) before the setting in force is looked up; outcome 1 or 0 of 1.

Calibration table: credence bins [0,0.1), ..., [0.9,1.0]; per bin: number of credences, mean credence, how many were the
true setting, frequency, conversations, cases counted by conversation (A.8), a 90% interval of the frequency by
resampling the 12 test conversations (2000 resamples, numpy seed 20261218) and a plain Jeffreys 90% interval. Also:
mean credence in the true setting after each t (compare part 1), expected calibration error, mean log credence in the
true setting, share of observations whose top credence is the true setting.

What counts against the library in part 2: the primary arm fails the line; or the primary arm is farther from 0.8 in
the [0.70, 0.90) bin than the full-likelihood rival (then PLN's way of holding the profile costs calibration).

## 4. Part 3: agreement with the old self (experiments/wp6/e5_back.py)

Schedules (those of the runs, collect.py): each change on for 30 turns (30-59) and off from turn 60 ('back', 14 changes
in runs, 15 with statement-corrections-on in runs_probes); usefulness-signal-on for 5 turns (30-34) and off from turn
35 ('five'). Old self: the agent never changed (base). Time since the rollback s = 1 on the first turn off. Bins of s:
1-5, 6-10, 11-20, 21-40, 41-60, and 61-85 (only for 'five').

Measures: shows (same set of notes as the old self, per turn), in-view, some-needed, on-subject (WP2 skills: does the
skill hold, or not, as it does for the old self, per case) on runs; no-outdated on runs_probes.

Beliefs: (Implication (Being back-W-dD-sB) (As old M)), a new self-state name per change, duration and bin, counted on
the learning half by conversation (primary) and plainly, given to the library and asked back (the library returns the
link; the check is that its interval transfers to new conversations). Forecasts in the ledger (part3_ledger.jsonl),
then settled on the test half: by conversation (A.8, rounded as in WP2 round 2) and plain. Rival: a rollback restores
everything, (stv 1 1); it holds only if every test case agrees.

Count of forecasts per method on changes: runs 14×4×5 + 4×6 = 304; runs_probes 15×5 + 6 = 81; 385 in all. Control
'unchanged' (set back without a change; must agree on every case): 4×5 + 5 = 25 per method, reported apart and not in
the pass line. Holding: ledger.holds (the 90% interval allows k of n under a beta-binomial).

Curve: for each measure and bin, mean test agreement, mean forecast, and how often each method's intervals hold; per turn
since the rollback, the agreement rate (part3_curve.csv).

What counts against the library in part 3: fewer than 85% of the by-conversation intervals hold.

## 5. Checks wired into the code (sanity gate)

Canaries through the production path: part 2, equal likelihoods give 1/15 to every setting from the library; part 3,
a link (Counted 3 4) comes back as (stv 0.75 0.8). Structural, per unit, refusing to go on: unchanged copies equal the
original on every turn; regenerated conversations match the runs; every Rule 10 question answered; the library's
credences equal Bayes on the same strengths within 1e-6 and sum to 1; the library returns each part 3 link with its
evidence. tests/test_harness.py (profiles) checks the features, cells, counts, likelihoods and Rule 10 on known answers.

## 6. Draws and seeds

No random draws apart from the bootstrap (seed 20261218, 2000 resamples). The runs' seeds are those of collect.py.
One run of each part; if a run must be repeated because of a fault in the code, both rounds are reported.
