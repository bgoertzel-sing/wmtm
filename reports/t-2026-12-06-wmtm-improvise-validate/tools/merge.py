#!/usr/bin/env python3
"""Merge the two blind judges (rule fixed before unblinding: final = the stricter label, wrong > too_strong > faithful),
then join with key.json/key2.json. Writes labels.json (sig -> j1, j2, final, population). Usage: merge.py OUT"""
import sys, json, collections
OUT = sys.argv[1]; RANK = {"faithful": 0, "too_strong": 1, "wrong": 2}
J1 = json.load(open(OUT + "/judges_raw.json")); J2 = json.load(open(OUT + "/judges2_raw.json"))
lab = [{}, {}]
for i in (0, 1):
    for src in (J1[i], J2[i]):
        for x in src["labels"]: lab[i].setdefault(x["bid"], x["label"])
key = json.load(open(OUT + "/key.json")); key.update(json.load(open(OUT + "/key2.json")))
assert set(key) <= set(lab[0]) and set(key) <= set(lab[1]), "missing labels"
out = {}
for bid, k in key.items():
    a, b = lab[0][bid], lab[1][bid]
    out[k["sig"]] = {"bid": bid, "population": k["population"], "j1": a, "j2": b, "final": max(a, b, key=RANK.get)}
json.dump(out, open(OUT + "/labels.json", "w"), indent=1, sort_keys=True)
agree = sum(v["j1"] == v["j2"] for v in out.values())
print(json.dumps({"items": len(out), "agree": agree, "by_pop": {p: dict(collections.Counter(v["final"] for v in out.values() if v["population"] == p)) for p in ("proof", "sample", "p02_provider")}}))
