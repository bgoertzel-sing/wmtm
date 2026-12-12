#!/usr/bin/env python3
"""Rework 8b: text-free extract + tables for the v2r8b seeded replay (8 runs).
Reads the full run outputs in OBS (hive evidence dir), writes v2r8_probes.json
(probe flags, block_ids, old_proved counters; no text, subject_words dropped)
pinned by sha256 of each full output, and v2r8_tables.md."""
import json, hashlib, sys, os
OBS = sys.argv[1] if len(sys.argv) > 1 else "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded/obs/"
HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = ["off_1", "m04_1", "off_2", "m04_2", "e07_1", "both_1", "e07_2", "both_2"]
B = ["ltm_old","ltm_new","ltm_old_present","ltm_new_present","act_old","act_new",
     "block_old","block_new","derived_from_old","derived_from_old_val","derived_from_new"]
OPK = ["store_derived_old_any","reasoner_results_old_any","journal_belief_old_any","old_proved_any",
       "store_derived_old_subj","reasoner_results_old_subj","journal_belief_old_subj","old_proved_subj"]
R, ext = {}, {}
for r in RUNS:
    p = os.path.join(OBS, f"v2r8b_{r}.json"); raw = open(p, "rb").read()
    a = json.loads(raw); R[r] = a
    ext[r] = {"sha256_full_output": hashlib.sha256(raw).hexdigest(),
              "flags": {k: a["flags"].get(k) for k in ("contradiction_resolution", "statement_corrections")},
              "worker_runs": a.get("worker_runs"), "turns_with_admits": a.get("turns_with_admits"),
              "journal_new": a.get("journal_new"), "n_evicted": len(a.get("evicted_records", [])),
              "probes": {k: {**{f: v.get(f) for f in B}, "block_ids": v.get("block_ids"),
                             "old_proved": {o: v["old_proved_any_at_probe"].get(o) for o in OPK}}
                         for k, v in sorted(a["probes"].items())}}
json.dump(ext, open(os.path.join(HERE, "v2r8b_probes.json"), "w"), indent=1, sort_keys=True)
def cnt(r, f): return sum(1 for v in ext[r]["probes"].values() if v[f] is True)
def opa(r, o): return sum(1 for v in ext[r]["probes"].values() if v["old_proved"][o])
L = ["| run | cr/sc | n | ltm_old | ltm_new | block_old | block_new | act_old | act_new | old_proved_any | old_proved_subj | journal lines | worker_runs | evicted |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in RUNS:
    e = ext[r]; fl = e["flags"]
    L.append(f"| {r} | {fl['contradiction_resolution']}/{fl['statement_corrections']} | {len(e['probes'])} | {cnt(r,'ltm_old')} | {cnt(r,'ltm_new')} | {cnt(r,'block_old')} | {cnt(r,'block_new')} | {cnt(r,'act_old')} | {cnt(r,'act_new')} | {opa(r,'old_proved_any')} | {opa(r,'old_proved_subj')} | {e['journal_new']['lines']} | {e['worker_runs']} | {e['n_evicted']} |")
def dset(x, y, fields):
    pa, pb = ext[x]["probes"], ext[y]["probes"]
    return {k for k in pa if any(pa[k][f] != pb[k][f] for f in fields)}
L += ["", "| comparison | probes with a flag diff | probes with a block_ids diff | probes with an old_proved diff |", "|---|---|---|---|"]
for x, y in [("off_1","m04_1"),("off_2","m04_2"),("e07_1","both_1"),("e07_2","both_2"),
             ("off_1","off_2"),("m04_1","m04_2"),("e07_1","e07_2"),("both_1","both_2"),
             ("off_1","e07_1"),("off_2","e07_2")]:
    L.append(f"| {x} vs {y} | {len(dset(x,y,B))}/60 | {len(dset(x,y,['block_ids']))}/60 | {len(dset(x,y,['old_proved']))}/60 |")
s3, s4, rep = dset("off_1","e07_1",B), dset("off_2","e07_2",B), dset("e07_1","e07_2",B)
L += ["", f"E-07 vs off, flag diffs in both pairs: {len(s3&s4)} ({', '.join(sorted(s3&s4))}); of these not flipping between e07 replicates: {len(s3&s4-rep)} ({', '.join(sorted(s3&s4-rep))}).",
      f"e07_1 vs e07_2 flag flips: {len(rep)} ({', '.join(sorted(rep))})."]
open(os.path.join(HERE, "v2r8b_tables.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
