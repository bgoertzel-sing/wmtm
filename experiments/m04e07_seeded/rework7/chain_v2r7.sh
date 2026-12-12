#!/bin/bash
# rework 7 (review 6 #2, old_proved at probe time): full replay, 4 arms x 2 runs, same seeded journal (SEED_SET=all) and same seed parses.
# Waits for the parse chain to finish (parse_done.txt) or stop; two arms run in parallel (load gate: wait while load1>6).
E=/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded; cd $E/obs
R=/home/openclaw/research-agent/projects/omegaclaw/m04s/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
sha256sum $E/parse/sent1/parsed.jsonl > v2r7_parsed_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 14400 python3 replay_seeded_v2.py $R $S ${1}_r 0 v2r7_${1}_${2}.json $L > v2r7_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_v2r7.log; }
for pair in "off m04" "e07 both"; do
  for rep in 1 2; do
    set -- $pair
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
    run $1 $rep & run $2 $rep & wait
  done
done
python3 analyze_seeded.py v2r7_summary.json v2r7_*_[12].json >> chain_v2r7.log 2>&1
touch v2r7_done.txt
