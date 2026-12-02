"""Load seeded rules (sph-660127d9) + adapted gate atoms into PeTTaChainer via master_loader.apply; query the 4
note-dependent goals plus canary (Member grace person) and negative control (Member grace robot)."""
import sys,os,json
PETTA="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/petta-3681b9b"; V="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/pettachainer-bdae8d7e"
sys.path.insert(0,PETTA+"/python"); sys.path.insert(0,V); sys.path.insert(0,os.getcwd()); os.environ["PETTA_PATH"]=PETTA
from pettachainer.pettachainer import PeTTaChainer
from wmtm import master_loader as ML
R,G,OUT=sys.argv[1:4]
rules=[l.strip() for l in open(R) if l.strip().startswith("(:")]
g=json.load(open(G)); nd=json.load(open(os.path.join(os.path.dirname(G),"goals_note_dependent.json")))["note_dependent"]
ops=[("atom",r) for r in rules]+[("atom",a) for a in g["note_atoms"]]+[("atom","(: cf (Member grace pilot) (STV 1.0 0.99))"),("atom","(: cg (Inheritance pilot person) (STV 1.0 0.99))")]
h=PeTTaChainer(); pf,af=ML.apply(h,ops); res={"pred_fail":pf,"add_fail":af,"n_ops":len(ops),"q":{}}
ONLY=os.environ.get("ONLY_GOALS")  # comma-separated 1-based indices into note_dependent; run one goal per process (review 3 strict rerun hit stack/memory limits)
QS=["(Member grace person)","(Member grace robot)"]+[g for i,g in enumerate(nd,1) if not ONLY or str(i) in ONLY.split(",")]
for q in QS:
    try: r=h.query("(: $prf %s $tv)"%q, steps=30, timeout_sec=0); res["q"][q]=str(r)[:300]
    except Exception as e: res["q"][q]="ERR "+repr(e)[:200]
    print(q,"->",res["q"][q][:200],flush=True)
json.dump(res,open(OUT,"w"),indent=1); print("add_fail",af,"pred_fail",pf)
