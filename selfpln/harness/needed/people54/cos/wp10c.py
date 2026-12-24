import json,collections,glob,os,sys,re
sys.path.insert(0,'/home/openclaw/research-agent/projects/omegaclaw/people-audit/wt/selfpln/harness/people')
import people_rule as R
W='/home/openclaw/research-agent/projects/omegaclaw/wp10/work'
for f in sorted(glob.glob(W+'/watch_s1/*.jsonl')+glob.glob(W+'/watch_in/*.jsonl')):
    rows=[json.loads(l) for l in open(f)]
    if not rows: continue
    k=[x for x in rows[0] if x!='ts']
    c=collections.Counter()
    for r in rows:
        t=r.get('text') or r.get('user') or ''
        c[R.classify(t,{},frozenset())]+=1
    print(os.path.relpath(f,W),len(rows),k,dict(c))
