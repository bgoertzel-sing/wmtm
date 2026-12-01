
import re,collections
t=open(__import__('sys').argv[1],encoding='utf-8',errors='replace').read()
blocks=t.split(';;; BEGIN MemoryCluster ')[1:]
n=len(blocks); enr=[b for b in blocks if 'MemoryCluster wmtm-enrich-' in b]; der=[b for b in blocks if 'wmtm-derived-' in b]
pat=re.compile(r'MemoryCluster wmtm-enrich-([A-Za-z0-9_.:-]+)')
ids=collections.Counter(m.group(1) for b in enr for m in [pat.search(b)] if m)
tp=re.compile(r'ClusterOpenedAt \S+ (\S+)\)')
ts=sorted(m.group(1) for b in enr for m in [tp.search(b)] if m)
print('clusters',n,'enrich-carrying clusters',len(enr),'distinct items',len(ids),'derived-carrying',len(der))
print('top counts',[c for _,c in ids.most_common(5)])
print('first',ts[:1],'last',ts[-1:])
by_day=collections.Counter(x[:10] for x in ts); print(sorted(by_day.items())[-12:])
print('bytes in enrich clusters', sum(len(b) for b in enr), 'of', len(t))
