# WP1 experiment sanity gate (docs/EXPERIMENT_SANITY_GATE.md), process checks only

Added after the pre-registration (b8170d9); it changes no case, draw, pass line or count, only refuses malformed units.

1. Known-answer canary: (a) tests/test_by_unit.py (A.8 known answers, equal to e2_time.by_conversation); (b) before the
   real E1 run, wp1_e1_real.py is run through the same Library/PeTTa path on a canary collect dir where every change
   equals v0 (new == old): Retest must then hold on >= 85% and the side-by-side link must be 200 of 200.
2. Per-unit structural check: wp1_collect_real.check() refuses to write a stretch whose base/running/asked arrays are
   not complete, where no note is shown on any turn, or where an empty-reply turn is labelled.
   wp1_e1_real / wp1_e2_real refuse a library answer that is None for more than 0 Retest questions (reported, not skipped).
3. Failure modes: base = list of note ids per turn (silent failure: all empty -> recall off); running[w] = 90 turns per
   change (silent failure: identical to base for all 14 changes -> flag not applied); asked = bool per pair (silent
   failure: all False); ledger truth = (s, c) with 0<c<1 (silent failure: None or c==0 -> unevaluated library call).
4. Pilot: Experiment 0 on s-20261028 first, wall time and check() reviewed, before the other 11.
5. Ledger of checks: results/wp1/CHECKS.md (filled as each ran: expected vs observed).
