#!/usr/bin/env python3
"""WP1.  Experiment 2 (document 6.2) on frozen real stretches, with the rivals the harness has (pre-registration b8170d9).

    python3 experiments/wp1_e2_real.py COLLECT_DIR PETTA_ROOT LIBRARY OUT_JSON [--stratum all|exact|rebuilt] [--splits 100]

X[j]: for stretch j, asked turns x labelled pairs, True if the note came up on the asked copy (wp1_collect_real.py).
Z[j]: same shape, True if the note was in the store.  Same computation as e2_time.main, with the stretch as the
conversation: laws learned on half the stretches, tested on the other half; holds counted every case (secondary) and by
stretch (A.8, primary).  Single-note forecasts 60 turns ahead vs the rivals, with the 5th percentile over splits of the
difference to each rival.  OUT_JSON holds counts and rates only.
"""
import argparse, glob, gzip, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.by_unit import by_unit
from selfpln_wmtm.ledger import holds as within
from selfpln_wmtm.library import Library, being, sentence

STEP, LAGS, EXACT = 3, (3, 15, 30, 60), ('s-20261028', 's-20261117')


def load(folder, stratum):
    X, Z, names = [], [], []
    for p in sorted(glob.glob(folder + '/s-*.json.gz')):
        with gzip.open(p, 'rt') as f: R = json.load(f)
        nm = R['stretch']
        if stratum == 'exact' and nm not in EXACT or stratum == 'rebuilt' and nm in EXACT: continue
        if not R['pairs']: continue
        T = sorted(R['asked'], key=int)
        X.append(np.array([R['asked'][t] for t in T], bool)); Z.append(np.array([R['store_has'][t] for t in T], bool)); names.append(nm)
    return X, Z, names


def main():
    p = argparse.ArgumentParser(); [p.add_argument(a) for a in ('collect', 'petta', 'library', 'out')]
    p.add_argument('--stratum', default='all'); p.add_argument('--splits', type=int, default=100); o = p.parse_args()
    X, Z, names = load(o.collect, o.stratum); G = len(X)
    later = lambda d, yes, J: np.concatenate([X[j][d:][X[j][:-d] == yes] for j in J])
    rng, todo = np.random.default_rng(20261218), []; skipped = {}
    for s in range(o.splits):
        mix = rng.permutation(G); A, B = mix[:G // 2], mix[G // 2:]
        for lag in LAGS:
            d = lag // STEP
            for yes in (True, False):
                a, b = later(d, yes, A), later(d, yes, B)
                (ka, na), (kb, nb) = by_unit([later(d, yes, [j]) for j in A]), by_unit([later(d, yes, [j]) for j in B])
                M = 'came-up' if yes else '(Not came-up)'; law = being('v0', f'(Implication {M} later-{lag})')
                if not a.size or not na: skipped[f'{lag}-{"yes" if yes else "no"}'] = skipped.get(f'{lag}-{"yes" if yes else "no"}', 0) + 1; continue   # no learning cases in half A: stv(.,0), entered as cannot say (as E1, rework 1)
                todo.append((lag, yes, a, b, (kb, nb), [([sentence(law, int(a.sum()), a.size, f'asked-{s}')], law), ([sentence(law, ka, na, f'asked-{s}')], law)]))
    ans = iter(Library(o.petta, o.library).ask([q for *_, Q in todo for q in Q])); R = {}
    for lag, yes, a, b, (kb, nb), _ in todo:
        x1, x2 = next(ans), next(ans)
        if x1 is None or x2 is None or x1.truth is None or x2.truth is None: sys.exit(f'sanity gate 2: no library answer for law {lag}/{yes}')
        raw, eff = x1.truth, x2.truth
        R.setdefault(f'{lag}-{"yes" if yes else "no"}', []).append((float(b.mean()) if b.size else None,
            bool(within(raw, int(b.sum()), b.size)) if b.size else None, bool(within(eff, round(kb), round(nb))) if round(nb) else None))
    laws = {k: dict(later_rate=float(np.mean([x[0] for x in v if x[0] is not None])),
                    held_every_case=float(np.mean([x[1] for x in v if x[1] is not None])),
                    held_by_stretch=float(np.mean([x[2] for x in v if x[2] is not None]))) for k, v in R.items()}
    d = 60 // STEP; names_r = ('base rate', 'in store now', 'came up now + 60-turn law', 'came up now + 3-turn chain'); S = {k: [] for k in names_r}
    step = later(1, True, range(G)).mean()
    for s in range(o.splits):
        mix = rng.permutation(G); A, B = mix[:G // 2], mix[G // 2:]
        now, after, had = (np.concatenate([f(j).ravel() for j in B]) for f in (lambda j: X[j][:-d], lambda j: X[j][d:], lambda j: Z[j][:-d]))
        base = np.concatenate([X[j].ravel() for j in A]).mean()
        g = lambda m: (lambda v: v.mean() if v.size else base)(np.concatenate([X[j][d:][Z[j][:-d] == m] for j in A]))
        y, n = ((lambda v: v.mean() if v.size else base)(later(d, m, A)) for m in (True, False))   # empty half: base rate, as g()
        for k, pr in zip(S, (np.full(now.size, base), np.where(had, g(True), g(False)), np.where(now, y, n), np.where(now, step**d, n))):
            pr = np.clip(pr, 1e-6, 1 - 1e-6); S[k].append(float(np.log(np.where(after, pr, 1 - pr)).mean()))
    single = names_r[2]; margin = {k: dict(mean=float(np.mean(np.array(S[single]) - S[k])), p5=float(np.percentile(np.array(S[single]) - S[k], 5)))
                                   for k in names_r if k != single}
    held = np.mean([v['held_by_stretch'] for v in laws.values()])
    res = dict(stratum=o.stratum, stretches=names, splits=o.splits, laws=laws, log_score={k: float(np.mean(v)) for k, v in S.items()},
               margin_vs_rivals=margin, laws_held_by_stretch=float(held), cannot_say_splits=skipped,
               passes=bool(held >= .85 and all(m['p5'] > 0 for m in margin.values())))
    json.dump(res, open(o.out, 'w'), indent=1); print(json.dumps({k: res[k] for k in ('laws_held_by_stretch', 'margin_vs_rivals', 'passes')}))


if __name__ == '__main__': main()
