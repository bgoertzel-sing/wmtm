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

# WP2: one more change, tried only on conversations with probe pairs (conversation(..., probes=True)), where it should matter.
PROBE_CHANGES = {'statement-corrections-on': dict(statement_corrections=True)}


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


def conversation(repo, seed, probes=False):
    """A journal and 120 user turns: the generator's 30, then 90 that come back to the same ten topics, some often and some
    rarely.  `needed` lists, for each topic, the notes that the generator marks as useful for it; `topic_of` gives the topic of
    every note (None for background).  With probes=True (WP2), one probe pair per topic is added: see add_probes."""
    folder = tempfile.mkdtemp(dir=RAM)
    subprocess.run([sys.executable, '-B', os.path.join(repo, GENERATOR), '--out', folder, '--seed', str(seed)], check=True, stdout=subprocess.DEVNULL)
    with open(folder + '/turns.json') as f: T = json.load(f)
    with open(folder + '/labels.json') as f: L = json.load(f); labels, keywords = L['labels'], L['topics']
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
    topic_of, pairs = {note: l['topic'] for note, l in labels.items()}, []
    if probes: journal, pairs = add_probes(journal, keywords, seed)
    for old, new, t in pairs: topic_of[old] = topic_of[new] = t
    return dict(journal=journal, now=float(T['fixed_now']), turns=first + more[:90], ask=q2, needed=needed, topic_of=topic_of, probes=pairs)


def add_probes(journal, keywords, seed):
    """WP2, for the skill no-outdated.  For each topic, two notes are put into the journal one right after the other: the
    first says that "the <keyword> review is on <date>", the second gives another date for the same thing.  The second
    corrects the first in the form that E-07 (wmtm/corrections.py, flag statement_corrections) recognises: same subject and
    preposition, a date, the next note.  Neither is linked to anything or counted as needed.  Returns the new journal and
    the pairs (outdated note, correcting note, topic)."""
    R, blocks = random.Random(seed * 11 + 3), re.split(r'(?<=\n)(?=;;; BEGIN MemoryCluster )', journal)
    stamp, taken, pairs = re.search(r'\(ClusterOpenedAt \S+ (\S+)\)', journal).group(1), set(re.findall(r'MemoryCluster (\S+)', journal)), []
    def block(cid, text):
        return (f';;; BEGIN MemoryCluster {cid}\n(MemoryCluster {cid})\n(SchemaVersion {cid} medium-memory-v1)\n(ClusterType {cid} Episode)\n'
                f'(ClusterSource {cid} synthetic)\n(ClusterOpenedAt {cid} {stamp})\n(Contains {cid} ev-{cid})\n(ObservedEvent ev-{cid})\n'
                f'(About {cid} journal)\n(EventNote ev-{cid} "{text}")\n;;; END MemoryCluster {cid}\n')
    def new_id():
        while True:
            cid = 'syn-%010x' % R.getrandbits(40)
            if cid not in taken: taken.add(cid); return cid
    for t, kws in enumerate(keywords):
        kw, (d1, d2) = R.choice(kws), R.sample(['2027-%02d-%02d' % (m, d) for m in range(1, 13) for d in (4, 11, 18, 25)], 2)
        old, new = new_id(), new_id(); pairs.append((old, new, t))
        blocks.insert(R.randint(0, len(blocks)), block(old, f'the {kw} review is on {d1}.') + block(new, f'the {kw} review is on {d2}.'))
    return ''.join(blocks), pairs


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


# ------------------------------------------------------------------------------------------------- WP7: two lives
BLOCK = re.compile(r';;; BEGIN MemoryCluster (\S+)\n.*?;;; END MemoryCluster \1\n', re.S)
OPENED = re.compile(r'\(ClusterOpenedAt \S+ (\S+)\)')


