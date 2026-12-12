| run | cr/sc | n | ltm_old | ltm_new | block_old | block_new | act_old | act_new | old_proved_any | old_proved_subj | journal lines | worker_runs | evicted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| off_1 | False/False | 60 | 28 | 29 | 19 | 14 | 25 | 16 | 7 | 0 | 1575 | 14 | 1728 |
| m04_1 | True/False | 60 | 28 | 29 | 19 | 14 | 25 | 16 | 7 | 0 | 1575 | 14 | 1728 |
| off_2 | False/False | 60 | 28 | 29 | 19 | 14 | 25 | 16 | 7 | 0 | 1575 | 14 | 1728 |
| m04_2 | True/False | 60 | 28 | 29 | 19 | 14 | 25 | 16 | 7 | 0 | 1575 | 14 | 1728 |
| e07_1 | False/True | 60 | 24 | 29 | 16 | 18 | 23 | 18 | 7 | 0 | 1407 | 18 | 1721 |
| both_1 | True/True | 60 | 24 | 29 | 16 | 18 | 23 | 18 | 7 | 0 | 1407 | 18 | 1721 |
| e07_2 | False/True | 60 | 24 | 29 | 18 | 15 | 24 | 19 | 7 | 0 | 1428 | 18 | 1706 |
| both_2 | True/True | 60 | 24 | 29 | 18 | 15 | 24 | 19 | 7 | 0 | 1428 | 18 | 1706 |

| comparison | probes with a flag diff | probes with a block_ids diff | probes with an old_proved diff |
|---|---|---|---|
| off_1 vs m04_1 | 0/60 | 0/60 | 0/60 |
| off_2 vs m04_2 | 0/60 | 0/60 | 0/60 |
| e07_1 vs both_1 | 0/60 | 0/60 | 0/60 |
| e07_2 vs both_2 | 0/60 | 0/60 | 0/60 |
| off_1 vs off_2 | 0/60 | 0/60 | 0/60 |
| m04_1 vs m04_2 | 0/60 | 0/60 | 0/60 |
| e07_1 vs e07_2 | 10/60 | 60/60 | 3/60 |
| both_1 vs both_2 | 10/60 | 60/60 | 3/60 |
| off_1 vs e07_1 | 10/60 | 58/60 | 6/60 |
| off_2 vs e07_2 | 12/60 | 60/60 | 6/60 |

E-07 vs off, flag diffs in both pairs: 7 (C36, SC23, SC34, SC36, SC52, SX09, X19); of these not flipping between e07 replicates: 5 (C36, SC23, SC34, SC36, SC52).
e07_1 vs e07_2 flag flips: 10 (C08, C35, C52, SC43, SX03, SX09, SX30, X09, X19, X41).
