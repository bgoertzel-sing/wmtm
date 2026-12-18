#!/usr/bin/env python3
"""Checks of the harness.  Run these first, and again after every change to it.

    python3 tests/test_harness.py /path/to/wmtm-main PETTA_ROOT LIBRARY
"""
import hashlib, os, random, re, sys, tempfile
from math import log
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import Ledger, holds
from selfpln_wmtm.library import HEAD, Library, being, holds as fact, link, on_changed
from selfpln_wmtm import skills as sk
from selfpln_wmtm import counting as cn


def fingerprint(folder):
    h = hashlib.sha256()
    for d, _, files in sorted(os.walk(folder)):
        for f in sorted(files):
            with open(os.path.join(d, f), 'rb') as x: h.update(os.path.join(d, f).encode() + x.read())
    return h.hexdigest()


def refused(f, *a):
    try: f(*a)
    except (ValueError, AssertionError): return True
    return False


def ledger():
    path = tempfile.mkdtemp() + '/l.jsonl'; L = Ledger(path); i = L.commit('test', 'm', 'v0', 'q', (.5, .9), ['a-1'])
    assert refused(L.settle, i + 1, 1, 2, 'never made')
    L.settle(i, 1, 2, 'counted'); assert refused(L.settle, i, 1, 2, 'twice'); assert len(Ledger(path).settled()) == 1
    with open(path) as f: text = f.read()
    with open(path, 'w') as f: f.write(text.replace('0.5, 0.9', '0.6, 0.9'))
    assert refused(Ledger, path)                                            # a forecast that was changed afterwards
    assert holds((.5, .99), 50, 100) and not holds((.5, .99), 90, 100)


def functions(L):
    """The Python functions agree with those of the library."""
    R, fmt = random.Random(1), lambda T: f'(stv {T[0]!r} {T[1]!r})'; want, program = [], HEAD
    for _ in range(300):
        A, B, C, D = ((R.random(), R.choice((0., .5, .9, .97, .995)) if R.random() < .5 else R.random() * .99) for _ in range(4))
        for text, T in ((f'(Truth_Cases {fmt(A)} {fmt(B)} {fmt(C)})', tv.cases(A, B, C)), (f'(Truth_Cross {fmt(A)} {fmt(B)})', tv.cross(A, B)),
                        (f'(Truth_Compose {fmt(A)} {fmt(B)})', tv.compose(A, B)), (f'(Truth_Retest {fmt(A)} {fmt(B)} {fmt(C)} {fmt(D)})', tv.retest(A, B, C, D))):
            program += f'!(println! (VALUE {len(want)} {text}))\n'; want.append(T)
    got = {int(i): (float(s), float(c)) for i, s, c in re.findall(r'^\(VALUE (\d+) \(stv (\S+) (\S+)\)\)', L.run(program), re.M)}
    assert len(got) == len(want), (len(got), len(want))
    bad = [(i, want[i], got[i]) for i in got if abs(tv.mean(want[i]) - tv.mean(got[i])) > 1e-6 or abs(want[i][1] - got[i][1]) > 1e-6]; assert not bad, bad[:3]


def questions(L):
    kb = [fact('v1', 'skill', 45, 50, 'old-1'), link('v2', 'v1', 'skill', 171, 200, 'side-1')]; more = [on_changed('v2', 'v1', 'skill', 4, 10, 'new-1'), on_changed('v1', 'v2', 'skill', 7, 10, 'before-1')]
    a, b, c = L.ask([(kb, being('v2', 'skill')), (kb + more, being('v2', 'skill')), (kb, being('v3', 'skill'))])
    assert abs(a.truth[1] - tv.cross(tv.count(171, 200), tv.count(45, 50))[1]) < 1e-9 and a.evidence == ['old-1', 'side-1'] and c is None
    assert abs(b.truth[0] - tv.retest(tv.count(171, 200), tv.count(45, 50), tv.count(4, 10), tv.count(7, 10))[0]) < 1e-9
    assert refused(fact, 'v1', 'skill', 1, 2, 'tests')                       # identifiers have to end in a number


