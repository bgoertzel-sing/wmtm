"""
verify_self_epistemic.py

Finite checks for "Self-Epistemic PLN via Probabilistic Distinction Calculus".
Identities are checked in exact rational arithmetic on random small observers; the transport statement
uses linear programming. Each check is named after the result it tests. Needs numpy and scipy.
These checks corroborate the proofs in the paper; they do not replace them.
"""
import itertools
import math
import random
from fractions import Fraction as F

import numpy as np
from scipy.optimize import linprog

random.seed(16)
ZERO, ONE = F(0), F(1)
Q = 12
rnd = lambda: F(random.randint(0, Q), Q)


# ------------------------------------------------------------------ kernels and operators
def kernel(n, m):
    return [[rnd() for _ in range(m)] for _ in range(n)]


def tol(n):
    a = [[ONE] * n for _ in range(n)]
    for i in range(n):
        for j in range(i):
            a[i][j] = a[j][i] = rnd()
    return a


def comp(a, b):
    return [[max(max(ZERO, a[x][y] + b[y][z] - 1) for y in range(len(b))) for z in range(len(b[0]))] for x in range(len(a))]


def closure(a):
    while True:
        b = comp(a, a)
        b = [[max(p, q) for p, q in zip(r, s)] for r, s in zip(a, b)]
        if b == a:
            return a
        a = b


def K(a, phi):
    return [min(min(ONE, phi[y] + 1 - a[x][y]) for y in range(len(phi))) for x in range(len(a))]


box = lambda U, phi: [phi[u] for u in U]
mn = lambda f, g: [min(p, q) for p, q in zip(f, g)]
join = lambda a, b: [[max(p, q) for p, q in zip(r, s)] for r, s in zip(a, b)]
meet = lambda a, b: [[min(p, q) for p, q in zip(r, s)] for r, s in zip(a, b)]
imp = lambda f, g: [min(ONE, 1 - p + q) for p, q in zip(f, g)]
metric = lambda a: closure(a) == a
le = lambda f, g: all(p <= q for p, q in zip(f, g))


def spikes(n):
    for y in range(n):
        p = [ONE] * n
        p[y] = ZERO
        yield p


def queries(n, k=40):
    yield from spikes(n)
    yield [ZERO] * n
    yield [ONE] * n
    for _ in range(k):
        yield [rnd() for _ in range(n)]


def law(n):
    m = [F(random.randint(1, 20)) for _ in range(n)]
    s = sum(m)
    return [v / s for v in m]


def credence(a, mu):
    n = len(a)
    typ = [sum(mu[z] * a[x][z] for z in range(n)) for x in range(n)]
    return typ, [[mu[z] * a[x][z] / typ[x] for z in range(n)] for x in range(n)]


TV = lambda p, q: sum(abs(u - v) for u, v in zip(p, q)) / 2
done = lambda name, note="": print(f"ok  {name:24s} {note}")


# ------------------------------------------------------------------ the logic
def module():
    for _ in range(200):
        n, m, k = (random.randint(2, 5) for _ in range(3))
        a, b, a2 = kernel(n, m), kernel(m, k), kernel(n, m)
        for phi in queries(k, 8):
            assert K(a, K(b, phi)) == K(comp(a, b), phi)
        for phi in queries(m, 8):
            assert K(join(a, a2), phi) == mn(K(a, phi), K(a2, phi))
            psi = [rnd() for _ in range(m)]
            assert K(a, mn(phi, psi)) == mn(K(a, phi), K(a, psi))
            assert max(abs(p - q) for p, q in zip(K(a, phi), K(a, psi))) <= max(abs(p - q) for p, q in zip(phi, psi))
        U = [random.randrange(m) for _ in range(n)]
        G = [[ONE if U[x] == y else ZERO for y in range(m)] for x in range(n)]
        phi = [rnd() for _ in range(m)]
        assert K(G, phi) == box(U, phi)
        for y, s in enumerate(spikes(m)):
            assert K(a, s) == [1 - a[x][y] for x in range(n)]          # faithful
    done("thm:module")


def axioms():
    for _ in range(300):
        n = random.randint(2, 5)
        a = kernel(n, n) if random.random() < .5 else tol(n)
        if random.random() < .3:
            a = closure(tol(n))
        qs = list(queries(n, 30))
        refl = all(a[x][x] == 1 for x in range(n))
        sym = all(a[x][y] == a[y][x] for x in range(n) for y in range(n))
        trans = all(p <= q for r, s in zip(comp(a, a), a) for p, q in zip(r, s))
        pos = lambda f: [1 - v for v in K(a, [1 - u for u in f])]
        assert refl == all(le(K(a, p), p) for p in qs)
        assert trans == all(le(K(a, p), K(a, K(a, p))) for p in spikes(n))
        pts = [[1 - v for v in s] for s in spikes(n)]
        assert sym == all(le(p, K(a, pos(p))) for p in pts) and (not sym or all(le(p, K(a, pos(p))) for p in qs))
        assert (K(a, [ZERO] * n) == [ZERO] * n) == all(max(r) == 1 for r in a)
    done("prop:axioms", "T, B, 4 and D as kernel conditions")


