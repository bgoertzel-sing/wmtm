"""Per-forecast settlement of the review-1 re-run ledgers with the ledger's own holds().
Prints switch, skill, truth (s,c), 90% interval of k for n=m, outcome k/m, held. Text-free."""
import json, sys, os
H = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'harness')
sys.path.insert(0, os.path.abspath(H))
from selfpln_wmtm.ledger import holds
from scipy.stats import betabinom
import selfpln_wmtm.ledger as L
tv = L.tv
def kint(T, n):
    if T[1] >= 1: k = round(T[0] * n); return k, k
    N = 1 / (1 - T[1]); a, b = tv.mean(T) * N, (1 - tv.mean(T)) * N; D = betabinom(n, a, b)
    ks = [k for k in range(n + 1) if D.cdf(k) >= .05 and D.sf(k - 1) >= .05]
    return (min(ks), max(ks)) if ks else (None, None)
d = os.path.dirname(os.path.abspath(__file__)); tot = held = 0
print('| switch | skill | truth (s, c) | 90% interval of k | outcome k/m | held |')
print('|---|---|---|---|---|---|')
for sw in ('s1', 'stepB1', 'e07v3'):
    rows = [json.loads(l) for l in open(os.path.join(d, f'ledger_{sw}.jsonl'))]
    F = {r['id']: r for r in rows if r['kind'] == 'forecast'}
    for o in (r for r in rows if r['kind'] != 'forecast'):
        f = F[o.get('forecast', o.get('id'))]; T = f['truth']; k, m = o['k'], o['n']
        lo, hi = kint(T, m); h = holds(T, k, m); tot += 1; held += h
        print(f"| {sw} | {f['question']} | ({T[0]:.2f}, {T[1]:.2f}) | {lo}-{hi} of {m} | {k}/{m} | {'yes' if h else '**no**'} |")
print(f'\nheld {held}/{tot}')
