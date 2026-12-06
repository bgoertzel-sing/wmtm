#!/usr/bin/env python3
"""Instances whose resolved content repeats within a sentence (same signature, two ids): do they lower to atoms?
The filters drop by (sentence, id); collect.py kept one id per signature and run, so this checks the other id."""
import json, re, hashlib, collections
EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"; OUT = "/srv/hive-evidence/t-2026-12-06-wmtm-improvise-validate"
I = json.load(open(OUT + "/instances.json")); sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
def resolve(v, byid):
    if isinstance(v, str) and v.startswith("@") and v[1:] in byid:
        r = byid[v[1:]]; sp = r.get("span"); sp = " / ".join(sp) if isinstance(sp, list) else sp
        return "<%s: %s>" % (r.get("t"), sp or r.get("name"))
    if isinstance(v, list): return [resolve(x, byid) for x in v]
    if isinstance(v, dict): return {k: resolve(x, byid) for k, x in v.items()}
    return v
for run in ("r1", "r2", "r3"):
    sp = json.load(open(f"{EV}/shadow/C/{run}/spec.json"))
    names = [re.match(r"\(:\s+(\S+)", op[1]).group(1) for op in sp["master_ops"] if op[0] == "atom"]
    last = {}
    for l in open(f"{EV}/runs/C/{run}/parsed.jsonl"):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    for (doc, s), r in last.items():
        rep = r.get("reply") or {}; byid = {i.get("id"): i for i in (rep.get("response") or {}).get("instances") or [] if isinstance(i, dict)}
        for im in rep.get("improvised") or []:
            i = byid[im["id"]]; sg = sha(json.dumps([doc, s, resolve({k: v for k, v in i.items() if k != "id"}, byid)], sort_keys=True))
            if I[sg]["iids"][run] != im["id"]:
                ts = doc.split("-")[-1]; pre = re.compile(r"^(?:clause__)?s%d_%s_.*__(?:i_)?ep_note_%s$" % (s, im["id"], ts))
                print(run, sg[:12], "kept id", I[sg]["iids"][run], "other id", im["id"], "t", i.get("t"), "other id atoms", sum(1 for n in names if pre.match(n)), "in_proof", I[sg]["in_proof"])
