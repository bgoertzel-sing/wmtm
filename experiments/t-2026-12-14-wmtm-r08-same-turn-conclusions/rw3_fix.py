"""r08 rework 3 (review 3): (1) C/U/W over the SHOWN population, (2) committed per-arm parse-call counts,
(3) replicate-A 40th sampled item completed. Writes text-free outputs under results/rw3/."""
import json, os, random
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/'
S='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/stats/'
R='results/rw3/'
MISS='derived-pc_deduction-22717-577f2348'
ARMS={'off_a':'rw1_off_a','on_a':'rw1_on_a','off_b':'rw1_off_b','on_b':'rw1_on_b','rw2_on_a':'rw2_on_a','rw2_on_b':'rw2_on_b'}
runs={a:json.load(open(E+n+'.json')) for a,n in ARMS.items()}
key=json.load(open(S+'blind_key_PRIVATE.json'))
txt={(a,i):t for a,i,t in key['rows']}
labels=json.load(open('results/rw1/blind_item_labels.json'))
lab={(r['arm'],r['item_id']):r['label'] for r in labels}
rec=json.load(open(S+'recovered_22717.json'))
assert rec['item_id']==MISS
# (3) the 40th item: its text equals an already blind-labelled conclusion (same text, other cycle) -> same C/U/W label
same=[(a,i) for (a,i),t in txt.items() if t==rec['text']]
inh={lab[k] for k in same}; assert len(inh)==1, inh
inh=inh.pop()
fix3={'item_id':MISS,'arms':['off_a','on_a'],'text_recovery':'re-rendered from pc_shadow shadow.jsonl.1 cycle 22717 query goals; md5(text)[:8]==577f2348 (the id suffix) for exactly one goal',
      'cuw_label':inh,'cuw_label_source':'identical conclusion text was already labelled blind (%d rows, ids %s)'%(len(same),sorted({i for _,i in same})),
      'rel_label':'NR','rel_label_source':'new (conclusion, turn) pair R063, labelled by the same R/B/NR rule; it is identical in off_a and on_a, so knowing the arm cannot bias the label (not shuffled with the other 63)'}
ids_ok={}
for a in ('off_a','on_a','off_b','on_b'):
    d=runs[a]['r08_derived']; ids=sorted(d); random.Random(20261214).shuffle(ids)
    samp=ids[:40]; ids_ok[a]=samp==json.load(open('results/rw1/lag_%s.json'%a))['blind_sample_ids']
    for i in samp:
        if (a,i) not in lab: assert i==MISS; lab[(a,i)]=inh
cuw40={}
for a in ('off_a','on_a','off_b','on_b'):
    c={'C':0,'U':0,'W':0}
    for (aa,i),l in lab.items():
        if aa==a: c[l]+=1
    c['n']=sum(c.values()); cuw40[a]=c
# (1) shown population
shown={}
for a,r in runs.items():
    d=r['r08_derived']; rows=[]
    for i,e in d.items():
        if e['first_shown_turn'] is None: continue
        l=lab.get((a,i)) or lab.get(('off_'+a[-1] if a.startswith('rw2') else a,i))
        if l is None:  # label by identical id in any arm (same id = same text by construction of the id)
            l=next((v for (aa,ii),v in lab.items() if ii==i),None)
        rows.append({'item_id':i,'derive_turn':e['derive_turn'],'first_shown_turn':e['first_shown_turn'],'lag_shown':e['lag_shown'],'cuw':l})
    c={'C':0,'U':0,'W':0,'unlabelled':0}
    for x in rows: c[x['cuw'] or 'unlabelled']+=1
    shown[a]={'n_derived':len(d),'n_shown':len(rows),'cuw_of_shown':c,'shown_items':rows}
# (2) parse calls during each run.  Window = [run dir creation, final state write]; a parse call writes one
# parse_log row (status/ts).  NB 'cached' in parse_log is a cache-read TOKEN count (int), not a flag, so it is
# not used to decide whether a call happened: any row inside the window is a call.
pc={}
for a,r in runs.items():
    d=r['dir']; p=d+'/_wmtm_shadow/semparse_cache/sent1/parse_log.jsonl'
    t0=os.stat(d).st_ctime; t1=os.stat(d+'/_wmtm_state.json').st_mtime
    rows=[json.loads(l) for l in open(p)] if os.path.exists(p) else []
    w=[x for x in rows if t0<=x.get('ts',0)<=t1]
    pc[a]={'parse_log_rows_total':len(rows),'parse_log_last_row_ts':round(max(x['ts'] for x in rows),1) if rows else None,
           'parse_log_mtime':round(os.stat(p).st_mtime,1) if os.path.exists(p) else None,
           'run_window':[round(t0,1),round(t1,1)],'parse_calls_in_run_window':len(w),
           'tokens_in_run_window':sum((x.get('total_tokens') or 0) for x in w),
           'log_untouched_during_run':(os.stat(p).st_mtime<t0) if os.path.exists(p) else True,
           'semparse_feed_flag':r['flags'].get('semparse_feed')}
json.dump({'rule':'C/U/W of the conclusions actually shown (first_shown_turn not null), labels from the blind C/U/W pass','per_arm':shown},open(R+'cuw_shown.json','w'),indent=1)
json.dump(pc,open(R+'parse_calls.json','w'),indent=1)
json.dump({'fix':fix3,'sample_ids_match_seed':ids_ok,'cuw_seeded40':cuw40},open(R+'sample40_complete.json','w'),indent=1)
a=json.load(open('results/rw1/arms_summary.json'))
for k in a: a[k]['parse_calls']=pc[k]['parse_calls_in_run_window']
json.dump(a,open(R+'arms_summary_rw3.json','w'),indent=1)
print(json.dumps({k:(v['n_shown'],v['cuw_of_shown']) for k,v in shown.items()}))
print(json.dumps({k:(v['parse_calls_in_run_window'],v['tokens_in_run_window'],v['log_untouched_during_run'],v['semparse_feed_flag']) for k,v in pc.items()}))
print(ids_ok, cuw40, inh)

# relevance worksheet completed to 40/40 (R063 = the recovered pair)
w=json.load(open('results/rw2/rel_worksheet_rw1.json'))
for a in ('off_a','on_a'):
    e=runs[a]['r08_derived'][MISS]
    w['items'].append(dict(arm=a,item_id=MISS,rid='R063',rel='NR',lag_admit=e['lag_admit'],lag_shown=e['lag_shown']))
    al=w['per_arm'][a]['ALL']; al['n']+=1; al['admit_on_time']+=(e['lag_admit']==0); al['shown_on_time']+=(e['lag_shown']==0)
    al['admit_late']+=(e['lag_admit'] is not None and e['lag_admit']>0); al['admit_never']+=(e['lag_admit'] is None)
w['note_rw3']='R063 added for the recovered 40th replicate-A item; see sample40_complete.json'
json.dump(w,open(R+'rel_worksheet_rw3.json','w'),indent=1)
print({a:w['per_arm'][a]['ALL']['n'] for a in w['per_arm']}, {a:(w['per_arm'][a]['R'],w['per_arm'][a]['RB']) for a in ('off_a','on_a')})
