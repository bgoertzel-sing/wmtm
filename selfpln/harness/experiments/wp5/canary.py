#!/usr/bin/env python3
"""Sanity gate for e4_decisions (known answers, the same code path as the run, synthetic cases instead of WMTM runs).
Every setting is given the same cases as the defaults, except that settings with context_rank = False lose every note.
Known answers: changes that turn context_rank off are bad and must be taken back; changes that leave it as it is are neutral and
must be kept (by the policy, with no wrong decision on them)."""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e4_decisions as e
from selfpln_wmtm.library import Library

petta, lib, seasons = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]] or [0]
rng = np.random.default_rng(1); conv = np.repeat(e.CONVS, 40); base = rng.random(conv.size) < .3
O = {k: (np.zeros_like(base) if json.loads(k).get('context_rank') is False else base.copy()) for k in e.settings()}
L = Library(petta, lib); bad = 0
for s in seasons:
    R = [r for r in e.season_table(s, O, conv, False, L) if r['method'] == 'policy']
    assert len(R) == e.CHANGES, len(R)
    for r in R:
        if r['keep'] != r['good']: bad += 1; print('WRONG', s, r['v'], r['good'], r['keep'], round(r['truth'], 3), round(r['truth_prev'], 3), r['lo'], r['hi'])
    print('season', s, 'bad changes', sum(not r['good'] for r in R), 'kept good', sum(r['keep'] and r['good'] for r in R),
          'coverage', np.mean([r['covered'] for r in R]))
print('CANARY', 'PASS' if bad == 0 else f'FAIL ({bad} wrong decisions)')
