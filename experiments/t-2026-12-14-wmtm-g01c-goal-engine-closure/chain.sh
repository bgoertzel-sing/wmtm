#!/bin/bash
# g01c: r1 off+fix in parallel, then r2 off+fix in parallel (full 135 turns each)
E=/srv/hive-evidence/t-2026-12-14-wmtm-g01c-goal-engine-closure; cd $E
./run.sh off r1 & ./run.sh fix r1 & wait
./run.sh off r2 & ./run.sh fix r2 & wait
date +%T > chain_done.txt
