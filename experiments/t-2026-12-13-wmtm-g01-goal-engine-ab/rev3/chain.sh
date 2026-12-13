#!/bin/bash
# rev3 chain: r1 then r2, arms eng+sug concurrently (off reused from rev2: off arm ignores GOAL_PEOPLE/GOAL_NOAGE)
cd /srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev3
for r in r1 r2; do ./run.sh eng $r & ./run.sh sug $r & wait; done
echo CHAINDONE > chain_done.txt
