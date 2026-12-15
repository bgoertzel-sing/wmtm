"""r08 rework 2 (review 2 #1): shown timing kept separate from admission. ids/numbers only, no text.
shown on-time = first_shown_turn == derive_turn (same turn); late = shown on a later turn; never = not shown in top15.
usage: shown_stats.py name=path.json ..."""
import json, sys
from collections import Counter
out = {}
for a in sys.argv[1:]:
    name, p = a.split("=", 1); d = json.load(open(p))["r08_derived"]; n = len(d)
    if n == 0:
        out[name] = {"n_derived": 0}; continue
    bad = [i for i, e in d.items() if e["derive_turn"] is None]
    if bad: print("REFUSE", name, "derived without derive_turn:", len(bad)); sys.exit(3)
    on = sum(1 for e in d.values() if e["lag_shown"] == 0)
    late = sum(1 for e in d.values() if e["lag_shown"] is not None and e["lag_shown"] > 0)
    never = sum(1 for e in d.values() if e["lag_shown"] is None)
    assert on + late + never == n, (name, on, late, never, n)
    la = Counter(e["lag_admit"] for e in d.values())
    out[name] = {"n_derived": n,
                 "admission": {"same_turn": la.get(0, 0), "later": sum(v for k, v in la.items() if k and k > 0), "never": la.get(None, 0)},
                 "shown_top15": {"on_time": on, "late": late, "never": never},
                 "frac_shown_on_time": round(on / n, 4), "lag_shown_hist": dict(sorted((str(k), v) for k, v in Counter(e["lag_shown"] for e in d.values()).items()))}
print(json.dumps(out, indent=1))
