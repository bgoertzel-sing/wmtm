# Offline, read-only. Does a rule depend on the asking message's place? dev6 old facts split by that place, and practice pairs. Recalled in the first 10 places at t1, not used.
# Rules: neutral turns (mean of 100 random cue orders), newest-first turns, one score (minus the cue's top-50 mean), newest cue only (banned). Usage: i16_neutral_A.py stored|MODEL
import json,glob,sys,random,collections
S='/home/omegarunner/work/m3_scratch/'; mk=sys.argv[1]; rnd=random.Random(0); H=collections.defaultdict(lambda:collections.defaultdict(float)); N=collections.Counter()
def place(Ls,ids):
    out=set()
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if d<len(L) and L[d] not in out:
                out.add(L[d])
                if L[d] in ids: return len(out)
                if len(out)>=10: return 99
    return 99
for f in sorted(glob.glob(S+'cendev6_*.json' if mk=='stored' else f'i9dev6_{mk}_*.json')):
    for x in json.load(open(f)):
        R=sorted(((b,l) for l,b in zip(x['cen'],x['back']) if l and b not in (None,'query')),key=lambda t:t[0]); bs=[b for b,_ in R]; ids=set(x['ids'])
        g='missing' if 0 not in bs else 'newest' if bs.index(0)==0 else 'older'; Q=[[i for i,_ in l] for _,l in R]; best={}
        for _,l in R:
            m=sum(e[1] for e in l[:50])/len(l[:50])
            for i,v in l: best[i]=max(best.get(i,-9),v-m)
        o=sorted(best,key=lambda i:-best[i])[:10]
        V={'neutral turns':sum(place(rnd.sample(Q,len(Q)),ids)<=10 for _ in range(100))/100,'newest-first turns':place(Q,ids)<=10,'one score':bool(ids&set(o)),'newest cue only':place(Q[:1],ids)<=10}
        for k in (g,'all'):
            N[k]+=1
            for r,v in V.items(): H[r][k]+=v
print(mk,dict(N))
for r,c in H.items(): print(f'{r:19s}',' '.join(f'{g} {c[g]:.1f}/{N[g]}' for g in ('newest','older','missing','all')))
