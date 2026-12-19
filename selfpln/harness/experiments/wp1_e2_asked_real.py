#!/usr/bin/env python3
"""WP1 rework 1 (Amendment 2).  Asked phase of Experiment 0 on rule-A pairs only, for Experiment 2 (6.2).

    python3 experiments/wp1_e2_asked_real.py REPO FREEZE_DIR STRETCH START_DIR OUT_DIR

Same as wp1_collect_real.py (same start, same 120 frozen messages on default flags, same asked turns 30,33,..,117), but
the asked pairs are ALL unique rule-A (turn, note) pairs of the stretch (empty-reply turns excluded), in pid order, and
the 14 running changes are not run (E2 does not use them).  Output has the keys wp1_e2_real.py reads (asked, store_has,
pairs) -> OUT_DIR (in /srv/hive-evidence, never in git).  Note ids only.
"""
import gzip, json, os, shutil, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import agent as ag, real
from wp1_collect_real import labels, START, TURNS, STEP


def check(R):
    """Sanity gate 2 (process check only)."""
    asked_turns = list(range(START, TURNS, STEP))
    assert R['pairs'], 'no rule-A pair'
    assert len(R['base']) == TURNS and sum(len(x) for x in R['base']) > 0, 'base: 120 lists, some note shown'
    assert sorted(R['asked']) == asked_turns and sorted(R['store_has']) == asked_turns, 'asked turns'
    for i in asked_turns: assert len(R['asked'][i]) == len(R['pairs']) == len(R['store_has'][i]), i
    assert all(t not in R['empty_turns'] for t, _ in R['pairs']), 'empty-reply turns excluded'


def main(repo, freeze, name, start, out):
    real.setup(repo); c = real.conversation_real(os.path.join(freeze, name)); P, empty = labels(freeze, name)
    pairs = []
    for p in sorted(P, key=lambda p: p['pid']):
        if p['kind'] == 'A' and (p['turn'], p['note_id']) not in pairs: pairs.append((p['turn'], p['note_id']))
    t0 = time.perf_counter()
    a = real.RealAgent(c, None); a.close()
    folder = __import__('tempfile').mkdtemp(prefix='wmtmr_', dir=ag.RAM); shutil.copytree(os.path.join(start, name), folder, dirs_exist_ok=True)
    a = real.RealAgent(c, folder); a.base_flags = json.load(open(folder + '/_wmtm_flags.json')); a.set_flags({})
    R = dict(stretch=name, rule='A', empty_turns=empty, pairs=pairs, base=[], store_has={}, asked={})
    for i in range(TURNS):
        if i >= START and (i - START) % STEP == 0:
            R['asked'][i] = []
            for t, n in pairs:
                b = a.copy(); R['asked'][i].append(n in b.turn(i, c['turns'][t]['q'])); b.close()
            st = set(a.store()); R['store_has'][i] = [n in st for _, n in pairs]
        R['base'].append(a.turn(i))
        print(name, 'base', i, round(time.perf_counter() - t0), flush=True) if i % 10 == 0 else None
    a.close(); R['seconds'] = round(time.perf_counter() - t0)
    check(R)
    with gzip.open(os.path.join(out, name + '.json.gz'), 'wt') as f: json.dump(R, f)
    print(name, 'DONE', R['seconds'], 's', len(pairs), 'pairs', flush=True)


if __name__ == '__main__': main(*sys.argv[1:6])
