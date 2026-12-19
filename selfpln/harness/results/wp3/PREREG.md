# WP3 Remembering (Experiment 2, document 6.2): pre-registration

Task t-2026-12-19-selfpln-wp3-remembering. Base wmtm 3d83d7b. Written and committed before any WP3 run: no new
conversation has been collected and no new rival has been scored when this file is committed.
Document rules A.2.4-A.2.10 and A.8 apply. No LLM, no live agent, no note text (ids, counts, hashes only).

## 1. What is asked
Against which rivals does the library's remembering law hold up, on log score, with intervals from resampling
conversations? Plus the three things 6.2 lists as "to be done": forecasts after a stated change of flags, forecasts of
later forecasts, and the journal look-up policy.

## 2. Data
- Synthetic: 24 NEW conversations, collect.py seeds 201-224 (Ben's e2 used 24, seeds 1-24; those stay untouched in
  runs/ for the reproduction check). WMTM = clean detached checkout of main 8a6c45a (the WP0 checkout), harness defaults.
  Collected with a new switch `--wp3` that, additionally to what collect.py already records, writes:
  (i) `sti`: at every asked turn i, the short-term importance (item.attention.sti) of every needed note in the main
  agent's store before turn i (the same moment as `store[i-1]`), 0 if the note is not in the store;
  (ii) `asked_running`: for 3 changed flags, a copy of the running copy (flag set at turn 30 and kept) is asked about
  every topic at turns 33, 45, 60, 90 (= 30 + lag for lags 3, 15, 30, 60).
  The 3 flags are fixed by a rule on an existing result (results/e0_pilot.txt, Ben's seeds 1-24, not WP3 data): the
  three largest "40 turns on" shares of needed notes: context-rank-off (0.185), spread-fallback-50 (0.156),
  spread-seeds-all (0.145).
  Canary (sanity gate): with `--wp3`, seed 1 must give the same `asked`, `store`, `base` as runs/conversation_001
  (the extra recording must not change the agent). If not, stop.
- Real, thin baseline: the 6 frozen rule-A stretches of WP1-real (41 labelled pairs; e2_asked_A in
  /srv/hive-evidence/t-2026-12-18-selfpln-wp1-real), stretch = conversation. No STI and no flag changes were recorded
  there, so rival (a) and task (b) are "n/a" on real data. Labelled THIN in every table.

## 3. Split, seeds, resampling
- Learning/test split BY CONVERSATION: 100 random halvings (12 learn / 12 test), rng numpy default_rng(20261219)
  (new seed; Ben used 20261217, WP1 20261218). Every fitted quantity (laws, base rates, the logistic of rival a) is
  fitted on the learning half only and scored on the test half only.
- Score: mean log probability given to what happened (nats), probabilities clipped to [1e-4, 1-1e-4].
- Per test conversation j and split s: mean log score per method. D_j = mean over the splits where j is in the test
  half of (law - rival). PRIMARY (by conversation, A.8): mean of D_j over conversations, every conversation equal.
  PLAIN: every case equal (case-weighted). 95% interval: 2000 bootstrap resamples of conversations
  (rng default_rng(20261220)), percentile 2.5/97.5, for both.
- Laws' interval holding: as e2_time (90% intervals, holds counted by conversation primary, every case secondary).

## 4. Methods (6.2 single-note forecasts, 60 turns ahead, event = the note comes up when its topic is asked)
The library's law: (Implication came-up later-60) and (Implication (Not came-up) later-60), entered with
by-conversation counts from the learning half, answered by lib_selfpln.metta; forecast = mean of the answered truth
value (truth.mean). Ben's plain-rate version is printed beside it.
Rivals: Ben's four (base rate; in store now; came-up now + 3-turn link multiplied up) and
- (a) short-term importance: p = logistic(b0 + b1 * log(1 + sti)), maximum likelihood on the learning half only.
- the library's own answer for any rival is not used; rivals are plain fits on the learning half.
Extra tasks, each with its own rows:
- (b) after a stated change of flags w (3 flags above): at turn 30 the agent is told "w from now on"; forecast for
  each needed note whether it comes up at 30+lag under w, from whether it came up at 30 on the default agent.
  Library: the law learned from changed copies of the learning half. Rivals: the default (no-change) law applied anyway;
  base rate under w.
- (c) forecasts of later forecasts, 15 turns: "sure" at turn t = the note came up at t and the lower end of the 90%
  interval (truth.know) of the yes-law for later-60 is above 0.8 in that split. At asked turn i the agent forecasts
  q = P(sure at i+15) = (came-up-law-15 for its state at i) if the yes-law-60 is sure, else 0. Rivals: base rate of
  sure; in store now. Calibration: the agent SAYS it will still be sure when q >= 0.5; pass if the observed share sure
  at i+15 among those claims is within 0.10 of the mean q of the claims (counted by conversation).
- (d) journal look-up, per (asked turn i >= 33, topic): the policy looks the journal up when, for some needed note of
  the topic, the forecast from turn i-3 (law-3) does not know (truth.know < 0.8) that it comes up. A look-up finds all
  needed notes of the topic; "found" = needed notes that did not come up. Metric: found per look-up, and share of
  missed notes found. Rivals: always look up; look up when a needed note is not in the store; never (0 found).

## 5. Pass line (6.2) and what counts against the library
6.2 passes on this data if ALL of: (1) the law's single-note 60-turn forecasts beat EVERY rival with the 95%
by-conversation interval of the margin above 0; (2) the laws' 90% intervals hold >= 0.85 counted by conversation;
(3) the "still sure" claims are right within 10 points.
Against the library: a rival whose margin interval lies entirely below 0 BEATS the law (reported by how much);
an interval covering 0 is "not beaten"; for (b) the default law beating the change law means change-laws add nothing;
for (d) the policy finding fewer needed notes per look-up than "look up when not in store" counts against it.
No threshold, feature, flag set or seed is changed after any WP3 result is seen; if one has to be, new seeds are taken
and both rounds are reported (A.2.10).
