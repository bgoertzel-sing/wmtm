#!/usr/bin/env python3
"""t-2026-12-01-wmtm-writeback-once: base (9ae53b4) vs branch on the m03_replay outputs, switch off.
Usage: compare.py OUTDIR [M03_OUTDIR]  -> prints a report (ids and numbers only); exit 1 on an unexplained difference."""
import json, os, sys
from collections import Counter, defaultdict
O = sys.argv[1]; M = sys.argv[2] if len(sys.argv) > 2 else None
KEYS = ["eviction_order", "final", "end_cycle", "final_utility_records_sha256", "parse_budget_files", "pc_runs",
        "decisions", "admitted", "shown_derived", "derived_life", "flags", "turns", "auto", "seed", "start_cycle",
        "snapshot_sha256"]
ok = True
for n in ("R1", "R2", "R3"):
    a = json.load(open(os.path.join(O, n + ".base.off.json"))); b = json.load(open(os.path.join(O, n + ".br.off.json")))
    per = 1 + a["auto"]; c0 = int(a["start_cycle"] or 0)
    ca, cb = Counter(w["id"] for w in a["writes"]), Counter(w["id"] for w in b["writes"])
    same = [k for k in KEYS if a.get(k) != b.get(k)]
    other = sorted(set(a) - set(KEYS) - {"writes", "final_state_sha256", "state_has_writeback_key", "final_writeback"})
    other_diff = [k for k in other if a.get(k) != b.get(k)]
    print("== %s: start cycle %s, %d turns x %d cycles" % (n, c0, a["turns"], per))
    print("  writes   base %d of %d ids (max %d per id) | branch %d of %d ids (max %d per id)" % (
        len(a["writes"]), len(ca), max(ca.values() or [0]), len(b["writes"]), len(cb), max(cb.values() or [0])))
    first_a = {}
    for w in a["writes"]:
        first_a.setdefault(w["id"], (w["turn"], w["sha256"]))
    first_b = {}
    for w in b["writes"]:
        first_b.setdefault(w["id"], (w["turn"], w["sha256"]))
    print("  same ids written: %s; same first-write turn and MeTTa sha256 per id: %s" % (
        set(ca) == set(cb), first_a == first_b))
    # per-lifetime check: two writes of an id need an eviction of that item between them
    ev = defaultdict(list)
    for e in b["eviction_order"]:
        ev[e["id"]].append(e["tick"])
    bad = []
    turns_b = defaultdict(list)
    for w in b["writes"]:
        turns_b[w["id"]].append(w["turn"])
    multi = {k: v for k, v in turns_b.items() if len(v) > 1}
    for wid, ts in multi.items():
        iid = wid.split("-", 2)[2]
        for t1, t2 in zip(ts, ts[1:]):
            lo, hi = c0 + t1 * per, c0 + t2 * per
            if not any(lo <= tk < hi for tk in ev[iid]):
                bad.append((wid, t1, t2))
    print("  ids written more than once on the branch: %d; of those with no forgetting-log eviction in between: %d"
          " (capacity evictions on the user-turn recall path are not logged on main; lifetimes.py checks re-creation)"
          % (len(multi), len(bad)))
    print("  other outputs identical (%s): %s" % (", ".join(KEYS + other), "yes" if not same and not other_diff
                                                  else "NO: " + ",".join(same + other_diff)))
    print("  final_state_sha256 base %s branch %s; state has writeback key: base %s branch %s; branch written ids %d (all resident: %s)" % (
        a["final_state_sha256"][:12], b["final_state_sha256"][:12], a["state_has_writeback_key"],
        b["state_has_writeback_key"], len((b.get("final_writeback") or {}).get("written") or []),
        set((b.get("final_writeback") or {}).get("written") or []) <= set(b["final"])))
    if M:
        p = os.path.join(M, n + ".base.off.json")
        if os.path.exists(p):
            m = json.load(open(p))
            print("  base vs the M-03 task's base run (t-2026-11-30): writes %d vs %d, identical outputs: %s" % (
                len(a["writes"]), len(m["writes"]), all(a.get(k) == m.get(k) for k in
                                                         ["writes", "eviction_order", "final", "final_state_sha256"])))
    ok &= not same and not other_diff and set(ca) == set(cb) and first_a == first_b
print("RESULT:", "PASS: apart from the write counts and the state's writeback key, base and branch outputs are identical"
      " (repeat writes per id: see lifetimes.py)" if ok else "DIFFERENCES FOUND")
sys.exit(0 if ok else 1)