def distribution():
    short = ZERO
    for _ in range(4000):
        n = random.randint(2, 5)
        a = kernel(n, n)
        a2 = [[max(ZERO, 2 * v - 1) for v in r] for r in a]
        phi, psi = [rnd() for _ in range(n)], [rnd() for _ in range(n)]
        A, B = K(a, imp(phi, psi)), K(a, phi)
        assert le(A, imp(B, K(a2, psi)))
        short = max(short, max(p - q for p, q in zip(A, imp(B, K(a, psi)))))
        phi = [F(random.randint(0, 1)) for _ in range(n)]
        assert le(mn(K(a, imp(phi, psi)), K(a, phi)), K(a, psi))
    done("prop:distribution", f"largest shortfall of undoubled distance seen: {short}")


def knowable():
    for _ in range(200):
        n = random.randint(2, 5)
        a = closure(tol(n))
        lip = lambda f: all(f[x] <= f[y] + 1 - a[x][y] for x in range(n) for y in range(n))
        for phi in queries(n, 10):
            k = K(a, phi)
            assert lip(k) and le(k, phi) and (k == phi) == lip(phi)
            psi = K(a, [min(p, rnd()) for p in phi])                  # a Lipschitz function below phi
            assert le(psi, k)
    done("prop:knowable")


def introspection():
    non = 0
    for _ in range(300):
        n = random.randint(2, 6)
        a = tol(n)
        aa = comp(a, a)
        D = [max(aa[x][y] - a[x][y] for y in range(n)) for x in range(n)]
        d = [[1 - v for v in r] for r in a]
        mid = [max(max(ZERO, d[y][z] - d[y][x] - d[x][z]) for y in range(n) for z in range(n)) for x in range(n)]
        best, worst = [ZERO] * n, [ZERO] * n
        for phi in queries(n):
            k = K(a, phi)
            g = [p - q for p, q in zip(k, K(a, k))]                        # known, but not known to be known
            assert all(ZERO <= u <= v for u, v in zip(g, D))
            best = [max(u, v) for u, v in zip(best, g)]
            no = [1 - v for v in k]
            h = [p - q for p, q in zip(no, K(a, no))]                      # not known, and not known to be unknown
            assert all(ZERO <= u <= v for u, v in zip(h, mid))
            worst = [max(u, v) for u, v in zip(worst, h)]
            it = phi
            for _ in range(n - 1):
                it = K(a, it)
            assert it == K(closure(a), phi)
        assert best == D and worst == mid and max(D) == max(mid) and (max(D) == 0) == metric(a)
        non += max(D) > 0
    done("thm:kk", f"{non} of 300 observers were not metric")


def groups():
    for _ in range(200):
        n = random.randint(2, 5)
        a, b = tol(n), tol(n)
        j = join(a, b)
        for phi in queries(n, 10):
            it = phi
            for _ in range(n):
                it = mn(K(a, it), K(b, it))
            assert it == K(closure(j), phi)
            assert le(K(a, phi), K(meet(a, b), phi)) and le(K(b, phi), K(meet(a, b), phi))
        m = meet(closure(a), closure(b))
        assert metric(m)
    done("cor:groups", "common, distributed knowledge")


