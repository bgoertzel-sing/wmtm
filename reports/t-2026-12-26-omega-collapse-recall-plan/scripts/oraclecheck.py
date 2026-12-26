# oraclecheck.py RUN REFDIR ORACLEDIR: structural check of one upper-bound replay. Exit 1 if it can't be trusted.
import json,sys
run,ref,ora=sys.argv[1:4]
a=json.load(open(ora+'/%s.D10.0.json'%run)); b=json.load(open(ref+'/%s.D10.0.json'%run))
ev=json.load(open(ora+'/%s.D10.0.json.part.oracle.json'%run)); P=a['plants']
first=min(p['callback'] for p in P)
same=[r for r in a['reads'] if r['turn']<=first]==[r for r in b['reads'] if r['turn']<=first]
key=lambda p:(p['agent'],p['item'],p['callback'])
T={}
for r in sorted(a['reads'],key=lambda r:r['turn']): T.setdefault(r['agent'],[]).append(r)
held=shown=0
for e in ev:
    r=T[e['agent']][e['read']]; held+=e['item'] in r['resident']; shown+=e['item'] in r['shown']
ok=(same and a['valid'] and len(a['reads'])==len(b['reads']) and sorted(map(key,ev))==sorted(map(key,P))
    and all(e['in_ltm'] for e in ev) and max(r['n_items'] for r in a['reads'])<=60)
print('ORACLE_OK' if ok else 'ORACLE_BAD',run,'pairs',len(P),'events',len(ev),'in_ltm',sum(e['in_ltm'] for e in ev),'t1 held',held,'t1 shown',shown,'prefix_same',same,'top_k',sorted({e['top_k'] for e in ev}))
sys.exit(not ok)
