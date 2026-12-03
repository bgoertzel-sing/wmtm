# t-2026-12-02-wmtm-m06-lti-recall: result 1

## Summary

You asked for M-06: put long-term importance (LTI) into recall, with weight 0 by default. It is built. With the `writeback_lti` flag on, a written-back item adds `(WMTMLTI <cluster> <x>)` to the journal. This happens both on writeback and at eviction. Recall reads the value into `LTMCluster.lti` and, with `recall_lti_weight` > 0, adds `w * min(log10(1 + lti), cap)` to clusters that already match the query or the graph. Weight 0 (the default) adds nothing. The flag-off replay is byte-identical to main, and the full suite passes. The tests the order asked for pass: an LTI tie-break happens only with a weight above 0, and an irrelevant cluster with huge LTI never outranks a relevant one.

Proposed setting: weight 0.1, log10 normalisation, cap 8 (term at most 0.8, against a median live recall score of about 148). Shadow on copies: 8 of 25 top-10 lists change, 7 of them only in order. Spot-check of 10 swaps: 1 better, 8 same, 1 worse. Open finding: live LTI is 1e26-1e29, not 1e7-1e8 as the order says. So cap 8 saturates, and every cluster that was ever resident gets the same 0.8: in practice the term is a "was important in working memory" tie-breaker, not a graded one. Whether LTI's growth to 1e29 is itself a bug (attention.py ATI->LTI flow) is outside this order. The live journal has no WMTMLTI lines yet, so the shadow took LTI from a copy of the WMTM state.

## Base
origin/main 12d6b99 (PR #73). The M-04/E-07 branch passed review but is not merged into main, so it is not in this base. Branch hive/t-2026-12-02-wmtm-m06-lti-recall: e2410f8 (Do 1), 8c76999 (Do 2 tests), 3e92695 (enrichment credits item id when origin_cluster unset), plus this report. Not pushed.

## Do 1
- writeback.py: `_lti_line`; `format_derived_metta(item, lti)` credits the derived cluster, `format_enrichment_metta(item, lti)` credits `origin_cluster`, else the item id (live recalled items carry the journal cluster id as their id). `WritebackManager.persist_lti` set from runtime_config `writeback_lti` in orchestrator._sync_eviction_cfg (each turn). Off = written text unchanged.
- recall_bridge.py: `_RE_WMTM_LTI`; `LTMCluster.lti` (default 0) and `lti_for`. Negative, NaN, inf or malformed values are ignored. A WMTMLTI target that is not a parsed cluster credits the cluster holding the line (journal.append wraps the block in an ep-note cluster). Max wins.
- Layer 7 in `_score_cluster`: `lti_term = w * min(log10(1 + lti), cap)`, only when score > 0, and only when recall() gets lti_weight > 0.
- api.py `_recall_lti_kw`: {} unless the weight is > 0, so the default call is exactly the old one.
- Flags (README rows): `writeback_lti` false, `recall_lti_weight` 0.0, `recall_lti_cap` 8.0.

## Tests (tests/test_m06_lti_recall.py, 11)
- Tie: identical keyword scores, LTI 0 and 5. Weight 0 keeps the order; weight 0.1 puts LTI-5 first.
- Weight 0 and negative weights: scores are identical to no argument.
- Irrelevant cluster with LTI 1e12 is never recalled (weight 0.1 and 100). A weak match with LTI 1e12 stays below a relevant one at cap 8.
- Old journal lines without the field parse to lti 0; bad values are ignored.
- The writeback line is absent with the flag off and present with it on (active and eviction paths). Round trip through PettaJournal.append credits the origin, the item id or the holding cluster.
- §12.1 RecallBridge tests (test_recall_bridge.py, s12 gapcheck/engine) pass unchanged.
- Full suite: 1740 passed, 72 skipped, 4 xfailed, RC=0 (obs/tests_full.log).
- Weight 0: synthetic replay fixtures main 12d6b99 vs HEAD 3e92695, fresh and single, 17 steps each, diff empty, sha identical (obs/flagoff_replay.txt).

## Shadow (copies only; /srv/hive-evidence/t-2026-12-02-wmtm-m06-lti-recall)
- Copies: journal (sha256 66f51e3e…, 8465 clusters after supersession), WMTM state (sha256 2acef90f…, 58 residents). The live files were read once to copy them.
- LTI: 0 WMTMLTI lines in the live journal. The 48 residents whose id is a journal cluster had their LTI joined to that cluster, as writeback_lti would persist it. Values: 10 residents 0, the rest log10 26.4-29.3.
- Queries: the 25 most recent ep-note clusters (first 300 chars) as a proxy for recent turns, each excluded from its own list; floor 0.1, top 10, empty store.
- Changed top-10 lists out of 25: w0.1/cap8 8 (7 order only, 1 set change at rank 10); w0.1/cap30 19; w1/cap30 25; w5/cap30 25.
- Spot-check (obs/spotcheck.tsv, ids only): 10 of the 11 swaps at w0.1/cap8. Better 1, same 8, worse 1. Every swap was a tie or near-tie (gap below 0.8) between notes of the same task.

## Proposed weight and why
w = 0.1, log10, cap 8. The term is never more than 0.8, so LTI only breaks near-ties, and it cannot recall an unmatched cluster. Larger weights or caps (1, 5, cap 30) change every list, which means LTI starts to compete with relevance. Keep weight 0 live until LTI magnitude is fixed or normalised by rank.

## Limits
- No persisted LTI exists live yet; the shadow approximates it from residents.
- The queries are notes, not user turns.
- Live LTI magnitude (1e29) suggests unbounded growth in attention.py; not changed here.
- No live change; no flags set.
