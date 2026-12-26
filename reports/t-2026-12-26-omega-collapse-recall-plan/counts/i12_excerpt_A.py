# Offline, read-only. I12: if a recalled item is shown only as its sentence that best matches a cue, does that sentence hold the planted fact?
# Order-blind: the sentence with the best centred score over ALL message cues; 'own' = callback cue only (diagnosis). The code word is used ONLY to check, never to choose.
# Also: is the code in the item's opening sentence (the present clip always keeps the opening, so planted position could flatter it)?
import json,re,sys,collections
import numpy as np
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from wmtm import embed_index as ei, recall_bridge as rb
W='/home/omegarunner/work/'; S=W+'m3_scratch/'; m=ei._get_model(); assert m is not None
store=dict(D2s_1='n1ynpenl'); store.update(re.findall(r'(D\d[sl]_\d):(\w{8})',open('i4_all.sh').read()))
parts=lambda t:[x for x in (y.strip() for y in rb._SENTENCE_END_RE.split(t)) if x]
flat=lambda x:''.join(x.replace('\\','').split()); nz=lambda X:X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-9)
enc=lambda ts:m.encode(ts,normalize_embeddings=True,show_progress_bar=False)
T=collections.defaultdict(collections.Counter)
for run in sys.argv[1:]:
    b='b1' if run in ('D2s_1','D3s_1','D5s_1') else 'b2'; sd='/tmp/memgen_replay_'+store[run]; g=run[:3]; A={}
    TR=[json.loads(l) for l in open(f'{W}oc-memgen-{b}/results/memgen/practice/{run}/transcript.jsonl') if l.strip()]
    P={(p['agent'],p['item'],p['pair'],p['k']):p for p in json.load(open(S+f'd12lists/{run}.D12.0.json.part.diag.json'))['plants']}
    for x in json.load(open(S+f'cenlists2_{run}.json')):
        a=x['agent']; p=P[a,x['item'],x['pair'],x['k']]; C=T[g]; C['pairs']+=1
        if a not in A:
            z=np.load(f'{sd}/agents/{a}/wmtm/_embed_cache.npz')
            A[a]=([(i[3:],y) for i,y in re.findall(r'\(EventNote (\S+) "((?:[^"\\]|\\.)*)"\)',open(f'{sd}/agents/{a}/wmtm/_journal/journal.metta').read())],dict(zip(z['keys'].tolist(),z['vecs'])))
        N,V=A[a]; cb=flat(TR[p['callback']]['text']); j=next(n for n,(i,y) in enumerate(N) if flat(y).endswith(cb)); M=[]; its=[]
        for n,(i,y) in enumerate(N[:j]):
            if y.startswith('(MemoryCluster wmtm-'): continue
            for s in parts(y):
                if ei._h(s) not in V: V[ei._h(s)]=enc([s[:2000]])[0]
                M.append(V[ei._h(s)])
                if i in x['ids'] and p['code'] in y: its.append((len(M)-1,s))
        if not its: C['no stored copy with the code']+=1; continue
        mu=np.stack(M).mean(0); Z=nz(np.stack([M[n] for n,_ in its])-mu); best={}
        for bk in x['back']:
            if bk in (None,'query'): continue
            q=nz(enc([ei.QUERY_PREFIX+s for s in dict.fromkeys(parts(N[j-bk][1]))])-mu); best[bk]=(Z@q.T).max(1)
        allc=np.max(list(best.values()),axis=0); has=[p['code'] in s for _,s in its]
        C['any cue: best sentence has fact']+=has[int(allc.argmax())]; C['own cue: best sentence has fact']+=0 in best and has[int(best[0].argmax())]
        C['opening sentence has fact']+=has[0]; C['fact sentence over 250 chars']+=min(len(s) for (_,s),h in zip(its,has) if h)>250 if any(has) else 0
        C['no sentence has the whole code']+=not any(has)
    print('DONE',run,flush=True)
for g in sorted(T): print(g,dict(T[g]))
print('I12 DONE')
