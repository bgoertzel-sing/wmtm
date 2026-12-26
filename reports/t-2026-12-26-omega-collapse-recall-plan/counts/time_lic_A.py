# time_enc_A.py plus per-channel int8 mpnet
# A5: milliseconds per sentence and memory for one encoder, one text per call (as D14 does with the flag on). Refuses on a busy machine.
# Usage: time_enc_A.py small|mpnet|base THREADS
import os,sys,glob,json,time,resource
mk,th=sys.argv[1],sys.argv[2]; os.environ['OMP_NUM_THREADS']=th
l=sorted((time.sleep(.2),int(open('/proc/loadavg').read().split()[3].split('/')[0]))[1] for _ in range(5))[2]
if l>3: print('REFUSED: running now',l); sys.exit(1)
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from wmtm import embed_index as ei, recall_bridge as rb
from sentence_transformers import SentenceTransformer
W='/home/omegarunner/work/'; H=W+'r1_scratch/hf/hub/'
D={'mpnet':'models--sentence-transformers--multi-qa-mpnet-base-dot-v1','base':'models--BAAI--bge-base-en-v1.5'}
if mk=='small': m=ei._get_model()
elif mk in ('allmpnet8','bgebase8'):
    import torch
    p={'allmpnet8':'models--sentence-transformers--all-mpnet-base-v2/snapshots/e8c3b32edf5434bc2275fc9bab85f82640a19130','bgebase8':'models--BAAI--bge-base-en-v1.5/snapshots/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a'}[mk]
    m=SentenceTransformer(H+p,device='cpu'); m=torch.ao.quantization.quantize_dynamic(m,{torch.nn.Linear:torch.ao.quantization.per_channel_dynamic_qconfig})
elif mk=='int8':
    import torch; m=SentenceTransformer(glob.glob(H+D['mpnet']+'/snapshots/*')[0],device='cpu'); m=torch.ao.quantization.quantize_dynamic(m,{torch.nn.Linear:torch.ao.quantization.per_channel_dynamic_qconfig})
else:
    f=glob.glob(H+D[mk]+'/snapshots/*'); assert len(f)==1; m=SentenceTransformer(f[0],device='cpu')
S=[]
for r in ('D2s_1','D3s_1','D5s_1'):   # every 40th sentence, the same ones for each encoder
    T=[json.loads(x)['text'] for x in open(f'{W}oc-memgen-b1/results/memgen/practice/{r}/transcript.jsonl') if x.strip()]
    S+=[y.strip() for t in T for y in rb._SENTENCE_END_RE.split(t) if y.strip()][::40]
for s in S[:5]: m.encode([s],show_progress_bar=False)
t=[]; c0=time.process_time()
for s in S:
    a=time.perf_counter(); m.encode([s],normalize_embeddings=True,show_progress_bar=False); t.append(1000*(time.perf_counter()-a))
cpu=1000*(time.process_time()-c0)/len(t); t.sort(); print('TIME',mk,'threads',th,'sentences',len(t),'mean ms',round(sum(t)/len(t),1),'cpu ms',round(cpu,1),'median',round(t[len(t)//2],1),'p95',round(t[int(.95*len(t))],1),'peak MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,'running at start',l)
