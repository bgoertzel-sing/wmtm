#!/usr/bin/env python3
"""Experiment 6 (WP7): the pass line of results/wp7/REPORT.md section 1 applied to the eight ledgers of the run.

    python3 experiments/e6_summary.py results/wp7

Reads e6_SKILL_MODE_ledger.jsonl for the four skills and the two countings (byconv, plain).  For each counting, store variant
and method: per skill how many of the forecasts held (a "cannot say" counts as not held), the mean over the skills, the worst
skill, the mean width; the check of 6.6 (claimed weight against distinct cases); and the verdict of the pass line.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import Ledger, holds

SKILLS = ('in-view', 'no-outdated', 'on-subject', 'some-needed'); VARIANTS = ('keep', 'empty'); METHODS = ('library', 'as if independent', 'one copy')


def forks(folder):
    """What happened in the forks: the identity check, and what came into the merged journals."""
    import glob, gzip, json
    F = [json.load(gzip.open(p, 'rt')) for p in sorted(glob.glob(folder + '/lives/fork_*.json.gz'))]
    print(f'== {len(F)} forks, seeds {F[0]["seed"]}-{F[-1]["seed"]}')
    print(f'   merge of a copy with an unchanged copy of itself: same journal in {sum(R["identity"]["journal"] for R in F)} of {len(F)}, '
          f'same blocks on all {10} turns in {sum(R["identity"]["turns"] for R in F)} of {len(F)}')
    J = lambda k: [R['journals'][k] for R in F]
    print(f'   notes in the journal at the start {np.mean([R["notes0"] for R in F]):.1f}; at the merge, a {np.mean(J("a")):.1f}, b {np.mean(J("b")):.1f}; '
          f'the same in both {np.mean(J("same")):.1f}; merged {np.mean([R["after_keep"]["notes"] for R in F]):.1f} (mean per fork)')
    print(f'   notes written by each copy (harness) {len(F[0]["life_a"]["notes"])}; by WMTM itself (write-back) a {np.mean(J("wmtm_a")):.1f}, b {np.mean(J("wmtm_b")):.1f} per fork; '
          f'two notes under one id {sum(J("clash"))} in all ({sum(c > 0 for c in J("clash"))} forks), kept both')


def rates(folder):
    """Not deciding (found after the run): the rate of each skill for every agent and stretch, all 24 forks, plain.  Before
    the fork; each copy during its life (its own half of the topics, turns 40-99); and after the merge (all topics, turns
    100-159) the merged agent and, side by side on the same messages and cases, the copies as they were at the merge."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import e6_two_lives as e6
    RR = e6.load(folder + '/lives')
    print('\n== the skill, share of cases on which it held, all forks (not deciding; to read the forecasts)')
    print(f"   {'skill':12s} {'before':>7s} {'life a':>7s} {'life b':>7s} | {'variant':7s} {'merged':>7s} {'copy a':>7s} {'copy b':>7s}")
    for s in SKILLS:
        P = e6.pools(RR, s); first = True
        for v in VARIANTS:
            post = {x: [] for x in 'mab'}
            for R in RR:
                olds = {o for o, _, _ in R['probes']}; nd, to = e6.knows(R, 'ab'); A = R['after_' + v]
                T = [[k, b] for k, b in zip(R['post'], A['m'])]; C, f = e6.cases(s, T, nd, to, olds)
                for x in 'mab': post[x] += [f(A[x][c[0]], c) for c in C]
            head = f"   {s:12s} {P['past'][0].mean():7.3f} {P['lifea'][0].mean():7.3f} {P['lifeb'][0].mean():7.3f}" if first else ' ' * 39
            print(head + f" | {v:7s} {np.mean(post['m']):7.3f} {np.mean(post['a']):7.3f} {np.mean(post['b']):7.3f}"); first = False


def main(folder):
    forks(folder); verdict = {}
    for mode in ('byconv', 'plain'):
        rows = {s: Ledger(f'{folder}/e6_{s}_{mode}_ledger.jsonl').settled() for s in SKILLS}
        print(f'\n== counting: {"by conversation (A.8), primary" if mode == "byconv" else "plain (k of n)"}')
        print(f"   {'variant':7s} {'method':18s} " + ' '.join(f'{s:>13s}' for s in SKILLS) + f" {'mean':>6s} {'worst':>6s} {'width':>6s} {'said':>9s} {'over':>9s} {'twice':>9s} {'max w/D':>8s}")
        M = {}
        for v in VARIANTS:
            for m in METHODS:
                share, cells, widths, said, n, over, twice, ratio, held = [], [], [], 0, 0, 0, 0, 0., 0
                for s in SKILLS:
                    G = [r for r in rows[s] if r['variant'] == v and r['method'] == m]
                    h = sum(r['truth'] is not None and holds(r['truth'], r['k'], r['n']) for r in G); share.append(h / len(G)); cells.append(f'{h:3d} of {len(G):3d}'); held += h
                    S = [r for r in G if r['truth'] is not None]; said += len(S); n += len(G)
                    widths += [np.subtract(*tv.interval(r['truth'])[::-1]) for r in S]
                    over += sum(r['check']['over'] for r in S); twice += sum(r['check']['twice'] for r in S)
                    ratio = max([ratio] + [r['check']['claimed'] / r['check']['distinct'] for r in S if r['check']['distinct']])
                M[(v, m)] = (np.mean(share), np.mean(widths), over, held)        # held: a count, so that ties are exact (the skills have 200 each)
                print(f"   {v:7s} {m:18s} " + ' '.join(f'{c:>13s}' for c in cells) + f" {np.mean(share):6.3f} {min(share):6.3f} {np.mean(widths):6.3f} {said:4d}/{n:4d} {over:4d}/{said:4d} {twice:4d}/{said:4d} {ratio:8.3f}")
        verdict[mode] = M
    B = verdict['byconv']; P = verdict['plain']
    print('\n== pass line (section 1): library, by conversation, held >= 0.85 on average over the skills in each variant, and no')
    print('   library forecast in either variant or counting claiming more evidence than there were distinct cases')
    viol = sum(B[(v, 'library')][2] + P[(v, 'library')][2] for v in VARIANTS)
    for v in VARIANTS: print(f'   {v:6s} held {B[(v, "library")][0]:.3f}: ' + ('meets 0.85' if B[(v, 'library')][0] >= .85 else 'BELOW 0.85'))
    print(f'   violations by the library, both variants and countings: {viol}')
    ok = all(B[(v, 'library')][0] >= .85 for v in VARIANTS) and viol == 0
    print('   EXPERIMENT 6 ' + ('PASSES' if ok else 'FAILS') + ' the pass line')
    print('\n== against the library (section 1): a rival that holds at least as often and is narrower, by conversation, in a variant')
    for v in VARIANTS:
        for m in METHODS[1:]:
            dom = B[(v, m)][3] >= B[(v, 'library')][3] and B[(v, m)][1] < B[(v, 'library')][1]
            print(f'   {v:6s} {m:18s} held {B[(v, m)][3]} vs {B[(v, "library")][3]} of 800 ({B[(v, m)][0]:.3f} vs {B[(v, "library")][0]:.3f}), width {B[(v, m)][1]:.3f} vs {B[(v, "library")][1]:.3f}: ' + ('DOMINATES the library' if dom else 'does not dominate'))
    rates(folder)


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'results/wp7')
