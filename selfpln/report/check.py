#!/usr/bin/env python3
"""Recompute the report's headline numbers from the committed data, and compare them with what the report says.

    python3 selfpln/report/check.py            (needs numpy and scipy; a few minutes; no model, no PeTTa, no network)

Each line gives an id (used in the report's trace table), the recomputed value, the reported value and the file read.
Exit code 1 if any line differs.  Kinds: "recomputed" = counted again from ledgers or rows; "summary" = read or averaged
from a committed summary, because the step before it needs PeTTa and the library.
"""
import collections, contextlib, gzip, io, json, os, re, sys
from functools import lru_cache
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); SELF = os.path.dirname(HERE); RES = os.path.join(SELF, 'harness', 'results')
sys.path.insert(0, os.path.join(SELF, 'harness'))
from selfpln_wmtm import truth as tv                                      # Ben Goertzel's truth functions
from selfpln_wmtm.ledger import holds as _holds                           # and his rule for "the interval held"

held = lru_cache(None)(lambda T, k, n: bool(_holds(T, k, n)))
width = lru_cache(None)(lambda T: tv.interval(T)[1] - tv.interval(T)[0])
SKILLS = ('in-view', 'no-outdated', 'on-subject', 'some-needed')
NOT_IN_PILOT = 'statement-corrections-on'                                 # the 15th change; the line is over the pilot's 14
WITH_MARGIN = {'e07-history', 'e07-both-flags-history', 'e07-canary11', 'g01-markercand27', 'recall-probe-s20261111', 'recall-probe-s20261113'}   # as wp4/REPORT.md lists them
ROWS = []


def lines(path):
    with (gzip.open if path.endswith('.gz') else open)(os.path.join(RES, path), 'rt') as f:
        return [json.loads(l) for l in f if l.strip()]


def settled(path):
    """Forecasts of a ledger, each with its outcome k, n."""
    R = lines(path); out = {r['id']: r for r in R if r['kind'] == 'outcome'}
    F = [dict(r, k=out[r['id']]['k'], n=out[r['id']]['n']) for r in R if r['kind'] == 'forecast']
    assert len(F) == len(out), path
    return F


def T(r): return tuple(r['truth'])


def check(id, got, want, src, kind='recomputed', tol=None):
    if tol is None:                                                       # agree to the digits that the report prints
        tol = 0 if isinstance(want, (int, bool, str)) else .5 * 10 ** -len(repr(want).split('.')[1]) + 1e-9
    ok = got == want if tol == 0 else abs(got - want) <= tol
    ROWS.append((id, got, want, ok, kind, src))


def wp2_table(path):
    """change -> method -> (held, forecasts, mean width)."""
    D = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in settled(path):
        if r.get('change', r['self_state']) != NOT_IN_PILOT: D[r['method']][r.get('change', r['self_state'])].append((held(T(r), r['k'], r['n']), width(T(r))))
    return D


def wp2_line(D):
    share = {c: np.mean([h for h, _ in v]) for c, v in D['Retest'].items()}
    w = lambda m: np.mean([x for v in D[m].values() for _, x in v])
    return len(share), float(np.mean(list(share.values()))), int(round(100 * min(share.values()))), float(w('Retest') / w('new record'))


def wp2():
    said = {'in-view': (.915, 87, .48), 'no-outdated': (.929, 87, .59), 'on-subject': (.907, 80, .59), 'some-needed': (.919, 83, .66)}
    ctrl = {'in-view': (.866, 79), 'no-outdated': (.813, 67), 'on-subject': (.807, 73), 'some-needed': (.748, 63)}
    r1 = {'no-outdated': (.779, 51), 'on-subject': (.806, 68), 'some-needed': (.717, 55)}
    for s in SKILLS:
        p = f'wp2/round2/e1_{s}_byconv_ledger.jsonl.gz'; n, m, w, q = wp2_line(wp2_table(p))
        check(f'WP2.{s}.changes', n, 14, p); check(f'WP2.{s}.mean', m, said[s][0], p); check(f'WP2.{s}.worst', w, said[s][1], p); check(f'WP2.{s}.width', q, said[s][2], p)
        p = f'wp2/round2/e1_{s}_plain_ledger.jsonl.gz'; n, m, w, q = wp2_line(wp2_table(p))
        check(f'WP2.{s}.control.mean', m, ctrl[s][0], p); check(f'WP2.{s}.control.worst', w, ctrl[s][1], p)
        if s in r1:
            p = f'wp2/e1_{s}_ledger.jsonl.gz'; n, m, w, q = wp2_line(wp2_table(p))
            check(f'WP2.{s}.round1.mean', m, r1[s][0], p); check(f'WP2.{s}.round1.worst', w, r1[s][1], p)


