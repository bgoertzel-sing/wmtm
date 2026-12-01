#!/bin/bash
# rev1 watch: per 5 min, last pc_shadow row triggers + recall-by-id (each known item's original head present exactly once) + user-turn count since start
R=/home/openclaw/research-agent/projects/omegaclaw/protocosmo2/iter-port/repos; E=/srv/hive-evidence/t-2026-12-01-wmtm-writeback-live-off; L=/home/openclaw/.openclaw/protocosmo2-supervisor.log
J=$R/memory/_journal/journal.metta; B=$(awk '{print $2}' $E/rev1/turns_base.txt)
END=$(date -u -d 2026-12-01T07:15:00Z +%s)
while [ $(date -u +%s) -lt $END ]; do
  row=$(tail -1 $R/memory/_wmtm_shadow/pc_shadow/shadow.jsonl | python3 -c "import sys,json;r=json.loads(sys.stdin.read());print('cycle=%s status=%s add_fail=%s pred_fail=%s build_error=%s timeouts=%s canary_ok=%s neg_ok=%s'%(r.get('cycle'),r.get('status'),r.get('add_fail'),r.get('pred_fail'),r.get('build_error'),r.get('timeouts'),(r.get('canary')or{}).get('ok'),(r.get('neg')or{}).get('ok')))" 2>&1)
  rec=""; for i in $(cat $E/rev1/known_ids.txt); do rec="$rec $i:$(grep -c "^;;; BEGIN MemoryCluster $i\$" $J)"; done
  turns=$(tail -c +$B $L | grep -a -c "cite as telegram")
  echo "$(date -u +%FT%TZ) $row recall_by_id[$rec ] user_turns_since_start=$turns enrich=$(grep -c 'wmtm-enrich-' $J)" >> $E/rev1/watch_extra.log
  sleep 300
done
echo "$(date -u +%FT%TZ) WATCH_END" >> $E/rev1/watch_extra.log
