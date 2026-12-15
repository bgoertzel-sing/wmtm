"""r08 rework 4 (review 4): (1) relevance re-judged blind over all 64 unique (conclusion, turn) pairs incl. the
recovered item, one shuffle (seed 4040, fresh Q-ids, arm hidden); worksheet rebuilt only from those labels.
(2) Do-1 table of SHOWN timing (on-time / late / never) next to admission timing, all six arms. Text-free outputs."""
import json
from collections import defaultdict
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/'
R='results/rw4/'
L=json.load(open(R+'rel4_labels.json')); key=json.load(open('/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/blind/rel4_key_PRIVATE.json'))
grp={}
for rid,items in key.items():
    g='R' if rid in L['R'] else ('B' if rid in L['B'] else 'NR')
    for arm,iid in items: grp[(arm,iid)]=(rid,g)
def timing(v):
    la,ls=v['lag_admit'],v['lag_shown']
    return dict(admit_on_time=int(la==0),admit_late=int(la is not None and la>0),admit_never=int(la is None),
                shown_on_time=int(ls==0),shown_late=int(ls is not None and ls>0),shown_never=int(ls is None))
# (2) Do-1 table over ALL derived items, every arm
do1={}
for a in ('off_a','on_a','off_b','on_b','rw2_on_a','rw2_on_b'):
    n=('rw1_'+a) if not a.startswith('rw2') else a
    d=json.load(open(E+n+'.json'))['r08_derived']; c=defaultdict(int)
    for v in d.values():
        c['n']+=1
        for k,x in timing(v).items(): c[k]+=x
    do1[a]=dict(c)
# (1) relevance worksheet, seeded-40 sample, labels only from the rw4 blind pass
ws={'rule':L['rule'],'per_arm':{},'items':[]}
for a in ('off_a','on_a','off_b','on_b'):
    d=json.load(open(E+'rw1_%s.json'%a))['r08_derived']
    samp=json.load(open('results/rw1/lag_%s.json'%a))['blind_sample_ids']
    c=defaultdict(lambda: defaultdict(int))
    for iid in samp:
        rid,g=grp[(a,iid)]; v=d[iid]; t=timing(v)
        for sel in {'R':['R','RB'],'B':['RB'],'NR':[]}[g]+['ALL']:
            c[sel]['n']+=1
            for k,x in t.items(): c[sel][k]+=x
        ws['items'].append(dict(arm=a,item_id=iid,rid=rid,rel=g,lag_admit=v['lag_admit'],lag_shown=v['lag_shown']))
    ws['per_arm'][a]={k:dict(x) for k,x in c.items()}
assert all(ws['per_arm'][a]['ALL']['n']==40 for a in ws['per_arm'])
json.dump(do1,open(R+'do1_timing_table.json','w'),indent=1)
json.dump(ws,open(R+'rel_worksheet_rw4.json','w'),indent=1)
print(json.dumps(do1))
for a,x in ws['per_arm'].items(): print(a,{k:(v['n'],v['admit_on_time'],v['shown_on_time'],v['shown_late'],v['shown_never']) for k,v in x.items()})
