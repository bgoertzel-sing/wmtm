#!/usr/bin/env python3
"""Structural check: improvised entries per C run vs unique signatures used here (ids not found / duplicates)."""
import json, collections
EV = "/srv/hive-evidence/t-2026-12-04-wmtm-manhin-ea005032"
for run in ("r1", "r2", "r3"):
    last = {}
    for l in open(f"{EV}/runs/C/{run}/parsed.jsonl"):
        r = json.loads(l); last[(r["doc"], int(r["sent"]))] = r
    tot = miss = dup = 0
    for k, r in last.items():
        rep = r.get("reply") or {}; ids = {i.get("id") for i in (rep.get("response") or {}).get("instances") or [] if isinstance(i, dict)}
        im = [x.get("id") for x in rep.get("improvised") or [] if isinstance(x, dict)]
        tot += len(im); miss += sum(1 for x in im if x not in ids); dup += len(im) - len(set(im))
    print(run, "improvised entries", tot, "id not among instances", miss, "repeated id in a sentence", dup)
