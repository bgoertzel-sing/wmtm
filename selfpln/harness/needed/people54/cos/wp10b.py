import json,collections,glob,os
W='/home/openclaw/research-agent/projects/omegaclaw/wp10/work'
cls=json.load(open('wp10_cls.json'))
by=collections.defaultdict(list)
for c in cls: by[c['ts'][:19]].append(c['cls'])
files=sorted(glob.glob(W+'/watch_s1/*.jsonl')+glob.glob(W+'/watch_in/*.jsonl'))
for f in files:
    rows=[json.loads(l) for l in open(f)]
    if not rows or 'ts' not in rows[0]: print(os.path.relpath(f,W),'no ts',len(rows)); continue
    c=collections.Counter(); c20=collections.Counter()
    for j,r in enumerate(rows):
        k=by.get(r['ts'][:19],['nomatch']); k=k[0] if len(set(k))==1 else 'ambig:'+'/'.join(sorted(set(k)))
        c[k]+=1
        if j>=len(rows)-20: c20[k]+=1
    print(os.path.relpath(f,W),len(rows),dict(c),'newest20',dict(c20))
