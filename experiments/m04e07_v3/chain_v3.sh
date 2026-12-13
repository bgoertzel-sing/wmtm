#!/bin/bash
# t-2026-12-12-wmtm-e07-v3: full replay, 2 arms (off v3both), 135 turns / seeds all / same parses as v2. Parallel, load gate. Done flag v3_done.txt.
N=/srv/hive-evidence/t-2026-12-12-wmtm-e07-v3/obs; cd $N
R=/home/openclaw/research-agent/projects/omegaclaw/e07v3/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
sha256sum /srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/parse/sent1/parsed.jsonl /tmp/m04s_j_all.metta > v3_inputs_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 replay_v3.py $R $S ${1}_r 0 v3_${1}_1.json $L > v3_${1}_1.log 2>&1; echo "$(date +%T) ${1}_1 rc=$?" >> chain_v3.log; }
while [ "$(cut -d" " -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
run off & run v3both & wait
touch v3_done.txt
