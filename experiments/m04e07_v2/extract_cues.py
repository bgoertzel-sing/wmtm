"""t-2026-12-12-wmtm-m04-e07-v2: pull the 41 real cue sentences (text stays in the evidence dir), check sha12, seeded split."""
import json,re,sys,random,hashlib
sys.path.insert(0,"/home/openclaw/research-agent/projects/omegaclaw/m04v2/wt")
from wmtm.semparse_sentence import sentences
N="/srv/hive-evidence/t-2026-12-12-wmtm-m04-e07-v2"
M=json.load(open("/home/openclaw/research-agent/projects/omegaclaw/m04v2/wt/experiments/m04e07_seeded/seed_manifest.json"))
J=open("/srv/hive-evidence/t-2026-12-02-wmtm-s2-interactions/copy/journal.metta",encoding="utf-8").read()
want={r["id"] for r in M["real"]}; notes={}; raw={}
for m in re.finditer(r';;; BEGIN MemoryCluster (\S+)\n(.*?);;; END MemoryCluster \1',J,re.S):
    if m.group(1) in want:
        t=re.search(r'\(EventNote \S+ "((?:[^"\\]|\\.)*)"\)',m.group(2))
        raw[m.group(1)]=t.group(1) if t else None
        notes[m.group(1)]=t.group(1).replace('\\"','"').replace("\\\\","\\") if t else None
sh=lambda s:hashlib.sha256(s.encode()).hexdigest()[:12]
out=[];bad=0
for r in M["real"]:
    s=None; ok=False
    for t in (notes.get(r["id"]) or "", raw.get(r["id"]) or ""):   # manifest hashed some notes in escaped form
        ss=sentences(t); c=ss[r["si"]] if r["si"]<len(ss) else None
        if c is not None and sh(c)==r["sha12"]: s=c; ok=True; break
    bad+=not ok; out.append(dict(r,text=s,ok=ok,nsent=len(ss)))
SEED=20261212; rng=random.Random(SEED); idx=list(range(len(out))); rng.shuffle(idx)
held=set(idx[:len(out)//3])
for i,o in enumerate(out): o["split"]="heldout" if i in held else "fit"
json.dump({"seed":SEED,"rows":out},open(N+"/obs/real_cues_text.json","w"),indent=1)
print("found",len(notes),"bad sha",bad,"heldout",len(held))