def notes(text):
    """The notes of a journal, in the order in which they are written: a list of (id, block).  The journal has to consist of
    MemoryCluster blocks and nothing else, and no id may occur twice; otherwise ValueError."""
    out, pos, seen = [], 0, set()
    for m in BLOCK.finditer(text):
        if text[pos:m.start()].strip(): raise ValueError(f'text between notes before {m.group(1)}')
        if m.group(1) in seen: raise ValueError(f'note {m.group(1)} occurs twice')
        seen.add(m.group(1)); out.append((m.group(1), m.group(0))); pos = m.end()
    if text[pos:].strip(): raise ValueError('text after the last note')
    return out


def opened(block):
    """When a note was written (ClusterOpenedAt, ISO 8601 in UTC, so that the strings sort as the times do)."""
    return OPENED.search(block).group(1)


def merge_journals(ja, jb):
    """The union of two journals in order of time, each note once.  The notes of the first keep their order; each note that
    only the second has is put in by its time (after the first's notes of the same time), and the second's own notes keep
    their order among themselves.  A note with the same id and the same text in both is one note, kept once.  Two different
    notes under one id are two notes: WMTM makes the ids of the notes it writes itself from the time (journal.py,
    _unique_cluster_id), unique only within one journal, so two copies that write at the same time can give one id to
    different notes.  The second's note then gets the next free id by WMTM's own rule (<id>-2, <id>-3, ...), in its block and
    wherever the second's own notes refer to it.  For two journals that are the same, the result is the first, unchanged."""
    A, B = notes(ja), notes(jb); first = dict(A); taken = set(first) | {cid for cid, _ in B}; rename = {}
    for cid, block in B:
        if cid in first and first[cid] != block:
            n = 2
            while f'{cid}-{n}' in taken: n += 1
            rename[cid] = f'{cid}-{n}'; taken.add(rename[cid])
    def renamed(block):
        for old, new in rename.items(): block = re.sub(re.escape(old) + r'(?![\w-])', new, block)
        return block
    only = [(rename.get(cid, cid), renamed(block)) for cid, block in B if cid not in first or first[cid] != block]; out, i, j = [], 0, 0
    while i < len(A) or j < len(only):
        if j == len(only) or (i < len(A) and opened(A[i][1]) <= opened(only[j][1])): out.append(A[i]); i += 1
        else: out.append(only[j]); j += 1
    return ''.join(block for _, block in out)


def journal_text(agent):
    with open(PettaJournal(agent.folder + '/_journal').path) as f: return f.read()


def merge(a, b, store='a'):
    """WP7.  The agent that two agents with a common past become when they are merged.  Its journal is the union of theirs in
    order of time, each note once (merge_journals).  store='a' or 'b': it starts with the state (store, utilities, cycle) and
    flags of that agent; store=None: with an empty store, and the flags of a, which must then be b's as well.  a and b are not
    touched.  For an unchanged copy b of a, merge(a, b) is an agent identical to a (tests/test_harness.py)."""
    journal = merge_journals(journal_text(a), journal_text(b))
    if store in ('a', 'b'):
        keep = a if store == 'a' else b; folder = tempfile.mkdtemp(prefix='wmtm_', dir=RAM)
        shutil.copytree(keep.folder, folder, dirs_exist_ok=True)
        with open(PettaJournal(folder + '/_journal').path, 'w') as f: f.write(journal)
        return Agent(keep.conv, folder)
    if store is not None: raise ValueError(store)
    with open(a.folder + '/_wmtm_flags.json') as f: flags = json.load(f)
    with open(b.folder + '/_wmtm_flags.json') as f:
        if json.load(f) != flags: raise ValueError('the two have different flags; say whose store, and so whose flags, to keep')
    folder = tempfile.mkdtemp(prefix='wmtm_', dir=RAM); os.makedirs(folder + '/_journal')
    with open(PettaJournal(folder + '/_journal').path, 'w') as f: f.write(journal)
    with open(folder + '/_wmtm_flags.json', 'w') as f: json.dump(flags, f)
    return Agent(a.conv, folder)
