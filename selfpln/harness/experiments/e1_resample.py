#!/usr/bin/env python3
"""WP2.  Experiment 1 read back, per change, with denominators and with intervals from resampling conversations.

    python3 experiments/e1_resample.py runs LEDGER --skill SKILL --seed SEED [--wmtm WMTM] [--reps 200] [--boot-seed N]

SEED is the seed with which e1_one_change.py made the ledger.  Prints
  1. the skill (U1 of the WP2 order): how often it held for v0 from turn 70 on, and for each change how many cases the
     change touched and how often the skill held for the changed version;
  2. from the ledger: for each change how many of the forecasts of Retest and of a new record held, and how wide they were;
  3. a check that truth.py, given the same draws (the same seed), makes the forecasts that the library made;
  4. intervals from resampling conversations: the 24 conversations are drawn with replacement (a conversation drawn twice
     counts as two), the draws of e1_one_change.py are made again on them, and Retest and a new record are worked out with
     truth.py; 5th and 95th percentile over the replicates.
The pass line (document, Section 6.1) is applied to the changes of the pilot (CHANGES); a further change is shown apart.
"""
import argparse, os, sys
from collections import defaultdict
import numpy as np
from collect import load
from e1_one_change import cases
from selfpln_wmtm import truth as tv
from selfpln_wmtm.agent import CHANGES
from selfpln_wmtm.ledger import Ledger, holds

WIDTH = lambda T: (lambda lo, hi: hi - lo)(*tv.interval(T))


def draws(W, conv, old, new, n, rng):
    """The draws of e1_one_change.py, made again (the same use of rng): for each change and draw the truth values of Retest
    and of a new record, the number judged for Retest, and the outcome k of m."""
    seeds = sorted(set(conv)); half = len(seeds) // 2; out = []
    for w in W:
        for d in range(n):
            mix = rng.permutation(seeds); inside = np.isin(conv, mix[:half]); E, held = np.flatnonzero(inside), ~inside
            a, b, j = rng.choice(E, 200), rng.choice(E, 200), rng.choice(E, 20); ch = b[new[w][b] != old[b]][:20]
            record, side = tv.count(old[a].sum(), 200), tv.count((new[w][b] == old[b]).sum(), 200)
            retest = tv.retest(side, record, tv.count(new[w][ch].sum(), len(ch)), tv.count(old[ch].sum(), len(ch))) if len(ch) else tv.cross(side, record)
            out.append((w, retest, tv.count(new[w][j].sum(), 20), len(ch), int(new[w][held].sum()), int(held.sum())))
    return out


def score(rows, W):
    """Per change: share of Retest intervals that held, of new-record intervals, mean widths."""
    G = defaultdict(list)
    for w, R, T, judged, k, m in rows: G[w].append((holds(R, k, m), holds(T, k, m), WIDTH(R), WIDTH(T), judged))
    return {w: np.mean(G[w], 0) for w in W}


def verdict(S, W):
    cover = np.mean([S[w][0] for w in W]); worst = min(W, key=lambda w: S[w][0])
    ratio = np.mean([S[w][2] for w in W]) / np.mean([S[w][3] for w in W])
    return cover, worst, S[worst][0], ratio, cover >= .85 and S[worst][0] >= .80 and ratio <= 2 / 3


