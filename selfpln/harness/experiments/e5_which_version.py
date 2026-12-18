#!/usr/bin/env python3
"""Experiment 5, first part.  Which version am I, and am I back?

    python3 experiments/e5_which_version.py runs PETTA_ROOT LIBRARY

At turn 30 one of 15 settings (the defaults or one change) takes effect, and the agent is not told which.  It runs 15 copies
of itself alongside, one per setting, and rules out those that would have shown other notes than it did.
"""
import sys
import numpy as np
from collect import BACK, START, TURNS, load
from selfpln_wmtm.agent import CHANGES
from selfpln_wmtm.library import Library

RR = load(sys.argv[1]); V = ['unchanged'] + list(CHANGES); N = TURNS - START
left = {v: [] for v in V}                                                        # how many settings are still possible after each turn
pairs = np.full((len(V), len(V), len(RR)), N)                                    # turns until two settings part ways
for j, r in enumerate(RR):
    part = np.array([[next((i - START + 1 for i in range(START, TURNS) if r['running'][a][i] != r['running'][b][i]), N + 1) for b in V] for a in V]); pairs[:, :, j] = part
    for a, v in enumerate(V): left[v].append([(part[a] > t).sum() for t in range(N + 1)])
L = {v: np.array(x) for v, x in left.items()}
print('Turns until only the true setting is left, over', len(RR), 'conversations: median and, in brackets, how often that took more than 20 turns')
for v in V: t = (L[v] > 1).sum(1); print(f'   {v:22s} {np.median(t):5.1f}   ({np.mean(t > 20):.2f})')
A = np.concatenate([L[v] for v in V]); print('Credence in the true setting (one divided by the number still possible), mean after 0, 1, 3, 5, 10, 20, 40, 90 turns:')
print('   ' + '  '.join(f'{(1 / A[:, t]).mean():.2f}' for t in (0, 1, 3, 5, 10, 20, 40, 90)))
M = np.median(pairs, 2); order = sorted((-M[a, b], V[a], V[b]) for a in range(len(V)) for b in range(a)); print('Hardest to tell apart (median turns):', '; '.join(f'{a} and {b}, {-m:g}' for m, a, b in order[:5]))

# the same through the library: what is seen fits the settings still possible, and no others
r = RR[0]; i = START + 5; v = 'usefulness-signal-on'; fits = [c for c in V if all(r['running'][c][j] == r['running'][v][j] for j in range(START, i))]
kb = [f'(Member {c} settings)' for c in V] + [f'(Sentence ((Implication (Being {c}) (Sees these-notes)) (stv {1.0 if c in fits else 0.0} 0.99)) (copy-{n}))' for n, c in enumerate(V)]
a = Library(*sys.argv[2:4]).ask([(kb, f'(Implication (Sees these-notes) (Being {v}))')])[0]
print(f'In conversation 1, 5 turns after {v} took effect, {len(fits)} settings fit; the library gives it a credence of {a.truth[0]:.2f}')

back = {w: [next((i - BACK + 1 for i in range(BACK, TURNS) if r['back'][w][i] != r['base'][i]), N) for r in RR] for w in CHANGES}
print('After 30 turns on a change and a return to the defaults: turns until the agent shows something its old self would not have shown')
print('   median over changes and conversations', np.median([x for v in back.values() for x in v]), '  never within 60 turns:', np.round(np.mean([x == N for v in back.values() for x in v]), 2))
