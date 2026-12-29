#!/usr/bin/env python3
"""Experiment 3 on WMTM's own past replays (WP4, task t-2026-12-18-selfpln-wp4-history).

    python3 experiments/wp4/e3_replays.py results/wp4 PETTA_ROOT LIBRARY LEDGER [strict|-] [off|by-kind] > results/wp4/e3_replays.txt

strict (round 2, REPORT.md): the results of the version a step was made from count as on record only if they were
committed strictly before the step's code commit; otherwise the step is taken with no results of earlier versions.
Without it (round 1, as pre-registered) they count if they came from an earlier or the same replay.

off, by-kind (task t-2026-12-29-selfpln-declarations-by-kind): the record of declarations is given kind by kind and the
library (version 1.2) works out what it is worth, with its option declarations-by-kind off or on.  Without this argument
the script counts all declarations together itself, as in WP4.

Reads results/wp4/replays.csv (one line per version and case) and results/wp4/histories.json (versions, what each was
made from, dates, what each declared, contracts; built by build_table.py).  The steps of all histories are gone through
in the order in which their code was made.  At each step the library is given only what was on record then: the
case-by-case results of the version the step was made from, the step's declaration, the record of declarations whose
outcomes had been committed before the step's code, and the pass line.  It is asked (a) whether the pass line is still
known to be met, in which case no replay is asked for, and (b) the pass rate of the new version on each case group.
Every forecast goes into the ledger first; only then are the step's outcomes computed and settled.
The pre-registration is results/wp4/PREREG.md.  lib_selfpln.metta is used as it is.
"""
import csv, json, os, sys
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(HERE, '..'))
from selfpln_wmtm import truth as tv
from selfpln_wmtm.ledger import Ledger, show
from selfpln_wmtm.library import Library, being, sentence
from e2_time import by_conversation                       # Ben's A.8 counting, unchanged


def load(folder):
    with open(os.path.join(folder, 'histories.json')) as f: H = json.load(f)
    cases = defaultdict(dict)                             # (history, version, group) -> {case: (outcome, conversation)}
    with open(os.path.join(folder, 'replays.csv'), newline='') as f:
        for r in csv.DictReader(f):
            if r['granularity'] not in ('per_case', 'per_case_rerun'): continue
            cases[r['history'], r['version'], r['case_group']][r['case_id']] = (int(r['outcome']), r['conversation'])
    return H, cases


def code_time(v): return v.get('commit_date_iso') or v.get('result_date_iso') or ''


def declared_untouched(decl, group, named_groups, groups):
    """Does the declaration say that the outcomes on this group will not change?  None: nothing was said."""
    code = decl.get('code', 'none'); scope = [g for g in (decl.get('scope_groups') or []) if g in groups]
    if code == 'none': return None
    if code == 'no_change': return (not scope) or group in scope
    if code == 'touches_named': return group not in named_groups
    return bool(scope) and group not in scope             # improves/restores/touches_some/regress_ok: other groups only


def declaration_right(decl, ch):
    """ch: {group: (changed, gained, lost, k_old, k_new, n, changed_ids)}.  PREREG.md section 4."""
    code = decl.get('code', 'none'); S = [g for g in (decl.get('scope_groups') or []) if g in ch] or list(ch)
    tot = lambda i: sum(ch[g][i] for g in S)
    if code == 'no_change': return tot(0) == 0
    if code == 'touches_named':
        named = set(decl.get('named_cases') or []); every = set().union(*(ch[g][6] for g in ch))
        return every == (named & set().union(*(ch[g][7] for g in ch)))
    if code == 'touches_some': return 0 < tot(0) < tot(5) / 2
    if code in ('improves', 'restores'): return tot(4) > tot(3)
    if code == 'regress_ok': return tot(4) <= tot(3)
    return None


GID = {}
def gid(g): return GID.setdefault(g, len(GID) + 1)


