import json,random,re
E='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions'
JIN='/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab/rev2/inputs/m04s_j_all.metta'
S='/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/stats/'
key=json.load(open(S+'blind_key_PRIVATE.json'))
rec=json.load(open(S+'recovered_22717.json'))
rows=list(key['rows'])+[[a,rec['item_id'],rec['text']] for a in ('off_a','on_a')]
J=open(JIN,encoding='utf-8').read()
def note(cid):
    m=re.search(r'\(EventNote ev-%s "(.*?)"\)'%re.escape(cid),J,re.S)
    return m.group(1)[:1200] if m else None
runs={a:json.load(open(E+'/rw1_%s.json'%a)) for a in ('off_a','off_b','on_a','on_b')}
uniq={};miss=0
for arm,iid,text in rows:
    d=runs[arm]['r08_derived'].get(iid)
    if d is None: miss+=1; continue
    q=runs[arm]['rows'][d['derive_turn']]['query']; ctx=note(q)
    if ctx is None: miss+=1
    uniq.setdefault((text,q),{'turn_text':ctx,'members':[]})['members'].append((arm,iid))
keys=sorted(uniq); random.Random(4040).shuffle(keys)
blind=[];pkey={}
for i,k in enumerate(keys):
    rid='Q%03d'%i; pkey[rid]=uniq[k]['members']
    blind.append(dict(rid=rid,turn_text=uniq[k]['turn_text'],conclusion=k[0]))
json.dump(blind,open('/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/blind/rel4_blind_text.json','w'),indent=1)
json.dump(pkey,open('/srv/hive-evidence/t-2026-12-14-wmtm-r08-same-turn-conclusions/blind/rel4_key_PRIVATE.json','w'),indent=1)
print('rows',len(rows),'unique',len(blind),'missing',miss)
