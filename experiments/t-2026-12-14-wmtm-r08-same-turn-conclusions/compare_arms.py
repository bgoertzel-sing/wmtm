"""r08: compare replay arms (ids/numbers only, no text). usage: compare_arms.py name=path.json ..."""
import json, sys, statistics as st
from collections import Counter
out = {}
for a in sys.argv[1:]:
    name, p = a.split("=", 1); j = json.load(open(p)); d = j["r08_derived"]; rows = j["rows"]
    n = len(d); la = Counter(e["lag_admit"] for e in d.values())
    shown = sum(1 for e in d.values() if e["first_shown_turn"] is not None)
    ts = [r["t_s"] for r in rows if r.get("t_s") is not None]
    out[name] = {"turns": len(rows), "n_derived": n, "same_turn_admit": la.get(0, 0),
                 "frac_same_turn": round(la.get(0, 0) / n, 4) if n else None,
                 "n_ever_shown_top15": shown, "frac_ever_shown": round(shown / n, 4) if n else None,
                 "turns_with_derived_line": sum(1 for r in rows if r["r08"]["n_derived_lines"]),
                 "t_s_median": round(st.median(ts), 2) if ts else None,
                 "t_s_p95": round(sorted(ts)[int(0.95 * (len(ts) - 1))], 2) if ts else None,
                 "t_s_total_min": round(sum(ts) / 60, 1)}
print(json.dumps(out, indent=1))