def credences():
    miss = 0
    for _ in range(400):
        n = random.randint(2, 5)
        a, mu = (closure(tol(n)) if random.random() < .6 else tol(n)), law(n)
        typ, P = credence(a, mu)
        rhs = [max(max(ZERO, TV(P[x], P[y]) - (1 - a[x][y])) for y in range(n)) for x in range(n)]
        best = [ZERO] * n
        for bits in itertools.product((ZERO, ONE), repeat=n):
            B = [sum(p * q for p, q in zip(P[x], bits)) for x in range(n)]
            best = [max(u, p - q) for u, p, q in zip(best, B, K(a, B))]
        assert best == rhs
        miss += max(rhs) > 0
        if metric(a):
            for x in range(n):
                for y in range(n):
                    assert TV(P[x], P[y]) <= (1 - a[x][y]) / max(typ[x], typ[y])
        g = sum(mu[x] * typ[x] for x in range(n))
        assert g == sum(mu[x] * mu[y] * a[x][y] for x in range(n) for y in range(n))
        pi = [mu[x] * typ[x] / g for x in range(n)]
        assert all(pi[x] * P[x][y] == pi[y] * P[y][x] for x in range(n) for y in range(n))
        blur = [sum(P[x][y] * (1 - a[x][y]) for y in range(n)) for x in range(n)]
        assert sum(p * b for p, b in zip(pi, blur)) == sum(mu[x] * mu[y] * a[x][y] * (1 - a[x][y]) for x in range(n) for y in range(n)) / g
        phi = [rnd() for _ in range(n)]
        B = [sum(p * q for p, q in zip(P[x], phi)) for x in range(n)]
        assert all(k <= b + c for k, b, c in zip(K(a, phi), B, blur))
    for _ in range(100):                                                # partition observers
        n = random.randint(2, 6)
        cell = [random.randrange(3) for _ in range(n)]
        a = [[ONE if cell[x] == cell[y] else ZERO for y in range(n)] for x in range(n)]
        _, P = credence(a, law(n))
        assert all(TV(P[x], P[y]) <= 1 - a[x][y] for x in range(n) for y in range(n))
        assert all(sum(P[x][z] * P[z][y] for z in range(n)) == P[x][y] for x in range(n) for y in range(n))
    done("thm:owncredence", f"{miss} of 400 observers misjudged some credence of their own")
    e = F(1, 10**6)
    dl = F(1, 10)
    a = [[ONE, 1 - dl, dl], [1 - dl, ONE, ZERO], [dl, ZERO, ONE]]
    typ, P = credence(a, [e / 2, e / 2, 1 - e])
    assert metric(a)
    done("thm:typicality", f"sharp family: TV {float(TV(P[0], P[1])):.5f}, bound {float(dl / max(typ[0], typ[1])):.5f}")
    for _ in range(200):                                                # two-state observer: skill = second eigenvalue
        p, h = F(random.randint(1, 11), 12), F(random.randint(1, 12), 12)
        if p == 1:
            continue
        a_ = 1 - h
        b_ = p * a_ / (1 - p)                                            # stationarity fixes the other row
        if b_ > 1:
            continue
        assert 1 - a_ - b_ == (h - p) / (1 - p)
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = int(rng.integers(2, 6))
        A = rng.random((n, n)) * .9 + .05
        A = (A + A.T) / 2
        np.fill_diagonal(A, 1)
        mu = rng.dirichlet(np.ones(n))
        typ = A @ mu
        P = A * mu / typ[:, None]
        pi = mu * typ / (mu @ typ)
        lam = np.sort(abs(np.linalg.eigvals(P)))[-2]
        f = rng.random(n)
        c = f - pi @ f
        for k in (1, 3, 8):
            g = np.linalg.matrix_power(P, k) @ c
            assert math.sqrt(pi @ g**2) <= lam**k * math.sqrt(pi @ c**2) + 1e-9
    done("thm:iterated", "reversible; geometric approach to the typicality-weighted prior")


def modes():
    """The running example: a careful, a normal and a hurried mode; phi = 'I check my arithmetic'."""
    three = lambda cn, nh, ch: [[1 - F(v, 10) for v in row] for row in ((0, cn, ch), (cn, 0, nh), (ch, nh, 0))]
    f = lambda v: [round(float(x), 2) for x in v]
    phi, mu = [ONE, ONE, ZERO], [F(3, 10), F(5, 10), F(2, 10)]
    a = three(3, 4, 6)
    assert metric(a) and f(K(a, phi)) == [.6, .4, 0] and K(a, K(a, phi)) == K(a, phi)
    typ, P = credence(a, mu)
    see = lambda v: [sum(p * q for p, q in zip(P[x], v)) for x in range(3)]
    B = see(phi)
    assert f(B) == [.89, .86, .68] and f(see(B))[2] == .8 and f(see(see(B)))[2] == .83
    g = sum(m * t for m, t in zip(mu, typ))
    assert round(float(sum(m * t * v for m, t, v in zip(mu, typ, phi)) / g), 2) == .84
    raw = three(3, 4, 9)                                                  # distances that do not chain
    k = K(raw, phi)
    no = [1 - v for v in k]
    assert not metric(raw) and f(k)[0] == .9 and f(K(raw, k))[0] == .7 and f(no)[1] == .6 and f(K(raw, no))[1] == .4
    after = three(3, 8, 9)                                                # a monitor makes hurry easier to notice
    assert metric(after) and f(K(after, phi))[0] == .9 and f(K(a, phi))[0] == .6
    done("ex:modes", "knowledge, credence, reflection, a rewrite that adds a monitor")


