"""t-2026-12-10-wmtm-m04-e07-seeded: per-arm, per-pair table from replay_seeded outputs (ids/booleans/counts only).
argv: out.json run files...  Pair metrics (from what a query returns, not the store's own flags):
  current_right = recall store (LTM, after E-07) holds the new value and not the old one (scoped to pair clusters)
  query_right   = the probe's context block shows the new value and not the old one
  old_proved    = a derived (reasoner) item still carries the old value
False resolutions = every E-07 supersession whose (retired, retiring) cluster pair is not a designed pair (old_ids -> own new seed),
  and every M-04 contradiction action (none is designed on these items)."""
import sys, json, collections
OUT, FS = sys.argv[1], sys.argv[2:]
res = collections.defaultdict(lambda: collections.defaultdict(list))
false_res = collections.defaultdict(list)
SE = "/srv/hive-evidence/t-2026-12-10-wmtm-m04-e07-seeded"
_P = json.load(open(SE + "/seeds/pair_values.json")); _POP = json.load(open(SE + "/seeds/population.json"))["ids"]
INTENDED = set()   # (retired cluster, retiring cluster) pairs the design expects; mirrors replay_seeded_v2.py old_ids/new_ids
for _pid, _pv in _P.items():
    _old = {_POP[_pv["k"]]} if _pv["set"] == "natural" else {"seed-SA%02d" % _pv["k"]}
    _cp = ("C%02d" if _pv["set"] == "natural" else "SC%02d") % _pv["k"]
    if "contradiction" in _pv["kind"] and _cp in _P: _old.add("seed-" + _cp)
    for _o in _old: INTENDED.add((_o, "seed-" + _pid))
for f in FS:
    d = json.load(open(f)); arm = d["seed_arm"]
    for pid, p in d["probes"].items():
        # v2 probes: current = the recall store (LTM after E-07) holds the new statement and no longer the old one
        res[arm][pid].append({"current_right": bool(p["ltm_new"]) and not p["ltm_old"],
                              "query_right": bool(p["block_new"]) and not p["block_old"],
                              "query_old_shown": bool(p["block_old"]),
                              "old_proved": p["derived_from_old_val"] > 0})
    fr = {"e07": [], "m04": []}
    seen = set()
    for r in d["rows"]:
        for c in r.get("correction_log") or []:
            key = (c["cluster"], c["stmt"])
            if key in seen: continue
            seen.add(key)
            # rework 6 (review 5 #3): a retirement is intended ONLY if the retired cluster is one of the pair's own
            # old ids and the retiring cluster is that pair's own new seed; everything else (real note retired by
            # a seed, seed retired by another pair's seed, real-by-real) is a false resolution.
            if (c["cluster"], c["by_cluster"]) not in INTENDED:
                fr["e07"].append(key)
        for c in r.get("contradiction_log") or []:
            fr["m04"].append([c["cycle"], c["action"], c["id"], c["content_hash"]])
    false_res[arm].append({"file": f, "e07_unseeded": fr["e07"], "m04_actions": fr["m04"]})
summ = {}
for arm, pp in res.items():
    s = {}
    for m in ("current_right", "query_right", "query_old_shown", "old_proved"):
        per_run = [sum(1 for pid in pp if len(pp[pid]) > i and pp[pid][i][m]) for i in range(max(len(v) for v in pp.values()))]
        s[m] = {"per_run": per_run, "range": [min(per_run), max(per_run)],
                "by_pair": {pid: [x[m] for x in v] for pid, v in sorted(pp.items())}}
    summ[arm] = s
json.dump({"pairs": summ, "false_resolutions": false_res}, open(OUT, "w"), indent=1)
for arm, s in summ.items(): print(arm, {m: s[m]["range"] for m in s})
