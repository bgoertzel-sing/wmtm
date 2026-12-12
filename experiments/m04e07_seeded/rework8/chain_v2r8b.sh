#!/bin/bash
# rework 8b (sync before observe + REFUSE on empty recall; review 1 #1 race fix: worker wait before context read; #2 old_proved_subj): full replay, 4 arms x 2 runs, same seeded journal and parses.
# Waits for the parse chain to finish (parse_done.txt) or stop; two arms run in parallel (load gate: wait while load1>6).
E=/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded; cd $E/obs
R=/home/openclaw/research-agent/projects/omegaclaw/m04s/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
sha256sum $E/parse/sent1/parsed.jsonl > v2r8b_parsed_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 14400 python3 replay_seeded_v2.py $R $S ${1}_r 0 v2r8b_${1}_${2}.json $L > v2r8b_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_v2r8b.log; }
for pair in "off m04" "e07 both"; do
  for rep in 1 2; do
    set -- $pair
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
    run $1 $rep & run $2 $rep & wait
  done
done
python3 /home/openclaw/research-agent/projects/omegaclaw/m04s/wt/experiments/m04e07_seeded/analyze_seeded.py v2r8b_summary.json v2r8b_*_[12].json >> chain_v2r8b.log 2>&1
touch v2r8b_done.txt
