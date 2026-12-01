#!/usr/bin/env python3
"""Per-lifetime check (t-2026-12-01-wmtm-writeback-once): for every id the branch writes more than once, a new item
with that id must have been created in the store (a new lifetime) between the two writes.  Reads the diagnostic run
(tool/m03_replay_lifetimes.py: m03_replay.py + a record of every new item id admitted to a store, per turn) and checks
it wrote exactly what the plain branch run wrote.  Usage: lifetimes.py LIFETIMES_DIR OUT_DIR"""
import json, os, sys
from collections import defaultdict
L, O = sys.argv[1], sys.argv[2]
ok = True
for n in ("R1", "R2", "R3"):
    d = json.load(open(os.path.join(L, n + ".br.off.json")))
    b = json.load(open(os.path.join(O, n + ".br.off.json")))
    same = d["writes"] == b["writes"] and d["eviction_order"] == b["eviction_order"] and d["final"] == b["final"]
    created = defaultdict(list)
    for c in d["created"]:
        created[c["id"]].append(c["turn"])
    turns = defaultdict(list)
    for w in d["writes"]:
        turns[w["id"]].append(w["turn"])
    rows = []
    for wid, ts in sorted(turns.items()):
        if len(ts) < 2:
            continue
        iid = wid.split("-", 2)[2]
        for t1, t2 in zip(ts, ts[1:]):
            new = [t for t in created[iid] if t1 < t <= t2]
            ev = [e["tick"] for e in d["eviction_order"] if e["id"] == iid]
            rows.append((wid, t1, t2, new, len(ev)))
            ok &= bool(new)
    same_turn = sum(1 for ts in turns.values() for t1, t2 in zip(ts, ts[1:]) if t1 == t2)
    ok &= same and same_turn == 0
    print("== %s: diagnostic run identical to the plain branch run: %s; ids written twice: %d; same-turn repeats: %d"
          % (n, same, len(rows), same_turn))
    for wid, t1, t2, new, nev in rows:
        print("  %s written at turns %d and %d; re-created (new lifetime) at turn(s) %s; recorded evictions of it: %d"
              % (wid, t1, t2, new or "NONE", nev))
print("RESULT:", "PASS: every repeat write is a new item lifetime" if ok else "FAIL")
sys.exit(0 if ok else 1)