def copies(repo):
    """A copy that is not changed does what the original does, and neither touches the checkout."""
    before = fingerprint(repo); from selfpln_wmtm import agent as ag
    ag.setup(repo); conv = ag.conversation(repo, 1); a = ag.Agent(conv)
    for i in range(12): a.turn(i)
    b, c = a.copy(), a.copy(ag.CHANGES['context-rank-off']); asked = a.ask_copy(12); x, y, z = ([k.turn(i) for i in range(12, 24)] for k in (a, b, c))
    assert x == y and x[0] == asked and x != z
    for k in (a, b, c): k.close()
    assert fingerprint(repo) == before


def skills():
    """WP2: each skill function has a block on which it must hold and one on which it must not."""
    topic_of = {'h1': 3, 'h2': 3, 'd1': 3, 'x1': 5, 'x2': 5, 'b1': None}
    assert sk.no_outdated(['h1', 'new-1', 'x1'], {'old-1', 'old-2'})                    # must pass: the correction, not the corrected note
    assert not sk.no_outdated(['h1', 'old-2', 'x1'], {'old-1', 'old-2'})                # must fail: a corrected note is shown
    assert sk.on_subject(['h1', 'x1', 'd1', 'b1'], 3, topic_of)                         # must pass: 2 of 4 (exactly half) about topic 3
    assert not sk.on_subject(['h1', 'x1', 'x2', 'b1'], 3, topic_of)                     # must fail: 1 of 4
    assert not sk.on_subject([], 3, topic_of)                                           # and an empty block is about nothing
    assert sk.some_needed(['x1', 'h2'], {'h1', 'h2'})                                   # must pass: one needed note is shown
    assert not sk.some_needed(['x1', 'd1', 'b1'], {'h1', 'h2'})                         # must fail: none is
    r = dict(topics=[3, 5], needed={3: ['h1'], 5: []}, probes=[['old-1', 'new-1', 3]], topic_of=topic_of)
    assert [c for c in sk.SKILLS['some-needed'].cases(r, range(2))] == [(0, None)]      # a turn whose subject needs nothing is no case
    assert sk.SKILLS['in-view'].cases(r, range(2)) == [(0, 'h1')] and sk.SKILLS['no-outdated'].holds(r, ['new-1'], (0, None))


def probes(repo):
    """WP2: the probe pairs are corrections by WMTM's own rule (E-07, wmtm/corrections.py): with it, every corrected note is
    dropped and nothing else; the turns and needed notes are those of the conversation without probes."""
    from selfpln_wmtm import agent as ag
    c, c0 = ag.conversation(repo, 101, probes=True), ag.conversation(repo, 101)
    assert len(c['probes']) == 10 and c['turns'] == c0['turns'] and c['needed'] == c0['needed'] and not c0['probes']
    sys.path.insert(0, repo); from wmtm.journal import resolve_supersedes; from wmtm.recall_bridge import parse_journal; from wmtm.corrections import apply
    ids = lambda cl: {x.id for x in cl}; before = parse_journal(resolve_supersedes(c['journal'].splitlines(True)))
    assert ids(before) - ids(apply(before)[0]) == {old for old, _, _ in c['probes']}


