# Offline, read-only. I15: fact recalled at t1 when B is what the characters allow in that very read: B = min(cap, (6000 - 250*new messages) // line // 2), kept for two reads.
# Equal order-blind turns, items held at the previous read left out (D12 log, approximation). Recalled, not used. Usage: i15_room_A.py stored|MODEL   (stored = bge-small, all nine runs)
import json,re,glob,sys,collections,random,statistics as st
rnd=random.Random(0)   # NEUTRAL: mean over 100 random cue orders; i15_room_A.py gave the newest cue the first turn
W='/home/omegarunner/work/'; S=W+'m3_scratch/'; mk=sys.argv[1]
store=dict(D2s_1='n1ynpenl'); store.update(re.findall(r'(D\d[sl]_\d):(\w{8})',open('i4_all.sh').read()))
flat=lambda x:''.join(x.replace('\\','').split()); H=collections.defaultdict(collections.Counter); N=collections.Counter(); BS=collections.defaultdict(list)
def turns(Ls,n):
    out=[]
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if len(out)>=n: return out
            if d<len(L) and L[d] not in out: out.append(L[d])
    return out
F=sorted(glob.glob(S+'cenlists2_D*.json' if mk=='stored' else f'i9_{mk}_D*.json'))
for f in F:
    run=f[:-5][-5:]; g=run[:3]; b='b1' if run in ('D2s_1','D3s_1','D5s_1') else 'b2'; full=collections.defaultdict(set); A={}
    for i,l in enumerate(x for x in open(f'{W}oc-memgen-{b}/results/memgen/practice/{run}/transcript.jsonl') if x.strip()):
        r=json.loads(l)
        for t in (r['text'],r['speaker']+': '+r['text'],f"[round {r['round']}] {r['speaker']}: {r['text']}"): full[flat(t)].add(i)
    by=collections.defaultdict(list)
    for r in sorted(json.load(open(S+f'd12lists/{run}.D12.0.json'))['reads'],key=lambda r:r['turn']): by[r['agent']].append(r)
    src=json.load(open(S+f'cenlists2_{run}.json')); X=json.load(open(f)); assert len(src)==len(X)
    for s,x in zip(src,X):
        assert s['ids']==x['ids']; a=s['agent']; ids=set(x['ids']); R=by[a]; k=s['k']
        if a not in A: A[a]={i[3:]:full.get(flat(y),set()) for i,y in re.findall(r'\(EventNote (\S+) "((?:[^"\\]|\\.)*)"\)',open(f'/tmp/memgen_replay_{store[run]}/agents/{a}/wmtm/_journal/journal.metta').read())}
        held=set(R[k-1]['resident']); new=len(set(R[k]['heard'])-set(R[k-1]['heard'])); N[g]+=1
        Q=[[i for i,_ in l if not A[a].get(i,set())&held] for l,v in zip(x['cen'],x['back']) if l and v not in (None,'query')]; os_=[turns(rnd.sample(Q,len(Q)),15) for _ in range(100)]
        for line in (160,250):
            B=max(1,min(15,(6000-250*new)//line//2)); H[line][g]+=sum(bool(ids&set(o[:B])) for o in os_)/100; BS[line,g].append(B)
print(mk,'runs',len(F),'pairs',sum(N.values()))
for line in H: print(f'line {line}',' '.join(f'{g} {H[line][g]:.1f}/{N[g]} (B {st.fmean(BS[line,g]):.0f})' for g in sorted(N)),'| all',round(sum(H[line].values()),1))
