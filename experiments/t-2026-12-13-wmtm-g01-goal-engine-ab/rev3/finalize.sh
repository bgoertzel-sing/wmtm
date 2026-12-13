#!/bin/bash
# rev3: wait for each run's eng+sug JSON, then jaccard vs rev2 off + recall_judge; copy outputs to worktree rev3/
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev3; cd $E
W=/home/openclaw/research-agent/projects/omegaclaw/g01/wt/experiments/t-2026-12-13-wmtm-g01-goal-engine-ab/rev3
for r in r1 r2; do
  while ! { grep -q "${r}_eng rc=" runs.log && grep -q "${r}_sug rc=" runs.log; }; do sleep 60; done
  python3 jaccard.py $r > jaccard_$r.json 2> jaccard_$r.err
  python3 recall_judge.py $r $E > recall_$r.out 2>&1
  cp jaccard_$r.json recall_$r.json $W/ 2>/dev/null
  echo "$(date +%T) finalize $r done" >> runs.log
done
echo FINALDONE > finalize_done.txt
