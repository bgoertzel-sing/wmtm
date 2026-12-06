#!/usr/bin/env python3
"""Which atoms give C's added P-02 rows their premise predicate, and are they from improvised instances?
Same rule as EV_OLD/tools/p02.py (premise predicate present among the note's loaded atoms). Writes p02_src.json
(per run, per added row: providing fact ids -> improvised signature or "non-improvised") and worksheet2.jsonl
(blind items for improvised providers not already on worksheet.jsonl) + key2.json. Usage: p02_src.py OUT"""
import sys, json, re, csv, random
OUT = sys.argv[1]; EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"
RE = list(csv.DictReader(open("/srv/hive-evidence/t-2026-11-18-wmtm-clerk-ab/review3/refs/reader_expect.tsv"), delimiter="\t"))
prem = [r for r in RE if r["status"] in ("premise_not_parsed", "premise_loaded_not_derived")]
P2 = json.load(open(EV + "/p02.json"))["runs"]
arows = set(P2["A0"]["present_rows"]) | set(P2["A_a2"]["present_rows"]) | set(P2["A_a3"]["present_rows"])
I = json.load(open(OUT + "/instances.json"))
key = json.load(open(OUT + "/key.json")); onws = {v["sig"] for v in key.values()}
nid = lambda d: re.search(r"T(\d+Z)", d).group(1)
pat = re.compile(r"\(:\s+((?:clause__)?s(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z))\s")
out = {}; need = set()
for run in ("r1", "r2", "r3"):
    sp = json.load(open(f"{EV}/shadow/C/{run}/spec.json")); src = sp["atom_src"]
    sig = {(int(e["sent"]), iid, e["doc"].split("-")[-1]): s for s, e in I.items() for iid in (e.get("iids_all") or {}).get(run, [])}
    rows = {}
    for i in P2["C_" + run]["present_rows"]:
        if i in arows: continue
        r = prem[i]; prov = []
        for k, a in sp["master_ops"]:
            if k != "atom": continue
            m = re.match(r"\(:\s+(\S+)\s", a)
            if not (m and m.group(1) in src and nid(src[m.group(1)]) == r["note"]): continue
            if not re.search(r"\(" + re.escape(r["premise_pred"]) + r" ", a): continue
            mm = pat.match(a)
            s = sig.get((int(mm.group(2)), mm.group(3), mm.group(4))) if mm else None
            prov.append(s or "non-improvised")
            if s and s not in onws: need.add(s)
        rows["%d %s|%s|%s" % (i, r["note"], r["rule"], r["premise_pred"])] = prov
    out[run] = rows
json.dump(out, open(OUT + "/p02_src.json", "w"), indent=1)
TX = {}
for run in ("r1", "r2", "r3"):
    for l in open(f"{EV}/runs/C/{run}/parsed.jsonl"):
        r = json.loads(l); TX[(r["doc"], int(r["sent"]))] = r["text"]
items = sorted(need); random.Random(7).shuffle(items)
with open(OUT + "/worksheet2_sigs.json", "w") as f: json.dump(items, f)
print(json.dumps({"added_rows": {r: len(v) for r, v in out.items()},
                  "rows_with_only_improvised_providers": {r: sum(1 for p in v.values() if p and all(x != "non-improvised" for x in p)) for r, v in out.items()},
                  "providers_to_judge_new": len(items)}))
