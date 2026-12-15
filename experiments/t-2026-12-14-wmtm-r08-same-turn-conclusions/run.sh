#!/bin/bash
# r08: off arm of the g01c harness (reasoner on, goal arm off) + per-derived-id derive/admit/first-shown turn tracking
# usage: run.sh <tag> [max_turns]
E=/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions; mkdir -p $E; cd $E
R=/home/openclaw/research-agent/projects/omegaclaw/r08/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
X=""; [ -n "$2" ] && X="MAX_TURNS=$2"
env GOAL_ARM=off GOAL_FEED=0 GOAL_FIX=0 GOAL_PEOPLE=1 GOAL_NOAGE=1 GOAL_COPY_DIR=$E/goallogs/$1 $X PROBES=__none__ SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 $R/experiments/t-2026-12-14-wmtm-r08-same-turn-conclusions/replay_r08.py $R $S off_r 0 $E/$1.json $L > $E/$1.log 2>&1
echo "$(date +%T) $1 rc=$?" >> runs.log
