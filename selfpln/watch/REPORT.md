# WP10 watch: forecast/settle watcher on real switches

## Summary
The task was to build a watcher that predicts, before a config switch goes live, whether it changes what the agent shows (the "shown block"), and later checks that prediction. The watcher (watch.py: forecast, settle, hash-chained ledger) works. The canary passed, and a constructed positive control shows it reports differences when a change reaches the copy. On the three real switches it predicts **no change**: s1, stepB1 and e07v3 each gave same=20/20 on all 5 skills.

Only the e07v3 null tells us something, and only about its `statement_corrections_v3` flag, which makes 0 corrections on this journal. The s1 and stepB1 nulls are null by construction, because the harness OVERRIDES set pc_shadow=False and reasoner=off. That leaves shadow_budget_s and the four Step-B keys inert on copies. These results therefore say nothing about those switches live. Watching pc_shadow paths needs a harness that keeps pc_shadow on, and that decision is open.

## Evidence (text-free: counts, flags, hashes only)
| run | switch / flags | n | result |
|---|---|---|---|
| canary/ | canary-noop, canary-noop2 | 3, 5 | forecast same=n; settle k: some 5/5, fresh 4/5, same 5/5, top 5/5; chain OK |
| constructed_control/forecast_seeded4 | constructed-e07v3-probes-dir, n_outdated=15 | 20 | same: some 20, fresh 20, same-block **14**, top-kept **19**, no-outdated **14** (old_k 14 -> new_k 20) |
| real_forecasts/s1 | shadow_budget_s=45 | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/stepB1 | 4 Step-B keys | 20 | same=20/20 on all 5 skills (inert under OVERRIDES) |
| real_forecasts/e07v3 | statement_corrections_v3 + Step-B keys | 20 | same=20/20 on all 5 skills, n_outdated=0, 368 s |

## Real settles (A1/A2): observation period replayed on copies
| switch | m | some-shown | fresh-shown | same-block | top-kept | no-outdated | n_outdated | seconds | peak MB |
|---|---|---|---|---|---|---|---|---|---|
| stepB1 | 23 | 23/23 | 0/23 | 23/23 | 23/23 | 23/23 | 0 | 374 | 681 |
| e07v3 | 60 | 60/60 | 0/60 | 60/60 | 60/60 | 60/60 | 0 | 901 | 698 |
| s1 | 40 | 40/40 | 0/40 | 40/40 | 40/40 | 40/40 | 0 | 1057 | 679 |

Every settle matches its forecast of no change. The evidence is in evidence/real_settles/<switch>/ (settle_result.json plus the settled ledger: 5 forecasts and 5 outcomes, hash chain intact).

## Paths (A1/U2): strace canary
evidence/paths/run_strace.sh traces a settle (canary-noop2, m=3: 69 s, 525 MB peak) with strace -f over open/openat/creat/unlink/rename. Result (evidence/paths/path_classes.txt): 0 lines mention .openclaw or iter-agents. All writes and unlinks go to the /dev/shm/wmtm* temporary copies and the task ledger.

## Cost per switch (A4)
$WP10 = projects/omegaclaw/wp10, $W = $WP10/work. Every run goes through `watch.py detach`, which applies nice 19, ionice -c3, RLIMIT_AS 6000 MB and a 6 h timeout.
| run | command (abridged) | seconds | peak MB |
|---|---|---|---|
| forecast s1 | `watch.py detach forecast <repo> <PeTTa> lib_selfpln.metta $W/chain_full/snap_s1 $W/watch_s1/new_s1.json $W/watch_s1/before.jsonl ledger.jsonl --name s1 --n 20` | 598 | not recorded* |
| forecast stepB1 | same form, snap_stepB1, new_stepB_effective.json, --name stepB1 --n 20 (the exact line was not kept; the launch log holds only the pid) | 447 | not recorded* |
| forecast e07v3 | `watch.py detach forecast $WP10/wt <PeTTa> .../lib_selfpln.metta $W/chain_full/snap_e07v3 new_e07v3_effective.json $W/watch_in/before_e07v3.jsonl ledger.jsonl --name e07v3 --n 20` (launch3) | 368 | not recorded* |
| settle s1 | `watch.py detach settle $WP10/wt $W/chain_full/snap_s1 new_s1_effective.json $W/watch_s1/after.jsonl ledger.jsonl --name s1 --m 40` | 1057 | 679 |
| settle stepB1 | same form, --name stepB1 --m 23 (exact line not kept) | 374 | 681 |
| settle e07v3 | `watch.py detach settle $WP10/wt $W/chain_full/snap_e07v3 new_e07v3_effective.json $W/watch_in/after_e07v3.jsonl ledger.jsonl --name e07v3 --m 60` | 901 | 698 |

