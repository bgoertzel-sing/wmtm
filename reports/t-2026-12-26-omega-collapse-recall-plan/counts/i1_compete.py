# Offline, read-only. Idea I1: every (cue, item) pair competes on ONE score; an item keeps its best score over the cues. Blind to cue order by construction.
# Input: m3_scratch cenlists2_*.json (nine practice runs) and cendev6_*.json. Fact among the first n places at t1. Not a mark score.
import json,glob,collections,statistics as st
S='/home/omegarunner/work/m3_scratch/'
H=collections.defaultdict(collections.Counter); N=collections.Counter(); ln=[]; none=collections.Counter()
def top(ls,f,n):
    b={}
    for l in ls:
        if not l: continue
        v=[s for _,s in l]
        for r,(i,s) in enumerate(l):
            x=f(s,v,r)
            if i not in b or x>b[i]: b[i]=x
    return [i for i,_ in sorted(b.items(),key=lambda t:-t[1])][:n]
F={'raw centred cosine':lambda s,v,r:s,
   'minus mean of cue top 10':lambda s,v,r:s-st.fmean(v[:10]),
   'minus mean of cue top 50':lambda s,v,r:s-st.fmean(v[:50]),
   'z over cue top 50':lambda s,v,r:(s-st.fmean(v[:50]))/(st.pstdev(v[:50]) or 1e-9),
   'ratio to cue best':lambda s,v,r:s/max(v[0],1e-9)}
for f in sorted(glob.glob(S+'cenlists2_*.json')+glob.glob(S+'cendev6_*.json')):
    b=f.split('/')[-1]; g=b[10:12]+' '+b[12] if b.startswith('cenlists2_') else 'dev6'
    for x in json.load(open(f)):
        N[g]+=1; ids=set(x['ids']); ln+=[len(c) for c in x['cen'] if c]; none[g]+=sum(c is None for c in x['cen'])
        for q,ls in (('all cues',x['cen']),('no query cue',x['cen'][1:])):
            for k,fn in F.items():
                for n in (10,20): H[k,q,n][g]+=bool(ids&set(top(ls,fn,n)))
print('pairs',dict(N),'cues without centred list',dict(none),'list length min/max',min(ln),max(ln))
G=sorted(N)
for (k,q,n),c in H.items(): print(f'{k:26s}{q:13s}@{n} ',' '.join(f'{g}: {c[g]}/{N[g]}' for g in G))
print('I1 DONE')
