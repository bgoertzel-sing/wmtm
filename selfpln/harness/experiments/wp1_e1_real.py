#!/usr/bin/env python3
"""WP1.  Experiment 1 (document 6.1) on frozen real stretches, counted two ways (pre-registration b8170d9).

    python3 experiments/wp1_e1_real.py COLLECT_DIR PETTA_ROOT LIBRARY LEDGER_DIR OUT_JSON --rule A|AB [--stratum all|exact|rebuilt] [--draws 100]

Cases: (stretch, turn >= 70, labelled note of that turn), empty-reply turns already excluded by wp1_collect_real.py.
old = note shown on the base run, new[w] = shown on the copy running change w since turn 30.
Each draw: stretches split 6/6 (evidence/outcome), evidence drawn as e1_one_change.py does (200 old, 200 side by side,
up to 20 changed, 20 judged).  Two ledgers: 'script' = (Counted k 200) as e1_one_change.py; 'by_stretch' = every count
replaced by its A.8 n_eff over the evidence stretches (selfpln_wmtm/by_unit.py).  Outcomes from the outcome stretches,
counted the same way as the ledger.  OUT_JSON holds counts and rates only.
"""
import argparse, gzip, glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.agent import CHANGES
from selfpln_wmtm.by_unit import by_unit
from selfpln_wmtm.ledger import Ledger, holds as within
from selfpln_wmtm.library import Library, being, holds, link, on_changed

S, FROM, EXACT = 'in-view', 70, ('s-20261028', 's-20261117')


def cases(folder, rule, stratum):
    U, old, new = [], [], {w: [] for w in CHANGES}
    for p in sorted(glob.glob(folder + '/s-*.json.gz')):
        with gzip.open(p, 'rt') as f: R = json.load(f)
        nm = R['stretch']
        if stratum == 'exact' and nm not in EXACT or stratum == 'rebuilt' and nm in EXACT: continue
        seen = set()
        for l in R['labels']:
            if l['turn'] < FROM or (rule == 'A' and l['kind'] != 'A') or (l['turn'], l['note']) in seen: continue
            seen.add((l['turn'], l['note'])); i = l['turn']
            U.append(nm); old.append(l['note'] in R['base'][i])
            for w in CHANGES: new[w].append(l['note'] in R['running'][w][str(i)])
    return np.array(U), np.array(old, bool), {w: np.array(v, bool) for w, v in new.items()}


def counted(x, unit, mode):
    """k, n for evidence x (bool array) from stretches unit, the way the mode counts."""
    if mode == 'script' or not len(x): return float(x.sum()), float(len(x))
    return by_unit([x[unit == u] for u in sorted(set(unit.tolist()))])