# ------------------------------------------------------------------ self-modification
def modification():
    for _ in range(400):
        n, m = random.randint(2, 5), random.randint(2, 5)
        a, b = tol(n), tol(m)
        U = [random.randrange(m) for _ in range(n)]
        nov = [max(max(ZERO, a[x][y] - b[U[x]][U[y]]) for y in range(n)) for x in range(n)]
        back = lambda x, z: min([1 - a[x][y] for y in range(n) if U[y] == z], default=ONE)
        fog = [max(max(ZERO, back(x, z) - (1 - b[U[x]][z])) for z in range(m)) for x in range(n)]
        bn, bf = [ZERO] * n, [ZERO] * n
        for phi in queries(m):
            after, before = box(U, K(b, phi)), K(a, box(U, phi))
            bn = [max(v, p - q) for v, p, q in zip(bn, after, before)]
            bf = [max(v, q - p) for v, p, q in zip(bf, after, before)]
        assert bn == nov and bf == fog
    for _ in range(300):
        n = random.randint(2, 6)
        a, b, U = tol(n), tol(n), list(range(n))
        random.shuffle(U)
        back = [max(max(ZERO, (1 - a[x][U.index(z)]) - (1 - b[U[x]][z])) for z in range(n)) for x in range(n)]
        assert back == [max(max(ZERO, b[U[x]][U[y]] - a[x][y]) for y in range(n)) for x in range(n)]
    done("thm:novelty")
    done("thm:forgetting", "also for maps that are not one-to-one or not onto")
    for _ in range(400):
        n = random.randint(2, 6)
        q, U = [random.randrange(3) for _ in range(n)], [random.randrange(n) for _ in range(n)]
        a = [[ONE if q[x] == q[y] else ZERO for y in range(n)] for x in range(n)]
        descends = all(q[U[x]] == q[U[y]] for x in range(n) for y in range(n) if q[x] == q[y])
        assert descends == all(le(box(U, K(a, s)), K(a, box(U, s))) for s in spikes(n))
    done("cor:descent")


def transport():
    rng = np.random.default_rng(5)

    def W(p, q, d):
        n = len(p)
        A = np.zeros((2 * n, n * n))
        for i in range(n):
            A[i, i * n:(i + 1) * n] = 1
            A[n + i, i::n] = 1
        return linprog(d.ravel(), A_eq=A, b_eq=np.r_[p, q], bounds=(0, None), method="highs").fun

    for _ in range(50):
        n, m = int(rng.integers(2, 5)), int(rng.integers(2, 5))
        d = rng.random((n, n))
        d = (d + d.T) / 2
        np.fill_diagonal(d, 0)                                           # any tolerance before
        e = rng.random((m, m))
        e = (e + e.T) / 2
        np.fill_diagonal(e, 0)
        for k in range(m):
            e = np.minimum(e, e[:, [k]] + e[[k], :])                     # a metric one after
        U = rng.dirichlet(np.ones(m) * .4, size=n)
        rows, rhs = [], []
        for i in range(m):
            for j in range(m):
                r = np.zeros(2 * m)
                r[i] = 1
                r[m + j] -= 1
                rows.append(r)
                rhs.append(e[i, j])
        for x in range(n):
            right = max(0, max(W(U[x], U[y], e) - d[x, y] for y in range(n)))
            left = max(0, max(-linprog(np.r_[-U[x], U[y]], A_ub=np.array(rows), b_ub=rhs, bounds=[(0, 1)] * (2 * m), method="highs").fun - d[x, y] for y in range(n)))
            assert abs(left - right) < 1e-7
    done("thm:stochastic", "by linear programming")


def persistence():
    def durable(a, U, phi):
        z = [ONE] * len(phi)
        while True:
            w = K(a, mn(phi, box(U, z)))
            if w == z:
                return z
            z = w

    def foresight(a, U, phi):
        orb, cur = list(phi), list(phi)
        for _ in range(2 * len(phi)):
            cur = box(U, cur)
            orb = mn(orb, cur)
        return K(a, orb)

    def shortest(a, U, phi):
        n = len(phi)
        step = [[1 - a[x][y] for y in range(n)] for x in range(n)]
        dist = [r[:] for r in step]
        while True:
            new = [[min(dist[x][z], min(dist[x][y] + step[U[y]][z] for y in range(n))) for z in range(n)] for x in range(n)]
            if new == dist:
                break
            dist = new
        return [min(ONE, min(phi[y] + dist[x][y] for y in range(n))) for x in range(n)]

    gap = same = 0
    for _ in range(500):
        n = random.randint(2, 6)
        a = closure(tol(n)) if random.random() < .7 else tol(n)
        U = [random.randrange(n) for _ in range(n)]
        phi = [rnd() for _ in range(n)]
        D, Fo = durable(a, U, phi), foresight(a, U, phi)
        assert D == shortest(a, U, phi) and le(D, Fo)
        gap += D != Fo
        if metric(a) and all(le(K(a, box(U, s)), box(U, K(a, s))) for s in spikes(n)):
            assert D == Fo
            same += 1
    done("thm:durable", f"durability fell short of foresight in {gap} of 500 cases")
    done("thm:durableforesight", f"{same} cases satisfied the condition for equality")
    n = 10
    a = [[1 - F(abs(i - j), 9) for j in range(n)] for i in range(n)]
    U = [0, 1, 2, 4, 5, 6, 6, 8, 9, 9]
    goal = [ONE] * 9 + [ZERO]
    print("    ten-state example: foresight", [str(v) for v in foresight(a, U, goal)], "\n                       durable  ", [str(v) for v in durable(a, U, goal)])
    assert foresight(a, U, goal)[0] == F(7, 9) and durable(a, U, goal)[0] == F(4, 9)


