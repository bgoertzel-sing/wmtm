#!/usr/bin/env python3
"""WP10.  Watching the live agent (Experiment 9, first stage).  Started by hand; reads only copies; nobody acts on it.

    python3 watch.py forecast REPO PETTA LIBRARY COPY NEW_FLAGS MESSAGES LEDGER [--name SWITCH] [--n 40]
    python3 watch.py settle   REPO COPY NEW_FLAGS AFTER LEDGER --name SWITCH [--m 60]
    python3 watch.py detach   <one of the above>          # same, detached: new session, nice 19, idle I/O, memory cap

COPY      a copy of a state folder (_wmtm_state.json, _wmtm_flags.json, _journal/), taken before the switch.  Refused if
          it is the live memory folder.  Never written: every turn runs in a /dev/shm copy of it.
NEW_FLAGS a JSON object with the flags the switch sets.
MESSAGES  JSONL {ts, text}: the last user messages before the switch (the newest n are used).
AFTER     JSONL {ts, text}: the messages after the switch (the observation period; first m used).

forecast: for each skill of the fixed list, old record = the skill on the old flags over the n asked messages,
side by side = how often old and new flags agree on it; the library is asked (Crossing) for the skill under the new
flags, and the forecast is committed to the hash-chained ledger before any outcome exists.
settle:   replays the m messages after the switch on the new flags and settles each forecast with k of m.
Outputs hold counts and rates only, never text of notes or messages.
"""
import argparse, json, os, resource, shutil, subprocess, sys, tempfile, time
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'); sys.path.insert(0, H)

LIVE = ('/protocosmo2/iter-port/repos/memory',)           # live memory folders: never read
def _fresh(b, t, hours=24):
    """a note written in the hours before the message is shown (ids ep-note-YYYYmmddTHHMMSSZ carry their time)."""
    import calendar, re, time as _t
    for x in b:
        m = re.match(r'ep-note-(\d{8}T\d{6})Z', x)
        if m and 0 <= t - calendar.timegm(_t.strptime(m.group(1), '%Y%m%dT%H%M%S')) <= hours * 3600: return True
    return False


SKILLS = {                                                # the fixed list (label-free, checkable by machine); f(block, old block, t)
    'some-shown':  lambda b, o, t: len(b) > 0,            # at least one note is put before the model
    'fresh-shown': lambda b, o, t: _fresh(b, t),          # a note of the last 24 h is shown
    'same-block':  lambda b, o, t: set(b) == set(o),      # shows what the old flags would have shown (trivially n on old)
    'top-kept':    lambda b, o, t: not o or o[0] in b,    # the first note of the old block is still shown (trivially n on old)
    'no-outdated': lambda b, o, t: _no_outdated(b),       # no statement that the new flags correct is in the shown text
}
# The order's list (Do 1) as far as it is computable on real turns.  Needed notes per message come from a labels file
# (label_watch.py, WP1 freeze label.py rule A/B on the agent's reply).  Cases as in harness skills.py:
#   in-view      one case per (message, needed note): the note is in the block
#   some-needed  one case per message with needed notes: at least one of them is in the block
# half-on-subject (no topic labels for real notes) and remembering at 60 turns (needs 60 settled turns) are not computable.
LABELLED = {
    'in-view':     lambda b, nd: [x in b for x in nd],
    'some-needed': lambda b, nd: [any(x in b for x in nd)] if nd else [],
}
def needed(path, idx):
    if not path: return None
    L = json.load(open(path))['needed']; return [L[i] for i in idx]


class Block(list):
    """note ids shown on a turn, with the shown text kept in memory only (never written out)."""
    def __init__(self, ids, text): super().__init__(ids); self.text = text


def step(a, q, t):
    """as RealAgent._step, but keeps the text of the block too (for no-outdated)."""
    import re
    from selfpln_wmtm import agent as ag
    ag.CLOCK[0] = t; a.mem._ensure_store_ready()
    a.mem.observe({'user': q, 'assistant': None}); text = a.mem.context_for(q) or ''; a.mem.save()
    shown, keep = [], []
    for line in text.splitlines()[1:]:
        if '[recent focus]' in line: break
        keep.append(line); m = re.search(r'from=(\S+)', line)
        if m: shown.append(m.group(1).split(',')[0])
    return Block(shown, '\n'.join(keep))


OUTDATED = []                                             # statements the new flags correct (text in memory only)


