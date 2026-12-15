"""r08 Do-1: lag stats from a replay json (r08_derived) + seeded blind-relevance sample (ids/turns only, no text)."""
import json, sys, random
from collections import Counter
j = json.load(open(sys.argv[1])); d = j["r08_derived"]; rows = j["rows"]
n = len(d)
bad = [i for i, e in d.items() if e["run_ts"] is None or e["derive_turn"] is None or e["derive_turn"] < 0]
la = Counter(e["lag_admit"] for e in d.values()); ls = Counter(e["lag_shown"] for e in d.values())
shown = [e for e in d.values() if e["first_shown_turn"] is not None]
out = {"n_derived": n, "n_bad_provenance": len(bad), "lag_admit": dict(sorted((str(k), v) for k, v in la.items())),
       "lag_shown": dict(sorted((str(k), v) for k, v in ls.items())), "n_ever_shown": len(shown),
       "frac_ever_shown": round(len(shown) / n, 4) if n else None,
       "same_turn_admit": la.get(0, 0), "turns": len(rows),
       "turns_with_derived_line": sum(1 for r in rows if r["r08"]["n_derived_lines"]),
       "unmatched_derived_lines": sum(r["r08"]["n_derived_lines_unmatched"] for r in rows)}
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261214
ids = sorted(d); random.Random(seed).shuffle(ids)
out["blind_sample_seed"] = seed; out["blind_sample_ids"] = ids[:40]
print(json.dumps(out, indent=1))
if bad: print("REFUSE: derived ids without derive turn:", bad[:5]); sys.exit(3)
