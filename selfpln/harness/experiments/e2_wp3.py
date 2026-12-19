#!/usr/bin/env python3
"""WP3 (document 6.2, Experiment 2): the library's remembering law against every rival, pre-registered in results/wp3/PREREG.md.

    python3 experiments/e2_wp3.py synthetic RUNS_WP3 PETTA LIBRARY OUT_JSON           (collect.py --wp3 conversations)
    python3 experiments/e2_wp3.py real E2_ASKED_A PETTA LIBRARY OUT_JSON              (WP1-real rule-A stretches, THIN)

100 halvings by conversation (rng 20261219): everything fitted (laws, rates, the logistic of rival a) on the learning half,
scored on the test half.  Margins law - rival per conversation, every conversation equal (primary, A.8) and every case
equal (plain), with 95% intervals from 2000 resamples of conversations (rng 20261220).  OUT_JSON: counts and rates only.
Differences from Ben's e2_time.py: the 3-turn step of the chain rival is learned on the learning half (Ben: all
conversations); counts enter the library through by_unit (= e2_time.by_conversation, empty conversations dropped).
"""
import argparse, glob, gzip, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from selfpln_wmtm import truth as tv, wp3
from selfpln_wmtm.by_unit import by_unit
from selfpln_wmtm.ledger import holds as within
from selfpln_wmtm.library import Library, being, sentence

STEP, LAGS, FLAGS = 3, (3, 15, 30, 60), ('context-rank-off', 'spread-fallback-50', 'spread-seeds-all')
TAG = {'context-rank-off': 'cro', 'spread-fallback-50': 'sf50', 'spread-seeds-all': 'ssa'}
cat = lambda L: np.concatenate([np.asarray(x).ravel() for x in L]) if len(L) else np.array([])
mf = lambda v, fb: float(np.mean(v)) if np.size(v) else fb


def load_synthetic(folder):
    from collect import load
    X, Z, S, CH, GR, names = [], [], [], [], [], []
    for r in load(folder):
        cols = [(k, q, n) for k in sorted(r['needed']) for q, n in enumerate(r['needed'][k])]; T = sorted(r['asked'])
        assert T[0] == 30 and len(T) == 30 and 'sti' in r, 'not a collect.py --wp3 conversation'
        X.append(np.array([[n in r['asked'][i][k] for k, q, n in cols] for i in T]))
        Z.append(np.array([[n in r['store'][i - 1] for k, q, n in cols] for i in T]))
        S.append(np.array([[r['sti'][i][k][q] for k, q, n in cols] for i in T], float))
        CH.append({w: {L: (X[-1][0], np.array([n in r['asked_running'][w][30 + L][k] for k, q, n in cols])) for L in LAGS} for w in FLAGS})
        GR.append(np.array([k for k, q, n in cols])); names.append(f"seed-{r['seed']}")
    return dict(X=X, Z=Z, S=S, CH=CH, groups=GR, names=names)


def load_real(folder):
    X, Z, GR, names = [], [], [], []
    for p in sorted(glob.glob(folder + '/s-*.json.gz')):
        with gzip.open(p, 'rt') as f: R = json.load(f)
        if not R['pairs']: continue
        T = sorted(R['asked'], key=int)
        X.append(np.array([R['asked'][t] for t in T], bool)); Z.append(np.array([R['store_has'][t] for t in T], bool))
        GR.append(np.arange(X[-1].shape[1])); names.append(R['stretch'])           # no topics: every pair is its own group
    return dict(X=X, Z=Z, S=None, CH=None, groups=GR, names=names)


