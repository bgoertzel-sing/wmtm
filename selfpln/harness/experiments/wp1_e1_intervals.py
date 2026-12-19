#!/usr/bin/env python3
"""WP1 A3: stretch-resampled intervals for E1 from the committed ledgers (counts only).

    python3 experiments/wp1_e1_intervals.py LEDGER_DIR OUT_JSON

Each E1 draw re-splits the stretches into evidence/outcome halves (wp1_e1_real.py), so the spread of the per-draw
Retest cover over the draws is the stretch-resampled interval.  Per ledger: cover per draw = mean over changes of
'held' for Retest in that draw (draws where every change has an outcome n >= 1); rebuilt ledgers included since rework 1 (Retest stv(.,0) counted as cannot-say, not judged). Reported 2.5/50/97.5 percentiles over those draws, plus the per-change held rate (mean only).
"""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm.ledger import holds as within


def load(p):
    F, O = {}, {}
    for l in open(p):
        r = json.loads(l)
        if r['kind'] == 'forecast': F[r['id']] = r
        elif r['kind'] == 'outcome': O[r['id']] = r
    return F, O


def main():
    d, out = sys.argv[1], sys.argv[2]; res = {}
    for p in sorted(glob.glob(d + '/e1_A_*.jsonl')):           # rework 1: rebuilt included; stv(.,0) = cannot-say, not judged
        F, O = load(p); per = {}; draw = {}; cs = 0
        for i in sorted(F):
            f = F[i]
            if f['method'] != 'Retest' or f['truth'] is None or i not in O: continue
            w = f['change']; k = draw.setdefault(w, 0); draw[w] += 1
            if f['truth'][1] == 0: cs += 1; continue
            o = O[i]; kk, nn = round(o['k']), round(o['n'])
            if nn: per.setdefault(w, {})[k] = bool(within(tuple(f['truth']), kk, nn))
        name = os.path.basename(p)[:-6]
        ds = sorted(set.intersection(*[set(v) for v in per.values()])) if per else []
        cov = [float(np.mean([per[w][x] for w in per])) for x in ds]
        q = lambda a: [float(v) for v in np.percentile(a, [2.5, 50, 97.5])] if len(a) else None
        res[name] = {'draws_complete': len(ds), 'changes': len(per), 'retest_cannot_say': cs,
                     'cover_mean': float(np.mean(cov)) if cov else None, 'cover_draw_pct_2.5_50_97.5': q(cov),
                     'held_per_change': {w: float(np.mean(list(v.values()))) for w, v in per.items()}}
        print(name, {k: v for k, v in res[name].items() if k != 'held_per_change'})
    json.dump(res, open(out, 'w'), indent=1, sort_keys=True)


if __name__ == '__main__': main()
