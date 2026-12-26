# Read-only. A5 inputs: sentences in the messages new to an agent at each read (what the encoder must embed), nine practice runs.
import json,glob,sys,collections,statistics as st
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from wmtm import recall_bridge as rb
W='/home/omegarunner/work/'; G=collections.defaultdict(list); T=collections.defaultdict(list)
for f in sorted(glob.glob(W+'m3_scratch/d14/D*.D14.0.json')):
    r=f.split('/')[-1][:5]; b='b1' if r in ('D2s_1','D3s_1','D5s_1') else 'b2'
    n=[sum(1 for y in rb._SENTENCE_END_RE.split(json.loads(l)['text']) if y.strip()) for l in open(f'{W}oc-memgen-{b}/results/memgen/practice/{r}/transcript.jsonl') if l.strip()]
    T[r[:3]].append(sum(n)); by=collections.defaultdict(list)
    for x in sorted(json.load(open(f))['reads'],key=lambda x:x['turn']): by[x['agent']].append(set(x['heard']))
    for L in by.values():
        for a,c in zip(L,L[1:]): G[r[:3]].append(sum(n[i] for i in c-a))
print('group new_sentences_per_read mean p95 max | sentences in a whole run')
for g,v in sorted(G.items()): v.sort(); print(g,round(st.fmean(v),1),v[int(.95*len(v))],v[-1],'|',T[g])
