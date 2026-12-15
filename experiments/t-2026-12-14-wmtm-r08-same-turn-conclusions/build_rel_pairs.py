import json,random,re,sys
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions'
JIN='/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev2/inputs/m04s_j_all.metta'
key=json.load(open('/tmp/r08rw/stats/blind_key_PRIVATE.json'))
J=open(JIN,encoding='utf-8').read()
def note(cid):
    m=re.search(r'\(EventNote ev-%s "(.*?)"\)'%re.escape(cid),J,re.S)
    return m.group(1)[:1200] if m else None
runs={a:json.load(open(E+'/rw1_%s.json'%a)) for a in ('off_a','off_b','on_a','on_b')}
pairs=[];miss=0
for arm,iid,text in key['rows']:
    r=runs[arm]; d=r['r08_derived'].get(iid)
    if d is None: miss+=1; continue
    t=d['derive_turn']; q=r['rows'][t]['query']; ctx=note(q)
    if ctx is None: miss+=1
    pairs.append(dict(arm=arm,item_id=iid,turn=t,query=q,conclusion=text,turn_text=ctx))
# dedupe by (conclusion,query) so identical pairs get one judgment
uniq={}
for p in pairs: uniq.setdefault((p['conclusion'],p['query']),[]).append(p)
keys=list(uniq); random.Random(20261214).shuffle(keys)
blind=[];pkey={}
for i,k in enumerate(keys):
    rid='R%03d'%i; pkey[rid]=[(p['arm'],p['item_id']) for p in uniq[k]]
    blind.append(dict(rid=rid,turn_text=uniq[k][0]['turn_text'],conclusion=k[0]))
json.dump(blind,open('/tmp/r08rw/stats/rel_blind_text.json','w'),indent=1)
json.dump(pkey,open('/tmp/r08rw/stats/rel_key_PRIVATE.json','w'),indent=1)
print('pairs',len(pairs),'unique',len(blind),'missing',miss)
