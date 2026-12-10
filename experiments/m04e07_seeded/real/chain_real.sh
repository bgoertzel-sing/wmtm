#!/bin/bash
# rework 5 (review 4): real located pairs (9), 4 arms x 2, replay_real.py, same path as v2 replay.
E=/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded; cd $E/obs
R=/home/openclaw/research-agent/projects/omegaclaw/m04s/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
run() { SEED_SET=real PAIRS_FILE=pair_values_real.json S2X_NO_SEMANTIC=1 timeout 3600 python3 replay_real.py $R $S ${1}_r 0 real_${1}_${2}.json $L > real_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_real.log; }
for pair in "off m04" "e07 both"; do
  for rep in 1 2; do
    set -- $pair
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
    run $1 $rep & run $2 $rep & wait
  done
done
touch real_done.txt
