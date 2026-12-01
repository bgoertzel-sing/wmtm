#!/bin/bash
# A/B on captured live built specs: off vs on (shared server dir: first = miss, later = hit). Big budget so no budget cut.
set -u
W=/home/openclaw/research-agent/projects/omegaclaw/pqc/wmtm-wt; D=/home/openclaw/research-agent/projects/omegaclaw/pqc/ab_live
V=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos/vendor
mkdir -p $D/off $D/on; cd $W
for f in "$@"; do
  b=$(basename $f .built.json)
  for arm in off on; do
    flag=0; [ $arm = on ] && flag=1
    cp $f $D/$arm/$b.json
    s=$(date +%s.%N)
    WMTM_PC_SHADOW_KB_CACHE=$flag WMTM_PC_SHADOW_BUDGET=600 timeout 1200 python3 -m wmtm.workers.pc_shadow --spec $D/$arm/$b.json --out $D/$arm/shadow.jsonl --timeout 5 --petta $V/petta-3681b9b --vendor $V/pettachainer-bdae8d7e > $D/$arm/$b.out 2>&1
    echo "$b $arm rc=$? wall=$(python3 -c "import time;print(round(time.time()-$s,2))") load=$(cut -d' ' -f1 /proc/loadavg) $(date -u +%TZ)" >> $D/done.txt
  done
done
echo ALLDONE >> $D/done.txt
