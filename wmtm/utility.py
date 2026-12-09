"""UtilityTracker: records use/miss events and computes utility scores.

Tracks how often WMTM items are actually used (accessed for inference,
recall, or response generation) vs. how many cycles they survive unused.
This feeds into the ForgettingPolicy for age-based eviction decisions.

M-02 (design s3.5 / s12.1; t-2026-11-30-wmtm-m02-usefulness), behind the runtime flag usefulness_signal
(default off).  With the flag on (the tracker's `cfg` is a usefulness_cfg() dict):
  - display is counted apart from use: record_shown() bumps shown_count (weight utility_display_weight,
    default 0) and marks the item relevant for that tick; it never touches use_count / last_use_tick;
  - use stays record_use() (response echo) and record_inferred_from() (reasoned from, now with its tick);
  - tick() counts a miss only for items relevant this tick (shown or matched by recall: mark_relevant())
    and not used or inferred from in it; items that were never relevant accrue no misses;
  - the score adds recency decay and the design's age term (s3.5 "uses * recency_decay + age_penalty"):
        uses_w  = use_count * 2.0 * 0.5 ** ((now - last_use_tick) / half_life)
                + inferred_from_count * 1.5 * 0.5 ** ((now - last_inferred_tick) / half_life)
        utility = max(0, uses_w + shown_count * w_display - miss_count * 0.3 - total_ticks_alive * age_penalty)
With the flag off (cfg None) every method behaves exactly as before M-02, and to_dict() emits the same keys.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

DEFAULT_DISPLAY_WEIGHT = 0.0     # M-02: display is not use (proposed default; a decision for Ben / andy)
DEFAULT_HALF_LIFE = 20.0         # M-02: ticks; s10 promotion_survival_cycles 20, writeback_survival_cycles 10
DEFAULT_AGE_PENALTY = 0.02       # M-02: per tick alive; 50 ticks (s10 max_age) = -1.0, half of one fresh use

# M-02 fields persisted only when non-zero, so a flag-off snapshot keeps its pre-M-02 shape.
_EXTRA_FIELDS = ("shown_count", "last_shown_tick", "last_inferred_tick", "relevant_tick", "shown_pending",
                 "start_credit")


def _num(raw, default: float) -> float:
    try:
        v = float(raw)
        return v if v == v and v not in (float("inf"), float("-inf")) else default
    except (TypeError, ValueError):
        return default


def usefulness_cfg(cfg) -> Optional[dict]:
    """Resolved runtime config (or {}) -> M-02 settings, or None when usefulness_signal is off."""
    from .runtime_config import SPEC

    def get(key):
        return cfg[key] if cfg and key in cfg else SPEC[key][2]

    if not get("usefulness_signal"):
        return None
    hl = _num(get("utility_half_life"), DEFAULT_HALF_LIFE)
    return {
        "display_weight": _num(get("utility_display_weight"), DEFAULT_DISPLAY_WEIGHT),
        "half_life": hl if hl > 0 else DEFAULT_HALF_LIFE,
        "age_penalty": max(_num(get("utility_age_penalty"), DEFAULT_AGE_PENALTY), 0.0),
    }

from .item import WMTMItem
from .store import WMTMStore


@dataclass
class UtilityRecord:
    """Per-item utility tracking record."""
    item_id: str
    use_count: int = 0
    miss_count: int = 0  # cycles where item was active but not used
    last_use_tick: int = 0
    total_ticks_alive: int = 0
    inferred_from_count: int = 0  # how many derived items came from this
    # M-02 (usefulness_signal on only; stay 0 with the flag off)
    shown_count: int = 0          # turns the item was displayed in the context block
    last_shown_tick: int = 0
    last_inferred_tick: int = 0   # tick of the last record_inferred_from
    relevant_tick: int = -1       # last tick the item was relevant (shown or matched by recall)
    shown_pending: bool = False   # shown, not yet judged: settled at the next user turn (when an echo can land)
    start_credit: float = 0.0     # derived_start_utility given at admission (0 = off); misses erode it like any score

    def score(self, current_tick: int, ucfg: Optional[dict]) -> float:
        """Utility at current_tick.  ucfg None (flag off) -> utility_score, unchanged."""
        if ucfg is None:
            return self.utility_score
        hl = ucfg["half_life"]

        def decay(last):
            return 0.5 ** (max(current_tick - last, 0) / hl)

        uses = self.use_count * 2.0 * decay(self.last_use_tick) if self.use_count else 0.0
        inf = self.inferred_from_count * 1.5 * decay(self.last_inferred_tick) if self.inferred_from_count else 0.0
        raw = (self.start_credit + uses + inf + self.shown_count * ucfg["display_weight"] - self.miss_count * 0.3
               - self.total_ticks_alive * ucfg["age_penalty"])
        return max(raw, 0.0)

    @property
    def utility_score(self) -> float:
        """Composite utility: uses weighted heavily, misses penalize lightly.

        Formula: use_count * 2.0 + inferred_from_count * 1.5 - miss_count * 0.3
        Clamped to >= 0.
        """
        raw = self.start_credit + self.use_count * 2.0 + self.inferred_from_count * 1.5 - self.miss_count * 0.3
        return max(raw, 0.0)

    @property
    def hit_rate(self) -> float:
        """Fraction of alive ticks where the item was used."""
        if self.total_ticks_alive == 0:
            return 0.0
        return self.use_count / self.total_ticks_alive


class UtilityTracker:
    """Tracks use/miss events for WMTM items and updates their utility.

    Call record_use() when an item is accessed for any purpose.
    Call record_miss() at each tick for items that weren't used.
    Call record_inferred_from() when an item contributes to a derivation.
    """

    def __init__(self) -> None:
        """Initialize the utility function evaluator."""
        self._records: dict[str, UtilityRecord] = {}
        self.cfg: Optional[dict] = None     # M-02: usefulness_cfg() output; None = flag off (pre-M-02 behaviour)
        self._now: int = 0                  # M-02: last tick seen (for get_utility with the flag on)

    def ensure(self, item_id: str) -> UtilityRecord:
        """Get or create a utility record for an item."""
        if item_id not in self._records:
            self._records[item_id] = UtilityRecord(item_id=item_id)
        return self._records[item_id]

    def record_use(self, item_id: str, tick: int) -> None:
        """Record that an item was used at the given tick."""
        rec = self.ensure(item_id)
        rec.use_count += 1
        rec.last_use_tick = tick

    def record_miss(self, item_id: str, tick: int) -> None:
        """Record that an item survived a cycle without being used."""
        rec = self.ensure(item_id)
        rec.miss_count += 1
        rec.total_ticks_alive += 1

    def record_inferred_from(self, item_id: str, tick: Optional[int] = None) -> None:
        """Record that this item contributed to a derived belief (M-02: and when, with the flag on)."""
        rec = self.ensure(item_id)
        rec.inferred_from_count += 1
        if self.cfg is not None and tick is not None:
            rec.last_inferred_tick = tick

    def record_shown(self, item_id: str, tick: int) -> None:
        """M-02: the item was displayed in the context block at this tick (display, not use).  The display is
        judged at the next user turn (settle_shown), where the reply to it is checked for an echo: automated ticks
        in between neither credit nor miss it."""
        rec = self.ensure(item_id)
        rec.shown_count += 1
        rec.last_shown_tick = tick
        rec.shown_pending = True

    def settle_shown(self, tick: int) -> int:
        """M-02: at a user turn (after observe() checked the reply for echoes), every item shown since the last user
        turn becomes relevant for this tick: tick() counts a miss for it unless it was used.  -> items settled."""
        n = 0
        for rec in self._records.values():
            if rec.shown_pending:
                rec.shown_pending = False
                rec.relevant_tick = tick
                n += 1
        return n

    def mark_relevant(self, item_id: str, tick: int) -> None:
        """M-02: the item was matched by recall for this tick's request (relevant; a miss if unused)."""
        self.ensure(item_id).relevant_tick = tick

    def tick(self, store: WMTMStore, current_tick: int) -> None:
        """Process one tick: record misses for all active items.

        F10 fix: Items that were used this tick (last_use_tick == current_tick)
        are not counted as misses. Utility score is accumulated, not overwritten,
        to avoid erasing touch()-based increments.

        M-02 (self.cfg set): a miss only for items relevant this tick and not used / inferred from in it, and
        item.utility = the decayed, age-penalised score.
        """
        ucfg = self.cfg
        if ucfg is not None:
            self._now = current_tick
            for item in store.get_active_set():
                rec = self.ensure(item.id)
                used = (item.last_used == current_tick or rec.last_use_tick == current_tick
                        or (rec.inferred_from_count > 0 and rec.last_inferred_tick == current_tick))
                rec.total_ticks_alive += 1
                if rec.relevant_tick == current_tick and not used:
                    rec.miss_count += 1
                item.utility = rec.score(current_tick, ucfg)
            return
        for item in store.get_active_set():
            rec = self.ensure(item.id)
            # Only count as miss if the item wasn't used this tick
            # F10 fix: item.last_used is set by touch(), rec.last_use_tick by record_use()
            # Check both to avoid counting a use as a miss
            was_used_this_tick = (item.last_used == current_tick or rec.last_use_tick == current_tick)
            rec.total_ticks_alive += 1
            if not was_used_this_tick:
                rec.miss_count += 1
            # F10 fix: Don't overwrite item.utility. Instead, set it to the
            # tracker's computed score PLUS any touch-based increment.
            # The tracker score already includes use_count contributions,
            # so we use it as the authoritative value but add the touch delta.
            # Since touch() adds +1.0 and record_use() adds to use_count,
            # we need to reconcile: use the tracker score as the base.
            item.utility = rec.utility_score

    def get_record(self, item_id: str) -> Optional[UtilityRecord]:
        """Return the utility record for an item, or None if not tracked."""
        return self._records.get(item_id)

    def get_utility(self, item_id: str) -> float:
        """Return the current utility score for an item (0.0 if untracked)."""
        rec = self._records.get(item_id)
        if rec is None:
            return 0.0
        return rec.utility_score if self.cfg is None else rec.score(self._now, self.cfg)

    def remove(self, item_id: str) -> None:
        """Clean up tracking record when an item is evicted."""
        self._records.pop(getattr(item_id, "id", item_id), None)

    # -- F01b: serialization for persistence across subprocess boundaries --

    def to_dict(self) -> dict:
        """Serialize utility tracker state for persistence."""
        return {
            "records": {
                rid: {
                    "item_id": rec.item_id,
                    "use_count": rec.use_count,
                    "miss_count": rec.miss_count,
                    "last_use_tick": rec.last_use_tick,
                    "total_ticks_alive": rec.total_ticks_alive,
                    "inferred_from_count": rec.inferred_from_count,
                    **{k: getattr(rec, k) for k in _EXTRA_FIELDS
                       if getattr(rec, k) != UtilityRecord.__dataclass_fields__[k].default},
                }
                for rid, rec in self._records.items()
            }
        }

    @classmethod
    def from_dict(cls, d: dict) -> "UtilityTracker":
        """Restore utility tracker from serialized dict."""
        tracker = cls()
        for rid, rec_d in d.get("records", {}).items():
            tracker._records[rid] = UtilityRecord(
                item_id=rec_d["item_id"],
                use_count=rec_d.get("use_count", 0),
                miss_count=rec_d.get("miss_count", 0),
                last_use_tick=rec_d.get("last_use_tick", 0),
                total_ticks_alive=rec_d.get("total_ticks_alive", 0),
                inferred_from_count=rec_d.get("inferred_from_count", 0),
                **{k: rec_d[k] for k in _EXTRA_FIELDS if k in rec_d},
            )
        return tracker

    def promote_to_ltm_candidates(
        self,
        store: WMTMStore,
        min_age: int = 30,
        min_utility: float = 2.0,
    ) -> list[WMTMItem]:
        """Find items worthy of promotion back to LTM.

        Criteria: survived many cycles AND high utility.
        """
        candidates = []
        for item in store.get_active_set():
            if item.age >= min_age and item.utility >= min_utility:
                candidates.append(item)
        return candidates
