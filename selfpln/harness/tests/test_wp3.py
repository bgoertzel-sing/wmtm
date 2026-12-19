#!/usr/bin/env python3
"""WP3: one test per new rival / task (selfpln_wmtm/wp3.py).  python3 tests/test_wp3.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import wp3, truth as tv


def test_a_logistic():
    rng = np.random.default_rng(1); x = rng.exponential(5, 20000); p = 1 / (1 + np.exp(-(-2 + 1.2 * np.log1p(x))))
    b = wp3.logistic_fit(x, rng.random(x.size) < p); assert abs(b[0] + 2) < .1 and abs(b[1] - 1.2) < .08, b
    q = wp3.logistic_predict(b, x); assert abs(q.mean() - p.mean()) < .01
    b0 = wp3.logistic_fit(np.zeros(100), np.arange(100) < 25); assert abs(1 / (1 + np.exp(-b0[0])) - .25) < 1e-6


def test_b_change():
    f = wp3.change_forecast([1, 0, 1], .9, .1); assert list(f) == [.9, .1, .9]


def test_c_sure():
    assert wp3.sure(tv.count(990, 1000)) and not wp3.sure(tv.count(5, 10))
    assert list(wp3.sure_forecast([1, 0], True, .7)) == [.7, 0.] and list(wp3.sure_forecast([1, 0], False, .7)) == [0., 0.]
    c = wp3.calibration([.9, .9, .2, .9], [1, 0, 1, 1], [1, 1, 2, 2]); assert c['claims'] == 3 and abs(c['plain'] - 2 / 3) < 1e-9 and c['by_conversation'] == .75


def test_d_lookup():
    pol = wp3.not_known([[tv.count(999, 1000)], [tv.count(1, 10), tv.count(999, 1000)]]); assert list(pol) == [False, True]
    assert wp3.lookup([1, 0, 1], [2, 1, 0], [3, 3, 2]) == (2, 3, 5)


def test_margins():
    S = {'law': {g: [-.1] * (g + 1) for g in range(10)}, 'r': {g: [-.3] * (g + 1) for g in range(10)}}
    m = wp3.margin_table(S, 'law', ['r'], np.random.default_rng(0), 200)['r']
    assert abs(m['by_conversation'] - .2) < 1e-9 and abs(m['plain'] - .2) < 1e-9 and abs(m['by_conversation_ci'][0] - .2) < 1e-9
    assert abs(wp3.log_score([.5, .5], [1, 0]) - np.log(.5)) < 1e-12


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'): f(); print(k, 'passed')
