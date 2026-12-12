"""rework 8 #4: direct M-04 test on the 22 real CONTRADICTS pairs with an opposite-polarity old statement.
Per pair: resident = old sentence (recalled, positive); candidate A = 'unlikely: <old sentence>' (reasoner, negative);
candidate B = new sentence (positive, other key) = negative control. Arms: off / on (WMTM_CONTRADICTION_RESOLUTION).
Canary = test_m04_contradiction test_a shape. Output is text-free (ids, counts). REFUSE on structural failure."""
import json,os,re,sys,tempfile
R="/home/openclaw/research-agent/projects/omegaclaw/m04s/wt"; sys.path.insert(0,R)
from wmtm.journal import resolve_supersedes
from wmtm.recall_bridge import parse_journal
from wmtm.candidate import InferenceCandidate
from wmtm.orchestrator import WMTMOrchestrator
from wmtm.store import WMTMStore
cl=parse_journal(resolve_supersedes(open("/tmp/m04s_j_real.metta",encoding="utf-8").read().splitlines()))
by={c.id:c for c in cl}
P=json.load(open('../seeds/pair_values_contra.json'))
def sent(text,tok):
    for s in re.split(r'(?<=[.;!?])\s+|\n',text):
        if tok.lower() in s.lower(): return s.strip()
    # fallback (X19: token contains '! ' which the splitter cuts): 160-char window around the token
    i=text.lower().find(tok.lower())
    if i>=0: return text[max(0,i-80):i+len(tok)+80].strip()
def cand(t,c,neg):
    return InferenceCandidate(content=t,confidence=c,derived_from=["src"],inference_type="pc_deduction",initial_sti=5.0,
        provenance={"reasoner":"pettachainer","stv":[0.1 if neg else 0.9,c],"polarity":"negative" if neg else "positive"})
def run(on,old,new,c):
    for k in list(os.environ):
        if k.startswith("WMTM_"): del os.environ[k]
    if on: os.environ["WMTM_CONTRADICTION_RESOLUTION"]="1"
    o=WMTMOrchestrator(WMTMStore(capacity=50)); o.store.admit("r",old,initial_sti=5.0)
    a=o._admit_derived([cand("unlikely: "+old,c,True)]); b=o._admit_derived([cand(new,0.9,False)])
    return {"neg_admitted":len(a),"ctrl_admitted":len(b),"resident_kept":"r" in o.store,
            "contradiction_n":dict(getattr(o,"contradiction_n",{}) or {})}
os.chdir(tempfile.mkdtemp())
can={a:run(a=="on","the bridge is open","the gate is open",0.5) for a in ("off","on")}
bad=[]
if not(can["on"]["neg_admitted"]==0 and can["on"]["contradiction_n"]=={"refused":1} and can["off"]["neg_admitted"]==1): bad.append(("canary",can))
out={"canary":can,"pairs":{}}
for pid,v in sorted(P.items()):
    ot=" ".join(by[i].event_note for i in v["old_ids"]); nt=" ".join(by[i].event_note for i in v["new_ids"])
    old=sent(ot,v["old"][0]); new=sent(nt,v["new"][0])
    if not old or not new: bad.append((pid,"no sentence")); continue
    r={}
    for c in (0.5,0.95):
        for a in ("off","on"): r["%s_c%s"%(a,c)]=run(a=="on",old,new,c)
    r["old_len"]=len(old); r["new_len"]=len(new); out["pairs"][pid]=r
for b in bad: print("BAD",str(b)[:200])
if bad: print("REFUSE"); sys.exit(3)
json.dump(out,open(os.path.join("/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/obs","m04_direct_r8.json"),"w"),indent=1)
import collections
for k in ("off_c0.5","on_c0.5","off_c0.95","on_c0.95"):
    rs=[p[k] for p in out["pairs"].values()]
    print(k,"n",len(rs),"neg_admitted",sum(x["neg_admitted"] for x in rs),"ctrl_admitted",sum(x["ctrl_admitted"] for x in rs),
          "resident_kept",sum(x["resident_kept"] for x in rs),"cn",dict(sum((collections.Counter(x["contradiction_n"]) for x in rs),collections.Counter())))
print("canary",can)
