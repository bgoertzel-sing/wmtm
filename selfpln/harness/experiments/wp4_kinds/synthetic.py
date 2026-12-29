#!/usr/bin/env python3
"""Synthetic histories with known reliabilities (results/wp4_kinds/RULE.md section 4).

    python3 experiments/wp4_kinds/synthetic.py check PETTA_ROOT LIBRARY     # the Python copy against the library
    python3 experiments/wp4_kinds/synthetic.py run > results/wp4_kinds/synthetic.txt

A replay is skipped if margin + rate > 1 (the Contract rule still-knows, for an old version measured on every case).
A right declaration changes nothing; a wrong one loses a share of the cases drawn evenly from 0 to 1.  Skipping is a slip
if the loss is larger than the margin.  With no declaration on record both ways of counting ask for a replay.
"""
import os, random, re, sys
from collections import defaultdict
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'), os.path.dirname(os.path.abspath(__file__))]
from kindrule import all_kinds, by_kind

KINDS = ['no-change', 'touches-some', 'improves']
RATE = {'no-change': .95, 'touches-some': .75, 'improves': .35}
SIZES, MARGINS, REPEATS, SEED = (0, 1, 2, 5, 10, 20, 50), (0, .05, .1, .2, .4), 2000, 20261229
METHODS = ('by kind', 'all together', 'trust declaration', 'always replay')


def draw(R, n, rate, per, sd=0.):
    """n declarations of one kind, `per` in each history: [(right, total), ...]"""
    out = []
    while n > 0:
        m = min(per, n); p = min(1., max(0., R.gauss(rate, sd))) if sd else rate
        out.append((sum(R.random() < p for _ in range(m)), m)); n -= m
    return out


def rates(kind, record):
    if not record: return 0., 0.
    (a, b), (c, d) = by_kind(kind, record), all_kinds(record); return a / b, c / d


def loss(R, rate, sd=0.):
    p = min(1., max(0., R.gauss(rate, sd))) if sd else rate
    return 0. if R.random() < p else R.random()


def skips(rate, margin): return margin > 0 and margin + rate > 1 + 1e-12


class Tally:
    """per method: slips, skips that were right, steps, steps that needed no replay; and the slips of on less off, paired"""
    def __init__(self): self.t = {m: [0, 0] for m in METHODS}; self.n = self.free = 0; self.d = self.d2 = 0
    def add(self, on, off, margin, lost):
        ok = lost <= margin; self.n += 1; self.free += ok; s = {}
        for m, skip in zip(METHODS, (skips(on, margin), skips(off, margin), True, False)):
            s[m] = skip and not ok; self.t[m][0] += s[m]; self.t[m][1] += skip and ok
        d = s['by kind'] - s['all together']; self.d += d; self.d2 += d * d
    def cells(self):
        d = self.d / self.n; se = max(0., self.d2 / self.n - d * d)**.5 / self.n**.5
        return ''.join(f'{100 * a / self.n:7.1f}{100 * b / max(1, self.free):7.1f}' for a, b in self.t.values()) + f'   {100 * d:+6.1f} +-{200 * se:4.1f}'


HEADER = ' ' * 46 + ''.join(f'{m[:14]:>14s}' for m in METHODS) + '   slips, by kind\n' + ' ' * 46 + '   slip  saved' * len(METHODS) + '   less all, 2 se'


def settings():
    same = dict.fromkeys(KINDS, .7)
    for per in (1, 5):
        for asked in KINDS:
            for n in SIZES:
                yield 'differ', asked, n, per, RATE, 10, 0.
                yield 'histories differ', asked, n, per, RATE, 10, .15
        for n in SIZES: yield 'same', 'no-change', n, per, same, 10, 0.
        for n in (0, 1, 2):
            yield 'sparse, worse', 'no-change', n, per, dict(RATE, **{'no-change': .35, 'improves': .95}), 20, 0.
            yield 'sparse, better', 'no-change', n, per, dict(RATE, improves=.75), 20, 0.


