#!/usr/bin/env python3
"""Experiment 6, round 2 (WP7): the merged agent is first tested on a few cases.  results/wp7r2/PREREG.md says what is asked.

    python3 experiments/e6_retest.py ask LIVES PETTA LIBRARY OUT --skill SKILL [--plain] [--draws 200] [--blind]
    python3 experiments/e6_retest.py resample LIVES OUT [--reps 200] [--draws 50]
    python3 experiments/e6_retest.py summary LIVES OUT
    sh experiments/e6_retest.sh WMTM PETTA OUT           # everything, from the forks to the summary

The forks are those of round 1's program (e6_two_lives.py run) with new seeds.  Per draw they are split at random into 12 of
evidence and 12 of outcome.  From the merged agents of the EVIDENCE forks a few cases are drawn at random and judged: the
retest.  The forecast is for the merged agents of the OUTCOME forks, so no retested case can be an outcome (asserted).

Ways of entering the evidence (all but the last two groups with the same retested cases, as one more record of the merged agent):
  library             the past under one identifier for both copies, each copy's tests, the two links, and the retest
  as if independent   the same, but the past under one identifier per copy (rival 1 of 6.6): it enters the past twice
  one copy            copy a's record and link, and the retest (rival 2 of 6.6)
  retested alone      the retest and nothing else (rival 3)
  Rule 5              not deciding: the library's Retest rule on changed cases in place of the plain record
  early retest        not deciding: 'library' with the retest drawn from the first EARLY turns after the merge

The check: a verdict is what one agent did on one case.  Every identifier stands for a set of verdicts (a link: those of both
agents that it compares).  In no answer may one verdict stand behind two of the identifiers that the answer cites.
"""
import argparse, gzip, json, os, shutil, sys, tempfile
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from scipy.special import betaln, gammaln
from e6_two_lives import AFTER, SAMPLE, SKILLS, VARIANTS, cases, knows, load
from selfpln_wmtm import truth as tv
from selfpln_wmtm.counting import counted, outcome
from selfpln_wmtm.ledger import Ledger, holds as ledger_holds

NS, PRIMARY, EARLY = (0, 5, 10, 20, 50), 10, 20
RIVALS = ('as if independent', 'one copy', 'retested alone')
METHODS = ('library',) + RIVALS
SECOND = ('Rule 5', 'early retest')
SEEDS = {'in-view': 2026122981, 'no-outdated': 2026122982, 'on-subject': 2026122983, 'some-needed': 2026122984}
BOOT = 2026122989
WIDTH = lambda T: float(np.subtract(*tv.interval(T)[::-1]))


# ------------------------------------------------------------------------------------------------- pools
def pools(RR, skill):
    """{pool: columns}.  A row is a case: its fork, turn, and what each agent did on it (True: the skill held).  'past' has
    the agent before the fork (o), 'lifea' and 'lifeb' the copies, 'after-V' the merged agent (m) with a and b beside it."""
    P = defaultdict(lambda: defaultdict(list))
    def put(name, seed, C, **did):
        P[name]['fork'] += [seed] * len(C); P[name]['turn'] += [c[0] for c in C]
        for who, x in did.items(): P[name][who] += x
    for R in RR:
        olds, s = {old for old, _, _ in R['probes']}, R['seed']
        C, f = cases(skill, R['pre'], *knows(R, ''), olds); put('past', s, C, o=[f(R['pre'][c[0]][1], c) for c in C])
        for x in 'ab':
            T = R['life_' + x]['turns']; C, f = cases(skill, T, *knows(R, x), olds); put('life' + x, s, C, **{x: [f(T[c[0]][1], c) for c in C]})
        for v in VARIANTS:
            A = R['after_' + v]; T = [[k, None] for k in R['post']]; C, f = cases(skill, T, *knows(R, 'ab'), olds)
            put('after-' + v, s, C, **{x: [f(A[x][c[0]], c) for c in C] for x in 'mab'})
    return {k: {c: np.array(x, dtype=int if c in ('fork', 'turn') else bool) for c, x in d.items()} for k, d in P.items()}


