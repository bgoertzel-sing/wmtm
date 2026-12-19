# WP5, Experiment 4 with decisions: pre-registration

Task t-2026-12-19-selfpln-wp5-season. Written 19 December 2026 and committed before any season was run (A.2 rule 5).
Once committed, any change to it goes in "Deviations" at the end, with the time and the reason. lib_selfpln.metta is not changed.

## Question (document 6.4)
In a season of forty changes, some declared wrongly and some taken back later, does the agent keep track of the newest
version (do its 90% intervals keep holding), and does it decide well which changes to keep, using only what the library says?

## Seasons
- 12 seasons (the order asks for at least 10; the 2 extra are in case one fails structurally; all 12 are reported).
- Each season is a chain v0..v40. v0 = default flags. Each step is one of:
  - an ordinary change: one flag set to another value from SPACE, as in e4_season.season() (seed 500+s);
  - a take-back, with probability 0.15 from step 3 onward: the flags of a version 2..5 steps back, under a new name, linked to the version before it.
- Conversations: 20 new seeds, 700..719 (not used in any earlier run). Every version goes through every conversation
  from the start (same TURNS=120 and FIRST=40 as part one).
- Per season, the conversations are split at random 10/10 (rng 20261219+s) into an evidence half, where verdicts come from,
  and a score half, never seen by any method. Truth for version v = rate of needed notes in view on the score half.
- The decisions are scored, not applied: every method faces the same chain, so all methods are compared on identical
  changes (disclosed design choice: applying decisions would give each method its own chain, which costs more runs than we can afford).

## Declarations (wrong ones included)
Each change comes with a declaration: "in view untouched" (As old in-view) or nothing. The declaration says untouched when
the changed flag is in UNTOUCHED_CLAIM = {context_max_items, recall_budget, recall_relevance_floor}, and in addition, as a
planted wrong declaration, for 25% of the other changes (coin from rng seed 600+s). It is right if, on the evidence half,
version v and v-1 differ on at most 2% of cases; else wrong. It enters as a report, with the record of this season's earlier
declarations (e3_replays.py pattern): (Implication (Reports (As old S)) (As old S)) Counted r n, plus Being v -> Reports.
The first declaration of a season has no record and does not enter.

## Evidence per change (library; the policy)
As in part one, "library, 25 verdicts per change": a link of 200 evidence cases (same/different), 5 ordinary cases of v,
up to 10 changed cases judged for old and new; plus the declaration. Counted by conversation (A.8, e2_time.by_conversation)
= primary; plain counts = secondary, reported alongside.

## The policy (library outputs only)
Tv = library truth of (Implication (Being v) in-view), Tp = the same for v-1. d = mean(Tv) - mean(Tp), u = 1.64*sqrt(dev(Tv)^2+dev(Tp)^2).
- if d >= -0.01 + u: keep.  if d < -0.01 - u: take back.
- otherwise, once per change: ask 10 more changed cases (old and new), re-ask the library, then keep iff d >= -0.01.
A take-back step counts as a decision too (keep the take-back or not), scored the same way.

## Rivals (same verdict budget where stated)
1. one record, versions ignored (6.4): all verdicts pooled as if one version.
2. new record of 25 each change (6.4).
3. new record of 50 each change (twice the verdicts: the pass line).
4. full replay on the evidence half (6.4; all evidence cases judged).
5. always keep.
6. plain majority: of the 10 (then up to 20) changed cases judged, keep iff new wins >= old wins.
Rivals 1-4 decide with the same rule on means (keep iff mean(v) - mean(v-1) >= -0.01; no extra asks).

## Scoring (6.4)
- Coverage: share of the 40 versions whose 90% interval (library interval; Beta for rivals) contains the score-half rate; per season, pooled, first 20 vs last 20.
- Decisions: a change is good iff truth(v) >= truth(v-1) - 0.01. Right decision = keep good / take back bad. Report accuracy,
  rate lost (sum over kept bad changes of truth(v-1)-truth(v)), caught/missed bad changes, verdicts used.
- Wrong declarations: count, and how many of the bad changes among them the policy caught or missed. Take-backs: count and decisions on them.
- Pooled: means over seasons with bootstrap 95% CI (10000 resamples over seasons, seed 20261219).

## Pass line (all three)
P1 pooled coverage of the policy's 90% intervals >= 0.85 (by conversation).
P2 coverage in the last 20 versions not lower than in the first 20 by more than 0.05 (pooled).
P3 decision accuracy of the policy >= that of rival 3 (new record of 50) pooled; and rate lost not larger.

## What counts against
Coverage < 0.85; coverage falling over the season; policy decisions worse than rival 3 or than always-keep; wrong
declarations whose bad changes are kept more often than bad changes without a declaration (the report record not doing its work).

## Sanity gate (docs/EXPERIMENT_SANITY_GATE)
Canary before the run: a 3-version pilot through the same code path; known answer: a version identical to its parent must
give d≈0 and be kept; a planted version with rate set to 0 on changed cases must be taken back. Each season file is checked
(41 versions, 20 conversations, no NaN) and refused otherwise.

## Deviations
- 2026-12-19 09:16, before any WMTM season data existed (only a synthetic canary): the KB for version v carries only the
  declaration of change v (its Reports pair, with the record of the earlier declarations as a count), not the Reports pairs
  of all earlier changes. Reason: with all of them a question at v20 took 26 s instead of 3 s with the same answer
  (scratch profile), which made 12 seasons x 160 questions infeasible. The record still enters, as the Counted sentence, as in e3_replays.py.
- 2026-12-19 09:20: the canary ran on seasons 0 and 1 with synthetic cases (0 wrong decisions: PASS). Its coverage was low
  (0.20 and 0.45); the canary was about decisions, so coverage there is reported and not gated.

## Post-review note (2026-12-19 13:13Z, after review 1; nothing above is changed)
The 'Conversations: 20 new seeds, 700..719 (not used in any earlier run)' line is wrong. WP7 ran conversation seeds 701-724 through the same generator (results/wp7/lives/fork_701..724), so 19 of the 20 (701-719) were used before; only 700 is new. The WP5 policy, rivals, thresholds and pass lines were not set from WP7 outputs. Disclosed in REPORT.md 'Corrections after review 1'.
