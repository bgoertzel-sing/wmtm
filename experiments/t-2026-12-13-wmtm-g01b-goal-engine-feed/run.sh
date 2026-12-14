#!/bin/bash
# g01b: order arms off | feed (eng + goal_feed_store) | fsug (sug + goal_feed_store); live speaker map + age cap off
# usage: run.sh <off|feed|fsug> <tag> [max_turns]
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed; cd $E
R=/home/openclaw/research-agent/projects/omegaclaw/g01b/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
X=""; [ -n "$3" ] && X="MAX_TURNS=$3"
case "$1" in off) A=off; F=0;; feed) A=eng; F=1;; fsug) A=sug; F=1;; *) echo "REFUSE arm $1"; exit 6;; esac
env GOAL_ARM=$A GOAL_FEED=$F GOAL_PEOPLE=1 GOAL_NOAGE=1 $X PROBES=__none__ SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 $R/experiments/t-2026-12-13-wmtm-g01b-goal-engine-feed/replay_g01b.py $R $S off_r 0 $2_$1.json $L > $2_$1.log 2>&1
echo "$(date +%T) $2_$1 rc=$?" >> runs.log
