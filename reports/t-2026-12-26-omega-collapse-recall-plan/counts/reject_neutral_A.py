# Offline, read-only. Rejected ideas against a NEUTRAL baseline (mean of 100 random cue orders). Recalled at t1, not used. Nine practice runs, bge-small.
import json,glob,random,collections
S='/home/omegarunner/work/m3_scratch/'; rnd=random.Random(0); H=collections.defaultdict(lambda:collections.defaultdict(float)); N=collections.Counter(); NS=(10,15)
def place(Ls,ids):
    out=set()
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if d<len(L) and L[d] not in out:
                out.add(L[d])
                if L[d] in ids: return len(out)
                if len(out)>=15: return 99
    return 99
def add(k,g,ps):
    for n in NS: H[k,n][g]+=sum(p<=n for p in ps)/len(ps)
rand=lambda Q,ids:[place(rnd.sample(Q,len(Q)),ids) for _ in range(100)]
def fuse(a,b):
    s=collections.defaultdict(float)
    for L in (a,b):
        for r,i in enumerate(L): s[i]+=1/(51+r)
    return sorted(s,key=lambda i:-s[i])
nm=lambda L:[e[0] if isinstance(e,list) else e for e in (L or [])]
for f in sorted(glob.glob('i4_D*.json')):
    g=f[3:5]
    for x in json.load(open(f)):
        N[g]+=1; ids=set(x['ids']); W=[]
        for r in x['rows']:
            L=[(i,s) for i,s,h in r['l'] if not h] if r else []
            if L: W.append((L[0][1]-(r['held'] or 0),[i for i,_ in L]))
        o=[L for _,L in sorted(W,key=lambda t:-t[0])]
        add('held out: neutral baseline',g,rand([L for _,L in W],ids)); add('held out: neediest first, all',g,[place(o,ids)]); add('held out: neediest half',g,[place(o[:(len(o)+1)//2],ids)]); add('held out: neediest 2',g,[place(o[:2],ids)])
for f in sorted(glob.glob(S+'cenlists2_D*.json')):
    g=f.split('cenlists2_')[1][:2]
    for x in json.load(open(f)):
        ids=set(x['ids']); R=[(nm(c),nm(k),c) for c,k,b in zip(x['cen'],x['kw'],x['back']) if c and b not in (None,'query')]
        add('all: neutral baseline',g,rand([c for c,_,_ in R],ids)); add('all: fused kw+emb, neutral',g,rand([fuse(c,k) for c,k,_ in R],ids)); b={}
        for _,_,c in R:
            m=sum(s for _,s in c[:50])/len(c[:50])
            for i,s in c: b[i]=max(b.get(i,-9),s-m)
        p=next((n+1 for n,i in enumerate(sorted(b,key=lambda i:-b[i])) if i in ids),99); add('all: one score, minus top-50 mean',g,[p])
for n in NS:
    for (k,m),c in H.items():
        if m==n: print(f'@{n} {k:34s}',' '.join(f'{c[g]:.1f}' for g in ('D2','D3','D5')),'|',round(sum(c.values()),1))
print('REJ DONE',dict(N))
