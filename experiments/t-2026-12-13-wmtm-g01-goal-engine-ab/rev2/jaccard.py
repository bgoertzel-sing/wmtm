#!/usr/bin/env python3
# rev2: top-10 Jaccard of ctx vs off arm, per turn; usage: jaccard.py <run_tag> [<run_tag>...]
import json, sys, statistics as st
def load(p):
    d = json.load(open(p)); return {r["k"]: r for r in d["rows"]}, d
out = {}
for tag in sys.argv[1:]:
    off, _ = load(f"{tag}_off.json")
    for arm in ("eng", "sug"):
        a, d = load(f"{tag}_{arm}.json")
        ks = sorted(set(off) & set(a)); js = []; nblock = 0; nprop = 0
        for k in ks:
            x = set((off[k]["ctx"] or [])[:10]); y = set((a[k]["ctx"] or [])[:10])
            js.append(len(x & y) / len(x | y) if (x | y) else 1.0)
            g = a[k].get("goal") or {}; nblock += bool(g.get("block")); nprop += (g.get("n_prop") or 0)
        out[f"{tag}_{arm}"] = {"turns": len(ks), "off_turns": len(off), "arm_turns": len(a),
            "jaccard_mean": round(st.mean(js), 4) if js else None, "jaccard_min": round(min(js), 4) if js else None,
            "turns_j_lt1": sum(j < 1 for j in js), "turns_with_block": nblock, "proposals": nprop}
print(json.dumps(out, indent=1))
