#!/usr/bin/env python3
"""Recompute the report's headline numbers from the committed data, and compare them with what the report says.

    python3 selfpln/report/check.py            (needs numpy and scipy; about a minute; no model, no PeTTa, no network)

Each line gives an id (used in the report's trace table), the recomputed value, the reported value and the file read.
Exit code 1 if any line differs.  Kinds: "recomputed" = counted again from ledgers or rows; "summary" = read or averaged
from a committed summary, because the step before it needs PeTTa and the library.
"""
import collections, gzip, json, os, sys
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
    margin = {'e07-history', 'e07-both-flags-history', 'e07-canary11', 'g01-markercand27', 'recall-probe-s20261111', 'recall-probe-s20261113'}   # as wp4/REPORT.md lists them
    M = [s for s in S if s[0] in margin]
    check('WP4.margin.steps', len(M), 37, p); check('WP4.margin.not_needed', sum(not need[s] for s in M), 28, p); check('WP4.margin.saved', sum(skip[s] and not need[s] for s in M), 1, p)
    lo, hi = tv.interval((.711, .978)); check('WP4.declared.low', lo, .59, 'wp4/REPORT.md (belief 32 of 45)', 'summary'); check('WP4.declared.high', hi, .81, 'wp4/REPORT.md (belief 32 of 45)', 'summary')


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


PARTS = [wp2, wp3, wp4, wp5, wp6, wp7, wp10, judge, people]


def main():
    for f in PARTS: f()
    for id, got, want, ok, kind, src in ROWS:
        g = f'{got:.4f}' if isinstance(got, float) else got
        print(f"{'ok  ' if ok else 'DIFF'} {id:52s} {str(g):>8s}  report {str(want):>6s}  {kind:10s} {src}")
    bad = sum(not r[3] for r in ROWS); print(f'{len(ROWS)} numbers checked, {bad} differ'); return bool(bad)


if __name__ == '__main__': sys.exit(main())
