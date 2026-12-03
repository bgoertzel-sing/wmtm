
import json, re
sp=json.load(open("B/off/spec.json"))
ops=sp["master_ops"]
print(type(ops[0]).__name__, str(ops[0])[:80], "positive_only" in sp, len(sp.get("positive_only") or []))
ctv=re.compile(r"\(CTV \(STV ([0-9.]+) ([0-9.]+)\) \(STV 0\.0 0\.001\)\)\)$")
def v(name, f_ops=None, f_pos=None):
    s=json.loads(json.dumps(sp))
    if f_ops: s["master_ops"]=[[k, f_ops(a)] if k=="atom" else [k,a] for k,a in s["master_ops"]]
    if f_pos:
        s["positive_only"]=f_pos(s.get("positive_only") or [])
        s["master_ops"]=[[k,a] for k,a in s["master_ops"] if not (k=="pred" and a=="happy")]
    s["goals"]=["(Member tweety happy)"]; s["goal_rule"]={"(Member tweety happy)":"probe"}
    json.dump(s, open("diagC2/%s.json"%name,"w"))
noteonly=lambda a: ctv.sub(r"(STV \1 \2))", a) if "__ep_note_" in a else a
v("base"); v("stv_note_rules", f_ops=noteonly)
v("no_happy_posonly", f_pos=lambda p: [x for x in p if x!="happy"])
v("both", f_ops=noteonly, f_pos=lambda p: [x for x in p if x!="happy"])
pd=[a for k,a in ops if k=="pred"]; print("pred ops", len(pd), "happy" in pd, "happy" in (sp.get("positive_only") or []))
