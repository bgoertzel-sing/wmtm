# t-2026-12-02-wmtm-s2-exit-check: result 1

## Summary

You asked whether the design §12 memory tests pass with every S2 flag on together, and whether the store replay stays healthy. With the config s2_all (27 flags, each set to the value its own task proposed), 18 of the §12 tests pass. 4 fail, and each failure was bisected to a flag combination. 3 more stay xfail as before (GAP-4 default-flags, GAP-7, GAP-8). Of the 4 failures, two are real interactions. **S2X-1:** M-05's age review resets a used derived item's age at 20, so M-03/M-11 never promotes it at eviction. **S2X-3:** with M-02 on, a just-recalled useful note has utility 0, ties background notes on the M-05 composite, and is evicted at age 0. The other two (**S2X-2**) test the active-set writeback, which eviction_writeback replaces by design. No flag combination crashed, so no code fixes were needed. Defaults are byte-identical to main.

The 55-turn replay on copies of the live journal and state stays healthy with s2_all. The store holds 49-59 residents, a turn takes 6.1 s median and 7.8 s p95, STI max is 8.6-17.6, and LTI max is 10-19. With defaults STI reaches 5e39. M-09 embeddings are **off** in the replay: on CPU, the first turn did not finish in 4m38s because no embedding cache was built. The replay produced no contradictions, corrections or promotions, because the reasoner was off and the live data has no "unlikely:" items or corrections, so M-04/E-07 and promotion stay unmeasured on real data. All 55 recall and context top-10 lists changed. Spot-checks of 10 recall swaps: 2 better, 5 same, 3 worse. **Ready for a switch plan:** M-12, M-07 (already on), and M-06 writeback_lti. recall_lti_weight is ready only together with or after M-12. **Need work:** M-05, M-02 and M-03/M-11 (S2X-1, S2X-3; M-05's normalisation and M-02's old counts are still open). M-04/E-07 are built and pass §12 but are unmeasured on real data. M-09 needs a pre-built cache or the time budget.

