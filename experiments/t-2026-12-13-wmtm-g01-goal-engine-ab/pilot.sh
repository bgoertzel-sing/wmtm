#!/bin/bash
# t-2026-12-13-wmtm-g01-goal-engine-ab pilot: 3 turns, no probes, seed arm off_r, GOAL_ARM off|native|v2
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab; cd $E
R=/home/openclaw/research-agent/projects/omegaclaw/g01/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
run() { GOAL_ARM=$1 MAX_TURNS=3 PROBES=__none__ SEED_SET=all S2X_NO_SEMANTIC=1 timeout 3600 python3 replay_g01.py $R $S off_r 0 pilot_$1.json $L > pilot_$1.log 2>&1; echo "$(date +%T) pilot_$1 rc=$?" >> pilot.log; }
run off & run native & run v2 & wait
touch pilot_done.txt
