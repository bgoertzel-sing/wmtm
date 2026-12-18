#!/usr/bin/env python3
"""Experiment 5, part 3 (WP6): the curve of agreement with the old self, with intervals, read from the ledger.

    python3 experiments/wp6/e5_back_curve.py results/wp6/part3_ledger.jsonl[.gz] results/wp6/part3_curve.csv

For each measure and time since the rollback (30-turn schedule, changes only): the mean over changes of the forecast's
90% interval (by conversation and plain), the mean agreement found on the test half, and how many intervals hold.  Then
the per-turn agreement of the curve file at a few times since the rollback.  Reads only what e5_back.py wrote.
"""
import csv, gzip, os, sys, tempfile
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..')]
import collect  # noqa: F401  (puts the harness on the path)
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import Ledger, holds


def read(path):
    if not path.endswith('.gz'): return Ledger(path)
    with gzip.open(path, 'rt') as f: text = f.read()
    tmp = tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False); tmp.write(text); tmp.close()
    try: return Ledger(tmp.name)
    finally: os.remove(tmp.name)


def main(ledger, curve):
    rows = [r for r in read(ledger).settled() if not r['control'] and r['schedule'] == 'back' and r['truth']]
    G = defaultdict(lambda: defaultdict(list))
    for r in rows: G[r['measure'], r['since']][r['method']].append(r)
    print('Agreement with the old self after 30 turns on a change, by time since the rollback (mean over changes, test half):')
    print(f'   {"measure":12s} {"since":>6s} {"changes":>7s} {"found":>6s}   {"90% by conversation":>19s} {"holds":>8s}   {"90% plain":>14s} {"holds":>8s}')
    for (m, s), d in sorted(G.items(), key=lambda z: (z[0][0], int(z[0][1].split('-')[0]))):
        out = f'   {m:12s} {s:>6s} {len(d["link, by conversation"]):7d} {sum(r["outcome_cases"][0] / r["outcome_cases"][1] for r in d["link, by conversation"]) / len(d["link, by conversation"]):6.3f}'
        for meth in ('link, by conversation', 'link, plain'):
            R = d[meth]; I = [tv.interval(r['truth']) for r in R]; h = sum(holds(r['truth'], r['k'], r['n']) for r in R)
            out += f'   [{sum(i[0] for i in I) / len(I):.3f}, {sum(i[1] for i in I) / len(I):.3f}] {h:3d} of {len(R):2d}'
        print(out)
    A = defaultdict(lambda: [0, 0])
    with open(curve) as f:
        for x in csv.DictReader(f):
            if x['folder'] == 'runs' and x['schedule'] == 'back' and x['control'] == '0': A[x['measure'], int(x['since'])][0] += int(x['agree']); A[x['measure'], int(x['since'])][1] += int(x['cases'])
    print('\nPer turn since the rollback, all 14 changes and all 24 conversations pooled (runs, 30-turn schedule): agreement with the old self')
    S = (1, 2, 3, 5, 10, 20, 30, 40, 50, 60)
    print('   ' + f'{"since":12s}' + ''.join(f'{s:>7d}' for s in S))
    for m in ('shows', 'in-view', 'some-needed', 'on-subject'):
        print(f'   {m:12s}' + ''.join(f'{A[m, s][0] / A[m, s][1]:7.3f}' for s in S))


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:3])
