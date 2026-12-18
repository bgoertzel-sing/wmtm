# WP1 ledger of checks (SANITY_GATE.md item 5): expected vs observed

| # | check | expected | observed | when |
|---|---|---|---|---|
| 1a | tests/test_by_unit.py (A.8 known answers) | 4 passed | 4 passed (281f0c3) | 2026-12-17 19:25 |
| 2 | wp1_collect_real.check() on pilot s-20261028 | DONE line, no assertion | DONE 8577 s; base 120, asked 30, pairs 20, running 14x90, labels 27, empty_turns 0 | 2026-12-17 22:56 |
| 3 | failure mode "all 14 changes identical to base" | not all 14 | 8 of 14 differ on 25..90 of 90 turns; 6 identical (see note A) | 2026-12-17 23:30 |
| 4 | pilot wall time reviewed before the other 11 | recorded | 8577 s (~3528 s base+asked, 14 copies ~340 s each) | 2026-12-17 23:24 |
| 1b | E1 canary: wp1_e1_real.py, PeTTa 76ae601, ../library/lib_selfpln.metta, canary collect dir = pilot with every running[w] := base, under 2 stretch names, rule AB, 2 draws | Retest held >= 0.85; side-by-side 200 of 200; no None truth | Retest held 1.000 for all 14 changes in both modes (script, by_stretch); 112 forecasts per ledger, 0 None, confidence 0.952..0.995; side link built from new==old, all True by construction (200/200); passes True, width ratio 0.350 | 2026-12-18 01:11 |

Note on running the library: run.sh calls `swipl` from PATH; on this host it must be
PATH=/home/openclaw/research-agent/projects/omegaclaw/local/swipl-9.3.36/bin:$PATH (without it: "swipl: not found", refused by the gate, no answers).

Note A (pilot, 6 changes shown-identical to base on turns 30..119), reachability probes from the saved start:
- spread-add-0 / spread-add-25 / spread-fallback-25 / spread-fallback-50: flag written to _wmtm_flags.json and read by api.py; candidates and scores byte-identical for add_pct 0/10/25 and fallback 0/25 (turns 0..5, top_k=10000). The top-STI residents that add_pct would add are already in the keyword seeds (turns 0..3: 5/5, 7/7, 9/9, 12/12); 0 of turns 30..119 have an empty keyword seed set, so fallback never fires. Structural null, not a harness no-op.
- relevance-floor-0: reachable, admits 53..575 extra low-score candidates per turn, none reaches the top 10 shown.
- request-item-off: reachable, turns 0..9 from the start: shown differs on 1 turn, store on 10.
# WP1 checks ledger (SANITY_GATE.md item 5): expected vs observed

| When (PT) | Check | Expected | Observed | Verdict |
|---|---|---|---|---|
| 2026-12-17 20:32 | Determinism s-20261028 (gap 0), 2 unchanged copies | identical every turn | identical on all 120 turns | pass |
| 2026-12-17 23:2x | Pilot E0 s-20261028, check() | well-formed unit | written, 8577 s wall | pass |
| 2026-12-18 00:16-01:11 | Reachability of 6 zero-diff changes on pilot | flag reaches code | spread-add-0/25, spread-fallback-25/50: flag read, no effect (top-STI seeds already keyword seeds 5/5..12/12; 0/90 turns with empty keyword seeds, fallback never fires). relevance-floor-0: 53-575 extra candidates/turn, none in top 10. request-item-off: non-user store diffs from turn 5, 1 shown diff on turn 6 (turns 0-9). | not no-ops; true nulls on this stretch |
| 2026-12-18 01:15 | E1 canary (SANITY_GATE 1b): 2 copies of pilot with running == base for all 14 changes, rule AB, 10 draws, same Library/PeTTa path | Retest held >= 85%; side link 200/200 | 0 running!=base entries; 1120 questions, 0 null answers; Retest held 1.000 (script and by_stretch), worst 1.000, width ratio 0.353 | pass |
