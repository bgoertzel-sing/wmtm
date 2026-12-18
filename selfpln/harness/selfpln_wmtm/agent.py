"""An agent's working memory that can be copied.

Wraps the WMTM code of a checkout so that one agent is one folder: to copy the agent is to copy the folder, to change it
is to write its flags file.  The reasoner is off, there is no LLM, and the clock is set by hand, so a copy that is not
changed behaves exactly as the original does.  Nothing is written to the checkout.
"""
import json, os, random, re, shutil, subprocess, sys, tempfile, time

GENERATOR = 'reports/t-2026-11-13-wmtm-spread-seed-default/tools/gen_journal.py'      # the WMTM team's own, synthetic
RAM = '/dev/shm' if os.path.isdir('/dev/shm') else None

# The changes tried in the pilot.  Each is one entry of the flags file, on top of the defaults.
CHANGES = {
    'spread-add-0': dict(recall_spread_add_pct=0), 'spread-add-25': dict(recall_spread_add_pct=25),
    'spread-fallback-25': dict(recall_spread_fallback_pct=25), 'spread-fallback-50': dict(recall_spread_fallback_pct=50),
    'spread-seeds-all': dict(recall_spread_seeds='all'), 'recall-budget-5': dict(recall_budget=5),
    'recall-budget-20': dict(recall_budget=20), 'relevance-floor-0': dict(recall_relevance_floor=0.0),
    'max-items-8': dict(context_max_items=8), 'min-request-items-2': dict(context_min_request_items=2),
    'context-rank-off': dict(context_rank=False), 'bounded-stimulus-on': dict(bounded_stimulus=True),
    'usefulness-signal-on': dict(usefulness_signal=True), 'request-item-off': dict(request_item=False)}


def setup(repo):
    """Import WMTM from a checkout, with a clock set by us and without its background workers.  Once per process."""
    global CLOCK, WMTM, WMTMConfig, PettaJournal
    sys.dont_write_bytecode = True
    CLOCK = [0.0]; time.time = lambda: CLOCK[0]
    sys.path.insert(0, repo)
    for k in list(os.environ):
        if k.startswith('WMTM_'): del os.environ[k]                # environment variables would override the flags file
    from wmtm.api import WMTM, WMTMConfig
    from wmtm.journal import PettaJournal
    import wmtm.parse_cache, wmtm.pc_shadow
    for module, names in ((wmtm.pc_shadow, ('maybe_launch', 'maybe_launch_raw')), (wmtm.parse_cache, ('maybe_feed',))):
        for n in names:
            if hasattr(module, n): setattr(module, n, lambda *a, **k: None)


def conversation(repo, seed):
    """A journal and 120 user turns: the generator's 30, then 90 that come back to the same ten topics, some often and some
    rarely.  `needed` lists, for each topic, the notes that the generator marks as useful for it."""
    folder = tempfile.mkdtemp(dir=RAM)
    subprocess.run([sys.executable, '-B', os.path.join(repo, GENERATOR), '--out', folder, '--seed', str(seed)], check=True, stdout=subprocess.DEVNULL)
    with open(folder + '/turns.json') as f: T = json.load(f)
    with open(folder + '/labels.json') as f: labels = json.load(f)['labels']
    with open(folder + '/journal.metta') as f: journal = f.read()
    shutil.rmtree(folder)
    first, R, more, needed = T['turns'][:30], random.Random(seed * 7 + 1), [], {}
    q2 = {t['topic']: t['q'] for t in first if t['kind'] == 'Q2'}; q1 = {t['topic']: t['q'] for t in first if t['kind'] == 'Q1'}
    while len(more) < 90:
        k = (min(int(R.paretovariate(1.0)) - 1, 9) + seed) % 10
        more.append(dict(topic=k, q=R.choice((q2[k], q1[k]))))
        for _ in range(R.choice((0, 1, 1, 2))): more.append(dict(topic=k, q='consequence then, what follows next'))
    for note, l in labels.items():
        if l['useful']: needed.setdefault(l['topic'], []).append(note)
    return dict(journal=journal, now=float(T['fixed_now']), turns=first + more[:90], ask=q2, needed=needed)


class Agent:
    def __init__(self, conv, folder=None):
        self.conv, new = conv, folder is None
        self.folder = folder or tempfile.mkdtemp(prefix='wmtm_', dir=RAM)
        if new:
            os.makedirs(self.folder + '/_journal'); CLOCK[0] = conv['now']
            with open(PettaJournal(self.folder + '/_journal').path, 'w') as f: f.write(conv['journal'])
            self.set_flags({})
        os.environ['JOURNAL_DIR'] = self.folder + '/_journal'
        self.mem = WMTM(WMTMConfig(state_dir=self.folder, journal=PettaJournal(self.folder + '/_journal'), reasoner='off', use_pln=False))

    def set_flags(self, flags):
        """WMTM reads this file again on every cycle, so the change takes effect on the next turn."""
        with open(self.folder + '/_wmtm_flags.json', 'w') as f: json.dump(flags, f)

    def copy(self, flags=None):
        folder = tempfile.mkdtemp(prefix='wmtm_', dir=RAM); shutil.copytree(self.folder, folder, dirs_exist_ok=True)
        c = Agent(self.conv, folder)
        if flags is not None: c.set_flags(flags)
        return c

    def turn(self, i, message=None, shift=0.0):
        """One user turn.  Returns the ids of the notes put before the LLM, without the recent-focus section."""
        q = self.conv['turns'][i]['q'] if message is None else message
        CLOCK[0] = self.conv['now'] + 60.0 * i + shift; self.mem._ensure_store_ready()
        self.mem.observe({'user': q, 'assistant': None}); text = self.mem.context_for(q); self.mem.save(); shown = []
        for line in (text or '').splitlines()[1:]:
            if '[recent focus]' in line: break
            m = re.search(r'from=(\S+)', line)
            if m: shown.append(m.group(1).split(',')[0])
        return shown

    def ask_copy(self, i, message=None, flags=None):
        """What would be shown on turn i, for this message, under these flags?  Finds out from a copy."""
        c = self.copy(flags); shown = c.turn(i, message); c.close(); return shown

    def store(self): return sorted(it.id for it in self.mem.orchestrator.store.get_active_set())

    def close(self): self.mem.close(); shutil.rmtree(self.folder, ignore_errors=True)
