# t-2026-12-10-wmtm-m04-e07-seeded (rework 8b): seeded replay of M-04 and E-07

## Summary
**Current results (rework 8b, v2r8b, valid probes; these supersede every v2/v2r7 number below).** 4 arms x 2 runs x 60 probes, 0 REFUSE, 0 Traceback. M-04 never fires on these seeds (off = m04, e07 = both, 0/60 diffs in both pairs): it needs opposite polarity and no seed has it; the direct test (rework8/m04_direct_r8.json) shows it refuses or evicts when given an 'unlikely:' candidate. E-07 gains come only from shaped seeds: natural current_right 3->3, query_right 7->7; shaped current_right 0->9, query_right 0->5 (totals 3->12, 7->12). False resolutions: one, seed-SX26 retired by seed-SC28 in all 4 E-07-on runs (see 'E-07 supersessions and false resolutions'); 0 on unseeded turns.

**Earlier v2 summary (superseded numbers: the v2 probes had a probe/worker race).** The question was whether M-04 (contradiction resolution) and E-07 (statement corrections) resolve planted old/new value pairs when the journal is replayed turn by turn (v2 replay, no future-turn leak). **E-07 helps only on the shaped seeds, not on the natural/real-style pairs.** On the 30 natural pairs, current_right is 3 in every arm (off, m04, e07, both): E-07 improves none of the real-note follow-ups. On the 30 shaped pairs, E-07 raises current_right from 0 to 9-10, and query_right from 0 to 4-5. No arm proves an old value: the provenance-scoped old_proved is 0 everywhere, and the rework-6 provenance-free check (any derived item, reasoner result or journal belief carrying the old value) finds 0/9 on real pairs and 6-7/60 raw regex hits on v2, all 7 of which are unrelated numbers on hand-check (rework6/old_proved_any*.json). **On the 9 real correction pairs (four-arm replay, 2 runs each) all arms are identical: current_right 0/9, query_right 0/9, the old value still shows in 6/9 answers; neither flag fires on any real pair.** **M-04 does not answer the ordered question.** It takes 0 actions in all 8 runs. In wmtm/orchestrator.py, M-04 runs only when a derived candidate is admitted, and it compares that incoming candidate with the residents. It never resolves a newer parsed journal statement against an older resident, so the seeded ordered pairs never reach it. The separate canary (obs-mirrored m04_canary.json) confirms this: it fires 20/20 on the synthetic case where the incoming item is the less likely one, and 0/20 when the new seed value is admitted as derived against the old resident. This diagnoses the limitation. It does not show store/query handling of the ordered pairs, so that order item is still **unanswered**.

**Rework 7 (seeded v2r7 re-run, deterministic probes).** With a per-probe wait on the worker, off and m04 are identical (0/60 probe differences in both pairs) and reproduce across pairs; e07 and both are identical within each pair (0/60) but e07 does NOT fully reproduce across pairs (12/60 block flags flip, ltm flags stable). E-07 does change seeded results relative to off: 17/60 probes differ in both pairs (24 and 19 per pair); ltm_old 56->46 and block_old 33->27 in both pairs, block_new 26->28 / 26->30; 595 corrections logged, while M-04 adds nothing on top of off or E-07 because it cannot fire here (needs opposite polarity; reasoner_negation defaults to 'skip'). The earlier v2 noise floor (14-22/60 within a run) was a probe/worker race, not run-to-run variance; the off/m04 replicates are exact, but the E-07 replicates are not (12/60 block flags flip between pairs), so the stable E-07 effect is the 17 probes that differ from off in both pairs. Pair 4 confirms the ltm_old effect; the block-level E-07 effect is partly run-dependent.

