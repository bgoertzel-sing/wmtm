#!/bin/bash
cd /srv/hive-evidence/t-2026-12-03-wmtm-s2-reasoner-replay/obs
export S2X_NO_SEMANTIC=1   # M-09 off in all arms, as in s2-interactions replay_s2all_s2x4_r2 (semantic recall >4.5 min/turn uncached)
R=/home/openclaw/research-agent/projects/omegaclaw/s2r/wmtm-wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
python3 replay_s2r.py $R $S s2all_off 55 s2all_off.json > s2all_off.log 2>&1 &
python3 replay_s2r.py $R $S defaults_r 55 defaults_r.json $L > defaults_r.log 2>&1; echo "defaults_r rc=$?" >> chain_rc.txt
python3 replay_s2r.py $R $S s2all_r 55 s2all_r.json $L > s2all_r.log 2>&1; echo "s2all_r rc=$?" >> chain_rc.txt
wait; echo CHAINDONE >> chain_rc.txt
