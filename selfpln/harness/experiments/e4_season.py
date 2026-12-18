#!/usr/bin/env python3
"""Experiment 4, first part.  A season of changes: what is known about the newest of many versions?

    python3 experiments/e4_season.py run /path/to/wmtm-main --versions 30 --conversations 24 --jobs 2 --out season
    python3 experiments/e4_season.py ask season PETTA_ROOT LIBRARY [draws, default 20] [ledger file]
    python3 experiments/e4_season.py choice season [draws, default 200]

Version 0 is the agent on the default flags.  Every further version differs from the one before in one flag, chosen at random,
so that good and bad changes pile up and are sometimes undone.  Each version goes through every conversation from the start.
Version 0 has been judged on 200 cases.  At every change the new version is run side by side with the old one on 200 cases, up
to 10 of the changed cases are judged for both, and 5 ordinary cases are judged, 25 verdicts at most.  All this comes from 12 of
the conversations.  Then the library is asked about the new version, with everything on record, and settled with the other 12.
"""
import argparse, glob, gzip, json, multiprocessing, os, random, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import agent as ag, truth as tv
from selfpln_wmtm.ledger import Ledger, show
from selfpln_wmtm.library import Library, being, holds, link, on_changed

FIRST, TURNS, S = 40, 120, 'in-view'
SPACE = {'recall_spread_add_pct': (10, 0, 25), 'recall_spread_fallback_pct': (0, 25, 50), 'recall_spread_seeds': ('turn', 'all'), 'recall_budget': (10, 5, 20),
         'recall_relevance_floor': (0.1, 0.0), 'context_max_items': (15, 8), 'context_min_request_items': (5, 2), 'context_rank': (True, False),
         'bounded_stimulus': (False, True), 'usefulness_signal': (False, True), 'request_item': (True, False)}        # the default comes first


def season(versions, seed=4):
    R, now, out = random.Random(seed), {k: v[0] for k, v in SPACE.items()}, [('the defaults', {})]
    for _ in range(versions - 1):
        k = R.choice(sorted(SPACE)); now = dict(now, **{k: R.choice([x for x in SPACE[k] if x != now[k]])})
        out.append((f'{k} = {now[k]}', {a: b for a, b in now.items() if b != SPACE[a][0]}))
    return out


def job(x):
    repo, seed, versions, out = x
    if 'wmtm.api' not in sys.modules: ag.setup(repo)
    conv, shown = ag.conversation(repo, seed), []
    for _, flags in season(versions):
        a = ag.Agent(conv); a.set_flags(flags); shown.append([a.turn(i) for i in range(TURNS)][FIRST:]); a.close()
    with gzip.open(f'{out}/season_{seed:03d}.json.gz', 'wt') as f: json.dump(dict(seed=seed, needed=conv['needed'], topics=[t['topic'] for t in conv['turns']][FIRST:], shown=shown), f)
    return seed


