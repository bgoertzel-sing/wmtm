#!/usr/bin/env python3
"""Experiment 5, part 2 (WP6).  Which version am I, without copies?

    python3 experiments/wp6/e5_profiles.py runs WMTM PETTA_ROOT LIBRARY OUT_FOLDER

At turn 30 one of 15 settings (the defaults or one change, as in e5_which_version.py) takes effect and the agent is not
told which.  It runs no copies and does not read its flags file.  It has profiles of the settings, learned on the
conversations of the learning half (seeds 1-12) from what an agent can see of itself (selfpln_wmtm/profiles.py: notes
shown, shown the turn before, their age, the user's words in them), and on each conversation of the test half (seeds
13-24) and for each setting in force it weighs the 15 settings after 1, 3, 5, 10, 20, 40 and 90 turns with Rule 10 of the
library.  Every credence is written to the ledger before the setting in force is looked up.  Arms:

    Rule 10, by conversation   profiles counted by conversation (A.8), the library's Rule 10        (primary)
    Rule 10, plain             profiles counted plainly, the library's Rule 10
    full likelihood            rival: joint cell of the four features, plain counts, Bayes outside PLN
    flags file                 rival: reads the flags file (credence 1 in the setting in force); not open to the agent

Output in OUT_FOLDER: part2.txt (calibration tables and pass line), part2_calibration.csv, part2_ledger.jsonl.
The pre-registration is results/wp6/PREREG.md.
"""
import csv, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..')]
from collect import START, TURNS, load
from selfpln_wmtm import agent as ag
from selfpln_wmtm import profiles as pf
from selfpln_wmtm.agent import CHANGES
from selfpln_wmtm.counting import counted
from selfpln_wmtm.ledger import Ledger
from selfpln_wmtm.library import Library

LEARN, TEST = tuple(range(1, 13)), tuple(range(13, 25))
AFTER = (1, 3, 5, 10, 20, 40, 90)
BINS = [i / 10 for i in range(11)]
NEAR = (0.7, 0.9)                     # "a credence near 0.8"
LINE = 0.10                           # within ten points of 0.8
MIN_N = 30                            # fewer credences in the bin: cannot say
BOOT, BOOT_SEED = 2000, 20261218
ARMS = ('Rule 10, by conversation', 'Rule 10, plain', 'full likelihood', 'flags file')


def observe(RR, repo):
    """For every conversation and setting, the cells of turns 30..119 as the agent under that setting saw them."""
    V = ['unchanged'] + list(CHANGES); F = {}
    for r in RR:
        conv = ag.conversation(repo, r['seed'])
        # structural check: the regenerated conversation is the one the runs were made on, and unchanged copies are exact
        assert [t['topic'] for t in conv['turns']] == r['topics'], r['seed']
        assert {int(k): v for k, v in conv['needed'].items()} == r['needed'], r['seed']
        assert all(r['running']['unchanged'][i] == r['base'][i] for i in range(START, TURNS)), r['seed']
        notes, msgs = pf.note_words(conv['journal']), [t['q'] for t in conv['turns']]
        for v in V: F[r['seed'], v] = pf.turn_features(r['base'][:START] + [r['running'][v][i] for i in range(START, TURNS)], msgs, notes, START)
    return V, F


def calibration(rows, convs):
    """rows: (conversation, credence, true).  Per credence bin: n, mean credence, k true, frequency, n counted by
    conversation (A.8), 90% interval of the frequency by resampling conversations, and plain (Jeffreys) 90% interval."""
    from scipy.stats import beta
    rng, out = np.random.default_rng(BOOT_SEED), []
    g = np.array([c for c, _, _ in rows]); p = np.array([x for _, x, _ in rows]); y = np.array([t for _, _, t in rows], float)
    draws = [rng.choice(convs, len(convs)) for _ in range(BOOT)]
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        m = (p >= lo) & ((p < hi) if hi < 1 else (p <= hi)); n = int(m.sum())
        if not n: out.append(dict(bin=f'{lo:.1f}-{hi:.1f}', n=0)); continue
        k = int(y[m].sum()); per = {c: (y[m & (g == c)].sum(), (m & (g == c)).sum()) for c in convs}
        fr = [sum(per[c][0] for c in d) / max(1, sum(per[c][1] for c in d)) for d in draws]
        out.append(dict(bin=f'{lo:.1f}-{hi:.1f}', n=n, mean=float(p[m].mean()), k=k, freq=k / n, conversations=int(sum(per[c][1] > 0 for c in convs)),
                        n_by_conv=float(counted(y[m], g[m], True)[1]), boot_lo=float(np.quantile(fr, .05)), boot_hi=float(np.quantile(fr, .95)),
                        plain_lo=float(beta.ppf(.05, k + .5, n - k + .5)), plain_hi=float(beta.ppf(.95, k + .5, n - k + .5))))
    return out