def main(folder, petta, library, ledger_path, strict='', kinds=''):
    assert kinds in ('', 'off', 'by-kind'), kinds
    H, cases = load(folder); strict = strict == 'strict'
    steps = []
    H = [h for h in H if h['in_experiment3']]
    for hi, h in enumerate(H):
        vs = sorted([v for v in h['versions'] if v['in_experiment3']], key=lambda v: v['step']); byname = {v['version']: v for v in vs}
        groups = sorted({g for (hh, vv, g) in cases if hh == h['history'] and vv in byname} - set(h['exclude_groups']))
        if not groups or len(vs) < 2: continue            # totals only, or one version: not taken through (PREREG 2)
        common = {g: set.intersection(*[set(cases[h['history'], v['version'], g]) for v in vs]) for g in groups}
        h['_no_shared'] = [g for g in groups if not common[g]]; groups = [g for g in groups if common[g]]   # no case in every version
        if not groups: continue
        v0 = vs[0]; base = {g: float(np.mean([cases[h['history'], v0['version'], g][c][0] for c in common[g]])) for g in groups}
        c = h.get('contract') or {}
        lines = ((c.get('per_group') or [c]) + (c.get('also') or [])) if c else []
        explicit = {}
        for x in lines:
            for g in (groups if x['group'] not in groups else [x['group']]): explicit[g] = x['pass_line_k'] / x['of_n']
        frm = (c.get('applies_from_step') or 0) if c else 0
        h['_base'], h['_explicit'] = base, explicit
        for v in vs[1:]:
            written = bool(explicit) and v['step'] >= frm
            steps.append(dict(h=h, hi=hi, w=v, v=byname[v['parent']], groups=groups, common=common,
                              theta=explicit if written else base, written=written))
    steps.sort(key=lambda s: (code_time(s['w']), s['hi'], s['w']['step']))
    sv = lambda s, x: f"h{s['hi']}-{x['step']}"           # names the library can take

    # what each step did, and whether its declaration was right; a declaration made once enters the record once
    decl = {}
    for s in steps:
        h, w, v = s['h'], s['w'], s['v']; ch = {}
        for g in s['groups']:
            C = sorted(s['common'][g]); a, b = cases[h['history'], v['version'], g], cases[h['history'], w['version'], g]
            diff = {c for c in C if a[c][0] != b[c][0]}
            ch[g] = (len(diff), sum(b[c][0] > a[c][0] for c in C), sum(b[c][0] < a[c][0] for c in C), sum(a[c][0] for c in C), sum(b[c][0] for c in C), len(C), diff, set(C))
        s['ch'], s['right'] = ch, declaration_right(w['declared'], ch)
        if s['right'] is not None:
            key = (w['declared'].get('source'), w['commit'], w['flags'], w['declared'].get('code')); s['key'] = key
            t, r, hs = decl.get(key, (w.get('result_date_iso') or '', True, set()))
            decl[key] = (min(t, w.get('result_date_iso') or t) or t, r and s['right'], hs | {h['history']})

    todo, meta = [], []
    for j, s in enumerate(steps):
        h, w, v = s['h'], s['w'], s['v']; t_code = code_time(w)
        rec = [int(r) for (t, r, _) in decl.values() if t and t_code and t < t_code]
        r_t, n_t = sum(rec), len(rec); s['record'] = (r_t, n_t)
        worth = f'(Counted {r_t} {n_t})'
        if kinds and n_t:
            per = defaultdict(lambda: defaultdict(lambda: [0, 0]))        # kind -> history -> right, total
            for key, (t, r, hs) in decl.items():
                if t and t_code and t < t_code: x = per[key[3].replace('_', '-')][min(hs)]; x[0] += int(r); x[1] += 1
            table = ' '.join(f"({k} ({' '.join(f'({a} {b})' for _, (a, b) in sorted(H1.items()))}))" for k, H1 in sorted(per.items()))
            worth = f"(Truth_Declared {w['declared'].get('code', 'none').replace('_', '-')} ({table}))"
        t_v = v.get('result_date_iso') or ''
        s['parent_on_record'] = on = (not strict) or bool(t_v and t_code and t_v < t_code)
        named = {g for g in s['groups'] for c in (w['declared'].get('named_cases') or []) if c in s['common'][g]}
        for g in s['groups']:
            old = cases[h['history'], v['version'], g]; C = sorted(s['common'][g])
            k_old, n = sum(old[c][0] for c in C), len(C)
            convs = sorted({old[c][1] for c in C if old[c][1]})
            un = declared_untouched(w['declared'], g, named, s['groups']); s.setdefault('untouched', {})[g] = un
            K, P = f'k{j}g{gid(g)}', f'pass{gid(g)}'
            said = lambda S: [f"(Sentence ((Implication (Reports (As {sv(s, v)} {S})) (As {sv(s, v)} {S})) {worth}) (declarations-{j}))",
                              f"(Sentence ((Implication (Being {sv(s, w)}) (Reports (As {sv(s, v)} {S}))) (stv 1.0 1.0)) (said-{j}))"] if (un and n_t) else []
            # (a) is the pass line still known to be met?  The pass line is over these cases, all of them run: confidence 1
            th = round(float(s['theta'][g]), 6)
            kb = [f'(Contract {K} {th})'] + ([f"(Sentence ((Implication (Being {sv(s, v)}) (Passes {K})) (stv {k_old / n!r} 1.0)) (replay-{j}))"] if on else []) + said(f'(Passes {K})')
            todo.append((kb, f"(Implication (Being {sv(s, w)}) (Knows {K}))")); meta.append(('knows', j, g))
            # (b) the pass rate of the new version: every case counted, and counted by conversation
            for mode in (('plain', 'by-conversation') if len(convs) > 1 else ('plain',)):
                if mode == 'plain': ke, ne = k_old, n
                else: ke, ne = by_conversation([np.array([old[c][0] for c in C if old[c][1] == x], float) for x in convs])
                kb = ([sentence(being(sv(s, v), P), ke, ne, f'record-{j}')] if on else []) + said(P)
                todo.append((kb or [f"(Sentence ((Implication (Being {sv(s, v)}) nothing-{j}) (stv 0.5 0.0)) (empty-{j}))"], being(sv(s, w), P))); meta.append(('rate', j, g, mode, ke, ne, on))

    L, book = Library(petta, library), Ledger(ledger_path)
    if kinds == 'by-kind': L.text += '\n!(add-atom &self (SelfPLN.Option declarations-by-kind))\n'
    answers = L.ask(todo, depth=100)

    # forecasts first ...
    ids = []
    for (kind, j, g, *rest), a in zip(meta, answers):
        s = steps[j]; h, w = s['h'], s['w']; common = dict(history=h['history'], group=g, step=w['step'], version=w['version'], change=h['history'])
        if kind == 'knows':
            ids.append(book.commit('e3-wp4', 'library-contract', sv(s, w), f"knows {g}", a and a.truth, a.evidence if a else [], 0,
                                   declarations_on_record=s['record'][1], right_on_record=s['record'][0], declared_untouched=s['untouched'][g],
                                   pass_line=round(float(s['theta'][g]), 6), pass_line_written=s['written'], parent_on_record=s['parent_on_record'], **common))
        else:
            mode, ke, ne, on = rest
            for method, T in ((f'library/{mode}', a and a.truth), (f'one-record/{mode}', tv.count(ke, ne) if on else None), (f'new-record/{mode}', (.5, 0.))):
                ids.append(book.commit('e3-wp4', method, sv(s, w), f"rate {g}", T and [float(x) for x in T], (a.evidence if a else []) if method.startswith('library') else [], 0, **common))
    # ... then outcomes
    it = iter(ids)
    for (kind, j, g, *rest) in meta:
        s = steps[j]; ch = s['ch'][g]; k_new, n = ch[4], ch[5]
        if kind == 'knows':
            book.settle(next(it), int(k_new >= s['theta'][g] * n - 1e-9), 1, 'full replay: 1 if the pass line is met')
        else:
            mode = rest[0]; b = cases[s['h']['history'], s['w']['version'], g]; C = sorted(s['common'][g])
            if mode == 'plain': ko, no = k_new, n
            else:
                convs = sorted({b[c][1] for c in C}); ko, no = by_conversation([np.array([b[c][0] for c in C if b[c][1] == x], float) for x in convs])
            for _ in range(3): book.settle(next(it), round(ko), max(1, round(no)), f'full replay, {mode}')
    report(steps, decl, book, L)