def wp3():
    p = 'wp3/e2_synthetic.json'; d = json.load(open(os.path.join(RES, p)))
    check('WP3.held', float(np.mean([v['by_conversation'] for v in d['holds'].values()])), .849, p, 'summary')
    check('WP3.held.plain', float(np.mean([v['every_case'] for v in d['holds'].values()])), .48, p, 'summary')
    M = d['single_note_60']['margins']
    for r, v in {'base rate': (.275, .253, .297), 'in store now': (.257, .231, .284), '3-turn chain': (.206, .183, .231), '(a) STI logistic': (.257, .233, .282)}.items():
        g = (M[r]['by_conversation'], *M[r]['by_conversation_ci'])
        for a, x, y in zip(('margin', 'low', 'high'), g, v): check(f'WP3.{r}.{a}', x, y, p, 'summary')


def wp4():
    p = 'wp4/e3_ledger_strict.jsonl'; S = collections.defaultdict(list)
    for r in settled(p):
        if r['method'] == 'library-contract': S[r['history'], r['step'], r['version']].append(r)
    need = {s: any(r['k'] == 0 for r in F) for s, F in S.items()}; skip = {s: all(r['truth'] is not None for r in F) for s, F in S.items()}
    check('WP4.steps', len(S), 130, p); check('WP4.below', sum(need.values()), 28, p)
    check('WP4.skipped', sum(skip.values()), 1, p); check('WP4.slips', sum(need[s] and skip[s] for s in S), 0, p)
    M = [s for s in S if s[0] in WITH_MARGIN]
    check('WP4.margin.steps', len(M), 37, p); check('WP4.margin.not_needed', sum(not need[s] for s in M), 28, p); check('WP4.margin.saved', sum(skip[s] and not need[s] for s in M), 1, p)
    lo, hi = tv.interval((.711, .978)); check('WP4.declared.low', lo, .59, 'wp4/REPORT.md (belief 32 of 45)', 'summary'); check('WP4.declared.high', hi, .81, 'wp4/REPORT.md (belief 32 of 45)', 'summary')


def wp4_kinds():
    """Declarations scored by kind: the option on, against WP4's own ledger (the option off)."""
    p = 'wp4_kinds/e3_ledger_by-kind_strict.jsonl'; S = collections.defaultdict(list); on = settled(p); off = settled('wp4/e3_ledger_strict.jsonl')
    for r in on:
        if r['method'] == 'library-contract': S[r['history'], r['step'], r['version']].append(r)
    need = {s: any(r['k'] == 0 for r in F) for s, F in S.items()}; skip = {s: all(r['truth'] is not None for r in F) for s, F in S.items()}
    M = [s for s in S if s[0] in WITH_MARGIN]
    check('K.steps', len(S), 130, p); check('K.margin.steps', len(M), 37, p); check('K.margin.not_needed', sum(not need[s] for s in M), 28, p)
    check('K.margin.saved', sum(skip[s] and not need[s] for s in M), 1, p); check('K.skipped', sum(skip.values()), 1, p); check('K.slips', sum(need[s] and skip[s] for s in S), 0, p)
    key = lambda r: (r['method'], r['question'], r['history'], r['step'], r['version'], r['group']); A, B = ({key(r): r['truth'] for r in X} for X in (off, on)); assert A.keys() == B.keys() and len(A) == len(on)
    check('K.forecasts', len(on), 1390, p); check('K.changed', sum(A[q] != B[q] for q in A), 17, p); check('K.decisions.changed', sum((A[q] is None) != (B[q] is None) for q in A if q[0] == 'library-contract'), 0, p)
    p = 'wp4_kinds/e3_by-kind_strict.txt'; G = collections.defaultdict(list)                   # margins to two decimals; the smallest usable one is above 0.01
    for l in open(os.path.join(RES, p)):
        m = re.match(r'   (\S+)\s+(\S+)\s+(\S+)\s+\d+ of\s+\d+ .* (-?\d+\.\d\d)  (?:known|replay) ', l)
        if m: G[m[1], m[2]].append((m[3], float(m[4])))
    check('K.table.steps', len(G), 130, p, 'summary'); check('K.usable.margin', sum(all(x > 0 for _, x in g) for g in G.values()), 11, p, 'summary')
    N = [g for g in G.values() if g[0][0] == 'no_change']; check('K.no_change.steps', len(N), 21, p, 'summary'); check('K.no_change.blocked', sum(any(x <= 0 for _, x in g) for g in N), 20, p, 'summary')
    # the made-up histories are run again: pure Python, a fixed seed, about half a minute
    sys.path.insert(0, os.path.join(SELF, 'harness', 'experiments', 'wp4_kinds')); import synthetic
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): synthetic.run()
    p = 'wp4_kinds/synthetic.txt'; text = buf.getvalue(); check('K.synthetic.rerun.identical', text == open(os.path.join(RES, p)).read(), True, p)
    said = {'differ.no-change': ('differ           no-change     1 per hist, margin 0.20', 2.1, 54.2, .5, 14.2, 1.6), 'differ.touches-some': ('differ           touches-some  1 per hist, margin 0.20', 3.9, 22.0, .7, 3.2, 3.2),
            'differ.improves': ('differ           improves      1 per hist, margin 0.20', 10.1, 18.7, 15.6, 30.5, -5.5), 'same': ('same             no-change     1 per hist, margin 0.20', 3.1, 13.5, 2.5, 10.4, .7),
            'sparse-worse': ('sparse, worse    no-change     1 per hist, margin 0.20', 23.7, 46.1, 38.8, 76.9, -15.1), 'sparse-worse.none-on-record': ('sparse, worse    no-change     1/hist,  0 old, 0.20', 41.5, 80.3, 39.7, 79.0, 1.8),
            'turns-bad.21-30': ('turns bad         1 per hist, margin 0.20, decl. 21-30', 33.5, 84.1, 5.5, 12.9, 28.0)}
    for name, (start, *want) in said.items():
        v = [float(x) for x in re.findall(r'-?\d+\.\d', next(l for l in text.splitlines() if l.startswith(start))[len(start):])]
        for a, x, y in zip(('on.slip', 'on.saved', 'off.slip', 'off.saved', 'slips.more'), (*v[:4], v[8]), want): check(f'K.{name}.{a}', x, y, p)