def near(rows):
    """The pass line: among credences in [0.7, 0.9), how often the setting is the true one."""
    S = [t for _, x, t in rows if NEAR[0] <= x < NEAR[1]]
    if len(S) < MIN_N: return len(S), None, 'cannot say'
    f = sum(S) / len(S); return len(S), f, 'pass' if abs(f - 0.8) <= LINE + 1e-12 else 'fail'


def main(runs, repo, petta, library, out):
    assert not set(LEARN) & set(TEST)                                          # the halves share no conversation
    RR = load(runs); seeds = [r['seed'] for r in RR]; assert sorted(seeds) == sorted(LEARN + TEST), seeds
    os.makedirs(out, exist_ok=True); path = os.path.join(out, 'part2_ledger.jsonl')
    if os.path.exists(path): sys.exit(f'{path} exists; forecasts are never overwritten')
    V, F = observe(RR, repo)
    cuts = [pf.cut_points([F[s, v][t][k] for s in LEARN for v in V for t in range(TURNS - START)]) for k in range(len(pf.FEATURES))]
    C = {key: pf.cells(f, cuts) for key, f in F.items()}
    learn = {v: [(s, c) for s in LEARN for c in C[s, v]] for v in V}
    P = {True: pf.Profiles(learn, True), False: pf.Profiles(learn, False)}
    L = Library(petta, library)

    # canary through the production path: equal likelihoods must give 1/15 to every setting
    eq = {v: 1.0 for v in V}; can = L.ask([(pf.rule10_kb(eq, {v: .9 for v in V}, 'seen-0'), pf.rule10_question(v, 'seen-0')) for v in V])
    assert all(a is not None and abs(a.truth[0] - 1 / len(V)) < 1e-6 for a in can), can

    obs, questions = [], []                    # obs: (test conversation, hidden index of the setting in force, turns, arm, {candidate: credence})
    hidden = {v: i for i, v in enumerate(V)}
    for s in TEST:
        for v in V:
            for t in AFTER:
                seen = C[s, v][:t]; N = len(obs) // 3 + 1
                for by in (True, False):
                    logs = {u: P[by].log_likelihood(u, seen) for u in V}; st = pf.strengths(logs)
                    sid = f'seen-{N}'; kb = pf.rule10_kb(st, {u: P[by].confidence(u) for u in V}, sid)
                    obs.append((s, hidden[v], t, ARMS[0] if by else ARMS[1], st)); questions += [(kb, pf.rule10_question(u, sid)) for u in V]
                obs.append((s, hidden[v], t, ARMS[2], pf.normalise({u: P[True].log_likelihood_full(u, seen) for u in V})))
    print(len(questions), 'questions to the library', flush=True)
    answers = iter(L.ask(questions, batch=300))
    book, due, rows = Ledger(path), [], {a: [] for a in ARMS}
    for s, h, t, arm, x in obs:
        if arm == ARMS[2]: cred = x; conf = {u: P[False].confidence(u) for u in V}
        else:
            A = {u: next(answers) for u in V}
            assert all(a is not None for a in A.values()), (s, t, arm)          # structural: Rule 10 answers every question
            cred = {u: A[u].truth[0] for u in V}; conf = {u: A[u].truth[1] for u in V}
            py = {u: x[u] / sum(x.values()) for u in V}                         # structural: the library's Rule 10 is Bayes
            assert max(abs(cred[u] - py[u]) for u in V) < 1e-6, (s, t, arm)
        assert abs(sum(cred.values()) - 1) < 1e-6 and all(0 <= c <= 1 for c in cred.values()), (s, t, arm)
        for u in V:
            i = book.commit('e5-part2', arm, f'conversation-{s}-observation-{h}', f'(Implication (Sees seen-after-{t}) (Being {u}))', (cred[u], conf[u]),
                            judged=0, conversation=s, turns=t, candidate=u); due.append((i, s, h, t, arm, u, cred[u]))
    for i, s, h, t, arm, u, c in due:                                          # only now: which setting was in force
        truth = V[h] == u; book.settle(i, int(truth), 1, 'the setting in force'); rows[arm].append((s, t, c, truth))
    for s in TEST:
        for v in V:
            for t in AFTER:
                for u in V: rows[ARMS[3]].append((s, t, 1.0 if u == v else 0.0, u == v))
    report(rows, V, out)


