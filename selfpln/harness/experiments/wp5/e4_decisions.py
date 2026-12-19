#!/usr/bin/env python3
"""Experiment 4, second part (WP5).  A season of changes with decisions: keep, take back, or ask ten more.

    python3 experiments/wp5/e4_decisions.py run /path/to/wmtm-main --out wp5_runs --jobs 3
    python3 experiments/wp5/e4_decisions.py decide wp5_runs /path/to/PeTTa /path/to/lib_selfpln.metta --out results/wp5

The pre-registration is results/wp5/PREREG.md.  Each season is a chain v0..v40 of flag settings; a step is an ordinary change
of one flag (as in part one) or, with probability 0.15 from step 3 on, the flags of a version 2..5 steps back (a take-back,
under a new name).  Every flag setting that occurs is run once on every conversation and shared by all seasons.
"""
import argparse, glob, gzip, json, multiprocessing, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(HERE, '..'))
from selfpln_wmtm import agent as ag, truth as tv
from e4_season import SPACE, FIRST, TURNS, S

SEASONS, CHANGES, CONVS = 12, 40, list(range(700, 720))
UNTOUCHED_CLAIM = {'context_max_items', 'recall_budget', 'recall_relevance_floor'}
key = lambda flags: json.dumps(flags, sort_keys=True)


def chain(s):
    """The versions of season s: a list of dicts with the flags, what was done, the declaration and whether it is a take-back."""
    R, C = random.Random(500 + s), random.Random(600 + s)
    now, out = {k: v[0] for k, v in SPACE.items()}, []
    out.append(dict(name='the defaults', flags={}, back=None, declared=False))
    for v in range(1, CHANGES + 1):
        if v >= 3 and R.random() < .15:
            b = v - R.randint(2, min(5, v)); flags = dict(out[b]['flags'])
            now = {k: flags.get(k, SPACE[k][0]) for k in SPACE}
            out.append(dict(name=f'take back to v{b}', flags=flags, back=b, declared=False)); continue
        k = R.choice(sorted(SPACE)); now = dict(now, **{k: R.choice([x for x in SPACE[k] if x != now[k]])})
        flags = {a: b for a, b in now.items() if b != SPACE[a][0]}
        out.append(dict(name=f'{k} = {now[k]}', flags=flags, back=None, declared=k in UNTOUCHED_CLAIM or C.random() < .25, flag=k))
    return out


def settings():
    """Every flag setting that occurs in some season, each once."""
    return sorted({key(v['flags']) for s in range(SEASONS) for v in chain(s)})


def job(x):
    repo, seed, out = x
    path = f'{out}/conv_{seed:03d}.json.gz'
    if os.path.exists(path): return seed
    if 'wmtm.api' not in sys.modules: ag.setup(repo)
    conv, shown = ag.conversation(repo, seed), {}
    for k in settings():
        a = ag.Agent(conv); a.set_flags(json.loads(k)); shown[k] = [a.turn(i) for i in range(TURNS)][FIRST:]; a.close()
    with gzip.open(path + '.part', 'wt') as f:
        json.dump(dict(seed=seed, needed=conv['needed'], topics=[t['topic'] for t in conv['turns']][FIRST:], shown=shown), f)
    os.replace(path + '.part', path)
    return seed


def check(path):
    """Refuse a conversation file that is not whole (sanity gate): every setting, TURNS-FIRST turns each."""
    r = json.load(gzip.open(path, 'rt')); want = settings()
    bad = [k for k in want if len(r['shown'].get(k, [])) != TURNS - FIRST]
    if bad: raise ValueError(f'{path}: {len(bad)} settings missing or short')
    return r


def main_run(a):
    os.makedirs(a.out, exist_ok=True); seeds = a.seeds or CONVS
    with multiprocessing.Pool(a.jobs, maxtasksperchild=1) as P:
        for s in P.imap_unordered(job, [(a.repo, s, a.out) for s in seeds]): print('done', s, flush=True)
    for s in seeds: check(f'{a.out}/conv_{s:03d}.json.gz')
    print('all checked')


# ---------------------------------------------------------------- deciding
from selfpln_wmtm.library import Library, being, holds, link, on_changed
from e2_time import by_conversation
EPS = .01


def load(folder):
    """O[key]: for every case (a needed note at a turn), whether it was in view; conv: the conversation of each case."""
    RR = [check(p) for p in sorted(glob.glob(folder + '/conv_*.json.gz'))]
    C = [(r, i, n) for r in RR for i, t in enumerate(r['topics']) for n in r['needed'].get(str(t), [])]
    conv = np.array([r['seed'] for r, _, _ in C])
    O = {k: np.array([n in r['shown'][k][i] for r, i, n in C]) for k in settings()}
    return O, conv


def counter(conv, plain):
    """k of n for a set of cases: plain, or counted by conversation (A.8)."""
    def kn(idx, values):
        idx, values = np.asarray(idx), np.asarray(values, dtype=float)
        if plain or len(idx) == 0: return int(values.sum()), len(idx)
        g = [values[conv[idx] == c] for c in sorted(set(conv[idx]))]
        if len(g) < 2: return int(values.sum()), len(idx)
        k, n = by_conversation(g); return k, n
    return kn



