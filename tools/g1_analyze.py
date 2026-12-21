"""G1 analysis over g1_replay outputs (t-2026-12-21-omega-collapse-g1-replay-falsifier). Thresholds come from the order.
row1: eta^2 of need change (after - before) by move kind, pooled over R runs; pass if >= 0.10 for >= 3/5 needs.
row2: for each kind, mean change of its primary need <= -2*SE, on the R runs pooled over agents (order step 3: G1 on R runs).
      The same numbers on all four runs are reported as secondary, not used in the verdict.
row3: items from the last 20 rounds resident at round 200 (mean over agents, last after-read with round <= 200) >= 20/60.
Usage: g1_analyze.py OUT.json R_jsonl... -- ALL_jsonl...
"""
import json, math, sys
from collections import defaultdict

NEEDS = ["novelty", "relatedness", "uptake", "closure", "coverage"]
PRIMARY = {"DevelopNeglected": "novelty", "ConnectClusters": "relatedness", "Predict": "uptake",
           "Objection": "closure", "ReviveStale": "closure", "FarRecall": "novelty"}


def deltas(paths):
    D = []
    for p in paths:
        before = {}
        for l in open(p):
            r = json.loads(l)
            k = (r["run"], r["agent"], r["turn"])
            if r["phase"] == "before":
                before[k] = r
            elif k in before and r["kind"]:
                b = before.pop(k)
                D.append({"run": r["run"], "kind": r["kind"], **{n: r["needs"][n] - b["needs"][n] for n in NEEDS}})
    return D


def eta2(D, n):
    g = defaultdict(list)
    for d in D:
        g[d["kind"]].append(d[n])
    xs = [x for v in g.values() for x in v]
    if len(xs) < 2:
        return None
    m = sum(xs) / len(xs)
    sst = sum((x - m) ** 2 for x in xs)
    ssb = sum(len(v) * (sum(v) / len(v) - m) ** 2 for v in g.values())
    return ssb / sst if sst > 0 else 0.0


def row3(paths):
    out = {}
    for p in paths:
        last = {}
        for l in open(p):
            r = json.loads(l)
            if r["phase"] == "after" and r["round"] <= 200:
                last[r["agent"]] = r
        if last:
            out[p] = {a: (r["round"], r["n_last20"], r["n_items"]) for a, r in last.items()}
    return out


def main(out, r_paths, all_paths):
    DR, DA = deltas(r_paths), deltas(all_paths)
    e = {n: eta2(DR, n) for n in NEEDS}
    r1 = sum(1 for v in e.values() if v is not None and v >= 0.10) >= 3
    r2d = _row2(DR)
    r2all = _row2(DA)
    kinds = sorted({d["kind"] for d in DA})
    r2 = all(v["pass"] for v in r2d.values() if v["pass"] is not None) and any(v["pass"] is not None for v in r2d.values())
    r3d = row3(all_paths)
    vals = [x[1] for v in r3d.values() for x in v.values() if x[0] >= 195]
    r3m = sum(vals) / len(vals) if vals else None
    r3 = r3m is not None and r3m >= 20
    res = {"row1": {"eta2": e, "pass": r1, "n_deltas_R": len(DR)},
           "row2": {"kinds_seen": kinds, "by_kind_R": r2d, "secondary_all_runs": r2all, "pass": r2},
           "row3": {"per_run": r3d, "mean_last20_at200": r3m, "pass": r3}, "overall": bool(r1 and r2 and r3)}
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps({k: (v["pass"] if isinstance(v, dict) else v) for k, v in res.items()}))


def _row2(D):
    r2d = {}
    for k, n in PRIMARY.items():
        xs = [d[n] for d in D if d["kind"] == k]
        if len(xs) >= 2:
            m = sum(xs) / len(xs); se = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs))
            r2d[k] = {"need": n, "n": len(xs), "mean": m, "se": se, "pass": m <= -2 * se and se > 0 or m < 0 and se == 0}
        else:
            r2d[k] = {"need": n, "n": len(xs), "pass": None}
    return r2d

if __name__ == "__main__":
    a = sys.argv[2:]; i = a.index("--")
    main(sys.argv[1], a[:i], a[i + 1:])
