# Known-answer check: the first 10 items under one score must be the same set for any order of the cues. bge-small, nine practice runs + dev6. Ties are broken by item id.
import json,glob,random
S='/home/omegarunner/work/m3_scratch/'; rnd=random.Random(0); n=bad=0
def top(R):
    best={}
    for l in R:
        m=sum(e[1] for e in l[:50])/len(l[:50])
        for i,v in l: best[i]=max(best.get(i,-9),v-m)
    return sorted(best,key=lambda i:(-best[i],i))[:10]
for f in glob.glob(S+'cenlists2_D*.json')+glob.glob(S+'cendev6_*.json'):
    for x in json.load(open(f)):
        R=[l for l,b in zip(x['cen'],x['back']) if l and b not in (None,'query')]; n+=1; a=top(R)
        bad+=any(top(rnd.sample(R,len(R)))!=a for _ in range(5))
print('reads',n,'where the order of cues changed the first 10:',bad)