def run():
    R = random.Random(SEED); total = defaultdict(Tally); by_size = defaultdict(Tally); order = []
    for name, asked, n, per, rate, others, sd in settings():
        for _ in range(REPEATS):
            rec = {k: draw(R, n if k == asked else others, rate[k], per, sd) for k in KINDS}
            on, off = rates(asked, {k: h for k, h in rec.items() if h}); lost = loss(R, rate[asked], sd)
            for m in MARGINS:
                total[name, asked, per, m].add(on, off, m, lost); by_size[name, asked, per, m, n].add(on, off, m, lost)
    print(f'seed {SEED}, {REPEATS} repeats per cell. slip: % of steps where the replay was skipped and the version was below the line.')
    print('saved: % of the replays not needed that were skipped. Other kinds have 10 declarations each on record (20 in sparse).\n')
    print('Over all record sizes\n' + HEADER)
    for (name, asked, per, m), T in sorted(total.items()): print(f'{name:17s}{asked:13s}{per:2d} per hist, margin{m:5.2f}' + T.cells())
    print('\nBy number of earlier declarations of the asked kind\n' + HEADER)
    for (name, asked, per, m, n), T in sorted(by_size.items()):
        if m > 0: print(f'{name:17s}{asked:13s}{per:2d}/hist, {n:2d} old,{m:5.2f} ' + T.cells())
    print('\nA kind that turns bad: no-change right 0.98 for its first 20 declarations, then 0.5; 10 of each other kind on record\n' + HEADER)
    for per in (1, 5):
        T = defaultdict(Tally); back = []
        for _ in range(REPEATS):
            rec = {k: draw(R, 10, RATE[k], per) for k in KINDS[1:]}; own, last = [], None
            for i in range(80):
                on, off = rates('no-change', dict(rec, **({'no-change': own} if own else {}))); p = .98 if i < 20 else .5; lost = loss(R, p)
                for m in MARGINS[1:]: T[per, m, min(i // 10, 7)].add(on, off, m, lost)
                if i >= 20 and last is None and not skips(on, .2): last = i - 20
                if own and own[-1][1] < per: own[-1] = (own[-1][0] + (lost == 0), own[-1][1] + 1)
                else: own.append((int(lost == 0), 1))
            back.append(60 if last is None else last)
        for (p, m, b), t in sorted(T.items()): print(f'turns bad        {p:2d} per hist, margin{m:5.2f}, decl. {10 * b + 1:2d}-{10 * b + 10:2d} ' + t.cells())
        back.sort(); print(f'   margin 0.2, {per} per history: by kind first asks for a replay after {back[len(back) // 2]} bad-phase declarations (median), {back[int(.9 * len(back))]} (90th percentile)')


def check(petta, library, count=150):
    """rate and decision of the Python copy against the library, through the statements e3_replays.py makes"""
    from selfpln_wmtm.library import Library
    R = random.Random(SEED + 1); L = Library(petta, library); cs, qs = [], []
    for i in range(count):
        rec = {k: draw(R, n, R.random(), R.choice((1, 3, 5))) for k in KINDS for n in [R.choice((0, 1, 2, 5, 10, 20))] if n}
        if not rec: rec = {'improves': [(1, 2)]}
        asked, m, theta = R.choice(KINDS), R.choice(MARGINS), .5; cs.append((asked, rec, m))
        t = ' '.join(f"({k} ({' '.join(f'({a} {b})' for a, b in h)}))" for k, h in rec.items())
        kb = [f'(Contract K1 {theta})', f'(Sentence ((Implication (Being v1) (Passes K1)) (stv {theta + m} 1.0)) (replay-1))',
              f'(Sentence ((Implication (Reports (As v1 (Passes K1))) (As v1 (Passes K1))) (Truth_Declared {asked} ({t}))) (declarations-1))',
              '(Sentence ((Implication (Being v2) (Reports (As v1 (Passes K1)))) (stv 1.0 1.0)) (said-1))']
        qs += [(kb, '(Implication (Being v2) (Knows K1))'), (kb, '(Implication (Reports (As v1 (Passes K1))) (As v1 (Passes K1)))')]
    for col, option in ((1, ''), (0, '\n!(add-atom &self (SelfPLN.Option declarations-by-kind))\n')):
        base = L.text; L.text += option; A = L.ask(qs); L.text = base; worst = differ = skipped = 0
        for i, (asked, rec, m) in enumerate(cs):
            r = rates(asked, rec)[col]; worst = max(worst, abs(r - A[2 * i + 1].truth[0])); known = A[2 * i] is not None
            differ += known != skips(r, m); skipped += known
        print(f"{'by kind' if option else 'all together'}: {count} questions, {skipped} known; decisions that differ {differ}, largest difference in rate {worst:.1e}")
        assert not differ and worst < 1e-6


if __name__ == '__main__': check(*sys.argv[2:4]) if sys.argv[1:2] == ['check'] else run()
