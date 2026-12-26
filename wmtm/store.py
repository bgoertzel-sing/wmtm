"""WMTMStore: bounded-capacity mutable active-set for working memory."""
from __future__ import annotations

from typing import Optional

from .attention import AttentionValue
from .item import WMTMItem


class WMTMStore:
    """A bounded-capacity mutable store for the WMTM layer.

    Unlike the append-only LTM journal, items can be added, updated,
    and REMOVED. When at capacity, lowest-STI items are evicted first.
    """

    def __init__(self, capacity: int = 200, tick: int = 0) -> None:
        """Initialize the WMTM store with a given capacity.

        F13: Validates capacity - rejects NaN/infinity/bool, accepts int or
        whole-number float (converts to int), rejects non-positive values.
        """
        import math
        if isinstance(capacity, bool):
            raise ValueError("capacity must be a positive number, got bool")
        if not isinstance(capacity, (int, float)):
            raise ValueError(f"capacity must be a number, got {type(capacity).__name__}")
        if isinstance(capacity, float):
            if math.isnan(capacity) or math.isinf(capacity):
                raise ValueError(f"capacity must be finite, got {capacity}")
            if capacity != int(capacity):
                raise ValueError(f"capacity must be an integer, got {capacity}")
            capacity = int(capacity)
        if capacity <= 0:
            raise ValueError(f"capacity must be positive, got {capacity}")
        self.capacity = capacity
        self._items: dict[str, WMTMItem] = {}
        self._pending_evicted: list[WMTMItem] = []
        self._tick = tick
        # M-05: eviction.eviction_cfg() output when the composite_eviction flag is on (set per cycle by the
        # orchestrator); None = pre-M-05 behaviour (capacity overflow evicts the lowest STI).  Not serialized.
        self.eviction_cfg: Optional[dict] = None

    # -- core operations ------------------------------------------------

    def admit(
        self,
        item_id: str,
        content: str,
        source_type: str = "recalled",
        origin_cluster: Optional[str] = None,
        derived_from: Optional[list[str]] = None,
        initial_sti: float = 1.0,
        origin_timestamp: float = 0.0,
        provenance: Optional[dict] = None,
        bounded_readmit: bool = False,
    ) -> WMTMItem:
        """Add an item. If at/over capacity, evict lowest-STI first.

        If the item already exists, refresh its attention and return it.
        F25: origin_timestamp preserves the journal entry's original date
        so staleness checks use the real age, not re-admission age.
        """
        if item_id in self._items:
            existing = self._items[item_id]
            if bounded_readmit:
                # F4 (wm_turnover on): re-admit lifts STI to the admit value only; no boost, no consolidation.
                if existing.attention.sti < initial_sti:
                    existing.attention.sti = initial_sti
            else:
                existing.attention.boost(initial_sti)
            existing.last_used = self._tick
            # F25: Preserve the oldest known origin timestamp on re-admission
            if origin_timestamp > 0 and (existing.origin_timestamp <= 0 or origin_timestamp < existing.origin_timestamp):
                existing.origin_timestamp = origin_timestamp
            return existing

        item = WMTMItem(
            id=item_id,
            content=content,
            source_type=source_type,
            origin_cluster=origin_cluster,
            derived_from=derived_from or [],
            attention=AttentionValue(sti=initial_sti),
            age=0,
            utility=0.0,
            last_used=self._tick,
            origin_timestamp=origin_timestamp,
            provenance=provenance,
        )

        while len(self._items) >= self.capacity:
            self._evict_lowest_sti()

        self._items[item_id] = item
        return item

    def evict(self, item_id: str) -> Optional[WMTMItem]:
        """Explicitly remove an item by ID. Returns the evicted item or None."""
        return self._items.pop(item_id, None)

    def get(self, item_id: str) -> Optional[WMTMItem]:
        """Retrieve an item by ID, returning None if not found."""
        return self._items.get(item_id)

    def touch(self, item_id: str) -> None:
        """Record an access/use of an item."""
        item = self._items.get(item_id)
        if item:
            item.touch(self._tick)

    def get_active_set(self) -> list["WMTMItem"]:
        """Return all active items sorted by total attention descending."""
        items = list(self._items.values())
        items.sort(key=lambda it: it.attention.total, reverse=True)
        return items

    def drain_pending_evicted(self) -> list["WMTMItem"]:
        """Return and clear items evicted by capacity overflow."""
        evicted = self._pending_evicted
        self._pending_evicted = []
        return evicted

    def tick(self) -> list[WMTMItem]:
        """Advance one cycle: decay attention, age items, return evicted list."""
        self._tick += 1
        evicted: list[WMTMItem] = []
        for item in self._items.values():
            if item.survival >= 0:
                item.survival += 1
            item.age += 1
            item.attention.tick()

        # Evict items whose STI has decayed below a floor
        floor = 0.01
        from .eviction import in_derived_grace as _dg
        for item in list(self._items.values()):
            if item.attention.sti < floor and not _dg(item, self.eviction_cfg):   # derived grace: exempt
                evicted.append(self._items.pop(item.id))
        return evicted

    # -- internal helpers -----------------------------------------------

    def _evict_lowest_sti(self) -> Optional[WMTMItem]:
        """Remove and return the item with the lowest STI.

        rc4: the current request item (source_type=user, at most one) goes last, so capacity overflow from
        same-turn admissions cannot drop the request (and its metadata) before the parse feed and the shadow
        read it.  Explicit evictions and the forgetting policy are unchanged."""
        if not self._items:
            return None
        if self.eviction_cfg is not None:
            lowest = self.composite_victim()                       # M-05: s7.1c composite (flag on)
        else:
            pool = [it for it in self._items.values() if it.source_type != "user"] or list(self._items.values())
            prot = getattr(self, "turnover_protected", None)       # wm_turnover R2; unset with the flag off
            if prot:                                               # everything protected -> lowest STI, as before
                pool = [it for it in pool if it.id not in prot] or pool
            lowest = min(pool, key=lambda it: it.attention.sti)
        evicted = self._items.pop(lowest.id)
        self._pending_evicted.append(evicted)
        return evicted

    def composite_victim(self) -> Optional[WMTMItem]:
        """M-05: the one capacity-eviction ranking (flag on), shared by admit overflow and ForgettingPolicy:
        lowest s7.1c composite (derived penalty included); rc4: the user request item goes last.  Not removed."""
        if not self._items:
            return None
        from .eviction import lowest as _composite_lowest
        pool = [it for it in self._items.values() if it.source_type != "user"] or list(self._items.values())
        return _composite_lowest(pool, self.eviction_cfg)

    # -- dunder helpers -------------------------------------------------

    def __len__(self) -> int:
        """Return the number of items currently in the active set."""
        return len(self._items)

    def __contains__(self, item_id: str) -> bool:
        """Check whether an item with the given id exists in the store."""
        return item_id in self._items

    # -- F01: serialization for persistence across subprocess boundaries --

    def to_dict(self) -> dict:
        """Serialize store state for persistence (F01)."""
        return {
            "capacity": self.capacity,
            "tick": self._tick,
            "items": {iid: item.to_dict() for iid, item in self._items.items()},
        }

    @classmethod
    def from_dict(cls, d: dict) -> "WMTMStore":
        """Restore store from serialized dict (F01)."""
        from .item import WMTMItem
        store = cls(capacity=d["capacity"], tick=d["tick"])
        for iid, item_d in d.get("items", {}).items():
            store._items[iid] = WMTMItem.from_dict(item_d)
        return store