def wp5():
    p = 'wp5/out/rows_by_conversation.jsonl'; R = lines(p); G = collections.defaultdict(list)
    for r in R: G[r['method']].append(r)
    cov = lambda X: float(np.mean([r['covered'] for r in X])); acc = lambda X: float(np.mean([r['keep'] == r['good'] for r in X]))
    P = G['policy']; last = max(r['v'] for r in P)
    check('WP5.seasons', len({r['season'] for r in P}), 12, p); check('WP5.changes', last, 40, p)
    check('WP5.coverage', cov(P), .888, p); check('WP5.first20', cov([r for r in P if r['v'] <= 20]), .908, p); check('WP5.last20', cov([r for r in P if r['v'] > 20]), .867, p)
    for m, v in {'policy': .819, 'one record': .765, 'new record 25': .619, 'new record 50': .637, 'full replay': .906, 'plain majority': .779, 'always keep': .765}.items(): check(f'WP5.accuracy.{m}', acc(G[m]), v, p)
    q = 'wp5/out/rows_plain.jsonl'; P = [r for r in lines(q) if r['method'] == 'policy']
    check('WP5.plain.first20', cov([r for r in P if r['v'] <= 20]), .904, q); check('WP5.plain.last20', cov([r for r in P if r['v'] > 20]), .846, q)


def in_bin(F):                                                            # Rule 10's credence is the strength itself, not the Beta mean
    B = [r for r in F if .7 <= r['truth'][0] < .9]; return sum(r['k'] for r in B), len(B)


def wp6():
    p = 'wp6/part2_ledger.jsonl.gz'; F = settled(p); by = lambda F, m: [r for r in F if r['method'] == m]
    for m, v in {'Rule 10, by conversation': (46, 144), 'full likelihood': (61, 127)}.items():
        k, n = in_bin(by(F, m)); check(f'WP6.2.round1.{m}.true', k, v[0], p); check(f'WP6.2.round1.{m}.n', n, v[1], p)
    p = 'wp6/round2/part2_round2_ledger.jsonl.gz'; F = settled(p)
    for m, v in {'Rule 10, discounted': (8, 8), 'Rule 10, round 1 mode': (14, 50), 'full likelihood': (31, 103), 'full likelihood, turns discounted': (29, 82)}.items():
        k, n = in_bin(by(F, m)); check(f'WP6.2.round2.{m}.true', k, v[0], p); check(f'WP6.2.round2.{m}.n', n, v[1], p)
    p = 'wp6/part3_ledger.jsonl.gz'; F = [r for r in settled(p) if not r['control']]
    for m, v in {'link, by conversation': 345, 'link, plain': 282, 'rollback restores everything': 13}.items():
        X = by(F, m); check(f'WP6.3.{m}.n', len(X), 385, p); check(f'WP6.3.{m}.held', sum(held(T(r), r['k'], r['n']) for r in X), v, p)


