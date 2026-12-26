# Offline, read-only. Counts rules on raw cross-encoder scores (i2_score.py output). Fact among the first n places at t1. Not a mark score.
# Usage: i2_rules.py TAG   (reads i2_TAG_*.json). All rules below ignore cue order, so moving the callback's cue cannot change them.
# 'callback cue only' is a DIAGNOSIS (ceiling of the scorer), never a candidate.
import json,glob,sys,collections,statistics as st
tag=sys.argv[1]; H=collections.defaultdict(collections.Counter); N=collections.Counter(); miss=collections.Counter(); inpool=collections.Counter()
def best(rows,f):
    b={}
    for l in rows:
        if not l: continue
        v=sorted((f(e) for e in l),reverse=True)
        for e in l:
            for nm,x in (('best',f(e)),('minus cue mean',f(e)-st.fmean(v))):
                b.setdefault(nm,{}); b[nm][e[0]]=max(x,b[nm].get(e[0],-1e9))
    return {nm:[i for i,_ in sorted(d.items(),key=lambda t:-t[1])] for nm,d in b.items()}
def turns(rows,f,n):
    Ls=[[e[0] for e in sorted(l,key=lambda e:-f(e))] for l in rows if l]; out=[]; p=[0]*len(Ls); go=True
    while go and len(out)<n:
        go=False
        for a,L in enumerate(Ls):
            while p[a]<len(L) and L[p[a]] in out: p[a]+=1
            if p[a]<len(L) and len(out)<n: out.append(L[p[a]]); p[a]+=1; go=True
    return out
F={'whole cue':lambda e:e[1],'best cue sentence':lambda e:e[2],'cosine (no CE)':lambda e:e[3]}
for fn in sorted(glob.glob(f'i2_{tag}_*.json')):
    r=fn[len(f'i2_{tag}_'):-5]; g='dev6' if r[:2] in ('R_','D2') and r[2:3] in ('s','g') and r.startswith(('R_','D2g')) else r[:3]
    for x in json.load(open(fn)):
        N[g]+=1; ids=set(x['ids']); rows=x['ce']; q=x['idx']
        miss[g]+=q>=len(rows) or rows[q] is None
        inpool[g]+=any(e[0] in ids for l in rows if l for e in l)
        for k,f in F.items():
            for nm,o in best(rows,f).items():
                for n in (10,20): H[k,nm,n][g]+=bool(ids&set(o[:n]))
            for n in (10,20): H[k,'turns',n][g]+=bool(ids&set(turns(rows,f,n)))
            c=[rows[q]] if q<len(rows) and rows[q] else []
            for n in (10,20): H[k,'DIAGNOSIS callback cue only',n][g]+=bool(ids&set(turns(c,f,n)))
G=sorted(N); print('pairs',dict(N),'callback cue not scored',dict(miss),'| fact in the scored pool',{g:f'{inpool[g]}/{N[g]}' for g in G})
for (k,nm,n),c in H.items(): print(f'{k:18s}{nm:28s}@{n}',' '.join(f'{g} {c[g]}/{N[g]}' for g in G))
print('RULES DONE')
