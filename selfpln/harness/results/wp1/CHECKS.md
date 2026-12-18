# WP1 ledger of checks (SANITY_GATE.md item 5): expected vs observed

| # | check | expected | observed | when |
|---|---|---|---|---|
| 1a | tests/test_by_unit.py (A.8 known answers) | 4 passed | 4 passed (281f0c3) | 2026-12-17 19:25 |
| 2 | wp1_collect_real.check() on pilot s-20261028 | DONE line, no assertion | DONE 8577 s; base 120, asked 30, pairs 20, running 14x90, labels 27, empty_turns 0 | 2026-12-17 22:56 |
| 3 | failure mode "all 14 changes identical to base" | not all 14 | 8 of 14 differ on 25..90 of 90 turns; 6 identical (see note A) | 2026-12-17 23:30 |
| 4 | pilot wall time reviewed before the other 11 | recorded | 8577 s (~3528 s base+asked, 14 copies ~340 s each) | 2026-12-17 23:24 |
| 1b | E1 canary: wp1_e1_real.py, PeTTa 76ae601, ../library/lib_selfpln.metta, canary collect dir = pilot with every running[w] := base, under 2 stretch names, rule AB, 2 draws | Retest held >= 0.85; side-by-side 200 of 200; no None truth | Retest held 1.000 for all 14 changes in both modes (script, by_stretch); 112 forecasts per ledger, 0 None, confidence 0.952..0.995; side link built from new==old, all True by construction (200/200); passes True, width ratio 0.350 | 2026-12-18 01:11 |
| 0 | determinism s-20261028 (gap 0), 2 unchanged copies | identical every turn | identical on all 120 turns (state hash + notes shown) | 2026-12-17 20:32 |
| 1b' | E1 canary rerun, same setup, 10 draws | as 1b | 1120 questions, 0 None; running!=base entries 0; Retest held 1.000 both modes, worst 1.000, width ratio 0.353, passes True; 280 side-link forecasts per ledger | 2026-12-18 01:15 |
| 0b | determinism s-20261122 (gap 2290 turns / 17885.8 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [] (results/wp1/determinism/s-20261122.json, fedd3b8) | 2026-12-18 04:15 |
| 0c | determinism s-20261124 (gap 3097 turns / 27656.9 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [] (results/wp1/determinism/s-20261124.json, 016f803) | 2026-12-18 05:45 |
| 0d | determinism s-20261112 (gap 1655 turns / 12602.7 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [] (results/wp1/determinism/s-20261112.json, 31dd6bd) | 2026-12-18 06:04 |
| 0e | determinism s-20261110 (gap 1344 turns / 9064.3 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical 120/120 (results/wp1/determinism/s-20261110.json) | 2026-12-18 07:57 |
| 0f | determinism s-20261109 (gap 1126 turns / 7560.4 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261109.json) | 2026-12-18 08:34 |
| 0g | determinism s-20261106 (gap 829 turns / 4156.3 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261106.json) | 2026-12-18 10:24 |
| 0h | determinism s-20261119 (gap 852 turns / 6243.3 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261119.json) | 2026-12-18 10:32 |
| 0i | determinism s-20261105 (gap 596 turns / 3575.6 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261105.json) | 2026-12-18 11:54 |
| 0j | determinism s-20261118 (gap 702 turns / 6156.9 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261118.json) | 2026-12-18 12:36 |
| 0k | determinism s-20261103 (gap 177 turns / 994.6 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261103.json) | 2026-12-18 12:30 |
| 0l | determinism s-20261028 rerun (wall times via perf_counter) vs committed row-0 copy | identical every turn within the run; notes shown equal to row 0 | within-run identical on all 120 turns; notes shown identical to row 0 on all 120 turns; per-turn state hashes differ from row 0 on every turn. Cause: PYTHONHASHSEED. Probe of 3 turns: seed 0 twice gave the same hashes, seed 1 differed. The diff of the two stores is only last-bit float differences in attention sti/ati/lti, which come from set-order summation. So the store is deterministic within one process and bit-exact across processes only with a fixed hash seed. E0 compares base and every change inside one process, so its comparisons are unaffected. The rerun file replaces row 0's (timings now wall time) | 2026-12-18 13:08 |
| 0m | determinism s-20261117 rerun (gap 0 turns / 0.5 s), 2 unchanged copies | identical every turn | identical per-turn state hashes on all 120 turns, differing_turns [], shown identical (results/wp1/determinism/s-20261117.json); determinism now covers 12 of 12 stretches | 2026-12-18 13:09 |
| 2b | wp1_collect_real.check() on E0 s-20261117 | DONE line, no assertion | DONE 16733 s; base 120, asked 30, pairs 20, running 14, labels 108, empty_turns 0; check() re-run on the reloaded json.gz passes after int-key restore (note C) | 2026-12-18 06:04 |
| 2c | wp1_collect_real.check() on E0 s-20261122 | DONE line, no assertion | DONE 21564 s; base 120, asked 30, pairs 20, running 14, labels 78, empty_turns 0; check() on the reloaded json.gz passes after int-key restore (note C) | 2026-12-18 09:30 |
| 2d | wp1_collect_real.check() on E0 s-20261124 | DONE line, no assertion | DONE 22878 s; base 120, asked 30, pairs 20, running 14, labels 138, empty_turns 0; check() on the reloaded json.gz passes after int-key restore (note C) | 2026-12-18 12:42 |
| 2e | wp1_collect_real.check() on E0 s-20261112 | DONE line, no assertion | DONE 16297 s; base 120, asked 30, pairs 20, running 14, labels 100, empty_turns 8 (empty-reply turns, labels on them excluded by check()); check() on the reloaded json.gz passes after int-key restore (note C) | 2026-12-18 14:18 |


Note on running the library: run.sh calls `swipl` from PATH; on this host it must be
PATH=/home/openclaw/research-agent/projects/omegaclaw/local/swipl-9.3.36/bin:$PATH (without it: "swipl: not found", refused by the gate, no answers).

Note A (pilot, 6 changes shown-identical to base on turns 30..119), reachability probes from the saved start:
- spread-add-0 / spread-add-25 / spread-fallback-25 / spread-fallback-50: flag written to _wmtm_flags.json and read by api.py; candidates and scores byte-identical for add_pct 0/10/25 and fallback 0/25 (turns 0..5, top_k=10000). The top-STI residents that add_pct would add are already in the keyword seeds (turns 0..3: 5/5, 7/7, 9/9, 12/12); 0 of turns 30..119 have an empty keyword seed set, so fallback never fires. Structural null, not a harness no-op.
- relevance-floor-0: reachable, admits 53..575 extra low-score candidates per turn, none reaches the top 10 shown.
- request-item-off: reachable, turns 0..9 from the start: shown differs on 1 turn (turn 6), store on 10; turns 0..4 only the user-* request item differs (by design), non-user store diffs from turn 5. Pilot turns 30..119: true null for shown.

| 1c | by_unit.by_unit (WP1, 281f0c3) vs counting.by_conversation (WP2 round 2, wmtm selfpln_wmtm/counting.py at 98a7ad1, branch head f854493) on 200 random grouped cases (seed 7, 2..12 groups of 2..29 cases) | identical (k_eff, n_eff) | 200 of 200 identical, 0 mismatches (checks/cmp_counting.py, checks/cmp_counting.out) | 2026-12-18 02:51 |

Note B (CoS 2026-12-18 02:46, by-conversation counting primary): already the pre-registered primary in b8170d9 (by stretch, A.8); pre-registration left unchanged; row 1c shows the WP1 module gives the same counts as the WP2 module.

Note C (06:04): the saved json.gz files hold JSON string keys for running/asked/store_has (json.dump turns int keys into str). check() inside the run passes (int keys); on a reloaded file it fails at 'running' until keys are restored with int(k). Analysis code that reads collect/*.json.gz must restore int keys. Re-checked: s-20261028 and s-20261117 both pass after restore.
