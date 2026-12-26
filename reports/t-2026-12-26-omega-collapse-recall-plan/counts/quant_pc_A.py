# PER-CHANNEL COPY of quant_A.py
# Rough, busy machine: CPU ms per sentence and agreement of int8 (torch dynamic quantisation of Linear layers) against the normal mpnet. 1 thread, one text per call.
import os,sys,glob,json,time
os.environ['OMP_NUM_THREADS']='1'
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
import numpy as np, torch
from wmtm import recall_bridge as rb
from sentence_transformers import SentenceTransformer
torch.set_num_threads(1); W='/home/omegarunner/work/'
P=glob.glob(W+'r1_scratch/hf/hub/models--sentence-transformers--multi-qa-mpnet-base-dot-v1/snapshots/*')[0]
T=[json.loads(x)['text'] for x in open(W+'oc-memgen-b2/results/memgen/practice/D5l_1/transcript.jsonl') if x.strip()]
S=[y.strip() for t in T for y in rb._SENTENCE_END_RE.split(t) if y.strip()][3000:3128]; V={}
m=SentenceTransformer(P,device='cpu'); q=SentenceTransformer(P,device='cpu'); q=torch.ao.quantization.quantize_dynamic(q,{torch.nn.Linear:torch.ao.quantization.per_channel_dynamic_qconfig})
print('engine',torch.backends.quantized.engine,'cpu flags',[f for f in ('avx2','avx512f','avx512_vnni') if f in open('/proc/cpuinfo').read()],flush=True)
for k,e in (('float',m),('int8',q)):
    e.encode(S[:3],show_progress_bar=False); c=time.process_time(); V[k]=np.stack([e.encode([s],normalize_embeddings=True,show_progress_bar=False)[0] for s in S]); print('QUANT',k,'cpu ms per sentence',round(1000*(time.process_time()-c)/len(S),1),flush=True)
c=(V['float']*V['int8']).sum(1); print('same-sentence cosine mean',round(float(c.mean()),4),'min',round(float(c.min()),4))
A,B=(V[k]@V[k].T for k in ('float','int8')); np.fill_diagonal(A,-9); np.fill_diagonal(B,-9)
print('top-10 neighbours shared, mean of 10:',round(float(np.mean([len(set(a)&set(b)) for a,b in zip(np.argsort(-A,1)[:,:10],np.argsort(-B,1)[:,:10])])),2)); print('QUANT DONE')
