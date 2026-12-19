# WP3 canary (sanity gate, PREREG section 2)
2026-12-19 01:20 PT. collect.py --wp3, seed 1, WMTM 8a6c45a (clean), 1 job, out ~/scratch/wp3/canary_on.
Compared with runs/conversation_001.json.gz (Ben's), key by key:
seed, needed, topics, base, store, at_once, running, back, five, nudge, asked: all SAME (11 of 11).
Extra keys only: sti (30 asked turns, 2730 values, 512 nonzero), asked_running (3 flags x turns 33, 45, 60, 90).
Result: the extra recording does not change the agent. PASS. Ids and counts only, no note text.
