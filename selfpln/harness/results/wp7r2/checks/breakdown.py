#!/usr/bin/env python3
"""Written after the run, not deciding: credence, outcome, error and width per skill, and rivals minus the library over the
resamplings.  From selfpln/harness:  python3 results/wp7r2/checks/breakdown.py > results/wp7r2/checks/breakdown.txt"""
import json, sys
sys.path.insert(0, 'experiments')
import numpy as np
import e6_retest as e
O = 'results/wp7r2'; G = {s: e.read(O, s, True) for s in e.SKILLS}; B = json.load(open(O + '/resample.json'))
for v in e.VARIANTS:
    for m, n in [('library', n) for n in e.NS] + [('retested alone', n) for n in e.NS[1:]] + [('Rule 5', 10)]:
        for s in e.SKILLS:
            g = [r for r in G[s] if (r['variant'], r['method'], r['retested']) == (v, m, n)]; c = np.array([e.tv.mean(r['truth']) for r in g]); o = np.array([r['k'] / r['n'] for r in g])
            print(f"{v:6s} {m:15s} {n:3d} {s:12s} credence {c.mean():.3f} outcome {o.mean():.3f} error {abs(c - o).mean():.3f} width {np.mean([e.WIDTH(r['truth']) for r in g]):.3f}")
for v in e.VARIANTS:
    for m in e.RIVALS:
        D = np.array(B['held'][f'{v}|{m}|10']) - np.array(B['held'][f'{v}|library|10'])
        print(f'{v:6s} {m} minus library, share held, 5/50/95: ' + '  '.join(c + ' ' + '/'.join(f'{q:+.2f}' for q in np.percentile(D[:, i], [5, 50, 95])) for i, c in enumerate(B['columns'])))
