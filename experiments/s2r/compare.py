"""Compare S2 reasoner replay arms: argv = arm json files. Output numbers only."""
import sys, json
for f in sys.argv[1:]:
    d = json.load(open(f)); R = d["rows"]
    adm = [((r["reasoner_info"] or {}).get("admitted") or 0) for r in R]
    skip = {}
    for r in R:
        s = (r["reasoner_info"] or {}).get("skipped")
        if s: skip[s] = skip.get(s, 0) + 1
    last = R[-1] if R else {}
    print("==", d["arm"], "turns", len(R), "worker_runs", d.get("worker_runs"), "turns_with_admits", d.get("turns_with_admits"))
    print("  admitted_total", sum(adm), "skipped", skip)
    print("  n_derived_active first/mid/last", [R[i]["n_derived_active"] for i in (0, len(R)//2, -1)] if R else None)
    print("  n first/last", R[0]["n"] if R else None, last.get("n"))
    print("  evicted_cum", last.get("evicted_cum"))
    print("  contradiction_n", last.get("contradiction_n"), "corrections_last", last.get("corrections"))
    print("  sti last", last.get("sti"), "lti last", last.get("lti"))
    print("  t_s mean %.2f" % (sum(r["t_s"] for r in R) / max(1, len(R))), "journal_new", d.get("journal_new"))
