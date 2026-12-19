# t-2026-12-18-selfpln-wp1-real: Experiments 1 and 2 on frozen real WMTM memories

## Summary
The order asked whether the self-epistemic PLN library's intervals hold on a real agent's memory (document 6.1 Experiment 1, 6.2 Experiment 2), on the 12 frozen stretches. The replay engine works: conversation() runs frozen copies offline, and two unchanged copies are identical on every turn for all 12 stretches. Under Amendment 1 (operator: rule B labels void, rule A only, as a thin baseline), Experiment 1 has 25 rule-A cases in 5 stretches. Pooled over those, E1 FAILS the 6.1 pass line both ways: script counting cover 0.472 (stretch-resampled 95% range 0.248-0.643), by-stretch counting cover 0.671 (0.429-0.921), worst change 0.07 / 0.53. The exact-start stratum (2 stretches, 18 cases) PASSES (cover 1.000, width ratio 0.115), but this is close to trivial: the labelled notes are almost never in view (1 of 25 on the base run), so "rarely in view" is right by default. The rebuilt stratum (3 stretches, 7 cases) FAILS: cover 0.351 script / 0.357 by stretch (rework 1: stv(.,0) is now entered as cannot-say instead of stopping the run; 0 Retest forecasts were cannot-say). Experiment 2 is VOID: none of its asked pairs carries a rule-A label.

Open: with 25 cases these numbers are a sanity baseline, not a verdict on the library. A real verdict needs the language-model judge labels Amendment 1 defers to a later task. No change to lib_selfpln.metta.

## Refs
- Repo wmtm, branch hive/t-2026-12-18-selfpln-wp1-real, base 04b6def (main), range 04b6def..HEAD (head = the commit adding this file; see hive result text).
- PeTTa 76ae601, library ../library/lib_selfpln.metta (unchanged, diff 0 lines), swipl 9.3.36.
- Frozen input: /srv/hive-evidence/t-2026-12-18-selfpln-wp1-freeze (review passed). Note-derived outputs: /srv/hive-evidence/t-2026-12-18-selfpln-wp1-real (collect/, e1_ledgers/, start/; SHA256SUMS 48 files).

## Results (counts and rates only)
Pre-registration b8170d9 (2026-12-17 20:12), Amendment 1 07442ea (12:55, before any E1/E2 analysis run). Primary = by-stretch counting (A.8), script counting secondary. 14 changes x 100 draws, seed 20261218, each draw splits the stretches into evidence/outcome.

| E1 rule A | cases / stretches | counting | Retest cover (95% draw range) | worst change | width ratio | 6.1 pass |
|---|---|---|---|---|---|---|
| pooled | 25 / 5 | by stretch (primary) | 0.671 (0.429-0.921 over the 85 complete draws; their mean 0.679, see CHECKS 3g) | recall-budget-5 0.53 | 1.012 | FAIL |
| pooled | 25 / 5 | script | 0.472 (0.248-0.643) | spread-seeds-all 0.07 | 0.313 | FAIL |
| exact | 18 / 2 | both | 1.000 (1.000-1.000) | 1.000 | 0.115 | PASS (thin) |
| rebuilt | 7 / 3 | by stretch / script | 0.357 (0.143-0.571) / 0.351 (0.143-0.571); stv(.,0) = cannot-say, 0 Retest (CHECKS 3f) | spread-seeds-all 0.00 | - | FAIL (thin) |
| rule A+B | - | - | VOID (Amendment 1) | - | - | - |

E2 (6.2): VOID, 0 of 20 asked pairs carry a rule-A label in all 12 stretches (Amendment 1); not re-run with new pairs.

Rates per stretch (A4, results/wp1/rates_A.json): cases 1028:2, 1112:3, 1117:16, 1118:1, 1122:3. v0 in-view 1/25 pooled, per stretch 0 to 0.333 (SD 0.149, DerSimonian-Laird tau 0). Same-as-base 1.00 for 9 changes (bounded-stimulus-on, max-items-8, recall-budget-5, relevance-floor-0, spread-add-0, spread-add-25, spread-fallback-25, spread-fallback-50, usefulness-signal-on), lowest context-rank-off 0.88 (tau 0.311). 7 stretches have no rule-A case at turn >= 70.

