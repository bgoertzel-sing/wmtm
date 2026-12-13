#!/bin/bash
# rev3: arms eng | sug with live speaker map (GOAL_PEOPLE=1) and item-age cap off (GOAL_NOAGE=1); usage: run.sh <arm> <tag> [max_turns]
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev3; cd $E
R=/home/openclaw/research-agent/projects/omegaclaw/g01/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
X=""; [ -n "$3" ] && X="MAX_TURNS=$3"
env GOAL_ARM=$1 GOAL_PEOPLE=1 GOAL_NOAGE=1 $X PROBES=__none__ SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 $R/experiments/t-2026-12-13-wmtm-g01-goal-engine-ab/replay_g01.py $R $S off_r 0 $2_$1.json $L > $2_$1.log 2>&1
echo "$(date +%T) $2_$1 rc=$?" >> runs.log
