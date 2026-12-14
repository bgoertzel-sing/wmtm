#!/usr/bin/env python3
# g01b rev2 (review 2 F4/F6): id-only proposal summary for a run tag + run-to-run compare r3 vs r4. No note text.
# usage: run2run.py <evidence_dir> <feed_goalchainer_dir> <fsug_goalchainer_dir> <tag> [<prev_tag>]
import json, sys, collections, statistics as st
E, GF, GS, tag = sys.argv[1:5]; prev = sys.argv[5] if len(sys.argv) > 5 else None
def summ(a, G):
    P = [json.loads(x) for x in open(G + "/proposals.jsonl") if x.strip()]
    L = [json.loads(x) for x in open(G + "/runs.jsonl") if x.strip()]
    rows = json.load(open(f"{E}/{tag}_{a}.json"))["rows"]
    g = [r.get("goal") or {} for r in rows]; n = sum(x.get("n_prop") or 0 for x in g)
    ls = [x.get("last_s") for x in g if isinstance(x.get("last_s"), (int, float))]
    if len(rows) != 135: print("REFUSE: %s_%s has %d rows, want 135" % (tag, a, len(rows))); sys.exit(5)
    return {"n_rows": len(rows), "n_runs": len(L), "n_prop_total": n, "turns_with_prop": sum(1 for x in g if x.get("n_prop")),
            "blocks": sum(1 for x in g if x.get("block")), "items": sorted({i for p in P for i in p.get("items") or []}),
            "distinct_proposals": [{"proposal_id": p.get("id"), "items": p.get("items"), "action": p.get("action"), "who": p.get("who")} for p in P],
            "duplicate_proposals": n - len(P), "duplicate_rate": round((n - len(P)) / n, 3) if n else None,
            "parser_queries": dict(collections.Counter(x.get("parser_queries") for x in L)),
            "decisions_per_run": dict(collections.Counter(json.dumps((x.get("v2") or {}).get("decisions"), sort_keys=True) for x in L).most_common()),
            "n_prop_per_turn": [x.get("n_prop") or 0 for x in g],
            "last_s": {"n": len(ls), "mean": round(st.mean(ls), 2), "median": round(st.median(ls), 2), "min": round(min(ls), 2), "max": round(max(ls), 2)}}
out = {"tag": tag, "arms": {"feed": summ("feed", GF), "fsug": summ("fsug", GS)}}
f, s = out["arms"]["feed"], out["arms"]["fsug"]
out["feed_vs_fsug_same_n_prop_turns"] = sum(a == b for a, b in zip(f["n_prop_per_turn"], s["n_prop_per_turn"]))
if prev:
    P = json.load(open(f"{E}/proposals_{prev}_summary.json"))["arms"]
    cmp = {}
    for a in ("feed", "fsug"):
        p = P[a]; c = out["arms"][a]
        pit = sorted({i for d in p["distinct_proposals"] for i in d["items"]})
        pr = json.load(open(f"{E}/{prev}_{a}.json"))["rows"]
        pn = [(r.get("goal") or {}).get("n_prop") or 0 for r in pr]
        cmp[a] = {"n_prop": [p["n_prop_total"], c["n_prop_total"]], "turns_with_prop": [p["turns_with_prop"], c["turns_with_prop"]],
                  "blocks": [p["blocks"], c["blocks"]], "same_items": pit == c["items"], "n_items": [len(pit), len(c["items"])],
                  "same_n_prop_per_turn": sum(x == y for x, y in zip(pn, c["n_prop_per_turn"])),
                  "dup_rate": [p.get("duplicate_rate"), c["duplicate_rate"]],
                  "last_s_mean": [p["last_s"]["mean"], c["last_s"]["mean"]], "last_s_max": [p["last_s"]["max"], c["last_s"]["max"]]}
    out["run_to_run_" + prev + "_vs_" + tag] = cmp
for a in ("feed", "fsug"): out["arms"][a].pop("n_prop_per_turn")
json.dump(out, open(f"{E}/proposals_{tag}_summary.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "arms"}))