def _norm(x):
    from wmtm import corrections_v3 as c3
    return c3._n(x).strip(' .~')


def outdated(a, real, new, m):
    """the statements that a copy on the new flags removes as corrected, read from an unchanged copy's journal."""
    from wmtm.semparse_sentence import sentences
    t = real._epoch(m['ts']); b = a.copy(new); b._step(m['text'], t); c = a.copy({}); c._step(m['text'], t)
    cl = {x.id: x for x in (c.mem._journal_clusters or [])}; out = []
    for r in (b.mem.correction_log or []):
        if r.get('reason') == 'skipped-ambiguous': continue
        x = cl.get(r.get('cluster')); ss = sentences(x.event_note) if x is not None and x.event_note else []
        if isinstance(r.get('stmt'), int) and r['stmt'] < len(ss):
            v = _norm(ss[r['stmt']])
            if len(v) >= 12: out.append(v)               # short statements would match by chance
    b.close(); c.close(); return out


def _no_outdated(b):
    txt = _norm(getattr(b, 'text', ''))
    return not any(v in txt for v in OUTDATED)


SWIPL = '/home/openclaw/research-agent/projects/omegaclaw/local/swipl-9.3.36/bin'
if os.path.isdir(SWIPL) and SWIPL not in os.environ.get('PATH', ''): os.environ['PATH'] = SWIPL + os.pathsep + os.environ.get('PATH', '')
MEM_MB, TIME_S = 6000, 6 * 3600


def peak_mb():
    """peak resident memory (MB) of this process and of its children (swipl), as the kernel counted it."""
    r = resource.getrusage; return dict(peak_mb_self=r(resource.RUSAGE_SELF).ru_maxrss >> 10, peak_mb_children=r(resource.RUSAGE_CHILDREN).ru_maxrss >> 10)


def refuse_live(path):
    p = os.path.realpath(path)
    if any(x in p for x in LIVE): sys.exit(f'refused: {p} is a live folder; give a copy')
    for f in ('_wmtm_state.json', '_wmtm_flags.json'):
        if not os.path.exists(os.path.join(p, f)): sys.exit(f'refused: {p} has no {f}')


def msgs(path, k, newest):
    M = [json.loads(l) for l in open(path) if l.strip()]
    return M[-k:] if newest else M[:k]


def msg_idx(path, k, newest):
    n = sum(1 for l in open(path) if l.strip()); return list(range(max(0, n - k), n)) if newest else list(range(min(k, n)))


def agent(repo, copy):
    from selfpln_wmtm import agent as ag, real
    real.setup(repo); flags = json.load(open(copy + '/_wmtm_flags.json'))
    conv = dict(stretch=copy, name='watch', turns=[], gap=[], frozen_flags=flags, now=0.0, ask={}, needed={})
    folder = tempfile.mkdtemp(prefix='wmtmw_', dir=ag.RAM); shutil.copytree(copy, folder, dirs_exist_ok=True)
    a = real.RealAgent(conv, folder); a.base_flags = dict(flags, **real.OVERRIDES); a.set_flags({})
    return a, real


def blocks(a, real, M, flags):
    """block shown for each message, each asked on its own copy (the state does not move on)."""
    out = []
    for m in M:
        b = a.copy(flags); out.append(step(b, m['text'], real._epoch(m['ts']))); b.close()
    return out


