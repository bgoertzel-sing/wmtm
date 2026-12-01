#!/bin/bash
# known-answer smoke: same built spec, flag off vs on (miss) vs on (hit); big budget so no budget cut
set -u
W=/home/openclaw/research-agent/projects/omegaclaw/pqc/wmtm-wt; D=/home/openclaw/research-agent/projects/omegaclaw/pqc/ab_smoke
SRC=/srv/hive-evidence/t-2026-11-30-wmtm-s1-switch-retry/precheck3/spec.json
cd $W
for arm in off on_miss on_hit; do
  mkdir -p $D/$arm; cp $SRC $D/$arm/spec.json
  flag=0; [ $arm != off ] && flag=1
  [ $arm = on_hit ] && cp $D/on_miss/kbcache.* $D/$arm/ 2>/dev/null
  od=$D/$arm; [ $arm = on_hit ] && od=$D/on_miss
  WMTM_PC_SHADOW_KB_CACHE=$flag WMTM_PC_SHADOW_BUDGET=600 timeout 900 python3 -m wmtm.workers.pc_shadow --spec $D/$arm/spec.json --out $od/shadow_$arm.jsonl --keep-spec --timeout 5 --petta /home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/petta-3681b9b --vendor /home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor/pettachainer-bdae8d7e > $D/$arm.out 2>&1
  echo "$arm rc=$? $(date -u +%TZ)" >> $D/done.txt
done
