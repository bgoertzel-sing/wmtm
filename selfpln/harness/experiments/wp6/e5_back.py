#!/usr/bin/env python3
"""Experiment 5, part 3 (WP6).  Am I back?

    python3 experiments/wp6/e5_back.py runs runs_probes WMTM PETTA_ROOT LIBRARY OUT_FOLDER

A flag is switched on and later off again, and the agent says, for each of its skills and for what it would show, how far
it now does what it would have done had it been left alone (its old self: the agent that was never changed, 'base').
The schedules are those of the collected runs (collect.py): every change of CHANGES on for 30 turns (turns 30-59) and off
from turn 60 ('back'), and usefulness-signal-on for 5 turns (30-34) and off from turn 35 ('five').  Time since the rollback
s = 1 on the first turn on the default flags again.

The beliefs are links (Implication (Being back-W-dD-sB) (As old M)): on what share of cases the agent W that was changed
for D turns does, in the time bin B after the rollback, what its old self does, for M one of

    shows        the same notes are shown (as a set; document A.9: the choice, not the order)
    in-view      a needed note is in view, or not, as with the old self (one case per turn and needed note)
    some-needed  a needed note is in the block, or not, as with the old self (turns whose subject needs notes)
    on-subject   half of the block is on the subject, or not, as with the old self
    no-outdated  no corrected note is shown, or one is, as with the old self (conversations with probe pairs, runs_probes)

They are learned on the learning half (runs seeds 1-12, runs_probes 101-112), counted by conversation (A.8, primary) and
plainly, asked of the library, written to the ledger, and only then settled on the test half (13-24, 113-124).  Rival: a
rollback restores everything, (stv 1 1) for every link.  'unchanged' (a copy set back without ever being changed) is a
control and is not counted in the pass line.

Output in OUT_FOLDER: part3.txt, part3_curve.csv (agreement by turn since the rollback), part3_ledger.jsonl.
"""
import csv, os, sys
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..')]
from collect import TURNS, load
from selfpln_wmtm import agent as ag
from selfpln_wmtm import truth as tv
from selfpln_wmtm.agent import CHANGES, PROBE_CHANGES
from selfpln_wmtm.counting import counted, outcome
from selfpln_wmtm.ledger import Ledger, holds, table
from selfpln_wmtm.library import Library, being, link
from selfpln_wmtm.skills import SKILLS

LEARN = {'runs': tuple(range(1, 13)), 'runs_probes': tuple(range(101, 113))}
TEST = {'runs': tuple(range(13, 25)), 'runs_probes': tuple(range(113, 125))}
SCHEDULES = (('back', 30, 60), ('five', 5, 35))           # key in the runs, turns on, first turn off
BINS = ((1, 5), (6, 10), (11, 20), (21, 40), (41, 60), (61, 85))
MEASURES = {'runs': ('shows', 'in-view', 'some-needed', 'on-subject'), 'runs_probes': ('no-outdated',)}
PASS = 0.85
METHODS = ('link, by conversation', 'link, plain', 'rollback restores everything')


def agreement(r, measure, old, new, turns):
    """(turn, agrees) for every case of a measure on these turns: does the changed-and-back agent do what the old self does?"""
    if measure == 'shows': return [(i, set(old[i]) == set(new[i])) for i in turns]
    K = SKILLS[measure]; return [(c[0], K.holds(r, old[c[0]], c) == K.holds(r, new[c[0]], c)) for c in K.cases(r, turns)]


def cases(RR, folder, repo):
    """{(schedule, change, measure, bin): [(conversation, agrees), ...]} and the per-turn curve."""
    out, curve = defaultdict(list), defaultdict(list)
    for r in RR:
        conv = ag.conversation(repo, r['seed'], probes=folder == 'runs_probes'); r['topic_of'] = conv['topic_of']
        assert [t['topic'] for t in conv['turns']] == r['topics'], r['seed']       # structural: the runs' conversation
        for key, on, off in SCHEDULES:
            W = list(r[key]) if key == 'back' else ['usefulness-signal-on']
            for w in W:
                new = r[key][w] if key == 'back' else r['five']
                for m in MEASURES[folder]:
                    for i, a in agreement(r, m, r['base'], new, range(off, TURNS)):
                        s = i - off + 1; b = next(b for b in BINS if b[0] <= s <= b[1])
                        out[key, w, m, b].append((r['seed'], a)); curve[key, w == 'unchanged', m, s].append(a)
    return out, curve


