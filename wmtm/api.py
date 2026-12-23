"""Public WMTM interface: the only thing bots call.

    mem = WMTM(WMTMConfig(state_dir=...))
    mem.observe({"user": user_text, "assistant": last_reply})  # this turn's content
    ctx = mem.context_for(user_text)        # text block for the prompt, or None
    mem.derive(note, source_ids=None)       # explicit tool: add a derived belief
    mem.decide(request)                     # removed (F2): says why; the goal engine is GoalChainer v2 (wmtm/goals)
    mem.save(); mem.close()

The turn logic is the Iter glue (transformations/wmtm_context.py at
snapshot 83ea611) with its bot-specific parts injected through WMTMConfig.
Behaviour is identical on the same inputs (tests/test_replay_equivalence.py).

Concurrency (unchanged from the Iter glue):
- Engine init is guarded by a per-instance threading lock (double-checked).
- Pending derives use an fcntl.flock-protected file in state_dir:
  derive() appends under LOCK_EX, context_for() drains (read + truncate)
  under LOCK_EX, so appends from other threads/processes are never lost.
- The state file itself is not locked (same as the glue); see README.
"""
from __future__ import annotations

import hashlib
import json as _json
import os as _os
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from . import context as _ctx
from .journal import PettaJournal, default_journal_dir, resolve_supersedes

DEFAULT_GOALCHAINER_SRC = '/home/openclaw/research-agent/projects/omegaclaw/repos/OmegaClaw-GoalChainer/src'


@dataclass
class WMTMConfig:
    """Everything bot-specific. The module never hardcodes these."""
    state_dir: Any                              # store + locks live here (one per bot)
    journal: Any = None                         # read_lines()/append(note, supersedes, about); default PettaJournal
    llm: Optional[Callable[..., str]] = None    # llm(prompt, **opts) -> str (unused until semantic parsing lands)
    petta: Any = None                           # PeTTa runtime handle/path (PeTTaChainer backend, not yet used)
    use_goalchainer: bool = False
    reasoner: str = "pettachainer"              # "pettachainer" | "off" (flags file "reasoner" overrides; unknown = off)
    capacity: int = 60
    use_pln: bool = True
    journal_refresh_interval: float = 300.0     # re-parse the journal at most every N s
    time_budget: float = 20.0                   # skip heavy phases after N s (Iter transform timeout is 30 s)
    cycle_budget: float = 15.0                  # run the full orchestrator cycle only within N s
    goalchainer_src: str = DEFAULT_GOALCHAINER_SRC
    state_filename: str = "_wmtm_state.json"
    pending_filename: str = "_wmtm_pending_derives.jsonl"


def _recall_floor(cfg):
    """recall_relevance_floor (design s8.2) from the resolved flags, SPEC default when absent.  Never raises."""
    try:
        return float(_ctx.setting(cfg, "recall_relevance_floor"))
    except Exception:
        return 0.1


def _recall_semantic_kw(cfg):
    """M-09 flags recall_semantic (default off) / recall_semantic_min_sim -> recall() kwargs; {} when off, so the
    flag-off call is exactly the pre-M-09 one.  Never raises (invalid = off / the SPEC default 0.6)."""
    try:
        on = _ctx.setting(cfg, "recall_semantic")
        if isinstance(on, str):
            on = on.strip().lower() in ("1", "true", "yes", "on")
        if on is not True:
            return {}
    except Exception:
        return {}
    try:
        ms = float(_ctx.setting(cfg, "recall_semantic_min_sim"))
        if ms != ms:
            raise ValueError
    except Exception:
        ms = 0.6
    return {"semantic": True, "semantic_min_sim": ms}


def _recall_lti_kw(cfg):
    """M-06 flags recall_lti_weight (default 0) / recall_lti_cap -> recall() kwargs; {} when the weight is not > 0,
    so the default call is exactly the pre-M-06 one.  Never raises (invalid = {} / cap 8)."""
    try:
        w = float(_ctx.setting(cfg, "recall_lti_weight"))
        if not (w > 0) or w == float("inf"):
            return {}
    except Exception:
        return {}
    try:
        cap = float(_ctx.setting(cfg, "recall_lti_cap"))
        if not (cap > 0) or cap == float("inf"):
            raise ValueError
    except Exception:
        cap = 8.0
    return {"lti_weight": w, "lti_cap": cap}


