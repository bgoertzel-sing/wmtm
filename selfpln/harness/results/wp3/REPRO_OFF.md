# WP3: Ben's e2 still reproduces with the new code off
2026-12-19 01:23 PT, after commit a058fb5 (collect.py --wp3 off by default; wp3.py not imported by e2_time.py).
python3 experiments/e2_time.py runs PETTA ../library/lib_selfpln.metta (Ben's runs/, seeds 1-24, PeTTa of WP0, swipl 9.3.36)
compared with results/e2_time.txt without the 'took' line: 19 of 19 lines identical (diff empty).
