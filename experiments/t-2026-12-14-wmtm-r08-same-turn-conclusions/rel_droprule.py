import json
from collections import defaultdict
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions'
S='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/stats/'
L=json.load(open(S+'rel_labels.json')); key=json.load(open(S+'rel_key_PRIVATE.json'))
grp={}
for rid,items in key.items():
    g='R' if rid in L['R'] else ('B' if rid in L['B'] else 'NR')
    for arm,iid in items: grp[(arm,iid)]=(rid,g)
out={'rule':L['rule'],'per_arm':{},'items':[]}
for arm in ('off_a','off_b','on_a','on_b'):
    d=json.load(open(E+'/rw1_%s.json'%arm))['r08_derived']
    c=defaultdict(lambda: defaultdict(int))
    for iid,v in d.items():
        if (arm,iid) not in grp: continue
        rid,g=grp[(arm,iid)]
        on_time = v['lag_admit']==0
        shown_on_time = v['lag_shown']==0
        for sel in ({'R':['R','RB'],'B':['RB'],'NR':[]}[g]+['ALL']):
            c[sel]['n']+=1; c[sel]['admit_on_time']+=on_time; c[sel]['shown_on_time']+=shown_on_time
            c[sel]['admit_late']+= (v['lag_admit'] is not None and v['lag_admit']>0)
            c[sel]['admit_never']+= v['lag_admit'] is None
        out['items'].append(dict(arm=arm,item_id=iid,rid=rid,rel=g,lag_admit=v['lag_admit'],lag_shown=v['lag_shown']))
    out['per_arm'][arm]={k:dict(x) for k,x in c.items()}
for arm,x in out['per_arm'].items(): print(arm,x)
json.dump(out,open(S+'rel_worksheet_rw1.json','w'),indent=1)