def ask(folder, petta, library, draws=20, ledger=None):
    RR = [json.load(gzip.open(p, 'rt')) for p in sorted(glob.glob(folder + '/season_*.json.gz'))]; V = len(RR[0]['shown']); names = season(V)
    C = [(r, i, n) for r in RR for i, t in enumerate(r['topics']) for n in r['needed'].get(str(t), [])]; conv = np.array([r['seed'] for r, _, _ in C])
    O = np.array([[n in r['shown'][v][i] for r, i, n in C] for v in range(V)]); rate = O.mean(1); seeds = sorted(set(conv)); rng = np.random.default_rng(20261217)
    print(f'{len(RR)} conversations, {V} versions; the rate at which needed notes are in view:')
    for v in range(V): print(f'   v{v:<3d} {rate[v]:.3f}   ' + ('' if v == 0 else f'changed on {(O[v] != O[v - 1]).mean():.3f} of cases   ') + names[v][0])
    todo = []
    for d in range(draws):
        mix = rng.permutation(seeds); inside = np.isin(conv, mix[:len(seeds) // 2]); E, out = np.flatnonzero(inside), ~inside; pick = lambda n: rng.choice(E, n)
        a = pick(200); full, light = [[holds('v0', S, O[0][a].sum(), 200, f'old-{d}000')]] * 2; k_all, n_all = O[0][a].sum(), 200
        for v in range(1, V):
            b, t, j, e, old = pick(200), pick(5), pick(25), f'{d}{v:03d}', f'v{v - 1}'; ch = b[O[v][b] != O[v - 1][b]][:10]
            side = link(f'v{v}', old, S, (O[v][b] == O[v - 1][b]).sum(), 200, f'side-{e}'); light = light + [side]
            full = full + [side, holds(f'v{v}', S, O[v][t].sum(), 5, f'tests-{e}')] + ([on_changed(f'v{v}', old, S, O[v][ch].sum(), len(ch), f'changed-new-{e}'), on_changed(old, f'v{v}', S, O[v - 1][ch].sum(), len(ch), f'changed-old-{e}')] if len(ch) else [])
            k_all, n_all = k_all + O[v][t].sum(), n_all + 5; q = being(f'v{v}', S)
            todo.append((d, v, int(O[v][out].sum()), int(out.sum()), {'library, 25 verdicts per change': (full, q), 'library, links only': (light, q)},
                         {'new record of 25 each time': (tv.count(O[v][j].sum(), 25), 25), 'one record, versions ignored': (tv.count(k_all, n_all), 5)}, 5 + 2 * len(ch)))
    path = ledger or folder + '/e4_ledger.jsonl'
    if os.path.exists(path): sys.exit(f'{path} exists; forecasts are never overwritten, so give another name')
    L = Library(petta, library); answers = iter(L.ask([q for *_, Q, _, _ in todo for q in Q.values()], batch=20))
    book, due, mean, steps = Ledger(path), [], {}, []
    for d, v, k, n, Q, plain, judged in todo:
        for m, (_, q) in Q.items():
            x = next(answers); due.append((book.commit('e4', m, f'v{v}', q, x and x.truth, x.evidence if x else (), judged if 'verdicts' in m else 0, version=v), k, n)); mean[m, d, v] = tv.mean(x.truth) if x else .5
            if 'verdicts' in m: steps.append(x.steps)
        for m, (T, j) in plain.items(): due.append((book.commit('e4', m, f'v{v}', being(f'v{v}', S), T, (), j, version=v), k, n)); mean[m, d, v] = tv.mean(T)
    for i, k, n in due: book.settle(i, k, n, 'the other conversations')
    print(f'\nHow often 90% intervals hold for the newest version, over {draws} draws of the evidence (worst: of the {V - 1} versions)'); show(book.settled(), within='version')
    print(f'   the library took {np.mean(steps):.1f} steps on average, at most {max(steps)}')
    bad = [v for v in range(2, V) if rate[v] < rate[v - 1] - .03]; fine = [v for v in range(2, V) if rate[v] > rate[v - 1] - .01]
    print(f'\nChanges that cost 0.03 or more ({len(bad)}: {", ".join(f"v{v}" for v in bad)}): how often the credence falls by 0.015 or more; and how often it does at the {len(fine)} changes that cost less than 0.01')
    for m in dict.fromkeys(m for m, _, _ in mean):
        f = lambda vs: np.mean([mean[m, d, v] < mean[m, d, v - 1] - .015 for d in range(draws) for v in vs]); print(f'   {m:34s} {f(bad):.2f}   {f(fine):.2f}')


def choice(folder, draws=200):
    """Which of two proofs to believe, Retest or Crossing, when they rest on overlapping evidence?  Done in Python, with the
    truth functions of the library, since the question is about the choice and not about the chaining."""
    RR = [json.load(gzip.open(p, 'rt')) for p in sorted(glob.glob(folder + '/season_*.json.gz'))]; V = len(RR[0]['shown'])
    C = [(r, i, n) for r in RR for i, t in enumerate(r['topics']) for n in r['needed'].get(str(t), [])]; conv = np.array([r['seed'] for r, _, _ in C])
    O = np.array([[n in r['shown'][v][i] for r, i, n in C] for v in range(V)]); seeds = sorted(set(conv)); rng = np.random.default_rng(5)
    from selfpln_wmtm.ledger import holds as ok
    rules = {'always Retest': lambda R, X: R, 'the more confident': lambda R, X: R if R[1] >= X[1] else X,
             'the narrower': lambda R, X: R if tv.dev(R) <= tv.dev(X) else X, 'always Crossing': lambda R, X: X}
    print(f'{len(RR)} conversations, {V} versions, {draws} draws.  How often 90% intervals for the newest version hold (worst: of the {V - 1} versions)')
    print(f'   {"judged":>6s}  {"which proof":20s} {"holds":>6s} {"worst":>6s} {"bias":>7s} {"width":>6s}')
    for judged in (3, 10, 20):
        res = {m: [[] for _ in range(V)] for m in rules}
        for d in range(draws):
            mix = rng.permutation(seeds); inside = np.isin(conv, mix[:len(seeds) // 2]); E, out = np.flatnonzero(inside), ~inside; pick = lambda n: rng.choice(E, n)
            a = pick(200); now = {m: tv.count(O[0][a].sum(), 200) for m in rules}
            for v in range(1, V):
                b, t = pick(200), pick(5); ch = b[O[v][b] != O[v - 1][b]][:judged]; tau = tv.count((O[v][b] == O[v - 1][b]).sum(), 200); k, n = int(O[v][out].sum()), int(out.sum())
                for m, f in rules.items():
                    X = tv.cross(tau, now[m]); P = f(tv.retest(tau, now[m], tv.count(O[v][ch].sum(), len(ch)), tv.count(O[v - 1][ch].sum(), len(ch))), X) if len(ch) else X
                    now[m] = tv.pool(P, tv.count(O[v][t].sum(), 5)); res[m][v].append((ok(now[m], k, n), tv.mean(now[m]) - k / n, np.subtract(*tv.interval(now[m])[::-1])))
        for m, r in res.items():
            h = [np.mean([x[0] for x in r[v]]) for v in range(1, V)]; x = [y for v in range(1, V) for y in r[v]]
            print(f'   {judged:6d}  {m:20s} {np.mean(h):6.2f} {min(h):6.2f} {np.mean([y[1] for y in x]):+7.3f} {np.mean([y[2] for y in x]):6.2f}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest='what', required=True)
    a = q.add_parser('run'); a.add_argument('repo'); a.add_argument('--versions', type=int, default=30); a.add_argument('--conversations', type=int, default=24); a.add_argument('--jobs', type=int, default=2); a.add_argument('--out', default='season')
    b = q.add_parser('ask'); b.add_argument('folder'); b.add_argument('petta'); b.add_argument('library'); b.add_argument('draws', type=int, nargs='?', default=20); b.add_argument('ledger', nargs='?')
    c = q.add_parser('choice'); c.add_argument('folder'); c.add_argument('draws', type=int, nargs='?', default=200)
    o = p.parse_args()
    if o.what == 'ask': ask(o.folder, o.petta, o.library, o.draws, o.ledger); sys.exit()
    if o.what == 'choice': choice(o.folder, o.draws); sys.exit()
    repo, out = os.path.abspath(o.repo), os.path.abspath(o.out); os.makedirs(out, exist_ok=True)
    todo = [(repo, s, o.versions, out) for s in range(1, o.conversations + 1) if not os.path.exists(f'{out}/season_{s:03d}.json.gz')]
    with multiprocessing.get_context('spawn').Pool(o.jobs) as pool:
        for s in pool.imap_unordered(job, todo): print('conversation', s, 'done', flush=True)
