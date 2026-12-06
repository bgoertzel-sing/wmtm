#!/usr/bin/env python3
"""t-2026-12-06-wmtm-improvise-validate: measure a load filter on the existing C runs (no parse calls).
A filter is a set of improvised-instance signatures to DROP (instances.json signature -> per-run instance id).
For each C run the existing shadow spec (EV_OLD/shadow/C/<run>/spec.json, sha recorded) is copied with every
master_ops atom whose fact id is s<sent>_<iid>_*__ep_note_<ts> for a dropped instance removed; nothing else changes.
The copy is then run through the same worker as analyze.sh (pc_shadow, PeTTa mh-rules-on-roman, PeTTaChainer
~/scratch/ppv/pc), and scored with EV_OLD/tools/score_ab.py and p02.py.
Usage: filter_run.py OUT LABEL DROPFILE [discount=C]   (DROPFILE: JSON list of signatures; "-" = drop nothing)
With discount=C the listed instances' atoms are kept but their confidence is set to C (strength unchanged)."""
import sys, os, json, re, hashlib, subprocess
OUT, LABEL, DROPF = sys.argv[1:4]
DISC = float(sys.argv[4].split("=")[1]) if len(sys.argv) > 4 else None
EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"; W = "/home/openclaw/research-agent/projects/omegaclaw/mh5/wmtm-wt"
PETTA = "/home/openclaw/scratch/mh-rules-on-roman/PeTTa"; VENDOR = "/home/openclaw/scratch/ppv/pc"
I = json.load(open(OUT + "/instances.json"))
drop = set() if DROPF == "-" else set(json.load(open(DROPF)))
assert drop <= set(I), "unknown signature in drop file"
res = {"label": LABEL, "dropped_signatures": len(drop), "discount": DISC, "runs": {}}
for run in ("r1", "r2", "r3"):
    src = f"{EV}/shadow/C/{run}/spec.json"; D = f"{OUT}/filt/{LABEL}/{run}"; os.makedirs(D, exist_ok=True)
    sp = json.load(open(src))
    keys = set()
    for s in drop:
        e = I[s]
        for iid in (e.get("iids_all") or {}).get(run, []):
            keys.add((int(e["sent"]), iid, e["doc"].split("-")[-1]))
    pat = re.compile(r"\(:\s+(?:clause__)?s(\d+)_([A-Za-z]+\d+)_[A-Za-z0-9_]*?__(?:i_)?ep_note_(\d{8}T\d{6}Z)\s")
    kept, removed = [], 0
    for op in sp["master_ops"]:
        if op[0] == "atom":
            m = pat.match(op[1])
            if m and (int(m.group(1)), m.group(2), m.group(3)) in keys:
                removed += 1
                if DISC is None: continue
                op = [op[0], re.sub(r"\(STV\s+(\S+)\s+\S+\)\)\s*$", lambda z: "(STV %s %s))" % (z.group(1), DISC), op[1])]
        kept.append(op)
    sp["master_ops"] = kept
    json.dump(sp, open(D + "/spec.json", "w"), sort_keys=True)
    rc = subprocess.run(f"cd {W} && PYTHONPATH={W} PETTA_PATH={PETTA} timeout 900 python3 -m wmtm.workers.pc_shadow --spec {D}/spec.json --out {D}/shadow.jsonl --petta {PETTA} --vendor {VENDOR} --keep-spec > {D}/run.out 2>&1", shell=True).returncode
    res["runs"][run] = {"spec_src_sha256": hashlib.sha256(open(src, "rb").read()).hexdigest()[:16],
                        "instances_dropped": len(keys), "atoms_removed": removed, "worker_rc": rc}
runs = " ".join(f"C_{r}={OUT}/filt/{LABEL}/{r}" for r in ("r1", "r2", "r3"))
sc = json.loads(subprocess.run(f"python3 {EV}/tools/score_ab.py {EV} {W} {runs}", shell=True, capture_output=True, text=True).stdout)
p2 = json.loads(subprocess.run(f"python3 {EV}/tools/p02.py " + " ".join(f"C_{r}={OUT}/filt/{LABEL}/{r}/spec.json" for r in ("r1", "r2", "r3")), shell=True, capture_output=True, text=True).stdout)
for run in ("r1", "r2", "r3"):
    x = sc["runs"]["C_" + run]; res["runs"][run].update(admitted_CWUQ=x["admitted_CWU?"], unjudged=sc["unjudged"]["C_" + run],
                                                     p02=p2["runs"]["C_" + run]["premise_pred_present"], p02_rows=p2["runs"]["C_" + run]["present_rows"])
json.dump(res, open(f"{OUT}/filt/{LABEL}/result.json", "w"), indent=1)
print(json.dumps(res))