def main():
    p = argparse.ArgumentParser(); [p.add_argument(a) for a in ('kind', 'data', 'petta', 'library', 'out')]
    p.add_argument('--splits', type=int, default=100); o = p.parse_args(); t0 = time.time()
    D = load_synthetic(o.data) if o.kind == 'synthetic' else load_real(o.data)
    X, Z, S, CH, GR = D['X'], D['Z'], D['S'], D['CH'], D['groups']; G = len(X)
    rng = np.random.default_rng(20261219); H = []
    for _ in range(o.splits): m = rng.permutation(G); H.append((m[:G // 2], m[G // 2:]))
    later = lambda d, yes, j: X[j][d:][X[j][:-d] == yes]
    Q, ix = [], {}
    def ask(key, groups, stmt, s):
        k, n = by_unit([g for g in groups if np.size(g)]); law = being('v0', stmt)
        if n > 0: ix[key] = len(Q); Q.append(([sentence(law, k, n, f'asked-{s}')], law))
    for s, (A, B) in enumerate(H):
        for L in LAGS:
            for yes in (True, False):
                M = 'came-up' if yes else '(Not came-up)'; a = cat([later(L // STEP, yes, j) for j in A])
                ask(('eff', s, L, yes), [later(L // STEP, yes, j) for j in A], f'(Implication {M} later-{L})', s)
                if a.size: ix[('raw', s, L, yes)] = len(Q); Q.append(([sentence(being('v0', f'(Implication {M} later-{L})'), int(a.sum()), a.size, f'asked-{s}')], being('v0', f'(Implication {M} later-{L})')))
                if CH:
                    for w in FLAGS: ask(('chg', s, w, L, yes), [CH[j][w][L][1][CH[j][w][L][0] == yes] for j in A], f'(Implication {M} later-{L}-{TAG[w]})', s)
    ans = Library(o.petta, o.library).ask(Q)
    Tget = lambda key: (lambda a: a.truth if a is not None and a.truth is not None else None)(ans[ix[key]]) if key in ix else None
    cannot = {}
    def Tm(key, fb):
        T = Tget(key)
        if T is None: cannot[str(key[0])] = cannot.get(str(key[0]), 0) + 1; return fb
        return tv.mean(T)

    # ---- laws: how often the 90% intervals hold on the test half
    held = {}
    for s, (A, B) in enumerate(H):
        for L in LAGS:
            for yes in (True, False):
                bg = [later(L // STEP, yes, j) for j in B]; b = cat(bg); kb, nb = by_unit([g for g in bg if g.size])
                e, r = Tget(('eff', s, L, yes)), Tget(('raw', s, L, yes)); h = held.setdefault(f'{L}-{"yes" if yes else "no"}', [[], []])
                if e is not None and round(nb): h[0].append(bool(within(e, round(kb), round(nb))))
                if r is not None and b.size: h[1].append(bool(within(r, int(b.sum()), b.size)))
    holds = {k: dict(by_conversation=mf(v[0], None), every_case=mf(v[1], None), splits=[len(v[0]), len(v[1])]) for k, v in held.items()}
    held_bc = float(np.mean([x for v in held.values() for x in v[0]]))

    # ---- single notes, 60 turns ahead
    d = 60 // STEP; names_m = ['law (library)', 'law (plain rates, Ben)', 'base rate', 'in store now', '3-turn chain'] + (['(a) STI logistic'] if S else [])
    SC = {m: {j: [] for j in range(G)} for m in names_m}; fits = []
    for s, (A, B) in enumerate(H):
        base = mf(cat([X[j] for j in A]), .5)
        st = {m: mf(cat([X[j][d:][Z[j][:-d] == m] for j in A]), base) for m in (True, False)}
        y, n = (mf(cat([later(d, m, j) for j in A]), base) for m in (True, False)); step = mf(cat([later(1, True, j) for j in A]), base)
        ly, ln = Tm(('eff', s, 60, True), base), Tm(('eff', s, 60, False), base)
        if S: b = wp3.logistic_fit(cat([S[j][:-d] for j in A]), cat([X[j][d:] for j in A]).astype(bool)); fits.append(b)
        for j in B:
            now, after, had = X[j][:-d].ravel(), X[j][d:].ravel(), Z[j][:-d].ravel()
            P = [np.where(now, ly, ln), np.where(now, y, n), np.full(now.size, base), np.where(had, st[True], st[False]), np.where(now, step**d, n)]
            if S: P.append(wp3.logistic_predict(b, S[j][:-d].ravel()))
            for m, pr in zip(names_m, P): SC[m][j].append(wp3.per_case_log(pr, after))
    SC = {m: {j: np.concatenate(v) for j, v in SC[m].items() if v} for m in SC}
    brng = np.random.default_rng(20261220)
    score = {m: dict(by_conversation=float(np.mean([v.mean() for v in SC[m].values()])), plain=float(cat(list(SC[m].values())).mean())) for m in names_m}
    margins = wp3.margin_table(SC, 'law (library)', names_m[1:], brng)

    # ---- (b) after a stated change of flags
    change = {}
    if CH:
        for w in FLAGS:
            for L in LAGS:
                sc = {m: {j: [] for j in range(G)} for m in ('change law (library)', 'default law, change ignored', 'base rate under the change')}
                for s, (A, B) in enumerate(H):
                    bw = mf(cat([CH[j][w][L][1] for j in A]), .5)
                    cy, cn = Tm(('chg', s, w, L, True), bw), Tm(('chg', s, w, L, False), bw)
                    dy, dn = Tm(('eff', s, L, True), bw), Tm(('eff', s, L, False), bw)
                    for j in B:
                        now, after = CH[j][w][L]
                        for m, pr in zip(sc, (wp3.change_forecast(now, cy, cn), wp3.change_forecast(now, dy, dn), np.full(now.size, bw))): sc[m][j].append(wp3.per_case_log(pr, after))
                sc = {m: {j: np.concatenate(v) for j, v in sc[m].items() if v} for m in sc}
                change[f'{w} {L}'] = dict(score={m: float(np.mean([v.mean() for v in sc[m].values()])) for m in sc},
                                          margins=wp3.margin_table(sc, 'change law (library)', list(sc)[1:], brng))

    # ---- (c) forecasts of later forecasts: "in 15 turns I shall still be sure"
    d5 = 15 // STEP; qs, outs, gs = [], [], []; scc = {m: {j: [] for j in range(G)} for m in ('sure forecast (library)', 'base rate of sure', 'in store now')}; sure_splits = 0
    for s, (A, B) in enumerate(H):
        T60 = Tget(('eff', s, 60, True)); sure60 = T60 is not None and bool(wp3.sure(T60)); sure_splits += sure60
        p15 = Tm(('eff', s, 15, True), 0.); bs = mf(cat([X[j][d5:] for j in A]), 0.) * sure60
        st = {m: mf(cat([X[j][d5:][Z[j][:-d5] == m] for j in A]), bs) * sure60 for m in (True, False)}
        for j in B:
            now, out, had = X[j][:-d5].ravel(), X[j][d5:].ravel() & sure60, Z[j][:-d5].ravel()
            q = wp3.sure_forecast(now, sure60, p15); qs.append(q); outs.append(out); gs.append(np.full(q.size, j))
            for m, pr in zip(scc, (q, np.full(q.size, bs), np.where(had, st[True], st[False]))): scc[m][j].append(wp3.per_case_log(pr, out))
    calib = wp3.calibration(cat(qs), cat(outs).astype(bool), cat(gs).astype(int)); calib['splits_sure'] = int(sure_splits)
    scc = {m: {j: np.concatenate(v) for j, v in scc[m].items() if v} for m in scc}
    sure_tab = dict(score={m: float(np.mean([v.mean() for v in scc[m].values()])) for m in scc}, margins=wp3.margin_table(scc, 'sure forecast (library)', list(scc)[1:], brng))

    # ---- (d) consult the journal when the agent does not know it would recall a note
    pols = ('not known (library law-3)', 'always', 'a needed note not in store', 'never'); LU = {m: {j: np.zeros(3) for j in range(G)} for m in pols}
    for s, (A, B) in enumerate(H):
        Ty, Tn = Tget(('eff', s, 3, True)), Tget(('eff', s, 3, False))
        ky, kn = (T is not None and tv.know(T) > .8 for T in (Ty, Tn))
        for j in B:
            for r in range(1, X[j].shape[0]):
                known = np.where(X[j][r - 1], ky, kn)
                for k in np.unique(GR[j]):
                    c = GR[j] == k; came, need = int(X[j][r, c].sum()), int(c.sum())
                    for m, look in zip(pols, (not known[c].all(), True, not Z[j][r, c].all(), False)):
                        LU[m][j] += (look, (need - came) if look else 0, need - came)
    look = {}
    Gs = sorted(LU[pols[0]]); idx = brng.integers(0, len(Gs), (2000, len(Gs)))
    for m in pols:
        a = np.array([LU[m][j] for j in Gs]); per = np.array([x[1] / x[0] if x[0] else np.nan for x in a])
        bc = np.array([np.nanmean(per[i]) if np.isfinite(per[i]).any() else np.nan for i in idx]); pl = a[idx, 1].sum(1) / np.maximum(a[idx, 0].sum(1), 1)
        look[m] = dict(lookups=int(a[:, 0].sum()), found=int(a[:, 1].sum()), missed=int(a[:, 2].sum()),
                       found_per_lookup_plain=float(a[:, 1].sum() / max(a[:, 0].sum(), 1)), found_per_lookup_plain_ci=[float(np.nanpercentile(pl, 2.5)), float(np.nanpercentile(pl, 97.5))],
                       found_per_lookup_by_conversation=float(np.nanmean(per)) if np.isfinite(per).any() else None,
                       found_per_lookup_by_conversation_ci=[float(np.nanpercentile(bc, 2.5)), float(np.nanpercentile(bc, 97.5))] if np.isfinite(bc).any() else None,
                       share_of_missed_found=float(a[:, 1].sum() / max(a[:, 2].sum(), 1)))

    RIV = [m for m in margins if m != 'law (plain rates, Ben)']   # PREREG 4: Ben's plain-rate law is printed beside the law, not a rival
    passes = dict(beats_every_rival=all(margins[m]['by_conversation_ci'][0] > 0 for m in RIV), holds_085=held_bc >= .85,
                  beats_incl_ben_plain=all(v['by_conversation_ci'][0] > 0 for v in margins.values()),
                  still_sure_within_10=None if not calib['claims'] else abs(calib['by_conversation'] - calib['said_by_conversation']) <= .10)
    passes['passes_6_2'] = bool(passes['beats_every_rival'] and passes['holds_085'] and passes['still_sure_within_10'])
    res = dict(kind=o.kind, thin=o.kind == 'real', conversations=D['names'], splits=o.splits, questions=len(Q), cannot_say=cannot,
               holds=holds, held_by_conversation=held_bc, single_note_60=dict(score=score, margins=margins),
               logistic_fits=dict(b0_mean=float(np.mean([b[0] for b in fits])), b1_mean=float(np.mean([b[1] for b in fits]))) if fits else None,
               change=change, still_sure=dict(calibration=calib, **sure_tab), lookup=look, passes=passes, seconds=round(time.time() - t0))
    json.dump(res, open(o.out, 'w'), indent=1)
    f = lambda m: f"{m['by_conversation']:+.3f} [{m['by_conversation_ci'][0]:+.3f}, {m['by_conversation_ci'][1]:+.3f}]   plain {m['plain']:+.3f} [{m['plain_ci'][0]:+.3f}, {m['plain_ci'][1]:+.3f}]"
    print(f"{o.kind}{' (THIN baseline)' if o.kind == 'real' else ''}: {G} conversations, {o.splits} halvings, {len(Q)} library questions")
    print(f'laws: 90% intervals hold, counted by conversation: {held_bc:.3f}')
    print('single notes, 60 turns: mean log score (by conversation / plain); margin law - rival, 95% conversation-resampled')
    for m in names_m: print(f"   {m:28s} {score[m]['by_conversation']:.3f} / {score[m]['plain']:.3f}   " + (f(margins[m]) if m in margins else ''))
    for k, v in change.items(): print(f'   (b) {k:24s} ' + '   '.join(f'vs {m}: ' + f(x) for m, x in v['margins'].items()))
    print(f'   (c) still sure in 15 turns: {calib}'); [print(f'       vs {m}: ' + f(x)) for m, x in sure_tab['margins'].items()]
    for m, v in look.items(): print(f"   (d) {m:28s} lookups {v['lookups']} found {v['found']} of {v['missed']} missed; per lookup {v['found_per_lookup_by_conversation']} (by conv) {v['found_per_lookup_plain']:.3f} (plain)")
    print('passes:', passes, f'took {res["seconds"]} s')


if __name__ == '__main__': main()