def adequacy():
    for _ in range(150):
        n = random.randint(2, 5)
        out = closure(tol(n))
        U = [random.randrange(n) for _ in range(n)]
        pw = [list(range(n))]
        for _ in range(2 * n):
            pw.append([U[v] for v in pw[-1]])
        dp = [[max(1 - out[p[x]][p[y]] for p in pw) for y in range(n)] for x in range(n)]
        s = closure([[min(ONE, max(1 - dp[x][y], rnd() if x != y else ONE)) for y in range(n)] for x in range(n)])
        s = [[max(s[x][y], s[y][x]) for y in range(n)] for x in range(n)]
        s = closure(s)
        assert all(1 - s[x][y] <= dp[x][y] for x in range(n) for y in range(n))     # the self-observer does not confabulate
        pool = [K(out, [rnd() for _ in range(n)]) for _ in range(4)]
        for _ in range(60):
            f, g, t = random.choice(pool), random.choice(pool), rnd()
            pool.append(random.choice([mn(f, g), [1 - v for v in f], [min(ONE, v + t) for v in f], [max(ZERO, v - t) for v in f], box(U, f), K(s, f)]))
        for f in pool:
            assert all(abs(f[x] - f[y]) <= dp[x][y] for x in range(n) for y in range(n))
        for x in range(n):
            for y in range(n):
                assert max(1 - out[p[x]][p[y]] for p in pw) == dp[x][y]
    done("thm:adequacy")


def partitions(s):
    if not s:
        yield []
        return
    for p in partitions(s[1:]):
        yield [[s[0]]] + p
        for i in range(len(p)):
            yield p[:i] + [[s[0]] + p[i]] + p[i + 1:]


def modelsize():
    for _ in range(60):
        n, T = random.randint(3, 5), random.randint(1, 4)
        out = closure(tol(n))
        U = [random.randrange(n) for _ in range(n)]
        pw = [list(range(n))]
        for _ in range(T - 1):
            pw.append([U[v] for v in pw[-1]])
        dn = [[max(1 - out[p[x]][p[y]] for p in pw) for y in range(n)] for x in range(n)]

        def cov(e):
            for k in range(1, n + 1):
                if any(all(any(dn[c][x] <= e for c in C) for x in range(n)) for C in itertools.combinations(range(n), k)):
                    return k

        e = rnd()
        best = min(len(p) for p in partitions(list(range(n))) if all(all(any(all(1 - out[pk[x]][z] <= e for x in C) for z in range(n)) for pk in pw) for C in p))
        assert cov(2 * e) <= best <= cov(e)
    S = list(itertools.product((0, 1), repeat=12))
    shift = [len({s[:k] for s in S}) for k in range(1, 9)]
    rot = [len({tuple(((x + 5 * k) % 4096) < 2048 for k in range(m)) for x in range(4096)}) for m in range(1, 9)]
    done("prop:modelsize", f"self-model states to foresee 1..8 outcomes: shift {shift}, rotation {rot}")


def forks():
    for _ in range(200):
        n = random.randint(2, 4)
        a, t = closure(tol(n)), rnd()
        c = [[max(ZERO, v - t) for v in r] for r in a]
        H = [a[x] + c[x] for x in range(n)] + [c[x] + a[x] for x in range(n)]
        assert K(H, [ONE] * n + [ZERO] * n)[:n] == [1 - max(c[x]) for x in range(n)]
        H0 = [a[x] + a[x] for x in range(n)] * 2
        assert K(H0, [ONE] * n + [ZERO] * n) == [ZERO] * (2 * n)
        mu, r = law(n), rnd()                                            # cross-visibility proportional to own
        typ = [sum(mu[y] * a[x][y] for y in range(n)) for x in range(n)]
        crs = [sum(mu[y] * r * a[x][y] for y in range(n)) for x in range(n)]
        assert all(p / (p + q) == 1 / (1 + r) for p, q in zip(typ, crs))
    done("prop:fork")


