#!/usr/bin/env python3
"""Draw the report's figures from the committed data (needs matplotlib, numpy, scipy).

    python3 selfpln/report/figures.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import check as c

OUT = os.path.join(c.HERE, 'figures'); BLUE, GREY, RED, LINE = '#2b6ca3', '#9aa5b1', '#c0504d', '#333333'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'svg.hashsalt': 'selfpln', 'figure.dpi': 150})


def save(f, name): f.tight_layout(); f.savefig(os.path.join(OUT, name + '.png'), metadata={'Software': None}); plt.close(f); print(name)


def skills():
    f, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharey=True); x = np.arange(4)
    D = {k: [c.wp2_line(c.wp2_table(f'wp2/round2/e1_{s}_{k}_ledger.jsonl.gz')) for s in c.SKILLS] for k in ('plain', 'byconv')}
    for ax, i, line, title in ((axes[0], 1, .85, 'Mean over 14 changes'), (axes[1], 2, .80, 'Worst change')):
        for j, (k, col, lab) in enumerate((('plain', GREY, 'counted by case'), ('byconv', BLUE, 'counted by conversation'))):
            ax.bar(x + (j - .5) * .38, [d[i] / (100 if i == 2 else 1) for d in D[k]], .36, color=col, label=lab)
        ax.axhline(line, color=LINE, ls='--', lw=1); ax.text(3.45, line + .01, f'line {line:.2f}', ha='right', fontsize=8); ax.set_xticks(x, c.SKILLS); ax.set_title(title, fontsize=10); ax.set_ylim(.4, 1.12)
    axes[0].set_ylabel('share of 90% intervals that held'); axes[0].legend(fontsize=7, loc='upper left', ncol=2); save(f, 'fig1_skills')


def remembering():
    d = json.load(open(os.path.join(c.RES, 'wp3/e2_synthetic.json'))); f, (a, b) = plt.subplots(1, 2, figsize=(8, 3.2)); H = d['holds']; K = list(H); x = np.arange(len(K))
    a.bar(x - .19, [H[k]['every_case'] for k in K], .36, color=GREY, label='counted by case'); a.bar(x + .19, [H[k]['by_conversation'] for k in K], .36, color=BLUE, label='counted by conversation')
    a.axhline(.85, color=LINE, ls='--', lw=1); a.set_xticks(x, [k.replace('-', '\n') for k in K]); a.set_xlabel('turns ahead; note comes up now?'); a.set_ylabel('share of 90% intervals that held'); a.set_ylim(0, 1.2); a.legend(fontsize=7, loc='upper left', ncol=2)
    M = d['single_note_60']['margins']; R = ['base rate', 'in store now', '3-turn chain', '(a) STI logistic']; y = np.arange(len(R))
    m = np.array([M[r]['by_conversation'] for r in R]); ci = np.array([M[r]['by_conversation_ci'] for r in R])
    b.errorbar(m, y, xerr=[m - ci[:, 0], ci[:, 1] - m], fmt='o', color=BLUE, capsize=3); b.axvline(0, color=LINE, lw=1); b.set_yticks(y, ['base rate', 'in store now', '3-turn chain', 'activation logistic']); b.set_ylim(-.5, 3.5); b.set_xlabel('gain in log score over the rival (nats, 95%)'); save(f, 'fig2_remembering')


def season():
    P = [r for r in c.lines('wp5/out/rows_by_conversation.jsonl')]; f, (a, b) = plt.subplots(1, 2, figsize=(8, 3.2))
    for m, col in (('policy', BLUE), ('new record 50', GREY)): a.plot([4 * i + 2.5 for i in range(10)], [np.mean([r['covered'] for r in P if r['method'] == m and 4 * i < r['v'] <= 4 * i + 4]) for i in range(10)], 'o-', ms=3, color=col, label='library policy' if m == 'policy' else m)
    a.axhline(.85, color=LINE, ls='--', lw=1); a.set_ylim(.5, 1.02); a.set_xlabel('change number (groups of four)'); a.set_ylabel('share of 90% intervals that held'); a.legend(fontsize=8, loc='lower left')
    N = ['new record 25', 'new record 50', 'always keep', 'one record', 'plain majority', 'policy', 'full replay']
    b.barh(N, [np.mean([r['keep'] == r['good'] for r in P if r['method'] == m]) for m in N], color=[BLUE if m == 'policy' else GREY for m in N]); b.set_xlim(.5, 1); b.set_xlabel('share of right decisions'); save(f, 'fig3_season')


def who():
    f, axes = plt.subplots(1, 2, figsize=(8, 3.4), sharey=True); e = np.linspace(0, 1, 11)
    for ax, p, ms, t in ((axes[0], 'wp6/part2_ledger.jsonl.gz', (('Rule 10, by conversation', BLUE), ('full likelihood', RED)), 'Round 1'), (axes[1], 'wp6/round2/part2_round2_ledger.jsonl.gz', (('Rule 10, discounted', BLUE), ('Rule 10, round 1 mode', GREY), ('full likelihood', RED)), 'Round 2, new conversations')):
        F = c.settled(p)
        for m, col in ms:
            q = np.array([r['truth'][0] for r in F if r['method'] == m]); k = np.array([r['k'] for r in F if r['method'] == m]); b = np.minimum((q * 10).astype(int), 9)
            at = lambda x, i: x[b == i].mean() if (b == i).sum() >= 10 else np.nan      # a dropped bin breaks the line: nothing is drawn across it
            ax.plot([at(q, i) for i in range(10)], [at(k, i) for i in range(10)], 'o-', ms=3, color=col, label=m)
        ax.plot([0, 1], [0, 1], color=LINE, ls=':', lw=1); ax.axvspan(.7, .9, color='#eeeeee', zorder=0); ax.set_title(t, fontsize=10); ax.set_xlabel('credence given to a setting'); ax.legend(fontsize=7, loc='upper left')
    axes[0].set_ylabel('how often it was the true one'); save(f, 'fig4_which_version')


def merge():
    f, (ax, bx) = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True); x = np.arange(4)
    for j, (v, col) in enumerate((('keep', BLUE), ('empty', GREY))):
        h = [np.mean([c.held(c.T(r), r['k'], r['n']) for r in c.settled(f'wp7/e6_{s}_byconv_ledger.jsonl') if r['variant'] == v and r['method'] == 'library']) for s in c.SKILLS]
        ax.bar(x + (j - .5) * .38, h, .36, color=col, label="merged agent keeps one copy's store" if v == 'keep' else 'merged agent starts with an empty store')
    R = {s: c.settled(f'wp7r2/{s}_byconv_ledger.jsonl.gz') for s in c.SKILLS}
    for j, (v, m, col) in enumerate((('keep', 'library', BLUE), ('empty', 'library', GREY), ('keep', 'retested alone', RED), ('empty', 'retested alone', '#e0a8a6'))):
        X = [[r for r in R[s] if (r['variant'], r['method'], r['retested']) == (v, m, 10)] for s in c.SKILLS]; w = np.mean([np.mean([c.width(c.T(r)) for r in Y]) for Y in X])
        bx.bar(x + (j - 1.5) * .2, [np.mean([c.held(c.T(r), r['k'], r['n']) for r in Y]) for Y in X], .19, color=col, label=f"{'library' if m == 'library' else '10 cases alone'}, {'store kept' if v == 'keep' else 'empty store'}: width {w:.2f}")
    for a, t in ((ax, 'Round 1: no test after the merge'), (bx, 'Round 2: 10 cases tested first')): a.axhline(.85, color=LINE, ls='--', lw=1); a.set_xticks(x, c.SKILLS, fontsize=8); a.set_title(t, fontsize=10); a.set_ylim(0, 1.3); a.set_yticks(np.arange(6) / 5)
    ax.set_ylabel('share of 90% intervals\nthat held'); ax.legend(fontsize=7, loc='upper left'); bx.legend(fontsize=6, loc='upper left', ncol=2, columnspacing=1, handlelength=1.5); save(f, 'fig5_merge')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for g in (skills, remembering, season, who, merge): g()
