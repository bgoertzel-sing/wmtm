#!/usr/bin/env python3
"""Review 1 note: distinct cases (and stretches) behind each 200-case evidence draw of wp1_e1_real.py.
Replays the same rng sequence (seed, permutation, choice 200/200/20 per change x draw); no PeTTa.  Counts only."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from wp1_e1_real import cases, CHANGES
res = {}
for s in ('all', 'exact', 'rebuilt'):
    U, old, new = cases(sys.argv[1], 'A', s); st = sorted(set(U.tolist())); half = len(st) // 2
    rng = np.random.default_rng(20261218); da, db, ns = [], [], []
    for w in CHANGES:
        for d in range(100):
            mix = rng.permutation(st); inside = np.isin(U, mix[:half]); E = np.flatnonzero(inside)
            a, b, j = rng.choice(E, 200), rng.choice(E, 200), rng.choice(E, 20)
            da.append(len(set(a.tolist()))); db.append(len(set(b.tolist()))); ns.append(len(set(U[a].tolist())))
    q = lambda v: dict(min=int(min(v)), median=float(np.median(v)), max=int(max(v)))
    res[s] = dict(cases=len(U), stretches=len(st), evidence_stretches_per_draw=half,
                  distinct_cases_old_200=q(da), distinct_cases_side_200=q(db), distinct_stretches_old_200=q(ns))
    print(s, json.dumps(res[s]))
json.dump(res, open(sys.argv[2], 'w'), indent=1, sort_keys=True)
