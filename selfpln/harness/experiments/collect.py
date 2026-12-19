#!/usr/bin/env python3
"""Experiment 0.  Let agents run, change them, copy them, and write down what they show the LLM.

    python3 experiments/collect.py /path/to/wmtm-main --conversations 24 --jobs 2 --out runs

About a minute per conversation and core.  Conversations already in the output folder are not run again.  The agent runs
30 turns on the default flags.  Then
  at_once   at every third turn a copy of it gets a changed flag for that one turn
  running   a copy gets the changed flag at turn 30 and keeps it
  back      that copy is set back to the default flags at turn 60
  five      a copy has usefulness_signal on for turns 30-34 only
  nudge     a copy gets one extra message before turn 30, and no flag is touched
  asked     at every third turn a copy is asked about each of the topics
For comparison a copy that is not changed goes through the first three as well ("unchanged").

WP2: --probes adds one probe pair per topic to each journal (agent.add_probes) and the change statement-corrections-on;
--first sets the seed of the first conversation (default 1).
"""
import argparse, glob, gzip, json, multiprocessing, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import agent as ag

START, BACK, TURNS, STEP = 30, 60, 120, 3
NUDGE = 'thanks, that is all clear'


WP3_FLAGS = ('context-rank-off', 'spread-fallback-50', 'spread-seeds-all')   # fixed in results/wp3/PREREG.md from e0_pilot.txt
WP3_LAGS = (3, 15, 30, 60)


def run(repo, seed, probes=False, wp3=False):
    conv = ag.conversation(repo, seed, probes); W = {**ag.CHANGES, **(ag.PROBE_CHANGES if probes else {}), 'unchanged': {}}
    R = dict(seed=seed, needed=conv['needed'], topics=[t['topic'] for t in conv['turns']], base=[], store=[],
             at_once={w: {} for w in W}, running={}, back={}, five={}, nudge={}, asked={})
    if probes: R['probes'] = conv['probes']
    if wp3: R['sti'], R['asked_running'] = {}, {w: {} for w in WP3_FLAGS}
    a = ag.Agent(conv)
    for i in range(TURNS):
        if i == START: origin = a.copy()
        if i >= START and (i - START) % STEP == 0:
            for w, flags in W.items(): R['at_once'][w][i] = a.ask_copy(i, flags=flags)
            R['asked'][i] = {k: a.ask_copy(i, q) for k, q in conv['ask'].items()}
            if wp3: R['sti'][i] = sti(a, conv['needed'])
        R['base'].append(a.turn(i)); R['store'].append(a.store())
    a.close()
    for w, flags in W.items():
        ask = wp3 and w in WP3_FLAGS; at = {START + lag for lag in WP3_LAGS} if ask else set()
        c = origin.copy(flags); R['running'][w] = {}
        for i in range(START, BACK):
            if i in at: R['asked_running'][w][i] = {k: c.ask_copy(i, q) for k, q in conv['ask'].items()}
            R['running'][w][i] = c.turn(i)
        b = c.copy({})
        for i in range(BACK, TURNS):
            if i in at: R['asked_running'][w][i] = {k: c.ask_copy(i, q) for k, q in conv['ask'].items()}
            R['running'][w][i] = c.turn(i)
        R['back'][w] = {i: b.turn(i) for i in range(BACK, TURNS)}
        c.close(); b.close()
    c = origin.copy(ag.CHANGES['usefulness-signal-on'])
    for i in range(START, TURNS):
        if i == START + 5: c.set_flags({})
        R['five'][i] = c.turn(i)
    c.close(); c = origin.copy(); c.turn(START, NUDGE, -30.0); R['nudge'] = {i: c.turn(i) for i in range(START, TURNS)}
    c.close(); origin.close()
    return R


def sti(agent, needed):
    """WP3: short-term importance of every needed note in the store now (before this turn), 0 if not in the store."""
    st = agent.mem.orchestrator.store; g = lambda n: (lambda it: float(it.attention.sti) if it is not None else 0.)(st.get(n))
    return {k: [g(n) for n in v] for k, v in needed.items()}


def job(x):
    repo, seed, out, probes, wp3 = x
    if 'wmtm.api' not in sys.modules: ag.setup(repo)
    R = run(repo, seed, probes, wp3)
    with gzip.open(f'{out}/conversation_{seed:03d}.json.gz', 'wt') as f: json.dump(R, f)
    return seed


def load(folder):
    """All conversations in a folder, in order of their seeds."""
    num = lambda d: {int(k): v for k, v in d.items()}; RR = []
    for path in sorted(glob.glob(folder + '/conversation_*.json.gz')):
        with gzip.open(path, 'rt') as f: R = json.load(f)
        R['needed'] = num(R['needed'])
        for k in ('at_once', 'running', 'back'): R[k] = {w: num(v) for w, v in R[k].items()}
        for k in ('five', 'nudge'): R[k] = num(R[k])
        R['asked'] = {i: num(v) for i, v in num(R['asked']).items()}
        if 'sti' in R: R['sti'] = {i: num(v) for i, v in num(R['sti']).items()}; R['asked_running'] = {w: {i: num(v) for i, v in num(d).items()} for w, d in R['asked_running'].items()}
        RR.append(R)
    if not RR: sys.exit(f'no conversations in {folder}: run collect.py first')
    return RR


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('repo'); p.add_argument('--conversations', type=int, default=24); p.add_argument('--jobs', type=int, default=2); p.add_argument('--out', default='runs')
    p.add_argument('--first', type=int, default=1); p.add_argument('--probes', action='store_true')
    p.add_argument('--wp3', action='store_true', help='WP3: also record STI of needed notes and asked copies of 3 running copies')
    o = p.parse_args(); repo, out = os.path.abspath(o.repo), os.path.abspath(o.out); os.makedirs(out, exist_ok=True)
    todo = [(repo, s, out, o.probes, o.wp3) for s in range(o.first, o.first + o.conversations) if not os.path.exists(f'{out}/conversation_{s:03d}.json.gz')]
    with multiprocessing.get_context('spawn').Pool(o.jobs) as pool:
        for s in pool.imap_unordered(job, todo): print('conversation', s, 'done', flush=True)
