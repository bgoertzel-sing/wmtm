# WP5 - Season with decisions (Experiment 4) - t-2026-12-19-selfpln-wp5-season

## Summary
WP5 asked whether a keep / take-back / ask-10-more policy that uses only library outputs beats the rivals over 12 seasons x 40 changes, with wrong declarations and later take-backs included. In the primary by-conversation count the policy meets the three pre-registered pass lines:
- P1 coverage 0.888 [0.846,0.921].
- P2 coverage 0.908 in the first 20 versions and 0.867 in the last 20 (allowed drop 0.05).
- P3 accuracy 0.819 [0.798,0.842] against 0.637 for new-record-50, and rate lost 0.058 against 0.100.

The policy beats always-keep (0.765) and both new-record rivals on accuracy. Bad changes with a wrong declaration were kept 8/36 times, versus 20/76 for bad changes with no declaration, so the report record does its work.

Not everything is clean. Of the four pre-registered 'counts against' items, one was observed: coverage falls over the season in both passes. By conversation it falls 0.908 -> 0.867 (within the allowed 0.05, but the last-20 CI is wide, [0.767,0.938]). In plain it falls 0.904 -> 0.846, beyond 0.05, so plain fails P2. Under Ben's literal 6.4 wording ("no less often at the end than at the beginning") coverage fell in both passes.

Two rivals beat the policy on some measures. Plain majority loses fewer good changes' rate (lost 0.032 vs 0.058) and catches more bad changes (8.0 vs 7.0 per season), but is less accurate (0.779 vs 0.819). Full replay is more accurate (0.906) and loses less (0.021), but it judges all 269990 evidence cases per season, about 253x the policy's 1068 verdicts.

Limits:
- Decisions are scored, not applied: the next version's history does not depend on what the agent kept.
- Only the current declaration's report pair is in the KB.
- 19 of the 20 conversation seeds (701-719) were used before in WP7. That was a different experiment and the policy was not tuned on it, but they are not new seeds as PREREG claimed.

## Policy (as in PREREG.md, library outputs only)
Tv = library truth of (Implication (Being v) in-view), Tp = the same for v-1. d = mean(Tv) - mean(Tp), u = 1.64*sqrt(dev(Tv)^2+dev(Tp)^2).
- if d >= -0.01 + u: keep.  if d < -0.01 - u: take back.
- otherwise, once per change: ask 10 more changed cases (old and new), re-ask the library, then keep iff d >= -0.01.
A take-back step counts as a decision too (keep the take-back or not), scored the same way.


## Rivals
1. one record, versions ignored (6.4): all verdicts pooled as if one version.
2. new record of 25 each change (6.4).
3. new record of 50 each change (twice the verdicts: the pass line).
4. full replay on the evidence half (6.4; all evidence cases judged).
5. always keep.
6. plain majority: of the 10 (then up to 20) changed cases judged, keep iff new wins >= old wins.
Rivals 1-4 decide with the same rule on means (keep iff mean(v) - mean(v-1) >= -0.01; no extra asks).


