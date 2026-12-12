"""Compare v2r8 (r8a script, suspect empty recall) vs v2r8b (synced, REFUSE on empty recall).
argv: old_summary.json new_summary.json out.json. Ids/booleans/counts only."""
import sys, json
A, B, OUT = sys.argv[1:4]
a, b = json.load(open(A))["pairs"], json.load(open(B))["pairs"]
out = {}
for arm in sorted(set(a) | set(b)):
    out[arm] = {}
    for m in ("current_right", "query_right", "query_old_shown", "old_proved"):
        ra = a.get(arm, {}).get(m, {}); rb = b.get(arm, {}).get(m, {})
        flips = [pid for pid in sorted(set(ra.get("by_pair", {})) | set(rb.get("by_pair", {})))
                 if ra.get("by_pair", {}).get(pid) != rb.get("by_pair", {}).get(pid)]
        out[arm][m] = {"v2r8": ra.get("range"), "v2r8b": rb.get("range"), "pairs_changed": flips}
    print(arm, {m: (out[arm][m]["v2r8"], out[arm][m]["v2r8b"], len(out[arm][m]["pairs_changed"])) for m in out[arm]})
json.dump(out, open(OUT, "w"), indent=1)
