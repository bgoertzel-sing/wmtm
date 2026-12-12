"""Rework 7: can M-04 / E-07 ever fire on the 30 real pairs? Counts only (no journal text)."""
import json,re,sys
from wmtm import corrections as C, contradiction as M
from wmtm.semparse_sentence import sentences
pairs=json.load(open(sys.argv[1])); src=open(sys.argv[2],encoding='utf-8').read()
def note(i):
    m=re.search(r'\(EventNote ev-'+re.escape(i)+r' "([^\n]*)',src); return m.group(1) if m else ''
out={'pairs':len(pairs),'e07_sentences':0,'e07_matches':0,'m04_negative_notes':0,'m04_shared_key_pairs':0,'m04_opposite_polarity':0,
     'journal_unlikely_notes':len(re.findall(r'\(EventNote ev-\S+ "unlikely:',src,re.I)),'per_pair':{}}
for k,p in sorted(pairs.items()):
    O=[note(i) for i in p['old_ids']];N=[note(i) for i in p['new_ids']]
    e=sum(1 for x in O+N for s in sentences(x) if C.statement(s) or C._CORR.match(s.strip()))
    ns=sum(1 for x in O+N for s in sentences(x)); neg=sum(M.polarity(x)=='negative' for x in O+N)
    sh=op=0
    for a in O:
        for b in N:
            if M.keys(a)&M.keys(b): sh+=1; op+=M.polarity(a)!=M.polarity(b)
    out['e07_sentences']+=ns; out['e07_matches']+=e; out['m04_negative_notes']+=neg
    out['m04_shared_key_pairs']+=sh; out['m04_opposite_polarity']+=op
    out['per_pair'][k]={'sentences':ns,'e07':e,'neg':neg,'shared':sh,'opp':op}
json.dump(out,open(sys.argv[3],'w'),indent=1,sort_keys=True)
print({k:v for k,v in out.items() if k!='per_pair'})
