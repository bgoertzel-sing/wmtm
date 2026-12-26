# Offline, read-only. Idea I3: as i2_score.py, but the stored item is split into sentences too: a cross-encoder scores (cue sentence, item sentence), an item keeps its best pair for each cue's own centred top K. Raw scores only; rules are counted in i2_rules.py.
# Usage: i2_score.py RUN LISTS.json STOREDIR TRANSCRIPT MODELDIR OUT.json [K]
# Every cue is scored the same way; its position is stored for the position control, never used for scoring.
import json,re,sys,time,collections
sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from wmtm import recall_bridge as rb
from sentence_transformers import CrossEncoder
run,lf,sd,tr,md,out=sys.argv[1:7]; K=int(sys.argv[7]) if len(sys.argv)>7 else 20
TR=[json.loads(l) for l in open(tr) if l.strip()]
parts=lambda t:[x for x in (y.strip() for y in rb._SENTENCE_END_RE.split(t)) if x]
flat=lambda x:''.join(x.replace('\\','').split())
ce=CrossEncoder(md,device='cpu',max_length=512)
# known answer: the right passage must score above a wrong one
s=ce.predict([('Where did Ana put the key?','Ana put the key under the mat.'),('Where did Ana put the key?','The weather was cold on Monday.')])
assert s[0]>s[1],('canary failed',s)
L=json.load(open(lf)); A={}; memo={}; C=collections.Counter(); O=[]; t0=time.time()
# the callback index of a pair is in the plants; the lists file has agent,item,pair,k
P={(p['agent'],p['item'],p['pair'],p['k']):p for p in json.load(open(sys.argv[8]))['plants']}
for x in L:
    a=x['agent']; p=P[a,x['item'],x['pair'],x['k']]
    if a not in A:
        t=open(f'{sd}/agents/{a}/wmtm/_journal/journal.metta').read()
        A[a]=[(i[3:],y) for i,y in re.findall(r'\(EventNote (\S+) "((?:[^"\\]|\\.)*)"\)',t)]
    N=A[a]; T=dict(N); cb=flat(TR[p['callback']]['text'])
    j=next((n for n,(i,y) in enumerate(N) if flat(y).endswith(cb)),None)
    if j is None: C['callback note not found']+=1; continue
    row=[]
    for c,(l,b) in enumerate(zip(x['cen'],x['back'])):
        if l is None or b is None or b=='query': row.append(None); C['cue skipped']+=1; continue
        cue=N[j-b][1]; qs=parts(cue); it=[i for i,_ in l[:K]]
        need=[(q,s) for q in [cue]+qs for i in it for s in (parts(T[i]) or [T[i]]) if (q,s) not in memo]
        need=list(dict.fromkeys(need))
        if need:
            for z,v in zip(need,ce.predict(need,batch_size=64,show_progress_bar=False)): memo[z]=float(v)
            C['pairs scored']+=len(need)
        row.append([[i,round(max(memo[cue,s] for s in (parts(T[i]) or [T[i]])),4),round(max(memo[q,s] for q in qs for s in (parts(T[i]) or [T[i]])),4),s] for i,(_,s) in zip(it,l)]); C['cues scored']+=1
    O.append(dict(agent=a,item=x['item'],pair=x['pair'],k=x['k'],idx=x['idx'],ids=x['ids'],ce=row)); C['rows']+=1
    json.dump(O,open(out,'w'))
print('SUMMARY',run,dict(C),'of',len(L),'seconds',round(time.time()-t0,1)); print('I2 DONE',run)
