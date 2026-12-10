
import json,sys,dataclasses
sys.path.insert(0,"/home/openclaw/research-agent/projects/omegaclaw/m04s/wt")
from wmtm import corrections as C
@dataclasses.dataclass
class Cl:
    id:str
    event_note:str
E="/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
S=json.load(open(E+"/seeds/seeds_shaped.json"))
txt={"seed-"+s["pair"]:s["text"] for s in S}
for s in S: txt["seed-SA%02d"%s["k"]]=s["anchor"]
t=json.load(open("/tmp/sj_check.metta.turns.json"))["turns"]
cls=[Cl(i, txt.get(i,"Real note placeholder.")) for i in t]
def run(w):
    C.WINDOW=w; _,log=C.apply(cls); return sorted(set((l["cluster"],l["by_cluster"]) for l in log))
w1=run(1); w3=run(3); w9=run(9)
print("W1",len(w1),w1); print("W3 extra",[x for x in w3 if x not in w1]); print("W9 extra",[x for x in w9 if x not in w1])
for k in ["SC08","SC28","SC53"]:
    s=[x for x in S if x["pair"]==k][0]
    print(k, C.correction_value(s["text"]), C.kind(C.correction_value(s["text"])), C.statement(s["anchor"])[:2])