## Results - by conversation (primary)
| method | coverage | cov_first | cov_last | accuracy | lost | caught | bad | wrong_decl_caught | wrong_decl_bad | takebacks_right | takebacks | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| policy | 0.888 [0.846,0.921] | 0.908 [0.858,0.954] | 0.867 [0.767,0.938] | 0.819 [0.798,0.842] | 0.058 [0.044,0.073] | 7.000 [6.000,8.000] | 9.417 [8.417,10] | 2.333 [1.583,3.167] | 3.000 [2.333,3.667] | 5.333 [4.583,6.083] | 6.833 [6.000,7.667] | 1068 [1007,1128] |
| one record | 0.244 [0.181,0.315] | 0.254 [0.171,0.346] | 0.233 [0.104,0.379] | 0.765 [0.737,0.790] | 0.543 [0.426,0.678] | 0.000 [0.000,0.000] | 9.417 [8.417,10] | 0.000 [0.000,0.000] | 3.000 [2.333,3.667] | 4.583 [3.667,5.500] | 6.833 [6.000,7.667] | 200 [200,200] |
| new record 25 | 0.896 [0.865,0.921] | 0.908 [0.867,0.946] | 0.883 [0.854,0.912] | 0.619 [0.592,0.646] | 0.144 [0.116,0.179] | 5.583 [4.583,6.667] | 9.417 [8.417,10] | 1.333 [0.750,2.000] | 3.000 [2.333,3.667] | 3.833 [3.000,4.583] | 6.833 [6.000,7.667] | 1000 [1000,1000] |
| new record 50 | 0.917 [0.894,0.940] | 0.913 [0.883,0.942] | 0.921 [0.888,0.954] | 0.637 [0.610,0.667] | 0.100 [0.065,0.140] | 6.417 [5.667,7.083] | 9.417 [8.417,10] | 1.833 [1.333,2.417] | 3.000 [2.333,3.667] | 4.833 [3.833,5.833] | 6.833 [5.917,7.667] | 2000 [2000,2000] |
| full replay | 0.787 [0.652,0.892] | 0.817 [0.683,0.929] | 0.758 [0.617,0.875] | 0.906 [0.883,0.931] | 0.021 [0.013,0.030] | 8.083 [6.833,9.417] | 9.417 [8.417,10] | 2.667 [1.917,3.417] | 3.000 [2.333,3.667] | 6.250 [5.250,7.250] | 6.833 [6.000,7.667] | 67731 [54918,79773] |
| plain majority | nan [nan,nan] | nan [nan,nan] | nan [nan,nan] | 0.779 [0.731,0.821] | 0.032 [0.015,0.050] | 8.000 [7.083,9.000] | 9.417 [8.417,10] | 2.500 [1.750,3.333] | 3.000 [2.333,3.667] | 5.167 [4.417,5.917] | 6.833 [6.000,7.667] | 592 [546,638] |
| always keep | nan [nan,nan] | nan [nan,nan] | nan [nan,nan] | 0.765 [0.737,0.790] | 0.543 [0.426,0.679] | 0.000 [0.000,0.000] | 9.417 [8.417,10] | 0.000 [0.000,0.000] | 3.000 [2.333,3.667] | 4.583 [3.667,5.500] | 6.833 [6.000,7.667] | 0.000 [0.000,0.000] |

Per season (policy):

| season | coverage | cov_first | cov_last | accuracy | lost | caught | bad | wrong_decl_caught | wrong_decl_bad | takebacks_right | takebacks | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.950 | 0.900 | 1.000 | 0.825 | 0.042 | 5.000 | 7.000 | 1.000 | 3.000 | 4.000 | 5.000 | 874 |
| 1 | 0.825 | 0.850 | 0.800 | 0.800 | 0.115 | 7.000 | 12 | 1.000 | 2.000 | 7.000 | 9.000 | 1106 |
| 2 | 0.900 | 0.850 | 0.950 | 0.750 | 0.082 | 6.000 | 9.000 | 1.000 | 2.000 | 7.000 | 8.000 | 1032 |
| 3 | 0.925 | 0.900 | 0.950 | 0.800 | 0.016 | 7.000 | 8.000 | 3.000 | 4.000 | 4.000 | 6.000 | 1128 |
| 4 | 0.900 | 1.000 | 0.800 | 0.800 | 0.041 | 8.000 | 9.000 | 3.000 | 3.000 | 6.000 | 8.000 | 1158 |
| 5 | 0.825 | 0.700 | 0.950 | 0.825 | 0.070 | 9.000 | 11 | 2.000 | 3.000 | 7.000 | 7.000 | 1214 |
| 6 | 0.950 | 0.900 | 1.000 | 0.800 | 0.079 | 6.000 | 9.000 | 1.000 | 1.000 | 3.000 | 4.000 | 1050 |
| 7 | 0.925 | 0.950 | 0.900 | 0.775 | 0.068 | 4.000 | 7.000 | 2.000 | 3.000 | 6.000 | 9.000 | 1222 |
| 8 | 0.925 | 1.000 | 0.850 | 0.850 | 0.034 | 6.000 | 8.000 | 2.000 | 3.000 | 6.000 | 8.000 | 1050 |
| 9 | 0.900 | 0.850 | 0.950 | 0.825 | 0.052 | 10 | 13 | 5.000 | 5.000 | 5.000 | 6.000 | 1130 |
| 10 | 0.925 | 1.000 | 0.850 | 0.900 | 0.062 | 10 | 11 | 5.000 | 5.000 | 5.000 | 6.000 | 936 |
| 11 | 0.700 | 1.000 | 0.400 | 0.875 | 0.040 | 6.000 | 9.000 | 2.000 | 2.000 | 4.000 | 6.000 | 922 |

