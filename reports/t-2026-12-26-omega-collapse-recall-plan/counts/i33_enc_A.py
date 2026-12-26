# Offline, read-only. Recall lists as in i9_enc_A.py, with the harness label "[round N] NAME: " handled three ways, in cues AND stored messages:
#   asis = kept (known answer: must rebuild the stored bge-small lists); nolabel = stripped before embedding; nophrase = also strips "Moderator question:" from cues (DIAGNOSIS only, data-set specific).
# Usage: i29_nolabel_A.py small|int8pc|allmpnet8|bgebase8 MODE RUN...   Output i9_X<enc><mode>_RUN.json (dev6 runs: i9dev6_...), read by neutral_A.py, i18, i22, i27.
import json,re,sys,glob,time,collections
import numpy as np
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from wmtm import embed_index as ei, recall_bridge as rb
W='/home/omegarunner/work/'; S=W+'m3_scratch/'; en,mode=sys.argv[1:3]; assert mode in ('asis','nolabel','nophrase')
if en=='small': m,pre=ei._get_model(),ei.QUERY_PREFIX
else:
    import torch; from sentence_transformers import SentenceTransformer
    R={'int8pc':('sentence-transformers--multi-qa-mpnet-base-dot-v1','17997f24dca0df1a4fed68894fb0e1e133e60482',''),
       'allmpnet8':('sentence-transformers--all-mpnet-base-v2','e8c3b32edf5434bc2275fc9bab85f82640a19130',''),
       'bgebase8':('BAAI--bge-base-en-v1.5','a5beb1e3e68b9ab74eb54cfd186867f64f240e1a',ei.QUERY_PREFIX)}[en]
    m=SentenceTransformer(W+f'r1_scratch/hf/hub/models--{R[0]}/snapshots/{R[1]}',device='cpu'); pre=R[2]
    m=torch.ao.quantization.quantize_dynamic(m,{torch.nn.Linear:torch.ao.quantization.per_channel_dynamic_qconfig})
assert m is not None
store=dict(D2s_1='n1ynpenl',R_s0='g_d2n2o2',R_s1='yn99jbm0'); store.update(re.findall(r'(D\d[sl]_\d):(\w{8})',open('i4_all.sh').read()))
LAB=re.compile(r'^\s*\[round \d+\] [^:\s]+:\s*'); PHR=re.compile(r'^\s*Moderator question:\s*',re.I)
flat=lambda x:''.join(x.replace('\\','').split()); nz=lambda X:X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-9)
def parts(t,cue=False):
    if mode!='asis': t=LAB.sub('',t)
    if mode=='nophrase' and cue: t=PHR.sub('',t)
    return [x for x in (y.strip() for y in rb._SENTENCE_END_RE.split(t)) if x]
for run in sys.argv[3:]:
    t0=time.time(); dev=run[0]=='R'; b='b1' if dev or run in ('D2s_1','D3s_1','D5s_1') else 'b2'; sd='/tmp/memgen_replay_'+store[run]; V={}; A={}; C=collections.Counter(); O=[]
    TR=[json.loads(l) for l in open(W+f'oc-memgen-{b}/results/'+(f'dev_round_6/runs/{run}' if dev else f'memgen/practice/{run}')+'/transcript.jsonl') if l.strip()]
    P={(p['agent'],p['item'],p['pair'],p['k']):p for p in json.load(open(S+('dev6lists' if dev else 'd12lists')+f'/{run}.D12.0.json.part.diag.json'))['plants']}
    def enc(ts,p=''):
        need=[t for t in dict.fromkeys(ts) if (p,t) not in V]
        if need:
            for t,v in zip(need,m.encode([(p+t)[:2000+len(p)] for t in need],normalize_embeddings=True,show_progress_bar=False,batch_size=32)): V[p,t]=v
            C['encoded']+=len(need)
        return np.stack([V[p,t] for t in ts])
    for x in json.load(open(S+(f'cendev6_{run}.json' if dev else f'cenlists2_{run}.json'))):
        a=x['agent']; cb=flat(TR[P[a,x['item'],x['pair'],x['k']]['callback']]['text'])
        if a not in A:
            A[a]=[(i[3:],y) for i,y in re.findall(r'\(EventNote (\S+) "((?:[^"\\]|\\.)*)"\)',open(f'{sd}/agents/{a}/wmtm/_journal/journal.metta').read())]
            if en=='small':   # reuse stored vectors of unchanged sentences
                z=np.load(f'{sd}/agents/{a}/wmtm/_embed_cache.npz'); K=dict(zip(z['keys'].tolist(),z['vecs']))
                for _,y in A[a]:
                    for s in parts(y):
                        if ('',s) not in V and ei._h(s) in K: V['',s]=K[ei._h(s)]
        N=A[a]; j=next(n for n,(i,y) in enumerate(N) if flat(y).endswith(cb)); rs=set().union(*[{e[0] if isinstance(e,list) else e for e in (l or [])} for l in x['sem']+x['kw']]); I=[]; st=[]; ts=[]
        for n,(i,y) in enumerate(N[:j]):
            if y.startswith('(MemoryCluster wmtm-enrich-') or (j-n<=30 and i not in rs): continue
            ps=parts(y)
            if ps: st.append(len(ts)); I.append(i); ts+=ps
        M=enc(ts); mu=M.mean(0); Mc=nz(M-mu); row=[]
        for l,bk in zip(x['cen'],x['back']):
            q=parts(N[j-bk][1],True) if l and bk not in (None,'query') else []
            if not q: row.append(None); continue
            r=np.maximum.reduceat((Mc@nz(enc(list(dict.fromkeys(q)),pre)-mu).T).max(1),st); o=np.argsort(-r,kind='stable')[:60]
            row.append([[I[y],round(float(r[y]),4)] for y in o]); C['cues']+=1; C['top10 same as stored']+={I[y] for y in o[:10]}=={e[0] for e in l[:10]}
        O.append(dict(ids=x['ids'],idx=x['idx'],back=x['back'],cen=row)); C['pairs']+=1
    json.dump(O,open(f"i9{'dev6' if dev else ''}_X{en}{mode}_{run}.json",'w')); print('SUMMARY',en,mode,run,dict(C),'seconds',round(time.time()-t0),flush=True)
print('I29 DONE',en,mode)
