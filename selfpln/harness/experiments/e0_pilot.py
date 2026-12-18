#!/usr/bin/env python3
"""Experiment 0, continued.  What a change does to the agent, at once, later, and after it has been taken back.

    python3 experiments/e0_pilot.py runs
"""
import sys
import numpy as np
from collect import BACK, START, STEP, TURNS, load
from selfpln_wmtm.agent import CHANGES

RR = load(sys.argv[1]); late = range(START + 40, TURNS)
differ = lambda x, y: set(x) != set(y)
need = lambda r, i: r['needed'].get(r['topics'][i], [])
flips = lambda x, y, r, i: [(n in x) != (n in y) for n in need(r, i)]

print(f'{len(RR)} conversations, {np.mean([len(x) for r in RR for x in r["base"][START:]]):.1f} notes shown per turn')
same = [r[p]['unchanged'][i] == r['base'][i] for r in RR for p in ('at_once', 'running', 'back') for i in r[p]['unchanged']]
print(f'Copies that were not changed: {len(same)} turns, {len(same) - sum(same)} of them different\n')
print('Share of turns on which the changed agent shows other notes than the unchanged one, and (in brackets) share of needed')
print(f'notes that are in view for one and not for the other.  back: from 20 turns after the change was taken back.')
Z = []
for w in CHANGES:
    row = []
    for part, turns in (('at_once', range(START, TURNS, STEP)), ('running', late), ('back', range(BACK + 20, TURNS))):
        row += [np.mean([differ(r[part][w][i], r['base'][i]) for r in RR for i in turns]), np.mean([v for r in RR for i in turns for v in flips(r[part][w][i], r['base'][i], r, i)])]
    first = np.median([next((i - START for i in range(START, TURNS) if differ(r['running'][w][i], r['base'][i])), TURNS) for r in RR])
    Z.append(row); print('   %-22s at once %.2f (%.3f)   40 turns on %.2f (%.3f)   back %.2f (%.3f)   first seen after %g turns' % (w, *row, first))
print('   %-22s at once %.2f (%.3f)   40 turns on %.2f (%.3f)   back %.2f (%.3f)' % ('mean', *np.mean(Z, 0)))
f = lambda part, turns: np.mean([differ(r[part][i], r['base'][i]) for r in RR for i in turns])
print('   usefulness-signal-on for turns 30-34 only: %.2f while on, %.2f from turn 60' % (f('five', range(START, START + 5)), f('five', range(60, TURNS))))
print('   one extra message, no flag changed: %.2f from 40 turns on' % f('nudge', late))