def by_conversation(L):
    """WP2 round 2: counting by conversation (A.8).  The copy in counting.py is e2_time.by_conversation; off, the counts are
    the plain ones; on, cases that agree across conversations keep their number, cases that cluster are worth about as
    many as the conversations; one conversation is taken as it is; the library takes counts that are not whole numbers."""
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments')); from e2_time import by_conversation as ben
    R = np.random.default_rng(5)
    for _ in range(200):
        G = [R.random(R.integers(1, 30)) < R.random() for _ in range(R.integers(2, 13))]
        assert cn.by_conversation(G) == ben(G), G
    v, g = np.array([1, 0, 1, 1, 0, 0, 1, 1]), np.array([1, 1, 2, 2, 3, 3, 4, 4])
    assert cn.counted(v, g, False) == (5, 8) and type(cn.counted(v, g, False)[0]) is int
    even = np.tile([1, 0, 0, 0, 1], 24) == 1; assert cn.counted(even, np.repeat(np.arange(12), 10), True) == (48., 120.)   # rate 0.4 in every conversation
    lump = np.repeat(np.arange(12) < 6, 10); k, n = cn.counted(lump, np.repeat(np.arange(12), 10), True)
    tau2 = np.var([1.] * 6 + [0.] * 6, ddof=1) - .25 / 10; assert abs(n - .25 / (.25 / 120 + tau2 / 12)) < 1e-3 and abs(k - n / 2) < 1e-3 and 10 < n < 12
    assert cn.counted(v, np.ones(8), True) == (5, 8) and cn.counted(v[:0], g[:0], True) == (0, 0)
    assert cn.outcome(lump, np.repeat(np.arange(12), 10), True) == (round(k), round(n)) and cn.outcome(lump, np.repeat(np.arange(12), 10), False) == (60, 120)
    kb = [fact('v1', 'skill', 45.5, 50.25, 'old-1'), link('v2', 'v1', 'skill', 171.2, 200.5, 'side-1')]; a, = L.ask([(kb, being('v2', 'skill'))])
    T = tv.cross(tv.count(171.2, 200.5), tv.count(45.5, 50.25)); assert abs(a.truth[0] - T[0]) < 1e-6 and abs(a.truth[1] - T[1]) < 1e-6, (a, T)


def merging(repo):
    """WP7: merge(a, b).  Two unchanged copies merge into an agent identical to them: the same journal, byte for byte, the same
    state, and the same notes shown on every later turn, with either store kept.  Copies that wrote notes of their own merge
    into one journal with every note once, in order of time; the same note written by both is kept once; two different notes
    under one id are both kept, the second under WMTM's next id; a store variant that does not exist is refused; an empty
    store is empty; WMTM's own notes take the harness's clock; and the checkout is untouched."""
    before = fingerprint(repo); from selfpln_wmtm import agent as ag, lives as lv
    ag.setup(repo); conv = ag.conversation(repo, 2, probes=True); a = ag.Agent(conv)
    for i in range(20): a.turn(i)
    b = a.copy(); state = lambda x: open(x.folder + '/_wmtm_state.json', 'rb').read()
    for keep in ('a', 'b'):
        m = ag.merge(a, b, keep); assert ag.journal_text(m) == ag.journal_text(a) == ag.journal_text(b) and state(m) == state(a)
        c, d = a.copy(), b.copy(); x, y, z = ([k.turn(i) for i in range(20, 35)] for k in (m, c, d)); assert x == y == z and x; c.close(); d.close(); m.close()
    taken = {cid for cid, _ in ag.notes(conv['journal'])}; R = random.Random(3)
    na = lv.Writer(conv, R, taken).write(a, 21, 4); nb = lv.Writer(conv, R, taken).write(b, 20, 6)
    both = lv.Writer(conv, random.Random(9), set(taken)).write(a, 22, 1); lv.Writer(conv, random.Random(9), set(taken)).write(b, 22, 1)
    m = ag.merge(a, b, 'a'); J = ag.notes(ag.journal_text(m)); ids = [cid for cid, _ in J]
    assert len(ids) == len(set(ids)) == len(ag.notes(conv['journal'])) + 3 and ids[-3:] == [nb, na, both], ids[-3:]
    assert [ag.opened(x) for _, x in J] == sorted(ag.opened(x) for _, x in J)        # the generator's notes all have one time
    e = ag.merge(a, b, None); assert ag.journal_text(e) == ag.journal_text(m) and not os.path.exists(e.folder + '/_wmtm_state.json')
    with open(ag.PettaJournal(b.folder + '/_journal').path) as f: text = f.read()
    with open(ag.PettaJournal(b.folder + '/_journal').path, 'w') as f: f.write(text.replace(f'(MemoryCluster {both})', f'(MemoryCluster {both}) ', 1))
    J = ag.notes(ag.journal_text(ag.merge(a, b, 'a'))); ids = [cid for cid, _ in J]                  # two notes under one id
    assert ids[-4:] == [nb, na, both, f'{both}-2'] and len(ids) == len(set(ids)) == len(ag.notes(conv['journal'])) + 4, ids[-4:]
    assert f'(MemoryCluster {both}-2) ' in dict(J)[f'{both}-2'] and f'ev-{both}-2' in dict(J)[f'{both}-2']
    assert refused(ag.merge, a, a, 'c')
    lv.simulated_journal_clock(); ag.CLOCK[0] = 1794350000.0; ag.PettaJournal(a.folder + '/_journal').append('x')   # WMTM's own notes
    assert ag.notes(ag.journal_text(a))[-1][0] == 'ep-note-20261110T223320Z'
    for k in (a, b, m, e): k.close()
    assert fingerprint(repo) == before


