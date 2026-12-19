#!/usr/bin/env python3
"""WP1 A4: rates per stretch and their spread (pre-registration 'Reported per stretch'), rule A only (Amendment 1).

    python3 experiments/wp1_rates_real.py COLLECT_DIR OUT_JSON

Per stretch: n rule-A cases (turn >= 70, unique (turn, note)), v0 in-view rate (labelled note shown on the base run),
per change: in-view rate on the copy and same-as-base rate.  Spread over stretches with n >= 1: min, max, unweighted SD
and DerSimonian-Laird between-stretch tau.  Counts and rates only.
"""
import json, sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import wp1_e1_real as m


def spread(k, n):
    k, n = np.array(k, float), np.array(n, float); keep = n > 0; k, n = k[keep], n[keep]
    if not len(n): return None
    p = k / n; out = {'stretches': int(len(n)), 'min': float(p.min()), 'max': float(p.max()),
                      'pooled': float(k.sum() / n.sum()), 'sd': float(p.std(ddof=1)) if len(n) > 1 else None}
    v = np.clip(p * (1 - p), 0.25 / n.max(), None) / n; w = 1 / v; mu = (w * p).sum() / w.sum()
    Q = (w * (p - mu) ** 2).sum(); C = w.sum() - (w ** 2).sum() / w.sum()
    out['tau_DL'] = float(np.sqrt(max(0.0, (Q - (len(n) - 1)) / C))) if len(n) > 1 and C > 0 else None
    return out


def main():
    folder, out = sys.argv[1], sys.argv[2]
    U, old, new = m.cases(folder, 'A', 'all')
    names = sorted(set(U.tolist())); per = {}
    for s in names:
        i = U == s; r = {'n': int(i.sum()), 'stratum': 'exact' if s in m.EXACT else 'rebuilt',
                         'v0_in_view': [int(old[i].sum()), int(i.sum())], 'change': {}}
        for w in m.CHANGES:
            r['change'][w] = {'in_view': [int(new[w][i].sum()), int(i.sum())],
                              'same_as_base': [int((new[w][i] == old[i]).sum()), int(i.sum())]}
        per[s] = r
    sp = {'v0_in_view': spread(*zip(*[per[s]['v0_in_view'] for s in names]))}
    for w in m.CHANGES:
        sp[w] = {k: spread(*zip(*[per[s]['change'][w][k] for s in names])) for k in ('in_view', 'same_as_base')}
    json.dump({'rule': 'A', 'from_turn': m.FROM, 'cases': int(len(U)), 'per_stretch': per, 'spread': sp},
              open(out, 'w'), indent=1, sort_keys=True)
    print('cases', len(U), 'stretches', {s: per[s]['n'] for s in names})
    print('v0', {s: per[s]['v0_in_view'] for s in names}, sp['v0_in_view'])


if __name__ == '__main__':
    main()