def main():
    p = argparse.ArgumentParser(); [p.add_argument(a) for a in ('collect', 'petta', 'library', 'ledgers', 'out')]
    p.add_argument('--rule', required=True, choices=('A', 'AB')); p.add_argument('--stratum', default='all')
    p.add_argument('--draws', type=int, default=100); p.add_argument('--seed', type=int, default=20261218); o = p.parse_args()
    U, old, new = cases(o.collect, o.rule, o.stratum); st = sorted(set(U.tolist())); half = len(st) // 2
    print(f'{len(old)} cases from {len(st)} stretches (rule {o.rule}, {o.stratum})', flush=True)
    rng, todo = np.random.default_rng(o.seed), []
    for w in CHANGES:
        for d in range(o.draws):
            mix = rng.permutation(st); inside = np.isin(U, mix[:half]); E, out = np.flatnonzero(inside), ~inside
            a, b, j = rng.choice(E, 200), rng.choice(E, 200), rng.choice(E, 20); ch = b[new[w][b] != old[b]][:20]
            for mode in ('script', 'by_stretch'):
                N = f'{mode}-{w}-{d}'; ko, no = counted(old[a], U[a], mode); ks, ns = counted(new[w][b] == old[b], U[b], mode)
                kt, nt = counted(new[w][j], U[j], mode)
                ev = [holds('v0', S, ko, no, f'old-{len(todo)}'), link(w, 'v0', S, ks, ns, f'side-{len(todo)}')]
                chg = []
                if len(ch):
                    kn, nn = counted(new[w][ch], U[ch], mode); kc, nc = counted(old[ch], U[ch], mode)
                    chg = [on_changed(w, 'v0', S, kn, nn, f'changed-new-{len(todo)}'), on_changed('v0', w, S, kc, nc, f'changed-old-{len(todo)}')]
                tests = holds(w, S, kt, nt, f'tests-{len(todo)}')
                k, n = counted(new[w][out], U[out], mode)
                todo.append((mode, w, d, k, n, {'old record kept': ([ev[0]], being('v0', S)), 'new record': ([tests], being(w, S)),
                             'Crossing': (ev, being(w, S)), 'Retest': (ev + chg, being(w, S))}))
    Q = [q for *_, M in todo for q in M.values()]; print(len(Q), 'questions to the library', flush=True)
    A = iter(Library(o.petta, o.library).ask(Q)); res = {}
    os.makedirs(o.ledgers, exist_ok=True); Ls = {}
    for mode, w, d, k, n, M in todo:
        L = Ls.setdefault(mode, Ledger(os.path.join(o.ledgers, f'e1_{o.rule}_{o.stratum}_{mode}.jsonl')))
        for m, (_, q) in M.items():
            x = next(A); T = x and x.truth
            kk, nn = (int(k), int(n)) if mode == 'script' else (round(k), round(n))      # as e1 / e2_time.py settle; the ledger stores exactly what is judged (review 1 F2)
            i = L.commit('wp1-e1', m, w, q, T, x.evidence if x else (), 0, change=w); L.settle(i, kk, nn, 'outcome stretches')
            if T is None:
                if m == 'Retest': sys.exit(f'sanity gate 2: library gave no answer for Retest ({mode}, {w}, draw {d}); unit refused')
                continue
            assert 0 <= T[1] < 1, ('sanity gate 2: confidence out of range', mode, w, m, T)
            r = res.setdefault(mode, {}).setdefault(w, {}).setdefault(m, [])
            if T[1] == 0: r.append(('cannot-say', None)); continue   # stv(.,0) = no information, by library design: entered as cannot say (table 11; review 1)
            lo, hi = tv.interval(T); r.append((bool(within(T, kk, nn)) if nn else None, hi - lo))
    summ = {}
    for mode, R in res.items():
        per = {w: {m: dict(held=float(np.mean([h for h, _ in v if h not in (None, 'cannot-say')] or [np.nan])),
                           width=float(np.mean([x for _, x in v if x is not None] or [np.nan])), n=len(v),
                           cannot_say=sum(h == 'cannot-say' for h, _ in v))
                   for m, v in M.items()} for w, M in R.items()}
        cover = float(np.mean([per[w]['Retest']['held'] for w in per])); worst = min(per, key=lambda w: per[w]['Retest']['held'])
        ratio = float(np.mean([per[w]['Retest']['width'] for w in per]) / np.mean([per[w]['new record']['width'] for w in per]))
        summ[mode] = dict(per_change=per, cover=cover, worst=worst, worst_held=per[worst]['Retest']['held'], width_ratio=ratio,
                          passes=cover >= .85 and per[worst]['Retest']['held'] >= .80 and ratio <= 2 / 3)
        print(mode, 'cover %.3f worst %s %.3f width ratio %.3f passes %s' % (cover, worst, per[worst]['Retest']['held'], ratio, summ[mode]['passes']))
    json.dump(dict(rule=o.rule, stratum=o.stratum, cases=int(len(old)), stretches=st, draws=o.draws, seed=o.seed, result=summ), open(o.out, 'w'), indent=1)


if __name__ == '__main__': main()
