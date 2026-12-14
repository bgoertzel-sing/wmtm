#!/bin/bash
E=/srv/hive-evidence/t-2026-12-14-wmtm-g01c-goal-engine-closure; cd $E
while [ ! -f chain_done.txt ]; do sleep 60; done
python3 analyze_g01c.py $E > analyze.out 2>&1; date +%T > finalize_done.txt
