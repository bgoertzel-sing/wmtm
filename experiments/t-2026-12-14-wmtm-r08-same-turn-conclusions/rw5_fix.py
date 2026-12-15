"""r08 rework 5 (review 5) #1: parse-call windows from the runs' own per-turn start stamps (turn_t0, written by
api.py at each turn start) instead of directory ctime. Window = [turn_t0[0], max(turn_t0[-1]+last t_s, state mtime)].
Every parse_log row whose ts falls in the window counts as a call. Also records the gap between the log's last row
and the first turn start. Text-free output."""
import json,os
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/'
out={'rule':__doc__.strip(),'arms':{}}
for n in ('rw1_off_a','rw1_on_a','rw1_off_b','rw1_on_b','rw2_on_a','rw2_on_b'):
    r=json.load(open(E+n+'.json')); d=r['dir']; t0=r['turn_t0']
    assert isinstance(t0,list) and len(t0)==len(r['rows'])==135
    start=t0[0]; end=max(t0[-1]+r['rows'][-1]['t_s'], os.stat(d+'/_wmtm_state.json').st_mtime)
    p=d+'/_wmtm_shadow/semparse_cache/sent1/parse_log.jsonl'
    rows=[json.loads(l) for l in open(p)]
    w=[x for x in rows if start<=x['ts']<=end]; last=max(x['ts'] for x in rows)
    out['arms'][n]=dict(n_turns=len(t0),window_start_turn_t0_0=round(start,3),window_end=round(end,3),
        parse_log_rows_total=len(rows),parse_log_last_row_ts=round(last,3),
        last_row_before_first_turn_s=round(start-last,1),rows_after_first_turn=sum(1 for x in rows if x['ts']>=start),
        parse_calls_in_window=len(w),tokens_in_window=sum((x.get('total_tokens') or 0) for x in w),
        semparse_feed_flag=r['flags'].get('semparse_feed'))
json.dump(out,open('results/rw5/parse_calls_rw5.json','w'),indent=1)
for k,v in out['arms'].items(): print(k,v['parse_calls_in_window'],v['rows_after_first_turn'],v['last_row_before_first_turn_s'],v['semparse_feed_flag'])
