#!/usr/bin/env python3
"""Blind worksheet2: improvised instances that provide a P-02 premise predicate in C and are not on worksheet.jsonl.
Same display and signature as collect.py (signature is re-checked). Also J083 is appended for judge 1 only (it
returned no label for J083). Writes worksheet2.jsonl, key2.json. Usage: ws2.py OUT"""
import sys, json, re, hashlib, collections
OUT = sys.argv[1]; EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
def resolve(v, byid):
    if isinstance(v, str) and v.startswith("@") and v[1:] in byid:
        r = byid[v[1:]]; sp = r.get("span"); sp = " / ".join(sp) if isinstance(sp, list) else sp
        return "<%s: %s>" % (r.get("t"), sp or r.get("name"))
    if isinstance(v, list): return [resolve(x, byid) for x in v]
    if isinstance(v, dict): return {k: resolve(x, byid) for k, x in v.items()}
    return v
need = json.load(open(OUT + "/worksheet2_sigs.json")); found = {}
for run in ("r1", "r2", "r3"):
    lf = json.load(open(f"{EV}/shadow/C/{run}/spec.json"))["label_fact"]
    lf_by = collections.defaultdict(list)
    for fk, atom in lf.items():
        m = re.search(r"(?:^|__)s(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)$", fk)
        if m: lf_by[("ep-note-" + m.group(3), int(m.group(1)), m.group(2))].append(atom)
    last = {}
    for l in open(f"{EV}/runs/C/{run}/parsed.jsonl"):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    for (doc, s), r in last.items():
        rep = r.get("reply") or {}; ins = (rep.get("response") or {}).get("instances") or []
        byid = {i.get("id"): i for i in ins if isinstance(i, dict)}
        for im in rep.get("improvised") or []:
            i = byid.get(im.get("id"))
            if i is None: continue
            shown = resolve({k: v for k, v in i.items() if k != "id"}, byid)
            sg = sha(json.dumps([doc, s, shown], sort_keys=True))
            if sg in need and sg not in found:
                found[sg] = {"note": doc[-7:], "sentence": r["text"], "instance": shown, "atoms": sorted(lf_by.get((doc, s, im["id"]), []))}
assert set(found) == set(need), "signature mismatch"
key = {}
with open(OUT + "/worksheet2.jsonl", "w") as f:
    for n, sg in enumerate(need, 1):
        bid = "K%03d" % n; key[bid] = {"sig": sg, "population": "p02_provider"}
        f.write(json.dumps(dict(bid=bid, **found[sg]), ensure_ascii=False) + "\n")
json.dump(key, open(OUT + "/key2.json", "w"), indent=1, sort_keys=True)
print(len(key))
