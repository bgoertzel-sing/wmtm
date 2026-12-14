#!/usr/bin/env python3
# g01c: engine-level recall on the hand-read open items (old 15 from g01b recall_read_sample.json, new 8 from
# recall_read_new.json). An open item at turn k counts as found when a proposal logged at run index k (fix arm)
# lists that note id in its items. Ids and counts only, no note text.
import json, sys, collections, os
E = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else "r1"
OLD = "/home/openclaw/research-agent/projects/omegaclaw/g01c/wt/experiments/t-2026-12-13-wmtm-g01b-goal-engine-feed/recall_read_sample.json"
NEW = os.path.join(E, "recall_read_new.json")
def jl(p): return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []
R = jl(f"{E}/goallogs/{tag}_fix/runs.jsonl"); P = jl(f"{E}/goallogs/{tag}_fix/proposals.jsonl")
order = {r["run_id"]: i for i, r in enumerate(R)}
items_at = collections.defaultdict(set)
for p in P: items_at[order.get(p.get("run_id"), -1)] |= set(p.get("items") or ())
ever = set().union(*items_at.values()) if items_at else set()
out = {"tag": tag, "runs": len(R), "proposals": len(P), "sets": {}}
for name, f in (("old", OLD), ("new", NEW)):
    rows = [r for r in json.load(open(f))["rows"] if r["open_item"]]
    res = [{"turn": r["turn"], "id": r["id"], "code": r["code"], "at_turn": r["id"] in items_at.get(r["turn"], set()),
            "ever": r["id"] in ever} for r in rows]
    out["sets"][name] = {"open": len(res), "found_at_turn": sum(x["at_turn"] for x in res),
                         "found_ever": sum(x["ever"] for x in res), "rows": res}
tot = sum(v["open"] for v in out["sets"].values())
out["recall_at_turn"] = round(sum(v["found_at_turn"] for v in out["sets"].values()) / tot, 4) if tot else None
out["recall_ever"] = round(sum(v["found_ever"] for v in out["sets"].values()) / tot, 4) if tot else None
json.dump(out, open(f"{E}/recall_engine_{tag}.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "sets"}), {k: (v["open"], v["found_at_turn"], v["found_ever"]) for k, v in out["sets"].items()})