def name(key, w, b): return f'back-{w}-d{dict((k, d) for k, d, _ in SCHEDULES)[key]}-s{b[0]}'


def main(runs, probes, repo, petta, library, out):
    os.makedirs(out, exist_ok=True); path = os.path.join(out, 'part3_ledger.jsonl')
    if os.path.exists(path): sys.exit(f'{path} exists; forecasts are never overwritten')
    data, curves = {}, {}
    for folder, where in (('runs', runs), ('runs_probes', probes)):
        assert not set(LEARN[folder]) & set(TEST[folder])                          # the halves share no conversation
        RR = load(where); assert sorted(r['seed'] for r in RR) == sorted(LEARN[folder] + TEST[folder])
        data[folder], curves[folder] = cases(RR, folder, repo)
    todo, questions = [], []
    for folder in data:
        for (key, w, m, b), C in sorted(data[folder].items()):
            g = np.array([s for s, _ in C]); v = np.array([a for _, a in C]); lrn = np.isin(g, LEARN[folder]); tst = np.isin(g, TEST[folder])
            assert lrn.sum() + tst.sum() == len(C)
            for by in (True, False):
                k, n = counted(v[lrn], g[lrn], by); N = len(todo) + 1
                kb = [link(name(key, w, b), 'old', m, k, n, f'learn-{N}')] if n > 0 else []
                todo.append(dict(folder=folder, key=key, w=w, m=m, b=b, by=by, test=outcome(v[tst], g[tst], by), cases=[int(v[tst].sum()), int(tst.sum())], kb=kb))
                if kb: questions.append((kb, being(name(key, w, b), f'(As old {m})')))
    # canary through the production path: a link of 3 of 4 must come back as (Counted 3 4)
    can, = Library(petta, library).ask([([link('back-canary-d1-s1', 'old', 'shows', 3, 4, 'canary-1')], being('back-canary-d1-s1', '(As old shows)'))])
    assert can and abs(can.truth[0] - .75) < 1e-6 and abs(can.truth[1] - .8) < 1e-6, can
    print(len(questions), 'questions to the library', flush=True)
    answers = iter(Library(petta, library).ask(questions)); book, due = Ledger(path), []
    for x in todo:
        a = next(answers) if x['kb'] else None; q = being(name(x['key'], x['w'], x['b']), f'(As old {x["m"]})')
        if a is not None:                                                          # structural: the library returns the link it was given
            assert abs(a.truth[0] - tv.count(*counted_of(x))[0]) < 1e-6 and a.evidence == [x['kb'][0].split('(')[-1].strip(') ')], (a, x['kb'])
        meta = dict(change=x['w'], measure=x['m'], schedule=x['key'], since=f'{x["b"][0]}-{x["b"][1]}', control=x['w'] == 'unchanged', folder=x['folder'])
        due.append((book.commit('e5-part3', METHODS[0] if x['by'] else METHODS[1], name(x['key'], x['w'], x['b']), q, a and a.truth, a.evidence if a else (), 0, **meta), x))
        if x['by']: due.append((book.commit('e5-part3', METHODS[2], name(x['key'], x['w'], x['b']), q, (1.0, 1.0), (), 0, **meta), x))
    for i, x in due:                                                               # only now: the test half
        if book.forecasts[i]['method'] == METHODS[2]: book.settle(i, *x['cases'], 'the test half, every case (a rollback that restores everything leaves none)', cases=x['cases'])
        else: book.settle(i, *x['test'], 'the test half' + (', counted by conversation (A.8)' if x['by'] else ''), cases=x['cases'])
    report(Ledger(path).settled(), curves, out)