def profiles(L):
    """WP6: the features of a turn, the cells, the profiles and Rule 10 on cases with known answers; the halves of
    Experiment 5 share no conversation; the features are computed from the agent's own blocks, messages and notes only."""
    import inspect
    from selfpln_wmtm import profiles as pf
    notes = {'n1': {'alpha', 'beta'}, 'n2': {'gamma'}, 'n3': {'beta'}}
    blocks, msgs = [['n1', 'n2'], ['n2', 'n3'], [], ['n1']], ['Alpha?', 'beta and delta', 'x', 'gamma']
    assert pf.turn_features(blocks, msgs, notes) == [(2, 0, 0.0, 1), (2, 1, 0.5, 1), (0, 0, 0.0, 0), (1, 0, 3.0, 0)]
    assert pf.turn_features(blocks, msgs, notes, 2) == [(0, 0, 0.0, 0), (1, 0, 3.0, 0)]
    assert list(inspect.signature(pf.turn_features).parameters) == ['blocks', 'messages', 'notes', 'first']
    assert pf.note_words('(EventNote ev-syn-01 "Red fox, 2027")\n(EventNote ev-syn-02 "dog")\n') == {'syn-01': {'red', 'fox', '2027'}, 'syn-02': {'dog'}}
    assert all(abs(x - y) < 1e-12 for x, y in zip(pf.cut_points(list(range(1, 10))), (11 / 3, 19 / 3))) and [pf.cell(x, [3., 6.]) for x in (1, 3, 4, 6, 7)] == [0, 0, 1, 1, 2]
    T = {'a': [(g, (0, 0, 0, 0)) for g in (1, 2) for _ in range(9)] + [(1, (2, 0, 0, 0))] * 2, 'b': [(g, (2, 0, 0, 0)) for g in (1, 2) for _ in range(10)]}
    P = pf.Profiles(T, by_conversation=False)
    assert P.counts['a', 'shown', 0] == (18, 20) and P.counts['b', 'shown', 0] == (0, 20) and P.joint['a'][1][(0, 0, 0, 0)] == 18
    want = log((18 + .5) / 21) + 3 * log((20 + .5) / 21); assert abs(P.log_likelihood('a', [(0, 0, 0, 0)]) - want) < 1e-12
    assert abs(P.log_likelihood_full('b', [(2, 0, 0, 0)]) - log(20.5 / 60.5)) < 1e-12
    cred = pf.normalise({'a': log(.4), 'b': log(.1)}); assert abs(cred['a'] - .8) < 1e-12
    st = pf.strengths({'a': log(.4), 'b': log(.1), 'c': -100.}); assert st['a'] == 1.0 and abs(st['b'] - .25) < 1e-12 and st['c'] == 0.0
    kb = pf.rule10_kb(st, {v: .95 for v in st}, 'seen-1'); A = L.ask([(kb, pf.rule10_question(v, 'seen-1')) for v in ('a', 'b', 'c')])
    assert [round(a.truth[0], 9) for a in A] == [.8, .2, 0.] and all(abs(a.truth[1] - .95) < 1e-9 for a in A), A
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'wp6')); import e5_profiles, e5_back
    assert not set(e5_profiles.LEARN) & set(e5_profiles.TEST) and all(not set(e5_back.LEARN[f]) & set(e5_back.TEST[f]) for f in e5_back.LEARN)


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    repo, petta, library = map(os.path.abspath, sys.argv[1:4]); L = Library(petta, library)
    for f, a in ((ledger, ()), (functions, (L,)), (questions, (L,)), (copies, (repo,)), (skills, ()), (probes, (repo,)), (by_conversation, (L,)), (merging, (repo,)), (profiles, (L,))): f(*a); print('passed:', f.__name__, flush=True)
