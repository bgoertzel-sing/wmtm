#!/usr/bin/env python3
"""Experiment 3, first part.  The version history of E-07 as a test of what the library concludes.

    python3 experiments/e3_history.py /path/to/wmtm-main PETTA_ROOT LIBRARY

E-07 lets a later note correct an earlier one.  Four versions of it were run on the same 30 natural and 30 constructed
("shaped") pairs of notes, and the repo has the result for every pair.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.library import Library, being, holds, link, on_changed

HISTORY = (('e07-v2', 'e72e3f3', 'experiments/m04e07_v2/results/v2_analysis.json', 'e07v2', None),
           ('e07-v2a', '00a441c', 'experiments/m04e07_v2/results/rw1_analysis.json', 'e07v2', 'meant to touch one or two shaped pairs'),
           ('e07-v2b', '69b4f26', 'experiments/m04e07_v2/results/rw2_analysis.json', 'e07v2', 'puts a lost filter back'),
           ('e07-v3', '0aaa0ad', 'experiments/m04e07_v3/results/rw1_analysis.json', 'e07v3', 'an ablation had named C52 and SC03 SC08 SC15 SC43 SC53 as gains'))


def main(repo, petta, library):
    R = {}
    for v, commit, path, arm, _ in HISTORY:
        with open(f'{repo}/{path}') as f: A = json.load(f)['pairs'][arm]
        R[v] = {g: {p: x[0] for p, x in A[g + '.current_right']['by_pair'].items()} for g in ('natural', 'shaped')}
    todo = []
    for (v, *_), (w, commit, *_, note) in zip(HISTORY, HISTORY[1:]):
        print(f'{w} ({commit}): {note}')
        for g in ('natural', 'shaped'):
            x, y = R[v][g], R[w][g]; lost, won = sorted(p for p in x if x[p] and not y[p]), sorted(p for p in x if y[p] and not x[p]); n, c = len(x), len(lost) + len(won)
            print(f'   {g:8s} {sum(x.values()):2d} of {n} right before, {sum(y.values()):2d} after: lost {len(lost)}, gained {len(won)}' + (f' ({" ".join(won)})' if 0 < len(won) < 6 else ''))
            # as if the old record, the comparison and the verdicts were three separate samples
            kb = [holds(v, g, sum(x.values()), n, 'record-1'), link(w, v, g, n - c, n, 'side-1')] + ([on_changed(w, v, g, len(won), c, 'changed-new-1'), on_changed(v, w, g, len(lost), c, 'changed-old-1')] if c else [])
            todo.append((w, g, sum(y.values()), n, tv.cases(tv.count(n - c, n), tv.count(sum(x.values()), n), tv.count(len(won), c)), (kb, being(w, g))))
    # the contract under which v3 went live: at least 15 of 30 natural and 18 of 30 shaped pairs
    contract = ['(Contract e07-shaped 0.6)', '(Sentence ((Implication (Being e07-v3) (Passes e07-shaped)) (stv 0.6 1.0)) (canary-1))',
                '(Sentence ((Implication (Being next) (As e07-v3 (Passes e07-shaped))) (stv 0.9666667 1.0)) (side-2))']
    A = Library(petta, library).ask([q for *_, q in todo] + [(contract, being('e07-v3', 'e07-shaped')), (contract, being('next', 'e07-shaped'))])
    print('\nWhat the library says if it is given the counts as three separate samples, and what library 1.0 said')
    for (w, g, k, n, first, _), a in zip(todo, A): lo, hi = tv.interval(a.truth); print(f'   {w:8s} {g:8s} {tv.mean(a.truth):.2f} [{lo:.2f}, {hi:.2f}]   library 1.0: {tv.mean(first):.2f} [{tv.interval(first)[0]:.2f}, {tv.interval(first)[1]:.2f}]   counted: {k / n:.2f}')
    print('\nThe pass line of v3 on shaped pairs, 18 of 30, is what v3 scored, so there is no margin.')
    print('   Is e07-v3 known to meet it?', 'yes' if A[-2] else 'no', '  And a next version that changes one pair?', 'yes' if A[-1] else 'no: run the canary again')


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:4])
