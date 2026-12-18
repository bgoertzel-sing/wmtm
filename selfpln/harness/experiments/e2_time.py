#!/usr/bin/env python3
"""Experiment 2.  Will I remember?

    python3 experiments/e2_time.py runs PETTA_ROOT LIBRARY

"came-up" is the event that a needed note comes into view if the agent is asked about its topic now, "later-60" that it does
so in 60 turns.  What the agent has found out about itself in 12 conversations is used to forecast, in the other 12, how
often a note that comes up now, or does not, will come up later; and then the same for each note.
"""
import sys
import numpy as np
from collect import STEP, load
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import holds as within
from selfpln_wmtm.library import Library, being, sentence

LAGS = (3, 15, 30, 60)


def by_conversation(groups):
    """k of n, with n the number of independent cases that cases from so many conversations are worth."""
    p = np.concatenate(groups).mean(); sizes = np.array([g.size for g in groups]); rates = np.array([g.mean() for g in groups])
    between = max(0., rates.var(ddof=1) - np.mean(p * (1 - p) / sizes))**.5; n = tv.effective(sizes.sum(), len(groups), between, p)
    return round(p * n, 3), round(n, 3)


def main(runs, petta, library, splits=100):
    RR = load(runs); X, Z = [], []
    for r in RR:
        turns = sorted(r['asked'])
        X.append(np.array([[n in r['asked'][i][k] for k in sorted(r['needed']) for n in r['needed'][k]] for i in turns]))
        Z.append(np.array([[n in r['store'][i - 1] for k in sorted(r['needed']) for n in r['needed'][k]] for i in turns]))
    x, z = np.concatenate([a.ravel() for a in X]), np.concatenate([a.ravel() for a in Z])
    print(f'{len(RR)} conversations, {x.size} questions put to copies. A needed note comes up in {x.mean():.2f} of them:')
    print(f'in {x[z].mean():.2f} if the note is in the store at the time, and in {x[~z].mean():.2f} if it is not.')
    later = lambda d, yes, J: np.concatenate([X[j][d:][X[j][:-d] == yes] for j in J])       # what becomes of those that came up, or did not

    rng, todo = np.random.default_rng(20261217), []
    for s in range(splits):
        mix = rng.permutation(len(RR)); A, B = mix[:len(RR) // 2], mix[len(RR) // 2:]
        for lag in LAGS:
            d = lag // STEP
            for yes in (True, False):
                a, b = later(d, yes, A), later(d, yes, B); (ka, na), (kb, nb) = by_conversation([later(d, yes, [j]) for j in A]), by_conversation([later(d, yes, [j]) for j in B])
                M = 'came-up' if yes else '(Not came-up)'; law = being('v0', f'(Implication {M} later-{lag})')
                todo.append((lag, yes, a, b, (kb, nb), [([sentence(law, int(a.sum()), a.size, f'asked-{s}')], law), ([sentence(law, ka, na, f'asked-{s}')], law)]))
    answers = iter(Library(petta, library).ask([q for *_, Q in todo for q in Q])); R = {}
    for lag, yes, a, b, (kb, nb), _ in todo:
        raw, eff = next(answers).truth, next(answers).truth
        step = tv.count(int(later(1, True, range(len(RR))).sum()), later(1, True, range(len(RR))).size); chain = step
        for _ in range(lag // STEP - 1): chain = tv.compose(chain, step)
        R.setdefault((lag, yes), []).append((b.mean(), within(raw, int(b.sum()), b.size), within(eff, round(kb), round(nb)), chain[0], tv.weight(raw), tv.weight(eff)))
    print('\nA note that comes up now, or does not: how often it comes up later, and how often 90% intervals hold for other conversations')
    print('   turns later   now    later   3-turn link multiplied   holds: every case counted   holds: counted by conversation   (worth, cases)')
    for (lag, yes), v in R.items():
        m = np.mean(v, 0); print(f'   {lag:8d}      {"yes" if yes else "no ":3s}   {m[0]:.2f}    {f"{m[3]:.2f}" if yes else "    "}                     {m[1]:.2f}                         {m[2]:.2f}                          ({m[4]:.0f} and {m[5]:.0f})')

    print('\nForecasts for single notes, 60 turns ahead: mean log probability given to what happened (nats; nearer 0 is better)')
    d, S = 60 // STEP, {k: [] for k in ('the rate at which notes come up, and nothing else', 'whether the note is in the store now', 'whether it comes up now, and the law for 60 turns', 'whether it comes up now, 3-turn link multiplied up')}
    step = later(1, True, range(len(RR))).mean()
    for s in range(splits):
        mix = rng.permutation(len(RR)); A, B = mix[:len(RR) // 2], mix[len(RR) // 2:]
        now, after, had = (np.concatenate([f(j).ravel() for j in B]) for f in (lambda j: X[j][:-d], lambda j: X[j][d:], lambda j: Z[j][:-d]))
        base = np.concatenate([X[j].ravel() for j in A]).mean(); g = lambda m, t: np.concatenate([X[j][d:][Z[j][:-d] == m] for j in A]).mean()
        y, n = later(d, True, A).mean(), later(d, False, A).mean()
        for k, p in zip(S, (np.full(now.size, base), np.where(had, g(True, 0), g(False, 0)), np.where(now, y, n), np.where(now, step**d, n))):
            S[k].append(np.log(np.where(after, p, 1 - p)).mean())
    for k, v in S.items(): print(f'   {k:52s} {np.mean(v):.3f}')


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:4])
