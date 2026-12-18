"""
selfpln_sim.py - how the truth functions of the self-epistemic PLN rules behave on simulated self-modifying agents.
Source of the simulation numbers in "Self-Epistemic PLN via Probabilistic Distinction Calculus", except those for long
chains of inference, which come from selfpln_chains.py.  Needs numpy and scipy. Runs in about a minute.

A truth value (stv s c) is scored as the law it stands for: Beta with mean m = c s + (1-c)/2 and
total count w + 1, w = c/(1-c).  "holds" = how often its 90% interval contains the true rate.
"""
import itertools
import numpy as np
from scipy.stats import beta

rng = np.random.default_rng(20261216)
U0 = 1 / np.sqrt(2.0)                                   # spread of ignorance
spread = lambda w: 1 / np.sqrt(w + 2.0)                 # = sqrt((1-c)/(2-c))
weight = lambda u: np.maximum(1 / u**2 - 2.0, 0.0)
link = lambda w, a: weight(a * spread(w) + (1 - a) * U0)        # a: verified agreement, strength times confidence
verified = lambda changed, probes: (probes - changed) / (probes + 1.0)


def law(f, w):                                          # mean and standard deviation of the law (f, w) stands for
    m = (w * f + .5) / (w + 1); return m, spread(w) * np.sqrt(m * (1 - m))


def unlaw(m, v):                                        # and back, from mean and variance
    m = np.clip(m, 1e-6, 1 - 1e-6); w = weight(np.sqrt(v / (m * (1 - m)))); y = np.ones_like(m * v)
    for _ in range(24): y = np.minimum(1, np.sqrt(4 * v * (1 + y) / (2 - y)))        # 1-c at which strength 0 or 1 has variance v
    far = 1 / (w + 1) > 2 * np.minimum(m, 1 - m); f = np.clip(((w + 1) * m - .5) / np.maximum(w, 1e-9), 0, 1)
    return np.where(far, np.where(m < .5, 0., 1.), f), np.where(far, np.maximum(1 / np.maximum(y, 1e-9) - 1, 0), w)


def cases(Q, T1, T2):                                   # reasoning by cases; arguments and result are pairs (f, w)
    (q, dq), (m1, d1), (m2, d2) = law(*Q), law(*T1), law(*T2)
    return unlaw(q * m1 + (1 - q) * m2, (q * d1 + (1 - q) * d2)**2 + dq**2 * ((m1 - m2)**2 + (d1 - d2)**2))


def by_report(H, P, T1, T0):                            # from a report, by its skill
    (h, dh), (p, dp), (m1, d1), (m0, d0) = law(*H), law(*P), law(*T1), law(*T0); r = (h - p) / (1 - p); g = m1 - m0
    return unlaw(m0 + r * g, (abs(r) * d1 + (1 - r) * d0)**2 + (g * dh / (1 - p))**2 + (g * (1 - h) * dp / (1 - p)**2)**2)


def score(f, w, p):
    m = (w * f + .5) / (w + 1); N = w + 1
    lo, hi = beta.ppf(.05, m * N, (1 - m) * N), beta.ppf(.95, m * N, (1 - m) * N)
    return ((p >= lo) & (p <= hi)).mean(), (hi - lo).mean(), abs(m - p).mean()


def show(title, rows):
    print("\n" + title)
    for name, (h, wd, e) in rows:
        print(f"   {name:34s} holds {h:.2f}   width {wd:.2f}   mean error {e:.3f}")


