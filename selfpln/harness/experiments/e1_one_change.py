#!/usr/bin/env python3
"""Experiment 1.  One change, one skill: what does the agent still know about itself?

    python3 experiments/e1_one_change.py runs PETTA_ROOT LIBRARY [draws per change, default 40] [ledger file]
                                         [--skill in-view|no-outdated|on-subject|some-needed] [--seed N] [--wmtm WMTM]

The skill is "a note that the question needs is in view".  v0 is the agent on the default flags, the other version the one
that has been running for 40 turns or more with one flag changed.  The evidence comes from 12 conversations drawn at random:
200 old cases of v0, 200 cases on which both were run side by side, and 20 cases that somebody judged.  The library answers,
the forecast goes into the ledger, and only then is it compared with the other 12 conversations.

WP2: --skill takes another skill of selfpln_wmtm/skills.py (default in-view, as in the pilot; the other skills have one case
per turn), --seed another seed for the draws (default 20261217, as in the pilot).  on-subject needs --wmtm, to get the topic
of every note from the generator; no-outdated needs conversations collected with --probes.  Changes are those of CHANGES
(and PROBE_CHANGES) that the conversations have.
"""
import argparse, os, sys
import numpy as np
from collect import START, TURNS, load
from selfpln_wmtm import truth as tv
from selfpln_wmtm import agent as ag
from selfpln_wmtm.agent import CHANGES, PROBE_CHANGES
from selfpln_wmtm.skills import SKILLS
from selfpln_wmtm.ledger import Ledger, show
from selfpln_wmtm.library import Library, being, holds, link, on_changed

S = 'in-view'


def cases(RR, skill, repo=None):
    """The cases from turn 70 on, the conversation of each, whether the skill held for v0 and for each changed version."""
    K = SKILLS[skill]; W = [w for w in {**CHANGES, **PROBE_CHANGES} if w in RR[0]['running']]
    if skill == 'on-subject':
        for r in RR: r['topic_of'] = ag.conversation(repo, r['seed'])['topic_of']
    C = [(r, c) for r in RR for c in K.cases(r, range(START + 40, TURNS))]
    conv = np.array([r['seed'] for r, _ in C])
    old = np.array([K.holds(r, r['base'][c[0]], c) for r, c in C]); new = {w: np.array([K.holds(r, r['running'][w][c[0]], c) for r, c in C]) for w in W}
    return W, conv, old, new


def main(runs, petta, library, draws=40, ledger='results/e1_ledger.jsonl', skill='in-view', seed=20261217, repo=None):
    RR = load(runs); S = skill; W, conv, old, new = cases(RR, skill, repo)
    seeds = sorted(set(conv)); half = len(seeds) // 2
    rng, todo = np.random.default_rng(seed), []
    for w in W:
        for d in range(draws):
            mix = rng.permutation(seeds); inside = np.isin(conv, mix[:half]); E, out = np.flatnonzero(inside), ~inside
            a, b, j = rng.choice(E, 200), rng.choice(E, 200), rng.choice(E, 20); ch = b[new[w][b] != old[b]][:20]; v, N = w, len(todo)
            record, side = holds('v0', S, old[a].sum(), 200, f'old-{N}'), link(v, 'v0', S, (new[w][b] == old[b]).sum(), 200, f'side-{N}')
            changed = [on_changed(v, 'v0', S, new[w][ch].sum(), len(ch), f'changed-new-{N}'), on_changed('v0', v, S, old[ch].sum(), len(ch), f'changed-old-{N}')] if len(ch) else []
            tests = holds(v, S, new[w][j].sum(), 20, f'tests-{N}')
            todo.append((w, int(new[w][out].sum()), int(out.sum()), {
                'old record kept': ([record], being('v0', S), 0), 'new record': ([tests], being(v, S), 20), 'Crossing': ([record, side], being(v, S), 0),
                'Retest': ([record, side] + changed, being(v, S), len(ch)), 'Retest and new record': ([record, side, tests] + changed, being(v, S), 20 + len(ch))},
                tv.cases(tv.count((new[w][b] == old[b]).sum(), 200), tv.count(old[a].sum(), 200), tv.count(new[w][ch].sum(), len(ch))), len(ch)))
    questions = [(kb, q) for *_, M, _, _ in todo for kb, q, _ in M.values()]; print(len(questions), 'questions to the library', flush=True)
    answers = iter(Library(petta, library).ask(questions))
    if os.path.exists(ledger): sys.exit(f'{ledger} exists; forecasts are never overwritten, so give another name')
    L, due = Ledger(ledger), []
    for w, k, n, M, first, judged in todo:
        for m, (_, q, j) in M.items():
            x = next(answers); due.append((L.commit('e1', m, w, q, x and x.truth, x.evidence if x else (), j, change=w), k, n))
        due.append((L.commit('e1', 'Retest of library 1.0', w, being(w, S), first, (), judged, change=w, note='computed in Python'), k, n))
    for i, k, n in due: L.settle(i, k, n, 'the other 12 conversations')
    show(Ledger(ledger).settled(), within='change')
    what = 'had the note in view' if skill == 'in-view' else f'had {skill}'
    print(f'\n   the old version {what} in %.2f of all cases, and in %.2f to %.2f of those on which a change made a difference' % (
        old.mean(), min(old[new[w] != old].mean() for w in W), max(old[new[w] != old].mean() for w in W)))


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    p = argparse.ArgumentParser(); p.add_argument('runs'); p.add_argument('petta'); p.add_argument('library')
    p.add_argument('draws', type=int, nargs='?', default=40); p.add_argument('ledger', nargs='?', default='results/e1_ledger.jsonl')
    p.add_argument('--skill', default='in-view', choices=sorted(SKILLS)); p.add_argument('--seed', type=int, default=20261217); p.add_argument('--wmtm')
    o = p.parse_args(); main(o.runs, o.petta, o.library, o.draws, o.ledger, o.skill, o.seed, o.wmtm and os.path.abspath(o.wmtm))
