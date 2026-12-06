#!/usr/bin/env python3
"""t-2026-12-06-wmtm-improvise-validate: collect C's improvised instances, mark which feed admitted proofs,
draw the 60-instance non-proof sample, and write a BLIND judging worksheet (sentence + instance + its lowered atoms;
no goal, no verdict, no proof membership; proof and sample items shuffled together).
Outputs (in OUT = the evidence directory; worksheet/key carry note text and stay there):
  instances.json   every unique improvised instance (signature sha, doc, sent, template, atom heads, runs, in_proof)
  proof_use.json   per run: admitted goals (sha12, rule, verdict) and the improvised signatures each proof uses
  sample.json      the non-proof population (sorted signature list), seeds, and the 60 drawn
  worksheet.jsonl  blind items (bid, note, sentence, instance, atoms) -> given to the judges
  key.json         bid -> signature, population (NOT given to the judges)
Usage: collect.py EV_OLD REPO OUT"""
import sys, os, json, re, runpy, io, contextlib, hashlib, random, collections
EV, REPO, OUT = sys.argv[1:4]
RUNS = ["r1", "r2", "r3"]
SAMPLE_SEED, SHUFFLE_SEED, NSAMPLE = 20261206, 6122026, 60
FID = re.compile(r"\bs(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)")
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()

def resolve(v, byid):
    if isinstance(v, str) and v.startswith("@") and v[1:] in byid:
        r = byid[v[1:]]; sp = r.get("span"); sp = " / ".join(sp) if isinstance(sp, list) else sp
        return "<%s: %s>" % (r.get("t"), sp or r.get("name"))
    if isinstance(v, list): return [resolve(x, byid) for x in v]
    if isinstance(v, dict): return {k: resolve(x, byid) for k, x in v.items()}
    return v

inst_db = {}; proof_use = {}
for run in RUNS:
    P = f"{EV}/runs/C/{run}/parsed.jsonl"; D = f"{EV}/shadow/C/{run}"
    last = {}
    for l in open(P):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    lf = json.load(open(D + "/spec.json"))["label_fact"]
    lf_by = collections.defaultdict(list)
    for fk, atom in lf.items():
        m = re.search(r"(?:^|__)s(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)$", fk)
        if m: lf_by[("ep-note-" + m.group(3), int(m.group(1)), m.group(2))].append(atom)
    sig_of = {}
    for (doc, s), r in last.items():
        rep = r.get("reply") or {}; ins = ((rep.get("response") or {}).get("instances") or [])
        byid = {i.get("id"): i for i in ins if isinstance(i, dict)}
        for im in rep.get("improvised") or []:
            iid = im.get("id"); i = byid.get(iid)
            if i is None: continue
            shown = resolve({k: v for k, v in i.items() if k != "id"}, byid)
            sig = sha(json.dumps([doc, s, shown], sort_keys=True))
            atoms = sorted(lf_by.get((doc, s, iid), []))
            heads = sorted({re.match(r"\((\S+)", a).group(1) for a in atoms if re.match(r"\((\S+)", a)})
            e = inst_db.setdefault(sig, {"sig": sig, "doc": doc, "sent": s, "t": i.get("t"), "text": r["text"],
                                         "shown": shown, "atoms": atoms, "heads": heads, "runs": [], "iids": {},
                                         "in_proof": False, "proof_rules": [], "proof_verdicts": []})
            if run not in e["runs"]: e["runs"].append(run)
            e["iids"].setdefault(run, iid); e.setdefault("iids_all", {}).setdefault(run, []).append(iid)  # same content twice in a sentence: judged once, all ids filtered
            if not e["atoms"] and atoms: e["atoms"], e["heads"] = atoms, heads
            sig_of[(doc, s, iid)] = sig
    sys.argv = ["score_ab.py", EV, REPO, f"C_{run}={D}"]
    with contextlib.redirect_stdout(io.StringIO()):
        G = runpy.run_path(EV + "/tools/score_ab.py", run_name="__main__")
    ag, gr, q, verdict = G["ag"], G["gr"], G["q"], G["verdict"]
    rows = []
    for g in ag:
        rule = gr.get(g, "?"); v = verdict(g, rule)
        used = sorted({sig_of[k] for s_, iid, ts in FID.findall((q.get(g) or {}).get("proof") or "")
                       for k in [("ep-note-" + ts, int(s_), iid)] if k in sig_of})
        rows.append({"goal_sha12": sha(g)[:12], "rule": rule, "verdict": v, "improvised_used": used})
        for u in used:
            inst_db[u]["in_proof"] = True; inst_db[u]["proof_rules"].append(rule); inst_db[u]["proof_verdicts"].append(v)
    proof_use[run] = rows

proof = sorted(s for s, e in inst_db.items() if e["in_proof"])
pop = sorted(s for s, e in inst_db.items() if not e["in_proof"])
sample = sorted(random.Random(SAMPLE_SEED).sample(pop, NSAMPLE))
items = [(s, "proof") for s in proof] + [(s, "sample") for s in sample]
random.Random(SHUFFLE_SEED).shuffle(items)
key = {}
with open(OUT + "/worksheet.jsonl", "w") as f:
    for n, (s, popn) in enumerate(items, 1):
        e = inst_db[s]; bid = "J%03d" % n; key[bid] = {"sig": s, "population": popn}
        f.write(json.dumps({"bid": bid, "note": e["doc"][-7:], "sentence": e["text"], "instance": e["shown"],
                            "atoms": e["atoms"]}, ensure_ascii=False) + "\n")
json.dump(key, open(OUT + "/key.json", "w"), indent=1, sort_keys=True)
json.dump({"seed": SAMPLE_SEED, "shuffle_seed": SHUFFLE_SEED, "n": NSAMPLE, "population_size": len(pop),
           "population": pop, "sample": sample}, open(OUT + "/sample.json", "w"), indent=1)
json.dump(proof_use, open(OUT + "/proof_use.json", "w"), indent=1)
json.dump({s: {k: v for k, v in e.items() if k not in ("text", "shown", "atoms")} for s, e in inst_db.items()},
          open(OUT + "/instances.json", "w"), indent=1, sort_keys=True)
c = collections.Counter(e["t"] for e in inst_db.values())
print(json.dumps({"unique_improvised": len(inst_db), "proof_instances": len(proof), "nonproof_population": len(pop),
                  "sample": len(sample), "worksheet_items": len(items),
                  "per_run_improvised": {r: sum(r in e["runs"] for e in inst_db.values()) for r in RUNS},
                  "per_run_admitted": {r: collections.Counter(x["verdict"] for x in proof_use[r]) for r in RUNS},
                  "per_run_admitted_C_improvised": {r: sum(1 for x in proof_use[r] if x["verdict"] == "C" and x["improvised_used"]) for r in RUNS},
                  "no_atoms": sum(1 for e in inst_db.values() if not e["atoms"]),
                  "templates": c.most_common()}, indent=1))
