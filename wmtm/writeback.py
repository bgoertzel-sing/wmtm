"""Writeback: promotes high-utility WMTM items back to LTM.

When a recalled or derived item survives many cycles with high utility,
it deserves to be written back to the LTM journal (via petta_append)
so it persists beyond the WMTM's bounded lifetime.

For derived items, this is how inferred beliefs become permanent knowledge.
For recalled items, this allows enrichment (e.g., adding new evidence).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .item import WMTMItem
from .store import WMTMStore

# M-03 (ii) + M-11: design s10 thresholds for the decision made at eviction (runtime_config keys of the same names)
EVICTION_DEFAULTS = {"writeback_min_age": 10, "writeback_min_utility": 3.0,
                     "promotion_min_age": 20, "promotion_min_utility": 5.0}


def eviction_writeback_cfg(cfg) -> Optional[dict]:
    """M-03 (ii) / M-11: the at-eviction thresholds when runtime_config eviction_writeback is on, else None.
    A missing, invalid or negative value falls back to its s10 default."""
    cfg = cfg or {}
    if not cfg.get("eviction_writeback"):
        return None
    out = {}
    for k, d in EVICTION_DEFAULTS.items():
        try:
            v = float(cfg.get(k, d))
            if v != v or v < 0:
                raise ValueError(k)
        except (TypeError, ValueError):
            v = float(d)
        out[k] = int(v) if isinstance(d, int) else v
    return out


@dataclass
class WritebackCandidate:
    """An item selected for writeback to LTM."""
    item: WMTMItem
    reason: str  # 'high_utility', 'derived_promotion', 'enrichment'
    metta_content: str  # formatted MeTTa for petta_append


def _lti_line(target: str, item: WMTMItem) -> str:
    """M-06: the item's long-term importance (attention.lti) for LTM; target = the cluster recall should credit."""
    try:
        v = float(item.attention.lti)
    except Exception:
        v = 0.0
    if v != v or v < 0:
        v = 0.0
    return f"(WMTMLTI {target} {v:.6g})"


def format_derived_metta(item: WMTMItem, lti: bool = False) -> str:
    """Format a derived item as a MeTTa MemoryCluster for LTM."""
    cluster_id = f"wmtm-derived-{item.id}"
    lines = [
        f"(MemoryCluster {cluster_id})",
        f"(SchemaVersion {cluster_id} medium-memory-v1)",
        f"(ClusterType {cluster_id} DerivedBelief)",
        f"(ClusterSource {cluster_id} wmtm-inference)",
        f"(Contains {cluster_id} ev-{cluster_id})",
        f"(ObservedEvent ev-{cluster_id})",
        f"(About {cluster_id} {cluster_id})",
        f"(EventNote ev-{cluster_id} \"{item.content}\")",
    ]
    # Record derivation lineage
    for parent_id in item.derived_from:
        lines.append(f"(DerivedFrom {cluster_id} {parent_id})")
    lines.append(f"(WMTMUtility {cluster_id} {item.utility:.2f})")
    if lti:                       # M-06 (writeback_lti on): credit the derived cluster itself
        lines.append(_lti_line(cluster_id, item))
    return "\n".join(lines)


def format_enrichment_metta(item: WMTMItem, lti: bool = False) -> str:
    """Format an enrichment (recalled item with new utility) for LTM."""
    cluster_id = f"wmtm-enrich-{item.id}"
    lines = [
        f"(MemoryCluster {cluster_id})",
        f"(SchemaVersion {cluster_id} medium-memory-v1)",
        f"(ClusterType {cluster_id} EnrichmentNote)",
        f"(ClusterSource {cluster_id} wmtm-writeback)",
        f"(Contains {cluster_id} ev-{cluster_id})",
        f"(ObservedEvent ev-{cluster_id})",
        f"(About {cluster_id} {item.origin_cluster or cluster_id})",
        f"(EventNote ev-{cluster_id} \"{item.content}\")",
        f"(WMTMUtility {cluster_id} {item.utility:.2f})",
        f"(WMTMAge {cluster_id} {item.age})",
    ]
    if lti:                       # M-06 (writeback_lti on): credit the recalled item's origin cluster
        # live recalled items carry the journal cluster id as their own id (origin_cluster unset)
        lines.append(_lti_line(item.origin_cluster or item.id, item))
    return "\n".join(lines)