# ------------------------------------------------------------------ the rules
def versions():
    for _ in range(400):
        m = random.randint(3, 10)
        nu = law(m)
        outs = [[random.randrange(3) for _ in range(m)] for _ in range(4)]
        ok = [[random.randint(0, 1) for _ in range(3)] for _ in range(m)]
        d = lambda f, g: sum(w for w, p, q in zip(nu, f, g) if p != q)
        r = lambda f: sum((w for i, (w, p) in enumerate(zip(nu, f)) if ok[i][p]), ZERO)
        for f, g, h in itertools.permutations(outs, 3):
            assert d(f, h) <= d(f, g) + d(g, h) and abs(r(f) - r(g)) <= d(f, g)
            same = [i for i in range(m) if f[i] == g[i]]
            t = sum((nu[i] for i in same), ZERO)
            on = sum((nu[i] for i in same if ok[i][f[i]]), ZERO)
            off = sum((nu[i] for i in range(m) if i not in same and ok[i][g[i]]), ZERO)
            assert r(g) == (t * (on / t) if t else 0) + ((1 - t) * (off / (1 - t)) if t < 1 else 0)
            before = sum((nu[i] for i in range(m) if i not in same and ok[i][f[i]]), ZERO)     # how the old version did where they differ
            assert r(g) == r(f) + ((1 - t) * (off / (1 - t) - before / (1 - t)) if t < 1 else 0)
        theta, v0 = rnd(), outs[0]
        for g in outs[1:]:
            if r(v0) >= theta and d(v0, g) <= r(v0) - theta:
                assert r(g) >= theta
    done("prop:changedshare", "pseudometric, pass rate is knowable, gains and losses, contract margin")


def remembering():
    """Systems that remember: the output on the n-th case, started from the same memory, over all sequences of cases."""
    for _ in range(300):
        cases, memories, n = range(3), range(3), 3
        calls = {(q, m): random.random() < .3 for q in cases for m in memories}                     # whether part p is called
        common = {k: (random.randrange(3), random.choice(memories)) for k in calls}                 # output and next memory if it is not
        step = [{k: (random.randrange(3), random.choice(memories)) if calls[k] else common[k] for k in calls} for _ in range(2)]
        right = {(q, o): random.random() < .5 for q in cases for o in range(3)}
        def run(v, m, seq):
            called = False
            for q in seq: called |= calls[q, m]; o, m = step[v][q, m]
            return o, called
        for length in range(1, n + 1):
            seqs = list(itertools.product(cases, repeat=length)); states = list(itertools.product(range(2), memories)); P = F(1, len(seqs))
            out = {x: [run(*x, s) for s in seqs] for x in states}
            d = {(x, y): P * sum(a[0] != b[0] for a, b in zip(out[x], out[y])) for x in states for y in states}
            rate = {x: P * sum(right[s[-1], o] for s, (o, _) in zip(seqs, out[x])) for x in states}
            assert all(d[x, z] <= d[x, y] + d[y, z] for x in states for y in states for z in states)
            assert all(abs(rate[x] - rate[y]) <= d[x, y] for x in states for y in states)
            for m in memories: assert d[(0, m), (1, m)] <= P * sum(c for _, c in out[0, m])
    done("prop:memory", "later cases, and parts called since two versions parted")


def skill():
    for _ in range(400):
        pM, h = F(random.randint(1, 11), 12), F(random.randint(0, 12), 12)
        pR = F(random.randint(1, 11), 12)
        if not (0 <= (pM - pR * h) <= 1 - pR):
            continue
        c1, c0 = rnd(), rnd()                                            # P(C | M), P(C | not M), C independent of R given M
        pC = pM * c1 + (1 - pM) * c0
        true = h * c1 + (1 - h) * c0
        ded = h * c1 + (1 - h) * (pC - pM * c1) / (1 - pM)                # PLN deduction strength
        rho = (h - pM) / (1 - pM)
        assert true == ded == pC + rho * (c1 - pC)
    done("prop:skill", "equals PLN deduction")