Method notes (rework 1): (1) Interval deviation: the pre-registration said 5/95 of 200 stretch resamples; reported is 2.5/97.5 percentiles of the per-draw cover over the 100 E1 draws, because every draw already re-splits the stretches (CHECKS 3g). (2) Each '200' evidence count is a pseudo-count: behind 200 old cases there are min 3 / median 5 / max 19 distinct cases from 2 stretches (all), 2/2/16 from 1 stretch (exact), 1/3/3 from 1 stretch (rebuilt) (CHECKS 3h, distinct_200.json). (3) The ledger now stores the exact (k, n) that is judged (review 1 F2; CHECKS 3f); evidence ledgers are in e1_ledgers_r1/, the first-round e1_ledgers/ are kept but superseded. (4) parse_live_dir is now in the replay OVERRIDES (inert, the flag names a live directory).

Details per check: results/wp1/CHECKS.md (rows 0-0m determinism, 1a-1c tests/canary, 2-2f collection, 3a-3e E1 and rates).

## Self-check
- A1 done: real.py (552b7aa, d055afe) + tests/test_real.py (532dec9; results/wp1/test_real.log "real: 4 checks passed"). Determinism 12/12 stretches identical per-turn state hashes, results/wp1/determinism/*.json, CHECKS 0-0m. Exception 0l explained: cross-process hash difference = PYTHONHASHSEED float summation order, shown notes identical (5339a30).
- A2 done: PREREGISTRATION.md added b8170d9 2026-12-17 20:12; first E1 run bd3132a 2026-12-18 17:52; Amendment 1 07442ea 12:55, before E1/E2 analysis.
- A3 done (as amended): E1 against 6.1 with denominators (25/18/7 cases, 100 draws x 14 changes) and stretch-resampled intervals (wp1_e1_intervals.py, e1_A_intervals.json, CHECKS 3e); exact vs rebuilt separately (3b, 3c); rule A vs A+B: A+B void by Amendment 1; E2 void by Amendment 1 (0/20 rule-A pairs).
- A4 done: wp1_rates_real.py, rates_A.json, CHECKS 3d.
- A5 done: `git diff 04b6def..HEAD -- ../library/ | wc -l` = 0; tree clean; refs above.
- U1 done (no text): 8-word probes of all frozen messages/replies (70364) and note strings (896) against all added lines in 04b6def..HEAD: 0 hits; result JSONs grep "text|content|message" keys = 0.
- U2 done: runs only on copies of /srv/hive-evidence/.../freeze (real.copy into scratch), reasoner/LLM/channels off; live agent state, flags, journal, schedulers not touched (test_real.py "frozen files unchanged").
- U3 done: pass lines are 6.1/6.2's, fixed in b8170d9; Amendment 1 changed labels from label counts only, before outcomes; nothing re-run with changed lines or cases.

Standing checks:
- Everything committed: yes, git status clean on branch hive/t-2026-12-18-selfpln-wp1-real (hive repos are committed, not pushed by the worker; `git push` from this host has no credentials; merge after review).
- Checksums pass: yes, evidence SHA256SUMS 48/48 OK.
- Credit: yes, Ben Goertzel's library and harness (selfpln/), WP2 counting.py (98a7ad1) used only for the equivalence check 1c, the frozen data from t-2026-12-18-selfpln-wp1-freeze.
- No note or chat text in a repository: yes (U1).
- Full test suite run: yes, 2026-12-18 18:14: test_by_unit 4/4, test_harness ledger/functions/questions/copies passed (vs wmtm 8a6c45a); 18:24: tests/test_real.py "real: 4 checks passed on s-20261028" (results/wp1/test_real.log).
- Numbers from final runs only: yes, every number above is from the committed final runs 3a-3e.