def forecast(o):
    refuse_live(o.copy)                                   # before any import that could open files
    from selfpln_wmtm.library import Library, being, holds, link
    from selfpln_wmtm.ledger import Ledger
    new = json.load(open(o.new_flags)); M = msgs(o.messages, o.n, True)
    a, real = agent(o.repo, o.copy); t0 = time.perf_counter()
    global OUTDATED; OUTDATED = outdated(a, real, new, M[-1])
    old = blocks(a, real, M, {}); nw = blocks(a, real, M, new); a.close()
    Q, rows = [], []
    for s, f in SKILLS.items():
        T = [real._epoch(m['ts']) for m in M]
        ko = sum(f(b, b, t) for b, t in zip(old, T)); same = sum(f(x, y, t) == f(y, y, t) for x, y, t in zip(nw, old, T)); n = len(M)
        Q.append(([holds('old', s, ko, n, 'old-1'), link('new', 'old', s, same, n, 'side-1')], being('new', s)))
        kn = sum(f(x, x, t) for x, t in zip(nw, T))           # new holds (check only: direction of the change)
        rows.append(dict(skill=s, old_k=ko, same=same, n=n, new_k=kn))
    ND = needed(o.labels, msg_idx(o.messages, o.n, True)); skipped = []
    for s, f in (LABELLED.items() if ND is not None else []):
        co = [c for b, nd in zip(old, ND) for c in f(b, nd)]; cn = [c for b, nd in zip(nw, ND) for c in f(b, nd)]; n = len(co)
        if not n: skipped.append(s); continue                # no cases: nothing to forecast
        ko, same, kn = sum(co), sum(x == y for x, y in zip(cn, co)), sum(cn)
        Q.append(([holds('old', s, ko, n, 'old-1'), link('new', 'old', s, same, n, 'side-1')], being('new', s)))
        rows.append(dict(skill=s, old_k=ko, same=same, n=n, new_k=kn))
    A = Library(o.petta, o.library).ask(Q); L = Ledger(o.ledger); res = []
    for r, x in zip(rows, A):
        T = x and x.truth
        i = L.commit('wp10-watch', 'Crossing', o.name, r['skill'], T, evidence=['old-1', 'side-1'], switch=o.name,
                     new_flags=sorted(new), **{k: r[k] for k in ('old_k', 'same', 'n')})
        res.append(dict(r, id=i, truth=T))
    print(json.dumps(dict(switch=o.name, seconds=round(time.perf_counter() - t0), n_outdated=len(OUTDATED), forecasts=res, no_cases=skipped, **peak_mb())))


def settle(o):
    refuse_live(o.copy)                                   # before any import that could open files
    from selfpln_wmtm.ledger import Ledger
    new = json.load(open(o.new_flags)); M = msgs(o.after, o.m, False)
    a, real = agent(o.repo, o.copy); t0 = time.perf_counter(); global OUTDATED; OUTDATED = outdated(a, real, new, M[0]); b = a.copy(new); old, nw, T = [], [], []
    for m in M:                                           # both lives go on through the observation period
        t = real._epoch(m['ts']); T.append(t); old.append(step(a, m['text'], t)); nw.append(step(b, m['text'], t))
    a.close(); b.close(); L = Ledger(o.ledger); res = []; ND = needed(o.labels, msg_idx(o.after, o.m, False))
    for i, f in L.forecasts.items():
        if f.get('switch') != o.name or i in L.outcomes: continue
        q = f['question']
        if q in LABELLED:
            if ND is None: continue                          # no labels given: leave open
            c = [x for bl, nd in zip(nw, ND) for x in LABELLED[q](bl, nd)]; k, n = sum(c), len(c)
            if not n: res.append(dict(id=i, skill=q, k=0, n=0, open='no cases in the observation period')); continue
        else:
            k, n = sum(SKILLS[q](x, y, t) for x, y, t in zip(nw, old, T)), len(M)
        L.settle(i, k, n, 'replay of the observation period on a copy'); res.append(dict(id=i, skill=q, k=k, n=n))
    print(json.dumps(dict(switch=o.name, seconds=round(time.perf_counter() - t0), n_outdated=len(OUTDATED), outcomes=res, **peak_mb())))


def detach(argv):
    def limits():
        os.setsid(); os.nice(19); resource.setrlimit(resource.RLIMIT_AS, (MEM_MB << 20, resource.RLIM_INFINITY))
    log = open(os.path.join(tempfile.gettempdir(), f'wp10_watch_{os.getpid()}.log'), 'w')
    pre = ['ionice', '-c', '3'] if shutil.which('ionice') else []
    p = subprocess.Popen(pre + ['timeout', str(TIME_S), sys.executable, os.path.abspath(__file__)] + argv,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, preexec_fn=limits, close_fds=True)
    print(json.dumps(dict(pid=p.pid, log=log.name)))     # never waits


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'detach': return detach(sys.argv[2:])
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('forecast'); [f.add_argument(x) for x in ('repo', 'petta', 'library', 'copy', 'new_flags', 'messages', 'ledger')]
    f.add_argument('--name', default='switch'); f.add_argument('--n', type=int, default=40); f.add_argument('--labels')
    s = sub.add_parser('settle'); [s.add_argument(x) for x in ('repo', 'copy', 'new_flags', 'after', 'ledger')]
    s.add_argument('--name', required=True); s.add_argument('--m', type=int, default=60); s.add_argument('--labels')
    o = p.parse_args(); (forecast if o.cmd == 'forecast' else settle)(o)


if __name__ == '__main__': main()
