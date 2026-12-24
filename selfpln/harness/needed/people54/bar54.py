"""A5: how wide the 95% intervals on kappa and on precision of "needed" will be at 54 cases x 25 notes.
Simulation only (no data, no judge): case-level needed rate ~ Beta with mean p and ICC 0.3; a judge whose
labels agree with Ben at kappa ~0.6 and precision ~0.8; 95% CI by case-cluster bootstrap. Seed fixed."""
import json, random, statistics as st
R = random.Random(20261223); CASES, N, ICC, SIMS, BOOT = 54, 25, 0.3, 40, 200
def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; pa = sum(a) / n; pb = sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb); return (po - pe) / (1 - pe) if pe < 1 else float("nan")
def prec(a, b):
    tp = sum(1 for x, y in zip(a, b) if x and y); pp = sum(b); return tp / pp if pp else float("nan")
def one(p):
    s = (1 - ICC) / ICC; al, be = p * s, (1 - p) * s; cases = []
    for _ in range(CASES):
        q = R.betavariate(al, be); ben = [R.random() < q for _ in range(N)]
        # judge: says yes on 80% of Ben-yes and on a false-positive rate that gives precision ~0.8
        fpr = 0.2 * 0.8 * p / (0.8 * (1 - p)); jud = [(R.random() < 0.8) if x else (R.random() < fpr) for x in ben]
        cases.append((ben, jud))
    ks, ps = [], []
    for _ in range(BOOT):
        smp = [cases[R.randrange(CASES)] for _ in range(CASES)]
        a = [x for c in smp for x in c[0]]; b = [x for c in smp for x in c[1]]
        ks.append(kappa(a, b)); ps.append(prec(a, b))
    w = lambda v: (lambda v: v[int(.975 * len(v)) - 1] - v[int(.025 * len(v))])(sorted(x for x in v if x == x))
    return w(ks), w(ps)
out = {}
for p in (0.05, 0.10, 0.20):
    r = [one(p) for _ in range(SIMS)]
    out[str(p)] = {"kappa_ci95_width_median": round(st.median(x[0] for x in r), 3),
                   "precision_ci95_width_median": round(st.median(x[1] for x in r), 3)}
out["setup"] = {"cases": CASES, "notes": N, "icc": ICC, "sims": SIMS, "boot": BOOT, "judge_recall": 0.8, "judge_precision_target": 0.8}
json.dump(out, open("results/needed/people54/bar54.json", "w"), indent=1); print(json.dumps(out))
