#!/usr/bin/env python3
"""Experiment 6 (WP7).  Two lives: the agent is forked, the two copies live through different conversations, and they are
merged.  What does the merged agent know about itself?  Document, Section 6.6 and A.7 WP7.

    python3 experiments/e6_two_lives.py run WMTM --forks 24 --first 701 --jobs 2 --out lives
    python3 experiments/e6_two_lives.py ask lives PETTA LIBRARY DRAWS LEDGER --skill SKILL --seed N [--by-conversation]
    python3 experiments/e6_two_lives.py resample lives LEDGER --skill SKILL --seed N [--by-conversation] [--reps 200] [--draws 50]

run: one fork per seed (a conversation of agent.conversation with probe pairs).  The agent lives PRE turns of the
conversation's own script; then it is copied twice.  Copy a is asked only about one half of the ten topics, copy b only about
the other half (the halves are drawn per fork), LIFE turns each, and after every EVERY-th turn each writes a note of its own
about the topic of that turn (selfpln_wmtm/lives.py); WMTM also writes notes of its own (write-back), on the harness's
clock (lives.simulated_journal_clock).  Then they are merged (agent.merge) in two variants: 'keep', the merged
agent starts with copy a's store; 'empty', with an empty one.  The merged agent then lives AFTER turns about all ten topics,
and side by side with it, on the same messages, a copy of a and a copy of b as they were at the merge.  Per fork it is also
checked that merging a with an unchanged copy of itself gives an agent that does what a does.  Ids of notes and topics only.

ask: Experiment 6 proper.  In each draw the forks are split at random into 12 of evidence and 12 of outcome (A.2 rule 6).
From the evidence forks, without replacement, SAMPLE cases each of: the record before the fork, copy a's tests during its life,
copy b's tests during its life, and per variant the side-by-side cases from which the links of the merged agent to a and to
b are measured.  Three ways of entering them, and the library asked (Implication (Being vM) SKILL) for each:
  library             the record before the fork as what each copy inherited, under ONE identifier (past-N) for both;
                      the tests of each copy; the two links.  Rule 4 (pooling) may then use the shared past only once.
  as if independent   the same, but the record before the fork under one identifier per copy (pasta-N, pastb-N): the
                      copies' evidence added up as if it were independent (rival 1 of 6.6).
  one copy            only the record of copy a (the record before the fork and a's tests) and the link to a (rival 2).
The forecast goes into the ledger, and only then is it settled with the merged agents of the 12 outcome forks.  Also, per
forecast, the check of 6.6: the evidence that the answer claims (its weight c/(1-c)) against the number of distinct cases
behind the items it cites (cases of the skill; a case inherited by both copies counts once).

resample: intervals from resampling forks (the 24 drawn with replacement), with the three ways worked out in Python
(truth.py), after a check that Python gives what the library gave on the draws of the ledger.
"""
import argparse, glob, gzip, json, multiprocessing, os, random, sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from selfpln_wmtm import agent as ag
from selfpln_wmtm import lives as lv
from selfpln_wmtm import skills as sk
from selfpln_wmtm import truth as tv
from selfpln_wmtm.counting import counted, outcome
from selfpln_wmtm.ledger import Ledger, holds as ledger_holds

PRE, LIFE, AFTER, EVERY = 40, 60, 60, 5
VARIANTS = ('keep', 'empty')
METHODS = ('library', 'as if independent', 'one copy')
SKILLS = ('in-view', 'no-outdated', 'on-subject', 'some-needed')
SAMPLE = 200
CHECK = 10                          # turns on which the merge of a with an unchanged copy of itself is compared with a


