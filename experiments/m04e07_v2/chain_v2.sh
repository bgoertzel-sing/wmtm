#!/bin/bash
# t-2026-12-12-wmtm-m04-e07-v2: full replay, 4 arms (off e07v2 sup v2both) x 2 runs, same 135 turns / 80 seeds / parses as v2r8b.
# Two arms in parallel, load gate (wait while load1>6). Done flag: v2_done.txt.
N=/srv/hive-evidence/t-2026-12-12-wmtm-m04-e07-v2/obs; cd $N
R=/home/openclaw/research-agent/projects/omegaclaw/m04v2/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
sha256sum /srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/parse/sent1/parsed.jsonl /tmp/m04s_j_all.metta > v2_inputs_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 14400 python3 replay_v2.py $R $S ${1}_r 0 v2_${1}_${2}.json $L > v2_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_v2.log; }
for pair in "off e07v2" "sup v2both"; do
  for rep in 1 2; do
    set -- $pair
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
    run $1 $rep & run $2 $rep & wait
  done
done
touch v2_done.txt