class WritebackManager:
    """Manages promotion of WMTM items to LTM.

    Selects candidates based on utility and age, formats them as
    MeTTa MemoryClusters, and writes them via a callback (typically
    petta_append).
    """

    def __init__(
        self,
        min_age: int = 30,
        min_utility: float = 2.0,
        derived_min_utility: float = 1.5,
        derived_min_age: int = 15,
    ) -> None:
        """Initialize the writeback manager with a store and journal path."""
        self.min_age = min_age
        self.min_utility = min_utility
        self.derived_min_utility = derived_min_utility
        self.derived_min_age = derived_min_age
        # Ids already written (one write per id per item lifetime).  Persisted by the orchestrator (snapshot key
        # "writeback", to_dict/load_dict) and pruned to resident ids (prune), so it survives the per-turn restart and
        # stays bounded by the store capacity (t-2026-12-01-wmtm-writeback-once).
        self._written_back: set[str] = set()
        # M-03 (ii) / M-11 (eviction_writeback on): decided at eviction, not yet written (no append_fn on that path,
        # e.g. the automated fast path).  Persisted with _written_back (to_dict), so each id is written once.
        self.pending: list[dict] = []
        # True while eviction_writeback is on (set by the orchestrator's config read, persisted as the presence of the
        # "pending" field): the written set then keeps evicted ids and is not pruned to residents.
        self.at_eviction = False
        # M-06: runtime_config writeback_lti (default off = output unchanged); set by the orchestrator's config read.
        self.persist_lti = False

    def select_candidates(self, store: WMTMStore) -> list[WritebackCandidate]:
        """Select items from the store that should be written back to LTM."""
        candidates = []
        for item in store.get_active_set():
            if item.id in self._written_back:
                continue
            cand = self._select_for_item(item)
            if cand is not None:
                candidates.append(cand)
        return candidates

    def _select_for_item(self, item: WMTMItem) -> Optional[WritebackCandidate]:
        """Evaluate a single item for writeback eligibility."""
        if item.source_type in ("derived", "asserted"):   # decision 1: asserted notes keep tool-derive writeback
            return self._select_derived(item)
        if item.source_type == "recalled":
            return self._select_recalled(item)
        return None

    def _select_derived(self, item: WMTMItem) -> Optional[WritebackCandidate]:
        """Check if a derived item qualifies for promotion to LTM."""
        if item.age >= self.derived_min_age and item.utility >= self.derived_min_utility:
            return WritebackCandidate(
                item=item,
                reason="derived_promotion",
                metta_content=format_derived_metta(item, self.persist_lti),
            )
        return None

    def _select_recalled(self, item: WMTMItem) -> Optional[WritebackCandidate]:
        """Check if a recalled item qualifies for enrichment writeback."""
        if item.age >= self.min_age and item.utility >= self.min_utility:
            return WritebackCandidate(
                item=item,
                reason="enrichment",
                metta_content=format_enrichment_metta(item, self.persist_lti),
            )
        return None

    def writeback(
        self,
        candidates: list[WritebackCandidate],
        append_fn: Callable[[str], object],
    ) -> list[str]:
        """Execute writeback for selected candidates.

        Args:
            candidates: from select_candidates()
            append_fn: function that takes a string and appends to LTM
                       (typically petta_append). May return a dict with
                       {"ok": bool, ...} or None.

        Returns list of item IDs that were written back.
        """
        written = []
        for cand in candidates:
            try:
                result = append_fn(cand.metta_content)
                # F03: Check return value — petta_append returns {"ok": bool}
                if isinstance(result, dict) and result.get("ok") is False:
                    import sys
                    print(f"[writeback] FAILED for {cand.item.id}: {result.get('error', 'unknown')}", file=sys.stderr)
                    continue
                self._written_back.add(cand.item.id)
                written.append(cand.item.id)
            except Exception:
                # Don't let one failure block others
                continue
        return written

    # ── t-2026-12-01-wmtm-writeback-once: write each item once across processes ───────────────────────────────

    def prune(self, resident_ids) -> int:
        """Forget written ids that are no longer resident (evicted: that item's lifetime is over).  -> ids dropped.
        Keeps the set bounded by the store capacity; an item re-admitted after eviction is a new lifetime."""
        keep = set(resident_ids)
        drop = self._written_back - keep
        if drop:
            self._written_back &= keep
        return len(drop)

    # ── M-03 (ii) / M-11: write back / promote at eviction (design s7.2, s10) ─────────────────────────────────

    def select_evicted(self, item: WMTMItem, ecfg: dict) -> Optional[WritebackCandidate]:
        """Judge one item as it leaves WMTM, with the s10 thresholds in ecfg (eviction_writeback_cfg).
        derived / asserted (decision 1): promotion, age >= promotion_min_age and utility >= promotion_min_utility;
        recalled: enrichment writeback, age >= writeback_min_age and utility >= writeback_min_utility.
        PeTTaChainer conclusions are judged like any derived item.  None = not written (already written or queued,
        another source type, or below a threshold)."""
        if item is None or item.id in self._written_back or any(p.get("id") == item.id for p in self.pending):
            return None
        if item.source_type in ("derived", "asserted"):
            if item.survived >= ecfg["promotion_min_age"] and item.utility >= ecfg["promotion_min_utility"]:
                return WritebackCandidate(item=item, reason="derived_promotion",
                                          metta_content=format_derived_metta(item, self.persist_lti))
        elif item.source_type == "recalled":
            if item.survived >= ecfg["writeback_min_age"] and item.utility >= ecfg["writeback_min_utility"]:
                return WritebackCandidate(item=item, reason="enrichment", metta_content=format_enrichment_metta(item, self.persist_lti))
        return None

    def queue_evicted(self, items, ecfg: dict, cycle: int) -> list[WritebackCandidate]:
        """Decide at eviction: queue every evicted item that meets its threshold (written by flush_pending)."""
        out = []
        for item in items or []:
            cand = self.select_evicted(item, ecfg)
            if cand is None:
                continue
            prov = getattr(item, "provenance", None) or {}
            self.pending.append({"id": item.id, "reason": cand.reason, "metta": cand.metta_content,
                                 "source_type": item.source_type, "reasoner": prov.get("reasoner"),
                                 "utility": round(float(item.utility), 6), "age": int(item.age), "cycle": int(cycle)})
            out.append(cand)
        return out

    def flush_pending(self, append_fn: Callable[[str], object]) -> list[str]:
        """Write the queued decisions via append_fn; each id once.  A failed write stays queued.  -> written ids."""
        written, keep = [], []
        for p in self.pending:
            if p["id"] in self._written_back:
                continue
            try:
                res = append_fn(p["metta"])
            except Exception:
                keep.append(p)
                continue
            if isinstance(res, dict) and res.get("ok") is False:
                keep.append(p)
                continue
            self._written_back.add(p["id"])
            written.append(p["id"])
        self.pending = keep
        return written

    def to_dict(self) -> dict:
        """Persisted state (orchestrator snapshot key "writeback"): the written ids, sorted; plus M-03's queue
        ("pending") while eviction_writeback is on or the queue is non-empty.  With the switch off the state is exactly
        writeback-once's ({"written"} only); with it on it is M-03's ({"written", "pending"})."""
        d = {"written": sorted(self._written_back)}
        if self.at_eviction or self.pending:
            d["pending"] = [dict(p) for p in self.pending]
        return d

    def load_dict(self, d) -> None:
        """Restore to_dict() output (a malformed part is ignored)."""
        if not isinstance(d, dict):
            return
        if isinstance(d.get("written"), list):
            self._written_back = {str(x) for x in d["written"]}
        if isinstance(d.get("pending"), list):
            self.at_eviction = True      # written under eviction_writeback: keep evicted ids until a config read says off
            self.pending = [dict(p) for p in d["pending"]
                            if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("metta"), str)]

    def has_been_written(self, item_id: str) -> bool:
        """Check if an item has already been written back."""
        return item_id in self._written_back

    def reset(self) -> None:
        """Clear tracking (for testing)."""
        self._written_back.clear()
        self.pending = []