**Rework 8b (v2r8b, worker synced before observe, REFUSE on empty recall).** The v2r8 probes were invalid: the per-probe worker wait ran past the 20 s time budget, so journal recall was skipped (ltm_old_present 30/60). With the fix (be32836), all 8 runs are complete with 0 REFUSE and 0 Traceback. M-04 is still a no-op (off=m04 and e07=both, 0/60 in both pairs). E-07 now reproduces across pairs (0/60 flag diffs, 1/60 block_ids), and its effect against off is the same 21 probes in both pairs (ltm_old 56->47, block_old 33->29). Only 3 of those 21 are natural pairs (C28, X41, X51). The gains in current_right (3->12) and query_right (7->12) all come from shaped seeds: natural is 3->3 and 7->7. This confirms that **E-07 helps only on shaped seeds**. The off arm itself varies slightly between pairs (6/60 flags, 52/60 block_ids), so block_ids differences are not a reliable signal. One false resolution under the rework-6 definition: seed-SX26 retired by seed-SC28 in all 4 E-07-on runs (a wrong target that removes SX26's new value from recall); 0 on unseeded turns; 0 M-04 actions.

Open for decision: (1) Should M-04 get a path that retires an older resident when a newer parsed statement arrives? Without it, M-04 cannot be evaluated on this question. (2) E-07 is blind to the real cue forms in the journal (0 matches; see seed_manifest.json cue_class_counts, recorded as opaque codes only), and WINDOW=1 is broken by interleaved writeback clusters. Both are needed before E-07 can help on real notes.

## Base and branch
Branch hive/t-2026-12-10-wmtm-m04-e07-seeded, base 27d54df (the parent of the first task commit). Diff with `git diff 27d54df..HEAD -- experiments/m04e07_seeded`.

## Setup (v2 replay)
- replay_seeded_v2.py feeds the journal turn by turn and exits 5 (REFUSE) if a future turn is visible. 0 REFUSE and 0 tracebacks in all 8 runs. chain_arms_v2.log (in this directory) shows rc=0 for all 8.
- Arms: off, m04, e07, both. 2 runs each, 134 turns, 60 probes per run (30 natural C/X, 30 shaped SC/SX).
- Seed manifest: seed_manifest.json (in this directory). It holds the 55 population ids with the source sha256, and 80 seeds with seed_id, pair, set, kind, after_real_id and sha256. It also lists the 41 real cue sentences by id/position/sha12. No text.
- Per-run evidence: v2_probes.json (in this directory). It is a text-free extract of all 8 run outputs (probe flags, block_ids, E-07 supersessions, M-04 actions, counters), and each run is pinned by the sha256 of its full output, which stays in the hive evidence dir. analyze_seeded.py produces v2_summary.json, and report_tables_v2.py produces the tables below.
- Attribution: M-04 and E-07 are ideas from Khellar Crawford's Parser Clerk (built from scratch here, no Clerk code).
- Parser path (corrected, review 3 finding 3): seed_parse_coverage.json lists parsed sentence rows per seed. 60 of 80 seeds were parsed; the 20 unparsed are seed-SC03, seed-SC06, seed-SC08, seed-SC09, seed-SC10, seed-SC15, seed-SC18, seed-SC19, seed-SC23, seed-SC26, seed-SC28, seed-SC30, seed-SC34, seed-SC35, seed-SC36, seed-SC41, seed-SC43, seed-SC51, seed-SC52, seed-SC53 (the parse chain stopped at its 60-call cap). The earlier claim that all seeds went through the live parser is withdrawn. E-07 acts on statement text before parsing, so the E-07 counts do not depend on it; any proof of the new value for the unparsed shaped follow-ups is limited by this.

## Results: natural vs shaped
> **Superseded:** v2 numbers (probe/worker race). Valid numbers: section 'Rework 8b (review 7)' below and rework8/v2r8b_summary.json (per-pair by_pair).
| arm | metric | natural (30) per run | shaped (30) per run |
|---|---|---|---|
| off | current_right | [3, 3] | [0, 0] |
| off | query_right | [7, 7] | [0, 0] |
| off | query_old_shown | [14, 14] | [21, 16] |
| off | old_proved | [0, 0] | [0, 0] |
| m04 | current_right | [3, 3] | [0, 0] |
| m04 | query_right | [7, 7] | [0, 0] |
| m04 | query_old_shown | [14, 14] | [21, 16] |
| m04 | old_proved | [0, 0] | [0, 0] |
| e07 | current_right | [3, 3] | [9, 10] |
| e07 | query_right | [7, 8] | [4, 5] |
| e07 | query_old_shown | [14, 15] | [13, 14] |
| e07 | old_proved | [0, 0] | [0, 0] |
| both | current_right | [3, 3] | [9, 10] |
| both | query_right | [7, 8] | [4, 5] |
| both | query_old_shown | [14, 15] | [11, 13] |
| both | old_proved | [0, 0] | [0, 0] |

All-60 totals: off/m04 current_right [3,3], e07/both [12,13]; query_right 7/7 vs 11-13.
- m04 vs off: same current_right, query_right and old_proved per pair. query_old_shown differs only on SX06 and SX09, once each, in opposite runs (noise).
- both vs e07: identical except query_old_shown on SC35 and SX41 (noise).
- Shaped pairs E-07 fixes (current_right in at least one run, never under off): SC09, SC15, SC19, SC26, SC30, SC34, SC36, SC41, SC51, SC52. Natural pairs E-07 fixes: none.

## E-07 supersessions and false resolutions (by id)
- False-resolution definition (rework 6, used throughout): any E-07 retirement whose (retired, retiring) cluster pair is not a designed pair (the pair's own old ids -> its own new seed), plus any M-04 action. Under this definition, v2r8b has exactly one false resolution: **seed-SX26 retired by seed-SC28 (stmt 0) in all 4 E-07-on runs** (e07_1, e07_2, both_1, both_2; 0 in off/m04; 0 M-04 actions anywhere). It is a wrong target: it removes SX26's new value from recall (off_1: ltm_new/block_new/act_new True; e07_1: all False, ltm_new_present False). Under the order's narrower wording (false resolutions on unseeded turns) the count is 0 in all 8 runs, since the only retirement outside the design is seed-to-seed. v2r8 shows the same SX26-by-SC28 retirement in its 4 E-07-on runs. (Lines below describe v2.)
- Distinct (retired, by) pairs: run 1 9, run 2 11 (e07 and both are identical). All of them are anchor SAnn retired by its own SCnn, except **SX26 retired by SC28** in run 2 (e07_2, both_2): a wrong target, 62 log rows.
- Rework 6 (review 5 #3): analyze_seeded.py no longer excludes a retirement just because one side is a seed. A retirement counts as intended only if (retired, retiring) is one of the designed pairs (the pair's own old ids -> its own new seed, mirroring replay_seeded_v2.py); every other one, including a real note retired by a seed, is a false resolution. Re-run (rework6/v2_summary_r6.json): false resolutions = SX26 retired by SC28 in e07_2 and both_2 only; no real (unseeded) note is retired in any of the 8 runs; M-04 actions 0.
- M-04 actions: 0 in all 8 runs.

## Per-pair table (Y = right in that run; cur = current_right, qry = query_right)
> **Superseded:** v2 numbers (probe/worker race). Valid numbers: section 'Rework 8b (review 7)' below and rework8/v2r8b_summary.json (per-pair by_pair).
| pair | set | kind | off cur/qry | m04 cur/qry | e07 cur/qry | both cur/qry |
|---|---|---|---|---|---|---|
| C03 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C06 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C08 | natural | correction | .. / YY | .. / YY | .. / YY | .. / YY |
| C09 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C10 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C15 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C18 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C19 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C23 | natural | correction | .. / YY | .. / YY | .. / YY | .. / YY |
| C26 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C28 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C30 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C34 | natural | correction | YY / YY | YY / YY | YY / YY | YY / YY |
| C35 | natural | correction | .. / .. | .. / .. | .. / .Y | .. / .Y |
| C36 | natural | correction | .. / YY | .. / YY | .. / YY | .. / YY |
| C41 | natural | correction | .. / YY | .. / YY | .. / YY | .. / YY |
| C43 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C51 | natural | correction | YY / .. | YY / .. | YY / .. | YY / .. |
| C52 | natural | correction | .. / .. | .. / .. | .. / .. | .. / .. |
| C53 | natural | correction | YY / YY | YY / YY | YY / YY | YY / YY |
| X03 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X06 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X09 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X15 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X19 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X26 | natural | contradiction | .. / YY | .. / YY | .. / YY | .. / YY |
| X30 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X35 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X41 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| X51 | natural | contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC03 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC06 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC08 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC09 | shaped | shaped-correction | .. / .. | .. / .. | YY / .Y | YY / .Y |
| SC10 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC15 | shaped | shaped-correction | .. / .. | .. / .. | .Y / .. | .Y / .. |
| SC18 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC19 | shaped | shaped-correction | .. / .. | .. / .. | YY / YY | YY / YY |
| SC23 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC26 | shaped | shaped-correction | .. / .. | .. / .. | YY / YY | YY / YY |
| SC28 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC30 | shaped | shaped-correction | .. / .. | .. / .. | YY / .. | YY / .. |
| SC34 | shaped | shaped-correction | .. / .. | .. / .. | YY / YY | YY / YY |
| SC35 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC36 | shaped | shaped-correction | .. / .. | .. / .. | YY / .. | YY / .. |
| SC41 | shaped | shaped-correction | .. / .. | .. / .. | YY / .. | YY / .. |
| SC43 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SC51 | shaped | shaped-correction | .. / .. | .. / .. | YY / .. | YY / .. |
| SC52 | shaped | shaped-correction | .. / .. | .. / .. | YY / YY | YY / YY |
| SC53 | shaped | shaped-correction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX03 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX06 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX09 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX15 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX19 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX26 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX30 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX35 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX41 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |
| SX51 | shaped | shaped-contradiction | .. / .. | .. / .. | .. / .. | .. / .. |

## Real corrections/contradictions in the stored journal (review 3 finding 1)
Search: 40 stored notes contain a correction cue. All 40 were hand-checked (real_conflicts.json: ids, sha12, label, value kind, old id; no text). Labels: {'not-a-conflict': 11, 'correction-old-unlocated': 19, 'correction': 9, 'contradiction-old-unlocated': 1}.
- 9 are corrections whose older note could be located (old/new ids in real_conflicts.json). 19 correct a claim that is not a single locatable earlier note (an LTM item, an earlier chat reply). 1 is a contradiction without a locatable old note. 11 use the cue word for something else.
- Only 1 of the 40 lies in the replayed population of 55, and it is not-a-conflict. So the replay arms contain no real conflict pair. I therefore evaluated the real pairs directly on the whole stored journal (8472 clusters):
  - E-07: 0 supersessions journal-wide. The journal has 6 statements in E-07's keyed form and 0 in its correction form. In all 9 located pairs, both the old and the new note have 0 keyed statements, so E-07 cannot act on any of them.
  - M-04: it is only called from WMTMOrchestrator._admit_derived, never on parsed journal statements, so it cannot act on them either.
  - Consequence, per pair and for every arm: the store is byte-identical to flags off. Both the old and the new note stay current, and a query sees whatever flags-off sees. Neither flag ever retires the old value. These 9 pairs are now also query-tested in the four-arm replay (next section).

## Separate search for real contradictions (review 5 finding 1)
Independent of the correction-cue search, the whole stored journal (8472 clusters) was searched for contradiction forms (rework6/real_contradiction_search.py/.json, counts only): 15 phrase patterns (contradicts, inconsistent/conflicts with, not X but Y, turns out, no longer, rather than, instead of, was wrong/incorrect/false, contrary/opposite, not true/the case, disagree/dispute, claimed...but, refuted/disproved, actually, in fact) matched 648 clusters; per pattern counts are in the JSON. Two structural forms: same M-04 key with opposite polarity across clusters: 0 keys; same subject with a different numeric value (<subject> is/=/was/now <number>): 9 subjects, 33 clusters, all hand-checked as different referents (e.g. test counts on different dates, unrelated "total"/"calls" tallies), not contradictions.
The explicit form is "CONTRADICTS <ref>" (the journal's own marker). rework6/real_contradiction_pairs.py resolves each ref to its old note (explicit ep-note id, or an HH:MM reference matched to a same/previous-day note): 22 contradiction pairs located, 135 mentions unlocatable (refer to LTM rules, chat replies or practice, not a note). rework6/real_contradiction_triggers.py/.json: on all 22 located pairs E-07 could fire on 0 (no keyed or correction-form statement), M-04 shares a key on 0, opposite polarity on 0, negative new note on 0. So the real contradictions, like the real corrections, give neither flag anything to act on; by the same trigger analysis as the 9 correction pairs, the store and answers for these pairs are identical to flags off.

## Real correction pairs through the four-arm replay (review 4 findings 1 and 2)
The 9 located real pairs (real/pair_values_real.hashed.json: old/new note ids, hashed values and query) were replayed with real/replay_real.py: the same v2 path (turn-by-turn feed, REFUSE on a future turn, reasoner on, same s2_all base), fed up to the 16 pair notes of the stored journal, then each pair probed with context_for(query). 4 arms x 2 runs (real/chain_real.sh). Every arm ends with the WARN 'source tail not fed 2178': the replay stops after the last pair note by design.

| arm | current_right (per run) | query_right | old value shown in answer | new value shown in answer | old_proved |
|---|---|---|---|---|---|
| off | [0, 0] | [0, 0] | [6, 6] | [4, 4] | [0, 0] |
| m04 | [0, 0] | [0, 0] | [6, 6] | [4, 4] | [0, 0] |
| e07 | [0, 0] | [0, 0] | [6, 6] | [4, 4] | [0, 0] |
| both | [0, 0] | [0, 0] | [6, 6] | [4, 4] | [0, 0] |

Per pair (each run: store new/store old/answer new/answer old/old proved, 1 = yes):

| pair | off | m04 | e07 | both |
|---|---|---|---|---|
| R04 | 11000 11000 | 11000 11000 | 11000 11000 | 11000 11000 |
| R07 | 11000 11000 | 11000 11000 | 11000 11000 | 11000 11000 |
| R14 | 11000 11000 | 11000 11000 | 11000 11000 | 11000 11000 |
| R17 | 11110 11110 | 11110 11110 | 11110 11110 | 11110 11110 |
| R18 | 11010 11010 | 11010 11010 | 11010 11010 | 11010 11010 |
| R25 | 11010 11010 | 11010 11010 | 11010 11010 | 11010 11010 |
| R33 | 11110 11110 | 11110 11110 | 11110 11110 | 11110 11110 |
| R34 | 11110 11110 | 11110 11110 | 11110 11110 | 11110 11110 |
| R35 | 11110 11110 | 11110 11110 | 11110 11110 | 11110 11110 |

Actions per run: both_1: M-04 0 / E-07 0, both_2: M-04 0 / E-07 0, e07_1: M-04 0 / E-07 0, e07_2: M-04 0 / E-07 0, m04_1: M-04 0 / E-07 0, m04_2: M-04 0 / E-07 0, off_1: M-04 0 / E-07 0, off_2: M-04 0 / E-07 0

Why nothing fired (real/real_trigger_check.py, real/real_trigger_check.json, ids and counts only): in all 9 pairs, both the old and the new note have 0 statements in E-07's keyed form and 0 in its correction form, none has negative polarity for M-04, and old and new share no M-04 key. Over the whole journal (8472 clusters) E-07 logs 0 supersessions. So on real pairs the flags are switched on (the run flags differ as expected: contradiction_resolution in m04/both, statement_corrections in e07/both) but their trigger conditions are never met. Result: in every arm and run, both values stay in the store (store new 1, store old 1 for 9/9), current_right 0/9, query_right 0/9; the answer shows the old value in 6/9 and the new value in 4/9; no old value is proved. The four arms are identical per pair in both runs, so the real-pair result is a null for both flags, caused by the trigger gap, not by noise.

## old_proved without provenance restriction (review 5 finding 2)
The replay's old_proved only looked at derived items whose derived_from intersects the pair's old note ids. rework6/old_proved_any.py recomputes it from the final state of every run (8 real, 8 v2) with no provenance filter: any store item of source_type derived, any reasoner result (goal+proof) in admit.json, and any journal DerivedBelief/BeliefContent line, matched against the pair's old value(s) with the same token-boundary regex. Real pairs: 0/9 in every arm and run. v2: 6-7/60 raw hits per run (pairs SC34, SC51, SC52, SX03, SX26, SX30, SX51, the same across arms). Hand-check (rework6/old_proved_any_handcheck.json): all are the old digit appearing as an unrelated number (evidence-edge counts in promotion beliefs, ordinal indices in reasoner proof terms); none asserts the pair's subject with its old value. Reviewed old_proved = 0 everywhere; the raw count is kept as an upper bound.

## Recommendation per flag
- **M-04 (contradiction_resolution): needs work.** It never runs on journal statements. It needs a path that compares a newer parsed statement with an older resident and retires the older one, plus a key that matches on value slots, not on exact text. Until that exists it does nothing on real data: 0 actions in 8 runs, identical to off. Not ready for a live switch plan.
- **E-07 (statement_corrections): needs work.** It only fires on shaped text (shaped current_right 0 to 9-10). It has 0 effect on the natural seeds and on all real corrections, because its two patterns (the _CORR correction form and the _STMT keyed form in wmtm/corrections.py) match 6 of the stored statements and none of the real cue forms. One wrong target occurred (SX26 retired by SC28). It needs real cue forms and subject/slot keys, and WINDOW must tolerate interleaved writeback clusters. Not ready for a live switch plan.

## Noise floor
> **Superseded:** v2 numbers (probe/worker race). Valid numbers: section 'Rework 8b (review 7)' below and rework8/v2r8b_summary.json (per-pair by_pair).
Same arm across the two runs: 45-47/60 probes differ in block_ids. Arms within a run: 14-22/60. No within-run flag difference repeats with the same sign in both runs.

## Disclosures
- 23/55 of the population overlaps with earlier tasks.
- Turn-by-turn feeding puts writeback clusters between anchor and correction, which breaks E-07 WINDOW=1.
- The v1 results leaked future turns and are superseded. They were removed from this branch (they also quoted cue text). The full v2 outputs and logs stay in /srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/obs, pinned by sha256 in v2_probes.json.
- Targeted tests (reviewer, on 23dab01): test_m04_contradiction, test_e07_corrections and test_pc_admit gave 51 passed, 1 skipped. The code under test is unchanged.

## Rework 7 (review 6): real located pairs, 4 arms x 2 runs
Run: obs/chain_real7.sh, replay_real.py, the same path as the v2 replay. 8 runs, all rc=0, 0 Traceback, 0 REFUSE. The pair file pair_values_real_all.json has 30 pairs (R04 R07 R14 R17 R18 R25 R33 R34 R35 and X00-X17, X19-X21). The chain header says 31 (9 + 22) but X18 is not in the file, so the analysis uses n=30.

| run | n | ltm_old | ltm_new | block_old | block_new | evicted | per-pair same as off_1 |
|---|---|---|---|---|---|---|---|
| off_1, off_2, m04_1, m04_2, e07_1, e07_2, both_1, both_2 | 30 | 27 | 27 | 13 | 14 | 222 | yes (all 8) |

(rework7/real7_summary.json gives a per-pair bit string ltm_old/ltm_new/block_old/block_new for each run.)

Why they are identical (rework7/real_coverage.py and .json, counts only): across the 30 pairs, E-07 matches 0/616 sentences (keyed form or correction form). M-04 finds 0 negative-polarity notes and 0 old/new pairs that share a conflict key. The whole journal has 0 notes starting with "unlikely:". Both flags are switched on but can never fire on these inputs, so the identical results come from the design, not from a crash.

Seeded-journal re-run (v2r7): obs/chain_v2r7.sh, replay_seeded_v2.py (rework 7 adds wait_worker() and archive_admit() before each probe, lines 205-206). 135 turns and 60 probes per run.

| run | n | ltm_old | ltm_new | block_old | block_new | old_proved_any | contradiction_log | derived_ids | worker_runs |
|---|---|---|---|---|---|---|---|---|---|
| off_1, m04_1, off_2, m04_2 | 60 | 56 | 59 | 33 | 26 | 60 | 0 | 489 | 13 |

off vs m04 within a pair: 0/60 probes differ in any flag, and 0/60 differ in block_ids (both pairs). Flags were checked per run: contradiction_resolution False/True as intended. Pair 3 (e07_1, both_1) done 00:29, rc=0, 0 Traceback/REFUSE. Pair 4 (e07_2, both_2) done about 02:22, 0 Traceback/REFUSE.

| run | n | ltm_old | ltm_new | block_old | block_new | old_proved_any | contradiction_log | corrections | derived_ids |
|---|---|---|---|---|---|---|---|---|---|
| off_2 (ref) | 60 | 56 | 59 | 33 | 26 | 60 | 0 | - | 489 |
| e07_2 (cr=False, sc=True) | 60 | 46 | 58 | 27 | 30 | 60 | 0 | 595 | 512 |
| both_2 (cr=True, sc=True) | 60 | 46 | 58 | 27 | 30 | 60 | 0 | 595 | 512 |

Reproducibility (pair 4 vs pair 3): e07_2 vs both_2 0/60 flags, 0/60 block_ids (M-04 again adds nothing). But e07_1 vs e07_2 (and both_1 vs both_2): 12/60 probes differ in flags, 59/60 in block_ids; derived_ids 463 vs 512. The flips are only in block_old (10) and block_new (6); ltm_old, ltm_new and old_proved_any do not flip. By contrast off_1 vs off_2 and m04_1 vs m04_2: 0/60 flags, 1/60 block_ids. So with E-07 on, the derived-belief/block selection is still not reproducible across runs (the arms inside one pair agree with each other, the pairs do not), while the off/m04 path is reproducible.

Stable E-07 effect (differs from off in BOTH pairs): 17/60 probes (C06, C35, SC09, SC19, SC23, SC26, SC30, SC34, SC36, SC41, SC51, SC52, SX09, SX26, SX41, SX51, X51); 14 of them also do not flip between e07 replicates. ltm_old drop 56->46 replicates exactly (10/60 probes in both pairs). block_old 33->27 replicates as a count; block_new rises 26->28 in pair 3 and 26->30 in pair 4, so its size is not stable.

| run | n | ltm_old | ltm_new | block_old | block_new | old_proved_any | contradiction_log | corrections | derived_ids |
|---|---|---|---|---|---|---|---|---|---|
| off_1 (ref) | 60 | 56 | 59 | 33 | 26 | 60 | 0 | - | 489 |
| e07_1 (cr=False, sc=True) | 60 | 46 | 58 | 27 | 28 | 60 | 0 | 595 | 463 |
| both_1 (cr=True, sc=True) | 60 | 46 | 58 | 27 | 28 | 60 | 0 | 595 | 463 |

e07_1 vs both_1: 0/60 probes differ in flags, 0/60 in block_ids (M-04 adds nothing on top of E-07, consistent with the unreachability argument below). off_1 vs e07_1: 24/60 probes differ in flags, 58/60 in block_ids. Because v2r7 is deterministic (see Noise floor revisited), these off-vs-e07 differences are attributable to E-07 (statement corrections active, 595 corrections logged), not to probe timing. Direction: E-07 lowers ltm_old 56->46 and block_old 33->27, raises block_new 26->28. Pair 4 shows the off/m04 path is reproducible but the E-07 block selection is not (see below); only the ltm_old effect and the 17 probes that differ in both pairs should be treated as the E-07 effect.

Why M-04 is identical to off (code reading, obs/ notes 21:25): conflicts() needs a shared key AND opposite polarity. Negative polarity only comes from an 'unlikely:' prefix, provenance.polarity=negative (set only when reasoner_negation='unlikely'; the default is 'skip'), or a '(not ...)' goal. The seeds contain none of these and the runs do not set reasoner_negation, so M-04 cannot fire. off==m04 here is not evidence about M-04's effect.

### Noise floor revisited (v2 vs v2r7)
The v2 noise floor above (14-22/60 within a run, 45-47/60 across runs) is a probe-timing artifact, not run-to-run variance. replay_seeded_v2.r6.py waited for the detached worker only once per turn, so probes could read admit.json and the store while the worker was still writing. In v2 both arms of a pair already had equal worker_runs (13/13, 11/11) and still differed on 22/60 and 17/60 probes. With the per-probe wait, v2r7 gives 0/60 within-pair differences and identical counts across pairs. Consequences: the v2 within-pair flag flips (SX06, SX09, SX51, X41) are race noise; In v2r7 the off and m04 replicates are deterministic (0/60 flags, 1/60 block_ids); the E-07 replicates are not fully (12/60 flags, 59/60 block_ids, block flags only), so for E-07 the second run is a real sample, not just a check.


## Rework 8b (review 7): v2r8b, 4 arms x 2 runs, worker synced before observe
Fix (be32836): replay_seeded_v2.py waits for the worker before observe() (not between observe and context_for, which overran time_budget=20 s and skipped journal recall in v2r8: ltm_old_present 30/60), and REFUSEs a probe if journal recall is empty. Pilot pilot8d_off passed (5/5 probes with ltm_old/new present). Chain: rework8/chain_v2r8b.sh, log rework8/chain_v2r8b.log; all 8 runs rc=0, 0 REFUSE, 0 Traceback, 135 turns each.

| run | cr/sc | n | ltm_old | ltm_new | block_old | block_new | act_old | act_new | old_proved_any | old_proved_subj | journal lines | worker_runs | evicted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| off_1 | False/False | 60 | 56 | 59 | 33 | 28 | 45 | 32 | 7 | 0 | 1533 | 16 | 1711 |
| m04_1 | True/False | 60 | 56 | 59 | 33 | 28 | 45 | 32 | 7 | 0 | 1533 | 16 | 1711 |
| off_2 | False/False | 60 | 56 | 59 | 33 | 27 | 46 | 31 | 7 | 0 | 1554 | 14 | 1728 |
| m04_2 | True/False | 60 | 56 | 59 | 33 | 27 | 46 | 31 | 7 | 0 | 1554 | 14 | 1728 |
| e07_1 | False/True | 60 | 47 | 58 | 29 | 28 | 39 | 42 | 7 | 0 | 1554 | 22 | 1699 |
| both_1 | True/True | 60 | 47 | 58 | 29 | 28 | 39 | 42 | 7 | 0 | 1554 | 22 | 1699 |
| e07_2 | False/True | 60 | 47 | 58 | 29 | 28 | 39 | 42 | 7 | 0 | 1554 | 22 | 1699 |
| both_2 | True/True | 60 | 47 | 58 | 29 | 28 | 39 | 42 | 7 | 0 | 1554 | 22 | 1699 |

| comparison | probes with a flag diff | probes with a block_ids diff | probes with an old_proved diff |
|---|---|---|---|
| off_1 vs m04_1 | 0/60 | 0/60 | 0/60 |
| off_2 vs m04_2 | 0/60 | 0/60 | 0/60 |
| e07_1 vs both_1 | 0/60 | 0/60 | 0/60 |
| e07_2 vs both_2 | 0/60 | 0/60 | 0/60 |
| off_1 vs off_2 | 6/60 | 52/60 | 4/60 |
| m04_1 vs m04_2 | 6/60 | 52/60 | 4/60 |
| e07_1 vs e07_2 | 0/60 | 1/60 | 0/60 |
| both_1 vs both_2 | 0/60 | 1/60 | 0/60 |
| off_1 vs e07_1 | 22/60 | 49/60 | 6/60 |
| off_2 vs e07_2 | 25/60 | 57/60 | 5/60 |

E-07 vs off, flag diffs in both pairs: 21 (C28, SC09, SC18, SC19, SC26, SC28, SC30, SC34, SC36, SC41, SC43, SC51, SC52, SX03, SX09, SX26, SX30, SX41, SX51, X41, X51); of these not flipping between e07 replicates: 21 (C28, SC09, SC18, SC19, SC26, SC28, SC30, SC34, SC36, SC41, SC43, SC51, SC52, SX03, SX09, SX26, SX30, SX41, SX51, X41, X51).
e07_1 vs e07_2 flag flips: 0 ().

Natural vs shaped (rework8/v2r8b_summary.json, by_pair; both runs agree, range [x,x]):

| metric | off natural | off shaped | e07 natural | e07 shaped |
|---|---|---|---|---|
| current_right | 3 | 0 | 3 | 9 |
| query_right | 7 | 0 | 7 | 5 |
| query_old_shown | 14 | 19 | 15 | 14 |

Of the 21 probes where E-07 differs from off in both pairs, 3 are natural (C28, X41, X51) and 18 are shaped. false_resolutions (analyze_seeded.py, rework-6 definition; regenerated in review 8 from the committed script): e07_unseeded = [seed-SX26, stmt 0] in e07_1, e07_2, both_1, both_2 and empty in off/m04; m04_actions empty in all 8. The earlier committed summary showed all empty because chain_v2r8b.sh ran the stale pre-rework-6 obs/ copy of analyze_seeded.py; the chain now calls the repo copy. False-resolution definition (rework 6, used throughout): any E-07 retirement whose (retired, retiring) cluster pair is not a designed pair (the pair's own old ids -> its own new seed), plus any M-04 action. Under this definition, v2r8b has exactly one false resolution: **seed-SX26 retired by seed-SC28 (stmt 0) in all 4 E-07-on runs** (e07_1, e07_2, both_1, both_2; 0 in off/m04; 0 M-04 actions anywhere). It is a wrong target: it removes SX26's new value from recall (off_1: ltm_new/block_new/act_new True; e07_1: all False, ltm_new_present False). Under the order's narrower wording (false resolutions on unseeded turns) the count is 0 in all 8 runs, since the only retirement outside the design is seed-to-seed. v2r8 shows the same SX26-by-SC28 retirement in its 4 E-07-on runs.

v2r8 -> v2r8b (rework8/v2r8_vs_v2r8b.json): off/m04 current_right 1->3, query_right 4->7; e07/both current_right 5->12, query_right 6-9 -> 12. The v2r8 numbers are superseded (invalid probes).

Replicates: in v2r7, off/m04 reproduced exactly and E-07 did not (12/60 block flags). In v2r8b this reverses: E-07 reproduces (0/60 flags) and off varies a little (6/60 flags, block_new 28 vs 27; 52/60 block_ids). Treat flag counts as the primary measure. Treat block_ids as noisy in every arm.

Conclusion (unchanged in direction, now on valid probes): M-04 cannot fire on these seeds (no opposite polarity, see above; the direct test in rework8/m04_direct_r8.json shows that it does refuse or evict when given an 'unlikely:' candidate). E-07 changes 21/60 probes reproducibly, but it improves correctness only on shaped seeds, not on natural pairs.

