# Offline, read-only. Neutral turn order: mean over 200 random orders of the message cues (fixed seed), so no cue gains from its age. Also oldest and newest first.
# Fact recalled among the first n places at t1; not used. Usage: neutral_A.py stored|Asmall|Ampnet|Abase|Amini  (dev6 included when lists exist)
import json,glob,sys,random,collections
S='/home/omegarunner/work/m3_scratch/'; mk=sys.argv[1]; NS=(10,15,20); H=collections.defaultdict(lambda:collections.defaultdict(float)); N=collections.Counter(); rnd=random.Random(0)
def place(Ls,ids):
    out=[]
    for d in range(max(map(len,Ls),default=0)):
        for L in Ls:
            if d<len(L) and L[d] not in out:
                out.append(L[d])
                if L[d] in ids: return len(out)
                if len(out)>=20: return 99
    return 99
F=glob.glob(S+'cenlists2_D*.json')+glob.glob(S+'cendev6_*.json') if mk=='stored' else glob.glob(f'i9_{mk}_D*.json')+glob.glob(f'i9dev6_{mk}_*.json')
for f in sorted(F):
    g='dev6' if 'dev6' in f else f[:-5][-5:] if mk!='stored' else f[:-5][-5:-2]
    for x in json.load(open(f)):
        R=[l for _,l in sorted((b,[i for i,_ in l]) for l,b in zip(x['cen'],x['back']) if l and b not in (None,'query'))]; ids=set(x['ids']); N[g]+=1
        ps={'newest first':[place(R,ids)],'oldest first':[place(R[::-1],ids)],'random mean':[place(rnd.sample(R,len(R)),ids) for _ in range(200)]}
        for k,v in ps.items():
            for n in NS: H[k,n][g]+=sum(p<=n for p in v)/len(v)
G=sorted(N); print(mk,' '.join(f'{g}:{N[g]}' for g in G))
for (k,n),c in sorted(H.items(),key=lambda t:t[0][1]): print(f'{k:12s} @{n}',' '.join(f'{c[g]:.1f}' for g in G),'| practice',round(sum(c[g] for g in G if g!='dev6'),1))
