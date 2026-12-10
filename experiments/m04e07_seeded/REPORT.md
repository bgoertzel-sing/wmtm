# t-2026-12-10-wmtm-m04-e07-seeded (rework v2): seeded replay of M-04 and E-07

Note: obs/* paths refer to the hive evidence dir. The scripts, v2_summary.json and m04_canary.json are mirrored here. The v1 files are in v1_superseded/. seed_manifest.json stays in the evidence dir only.

## Summary
The question was whether M-04 (contradiction resolution) and E-07 (statement corrections) resolve planted old/new value pairs during a turn-by-turn journal replay. **E-07 works on seeded pairs:** the store holds the current value for 12-13 of 60 probes, against 3 with E-07 off, and the context block shows the current value for 11-13, against 7. Old values are never proved current (0 in every arm). **M-04 adds nothing:** off and m04 give identical metrics, and so do e07 and both. Their probe-level differences (14-22/60 block_ids) stay inside the run-to-run noise floor (45-47/60). The M-04 canary explains why: M-04's contradiction handling fires 20/20 when the incoming item is the less likely one, but 0/20 when a newer seeded value arrives against an older resident, so it never retires an outdated value.

Open for decision: (1) M-04 as built cannot retire an outdated resident in favour of a newer value. Someone needs to decide on the design before more M-04 arms are run. (2) Under turn-by-turn feeding, E-07's WINDOW=1 is broken by writeback clusters landing between the anchor and the correction (see Disclosures). Widening the window is the likely fix.

## Setup (v2)
- obs/replay_seeded_v2.py feeds the journal turn by turn and refuses (exit 5) if a future turn is visible. There were 0 REFUSE lines and 0 tracebacks across all 8 runs.
- Arms: off, m04, e07, both. 2 runs each, 134 turns per run, 60 probes per run (30 natural C/X, 30 shaped SC/SX). Manifest: obs/seed_manifest.json.
- Driver: obs/chain_arms_v2.sh (log obs/chain_arms_v2.log, done flag obs/arms_v2_done.txt). All 8 runs exited with rc=0.
- Analysis: obs/analyze_seeded.py -> obs/v2_summary.json, then obs/report_tables_v2.py (text-free: ids, counts and flags only).
- Seed parsing credit: Khellar / Parser Clerk (parse/sent1).

## Results
SUCCESS, RETURN: | arm | current_right (per run) | query_right (per run) | query_old_shown (per run) | old_proved (per run) |
|---|---|---|---|---|
| off | [3, 3] | [7, 7] | [35, 30] | [0, 0] |
| m04 | [3, 3] | [7, 7] | [35, 30] | [0, 0] |
| e07 | [12, 13] | [11, 13] | [27, 29] | [0, 0] |
| both | [12, 13] | [11, 13] | [25, 28] | [0, 0] |

| run | journal lines | DerivedBelief | WMTMLTI | worker_runs | turns_with_admits |
|---|---|---|---|---|---|
| both_1 | 1512 | 0 | 72 | 12 | 38 |
| both_2 | 1449 | 0 | 69 | 15 | 38 |
| e07_1 | 1512 | 0 | 72 | 12 | 38 |
| e07_2 | 1449 | 0 | 69 | 15 | 38 |
| m04_1 | 1365 | 0 | 65 | 13 | 38 |
| m04_2 | 1365 | 0 | 65 | 11 | 39 |
| off_1 | 1365 | 0 | 65 | 13 | 38 |
| off_2 | 1365 | 0 | 65 | 11 | 39 |

| comparison | block_ids differ | flag rows differ | probes |
|---|---|---|---|
| off_1 vs m04_1 | 22 | 4 | 60 |
| off_2 vs m04_2 | 17 | 1 | 60 |
| e07_1 vs both_1 | 14 | 2 | 60 |
| e07_2 vs both_2 | 17 | 4 | 60 |
| off_1 vs off_2 | 47 | 13 | 60 |
| m04_1 vs m04_2 | 47 | 15 | 60 |
| e07_1 vs e07_2 | 47 | 8 | 60 |
| both_1 vs both_2 | 45 | 9 | 60 |
| off_1 vs e07_1 | 51 | 19 | 60 |
| off_2 vs e07_2 | 53 | 17 | 60 |


Reading: off==m04 and e07==both on every metric. E-07 vs off differs on 51-53/60 block_ids and 17-19 flag rows, mostly seeded SC probes where ltm_old/act_old go True->False and act_new goes False->True (E-07 retiring the old value).

## M-04 canary (obs/m04_canary.json, 20 pairs, through _admit_derived)
- new_seed_as_derived: contradiction fired 0/20; the resident was kept in all 20.
- unlikely_old_canary: contradiction fired 20/20 (1 evicted each).

## Noise floor
Same arm across pairs: 45-47/60 probes differ in block_ids. Arms within a pair: 14-22/60. Within-pair flag diffs never repeat with the same sign in both pairs.

## Disclosures
- 23/55 of the seed population overlaps with earlier tasks.
- Under turn-by-turn feeding, WMTM writeback clusters interleave between anchor and correction, which breaks E-07 WINDOW=1 (it caps E-07's gain; natural C/X text is not resolved by E-07 at all).
- The v1 results (seeded_*.json, seeded_summary.json, chain_arms.log; current_right 16, WMTMLTI 78/76) are SUPERSEDED by v2 because v1 leaked future turns. The v1 report is kept as obs/REPORT_v1_superseded.md for history only.