# 1. ---------------------------------------------------------------- belief about oneself right after a rewrite
def rewrite(E, near, target, R=1200, T=12, M=1000, probes=200):
    p0 = rng.uniform(.1, .95, R); ok = rng.random((R, M)) < p0[:, None]
    kA = nA = kL = nL = np.zeros(R); A, L, Z = [], [], []
    for t in range(T):
        v = np.take_along_axis(ok, rng.integers(0, M, (R, E)), 1).sum(1)
        kA, nA, kL, nL = kA + v, nA + E, kL + v, nL + E
        d = np.where(rng.random(R) < .8, rng.uniform(0, .12, R), rng.uniform(.3, .9, R))     # mostly small, sometimes large
        w = np.where(ok, .4, 1.6) if target else np.ones((R, M))                             # rewrites may aim at failures
        ch = rng.random((R, M)) < np.clip(d[:, None] * w / w.mean(1)[:, None], 0, 1)
        q = np.clip(ok.mean(1) + rng.normal(0, .15, R), .02, .98) if near else rng.uniform(0, 1, R)
        ok = np.where(ch, rng.random((R, M)) < q[:, None], ok)
        seen = np.take_along_axis(ch, rng.integers(0, M, (R, probes)), 1).sum(1)
        f = kL / nL; nL = link(nL, verified(seen, probes)); kL = f * nL; p = ok.mean(1)
        A.append(score(kA / nA, nA, p)); L.append(score(f, nL, p)); Z.append(score(f * 0 + .5, nL * 0, p))
    return [np.mean(x, 0) for x in (A, L, Z)]


print("1. Right after a rewrite, before new tests (tests per version, skill of new outputs, rewrites aimed at failures)")
print("                                   ordinary revision        self-link rule          forget everything")
H = []
for E, near, target in itertools.product((3, 12, 60), (False, True), (False, True)):
    a, l, z = rewrite(E, near, target); H.append((a[0], l[0], a[2], l[2], z[2]))
    print(f"   E={E:2d} {'near old' if near else 'any     '} {'aimed' if target else 'random'}       holds {a[0]:.2f} error {a[2]:.3f}   "
          f"holds {l[0]:.2f} error {l[2]:.3f}   holds {z[0]:.2f} error {z[2]:.3f}")
H = np.array(H)
print(f"   range over the 12 settings: revision holds {H[:,0].min():.2f}-{H[:,0].max():.2f}, self-link holds {H[:,1].min():.2f}-{H[:,1].max():.2f}"
      f"; mean error {H[:,2].mean():.3f} / {H[:,3].mean():.3f} / {H[:,4].mean():.3f}")


