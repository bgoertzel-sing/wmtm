#!/bin/bash
# g01b: every 30s, per live replay state dir: store items, items with needs.marker sentence (ids/counts only)
W=/home/openclaw/research-agent/projects/omegaclaw/g01b/wt; E=/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed
cd $W
while [ ! -f $E/chain_done.txt ]; do
  for d in $(find /tmp -maxdepth 1 -name 's2r_off_r_*' -newer $E/run.sh); do
    python3 - "$d" <<'PY' >> $E/marker_samples.log 2>/dev/null
import sys,json,time,os
sys.path.insert(0,'.')
from wmtm.goals import needs
d=sys.argv[1]
try:
    it=json.load(open(d+'/_wmtm_state.json'))['store']['items']
    m=sorted(k for k,v in it.items() if any(needs.marker(s) for s in needs.sentences(str(v.get('content') or ''))))
    pp=d+'/_wmtm_shadow/goalchainer/proposals.jsonl'
    np=sum(1 for _ in open(pp)) if os.path.exists(pp) else 0
    print(time.strftime('%T'),os.path.basename(d),'items',len(it),'marker',len(m),'props',np,' '.join(m[:5]))
except Exception as e: print(time.strftime('%T'),os.path.basename(d),'ERR',type(e).__name__)
PY
  done
  sleep 30
done
