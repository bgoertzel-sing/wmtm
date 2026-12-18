#!/usr/bin/env python3
"""Known-answer checks of selfpln_wmtm/by_unit.py (WP1).  python3 tests/test_by_unit.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments'))
from selfpln_wmtm.by_unit import by_unit, both_ways
# 1. identical rates in every unit: tau = 0, the cases are worth n
g = [np.array([1, 0] * 10, bool)] * 12; k, n = by_unit(g); assert n == 240 and k == 120, (k, n)
# 2. units that differ completely (all-yes vs all-no): n_eff falls to about G
g = [np.ones(20, bool)] * 6 + [np.zeros(20, bool)] * 6; k, n = by_unit(g)
tau2 = .25 * 12 / 11 - .25 / 20; want = .25 / (.25 / 240 + tau2 / 12); assert abs(n - want) < 1e-3 and abs(n - 11) < 1e-3 and k == round(.5 * n, 3), (k, n, want)
# 3. same numbers as e2_time.by_conversation on random groups
from e2_time import by_conversation
rng = np.random.default_rng(1)
for _ in range(200):
    G = [rng.random(rng.integers(5, 40)) < rng.random() for _ in range(12)]
    assert by_unit(G) == by_conversation(G), (by_unit(G), by_conversation(G))
# 4. both_ways keeps the script's count unchanged
r = both_ways([1, 1, 0, 0, 1, 0], ['a', 'a', 'a', 'b', 'b', 'b']); assert r['as_counted'] == (3, 6)
print('by_unit: 4 checks passed')
