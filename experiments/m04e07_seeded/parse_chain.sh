#!/bin/bash
# t-2026-12-10-wmtm-m04-e07-seeded: drain the private task parse queue under the task share.
# Hard cap 60 counted calls total (parse_log rows); stops on any 429 / rate-limit / error status or share refusal loop.
E=/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded
cd /home/openclaw/research-agent/projects/omegaclaw/m04s/wt
for k in $(env | grep -o '^WMTM_[A-Z_]*'); do unset $k; done
CAP=60
while true; do
  used=$(grep -c '"ts"' $E/parse/sent1/parse_log.jsonl 2>/dev/null || echo 0)
  pend=$(timeout 60 python3 -c "import sys;sys.path.insert(0,'.');from wmtm import runtime_config as rc;from wmtm.parse_cache import ParseCache;print(ParseCache('$E/parse/sent1',cfg=rc.load_worker_config('$E/parse/worker_config.json')).pending())")
  echo "$(date +%T) used=$used pending=$pend" >> $E/obs/parse_chain.log
  if [ "$used" -ge "$CAP" ] || [ "$pend" = "0" ]; then echo "$(date +%T) DONE used=$used pending=$pend" >> $E/obs/parse_chain.log; touch $E/obs/parse_done.txt; exit 0; fi
  # 429 check on status/error text only (a bare '429' grep would match token counts and timestamps)
  if grep -qiE '(HTTP|status|error|code)[^,]{0,20}\b429\b|rate.?limit|too many requests' $E/parse/sent1/parse_log.jsonl $E/obs/parse_run.log 2>/dev/null; then echo "$(date +%T) STOP 429" >> $E/obs/parse_chain.log; touch $E/obs/parse_stop429.txt; exit 3; fi
  if grep -qE '"status": "(error|llm_error|failed)"' $E/parse/sent1/parse_log.jsonl 2>/dev/null; then echo "$(date +%T) STOP error row" >> $E/obs/parse_chain.log; touch $E/obs/parse_stop_err.txt; exit 4; fi
  n=$((CAP-used)); [ $n -gt 10 ] && n=10
  timeout 1800 python3 -m wmtm.workers.semparse_feed --dir $E/parse/sent1 --config $E/parse/worker_config.json --n $n >> $E/obs/parse_run.log 2>&1
  tail -1 $E/parse/sent1/worker_runs.jsonl | python3 -c "import json,sys;d=json.loads(sys.stdin.read());print('$(date +%T) run',d.get('status'),d.get('parsed'),d.get('notes'),d.get('share'))" >> $E/obs/parse_chain.log
  sleep 300
done
