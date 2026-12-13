#!/bin/bash
# t-2026-12-12-wmtm-e07-v3 rework 1: order arms off + e07v3 (value_supersession OFF), 2 runs each. off_1 exists (flags-off path unchanged by rework). Runs off_2, e07v3_1, e07v3_2 in parallel. Done flag v3rw1_done.txt.
N=/srv/hive-evidence/t-2026-12-12-wmtm-e07-v3/obs; cd $N
R=/home/openclaw/research-agent/projects/omegaclaw/e07v3/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
(cd $R && git rev-parse HEAD) > v3rw1_head.txt
sha256sum /srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/parse/sent1/parsed.jsonl /tmp/m04s_j_all.metta > v3rw1_inputs_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 replay_v3.py $R $S ${1}_r 0 v3_${1}_${2}.json $L > v3_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_v3.log; }
while [ "$(cut -d" " -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
run off 2 & run e07v3 1 & run e07v3 2 & wait
touch v3rw1_done.txt