def evidence(s, O, conv, plain):
    """Season s: what each method gets to see, drawn from the evidence half; and the truth on the score half."""
    vs, rng = chain(s), np.random.default_rng(20261219 + s); kn = counter(conv, plain)
    seeds = rng.permutation(CONVS); E = np.flatnonzero(np.isin(conv, seeds[:10])); Sc = np.flatnonzero(np.isin(conv, seeds[10:]))
    X = [O[key(v['flags'])] for v in vs]; truth = [float(x[Sc].mean()) for x in X]; pick = lambda n: rng.choice(E, n)
    a = pick(200); kb = [holds('v0', S, *kn(a, X[0][a]), f'old-{s}000')]; steps, record = [], []
    j, j50 = pick(25), pick(50)
    base = dict(one=(int(X[0][a].sum()), 200), r25=kn(j, X[0][j]), r50=kn(j50, X[0][j50]), replay=kn(E, X[0][E]))
    for v in range(1, len(vs)):
        b, t, j, j50, e, old = pick(200), pick(5), pick(25), pick(50), f'{s}{v:03d}', f'v{v - 1}'
        diff = b[X[v][b] != X[v - 1][b]]; ch, more = diff[:10], diff[10:20]
        kb = kb + [link(f'v{v}', old, S, *kn(b, X[v][b] == X[v - 1][b]), f'side-{e}'), holds(f'v{v}', S, int(X[v][t].sum()), 5, f'tests-{e}')]
        kb += [on_changed(f'v{v}', old, S, int(X[v][ch].sum()), len(ch), f'changed-new-{e}'), on_changed(old, f'v{v}', S, int(X[v - 1][ch].sum()), len(ch), f'changed-old-{e}')] if len(ch) else []
        extra = [on_changed(f'v{v}', old, S, int(X[v][more].sum()), len(more), f'more-new-{e}'), on_changed(old, f'v{v}', S, int(X[v - 1][more].sum()), len(more), f'more-old-{e}')] if len(more) else []
        right, said = None, []
        if vs[v]['declared']:
            right = bool((X[v][E] != X[v - 1][E]).mean() <= .02); r_t, n_t = sum(record), len(record)
            if n_t: said = [f"(Sentence ((Implication (Reports (As {old} {S})) (As {old} {S})) (Counted {r_t} {n_t})) (declarations-{e}))",
                              f"(Sentence ((Implication (Being v{v}) (Reports (As {old} {S}))) (stv 1.0 1.0)) (said-{e}))"]
            record.append(int(right))
        full = X[v][E]; steps.append(dict(v=v, kb=kb + said, extra=extra, q=being(f'v{v}', S), right=right, n_changed=len(ch), n_more=len(more),
            ch=(int(X[v][ch].sum()), int(X[v - 1][ch].sum()), len(ch)), chmore=(int(X[v][more].sum()), int(X[v - 1][more].sum()), len(more)),
            r25=kn(j, X[v][j]), r50=kn(j50, X[v][j50]), replay=kn(E, full), tests=(int(X[v][t].sum()), 5)))
    return vs, truth, steps, base



def interval_of(T): return tv.interval(T) if T else (0., 1.)


def season_table(s, O, conv, plain, L):
    """One row per version and method: interval, mean, decision.  The library is asked with everything on record up to v."""
    vs, truth, steps, base = evidence(s, O, conv, plain)
    qs = []
    for st in steps:
        v, kb = st['v'], st['kb']
        qs += [(kb, st['q']), (kb, being(f'v{v - 1}', S)), (kb + st['extra'], st['q']), (kb + st['extra'], being(f'v{v - 1}', S))]
    A = iter(L.ask(qs, batch=20)); rows = []; k_all, n_all = base['one']
    prev = {'one record': tv.count(*base['one']), 'new record 25': tv.count(*base['r25']), 'new record 50': tv.count(*base['r50']),
            'full replay': tv.count(*base['replay'])}
    for st in steps:
        v = st['v']; a = [next(A) for _ in range(4)]; T = [x.truth if x else (.5, 0.) for x in a]
        good = truth[v] >= truth[v - 1] - EPS
        d = tv.mean(T[0]) - tv.mean(T[1]); u = 1.64 * (tv.dev(T[0])**2 + tv.dev(T[1])**2)**.5; asked = 0
        if d >= -EPS + u: keep = True
        elif d < -EPS - u: keep = False
        else:
            asked = st['n_more']; keep = (tv.mean(T[2]) - tv.mean(T[3]) >= -EPS) if asked else d >= -EPS
        used = 5 + 2 * st['n_changed'] + 2 * asked
        k_all, n_all = k_all + st['tests'][0], n_all + 5
        R = {'policy': (T[2] if asked else T[0], keep, used),
             'one record': (tv.count(k_all, n_all), None, 5), 'new record 25': (tv.count(*st['r25']), None, 25),
             'new record 50': (tv.count(*st['r50']), None, 50), 'full replay': (tv.count(*st['replay']), None, st['replay'][1])}
        for m in ('one record', 'new record 25', 'new record 50', 'full replay'):
            Tm, _, u_ = R[m]; R[m] = (Tm, bool(tv.mean(Tm) - tv.mean(prev[m]) >= -EPS), u_)
        n1, o1, c1 = st['ch']; n2, o2, c2 = st['chmore']
        maj = n1 > o1 or (n1 == o1 and (n1 + n2 >= o1 + o2)); R['plain majority'] = (None, maj, 2 * c1 + (2 * c2 if n1 == o1 else 0))
        R['always keep'] = (None, True, 0)
        for m, (Tm, k, u_) in R.items():
            lo, hi = interval_of(Tm) if Tm else (None, None)
            rows.append(dict(season=s, v=v, method=m, back=vs[v]['back'] is not None, declared=vs[v]['declared'], right=st['right'],
                             truth=truth[v], truth_prev=truth[v - 1], good=good, keep=k, lo=lo, hi=hi,
                             covered=None if lo is None else lo <= truth[v] <= hi, asked=asked if m == 'policy' else 0, used=u_))
        prev = {m: R[m][0] for m in prev}
    return rows



