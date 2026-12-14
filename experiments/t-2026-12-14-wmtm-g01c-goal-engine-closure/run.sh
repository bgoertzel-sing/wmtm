#!/bin/bash
# g01c: arms off | fix (eng + goal_feed_store + goal_plan_markers + goal_closure_taskid); live speaker map + age cap off
# usage: run.sh <off|fix> <tag> [max_turns]
E=/srv/hive-evidence/t-2026-12-14-wmtm-g01c-goal-engine-closure; cd $E
R=/home/openclaw/research-agent/projects/omegaclaw/g01c/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
X=""; [ -n "$3" ] && X="MAX_TURNS=$3"
case "$1" in off) A=off; F=0; G=0;; fix) A=eng; F=1; G=1;; *) echo "REFUSE arm $1"; exit 6;; esac
env GOAL_ARM=$A GOAL_FEED=$F GOAL_FIX=$G GOAL_PEOPLE=1 GOAL_NOAGE=1 GOAL_COPY_DIR=$E/goallogs/$2_$1 $X PROBES=__none__ SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 $R/experiments/t-2026-12-14-wmtm-g01c-goal-engine-closure/replay_g01c.py $R $S off_r 0 $E/$2_$1.json $L > $E/$2_$1.log 2>&1
echo "$(date +%T) $2_$1 rc=$?" >> runs.log