# 2. ---------------------------------------------------------------- pool first, cross once
def siblings(n=20000, M=800, S=8, E=15, ds=.05, dt=.3):
    out = {k: [[], [], []] for k in ("ignore versions", "link each, then pool", "pool, then cross once")}
    for _ in range(n // 200):
        r = 200; ok = rng.random((r, M)) < rng.uniform(.1, .95, r)[:, None]
        new = lambda x, d: np.where(rng.random((r, M)) < d, rng.random((r, M)) < rng.uniform(0, 1, r)[:, None], x)
        target = new(ok, dt).mean(1); k = np.array([np.take_along_axis(new(ok, ds), rng.integers(0, M, (r, E)), 1).sum(1) for _ in range(S)])
        f = k / E; wl = link(np.full(r, E * 1.), (1 - ds) * (1 - dt)); wb = link(np.full(r, E * 1.), 1 - ds) * S
        for name, w in (("ignore versions", np.full(r, E * S * 1.)), ("link each, then pool", wl * S), ("pool, then cross once", link(wb, 1 - dt))):
            out[name][0].append(f.mean(0)); out[name][1].append(w); out[name][2].append(target)
    return [(k, score(*map(np.concatenate, v))) for k, v in out.items()]


show("2. Evidence from eight sibling versions; I differ from their common parent on 30% of cases", siblings())


# 3. ---------------------------------------------------------------- what follows from "I am in state M"
def reports(R=200000, nM=30, nA=40, nb=200):
    pB, r1, r0 = rng.uniform(.2, .85, R), rng.uniform(.05, .95, R), rng.uniform(.05, .95, R)
    s, e = rng.uniform(.6, .98, R), rng.uniform(.02, .6, R); h = pB * s / (pB * s + (1 - pB) * e)
    truth, base = h * r1 + (1 - h) * r0, pB * r1 + (1 - pB) * r0
    f1, hh, pb, f0 = rng.binomial(nM, r1) / nM, rng.binomial(nA, h) / nA, rng.binomial(nb, pB) / nb, rng.binomial(nb, base) / nb
    full = lambda f, n: (f, np.full(R, 1. * n)); mix = lambda t: (t * f1 + (1 - t) * f0, weight(t * spread(nM) + (1 - t) * spread(nb)))
    return [("take the report at face value", score(*full(f1, nM), truth)), ("discount by its hit rate h", score(*mix(hh), truth)),
            ("discount by its skill rho", score(*by_report(full(hh, nA), full(pb, nb), full(f1, nM), full(f0, nb)), truth))]


show("3. Self-report of a state, then what follows from being in it", reports())


# 4. ---------------------------------------------------------------- testing what changed
def retest(odds, n, k, R=100000, probes=200):
    """A rewrite replaces right outputs `odds` times as often as wrong ones, or the other way round; n old tests, k changed cases judged."""
    r, d, qnew = rng.uniform(.1, .95, R), rng.uniform(.03, .4, R), rng.uniform(0, 1, R)
    o = np.where(rng.random(R) < .5, odds, 1 / odds); a = np.minimum(d / (r + (1 - r) * o), 1); b = np.minimum(a * o, 1)
    d = r * a + (1 - r) * b; qold = r * a / d; truth = r + d * (qnew - qold)        # qold: how often the old version was right where they differ
    f, seen = rng.binomial(n, r) / n, rng.binomial(probes, d); full = lambda f, n: (f, np.full(R, 1. * n))
    tau, old, new, before = full(1 - seen / probes, probes), full(f, n), full(rng.binomial(k, qnew) / k, k), full(rng.binomial(k, qold) / k, k)
    (t, dt), (m, dm), (m1, d1), (m0, d0) = law(*tau), law(*old), law(*new), law(*before); u, g, e = 1 - t, m1 - m0, d1 + d0
    return (score(f, link(np.full(R, n * 1.), verified(seen, probes)), truth), score(*cases(tau, old, new), truth),
            score(*unlaw(m + u * g, dm**2 + u**2 * e**2 + dt**2 * (g**2 + e**2)), truth))


print("\n4. After a rewrite that falls unevenly on right and wrong outputs: how often 90% intervals hold (mean width, mean error)")
print("                                          crossing only        old rate kept for the rest   both versions judged")
for n, k in ((60, 10), (500, 40)):
    for odds in (1, 3, 10):
        print(f"   {n:3d} old tests, {k} changed cases, {odds:2d}:1   " + "     ".join("%.2f (%.2f, %.3f)" % x for x in retest(odds, n, k)))


# 5. ---------------------------------------------------------------- fork, learn separately, merge
def fork(R=200000, n0=40, nA=10, nB=10):
    p = rng.uniform(.05, .95, R); k0, a, b = (rng.binomial(n, p) for n in (n0, nA, nB))
    return [("revise A with B", score((2 * k0 + a + b) / (2 * n0 + nA + nB), np.full(R, 2. * n0 + nA + nB), p)),
            ("A + B - fork", score((k0 + a + b) / (n0 + nA + nB), np.full(R, 1. * n0 + nA + nB), p))]


show("5. Fork after 40 tests, ten new tests on each branch, merge", fork())


# 6. ---------------------------------------------------------------- goal contract as a fuel gauge
def contract(R=4000, T=60, M=400, theta=.9):
    names = ("check once at the start", "check every 5th rewrite", "margin rule")
    miss, checks, bad = dict.fromkeys(names, 0), dict.fromkeys(names, 0), 0
    for _ in range(R):
        ok = rng.random(M) < rng.uniform(.97, 1.); out = np.zeros(M, int)
        if ok.mean() < theta + .02: continue
        ver, m, n = out.copy(), ok.mean() - theta, dict.fromkeys(names, 1)
        for t in range(1, T + 1):
            ch = rng.random(M) < rng.uniform(0, .02); q = rng.uniform(.2, 1.)
            ok = np.where(ch, rng.random(M) < q, ok); out = np.where(ch, t, out)
            due = (out != ver).mean() >= m - 1e-12
            n["check every 5th rewrite"] += t % 5 == 0; n["margin rule"] += due
            if ok.mean() < theta:
                bad += 1; miss[names[0]] += 1; miss[names[1]] += t % 5 != 0; miss[names[2]] += not due; break
            if due: ver, m = out.copy(), ok.mean() - theta
        for k in names: checks[k] += n[k] / t
    print(f"\n6. Contract 'pass at least 90%'; first violating rewrite in {bad} runs")
    for k in names: print(f"   {k:34s} accepted it unseen {miss[k]/bad:.2f}   checks per rewrite {checks[k]/R:.2f}")


contract()


# 7. ---------------------------------------------------------------- self-fulfilling belief
def selfful(R=200000, n=40):
    r, q = rng.uniform(0, 1, R), rng.uniform(0, 1, R); truth = q / (1 + q - r)
    fr, fq = (rng.binomial(n, r) + .5) / (n + 1), (rng.binomial(n, q) + .5) / (n + 1)
    D = 1 + fq - fr; s = fq / D; w = weight((s * spread(n) + (1 - s) * spread(n)) / D)
    return [("q/(1+q-r), 40 trials of each", score(s, w, truth))]


show("7. Belief that changes its own truth: self-consistent value", selfful())


# 8. ---------------------------------------------------------------- other ways to discount old evidence
def history(rng, E, near, target, rules, K=1.0, R=1200, T=12, M=1000, probes=200, p0=None):
    """Run every rule in `rules` (functions of old weight and tau) on the same simulated histories."""
    p0 = rng.uniform(.1, .95, R); ok = rng.random((R, M)) < p0[:, None]
    k = {r: np.zeros(R) for r in rules}; n = {r: np.zeros(R) for r in rules}; out = {r: [] for r in rules}
    for t in range(T):
        v = np.take_along_axis(ok, rng.integers(0, M, (R, E)), 1).sum(1)
        for r in rules: k[r] = k[r] + v; n[r] = n[r] + E
        d = np.where(rng.random(R) < .8, rng.uniform(0, .12, R), rng.uniform(.3, .9, R))
        w = np.where(ok, .4, 1.6) if target else np.ones((R, M))
        ch = rng.random((R, M)) < np.clip(d[:, None] * w / w.mean(1)[:, None], 0, 1)
        q = np.clip(ok.mean(1) + rng.normal(0, .15, R), .02, .98) if near else rng.uniform(0, 1, R)
        ok = np.where(ch, rng.random((R, M)) < q[:, None], ok)
        seen = np.take_along_axis(ch, rng.integers(0, M, (R, probes)), 1).sum(1)
        tau = verified(seen, probes); p = ok.mean(1)
        for r, fn in rules.items():
            f = np.where(n[r] > 0, k[r] / np.maximum(n[r], 1e-12), .5); n[r] = np.maximum(fn(n[r], tau), 0); k[r] = f * n[r]
            m = (k[r] + K / 2) / (n[r] + K); N = n[r] + K
            lo, hi = beta.ppf(.05, m * N, (1 - m) * N), beta.ppf(.95, m * N, (1 - m) * N)
            out[r].append((((p >= lo) & (p <= hi)).mean(), (hi - lo).mean(), abs(m - p).mean()))
    return {r: np.mean(v, 0) for r, v in out.items()}


SETTINGS = list(itertools.product((3, 12, 60), (False, True), (False, True)))
RULES = {
    "no discount": lambda w, t: w,
    "count scaled: tau*w": lambda w, t: t * w,
    "fixed decay: 0.8*w": lambda w, t: .8 * w,
    "spreads, if independent": lambda w, t: 1 / (t**2 / (w + 2) + (1 - t)**2 / 2) - 2,
    "spreads, worst case (used here)": lambda w, t: link(w, t),
    "variances averaged": lambda w, t: 1 / (t / (w + 2) + (1 - t) / 2) - 2,
    "confidence scaled: tau*c": lambda w, t: t * w / (1 + (1 - t) * w),
}
rng8 = np.random.default_rng(8)
acc = {r: [] for r in RULES}
for E, near, target in SETTINGS:
    for r, v in history(rng8, E, near, target, RULES).items(): acc[r].append(v)
print("\n8. Other discounts, same 12 settings (interval holds: lowest, mean, highest; mean width; mean error)")
for r, v in acc.items():
    v = np.array(v); print(f"   {r:34s} {v[:,0].min():.2f} {v[:,0].mean():.2f} {v[:,0].max():.2f}   width {v[:,1].mean():.2f}   error {v[:,2].mean():.3f}   below 0.90 in {(v[:,0] < .9).sum()} of 12")


# 9. ---------------------------------------------------------------- other horizons, fewer probes
print("\n9. Self-link rule, 12 tests per version, four settings: horizon K also put into the ignorance term; number of probes")
for K in (1.0, 2.0, 5.0, 10.0):
    fn = {"x": lambda w, t, K=K: (t / np.sqrt(w + K + 1) + (1 - t) / np.sqrt(K + 1))**-2 - K - 1}
    v = np.array([history(np.random.default_rng(90), 12, a, b, fn, K=K)["x"] for a, b in itertools.product((False, True), repeat=2)])
    print(f"   horizon {K:4.0f}              holds {v[:,0].min():.2f}-{v[:,0].max():.2f}   width {v[:,1].mean():.2f}   error {v[:,2].mean():.3f}")
for pr in (10, 20, 50, 200):
    v = np.array([history(np.random.default_rng(91), 12, a, b, {"x": lambda w, t: link(w, t)}, probes=pr)["x"] for a, b in itertools.product((False, True), repeat=2)])
    print(f"   {pr:4d} probes per rewrite  holds {v[:,0].min():.2f}-{v[:,0].max():.2f}   width {v[:,1].mean():.2f}   error {v[:,2].mean():.3f}")


# 10. --------------------------------------------------------------- reports that influence the outcome
def leaky(shift, R=200000, nM=30, nA=40, nb=200):
    rng = np.random.default_rng(10)
    pB, r1, r0 = rng.uniform(.2, .85, R), rng.uniform(.05, .95, R), rng.uniform(.05, .95, R)
    s, e = rng.uniform(.6, .98, R), rng.uniform(.02, .6, R); h = pB * s / (pB * s + (1 - pB) * e)
    truth = np.clip(h * r1 + (1 - h) * r0 + shift * rng.normal(0, 1, R), 0, 1); base = pB * r1 + (1 - pB) * r0
    f1, hh, pb, f0 = rng.binomial(nM, r1) / nM, rng.binomial(nA, h) / nA, rng.binomial(nb, pB) / nb, rng.binomial(nb, base) / nb
    full = lambda f, n: (f, np.full(R, 1. * n))
    return score(*by_report(full(hh, nA), full(pb, nb), full(f1, nM), full(f0, nb)), truth)


show("10. Report-skill rule when making the report shifts the outcome", [(f"typical shift {x:.2f}", leaky(x)) for x in (0, .04, .08, .12)])


# 11. --------------------------------------------------------------- noisy outputs
print("\n11. Share of unchanged cases, estimated from noisy outputs (50 possible answers)")
rng11 = np.random.default_rng(11); M, A = 200000, 50
for true in (.6, .85, .95):
    top, conf = rng11.integers(0, A, M), rng11.uniform(.6, 1, M); ch = rng11.random(M) > true
    top2, conf2 = np.where(ch, rng11.integers(0, A, M), top), np.where(ch, rng11.uniform(.6, 1, M), conf)
    draw = lambda t, c: np.where(rng11.random(M) < c, t, rng11.integers(0, A, M))
    cross, own = (draw(top, conf) == draw(top2, conf2)).mean(), (draw(top, conf) == draw(top, conf)).mean()
    print(f"   true {true:.2f}   raw agreement {cross:.2f}   agreement with own rerun {own:.2f}   ratio {cross/own:.2f}")


# 12. --------------------------------------------------------------- one agent, version by version (data for a figure)
def trace(seed=2, V=24, M=1000, E=15, show=True):
    rng = np.random.default_rng(seed); ok = rng.random(M) < .85; kA = nA = kL = nL = 0.0; miss = [0, 0]
    if show: print("\n12. One agent: version, true rate, revision low/mean/high, self-link low/mean/high")
    for v in range(1, V + 1):
        if v > 1:
            d = .55 if v == 9 else .35 if v == 17 else rng.uniform(0, .08)
            ch = rng.random(M) < d; q = .15 if v == 9 else .95 if v == 17 else np.clip(ok.mean() + rng.normal(0, .1), .02, .98)
            ok = np.where(ch, rng.random(M) < q, ok); seen = ch[rng.integers(0, M, 200)].sum()
            f = kL / nL; nL = float(link(nL, verified(seen, 200))); kL = f * nL
        k = ok[rng.integers(0, M, E)].sum(); kA += k; nA += E; kL += k; nL += E; row = [v, ok.mean()]
        for k_, n_ in ((kA, nA), (kL, nL)):
            m, N = (k_ + .5) / (n_ + 1), n_ + 1; row += [beta.ppf(.05, m * N, (1 - m) * N), m, beta.ppf(.95, m * N, (1 - m) * N)]
        miss = [miss[0] + (not row[2] <= row[1] <= row[4]), miss[1] + (not row[5] <= row[1] <= row[7])]
        if show: print("   " + " ".join(f"{x:.3f}" if i else f"{x:2d}" for i, x in enumerate(row)))
    return miss


trace()
print("   versions (of 24) at which the interval misses the truth, [revision, self-link], seeds 1-3:", [trace(k, show=False) for k in (1, 2, 3)])


# 13. --------------------------------------------------------------- misreading one's own credences, by typicality
def typicality(runs=6000):
    rng = np.random.default_rng(5); rows = []
    for _ in range(runs):
        n = int(rng.integers(4, 9)); d = rng.random((n, n)) * rng.choice([.3, .6, 1.0]); d = (d + d.T) / 2; np.fill_diagonal(d, 0)
        for k in range(n): d = np.minimum(d, d[:, [k]] + d[[k], :])
        far = rng.random(n) < .4                                       # some self-states lie far from the familiar ones
        if far.any() and (~far).any():
            d = d + rng.uniform(.0, .9) * (far[:, None] != far[None, :])
            for k in range(n): d = np.minimum(d, d[:, [k]] + d[[k], :])
        d = np.minimum(d, 1); A = 1 - d
        mu = rng.dirichlet(np.ones(n)) * np.where(far, rng.choice([1, .1, .01]), 1); mu /= mu.sum()
        typ = A @ mu; P = A * mu / typ[:, None]
        gap = np.maximum(0, .5 * np.abs(P[:, None, :] - P[None, :, :]).sum(-1) - d).max(1)
        rows += list(zip(typ, gap))
    r = np.array(rows); print(f"\n13. Largest shortfall in knowing one's own credences, {len(r)} self-states of random metric observers")
    for lo, hi in [(0, .1), (.1, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01)]:
        m = (r[:, 0] >= lo) & (r[:, 0] < hi)
        print(f"   typicality {lo:.1f}-{min(hi, 1):.1f}   self-states {m.sum():6d}   shortfall above 0.01 in {np.mean(r[m, 1] > .01):.2f}   mean shortfall {r[m, 1].mean():.3f}")


typicality()