def summary(rows, boots=10000):
    """Per season and pooled, per method: coverage (all, first 20, last 20), decision accuracy, rate lost, caught/missed bad
    changes, among wrong declarations and take-backs, verdicts used.  Pooled: means over seasons, bootstrap 95% CI over seasons."""
    seasons, methods = sorted({r['season'] for r in rows}), list(dict.fromkeys(r['method'] for r in rows))
    def stats(R):
        cov = [r['covered'] for r in R if r['covered'] is not None]
        f = lambda c: (lambda x: float(np.mean(x)) if x else float('nan'))([r['covered'] for r in R if r['covered'] is not None and c(r['v'])])
        bad = [r for r in R if not r['good']]; wd = [r for r in bad if r['declared'] and r['right'] is False]; tb = [r for r in R if r['back']]
        return dict(coverage=float(np.mean(cov)) if cov else float('nan'), cov_first=f(lambda v: v <= 20), cov_last=f(lambda v: v > 20),
                    accuracy=float(np.mean([r['keep'] == r['good'] for r in R])), lost=float(sum(r['truth_prev'] - r['truth'] for r in bad if r['keep'])),
                    bad=len(bad), caught=sum(not r['keep'] for r in bad), wrong_decl=sum(r['declared'] and r['right'] is False for r in R),
                    wrong_decl_bad=len(wd), wrong_decl_caught=sum(not r['keep'] for r in wd), takebacks=len(tb),
                    takebacks_right=sum(r['keep'] == r['good'] for r in tb), asked=sum(r['asked'] > 0 for r in R), used=int(sum(r['used'] for r in R)))
    per = {(m, s): stats([r for r in rows if r['method'] == m and r['season'] == s]) for m in methods for s in seasons}
    rng, pooled = np.random.default_rng(20261219), {}
    for m in methods:
        pooled[m] = {}
        for x in per[m, seasons[0]]:
            a = np.array([per[m, s][x] for s in seasons], dtype=float); a = a[~np.isnan(a)]
            if not len(a): pooled[m][x] = (float('nan'),) * 3; continue
            b = rng.choice(a, (boots, len(a))).mean(1); pooled[m][x] = (float(a.mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)))
    return per, pooled


def main_decide(a):
    O, conv = load(a.folder); L = Library(a.petta, a.library); os.makedirs(a.out, exist_ok=True)
    tag = 'plain' if a.plain else 'by_conversation'; rows = []
    for s in (a.seasons or range(SEASONS)):
        R = season_table(s, O, conv, a.plain, L); rows += R
        if len([r for r in R if r['method'] == 'policy']) != CHANGES: raise ValueError(f'season {s}: not {CHANGES} decisions')
        print('season', s, 'done', flush=True)
    with open(f'{a.out}/rows_{tag}.jsonl', 'w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    per, pooled = summary(rows)
    json.dump(dict(per={f'{m}|{s}': x for (m, s), x in per.items()}, pooled=pooled), open(f'{a.out}/summary_{tag}.json', 'w'), indent=1)
    print(f'pooled over seasons ({tag}); mean [95% CI]')
    for m, x in pooled.items():
        print(f'  {m:16s} ' + '  '.join(f'{k}={v[0]:.3f}[{v[1]:.3f},{v[2]:.3f}]' for k, v in x.items() if k in ('coverage', 'cov_first', 'cov_last', 'accuracy', 'lost')))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('repo'); r.add_argument('--out', default='wp5_runs'); r.add_argument('--jobs', type=int, default=3)
    r.add_argument('--seeds', type=int, nargs='*')
    d = sub.add_parser('decide'); d.add_argument('folder'); d.add_argument('petta'); d.add_argument('library'); d.add_argument('--out', default='results/wp5')
    d.add_argument('--plain', action='store_true'); d.add_argument('--seasons', type=int, nargs='*')
    a = p.parse_args()
    if a.cmd == 'run': main_run(a)
    else: main_decide(a)