# ------------------------------------------------------------------------------------------------- run
def run(repo, seed):
    conv = ag.conversation(repo, seed, probes=True); rng = random.Random(seed * 101 + 7)
    half_a = sorted(rng.sample(range(10), 5)); half_b = sorted(set(range(10)) - set(half_a))
    R = dict(seed=seed, split=[half_a, half_b], needed=conv['needed'], topic_of=conv['topic_of'], probes=conv['probes'],
             pre=[], notes0=len(ag.notes(conv['journal'])))
    o = ag.Agent(conv)
    for i in range(PRE): R['pre'].append([conv['turns'][i]['topic'], o.turn(i)])
    a, b = o.copy(), o.copy(); o.close(); taken = {cid for cid, _ in ag.notes(conv['journal'])}
    for name, x, half, k in (('a', a, half_a, 11), ('b', b, half_b, 13)):
        S = lv.schedule(conv, half, LIFE, random.Random(seed * 101 + k)); W = lv.Writer(conv, random.Random(seed * 101 + k + 6), taken)
        turns, written = [], []
        for j, (topic, q) in enumerate(S):
            i = PRE + j; turns.append([topic, x.turn(i, q)])
            if j % EVERY == EVERY - 1: written.append([W.write(x, i, topic), topic, i])
        R['life_' + name] = dict(turns=turns, notes=written, store=len(x.store()))
    post = lv.schedule(conv, range(10), AFTER, random.Random(seed * 101 + 23)); R['post'] = [k for k, _ in post]
    ja, jb = dict(ag.notes(ag.journal_text(a))), dict(ag.notes(ag.journal_text(b)))
    R['journals'] = dict(a=len(ja), b=len(jb), same=sum(c in ja and ja[c] == x for c, x in jb.items()),
                         clash=sum(c in ja and ja[c] != x for c, x in jb.items()),
                         wmtm_a=sum(c not in taken for c in ja), wmtm_b=sum(c not in taken for c in jb))
    same = a.copy(); m = ag.merge(a, same, 'a'); ca = a.copy()                  # the merge of a with an unchanged copy of itself
    R['identity'] = dict(journal=ag.journal_text(m) == ag.journal_text(a),
                         turns=all(m.turn(PRE + LIFE + j, q) == ca.turn(PRE + LIFE + j, q) for j, (_, q) in enumerate(post[:CHECK])))
    for x in (same, m, ca): x.close()
    for v in VARIANTS:
        m = ag.merge(a, b, 'a' if v == 'keep' else None); ca, cb = a.copy(), b.copy(); out = dict(m=[], a=[], b=[])
        J = ag.notes(ag.journal_text(m)); assert len(J) == R['journals']['a'] + R['journals']['b'] - R['journals']['same'], len(J)
        for j, (_, q) in enumerate(post):
            for name, x in (('m', m), ('a', ca), ('b', cb)): out[name].append(x.turn(PRE + LIFE + j, q))
        out['notes'] = len(J); R['after_' + v] = out
        for x in (m, ca, cb): x.close()
    a.close(); b.close()
    return R


def job(x):
    repo, seed, out = x
    if 'wmtm.api' not in sys.modules: ag.setup(repo); lv.simulated_journal_clock()
    R = run(repo, seed)
    with gzip.open(f'{out}/fork_{seed:03d}.json.gz', 'wt') as f: json.dump(R, f)
    return seed


def load(folder):
    RR = []
    for path in sorted(glob.glob(folder + '/fork_*.json.gz')):
        with gzip.open(path, 'rt') as f: R = json.load(f)
        R['needed'] = {int(k): v for k, v in R['needed'].items()}; RR.append(R)
    if not RR: sys.exit(f'no forks in {folder}: run first')
    return RR


# ------------------------------------------------------------------------------------------------- cases
def knows(R, who):
    """needed and topic_of for an agent: the conversation's, with the notes that it wrote itself (who: '', 'a', 'b', 'ab')."""
    needed = {k: list(v) for k, v in R['needed'].items()}; topic_of = dict(R['topic_of'])
    for name in who:
        for cid, topic, _ in R['life_' + name]['notes']: needed.setdefault(topic, []).append(cid); topic_of[cid] = topic
    return needed, topic_of


def cases(skill, turns, needed, topic_of, olds):
    """The cases of a stretch of turns [(topic, block)]: a list of (turn, note), and a function holds(block, case)."""
    if skill == 'in-view': C = [(i, n) for i, (k, _) in enumerate(turns) for n in needed.get(k, [])]; f = lambda bl, c: sk.in_view(bl, c[1])
    elif skill == 'some-needed': C = [(i, None) for i, (k, _) in enumerate(turns) if needed.get(k)]; f = lambda bl, c: sk.some_needed(bl, set(needed[turns[c[0]][0]]))
    elif skill == 'on-subject': C = [(i, None) for i in range(len(turns))]; f = lambda bl, c: sk.on_subject(bl, turns[c[0]][0], topic_of)
    elif skill == 'no-outdated': C = [(i, None) for i in range(len(turns))]; f = lambda bl, c: sk.no_outdated(bl, olds)
    else: raise ValueError(skill)
    return C, f


