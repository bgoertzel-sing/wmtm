#!/bin/bash
# g01b: wait for each run's off/feed/fsug JSON, then jaccard + recall_judge; copy text-free outputs to worktree
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed; cd $E
W=/home/openclaw/research-agent/projects/omegaclaw/g01b/wt/experiments/t-2026-12-13-wmtm-g01b-goal-engine-feed
for r in r1 r2; do
  while ! { grep -q "${r}_off rc=" runs.log && grep -q "${r}_feed rc=" runs.log && grep -q "${r}_fsug rc=" runs.log; }; do sleep 60; done
  python3 jaccard.py $r > jaccard_$r.json 2> jaccard_$r.err
  python3 recall_judge.py $r $E > recall_$r.out 2>&1
  cp jaccard_$r.json recall_$r.json $W/ 2>/dev/null
  echo "$(date +%T) finalize $r done" >> runs.log
done
echo FINALDONE > finalize_done.txt