def selflink():
    u = lambda c, k=1: math.sqrt((1 - c) / (k + 1 - c))
    inv = lambda v, k=1: (1 - (k + 1) * v * v) / (1 - v * v)
    rng = np.random.default_rng(1)
    link = lambda w, t: (t / math.sqrt(w + 2) + (1 - t) / math.sqrt(2))**-2 - 2
    for _ in range(3000):
        c, k, t, s = rng.random() * .999, float(rng.choice([1, 2, 10])), rng.random(), rng.random()
        assert abs(inv(u(c, k), k) - c) < 1e-9
        w = k * c / (1 - c)
        assert abs(u(c, k) - 1 / math.sqrt(w + k + 1)) < 1e-9
        a, b = rng.random(2) * 200
        assert abs(link(link(a, t), s) - link(a, t * s)) < 1e-6 * (1 + a)
        assert link(a + b, t) <= link(a, t) + link(b, t) + 1e-9
        assert link(a, t) <= a + 1e-9 and link(a, t) <= 2 / (1 - t)**2 - 2 + 1e-9
        d = 1 - t
        cap = (2 / d**2 - 2)
        assert abs(cap / (cap + 1) - (1 - d * d / (2 - d * d))) < 1e-9
    done("prop:link", "composition, cap, pool before crossing")


def merge():
    for _ in range(300):
        ev = [random.randint(0, 1) for _ in range(30)]
        A, B = {random.randrange(30) for _ in range(12)}, {random.randrange(30) for _ in range(12)}
        pos = lambda E: sum(ev[e] for e in E)
        assert len(A | B) == len(A) + len(B) - len(A & B) and pos(A | B) == pos(A) + pos(B) - pos(A & B)
    done("prop:merge")


def selffulfilling():
    for _ in range(500):
        r, q = rnd(), rnd()
        if (r, q) == (ONE, ZERO):
            continue
        s = q / (1 + q - r)
        assert s == r * s + q * (1 - s) and 0 <= s <= 1
        b = rnd()
        e0 = b - s
        for _ in range(4):
            b = r * b + q * (1 - b)
        assert b - s == (r - q)**4 * e0
        half = F(1, 2)
        act = lambda b: r if b > half else q                               # threshold believer
        fixed = {v for v in (r, q) if act(v) == v}
        assert len(fixed) == {(True, True): 2, (False, False): 0}.get((r > half, q <= half), 1) or r == q
    for w in (0.5, 1.5):
        p = .3
        for _ in range(4000):
            p = min(1, max(0, (.5 - p) / w + .5))
        assert (abs(p - .5) < 1e-9) == (w > 1)
    done("prop:selffulfilling", "liar case and threshold believers included")


def reasoning_by_cases():
    """R = Q R1 + (1-Q) R2 with Q independent of (R1, R2): its mean, the bound on its variance, and when it is attained."""
    mean = lambda law: sum(p * x for x, p in law)
    sd = lambda law: math.sqrt(sum(p * (x - mean(law))**2 for x, p in law))
    bound = lambda q, sq, m1, s1, m2, s2: (q * s1 + (1 - q) * s2)**2 + sq**2 * ((m1 - m2)**2 + (s1 - s2)**2)
    for _ in range(3000):
        lq = list(zip((rnd() for _ in range(3)), law(3)))
        pairs = list(zip(((rnd(), rnd()) for _ in range(4)), law(4)))      # any dependence between R1 and R2
        l1, l2 = [(a, p) for (a, b), p in pairs], [(b, p) for (a, b), p in pairs]
        lr = [(q * a + (1 - q) * b, p * r) for q, p in lq for (a, b), r in pairs]
        q, m1, m2 = mean(lq), mean(l1), mean(l2)
        assert mean(lr) == q * m1 + (1 - q) * m2
        assert sd(lr)**2 <= bound(q, sd(lq), m1, sd(l1), m2, sd(l2)) + 1e-12
        s1, s2 = rnd() / 3, rnd() / 3; m1, m2 = F(1, 3) + rnd() / 3, F(1, 3) + rnd() / 3      # perfectly correlated
        lr = [(q_ * (m1 + z * s1) + (1 - q_) * (m2 + z * s2), p / 2) for q_, p in lq for z in (-1, 1)]
        assert abs(sd(lr)**2 - bound(q, sd(lq), m1, s1, m2, s2)) < 1e-12
    done("prop:worstcase", "any dependence between the two cases")


def retesting():
    """R = R0 + D (G1 - G0) with R0, D and the pair (G1, G0) independent: its mean, the bound on its variance, and when it is attained."""
    mean = lambda law: sum(p * x for x, p in law)
    var = lambda law: sum(p * (x - mean(law))**2 for x, p in law)
    bound = lambda v0, d, sd, g, s: v0 + d**2 * s**2 + sd**2 * (g**2 + s**2)
    for _ in range(3000):
        l0, ld = (list(zip((rnd() for _ in range(3)), law(3))) for _ in range(2))
        pairs = list(zip(((rnd(), rnd()) for _ in range(4)), law(4)))
        g1, g0 = [(a, p) for (a, b), p in pairs], [(b, p) for (a, b), p in pairs]
        lr = [(x + d * (a - b), p * q * r) for x, p in l0 for d, q in ld for (a, b), r in pairs]
        s = math.sqrt(var(g1)) + math.sqrt(var(g0)); gain = mean(g1) - mean(g0)
        assert mean(lr) == mean(l0) + mean(ld) * gain
        assert var(lr) <= bound(var(l0), mean(ld), math.sqrt(var(ld)), gain, s) + 1e-12
        s1, s0, m1, m0 = rnd() / 3, rnd() / 3, F(1, 3) + rnd() / 3, F(1, 3) + rnd() / 3                # perfectly opposed
        lr = [(x + d * ((m1 + z * s1) - (m0 - z * s0)), p * q / 2) for x, p in l0 for d, q in ld for z in (-1, 1)]
        assert abs(var(lr) - bound(var(l0), mean(ld), math.sqrt(var(ld)), m1 - m0, s1 + s0)) < 1e-12
    done("prop:retest", "any dependence between the two versions' results")