def pools(RR, skill):
    """For every fork the cases of the skill: the record before the fork, the tests of a and of b during their lives, the
    merged agent's cases after the merge (the outcome), and whether the merged agent did as the copy of a, and of b, did on
    them (the links), per variant.  Each pool: values and the fork of each case."""
    P = defaultdict(lambda: ([], []))
    def put(name, values, seed):
        P[name][0].extend(values); P[name][1].extend([seed] * len(values))
    for R in RR:
        olds, s = {old for old, _, _ in R['probes']}, R['seed']
        nd, to = knows(R, ''); C, f = cases(skill, R['pre'], nd, to, olds); put('past', [f(R['pre'][c[0]][1], c) for c in C], s)
        for name in 'ab':
            T = R['life_' + name]['turns']; nd, to = knows(R, name); C, f = cases(skill, T, nd, to, olds)
            put('life' + name, [f(T[c[0]][1], c) for c in C], s)
        nd, to = knows(R, 'ab')
        for v in VARIANTS:
            A = R['after_' + v]; T = [[k, blk] for k, blk in zip(R['post'], A['m'])]; C, f = cases(skill, T, nd, to, olds)
            m = [f(A['m'][c[0]], c) for c in C]; put('outcome-' + v, m, s)
            for name in 'ab': put(f'link{name}-' + v, [x == f(A[name][c[0]], c) for x, c in zip(m, C)], s)
    return {k: (np.array(v, dtype=bool), np.array(g)) for k, (v, g) in P.items()}


# ------------------------------------------------------------------------------------------------- draws
def draws(P, n, rng, by_conversation, seeds=None):
    """The draws: for each, the evidence forks, the sampled cases of each item (indices into the pools), the counts, and the
    outcome per variant.  The same rng gives the same draws with and without by_conversation.  seeds: the forks to draw from
    (resample: a list with repeats, each entry one fork; a fork drawn twice counts as two)."""
    out = []; base = sorted(set(P['past'][1])) if seeds is None else list(seeds); half = len(base) // 2
    for d in range(n):
        mix = rng.permutation(len(base)); ev, held = [base[i] for i in mix[:half]], [base[i] for i in mix[half:]]
        def take(name):
            v, g = P[name]; idx = np.concatenate([np.flatnonzero(g == s) for s in ev]); lab = np.concatenate([np.full((g == s).sum(), j) for j, s in enumerate(ev)])
            pick = rng.choice(len(idx), min(SAMPLE, len(idx)), replace=False) if len(idx) else np.array([], int)
            return idx[pick], v[idx[pick]], lab[pick]
        def held_out(name):
            v, g = P[name]; vals = np.concatenate([v[g == s] for s in held]); lab = np.concatenate([np.full((g == s).sum(), j) for j, s in enumerate(held)])
            return vals, lab
        D = dict(evidence=[int(s) for s in ev], items={}, outcome={})
        for name in ['past', 'lifea', 'lifeb'] + [f'link{x}-{v}' for v in VARIANTS for x in 'ab']:
            idx, vals, lab = take(name); D['items'][name] = dict(idx=idx, k_n=counted(vals, lab, by_conversation), cases=len(idx))
        for v in VARIANTS:
            vals, lab = held_out('outcome-' + v)
            D['outcome'][v] = dict(k_n=outcome(vals, lab, by_conversation), plain=[int(vals.sum()), len(vals)])
        out.append(D)
    return out


def kb(method, D, v, S, N):
    """The beliefs of one way of entering the evidence, and the identifier of each skill item: {id: pool}."""
    from selfpln_wmtm.library import holds, link
    I = D['items']; k = lambda x: I[x]['k_n']
    if method == 'library':
        ids = {f'past-{N}': 'past', f'lifea-{N}': 'lifea', f'lifeb-{N}': 'lifeb'}
        B = [holds('vA', S, *k('past'), f'past-{N}'), holds('vB', S, *k('past'), f'past-{N}')]
    elif method == 'as if independent':
        ids = {f'pasta-{N}': 'past', f'pastb-{N}': 'past', f'lifea-{N}': 'lifea', f'lifeb-{N}': 'lifeb'}
        B = [holds('vA', S, *k('past'), f'pasta-{N}'), holds('vB', S, *k('past'), f'pastb-{N}')]
    else:
        ids = {f'past-{N}': 'past', f'lifea-{N}': 'lifea'}
        return [holds('vA', S, *k('past'), f'past-{N}'), holds('vA', S, *k('lifea'), f'lifea-{N}'),
                link('vM', 'vA', S, *k(f'linka-{v}'), f'linkma-{N}')], ids
    B += [holds('vA', S, *k('lifea'), f'lifea-{N}'), holds('vB', S, *k('lifeb'), f'lifeb-{N}'),
          link('vM', 'vA', S, *k(f'linka-{v}'), f'linkma-{N}'), link('vM', 'vB', S, *k(f'linkb-{v}'), f'linkmb-{N}')]
    return B, ids


