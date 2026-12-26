"""WMTMOrchestrator: ties all WMTM components into a single cycle.

One orchestration cycle:
1. Recall from LTM (via recall_bridge) into WMTM
2. Reasoner phase: admit PeTTaChainer conclusions from the shadow worker (Track L: the only reasoner)
3. GoalChainer feedback (optional)
4. Tick: decay attention, age items
5. Track utility (use/miss)
6. Apply forgetting policy (evict low-attention/low-utility)
7. Writeback high-utility items to LTM

The orchestrator is designed to be called once per agent step.
"""
from __future__ import annotations

import os

from dataclasses import dataclass, field
from typing import Callable, Optional

from .store import WMTMStore
from .utility import UtilityTracker
from .forgetting_log import ForgettingLog
from .forgetting import ForgettingPolicy
from .writeback import WritebackManager
from .goal_store import GoalStore


@dataclass
class CycleResult:
    """Summary of a single orchestration cycle."""
    cycle: int
    admitted_derived: int = 0
    pln_admitted: int = 0
    gc_admitted: int = 0
    pc_admitted: int = 0                 # Track I: PeTTaChainer conclusions admitted this cycle
    reasoner: str = "pettachainer"       # effective mode this cycle: pettachainer | off (Track L)
    reasoner_skipped: bool = False       # nothing admitted: reasoner off or no usable worker run (Track K/L)
    reasoner_info: dict = field(default_factory=dict)
    evicted: int = 0
    written_back: int = 0
    active_count: int = 0
    forgetting_log_size: int = 0