def agreement():
    """Links put together from steps, from the part that was changed, and carried to what follows."""
    for _ in range(3000):
        n = 12; out = [[random.randint(0, 3) for _ in range(n)] for _ in range(3)]
        agree = lambda u, v: F(sum(x == y for x, y in zip(out[u], out[v])), n)
        assert agree(0, 2) >= agree(0, 1) + agree(1, 2) - 1
        i, j = random.randint(0, 4), random.randint(0, 4)                  # independent changes: rows i.., columns j..
        assert F(sum(r >= i and c >= j for r in range(4) for c in range(4)), 16) == F(4 - i, 4) * F(4 - j, 4)
        t1, t2 = rnd(), rnd(); assert t1 * t2 - (t1 + t2 - 1) == (1 - t1) * (1 - t2)
        uses = [random.random() < .4 for _ in range(n)]                    # the same program but for one part
        v, w = ([random.randint(1, 3) if u else 0 for u in uses] for _ in range(2))
        assert F(sum(x != y for x, y in zip(v, w)), n) <= F(sum(uses), n)
        r1, r2, a, b = rnd(), rnd(), [random.random() < .5 for _ in range(n)], [random.random() < .5 for _ in range(n)]
        d = F(sum(x != y for x, y in zip(a, b)), n); rate = lambda x: r2 + (r1 - r2) * F(sum(x), n)
        assert abs(rate(a) - rate(b)) <= d * abs(r1 - r2)
    done("prop:agree")


def chains():
    """Bounds inferred along random chains of steps contain the true rates."""
    for _ in range(3000):
        n, V = 12, 5; out = [[random.randint(0, 3) for _ in range(n)]]; good = [[random.random() < .5 for _ in range(n)]]
        for v in range(1, V):                                              # correctness depends only on case and output
            ch = [random.random() < .3 for _ in range(n)]
            out.append([v + 3 if c else x for c, x in zip(ch, out[-1])])
            good.append([random.random() < .5 if c else g for c, g in zip(ch, good[-1])])
        rate = lambda v: F(sum(good[v]), n); d = lambda u, v: F(sum(x != y for x, y in zip(out[u], out[v])), n)
        laws = [(rnd(), rnd()) for _ in range(3)]
        true = {(v, 0): rate(v) for v in range(V)}
        for k, (r1, r2) in enumerate(laws):
            for v in range(V): true[v, k + 1] = true[v, k] * r1 + (1 - true[v, k]) * r2
        known = {}
        def add(key, lo, hi):
            lo0, hi0 = known.get(key, (ZERO, ONE)); known[key] = max(lo0, lo, ZERO), min(hi0, hi, ONE)     # pooling
        for _ in range(3): v = random.randrange(V); e = rnd() / 6; add((v, 0), true[v, 0] - e, true[v, 0] + rnd() / 6)
        loose = {(u, v): min(ONE, d(u, v) + rnd() / 12) for u in range(V) for v in range(V)}
        for _ in range(12):
            (v, k), (lo, hi) = random.choice(list(known.items()))
            if random.random() < .5 or k == 3:                             # cross one link, or two composed
                u, w = random.randrange(V), random.randrange(V); c = loose[v, u] + loose[u, w]
                add((w, k), lo - c, hi + c)
            else:                                                          # reason by cases
                ends = [x * laws[k][0] + (1 - x) * laws[k][1] for x in (lo, hi)]; add((v, k + 1), min(ends), max(ends))
        assert all(lo <= true[key] <= hi for key, (lo, hi) in known.items())
    done("prop:chain", "links, cases and pooling in random order")


if __name__ == "__main__":
    for f in (modes, module, axioms, distribution, knowable, introspection, groups, credences, modification, transport,
              persistence, adequacy, modelsize, forks, versions, remembering, skill, reasoning_by_cases, selflink, merge,
              retesting, agreement, selffulfilling, chains):
        f()
    print("all checks passed")
