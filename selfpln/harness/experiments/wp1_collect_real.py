#!/usr/bin/env python3
"""WP1.  Experiment 0 on a frozen real stretch (the real counterpart of collect.run).

    python3 experiments/wp1_collect_real.py REPO FREEZE_DIR STRETCH START_DIR OUT_DIR

Starts from START_DIR/<stretch> (built by wp1_determinism_all.py), runs the 120 real messages on the default (frozen) flags,
and records per turn the notes shown (base) and the store.  At turn 30 a copy per change of agent.CHANGES gets the flag and
keeps it to turn 119 (running).  At every third turn from 30 a copy is asked with the message of each of up to 20 labelled
(turn, note) pairs of the stretch (asked).  Output holds note ids -> OUT_DIR (in /srv/hive-evidence, never in git).
"""
import gzip, json, os, shutil, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import agent as ag, real

START, TURNS, STEP, ASKED = 30, 120, 3, 20


def labels(freeze, name):
    P = [json.loads(l) for l in open(os.path.join(freeze, 'labels/population.jsonl'))]
    R = [json.loads(l) for l in open(os.path.join(freeze, name, 'replies.jsonl'))]
    empty = {r['i'] for r in R if not str(r.get('text', '')).strip()}
    P = [p for p in P if p['stretch'] == name and p['turn'] not in empty]
    return P, sorted(empty)


def check(R):
    """Sanity gate 2: refuse to write a unit that is not well-formed (process check, not outcome inspection)."""
    asked_turns = list(range(START, TURNS, STEP))
    assert len(R['base']) == TURNS and all(isinstance(x, list) for x in R['base']), 'base: 120 lists'
    assert sum(len(x) for x in R['base']) > 0, 'base: no note shown on any turn (copy did not recall)'
    assert set(R['running']) == set(ag.CHANGES), 'running: one entry per change'
    for w, v in R['running'].items(): assert sorted(v) == list(range(START, TURNS)), w
    assert sorted(R['asked']) == asked_turns and sorted(R['store_has']) == asked_turns, 'asked turns'
    for i in asked_turns: assert len(R['asked'][i]) == len(R['pairs']) == len(R['store_has'][i]), i
    assert all(l['turn'] not in R['empty_turns'] for l in R['labels']), 'empty-reply turns excluded'


def main(repo, freeze, name, start, out):
    real.setup(repo); c = real.conversation_real(os.path.join(freeze, name)); P, empty = labels(freeze, name)
    pairs = []
    for p in sorted(P, key=lambda p: p['pid']):
        if (p['turn'], p['note_id']) not in pairs: pairs.append((p['turn'], p['note_id']))
    pairs = pairs[:ASKED]; t0 = time.perf_counter()
    a = real.RealAgent(c, None); a.close()                         # only to set up CLOCK; replaced by the saved start
    folder = __import__('tempfile').mkdtemp(prefix='wmtmr_', dir=ag.RAM); shutil.copytree(os.path.join(start, name), folder, dirs_exist_ok=True)
    a = real.RealAgent(c, folder); a.base_flags = json.load(open(folder + '/_wmtm_flags.json')); a.set_flags({})   # parse_budget_dir -> this copy
    R = dict(stretch=name, empty_turns=empty, labels=[dict(turn=p['turn'], note=p['note_id'], kind=p['kind'], pid=p['pid']) for p in P],
             pairs=pairs, base=[], store_has={}, running={}, asked={})
    want = {n for _, n in pairs}
    for i in range(TURNS):
        if i == START: origin = a.copy()
        if i >= START and (i - START) % STEP == 0:
            R['asked'][i] = []
            for t, n in pairs:
                b = a.copy(); R['asked'][i].append(n in b.turn(i, c['turns'][t]['q'])); b.close()
            st = set(a.store()); R['store_has'][i] = [n in st for _, n in pairs]
        R['base'].append(a.turn(i))
        print(name, 'base', i, round(time.perf_counter() - t0), flush=True) if i % 10 == 0 else None
    a.close()
    for w, flags in ag.CHANGES.items():
        b = origin.copy(flags); R['running'][w] = {i: b.turn(i) for i in range(START, TURNS)}; b.close()
        print(name, 'change', w, round(time.perf_counter() - t0), flush=True)
    origin.close(); R['seconds'] = round(time.perf_counter() - t0)
    check(R)
    with gzip.open(os.path.join(out, name + '.json.gz'), 'wt') as f: json.dump(R, f)
    print(name, 'DONE', R['seconds'], 's', flush=True)


if __name__ == '__main__': main(*sys.argv[1:6])