def report(steps, decl, book, L):
    rows = book.settled(); F = {(r['history'], r['version'], r['group']): r for r in rows if r['method'] == 'library-contract'}
    hs = sorted({s['h']['history'] for s in steps})
    print(f"{len(steps)} steps in {len(hs)} histories with per-case outcomes; {sum(len(s['groups']) for s in steps)} pass-line questions; "
          f"results of the version made from on record at {sum(s['parent_on_record'] for s in steps)} steps\n")
    print('Step by step (line: the pass line as a rate; margin: the version made from, less the line; on record: declarations right of those on record)')
    print(f"   {'history':30s} {'version':22s} {'declared':14s} {'on record':>10s} {'group':16s} {'before':>11s} {'after':>11s} {'line':>5s} {'margin':>6s}  {'library':8s} replay")
    margin_h = {s['h']['history'] for s in steps for g in s['groups'] if s['ch'][g][3] / s['ch'][g][5] - s['theta'][g] > 1e-9}
    pol = defaultdict(lambda: defaultdict(int)); per_h = defaultdict(lambda: defaultdict(int))
    for s in steps:
        h, w = s['h'], s['w']; need = lib = dec = False; lib_skip = dec_skip = True
        for g in s['groups']:
            r = F[h['history'], w['version'], g]; ch = s['ch'][g]; th = s['theta'][g]
            ok = r['k'] == 1; known = r['truth'] is not None; m = ch[3] / ch[5] - th
            need |= not ok; lib_skip &= known; dec_skip &= bool(s['untouched'][g])
            print(f"   {h['history'][:30]:30s} {w['version'][:22]:22s} {w['declared'].get('code', 'none')[:14]:14s} {s['record'][0]:3d} of {s['record'][1]:3d} {g[:16]:16s} {ch[3]:4d} of {ch[5]:4d} {ch[4]:4d} of {ch[5]:4d} {th:5.2f} {m:6.2f}  {'known' if known else 'replay':8s} {'meets the line' if ok else 'BELOW the line'}")
        s['need'], s['lib_skip'] = need, lib_skip
        for name, skip in (('always replay', False), ('never replay', True), ('replay when the declaration says a case of the line is touched', dec_skip), ('library (Contract rule, declarations as reports)', lib_skip)):
            for P in (pol[name], per_h[name, h['history']]):
                P['steps'] += 1; P['rejected'] += need; P['skipped'] += skip; P['slips'] += skip and need
                if h['history'] in margin_h: P['m_steps'] += 1; P['m_saved'] += skip and not need; P['m_not_needed'] += not need
    print('\nPolicies against the full replays.  slip: no replay asked for, and the full replay puts the version below the line.')
    print(f"   {'policy':64s} {'steps':>5s} {'below':>5s} {'slips':>5s} {'no replay':>9s}   histories with margin: replays saved / steps (not needed)")
    for name, P in pol.items():
        print(f"   {name:64s} {P['steps']:5d} {P['rejected']:5d} {P['slips']:5d} {P['skipped']:9d}   {P['m_saved']:3d} of {P['m_steps']:3d} ({P['m_not_needed']})")
    P = pol['library (Contract rule, declarations as reports)']
    print(f"\nPass line 1, no version slips through: {'PASS' if P['slips'] == 0 else 'FAIL'} ({P['slips']} slips in {P['steps']} steps)")
    print(f"Pass line 2, at least a third of the replays not needed, histories with margin: {'PASS' if P['m_steps'] and P['m_saved'] * 3 >= P['m_steps'] else 'FAIL'} "
          f"({P['m_saved']} of {P['m_steps']} steps in {len(margin_h)} histories with margin; {P['m_not_needed']} of them were in fact not needed)")
    print('\n   by history (library):  history  steps  below  slips  no replay')
    for (name, hh), Q in sorted(per_h.items()):
        if name.startswith('library'): print(f"      {hh:36s} {Q['steps']:3d} {Q['rejected']:3d} {Q['slips']:3d} {Q['skipped']:3d}{'   margin' if hh in margin_h else ''}")

    print('\nForecasts of the new version\'s rate on each group, scored against the replay (holds: share of 90% intervals that held)')
    show([r for r in rows if r['method'] != 'library-contract'], within='history')

    # what declarations are worth
    D = list(decl.values()); k, n = sum(int(r) for _, r, _ in D), len(D)
    print(f"\nDeclarations: {n} distinct declarations with an outcome ({'FEWER than twenty' if n < 20 else 'twenty or more'}), {k} right; in {len({x for _, _, H in D for x in H})} histories")
    if n:
        G = sorted({min(H) for _, _, H in D})
        ke, ne = by_conversation([np.array([int(r) for _, r, H in D if min(H) == y], float) for y in G]) if len(G) > 1 else (k, n)
        law = '(Implication (Reports declared) declared)'
        A = L.ask([([sentence(law, k, n, 'declarations-1')], law), ([sentence(law, ke, ne, 'declarations-1')], law)])
        for what, a in zip((f'every declaration counted ({k} of {n})', f'counted by history, A.8 ({ke} of {ne}, {len(G)} histories)'), A):
            lo, hi = tv.interval(a.truth)
            print(f"   {what:56s} truth ({a.truth[0]:.3f} {a.truth[1]:.3f})  credence {tv.mean(a.truth):.2f}  90% interval [{lo:.2f}, {hi:.2f}]  width {hi - lo:.2f}  {'within 0.3' if hi - lo <= .3 else 'WIDER than 0.3'}")
        by = defaultdict(list)
        for s in steps:
            if s.get('key') and s['key'] not in by.get('_seen', []): by.setdefault('_seen', []).append(s['key']); by[s['w']['declared'].get('code')].append(int(decl[s['key']][1]))
        for code, x in sorted((c, x) for c, x in by.items() if c != '_seen'): print(f"      {code:16s} {sum(x)} of {len(x)} right")


if __name__ == '__main__':
    if len(sys.argv) < 5: sys.exit(__doc__)
    main(*sys.argv[1:7])
