#!/usr/bin/env python3
"""Tests of Experiment 6 round 2 (experiments/e6_retest.py), on made-up pools: no fork is read.

    python3 tests/test_e6_retest.py [PETTA LIBRARY]        (with PeTTa: also that the library gives what Python gives)
"""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..')); sys.path.insert(0, os.path.join(here, '..', 'experiments'))
import numpy as np
import e6_retest as e6
from selfpln_wmtm.ledger import holds as ledger_holds
from selfpln_wmtm.library import Answer, Library, being


def made_up(seed=3, forks=24):
    R = np.random.default_rng(seed); P = {}
    for name, n, who in (('past', 40, 'o'), ('lifea', 60, 'a'), ('lifeb', 60, 'b'), ('after-keep', 60, 'mab'), ('after-empty', 60, 'mab')):
        P[name] = dict(fork=np.repeat(np.arange(1, forks + 1), n), turn=np.tile(np.arange(n), forks), **{x: R.random(n * forks) < .3 + .1 * i for i, x in enumerate(who)})
    return P


def refused(f, *a):
    try: f(*a)
    except AssertionError: return True
    return False


def drawing(P):
    """Retested cases are nested, share no case with the links, and never come from an outcome fork; the draw is the same in both countings."""
    for d in range(20):
        D, E = e6.draw(P, 5, d, True), e6.draw(P, 5, d, False); assert D['evidence'] == E['evidence'] and len(D['evidence']) == len(D['held']) == 12
        for v in e6.VARIANTS:
            A = D['after'][v]; assert A['retest', 5].verdicts < A['retest', 10].verdicts < A['retest', 20].verdicts < A['retest', 50].verdicts
            assert all(A[k].verdicts == E['after'][v][k].verdicts for k in A) and E['after'][v]['retest', 10].k_n[1] == 10
            forks = {int(P['after-' + v]['fork'][i]) for it in A.values() for _, _, i in it.verdicts}; assert forks <= set(D['evidence']) and not forks & set(D['held'])
            for x in 'ab': assert not any(P['after-' + v]['m'][i] == P['after-' + v][x][i] for _, _, i in A['new' + x].verdicts)


def outcome_guard(P):
    """The assertion of acceptance 4 does fire: on a retested outcome case, and on another case of an outcome fork."""
    p = P['after-keep']; O = np.flatnonzero(p['fork'] == 7)
    e6.no_outcome_retested({0, 1}, O, p, [7]); assert refused(e6.no_outcome_retested, {0, int(O[0])}, O, p, [7]) and refused(e6.no_outcome_retested, {int(O[5])}, O[:3], p, [7])


def resampled_split(P):
    """A fork drawn twice goes to one side with both its copies."""
    for r in range(200):
        pick = np.random.default_rng(r).choice(24, 24).tolist(); ev, held = e6.split(pick, np.random.default_rng(r + 1)); assert not set(ev) & set(held) and sorted(ev + held) == sorted(pick) and len(ev) >= 12


def the_check(P):
    """The check finds the past entered twice, and a single case shared by two items; it passes the same past cited once."""
    D = e6.draw(P, 5, 0, True); ans = lambda ids: Answer((.5, .9), sorted(ids), 1)
    for m, n in e6.plan(True):
        _, ids = e6.kb(m, n, D, 'keep', 'skill', 0); c = e6.check(ans(ids), ids); assert c['twice'] == (m == 'as if independent') and c['shared'] == (200 if c['twice'] else 0), (m, n, c)
    _, ids = e6.kb('as if independent', 10, D, 'keep', 'skill', 0); one = [i for i in ids if i != 'pastb-0']; assert not e6.check(ans(one), ids)['twice']
    _, ids = e6.kb('library', 10, D, 'keep', 'skill', 0); ids['retest-0'].verdicts.add(('m', 'after-keep', next(i for x, _, i in ids['linkma-0'].verdicts if x == 'm')))
    assert e6.check(ans(ids), ids) ['shared'] == 1 and refused(e6.check, ans(['nowhere-0']), ids)


def held_fast(P):
    R = np.random.default_rng(1)
    for _ in range(500):
        T, n = (R.random(), .5 + .499 * R.random()), int(R.integers(1, 900)); k = int(R.integers(0, n + 1)); assert e6.held(T, k, n) == ledger_holds(T, k, n), (T, k, n)


def in_the_library(P, L):
    todo = [(m, n, v, D) + e6.kb(m, n, D, v, 'skill', d) for d in range(2) for D in [e6.draw(P, 5, d, True)] for v in e6.VARIANTS for m, n in e6.plan(True)]
    for (m, n, v, D, _, ids), a in zip(todo, L.ask([(B, being('vM', 'skill')) for *_, B, _ in todo])):
        assert e6.check(a, ids)['twice'] == (m == 'as if independent'), (m, n, a); T = e6.python(m, n, D, v)
        assert T is None or max(abs(T[0] - a.truth[0]), abs(T[1] - a.truth[1])) < 1e-5, (m, n, T, a)
        assert m == 'Rule 5' or set(a.evidence) == set(ids), (m, n, a)      # the retest is always used; Rule 5's result only if it is the narrowest


if __name__ == '__main__':
    P = made_up()
    for f in (drawing, outcome_guard, resampled_split, the_check, held_fast): f(P); print('passed:', f.__name__, flush=True)
    if len(sys.argv) > 2: in_the_library(P, Library(*sys.argv[1:3])); print('passed: in_the_library')