def drain_pending_derives(pending_path):
    """Read + clear the pending-derives file under the same flock that
    derive() uses, so an append landing between read and clear is never
    lost. Returns the list of raw lines read."""
    import fcntl
    with open(pending_path, 'r+') as pf:
        fcntl.flock(pf, fcntl.LOCK_EX)
        try:
            lines = pf.read().strip().splitlines()
            pf.seek(0)
            pf.truncate()
        finally:
            fcntl.flock(pf, fcntl.LOCK_UN)
    return lines


def append_pending_derive(pending_path, note, source_ids):
    """Append one derive request under LOCK_EX (multi-thread/multi-process safe)."""
    import fcntl
    entry = _json.dumps({'note': note, 'source_ids': source_ids})
    with open(pending_path, 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            f.write(entry + chr(10))
            f.flush()
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def derived_item_id(note):
    return 'derived-' + hashlib.md5(note.encode()).hexdigest()[:12]


class WMTM:
    def __init__(self, config: WMTMConfig):
        from .pc_admit import REASONERS
        if config.reasoner not in REASONERS:
            raise ValueError(f"reasoner={config.reasoner!r} (expected one of {REASONERS})")
        self.config = config
        self.state_dir = Path(config.state_dir)
        self.state_file = self.state_dir / config.state_filename
        self.pending_path = self.state_dir / config.pending_filename
        self.journal = config.journal if config.journal is not None else PettaJournal(default_journal_dir(self.state_dir))
        self._orchestrator = None
        self._recall_bridge = None
        self._journal_clusters = None
        self.supersession_log = []         # M-04 value supersession (flag value_supersession)
        self.correction_log = []           # E-07: [{cluster, stmt, hash, by_cluster, by_stmt, reason}] of the last parse
        self._last_refresh = 0
        self._lock = threading.Lock()
        self._turn = threading.local()

    # ── lazy init ──────────────────────────────────────────────────

    @property
    def orchestrator(self):
        return self._orchestrator

    def _ensure_store_ready(self):
        """Create orchestrator + restore persisted state. Fast path (<1 s)."""
        if self._orchestrator is not None:
            return
        with self._lock:
            if self._orchestrator is not None:
                return
            from . import WMTMStore, WMTMOrchestrator
            store = WMTMStore(capacity=self.config.capacity)
            orch = WMTMOrchestrator(store, use_pln=self.config.use_pln,
                                    use_goalchainer=self.config.use_goalchainer)
            orch.runtime_state_dir = str(self.state_dir)     # <state_dir>/_wmtm_flags.json gates the shadow hooks
            orch.default_reasoner = self.config.reasoner
            try:
                if _os.path.exists(self.state_file):
                    with open(self.state_file) as f:
                        snapshot = _json.load(f)
                    orch.restore_state(snapshot)
            except Exception as e:
                print(f"[wmtm_context] WARN: state restore failed: {type(e).__name__}: {e}", file=sys.stderr)
            self._orchestrator = orch

    def _ensure_journal_ready(self):
        """Parse the journal and (re)create the recall bridge (slow path)."""
        iv = self.config.journal_refresh_interval
        if self._recall_bridge is not None and (time.time() - self._last_refresh) < iv:
            return
        with self._lock:
            if self._recall_bridge is not None and (time.time() - self._last_refresh) < iv:
                return
            from .recall_bridge import parse_journal, RecallBridge
            lines = self.journal.read_lines()
            _fl = self._flags()
            # F4 (wm_turnover on): multi-line EventNotes keep their text; off -> call unchanged
            clusters = (parse_journal(resolve_supersedes(lines), multiline_notes=True) if _fl.get("wm_turnover")
                        else parse_journal(resolve_supersedes(lines)))
            self.correction_log, self.supersession_log = [], []
            if _fl.get("statement_corrections"):     # E-07 (off by default): newer statement supersedes older
                from .corrections import apply as _corr
                clusters, self.correction_log = _corr(clusters)
            if _fl.get("statement_corrections_v2"):  # E-07 v2 (off by default): real cue forms, subject+slot match
                from .corrections_v2 import apply as _corr2
                clusters, _log2 = _corr2(clusters)
                self.correction_log = self.correction_log + _log2
            if _fl.get("statement_corrections_v3"):  # E-07 v3 (off by default): v2 + window fix, held-out-safe cues, X03
                from .corrections_v3 import apply as _corr3
                clusters, _log3 = _corr3(clusters)
                self.correction_log = self.correction_log + _log3
            if _fl.get("value_supersession"):        # M-04 value supersession (off by default)
                from .supersession import apply as _sup
                clusters, self.supersession_log = _sup(clusters, series_v3=bool(_fl.get("statement_corrections_v3")))
            self._journal_clusters = clusters
            self._last_refresh = time.time()
            self._recall_bridge = RecallBridge(clusters)

    # ── per-turn API ───────────────────────────────────────────────

    def observe(self, turn):
        """Record this turn's content and apply response feedback.

        turn: {"user": str, "assistant": str | None} or a plain user string.
        "user" is the real user request for this turn ("" for automated
        turns; then nothing happens and no engine is loaded). "assistant"
        is the previous reply, passed only if it answered a real user
        message (the adapter decides; F30).
        """
        if isinstance(turn, str):
            turn = {"user": turn}
        user = (turn or {}).get("user") or ""
        tl = self._turn
        tl.t0 = None
        tl.failed = False
        if not user:
            return
        tl.t0 = time.time()
        try:
            self._ensure_store_ready()
            if not self._budget_ok():
                return
            texts = []
            resp = turn.get("assistant") or ""
            if resp and len(resp) >= 20:
                texts.append(("response", resp))
            if len(user) >= 20:
                texts.append(("query", user))
            # M-02 review 1: resolve this turn's config before the echo check.  A WMTM instance created per turn
            # (as Iter does) restores the orchestrator with utility.cfg None; without this sync, a query match
            # would be credited as a use even with usefulness_signal on.  Flag off: cfg stays None (unchanged).
            self._orchestrator._sync_eviction_cfg(self._flags())
            _ctx.check_response_feedback(texts, self._orchestrator.store, self._orchestrator)
        except Exception as e:
            tl.failed = True
            print(f"[wmtm_context] WARNING: {type(e).__name__}: {e}", file=sys.stderr)

    def _budget_ok(self, limit=None):
        t0 = getattr(self._turn, "t0", None)
        if t0 is None:
            return True
        return (time.time() - t0) < (self.config.time_budget if limit is None else limit)

    def context_for(self, prompt_text, automated=None, source=None):
        """Recall + reason + rank, persist state, and return the context block.

        Empty prompt_text (or automated=True) takes the automated fast path:
        no engine import, the block is rendered from the state file, which
        gets STI decay + stale cleanup. Returns None when there is nothing
        to show.

        source (Track Q, optional): the request's source envelope (e.g. the
        Telegram {"chat_id", ...} or sender fields). Stored, normalised, on
        the source_type=user request item for speaker linking. When omitted
        and the flags key speaker_link is on, it is read from the Iter
        request binding (wmtm.request_source.from_iter_env).
        """
        if automated is None:
            automated = not prompt_text
        tl = self._turn
        if automated:
            tl.t0 = None
            return _ctx.fast_path_automated(self.state_file, default_reasoner=self.config.reasoner,
                                            admit=self.config.use_pln)
        if getattr(tl, "t0", None) is None:
            tl.t0 = time.time()
        failed = getattr(tl, "failed", False)
        tl.failed = False
        user_msg = prompt_text
        context = None
        # v0.4 rc2: per-phase timing (seconds since turn start / per phase) + admission outcome -> admit_log.jsonl
        t_turn = tl.t0
        timing = {"cycle_budget": self.config.cycle_budget}
        adm = {"path": "user", "info": None}

        def lap(key, t):
            now = time.time()
            timing[key] = round(now - t, 4)
            return now
        try:
            if failed:
                adm["info"] = {"skipped": "observe_failed", "admitted": 0}
                raise _ObserveFailed()
            t = time.time()
            timing["pre_s"] = round(t - t_turn, 4)       # observe() (feedback) since turn start
            self._ensure_store_ready()
            t = lap("store_s", t)
            orch = self._orchestrator

            if not self._budget_ok():
                # Store init alone consumed the budget: inject only, no persist (as in the glue).
                adm["info"] = {"skipped": "store_init_budget", "admitted": 0}
                return _ctx.format_active_context(orch.store, orch.cycle_count) if orch else None

            store = orch.store
            pcfg = self._flags()                          # Track P switches (cheap JSON read; {} -> SPEC defaults)
            orch._sync_eviction_cfg(pcfg)                 # M-05: recall/request/derive admissions below may overflow
            if orch.utility.cfg is not None and user_msg:  # M-02: last turn's display is judged now (echo checked)
                orch.utility.settle_shown(orch._cycle)
            recall_scores, stim_scores, recalled_now = {}, {}, False
            protect = _ctx.protect_settings(pcfg)

            if user_msg and self._budget_ok():
                self._ensure_journal_ready()
            t = lap("journal_s", t)
            if user_msg and self._recall_bridge and self._budget_ok():
                rb = self._recall_bridge
                # design s8.3: at most recall_budget new recalled items per cycle, shared with cycle(recall_fn=...);
                # the recall cut is what this cycle's budget has left (no budget: the old top-15 cut)
                budget = _ctx.recall_budget(pcfg)
                slots = orch.recall_slots(budget)
                top_k = _ctx.RECALL_TOP_K_UNBUDGETED if slots is None else slots
                # recall_spread_seeds (default turn + recall_spread_add_pct 10 since t-2026-11-13-wmtm-spread-seed-default:
                # this turn's matches + the top 10% most active residents seed the spread; all = every resident, as
                # before the flag)
                seeds = _ctx.recall_spread_seeds(pcfg)
                skw = {} if seeds == "all" else {"spread_seeds": seeds,
                                                 "request_id": _ctx.request_item_id(user_msg, pcfg)}
                if seeds == "turn":     # t-2026-11-13-wmtm-spread-seed-sweep: top x% residents, fallback / every turn
                    for k, f in (("fallback_pct", "recall_spread_fallback_pct"), ("add_pct", "recall_spread_add_pct")):
                        v = _ctx.recall_spread_pct(pcfg, f)
                        if v > 0:
                            skw[k] = v
                if pcfg.get("recall_semantic"):
                    from . import embed_index as _ei
                    _ei.share_vectors = bool(pcfg.get("wm_turnover"))
                skw.update(_recall_semantic_kw(pcfg))     # M-09: {} with recall_semantic off (the default)
                skw.update(_recall_lti_kw(pcfg))          # M-06: {} with recall_lti_weight 0 (the default)
                if pcfg.get("wm_turnover"):
                    # Rules R1-R6: reports/t-2026-12-22-omega-collapse-memgen-turnover-general/RULES.md
                    # R2: the newest share of capacity, counted in messages, is no capacity victim and pays no rent.
                    share = min(1.0, max(0.0, float(_ctx.setting(pcfg, "wm_turnover_share"))))
                    kept = int(store.capacity * share)
                    newest = rb.newest_ids(kept)
                    per_turn = budget or _ctx.RECALL_TOP_K_UNBUDGETED
                    skip_own = bool(_ctx.setting(pcfg, "recall_skip_noise"))
                    # R5: the cue is every new message, not only the last one; the new messages themselves are left
                    # out of recall (R1 admits them), and so are the held newest ones (R2 protects them).
                    new = rb.clusters_since(orch.wm_turnover_last)
                    fresh = new[:per_turn]
                    cues = [cl.event_note or cl.text for cl in fresh]
                    # The current message comes first; its journal line "<speaker>: <message>" is the same cue.
                    flat = lambda x: "".join(x.replace("\\", "").split())
                    same = next((q for q in cues if flat(q).endswith(flat(user_msg))), None)
                    cues = [same or user_msg] + [q for q in cues if q is not same]
                    ranked = rb.recall_cues(cues, store, top_k,
                                            floor=_recall_floor(pcfg), include_held=True,
                                            exclude=(rb.enrichment_ids() | {cl.id for cl in fresh}
                                                     | {i for i in newest if i in store}),
                                            **_recall_semantic_kw(pcfg)) if top_k > 0 else []
                    # Held and new items share the places the new messages leave, so at most budget stays start per turn.
                    places = top_k - sum(1 for cl in fresh if cl.id not in store and not (
                        skip_own and _ctx.is_operational_noise(cl.event_note or cl.text or "")))
                    candidates, texts = [], []
                    for c in ranked:
                        if len(candidates) >= places:
                            break
                        if _ctx.is_duplicate_topic(c.content, texts) or (
                                skip_own and _ctx.is_operational_noise(c.content or "")):
                            continue
                        candidates.append(c)
                        texts.append(c.content)
                else:
                    candidates = rb.recall(user_msg, store, top_k=top_k, floor=_recall_floor(pcfg), **skw) if top_k > 0 else []
                admitted_snippets = []
                skip_noise = bool(_ctx.setting(pcfg, "recall_skip_noise"))   # S2X-4
                if pcfg.get("wm_turnover"):
                    # R3: a recalled older item stays T turns, the longest stay the rest of the store can promise to
                    # every recalled item (at most budget of them arrive per turn).  A held item that is recalled again
                    # starts a new stay here, before this turn's admits could evict it.
                    turns = (store.capacity - kept) // per_turn
                    for n, c in enumerate(candidates):
                        if c.cluster_id in store:
                            orch.wm_turnover_recalled[c.cluster_id] = [orch.cycle_count, n]
                            recall_scores[c.cluster_id] = c.score
                            if protect:
                                store.get(c.cluster_id).mark_recalled(orch.cycle_count)
                    store.turnover_protected = newest | set(orch.wm_turnover_stays(turns))
                    # R1: admit what was journalled since this agent's last turn, newest first, before recall.
                    if rb._clusters:
                        orch.wm_turnover_last = rb._clusters[-1].id
                    for cl in new:
                        if cl.id in store or (skip_noise and _ctx.is_operational_noise(cl.event_note or cl.text or "")):
                            continue
                        if not orch.take_recall_slot(budget):
                            orch.wm_turnover_refused = getattr(orch, "wm_turnover_refused", 0) + 1
                            break
                        it = store.admit(cl.id, cl.event_note or cl.text, source_type='recalled',
                                         initial_sti=float(_ctx.setting(pcfg, "stimulus_max")),   # R4
                                         origin_timestamp=rb.get_cluster_timestamp(cl.id),
                                         bounded_readmit=True)
                        if protect:
                            it.mark_recalled(orch.cycle_count)
                        recall_scores.setdefault(cl.id, 1.0)
                for c in candidates:
                    if c.cluster_id not in store:
                        if _ctx.is_duplicate_topic(c.content, admitted_snippets):
                            continue
                        # S2X-4: stale cleanup Tier 0 evicts a utility-0 noise item in this same turn (before the
                        # recent-recall protection), so admitting one only wastes a recall slot and a forgetting-log
                        # record, every turn.  Recall and cleanup now agree; the noise list itself is unchanged.
                        if skip_noise and _ctx.is_operational_noise(c.content or ""):
                            continue
                        if not orch.take_recall_slot(budget):
                            break
                        origin_ts = rb.get_cluster_timestamp(c.cluster_id)
                        it = store.admit(
                            c.cluster_id, c.content,
                            source_type='recalled',
                            # wm_turnover R4: entry STI is one best-match boost, not the unbounded keyword score
                            initial_sti=(float(_ctx.setting(pcfg, "stimulus_max")) if pcfg.get("wm_turnover")
                                         else max(c.score * 10, 1.0)),
                            origin_timestamp=origin_ts,
                            bounded_readmit=bool(pcfg.get("wm_turnover")),
                        )
                        if protect:
                            it.mark_recalled(orch.cycle_count)
                        recall_scores[c.cluster_id] = c.score
                        if pcfg.get("wm_turnover"):      # R3
                            orch.wm_turnover_recalled[c.cluster_id] = [orch.cycle_count, candidates.index(c)]
                            if turns > 0:
                                store.turnover_protected.add(c.cluster_id)
                        admitted_snippets.append(c.content)
                if orch.utility.cfg is not None:      # M-02: recalled for this request = relevant this tick
                    for iid in recall_scores:
                        orch.utility.mark_relevant(iid, orch._cycle)
                t = lap("recall_s", t)
                stim_kw = {}
                if _ctx.setting(pcfg, "bounded_stimulus"):     # M-12: off -> the call is exactly the old one
                    smx = float(_ctx.setting(pcfg, "stimulus_max"))
                    _ctx.rescale_attention(store, smx, float(_ctx.setting(pcfg, "attention_rescale_limit")))
                    stim_kw = {"stimulus_max": smx}
                if pcfg.get("wm_turnover"):    # R2; off -> call unchanged
                    stim_kw["rent_free"] = store.turnover_protected
                stim_scores = _ctx.relevance_stimulus(store, rb, user_msg, orch, **stim_kw) or {}
                for iid, sc in stim_scores.items():   # Track P: residents matching this request count as recalled now
                    it = store.get(iid)
                    if protect and sc > 0 and it is not None:
                        it.mark_recalled(orch.cycle_count)
                    if orch.utility.cfg is not None and sc > 0 and it is not None:   # M-02: matched = relevant
                        orch.utility.mark_relevant(iid, orch._cycle)
                recalled_now = True
                t = lap("relevance_s", t)
            if user_msg and self._budget_ok():
                _ctx.admit_request_item(store, user_msg, orch.cycle_count, pcfg,
                                        source=self._request_source(source, user_msg, pcfg))   # Track P (c) + Q

            if self._budget_ok():
                if self.pending_path.exists():
                    try:
                        for line in drain_pending_derives(self.pending_path):
                            if not line.strip():
                                continue
                            d = _json.loads(line)
                            item_id = derived_item_id(d['note'])
                            if item_id not in store:
                                store.admit(
                                    item_id, d['note'],
                                    source_type='asserted',   # decision 1: the agent's own claim, parsed like a note
                                    derived_from=d.get('source_ids', []),
                                    initial_sti=20.0,
                                )
                    except Exception:
                        pass

            if self._budget_ok():
                orch.stale_cleanup(protect=protect, record=_ctx.setting(pcfg, "forget_one_rule"), cfg=pcfg)   # F1 §9
            if recalled_now and _ctx.setting(pcfg, "context_rank"):
                orch.context_rel = _ctx.request_relevance(store, self._recall_bridge, user_msg, recall_scores,
                                                          stim_scores, orch.cycle_count)
                if pcfg.get("wm_turnover"):     # R6: items in their R3 stay, best recall rank first, then latest recall
                    rec = orch.wm_turnover_recalled
                    orch.context_rel["stay"] = sorted((i for i in rec if i in store and i in store.turnover_protected),
                                                      key=lambda i: (rec[i][1], -rec[i][0]))
            t = lap("derives_cleanup_s", t)
            timing["elapsed_before_cycle_s"] = round(t - t_turn, 4)

            if self._budget_ok(limit=self.config.cycle_budget):
                if self.config.use_goalchainer:
                    orch.goalchainer_request = user_msg
                journal = self.journal
                orch.turn_t0 = t_turn   # r08 rework 1: same-turn pass scopes to items admitted this turn
                res = orch.cycle(append_fn=lambda note: journal.append(note))
                t = lap("cycle_s", t)
                if res.reasoner == "pettachainer":
                    adm["info"] = dict(res.reasoner_info or {}, admitted=res.pc_admitted)
                else:
                    adm["path"] = None
            else:
                # rc2: the full cycle is skipped for budget, but PeTTaChainer admission is cheap (no PLN): run it
                # anyway, so a fresh admit.json is not lost on a busy host.  Then tick as before.
                adm["path"] = "budget-skipped"
                adm["info"] = self._admit_outside_cycle(orch)
                t = lap("admit_s", t)
            if adm["path"] == "budget-skipped" and self._budget_ok():
                if _ctx.setting(pcfg, "forget_one_rule"):
                    orch.forget_phase()                      # F1 §9: same rule as cycle() and the fast path
                else:
                    for ev in store.tick():
                        orch.forget_log.record(ev, orch._cycle)
                    orch.utility.tick(store, orch._cycle)
                orch._cycle += 1
                t = lap("tick_s", t)

            context, shown = _ctx.format_context(orch.store, orch.cycle_count, pcfg, orch.context_rel,
                                                 request=user_msg)
            if context:
                # F17: passive utility for displayed items (Track P: the items actually shown).
                # M-02 (usefulness_signal on): display is counted apart from use (shown_count, weight
                # utility_display_weight); it is judged at the next user turn (a miss unless echoed then).
                if orch.utility.cfg is not None:
                    for iid in shown:
                        orch.utility.record_shown(iid, orch._cycle)
                elif not pcfg.get("wm_turnover"):
                    # F4 (wm_turnover on): display is not use, so shown items get no _reinforce boost.
                    for iid in shown:
                        orch.utility.record_use(iid, orch._cycle)

        except _ObserveFailed:
            pass
        except Exception as e:
            print(f"[wmtm_context] WARNING: {type(e).__name__}: {e}", file=sys.stderr)
            if adm["info"] is None:
                adm["info"] = {"skipped": "error:" + type(e).__name__, "admitted": 0}
        finally:
            tl.t0 = None
            timing["total_s"] = round(time.time() - t_turn, 4)
            self._log_admission(adm, timing)

        self.save()
        return context

    def _request_source(self, source, user_msg, pcfg):
        """Track Q: normalised request source for the request item, or None.  Never raises."""
        try:
            from . import request_source as _rs
            if source is not None:
                return _rs.normalise(source) or None
            if (pcfg or {}).get("speaker_link"):
                return _rs.from_iter_env(user_msg)
        except Exception:
            pass
        return None

    # ── agenda items + credit (t-2026-12-22-omega-collapse-t3, flag agenda_items, off) ──

    def _agenda_state(self):
        """-> (AgendaIndex, Creditor) or None when the flag is off.  Created once per orchestrator."""
        fl = self._flags()
        if not fl.get("agenda_items"):
            return None
        self._ensure_store_ready()
        orch = self._orchestrator
        st = getattr(orch, "_agenda_state", None)
        if st is None:
            from .agenda_items import AgendaIndex, Creditor
            st = (AgendaIndex(orch.store),
                  Creditor(orch.store, orch.utility, cap=fl.get("agenda_credit_cap", 5.0),
                           ceiling=fl.get("agenda_sti_ceiling", 100.0)))
            saved = getattr(orch, "_agenda_snapshot", None)
            if isinstance(saved, dict):                        # restart: reload types/links/closure + this round's caps
                st[0].load(saved.get("items"))
                st[1].load_list(saved.get("given"))
            orch._agenda_state = st
        return st

    @property
    def agenda(self):
        """AgendaIndex of this WMTM (None with the flag off).  See docs/drive-items.md."""
        st = self._agenda_state()
        return st[0] if st else None

    def credit(self, item_ids, amount, round=None):
        """Wage: bounded STI boost + record_use (amount > 0) or record_miss (amount <= 0).

        Cap per item per round and an STI ceiling (flags agenda_credit_cap / agenda_sti_ceiling).
        With the flag off: does nothing, returns {"disabled": True}."""
        st = self._agenda_state()
        if st is None:
            return {"disabled": True}
        return st[1].credit(list(item_ids), amount, round=round)

    def _flags(self):
        """Resolved flags file (Track P switches).  Never raises; {} means SPEC defaults."""
        try:
            from . import runtime_config as _rc
            return _rc.resolve(str(self.state_dir))
        except Exception:
            return {}

    def _reasoner_cfg(self):
        """-> (flags cfg, effective reasoner mode).  Never raises."""
        try:
            from . import runtime_config as _rc
            from .pc_admit import mode
            cfg = _rc.resolve(str(self.state_dir))
            return cfg, mode(cfg, self.config.reasoner)
        except Exception:
            return {}, "off"

    def _admit_outside_cycle(self, orch):
        """rc2: PeTTaChainer admission on a user turn whose full cycle was skipped for budget."""
        cfg, m = self._reasoner_cfg()
        if m != "pettachainer" or not self.config.use_pln:
            return None
        try:
            items, info = orch.admit_reasoner(cfg)
            return info
        except Exception as e:
            return {"skipped": "error:" + type(e).__name__, "admitted": 0}

    def _log_admission(self, adm, timing):
        """Append the user-turn record (path, run, counts, skip reason, phase timing) when reasoner=pettachainer."""
        try:
            if adm.get("path") is None:
                return
            cfg, m = self._reasoner_cfg()
            if m != "pettachainer":
                return
            from .pc_admit import log_admission
            log_admission(cfg, adm["path"], adm.get("info") or {"skipped": "not_reached", "admitted": 0}, timing)
        except Exception:
            pass

    # ── explicit tools ─────────────────────────────────────────────

    def derive(self, note, source_ids=None):
        """Register a derived belief; admitted on the next context_for()."""
        try:
            if source_ids is None:
                source_ids = []
            elif isinstance(source_ids, str):
                source_ids = [source_ids]
            append_pending_derive(self.pending_path, note, source_ids)
            item_id = derived_item_id(note)
            return 'Registered derived belief ' + item_id + ' in WMTM (pending): ' + note[:100]
        except Exception as e:
            return 'WMTM derive error: ' + str(e)

    DECIDE_REMOVED = ('WMTM decide() is removed (F2, review section 10): GoalChainer v1 '
                      '(goal_chainer.pipeline.solve_incident) reads only (Acceptable <action>) STV/EC atoms with a '
                      'goalchainer_slot, so it read none of the WMTM notes it was sent. WMTM goals run on GoalChainer v2 '
                      '(wmtm/goals, goalchainer flag).')

    def decide(self, request, solve_incident=None):
        """Removed (F2, review section 10).  The v1 path sent {id, content, sti} notes to GoalChainer v1, whose
        parse_memory_evidence reads only (Acceptable <action>) STV/EC atoms with a goalchainer_slot: it read 0 of
        them while this method reported "N items fed".  WMTM notes are not action-acceptability evidence, so encoding
        them as such would invent truth values.  Nothing is sent; the reply says why.  Arguments are ignored."""
        return self.DECIDE_REMOVED

    # ── persistence ────────────────────────────────────────────────

    def save(self):
        """Persist the loaded engine state (no-op if the engine was never loaded)."""
        try:
            if self._orchestrator is not None:
                snapshot = self._orchestrator.snapshot_state()
                if snapshot and not snapshot.get("store", {}).get("items"):
                    print(f"[wmtm_context] WARN: saving snapshot with 0 store items "
                          f"(cycle={snapshot.get('cycle', '?')})", file=sys.stderr)
                if snapshot:
                    with open(self.state_file, "w") as f:
                        _json.dump(snapshot, f)
        except Exception as e:
            print(f"[wmtm_context] ERROR persisting state: {type(e).__name__}: {e}", file=sys.stderr)

    def close(self):
        """Drop in-memory engine state. Does NOT save: context_for() already
        persisted, and the automated fast path may have updated the state
        file since the engine was loaded."""
        self._orchestrator = None
        self._recall_bridge = None
        self._journal_clusters = None


class _ObserveFailed(Exception):
    pass