def claims(answer, D, ids):
    """The check of 6.6 for one answer: the evidence it claims, c/(1-c), against the distinct cases of the skill behind the
    items it cites (a case under two identifiers counts once), and against what those distinct items are worth as entered
    (n_eff by conversation, n plain).  Also what was entered under the cited identifiers, summed as if they were separate."""
    if answer is None: return None
    c = answer.truth[1]; w = float('inf') if c >= 1 else c / (1 - c); cited = [e for e in answer.evidence if e in ids]
    pools_ = sorted({ids[e] for e in cited}); distinct = sum(D['items'][p]['cases'] for p in pools_)
    worth = sum(D['items'][p]['k_n'][1] for p in pools_); entered = sum(D['items'][ids[e]]['k_n'][1] for e in cited)
    return dict(claimed=float(w), distinct=int(distinct), worth=float(worth), entered=float(entered), over=bool(w > distinct + 1e-9),
                over_worth=bool(w > worth + 1e-9), twice=bool(len(cited) > len(pools_)))


def ask(lives, petta, library, n, ledger, skill, seed, by_conversation):
    from selfpln_wmtm.library import Library, being
    if os.path.exists(ledger): sys.exit(f'{ledger} exists; forecasts are never overwritten, so give another name')
    RR = load(lives); P = pools(RR, skill); DD = draws(P, n, np.random.default_rng(seed), by_conversation)
    todo = [(d, v, m) + kb(m, DD[d], v, skill, d) for d in range(n) for v in VARIANTS for m in METHODS]
    print(len(todo), 'questions to the library', flush=True)
    answers = Library(petta, library).ask([(B, being('vM', skill)) for *_, B, _ in todo])
    L, due = Ledger(ledger), []
    for (d, v, m, B, ids), x in zip(todo, answers):
        D = DD[d]; chk = claims(x, D, ids)
        i = L.commit('e6', m, 'vM', being('vM', skill), x and x.truth, x.evidence if x else (), 0, variant=v, skill=skill, draw=d,
                     evidence_forks=D['evidence'], entered={p: [float(a), float(b)] for p, (a, b) in ((p, D['items'][p]['k_n']) for p in D['items'])},
                     cases={p: D['items'][p]['cases'] for p in D['items']}, check=chk, by_conversation=by_conversation)
        due.append((i, D['outcome'][v]))
    for i, o in due:
        L.settle(i, *o['k_n'], 'merged agents of the 12 other forks' + (', counted by conversation (A.8)' if by_conversation else ''), cases=o['plain'])
    report(Ledger(ledger).settled(), skill, P)


def report(rows, skill, P=None):
    print(f'\nExperiment 6, skill {skill}: forecasts for the merged agent, by store variant and method')
    print(f"   {'variant':7s} {'method':18s} {'asked':>6s} {'said':>5s} {'held':>10s} {'share':>6s} {'width':>6s} {'error':>6s}  {'claims > distinct':>17s} {'> worth':>8s} {'max claimed/distinct':>20s}")
    for v in VARIANTS:
        for m in METHODS:
            G = [r for r in rows if r['variant'] == v and r['method'] == m]; S = [r for r in G if r['truth'] is not None]
            h = [ledger_holds(r['truth'], r['k'], r['n']) for r in S]; wd = [np.subtract(*tv.interval(r['truth'])[::-1]) for r in S]
            er = [abs(tv.mean(r['truth']) - r['k'] / r['n']) for r in S]; ck = [r['check'] for r in S]
            ratio = max((c['claimed'] / c['distinct'] for c in ck if c['distinct']), default=float('nan'))
            print(f"   {v:7s} {m:18s} {len(G):6d} {len(S):5d} {sum(h):4d} of {len(S):3d} {np.mean(h) if S else float('nan'):6.3f} {np.mean(wd) if S else float('nan'):6.3f} {np.mean(er) if S else float('nan'):6.3f}"
                  f"  {sum(c['over'] for c in ck):6d} of {len(ck):4d} {sum(c['over_worth'] for c in ck):8d} {ratio:20.3f}")
    if P is not None:
        print('\n   the skill: share of cases on which it held (cases, forks)')
        for name in ['past', 'lifea', 'lifeb'] + [f'outcome-{v}' for v in VARIANTS] + [f'link{x}-{v}' for v in VARIANTS for x in 'ab']:
            v, g = P[name]; print(f'   {name:14s} {v.mean():.3f}  ({v.sum()} of {len(v)}, {len(set(g))} forks)')


