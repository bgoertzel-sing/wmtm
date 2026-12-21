"""G1 replay falsifier: five WMTM-state need sensors (t-2026-12-21-omega-collapse-g1-replay-falsifier).

Each sensor is a pure function over one agent's WMTM store snapshot and returns a deficit in [0, 1].
The design was fixed on 2026-12-21 at 22:35, before any replay, and is not tuned afterwards.
- A cycle is one context_for by the agent. An item's speaker and round are parsed from "[round N] SPK: text".
- Two items unify (link) when they share at least one token from RecallBridge._tokenize, WMTM's own keyword matcher.
- Open atoms are questions and objections. The regexes are copied from omega-collapse
  tools/sensor_replay/units.py (credit) so that wmtm does not depend on omega-collapse.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from wmtm.recall_bridge import RecallBridge

NOVEL_WINDOW = 10      # cycles
RECENT_OWN = 5         # the agent's last own items
TOP_FRAC = 0.10        # top-STI set = top 10% of residents (at least 1)
CLOSURE_AGE = 6        # cycles until an open item carries its full weight

_LINE = re.compile(r"^\[round (\d+)\] ([^:]+):\s*(.*)$", re.S)
_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_OBJ = re.compile(
    r"^(but|however|yet|still|no[,.!]|wait|hold on)\b|"
    r"\b(i disagree|disagree with|that'?s wrong|you'?re wrong|not convinced|i doubt|"
    r"objection|i object|that can'?t be right|that doesn'?t hold|flawed|i'm not sure that)\b", re.I)


def tokens(text: str) -> set[str]:
    return RecallBridge._tokenize(text or "")


def parse(content: str):
    """Return (round, speaker, text), or (None, None, content) if the line is not an utterance."""
    m = _LINE.match((content or "").strip())
    return (int(m.group(1)), m.group(2).strip(), m.group(3)) if m else (None, None, content or "")


def _sents(t):
    return [s.strip().strip('"\u201c\u201d').strip() for s in _SPLIT.split(t) if s.strip()]


def open_atoms(text: str) -> list[str]:
    s = _sents(text or "")
    return [x for x in s if len(x.split()) >= 4 and (x.endswith("?") or _OBJ.search(x))]


@dataclass
class Snap:
    """One WMTM item as the sensors see it."""
    iid: str
    content: str
    sti: float
    lti: float
    admit_cycle: int          # the agent's cycle when the item was first seen resident
    rnd: int | None = None
    speaker: str | None = None
    text: str = ""
    toks: set = field(default_factory=set)

    @classmethod
    def make(cls, iid, content, sti, lti, admit_cycle):
        r, sp, tx = parse(content)
        return cls(iid, content, float(sti), float(lti), int(admit_cycle), r, sp, tx, tokens(tx))


def _clip(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else float(x)


def novelty(items: list[Snap], cycle: int) -> float:
    tot = sum(max(i.sti, 0) for i in items)
    if tot <= 0:
        return 1.0
    new_mass = 0.0
    for i in items:
        if cycle - i.admit_cycle < NOVEL_WINDOW:
            older = [o for o in items if o.admit_cycle < i.admit_cycle]
            if not any(i.toks & o.toks for o in older):
                new_mass += max(i.sti, 0)
    return _clip(1 - new_mass / tot)


def _own_recent(items, agent):
    own = [i for i in items if i.speaker == agent and i.rnd is not None]
    return sorted(own, key=lambda i: (i.rnd, i.admit_cycle))[-RECENT_OWN:]


def relatedness(items: list[Snap], agent: str) -> float:
    own = _own_recent(items, agent)
    if not own:
        return 1.0
    k = max(1, int(len(items) * TOP_FRAC))
    top = sorted(items, key=lambda i: -i.sti)[:k]
    linked = sum(1 for a in own if any(a.toks & t.toks for t in top if t.iid != a.iid))
    return _clip(1 - linked / len(own))


def uptake(items: list[Snap], agent: str, sti_before_others: dict) -> float:
    """sti_before_others: STI of each item just before the other agents' turns were written (flush/observe)."""
    own = _own_recent(items, agent)
    if not own:
        return 1.0
    gained = sum(1 for a in own if a.iid in sti_before_others and a.sti > sti_before_others[a.iid] + 1e-9)
    return _clip(1 - gained / len(own))


def closure(items: list[Snap], cycle: int) -> float:
    tot = sum(max(i.sti, 0) for i in items)
    if tot <= 0:
        return 0.0
    mass = 0.0
    for i in items:
        if i.rnd is None or not open_atoms(i.text):
            continue
        answered = any(o.rnd is not None and o.rnd > i.rnd and o.speaker != i.speaker and (o.toks & i.toks)
                       for o in items)
        if not answered:
            mass += max(i.sti, 0) * min((cycle - i.admit_cycle) / CLOSURE_AGE, 1.0)
    return _clip(mass / tot)


def coverage(items: list[Snap]) -> float:
    tl = sum(max(i.lti, 0) for i in items)
    if tl <= 0 or not items:
        return 0.0
    s = sorted(i.sti for i in items)
    med = s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2
    return _clip(sum(max(i.lti, 0) for i in items if i.sti < med) / tl)


def all_needs(items, agent, cycle, sti_before_others):
    return {"novelty": novelty(items, cycle), "relatedness": relatedness(items, agent),
            "uptake": uptake(items, agent, sti_before_others), "closure": closure(items, cycle),
            "coverage": coverage(items)}
