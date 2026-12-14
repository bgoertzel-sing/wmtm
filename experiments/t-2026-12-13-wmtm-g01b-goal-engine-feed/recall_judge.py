#!/usr/bin/env python3
# g01b (from g01 rev3): recall by the order's method on the seeded 30-turn sample, by id, counts+ids only (no note text).
# Per sampled turn k (turn note id T): open-item universe = journal notes with id-time <= T whose sentences carry a
# need marker (needs.marker) -- marker_any -- and the stricter subset where needs.candidates_of also yields an item
# (marker_cand, the engine's own admission test). in_ctx = those in the turn's recalled ctx (off arm, identical across arms).
# proposed = engine proposals at that turn per arm. recall = proposed-and-matching / open; precision = matching / proposed.
import json, sys, re
sys.path.insert(0, "/home/openclaw/research-agent/projects/omegaclaw/g01b/wt")
from wmtm.goals import needs
from wmtm.recall_bridge import parse_journal
E = "/srv/hive-evidence/t-2026-12-13-wmtm-g01-goal-engine-ab"
tag = sys.argv[1] if len(sys.argv) > 1 else "r1"; src = sys.argv[2] if len(sys.argv) > 2 else "/srv/hive-evidence/t-2026-12-13-wmtm-g01b-goal-engine-feed"
J = E + "/rev2/inputs/m04s_j_all.metta"
TURNS = json.load(open(J + ".turns.json"))["turns"]
S = json.load(open(E + "/rev2/judge_sample.json"))["sample"]
cl = parse_journal(open(J, errors="ignore").read().split("\n"))
ts = lambda i: (re.search(r"(\d{8}T\d{6})", i) or [None, ""])[1] if isinstance(i, str) else ""
many, mcand = [], []
for c in cl:
    ss = [s for s in needs.sentences(c.text or "") if needs.marker(s)]
    if not ss: continue
    many.append(c.id)
    if any(any(x for x, _ in needs.candidates_of(s)) for s in ss): mcand.append(c.id)
off = {r["k"]: r for r in json.load(open("%s/%s_off.json" % (src, tag)))["rows"]}
arms = {}
for a in ("feed", "fsug"):
    try: arms[a] = {r["k"]: r for r in json.load(open("%s/%s_%s.json" % (src, tag, a)))["rows"]}
    except FileNotFoundError: arms[a] = {}
out = {"tag": tag, "src": src, "n_marker_any": len(many), "n_marker_cand": len(mcand),
       "marker_cand_ids": mcand, "turns": []}
tot = {"open_any": 0, "open_cand": 0, "in_ctx_any": 0, "in_ctx_cand": 0, "proposed": {a: 0 for a in arms}}
for k in S:
    T = ts(TURNS[k]); oa = [i for i in many if ts(i) and ts(i) <= T]; oc = [i for i in mcand if ts(i) and ts(i) <= T]
    ctx = set((off.get(k) or {}).get("ctx") or [])
    row = {"k": k, "turn_id": TURNS[k], "open_any": len(oa), "open_cand": len(oc),
           "in_ctx_any": sorted(ctx & set(oa)), "in_ctx_cand": sorted(ctx & set(oc)),
           "proposed": {a: ((arms[a].get(k) or {}).get("goal") or {}).get("n_prop") for a in arms}}
    out["turns"].append(row)
    tot["open_any"] += len(oa); tot["open_cand"] += len(oc)
    tot["in_ctx_any"] += len(row["in_ctx_any"]); tot["in_ctx_cand"] += len(row["in_ctx_cand"])
    for a in arms: tot["proposed"][a] += row["proposed"][a] or 0
out["totals"] = tot
out["recall"] = {a: (0.0 if tot["open_cand"] else None) if tot["proposed"][a] == 0 else "see per-turn" for a in arms}
out["precision"] = {a: ("undefined (0/0)" if tot["proposed"][a] == 0 else "see per-turn") for a in arms}
json.dump(out, open("%s/recall_%s.json" % (src, tag), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("n_marker_any", "n_marker_cand", "totals", "recall", "precision")}))