# ------------------------------------------------------------------------------------------------- the same in Python
def python(method, D, v):
    """The three ways worked out with truth.py, as the library chains them: each copy's record pooled (revision), crossed by
    the link of the merged agent to it; the narrower of the two crossings first, then pooled with what the other copy adds on
    evidence not used yet."""
    T = {x: tv.count(*D['items'][x]['k_n']) for x in D['items']}; ma, mb = T[f'linka-{v}'], T[f'linkb-{v}']
    if method == 'one copy': return tv.cross(ma, tv.pool(T['past'], T['lifea']))
    pa, pb = tv.cross(ma, tv.pool(T['past'], T['lifea'])), tv.cross(mb, tv.pool(T['past'], T['lifeb']))
    if method == 'as if independent': first, second = (pa, pb)
    else:
        better = lambda x, y: tv.dev(x) < tv.dev(y) or (tv.dev(x) == tv.dev(y) and x[0] > y[0])
        first, second = (pa, tv.cross(mb, T['lifeb'])) if better(pa, pb) else (pb, tv.cross(ma, T['lifea']))
    return tv.pool(first, second)


def resample(lives, ledger, skill, seed, by_conversation, reps, n2, boot_seed):
    RR = load(lives); P = pools(RR, skill); rows = [r for r in Ledger(ledger).settled() if r['skill'] == skill]
    n = max(r['draw'] for r in rows) + 1; DD = draws(P, n, np.random.default_rng(seed), by_conversation)
    bad = 0
    for r in rows:
        T = python(r['method'], DD[r['draw']], r['variant'])
        if r['truth'] is None or abs(T[0] - r['truth'][0]) > 1e-5 or abs(T[1] - r['truth'][1]) > 1e-5: bad += 1
    print(f'Experiment 6, skill {skill}: Python gives what the library gave in {len(rows) - bad} of {len(rows)} forecasts of the ledger')
    seeds = sorted(set(P['past'][1])); rng = np.random.default_rng(boot_seed); G = defaultdict(list)
    for rep in range(reps):
        pick = [seeds[i] for i in rng.integers(0, len(seeds), len(seeds))]
        for D in draws(P, n2, rng, by_conversation, pick):
            for v in VARIANTS:
                k, m = D['outcome'][v]['k_n']
                for meth in METHODS:
                    T = python(meth, D, v); G[(v, meth, rep)].append((ledger_holds(T, k, m), np.subtract(*tv.interval(T)[::-1])))
    print(f'   intervals from {reps} replicates of the {len(seeds)} forks drawn with replacement, {n2} draws each (5th, 50th, 95th percentile)')
    print(f"   {'variant':7s} {'method':18s} {'held':>24s} {'width':>24s}  replicates with held >= 0.85")
    for v in VARIANTS:
        for meth in METHODS:
            H = np.array([np.mean([h for h, _ in G[(v, meth, r)]]) for r in range(reps)]); W = np.array([np.mean([w for _, w in G[(v, meth, r)]]) for r in range(reps)])
            q = lambda X: '%.3f %.3f %.3f' % tuple(np.percentile(X, [5, 50, 95]))
            print(f'   {v:7s} {meth:18s} {q(H):>24s} {q(W):>24s}  {int((H >= .85).sum())} of {reps}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('repo'); r.add_argument('--forks', type=int, default=24); r.add_argument('--first', type=int, default=701)
    r.add_argument('--jobs', type=int, default=2); r.add_argument('--out', default='lives')
    a = sub.add_parser('ask'); a.add_argument('lives'); a.add_argument('petta'); a.add_argument('library'); a.add_argument('draws', type=int); a.add_argument('ledger')
    s = sub.add_parser('resample'); s.add_argument('lives'); s.add_argument('ledger'); s.add_argument('--reps', type=int, default=200); s.add_argument('--draws', type=int, default=50)
    s.add_argument('--boot-seed', type=int, default=1)
    for x in (a, s): x.add_argument('--skill', required=True, choices=SKILLS); x.add_argument('--seed', type=int, required=True); x.add_argument('--by-conversation', action='store_true')
    o = p.parse_args()
    if o.cmd == 'run':
        repo, out = os.path.abspath(o.repo), os.path.abspath(o.out); os.makedirs(out, exist_ok=True)
        todo = [(repo, s, out) for s in range(o.first, o.first + o.forks) if not os.path.exists(f'{out}/fork_{s:03d}.json.gz')]
        with multiprocessing.get_context('spawn').Pool(o.jobs) as pool:
            for s in pool.imap_unordered(job, todo): print('fork', s, 'done', flush=True)
    elif o.cmd == 'ask': ask(o.lives, o.petta, o.library, o.draws, o.ledger, o.skill, o.seed, o.by_conversation)
    else: resample(o.lives, o.ledger, o.skill, o.seed, o.by_conversation, o.reps, o.draws, o.boot_seed)
