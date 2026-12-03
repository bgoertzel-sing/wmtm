
import json, subprocess, sys, os
D="/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032/p12/diagC2"
R="/home/openclaw/research-agent/projects/omegaclaw/mh5/wmtm-wt"
PETTA="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/petta-3681b9b"; VENDOR="/home/openclaw/research-agent/projects/omegaclaw/p1-engine/pettachainer-bdae8d7e"
B=json.load(open(D+"/base.json"))
rules=[l.strip() for l in open("/home/openclaw/research-agent/projects/omegaclaw/mh5/upstream/sph-ea005032/templates/generated/seeded_rules.pettachainer-master.metta") if l.startswith("(:")]
rs=set(rules)
other=[[k,a] for k,a in B["master_ops"] if not (k=="atom" and a in rs)]
n=0
def proved(sub):
    global n; n+=1
    s=dict(B); keep=set(sub)
    s["master_ops"]=[[k,a] for k,a in B["master_ops"] if not (k=="atom" and a in rs) or a in keep]
    p=D+"/bis_%d.json"%n; json.dump(s, open(p,"w"))
    subprocess.run(["python3","-m","wmtm.workers.pc_shadow","--spec",p,"--out",p+"l","--petta",PETTA,"--vendor",VENDOR,"--budget","600","--steps","30"],cwd=R,capture_output=True,timeout=600)
    r=[json.loads(l) for l in open(p+"l")][-1]; return r["queries"][0]["ok"]
cand=list(rules)
assert not proved(cand)
while len(cand)>1:
    h=cand[:len(cand)//2]; t=cand[len(cand)//2:]
    if not proved(h): cand=h
    elif not proved(t): cand=t
    else:
        print("needs both halves", len(h), len(t)); break
print("runs", n, "blocking set size", len(cand))
for c in cand[:10]: print(c[:400])
