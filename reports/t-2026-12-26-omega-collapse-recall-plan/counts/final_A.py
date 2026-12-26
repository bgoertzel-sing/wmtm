# Label-free figures in one short table per run: one score v neutral turns @10, all items (recalled at t1, not used), for each list set that exists.
# Usage: final_A.py TAG...   e.g. Xsmallnolabel Xint8pcnolabel Xsmallnophrase stored
import json,os,random,sys
S='/home/omegarunner/work/m3_scratch/'; RUNS=('D2s_1','D2s_2','D3s_1','D3s_2','D5s_1','D2l_1','D2l_2','D3l_2','D5l_1','R_s0','R_s1')
def place(Ls,ids,cap=10):
    out=set()
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if d<len(L) and L[d] not in out:
                out.add(L[d])
                if L[d] in ids: return len(out)
                if len(out)>=cap: return 99
    return 99
def cnt(f):
    rnd=random.Random(0); one=tr=0.0; X=json.load(open(f))
    for x in X:
        R=[l for l,b in zip(x['cen'],x['back']) if l and b not in (None,'query')]; ids=set(x['ids']); best={}
        for l in R:
            m=sum(e[1] for e in l[:50])/len(l[:50])
            for i,v in l: best[i]=max(best.get(i,-9),v-m)
        one+=bool(ids&set(sorted(best,key=lambda i:(-best[i],i))[:10])); Q=[[i for i,_ in l] for l in R]
        tr+=sum(place(rnd.sample(Q,len(Q)),ids)<=10 for _ in range(50))/50
    return len(X),one,round(tr,1)
for t in sys.argv[1:]:
    out=[]
    for r in RUNS:
        d=r[0]=='R'; f=S+(f'cendev6_{r}.json' if d else f'cenlists2_{r}.json') if t=='stored' else f"i9{'dev6' if d else ''}_{t}_{r}.json"
        if os.path.exists(f): n,o,q=cnt(f); out.append(f'{r}/{n} {o:g} {q}')
    print(t,'(run/pairs one-score turns):',' | '.join(out),flush=True)
