#!/bin/bash
# t-2026-12-12-wmtm-e07-v3 rework 2: both-flags arm v3both (statement_corrections_v3 + value_supersession) x2 at reviewed code, to settle X03 vs C03. Done flag v3rw2_done.txt.
N=/srv/hive-evidence/t-2026-12-12-wmtm-e07-v3/obs; cd $N
R=/home/openclaw/research-agent/projects/omegaclaw/e07v3/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
(cd $R && git rev-parse HEAD) > v3rw2_head.txt
sha256sum /srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/parse/sent1/parsed.jsonl /tmp/m04s_j_all.metta > v3rw2_inputs_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 21600 python3 replay_v3.py $R $S ${1}_r 0 v3_${1}_${2}.json $L > v3_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_v3.log; }
while [ "$(cut -d" " -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
run v3both 2 & run v3both 3 & wait
touch v3rw2_done.txt
