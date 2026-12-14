#!/usr/bin/env python3
# g01c: per-run audit from the copied goalchainer logs (ids and counts only, no note text).
# coverage (rows / runs per arm), statuses, canary, proposals per turn, distinct ids, dup rate,
# items that are runtime-appended notes (id date = replay wall-clock day), parser_queries sum, r1 vs r2 per-turn id sets.
import json, sys, collections, os
E = sys.argv[1] if len(sys.argv) > 1 else "."
N = 135
def jl(p): return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []
out = {"n_turns_expected": N, "runs": {}}
per_turn = {}
for tag in ("r1", "r2", "r3"):
    for arm in (("fix",) if tag == "r3" else ("off", "fix")):
        f = "%s/%s_%s.json" % (E, tag, arm)
        if not os.path.exists(f): out["runs"]["%s_%s" % (tag, arm)] = {"missing": True}; continue
        rows = json.load(open(f))["rows"]
        R = jl("%s/goallogs/%s_%s/runs.jsonl" % (E, tag, arm)); P = jl("%s/goallogs/%s_%s/proposals.jsonl" % (E, tag, arm))
        order = {r["run_id"]: i for i, r in enumerate(R)}
        byturn = collections.defaultdict(list)
        for p in P: byturn[order.get(p.get("run_id"), -1)].append(p["id"])
        ids = [p["id"] for p in P]
        rt = sorted({i for p in P for i in p.get("items") or () if "20261214T" in i})
        out["runs"]["%s_%s" % (tag, arm)] = {
            "rows": len(rows), "rows_ok": len(rows) == N, "runs": len(R),
            "status": dict(collections.Counter(r.get("status") for r in R)),
            "canary_ok": sum(1 for r in R if (r.get("canary") or {}).get("ok")),
            "proposals": len(P), "turns_with_proposal": len([k for k in byturn if k >= 0]),
            "distinct_ids": len(set(ids)), "dup_rate": round(1 - len(set(ids)) / len(ids), 4) if ids else None,
            "actions": dict(collections.Counter("%s/%s" % (p.get("action"), p.get("who")) for p in P)),
            "distinct_items": len({i for p in P for i in p.get("items") or ()}),
            "runtime_appended_items": rt,
            "parser_queries_sum": sum(len(r.get("parser_queries") or []) if isinstance(r.get("parser_queries"), list) else int(r.get("parser_queries") or 0) for r in R),
            "already_proposed_dropped": sum(int(r.get("already_proposed") or 0) for r in R),
            "sum_n_prop": sum(((r.get("goal") or {}).get("n_prop") or 0) for r in rows),
            "proposal_ids": sorted(set(ids))}
        _s = out["runs"]["%s_%s" % (tag, arm)]["sum_n_prop"]
        # dup rate on g01b's basis: proposals shown in latest.json summed over turns vs distinct logged ids
        out["runs"]["%s_%s" % (tag, arm)]["dup_rate_g01b_basis"] = round(1 - len(set(ids)) / _s, 4) if _s else None
        per_turn["%s_%s" % (tag, arm)] = {k: sorted(v) for k, v in byturn.items()}
a, b = per_turn.get("r1_fix"), per_turn.get("r2_fix")
if a and b:
    ks = sorted(set(a) | set(b))
    out["r1_vs_r2_fix"] = {"turns": len(ks), "same_id_set": sum(1 for k in ks if a.get(k) == b.get(k)),
                           "same_count": sum(1 for k in ks if len(a.get(k, [])) == len(b.get(k, []))),
                           "ids_r1_only": sorted(set(sum(a.values(), [])) - set(sum(b.values(), []))),
                           "ids_r2_only": sorted(set(sum(b.values(), [])) - set(sum(a.values(), [])))}
json.dump(out, open(E + "/analysis_g01c.json", "w"), indent=1)
print(json.dumps({k: {x: y for x, y in v.items() if x != "proposal_ids"} for k, v in out["runs"].items()}))
print(json.dumps(out.get("r1_vs_r2_fix", {}))[:400])
