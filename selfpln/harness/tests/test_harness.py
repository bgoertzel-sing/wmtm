#!/usr/bin/env python3
"""Checks of the harness.  Run these first, and again after every change to it.

    python3 tests/test_harness.py /path/to/wmtm-main PETTA_ROOT LIBRARY
"""
import hashlib, os, random, re, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import Ledger, holds
from selfpln_wmtm.library import HEAD, Library, being, holds as fact, link, on_changed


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


if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    repo, petta, library = map(os.path.abspath, sys.argv[1:4]); L = Library(petta, library)
    for f, a in ((ledger, ()), (functions, (L,)), (questions, (L,)), (copies, (repo,))): f(*a); print('passed:', f.__name__, flush=True)
