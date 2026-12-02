# t-2026-12-02-wmtm-m04-e07-contradictions: result 1

## Summary

You asked for M-04 (contradictions in the store) and E-07 (a later correction supersedes the earlier statement), both behind flags that are off by default. Both are built. With `contradiction_resolution` on, wmtm keeps one belief per conflict key: the higher-confidence side stays (its confidence x contradiction_penalty 0.5), the other is refused or evicted and logged in the forgetting log with reason `contradiction`. With `statement_corrections` on, a later statement ("make that the 14th", or a restated date/time/number in the same or next note) removes the earlier one before recall, logged as `superseded-by-correction`. Tests (a)-(f) pass, the GAP-6 strict xfail is flipped, the full suite passes (1746 passed), and with the flags off the replay fixtures are byte-identical to main.

Idea from Khellar Crawford's Parser Clerk (built from scratch in wmtm; no Clerk code copied).

Open: the shadow replay on copies of live data found nothing to resolve (0 conflict keys, 0 corrections), because the live config never admits "unlikely:" items and the journal has no "make that" corrections. So the live numbers show only that nothing correct was dropped; they don't show the feature catching real contradictions. One assumption: recalled items count as confidence 0.8 (`contradiction_recalled_confidence`), which is not in the design.

## Base
origin/main 12d6b99 (Merge PR #73, includes M-03), as the order asks. The hive's accept message reported base 7c53db1; the branch is cut from 12d6b99. Branch hive/t-2026-12-02-wmtm-m04-e07-contradictions in omegaclaw/m04/wmtm-wt: 8bda09e (Do 1), f198413 (Do 2), eddf380 (README flags), 98e412b (E-07 narrowed). Not pushed.

## Do 1: M-04 (wmtm/contradiction.py, orchestrator._resolve_contradiction)
- Conflict keys: text without a leading "unlikely: " (lower case, single spaces), and the provenance goal without an outer (Not ...). Polarity: provenance polarity, else "unlikely:" prefix, else Not-goal.
- In _admit_derived after the skip/trivial guards: same key, opposite polarity -> the higher confidence stays (ties: the resident). Candidate loses: refused, a forgetting-log record with reason "contradiction", and the kept derived resident gets x0.5. Candidate wins: residents evicted (forgetting log, reason "contradiction", utility record dropped), candidate confidence x0.5. Counts in orchestrator.contradiction_n, last 200 in contradiction_log (ids and hashes only).
- ForgetRecord.reason, serialized only when non-empty, so old logs load and new flag-off logs are unchanged.
- Flags: contradiction_resolution (bool, false), contradiction_penalty (0.5, design s10), contradiction_recalled_confidence (0.8, ASSUMPTION).

## Do 2: E-07 (wmtm/corrections.py, api._ensure_journal_ready)
- Notes split into statements (semparse_sentence.sentences). Keyed statement: "<det> <subject> <is|are|was|were|will be> <on|at|in|by|until|from> <value>", key (subject, preposition), value kind date/time/number/other.
- Supersession only within the same or the next note (journal order). A "make that <value>" (optionally after no/sorry/actually) rewrites the latest earlier keyed statement of the same kind as the full corrected statement, so the new value is recalled and can be parsed and proved. A plain restatement supersedes only date/time/number values (guard against coarse keys, see shadow). Superseded statements are removed from the note text before recall; a note left empty is dropped. Deterministic, no model calls. Log: cluster id, statement index, sha256[:12], superseding cluster/statement, reason.
- Flag: statement_corrections (bool, false).

## Tests
- (a) test_m04_contradiction.py::test_a_recalled_x_refuses_unlikely_x
- (b) ::test_b_higher_confidence_derived_stays_one_per_key and ::test_b2_lower_confidence_resident_is_evicted
- (c) test_e07_corrections.py::test_c_make_that_correction_next_note, ::test_c_same_note_keeps_other_statements, ::test_c_api_flag_on_only_new_value (through WMTM._ensure_journal_ready; the 12th is not recalled)
- (d) test_design_s12_gapcheck.py::test_s12_4_recall_never_admits_superseded passes unchanged
- (e) test_s7_1d_contradicting_lower_confidence_derived_belief_is_evicted: strict xfail marker removed, passes with the flag on (same commit 8bda09e)
- (f) flag off: synthetic replay fixtures through main 12d6b99 and HEAD, fresh and single mode, 17 steps each, diff empty, result sha identical (obs/flagoff_replay.txt, obs/flagoff_replay.py); plus flag-off unit tests in both files
- Extra: coarse-key guard, different keys/kinds untouched, far correction ignored, reason survives snapshot.
- Full suite with pytest's default temp dir: 1746 passed, 72 skipped, 3 xfailed, RC=0 (obs/tests_full_final.log).

## Shadow replay (copies only; evidence in /srv/hive-evidence/t-2026-12-02-wmtm-m04-e07-contradictions)
- Copies: journal.metta (sha256 18a446f176dd, 8461 clusters after note-level supersession), _wmtm_state.json (59 residents), pc_shadow admit.json (126 results) and admit logs. The live files were only read once to copy them.
- M-04: 0 conflict keys, 0 refused, 0 evicted. 0 negative-polarity residents, 0 negative results in admit.json (live flags do not enable the "unlikely" mode). All 15 older state snapshots also show 0 conflict keys.
- E-07: 6 keyed statements (all value kind "other"), 0 "make that" corrections, 0 corrections applied, before and after narrowing. In the first version (any kind, any distance) the 6 keyed statements showed that free-text values under the same coarse key are different facts; the narrowing (98e412b) is the useless-if guard.
- Spot-checks: 10 by id (6 keyed + 4 near-misses with a value-like phrase), verdicts in obs/spotcheck.tsv: 10/10 correctly kept. Wrong drops: none.

## Not done / limits
- No real contradictions or corrections exist in the live data, so recall of the feature on live data is unmeasured.
- E-07 recognises only the narrow statement shape above; other wordings of corrections are left as they are (no drop).
- No live change; flags not set anywhere.
