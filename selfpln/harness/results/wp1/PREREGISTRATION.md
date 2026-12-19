# WP1 pre-registration (t-2026-12-18-selfpln-wp1-real) — first section of the report, committed before any experiment run

Written 2026-12-17 (America/Vancouver) before any Experiment 1 or 2 run on real stretches. Only the determinism check
(order Do 2) has run so far; it does not look at labels or outcomes. Ids, counts and hashes only.

## What is asked
Do the library's intervals hold on a real agent's memory? Experiment 1 (document 6.1) and Experiment 2 (6.2) on the 12
frozen stretches of t-2026-12-18-selfpln-wp1-freeze (s-20261028 ... s-20261124, 120 real user turns each), run on copies
in /dev/shm by selfpln_wmtm/real.py (reasoner off, no LLM, no parse calls, no channels; OVERRIDES in real.py).

## Cases
- Skill: "in-view" (the harness's only skill today): a needed note is among the notes shown on that turn.
- Needed notes: freeze labels/population.jsonl (1085 labels: 41 rule A, 1044 rule B). Two label sets, both reported:
  rule A only, and rule A+B. The 14 empty-reply turns listed in the freeze REPORT.md are excluded.
- Turns: the copy runs the 120 messages; a change is applied at turn 30 (real turn index), outcomes are read from turn 70 on
  (40 turns after the change), as in 6.1.
- Strata reported separately and pooled: exact start (s-20261028, s-20261117) vs rebuilt start (the other 10).

## Experiment 1 (6.1)
- Changes: all 14 entries of selfpln_wmtm.agent.CHANGES, each one entry on top of the frozen flags + OVERRIDES.
- Evidence vs outcome (A.2 rule 6): for each draw, the 12 stretches are split at random into 6 for evidence and 6 for
  outcome. Evidence: 200 old cases of v0, 200 side-by-side cases, up to 20 changed cases judged for both, and 20 judged
  cases for the new-record rival, drawn with replacement from the evidence stretches, exactly as e1_one_change.py does.
- Draws: 100 per change (seed 20261218). Rivals: old record kept; new record with as many verdicts; Crossing.
- Pass line (6.1, unchanged): Retest intervals hold >= 85% on average over the changes, >= 80% for every change, and
  mean Retest width <= 2/3 of the new-record width.
- Counting (CoS note 2026-12-17 19:18): PRIMARY = by stretch (A.8 n_eff, selfpln_wmtm/by_unit.py, unit = stretch, G = number
  of evidence stretches), entered as (Counted k_eff n_eff). SECONDARY = as e1_one_change.py counts now ((Counted k 200)).
  Both reported; the verdict is read off the primary.
- Intervals: 5th-95th percentile over 200 resamplings of stretches (with replacement).

## Experiment 2 (6.2, with the rivals the harness has)
- At every 3rd turn from 30 to 117, a copy is asked with the message of each of up to 20 labelled (turn, note) pairs per
  stretch (the first 20 in population order by pid after exclusions); "came-up" = the note is shown. Lags 3, 15, 30, 60.
- Laws of persistence learned on 6 stretches, tested on the other 6, 100 splits (as e2_time.py).
- Rivals: base rate; whether the note is in the store; came-up now + law; came-up now + 3-turn chain. (The STI/logistic
  and LLM rivals are WP3.)
- Pass line (6.2): single-note forecasts score better (mean log prob) than every rival by a margin that survives stretch
  resampling (5th percentile of the difference > 0); law intervals hold >= 85% with cases counted by stretch (primary;
  every-case counting reported as secondary). The "still sure" part is not run (needs forecasts of forecasts; WP3).

## What counts against the library
Any pass line above missed on the primary count, pooled over the 12 stretches, for either label set. A miss only in one
stratum (exact or rebuilt) is reported as such. Nothing is re-run with changed lines or cases without a new round with new
seeds reported beside the first.

## Reported per stretch
Rates per stretch (v0 in-view rate, per change rate, holds rates) and their spread (min, max, between-stretch SD tau).

## Amendment 1 (2026-12-18 12:50, operator decision relayed by the chief of staff; written before any E1/E2 analysis run)
- Rule B (shared rare 8-word run) is dropped as ground truth for "needed notes": in the operator's check of the 50 drawn
  labels, 32 of 46 rule-B draws only echo the incoming message (mostly file paths), the project-path tag matches 10 of 50,
  and 13 of 50 "user messages" are tool loops or hive-channel text. Every A+B result is VOID and counts toward no pass line.
- Rule A (note id quoted) is the only label set reported, and only as a thin baseline / sanity check, not as a verdict on
  the library. A language-model judge replaces the labels in a later task (not here).
- Consequences fixed now, from label counts only (no outcomes looked at):
  - E1 rule A: unique (turn, note) cases at turn >= 70 exist in 5 stretches only: s-20261117 16, s-20261112 3,
    s-20261122 3, s-20261028 2, s-20261118 1 (25 cases). The evidence/outcome split is therefore over these 5 stretches
    (wp1_e1_real.py: half = 2 evidence, 3 outcome), not 6/6 of 12. E0 collection is only needed on these 5; the other 7
    stretches have no rule-A case at turn >= 70 and are not collected.
  - E2: none of the 20 asked pairs of any stretch carries a rule-A label (0/20 on all 12), so E2 has no rule-A result.
    E2 is reported as VOID (pairs chosen from the A+B population) and is not re-run with new pairs here.

## Amendment 2 (2026-12-18 19:00, rework 1 after review 1 F1; written before any rule-A E2 collection or analysis)
- E2 is run on rule-A pairs as a new round reported beside the first (the "new round" rule above); the first round stays VOID.
- Pairs: ALL unique rule-A (turn, note) pairs per stretch, empty-reply turns excluded, pid order (from label counts only:
  s-20261117 28, s-20261118 4, s-20261112 3, s-20261122 3, s-20261028 2, s-20261119 1 = 41 in 6 stretches).
- Collection: asked phase of E0 only (experiments/wp1_e2_asked_real.py): same start states, same 120 frozen messages on
  default flags, same asked turns 30, 33, .., 117; the 14 running changes are not run (E2 does not use them).
- Analysis: wp1_e2_real.py unchanged (same lags, rivals, seed 20261218, 100 splits, split = half of the 6 stretches).
- Pass line: 6.2's, unchanged. Rule A is a thin baseline (Amendment 1); with 6 stretches and 41 pairs the result is
  reported as such, not as a verdict on the library.