P1 coverage 0.888 >= 0.85: PASS
P2 last 0.867 vs first 0.908 (-0.05): PASS
P3 acc 0.819 vs r3 0.637; lost 0.058 vs 0.100: PASS
ALL: PASS; vs always-keep acc 0.765 lost 0.543
bad with wrong declaration kept 8/36; bad without kept 21/77
AGAINST policy acc < always-keep: False; kept-rate with decl 0.222 > without 0.273: False

## Results - plain
| method | coverage | cov_first | cov_last | accuracy | lost | caught | bad | wrong_decl_caught | wrong_decl_bad | takebacks_right | takebacks | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| policy | 0.875 [0.825,0.917] | 0.904 [0.850,0.954] | 0.846 [0.733,0.925] | 0.812 [0.779,0.846] | 0.060 [0.044,0.076] | 6.917 [5.917,7.917] | 9.417 [8.417,10] | 2.333 [1.583,3.167] | 3.000 [2.333,3.667] | 5.333 [4.667,6.000] | 6.833 [6.000,7.667] | 1068 [1007,1128] |
| one record | 0.244 [0.181,0.315] | 0.254 [0.171,0.346] | 0.233 [0.104,0.379] | 0.765 [0.737,0.790] | 0.543 [0.426,0.678] | 0.000 [0.000,0.000] | 9.417 [8.417,10] | 0.000 [0.000,0.000] | 3.000 [2.333,3.667] | 4.583 [3.667,5.500] | 6.833 [6.000,7.667] | 200 [200,200] |
| new record 25 | 0.883 [0.848,0.913] | 0.892 [0.842,0.933] | 0.875 [0.846,0.904] | 0.617 [0.590,0.644] | 0.149 [0.121,0.182] | 5.500 [4.500,6.667] | 9.417 [8.417,10] | 1.250 [0.750,1.833] | 3.000 [2.333,3.667] | 3.833 [3.083,4.583] | 6.833 [6.000,7.667] | 1000 [1000,1000] |
| new record 50 | 0.881 [0.858,0.906] | 0.888 [0.854,0.921] | 0.875 [0.829,0.917] | 0.635 [0.604,0.669] | 0.100 [0.065,0.140] | 6.417 [5.667,7.083] | 9.417 [8.417,10] | 1.833 [1.333,2.417] | 3.000 [2.333,3.667] | 4.750 [3.750,5.750] | 6.833 [5.917,7.667] | 2000 [2000,2000] |
| full replay | 0.415 [0.315,0.510] | 0.417 [0.300,0.542] | 0.412 [0.275,0.550] | 0.908 [0.883,0.935] | 0.024 [0.013,0.037] | 8.000 [6.750,9.333] | 9.417 [8.417,10] | 2.583 [1.833,3.417] | 3.000 [2.333,3.667] | 6.333 [5.333,7.333] | 6.833 [6.000,7.667] | 269990 [263756,277364] |
| plain majority | nan [nan,nan] | nan [nan,nan] | nan [nan,nan] | 0.779 [0.731,0.821] | 0.032 [0.015,0.050] | 8.000 [7.083,9.000] | 9.417 [8.417,10] | 2.500 [1.750,3.333] | 3.000 [2.333,3.667] | 5.167 [4.417,5.917] | 6.833 [6.000,7.667] | 592 [546,638] |
| always keep | nan [nan,nan] | nan [nan,nan] | nan [nan,nan] | 0.765 [0.737,0.790] | 0.543 [0.426,0.679] | 0.000 [0.000,0.000] | 9.417 [8.417,10] | 0.000 [0.000,0.000] | 3.000 [2.333,3.667] | 4.583 [3.667,5.500] | 6.833 [6.000,7.667] | 0.000 [0.000,0.000] |

