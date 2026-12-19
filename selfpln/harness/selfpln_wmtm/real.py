"""Real conversations: a frozen stretch of the live agent (t-2026-12-18-selfpln-wp1-freeze) run as a copyable Agent.

Each stretch folder holds state/ (start state + flags in force), journal/journal.metta (byte prefix), gap_turns.jsonl
(real user turns between the snapshot and the stretch start, replayed first) and messages.jsonl (the 120 turns).
The copy lives in /dev/shm.  Reasoner off, no LLM, no channels: the flags that reach outside the copy are switched off
(OVERRIDES, recorded in the pre-registration) and the clock, including the journal's datetime.now, follows each turn's ts.
"""
import calendar, datetime as _dt, json, os, shutil, tempfile, types
from . import agent as ag

OVERRIDES = dict(reasoner='off', goalchainer=False, pc_shadow=False, semparse_feed=False, speaker_link=False,
                 llm_env_file='', goal_requests_dir='', goal_v2_python='', swipl_bin='', parse_role='task',
                 parse_live_dir='')   # review 1: frozen flag names a live directory (1117-1124); inert here, now overridden


def _epoch(ts): return float(calendar.timegm(_dt.datetime.strptime(ts[:19], '%Y-%m-%dT%H:%M:%S').timetuple()))


def setup(repo):
    ag.setup(repo)
    for k in list(os.environ):
        if k.startswith('ITER_'): del os.environ[k]                 # no request source, no channel root
    import wmtm.journal as J

    class _Clock(_dt.datetime):
        @classmethod
        def now(cls, tz=None): return _dt.datetime.fromtimestamp(ag.CLOCK[0], tz or _dt.timezone.utc)
    J.datetime = types.SimpleNamespace(datetime=_Clock, timezone=_dt.timezone)


def _read(path): return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def conversation_real(stretch):
    """-> conv dict for RealAgent.  `needed` is filled by the caller from the labels population."""
    msgs, gap = _read(stretch + '/messages.jsonl'), _read(stretch + '/gap_turns.jsonl')
    turns = [dict(q=m['text'], t=_epoch(m['ts']), record_id=m['record_id']) for m in msgs]
    gapt = [dict(q=m['text'], t=_epoch(m['ts'])) for m in gap]
    with open(stretch + '/state/_wmtm_flags.json') as f: flags = json.load(f)
    return dict(stretch=stretch, name=os.path.basename(stretch), turns=turns, gap=gapt, frozen_flags=flags,
                now=(gapt or turns)[0]['t'] - 60.0, ask={}, needed={})


class RealAgent(ag.Agent):
    def __init__(self, conv, folder=None):
        new = folder is None
        if new:
            folder = tempfile.mkdtemp(prefix='wmtmr_', dir=ag.RAM); s = conv['stretch']
            shutil.copy(s + '/state/_wmtm_state.json', folder + '/_wmtm_state.json')
            os.makedirs(folder + '/_journal'); shutil.copy(s + '/journal/journal.metta', folder + '/_journal/journal.metta')
            fl = dict(conv['frozen_flags'], **OVERRIDES, parse_budget_dir=folder + '/_parse_budget')
            with open(folder + '/_wmtm_flags.json', 'w') as f: json.dump(fl, f)
            ag.CLOCK[0] = conv['now']
        self.base_flags = None
        super().__init__(conv, folder)
        with open(self.folder + '/_wmtm_flags.json') as f: self.base_flags = json.load(f)

    def set_flags(self, flags):
        """A change is one entry on top of the frozen flags + overrides (never replaces them)."""
        base = self.base_flags if self.base_flags is not None else {}
        with open(self.folder + '/_wmtm_flags.json', 'w') as f:
            json.dump(dict(base, **flags, parse_budget_dir=self.folder + '/_parse_budget', **OVERRIDES), f)

    def copy(self, flags=None):
        folder = tempfile.mkdtemp(prefix='wmtmr_', dir=ag.RAM); shutil.copytree(self.folder, folder, dirs_exist_ok=True)
        c = RealAgent(self.conv, folder); c.base_flags = self.base_flags
        c.set_flags(flags or {})        # always: parse_budget_dir must point into this copy, never into its parent
        return c

    def _step(self, q, t):
        import re
        ag.CLOCK[0] = t; self.mem._ensure_store_ready()
        self.mem.observe({'user': q, 'assistant': None}); text = self.mem.context_for(q); self.mem.save(); shown = []
        for line in (text or '').splitlines()[1:]:
            if '[recent focus]' in line: break
            m = re.search(r'from=(\S+)', line)
            if m: shown.append(m.group(1).split(',')[0])
        return shown

    def replay_gap(self, limit=None):
        for g in self.conv['gap'][:limit]: self._step(g['q'], g['t'])

    def turn(self, i, message=None, shift=0.0):
        T = self.conv['turns'][i]
        return self._step(T['q'] if message is None else message, T['t'] + shift)
