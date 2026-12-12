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