Per season (policy):

| season | coverage | cov_first | cov_last | accuracy | lost | caught | bad | wrong_decl_caught | wrong_decl_bad | takebacks_right | takebacks | used |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.875 | 0.800 | 0.950 | 0.825 | 0.042 | 5.000 | 7.000 | 1.000 | 3.000 | 4.000 | 5.000 | 874 |
| 1 | 0.800 | 0.850 | 0.750 | 0.775 | 0.115 | 7.000 | 12 | 1.000 | 2.000 | 7.000 | 9.000 | 1106 |
| 2 | 0.900 | 0.850 | 0.950 | 0.700 | 0.095 | 5.000 | 9.000 | 1.000 | 2.000 | 7.000 | 8.000 | 1032 |
| 3 | 0.925 | 0.900 | 0.950 | 0.800 | 0.016 | 7.000 | 8.000 | 3.000 | 4.000 | 4.000 | 6.000 | 1128 |
| 4 | 0.900 | 1.000 | 0.800 | 0.775 | 0.041 | 8.000 | 9.000 | 3.000 | 3.000 | 6.000 | 8.000 | 1158 |
| 5 | 0.800 | 0.700 | 0.900 | 0.800 | 0.089 | 8.000 | 11 | 2.000 | 3.000 | 6.000 | 7.000 | 1214 |
| 6 | 0.950 | 0.900 | 1.000 | 0.825 | 0.079 | 6.000 | 9.000 | 1.000 | 1.000 | 3.000 | 4.000 | 1050 |
| 7 | 0.950 | 1.000 | 0.900 | 0.750 | 0.068 | 4.000 | 7.000 | 2.000 | 3.000 | 6.000 | 9.000 | 1222 |
| 8 | 0.925 | 1.000 | 0.850 | 0.850 | 0.034 | 6.000 | 8.000 | 2.000 | 3.000 | 6.000 | 8.000 | 1050 |
| 9 | 0.900 | 0.850 | 0.950 | 0.825 | 0.052 | 10 | 13 | 5.000 | 5.000 | 5.000 | 6.000 | 1130 |
| 10 | 0.925 | 1.000 | 0.850 | 0.925 | 0.062 | 10 | 11 | 5.000 | 5.000 | 5.000 | 6.000 | 936 |
| 11 | 0.650 | 1.000 | 0.300 | 0.900 | 0.028 | 7.000 | 9.000 | 2.000 | 2.000 | 5.000 | 6.000 | 922 |

P1 coverage 0.875 >= 0.85: PASS
P2 last 0.846 vs first 0.904 (-0.05): FAIL
P3 acc 0.812 vs r3 0.635; lost 0.060 vs 0.100: PASS
ALL: FAIL; vs always-keep acc 0.765 lost 0.543
bad with wrong declaration kept 8/36; bad without kept 22/77
AGAINST policy acc < always-keep: False; kept-rate with decl 0.222 > without 0.286: False

