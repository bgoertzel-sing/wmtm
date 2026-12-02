"""Engine confirmation for the gate: PeTTa 3681b9b + PeTTaChainer bdae8d7e (same pins as wmtm shadow worker).
Loads pinned seeded rules + adapted note atoms (goals.json), then queries: Grace canary (must prove), negative control
(must not), and every note-dependent goal. Args: <goals.json> <goals_note_dependent.json> <rules.metta> <out.json>"""
import sys, os, json, time
PETTA="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/petta-3681b9b"; V="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/pettachainer-bdae8d7e"
sys.path.insert(0,PETTA+"/python"); sys.path.insert(0,V); os.environ["PETTA_PATH"]=PETTA
from pettachainer.pettachainer import PeTTaChainer
G, ND, R, OUT = sys.argv[1:5]
rules=[l.strip() for l in open(R) if l.strip().startswith("(:")]
atoms=json.load(open(G))["note_atoms"]; nd=json.load(open(ND))["note_dependent"]
h=PeTTaChainer(); af=0
for a in rules+atoms+["(: cf (Member grace pilot) (STV 1.0 0.99))","(: cg (Inheritance pilot person) (STV 1.0 0.99))"]:
    try: h.add_atom(a)
    except Exception: af+=1
res={"add_fail":af,"n_rules":len(rules),"n_note_atoms":len(atoms),"q":{}}
for g in ["(Member grace person)","(Member grace robot)"]+list(nd):
    t=time.time()
    try: r=str(h.query("(: $prf %s $tv)"%g, steps=30, timeout_sec=20))
    except Exception as e: r="ERR "+repr(e)[:200]
    res["q"][g]={"result":r[:600],"secs":round(time.time()-t,1)}
    print(g,"->",r[:200],round(time.time()-t,1),flush=True)
json.dump(res,open(OUT,"w"),indent=1)
