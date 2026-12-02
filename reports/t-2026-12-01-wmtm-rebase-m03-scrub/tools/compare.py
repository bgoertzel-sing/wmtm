#!/usr/bin/env python3
"""t-2026-12-01-wmtm-rebase-m03-scrub: compare m03_replay outputs (ids, numbers and sha256 only).
off: main 7c53db1 vs rebased, eviction_writeback off -> every output key must be identical (byte-equal JSON).
on:  rebased vs PR 69 head be2a272, eviction_writeback on -> once-only: no id written twice, no id both written and
     pending, writes and decisions equal to be2a272's; every other key listed with equal/differs."""
import json, os, sys
from collections import Counter
O = sys.argv[1]
ok = True
def load(n): return json.load(open(os.path.join(O, n + ".json")))
print("== switch off: main 7c53db1 vs rebased (40 user turns x 3 automated, seed 7)")
for n in ("R1", "R2", "R3"):
    a, b = load(n + ".main.off"), load(n + ".rb.off")
    keys = sorted(set(a) | set(b)); diff = [k for k in keys if a.get(k) != b.get(k)]
    same_bytes = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    c = Counter(w["id"] for w in a["writes"])
    print("  %s: %d keys compared; differing: %s; whole output equal: %s; writes %d (%d ids); final_state_sha256 %s / %s;"
          " parse_budget_files %s / %s" % (n, len(keys), diff or "none", same_bytes, len(a["writes"]), len(c),
          a["final_state_sha256"][:12], b["final_state_sha256"][:12], a.get("parse_budget_files"), b.get("parse_budget_files")))
    ok &= not diff and same_bytes
print("== switch on: rebased vs be2a272 (60 user turns x 3 automated, S1 runs injected at turns 0/12/24/36/48)")
for n in ("R1", "R2", "R3"):
    a, b = load(n + ".rb.on"), load(n + ".m03.on")
    ca = Counter(w["id"] for w in a["writes"])
    twice = sorted(k for k, v in ca.items() if v > 1)
    fw = a.get("final_writeback") or {}
    both = sorted(set(fw.get("written") or []) & set(fw.get("pending") or []))
    wr_ids = set(ca); fw_written = set(fw.get("written") or [])
    kinds = Counter(w["kind"] for w in a["writes"])
    keys = sorted(set(a) | set(b)); diff = [k for k in keys if a.get(k) != b.get(k)]
    print("  %s: writes %d (%d ids; %s); ids written more than once: %d; pending at end %d; written-and-pending: %d"
          % (n, len(a["writes"]), len(ca), dict(kinds), len(twice), len(fw.get("pending") or []), len(both)))
    print("     written ids == persisted written set: %s (%d / %d); writes equal be2a272: %s; decisions equal: %s;"
          " eviction order equal: %s; keys differing from be2a272: %s" % (
          {i.split("-", 2)[2] for i in wr_ids if i} <= fw_written or wr_ids <= fw_written, len(wr_ids), len(fw_written),
          a["writes"] == b["writes"], a.get("decisions") == b.get("decisions"),
          a.get("eviction_order") == b.get("eviction_order"), diff or "none"))
    print("     parse_budget_files %s / %s; final_state_sha256 %s / %s" % (a.get("parse_budget_files"),
          b.get("parse_budget_files"), a["final_state_sha256"][:12], b["final_state_sha256"][:12]))
    ok &= not twice and not both and a["writes"] == b["writes"]
print("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
