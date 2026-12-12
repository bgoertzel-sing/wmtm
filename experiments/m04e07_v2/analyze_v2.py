"""t-2026-12-12-wmtm-m04-e07-v2: per arm/run metrics split natural / shaped, held-out cue retirements, false resolutions
under both earlier definitions (ids, booleans, counts only).
  current_right / query_right / old_proved: as analyze_seeded.py (rework 8b probes).
  FR-A (rework 6): any retirement (E-07 v2 log or supersession log) whose (retired, retiring) pair is not a designed pair.
  FR-B (order wording): any retirement of an unseeded (real journal) note.
argv: out.json run files..."""
import sys, json, collections
OUT, FS = sys.argv[1], sys.argv[2:]
SE = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
N = "/srv/hive-evidence/t-2026-12-12-wmtm-m04-e07-v2/obs"
P = json.load(open(SE + "/seeds/pair_values.json")); POP = json.load(open(SE + "/seeds/population.json"))["ids"]
CUES = json.load(open(N + "/real_cues_text.json"))
SPLIT = {r["id"]: r["split"] for r in CUES["rows"]}
INTENDED = set()
for pid, pv in P.items():
    old = {POP[pv["k"]]} if pv["set"] == "natural" else {"seed-SA%02d" % pv["k"]}
    cp = ("C%02d" if pv["set"] == "natural" else "SC%02d") % pv["k"]
    if "contradiction" in pv["kind"] and cp in P: old.add("seed-" + cp)
    for o in old: INTENDED.add((o, "seed-" + pid))
res = collections.defaultdict(lambda: collections.defaultdict(list)); fr = collections.defaultdict(list)
for f in sorted(FS):
    d = json.load(open(f)); arm = d["seed_arm"]
    for pid, p in d["probes"].items():
        res[arm][pid].append({"current_right": bool(p["ltm_new"]) and not p["ltm_old"],
                              "query_right": bool(p["block_new"]) and not p["block_old"],
                              "old_proved": p["derived_from_old_val"] > 0})
    seen = {}; 
    for r in d["rows"]:
        for src in ("correction_log", "supersession_log"):
            for c in r.get(src) or []:
                if not c.get("by_cluster") or "superseded" not in c.get("reason", ""): continue
                seen.setdefault((src, c["cluster"], c["stmt"]), c["by_cluster"])
    A = sorted([s, a, st, b] for (s, a, st), b in seen.items() if (a, b) not in INTENDED)
    B = sorted([s, a, st, b] for (s, a, st), b in seen.items() if not a.startswith("seed-"))
    H = sorted([s, a, st, b, SPLIT[b]] for (s, a, st), b in seen.items() if b in SPLIT)
    fr[arm].append({"file": f.split("/")[-1], "retirements": len(seen), "fr_A_not_designed": A, "fr_B_unseeded_retired": B,
                    "by_real_cue_cluster": H, "contradiction_actions": sum(len(r.get("contradiction_log") or []) for r in d["rows"][-1:])})
summ = {}
for arm, pp in res.items():
    s = {}
    for grp in ("natural", "shaped"):
        ids = [pid for pid in pp if P[pid]["set"] == grp]
        for m in ("current_right", "query_right", "old_proved"):
            nrun = max(len(pp[i]) for i in ids)
            s["%s.%s" % (grp, m)] = {"per_run": [sum(1 for i in ids if len(pp[i]) > r and pp[i][r][m]) for r in range(nrun)],
                                     "of": len(ids), "by_pair": {i: [x[m] for x in pp[i]] for i in sorted(ids)}}
    summ[arm] = s
json.dump({"pairs": summ, "false_resolutions": fr, "heldout_seed": CUES["seed"]}, open(OUT, "w"), indent=1)
for arm, s in sorted(summ.items()):
    print(arm, {k: v["per_run"] for k, v in s.items()})
    for x in fr[arm]: print("  ", x["file"], "ret", x["retirements"], "FR-A", len(x["fr_A_not_designed"]), "FR-B", len(x["fr_B_unseeded_retired"]), "realcue", len(x["by_real_cue_cluster"]))
