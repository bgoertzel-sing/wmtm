import json,collections
idx=json.load(open('/home/openclaw/research-agent/projects/omegaclaw/wp10/work/index/turn_index_merged.json'))
print(collections.Counter(x['src'] for x in idx), collections.Counter(tuple(sorted(x)) for x in idx))
z={}
for l in open('scan_v2.jsonl'):
    r=json.loads(l); z[(r['f'],r['ln'])]=r['cls']
q={}
for l in open('scan_sqlite.jsonl'):
    r=json.loads(l); q[(r['sid'],r['seq'])]=r['cls']
cls=[]
for x in idx:
    if x['src']=='zst': k=z.get((x['file'][:60],x['line']),'nomatch')
    else: k=q.get((x['session_id'][:40],x['seq']),'nomatch')
    cls.append(dict(ts=x['ts'],src=x['src'],cls=k))
json.dump(cls,open('wp10_cls.json','w'))
print(collections.Counter(c['cls'] for c in cls))
print(min(c['ts'] for c in cls),max(c['ts'] for c in cls))
