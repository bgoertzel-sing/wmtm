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