def wp7():
    said = {('keep', 'library'): (185, 0, 197, 194), ('empty', 'library'): (179, 3, 200, 195), ('keep', 'as if independent'): (184, 0, 184, 193), ('empty', 'as if independent'): (182, 2, 200, 193), ('keep', 'one copy'): (197, 2, 192, 200), ('empty', 'one copy'): (198, 8, 200, 198)}
    for i, s in enumerate(SKILLS):
        p = f'wp7/e6_{s}_byconv_ledger.jsonl'; F = settled(p)
        for (v, m), want in said.items(): check(f'WP7.{v}.{m}.{s}', sum(held(T(r), r['k'], r['n']) for r in F if r['variant'] == v and r['method'] == m), want[i], p)


def wp7r2():
    """Experiment 6 round 2: the merged agent is first tested on n cases."""
    table = {('keep', 'library', 10): (191, 5, 192, 186), ('empty', 'library', 10): (173, 24, 200, 189), ('keep', 'as if independent', 10): (184, 0, 171, 189), ('empty', 'as if independent', 10): (172, 10, 199, 191),
             ('keep', 'one copy', 10): (195, 14, 186, 189), ('empty', 'one copy', 10): (189, 46, 200, 191), ('keep', 'retested alone', 10): (175, 185, 187, 189), ('empty', 'retested alone', 10): (175, 184, 190, 186)}
    total = {('keep', 'library'): {0: 577, 5: 576, 10: 574, 20: 575, 50: 587}, ('empty', 'library'): {0: 584, 5: 586, 10: 586, 20: 597, 50: 625},
             ('keep', 'as if independent'): {10: 544}, ('empty', 'as if independent'): {10: 572}, ('keep', 'one copy'): {10: 584}, ('empty', 'one copy'): {10: 626},
             ('keep', 'retested alone'): {10: 736, 50: 732}, ('empty', 'retested alone'): {10: 735, 50: 740}, ('keep', 'Rule 5'): {10: 497}, ('empty', 'Rule 5'): {10: 512}}
    wide = {('keep', 'library', 10): .139, ('empty', 'library', 10): .147, ('keep', 'as if independent', 10): .13, ('empty', 'as if independent', 10): .139, ('keep', 'one copy', 10): .175, ('empty', 'one copy', 10): .194,
            ('keep', 'retested alone', 10): .429, ('empty', 'retested alone', 10): .432, ('keep', 'library', 50): .119, ('empty', 'library', 50): .125, ('keep', 'retested alone', 50): .215, ('empty', 'retested alone', 50): .218}
    H, W, twice, src = {}, {}, collections.Counter(), 'wp7r2/*_byconv_ledger.jsonl.gz'
    for s in SKILLS:
        for mode in ('byconv', 'plain'):
            p = f'wp7r2/{s}_{mode}_ledger.jsonl.gz'; G = collections.defaultdict(list)
            for r in settled(p):                                          # double counting: the past under both of its identifiers in one answer
                c = {e.rsplit('-', 1)[0] for e in r['evidence']}; twice[r['method'], 'n'] += 1; twice[r['method'], 'twice'] += {'pasta', 'pastb'} <= c; G[r['variant'], r['method'], r['retested']].append(r)
            if mode == 'plain': continue
            for q, X in G.items(): H[(*q, s)] = sum(held(T(r), r['k'], r['n']) for r in X); W[(*q, s)] = float(np.mean([width(T(r)) for r in X]))
            if s == 'no-outdated':
                mean = lambda r: r['truth'][0] * r['truth'][1] + (1 - r['truth'][1]) / 2
                for v, said, out in (('keep', {0: .46, 10: .48, 50: .53}, .67), ('empty', {0: .46, 10: .48, 50: .52}, .64)):
                    for n, c in said.items(): check(f'WP7r2.{v}.credence.{n}.{s}', float(np.mean([mean(r) for r in G[v, 'library', n]])), c, p)
                    check(f'WP7r2.{v}.outcome.{s}', float(np.mean([r['k'] / r['n'] for r in G[v, 'library', 10]])), out, p)
    for (v, m, n), want in table.items():
        for s, x in zip(SKILLS, want): check(f'WP7r2.{v}.{m}.{n}.{s}', H[v, m, n, s], x, src)
    for (v, m), D in total.items():
        for n, x in D.items(): check(f'WP7r2.{v}.{m}.{n}.all', sum(H[v, m, n, s] for s in SKILLS), x, src)
    w = lambda v, m, n: float(np.mean([W[v, m, n, s] for s in SKILLS]))
    for (v, m, n), x in wide.items(): check(f'WP7r2.{v}.{m}.{n}.width', w(v, m, n), x, src)
    for v, x in (('keep', .32), ('empty', .34)): check(f'WP7r2.{v}.width.ratio', w(v, 'library', 10) / w(v, 'retested alone', 10), x, src)
    for v, a, b in (('keep', 569, 551), ('empty', 562, 551)):
        for m, x in (('library', a), ('retested alone', b)): check(f'WP7r2.{v}.{m}.10.other three', sum(H[v, m, 10, s] for s in SKILLS if s != 'no-outdated'), x, src)
    src = 'wp7r2/*_ledger.jsonl.gz'
    for m, x in (('library', 0), ('as if independent', 11200)): check(f'WP7r2.{m}.answers', twice[m, 'n'], 11200, src); check(f'WP7r2.{m}.twice', twice[m, 'twice'], x, src)
    p = 'wp7r2/resample.json'; B = json.load(open(os.path.join(RES, p)))['held']
    for v, m, x in (('keep', 'library', 0), ('empty', 'library', 1), ('keep', 'retested alone', 199), ('empty', 'retested alone', 199)):
        X = np.array(B[f'{v}|{m}|10'])[:, -1]; check(f'WP7r2.{v}.{m}.resamples', len(X), 200, p, 'summary'); check(f'WP7r2.{v}.{m}.resamples.met', int((X >= .85 - 1e-9).sum()), x, p, 'summary')


