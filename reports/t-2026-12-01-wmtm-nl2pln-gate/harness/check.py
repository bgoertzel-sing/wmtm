"""Per-sentence structural check for gate parses. Refuses (status=REJECT) rows that fail.
Args: <parses.jsonl> <vocab_card.md>. Writes <parses>.checked.jsonl and prints a summary."""
import json, re, sys
P, V = sys.argv[1], sys.argv[2]
vocab = set()
for l in open(V):
    m = re.match(r"^([A-Z][A-Za-z0-9_]*) \{", l)
    if m: vocab.add(m.group(1))
STRUCT = {"STV","CTV","Implication","And","Or","Not","BiImplication",":"}
def parse(s):
    toks = re.findall(r'"[^"]*"|\(|\)|[^\s()]+', s); st=[[]]
    for t in toks:
        if t=="(": st.append([])
        elif t==")":
            if len(st)<2: raise ValueError("unbalanced )")
            e=st.pop(); st[-1].append(e)
        else: st[-1].append(t)
    if len(st)!=1: raise ValueError("unbalanced (")
    return st[0]
def heads(e, out):
    if isinstance(e,list) and e:
        if isinstance(e[0],str) and re.match(r"[A-Z]",e[0]): out.append(e[0])
        for c in e: heads(c,out)
rows=[json.loads(l) for l in open(P) if l.strip()]
tot={"rows":0,"reject":0,"atoms":0,"in_vocab":0,"off_vocab":0,"full_truth_rules":0}
with open(P.replace(".jsonl",".checked.jsonl"),"w") as f:
    for r in rows:
        if r.get("cap_stop"): f.write(json.dumps(r)+"\n"); continue
        tot["rows"]+=1; why=[]; hs=[]; ft=0
        if r.get("error"): why.append("call_error")
        if not r.get("statements"): why.append("no_statements")
        for s in r.get("statements",[]):
            try:
                es=parse(s)
                if len(es)!=1: why.append("not_one_atom:"+s[:60]); continue
                h=[]; heads(es[0],h); hs+=h; tot["atoms"]+=1
                if "Implication" in h and re.search(r"STV 1(\.0+)? 1(\.0+)?\)", s): ft+=1
            except Exception as e: why.append("parse:"+str(e))
        content=[h for h in hs if h not in STRUCT]
        iv=[h for h in content if h in vocab]; ov=[h for h in content if h not in vocab]
        tot["in_vocab"]+=len(iv); tot["off_vocab"]+=len(ov); tot["full_truth_rules"]+=ft
        st="REJECT" if why else "OK"; tot["reject"]+=st=="REJECT"
        f.write(json.dumps({**r,"status":st,"why":why,"in_vocab":iv,"off_vocab":ov,"full_truth_rules":ft})+"\n")
print(json.dumps(tot)); print("vocab size",len(vocab))