# ------------------------------------------------------------------------------------------------- draws
def split(forks, rng):
    """Evidence and outcome forks, half and half.  In a resampled list a fork can occur more than once: all its copies go to
    the same side, or a retested case could come back as an outcome."""
    D = list(rng.permutation(sorted(set(forks)))); ev, held = [], []
    for s in D: (ev if len(ev) < len(forks) // 2 else held).extend([int(s)] * list(forks).count(s))
    return ev, held


def rows(p, forks):
    """The rows of a pool that belong to these forks, and which entry of the list each comes from (a fork listed twice: two)."""
    I = [np.flatnonzero(p['fork'] == s) for s in forks]
    return np.concatenate(I), np.concatenate([np.full(len(i), j) for j, i in enumerate(I)])


class Item:
    """One item of evidence: k of n as entered, how many cases, and the verdicts that it stands for."""
    def __init__(self, values, labels, by_conversation, pool, idx, who):
        self.k_n, self.cases = counted(values, labels, by_conversation), len(idx)
        self.verdicts = {(x, pool, int(i)) for x in who for i in idx}


def draw(P, seed, d, by_conversation, forks=None):
    """Draw d.  All that follows from (seed, d) is the same in both countings.  Nested: the 5 retested cases are among the 10."""
    rng = np.random.default_rng([seed, d] if np.isscalar(d) else [seed, *d]); again = forks is not None
    ev, held = split(forks if again else sorted(set(P['past']['fork'].tolist())), rng); assert not set(ev) & set(held)
    D = dict(evidence=ev, held=held, common={}, after={}, outcome={}, plain={})
    for name, who in (('past', 'o'), ('lifea', 'a'), ('lifeb', 'b')):
        I, lab = rows(P[name], ev); pick = rng.permutation(len(I))[:SAMPLE]
        D['common'][name] = Item(P[name][who][I[pick]], lab[pick], by_conversation, name, I[pick], who)
    for v in VARIANTS:
        pool, p = 'after-' + v, P['after-' + v]; I, lab = rows(p, ev); mix = rng.permutation(len(I)); top = max(NS); A = {}
        assert len(I) >= top + 2 * SAMPLE, (pool, len(I))
        plain = lambda J: Item(p['m'][I[J]], lab[J], by_conversation, pool, I[J], 'm')
        for n in NS[1:]: A['retest', n] = plain(mix[:n])
        for x, J in (('a', mix[top:top + SAMPLE]), ('b', mix[top + SAMPLE:top + 2 * SAMPLE])):            # no case in two items
            A['link' + x] = Item(p['m'][I[J]] == p[x][I[J]], lab[J], by_conversation, pool, I[J], 'm' + x)
        rest = mix[top + 2 * SAMPLE:]; A['early'] = plain(rest[p['turn'][I[rest]] < EARLY][:PRIMARY])
        for x in 'ab':                                                                                    # Rule 5: changed cases
            J = rest[p['m'][I[rest]] != p[x][I[rest]]][:PRIMARY // 2]; rest = np.setdiff1d(rest, J, assume_unique=True)[rng.permutation(len(rest) - len(J))]
            A['new' + x] = Item(p['m'][I[J]], lab[J], by_conversation, pool, I[J], 'm'); A['old' + x] = Item(p[x][I[J]], lab[J], by_conversation, pool, I[J], x)
        O, olab = rows(p, held); judged = {i for it in A.values() for _, _, i in it.verdicts}
        no_outcome_retested(judged, O, p, held)
        if not again: once({k: it for k, it in A.items() if k in ('linka', 'linkb', ('retest', top))})
        D['after'][v] = A; D['outcome'][v] = outcome(p['m'][O], olab, by_conversation); D['plain'][v] = [int(p['m'][O].sum()), len(O)]
    return D


def no_outcome_retested(judged, outcome_rows, p, held):
    """Acceptance 4: no case of the retest (or of any other item) is a case, or comes from a fork, of the outcome."""
    common = set(judged) & {int(i) for i in outcome_rows}
    if common or {int(p['fork'][i]) for i in judged} & set(held): raise AssertionError(f'{len(common)} outcome cases were retested')


def shared(items):
    """How many verdicts stand behind more than one of the items (0: every verdict is counted once)."""
    return sum(len(x) for x in items) - len(set().union(*items)) if items else 0


def once(items):
    if shared([it.verdicts for it in items.values()]): raise AssertionError('a case is in two items')


# ------------------------------------------------------------------------------------------------- beliefs
def kb(method, n, D, v, S, N):
    """The beliefs, and {identifier: item}."""
    from selfpln_wmtm.library import holds, link, on_changed
    A, C, B, ids = D['after'][v], D['common'], [], {}
    def add(f, *a, item, id): ids[f'{id}-{N}'] = item; B.append(f(*a, *item.k_n, f'{id}-{N}'))
    if method != 'retested alone':
        two = method == 'as if independent'
        add(holds, 'vA', S, item=C['past'], id='pasta' if two else 'past'); add(holds, 'vA', S, item=C['lifea'], id='lifea'); add(link, 'vM', 'vA', S, item=A['linka'], id='linkma')
        if method != 'one copy':
            add(holds, 'vB', S, item=C['past'], id='pastb' if two else 'past'); add(holds, 'vB', S, item=C['lifeb'], id='lifeb'); add(link, 'vM', 'vB', S, item=A['linkb'], id='linkmb')
    if method == 'Rule 5':
        for x, w in (('a', 'vA'), ('b', 'vB')):
            if A['new' + x].cases: add(on_changed, 'vM', w, S, item=A['new' + x], id=f'new{x}'); add(on_changed, w, 'vM', S, item=A['old' + x], id=f'old{x}')
    elif method == 'early retest': add(holds, 'vM', S, item=A['early'], id='retest')
    elif n: add(holds, 'vM', S, item=A['retest', n], id='retest')
    return B, ids


def check(answer, ids):
    """The check of round 2 on one answer, from the identifiers that the library says it used.  shared: verdicts that stand
    behind two or more of them; twice: whether there are any."""
    cited = list(answer.evidence); assert len(set(cited)) == len(cited) and set(cited) <= set(ids), cited
    c = answer.truth[1]; assert 0 <= answer.truth[0] <= 1 and 0 <= c < 1, answer
    s = shared([ids[e].verdicts for e in cited]); return dict(shared=s, twice=s > 0, weight=round(c / (1 - c), 3))


def judged(method, n, D, v):
    """What the retest costs: verdicts on the merged agent's trial (Rule 5: on both versions)."""
    A = D['after'][v]
    return sum(A[k + x].cases for k in ('new', 'old') for x in 'ab') if method == 'Rule 5' else A['early'].cases if method == 'early retest' else n


def plan(by_conversation):
    """What is asked per draw and variant: (method, number retested)."""
    ns = NS if by_conversation else (0, PRIMARY)
    return [(m, n) for n in ns for m in METHODS if n or m != 'retested alone'] + ([(m, PRIMARY) for m in SECOND] if by_conversation else [])


def ledger_path(out, skill, by_conversation): return f"{out}/{skill}_{'byconv' if by_conversation else 'plain'}_ledger.jsonl"


def ask(lives, petta, library, out, skill, by_conversation, n_draws, blind):
    from selfpln_wmtm.library import Library, being
    path = ledger_path(out, skill, by_conversation)
    if os.path.exists(path) or os.path.exists(path + '.gz'): sys.exit(f'{path} exists; forecasts are never overwritten')
    P = pools(load(lives), skill); DD = [draw(P, SEEDS[skill], d, by_conversation) for d in range(n_draws)]
    todo = [(d, v, m, n) + kb(m, n, DD[d], v, skill, d) for d in range(n_draws) for v in VARIANTS for m, n in plan(by_conversation)]
    print(skill, 'by conversation' if by_conversation else 'plain', len(todo), 'questions to the library', flush=True)
    answers = Library(petta, library).ask([(B, being('vM', skill)) for *_, B, _ in todo])
    L, due = Ledger(path), []
    for (d, v, m, n, B, ids), x in zip(todo, answers):
        if x is None: raise RuntimeError(f'no answer: draw {d} {v} {m} {n}')
        if m != 'Rule 5' and set(x.evidence) != set(ids): raise RuntimeError(f'evidence left out: draw {d} {v} {m} {n}: {x}')
        i = L.commit('e6r2', m, 'vM', skill, x.truth, x.evidence, judged(m, n, DD[d], v), variant=v, skill=skill, draw=d, retested=n, check=check(x, ids))
        due.append((i, d, v))
    for i, d, v in due: L.settle(i, *DD[d]['outcome'][v], 'other forks', cases=DD[d]['plain'][v])
    off = 0
    for r in L.settled():
        T = python(r['method'], r['retested'], DD[r['draw']], r['variant'])
        if T is not None and max(abs(T[0] - r['truth'][0]), abs(T[1] - r['truth'][1])) > 1e-5: off += 1
    G = L.settled(); print(f"   answered {len(G)} of {len(todo)}; Python differs from the library in {off} of {sum(r['method'] != 'Rule 5' for r in G)}")
    print('   answers with a verdict counted twice: ' + '; '.join(f"{m} {sum(r['check']['twice'] for r in G if r['method'] == m)} of {sum(r['method'] == m for r in G)}" for m in METHODS + SECOND if any(r['method'] == m for r in G)))
    if blind: print('   blind: nothing about the outcomes is printed')
    with open(path, 'rb') as f, open(path + '.gz', 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, filename='') as g: shutil.copyfileobj(f, g)
    os.remove(path)
    if off: sys.exit('Python and the library disagree: the resampling would not be about the library')


def read(out, skill, by_conversation):
    """A settled ledger, its chain of hashes checked on the way."""
    with tempfile.NamedTemporaryFile('wb', suffix='.jsonl', delete=False) as t, gzip.open(ledger_path(out, skill, by_conversation) + '.gz') as g: shutil.copyfileobj(g, t)
    try: return Ledger(t.name).settled()
    finally: os.remove(t.name)


# ------------------------------------------------------------------------------------------------- the same in Python
def python(method, n, D, v):
    """What the library concludes, with truth.py: round 1's chains, and the retest pooled with them.  None for Rule 5."""
    if method == 'Rule 5': return None
    A = D['after'][v]; t = lambda it: tv.count(*it.k_n); R = t(A['early']) if method == 'early retest' else t(A['retest', n]) if n else (.5, 0.)
    if method == 'retested alone': return R
    past, la, lb, ma, mb = (t(x) for x in (D['common']['past'], D['common']['lifea'], D['common']['lifeb'], A['linka'], A['linkb']))
    pa, pb = tv.cross(ma, tv.pool(past, la)), tv.cross(mb, tv.pool(past, lb))
    if method == 'one copy': T = pa
    elif method == 'as if independent': T = tv.pool(pa, pb)
    else: T = tv.pool(pa, tv.cross(mb, lb)) if (tv.dev(pa), -pa[0]) < (tv.dev(pb), -pb[0]) else tv.pool(pb, tv.cross(ma, la))
    return tv.pool(T, R)


def held(T, k, m):
    """ledger.holds, with the sum written out (many times faster; compared with it on every forecast of the ledgers)."""
    if T[1] >= 1: return ledger_holds(T, k, m)
    N = 1 / (1 - T[1]); a, b = tv.mean(T) * N, (1 - tv.mean(T)) * N; x = np.arange(m + 1)
    p = np.exp(gammaln(m + 1) - gammaln(x + 1) - gammaln(m - x + 1) + betaln(x + a, m - x + b) - betaln(a, b))
    return bool(p[:k + 1].sum() >= .05 and p[k:].sum() >= .05)


def resample(lives, out, reps, n_draws):
    """The forks drawn again with replacement, the same forks for all skills, so that the mean over the skills has an interval."""
    RR = load(lives); PP = {s: pools(RR, s) for s in SKILLS}; seeds = [R['seed'] for R in RR]; todo = plan(True)[:-len(SECOND)]
    for s in SKILLS:
        G = read(out, s, True); bad = sum(held(r['truth'], r['k'], r['n']) != ledger_holds(r['truth'], r['k'], r['n']) for r in G)
        print(f'{s}: held() agrees with ledger.holds in {len(G) - bad} of {len(G)} forecasts', flush=True); assert not bad
    H, W = defaultdict(list), defaultdict(list)
    for rep in range(reps):
        pick = np.random.default_rng([BOOT, rep]).choice(seeds, len(seeds)).tolist(); h, w = defaultdict(list), defaultdict(list)
        for s in SKILLS:
            for d in range(n_draws):
                D = draw(PP[s], BOOT, (rep, d), True, pick)
                for v in VARIANTS:
                    for m, n in todo: T = python(m, n, D, v); h[v, m, n, s].append(held(T, *D['outcome'][v])); w[v, m, n, s].append(WIDTH(T))
        for v in VARIANTS:
            for m, n in todo:
                for X, x in ((H, h), (W, w)):
                    q = [float(np.mean(x[v, m, n, s])) for s in SKILLS]; X[v, m, n].append(q + [float(np.mean(q))])
        if rep % 20 == 19: print('   replicate', rep + 1, flush=True)
    with open(out + '/resample.json', 'w') as f: json.dump(dict(reps=reps, draws=n_draws, columns=list(SKILLS) + ['mean'], held={'|'.join(map(str, k)): x for k, x in H.items()}, width={'|'.join(map(str, k)): x for k, x in W.items()}), f)


# ------------------------------------------------------------------------------------------------- summary
def summary(lives, out):
    F = load(lives); print(f"Experiment 6 round 2: {len(F)} forks, seeds {F[0]['seed']}-{F[-1]['seed']}; merge of a copy with itself: same journal in {sum(R['identity']['journal'] for R in F)}, same turns in {sum(R['identity']['turns'] for R in F)}")
    M = {}
    for mode, bc in (('by conversation (primary)', True), ('plain', False)):
        GG = {s: read(out, s, bc) for s in SKILLS}
        print(f'\n== counting {mode}.  Held: forecasts whose 90% interval held, of 200 per skill; twice: answers with a verdict counted twice')
        print(f"   {'variant':7s} {'method':18s} {'n':>3s} " + ' '.join(f'{s:>11s}' for s in SKILLS) + f"  {'all four':>10s} {'share':>6s} {'width':>6s} {'error':>6s} {'twice':>11s} {'judged':>6s}")
        for v in VARIANTS:
            for m, n in sorted(plan(bc), key=lambda x: ((METHODS + SECOND).index(x[0]), x[1])):
                g = {s: [r for r in GG[s] if (r['variant'], r['method'], r['retested']) == (v, m, n)] for s in SKILLS}; al = sum(g.values(), [])
                h = {s: sum(ledger_holds(r['truth'], r['k'], r['n']) for r in g[s]) for s in SKILLS}; w = {s: np.mean([WIDTH(r['truth']) for r in g[s]]) for s in SKILLS}
                x = dict(h=h, of=len(g[SKILLS[0]]), all=sum(h.values()), share=sum(h.values()) / len(al), w=w, width=np.mean(list(w.values())), twice=sum(r['check']['twice'] for r in al), n=len(al),
                         err=np.mean([abs(tv.mean(r['truth']) - r['k'] / r['n']) for r in al]), cost=np.mean([r['judged'] for r in al])); M[bc, v, m, n] = x
                print(f"   {v:7s} {m:18s} {n:3d} " + ' '.join(f'{h[s]:4d} of {x["of"]:3d}' for s in SKILLS) + f"  {x['all']:3d} of {len(al)} {x['share']:6.3f} {x['width']:6.3f} {x['err']:6.3f} {x['twice']:4d} of {len(al)} {x['cost']:6.1f}")
        if bc: u = [any(e.startswith('new') for e in r['evidence']) for g in GG.values() for r in g if r['method'] == 'Rule 5']; print(f"   Rule 5: its result was used (not dropped for a narrower crossing) in {sum(u)} of {len(u)} answers")
    print('\n== mean width per skill, by conversation')
    for v in VARIANTS:
        for m, n in [('library', n) for n in NS] + [(m, PRIMARY) for m in RIVALS]: print(f'   {v:7s} {m:18s} {n:3d} ' + ' '.join(f"{s} {M[True, v, m, n]['w'][s]:.3f}" for s in SKILLS))
    with open(out + '/resample.json') as f: B = json.load(f)
    print(f"\n== {B['reps']} resamplings of the forks, {B['draws']} draws each: share held, 5th / 50th / 95th percentile, by conversation")
    for v in VARIANTS:
        for m, n in [('library', n) for n in NS] + [(m, PRIMARY) for m in RIVALS]:
            X = np.array(B['held'][f'{v}|{m}|{n}']); print(f'   {v:7s} {m:18s} {n:3d} ' + '  '.join(f'{c} ' + '/'.join(f'{q:.2f}' for q in np.percentile(X[:, i], [5, 50, 95])) for i, c in enumerate(B['columns'])) + f'  mean >= 0.85 in {int((X[:, -1] >= .85).sum())}')
    print(f'\n== the pass lines (PREREG section 6), {PRIMARY} retested cases, by conversation'); ok = True; lib = lambda v, n=PRIMARY: M[True, v, 'library', n]
    for v in VARIANTS:
        x, al = lib(v), M[True, v, 'retested alone', PRIMARY]; c, r = x['share'] >= .85, x['width'] / al['width']; ok &= c and r <= 2 / 3
        print(f"   {v}: L1 held {x['all']} of {x['n']} = {x['share']:.3f}: {'meets' if c else 'BELOW'} 0.85.  Per skill: " + ', '.join(f"{s} {x['h'][s]}/{x['of']} {'meets' if x['h'][s] >= .85 * x['of'] else 'BELOW'}" for s in SKILLS))
        print(f"   {v}: L3 width {x['width']:.3f} against {al['width']:.3f} for the retested cases alone, ratio {r:.2f}: {'meets' if r <= 2 / 3 else 'ABOVE'} 2/3")
    tw = {m: [sum(x[k] for (_, _, mm, _), x in M.items() if mm == m) for k in ('twice', 'n')] for m in METHODS + SECOND}; ok &= tw['library'][0] == 0
    print('   L2 answers with a verdict counted twice, all n and both countings: ' + ', '.join(f'{m} {a} of {b}' for m, (a, b) in tw.items()))
    print('   the check works (rival 1 caught in every answer): ' + ('yes' if tw['as if independent'][0] == tw['as if independent'][1] else 'NO')); print(f"   ROUND 2 {'PASSES' if ok else 'FAILS'}")
    print('\n== does the past add anything, and is a rival better?  (at least as often held, and narrower: dominates)')
    for v in VARIANTS:
        x = lib(v)
        for m in RIVALS:
            y = M[True, v, m, PRIMARY]; print(f"   {v:7s} {m:18s} held {y['all']} vs {x['all']} of {x['n']}, width {y['width']:.3f} vs {x['width']:.3f}: " + ('DOMINATES the library' if y['all'] >= x['all'] and y['width'] < x['width'] else 'holds at least as often, wider' if y['all'] >= x['all'] else 'holds less often'))
    print('\n== what the retest costs and gains: library, against no retest')
    for v in VARIANTS:
        for n in NS[1:]: a, b = lib(v, 0), lib(v, n); print(f"   {v:7s} {n:3d} cases judged: held {b['all'] - a['all']:+d} of {b['n']} ({a['share']:.3f} to {b['share']:.3f}), width {b['width'] - a['width']:+.4f}, error {b['err'] - a['err']:+.4f}; no-outdated {b['h']['no-outdated'] - a['h']['no-outdated']:+d} of {b['of']}")
    print('\n== what the agents did, all forks, plain (not deciding)')
    for s in SKILLS:
        P = pools(F, s); f = lambda p, w: f"{P[p][w].mean():.3f}"
        print(f"   {s:12s} before {f('past', 'o')}  life a {f('lifea', 'a')} b {f('lifeb', 'b')}" + ''.join(f"  | {v} merged {f('after-' + v, 'm')} a {f('after-' + v, 'a')} b {f('after-' + v, 'b')}" for v in VARIANTS))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('ask'); a.add_argument('lives'); a.add_argument('petta'); a.add_argument('library'); a.add_argument('out'); a.add_argument('--skill', required=True, choices=SKILLS)
    a.add_argument('--plain', action='store_true'); a.add_argument('--draws', type=int, default=200); a.add_argument('--blind', action='store_true')
    r = sub.add_parser('resample'); r.add_argument('lives'); r.add_argument('out'); r.add_argument('--reps', type=int, default=200); r.add_argument('--draws', type=int, default=50)
    s = sub.add_parser('summary'); s.add_argument('lives'); s.add_argument('out'); o = p.parse_args()
    if o.cmd == 'ask': ask(o.lives, o.petta, o.library, o.out, o.skill, not o.plain, o.draws, o.blind)
    elif o.cmd == 'resample': resample(o.lives, o.out, o.reps, o.draws)
    else: summary(o.lives, o.out)
