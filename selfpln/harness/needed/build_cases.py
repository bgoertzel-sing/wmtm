"""Build Ben's private case store (Do 4). TEXT goes ONLY to the private dir given (pop-os, ACL ben+openclaw);
stdout and git get ids/counts/hashes only. Same input the judge would see: message (_extract_direct_request) and
25 candidate notes in per-case shuffled order (seed = int(sha256(record_id)[:16],16)); no reply, no ranks, no labels."""
import json, sys, os, random, hashlib
sys.path.insert(0, os.path.dirname(__file__))
from candidates import FREEZE, notes_of, fc
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
D = json.load(open("results/needed/validation_draw.json"))["drawn"]
C = {(r["stretch"], r["i"]): r for r in map(json.loads, open("results/needed/candidates.jsonl"))}
by = {}
for d in D: by.setdefault(d["stretch"], []).append(d)
cases = []
for s, ds in sorted(by.items()):
    ids, txt = notes_of(f"{FREEZE}/{s}"); T = dict(zip(ids, txt))
    M = {m["i"]: m for m in map(json.loads, open(f"{FREEZE}/{s}/messages.jsonl"))}
    for d in ds:
        c = C[(s, d["i"])]; cand = list(c["candidates"])
        random.Random(int(hashlib.sha256(d["record_id"].encode()).hexdigest()[:16], 16)).shuffle(cand)
        cases.append({"case": None, "stretch": s, "i": d["i"], "record_id": d["record_id"],
                      "message": fc._extract_direct_request(M[d["i"]]["text"]),
                      "notes": [{"key": f"n{k+1:02d}", "note_id": n, "text": T[n]} for k, n in enumerate(cand)]})
cases.sort(key=lambda x: hashlib.sha256(x["record_id"].encode()).hexdigest())   # case order hides stretch/time
for k, c in enumerate(cases): c["case"] = k + 1
p = os.path.join(OUT, "cases.jsonl")
with open(p, "w") as f:
    for c in cases: f.write(json.dumps(c, ensure_ascii=False) + "\n")
os.chmod(p, 0o640)
w = [len(c["message"].split()) + sum(len(n["text"].split()) for n in c["notes"]) for c in cases]
print("cases", len(cases), "pairs", sum(len(c["notes"]) for c in cases), "sha", hashlib.sha256(open(p, "rb").read()).hexdigest()[:12],
      "words/case median", sorted(w)[len(w)//2], "mean", sum(w)//len(w))