def wp10():
    d = os.path.join(SELF, 'watch', 'evidence', 'rerun1_ruleA'); H = N = 0
    for l in open(os.path.join(d, 'held_table.md')):
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        if len(c) == 6 and '/' in c[4] and c[2].startswith('('):
            t = tuple(float(x) for x in c[2].strip('()').split(',')); k, n = map(int, c[4].split('/')); N += 1; H += held(t, k, n)
    check('WP10.forecasts', N, 15, 'watch/evidence/rerun1_ruleA/held_table.md'); check('WP10.held', H, 14, 'watch/evidence/rerun1_ruleA/held_table.md')


def judge():
    p = 'needed/judge40/judge40_all_jobs.jsonl'; J = [r for r in lines(p) if r['status'] == 'ok']; one, again = {}, []
    for r in J:                                                           # 27 cases were judged twice by accident, both marked run 1
        if r['case'] in one: again.append(r)
        else: one[r['case']] = r['labels_by_note']
    check('J.calls', len(J), 67, p); check('J.cases', len(one), 40, p)
    L = [v for x in one.values() for v in x.values()]; check('J.pairs', len(L), 1000, p); check('J.needed', sum(L), 98, p)
    A = [(one[r['case']][n], v) for r in again for n, v in r['labels_by_note'].items()]
    a, b = np.array(A, bool).T; po = np.mean(a == b); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    check('J.repeat.pairs', len(A), 675, p); check('J.kappa', float((po - pe) / (1 - pe)), .83, p)


def people():
    p = 'people/frozen_1440_classes.json'; C = collections.Counter(r['cls'] for r in json.load(open(os.path.join(RES, p))))
    check('P.turns', sum(C.values()), 1440, p); check('P.parser', C['parser'], 1143, p); check('P.ingress', C['ingress'], 17, p); check('P.person.turns', C['person'] + C['person_repeat'], 7, p)
    p = 'people/counts.json'; d = json.load(open(os.path.join(RES, p)))
    check('P.unique', d['people_messages_unique'], 54, p, 'summary'); check('P.judge40.parser', d['judge40']['parser'], 39, p, 'summary'); check('P.judge40.ingress', d['judge40']['ingress'], 1, p, 'summary')
    check('P.days.sum', sum(r['n'] for r in d['people_per_day']), 54, p); check('P.persons', len({r['person'] for r in d['people_per_day']}), 2, p)
    check('P.ruleA.all.parser', d['labels_A_all'] == {'parser': 41}, True, p, 'summary'); check('P.ruleA.cases.parser', d['labels_A_turn_ge_70'] == {'parser': 25}, True, p, 'summary')


PARTS = [wp2, wp3, wp4, wp4_kinds, wp5, wp6, wp7, wp7r2, wp10, judge, people]


def main():
    for f in PARTS: f()
    for id, got, want, ok, kind, src in ROWS:
        g = f'{got:.4f}' if isinstance(got, float) else got
        print(f"{'ok  ' if ok else 'DIFF'} {id:52s} {str(g):>8s}  report {str(want):>6s}  {kind:10s} {src}")
    bad = sum(not r[3] for r in ROWS); print(f'{len(ROWS)} numbers checked, {bad} differ'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
