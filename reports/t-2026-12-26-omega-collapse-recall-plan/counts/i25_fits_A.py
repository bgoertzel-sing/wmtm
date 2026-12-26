# Known-answer test on the unchanged scorer functions (tools/memgen/replay.py): does an excerpt line map to its own message, and only to it?
# bare = the sentence alone; label = "<round and speaker label> … <sentence>" (opening sentence: label + sentence + ellipsis). Lines over 250 characters are cut at the end.
import json,re,sys,collections
sys.path.insert(0,'.'); sys.path.insert(0,'/home/omegarunner/work/m3_trees/f7d0270')
from tools.memgen import replay as rp
from wmtm import recall_bridge as rb
W='/home/omegarunner/work/'
for b,r in (('b1','D2s_1'),('b1','D3s_1')):
    recs=[json.loads(l) for l in open(f'{W}oc-memgen-{b}/results/memgen/practice/{r}/transcript.jsonl') if l.strip()]
    full,_=rp.tables(recs); F=[full[('',i)] for i in range(len(recs))]; C=collections.Counter(); L=[]
    if r=='D2s_1': print('forms of one message:',[f[:45] for f in list(F[5])[:4]])
    for i in range(0,len(recs),9):
        form=next((f for f in F[i] if re.match(r'\[round \d+\] ',f)),None)
        if form is None: C['no labelled form']+=1; continue
        lab=re.match(r'\[round \d+\] [^:]+:',form)[0]; L.append(len(lab)); body=form[len(lab):].strip()
        for k,s in enumerate(y for y in (z.strip() for z in rb._SENTENCE_END_RE.split(body)) if y):
            w='opening' if k==0 else 'later'
            for nm,line in (('bare',s[:250]),('label',lab+' '+s[:230]+rp.ELL if k==0 else lab+' '+rp.ELL+' '+s[:230]+(rp.ELL if len(s)>230 else ''))):
                fit=[j for j in range(len(recs)) if any(rp.line_fits(line,f) for f in F[j])]; C[nm,w,'own only' if fit==[i] else 'none' if not fit else 'ambiguous']+=1
    print(r,'label chars max',max(L,default=0)); [print('  ',k,v) for k,v in sorted(C.items(),key=str)]
