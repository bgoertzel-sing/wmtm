# Flag-off byte-identity to eb34fb6 (acceptance A5)

Method: tools/omega_turnover_replay.py replays dev6 do3 R_s1 (transcript sha256 5a73724a1b1d1fd4411405a1cf352656b715610b225a32ac838a2a1d71ab0739), first 120 records, snapshot every 10, with --fixed-clock, PYTHONHASHSEED=0, single-thread BLAS, HF offline, and WMTM_WM_TURNOVER unset (flag off, the default). It runs three times, one at a time (t2_scratch/fc_chain4.sh):
- fc4_base: a worktree at wmtm eb34fb6 (unmodified)
- fc4_fix_a, fc4_fix_b: this branch's working tree (fix + flag), run twice to check that runs are deterministic

Same replay tool: the tool is not part of eb34fb6, so this branch's copy of tools/omega_turnover_replay.py was put, untracked, in the base worktree (sha256 prefix a3647f20d261 in both trees). No wmtm/ file in the base worktree was changed.

Hash = sha256 of the sorted per-file sha256 list of the replay state directory (9 files, logs excluded; t2_scratch/hashcmp.sh).

| run | tree | exit | state hash | result json sha256 (prefix) |
|---|---|---|---|---|
| fc4_base | eb34fb6 | 0 | ef2de1b99cbc24e91188695f2c9613c066cd4db886427a67148f0a316bcb9e07 | 4c0666cd83d23629 |
| fc4_fix_a | fix, flag off | 0 | ef2de1b99cbc24e91188695f2c9613c066cd4db886427a67148f0a316bcb9e07 | 4c0666cd83d23629 |
| fc4_fix_b | fix, flag off | 0 | ef2de1b99cbc24e91188695f2c9613c066cd4db886427a67148f0a316bcb9e07 | 4c0666cd83d23629 |

Result: fix_a vs fix_b IDENTICAL, base vs fix_a IDENTICAL. The result JSONs are also byte-identical (cmp).
Scope: the identity check covers 120 records of one transcript on the omega replay path, plus the full wmtm test suite with the flag off. It is not a proof over every input. With the flag off, every new code path is behind runtime_config wm_turnover (default False).
