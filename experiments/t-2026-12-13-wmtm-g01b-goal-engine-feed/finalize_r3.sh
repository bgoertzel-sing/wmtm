#!/bin/bash
# g01b rev1: r3 has only feed/fsug arms (no r3_off). Off arm does not read the goal feed, so r2_off is the baseline
# (same 135 turn keys, checked 19:52). Linked as r3_off.json; stated in REPORT.
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed; cd $E
W=/home/openclaw/research-agent/projects/omegaclaw/g01b/wt/experiments/t-2026-12-13-wmtm-g01b-goal-engine-feed
while ! { grep -q "r3_feed rc=" runs.log && grep -q "r3_fsug rc=" runs.log; }; do sleep 60; done
[ -e r3_off.json ] || ln -s r2_off.json r3_off.json
python3 $W/jaccard.py r3 > jaccard_r3.json 2> jaccard_r3.err
python3 $W/recall_judge.py r3 $E > recall_r3.out 2>&1
cp jaccard_r3.json recall_r3.json $W/ 2>/dev/null
echo "$(date +%T) finalize r3 done" >> runs.log
echo FINALDONE > finalize_r3_done.txt