def main():
    p = argparse.ArgumentParser(); p.add_argument('runs'); p.add_argument('ledger'); p.add_argument('--skill', required=True)
    p.add_argument('--seed', type=int, required=True); p.add_argument('--wmtm'); p.add_argument('--reps', type=int, default=200)
    p.add_argument('--boot-seed', type=int, default=2026121811); o = p.parse_args()
    RR = load(o.runs); W, conv, old, new = cases(RR, o.skill, o.wmtm and os.path.abspath(o.wmtm)); seeds = sorted(set(conv))
    pilot = [w for w in W if w in CHANGES]; extra = [w for w in W if w not in CHANGES]
    print(f'skill {o.skill}; {len(seeds)} conversations (seeds {seeds[0]} to {seeds[-1]}), {len(conv)} cases from turn 70 on')

    print(f'\n1. The skill.  v0 (default flags): held in {old.sum()} of {len(old)} cases ({old.mean():.2f}); by conversation from '
          f'{min(old[conv == s].mean() for s in seeds):.2f} to {max(old[conv == s].mean() for s in seeds):.2f}')
    print(f'   {"change":26s} {"cases touched":>20s} {"held, changed version":>24s} {"held for v0 on touched":>24s}')
    for w in W:
        t = new[w] != old
        print(f'   {w:26s} {t.sum():6d} of {len(t)} ({t.mean():.2f}) {new[w].sum():7d} of {len(t)} ({new[w].mean():.2f})   '
              + (f'{old[t].sum():6d} of {t.sum()} ({old[t].mean():.2f})' if t.any() else '      none touched'))

    L = Ledger(o.ledger); F = defaultdict(list)
    for r in L.settled(): F[r['change'], r['method']].append(r)
    n = len(F[W[0], 'Retest']); unsaid = sum(r['truth'] is None for v in F.values() for r in v)
    print(f'\n2. The ledger {os.path.basename(o.ledger)}: {len(L.settled())} forecasts settled, {n} draws per change, {unsaid} without an answer')
    print(f'   {"change":26s} {"Retest held":>14s} {"new record held":>16s} {"Retest width":>13s} {"new rec. width":>15s} {"ratio":>6s} {"judged":>7s}')
    S = {}
    for w in W:
        R, T = F[w, 'Retest'], F[w, 'new record']; h = lambda X: sum(x['truth'] is not None and holds(x['truth'], x['k'], x['n']) for x in X)
        wr, wt = np.mean([WIDTH(x['truth']) for x in R if x['truth']]), np.mean([WIDTH(x['truth']) for x in T if x['truth']])
        S[w] = (h(R) / len(R), h(T) / len(T), wr, wt, np.mean([x['judged'] for x in R]))
        print(f'   {w:26s} {h(R):5d} of {len(R):3d} {h(T):7d} of {len(T):3d} {wr:13.3f} {wt:15.3f} {wr / wt:6.2f} {S[w][4]:7.1f}')
    for name, group in (('the 14 changes of the pilot', pilot),) + ((('all changes', W),) if extra else ()):
        cover, worst, wc, ratio, ok = verdict(S, group)
        print(f'   {name}: Retest held on average {cover:.3f}, worst {worst} {wc:.2f}; width ratio to a new record {ratio:.2f}; '
              f'pass line (>= 0.85, every change >= 0.80, ratio <= 0.67): {"PASS" if ok else "FAIL"}')

    again = draws(W, conv, old, new, n, np.random.default_rng(o.seed)); dev = 0.
    for w in W:
        for (_, R, T, judged, k, m), x, y in zip([g for g in again if g[0] == w], F[w, 'Retest'], F[w, 'new record']):
            assert (k, m) == (x['k'], x['n']) and judged == x['judged'], (w, k, m, x['k'], x['n'])
            dev = max(dev, *(abs(a - b) for a, b in zip(R, x['truth'])), *(abs(a - b) for a, b in zip(T, y['truth'])))
    print(f'\n3. truth.py with seed {o.seed} gives the same draws, outcomes and judged counts as the ledger; largest difference in a truth value: {dev:.1e}')

    rng, B = np.random.default_rng(o.boot_seed), defaultdict(list)
    index = {s: np.flatnonzero(conv == s) for s in seeds}
    for _ in range(o.reps):
        pick = rng.choice(len(seeds), len(seeds)); I = np.concatenate([index[seeds[q]] for q in pick])
        c = np.concatenate([np.full(len(index[seeds[q]]), t) for t, q in enumerate(pick)])
        Sb = score(draws(W, c, old[I], {w: new[w][I] for w in W}, n, rng), W)
        for w in W: B[w].append(Sb[w])
        for name, group in (('pilot', pilot), ('all', W)):
            cover, _, wc, ratio, ok = verdict(Sb, group); B[name].append((cover, wc, ratio, ok))
    q = lambda x: f'[{np.percentile(x, 5):.2f}, {np.percentile(x, 95):.2f}]'
    print(f'\n4. Resampling conversations: {o.reps} replicates of {len(seeds)} conversations drawn with replacement, {n} draws per change each (seed {o.boot_seed}); 90% intervals')
    print(f'   {"change":26s} {"Retest held":>14s} {"new record held":>16s} {"width ratio":>14s}')
    for w in W:
        X = np.array(B[w]); print(f'   {w:26s} {q(X[:, 0]):>14s} {q(X[:, 1]):>16s} {q(X[:, 2] / X[:, 3]):>14s}')
    for name, label in (('pilot', 'the 14 changes of the pilot'),) + ((('all', 'all changes'),) if extra else ()):
        X = np.array(B[name], dtype=float)
        print(f'   {label}: Retest held on average {q(X[:, 0])}, worst change {q(X[:, 1])}, width ratio {q(X[:, 2])}; '
              f'pass line met in {int(X[:, 3].sum())} of {len(X)} replicates')


if __name__ == '__main__':
    main()
