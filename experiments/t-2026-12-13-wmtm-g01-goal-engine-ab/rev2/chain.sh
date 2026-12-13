#!/bin/bash
# rev2 full: 135 stored turns, 2 runs/arm, 3 arms concurrent per batch
cd /srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev2
for r in r1 r2; do ./run.sh off $r & ./run.sh eng $r & ./run.sh sug $r & wait; done
echo CHAINDONE $(date +%T) > chain_done.txt
