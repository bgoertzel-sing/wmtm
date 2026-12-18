#!/usr/bin/env python3
"""WP4 reruns of two flag-off identity replays that had kept only a whole-output hash (totals only).

    python3 experiments/wp4/rerun_identity.py RERUN_DIR > rows.csv

RERUN_DIR holds the outputs of the reruns (commands in results/wp4/README.md, section Reruns):
  m05_915bc8c.json, m05_c88abb2.json   reports/t-2026-11-26-wmtm-m05-eviction/tools/flagoff_replay.py on base and branch
  m09_915bc8c.json, m09_8c8d656.json   the M-09 branch's tools/flagoff_recall_replay.py (DUMP=...) on base and branch
Both are synthetic and seeded (no parse, no LLM, no note text).  A case is one seed (M-05) or one recall (M-09); its
outcome is 1 if the branch's output for it equals the base's.  The base rows are 1 by definition.
"""
import csv, hashlib, json, os, sys
from collections import defaultdict

COLS = 'history,feature,step,version,commit,flags,case_group,case_id,conversation,outcome,k,n,granularity,source,source_sha256'.split(',')


def sha(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def main(d):
    w = csv.DictWriter(sys.stdout, COLS); w.writeheader()
    # M-05: one line per (seed, step); a case is a seed
    A, B = (json.load(open(os.path.join(d, f'm05_{c}.json'))) for c in ('915bc8c', 'c88abb2'))
    by = lambda X: {s: [x for x in X if x[0] == s] for s in sorted({x[0] for x in X})}
    a, b = by(A), by(B)
    for step, (v, c, X) in enumerate((('base-915bc8c', '915bc8c', a), ('m05-c88abb2-f0', 'c88abb2', b))):
        src = f'rerun:m05_{c}.json'
        for s in sorted(a):
            o = int(X.get(s) == a[s])
            w.writerow(dict(history='m05-flagoff-synthetic-200', feature='M-05', step=step, version=v, commit=c, flags='', case_group='all',
                            case_id=f'seed{s}', conversation='', outcome=o, k=o, n=1, granularity='per_case', source=src, source_sha256=sha(os.path.join(d, f'm05_{c}.json'))))
    # M-09: one line per recall (query index, argument set)
    A, B = (json.load(open(os.path.join(d, f'm09_{c}.json'))) for c in ('915bc8c', '8c8d656'))
    key = lambda x: f"q{x[0]}-{'tuned' if x[1] else 'plain'}"
    a = {key(x): x for x in A}
    for step, (v, c, X) in enumerate((('base-915bc8c', '915bc8c', A), ('m09-8c8d656-off', '8c8d656', B))):
        X = {key(x): x for x in X}; src = f'rerun:m09_{c}.json'
        for i in sorted(a):
            o = int(X.get(i) == a[i])
            w.writerow(dict(history='m09-flagoff-recall-identity', feature='M-09', step=step, version=v, commit=c, flags='', case_group='all',
                            case_id=i, conversation='', outcome=o, k=o, n=1, granularity='per_case', source=src, source_sha256=sha(os.path.join(d, f'm09_{c}.json'))))


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
