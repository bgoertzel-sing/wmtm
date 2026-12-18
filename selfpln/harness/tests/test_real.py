#!/usr/bin/env python3
"""Checks of selfpln_wmtm/real.py (WP1, acceptance 1).  Ids and hashes only are printed.

    python3 tests/test_real.py /path/to/wmtm-checkout FREEZE_DIR [STRETCH, default s-20261028]

1. conversation_real reads 120 turns and the frozen flags; OVERRIDES switch off reasoner, goalchainer, LLM env, channels.
2. A copy writes its parse_budget_dir into its own folder, never into the parent's.
3. Two unchanged copies run on the same 3 messages are identical (notes shown and state hash) on every turn.
4. The live agent is not touched: the copy lives under /dev/shm and the frozen stretch files are unchanged (sha256).
"""
import hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments'))
from selfpln_wmtm import real
from wp1_determinism_all import state_hash


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main(repo, freeze, name='s-20261028'):
    s = os.path.join(freeze, name); frozen = [s + '/state/_wmtm_state.json', s + '/journal/journal.metta', s + '/messages.jsonl']
    before = [sha(p) for p in frozen]
    real.setup(repo); c = real.conversation_real(s)
    assert len(c['turns']) == 120 and isinstance(c['frozen_flags'], dict)
    a = real.RealAgent(c); a.replay_gap()
    fl = json.load(open(a.folder + '/_wmtm_flags.json'))
    assert fl['reasoner'] == 'off' and fl['goalchainer'] is False and fl['llm_env_file'] == '' and fl['swipl_bin'] == ''
    assert a.folder.startswith('/dev/shm/'), a.folder
    b1, b2 = a.copy(), a.copy({})
    for b in (b1, b2):
        d = json.load(open(b.folder + '/_wmtm_flags.json'))['parse_budget_dir']
        assert d.startswith(b.folder + '/'), d
    for i in range(3):
        assert b1.turn(i) == b2.turn(i), i
        assert state_hash(b1.folder) == state_hash(b2.folder), i
    for b in (b1, b2, a): b.close()
    assert [sha(p) for p in frozen] == before
    print('real: 4 checks passed on', name)


if __name__ == '__main__': main(*sys.argv[1:4])
