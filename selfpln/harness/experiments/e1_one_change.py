#!/usr/bin/env python3
"""Experiment 1.  One change, one skill: what does the agent still know about itself?

    python3 experiments/e1_one_change.py runs PETTA_ROOT LIBRARY [draws per change, default 40] [ledger file]

The skill is "a note that the question needs is in view".  v0 is the agent on the default flags, the other version the one
that has been running for 40 turns or more with one flag changed.  The evidence comes from 12 conversations drawn at random:
200 old cases of v0, 200 cases on which both were run side by side, and 20 cases that somebody judged.  The library answers,
the forecast goes into the ledger, and only then is it compared with the other 12 conversations.
"""
import os, sys
import numpy as np
from collect import START, TURNS, load
from selfpln_wmtm import truth as tv
from selfpln_wmtm.agent import CHANGES
from selfpln_wmtm.ledger import Ledger, show
from selfpln_wmtm.library import Library, being, holds, link, on_changed

S = 'in-view'


def main(runs, petta, library, draws=40, ledger='results/e1_ledger.jsonl'):
    RR = load(runs); C = [(r, i, n) for r in RR for i in range(START + 40, TURNS) for n in r['needed'].get(r['topics'][i], [])]
    conv = np.array([r['seed'] for r, _, _ in C]); seeds = sorted(set(conv)); half = len(seeds) // 2
    old = np.array([n in r['base'][i] for r, i, n in C]); new = {w: np.array([n in r['running'][w][i] for r, i, n in C]) for w in CHANGES}
    rng, todo = np.random.default_rng(20261217), []
    for w in CHANGES:
        for d in range(draws):
            mix = rng.permutation(seeds); inside = np.isin(conv, mix[:half]); E, out = np.flatnonzero(inside), ~inside
            a, b, j = rng.choice(E, 200), rng.choice(E, 200), rng.choice(E, 20); ch = b[new[w][b] != old[b]][:20]; v, N = w, len(todo)
            record, side = holds('v0', S, old[a].sum(), 200, f'old-{N}'), link(v, 'v0', S, (new[w][b] == old[b]).sum(), 200, f'side-{N}')
            changed = [on_changed(v, 'v0', S, new[w][ch].sum(), len(ch), f'changed-new-{N}'), on_changed('v0', v, S, old[ch].sum(), len(ch), f'changed-old-{N}')] if len(ch) else []
            tests = holds(v, S, new[w][j].sum(), 20, f'tests-{N}')
            todo.append((w, int(new[w][out].sum()), int(out.sum()), {
                'old record kept': ([record], being('v0', S), 0), 'new record': ([tests], being(v, S), 20), 'Crossing': ([record, side], being(v, S), 0),
                'Retest': ([record, side] + changed, being(v, S), len(ch)), 'Retest and new record': ([record, side, tests] + changed, being(v, S), 20 + len(ch))},
                tv.cases(tv.count((new[w][b] == old[b]).sum(), 200), tv.count(old[a].sum(), 200), tv.count(new[w][ch].sum(), len(ch))), len(ch)))
    questions = [(kb, q) for *_, M, _, _ in todo for kb, q, _ in M.values()]; print(len(questions), 'questions to the library', flush=True)
    answers = iter(Library(petta, library).ask(questions))
    if os.path.exists(ledger): sys.exit(f'{ledger} exists; forecasts are never overwritten, so give another name')
    L, due = Ledger(ledger), []
    for w, k, n, M, first, judged in todo:
        for m, (_, q, j) in M.items():
            x = next(answers); due.append((L.commit('e1', m, w, q, x and x.truth, x.evidence if x else (), j, change=w), k, n))
        due.append((L.commit('e1', 'Retest of library 1.0', w, being(w, S), first, (), judged, change=w, note='computed in Python'), k, n))
    for i, k, n in due: L.settle(i, k, n, 'the other 12 conversations')
    show(Ledger(ledger).settled(), within='change')
    print('\n   the old version had the note in view in %.2f of all cases, and in %.2f to %.2f of those on which a change made a difference' % (
        old.mean(), min(old[new[w] != old].mean() for w in CHANGES), max(old[new[w] != old].mean() for w in CHANGES)))


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(*sys.argv[1:4], *map(int, sys.argv[4:5]), *sys.argv[5:6])
