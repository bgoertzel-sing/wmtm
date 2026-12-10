#!/bin/bash
# t-2026-12-10-wmtm-m04-e07-seeded: full replay, 4 arms x 2 runs, same seeded journal (SEED_SET=all) and same seed parses.
# Waits for the parse chain to finish (parse_done.txt) or stop; two arms run in parallel (load gate: wait while load1>6).
E=/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded; cd $E/obs
R=/home/openclaw/research-agent/projects/omegaclaw/m04s/wt; S=/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions
L=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/memory/_wmtm_shadow/pc_shadow/worker_config.json
until [ -e parse_done.txt ] || [ -e parse_stop429.txt ] || [ -e parse_stop_err.txt ]; do sleep 120; done
sha256sum $E/parse/sent1/parsed.jsonl > arms_parsed_sha.txt
run() { SEED_SET=all S2X_NO_SEMANTIC=1 timeout 14400 python3 replay_seeded.py $R $S ${1}_r 0 seeded_${1}_${2}.json $L > seeded_${1}_${2}.log 2>&1; echo "$(date +%T) ${1}_${2} rc=$?" >> chain_arms.log; }
for pair in "off m04" "e07 both"; do
  for rep in 1 2; do
    set -- $pair
    while [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -gt 6 ]; do sleep 60; done
    run $1 $rep & run $2 $rep & wait
  done
done
python3 analyze_seeded.py seeded_summary.json seeded_*_[12].json >> chain_arms.log 2>&1
touch arms_done.txt
