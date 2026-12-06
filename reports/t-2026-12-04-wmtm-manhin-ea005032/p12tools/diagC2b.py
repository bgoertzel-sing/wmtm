
import json
B=json.load(open("B/off/spec.json")); A=json.load(open("A/off/spec.json"))
rules=set(l.strip() for l in open("/home/openclaw/research-agent/projects/omegaclaw/mh5/upstream/sph-ea005032/templates/generated/seeded_rules.pettachainer-master.metta") if l.startswith("(:"))
def save(name, ops):
    s=json.loads(json.dumps(B)); s["master_ops"]=ops
    s["goals"]=["(Member tweety happy)"]; s["goal_rule"]={"(Member tweety happy)":"probe"}
    json.dump(s, open("diagC2/%s.json"%name,"w"))
bops=B["master_ops"]
save("no_seeded", [[k,a] for k,a in bops if not (k=="atom" and a in rules)])
apreds=[[k,a] for k,a in A["master_ops"] if k=="pred"]
save("A_preds", apreds+[[k,a] for k,a in bops if k!="pred"])
c2=[[k,a] for k,a in bops if k=="atom" and "20991117T000002Z" in a]
save("c2_only_Bpreds", [[k,a] for k,a in bops if k=="pred"]+c2)
save("c2_only_nopreds", c2)
bp=set(a for k,a in bops if k=="pred"); ap=set(a for k,a in A["master_ops"] if k=="pred")
print("preds only in B:", sorted(bp-ap)[:80]); print("only in A:", sorted(ap-bp))
