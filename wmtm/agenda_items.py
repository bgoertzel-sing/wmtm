"""Agenda atoms as typed WMTM items, closure state, and credit() wages (t-2026-12-22-omega-collapse-t3).

Behind the flag ``agenda_items`` (env WMTM_AGENDA_ITEMS), default off.  Interface: docs/drive-items.md.
Item types follow the omega-collapse agenda atoms (omega_collapse/memgoal/agenda.py); ``Link`` there is a
link kind here.  The WMTMItem dataclass is unchanged: agenda data lives in an AgendaIndex next to the store.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

TYPES = ("Proposal", "OpenQuestion", "Objection", "Prediction", "DeadEnd")
LINK_KINDS = ("about", "objects", "predicts", "connects", "answers", "meets", "abandons")
# closing link kind -> the target type it closes
CLOSES = {"answers": "OpenQuestion", "meets": "Objection", "abandons": "Proposal"}
STORE_PREFIX = "agenda:"
DEFAULT_CAP = 5.0          # max STI credit per item per round
DEFAULT_CEILING = 100.0    # credit never lifts STI above this


def store_id(item_id: str) -> str:
    return item_id if item_id.startswith(STORE_PREFIX) else STORE_PREFIX + item_id


@dataclass
class AgendaItem:
    item_id: str
    type: str
    text: str
    speaker: str = ""
    round: int = 0
    turn: int = 0
    status: str = "open"
    closed_by: Optional[str] = None
    closed_round: Optional[int] = None
    close_reason: str = ""
    links: list = field(default_factory=list)     # [(kind, target_id)]

    def to_dict(self) -> dict:
        d = dict(self.__dict__)
        d["links"] = [list(x) for x in self.links]
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "AgendaItem":
        d = dict(d)
        d["links"] = [tuple(x) for x in d.get("links", [])]
        return cls(**d)


class AgendaIndex:
    """Typed agenda items with links and open/closed state, mirrored into a WMTMStore."""

    def __init__(self, store=None, initial_sti: float = 1.0):
        self.store = store
        self.initial_sti = initial_sti
        self.items: dict[str, AgendaItem] = {}

    def add(self, item_id, type, text, speaker="", round=0, turn=0, links=()):
        if type not in TYPES:
            raise ValueError(f"agenda type {type!r} not in {TYPES}")
        if item_id in self.items:
            return self.items[item_id]
        it = AgendaItem(item_id, type, text, speaker, round, turn)
        self.items[item_id] = it
        if self.store is not None:
            self.store.admit(store_id(item_id), f"({type} {item_id}) {text}", source_type="derived",
                             initial_sti=self.initial_sti, provenance={"agenda_type": type, "speaker": speaker})
        for kind, tgt in links:
            self.link(item_id, kind, tgt, round=round)
        # links pointing at this item that were added before it existed
        for other in self.items.values():
            for kind, tgt in other.links:
                if tgt == item_id and kind in CLOSES:
                    self._maybe_close(other.item_id, kind, item_id, other.round)
                if tgt == item_id and kind == "connects" and ("connects", other.item_id) not in it.links:
                    it.links.append(("connects", other.item_id))   # connects is stored both ways, also when added first
        return it

    def link(self, src, kind, tgt, round=0):
        if kind not in LINK_KINDS:
            raise ValueError(f"link kind {kind!r} not in {LINK_KINDS}")
        s = self.items[src]
        if (kind, tgt) not in s.links:
            s.links.append((kind, tgt))
        if kind == "connects" and tgt in self.items and ("connects", src) not in self.items[tgt].links:
            self.items[tgt].links.append(("connects", src))
        if kind in CLOSES:
            self._maybe_close(src, kind, tgt, round)

    def _maybe_close(self, src, kind, tgt, round):
        t = self.items.get(tgt)
        if t is not None and t.type == CLOSES[kind]:
            self.close(tgt, by=src, round=round, reason=kind)

    def close(self, item_id, by=None, round=None, reason=""):
        it = self.items[item_id]
        if it.status == "closed":
            return False
        it.status, it.closed_by, it.closed_round, it.close_reason = "closed", by, round, reason
        return True

    def open_items(self, type=None):
        return [i for i in self.items.values() if i.status == "open" and (type is None or i.type == type)]

    def to_dict(self):
        return {k: v.to_dict() for k, v in self.items.items()}

    def load(self, d):
        self.items = {k: AgendaItem.from_dict(v) for k, v in (d or {}).items()}


def wage(need_before: float, need_after: float, gain: float = 1.0) -> float:
    """Outcome-linked wage: gain x (fall of the need) if it fell, else 0 (a miss)."""
    if not (math.isfinite(need_before) and math.isfinite(need_after)):
        return 0.0
    fall = need_before - need_after
    return gain * fall if fall > 0 else 0.0


class Creditor:
    """credit(): bounded STI boost + record_use, or record_miss.  Tracks per-item per-round totals."""

    def __init__(self, store, utility, cap: float = DEFAULT_CAP, ceiling: float = DEFAULT_CEILING):
        self.store, self.utility = store, utility
        self.cap, self.ceiling = float(cap), float(ceiling)
        self._given: dict[tuple, float] = {}

    def to_list(self):
        return [[k[0], k[1], v] for k, v in self._given.items()]

    def load_list(self, rows):
        self._given = {}
        for r in rows or ():
            try:
                self._given[(r[0], r[1])] = float(r[2])
            except (TypeError, ValueError, IndexError):
                pass

    def credit(self, item_ids, amount, round=None) -> dict:
        amount = float(amount)
        if not math.isfinite(amount):
            raise ValueError(f"credit amount must be finite, got {amount!r}")
        tick = self.store._tick
        rnd = tick if round is None else round
        out = {"boosted": {}, "used": [], "missed": [], "skipped": []}
        for raw in dict.fromkeys(item_ids):            # dedupe, keep order
            iid = raw if raw in self.store else store_id(raw)
            item = self.store.get(iid)
            if item is None:
                out["skipped"].append(raw)
                continue
            if amount > 0:
                key = (iid, rnd)
                room = min(self.cap - self._given.get(key, 0.0), self.ceiling - item.attention.sti)
                b = max(0.0, min(amount, room))
                if b > 0:
                    item.attention.boost(b)
                    self._given[key] = self._given.get(key, 0.0) + b
                out["boosted"][iid] = b
                self.utility.record_use(iid, tick)
                out["used"].append(iid)
            else:
                self.utility.record_miss(iid, tick)
                out["missed"].append(iid)
        # forget totals of past rounds (bounded memory)
        if len(self._given) > 4096:
            self._given = {k: v for k, v in self._given.items() if k[1] == rnd}
        return out