def report(rows, V, out):
    lines, table = [], []
    say = lambda *a: lines.append(' '.join(str(x) for x in a))
    say(f'Experiment 5, part 2: {len(TEST)} test conversations (seeds {TEST[0]}-{TEST[-1]}), profiles learned on {len(LEARN)} (seeds {LEARN[0]}-{LEARN[-1]});')
    say(f'{len(V)} settings in force x {len(AFTER)} moments (after {", ".join(map(str, AFTER))} turns) x {len(V)} candidates = '
        f'{len(TEST) * len(V) * len(AFTER) * len(V)} credences per arm.')
    say('')
    for arm in ARMS:
        R = [(s, c, t) for s, _, c, t in rows[arm]]; cal = calibration(R, list(TEST)); n, f, verdict = near(R)
        say(f'{arm}')
        say(f'   {"credence":10s} {"n":>6s} {"mean":>6s} {"true":>6s} {"freq":>6s} {"convs":>5s} {"n(A.8)":>8s}  {"90% by conversation":>19s}  {"90% plain":>13s}')
        for b in cal:
            table.append(dict(arm=arm, **b))
            if not b['n']: say(f'   {b["bin"]:10s} {0:6d}'); continue
            say(f'   {b["bin"]:10s} {b["n"]:6d} {b["mean"]:6.3f} {b["k"]:6d} {b["freq"]:6.3f} {b["conversations"]:5d} {b["n_by_conv"]:8.1f}  '
                f'[{b["boot_lo"]:.3f}, {b["boot_hi"]:.3f}]     [{b["plain_lo"]:.3f}, {b["plain_hi"]:.3f}]')
        ece = sum(b['n'] * abs(b['mean'] - b['freq']) for b in cal if b['n']) / len(R)
        say(f'   pass line (credences in [{NEAR[0]}, {NEAR[1]}): true setting in 0.70-0.90 of them, at least {MIN_N}): '
            + (f'{verdict}, {n} credences' if f is None else f'{verdict}: {round(f * n)} of {n} = {f:.3f}'))
        T = {t: [c for _, tt, c, x in rows[arm] if x and tt == t] for t in AFTER}
        say('   credence in the true setting, mean after ' + ', '.join(map(str, AFTER)) + ' turns: ' + '  '.join(f'{np.mean(T[t]):.2f}' for t in AFTER))
        say(f'   expected calibration error {ece:.3f};  mean log credence in the true setting {np.mean([np.log(max(c, 1e-15)) for _, _, c, x in rows[arm] if x]):.3f}'
            f' (floor 1e-15);  top choice right {np.mean([max(((c, x) for s2, t2, c, x in G), key=lambda z: z[0])[1] for G in groups(rows[arm])]):.3f}')
        say('')
    say('Credence in the true setting after 90 turns, median over test conversations, by setting in force:')
    for arm in ARMS[:3]:
        say(f'   {arm:26s} ' + '  '.join(f'{v}={np.median([c for (s, t, c, x), u in zip(rows[arm], cycle(V)) if x and t == 90 and u == v]):.2f}' for v in V))
    text = '\n'.join(lines); print(text)
    with open(os.path.join(out, 'part2.txt'), 'w') as f: f.write(text + '\n')
    keys = ['arm', 'bin', 'n', 'mean', 'k', 'freq', 'conversations', 'n_by_conv', 'boot_lo', 'boot_hi', 'plain_lo', 'plain_hi']
    with open(os.path.join(out, 'part2_calibration.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); [w.writerow({k: b.get(k, '') for k in keys}) for b in table]


def cycle(V):
    while True:
        for v in V: yield v


def groups(R, size=15):
    """The credences of one observation (one conversation, setting in force and moment) come in runs of 15 candidates."""
    return [R[i:i + size] for i in range(0, len(R), size)]


if __name__ == '__main__':
    if len(sys.argv) < 6: sys.exit(__doc__)
    main(*[os.path.abspath(x) for x in sys.argv[1:6]])