class WMTMOrchestrator:
    """Coordinates the full WMTM cycle: recall -> infer -> forget -> writeback.

    Usage:
        orch = WMTMOrchestrator(store)
        result = orch.cycle(recall_fn=None, append_fn=petta_append)
    """

    def __init__(
        self,
        store: WMTMStore,
        utility_tracker: Optional[UtilityTracker] = None,
        forgetting_policy: Optional[ForgettingPolicy] = None,
        forgetting_log: Optional[ForgettingLog] = None,
        writeback_manager: Optional[WritebackManager] = None,
        use_pln: bool = True,
        use_goalchainer: bool = False,
        goalchainer_request: str = '',
        goal_store: Optional[GoalStore] = None,
    ) -> None:
        """Initialize the WMTM orchestrator with a store and default forgetting policy.

        Args:
            use_pln: if True, run the reasoner phase (PeTTaChainer admission) each cycle.
        """
        self.store = store
        self.utility = utility_tracker or UtilityTracker()
        self.forgetting = forgetting_policy or ForgettingPolicy()
        self.forget_log = forgetting_log or ForgettingLog()
        self.forget_log_override_threshold = 500.0  # only re-derive forgotten content if exceptionally high attention
        self.writeback = writeback_manager or WritebackManager()
        self.use_pln = use_pln
        self.use_goalchainer = use_goalchainer
        self.goalchainer_request = goalchainer_request
        self.goal_store = goal_store
        self._cycle = 0
        # Bot memory dir for the background-hook flags file (set by wmtm.api; None = env-only, dev/tests).
        self.runtime_state_dir = None
        self.default_reasoner = "pettachainer"   # used when the flags file / env does not set "reasoner"
        self.pc_admit_state = {}           # rc2: {"consumed_run": id, ...} - each admit.json run is admitted once
        self.trivial_filter = True         # GAP-5: pc_admit.TRIVIAL_RULE on PeTTaChainer candidates (flag admit_trivial_filter)
        self.trivial_refused = []          # GAP-5: last 200 refusals {cycle, rule, reason, goal}; count in trivial_refused_n
        self.trivial_refused_n = 0
        self.contradiction_log = []         # M-04: last 200 {cycle, action refused|evicted, id, content_hash, reason}
        self.contradiction_n = {}           # M-04: counts by action
        self.context_rel = None            # Track P: relevance of items to the last real request (context.request_relevance)
        self._recall_used = [-1, 0]        # design s8.3: [cycle, new recalled items admitted in that cycle]
        self.wm_turnover_last: Optional[str] = None     # wm_turnover R1: newest cluster seen at the last turn
        self.wm_turnover_recalled: dict = {}            # wm_turnover R3: item id -> [cycle of its recall, rank in it, score, by embedding]
        self._wb_cfg = None                # M-03 (ii) / M-11: eviction_writeback thresholds (None = switch off)
        self._wb_restored = False          # writeback-once: the restored snapshot had a "writeback" key (keep writing it)


    def active_goal(self):
        """Return the highest-priority active goal, or None."""
        if self.goal_store is None:
            return None
        active = self.goal_store.active()
        return active[0] if active else None

    # ── F01: State persistence for subprocess boundaries ───────────

    def snapshot_state(self) -> dict:
        """Serialize orchestrator state for persistence across subprocess restarts.

        F01: WMTM state (store items, attention values, cycle count) is lost when
        the agent process restarts. This method captures a JSON-serializable
        snapshot that can be restored via restore_state().

        F01b: Also persists UtilityTracker and ForgettingLog state. Without this,
        utility scores reset to 0.0 on every restart, making the forgetting policy
        unable to distinguish useful items from noise (all items show util=0.0).
        """
        snap = {
            "cycle": self._cycle,
            "store": self.store.to_dict(),
            "utility": self.utility.to_dict(),
            "forgetting_log": self.forget_log.to_dict(),
            "goal_store_path": self.goal_store.path if self.goal_store is not None else None,
        }
        if self.pc_admit_state:
            snap["pc_admit"] = dict(self.pc_admit_state)      # rc2: consumed admit.json run (absent until one)
        if self._recall_used[1] and self._recall_used[0] == self._cycle:
            snap["recall_used"] = list(self._recall_used)       # design s8.3: this cycle's recall budget use (absent if none)
        if self.wm_turnover_last is not None:
            snap["wm_turnover_last"] = self.wm_turnover_last    # wm_turnover R1: journal position (absent with the flag off)
        if self.wm_turnover_recalled:
            snap["wm_turnover_recalled"] = dict(self.wm_turnover_recalled)    # wm_turnover R3 (absent with the flag off)
        if self._wb_cfg is None and not self.writeback.at_eviction:   # M-03 switch off: writeback-once as on main
            self.writeback.prune(self.store._items)             # writeback-once: only resident ids (bounded by capacity)
        if self.writeback._written_back or self._wb_restored or self._wb_cfg is not None:
            snap["writeback"] = self.writeback.to_dict()        # writeback-once + M-03 (ii): one key, survives the per-turn restart
        if self.context_rel:
            live = set(self.store._items)
            rel = dict(self.context_rel)
            rel["scores"] = {k: v for k, v in (rel.get("scores") or {}).items() if k in live}
            snap["context_rel"] = rel                          # Track P: read by the automated fast path
        ag = getattr(self, "_agenda_state", None)
        if ag is not None:                                     # T3 agenda_items: types, links, closure, round caps survive restart
            snap["agenda"] = {"items": ag[0].to_dict(), "given": ag[1].to_list()}
        elif isinstance(getattr(self, "_agenda_snapshot", None), dict):
            snap["agenda"] = self._agenda_snapshot              # restored but not touched this turn: keep it
        return snap

    def restore_state(self, snapshot: dict) -> None:
        """Restore orchestrator state from a snapshot (F01).

        F01b: Also restores UtilityTracker and ForgettingLog state so that
        utility scores and forgetting history survive process restarts.

        Args:
            snapshot: dict from snapshot_state(), or empty dict for fresh start.
        """
        if not snapshot:
            return
        self._cycle = snapshot.get("cycle", 0)
        if "store" in snapshot:
            from .store import WMTMStore
            self.store = WMTMStore.from_dict(snapshot["store"])
        if "utility" in snapshot:
            from .utility import UtilityTracker
            self.utility = UtilityTracker.from_dict(snapshot["utility"])
        if "forgetting_log" in snapshot:
            from .forgetting_log import ForgettingLog
            self.forget_log = ForgettingLog.from_dict(snapshot["forgetting_log"], max_records=self._forget_log_cap())
        if isinstance(snapshot.get("pc_admit"), dict):
            self.pc_admit_state = dict(snapshot["pc_admit"])
        if isinstance(snapshot.get("context_rel"), dict):
            self.context_rel = dict(snapshot["context_rel"])
        if isinstance(snapshot.get("writeback"), dict):
            self.writeback.load_dict(snapshot["writeback"])      # writeback-once: ids already written stay written
            self._wb_restored = True
        if isinstance(snapshot.get("agenda"), dict):
            self._agenda_snapshot = snapshot["agenda"]          # T3: loaded by WMTM._agenda_state (flag agenda_items)
            self._agenda_state = None
        if isinstance(snapshot.get("wm_turnover_last"), str):
            self.wm_turnover_last = snapshot["wm_turnover_last"]
        if isinstance(snapshot.get("wm_turnover_recalled"), dict):
            self.wm_turnover_recalled = {str(k): [int(v[0]), int(v[1]), float(v[2]), bool(v[3])]
                                         for k, v in snapshot["wm_turnover_recalled"].items()}
        ru = snapshot.get("recall_used")
        if isinstance(ru, (list, tuple)) and len(ru) == 2:
            try:
                self._recall_used = [int(ru[0]), max(0, int(ru[1]))]
            except (TypeError, ValueError):
                pass

    # ── Phase helpers ──────────────────────────────────────────────

    # ── Design s8.3 recall budget ──────────────────────────────────
    # "Each cycle: admit at most N new items (default: 10)".  One budget per WMTM cycle (the cycle counter), shared by
    # every path that admits recalled items in that cycle: the user-turn recall in api.context_for (which runs before
    # cycle() under the same counter) and cycle(recall_fn=...).  Re-admitting a resident item is not a new item.

    def recall_slots(self, budget) -> Optional[int]:
        """New recalled items this cycle may still admit under budget (an int > 0, or None = no budget)."""
        if budget is None:
            return None
        used = self._recall_used[1] if self._recall_used[0] == self._cycle else 0
        return max(0, int(budget) - used)

    def wm_turnover_stays(self, turns: int) -> dict:
        """wm_turnover R3: items recalled within the last `turns` cycles and still held (older entries are dropped)."""
        self.wm_turnover_recalled = {k: v for k, v in self.wm_turnover_recalled.items()
                                     if k in self.store and 0 <= self._cycle - v[0] < turns}
        return self.wm_turnover_recalled

    def wm_turnover_order(self) -> list:
        """wm_turnover R6: held recalled items, strongest match first, ties by the latest recall.  Keyword and embedding
        cosines are different scales: each kind has its own order and the two take turns, keyword first."""
        from itertools import zip_longest
        rec = self.wm_turnover_recalled
        kinds = [sorted((i for i in rec if i in self.store and rec[i][3] is kind), key=lambda i: (-rec[i][2], -rec[i][0]))
                 for kind in (False, True)]
        return [i for pair in zip_longest(*kinds) for i in pair if i is not None]

    def take_recall_slot(self, budget) -> bool:
        """Count one new recalled item against this cycle's budget; False (nothing counted) when it is spent."""
        slots = self.recall_slots(budget)
        if slots is not None and slots <= 0:
            return False
        if self._recall_used[0] != self._cycle:
            self._recall_used = [self._cycle, 0]
        self._recall_used[1] += 1
        return True

    def _forget_log_cap(self):
        """M-07: runtime_config forgetting_log_max (default 500); None = keep the saved cap (resolve failed)."""
        try:
            from . import runtime_config as _rc
            v = int(_rc.resolve(self.runtime_state_dir).get("forgetting_log_max") or 0)
            return v if v > 0 else None
        except Exception:
            return None

    def _recall_budget(self):
        try:
            from . import runtime_config as _rc
            from .context import recall_budget
            return recall_budget(_rc.resolve(self.runtime_state_dir))
        except Exception:
            return 10

    def _recall_from_ltm(
        self,
        recall_fn: Optional[Callable[[], list[tuple[str, str, float]]]],
    ) -> None:
        """Pull items from LTM into the store via recall_fn, at most recall_budget new items this cycle (design s8.3).

        When recall_fn offers more new items than the budget has left, the ones with the highest STI are admitted
        (ties: recall_fn's order); re-admissions of resident items are not limited."""
        if recall_fn is None:
            return
        rows = list(recall_fn())
        budget = self._recall_budget()
        slots = self.recall_slots(budget)
        keep = None
        if slots is not None:
            new, seen = [], set()
            for i, (item_id, _c, sti) in enumerate(rows):
                if item_id not in self.store and item_id not in seen:
                    seen.add(item_id)
                    new.append((-float(sti), i, item_id))
            if len(new) > slots:
                keep = {iid for _s, _i, iid in sorted(new)[:slots]}
        for item_id, content, sti in rows:
            if item_id not in self.store:
                if keep is not None and item_id not in keep:
                    continue
                if not self.take_recall_slot(budget):
                    continue
            self.store.admit(
                item_id=item_id,
                content=content,
                source_type='recalled',
                initial_sti=sti,
            )
        self._log_capacity_evictions()

    def _log_capacity_evictions(self) -> None:
        """Record any items evicted by capacity pressure since last drain."""
        drained = self.store.drain_pending_evicted()
        for ev in drained:
            self.forget_log.record(ev, self._cycle)
        self._judge_evicted(drained)

    def _judge_evicted(self, items) -> None:
        """M-03 (ii) / M-11 (eviction_writeback on): decide write-back / promotion as items leave WMTM (s7.2)."""
        if self._wb_cfg is not None and items:
            self.writeback.queue_evicted(items, self._wb_cfg, self._cycle)


    def _goal_context_boost(self) -> None:
        """Boost STI for items whose content matches the active goal description."""
        goal = self.active_goal()
        if goal is None:
            return
        keywords = set(w.lower() for w in goal.description.split() if len(w) > 3)
        for item in self.store.get_active_set():
            item_words = set(w.lower() for w in item.content.split() if len(w) > 3)
            overlap = len(keywords & item_words)
            if overlap > 0:
                boost = 2.0 * overlap / max(len(keywords), 1)
                item.attention.boost(boost)

    def _admit_derived(self, candidates: list) -> list:
        """Admit novel, non-forgotten derived candidates; return admitted items."""
        admitted = []
        contra = self._contradiction_settings() if candidates else None    # M-04: None = flag off (unchanged path)
        for i, cand in enumerate(candidates):
            if self._is_skipworthy(cand) or self._is_trivial(cand):
                continue
            if contra is not None and not self._resolve_contradiction(cand, contra):
                continue
            item = self._admit_candidate(cand, i)
            if item is not None:
                admitted.append(item)
                for pid in cand.derived_from:
                    self.utility.record_inferred_from(pid, self._cycle)   # M-02: the tick is kept only with the flag on
        self._log_capacity_evictions()
        return admitted

    def _contradiction_settings(self):
        """M-04: contradiction_resolution settings from the runtime config (None = flag off).  Never raises."""
        try:
            from . import runtime_config as _rc
            from .contradiction import settings
            return settings(_rc.resolve(self.runtime_state_dir))
        except Exception:
            return None

    def _resolve_contradiction(self, cand, contra) -> bool:
        """M-04 (s7.1d): keep exactly one belief per conflict key.  -> True if cand may be admitted.

        Same key, opposite polarity: the higher-confidence side stays (ties: the resident stays); the other is refused
        (cand) or evicted (residents), each logged in the forgetting log with reason "contradiction".  A kept derived
        belief's confidence is multiplied by contradiction_penalty (s10)."""
        from . import contradiction as C
        from .item import WMTMItem
        opp = C.conflicts(cand, self.store.get_active_set())
        if not opp:
            return True
        dflt = contra["recalled_confidence"]
        cc = C.confidence(getattr(cand, "provenance", None), getattr(cand, "confidence", dflt))   # stv, else the candidate's own
        top = max(C.confidence(it.provenance, dflt) for it in opp)
        if cc > top:
            for it in opp:
                ev = self.store.evict(it.id)
                if ev is not None:
                    self.forget_log.record(ev, self._cycle, reason=C.REASON)
                    self.utility.remove(ev.id)
                    self._note_contradiction("evicted", ev.id, ev.content)
            prov = getattr(cand, "provenance", None)
            if isinstance(prov, dict):
                cand.provenance = dict(prov)
                stv = cand.provenance.get("stv")
                if stv is not None and len(stv) > 1:
                    cand.provenance["stv"] = [stv[0], round(float(stv[1]) * contra["penalty"], 6)] + list(stv[2:])
                cand.provenance["contradiction_penalised"] = int(prov.get("contradiction_penalised") or 0) + 1
            cand.confidence = round(float(cand.confidence) * contra["penalty"], 6)
            return True
        ghost = WMTMItem(id="refused-contradiction-%d-%d" % (self._cycle, sum(self.contradiction_n.values())),
                         content=cand.content, source_type="derived", derived_from=list(cand.derived_from or []),
                         provenance=getattr(cand, "provenance", None))
        self.forget_log.record(ghost, self._cycle, reason=C.REASON)
        self._note_contradiction("refused", None, cand.content)
        for it in opp:
            if it.source_type == "derived" and C.confidence(it.provenance, dflt) == top:
                C.penalise(it, contra["penalty"])
                break
        return False

    def _note_contradiction(self, action, item_id, content) -> None:
        from .forgetting_log import content_hash
        self.contradiction_n[action] = self.contradiction_n.get(action, 0) + 1
        self.contradiction_log = (self.contradiction_log + [{"cycle": self._cycle, "action": action, "id": item_id,
                                                             "content_hash": content_hash(content),
                                                             "reason": "contradiction"}])[-200:]

    def _is_trivial(self, cand) -> bool:
        """GAP-5 TRIVIAL_RULE (pc_admit.trivial_reason): refuse a PeTTaChainer conclusion whose proof is only an nwdef
        head-noun step or a Narrow-restriction echo applied to asserted facts, or only master-rule symmetry/coreference
        restatements (pc_admit.RESTATEMENT_RULES, by rule id).  Logged and counted."""
        prov = getattr(cand, "provenance", None) or {}
        if not self.trivial_filter or cand.inference_type != "pc_deduction" or not prov.get("proof"):
            return False
        from .pc_admit import trivial_reason, TRIVIAL_RULE
        why = trivial_reason(prov.get("proof"), prov.get("rules"))
        if not why:
            return False
        self.trivial_refused_n += 1
        self.trivial_refused = (self.trivial_refused + [{"cycle": self._cycle, "rule": TRIVIAL_RULE, "reason": why,
                                                          "goal": prov.get("goal")}])[-200:]
        return True

    def _note_guard_refusals(self, info, n0) -> None:
        """followup-v2 finding 4: copy refusals made by the orchestrator guard (_is_trivial) during this admit into
        info, so pc_admit.log_admission writes them to admit_log.jsonl like the load_candidates (primary) path.
        Each entry is tagged by="guard"; trivial_refused_n and dropped["trivial"] count both paths."""
        k = self.trivial_refused_n - n0
        if k <= 0:
            return
        new = [dict(e, by="guard") for e in self.trivial_refused[-k:]] if k <= len(self.trivial_refused) else \
            [dict(e, by="guard") for e in self.trivial_refused]
        info["trivial_refused"] = list(info.get("trivial_refused") or []) + new
        info["trivial_refused_n"] = int(info.get("trivial_refused_n") or 0) + k
        info["trivial_refused_guard_n"] = k
        drop = info.get("dropped")
        if isinstance(drop, dict):
            drop["trivial"] = int(drop.get("trivial") or 0) + k

    def _is_skipworthy(self, cand) -> bool:
        """Check if a candidate should be skipped (forgotten or duplicate)."""
        # F1 §4: derivation key.  M-07: the one re-admission test (should_re_admit), also for keys pruned from the
        # forgetting-log window; threshold = forget_log_override_threshold, as before.
        if not self.forget_log.should_re_admit(cand.content, self.forget_log_override_threshold, cand.initial_sti,
                                               derived_from=list(cand.derived_from or [])):
            return True
        return not self._is_novel(cand)

    def _is_novel(self, cand) -> bool:
        """Exact (case-insensitive, stripped) content match against the active set."""
        c = cand.content.lower().strip()
        return all(item.content.lower().strip() != c for item in self.store.get_active_set())

    def _admit_candidate(self, cand, index: int) -> None:
        """Admit a single derived candidate into the store."""
        item_id = f"derived-{cand.inference_type}-{self._cycle}-{index}"
        if cand.inference_type == "pc_deduction":
            # rc2: PeTTaChainer items can be admitted outside cycle() (budget-skipped / automated turns), where the
            # cycle counter may not advance between admissions: key by content so ids never collide.
            import hashlib
            item_id = f"derived-pc_deduction-{self._cycle}-{hashlib.md5(cand.content.encode()).hexdigest()[:8]}"
        fresh = self.store.get(item_id) is None
        item = self.store.admit(
            item_id=item_id,
            content=cand.content,
            source_type='derived',
            derived_from=cand.derived_from,
            initial_sti=cand.initial_sti,
            provenance=getattr(cand, "provenance", None),
        )
        # t-2026-12-09-wmtm-derived-grace: derived_start_utility (composite_eviction on, > 0) credits a new derived item
        credit = (self.store.eviction_cfg or {}).get("derived_start_utility", 0.0)
        if fresh and credit > 0:
            self.utility.ensure(item.id).start_credit = float(credit)
            item.utility = max(item.utility, float(credit))
        return item

    def _run_pln_phase(self, cfg=None, result=None, mode="pettachainer") -> list:
        """Reasoner phase (Track L: PeTTaChainer only; the Python PLN engine is gone).

        Admits PeTTaChainer conclusions from the shadow worker's admit file (never waits).  If the reasoner is off
        (mode "off": invalid/unknown flag value) or no fresh, canary-passed run is available, nothing is admitted
        this cycle and result.reasoner_info["skipped"] says why.  Returns the list of admitted derived items.
        """
        if not self.use_pln:
            return []
        if result is not None:
            result.reasoner = mode
        if mode != "pettachainer":
            if result is not None:
                result.reasoner_skipped = True
                result.reasoner_info = {"skipped": "reasoner_off"}
            return []
        pc_items, info = self.admit_reasoner(cfg)
        if pc_items is None:
            pc_items = []
            if result is not None:
                result.reasoner_skipped = True
        if result is not None:
            result.reasoner_info = info
            result.pc_admitted = len(pc_items)
        return pc_items

    def _same_turn_admit(self, cfg, result, pid=None) -> list:
        """r08 same_turn_reasoning (rework 1): a SEPARATE short pass over only this turn's new items (the request item
        plus items admitted since turn_t0), run in its own out dir / pidfile / process group under <shadow_dir>/same_turn,
        hard-killed (killpg SIGKILL) at same_turn_wait_s.  Its admit.json is admitted here, inside cycle(), before
        forget_phase(); every admitted conclusion is logged (ids/numbers only) to same_turn/admit_log.jsonl at admit
        time.  The background worker (pid) is untouched.  Never raises.  result.reasoner_info["same_turn"] records it."""
        import time as _t, signal as _sig, json as _json
        st = {"launched": False, "waited_s": 0.0, "finished": False, "killed": False, "admitted": 0, "new_items": 0}
        try:
            from . import runtime_config as _rc
            from .pc_shadow import raw_item, launch, WORKER_MODULE
            cap = max(0.0, float(cfg.get("same_turn_wait_s") or 0.0))
            sdir = os.path.join(cfg["shadow_dir"], "same_turn")
            os.makedirs(sdir, exist_ok=True)
            t_turn = float(getattr(self, "turn_t0", 0.0) or 0.0)
            act = self.store.get_active_set()
            # rework 2 (review 2 #3): only the new note's own items -- the request item and the agent's asserted
            # claims -- created this turn.  Stale user items and re-admitted recalled items are excluded.
            new = [it for it in act if t_turn
                   and float(getattr(it, "created_at", 0.0) or 0.0) >= t_turn
                   and getattr(it, "source_type", "") in ("user", "asserted")]
            st["new_items"] = len(new)
            if not new or cap <= 0:
                st["skipped"] = "no_new_items" if not new else "cap_zero"
            else:
                try:
                    os.unlink(os.path.join(sdir, "admit.json"))   # never admit a previous turn's same-turn run
                except OSError:
                    pass
                scfg = dict(cfg, shadow_dir=sdir, shadow_budget_s=cap, shadow_timeout_s=min(cap, float(cfg.get("shadow_timeout_s") or cap)),
                            shadow_kb_note_image=False, goalchainer=False)
                spec = {"cycle": self._cycle, "ts": _t.time(), "k": len(new), "raw_items": [raw_item(it) for it in new],
                        "atoms": [], "goals": [], "source": "same_turn", "live_ids": sorted(str(it.id) for it in act)}
                t0 = _t.time()
                spid = launch(spec, scfg, out_dir=sdir)
                st["launched"] = bool(spid)
                pf = os.path.join(sdir, "worker.pid")
                if spid:
                    while _rc.busy(pf) and _t.time() - t0 < cap:
                        _t.sleep(0.02)
                    if _rc.busy(pf):
                        # the worker's inner PeTTa child (and a kbcache server) start their OWN sessions, so killpg on
                        # the worker alone would orphan them: collect every descendant first, then kill each group.
                        kids = _descendants(spid)
                        for g in [spid] + kids:
                            try:
                                os.killpg(g, _sig.SIGKILL)
                            except OSError:
                                try:
                                    os.kill(g, _sig.SIGKILL)
                                except OSError:
                                    pass
                        st["killed"] = True; st["killed_desc"] = len(kids)
                        import glob as _glob
                        for f in _glob.glob(os.path.join(sdir, "spec_c*.json*")):   # a killed pass never cleans up
                            try:
                                os.unlink(f)
                            except OSError:
                                pass
                        try:
                            os.waitpid(spid, 0)
                        except OSError:
                            pass
                    else:
                        st["finished"] = True
                    st["waited_s"] = round(_t.time() - t0, 3)
                if st["finished"]:
                    saved = self.pc_admit_state      # the same-turn run must not mark the background run consumed
                    items, info = self.admit_reasoner(scfg)
                    self.pc_admit_state = saved
                    items = items or []
                    st["admitted"] = len(items)
                    st["info"] = {k: (info or {}).get(k) for k in ("run", "skipped", "admitted", "status")}
                    now = round(_t.time(), 3)
                    for it in items:
                        _rc.append_jsonl(os.path.join(sdir, "admit_log.jsonl"),
                                         {"ts": now, "cycle": self._cycle, "id": it.id, "derived_from": list(it.derived_from or []),
                                          "sti": round(float(it.attention.sti), 4), "waited_s": st["waited_s"]},
                                         cfg.get("jsonl_max_bytes"))
                    self._same_turn_log(cfg, st)
                    if result is not None:
                        result.pc_admitted = (result.pc_admitted or 0) + len(items)
                        result.reasoner_info["same_turn"] = st
                    return items
        except Exception as e:
            st["error"] = type(e).__name__ + ": " + str(e)[:120]
        self._same_turn_log(cfg, st)
        if result is not None:
            result.reasoner_info["same_turn"] = st
        return []

    def _same_turn_log(self, cfg, st):
        """r08 rework 1: one numbers-only row per same-turn attempt (on-time / killed / skipped) in
        <shadow_dir>/same_turn/turns.jsonl.  Never raises."""
        try:
            import time as _t
            from . import runtime_config as _rc
            row = {"ts": round(_t.time(), 3), "cycle": self._cycle}
            row.update({k: v for k, v in st.items() if k != "info"})
            if isinstance(st.get("info"), dict):
                row["info"] = {k: v for k, v in st["info"].items() if k != "run"}
            d = os.path.join(cfg["shadow_dir"], "same_turn"); os.makedirs(d, exist_ok=True)
            _rc.append_jsonl(os.path.join(d, "turns.jsonl"), row, cfg.get("jsonl_max_bytes"))
        except Exception:
            pass

    def admit_reasoner(self, cfg=None, now=None):
        """Admit PeTTaChainer conclusions from admit.json (rc2: also called outside cycle()).  Cheap: no PLN.

        -> (items | None, info).  None = nothing may be admitted (missing/stale/failed run, already consumed)."""
        try:
            from .pc_admit import load_candidates, trivial_filter_on
            from .candidate import InferenceCandidate
            self.trivial_filter = trivial_filter_on(cfg)

            def known(text, srcs=()):   # same tests as _is_skipworthy; F1 §4: forgotten = this derivation (text + sources)
                c = InferenceCandidate(content=text, confidence=0.0, derived_from=list(srcs), inference_type="pc_deduction")
                return self.forget_log.is_forgotten(text, list(srcs)) or not self._is_novel(c)
            cands, info = load_candidates(cfg or {}, self.store, now,
                                          consumed=(self.pc_admit_state or {}).get("consumed_run"), known=known,
                                          context_rel=self.context_rel)
        except Exception as e:
            return None, {"skipped": "error:" + type(e).__name__, "admitted": 0}
        if cands is None:
            info["admitted"] = 0
            return None, info
        return self.admit_pc_candidates(cands, info)

    def admit_pc_candidates(self, cands, info):
        """Admit gated PeTTaChainer candidates; mark the run consumed if it yielded any.  -> (items, info)."""
        items = []
        if not cands:
            info["skipped"] = "no_candidates"
        else:
            n0 = self.trivial_refused_n
            try:
                items = self._admit_derived(cands)
            except Exception as e:
                info["admit_error"] = type(e).__name__
                info["admitted"] = 0
                return items, info
            self._note_guard_refusals(info, n0)
            import time as _t
            self.pc_admit_state = {"consumed_run": info.get("run"), "consumed_at": round(_t.time(), 3),
                                   "admitted": len(items), "cycle": self._cycle}
        info["admitted"] = len(items)
        return items, info

    def _run_goalchainer_phase(self) -> list:
        """Run GoalChainer over the WMTM active set and admit decisions.

        This is the feedback loop: GoalChainer reads WMTM evidence,
        makes a decision, and the results are admitted back into WMTM.

        Returns the list of admitted GoalChainer-derived items.
        """
        if not self.use_goalchainer or not self.goalchainer_request:
            return []
        # No evidence -> nothing for GoalChainer to decide on (matches
        # run_goalchainer_over_wmtm; lost when F04 inlined the call).
        if not self.store.get_active_set():
            return []
        try:
            from .goalchainer_bridge import run_goalchainer_over_wmtm
            gc_candidates = run_goalchainer_over_wmtm(
                self.store,
                self.goalchainer_request,
            )
            if not gc_candidates:
                return []
            return self._admit_derived(gc_candidates)
        except Exception:
            return []

    def _reinforce(self) -> None:
        """Boost STI for items that were actually used this cycle."""
        for item in self.store.get_active_set():
            rec = self.utility.get_record(item.id)
            if rec is not None and rec.use_count > 0 and rec.last_use_tick == self._cycle:
                item.attention.boost(2.0)

    def _do_writeback(
        self,
        append_fn: Optional[Callable[[str], None]],
        result: CycleResult,
        cfg: Optional[dict] = None,
    ) -> None:
        """Write high-utility items back to LTM via append_fn.

        v0.4: items admitted from PeTTaChainer (provenance reasoner=pettachainer) are written back only when the
        ``reasoner_writeback`` flag is on (default off: working memory only).
        writeback-once: each id is written at most once per item lifetime (the written set is persisted in the
        snapshot); runtime_config ``active_writeback`` false skips the active-set write-back entirely.
        """
        if self._wb_cfg is not None:
            # M-03 (ii) / M-11: decided at eviction (forget_phase / capacity drain / stale cleanup); write the queue.
            # PeTTaChainer conclusions met the s10 thresholds like any derived item: no reasoner_writeback filter.
            if append_fn is not None and self.writeback.pending:
                result.written_back = len(self.writeback.flush_pending(append_fn))
            return
        if append_fn is None:
            return
        if not (cfg or {}).get("active_writeback", True):
            return                       # writeback-once: runtime_config active_writeback off = no active-set write-back
        self.writeback.prune(self.store._items)   # writeback-once: evicted ids leave the written set (new lifetime)
        wb_candidates = self.writeback.select_candidates(self.store)
        if not (cfg or {}).get("reasoner_writeback"):
            wb_candidates = [c for c in wb_candidates
                             if (getattr(c.item, "provenance", None) or {}).get("reasoner") != "pettachainer"]
        written = self.writeback.writeback(wb_candidates, append_fn)
        result.written_back = len(written)

    # ── Main cycle ─────────────────────────────────────────────────

    def cycle(
        self,
        recall_fn: Optional[Callable[[], list[tuple[str, str, float]]]] = None,
        append_fn: Optional[Callable[[str], None]] = None,
    ) -> CycleResult:
        """Run one full WMTM orchestration cycle.

        Args:
            recall_fn: optional callable returning [(item_id, content, sti)] from LTM
            append_fn: optional callable for writeback to LTM (petta_append)

        Returns CycleResult summary.
        """
        result = CycleResult(cycle=self._cycle)
        self._sync_eviction_cfg()       # M-05: before recall, whose admissions can overflow capacity

        # 1. Recall from LTM
        self._recall_from_ltm(recall_fn)

        # 1b. Goal-driven context boost
        self._goal_context_boost()

        # 2a'. One flags read per cycle (Tracks G / H / I).
        try:
            from . import runtime_config as _rc
            _cfg = _rc.resolve(self.runtime_state_dir)
        except Exception:
            _cfg = {}
        try:
            from .pc_admit import mode as _reasoner_mode
            _mode = _reasoner_mode(_cfg, self.default_reasoner)
        except Exception:
            _mode = "off"
        if not self.runtime_state_dir:
            _mode = "off"   # Track L: scratch orchestrators (no state dir, e.g. decide()) never launch or admit from the shadow worker

        # 2b. Reasoner phase: admitted PeTTaChainer conclusions (Track L: no Python PLN)
        pln_admitted = self._run_pln_phase(_cfg, result, _mode)
        result.pln_admitted = len(pln_admitted)
        result.admitted_derived = len(pln_admitted)

        # 2b'. Track G / H background hooks: off unless enabled in <state_dir>/_wmtm_flags.json (or env).
        # Detached workers; they never admit, never wait and never raise.  One flags read per cycle.
        if _cfg.get("pc_shadow") or _mode == "pettachainer":
            try:
                from .pc_shadow import maybe_launch
                _pid = maybe_launch(self.store, self._cycle, cfg=_cfg, **({"force": True} if _mode == "pettachainer" else {}))       # Track G: PeTTaChainer shadow
            except Exception:
                _pid = None
            if _cfg.get("same_turn_reasoning") and _mode == "pettachainer":   # r08: admit this turn's run in this turn
                pln_admitted = pln_admitted + self._same_turn_admit(_cfg, result, _pid)
                result.pln_admitted = result.admitted_derived = len(pln_admitted)
        if _cfg.get("semparse_feed"):
            try:
                from .parse_cache import maybe_feed
                maybe_feed(self.store, self._cycle, cfg=_cfg)         # Track H: enqueue top-K for parsing
            except Exception:
                pass

        # 2c. Run GoalChainer feedback loop and admit its decisions
        gc_admitted = self._run_goalchainer_phase()
        result.gc_admitted = len(gc_admitted)

        # 4-6. Tick, utility, reinforce, forgetting policy (F1 §9: the same rule the automated fast path applies)
        result.evicted = len(self.forget_phase())

        # 7. Writeback
        self._do_writeback(append_fn, result, _cfg)

        result.active_count = len(self.store)
        result.forgetting_log_size = len(self.forget_log)

        # 8. Goal lifecycle: check achievement/expiry
        self._goal_lifecycle_check()

        self._cycle += 1
        return result


    def _sync_eviction_cfg(self, cfg=None) -> None:
        """M-05: hand the composite_eviction settings to the current store (None when the flag is off).
        cfg: an already resolved runtime config; None -> resolve(runtime_state_dir).  Never raises."""
        try:
            from .eviction import eviction_cfg
            if cfg is None:
                from . import runtime_config as _rc
                cfg = _rc.resolve(self.runtime_state_dir)
            self.store.eviction_cfg = eviction_cfg(cfg)
        except Exception:
            self.store.eviction_cfg = None
        try:     # M-03 (ii) / M-11: eviction_writeback thresholds, same config read (None = switch off)
            from .writeback import eviction_writeback_cfg
            self._wb_cfg = eviction_writeback_cfg(cfg if cfg is not None else {})
        except Exception:
            self._wb_cfg = None
        self.writeback.at_eviction = self._wb_cfg is not None   # M-03 on: the written set keeps evicted ids (no prune)
        try:     # M-06: writeback_lti (default off) adds the (WMTMLTI ...) line on writeback and at eviction
            from .runtime_config import _coerce
            self.writeback.persist_lti = bool(_coerce(bool, (cfg or {}).get("writeback_lti", False)))
        except Exception:
            self.writeback.persist_lti = False
        try:     # F4 (wm_turnover): same per-turn config read; off -> False, nothing else changes
            from .runtime_config import _coerce as _c4
            self._wm_turnover = bool(_c4(bool, (cfg or {}).get("wm_turnover", False)))
        except Exception:
            self._wm_turnover = False
        try:     # M-02: the usefulness_signal settings ride on the same per-turn config read (None = flag off)
            from .utility import usefulness_cfg
            self.utility.cfg = usefulness_cfg(cfg if cfg is not None else {})
        except Exception:
            self.utility.cfg = None

    def forget_phase(self, cfg=None) -> list:
        """F1 §9: the one eviction/forgetting rule of a turn, shared by cycle() and the automated fast path.

        Tick (decay + age, STI floor), utility tick, reinforce used items, forgetting policy.  Every eviction is
        recorded in the forgetting log (and its utility record dropped).  -> evicted items.
        cfg (M-05): resolved runtime config for the composite_eviction flag; None -> resolved here."""
        self._sync_eviction_cfg(cfg)
        if self._wb_cfg is not None or getattr(self, "_wm_turnover", False):
            # M-03 (ii): capacity overflow left by direct admits is judged too.  F4 (wm_turnover on): always drained,
            # so recall/newest-turn capacity evictions reach the forgetting log; off -> condition unchanged.
            self._log_capacity_evictions()
        evicted = []
        for ev in self.store.tick():
            self.forget_log.record(ev, self._cycle)
            evicted.append(ev)
        self.utility.tick(self.store, self._cycle)
        self._reinforce()
        for ev in self.forgetting.evaluate(self.store):
            self.forget_log.record(ev, self._cycle)
            self.utility.remove(ev.id)
            evicted.append(ev)
        self._judge_evicted(evicted)           # M-03 (ii) / M-11: no-op with eviction_writeback off
        return evicted

    def stale_cleanup(self, protect=None, record=True, cfg=None) -> list:
        """F1 §9: wall-clock stale cleanup (context.cleanup_stale_items) with each eviction recorded in the
        forgetting log, on every path.  -> evicted items."""
        from .context import cleanup_stale_items
        evicted = cleanup_stale_items(self.store, self._cycle, protect=protect) or []
        for ev in (evicted if record else []):
            self.forget_log.record(ev, self._cycle)
            self.utility.remove(ev.id)
        if evicted:                            # M-03 (ii): stale items are judged at eviction too (switch on)
            try:
                from .writeback import eviction_writeback_cfg
                if cfg is None:
                    from . import runtime_config as _rc
                    cfg = _rc.resolve(self.runtime_state_dir)
                wb = eviction_writeback_cfg(cfg)
            except Exception:
                wb = None
            if wb is not None:
                self._wb_cfg = wb
                self.writeback.at_eviction = True
                self._judge_evicted(evicted)
        return evicted

    def _goal_lifecycle_check(self) -> None:
        """Check active goals for expiry and update goal store."""
        if self.goal_store is None:
            return
        for goal in self.goal_store.active():
            if goal.is_expired(self._cycle) and goal.status in ('pending', 'active'):
                goal.abandon()
                self.goal_store.update(goal)

    @property
    def cycle_count(self) -> int:
        """Return the current cycle count."""
        return self._cycle


def _descendants(pid):
    """r08 rework 1: all live descendant pids of pid (from /proc ppid links), any session.  Never raises."""
    kids = {}
    try:
        for d in os.listdir("/proc"):
            if d.isdigit():
                try:
                    with open("/proc/%s/stat" % d) as fh:
                        ppid = int(fh.read().rsplit(")", 1)[1].split()[1])
                    kids.setdefault(ppid, []).append(int(d))
                except (OSError, ValueError, IndexError):
                    pass
    except OSError:
        return []
    out, todo = [], [pid]
    while todo:
        for c in kids.get(todo.pop(), []):
            out.append(c); todo.append(c)
    return out