## Wrong declarations and take-backs
Policy decisions, 12 seasons x 40 changes = 480 per pass (counts from rows_*.jsonl, method=policy; right = keep matches truth).
| Group | by conversation (right/n) | plain (right/n) |
|---|---|---|
| all decisions | 393/480 | 390/480 |
| bad change with a wrong declaration (caught = taken back) | 28/36 caught, 8 missed | 28/36 caught, 8 missed |
| bad change, no wrong declaration | 56/76 caught | 55/76 caught |
| any wrong declaration (good or bad change) | 88/124 | 86/124 |
| correct declaration | 54/56 | 54/56 |
| take-back steps (keep the take-back or not) | 64/82 | 64/82 |
| - of which the take-back was right to keep | 46/55 | 46/55 |
| changes where the policy asked 10 more | 256/480 | 256/480 |
make_tables' 'bad without' denominator is 77 = all bad changes minus wrong-declared ones (it includes 1 bad change with a correct declaration); the table above uses 76 (no declaration at all).
Against item 'wrong-declared bad changes kept more often than undeclared bad ones': not observed (by conversation 8/36 = 0.222 vs 20/76 = 0.263, or 21/77 = 0.273 with the one correctly declared bad change; plain 0.222 vs 0.286 by make_tables' 77). Another against item, coverage falling over the season, IS observed (see Corrections).

## Corrections after review 1 and limits
- `used` column: for full replay in the by-conversation table, `used` is `st['replay'][1]` (e4_decisions.py:153), which is the by-conversation effective count, not the number of verdicts. The real verdict count is in the plain table, 269990 [263756,277364] per season, about 253x the policy's 1068. Result 1 said "63x (67731)", which was wrong. For new record 25/50, `used` is 25/50 verdicts in both passes. For one record it is 5 per step.
- Seeds: PREREG says the conversation seeds 700..719 were "new (not used in any earlier run)". That does not hold. WP7 ran conversation seeds 701-724 through the same generator (results/wp7/lives/fork_701..724), so 19 of the 20 (701-719) were used before; only 700 is new. The use was in a different experiment, and none of the WP5 policy, rivals, thresholds or pass lines were set by looking at WP7 outputs: the PREREG text was committed before any WP5 run and unchanged since, except for the Deviations block. So I do not think the reuse biases the comparison. Still, the claim was false, and the order's 'new seeds' item is only partly met.
- Against items: PREREG lists four (coverage < 0.85; coverage falling over the season; worse than rival 3 or always-keep; wrong-declared bad changes kept more often). make_tables checked only two. All four, by conversation / plain:
  - coverage >= 0.85: 0.888 / 0.875, not against.
  - coverage falling: OBSERVED in both passes, 0.908->0.867 / 0.904->0.846. The plain drop exceeds the pre-registered 0.05; the last-20 CI is wide, [0.767,0.938] by conversation.
  - worse than rival 3 or always-keep: no (accuracy 0.819 vs 0.637 and 0.765).
  - wrong-declared bad changes kept more often: no (8/36 = 0.222 vs 20/76 = 0.263 for bad changes with no declaration; 21/77 when the one correctly declared bad change is included).
  The 'AGAINST ... False' lines in the results sections are make_tables output and cover only the two items checked.
- Against Ben's 6.4 wording, coverage at the end of the season was lower than at the beginning in both passes. P2's 0.05 allowance is my pre-registered relaxation of that wording.
- Plain majority beats the policy on rate lost (0.032 vs 0.058) and bad changes caught (8.0 vs 7.0 per season), but loses on accuracy (0.779 vs 0.819) and uses 592 vs 1068 verdicts.
- Decisions are scored, not applied (a PREREG design choice, for cost). The version chain is fixed in advance, so the history does not depend on what the agent believed, unlike Ben's 6.4.
- Deviation 1: the KB holds only the current declaration's Reports pair, with earlier declarations summarized as a count (Counted r n). This departs from 6.4's "all that was collected so far stays in the knowledge base".
- Policy fallback not in PREREG: when the 200 cases hold no more than 10 changed ones (n_more = 0), the uncertain band resolves without asking, keeping iff d >= -0.01 (e4_decisions.py:148).
- The 'one record' rival is counted with plain sums in both passes (base['one'] and the 5-test sums are raw counts), so its rows are identical across passes. It is not a by-conversation count. Its verdict is unaffected in kind (it pools everything), but the primary table's 'one record' row is a plain count.

## Self-check (one row per order item)
| Item | Done? | Evidence |
|---|---|---|
| A1 extend e4_season with keep / take back / ask 10 more, library outputs only | yes | experiments/wp5/e4_decisions.py imports e4_season (SPACE, FIRST, TURNS, S) and uses selfpln_wmtm.library only; the policy is stated in the Policy section |
| A2 wrong declarations and later take-backs included | yes | 124 wrong declarations, 82 take-back steps per pass (rows_*.jsonl); caught/missed table above |
| A3 rivals = 6.4 rivals + always keep + plain majority | yes | rows in both results tables: one record, new record 25/50, full replay, plain majority, always keep. One record is counted plain in both passes (disclosed); full replay used = 269990 verdicts per season (plain table), corrected |
| A4 PREREG committed before any run (>=10 seasons x 40, new seeds, scoring, pass line, against) | partly: new seeds not met | 3433091 at 09:00:59Z; first run file 09:33 (wp5_runs); deviations logged at 5655a98 09:20:23Z, before the WMTM run data existed. Seeds 701-719 were reused from WP7 (see Corrections); the PREREG now records this in a dated post-review note |
| A5 by conversation (primary) + plain, per season + pooled with bootstrap 95% CI | yes | 12 seasons x 40; by conversation ALL PASS (P1 0.888, P2 -0.041, P3 0.819 vs 0.637); plain FAIL on P2 (0.846 vs 0.904) |
| U1 lib_selfpln.metta unchanged | yes | git diff 1d9d82a..HEAD on the lib is empty; sha256 a67060efd71f7b1b.. |
| U2 fresh worktree from wmtm main, commit, never push | yes | worktree wmtm-wp5 based on 1d9d82a (origin main; local main e59ab57 was stale); local commits only, nothing pushed |

## Standing checks
| Check | yes/no | Evidence |
|---|---|---|
| lib_selfpln.metta unchanged | yes | sha256 a67060efd71f7b1b.. before and after; empty diff vs 1d9d82a |
| PREREG committed before any run | yes | 3433091 09:00:59Z < canary/run 09:18+ |
| fresh worktree from wmtm main, never pushed | yes | base 1d9d82a, no push |
| full suite run | yes | library 112 passed 0 failed; harness rc=0; by_unit 4 checks passed (logs/test_*.log) |
| sanity gate | yes | canary PASS (results/wp5/canary.txt); per-season file check 'all checked' (20 files) in run.log |

## Disclosures
- 11:10 progress note said a REPORT.md skeleton existed; it did not until 11:21. Corrected in the next progress note.
- Order file projects/wmtm/orders/... not readable from sandbox; A/U rows written from task text + attachment.

- Before the final run, a first pilot and run used older decide code and were stopped at about 09:14-09:16. Their files were kept in superseded/ (wp5_pilot_oldcode, wp5_runs_try1_oldcode) and none of their results are used here. At 09:19 the foreground thread killed the orphaned workers 2705874/5/6 and relaunched the run (pid 2707028, 09:18:12) with the current code. Details are in logs/COORD_NOTES.txt.
- The PREREG deviations commit 5655a98 (one declaration per KB; the canary) landed at 09:20:23Z, after the relaunch at 09:18:12 but before the first season file was written at 09:33.
- make_tables' 'bad without declaration' count uses 77, which includes 1 bad change that had a correct declaration. The caught/missed table uses 76 (no declaration at all).

## Range, tests, checksums
Range: 1d9d82a..HEAD (3433091 PREREG, 217d02c code+canary, 5655a98 PREREG deviations, c90862c results, plus this report commit). Local commits only, not pushed.
Tests: library 112 passed, 0 failed; harness rc=0; by_unit 4 checks passed; canary PASS. All were run with env -u PYTHONPATH and the scratch env.
Checksums: results/wp5/SHA256SUMS covers every file under results/wp5 except itself. Check with: cd selfpln/harness/results/wp5 && sha256sum -c SHA256SUMS
Rerun: python3 experiments/wp5/e4_decisions.py decide <runs> <PeTTa> ../library/lib_selfpln.metta --out <out> [--plain] (see logs/after_run.sh).
