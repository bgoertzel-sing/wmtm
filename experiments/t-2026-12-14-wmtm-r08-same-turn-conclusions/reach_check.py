#!/usr/bin/env python3
"""r08 Do-2 reachability: can a pc_shadow worker finish inside the same-turn cap?  usage: reach_check.py <shadow.jsonl> [cap_s]
Prints per-phase distributions and the share of runs whose total_s (and total_s - warm_s, i.e. kb-cache best case) fits the cap."""
import json, sys, statistics as st
p = sys.argv[1]; cap = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
rows = [json.loads(l) for l in open(p) if l.strip()]
assert rows, "no rows"
for k in ("warm_s", "prequery_s", "build_s", "total_s"):
    v = sorted(r[k] for r in rows if isinstance(r.get(k), (int, float)))
    assert v, "missing field " + k
    print(k, "n", len(v), "min", round(v[0], 1), "p50", round(st.median(v), 1), "p95", round(v[int(.95 * (len(v) - 1))], 1), "max", round(v[-1], 1))
tot = [r["total_s"] for r in rows if r.get("total_s")]
nowarm = [r["total_s"] - (r.get("warm_s") or 0) for r in rows if r.get("total_s")]
print("cap", cap, "fits(total)", sum(t <= cap for t in tot), "/", len(tot), "fits(total-warm, kb-cache best case)", sum(t <= cap for t in nowarm), "/", len(nowarm))