## Base and commits
- origin/main 6564c90 (includes M-04/E-07 via PR #77). Local merges for the check: 472dd49 = hive/t-2026-12-02-wmtm-m06-lti-recall @4831913 (e2410f8, 8c76999, 3e92695, 4831913); 37af61e = hive/t-2026-12-02-wmtm-m12-attention-growth @12a5264 (6d03731, e7b9404, 12a5264). Both merges were clean. The M-02, M-03, M-05, M-07 and M-09 branches are 0 commits ahead of main.
- b04552d Do 1 configs/s2_all.json; 7ca6109 Do 2 tests/test_design_s12_s2all.py; then this report. Branch hive/t-2026-12-02-wmtm-s2-exit-check, not pushed.

## Do 1: s2_all (configs/s2_all.json; every key resolves to the written value, checked with rc.resolve)
| flags | values | source task |
|---|---|---|
| usefulness_signal, utility_display_weight, utility_half_life, utility_age_penalty | on, 0, 20, 0.02 | M-02 t-2026-11-30-wmtm-m02-usefulness |
| eviction_writeback, writeback_min_age/utility, promotion_min_age/utility | on, 10/3.0, 20/5.0 | M-03(ii)/M-11 t-2026-11-30-wmtm-m03-promotion, t-2026-12-01-wmtm-rebase-m03-scrub |
| contradiction_resolution, contradiction_penalty, contradiction_recalled_confidence | on, 0.5, 0.8 | M-04 t-2026-12-02-wmtm-m04-e07-contradictions |
| statement_corrections | on | E-07 (same task) |
| composite_eviction, eviction_weights, derived_eviction_penalty, eviction_min_utility | on, 0.4/0.4/0.2, 1.5, 2.0 | M-05 t-2026-11-26-wmtm-m05-eviction |
| writeback_lti, recall_lti_weight, recall_lti_cap | on, 0.1, 8 | M-06 t-2026-12-02-wmtm-m06-lti-recall |
| forget_one_rule, forgetting_log_max | on, 500 (already default) | M-07 t-2026-11-26-wmtm-m07-forgetting-log |
| recall_semantic, recall_semantic_min_sim | on in the §12 tests, **off in the replay**, 0.6 | M-09 t-2026-11-27-wmtm-m09-semantic-recall |
| bounded_stimulus, stimulus_max, attention_rescale_limit | on, 10, 1000 | M-12 t-2026-12-02-wmtm-m12-attention-growth |

M-09 CPU check (obs/m09_cpu_pilot.txt): torch 2.12.1+cpu, bge-small cached. With recall_semantic on, the first replay turn had not finished after 4m38s (about 340% CPU, RSS about 1 GB); the index over 8437 clusters is built per run because no cache exists. That does not fit the replay time, so the replay sets recall_semantic false (env S2X_NO_SEMANTIC, recorded in the replay JSON flags).

## Do 2: §12 table (tests/test_design_s12_gapcheck.py + test_design_s12_engine.py)
Defaults: 22 passed, 2 skipped (engine, vendored runtime absent), 3 xfailed; same as main. s2_all: 18 passed, 4 failed, 2 skipped, 3 xfailed (obs/s12_default.log, obs/s12_s2all.log). Bisect: obs/bisect_single_drop.txt, bisect_only.txt, bisect_pairs.txt.

| test | default | s2_all | cause / in reach |
|---|---|---|---|
| s12_4 capacity, evicted-derived forgotten/promoted, log blocks rederivation, log survives snapshot, recall never admits superseded (5) | pass | pass | - |
| s3_3, s8_1 x2 spreading activation (3) | pass | pass | - |
| s7_1c composite penalty, s7_1a decay+evict, s7_1 derived before recalled, s7_1d contradiction (4) | pass | pass | - |
| s12_2 full cycle; multicycle no rederivation (2) | pass | pass | - |
| s12_2 promoted_to_ltm[default_flags] | xfail GAP-4 | xfail | unchanged (switch off in this param) |
| s12_2 promoted_to_ltm[eviction_writeback_on] | pass | **fail** | S2X-1: composite_eviction + eviction_writeback. forgetting._evict_aged_low_utility (M-05, s7.1b) resets age to 0 at derived_max_age 20 when utility > 2, so at eviction age is at most 19 < promotion_min_age 20 (obs/probe_promotion_age.py: age 19 -> 0). In reach: count promotion age from admission (or a separate survival counter), or check promotion at the age review. Design choice: cos. |
| s12_2 promoted_with_reasoner_writeback | pass | **fail** | S2X-2: eviction_writeback replaces the active-set writeback by design (orchestrator._do_writeback). The test never evicts. Not a bug; the s2_all variant needs a test that evicts. |
| s12_2 recalled_item_enrichment_written_back | pass | **fail** | S2X-2, same. |
| s12_3 100 cycles stabilises | pass | pass | - |
| s12_3 useful items survive | pass | **fail** | S2X-3: usefulness_signal + composite_eviction. A just-recalled useful note has utility 0 (display no longer counts, uses not yet recorded), ties background notes on the composite (0.6), and insertion order evicts it at age 0 (obs/probe_sim_evict.txt). Background lifetime 1.18 vs useful 0 -> assertion fails. In reach: a tie-break or grace for items admitted this cycle, or recall relevance in the composite. |
| s4_6 enrichment evidence links | xfail GAP-7 | xfail | not S2 |
| s6_3 forgotten derived in LTM | xfail GAP-8 | xfail | not S2 |
| engine x2 | skip | skip | environment |

No strict xfail was removed: none of the 3 xfails passes under s2_all. The variant file tests/test_design_s12_s2all.py runs every gapcheck test with s2_all as the SPEC defaults and marks the 4 failures xfail(strict=True) with the causes above: 18 passed, 7 xfailed. The gapcheck file is unchanged (git diff vs 6564c90 empty).

Full suite on the branch: 1791 passed, 76 skipped, 10 xfailed, RC=0 (obs/tests_full.log). Flag-off replay, main 6564c90 vs branch, fresh and single, 17 steps each: diffs [], identical sha (obs/flagoff_replay.txt).

## Do 3: store replay (copies: journal sha256 3d776de1..., state 87623753...; 55 turns; obs/replay_*.json, replay_compare.json)
Through the WMTM API, with a fresh instance per turn as Iter runs it: observe(previous turn as reply) then context_for. The user turns are the last 55 ep-note texts. Reasoner off in both arms.

| measure | defaults | s2_all |
|---|---|---|
| residents (min-max) | 58-60 | 49-59 |
| time per turn, median / p95 / max (s) | 5.40 / 7.59 / 8.77 | 6.08 / 7.77 / 8.14 |
| STI max, first -> last | 6.7e30 -> 5.2e39 | 12.5 -> 10.4 (range 8.6-17.6) |
| STI median, last | 1.2e39 | 2.76 |
| LTI max, first -> last | 2.6e29 -> 3.3e37 | 10.3 -> 18.8 (still rising slowly) |
| forgetting-log window at end (500 records, by reason:type) | ordinary: recalled 420, derived 78, asserted 2 | ordinary: recalled 500 |
| contradiction / correction evictions | 0 / 0 | 0 / 0 |
| journal writes | 60 enrichment + 60 episode clusters (1200 lines; active-set writeback) | 12 enrichment + 12 episode clusters at eviction, 12 WMTMLTI lines (252 lines) |
| promotions (DerivedBelief) | 0 | 0 (no derived items: reasoner off) |
| recall top-10 changed / set changed | - | 55/55, 55/55 (Jaccard median 0.18) |
| context top-10 changed / set changed | - | 55/55, 55/55 |

- Most recall changes follow from different stores: recall excludes residents (recall_bridge.py:293-303), and the resident sets differ once M-12 and M-05 rank differently. The LTI term adds to this.
- Spot-check of 10 recall swaps spread evenly over 357 (obs/spotcheck.tsv, ids only): better 2, same 5, worse 3. The worse cases: a note on another sub-topic or another task replaced the note on the query's own sub-topic.

## Do 4: interactions
1. S2X-1 M-05 age review x M-03/M-11 promotion age (above). This is a real break: with both flags on, promotion never happens.
2. S2X-3 M-02 utility 0 at recall x M-05 composite: new useful items lose ties to background items.
3. S2X-2 eviction_writeback replaces the active-set path. It is expected, but 2 §12 writeback tests do not apply with it on.
4. M-06 x M-12: they work together. With M-12 on, LTI is 10-19, so log10 cap 8 is far from saturation (term at most 0.13). Without M-12, LTI is 1e29-1e37 and the M-06 term saturates at 0.8 for every cluster (as M-06 found). So recall_lti_weight should not go on before bounded_stimulus. LTI still rises about 0.15 per turn late in the replay; it needs a longer watch.
5. M-04/E-07 with promotion or eviction: not exercised (0 conflict keys, 0 corrections in the live data, reasoner off). §12 s7_1d passes with all flags on.
6. M-09: not combined in the replay (CPU time). In the §12 tests it was on, with no effect on pass/fail.
7. Crashes: none in any combination; no fixes made.

## Readiness for a switch plan
- **Ready:** M-12 bounded_stimulus (bounded over 55 turns, rescale works on the live state); M-07 (already on); M-06 writeback_lti (writes 12 WMTMLTI lines; harmless).
- **Ready only together with or after M-12:** M-06 recall_lti_weight 0.1.
- **Need work:** M-05 composite_eviction (S2X-1, S2X-3; normalisation still undecided); M-02 usefulness_signal (S2X-3; old counts decision open); M-03/M-11 eviction_writeback (S2X-1; 0 promotions measured, and 2 §12 tests need eviction-based variants).
- **Built, not measured on real data:** M-04 contradiction_resolution, E-07 statement_corrections. They need negative items or corrections in the live data, or a reasoner-on replay.
- **Not ready:** M-09 recall_semantic, on CPU without a pre-built embedding cache.

## Limits
- The turns are journal notes, not real user turns. The reasoner was off, so there were no derived items or promotions to measure. The replay ran 55 turns.
- No live change was made. The repository and this report contain no note text (ids, hashes and counts only).
