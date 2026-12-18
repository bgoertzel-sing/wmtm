#!/usr/bin/env python3
"""WP6 round 2: where the credences in [0.7, 0.9) go wrong (descriptive, after the run; not a test and not used to choose
anything).

    python3 experiments/wp6/e5_round2_where.py LEDGER [OUT.txt]

From a part 2 ledger (part2_round2_ledger.jsonl or .gz, or round 1's part2_ledger), per arm: the line bin split by the
number of turns seen (how many credences, how many true), and the pairs (setting in force, candidate) that take the wrong
credences of the bin, most frequent first.  Reads only identifiers, credences and outcomes from the ledger.
"""
import gzip, json, sys
from collections import Counter, defaultdict

NEAR = (0.7, 0.9)


def main(path, out=None):
    op = gzip.open if path.endswith('.gz') else open
    F, O = {}, {}
    with op(path, 'rt') as f:
        for line in f:
            x = json.loads(line)
            if x['kind'] == 'forecast': F[x['id']] = x
            elif x['kind'] == 'outcome': O[x['id']] = x['k']
    assert set(F) == set(O), 'every forecast has its outcome'
    obs = defaultdict(list)
    for i, x in F.items(): obs[x['method'], x['self_state'], x['turns']].append((x['candidate'], x['truth'][0], O[i]))
    lines = []; say = lines.append
    by_arm = defaultdict(list)
    for (arm, state, t), C in obs.items():
        true = [c for c, _, k in C if k == 1]; assert len(true) == 1 and len(C) == 15, (arm, state, t)
        for c, p, k in C: by_arm[arm].append((t, true[0], c, p, k))
    for arm, R in by_arm.items():
        B = [r for r in R if NEAR[0] <= r[3] < NEAR[1]]
        say(f'{arm}: {sum(r[4] for r in B)} of {len(B)} credences in [0.7, 0.9) true')
        T = Counter(r[0] for r in B); K = Counter(r[0] for r in B if r[4])
        say('   by turns seen: ' + ', '.join(f'{t}: {K[t]} of {T[t]}' for t in sorted(T)))
        W = Counter((r[1], r[2]) for r in B if not r[4]); n = sum(W.values())
        say(f'   wrong ones ({n}), setting in force -> candidate given 0.7-0.9, most frequent: ' + ', '.join(f'{a} -> {b}: {m}' for (a, b), m in W.most_common(8)))
        S = Counter(r[1] for r in B if not r[4])
        say('   wrong ones by setting in force: ' + ', '.join(f'{a}: {m}' for a, m in S.most_common()))
        say('')
    text = '\n'.join(lines); print(text)
    if out:
        with open(out, 'w') as f: f.write(text + '\n')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:3])
