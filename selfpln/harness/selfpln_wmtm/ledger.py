"""A file of forecasts, written before their outcomes are known.

One JSON object per line, only ever appended to.  A line of kind "forecast" says what the agent claims, a later line of kind
"outcome" says how it turned out.  Each line carries a hash of the line before it, so that a forecast cannot be changed or
put in afterwards without this showing.
"""
import hashlib, json, os
from collections import defaultdict
from datetime import datetime, timezone
from math import lgamma
from scipy.stats import betabinom
from . import truth as tv


class Ledger:
    def __init__(self, path):
        self.path, self.last, self.forecasts, self.outcomes = path, '', {}, {}
        if os.path.exists(path):
            with open(path) as f:
                for line in f: self._take(line.rstrip('\n'))

    def _take(self, line):
        x = json.loads(line)
        if x['previous'] != self.last: raise ValueError(f'{self.path}: line {x.get("id")} does not follow the one before it')
        self.last = hashlib.sha256(line.encode()).hexdigest()[:16]
        (self.forecasts if x['kind'] == 'forecast' else self.outcomes)[x['id']] = x

    def _append(self, **x):
        line = json.dumps(dict(x, time=datetime.now(timezone.utc).isoformat(timespec='seconds'), previous=self.last))
        with open(self.path, 'a') as f: f.write(line + '\n')
        self._take(line)

    def commit(self, experiment, method, self_state, question, truth, evidence=(), judged=0, **more):
        """truth: (strength, confidence), or None for "cannot say".  judged: how many cases somebody had to judge for it."""
        i = len(self.forecasts) + 1
        self._append(kind='forecast', id=i, experiment=experiment, method=method, self_state=self_state, question=question,
                     truth=truth and [round(x, 6) for x in truth], evidence=list(evidence), judged=judged, **more)
        return i

    def settle(self, i, k, n, how, **more):
        """It was the case in k of n cases.  more: further fields of the outcome line (WP2 round 2: the raw cases when k of n
        are counted by conversation); without them the line is as before."""
        if i not in self.forecasts: raise ValueError(f'forecast {i} was never made')
        if i in self.outcomes: raise ValueError(f'forecast {i} has been settled already')
        self._append(kind='outcome', id=i, k=int(k), n=int(n), how=how, **more)

    def settled(self):
        keep = lambda o: {x: v for x, v in o.items() if x not in ('kind', 'id', 'k', 'n', 'how', 'time', 'previous')}
        return [dict(self.forecasts[i], k=o['k'], n=o['n'], **{f'outcome_{x}': v for x, v in keep(o).items()}) for i, o in self.outcomes.items()]


def holds(T, k, n):
    """Is k of n within what the 90% interval of T allows?  Takes into account that n cases only show the rate roughly."""
    if T[1] >= 1: return abs(T[0] - k / n) < 1e-9
    N = 1 / (1 - T[1]); a, b = tv.mean(T) * N, (1 - tv.mean(T)) * N; D = betabinom(n, a, b)
    return D.cdf(k) >= .05 and D.sf(k - 1) >= .05


def log_score(T, k, n):
    """Log probability per case that T gave to the cases as they came out, in nats.  Rewards being right and being sure of it."""
    N = 1 / (1 - min(T[1], 1 - 1e-9)); a, b = max(tv.mean(T) * N, 1e-9), max((1 - tv.mean(T)) * N, 1e-9); B = lambda x, y: lgamma(x) + lgamma(y) - lgamma(x + y)
    return (B(a + k, b + n - k) - B(a, b)) / n


def table(rows, by='method', within='change'):
    """For each method: how often its 90% intervals hold, on average and for the worst group, and how wide they are."""
    G = defaultdict(lambda: defaultdict(list)); said = defaultdict(lambda: [0, 0])
    for r in rows:
        said[r[by]][0] += 1
        if r['truth'] is None: continue
        said[r[by]][1] += 1; lo, hi = tv.interval(r['truth'])
        G[r[by]][r.get(within)].append((holds(r['truth'], r['k'], r['n']), hi - lo, abs(tv.mean(r['truth']) - r['k'] / r['n']), r['judged']))
    out = []
    for m, d in G.items():
        g = {w: [sum(x) / len(x) for x in zip(*v)] for w, v in d.items()}; avg = [sum(x) / len(x) for x in zip(*g.values())]; worst = min(g, key=lambda w: g[w][0])
        out.append(dict(method=m, forecasts=said[m][0], answered=said[m][1], holds=avg[0], worst=g[worst][0], worst_group=worst, width=avg[1], error=avg[2], judged=avg[3]))
    return out


def show(rows, **k):
    print(f"   {'method':34s} {'asked':>6s} {'said':>6s} {'holds':>6s} {'worst':>6s} {'width':>6s} {'error':>6s} {'judged':>6s}")
    for t in table(rows, **k):
        print(f"   {t['method']:34s} {t['forecasts']:6d} {t['answered']:6d} {t['holds']:6.2f} {t['worst']:6.2f} {t['width']:6.2f} {t['error']:6.3f} {t['judged']:6.0f}   (worst: {t['worst_group']})")
