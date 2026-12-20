"""Stage 2a stats (t-2026-12-20-selfpln-judge-40). Ids/booleans/counts only on stdout and in --out.
Judge's own figures: needed rate per case, distribution, cannot-say/refusals, rule-A notes marked needed,
pair agreement of the 5 twice-judged cases. If Ben's labels exist (labels_ben.jsonl and/or review_ben.jsonl,
last answer per pair wins, review marks converted to his implied label): Cohen's kappa and precision of judge
"needed" against BEN ONLY, 95% bootstrap over cases (1000 resamples, seed 20261219), pass = point estimates
kappa >= 0.6 AND precision >= 0.8 (bar fixed in JUDGE_DESIGN.md before any judge call)."""
import json, os, sys, random, argparse, statistics
def kappa(p):
    n = len(p)
    if n == 0: return None
    po = sum(a == b for a, b in p) / n; pa = sum(a for a, _ in p) / n; pb = sum(b for _, b in p) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)
def prec(p):
    tp = sum(1 for j, b in p if j and b); pp = sum(1 for j, _ in p if j)
    return None if pp == 0 else tp / pp
def ci(byc, f, seed=20261219, B=1000):
    ks = sorted(byc); rng = random.Random(seed); v = []
    for _ in range(B):
        s = [x for k in (rng.choice(ks) for _ in ks) for x in byc[k]]
        r = f(s)
        if r is not None: v.append(r)
    v.sort()
    return (round(v[int(0.025 * len(v))], 3), round(v[int(0.975 * len(v)) - 1], 3), len(v)) if v else None
def ben_labels(paths):
    L = {}
    for p in paths:
        if p and os.path.exists(p):
            for l in open(p):
                try: r = json.loads(l); L[(r["record_id"], r["note_id"])] = (r.get("t", ""), bool(r["needed"]))
                except Exception: pass
    return {k: v[1] for k, v in L.items()}
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--judge", required=True); ap.add_argument("--cand", required=True)
    ap.add_argument("--labels", default=""); ap.add_argument("--review", default=""); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R = [json.loads(l) for l in open(a.judge)]
    A = {r["record_id"]: set(r["rule_A_in"]) for r in map(json.loads, open(a.cand))}
    r1 = {r["record_id"]: r for r in R if r["run"] == 1}; r2 = {r["record_id"]: r for r in R if r["run"] == 2}
    ok1 = {k: r["labels_by_note"] for k, r in r1.items() if r["status"] == "ok"}
    att = [x for r in R for x in r["attempts"]]
    rates = sorted(sum(v.values()) / len(v) for v in ok1.values())
    cnt = [sum(v.values()) for v in ok1.values()]
    ra = [(k, n) for k, v in ok1.items() for n in A.get(k, ()) if n in v]
    rep = [(r2[k]["labels_by_note"][n], ok1[k][n]) for k in r2 if k in ok1 and r2[k]["status"] == "ok" for n in ok1[k]]
    S = {"jobs": len(R), "status": {s: sum(r["status"] == s for r in R) for s in sorted({r["status"] for r in R})},
         "calls": len(att), "parse_retries": sum(max(0, len(r["attempts"]) - 1) for r in R),
         "http_errors": sum(1 for x in att if x["http_error"]), "stop_reasons": {str(s): sum(x["stop_reason"] == s for x in att) for s in sorted({str(x["stop_reason"]) for x in att})},
         "refusals": sum(1 for x in att if x["stop_reason"] == "refusal"),
         "tokens_in": sum(x["usage"].get("input_tokens", 0) for x in att), "tokens_out": sum(x["usage"].get("output_tokens", 0) for x in att),
         "thinking_tokens": sum((x["usage"].get("output_tokens_details") or {}).get("thinking_tokens", 0) or 0 for x in att),
         "cost_usd": round(sum(x["cost_usd"] for x in att), 4),
         "run1_cases_ok": len(ok1), "pairs_run1": sum(len(v) for v in ok1.values()), "needed_run1": sum(cnt),
         "needed_per_case": {"min": min(cnt), "median": statistics.median(cnt), "mean": round(statistics.mean(cnt), 2), "max": max(cnt),
                             "hist": {str(c): cnt.count(c) for c in sorted(set(cnt))}, "cases_with_0": cnt.count(0)} if cnt else None,
         "needed_rate_overall": round(sum(cnt) / max(1, sum(len(v) for v in ok1.values())), 4),
         "ruleA_pairs_in_judged": len(ra), "ruleA_marked_needed": sum(ok1[k][n] for k, n in ra),
         "repeat_cases": len({k for k in r2}), "repeat_pairs": len(rep), "repeat_pair_agreement": round(sum(x == y for x, y in rep) / len(rep), 4) if rep else None,
         "repeat_kappa": round(kappa(rep), 4) if rep and kappa(rep) is not None else None}
    B = ben_labels([a.labels, a.review])
    S["ben_pairs"] = len(B); S["ben_cases"] = len({k for k, _ in B})
    if B:
        byc = {}
        for (k, n), b in B.items():
            if k in ok1 and n in ok1[k]: byc.setdefault(k, []).append((ok1[k][n], b))
        P = [x for v in byc.values() for x in v]; kp, pr = kappa(P), prec(P)
        S["agreement"] = {"pairs": len(P), "cases": len(byc), "ben_needed": sum(b for _, b in P), "judge_needed": sum(j for j, _ in P),
                          "kappa": None if kp is None else round(kp, 4), "kappa_ci95": ci(byc, kappa),
                          "precision": None if pr is None else round(pr, 4), "precision_ci95": ci(byc, prec),
                          "pass": (kp is not None and pr is not None and kp >= 0.6 and pr >= 0.8),
                          "reliable": len(byc) >= 20 and sum(j for j, _ in P) >= 20}
    json.dump(S, open(a.out, "w"), indent=1, sort_keys=True); print(json.dumps(S, sort_keys=True))