def counted_of(x):
    import re
    k, n = re.search(r'\(Counted ([0-9.eE+-]+) ([0-9.eE+-]+)\)', x['kb'][0]).groups(); return float(k), float(n)


def report(rows, curves, out):
    lines = []; say = lambda *a: lines.append(' '.join(str(z) for z in a))
    main_rows = [r for r in rows if not r['control']]; ctrl = [r for r in rows if r['control']]
    say(f'Experiment 5, part 3: {len(main_rows)} forecasts on changes and {len(ctrl)} on the control (unchanged), over three methods.')
    say('How often the 90% intervals for agreement with the old self hold on the test half (pass line 0.85, by conversation):')
    for nm, R in (('changes', main_rows), ('control (unchanged, set back without a change)', ctrl)):
        say(f'  {nm}'); lines.extend(show(R, 'measure'))
    for meth in METHODS:
        R = [r for r in main_rows if r['method'] == meth and r['truth'] is not None]; h = sum(holds(r['truth'], r['k'], r['n']) for r in R)
        say(f'  {meth:32s} {h} of {len(R)} intervals hold = {h / len(R):.3f}' + (f'   -> {"pass" if h / len(R) >= PASS else "fail"} (line {PASS})' if meth != METHODS[2] else ''))
    say('')
    say('By time since the rollback (changes only): mean test-half agreement (plain cases), mean forecast, and how often intervals hold')
    say(f'   {"measure":12s} {"since":>6s} {"sched":>5s} {"forecasts":>9s} {"agree":>6s} {"forecast":>8s} {"byconv":>7s} {"plain":>7s} {"rollback":>8s}')
    G = defaultdict(lambda: defaultdict(list))
    for r in main_rows: G[r['measure'], r['since'], r['schedule']][r['method']].append(r)
    for (m, s, sch), d in sorted(G.items(), key=lambda z: (z[0][0], int(z[0][1].split('-')[0]), z[0][2])):
        c = d[METHODS[0]]; ag_ = np.mean([r['outcome_cases'][0] / r['outcome_cases'][1] for r in c])
        fc = np.mean([tv.mean(r['truth']) for r in c if r['truth']]); hv = lambda meth: np.mean([holds(r['truth'], r['k'], r['n']) for r in d[meth] if r['truth']])
        say(f'   {m:12s} {s:>6s} {sch:>5s} {len(c):9d} {ag_:6.3f} {fc:8.3f} {hv(METHODS[0]):7.2f} {hv(METHODS[1]):7.2f} {hv(METHODS[2]):8.2f}')
    say('')
    say('By change (changes only, both schedules): how often the by-conversation intervals hold')
    C = defaultdict(list)
    for r in main_rows:
        if r['method'] == METHODS[0] and r['truth']: C[r['change'] + ('' if r['schedule'] == 'back' else ' (5 turns)')].append(holds(r['truth'], r['k'], r['n']))
    for w, h in sorted(C.items()): say(f'   {w:34s} {sum(h):3d} of {len(h):3d} = {np.mean(h):.2f}')
    text = '\n'.join(lines); print(text)
    with open(os.path.join(out, 'part3.txt'), 'w') as f: f.write(text + '\n')
    with open(os.path.join(out, 'part3_curve.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['folder', 'schedule', 'control', 'measure', 'since', 'cases', 'agree', 'rate'])
        for folder, cv in curves.items():
            for (key, control, m, s), a in sorted(cv.items()): w.writerow([folder, key, int(control), m, s, len(a), int(sum(a)), f'{np.mean(a):.4f}'])


def show(R, within):
    """ledger.table: per method, how often intervals hold (mean over groups, here the measures), the worst group, width."""
    return [f"   {t['method']:32s} asked {t['forecasts']:4d}  said {t['answered']:4d}  holds {t['holds']:.2f}  worst {t['worst']:.2f} ({t['worst_group']})"
            f"  width {t['width']:.3f}  error {t['error']:.3f}" for t in table(R, within=within)]

if __name__ == '__main__':
    if len(sys.argv) < 7: sys.exit(__doc__)
    main(*[os.path.abspath(x) for x in sys.argv[1:7]])
