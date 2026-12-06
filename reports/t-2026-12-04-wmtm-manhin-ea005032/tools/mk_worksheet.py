
import json,glob,re,itertools,collections
E='/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032'
d=json.load(open(E+'/score.json'))
keys=collections.OrderedDict()
for lab,us in d['unjudged'].items():
    for u in us: keys.setdefault(u,[]).append(lab)
def strip(s): return re.sub(r'(\w)…\w+', r'\1', s)
sents=collections.defaultdict(dict)
for f in glob.glob(E+'/runs/*/*/parsed.jsonl'):
    for line in open(f):
        r=json.loads(line); sents[r['doc'][-7:]][int(r['sent'])]=r['text']
proofs=collections.defaultdict(set)
for f in glob.glob(E+'/shadow/*/*/shadow.jsonl'):
    lab=f.split('/')[-3]+'_'+f.split('/')[-2]
    for line in open(f):
        r=json.loads(line)
        for q in r.get('queries') or []:
            if q.get('ok') and q.get('proof'):
                proofs[strip(q['goal'])].add((lab,q['proof'][:600]))
out=['# Judging worksheet: t-2026-12-04-wmtm-manhin-ea005032','Generated from score.json unjudged (%d distinct keys). Verdict to fill: correct/wrong/unsupported, restatement 0/1, why.'%len(keys),'']
for i,(k,labs) in enumerate(keys.items(),1):
    note,rule,goal=k.split('\t')
    out.append('## a%02d  %s  %s  %s'%(i,note,rule,goal)); out.append('runs: '+', '.join(labs))
    ps=[p for p in proofs.get(strip(goal),set()) if rule in p[1]]
    for lab,p in sorted(ps)[:2]: out.append('- proof (%s): `%s`'%(lab,p))
    if note in sents:
        for n,t in sorted(sents[note].items()): out.append('  - s%02d: %s'%(n,t))
    out.append('')
open(E+'/judge_worksheet.md','w').write('\n'.join(out))
print(len(keys), sum(1 for k in keys if k.split('\t')[0] in sents), len(out))