*watch.py now prints peak_mb_self and peak_mb_children (from getrusage) for both forecast and settle. That change came after the forecasts ran, so peak memory exists only for the settles. peak_mb_children=0 because swipl runs inside the process, so peak_mb_self covers all of it. The three settles ran at the same time; their run times include that contention.

## Contract rule (A3)
I could not find the A3 wording in the hive record, so I answer against the paper's Contract rule (self_epistemic_wmtm.txt §6): "the first change that touches one of these pairs ends what is known about it, and the canary has to be run again". This applies to E-07 v3, which has no margin at 15/30 natural and 18/30 constructed.
- The watcher does not evaluate the Contract rule. It forecasts and settles shown-block skills, not the E-07 pass-line pairs.
- e07v3 is the switch that set the zero-margin line. On the copies, statement_corrections_v3 made 0 corrections (n_outdated=0 in forecast and settle). So this observation saw it touch none of the shown blocks, but it says nothing about the 30+30 pairs.
- s1 and stepB1 are inert on copies (see Summary), so the watch cannot say whether they touch the pairs.
- Consequence: by the Contract rule, the next change that touches the E-07 pairs needs a canary re-run. That is decided outside this watcher. Adding a "touches E-07 pairs?" check to the forecast is open, and I propose it as follow-up.

## Input timing (A2/U1): no post-switch data in forecast inputs
Message timestamps (UTC). Each forecast input ends before the first settle message:
| switch | forecast input | n | first ts | last ts | settle input first ts |
|---|---|---|---|---|---|
| s1 | watch_s1/before.jsonl | 40 (newest 20 used) | 2026-12-01T02:06:45 | 2026-12-01T03:10:45 | 2026-12-01T03:14:00 |
| stepB1 | watch_in/before_stepB1.jsonl | 40 (newest 20 used) | 2026-12-06T03:11:37 | 2026-12-06T10:02:01 | 2026-12-06T10:06:18 |
| e07v3 | watch_in/before_e07v3.jsonl | 40 (newest 20 used) | 2026-12-15T04:43:44 | 2026-12-15T06:02:44 | 2026-12-15T06:53:41 |
The state copies are work/chain_full/snap_<switch>, the pre-switch snapshots. Forecast ledger lines record time and are hash-chained before any settle line (evidence/real_settles/*/ledger.jsonl).

## Stage 1 pass line
Stage 1 needs 20 switches with 80% held. Here 3 switches were watched, and 3/3 held (15/15 forecasts). That is 3 of the 20 switches. Two of the three (s1, stepB1) are inert on copies, so only e07v3 counts as an informative switch: 1/20.

## Limits
- n=20 messages per forecast. fresh-shown old_k=0 on the real copies, so it can't discriminate there.
- same-block and top-kept are trivially old_k=n on old flags, so they detect only changes, not quality.
- Constructed control: earlier attempts (seeded, seeded2, seeded3 / e07v3b) showed no difference because the seeded turns did not query the corrected subjects. seeded4 used probe queries.
- Process: the first two e07v3 launches failed on arguments (repo path, then the library dir instead of lib_selfpln.metta). launch3 is the one reported.
