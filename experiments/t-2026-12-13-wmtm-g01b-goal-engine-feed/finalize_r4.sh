#!/bin/bash
# g01b rev2: second run per arm (r4). Off baseline r2_off (rev1/rev2 do not change the off path). Then SHA256SUMS over evidence.
E=/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed; cd $E
W=/home/openclaw/research-agent/projects/omegaclaw/g01b/wt/experiments/t-2026-12-13-wmtm-g01b-goal-engine-feed
GF=/tmp/s2r_off_r_mtdpq2ts/_wmtm_shadow/goalchainer; GS=/tmp/s2r_off_r_7v2xflq0/_wmtm_shadow/goalchainer
while ! { grep -q "r4_feed rc=" runs.log && grep -q "r4_fsug rc=" runs.log; }; do sleep 60; done
[ -e r4_off.json ] || ln -s r2_off.json r4_off.json
python3 $W/jaccard.py r4 > jaccard_r4.json 2> jaccard_r4.err
python3 $W/recall_judge.py r4 $E > recall_r4.out 2>&1
python3 $W/run2run.py $E $GF $GS r4 r3 > run2run_r4.out 2>&1
cp jaccard_r4.json recall_r4.json proposals_r4_summary.json $W/ 2>/dev/null
cp $W/*.py $W/*.sh $E/ 2>/dev/null
echo "$(date +%T) finalize r4 done" >> runs.log
find . -type f ! -name SHA256SUMS ! -name '*.nohup' ! -name finalize_r4_done.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
chmod -R g+rX $E 2>/dev/null
echo FINALDONE > finalize_r4_done.txt
