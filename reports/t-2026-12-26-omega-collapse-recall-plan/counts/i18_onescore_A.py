# Offline, read-only. I18: no turns. Every (cue, item) pair scores cosine minus the mean of that cue's top 50; an item keeps its best score. Held items left out (D12 log, approximation).
# Against neutral turns (mean of 100 random cue orders). Recalled at t1, not used. Usage: i18_onescore_A.py stored|Ampnet|Abase|Amini
import json,re,glob,sys,random,collections
W='/home/omegarunner/work/'; S=W+'m3_scratch/'; mk=sys.argv[1]; rnd=random.Random(0); NS=(7,10,15)
store=dict(D2s_1='n1ynpenl'); store.update(re.findall(r'(D\d[sl]_\d):(\w{8})',open('i4_all.sh').read()))
flat=lambda x:''.join(x.replace('\\','').split()); H=collections.defaultdict(lambda:collections.defaultdict(float)); N=collections.Counter()
def place(Ls,ids):
    out=set()
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if d<len(L) and L[d] not in out:
                out.add(L[d])
                if L[d] in ids: return len(out)
                if len(out)>=15: return 99
    return 99
for f in sorted(glob.glob(S+'cenlists2_D*.json' if mk=='stored' else f'i9_{mk}_D*.json')):
    run=f[:-5][-5:]; b='b1' if run in ('D2s_1','D3s_1','D5s_1') else 'b2'; full=collections.defaultdict(set); A={}
    for i,l in enumerate(x for x in open(f'{W}oc-memgen-{b}/results/memgen/practice/{run}/transcript.jsonl') if x.strip()):
        r=json.loads(l)
        for t in (r['text'],r['speaker']+': '+r['text'],f"[round {r['round']}] {r['speaker']}: {r['text']}"): full[flat(t)].add(i)
    by=collections.defaultdict(list)
    for r in sorted(json.load(open(S+f'd12lists/{run}.D12.0.json'))['reads'],key=lambda r:r['turn']): by[r['agent']].append(r)
    src=json.load(open(S+f'cenlists2_{run}.json')); X=json.load(open(f)); assert len(src)==len(X)
    for s,x in zip(src,X):
        assert s['ids']==x['ids']; a=s['agent']; ids=set(x['ids']); N[run]+=1
        if a not in A: A[a]={i[3:]:full.get(flat(y),set()) for i,y in re.findall(r'\(EventNote (\S+) "((?:[^"\\]|\\.)*)"\)',open(f'/tmp/memgen_replay_{store[run]}/agents/{a}/wmtm/_journal/journal.metta').read())}
        held=set(by[a][s['k']-1]['resident']); R=[l for l,v in zip(x['cen'],x['back']) if l and v not in (None,'query')]; best={}
        for l in R:
            m=sum(e[1] for e in l[:50])/len(l[:50])
            for i,v in l:
                if not A[a].get(i,set())&held: best[i]=max(best.get(i,-9),v-m)
        p1=next((n+1 for n,i in enumerate(sorted(best,key=lambda i:-best[i])) if i in ids),99)
        Q=[[i for i,_ in l if not A[a].get(i,set())&held] for l in R]; pt=[place(rnd.sample(Q,len(Q)),ids) for _ in range(100)]
        for n in NS: H['one score',n][run]+=p1<=n; H['neutral turns',n][run]+=sum(p<=n for p in pt)/100
print(mk,' '.join(f'{r}:{N[r]}' for r in N))
for (k,n),c in sorted(H.items(),key=lambda t:t[0][1]): print(f'{k:13s} @{n}',' '.join(f'{c[r]:.1f}' for r in N),'| all',round(sum(c.values()),1))
print('I18 DONE')
